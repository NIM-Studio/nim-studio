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


@pytest.mark.parametrize("direct", [False, True], ids=["separate-destination", "direct-in-place"])
def test_transformer_scan_and_dry_run_do_not_write(studio, qtbot, tmp_path, monkeypatch, direct):
    import nibabel as nib
    import numpy as np
    from nim_studio.core.compat import QMessageBox
    from nim_studio.services.direct_transform import DIRECT_MODE
    source = tmp_path / "source"
    destination = tmp_path / "destination"
    folder = source / "sub-001" / "anat"
    folder.mkdir(parents=True)
    image = folder / "sub-001_T1w.nii.gz"
    nib.save(nib.Nifti1Image(np.zeros((3, 3, 3)), np.eye(4)), image)
    (folder / "sub-001_T1w.json").write_text("{}")

    def snapshot(root):
        return {p.relative_to(root).as_posix(): None if p.is_dir() else p.read_bytes()
                for p in root.rglob("*")}

    def tree_labels(tree):
        from nim_studio.core.compat import Qt
        model = tree.model()
        from PySide6.QtCore import QModelIndex
        def visit(parent):
            for i in range(model.rowCount(parent)):
                index = model.index(i, 0, parent)
                yield str(model.data(index, Qt.DisplayRole))
                yield from visit(index)
        return list(visit(QModelIndex()))

    before = snapshot(source)
    warnings = []
    monkeypatch.setattr(QMessageBox, "information", lambda *args: None)
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: warnings.append(str(args[-1])))
    mode = DIRECT_MODE if direct else "Dry-run only"
    assert studio.transform_transfer_mode.findText(mode) >= 0
    studio.transform_transfer_mode.setCurrentText(mode)
    studio.transform_source.setText(str(source))
    if not direct:
        studio.transform_output.setText(str(destination))
    assert studio.transformer_direct_mode() == direct
    from pathlib import Path
    assert Path(studio.transform_output.text()).resolve() == (source if direct else destination).resolve()
    studio.scan_transformer()
    # Wait for the worker AND the final GUI model swap, not just worker completion.
    qtbot.waitUntil(lambda: not studio._transform_busy, timeout=30000)
    assert studio.transform_model.rowCount() == 2, warnings
    assert not studio.transform_plan_stale, warnings
    assert any("sub-001" in x for x in tree_labels(studio.transform_source_tree))
    assert any("sub-001" in x for x in tree_labels(studio.transform_proposal_tree))
    assert snapshot(source) == before
    assert not destination.exists()
    studio.run_transformer_dry_run()
    qtbot.waitUntil(lambda: not studio._transform_busy, timeout=30000)
    assert studio.transform_dry_run_done, warnings
    assert not destination.exists()
    assert snapshot(source) == before
    if direct:
        studio.transform_backup_checkbox.setChecked(False)
        studio.transform_review_checkbox.setChecked(True)
        assert not studio.transform_execute_button.isEnabled(), "Real data must require backup confirmation"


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


@pytest.mark.parametrize("direct", [False, True], ids=["separate-destination", "direct-in-place"])
def test_transformer_reference_goals_distinguish_virtual_and_actual(studio, tmp_path, direct):
    from nim_studio.services.direct_transform import DIRECT_MODE
    from pathlib import Path
    source = tmp_path / "source"
    source.mkdir()
    destination = tmp_path / "destination"
    studio.transform_transfer_mode.setCurrentText(DIRECT_MODE if direct else "Dry-run only")
    studio.transform_source.setText(str(source))
    if not direct:
        studio.transform_output.setText(str(destination))
    assert studio.transformer_direct_mode() == direct
    assert Path(studio.transform_output.text()).resolve() == (source if direct else destination).resolve()
    coin, validator = studio.transform_tool_panels[False]
    proposed = studio.transform_tool_panels[True][1]
    assert "Not assessed" in coin.labels[0].text()
    assert "Not run" in validator.labels[-1].text()
    assert "Not run" in proposed.labels[-1].text()
    studio.show_transformer_validator_snapshot({
        "root": str(source), "timestamp": "test-date",
        "validator": {"status": "errors_detected", "complete": True,
                      "counts": {"error": 2, "warning": 1}, "detail": "Test"}
    })
    assert "2 errors / 1 warnings" in validator.labels[-1].text()
    # Actual validation is keyed by physical dataset root, not by panel.
    # In-place mode shares that root; a separate destination has not been validated.
    if direct:
        assert "Last actual" in proposed.labels[-1].text()
        assert "2 errors / 1 warnings" in proposed.labels[-1].text()
    else:
        assert "Not run" in proposed.labels[-1].text()
    # Actual-root validation must never certify the virtual proposal itself.
    assert all("Not assessed" in label.text() for label in proposed.labels[:-1])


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


def test_duplicate_group_explorer_and_expanded_workspace(studio, tmp_path, qtbot):
    from nim_studio.core.compat import Qt, QTimer, QApplication
    from nim_studio.modules.duplicate_audit.evidence import merge_evidence
    a, b = tmp_path / "a.nii.gz", tmp_path / "b.nii.gz"
    a.write_bytes(b"identical")
    b.write_bytes(b"identical")
    studio.dup_hash_algorithm.setCurrentText("SHA256")
    studio.dup_audit_root = tmp_path
    studio.dup_audit_files = [a, b]
    studio.dup_scan_diagnostics = {}
    studio.dup_candidates = merge_evidence(studio.find_same_hash_duplicates([a, b]))
    studio.update_duplicate_summary([a,b], studio.dup_candidates)
    assert studio.dup_metrics["redundant_copies"].text() == "1"
    assert studio.dup_metrics["exact_groups"].text() == "1"
    group = studio.dup_group_tree.topLevelItem(0)
    assert group.childCount() == 2
    reference = group.child(0)
    duplicate = group.child(1)
    assert reference.text(1) == "Retained reference"
    assert reference.data(4, Qt.CheckStateRole) is None
    duplicate.setCheckState(4, Qt.Checked)
    assert studio.dup_selected_paths == {duplicate.data(0, Qt.UserRole + 1)}
    studio.dup_filter_extension.setText(".csv")
    studio.apply_duplicate_filters()
    assert studio.dup_group_tree.topLevelItemCount() == 0
    assert len(studio.dup_selected_paths) == 1
    studio.clear_duplicate_filters()
    assert studio.dup_group_tree.topLevelItem(0).child(1).checkState(4) == Qt.Checked
    studio.clear_all_duplicate_rows()
    assert not studio.dup_selected_paths
    assert studio.dup_group_tree.topLevelItem(0).child(1).checkState(4) == Qt.Unchecked
    # Expanded workspace moves the original widgets; no duplicated state or controls.
    observed = []
    def close_expanded():
        dlg = QApplication.activeModalWidget()
        observed.append(studio.dup_results_box.parent() is dlg)
        if dlg:
            dlg.accept()
    QTimer.singleShot(100, close_expanded)
    studio.expand_duplicate_results()
    assert observed == [True]
    assert studio.dup_results_box.parent() is studio.dup_workspace_splitter
    assert studio.dup_expand_button.isEnabled()


def test_duplicate_settings_and_search_only_controls(studio):
    assert not studio.dup_settings_tabs.isHidden()
    studio.dup_settings_button.setChecked(False)
    assert studio.dup_settings_tabs.isHidden()
    studio.dup_settings_button.setChecked(True)
    assert not studio.dup_settings_tabs.isHidden()
    assert studio.dup_settings_tabs.count() == 4
    assert not studio.dup_quarantine_button.isEnabled()
    studio.dup_dry_run_only.setChecked(False)
    assert studio.dup_quarantine_button.isEnabled()
    studio.dup_dry_run_only.setChecked(True)
    assert not studio.dup_quarantine_button.isEnabled()


def test_duplicate_splitter_and_deep_scope(studio):
    assert studio.dup_top_splitter.count() == 2
    assert studio.dup_top_splitter.widget(1).widget() is studio.dup_dashboard_box
    assert studio.dup_workspace_splitter.widget(1) is studio.dup_results_box
    assert not hasattr(studio, "dup_deep_scan_confirm")
    studio.dup_scan_scope.setCurrentIndex(1)
    assert studio.dup_dry_run_only.isChecked()
    assert not studio.dup_dry_run_only.isEnabled()
    assert not studio.dup_quarantine_button.isEnabled()
    studio.dup_result_search_only = True
    studio.dup_scan_scope.setCurrentIndex(0)
    studio.dup_dry_run_only.setChecked(False)
    assert not studio.dup_quarantine_button.isEnabled()


def test_duplicate_rate_bars(studio):
    studio.dup_scan_diagnostics = {"files_seen": 100, "exact_hash_enabled": True}
    stats = {"eligible_files": 80, "redundant_copies": 8, "potential_candidates": 20}
    studio.update_duplicate_rate_bars(stats)
    assert studio.dup_rate_bars["eligible"][0].format() == "Eligible files: 80.00%"
    assert studio.dup_rate_bars["confirmed"][0].value() == 1000
    assert studio.dup_rate_bars["potential"][0].value() == 2500
    studio.dup_scan_diagnostics["exact_hash_enabled"] = False
    studio.update_duplicate_rate_bars(stats)
    assert "Not assessed" in studio.dup_rate_bars["confirmed"][0].format()
    studio.update_duplicate_rate_bars({})
    assert all(bar.value() == 0 for bar, _ in studio.dup_rate_bars.values())


def test_duplicate_slim_tracks_and_spinner(studio, qtbot):
    assert studio.dup_progress_bar.height() == 5
    assert not studio.dup_progress_bar.isTextVisible()
    studio.update_duplicate_progress(stage="Hashing", progress=37)
    assert studio.dup_progress_value.text() == "37%"
    spinner = studio.dup_spinner
    spinner.set_status("running")
    assert spinner.timer.isActive()
    angle = spinner.angle
    qtbot.waitUntil(lambda: spinner.angle != angle, timeout=1000)
    studio.cancelled_duplicate_scan()
    assert spinner.status == "cancelled"
    assert not spinner.timer.isActive()
