"""Print a PDF file via the Qt print dialog."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSizeF
from PySide6.QtGui import QPageLayout, QPainter
from PySide6.QtPdf import QPdfDocument
from PySide6.QtPrintSupport import QPrintDialog, QPrinter
from PySide6.QtWidgets import QWidget


class PrintCancelled(Exception):
    """User dismissed the print dialog."""


def print_pdf_file(pdf_path: Path, parent: QWidget | None = None) -> None:
    """Open the system print dialog and print all pages of ``pdf_path``."""
    pdf_path = pdf_path.resolve()
    if not pdf_path.is_file():
        msg = f"Missing PDF: {pdf_path}"
        raise FileNotFoundError(msg)

    document = QPdfDocument(parent)
    document.load(str(pdf_path))
    if document.status() != QPdfDocument.Status.Ready:
        msg = f"Could not load PDF for printing: {document.error()}"
        raise RuntimeError(msg)

    printer = QPrinter(QPrinter.PrinterMode.HighResolution)
    dialog = QPrintDialog(printer, parent)
    if dialog.exec() != QPrintDialog.DialogCode.Accepted:
        raise PrintCancelled()

    painter = QPainter()
    if not painter.begin(printer):
        msg = "Could not start print job"
        raise RuntimeError(msg)

    try:
        printable = printer.pageLayout().paintRect(QPageLayout.Unit.Point)
        for page_index in range(document.pageCount()):
            if page_index > 0:
                printer.newPage()
            page_size: QSizeF = document.pagePointSize(page_index)
            if page_size.isEmpty():
                continue
            scale = min(
                printable.width() / page_size.width(),
                printable.height() / page_size.height(),
            )
            painter.save()
            painter.translate(printable.x(), printable.y())
            painter.scale(scale, scale)
            document.render(page_index, painter)
            painter.restore()
    finally:
        painter.end()