"""PDF conversion tests (mocked; no LibreOffice required on CI)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from document_filler.services import pdf_export


class PdfExportTests(unittest.TestCase):
    def test_convert_uses_docx2pdf_when_available(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            docx = Path(tmp) / "a.docx"
            docx.write_bytes(b"fake-docx")
            pdf = Path(tmp) / "a.pdf"

            def fake_convert(_src: Path, dest: Path) -> None:
                dest.write_bytes(b"%PDF-1.4 mock")

            with (
                mock.patch.object(pdf_export, "_docx2pdf_available", return_value=True),
                mock.patch.object(pdf_export, "_convert_with_docx2pdf", side_effect=fake_convert),
                mock.patch.object(pdf_export, "libreoffice_available", return_value=False),
            ):
                out = pdf_export.convert_docx_to_pdf(docx, pdf)
            self.assertEqual(out, pdf)
            self.assertTrue(pdf.is_file())

    def test_convert_uses_libreoffice_when_docx2pdf_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            docx = Path(tmp) / "report.docx"
            docx.write_bytes(b"fake-docx")
            pdf = Path(tmp) / "report.pdf"

            def fake_lo(src: Path, dest: Path) -> None:
                dest.write_bytes(b"%PDF-1.4 lo")

            with (
                mock.patch.object(pdf_export, "_docx2pdf_available", return_value=False),
                mock.patch.object(pdf_export, "libreoffice_available", return_value=True),
                mock.patch.object(
                    pdf_export,
                    "_convert_with_libreoffice",
                    side_effect=fake_lo,
                ),
            ):
                out = pdf_export.convert_docx_to_pdf(docx, pdf)
            self.assertEqual(out, pdf)

    def test_convert_raises_when_no_backend(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            docx = Path(tmp) / "a.docx"
            docx.write_bytes(b"x")
            with (
                mock.patch.object(pdf_export, "_docx2pdf_available", return_value=False),
                mock.patch.object(pdf_export, "libreoffice_available", return_value=False),
            ):
                with self.assertRaises(pdf_export.PdfConversionError):
                    pdf_export.convert_docx_to_pdf(docx)

    @unittest.skipUnless(pdf_export.libreoffice_available(), "LibreOffice not installed")
    def test_libreoffice_integration_smoke(self) -> None:
        """Optional smoke test when LibreOffice is on PATH."""
        from document_filler.services.filler import render_template
        from document_filler.services.manifest import load_pv_manifest
        from document_filler.services.paths import pv_templates_root
        from document_filler.services.schema import load_field_schema

        manifest = load_pv_manifest()
        template = manifest.template_by_id("ucmr-ada-internet-cerbul-de-aur")
        self.assertIsNotNone(template)
        assert template is not None
        schema = load_field_schema(pv_templates_root() / template.id / "fields.schema.yaml")
        context = {field.key: field.sample or "x" for field in schema.fields}
        with tempfile.TemporaryDirectory() as tmp:
            docx = render_template(
                template,
                pv_templates_root() / template.id,
                context,
                Path(tmp),
                filename="out.docx",
            )
            pdf = pdf_export.convert_docx_to_pdf(docx)
            self.assertGreater(pdf.stat().st_size, 500)


if __name__ == "__main__":
    unittest.main()