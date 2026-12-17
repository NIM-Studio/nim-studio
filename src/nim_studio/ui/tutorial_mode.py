"""Compact tutorial card; a fresh UI instance retains the normal workspace."""
from pathlib import Path

from nim_studio.core.compat import (
    QHBoxLayout, QLabel, QMessageBox, QPushButton, QProgressBar,
    QStandardPaths, QVBoxLayout, Qt,
)
from nim_studio.core.tutorial_data import prepare_workspace, TutorialCancelled

try:
    from PySide6.QtCore import QThread, Signal
    from PySide6.QtWidgets import QFrame
except ImportError:
    from PySide2.QtCore import QThread, Signal
    from PySide2.QtWidgets import QFrame


class TutorialPreparation(QThread):
    progress = Signal(str, int, int)

    def __init__(self, root, parent):
        super().__init__(parent)
        self.root = root
        self.workspace = None
        self.error = None
        self.cancelled = False

    def run(self):
        try:
            self.workspace = prepare_workspace(
                self.root, self.isInterruptionRequested, report=self.progress.emit
            )
        except TutorialCancelled:
            self.cancelled = True
        except Exception as exc:
            self.error = str(exc)


class TutorialModeMixin:
    def create_tutorial_control(self):
        card = QFrame()
        card.setObjectName("TutorialModeCard")
        card.setFixedWidth(self.module_sidebar.width())
        layout = QVBoxLayout(card)
        layout.setContentsMargins(11, 10, 11, 10)
        layout.setSpacing(6)
        row = QHBoxLayout()
        row.setSpacing(4)
        title = QLabel("Tutorial Mode")
        title.setObjectName("TutorialModeTitle")
        row.addWidget(title)
        row.addStretch(1)

        toggle = QPushButton()
        toggle.setObjectName("TutorialModeToggle")
        toggle.setCheckable(True)
        toggle.setFixedSize(48, 24)
        toggle.setAccessibleName("Tutorial Mode")
        toggle.setToolTip(
            "Load the synthetic example into a separate local workspace. "
            "Click again while preparing to cancel, or when active to return to the original workspace."
        )
        toggle.setChecked(self._tutorial_owner is not None)
        self.tutorial_toggle = toggle
        row.addWidget(toggle)
        layout.addLayout(row)
        self.tutorial_status = QLabel()
        self.tutorial_status.setObjectName("TutorialModeStatus")
        self.tutorial_status.setWordWrap(True)
        layout.addWidget(self.tutorial_status)
        self.tutorial_track = QProgressBar()
        self.tutorial_track.setObjectName("TutorialModeTrack")
        self.tutorial_track.setFixedHeight(5)
        self.tutorial_track.setTextVisible(False)
        layout.addWidget(self.tutorial_track)
        self.tutorial_track.hide()
        toggle.toggled.connect(self.toggle_tutorial_mode)
        self.show_tutorial_idle(self._tutorial_owner is not None)
        return card

    def set_tutorial_checked(self, checked):
        previous = self.tutorial_toggle.blockSignals(True)
        self.tutorial_toggle.setChecked(checked)
        self.tutorial_toggle.setText("ON" if checked else "OFF")
        self.tutorial_toggle.blockSignals(previous)

    def show_tutorial_idle(self, active=False, message=None):
        self.set_tutorial_checked(active)
        self.tutorial_toggle.setEnabled(True)
        self.tutorial_track.hide()
        self.tutorial_status.setText(
            message or ("NIM-SYN Lite · active" if active else "Explore with synthetic data")
        )

    def update_tutorial_progress(self, label, completed, total):
        if self._tutorial_worker is None:
            return
        if self._tutorial_cancel_requested:
            return
        self.tutorial_status.setText(label)
        self.tutorial_track.show()
        if total > 0:
            self.tutorial_track.setRange(0, total)
            self.tutorial_track.setValue(min(completed, total))
        else:
            self.tutorial_track.setRange(0, 0)

    def toggle_tutorial_mode(self, checked):
        # The existing normal window is preserved, rather than copying all its widget state.
        if self._tutorial_owner is not None:
            if not checked:
                self._tutorial_owner.suspend_tutorial_workspace(self)
            return
        if self._tutorial_worker is not None:
            if not checked:
                self._tutorial_cancel_requested = True
                self._tutorial_worker.requestInterruption()
                self.tutorial_toggle.setEnabled(False)
                self.tutorial_toggle.setText("OFF")
                self.tutorial_status.setText("Cancelling…")
            return
        if not checked:
            return
        if getattr(self, "_transform_busy", False):
            QMessageBox.information(self, "Tutorial Mode", "Wait for the Transformer assessment to finish first.")
            self.show_tutorial_idle()
            return
        for name in ("dup_worker", "metadata_worker", "dm_worker"):
            worker = getattr(self, name, None)
            if worker is not None and worker.isRunning():
                QMessageBox.information(self, "Tutorial Mode", "Wait for the current operation to finish first.")
                self.show_tutorial_idle()
                return
        if self.tutorial_workspace_busy():
            self.show_tutorial_idle(False)
            QMessageBox.information(self, "Tutorial Mode", "Finish the current operation before switching workspaces.")
            return
        if self._tutorial_window is not None:
            self.resume_tutorial_workspace()
            return
        location = QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation)
        if not location:
            QMessageBox.warning(self, "Tutorial Mode", "Could not locate application data storage.")
            self.show_tutorial_idle()
            return
        # The inline loader is nonmodal. Suspend other module actions while preparing
        # so a normal scan cannot start in the background before the window switch.
        self._tutorial_cancel_requested = False
        self._tutorial_normal_timer_active = self.dm_refresh_timer.isActive()
        self.dm_refresh_timer.stop()
        self._tutorial_sidebar_enabled = self.module_sidebar.isEnabled()
        self._tutorial_tabs_enabled = self.tabs.isEnabled()
        self.module_sidebar.setEnabled(False)
        self.tabs.setEnabled(False)
        self.tutorial_toggle.setText("ON")
        self.tutorial_status.setText("Preparing tutorial data…")
        self.tutorial_track.setRange(0, 0)
        self.tutorial_track.show()
        self._tutorial_worker = TutorialPreparation(Path(location) / "tutorial", self)
        self._tutorial_worker.progress.connect(self.update_tutorial_progress)
        self._tutorial_worker.finished.connect(self.tutorial_preparation_finished)
        self._tutorial_worker.start()

    def tutorial_preparation_finished(self):
        worker = self._tutorial_worker
        cancelled = self._tutorial_cancel_requested or worker.cancelled
        error, workspace = worker.error, worker.workspace
        self._tutorial_worker = None
        worker.deleteLater()
        self.module_sidebar.setEnabled(self._tutorial_sidebar_enabled)
        self.tabs.setEnabled(self._tutorial_tabs_enabled)
        self.tutorial_toggle.setEnabled(True)
        if cancelled or error or workspace is None:
            if self._tutorial_normal_timer_active:
                self.dm_refresh_timer.start()
            self.show_tutorial_idle(False, "Download cancelled" if cancelled else "Dataset unavailable")
            if not cancelled:
                QMessageBox.warning(
                    self, "Tutorial Mode unavailable",
                    (error or "No tutorial workspace was prepared.") +
                    "\n\nFor development, generate/download the verified fixture and set "
                    "NIM_STUDIO_TUTORIAL_ARCHIVE to its ZIP path before launching."
                )
            return

        # Suspend the normal renderer BEFORE constructing the tutorial UI. Two
        # simultaneously painting full-size windows can strain native resources.
        geometry = self.geometry()
        window_state = self.windowState()
        self.hide()
        self.setUpdatesEnabled(False)
        try:
            tutorial = type(self)(tutorial_owner=self)
            tutorial.setAttribute(Qt.WA_DeleteOnClose, True)
            tutorial.apply_tutorial_workspace(workspace)
            # Select the previous module only on initial activation.
            label = self.tabs.tabText(self.tabs.currentIndex())
            for index in range(tutorial.tabs.count()):
                if tutorial.tabs.tabText(index) == label:
                    tutorial.tabs.setCurrentIndex(index)
                    break
            tutorial.setGeometry(geometry)
            tutorial.setWindowState(window_state)
            self._tutorial_window = tutorial
            tutorial.show()
        except Exception as exc:
            self._tutorial_window = None
            self.setUpdatesEnabled(True)
            self.show()
            if self._tutorial_normal_timer_active:
                self.dm_refresh_timer.start()
            self.show_tutorial_idle(False, "Could not open workspace")
            QMessageBox.warning(self, "Tutorial Mode", f"Could not open the tutorial workspace: {exc}")

    def apply_tutorial_workspace(self, workspace):
        root = Path(workspace)
        source = root / "source"
        output = root / "bids_output"
        self.tutorial_root = root
        self.project_root_name.setText("NIM_Synth_Tut_01")
        self.project_parent_path.setText(str(root / "project"))
        self.database_parent_path.setText(str(root))
        self.dataset_container_name.setText("bids_output")
        self.dataset_layout.setCurrentIndex(1)  # Standalone BIDS root.
        self.global_subject_count.setValue(20)
        self.use_sessions.setChecked(True)
        self.session_count.setValue(2)
        self.add_custom_session()
        self.add_custom_session()
        for field, value in zip(self.session_label_fields, ("BL", "M12")):
            field.setText(value)
        self.transform_transfer_mode.setCurrentText("Copy and rename")
        self.transform_source.setText(str(source))
        self.transform_output.setText(str(output))
        # Metadata builder expects a BIDS root; after using Transformer the user can scan it.
        # Prefer an existing transformed BIDS dataset; otherwise scan the extracted source.
        self.metadata_scan_root.setText(str(source))
        self.dm_root_path.setText(str(source))
        self.dup_path.setText(str(source))
        for checkbox in (
            self.enable_project_builder, self.enable_study_builder,
            self.enable_bids_transformer, self.enable_metadata_builder,
            self.enable_data_management, self.enable_duplicate_audit,
        ):
            checkbox.setChecked(True)
        self.tabs.setCurrentWidget(self.start_tab)

    def tutorial_workspace_busy(self):
        if getattr(self, "_transform_busy", False):
            return True
        for name in ("dup_worker", "metadata_worker", "dm_worker", "_tutorial_worker"):
            worker = getattr(self, name, None)
            if worker is not None and (name == "_tutorial_worker" or worker.isRunning()):
                return True
        return False

    def resume_tutorial_workspace(self):
        tutorial = self._tutorial_window
        if tutorial is None:
            return
        if self.tutorial_workspace_busy() or tutorial.tutorial_workspace_busy():
            self.show_tutorial_idle(False)
            QMessageBox.information(self, "Tutorial Mode", "Finish the current operation before switching workspaces.")
            return
        self._tutorial_normal_timer_active = self.dm_refresh_timer.isActive()
        self.dm_refresh_timer.stop()
        geometry, state = self.geometry(), self.windowState()
        self.show_tutorial_idle(True, "Tutorial workspace resumed")
        self.hide()
        self.setUpdatesEnabled(False)
        tutorial.setGeometry(geometry)
        tutorial.setWindowState(state)
        tutorial.setUpdatesEnabled(True)
        tutorial.show_tutorial_idle(True, "Tutorial workspace resumed")
        if getattr(tutorial, "_tutorial_saved_refresh", False):
            tutorial.dm_refresh_timer.start()
        tutorial.show()
        tutorial.raise_()
        tutorial.activateWindow()

    def suspend_tutorial_workspace(self, tutorial):
        if self._tutorial_window is not tutorial:
            return
        if tutorial.tutorial_workspace_busy() or self.tutorial_workspace_busy():
            tutorial.show_tutorial_idle(True, "Operation in progress")
            QMessageBox.information(tutorial, "Tutorial Mode", "Finish the current operation before switching workspaces.")
            return
        geometry, state = tutorial.geometry(), tutorial.windowState()
        tutorial._tutorial_saved_refresh = tutorial.dm_refresh_timer.isActive()
        tutorial.dm_refresh_timer.stop()
        # Do not call close(), deleteLater(), clear(), reset() or reapply the dataset.
        tutorial.show_tutorial_idle(False, "Tutorial workspace paused")
        tutorial.hide()
        tutorial.setUpdatesEnabled(False)
        self.show_tutorial_idle(False, "Research workspace restored")
        self.setGeometry(geometry)
        self.setWindowState(state)
        self.setUpdatesEnabled(True)
        if self._tutorial_normal_timer_active:
            self.dm_refresh_timer.start()
        self.show()
        self.raise_()
        self.activateWindow()

    def tutorial_prepare_owner_close(self):
        """Explicit exit only: never implicitly lose a retained tutorial draft."""
        tutorial = self._tutorial_window
        if tutorial is None:
            return True
        if tutorial.tutorial_workspace_busy():
            QMessageBox.information(self, "Tutorial Mode", "Finish the tutorial operation before exiting.")
            return False
        if QMessageBox.question(self, "Exit NIM Studio", "Close both workspaces? Unsaved interface edits will not be restored on restart. Files already saved remain on disk.") != QMessageBox.Yes:
            return False
        tutorial._tutorial_disposing = True
        if not tutorial.close():
            tutorial._tutorial_disposing = False
            return False
        self._tutorial_window = None
        return True

    def tutorial_exit(self, tutorial):
        # Called by the existing closeEvent only on an explicit final close.
        if self._tutorial_window is not tutorial:
            return
        self._tutorial_window = None
        if getattr(tutorial, "_tutorial_disposing", False):
            return
        self.show_tutorial_idle(False)
        if self._tutorial_normal_timer_active:
            self.dm_refresh_timer.start()
        self.setUpdatesEnabled(True)
        self.show()
        self.raise_()
        self.activateWindow()
