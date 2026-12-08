"""Integration tests for NIM Studio application initialization."""

import pytest

from nim_studio.core.constants import APP_NAME, APP_VERSION
from nim_studio.ui.main_window import NIMStudio


MODULES = [
    ("Project Setup", "enable_project_builder"),
    ("Dataset Setup", "enable_study_builder"),
    ("BIDS Transformer", "enable_bids_transformer"),
    ("Metadata Builder", "enable_metadata_builder"),
    ("Data Management", "enable_data_management"),
    ("Duplicate Audit", "enable_duplicate_audit"),
]


@pytest.fixture
def studio(qtbot):
    window = NIMStudio()
    qtbot.addWidget(window)

    yield window

    window.preview_timer.stop()
    window.close()


def test_application_initialization(studio):
    assert APP_NAME in studio.windowTitle()
    assert APP_VERSION in studio.windowTitle()
    assert studio.minimumWidth() >= 1160
    assert studio.minimumHeight() >= 780


def test_registered_modules(studio):
    labels = [
        studio.tabs.tabText(i)
        for i in range(studio.tabs.count())
    ]

    assert labels == [
        "Start",
        "Project Setup",
        "Dataset Setup",
        "BIDS Transformer",
        "Metadata Builder",
        "Data Management",
        "Duplicate Audit",
    ]


def test_initial_application_state(studio):
    assert studio.imported_subjects == []
    assert studio.dup_candidates == []
    assert studio.last_project_root is None


@pytest.mark.parametrize("label, control", MODULES)
def test_module_visibility(studio, label, control):
    checkbox = getattr(studio, control)

    index = next(
        i for i in range(studio.tabs.count())
        if studio.tabs.tabText(i) == label
    )

    checkbox.setChecked(True)
    studio.update_tab_visibility()

    assert studio.tabs.isTabVisible(index)

    checkbox.setChecked(False)
    studio.update_tab_visibility()

    assert not studio.tabs.isTabVisible(index)


@pytest.mark.parametrize("label, control", MODULES)
def test_module_navigation(studio, label, control):
    getattr(studio, control).setChecked(True)

    studio.update_tab_visibility()

    index = next(
        i for i in range(studio.tabs.count())
        if studio.tabs.tabText(i) == label
    )

    studio.tabs.setCurrentIndex(index)

    assert studio.tabs.currentIndex() == index
    assert studio.tabs.tabText(index) == label


def test_application_logo(studio):
    pixmap = studio.logo_label.pixmap()

    assert pixmap is not None
    assert not pixmap.isNull()


def test_sidebar_tracks_enabled_modules(studio):
    studio.enable_bids_transformer.setChecked(True)
    studio.update_tab_visibility()
    assert not studio.module_sidebar.item(3).isHidden()
    studio.module_sidebar.setCurrentRow(3)
    assert studio.tabs.currentWidget() is studio.transformer_tab
    studio.enable_bids_transformer.setChecked(False)
    studio.update_tab_visibility()
    assert studio.module_sidebar.item(3).isHidden()


def test_live_assessment_and_report(studio, qtbot, tmp_path):
    root = tmp_path / "dataset"
    root.mkdir()
    (root / "dataset_description.json").write_text('{"Name":"Synthetic"}')
    studio.enable_data_management.setChecked(True)
    studio.tabs.setCurrentWidget(studio.data_management_tab)
    studio.dm_root_path.setText(str(root))
    studio.dm_validate.setChecked(False)
    studio.start_dm_assessment()
    qtbot.waitUntil(lambda: studio.dm_snapshot is not None and studio.dm_worker is None, timeout=10000)
    assert studio.dm_snapshot["inventory"]["files"] == 1
    assert "Dataset assessment" in studio.dm_report_text.toPlainText()
    assert studio.dm_export_buttons[0].isEnabled()
    studio.dm_root_path.setText(str(tmp_path))
    assert not studio.dm_export_buttons[0].isEnabled()


def test_transformer_scan_and_dry_run_do_not_write(studio, tmp_path, monkeypatch):
    import nibabel as nib
    import numpy as np
    from nim_studio.core.compat import QMessageBox
    source = tmp_path / "source"
    destination = tmp_path / "destination"
    folder = source / "sub-001" / "anat"
    folder.mkdir(parents=True)
    image = folder / "sub-001_T1w.nii.gz"
    nib.save(nib.Nifti1Image(np.zeros((3, 3, 3)), np.eye(4)), image)
    (folder / "sub-001_T1w.json").write_text("{}")
    monkeypatch.setattr(QMessageBox, "information", lambda *args: None)
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: None)
    studio.transform_source.setText(str(source))
    studio.transform_output.setText(str(destination))
    studio.scan_transformer()
    assert studio.transform_model.rowCount() == 2
    assert "sub-001" in studio.transform_source_tree.toPlainText()
    assert "sub-001" in studio.transform_proposal_tree.toPlainText()
    studio.run_transformer_dry_run()
    assert studio.transform_dry_run_done
    assert not destination.exists()
    assert image.exists()
