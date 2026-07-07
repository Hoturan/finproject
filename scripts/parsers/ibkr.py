#!/usr/bin/env python3
"""
IBKR Activity Statement parser.

This module provides pure functions that parse an IBKR CSV file and return a
dictionary of cleaned pandas DataFrames keyed by table name. It intentionally
contains **no GCS or BigQuery I/O**; those concerns are handled by callers such
as ``scripts/parse_ibkr_statement.py``.
"""

from __future__ import annotations

import csv
import re
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd


# ---------------------------------------------------------------------------
# Section mapping
# ---------------------------------------------------------------------------
SECTIONS = {
    "Net Asset Value": {"table": "nav", "keep_rows": ["Data"]},
    "Change in Combined NAV": {"table": "nav_change", "keep_rows": ["Data"]},
    "Mark-to-Market Performance Summary": {
        "table": "mtm_performance",
        "keep_rows": ["Data"],
    },
    "Realized & Unrealized Performance Summary": {
        "table": "realized_unrealized",
        "keep_rows": ["Data"],
    },
    "Month & Year to Date Performance Summary": {
        "table": "mtd_ytd_performance",
        "keep_rows": ["Data"],
    },
    "Cash Report": {"table": "cash_report", "keep_rows": ["Data"]},
    "Open Positions": {"table": "open_positions", "keep_rows": ["Data"]},
    "Financial Instrument Information": {"table": "instruments", "keep_rows": ["Data"]},
    "Account Information": {"table": "account_info", "keep_rows": ["Data"]},
     "Base Currency Exchange Rate": {
        "table": "exchange_rates",
        "keep_rows": ["Data"],
    }
}

SKIP_SECTIONS = {
    "Statement",
    "Disclaimer",
    "Codes",
    "Notes/Legal Notes",
}


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------
def _normalise_column(column: str) -> str:
    """Convert a column name to snake_case."""
    return re.sub(r"[^a-z0-9]+", "_", column.lower().strip()).strip("_")


def _to_records(rows: list[list[str]]) -> list[dict[str, Any]]:
    """Turn CSV rows into dict records using the most recent header row."""
    records: list[dict[str, Any]] = []
    current_section: str | None = None
    current_headers: list[str] | None = None

    for row in rows:
        if not row or len(row) < 2:
            continue

        section_name = row[0].strip()
        row_type = row[1].strip() if len(row) > 1 else ""

        if section_name in SKIP_SECTIONS or not section_name:
            continue

        if section_name != current_section:
            current_section = section_name
            current_headers = None

        if row_type == "Header":
            current_headers = [c.strip() for c in row[2:]]
            continue

        if row_type in ("Data", "Total", "Total (All Assets)"):
            if current_headers is None:
                continue
            values = row[2:]
            while values and values[-1].strip() == "":
                values.pop()
            while len(values) < len(current_headers):
                values.append("")
            record = dict(zip(current_headers, values))
            record["_row_type"] = row_type
            record["_section"] = section_name
            records.append(record)

    return records


def _split_records_by_section(records: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Group records by section name."""
    sections: dict[str, list[dict[str, Any]]] = {}
    for record in records:
        sections.setdefault(record["_section"], []).append(record)
    return sections


def _build_dataframes(
    sections: dict[str, list[dict[str, Any]]]
) -> dict[str, pd.DataFrame]:
    """Convert grouped records into cleaned DataFrames keyed by table name."""
    result: dict[str, pd.DataFrame] = {}
    for section_name, records in sections.items():
        if section_name not in SECTIONS:
            continue

        cfg = SECTIONS[section_name]
        df = pd.DataFrame(records)

        if "_row_type" in df.columns:
            df = df[df["_row_type"].isin(cfg["keep_rows"])].copy()
            df.drop(columns=["_row_type", "_section"], inplace=True)
        else:
            df.drop(columns=["_section"], errors="ignore", inplace=True)

        df.columns = [_normalise_column(c) for c in df.columns]
        df = df.loc[:, ~df.columns.duplicated()]
        df.replace("", None, inplace=True)

        result[cfg["table"]] = df

    return result


def parse_ibkr_csv(file_path: str | Path) -> dict[str, pd.DataFrame]:
    """
    Parse an IBKR CSV file into a dictionary of DataFrames keyed by table name.

    Only sections listed in ``SECTIONS`` are returned.
    """
    with open(file_path, "r", encoding="utf-8") as f:
        rows = list(csv.reader(f))

    records = _to_records(rows)
    sections = _split_records_by_section(records)
    return _build_dataframes(sections)


# ---------------------------------------------------------------------------
# Cleaning
# ---------------------------------------------------------------------------
NUMERIC_COLUMNS = {
    "nav": ["prior_total", "current_long", "current_short", "current_total", "change"],
    "open_positions": [
        "quantity",
        "mult",
        "cost_price",
        "cost_basis",
        "close_price",
        "value",
        "unrealized_p_l",
    ],
    "mtm_performance": [
        "prior_quantity",
        "current_quantity",
        "prior_price",
        "current_price",
        "mark_to_market_p_l_position",
        "mark_to_market_p_l_transaction",
        "mark_to_market_p_l_commissions",
        "mark_to_market_p_l_other",
        "mark_to_market_p_l_total",
    ],
    "cash_report": ["total", "securities", "futures", "paxos", "month_to_date", "year_to_date"],
    "nav_change": ["field_value"],
}


def clean_numeric_strings(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """Clean numeric-like string columns in place, keeping them as strings.

    Strips commas and placeholder symbols (``--``) so the values are valid
    numeric strings, but does **not** cast to numeric — the raw layer stores
    everything as strings.
    """
    for col in cols:
        if col not in df.columns:
            continue
        df[col] = (
            df[col]
            .astype(str)
            .str.replace(",", "", regex=False)
            .str.replace("--", "0", regex=False)
            .str.strip()
        )
    return df


def process_dataframes(dfs: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Apply provider-specific string cleaning (no type casting).

    The raw layer stores every column as a string. This function cleans
    numeric-like values (commas, placeholders) but leaves the dtype as string.
    """
    for table, cols in NUMERIC_COLUMNS.items():
        if table not in dfs:
            continue
        if table == "nav_change":
            df = dfs[table]
            if "field_name" in df.columns and "field_value" in df.columns:
                df["field_value"] = (
                    df["field_value"]
                    .astype(str)
                    .str.replace(",", "", regex=False)
                    .str.strip()
                )
            dfs[table] = df
        else:
            dfs[table] = clean_numeric_strings(dfs[table], cols)
    return dfs


# ---------------------------------------------------------------------------
# Metadata
# ---------------------------------------------------------------------------
def extract_statement_date(source_file: str) -> str | None:
    """Extract ``YYYY-MM-DD`` from the source filename or GCS path."""
    basename = Path(source_file).stem
    m = re.search(r".*?_(\d{4})(\d{2})(\d{2})", basename)
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"

    parts = source_file.split("/")
    if len(parts) >= 4 and parts[-3].isdigit() and parts[-2].isdigit():
        return f"{parts[-3]}-{parts[-2]}-01"
    return None


def add_metadata(dfs: dict[str, pd.DataFrame], source_file: str) -> dict[str, pd.DataFrame]:
    """Attach source-file metadata to each table.

    Adds three metadata columns:

    - ``source_file`` — basename of the originating file.
    - ``statement_date`` — date the statement/export was produced.
    - ``transaction_date`` — date of the individual record within the parsed
      data. For IBKR snapshots (open positions, exchange rates) this equals
      the statement date since each row represents the position/rate as of
      that statement date.
    - ``loaded_at`` — UTC timestamp of ingestion.
    """
    basename = Path(source_file).stem
    statement_date = extract_statement_date(source_file)
    loaded_at = datetime.utcnow().isoformat()

    for df in dfs.values():
        df["source_file"] = basename
        df["statement_date"] = statement_date
        df["transaction_date"] = statement_date
        df["loaded_at"] = loaded_at

    return dfs


def stringify_all(dfs: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Cast every column of every DataFrame to string for the raw layer.

    Null/NaN values are converted to empty strings so that BigQuery parquet
    autodetect always sees STRING columns (an all-null column would otherwise
    be inferred as INTEGER).
    """
    for df in dfs.values():
        for col in df.columns:
            df[col] = df[col].astype(str)
            df[col] = df[col].replace({"None": "", "nan": "", "NaT": ""})
    return dfs


def parse_and_clean(file_path: str | Path, source_file: str | None = None) -> dict[str, pd.DataFrame]:
    """High-level helper: parse, clean, add metadata, and stringify in one call.

    The resulting DataFrames have every column typed as string, suitable for
    writing to the raw parquet layer.
    """
    dfs = parse_ibkr_csv(file_path)
    dfs = process_dataframes(dfs)
    dfs = add_metadata(dfs, source_file or str(file_path))
    dfs = stringify_all(dfs)
    return dfs
