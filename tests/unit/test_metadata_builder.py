"""Regression tests for metadata extraction and generation."""

import json

import nibabel as nib
import numpy as np
import pytest

from nim_studio.modules.metadata_builder.extraction import (
    MetadataExtractionMixin,
)
from nim_studio.modules.metadata_builder.generation import (
    MetadataGenerationMixin,
)


def test_metadata_scan_row(tmp_path):
    extractor = MetadataExtractionMixin()

    path = (
        tmp_path / "sub-001" / "ses-01" / "func"
        / "sub-001_ses-01_task-rest_run-01_bold.nii.gz"
    )

    result = extractor.infer_metadata_scan_row(tmp_path, path)

    assert result["participant_id"] == "sub-001"
    assert result["session_id"] == "ses-01"
    assert result["datatype"] == "func"
    assert result["suffix"] == "bold"
    assert result["task"] == "rest"
    assert result["run"] == "01"
    assert result["extension"] == ".nii.gz"


@pytest.mark.parametrize("value", [None, "", "n/a", [], {}])
def test_missing_metadata(value):
    assert MetadataExtractionMixin().is_missing_metadata_value(value)


def test_metadata_merge():
    extractor = MetadataExtractionMixin()

    merged, sources = extractor.merge_bids_metadata_with_sources(
        [
            (
                {"RepetitionTime": 2.0, "TaskName": "rest"},
                {
                    "RepetitionTime": "header",
                    "TaskName": "filename",
                },
            ),
            (
                {"RepetitionTime": 1.5, "TaskName": ""},
                {
                    "RepetitionTime": "sidecar",
                    "TaskName": "sidecar",
                },
            ),
        ]
    )

    assert merged["RepetitionTime"] == 1.5
    assert merged["TaskName"] == "rest"
    assert sources["RepetitionTime"] == "sidecar"
    assert sources["TaskName"] == "filename"


def test_existing_sidecar(tmp_path):
    extractor = MetadataExtractionMixin()

    image = tmp_path / "sub-001_T1w.nii.gz"
    sidecar = tmp_path / "sub-001_T1w.json"

    sidecar.write_text(
        json.dumps({"Manufacturer": "Synthetic"}),
        encoding="utf-8",
    )

    assert extractor.load_existing_sidecar_json_for_file(
        image
    ) == {"Manufacturer": "Synthetic"}


def test_invalid_sidecar(tmp_path):
    extractor = MetadataExtractionMixin()

    path = tmp_path / "invalid.json"
    path.write_text("invalid json", encoding="utf-8")

    assert extractor.load_existing_sidecar_json_for_file(path) == {}


def test_synthetic_nifti_header(tmp_path):
    extractor = MetadataExtractionMixin()

    path = tmp_path / "synthetic_bold.nii.gz"

    data = np.zeros((4, 5, 6, 10), dtype=np.float32)
    image = nib.Nifti1Image(data, np.eye(4))

    image.header.set_zooms((2.0, 2.0, 2.0, 1500.0))
    image.header.set_xyzt_units("mm", "msec")

    nib.save(image, str(path))

    metadata, sources = extractor.extract_nifti_bids_metadata(path)

    assert metadata["ImageShape"] == [4, 5, 6, 10]
    assert metadata["VoxelSize"] == [2.0, 2.0, 2.0]
    assert metadata["RepetitionTime"] == pytest.approx(1.5)
    assert sources["ImageShape"] == "nifti_header"


def test_metadata_list_generation():
    generator = MetadataGenerationMixin()

    assert generator.metadata_lines_to_list(
        "First\n\n Second "
    ) == ["First", "Second"]

    assert generator.metadata_comma_list(
        "MRI, PET, , EEG"
    ) == ["MRI", "PET", "EEG"]
