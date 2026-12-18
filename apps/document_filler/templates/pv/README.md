# PV templates (`templates/pv/`)

Proces-verbal (PV) Word templates for **SDA Document Filler**, prepared for [docxtpl](https://docxtpl.readthedocs.io/) rendering.

## Layout

```text
templates/pv/
├── README.md                 # this file
├── manifest.yaml             # category, groups, template ids, Drive mapping
├── _sources/                 # unmodified downloads from Drive (reference)
│   └── *.docx
└── <template_id>/
    ├── template.docx         # docxtpl-ready ({{ field_key }} in bold positions)
    └── fields.schema.yaml    # sidecar field definitions for the GUI (later)
```

## Conventions

| Source signal | Repo representation |
|---------------|---------------------|
| **Bold** text in Word | Jinja placeholder `{{ key }}` in `template.docx` |
| Rare / stable values (contract nr., PDG/DGI decision, licență) | `default_from_settings: true` in `fields.schema.yaml` (overridable per run) |
| Human uncertain extractions | `human_review: true` + `review_reason` in schema |

## Field types (`fields.schema.yaml`)

The GUI reads `type` on each field. Typed fields are validated before export; required empty fields show a warning in the form.

| `type` | Behaviour |
|--------|-----------|
| `string` (default) | Free text (`QLineEdit`). |
| `date` | Date picker; values in context are **DD.MM.YYYY** for docxtpl. |
| `amount` | Monetary text (lei): thousands `.`, decimals `,`, optional ` lei` suffix. |
| `date_range` | Two date pickers (început / sfârșit). Composed with `date_range.format` and optional `start_part` / `end_part` (see below). `month_name_key` also writes a spelled Romanian month from the start date. `trimester_key` writes `trimestrul I–IV YYYY`. Format `{month_year}` makes the field value itself that month name. Templates stay period-agnostic: the user fills the range each time. |
| `pv_serial` | User enters **only the serial**; `pv_serial.pattern` + `data_convocare` fill `pv_serial.context_key` (usually `numar_pv`, e.g. `Nr. 28371 din 23.10.2026`). |
| `mirror` | No input; copies `mirror.source_key` from context (duplicate placeholders in Word). |

### PV number + convocation date

Use a `pv_serial` field (form key `numar_pv_serial`) and a required `date` field `data_convocare`. Changing the convocation date updates the PV line preview and export; the date is not typed twice.

Example:

```yaml
- key: numar_pv_serial
  label: Număr PV
  type: pv_serial
  required: true
  pv_serial:
    context_key: numar_pv
    date_field: data_convocare
    pattern: "Nr. {serial} din {date}"
- key: data_convocare
  label: Data convocării
  type: date
  required: true
```

### Service period (`date_range`)

`start_part` / `end_part` control how picker dates become text:

| `start_part` | Example fragment |
|--------------|------------------|
| `day` | `01` |
| `day_month` | `01.07` |
| `day_month_dot` | `01.09.` |
| `full` | `01.09.2026` |

| `end_part` | Example fragment |
|------------|------------------|
| `day_month_year` | `30.09.2026` |
| `full` | `30.09.2026` |

```yaml
- key: perioada_servicii
  label: Perioada servicii
  type: date_range
  required: true
  date_range:
    format: "{start}-{end}"
    start_part: day_month_dot
    end_part: day_month_year
```

**Sub-categories** (see `manifest.yaml`):

- `document` — single PV for a month/channel/internet delivery
- `document_set` — trimestrial packages (TRIM II/III, BMAT diferențe, facturare)

## Regenerating templates

From the repository root (requires `python-docx` and `pyyaml`):

```bash
python scripts/analyze_pv_docx.py apps/document_filler/templates/pv/_sources/<file>.docx
python scripts/analyze_pv_docx.py --convert \
  --template-id <id> \
  --label "Titlu în română" \
  --out-dir apps/document_filler/templates/pv/<template_id> \
  apps/document_filler/templates/pv/_sources/<file>.docx
```

Analysis prints bold-run counts and flags ambiguous keys for review. Use `--json` for machine-readable proposals.

## Status

Sixteen templates are converted under their `<template_id>/` folders, including **VISARTA** and **DACIN-SARA**. Drive downloads live in `_sources/`; the UCMR TVR Plus template uses a LibreOffice conversion from `.doc` to `.docx` beside the original.

Source folder on Drive: `04/documente munca/Templates PV` (folder id `1hDrjjtWRCWihf8_uAoFvqu0DvOarRonp`).