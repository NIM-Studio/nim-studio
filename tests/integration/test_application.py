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


def test_shared_theme_preserves_brand_and_modules(studio):
    from nim_studio.core.compat import QLabel
    from nim_studio.core.constants import APP_SUBTITLE, COPYRIGHT_TEXT
    original = studio.theme_mode
    try:
        assert studio.findChild(QLabel, "TitleLabel").text() == APP_SUBTITLE
        assert studio.findChild(QLabel, "SubtitleLabel").text() == APP_NAME
        assert studio.findChild(QLabel, "VersionLabel").text() == APP_VERSION
        assert studio.findChild(QLabel, "CopyrightLabel").text() == COPYRIGHT_TEXT
        selected = studio.tabs.currentWidget()
        for mode, color in [("dark", "#101117"), ("light", "#f5f6fa")]:
            studio.set_theme(mode)
            assert color in studio.styleSheet()
            assert studio.tabs.currentWidget() is selected
            assert not studio.logo_label.pixmap().isNull()
        studio.theme_toggle.click()
        assert studio.theme_mode == "dark"
    finally:
        studio.set_theme(original)


def test_transformer_reference_goals_distinguish_virtual_and_actual(studio, tmp_path):
    studio.transform_source.setText(str(tmp_path))
    coin, validator = studio.transform_tool_panels[False]
    assert "Not assessed" in coin.labels[0].text()
    assert "Not run" in validator.labels[-1].text()
    studio.show_transformer_validator_snapshot({
        "root": str(tmp_path), "timestamp": "test-date",
        "validator": {"status": "errors_detected", "complete": True,
                      "counts": {"error": 2, "warning": 1}, "detail": "Test"}
    })
    assert "2 errors / 1 warnings" in validator.labels[-1].text()
    assert "Not run" in studio.transform_tool_panels[True][1].labels[-1].text()


def test_duplicate_selection_and_reference_safety(studio, tmp_path):
    from nim_studio.modules.duplicate_audit.evidence import merge_evidence
    from nim_studio.core.compat import Qt
    a, b = tmp_path / "a", tmp_path / "b"
    a.write_bytes(b"identical")
    b.write_bytes(b"identical")
    studio.dup_hash_algorithm.setCurrentText("SHA256")
    studio.dup_path.setText(str(tmp_path))
    studio.dup_audit_root = tmp_path
    studio.dup_audit_files = [a, b]
    studio.dup_scan_diagnostics = {}
    studio.dup_candidates = merge_evidence(studio.find_same_hash_duplicates([a, b]))
    studio.update_duplicate_summary([a,b], studio.dup_candidates)
    row = studio.dup_candidates[0]
    col = 0 if row["path"] == row["older_path"] else 1
    assert studio.dup_model.item(0, col).isCheckable()
    assert not studio.dup_model.item(0, 1-col).isCheckable()
    assert not studio.dup_selected_paths
    studio.dup_model.item(0, col).setCheckState(Qt.Checked)
    assert studio.dup_selected_paths == {str(row["path"])}
    studio.dup_filter_search.setText("not present")
    assert studio.dup_model.rowCount() == 0
    selected = studio.get_selected_duplicate_export_rows()
    assert len(selected) == 1
    manifest = studio.build_quarantine_manifest_rows(selected)
    studio.validate_quarantine_manifest(manifest)
    row["path"].write_bytes(b"changed")
    with pytest.raises(ValueError, match="changed"):
        studio.validate_quarantine_manifest(manifest)
    row["path"].write_bytes(b"identical")
    studio.dup_filter_search.clear()
    studio.set_duplicate_reference(row["group"], row["path"])
    assert not studio.dup_selected_paths
    assert studio.dup_candidates[0]["reference_path"] == row["path"]
