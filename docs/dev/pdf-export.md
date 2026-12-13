# PDF export, print, and preview (document filler)

Filled documents are always rendered to **`.docx`** first (`docxtpl`). PDF and print use a second step that converts that file to PDF.

## Backends

| Platform | Preferred | Fallback |
|----------|-----------|----------|
| **Windows (office PC)** | [docx2pdf](https://pypi.org/project/docx2pdf/) (uses **Microsoft Word**) | LibreOffice `soffice --headless` |
| **Linux / macOS (dev)** | LibreOffice headless | — |

The app picks the first backend that is installed. Conversion logic lives in `document_filler.services.pdf_export`.

### Windows — optional Poetry group

On a dev machine with Word installed:

```bash
poetry install --with pdf
```

This adds `docx2pdf` (and its Windows dependencies). **Word must be installed**; docx2pdf automates Word for conversion.

For the USB/offline workflow, install the same optional packages when preparing the `.venv` at home (see [offline-usb-windows.md](offline-usb-windows.md)).

### LibreOffice headless

Install LibreOffice and ensure `soffice` is on `PATH`, or set:

- `LIBREOFFICE_PATH` — directory containing `soffice` / `soffice.exe`, or the full path to the executable
- `SOFFICE_PATH` — same meaning (alias)

Example (Linux):

```bash
soffice --headless --convert-to pdf --outdir /tmp /tmp/filled.docx
```

On a corporate PC without admin rights, a portable LibreOffice build in the user profile is a common IT-approved option; point `LIBREOFFICE_PATH` at its `program` folder.

## GUI behaviour

- **Export Word** — unchanged; writes `.docx` to the chosen folder.
- **Export PDF** — fills `.docx`, converts to PDF alongside it (same basename).
- **Print** — fills `.docx`, converts to a temporary PDF, opens the **Qt print dialog**, and prints via `QPdfDocument` (no network).
- **Preview last export** — in-app PDF viewer when the last export was PDF; otherwise opens the file with the OS default app.
- **Open after export** — optional checkbox on Word/PDF export.

## CI / tests

Unit tests mock converters so CI does not need Word or LibreOffice. An integration test runs only when `soffice` is detected (`test_libreoffice_integration_smoke`).

## Frozen builds (future)

When packaging with PyInstaller, bundle nothing extra for PDF unless you ship LibreOffice separately. On Windows targets, document that end users need Word (for docx2pdf) or LibreOffice; signing and redistributing LibreOffice is an IT decision outside this repo.