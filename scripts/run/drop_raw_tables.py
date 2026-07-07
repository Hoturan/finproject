#!/usr/bin/env python3
"""
Drop the finance_raw tables so they are recreated as all-STRING on next load.

The raw layer was previously a mix of DATE, FLOAT64, and STRING columns.
After changing the raw parquet files to be all-STRING, the existing BigQuery
tables must be dropped so the loader can recreate them from the new temp
table schema (CTAS).

Usage:
    python scripts/run/drop_raw_tables.py
    python scripts/run/drop_raw_tables.py --dry-run
"""

import argparse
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


sys.path.insert(0, str(_project_root()))

from google.cloud import bigquery


RAW_TABLES = [
    "ibkr_open_positions_raw",
    "ibkr_exchange_rates_raw",
    "ing_movements_raw",
]


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Drop finance_raw tables so they get recreated as all-STRING."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the tables that would be dropped without actually dropping them.",
    )
    args = parser.parse_args()

    client = bigquery.Client()
    dataset = "finance_raw"

    for table_name in RAW_TABLES:
        table_ref = f"{client.project}.{dataset}.{table_name}"
        try:
            client.get_table(table_ref)
        except Exception:
            print(f"   ⏭️  {table_ref} — does not exist, skipping")
            continue

        if args.dry_run:
            print(f"   🔍 [DRY RUN] Would drop: {table_ref}")
        else:
            client.delete_table(table_ref, not_found_ok=True)
            print(f"   🗑️  Dropped: {table_ref}")

    if not args.dry_run:
        print(
            "\n✅ Raw tables dropped. Re-run the loaders to recreate them "
            "with all-STRING columns:"
            "\n   python scripts/run/load_ibkr_open_positions.py"
            "\n   python scripts/run/load_ibkr_exchange_rates.py"
            "\n   python scripts/run/load_ing_movements.py"
        )
    else:
        print("\n🔍 Dry run complete. Remove --dry-run to actually drop.")


if __name__ == "__main__":
    main()