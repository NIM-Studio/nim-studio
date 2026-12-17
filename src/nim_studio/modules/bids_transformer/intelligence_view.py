"""Pattern-level review workspace layered over the existing mapping table."""
from collections import Counter
from pathlib import Path
import re

from nim_studio.core.compat import (
    QComboBox, QDialog, QDialogButtonBox, QGroupBox, QHBoxLayout, QLabel,
    QLineEdit, QMessageBox, QPushButton, QStandardItem, QStandardItemModel,
    QTableView, QVBoxLayout, Qt,
)
from nim_studio.services.dataset_intelligence import (
    group_inventory, group_rule_preview, route_blocker,
)
from nim_studio.services.transformer_scan import architecture_data
from nim_studio.services.transformer_external import filename_preflight, probe_bidscoin

try:
    from PySide6.QtCore import QThread
    from PySide6.QtWidgets import QHeaderView
except ImportError:
    from PySide2.QtCore import QThread
    from PySide2.QtWidgets import QHeaderView


class ExternalWorker(QThread):
    def __init__(self, kind, paths, parent):
        super().__init__(parent)
        self.kind, self.paths = kind, paths
        self.result = None

    def run(self):
        try:
            if self.kind == "coin":
                self.result = probe_bidscoin(self.isInterruptionRequested)
            else:
                self.result = filename_preflight(self.paths, self.isInterruptionRequested)
        except Exception as exc:
            self.result = {"status": "incomplete", "detail": f"External process error: {type(exc).__name__}"}


class TransformerIntelligenceMixin:
    def build_transformer_intelligence_panel(self):
        self.transform_source_evidence = {}
        self.transform_groups = []
        self.transform_coin_probe = "Not checked — BIDScoin conversion not executed."
        self.transform_filename_result = "Not run — filename-only check, not full validation."
        box = QGroupBox("Dataset intelligence — review recurring patterns")
        layout = QVBoxLayout(box)
        self.transform_family_label = QLabel("Assess a dataset to identify data families and recurring file patterns.")
        self.transform_family_label.setWordWrap(True)
        self.transform_family_label.setObjectName("HintLabel")
        layout.addWidget(self.transform_family_label)
        self.transform_group_table = QTableView()
        self.transform_group_table.setSelectionBehavior(QTableView.SelectRows)
        self.transform_group_table.setSelectionMode(QTableView.SingleSelection)
        self.transform_group_table.setEditTriggers(QTableView.NoEditTriggers)
        self.transform_group_table.setAlternatingRowColors(True)
        self.transform_group_table.setMinimumHeight(240)
        self.transform_group_table.verticalHeader().setDefaultSectionSize(32)
        self.transform_group_table.setShowGrid(False)
        layout.addWidget(self.transform_group_table)
        self.transform_group_detail = QLabel("Select a pattern to inspect its evidence and proposed route.")
        self.transform_group_detail.setWordWrap(True)
        self.transform_group_detail.setTextFormat(Qt.PlainText)
        self.transform_group_detail.setObjectName("HintLabel")
        layout.addWidget(self.transform_group_detail)
        self.transform_group_table.clicked.connect(self.show_transformer_group_details)
        self.transform_group_table.doubleClicked.connect(lambda *_: self.edit_transformer_group())
        bar = QHBoxLayout()
        for label, fn in (
            ("Edit pattern rule…", self.edit_transformer_group),
            ("Confirm pattern", self.confirm_transformer_group),
            ("View individual mappings", self.view_transformer_group),
        ):
            button = QPushButton(label)
            button.clicked.connect(fn)
            bar.addWidget(button)
        bar.addStretch()
        layout.addLayout(bar)
        self.refresh_transformer_groups([], [])
        return box

    def refresh_transformer_groups(self, rows, roots):
        table = self.transform_group_table
        current = table.currentIndex()
        keep_key = None
        if current.isValid() and current.row() < len(self.transform_groups):
            keep_key = self.transform_groups[current.row()][0].group_key
        self.transform_groups = group_inventory(rows, roots, self.transform_source_evidence)
        families = Counter()
        for ev, indices in self.transform_groups:
            families[ev.family] += len(indices)
        labels = {"beh":"Behavioural", "eye":"Eye tracking", "eeg":"EEG", "unclassified":"Unclassified"}
        counts = "  ·  ".join(f"{labels.get(f, f.upper())}: {n:,}" for f, n in sorted(families.items()))
        self.transform_family_label.setText(
            f"{len(rows):,} files · {len(self.transform_groups):,} recurring patterns\n{counts}"
            if rows else "Assess a dataset to identify data families and recurring file patterns.")
        previous = table.model()
        model = QStandardItemModel(table)
        model.setHorizontalHeaderLabels(["Data family", "Recurring source pattern", "Format / role", "Files", "Proposed route", "Status"])
        selected_row = None
        architecture = self.transform_architecture_info
        flagged = architecture.get("collisions", set()) | architecture.get("unknown", set()) | architecture.get("deferred", set())
        for n, (ev, indices) in enumerate(self.transform_groups):
            if ev.group_key == keep_key:
                selected_row = n
            routes = sorted({rows[i][5] + "/" + rows[i][10] for i in indices if rows[i][0] == "yes"})
            review = sum(rows[i][0] == "yes" and (rows[i][2] != "ok" or i in flagged or bool(route_blocker(rows[i]))) for i in indices)
            included = sum(rows[i][0] == "yes" for i in indices)
            values = [labels.get(ev.family, ev.family.upper()), ev.pattern,
                      ev.format + " · " + ev.role, str(len(indices)),
                      ", ".join(routes) if routes else "Not included",
                      f"{review:,} review" if review else "Confirmed" if included else "Excluded"]
            items = [QStandardItem(v) for v in values]
            for item in items:
                item.setEditable(False)
                item.setToolTip(ev.pattern + "\n" + ev.header + "\n" + ev.suggestion)
            model.appendRow(items)
        table.setModel(model)
        if previous is not None:
            previous.deleteLater()
        header = table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        for col in (2, 4):
            header.setSectionResizeMode(col, QHeaderView.Interactive)
        table.setColumnWidth(2, 220)
        table.setColumnWidth(4, 170)
        for col in (3, 5):
            header.setSectionResizeMode(col, QHeaderView.ResizeToContents)
        if selected_row is not None:
            table.selectRow(selected_row)
            self.show_transformer_group_details()
        else:
            self.transform_group_detail.setText("Select a pattern to inspect its evidence and proposed route.")

    def selected_transformer_group(self, warn=True):
        if getattr(self, "transform_plan_stale", False):
            if warn:
                QMessageBox.warning(self, "Reassess source", "Assess the selected dataset before editing its patterns.")
            return None
        index = self.transform_group_table.currentIndex()
        if not index.isValid() or index.row() >= len(self.transform_groups):
            if warn:
                QMessageBox.information(self, "Select a pattern", "Select one recurring source pattern first.")
            return None
        return self.transform_groups[index.row()]

    def show_transformer_group_details(self, *_):
        selected = self.selected_transformer_group(warn=False)
        if not selected:
            return
        ev, indices = selected
        root = f"Source {ev.root_number}"
        self.transform_group_detail.setText(
            f"{root} · {len(indices):,} files · {ev.layer}\n"
            f"Example: {ev.relative}\nEvidence: {ev.header}\nSuggested handling: {ev.suggestion}")

    def view_transformer_group(self):
        selected = self.selected_transformer_group()
        if not selected:
            return
        ev, indices = selected
        self.transform_branch_rows = set(indices)
        self.transform_branch_label.setText(f"Pattern: {ev.family} · {len(indices):,} mappings")
        self.reset_transformer_filters()
        self.apply_transformer_table_filter()
        self.reveal_transformer_mappings()
        self.transform_scroll.ensureWidgetVisible(self.transform_table)

    def edit_transformer_group(self):
        selected = self.selected_transformer_group()
        if not selected:
            return
        ev, indices = selected
        rows, roots = self.transformer_rows(), self.transformer_roots()
        output = self.transform_output.text().strip()
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Review rule — {len(indices):,} matching files")
        layout = QVBoxLayout(dialog)
        note = QLabel(f"{ev.pattern}\nRepresentative: {ev.relative}\nEvidence: {ev.header}\n{ev.suggestion}")
        note.setWordWrap(True)
        note.setTextFormat(Qt.PlainText)
        layout.addWidget(note)
        route = QComboBox()
        options = [("keep", "Keep current proposed route"),
                   ("source", "Retain original hierarchy in sourcedata"),
                   ("anat-T1w", "T1-weighted MRI (anat/T1w)"),
                   ("anat-T2w", "T2-weighted MRI (anat/T2w)"),
                   ("anat-FLAIR", "FLAIR MRI (anat/FLAIR)"),
                   ("func-bold", "Functional MRI (func/bold)"),
                   ("dwi", "Diffusion MRI (dwi/dwi)"),
                   ("beh", "Standalone behavioural data (beh/beh)"),
                   ("eeg-events", "EEG-linked events (eeg/events)"),
                   ("func-events", "fMRI-linked events (func/events)"),
                   ("eeg", "Raw EEG recording/companion (eeg/eeg)"),
                   ("eeg-physio", "Eye tracking with EEG (eeg/physio)"),
                   ("beh-physio", "Eye tracking with standalone behaviour (beh/physio)"),
                   ("func-physio", "Eye tracking with fMRI (func/physio)")]
        for key, title in options:
            route.addItem(title, key)
        layout.addWidget(QLabel("Destination rule"))
        layout.addWidget(route)
        task = QLineEdit()
        task.setPlaceholderText("Keep current task labels")
        layout.addWidget(QLabel("Shared task (optional)"))
        layout.addWidget(task)
        recording = QLineEdit()
        recording.setPlaceholderText("e.g. eye1 (required for eye tracking)")
        layout.addWidget(QLabel("Physiology recording label"))
        layout.addWidget(recording)
        recording.setEnabled(False)
        route.currentIndexChanged.connect(lambda *_: recording.setEnabled(str(route.currentData()).endswith("-physio")))
        capture = QLineEdit()
        capture.setPlaceholderText("Optional regular expression with named captures")
        layout.addWidget(QLabel("Extract variable entities from each filename (advanced)"))
        layout.addWidget(capture)
        help_label = QLabel("Example: sub_(?P<subject>[0-9]+)_run(?P<run>[0-9]+).*  — match the entire filename; any unmatched file prevents the rule. Subject/session/task/run labels are not overwritten unless specified.")
        help_label.setWordWrap(True)
        layout.addWidget(help_label)
        if self.transform_subject_mode.currentText() == "Renumber detected subjects sequentially":
            capture.setEnabled(False)
            help_label.setText("Capture disabled while sequential subject renumbering is active. Existing detected IDs are preserved.")
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        execute = getattr(dialog, "exec", None) or dialog.exec_
        if execute() != QDialog.Accepted:
            return
        if len(capture.text()) > 300:
            QMessageBox.warning(self, "Pattern too long", "Use a shorter, specific filename pattern.")
            return
        try:
            prepared = group_rule_preview(rows, indices, roots, output, self.build_transformer_proposed_path,
                route=route.currentData(), task=task.text().strip(), capture=capture.text().strip(),
                recording=recording.text().strip() if recording.isEnabled() else "")
        except (ValueError, re.error, OSError) as exc:
            QMessageBox.warning(self, "Rule not applied", str(exc))
            return
        planned = list(rows)
        for index, row in prepared.items():
            planned[index] = row
        info = architecture_data(planned, roots, output)
        blocked = sum(bool(route_blocker(row)) for row in prepared.values())
        collided = sum(index in info["collisions"] for index in prepared)
        examples = "\n".join(f"{Path(row[4]).name}  →  {Path(row[13]).name}" for row in list(prepared.values())[:3])
        message = (f"Apply this rule to {len(prepared):,} matching files?\n\n{examples}\n\n"
                   f"{blocked:,} still need format/entity resolution; {collided:,} have colliding targets. "
                   "No source files will be changed. All affected mappings will still require confirmation.")
        if QMessageBox.question(self, "Preview mapping rule", message) != QMessageBox.Yes:
            return
        self.apply_transformer_group_rows(prepared)

    def apply_transformer_group_rows(self, prepared):
        previous = self.transform_filter_active
        self.transform_filter_active = True
        self.transform_table.setUpdatesEnabled(False)
        try:
            for index, row in prepared.items():
                for col, value in enumerate(row):
                    item = self.transform_model.item(index, col)
                    if item.text() != value:
                        item.setText(value)
        finally:
            self.transform_filter_active = previous
            self.transform_table.setUpdatesEnabled(True)
        self.transform_filename_result = "Not run — mapping changed."
        self.invalidate_transformer_plan()
        self.update_transformer_summary()

    def confirm_transformer_group(self):
        selected = self.selected_transformer_group()
        if not selected:
            return
        ev, indices = selected
        rows = self.transformer_rows()
        info = self.transform_architecture_info
        eligible = [i for i in indices if rows[i][0] == "yes"]
        blockers = Counter()
        for i in eligible:
            row = rows[i]
            problem = route_blocker(row)
            if problem:
                blockers[problem] += 1
            if i in info.get("collisions", set()):
                blockers["Resolve colliding destination paths."] += 1
            if row[2] == "excluded":
                blockers["Included file is marked excluded."] += 1
            if row[11] in {".vhdr", ".vmrk", ".eeg", ".set", ".fdt"} and Path(row[4]).name != Path(row[13]).name:
                blockers["Linked recording names require a format-specific adapter or original hierarchy."] += 1
        if blockers:
            QMessageBox.warning(self, "Resolve pattern before confirmation",
                "\n".join(f"{count:,} · {problem}" for problem, count in blockers.items()))
            return
        if not eligible:
            QMessageBox.information(self, "No included mappings", "This pattern has no included files.")
            return
        message = (f"Confirm the proposed mappings for {len(eligible):,} included files?\n\n"
                   f"Example: {ev.relative}\n→ {rows[eligible[0]][13]}\n\n"
                   "Confirm participant/session/task rules, file type and companion relationships. "
                   "This is user review, not BIDS validation.")
        if QMessageBox.question(self, "Confirm pattern", message) != QMessageBox.Yes:
            return
        prepared = {i:list(rows[i]) for i in eligible}
        for row in prepared.values():
            row[2] = "ok"
        self.apply_transformer_group_rows(prepared)

    def start_transformer_external_check(self, kind):
        if self._transform_busy:
            return
        paths = []
        if kind == "filename":
            if self.transform_plan_stale or not self.transform_model.rowCount():
                QMessageBox.information(self, "No current proposal", "Assess the source before validating proposed filenames.")
                return
            # Validate proposed filenames, including explicit projected conversion
            # targets. This does not validate or execute the actual conversion.
            output = Path(self.transform_output.text().strip())
            for row in self.transformer_rows():
                rule = row[15].lower()
                if row[0] != "yes" or row[5] == "sourcedata/vendor" or ("conversion deferred" in rule and "planned target" not in rule):
                    continue
                try:
                    paths.append(Path(row[13]).relative_to(output).as_posix())
                except ValueError:
                    QMessageBox.warning(self, "Unsafe proposal", "A target is outside the selected destination.")
                    return
            if not paths:
                QMessageBox.information(self, "No eligible filenames", "Resolve or review the proposed raw BIDS mappings first.")
                return
        self._transform_busy = True
        self._transform_cancel_requested = False
        self.transformer_tab.setEnabled(False)
        self.processing_status.update_stage("Checking BIDScoin installation…" if kind == "coin" else "Checking proposed BIDS filenames…")
        self._transform_scan_worker = ExternalWorker(kind, paths, self)
        self._transform_scan_worker.finished.connect(self.finish_transformer_external_check)
        self._transform_scan_worker.start()

    def finish_transformer_external_check(self):
        worker = self._transform_scan_worker
        self._transform_scan_worker = None
        result, kind = worker.result or {}, worker.kind
        worker.deleteLater()
        cancelled = self._transform_cancel_requested
        detail = "Cancelled." if cancelled else result.get("detail", "External check incomplete.")
        if kind == "coin":
            self.transform_coin_probe = detail
        else:
            self.transform_filename_result = detail
        self.refresh_transformer_external_status()
        self._transform_busy = False
        self.transformer_tab.setEnabled(True)
        self.processing_status.finish("External check cancelled" if cancelled else "External check finished",
                                      not cancelled and result.get("status") in {"checked", "available"})
        self.update_transform_execute_state()
