"""Regression tests for BIDS transformation utilities."""

from pathlib import Path
from types import SimpleNamespace

import pytest

from nim_studio.modules.bids_transformer.detection import (
    TransformerDetectionMixin,
)


class SyntheticTransformer(TransformerDetectionMixin):

    def get_custom_extension_folders(self):
        return []


@pytest.mark.parametrize(
    "filename, expected",
    [
        ("image.nii.gz", ".nii.gz"),
        ("events.tsv.gz", ".tsv.gz"),
        ("metadata.json.txt", ".json"),
        ("image.NII", ".nii"),
        ("table.csv", ".csv"),
    ],
)
def test_extension_detection(filename, expected):
    transformer = SyntheticTransformer()

    assert transformer.get_transformer_extension(
        Path(filename)
    ) == expected


def test_bids_entity_extraction():
    transformer = SyntheticTransformer()

    path = Path(
        "sub-001/ses-2/func/"
        "sub-001_ses-2_task-rest_run-1_bold.nii.gz"
    )

    assert transformer.extract_transformer_subject(path) == "001"
    assert transformer.extract_transformer_session(path) == "02"
    assert transformer.extract_transformer_task(path) == "rest"
    assert transformer.extract_transformer_run(path) == "01"
    assert transformer.extract_transformer_suffix(path) == "bold"

    assert (
        transformer.extract_transformer_datatype_from_path(path)
        == "func"
    )


@pytest.mark.parametrize(
    "filename, modality, suffix",
    [
        ("sub-001_T1w.nii.gz", "anat", "T1w"),
        ("sub-001_task-rest_bold.nii.gz", "func", "bold"),
        ("sub-001_dwi.bvec", "dwi", "dwi"),
        ("sub-001_pet.nii.gz", "pet", "pet"),
        ("sub-001_eeg.edf", "eeg", "eeg"),
    ],
)
def test_modality_detection(filename, modality, suffix):
    transformer = SyntheticTransformer()

    result = transformer.detect_transformer_file(Path(filename))

    assert result["modality"] == modality
    assert result["suffix"] == suffix
    assert result["confidence"] >= 90


def test_dataset_level_metadata():
    transformer = SyntheticTransformer()

    result = transformer.detect_transformer_file(
        Path("dataset_description.json")
    )

    assert result["modality"] == "dataset"
    assert result["confidence"] == 100


def test_subject_renumbering():
    transformer = SyntheticTransformer()

    transformer.transform_subject_mode = SimpleNamespace(
        currentText=lambda: "Renumber detected subjects sequentially"
    )

    transformer.transform_subject_digits = SimpleNamespace(
        value=lambda: 3
    )

    rows = [
        {"subject": "B"},
        {"subject": "A"},
        {"subject": "A"},
        {"subject": "unknown"},
        {"subject": ""},
    ]

    assert transformer.build_transformer_subject_map(rows) == {
        "A": "001",
        "B": "002",
    }


def test_proposed_output_path(tmp_path):
    transformer = SyntheticTransformer()

    detected = {
        "modality": "func",
        "subject": "001",
        "session": "01",
        "task": "rest",
        "run": "01",
        "suffix": "bold",
        "extension": ".nii.gz",
    }

    result = transformer.build_transformer_proposed_path(
        tmp_path, detected
    )

    expected = (
        tmp_path / "sub-001" / "ses-01" / "func"
        / "sub-001_ses-01_task-rest_run-01_bold.nii.gz"
    )

    assert result == expected
    assert not result.exists()
