#!/usr/bin/env python3
"""
Parse an IBKR activity statement CSV and upload the resulting Parquet files.

Usage:
    python scripts/parse_ibkr_statement.py
    python scripts/parse_ibkr_statement.py --source_uri gs://bucket/raw/ibkr/2026/07/file.csv
    python scripts/parse_ibkr_statement.py --source_uri exports/inbox/ibkr_20260702.csv
"""

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import urlparse


def _project_root() -> Path:
    """Locate the repo root by walking up until ``.env`` is found."""
    current = Path(__file__).resolve().parent
    while current != current.parent:
        if (current / ".env").exists():
            return current
        current = current.parent
    return Path(__file__).resolve().parent.parent.parent


# Ensure project root is on sys.path so `scripts.*` imports work when running
# the script directly from any subdirectory depth.
sys.path.insert(0, str(_project_root()))

from google.cloud import storage

from scripts.common.config import BUCKET_NAME, EXPORTS_STAGING, PROJECT_ROOT
from scripts.common.gcs import get_bucket, upload_file_to_gcs
from scripts.parsers import ibkr


SOURCE = "ibkr"
RAW_PREFIX = f"raw/{SOURCE}/"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Parse an IBKR CSV from GCS or the local filesystem and upload the "
            "resulting Parquet files. If --source_uri is provided the script "
            "processes that file (gs:// URI or local path); otherwise it "
            "automatically selects the newest file under raw/ibkr/."
        )
    )
    parser.add_argument(
        "--source_uri",
        help="GCS URI (gs://…) or local file path of the IBKR CSV to process.",
    )
    return parser.parse_args()


def _extract_date_tag(source_file: str) -> str:
    """Extract a ``YYYYMMDD`` date tag from a filename or GCS path.

    Handles patterns like ``ibkr_20260702.csv`` or ``raw/ibkr/2026/07/file.csv``.
    Falls back to ``YYYYMM`` (year-month) when a day is not available.
    """
    # Try date in filename: ibkr_YYYYMMDD
    basename = Path(source_file).stem
    m = re.search(r"(\d{4})(\d{2})(\d{2})", basename)
    if m:
        return f"{m.group(1)}{m.group(2)}{m.group(3)}"

    # Try path components: raw/ibkr/YYYY/MM/file.csv
    parts = Path(source_file).parts
    for i, part in enumerate(parts):
        if part.isdigit() and len(part) == 4 and i + 1 < len(parts):
            year = part
            month = parts[i + 1]
            if month.isdigit() and len(month) == 2:
                return f"{year}{month}"

    # Fallback: use today's date
    from datetime import datetime

    now = datetime.utcnow()
    return now.strftime("%Y%m%d")


def resolve_blob_name(bucket: storage.Bucket, source_uri: str | None) -> str:
    """Resolve which GCS blob to process from an explicit URI or latest match."""
    if source_uri:
        parsed = urlparse(source_uri)
        if not source_uri.startswith("gs://") or not parsed.path:
            print("Error: --source_uri must be a valid GCS URI.", file=sys.stderr)
            sys.exit(1)
        return parsed.path.lstrip("/")

    blobs = list(bucket.list_blobs(prefix=RAW_PREFIX))
    if not blobs:
        print(f"❌ No files found under gs://{bucket.name}/{RAW_PREFIX}")
        sys.exit(1)
    blobs.sort(key=lambda b: b.updated)
    latest = blobs[-1].name
    print(f"📂 Found latest: gs://{bucket.name}/{latest}")
    return latest


def main() -> None:
    args = parse_args()

    # Determine if source_uri is a local file path or a GCS URI
    is_local = args.source_uri and not args.source_uri.startswith("gs://")

    if is_local:
        local_csv = Path(args.source_uri)
        if not local_csv.is_absolute():
            local_csv = PROJECT_ROOT / local_csv
        if not local_csv.exists():
            print(f"❌ Local file not found: {local_csv}", file=sys.stderr)
            sys.exit(1)
        source_file = local_csv.name
        print(f"📂 Using local file: {local_csv}")
    else:
        bucket = get_bucket()
        if bucket is None:
            print("❌ Cannot run parser without a configured GCS bucket.", file=sys.stderr)
            sys.exit(1)

        blob_name = resolve_blob_name(bucket, args.source_uri)

        local_csv = EXPORTS_STAGING / Path(blob_name).name
        local_csv.parent.mkdir(parents=True, exist_ok=True)
        bucket.blob(blob_name).download_to_filename(str(local_csv))
        print(f"⬇️  Downloaded to {local_csv}")
        source_file = blob_name

    dfs = ibkr.parse_and_clean(local_csv, source_file=source_file)

    date_tag = _extract_date_tag(source_file)

    for table, df in dfs.items():
        if df.empty:
            continue
        parquet_path = EXPORTS_STAGING / f"{table}.parquet"
        df.to_parquet(str(parquet_path), engine="pyarrow", index=False)
        print(f"  📊 {table}: {len(df)} rows → {parquet_path.name}")

        # Upload to GCS if bucket is available
        if not is_local:
            destination = f"processed/bq_raw/{SOURCE}/{table}_{date_tag}.parquet"
            upload_file_to_gcs(bucket, parquet_path, destination)
        else:
            # Try to upload even for local files if GCS is configured
            bucket = get_bucket()
            if bucket is not None:
                destination = f"processed/bq_raw/{SOURCE}/{table}_{date_tag}.parquet"
                upload_file_to_gcs(bucket, parquet_path, destination)
            else:
                print(f"  ⚠️  GCS not configured, keeping parquet locally: {parquet_path}")

        if parquet_path.exists():
            parquet_path.unlink()

    if not is_local:
        local_csv.unlink()
    print("🧹 Cleaned up local staging files")


if __name__ == "__main__":
    main()