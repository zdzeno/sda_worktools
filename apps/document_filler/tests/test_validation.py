"""Tests for Romanian PV validation helpers and typed render context."""

from __future__ import annotations

import unittest
from datetime import date

from document_filler.models import (
    DateRangeConfig,
    FieldDefinition,
    FieldSchema,
    PvSerialConfig,
)
from document_filler.services.context import ValidationError, build_render_context
from document_filler.services.validation import (
    compose_period_from_dates,
    compose_pv_line,
    format_month_year,
    format_ro_date,
    format_trimester_year,
    parse_ro_date,
    split_pv_sample,
    validate_amount,
    validate_ro_date,
)


class RoDateTests(unittest.TestCase):
    def test_parse_and_format_round_trip(self) -> None:
        self.assertEqual(parse_ro_date("23.10.2026"), date(2026, 10, 23))
        self.assertEqual(format_ro_date(date(2026, 10, 23)), "23.10.2026")

    def test_validate_rejects_garbage(self) -> None:
        formatted, err = validate_ro_date("2026-10-23")
        self.assertIsNone(formatted)
        self.assertIsNotNone(err)

    def test_validate_normalizes_padding(self) -> None:
        formatted, err = validate_ro_date("3.9.2026")
        self.assertIsNone(err)
        self.assertEqual(formatted, "03.09.2026")


class AmountTests(unittest.TestCase):
    def test_accepts_romanian_formats(self) -> None:
        for sample in ("526,35 lei", "1.028.796,60", "36,30 lei"):
            normalized, err = validate_amount(sample)
            self.assertIsNone(err, msg=sample)
            self.assertEqual(normalized, sample)

    def test_rejects_invalid(self) -> None:
        normalized, err = validate_amount("not-a-sum")
        self.assertIsNone(normalized)
        self.assertIsNotNone(err)


class PvLineTests(unittest.TestCase):
    def test_split_pv_sample(self) -> None:
        pattern, serial = split_pv_sample("Nr. 28371 din 23.10.2026") or ("", "")
        self.assertEqual(serial, "28371")
        self.assertEqual(
            compose_pv_line("28371", "23.10.2026", pattern),
            "Nr. 28371 din 23.10.2026",
        )

    def test_compose_credidam_style(self) -> None:
        line = compose_pv_line("28370", "23.10.2026", "{serial} din {date}")
        self.assertEqual(line, "28370 din 23.10.2026")


class PeriodTests(unittest.TestCase):
    def test_compose_day_to_day_month_year(self) -> None:
        period = compose_period_from_dates(
            date(2026, 9, 1),
            date(2026, 9, 30),
            "{start}-{end}",
            start_part="day",
            end_part="day_month_year",
        )
        self.assertEqual(period, "01-30.09.2026")

    def test_compose_day_month_dot_style(self) -> None:
        period = compose_period_from_dates(
            date(2026, 9, 1),
            date(2026, 9, 30),
            "{start}-{end}",
            start_part="day_month_dot",
            end_part="day_month_year",
        )
        self.assertEqual(period, "01.09.-30.09.2026")

    def test_month_year_format_and_helper(self) -> None:
        self.assertEqual(format_month_year(date(2026, 9, 1), "upper"), "SEPTEMBRIE 2026")
        self.assertEqual(format_month_year(date(2026, 10, 1), "title"), "Octombrie 2026")
        period = compose_period_from_dates(
            date(2026, 10, 1),
            date(2026, 10, 31),
            "{month_year}",
            month_name_style="title",
        )
        self.assertEqual(period, "Octombrie 2026")

    def test_trimester_year_helper(self) -> None:
        self.assertEqual(format_trimester_year(date(2026, 7, 1)), "trimestrul III 2026")
        self.assertEqual(format_trimester_year(date(2026, 4, 1)), "trimestrul II 2026")
        self.assertEqual(format_trimester_year(date(2026, 1, 15)), "trimestrul I 2026")
        self.assertEqual(format_trimester_year(date(2026, 12, 31)), "trimestrul IV 2026")


class TypedContextTests(unittest.TestCase):
    def _cerbul_schema(self) -> FieldSchema:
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
                    key="perioada_servicii",
                    label="Perioada",
                    type="date_range",
                    required=True,
                    date_range=DateRangeConfig(
                        format="{start}-{end}",
                        start_part="day_month_dot",
                        end_part="day_month_year",
                    ),
                ),
            ),
        )

    def test_build_context_composes_pv_and_period(self) -> None:
        schema = self._cerbul_schema()
        values = {
            "numar_pv_serial": "28371",
            "data_convocare": "23.10.2026",
            "perioada_servicii__start": "01.09.2026",
            "perioada_servicii__end": "30.09.2026",
        }
        ctx = build_render_context(schema, values)
        self.assertEqual(ctx["numar_pv"], "Nr. 28371 din 23.10.2026")
        self.assertEqual(ctx["data_convocare"], "23.10.2026")
        self.assertEqual(ctx["perioada_servicii"], "01.09.-30.09.2026")

    def test_missing_required_raises_validation_error(self) -> None:
        schema = self._cerbul_schema()
        with self.assertRaises(ValidationError):
            build_render_context(schema, {"numar_pv_serial": "", "data_convocare": ""})

    def test_date_range_emits_spelled_month(self) -> None:
        schema = FieldSchema(
            template_id="test",
            label="Test",
            category="PV",
            fields=(
                FieldDefinition(
                    key="perioada_servicii",
                    label="Perioada",
                    type="date_range",
                    required=True,
                    date_range=DateRangeConfig(
                        format="{start}-{end}",
                        start_part="day",
                        end_part="day_month_year",
                        month_name_key="luna_an",
                        month_name_style="upper",
                    ),
                ),
            ),
        )
        ctx = build_render_context(
            schema,
            {
                "perioada_servicii__start": "01.09.2026",
                "perioada_servicii__end": "30.09.2026",
            },
        )
        self.assertEqual(ctx["perioada_servicii"], "01-30.09.2026")
        self.assertEqual(ctx["luna_an"], "SEPTEMBRIE 2026")

    def test_date_range_emits_trimester(self) -> None:
        schema = FieldSchema(
            template_id="test",
            label="Test",
            category="PV",
            fields=(
                FieldDefinition(
                    key="perioada_servicii",
                    label="Perioada",
                    type="date_range",
                    required=True,
                    date_range=DateRangeConfig(
                        format="{start}-{end}",
                        start_part="day_month",
                        end_part="day_month_year",
                        trimester_key="trimestru_an",
                    ),
                ),
            ),
        )
        ctx = build_render_context(
            schema,
            {
                "perioada_servicii__start": "01.07.2026",
                "perioada_servicii__end": "30.09.2026",
            },
        )
        self.assertEqual(ctx["perioada_servicii"], "01.07-30.09.2026")
        self.assertEqual(ctx["trimestru_an"], "trimestrul III 2026")


if __name__ == "__main__":
    unittest.main()