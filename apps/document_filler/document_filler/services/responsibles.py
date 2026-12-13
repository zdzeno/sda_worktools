"""Signatory / commission field helpers and responsible display formatting."""

from __future__ import annotations

import re

from document_filler.models import FieldDefinition, Responsible, ResponsiblePickMode

_FUNCTION_KEY = re.compile(
    r"funct(?:ie|ia|ție|ția)|_fct\b|rol\b|pozitie|poziție|function\b",
    re.IGNORECASE,
)
_NAME_KEY = re.compile(
    r"(?:^|_)nume(?:_|$)|\bprenume\b|semnatar|semnator|reprezentant|director|"
    r"presedinte|președinte|secretar",
    re.IGNORECASE,
)
_COMMISSION_KEY = re.compile(r"membru|comisie|comision|footer|semn", re.IGNORECASE)


def format_responsible_name(person: Responsible) -> str:
    parts = [person.prenume.strip(), person.nume.strip()]
    return " ".join(part for part in parts if part)


def format_responsible_function(person: Responsible) -> str:
    return person.functie.strip()


def format_responsible_line(person: Responsible) -> str:
    name = format_responsible_name(person)
    role = format_responsible_function(person)
    if name and role:
        return f"{name} — {role}"
    return name or role


def format_responsible_for_mode(
    person: Responsible,
    mode: ResponsiblePickMode,
) -> str:
    if mode == "name":
        return format_responsible_name(person)
    if mode == "function":
        return format_responsible_function(person)
    return format_responsible_line(person)


def responsible_pick_mode(field: FieldDefinition) -> ResponsiblePickMode | None:
    """How a schema field can be filled from the responsibles registry."""
    if field.from_responsibles is not None:
        return field.from_responsibles

    key_lower = field.key.lower()
    label_lower = field.label.lower()
    combined = f"{key_lower} {label_lower}"

    if _FUNCTION_KEY.search(combined):
        return "function"
    if (
        "prenume" in key_lower
        or "nume" in key_lower
        or _NAME_KEY.search(combined)
    ):
        return "name"
    if _COMMISSION_KEY.search(combined):
        return "line"
    return None


def suggestion_values_for_mode(
    people: tuple[Responsible, ...],
    mode: ResponsiblePickMode,
) -> tuple[str, ...]:
    """Distinct non-empty strings for combo/autocomplete (registry order)."""
    seen: set[str] = set()
    values: list[str] = []
    for person in people:
        text = format_responsible_for_mode(person, mode)
        if text and text not in seen:
            seen.add(text)
            values.append(text)
    return tuple(values)