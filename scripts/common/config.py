#!/usr/bin/env python3
"""
Shared configuration helpers.

Loads environment variables from the project `.env` file and exposes
commonly used paths and constants.
"""

import os
from pathlib import Path

from dotenv import load_dotenv


def _project_root() -> Path:
    """Return the repository root directory."""
    # This file is at scripts/common/config.py
    return Path(__file__).resolve().parent.parent.parent


PROJECT_ROOT = _project_root()

# Load .env once when this module is imported.
load_dotenv(PROJECT_ROOT / ".env")


# ---------------------------------------------------------------------------
# GCS / BigQuery settings
# ---------------------------------------------------------------------------
GCS_BUCKET_NAME: str | None = os.getenv("GCS_BUCKET_NAME")
BUCKET_NAME = GCS_BUCKET_NAME  # convenience alias used by older scripts
GCS_PROJECT_ID: str | None = os.getenv("GCS_PROJECT_ID")


# ---------------------------------------------------------------------------
# Local file-system paths
# ---------------------------------------------------------------------------
RAW_DATA_PATH: Path = Path(os.getenv("RAW_DATA_PATH", PROJECT_ROOT / "data" / "raw"))
EXPORTS_INBOX: Path = Path(os.getenv("EXPORTS_INBOX_PATH", PROJECT_ROOT / "exports" / "inbox"))
EXPORTS_ARCHIVED: Path = Path(
    os.getenv("EXPORTS_ARCHIVED_PATH", PROJECT_ROOT / "exports" / "archived")
)
EXPORTS_STAGING: Path = PROJECT_ROOT / "exports" / "staging"


# ---------------------------------------------------------------------------
# Provider metadata
# ---------------------------------------------------------------------------
SUPPORTED_PROVIDERS: tuple[str, ...] = ("ing", "ibkr", "revolut", "finpension", "mapfre")
