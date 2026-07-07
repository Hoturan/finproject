#!/usr/bin/env python3
"""
Parse an ING movements Excel file and upload the resulting Parquet file.

Usage:
    python scripts/parse_ing_statement.py --source path/to/ing_movements_YYYYMMDD.xls
"""

import argparse
import logging
import sys
from pathlib import Path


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

from scripts.common.config import BUCKET_NAME, EXPORTS_STAGING
from scripts.common.gcs import get_bucket, upload_file_to_gcs
from scripts.common.logging import setup_logging
from scripts.common.providers import extract_date_from_filename
from scripts.parsers import ing


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Parse an ING movements XLS file and upload the Parquet to GCS."
    )
    parser.add_argument(
        "--source",
        required=True,
        help="Path to the local ING movements XLS file.",
    )
    return parser.parse_args()


def main() -> None:
    setup_logging(logging.INFO)
    args = parse_args()

    source_path = Path(args.source)
    if not source_path.is_file():
        logging.error(f"Source file not found: {source_path}")
        sys.exit(1)

    logging.info(f"Parsing ING movements from {source_path}")
    df = ing.parse_ing_movements(source_path)
    logging.info(f"Parsed {len(df)} rows")

    parquet_path = EXPORTS_STAGING / f"{source_path.stem}.parquet"
    EXPORTS_STAGING.mkdir(parents=True, exist_ok=True)
    df.to_parquet(parquet_path, engine="pyarrow", index=False)
    logging.info(f"Written Parquet: {parquet_path}")

    bucket = get_bucket()
    if bucket is None:
        logging.warning("GCS bucket not configured; Parquet remains local.")
        return

    date_parts = extract_date_from_filename(source_path.name)
    if date_parts:
        year, month, day = date_parts
        date_tag = f"{year}{month}{day}"
    else:
        date_tag = "00000000"
    destination = f"processed/bq_raw/ing/movements_{date_tag}.parquet"
    upload_file_to_gcs(bucket, parquet_path, destination)

    parquet_path.unlink()
    logging.info("Cleaned up local Parquet")


if __name__ == "__main__":
    main()