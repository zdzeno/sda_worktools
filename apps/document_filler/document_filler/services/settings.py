"""User profile settings (JSON) for field defaults and responsibles."""

from __future__ import annotations

import json
import uuid
from copy import deepcopy
from pathlib import Path

from document_filler.models import Responsible
from document_filler.services.paths import settings_file

_settings_cache: tuple[Path, dict[str, object]] | None = None


def _default_data() -> dict[str, object]:
    return {
        "version": 1,
        "field_defaults": {},
        "last_output_dir": None,
        "responsibles": [],
    }


def _normalize_responsible_entry(entry: object) -> Responsible | None:
    if not isinstance(entry, dict):
        return None
    raw_id = entry.get("id")
    person_id = str(raw_id).strip() if raw_id else uuid.uuid4().hex
    prenume = str(entry.get("prenume", "") or "").strip()
    nume = str(entry.get("nume", "") or "").strip()
    functie = str(entry.get("functie", entry.get("funcție", "")) or "").strip()
    if not (prenume or nume or functie):
        return None
    return Responsible(id=person_id, prenume=prenume, nume=nume, functie=functie)


def _normalize_settings(data: dict[str, object]) -> dict[str, object]:
    if "field_defaults" not in data or not isinstance(data["field_defaults"], dict):
        data["field_defaults"] = {}
    if "responsibles" not in data or not isinstance(data["responsibles"], list):
        data["responsibles"] = []
    else:
        normalized: list[dict[str, str]] = []
        for entry in data["responsibles"]:
            person = _normalize_responsible_entry(entry)
            if person is not None:
                normalized.append(
                    {
                        "id": person.id,
                        "prenume": person.prenume,
                        "nume": person.nume,
                        "functie": person.functie,
                    }
                )
        data["responsibles"] = normalized
    return data


def _invalidate_cache() -> None:
    global _settings_cache
    _settings_cache = None


def load_settings(path: Path | None = None, *, use_cache: bool = True) -> dict[str, object]:
    file = path or settings_file()
    global _settings_cache
    if use_cache and _settings_cache is not None and _settings_cache[0] == file:
        return deepcopy(_settings_cache[1])

    if not file.is_file():
        data = _default_data()
    else:
        try:
            raw = json.loads(file.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            raw = _default_data()
        if not isinstance(raw, dict):
            data = _default_data()
        else:
            data = _normalize_settings(raw)

    if use_cache and path is None:
        _settings_cache = (file, deepcopy(data))
    return data


def save_settings(data: dict[str, object], path: Path | None = None) -> None:
    file = path or settings_file()
    file.parent.mkdir(parents=True, exist_ok=True)
    normalized = _normalize_settings(dict(data))
    file.write_text(
        json.dumps(normalized, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    _invalidate_cache()
    if path is None:
        global _settings_cache
        _settings_cache = (file, deepcopy(normalized))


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


def get_responsibles(path: Path | None = None) -> tuple[Responsible, ...]:
    data = load_settings(path)
    raw = data.get("responsibles", [])
    if not isinstance(raw, list):
        return ()
    people: list[Responsible] = []
    for entry in raw:
        person = _normalize_responsible_entry(entry)
        if person is not None:
            people.append(person)
    return tuple(people)


def set_responsibles(
    people: tuple[Responsible, ...] | list[Responsible],
    path: Path | None = None,
) -> None:
    data = load_settings(path)
    data["responsibles"] = [
        {
            "id": person.id,
            "prenume": person.prenume,
            "nume": person.nume,
            "functie": person.functie,
        }
        for person in people
    ]
    save_settings(data, path)


def add_responsible(
    person: Responsible,
    path: Path | None = None,
) -> Responsible:
    if not person.id:
        person = Responsible(
            id=uuid.uuid4().hex,
            prenume=person.prenume,
            nume=person.nume,
            functie=person.functie,
        )
    people = list(get_responsibles(path))
    people.append(person)
    set_responsibles(people, path)
    return person


def update_responsible(
    person: Responsible,
    path: Path | None = None,
) -> None:
    people = list(get_responsibles(path))
    for index, existing in enumerate(people):
        if existing.id == person.id:
            people[index] = person
            set_responsibles(people, path)
            return
    raise KeyError(f"Unknown responsible id: {person.id}")


def remove_responsible(person_id: str, path: Path | None = None) -> None:
    people = [p for p in get_responsibles(path) if p.id != person_id]
    set_responsibles(people, path)