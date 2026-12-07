"""docxtpl document rendering."""

from __future__ import annotations

import re
from pathlib import Path

from docxtpl import DocxTemplate

from document_filler.models import TemplateRef


def _safe_output_basename(template: TemplateRef) -> str:
    slug = re.sub(r"[^\w\-]+", "_", template.label, flags=re.UNICODE).strip("_")
    return slug or template.id


def render_template(
    template: TemplateRef,
    template_dir: Path,
    context: dict[str, str],
    output_dir: Path,
    *,
    filename: str | None = None,
) -> Path:
    docx_path = template_dir / "template.docx"
    if not docx_path.is_file():
        msg = f"Missing template.docx in {template_dir}"
        raise FileNotFoundError(msg)

    output_dir.mkdir(parents=True, exist_ok=True)
    out_name = filename or f"{_safe_output_basename(template)}.docx"
    output_path = output_dir / out_name

    doc = DocxTemplate(str(docx_path))
    doc.render(context)
    doc.save(str(output_path))
    return output_path