"""Regression tests for data management scanning."""

from nim_studio.modules.data_management.scanner import (
    DataManagementScannerMixin,
)


def test_empty_summary():
    scanner = DataManagementScannerMixin()

    summary = scanner.empty_data_management_summary()

    assert summary["files"] == []
    assert summary["subjects"] == set()
    assert summary["total_size_bytes"] == 0

    assert summary["findings"] == {
        "healthy": [],
        "improve": [],
        "critical": [],
    }


def test_project_classification(tmp_path):
    scanner = DataManagementScannerMixin()

    assert scanner.infer_dm_dataset_type(tmp_path) == "project"


def test_raw_dataset_classification(tmp_path):
    scanner = DataManagementScannerMixin()

    (tmp_path / "sub-001").mkdir()

    assert scanner.infer_dm_dataset_type(tmp_path) == "raw"


def test_derivative_classification(tmp_path):
    scanner = DataManagementScannerMixin()

    root = tmp_path / "derivatives" / "synthetic_pipeline"
    root.mkdir(parents=True)

    assert scanner.infer_dm_dataset_type(root) == "derivative"


def test_file_assessment(tmp_path):
    scanner = DataManagementScannerMixin()

    path = (
        tmp_path / "sub-001" / "ses-01" / "anat"
        / "sub-001_ses-01_T1w.nii.gz"
    )

    path.parent.mkdir(parents=True)
    path.write_bytes(b"synthetic")

    row = scanner.dm_infer_file_row(tmp_path, path)

    assert row["participant_id"] == "sub-001"
    assert row["session_id"] == "ses-01"
    assert row["datatype"] == "anat"
    assert row["suffix"] == "T1w"
    assert row["extension"] == ".nii.gz"
    assert row["size_bytes"] == 9

    assert scanner.dm_is_bids_like_file(path)


def test_non_bids_filename(tmp_path):
    scanner = DataManagementScannerMixin()

    assert not scanner.dm_is_bids_like_file(
        tmp_path / "random_document.txt"
    )
