#!/usr/bin/env python3
"""
Template loader script for a new parquet source.

Copy this file, rename it (e.g. ``load_revolut_transactions.py``), and replace the
placeholder values with the appropriate GCS path and BigQuery table names.

The script uses the generic parquet loader defined in
``scripts/loaders/bigquery.py``.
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

    # -------------------------------------------------------------
    # ✏️  UPDATE THE VARIABLES BELOW FOR YOUR specific source
    # -------------------------------------------------------------
    source = "<your_source>"
    table_name = "<your_source>_raw"

    gcs_uri = f"gs://{bucket}/processed/bq_raw/{source}/*.parquet"
    main_table = f"{client.project}.finance_raw.{table_name}"
    temp_table = f"{client.project}.finance_raw.{table_name}_temp"
    # -------------------------------------------------------------

    run_loader(client, gcs_uri, main_table, temp_table)


if __name__ == "__main__":
    main()