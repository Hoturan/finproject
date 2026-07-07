#!/usr/bin/env python3
"""
upload_exports.py

Validates files placed in the ``exports/inbox`` directory and uploads them to the
configured GCS bucket under the ``raw/<source>/`` prefix.

Usage:
    python scripts/upload_exports.py
"""

import logging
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

from google.cloud import storage

from scripts.common.config import EXPORTS_ARCHIVED, EXPORTS_INBOX, GCS_BUCKET_NAME
from scripts.common.gcs import get_bucket, upload_file_to_gcs
from scripts.common.logging import setup_logging
from scripts.common.providers import gcs_raw_path, provider_from_filename


def main() -> None:
    setup_logging()

    if not EXPORTS_INBOX.is_dir():
        logging.error(f"Inbox directory not found: {EXPORTS_INBOX}")
        sys.exit(1)

    bucket = get_bucket()
    if bucket is None:
        logging.warning("No GCS bucket configured; upload step will be skipped.")
        # We still validate and archive files so the script is useful locally.

    EXPORTS_ARCHIVED.mkdir(parents=True, exist_ok=True)

    for file_path in EXPORTS_INBOX.iterdir():
        if not file_path.is_file():
            continue

        provider = provider_from_filename(file_path.name)
        if not provider:
            logging.warning(f"Skipping unknown file {file_path.name}")
            continue

        try:
            if bucket is not None:
                destination = gcs_raw_path(provider, file_path)
                upload_file_to_gcs(bucket, file_path, destination)

            archive_path = EXPORTS_ARCHIVED / file_path.name
            file_path.rename(archive_path)
            logging.info(f"Archived {file_path.name} to {archive_path}")
        except Exception as exc:
            logging.error(f"Failed to upload {file_path.name}: {exc}")


if __name__ == "__main__":
    main()