"""Initial checks; not a substitute for application regression tests."""
import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "src" / "nim_studio"

def test_source_syntax():
    files = list(PACKAGE.rglob("*.py"))
    assert files
    for path in files:
        ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))

def test_feature_packages_exist():
    for name in ("project_setup", "dataset_setup", "bids_transformer", "metadata_builder", "data_management", "duplicate_audit"):
        assert (PACKAGE / "modules" / name / "__init__.py").is_file()

def test_legacy_directory_builder(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "src"))
    from nim_studio.builder import create_directory_structure
    project = create_directory_structure(tmp_path, "synthetic", 2, ["anat", "func"])
    for subject in ("sub-001", "sub-002"):
        for modality in ("anat", "func"):
            assert (project / subject / "ses-01" / modality).is_dir()
    for name in ("code", "derivatives", "metadata", "docs"):
        assert (project / name).is_dir()
