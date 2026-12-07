"""Load PV category manifest.yaml."""

from __future__ import annotations

from pathlib import Path

import yaml

from document_filler.models import PvManifest, TemplateGroup, TemplateRef
from document_filler.services.paths import pv_templates_root


def load_pv_manifest(manifest_path: Path | None = None) -> PvManifest:
    path = manifest_path or (pv_templates_root() / "manifest.yaml")
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        msg = f"Invalid manifest at {path}"
        raise ValueError(msg)

    groups: list[TemplateGroup] = []
    for group_id, group_data in raw.get("groups", {}).items():
        if not isinstance(group_data, dict):
            continue
        templates: list[TemplateRef] = []
        for entry in group_data.get("templates", []):
            if not isinstance(entry, dict):
                continue
            templates.append(
                TemplateRef(
                    id=str(entry["id"]),
                    label=str(entry.get("label", entry["id"])),
                    status=str(entry.get("status", "inventory_only")),
                    group_id=group_id,
                    drive_source=entry.get("drive_source"),
                    notes=entry.get("notes"),
                    subcategory=entry.get("subcategory"),
                )
            )
        groups.append(
            TemplateGroup(
                id=group_id,
                label=str(group_data.get("label", group_id)),
                subcategory=str(group_data.get("subcategory", "document")),
                templates=tuple(templates),
            )
        )

    return PvManifest(
        category=str(raw.get("category", "PV")),
        label=str(raw.get("label", "Proces verbal")),
        description=str(raw.get("description", "")).strip(),
        groups=tuple(groups),
    )