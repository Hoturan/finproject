#!/usr/bin/env python3
"""
Backwards-compatible shim around the new ``scripts.loaders.bigquery`` package.

Existing scripts that do ``import generic_parquet_loader as loader`` will continue
to work. New code should import from ``scripts.loaders.bigquery`` directly.
"""

from __future__ import annotations

import sys
from pathlib import Path


def _project_root() -> Path:
    """Locate the repo root by walking up until ``.env`` is found."""
    current = Path(__file__).resolve().parent
    while current != current.parent:
        if (current / ".env").exists():
            return current
        current = current.parent
    return Path(__file__).resolve().parent.parent


# Ensure project root is on sys.path so `scripts.*` imports work when running
# the script directly from any subdirectory depth.
sys.path.insert(0, str(_project_root()))

from scripts.loaders.bigquery import (
    cleanup_temp as _cleanup,
    load_to_temp,
    merge_into_main,
    run_loader,
)


def _verify(client, main_table: str) -> None:
    """Legacy verification grouped by transaction_date with symbol distinct count."""
    from scripts.loaders.bigquery import verify_table

    verify_table(client, main_table, date_column="transaction_date", distinct_columns=["symbol"])


__all__ = [
    "cleanup_temp",
    "load_to_temp",
    "merge_into_main",
    "run_loader",
]

# Keep the old private names available for older callers
cleanup_temp = _cleanup
run_loader = run_loader


def main() -> None:
    """Proxy to the new CLI entry point."""
    from scripts.loaders.cli import main as _cli_main

    _cli_main()


if __name__ == "__main__":
    main()