"""Synchronize canonical legal documents with application resources."""

from pathlib import Path
from shutil import copy2

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "src" / "nim_studio" / "legal"

DOCUMENTS = {
    "LICENSE": "LICENSE.txt",
    "CITATION.cff": "CITATION.cff",
    "legal/RIGHTS.md": "RIGHTS.md",
    "legal/BETA_POLICY.md": "BETA_POLICY.md",
    "legal/THIRD_PARTY_LICENSES.md": "THIRD_PARTY_LICENSES.md",
}

TARGET.mkdir(parents=True, exist_ok=True)

for source, destination in DOCUMENTS.items():
    copy2(ROOT / source, TARGET / destination)
    print(f"Synchronized: {source} -> {destination}")
