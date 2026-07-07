#!/usr/bin/env python3
"""CLI entry point for the generic BigQuery parquet loader."""

import argparse

from google.cloud import bigquery

from scripts.loaders.bigquery import run_loader


def _split(value: str | None) -> list[str] | None:
    return [item.strip() for item in value.split(",") if item.strip()] if value else None


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generic Parquet loader for BigQuery (MERGE strategy)."
    )
    parser.add_argument(
        "--gcs_uri",
        required=True,
        help="GCS URI (can include wildcards) pointing to the Parquet file(s) to load.",
    )
    parser.add_argument(
        "--main_table",
        required=True,
        help="Fully-qualified destination table (e.g. PROJECT.DATASET.TABLE_RAW).",
    )
    parser.add_argument(
        "--temp_table",
        required=True,
        help="Fully-qualified temporary staging table (e.g. PROJECT.DATASET.TABLE_TEMP).",
    )
    parser.add_argument(
        "--key_columns",
        help="Comma-separated primary-key columns for the MERGE ON clause (default: symbol).",
    )
    parser.add_argument(
        "--columns",
        help="Comma-separated columns to copy. Defaults to all non-key columns.",
    )
    parser.add_argument(
        "--date_columns",
        help="Comma-separated columns to cast to DATE.",
    )
    parser.add_argument(
        "--datetime_columns",
        help="Comma-separated columns to cast to DATETIME.",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    client = bigquery.Client()
    run_loader(
        client,
        args.gcs_uri,
        args.main_table,
        args.temp_table,
        key_columns=_split(args.key_columns),
        columns=_split(args.columns),
        date_columns=_split(args.date_columns),
        datetime_columns=_split(args.datetime_columns),
    )


if __name__ == "__main__":
    main()
