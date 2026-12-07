"""Build docxtpl render context and validate user input."""

from __future__ import annotations

from document_filler.models import FieldSchema


class ValidationError(ValueError):
    def __init__(self, missing_keys: list[str]) -> None:
        self.missing_keys = missing_keys
        labels = ", ".join(missing_keys)
        super().__init__(f"Required fields are empty: {labels}")


def initial_field_values(
    schema: FieldSchema,
    settings_defaults: dict[str, str],
) -> dict[str, str]:
    """Default form values: settings-backed keys, then empty."""
    values: dict[str, str] = {}
    for field in schema.fields:
        if field.default_from_settings and field.key in settings_defaults:
            values[field.key] = settings_defaults[field.key]
        else:
            values[field.key] = ""
    return values


def build_render_context(
    schema: FieldSchema,
    values: dict[str, str],
    *,
    require_filled: bool = True,
) -> dict[str, str]:
    """Map GUI values to docxtpl context; validate required fields."""
    missing: list[str] = []
    context: dict[str, str] = {}

    for field in schema.fields:
        raw = values.get(field.key, "")
        text = raw.strip() if isinstance(raw, str) else str(raw).strip()
        if require_filled and field.required and not text:
            missing.append(field.label)
        context[field.key] = text

    if missing:
        raise ValidationError(missing)
    return context


def settings_keys_from_schema(schema: FieldSchema) -> tuple[str, ...]:
    return tuple(f.key for f in schema.fields if f.default_from_settings)


def collect_settings_updates(
    schema: FieldSchema,
    values: dict[str, str],
) -> dict[str, str]:
    """Persist non-empty values for settings-backed fields."""
    updates: dict[str, str] = {}
    for field in schema.fields:
        if not field.default_from_settings:
            continue
        text = values.get(field.key, "").strip()
        if text:
            updates[field.key] = text
    return updates