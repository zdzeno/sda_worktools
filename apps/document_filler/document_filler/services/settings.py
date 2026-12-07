"""User profile settings (JSON) for field defaults."""

from __future__ import annotations

import json
from pathlib import Path

from document_filler.services.paths import settings_file


def _default_data() -> dict[str, object]:
    return {"version": 1, "field_defaults": {}, "last_output_dir": None}


def load_settings(path: Path | None = None) -> dict[str, object]:
    file = path or settings_file()
    if not file.is_file():
        return _default_data()
    try:
        data = json.loads(file.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return _default_data()
    if not isinstance(data, dict):
        return _default_data()
    if "field_defaults" not in data or not isinstance(data["field_defaults"], dict):
        data["field_defaults"] = {}
    return data


def save_settings(data: dict[str, object], path: Path | None = None) -> None:
    file = path or settings_file()
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def get_field_defaults(path: Path | None = None) -> dict[str, str]:
    data = load_settings(path)
    raw = data.get("field_defaults", {})
    if not isinstance(raw, dict):
        return {}
    return {str(k): str(v) for k, v in raw.items() if v is not None}


def get_last_output_dir(path: Path | None = None) -> Path | None:
    data = load_settings(path)
    raw = data.get("last_output_dir")
    if not raw or not isinstance(raw, str):
        return None
    candidate = Path(raw)
    return candidate if candidate.is_dir() else None


def set_last_output_dir(directory: Path, path: Path | None = None) -> None:
    data = load_settings(path)
    data["last_output_dir"] = str(directory)
    save_settings(data, path)


def update_field_defaults(updates: dict[str, str], path: Path | None = None) -> None:
    if not updates:
        return
    data = load_settings(path)
    defaults = data.get("field_defaults", {})
    if not isinstance(defaults, dict):
        defaults = {}
    for key, value in updates.items():
        defaults[key] = value
    data["field_defaults"] = defaults
    save_settings(data, path)