"""Tests for local assessment, exact metric denominators and safe reporting."""
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from nim_studio.services.assessment import assess_dataset, compare_snapshots, manifest_keys, ratio, run_bids_validator
from nim_studio.services.assessment_report import export_report, report_data, report_html
from nim_studio.services.transformer_plan import plan_safety, tree_lines


def image(root, name):
    p = root / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b"synthetic")
    return p


def manifest(tmp_path):
    path = tmp_path / "expected.tsv"
    path.write_text("participant_id\tvisit_id\tsession_id\tdatatype\n"
                    "001\tBL\tBL\t['anat', 'dwi']\n001\tM06\t\t\n", encoding="utf-8")
    return path


def test_empty_root_unassessed(tmp_path):
    s = assess_dataset(tmp_path, validate=False)
    assert s["inventory"]["files"] == 0
    assert s["quality"]["expected_datatype_coverage"]["percent"] is None
    assert "gdpr" not in s
    assert "screened_paths" not in s
    assert all(f["framework"] != "GDPR" for f in s["findings"])
    assert s["validator"]["status"] == "not_run"
    assert ratio(0, 0)["percent"] is None
    for group in s["fair"].values():
        assessed = sum(c["status"] != "not_assessed" for c in group["criteria"])
        satisfied = sum(c["status"] == "satisfied" for c in group["criteria"])
        assert group["satisfaction"] == ratio(satisfied, assessed)
        assert group["assessment_coverage"] == ratio(assessed, len(group["criteria"]))


def test_manifest_coverage_and_refresh(tmp_path):
    root = tmp_path / "dataset"
    root.mkdir()
    image(root, "sub-001/ses-BL/anat/sub-001_ses-BL_T1w.nii.gz")
    m = manifest(tmp_path)
    assert len(manifest_keys(m)) == 2
    before = assess_dataset(root, m, validate=False)
    assert before["quality"]["expected_datatype_coverage"] == ratio(1, 2)
    image(root, "sub-001/ses-BL/dwi/sub-001_ses-BL_dwi.nii.gz")
    after = assess_dataset(root, m, validate=False)
    assert after["quality"]["expected_datatype_coverage"] == ratio(2, 2)
    diff = compare_snapshots(before, after)
    assert diff["comparable"]
    assert len(diff["resolved"]) == 1
    assert diff["resolved"][0]["rule"] == "NIM-01"
    assert not diff["new"]


def test_manifest_change_invalidates_comparison(tmp_path):
    m = manifest(tmp_path)
    root = tmp_path / "dataset"
    root.mkdir()
    before = assess_dataset(root, m, validate=False)
    m.write_text("participant_id\tvisit_id\tsession_id\tdatatype\n002\tBL\tBL\t['anat']\n")
    after = assess_dataset(root, m, validate=False)
    assert not compare_snapshots(before, after)["comparable"]


def test_sessionless_single_modality(tmp_path):
    image(tmp_path, "sub-001/anat/sub-001_T1w.nii.gz")
    s = assess_dataset(tmp_path, validate=False)
    assert s["inventory"]["observed_tuples"] == 1
    assert s["inventory"]["participants"] == 1
    assert s["inventory"]["sessions"] == 0


def test_regulatory_assessment_removed_and_redacted_report(tmp_path, monkeypatch):
    path = tmp_path / "person-name-hidden.json"
    path.write_text(json.dumps({"PatientName": "Sensitive Name"}))
    (tmp_path / "dataset_description.json").write_text('{"Name":"Demo","BIDSVersion":"1.10.0"}')
    def run(args, **kwargs):
        if args[-1] == "--version":
            return SimpleNamespace(returncode=0, stdout="2.0.0")
        return SimpleNamespace(returncode=1, stdout=json.dumps({"issues": {"issues": [{
            "severity": "error", "code": "JSON_KEY_REQUIRED",
            "location": "/person-name-hidden.json", "message": "Sensitive Name"
        }]}}))
    monkeypatch.setattr("nim_studio.services.assessment.subprocess.run", run)
    s = assess_dataset(tmp_path, validator_executable="local-test-executable")
    assert "gdpr" not in s and "screened_paths" not in s
    assert all(f["framework"] != "GDPR" for f in s["findings"])
    assert any(f["location"] == "person-name-hidden.json" for f in s["findings"]), "Redaction test must contain an actual location to redact"
    assert s["validator"]["complete"]
    data = report_data(s, compare_snapshots(None, s))
    assert "gdpr" not in data
    html = report_html(data)
    assert "GDPR" not in html and "General Data Protection Regulation" not in html
    p = tmp_path.parent / (tmp_path.name + "-report.tsv")
    export_report(p, data, "tsv")
    tsv = p.read_text(encoding="utf-8")
    assert "framework" in tsv
    for content in (json.dumps(data), html, tsv):
        assert "Sensitive Name" not in content
        assert "person-name-hidden" not in content
        assert str(tmp_path) not in content
        assert "GDPR" not in content
    # Removing a source file without a recheck is not verified resolution.
    path.unlink()
    after = assess_dataset(tmp_path, validate=False)
    delta = compare_snapshots(s, after)
    assert delta["comparable"]
    assert not any(f["framework"] == "BIDS" and f["location"] == "person-name-hidden.json" for f in delta["resolved"])
    assert any(f["framework"] == "BIDS" and f["location"] == "person-name-hidden.json" for f in delta["unverified"])


def test_validator_structured_adapter(tmp_path, monkeypatch):
    (tmp_path / "dataset_description.json").write_text('{"Name":"Demo","BIDSVersion":"1.10.0"}')
    def run(args, **kwargs):
        if args[-1] == "--version":
            return SimpleNamespace(returncode=0, stdout="2.0.0")
        return SimpleNamespace(returncode=1, stdout=json.dumps({"issues": {"issues": [{
            "severity": "error", "code": "JSON_KEY_REQUIRED", "location": "/dataset_description.json", "subCode": "Name"
        }]}}))
    monkeypatch.setattr("nim_studio.services.assessment.subprocess.run", run)
    result = run_bids_validator(tmp_path, "local-test-executable")
    assert result["complete"]
    assert result["status"] == "errors_detected"
    assert result["version"] == "2.0.0"
    snap = assess_dataset(tmp_path, validator_executable="local-test-executable")
    assert snap["validator"]["counts"] == {"error": 1}
    assert snap["validator"]["distinct_inventory_error_locations"] == 1


def test_validator_invalid_results_not_valid(tmp_path, monkeypatch):
    (tmp_path / "dataset_description.json").write_text("{}")
    monkeypatch.setattr("nim_studio.services.assessment.subprocess.run",
                        lambda *a, **k: SimpleNamespace(returncode=0, stdout="not json"))
    result = run_bids_validator(tmp_path, "local-test-executable")
    assert result["status"] == "incomplete"
    assert not result["complete"]


def test_unsafe_transfer_and_raw_format(tmp_path):
    source_root = tmp_path / "source"
    source_root.mkdir()
    output = tmp_path / "output"
    f = image(source_root, "file.dcm")
    rows = [{"source": str(f), "target": str(output / "sub-001.dcm"), "included": True}]
    assert any("conversion" in x for x in plan_safety(rows, output, [source_root]))
    f2 = image(source_root, "file.nii.gz")
    rows = [{"source": str(f2), "target": str(output / "foo.nii.gz"), "included": True}] * 2
    assert any("same destination" in x for x in plan_safety(rows, output, [source_root]))
    rows[0] = {**rows[0], "target": str(source_root / "overlap.nii.gz")}
    assert any("overlap" in x for x in plan_safety(rows, output, [source_root]))
    assert "sub-001/" in tree_lines(["sub-001/anat/test.nii.gz"])
