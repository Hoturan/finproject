#!/usr/bin/env python3
"""Thin helpers for Google Cloud Storage operations used by scripts."""

import logging
from pathlib import Path

from google.cloud import storage

from scripts.common.config import GCS_BUCKET_NAME


def get_bucket(client: storage.Client | None = None) -> storage.Bucket | None:
    """Return a GCS bucket instance, or None if not configured."""
    if not GCS_BUCKET_NAME:
        logging.warning("GCS_BUCKET_NAME is not set; uploads will be skipped.")
        return None

    try:
        client = client or storage.Client()
        return client.bucket(GCS_BUCKET_NAME)
    except Exception as exc:  # pragma: no cover - depends on ADC availability
        logging.warning(f"GCS client initialization failed: {exc}. Uploads will be skipped.")
        return None


def upload_file_to_gcs(bucket: storage.Bucket, local_path: Path, destination: str) -> str:
    """Upload a local file to a GCS path and return the gs:// URI."""
    blob = bucket.blob(destination)
    blob.upload_from_filename(str(local_path))
    uri = f"gs://{bucket.name}/{destination}"
    logging.info(f"Uploaded {local_path} → {uri}")
    return uri
