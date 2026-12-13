"""Load per-template fields.schema.yaml."""

from __future__ import annotations

from pathlib import Path

import yaml

from document_filler.models import FieldDefinition, FieldSchema


def load_field_schema(schema_path: Path) -> FieldSchema:
    raw = yaml.safe_load(schema_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        msg = f"Invalid schema at {schema_path}"
        raise ValueError(msg)

    fields: list[FieldDefinition] = []
    for entry in raw.get("fields", []):
        if not isinstance(entry, dict) or "key" not in entry:
            continue
        field_type = str(entry.get("type", "string"))
        if field_type != "string":
            field_type = "string"
        pick_raw = entry.get("from_responsibles")
        pick_mode = None
        if pick_raw is True:
            pick_mode = "line"
        elif pick_raw in ("name", "function", "line"):
            pick_mode = pick_raw

        fields.append(
            FieldDefinition(
                key=str(entry["key"]),
                label=str(entry.get("label", entry["key"])),
                type="string",
                sample=entry.get("sample"),
                required=bool(entry.get("required", False)),
                default_from_settings=bool(entry.get("default_from_settings", False)),
                from_responsibles=pick_mode,
                human_review=bool(entry.get("human_review", False)),
                review_reason=entry.get("review_reason"),
            )
        )

    return FieldSchema(
        template_id=str(raw.get("template_id", schema_path.parent.name)),
        label=str(raw.get("label", schema_path.parent.name)),
        category=str(raw.get("category", "PV")),
        fields=tuple(fields),
    )


def load_schema_for_template(template_dir: Path) -> FieldSchema:
    return load_field_schema(template_dir / "fields.schema.yaml")