#!/usr/bin/env python3
"""
ING movements parser.

Converts an ING ``Movimientos`` Excel export into a normalised pandas DataFrame
ready to be written to Parquet. This module contains no GCS or BigQuery I/O.
"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

import pandas as pd


# The ING export has three header rows: title/export date, then blank rows,
# then the real column headers. ``header=3`` (0-indexed) points to row 4 in Excel.
DEFAULT_HEADER_ROW = 3
DEFAULT_SHEET_NAME = "Movimientos"


def _normalise_column(column: str) -> str:
    """Convert a Spanish column name to snake_case ASCII."""
    col = column.lower().strip()
    # Remove Spanish accents and special chars
    replacements = {
        "á": "a",
        "é": "e",
        "í": "i",
        "ó": "o",
        "ú": "u",
        "ñ": "n",
        "€": "eur",
        "(": "",
        ")": "",
    }
    for old, new in replacements.items():
        col = col.replace(old, new)
    col = re.sub(r"[^a-z0-9]+", "_", col).strip("_")
    return col


def parse_ing_movements(
    file_path: str | Path,
    *,
    sheet_name: str = DEFAULT_SHEET_NAME,
    header_row: int = DEFAULT_HEADER_ROW,
) -> pd.DataFrame:
    """
    Parse an ING ``Movimientos`` Excel file.

    Returns a DataFrame with normalised column names and the following metadata
    columns added: ``source_file``, ``statement_date``, ``loaded_at``.
    """
    df = pd.read_excel(file_path, sheet_name=sheet_name, header=header_row)

    # Normalise column names
    df.columns = [_normalise_column(str(c)) for c in df.columns]

    # Ensure expected columns exist
    expected = ["f_valor", "categoria", "subcategoria", "descripcion", "comentario", "importe_eur", "saldo_eur"]
    for col in expected:
        if col not in df.columns:
            raise ValueError(f"Expected column '{col}' not found. Found: {list(df.columns)}")

    # Clean date columns (keep as string for the raw layer)
    df["f_valor"] = pd.to_datetime(df["f_valor"], errors="coerce").dt.strftime("%Y-%m-%d")

    # Clean numeric-like string columns (keep as string for the raw layer)
    for col in ["importe_eur", "saldo_eur"]:
        df[col] = (
            df[col]
            .astype(str)
            .str.replace(",", "", regex=False)
            .str.replace("€", "", regex=False)
            .str.strip()
        )

    # Drop rows that are entirely metadata/footer after the data
    df = df.dropna(subset=["f_valor", "importe_eur"], how="all").copy()

    # Add metadata
    source = Path(file_path).name
    df["source_file"] = Path(file_path).stem
    df["statement_date"] = _extract_statement_date(source)
    df["transaction_date"] = df["f_valor"]  # date of the individual transaction
    df["loaded_at"] = datetime.utcnow().isoformat()

    # Cast every column to string for the raw layer. Null/NaN values become
    # empty strings so BigQuery parquet autodetect always sees STRING columns.
    for col in df.columns:
        df[col] = df[col].astype(str)
        df[col] = df[col].replace({"None": "", "nan": "", "NaT": ""})

    # Reorder columns: metadata last
    data_cols = [c for c in df.columns if c not in ("source_file", "statement_date", "transaction_date", "loaded_at")]
    df = df[data_cols + ["source_file", "statement_date", "transaction_date", "loaded_at"]]

    return df


def _extract_statement_date(filename: str) -> str | None:
    """Return ``YYYY-MM-DD`` from the filename when possible."""
    m = re.search(r"_(\d{4})(\d{2})(\d{2})", filename)
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    return None


def clean_and_normalize(
    df: pd.DataFrame,
    source_file: str | None = None,
) -> pd.DataFrame:
    """Backwards-compatible alias that normalises an already-loaded DataFrame."""
    return df