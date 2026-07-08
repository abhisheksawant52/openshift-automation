"""Centralized logging configuration for openshift-automation."""

from __future__ import annotations

import logging
import os

_LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"
_DATE_FORMAT = "%Y-%m-%dT%H:%M:%S%z"


def configure_logging(level: str | None = None) -> None:
    """Configure the root logger for CLI and library use.

    Args:
        level: Logging level name (e.g. ``"DEBUG"``, ``"INFO"``). Falls back
            to the ``OCAUTO_LOG_LEVEL`` environment variable and then to
            ``"INFO"`` if neither is provided.
    """
    resolved_level = level or os.environ.get("OCAUTO_LOG_LEVEL", "INFO")
    logging.basicConfig(
        level=resolved_level.upper(),
        format=_LOG_FORMAT,
        datefmt=_DATE_FORMAT,
    )


def get_logger(name: str) -> logging.Logger:
    """Return a module-level logger namespaced under ``openshift_automation``."""
    return logging.getLogger(name)
