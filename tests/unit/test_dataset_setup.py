"""Regression tests for dataset architecture utilities."""

from types import SimpleNamespace

import pytest

from nim_studio.modules.dataset_setup.architecture import (
    DatasetArchitectureMixin,
)


@pytest.mark.parametrize(
    "original, expected",
    [
        ("Clinical Data", "clinical_data"),
        ("Eye-Tracking", "eye_tracking"),
        ("  Custom   Folder  ", "custom_folder"),
        ("MRI@2026!", "mri2026"),
        ("___", ""),
        ("", ""),
    ],
)
def test_folder_normalization(original, expected):
    dataset = DatasetArchitectureMixin()

    assert (
        dataset.sanitize_custom_folder_name(original)
        == expected
    )


def test_custom_extensions():
    dataset = DatasetArchitectureMixin()

    dataset.custom_bep_entries = SimpleNamespace(
        text=lambda: "Custom Data, custom-data, anat, ,"
    )

    assert dataset.get_custom_extension_folders() == [
        "custom_data"
    ]


def test_empty_custom_extensions():
    dataset = DatasetArchitectureMixin()

    assert dataset.get_custom_bep_entries() == []
    assert dataset.get_custom_extension_folders() == []


def test_missing_widgets():
    dataset = DatasetArchitectureMixin()

    assert not dataset.safe_is_checked(None)
    assert dataset.safe_widget_text(None, "default") == "default"
    assert dataset.safe_combo_text(None, "default") == "default"


def test_enabled_dataset_blocks():
    dataset = DatasetArchitectureMixin()

    dataset.include_raw_bids_block = SimpleNamespace(
        isChecked=lambda: True
    )

    dataset.include_derivatives_block = SimpleNamespace(
        isChecked=lambda: True
    )

    assert dataset.get_enabled_dataset_blocks() == {
        "raw", "raw_bids", "derivatives"
    }
