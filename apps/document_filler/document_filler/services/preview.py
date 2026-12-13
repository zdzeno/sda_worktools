"""Open exports in the user's default application."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtPdf import QPdfDocument
from PySide6.QtPdfWidgets import QPdfView
from PySide6.QtWidgets import QDialog, QHBoxLayout, QPushButton, QVBoxLayout, QWidget


def open_in_system_default(path: Path) -> bool:
    """Open ``path`` with the OS handler (Word, Acrobat, etc.)."""
    path = path.resolve()
    if not path.is_file():
        return False
    return QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))


def preview_pdf_dialog(pdf_path: Path, parent: QWidget | None = None) -> None:
    """Simple in-app PDF preview (local file only)."""
    pdf_path = pdf_path.resolve()
    document = QPdfDocument(parent)
    document.load(str(pdf_path))
    if document.status() != QPdfDocument.Status.Ready:
        msg = f"Could not load PDF for preview: {document.error()}"
        raise RuntimeError(msg)

    dialog = QDialog(parent)
    dialog.setWindowTitle(f"Preview — {pdf_path.name}")
    dialog.resize(800, 600)

    view = QPdfView(dialog)
    view.setDocument(document)

    open_external = QPushButton("Open in default app")
    open_external.clicked.connect(lambda: open_in_system_default(pdf_path))
    close_btn = QPushButton("Close")
    close_btn.clicked.connect(dialog.accept)

    buttons = QHBoxLayout()
    buttons.addWidget(open_external)
    buttons.addStretch()
    buttons.addWidget(close_btn)

    layout = QVBoxLayout(dialog)
    layout.addWidget(view)
    layout.addLayout(buttons)
    dialog.exec()


def preview_export(path: Path, parent: QWidget | None = None) -> None:
    """Preview PDF in Qt when possible; otherwise open externally."""
    path = path.resolve()
    if path.suffix.lower() == ".pdf":
        try:
            preview_pdf_dialog(path, parent)
            return
        except RuntimeError:
            pass
    if not open_in_system_default(path):
        msg = f"Could not open {path}"
        raise RuntimeError(msg)