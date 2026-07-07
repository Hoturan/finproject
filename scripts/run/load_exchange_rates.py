#!/usr/bin/env python3
"""
Fetch EUR-based exchange rates from the Frankfurter API and load them into the
raw BigQuery table ``finance_raw.exchange_rates_raw``.

The raw layer stores every column as STRING. The Frankfurter API returns rates
as ``1 EUR = X <currency>``; we invert to ``1 <currency> = Y EUR`` (rate_to_eur).

Usage:
    # Backfill a date range
    python scripts/run/load_exchange_rates.py --start 2026-01-01 --end 2026-07-31

    # Single day (defaults to today)
    python scripts/run/load_exchange_rates.py
"""

import argparse
import sys
from datetime import datetime, date
from pathlib import Path

import pandas as pd
import requests


def _project_root() -> Path:
    """Locate the repo root by walking up until ``.env`` is found."""
    current = Path(__file__).resolve().parent
    while current != current.parent:
        if (current / ".env").exists():
            return current
        current = current.parent
    return Path(__file__).resolve().parent.parent.parent


sys.path.insert(0, str(_project_root()))

from google.cloud import bigquery

from scripts.loaders.bigquery import run_loader


def fetch_rates(start_date: str, end_date: str) -> pd.DataFrame:
    """
    Fetch EUR-based exchange rates from Frankfurter API v2.

    The API returns a flat list of ``{date, base, quote, rate}`` objects where
    ``rate`` means ``1 EUR = X <quote currency>``.
    We invert to: ``1 <currency> = Y EUR`` (rate_to_eur).

    Returns a DataFrame with all-STRING columns:
    rate_date, currency, rate_to_eur, source_file, statement_date,
    transaction_date, loaded_at
    """
    url = f"https://api.frankfurter.dev/v2/rates?from={start_date}&to={end_date}"
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    rows = []
    for entry in data:
        date_str = entry["date"]
        currency = entry["quote"].upper().strip()
        rate = float(entry["rate"])
        if currency == "EUR":
            rate_to_eur = 1.0  # 1 EUR = 1 EUR
        else:
            rate_to_eur = 1.0 / rate  # invert: 1 <currency> = rate_to_eur EUR
        rows.append(
            {
                "rate_date": date_str,
                "currency": currency,
                "rate_to_eur": str(rate_to_eur),  # keep as string for raw layer
            }
        )

    if not rows:
        return pd.DataFrame(columns=["rate_date", "currency", "rate_to_eur"])

    df = pd.DataFrame(rows)
    # Add metadata columns for consistency with the raw layer convention
    df["source_file"] = f"frankfurter_{start_date}_{end_date}"
    df["statement_date"] = datetime.utcnow().strftime("%Y-%m-%d")
    df["transaction_date"] = df["rate_date"]  # the date of each rate record
    df["loaded_at"] = datetime.utcnow().isoformat()

    # Cast every column to string (raw layer is all-STRING)
    for col in df.columns:
        df[col] = df[col].astype(str)
        df[col] = df[col].replace({"None": "", "nan": "", "NaT": ""})

    return df


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Fetch exchange rates from Frankfurter API and load into BigQuery raw table."
    )
    parser.add_argument(
        "--start",
        default=None,
        help="Start date (YYYY-MM-DD). Defaults to 30 days before --end.",
    )
    parser.add_argument(
        "--end",
        default=None,
        help="End date (YYYY-MM-DD). Defaults to today.",
    )
    args = parser.parse_args()

    end_date = args.end or date.today().strftime("%Y-%m-%d")
    if args.start:
        start_date = args.start
    else:
        from datetime import timedelta

        start_date = (date.today() - timedelta(days=30)).strftime("%Y-%m-%d")

    print(f"Fetching exchange rates from Frankfurter API ({start_date} → {end_date})…")
    df = fetch_rates(start_date, end_date)

    if df.empty:
        print("⬜ No rates returned — nothing to load.")
        return

    print(f"   Fetched {len(df)} rate rows")

    # Write to a local parquet file, upload to GCS, and merge via run_loader
    from scripts.common.config import EXPORTS_STAGING

    parquet_path = EXPORTS_STAGING / f"exchange_rates_{start_date}_{end_date}.parquet"
    EXPORTS_STAGING.mkdir(parents=True, exist_ok=True)
    df.to_parquet(str(parquet_path), engine="pyarrow", index=False)

    # Upload to GCS — delete old parquet files first to avoid duplicate
    # source rows in the MERGE (overlapping date ranges would cause
    # "must match at most one source row for each target row" errors).
    from scripts.common.config import BUCKET_NAME
    from scripts.common.gcs import get_bucket, upload_file_to_gcs

    bucket = get_bucket()
    if bucket is None:
        print("⚠️  GCS not configured — cannot load to BigQuery.")
        return

    # Delete old exchange rate parquet files
    prefix = "processed/bq_raw/exchange_rates/"
    for blob in bucket.list_blobs(prefix=prefix):
        if blob.name.endswith(".parquet"):
            print(f"   Deleting old: gs://{bucket.name}/{blob.name}")
            blob.delete()

    gcs_path = f"processed/bq_raw/exchange_rates/exchange_rates_{start_date}_{end_date}.parquet"
    upload_file_to_gcs(bucket, parquet_path, gcs_path)
    parquet_path.unlink()

    # Use the generic MERGE loader
    client = bigquery.Client()
    gcs_uri = f"gs://{BUCKET_NAME}/processed/bq_raw/exchange_rates/exchange_rates_*.parquet"
    main_table = f"{client.project}.finance_raw.exchange_rates_raw"
    temp_table = f"{client.project}.finance_raw.exchange_rates_temp"

    run_loader(
        client,
        gcs_uri,
        main_table,
        temp_table,
        key_columns=["currency", "transaction_date"],
        verify_date_column="transaction_date",
        verify_distinct_columns=["currency"],
    )


if __name__ == "__main__":
    main()