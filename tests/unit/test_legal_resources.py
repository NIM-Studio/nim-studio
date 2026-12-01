"""Regression tests for legal resources."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_legal_consistency():
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "sync_legal.py"),
            "--check",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stdout + result.stderr


def test_required_legal_resources():
    resources = ROOT / "src" / "nim_studio" / "legal"

    required = [
        "LICENSE.txt",
        "CITATION.cff",
        "RIGHTS.md",
        "BETA_POLICY.md",
        "THIRD_PARTY_LICENSES.md",
    ]

    for name in required:
        path = resources / name
        assert path.is_file()
        assert path.stat().st_size > 0
