# Offline USB workflow (Windows, no admin)

Copy **sda_worktools** from a machine where you can install dependencies to a USB drive, then run **SDA Document Filler** on a **corporate Windows PC** that has Python on PATH but **blocks pip/PyPI** and does not grant admin rights.

**Office launch:** use `scripts\run-document-filler.cmd`. Many office PCs set PowerShell **ExecutionPolicy Restricted** (and you cannot change it without admin), so `.\scripts\run-document-filler.ps1` is **blocked**. That is expected.

Paths in examples use quotes so folders with spaces or `&` work in PowerShell and `cmd`. Drive and folder **casing may differ** between machines or Explorer vs what you type (`D:\Zeno Hard\Software` vs `D:\Zeno HaRD\SOFTWARE`); the launchers resolve Python from their own directory and Windows path checks are case-insensitive.

## Overview

| Phase | Where | Network | What you do |
|-------|--------|---------|-------------|
| **Prepare** | Home (or any machine with Poetry/pip) | Internet OK | Clone repo, create in-project `.venv`, smoke test |
| **Copy** | USB stick | — | Copy the **entire** repo folder including `.venv` |
| **Run** | Office PC | pip/PyPI blocked | Fix editable-install paths, launch GUI **without** pip |

You do **not** run `poetry install`, `pip install`, or `make install` on the office PC.

---

## 1. Prepare at home

### 1.1 Clone the repository

```powershell
git clone https://github.com/zdzeno/sda_worktools.git "C:\Dev\sda_worktools"
cd "C:\Dev\sda_worktools"
```

### 1.2 Create an in-project virtualenv and install dependencies

**Recommended (Poetry):**

```powershell
poetry config virtualenvs.in-project true
poetry install
```

This creates `.venv` in the repo root and installs locked versions from `poetry.lock`.

**Fallback (pip + venv)** if Poetry is not available:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install "PySide6==6.8.1" "docxtpl==0.19.0" "python-docx==1.1.2" "jinja2==3.1.4"
pip install -e "apps/document_filler"
```

Versions match `[tool.poetry.dependencies]` in `pyproject.toml`. Dev-only tools (`ruff`, `pyyaml`) are optional on the USB copy if you only need the GUI.

For **PDF export on Windows**, also install the optional `pdf` group at home (`poetry install --with pdf`, or `pip install docx2pdf` with Word installed). See [pdf-export.md](pdf-export.md).

### 1.3 Smoke test (no GUI window required)

```powershell
.\.venv\Scripts\python.exe -c "from lxml import etree; from document_filler.gui import DocumentFillerWindow; from document_filler.main import main; print('smoke ok', etree.LXML_VERSION)"
```

Optional: open the desktop window once to confirm Qt works:

```powershell
.\.venv\Scripts\python.exe -c "from document_filler.main import run; run()"
```

Or from the repo root:

```powershell
poetry run document-filler
```

---

## 2. Copy to USB

1. Safely close any terminals using the venv.
2. Copy the **whole** `sda_worktools` folder to the USB drive, including:
   - `.venv` (hidden; enable “Show hidden items” in Explorer if needed)
   - native files under `.venv\Lib\site-packages\lxml\*.pyd` (see [lxml native wheels](#lxml-native-wheels-must-be-intact))
   - `apps/`, `poetry.lock`, `pyproject.toml`, `scripts/`, templates under `apps/document_filler/templates/`, etc.
3. Use a folder name without awkward characters if you can (e.g. `sda_worktools`). If the path contains spaces or `&`, always quote it in commands (see below). Do not re-type a different spelling or casing of an existing folder unless you intend a new path; the launchers themselves tolerate casing differences.

Example USB layout:

```text
E:\sda_worktools\
├── .venv\
├── apps\
│   └── document_filler\
├── poetry.lock
├── pyproject.toml
├── scripts\
│   ├── run-document-filler.ps1
│   └── run-document-filler.cmd
└── ...
```

### lxml native wheels must be intact

Do **not** vendor or reinstall `lxml` on the office PC (no pip). `docxtpl` / `python-docx` import `lxml.etree`, which is a compiled Windows extension (`*.pyd`). A USB copy that skips hidden files, “empty” folders, or binary extensions can leave Python and the app importable while `lxml` is broken:

```text
ImportError: cannot import name 'etree' from 'lxml'
```

That can happen even when `.\.venv\Scripts\python.exe -m document_filler.main` finds the interpreter.

**Repair at home** (pip allowed), then recopy the **full** `.venv`:

```powershell
cd "C:\Dev\sda_worktools"
.\.venv\Scripts\python.exe -m pip install --force-reinstall lxml
.\.venv\Scripts\python.exe -c "from lxml import etree; print('lxml ok', etree.LXML_VERSION)"
```

On the USB, confirm `.venv\Lib\site-packages\lxml\` contains the `*.pyd` files (for example `etree.*.pyd`) before taking the stick to the office. Copying only `Scripts\python.exe` or a partial `site-packages` is not enough.

---

## 3. Office PC: fix paths (do not use pip)

Assume the repo is on the USB as `E:\Work\sda_worktools` (your drive letter and path will differ).

```powershell
cd "E:\Work\sda_worktools"
```

### 3.1 Do not install packages

- Do **not** run `pip install`, `poetry install`, or `make install`.
- Corporate firewalls often block PyPI; installs would fail anyway.

### 3.2 Fix the editable-install `.pth` file

Poetry/pip editable installs record the **absolute path** from the machine where you ran `install`. When the repo moves to another drive or folder, Python may fail to import `document_filler` until you update that pointer.

1. Open `.venv\Lib\site-packages\` in Notepad or your editor.
2. Find the `.pth` file for this project (commonly `sda_worktools.pth` or a similarly named `*.pth` that contains your old home path).
3. Replace its contents with **one line**: the full path to the package root on the USB, i.e. the folder that contains the `document_filler` Python package:

   ```text
   E:\Work\sda_worktools\apps\document_filler
   ```

   Use your real drive letter and path. Forward slashes also work on Windows:

   ```text
   E:/Work/sda_worktools/apps/document_filler
   ```

4. Save the file.

### 3.3 Optional: fix `.venv\pyvenv.cfg` if Python location changed

If the office PC uses a different Python build than home (e.g. different `C:\Users\...\AppData\Local\Programs\Python\Python312\`), open `.venv\pyvenv.cfg` and set `home` to the directory that contains `python.exe` on **this** PC, for example:

```ini
home = C:\Users\you\AppData\Local\Programs\Python\Python312
include-system-site-packages = false
version = 3.12.0
```

Adjust `version` to match. If launches fail with errors about a missing base interpreter, recreate the venv only on a machine where pip works; on the office PC you can only patch `home` when a compatible Python is already installed for your user.

---

## 4. Launch Document Filler

### Prefer `.cmd` on the office PC

PowerShell **ExecutionPolicy Restricted** blocks `.ps1` scripts. Use the cmd launcher (double-click in Explorer, or run from `cmd.exe`). It locates the venv at `%~dp0..\.venv\Scripts\python.exe` (repo-root `.venv`, not `scripts\.venv`) and runs `-m document_filler.main`. After ExecutionPolicy blocks `.ps1`, you can also drop a desktop shortcut to `scripts\run-document-filler.cmd`.

```cmd
cd /d "E:\Work\sda_worktools"
scripts\run-document-filler.cmd
```

Or:

```cmd
"E:\Work\sda_worktools\scripts\run-document-filler.cmd"
```

You can also invoke Python yourself. In PowerShell, `.\` is required before relative paths:

```powershell
cd "E:\Work\sda_worktools"
.\.venv\Scripts\python.exe -m document_filler.main
```

**PowerShell helper** (only if ExecutionPolicy allows local scripts; otherwise it is blocked):

```powershell
.\scripts\run-document-filler.ps1
```

### Entry points that work

| Command | GUI starts? |
|---------|-------------|
| `.\.venv\Scripts\document-filler.exe` (if present) | Yes |
| `.\.venv\Scripts\python.exe -c "from document_filler.main import run; run()"` | Yes |
| `.\.venv\Scripts\python.exe -m document_filler` | Yes (`__main__.py`) |
| `.\.venv\Scripts\python.exe -m document_filler.main` | Yes (after `main.py` `__main__` guard) |

Avoid relying on a global `python` on PATH unless you know it is the same version as the venv.

### PowerShell pitfall

Wrong (PowerShell does not run `.\.venv\...` without the `.\` prefix for relative paths):

```powershell
.venv\Scripts\python.exe -c "..."
```

Right:

```powershell
.\.venv\Scripts\python.exe -c "..."
```

---

## 5. Troubleshooting

| Symptom | Likely cause | What to try |
|---------|----------------|-------------|
| `.ps1` blocked / “running scripts is disabled” | ExecutionPolicy Restricted | Expected; use `scripts\run-document-filler.cmd` |
| `Virtualenv Python not found: ...\scripts\...venv\...` | Old `.cmd` joined `..` and `.venv` without a backslash | Update launchers; path must be `%~dp0..\.venv\Scripts\python.exe` |
| `ModuleNotFoundError: document_filler` | Stale `.pth` path | Section 3.2 |
| Error referencing old `C:\...` path | Same | Edit `.pth` to USB `apps\document_filler` |
| `No Python at '...'` in venv | Wrong `home` in `pyvenv.cfg` | Section 3.3 |
| `ImportError: cannot import name 'etree' from 'lxml'` | USB copy missing `lxml\*.pyd` | At home: `pip install --force-reinstall lxml`, then recopy the **full** `.venv` including `Lib\site-packages\lxml\*.pyd`. Do not pip-install on the office PC. |
| Qt/platform plugin errors | Missing VC runtime or GPU policy | IT may need to allow bundled DLLs; long-term use frozen binary (see project context) |
| pip/timeouts on office PC | Firewall | Expected; do not use pip on office PC |

---

## 6. Long-term distribution

This USB workflow is for **developers and power users** who already have a user-level Python on the office PC. For colleagues without Python, the project target is a **frozen desktop binary** (PyInstaller or similar) that does not require Poetry, pip, or a venv. See the Cursor Project context doc for office constraints.