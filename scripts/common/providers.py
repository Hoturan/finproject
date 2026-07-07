#!/usr/bin/env python3
"""Provider constants and filename helpers used across scripts."""

import re
from datetime import datetime, timezone
from pathlib import Path

# Filename prefixes that identify each provider. Order matters: more specific
# prefixes should appear before shorter ones (e.g. ``ing_movements_`` before ``ing_``).
PROVIDER_PREFIXES: tuple[str, ...] = (
    "ing_movements_",
    "ing_",
    "ibkr_",
    "revolut_",
    "finpension_",
    "mapfre_",
)

SUPPORTED_PROVIDERS: tuple[str, ...] = ("ing", "ibkr", "revolut", "finpension", "mapfre")


def provider_from_filename(filename: str) -> str:
    """
    Return the provider prefix based on the filename stem.

    ING exports may use names like ``ing_movements_YYYYMMDD.xls``; this still
    resolves to the ``ing`` provider.
    """
    lowered = filename.lower()
    if lowered.startswith("ing_movements_"):
        return "ing"
    for provider in SUPPORTED_PROVIDERS:
        if lowered.startswith(f"{provider}_"):
            return provider
    return ""


def extract_date_from_filename(filename: str) -> tuple[str, str, str] | None:
    """
    Extract (year, month, day) from a filename.

    Supports both ``YYYYMMDD`` and ``DDMMYYYY`` patterns when preceded by an
    underscore. ``DDMMYYYY`` is inferred when the day component is a valid day
    of the month but the year component is not.
    """
    match = re.search(r"_(\d{4})(\d{2})(\d{2})", filename)
    if not match:
        return None

    a, b, c = match.group(1), match.group(2), match.group(3)
    # Heuristic: if the first group looks like a year (>= 2000), use YYYYMMDD.
    if int(a) >= 2000:
        return a, b, c

    # Otherwise assume DDMMYYYY.
    return c, b, a


def fallback_today_parts() -> tuple[str, str, str]:
    """Return current UTC date parts as (year, month, day)."""
    now = datetime.now(timezone.utc)
    return now.strftime("%Y"), now.strftime("%m"), now.strftime("%d")


def gcs_raw_path(provider: str, local_path: Path) -> str:
    """Return the GCS object path under ``raw/<provider>/<year>/<month>/``."""
    date_parts = extract_date_from_filename(local_path.name) or fallback_today_parts()
    year, month, _ = date_parts
    return f"raw/{provider}/{year}/{month}/{local_path.name}"
