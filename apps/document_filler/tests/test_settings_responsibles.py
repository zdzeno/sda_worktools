"""Settings CRUD for the responsibles registry (no Qt)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from document_filler.models import FieldDefinition, Responsible
from document_filler.services.responsibles import (
    format_responsible_for_mode,
    responsible_pick_mode,
    suggestion_values_for_mode,
)
from document_filler.services.settings import (
    _invalidate_cache,
    add_responsible,
    get_responsibles,
    load_settings,
    remove_responsible,
    set_responsibles,
    update_responsible,
)


class ResponsiblesSettingsTests(unittest.TestCase):
    def setUp(self) -> None:
        _invalidate_cache()

    def test_empty_registry_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.json"
            self.assertEqual(get_responsibles(path=path), ())
            person = Responsible(id="a1", prenume="Ion", nume="Popescu", functie="Director")
            add_responsible(person, path=path)
            loaded = get_responsibles(path=path)
            self.assertEqual(len(loaded), 1)
            self.assertEqual(loaded[0].nume, "Popescu")

    def test_update_and_remove(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.json"
            person = Responsible(id="x", prenume="A", nume="B", functie="C")
            set_responsibles([person], path=path)
            update_responsible(
                Responsible(id="x", prenume="Ana", nume="B", functie="Șef serviciu"),
                path=path,
            )
            updated = get_responsibles(path=path)[0]
            self.assertEqual(updated.prenume, "Ana")
            self.assertEqual(updated.functie, "Șef serviciu")
            remove_responsible("x", path=path)
            self.assertEqual(get_responsibles(path=path), ())

    def test_load_merges_legacy_settings_without_responsibles(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.json"
            path.write_text(
                json.dumps({"version": 1, "field_defaults": {"k": "v"}}),
                encoding="utf-8",
            )
            data = load_settings(path=path, use_cache=False)
            self.assertEqual(data["field_defaults"], {"k": "v"})
            self.assertEqual(data["responsibles"], [])

    def test_in_memory_cache_for_default_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.json"
            set_responsibles(
                [Responsible(id="1", prenume="X", nume="Y", functie="Z")],
                path=path,
            )
            first = load_settings(path=path, use_cache=False)
            second = load_settings(path=path, use_cache=False)
            first["field_defaults"] = {"mutated": "yes"}
            self.assertNotIn("mutated", second.get("field_defaults", {}))


class ResponsiblePickTests(unittest.TestCase):
    def test_explicit_schema_mode(self) -> None:
        field = FieldDefinition(
            key="any",
            label="Any",
            type="string",
            from_responsibles="name",
        )
        self.assertEqual(responsible_pick_mode(field), "name")

    def test_heuristic_footer_commission_keys(self) -> None:
        name_field = FieldDefinition(
            key="membru_comisie_1_nume",
            label="Membru 1",
            type="string",
        )
        fn_field = FieldDefinition(
            key="membru_comisie_1_functie",
            label="Funcție membru 1",
            type="string",
        )
        line_field = FieldDefinition(
            key="membru_comisie_2",
            label="Membru comisie",
            type="string",
        )
        self.assertEqual(responsible_pick_mode(name_field), "name")
        self.assertEqual(responsible_pick_mode(fn_field), "function")
        self.assertEqual(responsible_pick_mode(line_field), "line")

    def test_suggestions_format(self) -> None:
        people = (
            Responsible(id="1", prenume="Maria", nume="Ionescu", functie="Expert"),
            Responsible(id="2", prenume="Maria", nume="Ionescu", functie="Expert"),
        )
        lines = suggestion_values_for_mode(people, "line")
        self.assertEqual(lines, ("Maria Ionescu — Expert",))
        self.assertEqual(
            format_responsible_for_mode(people[0], "name"),
            "Maria Ionescu",
        )


if __name__ == "__main__":
    unittest.main()