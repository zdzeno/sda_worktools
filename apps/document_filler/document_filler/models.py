"""Data models for PV templates and field schemas."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

FieldType = Literal["string"]
ResponsiblePickMode = Literal["name", "function", "line"]


@dataclass(frozen=True)
class Responsible:
    """Person who may sign or appear on a PV footer / commission table."""

    id: str
    prenume: str
    nume: str
    functie: str


@dataclass(frozen=True)
class FieldDefinition:
    key: str
    label: str
    type: FieldType
    sample: str | None = None
    required: bool = False
    default_from_settings: bool = False
    from_responsibles: ResponsiblePickMode | None = None
    human_review: bool = False
    review_reason: str | None = None


@dataclass(frozen=True)
class FieldSchema:
    template_id: str
    label: str
    category: str
    fields: tuple[FieldDefinition, ...]


@dataclass(frozen=True)
class TemplateRef:
    id: str
    label: str
    status: str
    group_id: str
    drive_source: str | None = None
    notes: str | None = None
    subcategory: str | None = None

    @property
    def is_converted(self) -> bool:
        return self.status == "converted"

    def directory(self, pv_root: Path) -> Path:
        return pv_root / self.id


@dataclass(frozen=True)
class TemplateGroup:
    id: str
    label: str
    subcategory: str
    templates: tuple[TemplateRef, ...]

    def converted_templates(self) -> tuple[TemplateRef, ...]:
        return tuple(t for t in self.templates if t.is_converted)


@dataclass(frozen=True)
class PvManifest:
    category: str
    label: str
    description: str
    groups: tuple[TemplateGroup, ...]

    def groups_with_converted(self) -> tuple[TemplateGroup, ...]:
        return tuple(g for g in self.groups if g.converted_templates())

    def template_by_id(self, template_id: str) -> TemplateRef | None:
        for group in self.groups:
            for template in group.templates:
                if template.id == template_id:
                    return template
        return None