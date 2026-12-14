"""Unit tests for manifest, schema loading, and render context (no Qt)."""

from __future__ import annotations

import re
import tempfile
import unittest
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from document_filler.models import FieldDefinition, FieldSchema, PvSerialConfig
from document_filler.services.context import (
    ValidationError,
    build_render_context,
    collect_settings_updates,
    initial_field_values,
)
from document_filler.services.filler import render_template
from document_filler.services.manifest import load_pv_manifest
from document_filler.services.paths import pv_templates_root
from document_filler.services.schema import load_field_schema
from document_filler.services.settings import (
    get_field_defaults,
    update_field_defaults,
)


class ManifestSchemaTests(unittest.TestCase):
    def test_load_pv_manifest_lists_converted_templates(self) -> None:
        manifest = load_pv_manifest()
        converted = [
            t for g in manifest.groups for t in g.templates if t.status == "converted"
        ]
        self.assertEqual(len(converted), 16)
        ids = {t.id for t in converted}
        self.assertIn("ucmr-ada-internet-cerbul-de-aur", ids)
        self.assertIn("credidam-cfpd-internet-tvrplus", ids)
        self.assertIn("ucmr-ada-trim-iii-bmat", ids)
        self.assertIn("ucmr-ada-internet-tvrplus", ids)
        self.assertIn("visarta-trim-iii", ids)
        self.assertIn("dacin-sara-ds-receptie-trim-ii", ids)
        inventory_only = [
            t for g in manifest.groups for t in g.templates if t.status == "inventory_only"
        ]
        self.assertEqual(inventory_only, [])

    def test_groups_with_converted_non_empty(self) -> None:
        manifest = load_pv_manifest()
        groups = manifest.groups_with_converted()
        self.assertGreaterEqual(len(groups), 2)
        for group in groups:
            self.assertTrue(group.converted_templates())

    def test_picker_groups_match_catalog(self) -> None:
        manifest = load_pv_manifest()
        by_id = {g.id: g for g in manifest.groups}
        self.assertEqual(
            {t.id for t in by_id["lunar_online"].templates},
            {
                "credidam-cfpd-internet-tvrplus",
                "credidam-internet-cerbul",
                "ucmr-ada-internet-cerbul-de-aur",
                "ucmr-ada-internet-tvrplus",
                "upfr-internet",
            },
        )
        self.assertEqual(
            {t.id for t in by_id["lunar"].templates},
            {"mediaforest-lunar"},
        )
        radio_ids = {t.id for t in by_id["trimestrial_radiodifuziuni"].templates}
        self.assertIn("credidam-trim-iii", radio_ids)
        self.assertIn("ucmr-ada-trim-ii", radio_ids)
        self.assertIn("ucmr-ada-trim-iii-bmat", radio_ids)
        self.assertIn("ucmr-ada-trim-ii-bmat-diferenta", radio_ids)
        self.assertNotIn("upfr-internet", radio_ids)
        self.assertNotIn("upfr-comision-copie-privata-trim-iii", radio_ids)
        self.assertEqual(
            {t.id for t in by_id["upfr_copie_privata"].templates},
            {"upfr-comision-copie-privata-trim-iii"},
        )
        labels = {t.id: t.label for g in manifest.groups for t in g.templates}
        self.assertEqual(labels["ucmr-ada-trim-ii"], "UCMR-ADA — simplu")
        self.assertEqual(labels["ucmr-ada-trim-iii-bmat"], "UCMR-ADA — + BMAT")
        self.assertEqual(
            labels["ucmr-ada-trim-ii-bmat-diferenta"],
            "UCMR-ADA — doar BMAT (diferență)",
        )

    def test_load_schema_for_cerbul(self) -> None:
        schema_path = (
            pv_templates_root()
            / "ucmr-ada-internet-cerbul-de-aur"
            / "fields.schema.yaml"
        )
        schema = load_field_schema(schema_path)
        self.assertEqual(schema.template_id, "ucmr-ada-internet-cerbul-de-aur")
        self.assertGreaterEqual(len(schema.fields), 8)
        keys = {f.key for f in schema.fields}
        self.assertIn("numar_pv_serial", keys)
        self.assertIn("data_convocare", keys)
        numar = next(f for f in schema.fields if f.key == "numar_pv_serial")
        self.assertEqual(numar.type, "pv_serial")


class ContextTests(unittest.TestCase):
    def _sample_schema(self) -> FieldSchema:
        return FieldSchema(
            template_id="test",
            label="Test",
            category="PV",
            fields=(
                FieldDefinition(
                    key="numar_pv_serial",
                    label="Număr PV",
                    type="pv_serial",
                    required=True,
                    pv_serial=PvSerialConfig(
                        context_key="numar_pv",
                        date_field="data_convocare",
                        pattern="Nr. {serial} din {date}",
                    ),
                ),
                FieldDefinition(
                    key="data_convocare",
                    label="Data convocării",
                    type="date",
                    required=True,
                ),
                FieldDefinition(
                    key="contract_nr",
                    label="Contract",
                    type="string",
                    default_from_settings=True,
                ),
            ),
        )

    def test_initial_values_use_settings(self) -> None:
        schema = self._sample_schema()
        values = initial_field_values(schema, {"contract_nr": "C-99"})
        self.assertEqual(values["contract_nr"], "C-99")
        self.assertEqual(values["numar_pv_serial"], "")

    def test_build_context_strips_and_validates(self) -> None:
        schema = self._sample_schema()
        with self.assertRaises(ValidationError):
            build_render_context(
                schema,
                {"numar_pv_serial": "  ", "data_convocare": "23.10.2026", "contract_nr": "x"},
            )

        ctx = build_render_context(
            schema,
            {
                "numar_pv_serial": " 28371 ",
                "data_convocare": "23.10.2026",
                "contract_nr": "x",
            },
        )
        self.assertEqual(ctx["numar_pv"], "Nr. 28371 din 23.10.2026")

    def test_collect_settings_updates(self) -> None:
        schema = self._sample_schema()
        updates = collect_settings_updates(
            schema, {"numar_pv": "1", "contract_nr": "  ABC  "}
        )
        self.assertEqual(updates, {"contract_nr": "ABC"})

    def test_settings_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.json"
            update_field_defaults({"licenta": "L-1"}, path=path)
            defaults = get_field_defaults(path=path)
            self.assertEqual(defaults["licenta"], "L-1")


class FillerTests(unittest.TestCase):
    def test_render_cerbul_template_to_temp_dir(self) -> None:
        manifest = load_pv_manifest()
        template = manifest.template_by_id("ucmr-ada-internet-cerbul-de-aur")
        self.assertIsNotNone(template)
        assert template is not None
        schema_path = pv_templates_root() / template.id / "fields.schema.yaml"
        schema = load_field_schema(schema_path)
        values = {
            "numar_pv_serial": "28371",
            "data_convocare": "23.10.2026",
            "perioada_servicii__start": "01.09.2026",
            "perioada_servicii__end": "30.09.2026",
        }
        for field in schema.fields:
            if field.type == "mirror" or field.key in values:
                continue
            if field.type == "date_range":
                continue
            if field.sample:
                values[field.key] = field.sample
            else:
                values[field.key] = field.key
        context = build_render_context(schema, values, require_filled=False)

        with tempfile.TemporaryDirectory() as tmp:
            out = render_template(
                template,
                pv_templates_root() / template.id,
                context,
                Path(tmp),
                filename="out.docx",
            )
            self.assertTrue(out.is_file())
            self.assertGreater(out.stat().st_size, 1000)


_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_PH = re.compile(r"\{\{\s*([a-zA-Z0-9_]+)\s*\}\}")


def _docx_plain_text(path: Path) -> str:
    with zipfile.ZipFile(path) as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
    return "".join((node.text or "") for node in root.iter(f"{_W}t"))


def _docx_placeholders(path: Path) -> set[str]:
    with zipfile.ZipFile(path) as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
    text = "".join(
        (node.text or "") for node in root.iter(f"{_W}t")
    )
    return set(_PH.findall(text))


def _period_bounds(sample: str) -> tuple[str, str] | None:
    text = sample.strip()
    match = re.match(r"^(\d{1,2})-(\d{1,2})\.(\d{2})\.(\d{4})$", text)
    if match:
        day1, day2, month, year = match.groups()
        return f"{int(day1):02d}.{month}.{year}", f"{int(day2):02d}.{month}.{year}"
    match = re.match(
        r"^(\d{1,2})\.(\d{1,2})\.-(\d{1,2})\.(\d{1,2})\.(\d{4})$", text
    )
    if match:
        day1, month1, day2, month2, year = match.groups()
        return (
            f"{int(day1):02d}.{int(month1):02d}.{year}",
            f"{int(day2):02d}.{int(month2):02d}.{year}",
        )
    match = re.match(
        r"^(\d{1,2})\.(\d{1,2})-(\d{1,2})\.(\d{1,2})\.(\d{4})$", text
    )
    if match:
        day1, month1, day2, month2, year = match.groups()
        return (
            f"{int(day1):02d}.{int(month1):02d}.{year}",
            f"{int(day2):02d}.{int(month2):02d}.{year}",
        )
    return None


def _serial_from_sample(sample: str) -> str:
    match = re.search(
        r"(\d[\d ]*)\s+din\s+\d{1,2}\.\d{1,2}\.\d{4}", sample, re.IGNORECASE
    )
    if match:
        return re.sub(r"\s+", "", match.group(1))
    match = re.search(r"(\d+)\s*/", sample)
    if match:
        return match.group(1)
    digits = re.search(r"(\d{3,})", sample)
    return digits.group(1) if digits else "1"


class ConvertedTemplateContractTests(unittest.TestCase):
    def test_placeholders_match_schema_context_keys(self) -> None:
        manifest = load_pv_manifest()
        root = pv_templates_root()
        for group in manifest.groups:
            for template in group.converted_templates():
                schema = load_field_schema(root / template.id / "fields.schema.yaml")
                context_keys: set[str] = set()
                for field in schema.fields:
                    if field.type == "pv_serial" and field.pv_serial:
                        context_keys.add(field.pv_serial.context_key)
                    elif field.type == "date_range":
                        context_keys.add(field.key)
                        if field.date_range and field.date_range.month_name_key:
                            context_keys.add(field.date_range.month_name_key)
                        if field.date_range and field.date_range.trimester_key:
                            context_keys.add(field.date_range.trimester_key)
                    else:
                        context_keys.add(field.key)
                placeholders = _docx_placeholders(root / template.id / "template.docx")
                missing = placeholders - context_keys
                self.assertFalse(
                    missing,
                    f"{template.id} Word keys missing from schema: {sorted(missing)}",
                )
                labels = [field.label for field in schema.fields if field.type != "mirror"]
                for label in labels:
                    self.assertFalse(
                        re.fullmatch(r"\d{3,}/\d{1,2}\.\d{1,2}\.\d{4}\.?", label.strip()),
                        f"{template.id} GUI label is a sample number: {label}",
                    )

    def test_render_every_converted_template(self) -> None:
        manifest = load_pv_manifest()
        root = pv_templates_root()
        for group in manifest.groups:
            for template in group.converted_templates():
                schema = load_field_schema(root / template.id / "fields.schema.yaml")
                values: dict[str, str] = {}
                for field in schema.fields:
                    if field.type == "mirror":
                        continue
                    if field.type == "date_range":
                        bounds = _period_bounds(field.sample or "")
                        if bounds:
                            start_key = f"{field.key}__start"
                            end_key = f"{field.key}__end"
                            values[start_key] = bounds[0]
                            values[end_key] = bounds[1]
                        continue
                    if field.type == "pv_serial":
                        values[field.key] = _serial_from_sample(field.sample or "1")
                        continue
                    values[field.key] = field.sample or field.key
                context = build_render_context(schema, values, require_filled=False)
                with tempfile.TemporaryDirectory() as tmp:
                    out = render_template(
                        template,
                        root / template.id,
                        context,
                        Path(tmp),
                        filename=f"{template.id}.docx",
                    )
                    self.assertTrue(out.is_file(), template.id)
                    self.assertGreater(out.stat().st_size, 1000, template.id)

    def test_copyro_and_visarta_three_addresses(self) -> None:
        root = pv_templates_root()
        expected = (
            "referinta_sda_playlist",
            "referinta_de_calcul",
            "referinta_sda_pondere",
        )
        for template_id in ("copyro-trim-iii", "visarta-trim-iii"):
            schema = load_field_schema(root / template_id / "fields.schema.yaml")
            address_keys = tuple(
                field.key
                for field in schema.fields
                if field.key.startswith("referinta_")
            )
            self.assertEqual(address_keys, expected, template_id)
            labels = {field.key: field.label for field in schema.fields}
            self.assertIn("playlist", labels["referinta_sda_playlist"].lower())
            self.assertIn("direcția economică", labels["referinta_de_calcul"].lower())
            self.assertIn("remunerații", labels["referinta_sda_pondere"].lower())

    def test_upfr_comision_amount_fields(self) -> None:
        schema = load_field_schema(
            pv_templates_root()
            / "upfr-comision-copie-privata-trim-iii"
            / "fields.schema.yaml"
        )
        keys = {field.key for field in schema.fields}
        self.assertTrue({"nota_compensare", "valoare_repartitie_bruta",
                         "valoare_comision_fara_tva", "tva_comision",
                         "valoare_comision_cu_tva", "repartitie_neta"} <= keys)
        perioada = next(f for f in schema.fields if f.key == "perioada_servicii")
        assert perioada.date_range is not None
        self.assertEqual(perioada.date_range.trimester_key, "trimestru_an")

    def test_converted_word_has_no_frozen_sample_period(self) -> None:
        frozen = re.compile(
            r"trimestrul\s+[IVX]+\s+20\d{2}|TRIM\s*III\s+20\d{2}|"
            r"SEPTEMBRIE 2026|OCTOMBRIE 2026|01\.07-30\.09\.2026",
            re.I,
        )
        root = pv_templates_root()
        manifest = load_pv_manifest()
        for group in manifest.groups:
            for template in group.converted_templates():
                leftover = frozen.findall(
                    _docx_plain_text(root / template.id / "template.docx")
                )
                self.assertFalse(
                    leftover,
                    f"{template.id} still has frozen period text: {leftover}",
                )


if __name__ == "__main__":
    unittest.main()