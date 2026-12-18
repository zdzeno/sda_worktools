"""Build docxtpl render context and validate user input."""

from __future__ import annotations

from document_filler.models import FieldDefinition, FieldSchema
from document_filler.services.schema import date_range_subkeys
from document_filler.services.validation import (
    FieldIssue,
    compose_period_from_dates,
    compose_pv_line,
    format_month_year,
    format_trimester_year,
    parse_ro_date,
    validate_amount,
    validate_ro_date,
)


class ValidationError(ValueError):
    def __init__(self, issues: list[FieldIssue]) -> None:
        self.issues = issues
        lines = [f"{issue.label}: {issue.message}" for issue in issues]
        super().__init__(
            "Completați câmpurile obligatorii sau corectați valorile:\n"
            + "\n".join(f"• {line}" for line in lines)
        )


def initial_field_values(
    schema: FieldSchema,
    settings_defaults: dict[str, str],
) -> dict[str, str]:
    """Default form values: settings-backed keys, then empty."""
    values: dict[str, str] = {}
    for field in schema.fields:
        if field.type == "mirror":
            continue
        if field.default_from_settings and field.key in settings_defaults:
            values[field.key] = settings_defaults[field.key]
        else:
            values[field.key] = ""
        if field.type == "date_range":
            start_key, end_key = date_range_subkeys(field.key)
            values[start_key] = ""
            values[end_key] = ""
    return values


def validate_field_values(
    schema: FieldSchema,
    values: dict[str, str],
    *,
    require_filled: bool = True,
) -> list[FieldIssue]:
    """Return user-facing issues for the form and export."""
    issues: list[FieldIssue] = []
    resolved_dates: dict[str, str] = {}

    for field in schema.fields:
        if field.type == "mirror":
            continue

        if field.type == "date":
            raw = values.get(field.key, "").strip()
            if require_filled and field.required and not raw:
                issues.append(
                    FieldIssue(field.key, field.label, "Câmp obligatoriu.")
                )
                continue
            if raw:
                formatted, err = validate_ro_date(raw)
                if err:
                    issues.append(FieldIssue(field.key, field.label, err))
                elif formatted:
                    resolved_dates[field.key] = formatted

        elif field.type == "amount":
            raw = values.get(field.key, "").strip()
            if require_filled and field.required and not raw:
                issues.append(
                    FieldIssue(field.key, field.label, "Câmp obligatoriu.")
                )
                continue
            if raw:
                _normalized, err = validate_amount(raw)
                if err:
                    issues.append(FieldIssue(field.key, field.label, err))

        elif field.type == "date_range":
            start_key, end_key = date_range_subkeys(field.key)
            start_raw = values.get(start_key, values.get(f"{field.key}_start", "")).strip()
            end_raw = values.get(end_key, values.get(f"{field.key}_end", "")).strip()
            if require_filled and field.required and (not start_raw or not end_raw):
                issues.append(
                    FieldIssue(
                        field.key,
                        field.label,
                        "Selectați ambele date (început și sfârșit).",
                    )
                )
                continue
            if start_raw or end_raw:
                if not start_raw or not end_raw:
                    issues.append(
                        FieldIssue(
                            field.key,
                            field.label,
                            "Perioada necesită ambele date.",
                        )
                    )
                    continue
                start_fmt, err_s = validate_ro_date(start_raw)
                end_fmt, err_e = validate_ro_date(end_raw)
                if err_s:
                    issues.append(FieldIssue(start_key, f"{field.label} (început)", err_s))
                if err_e:
                    issues.append(FieldIssue(end_key, f"{field.label} (sfârșit)", err_e))
                if start_fmt and end_fmt:
                    try:
                        if parse_ro_date(start_fmt) > parse_ro_date(end_fmt):
                            issues.append(
                                FieldIssue(
                                    field.key,
                                    field.label,
                                    "Data de început trebuie să fie înainte de sfârșit.",
                                )
                            )
                    except ValueError:
                        pass

        elif field.type == "pv_serial":
            cfg = field.pv_serial
            serial = values.get(field.key, "").strip()
            if require_filled and field.required and not serial:
                issues.append(
                    FieldIssue(field.key, field.label, "Introduceți numărul PV.")
                )
            if cfg:
                date_raw = values.get(cfg.date_field, "").strip()
                if serial and not date_raw:
                    issues.append(
                        FieldIssue(
                            cfg.date_field,
                            "Data convocării",
                            "Necesară pentru numărul PV (Nr. … din …).",
                        )
                    )
                elif date_raw:
                    formatted, err = validate_ro_date(date_raw)
                    if err:
                        issues.append(FieldIssue(cfg.date_field, "Data convocării", err))
                    elif formatted:
                        resolved_dates[cfg.date_field] = formatted

        else:
            raw = values.get(field.key, "").strip()
            if require_filled and field.required and not raw:
                issues.append(
                    FieldIssue(field.key, field.label, "Câmp obligatoriu.")
                )

    return issues


def build_render_context(
    schema: FieldSchema,
    values: dict[str, str],
    *,
    require_filled: bool = True,
) -> dict[str, str]:
    """Map GUI values to docxtpl context; validate required fields."""
    issues = validate_field_values(schema, values, require_filled=require_filled)
    if issues:
        raise ValidationError(issues)

    context: dict[str, str] = {}

    for field in schema.fields:
        if field.type == "mirror":
            continue

        if field.type == "date":
            raw = values.get(field.key, "").strip()
            if raw:
                formatted, _ = validate_ro_date(raw)
                context[field.key] = formatted or raw
            else:
                context[field.key] = ""

        elif field.type == "amount":
            raw = values.get(field.key, "").strip()
            normalized, _ = validate_amount(raw)
            context[field.key] = normalized or ""

        elif field.type == "date_range":
            cfg = field.date_range
            start_key, end_key = date_range_subkeys(field.key)
            start_raw = values.get(start_key, "").strip()
            end_raw = values.get(end_key, "").strip()
            if start_raw and end_raw and cfg:
                start_fmt, _ = validate_ro_date(start_raw)
                end_fmt, _ = validate_ro_date(end_raw)
                if start_fmt and end_fmt:
                    start_date = parse_ro_date(start_fmt)
                    context[field.key] = compose_period_from_dates(
                        start_date,
                        parse_ro_date(end_fmt),
                        cfg.format,
                        start_part=cfg.start_part,
                        end_part=cfg.end_part,
                        month_name_style=cfg.month_name_style,
                    )
                    if cfg.month_name_key:
                        context[cfg.month_name_key] = format_month_year(
                            start_date, cfg.month_name_style
                        )
                    if cfg.trimester_key:
                        context[cfg.trimester_key] = format_trimester_year(start_date)
                else:
                    context[field.key] = ""
                    if cfg and cfg.month_name_key:
                        context[cfg.month_name_key] = ""
                    if cfg and cfg.trimester_key:
                        context[cfg.trimester_key] = ""
            else:
                context[field.key] = ""
                if cfg and cfg.month_name_key:
                    context[cfg.month_name_key] = ""
                if cfg and cfg.trimester_key:
                    context[cfg.trimester_key] = ""

        elif field.type == "pv_serial":
            cfg = field.pv_serial
            serial = values.get(field.key, "").strip()
            if cfg and serial:
                date_raw = values.get(cfg.date_field, "").strip()
                date_fmt, _ = validate_ro_date(date_raw)
                if date_fmt:
                    context[cfg.context_key] = compose_pv_line(
                        serial, date_fmt, cfg.pattern
                    )
            elif cfg:
                context[cfg.context_key] = ""

        else:
            context[field.key] = values.get(field.key, "").strip()

    for field in schema.fields:
        if field.type != "mirror" or not field.mirror:
            continue
        source = context.get(field.mirror.source_key, "")
        context[field.key] = source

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


def required_field_keys(schema: FieldSchema) -> frozenset[str]:
    keys: set[str] = set()
    for field in schema.fields:
        if field.type == "mirror" or not field.required:
            continue
        keys.add(field.key)
        if field.type == "date_range":
            start_key, end_key = date_range_subkeys(field.key)
            keys.add(start_key)
            keys.add(end_key)
        if field.type == "pv_serial" and field.pv_serial:
            keys.add(field.pv_serial.date_field)
    return frozenset(keys)


def field_by_key(schema: FieldSchema, key: str) -> FieldDefinition | None:
    for field in schema.fields:
        if field.key == key:
            return field
    return None