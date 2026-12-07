"""Filesystem paths for bundled templates and user data."""

from __future__ import annotations

import os
import sys
from pathlib import Path


def app_data_dir() -> Path:
    """Per-user config/data directory (no admin rights required)."""
    if sys.platform == "win32":
        base = os.environ.get("APPDATA")
        root = Path(base) if base else Path.home() / "AppData" / "Roaming"
    elif sys.platform == "darwin":
        root = Path.home() / "Library" / "Application Support"
    else:
        root = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return root / "sda-document-filler"


def settings_file() -> Path:
    return app_data_dir() / "settings.json"


def templates_root() -> Path:
    """`apps/document_filler/templates` next to the installed package."""
    package_dir = Path(__file__).resolve().parents[2]
    return package_dir / "templates"


def pv_templates_root() -> Path:
    return templates_root() / "pv"


def default_output_dir() -> Path:
    """User Documents folder when available."""
    documents = Path.home() / "Documents"
    if documents.is_dir():
        return documents
    return Path.home()