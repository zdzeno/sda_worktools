"""Load per-template fields.schema.yaml."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

from document_filler.models import (
    DateRangeConfig,
    FieldDefinition,
    FieldSchema,
    FieldType,
    MirrorConfig,
    PvSerialConfig,
)
from document_filler.services.validation import split_pv_sample

_SUPPORTED_TYPES: frozenset[str] = frozenset(
    {"string", "date", "amount", "date_range", "pv_serial", "mirror"}
)


def _field_type(raw: str) -> FieldType:
    lowered = raw.strip().lower()
    if lowered in _SUPPORTED_TYPES:
        return lowered  # type: ignore[return-value]
    return "string"


def _load_pv_serial(entry: dict, field_key: str) -> PvSerialConfig | None:
    block = entry.get("pv_serial")
    if isinstance(block, dict):
        return PvSerialConfig(
            context_key=str(block.get("context_key", "numar_pv")),
            date_field=str(block.get("date_field", "data_convocare")),
            pattern=str(block["pattern"]),
        )
    if entry.get("type") == "pv_serial" and field_key.endswith("_serial"):
        sample = entry.get("sample")
        if isinstance(sample, str):
            split = split_pv_sample(sample)
            if split:
                pattern, _serial = split
                return PvSerialConfig(
                    context_key=field_key.removesuffix("_serial"),
                    date_field="data_convocare",
                    pattern=pattern,
                )
    return None


def _infer_date_range_from_sample(sample: str) -> DateRangeConfig | None:
    text = sample.strip()
    if re.match(r"^\d{1,2}\.\d{1,2}\.-", text):
        return DateRangeConfig(
            format="{start}-{end}",
            start_part="day_month_dot",
            end_part="day_month_year",
        )
    if re.match(r"^\d{1,2}-\d{1,2}\.\d{2}\.\d{4}$", text):
        return DateRangeConfig(
            format="{start}-{end}",
            start_part="day",
            end_part="day_month_year",
        )
    if re.match(r"^\d{1,2}\.\d{1,2}-\d{1,2}\.\d{2}\.\d{4}$", text):
        return DateRangeConfig(
            format="{start}-{end}",
            start_part="day_month",
            end_part="day_month_year",
        )
    return None


def _load_date_range(entry: dict) -> DateRangeConfig | None:
    block = entry.get("date_range")
    if isinstance(block, dict) and "format" in block:
        month_key = block.get("month_name_key")
        trimester_key = block.get("trimester_key")
        style = str(block.get("month_name_style", "upper")).strip().lower()
        if style not in ("upper", "title"):
            style = "upper"
        return DateRangeConfig(
            format=str(block["format"]),
            start_part=str(block.get("start_part", "day_month")),  # type: ignore[arg-type]
            end_part=str(block.get("end_part", "day_month_year")),  # type: ignore[arg-type]
            month_name_key=str(month_key) if month_key else None,
            month_name_style=style,  # type: ignore[arg-type]
            trimester_key=str(trimester_key) if trimester_key else None,
        )
    if entry.get("type") == "date_range":
        sample = entry.get("sample")
        if isinstance(sample, str):
            inferred = _infer_date_range_from_sample(sample)
            if inferred:
                return inferred
        return DateRangeConfig(format="{start}-{end}")
    return None


def _load_mirror(entry: dict) -> MirrorConfig | None:
    block = entry.get("mirror")
    if isinstance(block, dict) and "source_key" in block:
        return MirrorConfig(source_key=str(block["source_key"]))
    source = entry.get("mirror_of") or entry.get("source_key")
    if entry.get("type") == "mirror" and source:
        return MirrorConfig(source_key=str(source))
    return None


def load_field_schema(schema_path: Path) -> FieldSchema:
    raw = yaml.safe_load(schema_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        msg = f"Invalid schema at {schema_path}"
        raise ValueError(msg)

    fields: list[FieldDefinition] = []
    for entry in raw.get("fields", []):
        if not isinstance(entry, dict) or "key" not in entry:
            continue
        field_type = _field_type(str(entry.get("type", "string")))
        key = str(entry["key"])
        pick_raw = entry.get("from_responsibles")
        pick_mode = None
        if pick_raw is True:
            pick_mode = "line"
        elif pick_raw in ("name", "function", "line"):
            pick_mode = pick_raw
        pv_serial = _load_pv_serial(entry, key) if field_type == "pv_serial" else None
        date_range = _load_date_range(entry) if field_type == "date_range" else None
        mirror = _load_mirror(entry) if field_type == "mirror" else None

        if field_type == "pv_serial" and pv_serial is None:
            msg = f"Field {key}: pv_serial type requires pv_serial.pattern in schema"
            raise ValueError(msg)
        if field_type == "mirror" and mirror is None:
            msg = f"Field {key}: mirror type requires mirror.source_key"
            raise ValueError(msg)

        fields.append(
            FieldDefinition(
                key=key,
                label=str(entry.get("label", entry["key"])),
                type=field_type,
                sample=entry.get("sample"),
                required=bool(entry.get("required", False)),
                default_from_settings=bool(entry.get("default_from_settings", False)),
                from_responsibles=pick_mode,
                human_review=bool(entry.get("human_review", False)),
                review_reason=entry.get("review_reason"),
                pv_serial=pv_serial,
                date_range=date_range,
                mirror=mirror,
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


def date_range_subkeys(field_key: str) -> tuple[str, str]:
    return f"{field_key}__start", f"{field_key}__end"