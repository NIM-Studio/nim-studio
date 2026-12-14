"""Regression coverage for reported import and inventory failures."""
import pytest
from nim_studio.modules.dataset_setup.view import DatasetViewMixin
from nim_studio.modules.metadata_builder.worker import MetadataScanner
from nim_studio.services.metadata_sources import inherited_metadata


@pytest.mark.parametrize("delimiter,ext", [(",", "csv"), (";", "csv"), ("\t", "tsv")])
def test_participant_csv_delimiters(tmp_path, monkeypatch, delimiter, ext):
    from unittest.mock import Mock
    from nim_studio.modules.dataset_setup import view
    path = tmp_path / ("subjects." + ext)
    path.write_text(f"subject_id{delimiter}group\n001{delimiter}control\n002{delimiter}patient\n", encoding="utf-8-sig")
    owner = Mock()
    owner.ask_column.side_effect = lambda columns: "subject_id" if columns == ["subject_id", "group"] else None
    monkeypatch.setattr(view.QFileDialog, "getOpenFileName", lambda *args: (str(path), ""))
    DatasetViewMixin.import_subjects_from_csv(owner)
    assert owner.imported_subjects == ["sub-001", "sub-002"]
    owner.global_subject_count.setValue.assert_called_once_with(2)
    owner.schedule_preview.assert_called_once()


def test_metadata_scan_ignores_nonobject_json(tmp_path):
    (tmp_path / "list.json").write_text("[1, 2]")
    scanner = MetadataScanner()
    summary = scanner.empty_metadata_scan_summary()
    summary["root"] = str(tmp_path)
    result, inventory, errors, headers = scanner.scan(tmp_path, summary)
    assert len(result["scans"]) == 1
    assert len(inventory) == 1
    assert not errors


def test_scan_local_sidecar_cache(tmp_path, monkeypatch):
    from nim_studio.services import metadata_sources
    (tmp_path / "task-rest_bold.json").write_text('{"RepetitionTime": 2}')
    root = tmp_path / "sub-001"
    root.mkdir()
    original = metadata_sources.sidecar_index
    calls = []
    def tracked(folder):
        calls.append(folder)
        return original(folder)
    monkeypatch.setattr(metadata_sources, "sidecar_index", tracked)
    cache = {}
    for run in (1, 2):
        path = root / f"sub-001_task-rest_run-{run}_bold.nii.gz"
        assert inherited_metadata(tmp_path, path, cache) == {"RepetitionTime": 2}
    assert calls == [tmp_path, root]
    (tmp_path / "task-rest_bold.json").write_text('{"RepetitionTime": 3}')
    assert inherited_metadata(tmp_path, path, {}) == {"RepetitionTime": 3}


def test_metadata_worker_runs_off_gui_thread(tmp_path, monkeypatch):
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QEventLoop, QTimer, QThread
    from PySide6.QtWidgets import QApplication
    from nim_studio.modules.metadata_builder.worker import MetadataScanWorker
    app = QApplication.instance() or QApplication([])
    (tmp_path / "dataset_description.json").write_text('{"Name": "Test"}')
    scanner = MetadataScanner()
    summary = scanner.empty_metadata_scan_summary()
    called = []
    original = MetadataScanner.scan
    def scan(self, root, summary):
        called.append(QThread.currentThread() != app.thread())
        return original(self, root, summary)
    monkeypatch.setattr(MetadataScanner, "scan", scan)
    worker = MetadataScanWorker(tmp_path, summary)
    loop = QEventLoop()
    results = []
    worker.completed.connect(results.append)
    worker.finished.connect(loop.quit)
    QTimer.singleShot(5000, loop.quit)
    worker.start()
    loop.exec()
    assert worker.wait(5000)
    assert called == [True]
    assert len(results) == 1


def test_metadata_cancellation_does_not_publish_partial_inventory(tmp_path):
    from nim_studio.modules.metadata_builder.worker import MetadataScanCancelled
    (tmp_path / "example.json").write_text("{}")
    scanner = MetadataScanner()
    scanner.interruption_check = lambda: True
    reports = []
    scanner.progress_callback = reports.append
    with pytest.raises(MetadataScanCancelled):
        scanner.scan(tmp_path, scanner.empty_metadata_scan_summary())
    assert reports == []


def test_metadata_metrics_count_only_successful_headers(tmp_path):
    folder = tmp_path / "sub-001" / "eeg"
    folder.mkdir(parents=True)
    (folder / "sub-001_task-rest_eeg.vhdr").write_text("NumberOfChannels=32\nSamplingInterval=2000\n")
    (folder / "sub-001_task-test_eeg.vhdr").write_text("invalid")
    (folder / "sub-001_task-rest_eeg.json").write_text("{}")
    scanner = MetadataScanner()
    reports = []
    scanner.progress_callback = reports.append
    scanner.scan(tmp_path, scanner.empty_metadata_scan_summary())
    assert reports[-1] == (3, 1, 1, 1)


def test_workspace_cards_preserve_module_checkbox_state():
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication, QWidget, QCheckBox
    from nim_studio.ui.workspace_hub import WorkspaceHub
    from pathlib import Path
    app = QApplication.instance() or QApplication([])
    class Owner:
        start_tab = QWidget()
        def get_asset_path(self, name):
            return Path(name)
    owner = Owner()
    checks = [QCheckBox(owner.start_tab) for _ in range(6)]
    hub = WorkspaceHub(owner, [("Title", "Description", "folder", cb) for cb in checks])
    hub.cards[0].click()
    assert checks[0].isChecked()
    assert not checks[1].isChecked()
    checks[0].setChecked(False)
    assert not hub.cards[0].isChecked()
    owner.start_tab.close()
    app.processEvents()
