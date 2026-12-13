#!/usr/bin/env python3
"""One-shot helper: apply typed field upgrades to fields.schema.yaml files."""

from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
PV_ROOT = ROOT / "apps/document_filler/templates/pv"

sys.path.insert(0, str(ROOT / "apps/document_filler"))
from document_filler.services.schema import _infer_date_range_from_sample  # noqa: E402
from document_filler.services.validation import AMOUNT_BODY_RE, split_pv_sample  # noqa: E402

DATE_SAMPLE = re.compile(r"^\d{1,2}\.\d{1,2}\.\d{4}\.?$")
PERIOD_SAMPLE = re.compile(
    r"^\d{1,2}(?:\.\d{1,2})?(?:\.)?-\d{1,2}(?:\.\d{1,2})?\.\d{4}$"
)

SKIP_PV_SERIAL_KEYS = frozenset({"numar_pv_2", "numar_pv_3"})


def upgrade_field(entry: dict, fields: list[dict], index: int) -> dict:
    key = entry["key"]
    ftype = str(entry.get("type", "string"))
    sample = entry.get("sample")

    if key == "numar_pv" and key not in SKIP_PV_SERIAL_KEYS and isinstance(sample, str):
        split = split_pv_sample(sample)
        if split:
            pattern, _serial = split
            entry = {
                **entry,
                "key": "numar_pv_serial",
                "type": "pv_serial",
                "required": True,
                "pv_serial": {
                    "context_key": "numar_pv",
                    "date_field": "data_convocare",
                    "pattern": pattern,
                },
            }
            return entry

    if key == "data_convocare" and ftype == "string":
        entry = {**entry, "type": "date", "required": True}

    if key.startswith("data_") and ftype == "string" and isinstance(sample, str):
        if DATE_SAMPLE.match(sample.strip()):
            entry = {**entry, "type": "date"}

    if key.startswith("valoare_") and ftype == "string":
        entry = {**entry, "type": "amount"}

    if (
        key == "perioada_servicii"
        and ftype == "string"
        and isinstance(sample, str)
        and PERIOD_SAMPLE.match(sample.strip())
        and not entry.get("default_from_settings")
    ):
        inferred = _infer_date_range_from_sample(sample)
        dr = {
            "format": inferred.format,
            "start_part": inferred.start_part,
            "end_part": inferred.end_part,
        }
        entry = {
            **entry,
            "type": "date_range",
            "required": True,
            "date_range": dr,
        }

    if (
        re.match(r"^perioada_servicii_\d+$", key)
        and ftype == "string"
        and isinstance(sample, str)
    ):
        main = next((f for f in fields if f.get("key") == "perioada_servicii"), None)
        main_sample = main.get("sample") if main else None
        if sample.strip() == (main_sample or "").strip() or PERIOD_SAMPLE.match(sample.strip()):
            entry = {
                "key": key,
                "label": entry.get("label", key),
                "type": "mirror",
                "mirror": {"source_key": "perioada_servicii"},
            }

    if (
        key.startswith("bold_")
        and ftype == "string"
        and isinstance(sample, str)
        and AMOUNT_BODY_RE.match(sample.strip())
    ):
        entry = {**entry, "type": "amount"}

    return entry


def upgrade_schema(path: Path) -> bool:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        return False
    fields = raw.get("fields", [])
    if not isinstance(fields, list):
        return False
    new_fields = [upgrade_field(dict(f), fields, i) for i, f in enumerate(fields)]
    if new_fields == fields:
        return False
    raw["fields"] = new_fields
    path.write_text(
        yaml.safe_dump(raw, allow_unicode=True, sort_keys=False, width=100),
        encoding="utf-8",
    )
    return True


def main() -> int:
    changed = 0
    for path in sorted(PV_ROOT.glob("*/fields.schema.yaml")):
        if upgrade_schema(path):
            print(f"updated {path.relative_to(ROOT)}")
            changed += 1
    print(f"Done. {changed} schema(s) updated.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())