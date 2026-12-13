"""Convert filled .docx files to PDF (docx2pdf on Windows, LibreOffice elsewhere)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path


class PdfConversionError(RuntimeError):
    """Raised when no backend can produce a PDF."""


def _docx2pdf_available() -> bool:
    if sys.platform != "win32":
        return False
    try:
        import docx2pdf  # noqa: F401, PLC0415
    except ImportError:
        return False
    return True


def _libreoffice_executable() -> str | None:
    env = os.environ.get("LIBREOFFICE_PATH") or os.environ.get("SOFFICE_PATH")
    if env:
        candidate = Path(env)
        if candidate.is_file():
            return str(candidate)
        joined = candidate / "soffice"
        if joined.is_file():
            return str(joined)
        joined_exe = candidate / "soffice.exe"
        if joined_exe.is_file():
            return str(joined_exe)

    for name in ("soffice", "libreoffice"):
        found = shutil.which(name)
        if found:
            return found

    if sys.platform == "win32":
        program_files = os.environ.get("ProgramFiles", r"C:\Program Files")
        for sub in (
            Path(program_files) / "LibreOffice" / "program" / "soffice.exe",
            Path(program_files) / "LIBRE~1" / "program" / "soffice.exe",
        ):
            if sub.is_file():
                return str(sub)
    return None


def libreoffice_available() -> bool:
    return _libreoffice_executable() is not None


def pdf_backend_description() -> str:
    parts: list[str] = []
    if _docx2pdf_available():
        parts.append("docx2pdf (Microsoft Word)")
    if libreoffice_available():
        parts.append("LibreOffice headless")
    if not parts:
        return "none (install docx2pdf on Windows or LibreOffice)"
    return ", ".join(parts)


def convert_docx_to_pdf(docx_path: Path, pdf_path: Path | None = None) -> Path:
    """Render ``docx_path`` to PDF and return the PDF path."""
    docx_path = docx_path.resolve()
    if not docx_path.is_file():
        msg = f"Missing document: {docx_path}"
        raise FileNotFoundError(msg)

    target = pdf_path or docx_path.with_suffix(".pdf")
    target = target.resolve()
    target.parent.mkdir(parents=True, exist_ok=True)

    errors: list[str] = []

    if _docx2pdf_available():
        try:
            _convert_with_docx2pdf(docx_path, target)
            if target.is_file() and target.stat().st_size > 0:
                return target
            errors.append("docx2pdf did not create a PDF file")
        except OSError as exc:
            errors.append(f"docx2pdf: {exc}")

    if libreoffice_available():
        try:
            _convert_with_libreoffice(docx_path, target)
            if target.is_file() and target.stat().st_size > 0:
                return target
            errors.append("LibreOffice did not create a PDF file")
        except OSError as exc:
            errors.append(f"LibreOffice: {exc}")

    detail = "; ".join(errors) if errors else "no PDF backend available"
    raise PdfConversionError(
        f"Could not convert to PDF ({detail}). "
        "On Windows, install optional dependency docx2pdf (requires Word). "
        "On Linux/macOS, install LibreOffice and ensure `soffice` is on PATH, "
        "or set LIBREOFFICE_PATH."
    )


def _convert_with_docx2pdf(docx_path: Path, pdf_path: Path) -> None:
    from docx2pdf import convert

    convert(str(docx_path), str(pdf_path))


def _convert_with_libreoffice(docx_path: Path, pdf_path: Path) -> None:
    soffice = _libreoffice_executable()
    if not soffice:
        msg = "LibreOffice executable not found"
        raise PdfConversionError(msg)

    out_dir = pdf_path.parent
    completed = subprocess.run(
        [
            soffice,
            "--headless",
            "--nologo",
            "--nofirststartwizard",
            "--convert-to",
            "pdf",
            "--outdir",
            str(out_dir),
            str(docx_path),
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    if completed.returncode != 0:
        stderr = (completed.stderr or completed.stdout or "").strip()
        msg = f"LibreOffice failed (exit {completed.returncode}): {stderr}"
        raise PdfConversionError(msg)

    expected = out_dir / f"{docx_path.stem}.pdf"
    if expected != pdf_path and expected.is_file():
        if pdf_path.exists():
            pdf_path.unlink()
        expected.replace(pdf_path)