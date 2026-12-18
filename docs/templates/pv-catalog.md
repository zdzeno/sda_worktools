# PV template catalog (first pass)

Category **PV** (Proces Verbal) — inventory from Google Drive folder **Templates PV** (`1hDrjjtWRCWihf8_uAoFvqu0DvOarRonp`), cross-linked to `apps/document_filler/templates/pv/manifest.yaml`.

## Converted in repo (docxtpl + schema)

| Template id | Picker label | Sub-category |
|-------------|----------------|--------------|
| `copyro-trim-iii` | COPYRO | document_set |
| `credidam-cfpd-internet-tvrplus` | CREDIDAM — CFPD (TVR / tvrplus.ro) | document |
| `credidam-internet-cerbul` | CREDIDAM — internet (Cerbul de Aur) | document |
| `credidam-trim-iii` | CREDIDAM | document_set |
| `dacin-sara-ds-receptie-trim-ii` | DACIN-SARA | document_set |
| `mediaforest-lunar` | Mediaforest — lunar | document |
| `ucmr-ada-internet-cerbul-de-aur` | UCMR-ADA — internet (Cerbul de Aur) | document |
| `ucmr-ada-internet-tvrplus` | UCMR-ADA — internet (TVR Plus) | document |
| `ucmr-ada-trim-ii` | UCMR-ADA — simplu | document_set |
| `ucmr-ada-trim-ii-bmat-diferenta` | UCMR-ADA — doar BMAT (diferență) | document_set |
| `ucmr-ada-trim-iii-bmat` | UCMR-ADA — + BMAT | document_set |
| `unart-receptie-trim-iii` | UNART | document_set |
| `upfr-comision-copie-privata-trim-iii` | UPFR — comision copie privată | document_set |
| `upfr-fact-trim-iii` | UPFR — factură | document_set |
| `upfr-internet` | UPFR — internet | document |
| `visarta-trim-iii` | VISARTA | document_set |

Sidecar schemas live beside each template: `fields.schema.yaml`. Entries with `human_review: true` need Zeno's pass on **field keys** (not only labels). Settings-backed defaults are marked `default_from_settings: true` when the analyzer sees contract/licență/PDG context (may include false positives — trim in review).

**TVR Plus (UCMR online):** Drive ships `tvr.plus.doc`; repo keeps the original under `_sources/` and a LibreOffice-derived `.docx` used for conversion.

## Drive inventory

**VISARTA** and **COPYRO** use three addresses in order: playlist SDA, DE (Direcția Economică), remunerații/ponderi. Drive file: `PV trim III 2026 VISARTA`. **DACIN-SARA** is the same playlist pattern plus a fourth SDA present in the Word. Sources: `_sources/pv-trim-iii-2026-visarta.docx`, `_sources/pv-ds-receptie-trim-ii-2026.docx`.

**UPFR comision copie privată** is its own picker group (not radiodifuziuni): notă de compensare plus brut / comision fără TVA / TVA / comision cu TVA / net.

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