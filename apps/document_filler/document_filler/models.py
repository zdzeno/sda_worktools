"""Data models for PV templates and field schemas."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

FieldType = Literal["string", "date", "amount", "date_range", "pv_serial", "mirror"]
ResponsiblePickMode = Literal["name", "function", "line"]


@dataclass(frozen=True)
class Responsible:
    """Person who may sign or appear on a PV footer / commission table."""

    id: str
    prenume: str
    nume: str
    functie: str


@dataclass(frozen=True)
class PvSerialConfig:
    """Form collects serial only; docxtpl context uses context_key."""

    context_key: str
    date_field: str
    pattern: str


PeriodStartPart = Literal["day", "day_month", "day_month_dot", "full"]
PeriodEndPart = Literal["day_month_year", "full"]
MonthNameStyle = Literal["upper", "title"]


@dataclass(frozen=True)
class DateRangeConfig:
    """Two date inputs composed into one context string.

    Optional ``month_name_key`` writes a spelled Romanian month (from the
    start date) so period + luna scrisă stay one concept. ``format`` of
    ``{month_year}`` makes the field value itself that spelled month.
    Optional ``trimester_key`` writes ``trimestrul I–IV YYYY`` from the start date.
    """

    format: str
    start_part: PeriodStartPart = "day_month"
    end_part: PeriodEndPart = "day_month_year"
    month_name_key: str | None = None
    month_name_style: MonthNameStyle = "upper"
    trimester_key: str | None = None


@dataclass(frozen=True)
class MirrorConfig:
    source_key: str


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
    pv_serial: PvSerialConfig | None = None
    date_range: DateRangeConfig | None = None
    mirror: MirrorConfig | None = None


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