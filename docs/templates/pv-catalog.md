# PV template catalog (first pass)

Category **PV** (Proces Verbal) — inventory from Google Drive folder **Templates PV** (`1hDrjjtWRCWihf8_uAoFvqu0DvOarRonp`), cross-linked to `apps/document_filler/templates/pv/manifest.yaml`.

## Converted in repo (docxtpl + schema)

| Template id | Romanian title (from file) | Sub-category | Unique keys | Review flags |
|-------------|-------------------------------|--------------|-------------|----------------|
| `copyro-trim-iii` | PV trim III COPYRO | document_set | 14 | 4 |
| `credidam-cfpd-internet-tvrplus` | Proces verbal CREDIDAM CFPD septembrie (TVR Plus) | document | 10 | 0 |
| `credidam-internet-cerbul` | Proces verbal CREDIDAM — internet (Cerbul) | document | 12 | 1 |
| `credidam-trim-iii` | PV trim III CREDIDAM | document_set | 18 | 3 |
| `mediaforest-lunar` | PV MEDIAFOREST — lunar | document | 24 | 19 |
| `ucmr-ada-internet-cerbul-de-aur` | PROCES VERBAL UCMR-ADA internet — Cerbul de Aur | document | 8 | 0 |
| `ucmr-ada-internet-tvrplus` | PROCES VERBAL UCMR-ADA internet — TVR Plus | document | 8 | 0 |
| `ucmr-ada-trim-ii` | PROCES verbal TRIM II UCMR ADA | document_set | 18 | 0 |
| `ucmr-ada-trim-ii-bmat-diferenta` | Raportări TRIM II — diferență BMAT | document_set | 46 | 12 |
| `ucmr-ada-trim-iii-bmat` | PROCES verbal TRIM III UCMR ADA (+ BMAT) | document_set | 30 | 0 |
| `unart-receptie-trim-iii` | PV UNART recepție TRIM III | document_set | 12 | 3 |
| `upfr-comision-copie-privata-trim-iii` | PV Comision Copie Privată TRIM III | document_set | 20 | 10 |
| `upfr-fact-trim-iii` | PV fact trim III | document_set | 15 | 2 |
| `upfr-internet` | PV Internet (lunar) | document | 6 | 1 |

Sidecar schemas live beside each template: `fields.schema.yaml`. Entries with `human_review: true` need Zeno's pass on **field keys** (not only labels). Settings-backed defaults are marked `default_from_settings: true` when the analyzer sees contract/licență/PDG context (may include false positives — trim in review).

**TVR Plus (UCMR online):** Drive ships `tvr.plus.doc`; repo keeps the original under `_sources/` and a LibreOffice-derived `.docx` used for conversion.

## Drive inventory not yet converted

Deferred groups (**DACIN SARA**, **VISARTA**) per catalog rules — remain `inventory_only` in `manifest.yaml`:

| Group | File name | Notes |
|-------|-----------|--------|
| DACIN SARA | PV DS receptie trim II 2026.docx | document_set |
| VISARTA | PV trim III 2026.docx | document_set |

## Field patterns (observed)

Across UCMR / CREDIDAM PVs, bold fill-ins usually include:

- **Număr PV** — `Nr. <SDA> din <dată>`
- **Data convocării** — data comisiei
- **Perioada servicii** — interval raportat (`01.09.-30.09.2026`, trimestre)
- **Valoare** — sumă în lei (TVA inclus)
- **Factură furnizor** — ex. `2025UCM-11699`, `CRD599328`
- **Data Factura furnizor** - ex. `01.01.2026`
- **Referințe documente SDA** — perechi `nr./dată` în blocuri compuse.
  - Pentru non-online si PV-uri altele decat MEDIAFOREST si coipie privata, exista:
    - De obicei trei adrese SDA ce contin raportarile (excepti -  exista cazuri in care exita una singura: ex. DACIN SARA, COPYRO, VISARTA)
    - O adresa DE cu baza de calcul
    - O adresa SDA cu ponderea si remuneratia calculata
  - Pentru online exista una sau doua adrese SDA (in cazul Credidam)

### Ignorabile (nu sunt câmpuri de completat)

- **Concluzii** — propoziții lungi bold (rămân fixe în șablon; analyzerul nu le expune ca placeholderi)

Trimestrial **document_set** templates add more reference blocks and BMAT percentage lines than single **document** internet PVs.

## Tooling

`scripts/analyze_pv_docx.py` — scan bold runs, propose keys, `--convert` to emit `template.docx` + `fields.schema.yaml`.

See also: `apps/document_filler/templates/pv/README.md`.