#!/usr/bin/env python3
"""
Generic BigQuery MERGE loader.

This module is provider-agnostic and handles:

1. Loading Parquet files from GCS into a temporary BigQuery table.
2. Merging the temporary table into a destination (raw) table using a
   configurable set of primary-key columns.
3. Dropping the temporary table.
4. Printing a verification summary.
"""

from __future__ import annotations

from typing import Iterable

from google.cloud import bigquery


def load_to_temp(client: bigquery.Client, gcs_uri: str, temp_table: str) -> int:
    """Load Parquet files from GCS into a temporary staging table."""
    job_config = bigquery.LoadJobConfig(
        source_format=bigquery.SourceFormat.PARQUET,
        autodetect=True,
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
    )
    load_job = client.load_table_from_uri(gcs_uri, temp_table, job_config=job_config)
    load_job.result()

    temp = client.get_table(temp_table)
    print(f"   Temp table loaded: {temp.num_rows} rows")
    return temp.num_rows


def _build_on_clause(
    key_columns: list[str],
    date_columns: list[str] | None = None,
    datetime_columns: list[str] | None = None,
    numeric_columns: list[str] | None = None,
) -> str:
    """Build the MERGE ON expression from key columns with optional casts.

    Key columns that are also listed in ``date_columns`` / ``datetime_columns``
    are cast on the source side so the comparison types match the destination.
    ``numeric_columns`` ensures NULL-safe comparison for numeric keys.
    """
    date_columns = date_columns or []
    datetime_columns = datetime_columns or []
    numeric_columns = numeric_columns or []
    parts: list[str] = []
    for col in key_columns:
        if col in date_columns:
            # Use IFNULL for NULL-safe DATE comparison
            parts.append(f"IFNULL(t.{col}, DATE('1900-01-01')) = IFNULL(DATE(s.{col}), DATE('1900-01-01'))")
        elif col in datetime_columns:
            parts.append(f"IFNULL(t.{col}, DATETIME('1900-01-01 00:00:00')) = IFNULL(CAST(s.{col} AS DATETIME), DATETIME('1900-01-01 00:00:00'))")
        elif col in numeric_columns:
            parts.append(f"IFNULL(t.{col}, 0) = IFNULL(s.{col}, 0)")
        else:
            # Use IFNULL for NULL-safe string comparison
            parts.append(f"IFNULL(t.{col}, '') = IFNULL(s.{col}, '')")
    return " AND ".join(parts)


def _build_column_expression(
    col: str,
    date_columns: list[str] | None = None,
    datetime_columns: list[str] | None = None,
) -> str:
    """Return the right-hand side for a single column (with casts if needed)."""
    if datetime_columns and col in datetime_columns:
        return f"CAST(s.{col} AS DATETIME)"
    if date_columns and col in date_columns:
        return f"DATE(s.{col})"
    return f"s.{col}"


def _table_exists(client: bigquery.Client, table_ref: str) -> bool:
    """Check whether a BigQuery table exists."""
    try:
        client.get_table(table_ref)
        return True
    except Exception:
        return False


def create_table_from_temp(
    client: bigquery.Client,
    main_table: str,
    temp_table: str,
) -> None:
    """Create the destination table as a CTAS from the temp table.

    Used when the raw table does not yet exist (e.g. first load or after a
    schema change that requires recreation). The new table inherits the
    temp table's schema — all STRING columns when the raw layer is all-string.
    """
    create_sql = f"""
    CREATE TABLE `{main_table}`
    AS SELECT * FROM `{temp_table}`
    """
    job = client.query(create_sql)
    job.result()
    print(f"   ✅ Created `{main_table}` from temp schema ({client.get_table(temp_table).num_rows} rows)")


def merge_into_main(
    client: bigquery.Client,
    main_table: str,
    temp_table: str,
    *,
    key_columns: list[str] | None = None,
    columns: list[str] | None = None,
    date_columns: list[str] | None = None,
    datetime_columns: list[str] | None = None,
    numeric_columns: list[str] | None = None,
) -> None:
    """
    MERGE the temporary staging table into the destination table.

    If the destination table does not exist, it is created from the temp
    table schema (CTAS) instead of running a MERGE.

    Parameters
    ----------
    key_columns:
        Primary-key columns for the ON clause. Defaults to ["symbol"].
    columns:
        Columns to copy from the staging table. If omitted, all non-key
        columns from the temporary table schema are used.
    date_columns:
        Columns stored as strings that should be cast to DATE.
    datetime_columns:
        Columns stored as strings that should be cast to DATETIME.
    numeric_columns:
        Key columns that are numeric, ensuring NULL-safe comparison with 0.
    """
    key_columns = key_columns or ["symbol"]

    # If the main table doesn't exist yet, create it from the temp table
    if not _table_exists(client, main_table):
        create_table_from_temp(client, main_table, temp_table)
        return

    temp_schema = client.get_table(temp_table).schema
    temp_cols = [field.name for field in temp_schema]

    if columns is None:
        columns = [c for c in temp_cols if c not in key_columns]

    on_expr = _build_on_clause(key_columns, date_columns, datetime_columns, numeric_columns)
    set_clause = ",\n            ".join(
        f"t.{col} = {_build_column_expression(col, date_columns, datetime_columns)}"
        for col in columns
    )
    # For INSERT, include ALL columns (key + non-key) so key columns don't default to NULL
    all_cols = key_columns + columns
    insert_cols = ", ".join(all_cols)
    values_clause = ", ".join(
        _build_column_expression(col, date_columns, datetime_columns) for col in all_cols
    )

    merge_sql = f"""
    MERGE `{main_table}` t
    USING `{temp_table}` s
    ON {on_expr}
    WHEN MATCHED THEN
        UPDATE SET
            {set_clause}
    WHEN NOT MATCHED THEN
        INSERT ({insert_cols})
        VALUES ({values_clause})
    """
    merge_job = client.query(merge_sql)
    merge_job.result()
    print("   ✅ Merge complete")


def cleanup_temp(client: bigquery.Client, temp_table: str) -> None:
    """Delete the temporary staging table, ignoring if it does not exist."""
    client.delete_table(temp_table, not_found_ok=True)
    print("🗑️  Temp table deleted")


def verify_table(
    client: bigquery.Client,
    main_table: str,
    date_column: str = "statement_date",
    distinct_columns: Iterable[str] | None = None,
) -> None:
    """
    Print a row-count summary grouped by ``date_column``.

    ``distinct_columns`` is a convenience for IBKR-like raw tables where the
    number of distinct symbols per statement date is useful.
    """
    distinct_columns = list(distinct_columns or [])
    select_parts = [f"{date_column}", "COUNT(*) AS total_rows"]
    for col in distinct_columns:
        select_parts.append(f"COUNT(DISTINCT {col}) AS {col}_count")

    group_cols = ", ".join(select_parts[:-1])  # all but the aggregate alias
    verification_query = f"""
    SELECT {", ".join(select_parts)}
    FROM `{main_table}`
    GROUP BY {date_column}
    ORDER BY {date_column}
    """
    results = client.query(verification_query).result()
    print(f"\n📊 Verification — rows grouped by {date_column}:")
    for row in results:
        msg = f"   {getattr(row, date_column)}  →  {row.total_rows} rows"
        for col in distinct_columns:
            msg += f", {getattr(row, f'{col}_count')} distinct {col}"
        print(msg)


def run_loader(
    client: bigquery.Client,
    gcs_uri: str,
    main_table: str,
    temp_table: str,
    *,
    key_columns: list[str] | None = None,
    columns: list[str] | None = None,
    date_columns: list[str] | None = None,
    datetime_columns: list[str] | None = None,
    numeric_columns: list[str] | None = None,
    verify_date_column: str = "statement_date",
    verify_distinct_columns: Iterable[str] | None = None,
) -> None:
    """
    Execute the full load-merge-verify workflow.

    See ``merge_into_main`` for details on the configurable parameters.
    """
    row_count = load_to_temp(client, gcs_uri, temp_table)
    if row_count == 0:
        print("⬜ No data found — nothing to load.")
        cleanup_temp(client, temp_table)
        return

    merge_into_main(
        client,
        main_table,
        temp_table,
        key_columns=key_columns,
        columns=columns,
        date_columns=date_columns,
        datetime_columns=datetime_columns,
        numeric_columns=numeric_columns,
    )
    cleanup_temp(client, temp_table)
    verify_table(
        client,
        main_table,
        date_column=verify_date_column,
        distinct_columns=verify_distinct_columns,
    )