"""Regression tests for Windows USB launchers (scripts/*.cmd, *.ps1)."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
CMD_PATH = REPO_ROOT / "scripts" / "run-document-filler.cmd"
PS1_PATH = REPO_ROOT / "scripts" / "run-document-filler.ps1"

# %~dp0 always includes a trailing backslash.
_DP0 = r"D:\Zeno Hard\Software\sda_worktools\scripts" + "\\"


def _set_assignment(text: str, var: str) -> str:
    match = re.search(rf'set\s+"{var}=([^"]+)"', text, flags=re.IGNORECASE)
    if match is None:
        raise AssertionError(f"no set \"{var}=...\" assignment in launcher")
    return match.group(1)


class CmdDotdotConcatSemanticsTests(unittest.TestCase):
    """cmd.exe string-concat: %~dp0.. + .venv becomes scripts\\...venv."""

    def test_missing_separator_produces_scripts_dotdotdotvenv(self) -> None:
        repo_root = _DP0 + ".."
        buggy = repo_root + r".venv\Scripts\python.exe"
        self.assertEqual(
            buggy,
            r"D:\Zeno Hard\Software\sda_worktools\scripts\...venv\Scripts\python.exe",
        )

    def test_backslash_before_venv_stays_repo_root_venv(self) -> None:
        repo_root = _DP0 + ".."
        fixed = repo_root + r"\.venv\Scripts\python.exe"
        self.assertEqual(
            fixed,
            r"D:\Zeno Hard\Software\sda_worktools\scripts\..\.venv\Scripts\python.exe",
        )
        self.assertNotIn(r"scripts\...venv", fixed)

    def test_mixed_case_work_path_still_joins_parent_venv(self) -> None:
        dp0 = r"D:\Zeno HaRD\SOFTWARE\sda_worktools\scripts" + "\\"
        python = (dp0 + "..") + r"\.venv\Scripts\python.exe"
        self.assertNotIn(r"scripts\...venv", python)
        self.assertTrue(python.endswith(r"..\.venv\Scripts\python.exe"))


class CmdLauncherSourceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.text = CMD_PATH.read_text(encoding="utf-8")

    def test_python_assignment_separates_repo_root_from_venv(self) -> None:
        python = _set_assignment(self.text, "PYTHON")
        self.assertEqual(python, r"%REPO_ROOT%\.venv\Scripts\python.exe")
        self.assertNotEqual(python, r"%REPO_ROOT%.venv\Scripts\python.exe")

    def test_expanded_python_path_is_not_scripts_dotdotdotvenv(self) -> None:
        repo_root_expr = _set_assignment(self.text, "REPO_ROOT")
        python_expr = _set_assignment(self.text, "PYTHON")
        repo_root = repo_root_expr.replace("%~dp0", _DP0)
        python = python_expr.replace("%REPO_ROOT%", repo_root).replace("%~dp0", _DP0)
        self.assertNotIn(r"scripts\...venv", python)
        self.assertTrue(
            python.endswith(r"..\.venv\Scripts\python.exe")
            or python.endswith(r"sda_worktools\.venv\Scripts\python.exe"),
            msg=python,
        )

    def test_repo_root_is_parent_of_scripts_dir(self) -> None:
        text_lower = self.text.lower()
        self.assertTrue(
            "%~dp0.." in self.text or "%~dp0.." in text_lower,
            msg="launcher must locate repo root as parent of scripts\\",
        )

    def test_launches_module_not_poetry(self) -> None:
        self.assertIn('"%PYTHON%" -m document_filler.main', self.text)
        self.assertNotIn("poetry run", self.text.lower())
        self.assertNotIn("D:\\Zeno", self.text)


class Ps1LauncherSourceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.text = PS1_PATH.read_text(encoding="utf-8")

    def test_joins_venv_under_repo_root_not_scripts(self) -> None:
        self.assertIn("$PSScriptRoot", self.text)
        self.assertRegex(
            self.text,
            r"Join-Path\s+\$RepoRoot\s+['\"]\.venv\\Scripts\\python\.exe['\"]",
        )
        self.assertNotRegex(self.text, r"Join-Path\s+\$PSScriptRoot\s+['\"]\.venv")
        self.assertIn("-m document_filler.main", self.text)
        self.assertNotIn("D:\\Zeno", self.text)
