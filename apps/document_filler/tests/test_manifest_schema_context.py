"""Unit tests for manifest, schema loading, and render context (no Qt)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from document_filler.models import FieldDefinition, FieldSchema
from document_filler.services.context import (
    build_render_context,
    collect_settings_updates,
    initial_field_values,
)
from document_filler.services.filler import render_template
from document_filler.services.manifest import load_pv_manifest
from document_filler.services.manifest import load_pv_manifest as reload_manifest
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
        self.assertEqual(len(converted), 14)
        ids = {t.id for t in converted}
        self.assertIn("ucmr-ada-internet-cerbul-de-aur", ids)
        self.assertIn("credidam-cfpd-internet-tvrplus", ids)
        self.assertIn("ucmr-ada-trim-iii-bmat", ids)
        self.assertIn("ucmr-ada-internet-tvrplus", ids)
        inventory_only = [
            t for g in manifest.groups for t in g.templates if t.status == "inventory_only"
        ]
        self.assertEqual(
            {t.id for t in inventory_only},
            {"dacin-sara-ds-receptie-trim-ii", "visarta-trim-iii"},
        )

    def test_groups_with_converted_non_empty(self) -> None:
        manifest = load_pv_manifest()
        groups = manifest.groups_with_converted()
        self.assertGreaterEqual(len(groups), 2)
        for group in groups:
            self.assertTrue(group.converted_templates())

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
        self.assertIn("numar_pv", keys)
        self.assertIn("data_convocare", keys)


class ContextTests(unittest.TestCase):
    def _sample_schema(self) -> FieldSchema:
        return FieldSchema(
            template_id="test",
            label="Test",
            category="PV",
            fields=(
                FieldDefinition(
                    key="numar_pv",
                    label="Număr PV",
                    type="string",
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
        self.assertEqual(values["numar_pv"], "")

    def test_build_context_strips_and_validates(self) -> None:
        schema = self._sample_schema()
        with self.assertRaises(ValueError):
            build_render_context(schema, {"numar_pv": "  ", "contract_nr": "x"})

        ctx = build_render_context(schema, {"numar_pv": " 28371 ", "contract_nr": "x"})
        self.assertEqual(ctx["numar_pv"], "28371")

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
        manifest = reload_manifest()
        template = manifest.template_by_id("ucmr-ada-internet-cerbul-de-aur")
        self.assertIsNotNone(template)
        assert template is not None
        schema_path = pv_templates_root() / template.id / "fields.schema.yaml"
        schema = load_field_schema(schema_path)
        context = {field.key: field.sample or field.key for field in schema.fields}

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


if __name__ == "__main__":
    unittest.main()