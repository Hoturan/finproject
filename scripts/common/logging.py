#!/usr/bin/env python3
"""Centralised logging configuration for the script suite."""

import logging


def setup_logging(level: int = logging.INFO) -> None:
    """Configure a consistent logging format for all scripts."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
