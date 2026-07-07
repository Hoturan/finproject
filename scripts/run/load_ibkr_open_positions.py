#!/usr/bin/env python3
"""
IBKR Open Positions loader.

Loads processed Parquet files from GCS into the raw BigQuery table using the
generic MERGE loader configured for the IBKR open-positions schema.
"""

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

from google.cloud import bigquery

from scripts.common.config import BUCKET_NAME
from scripts.loaders.bigquery import run_loader


def main() -> None:
    client = bigquery.Client()
    bucket = BUCKET_NAME
    if not bucket:
        raise RuntimeError("BUCKET_NAME is not set. Configure GCS_BUCKET_NAME in your .env file.")

    gcs_uri = f"gs://{bucket}/processed/bq_raw/ibkr/open_positions_*.parquet"
    main_table = f"{client.project}.finance_raw.ibkr_open_positions_raw"
    temp_table = f"{client.project}.finance_raw.ibkr_open_positions_temp"

    # Raw layer stores every column as STRING, so no date/datetime/numeric
    # column casts are needed during the MERGE. Merge on transaction_date
    # (the date of the individual record) instead of statement_date.
    run_loader(
        client,
        gcs_uri,
        main_table,
        temp_table,
        key_columns=["symbol", "transaction_date"],
        verify_date_column="transaction_date",
        verify_distinct_columns=["symbol"],
    )


if __name__ == "__main__":
    main()