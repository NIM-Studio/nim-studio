"""Responsive Transformer scan, expandable paths and batch mapping review."""
from pathlib import Path
import re

from nim_studio.core.compat import (
    QComboBox, QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QPushButton, QStandardItem, QStandardItemModel, QTimer,
    QVBoxLayout, Qt,
)
from nim_studio.modules.bids_transformer.detection import TransformerDetectionMixin
from nim_studio.services.transformer_scan import (
    EDITABLE_COLUMNS, HEADERS, ScanCancelled, architecture_data, scan_rows,
)
from nim_studio.standards.bids_modalities import BIDS_MODALITIES

try:
    from PySide6.QtCore import QAbstractItemModel, QModelIndex, QThread, Signal
    from PySide6.QtWidgets import QHeaderView, QTreeView
except ImportError:
    from PySide2.QtCore import QAbstractItemModel, QModelIndex, QThread, Signal
    from PySide2.QtWidgets import QHeaderView, QTreeView


class FrozenDetector(TransformerDetectionMixin):
    """Reuse the detection logic without ever reading a GUI widget in the worker."""
    def __init__(self, keywords, custom_folders):
        self.keywords = frozenset(keywords)
        self.custom_folders = tuple(custom_folders)

    def selected_bep_route_keywords(self):
        return self.keywords

    def get_custom_extension_folders(self):
        return self.custom_folders


class TransformerScanWorker(QThread):
    progress = Signal(str, int, int)

    def __init__(self, roots, output, detector, modality, renumber, digits, parent=None, direct=False):
        super().__init__(parent)
        self.args = (roots, output, detector)
        self.direct = direct
        self.modality = modality
        self.renumber = renumber
        self.digits = digits
        self.result = None
        self.evidence = {}
        self.detector = detector
        detector.source_roots = roots
        self.error = None
        self.cancelled = False

    def run(self):
        try:
            from nim_studio.services.assessment import walk_files
            def inventory(root, errors):
                from nim_studio.services.direct_transform import AUDIT_REL
                for path, info in walk_files(root, errors):
                    if self.direct and Path(path).is_relative_to(Path(root) / AUDIT_REL) and Path(path).name.startswith("direct_transform_") and Path(path).suffix == ".jsonl":
                        continue
                    yield path, info
            self.result = scan_rows(
                *self.args, inventory, allowed_modality=self.modality,
                renumber=self.renumber, digits=self.digits,
                cancelled=self.isInterruptionRequested, report=self.progress.emit,
                evidence_by_path=self.evidence,
            )
        except ScanCancelled:
            self.cancelled = True
        except Exception as exc:
            self.error = str(exc)


class PathNode:
    def __init__(self, name="", parent=None, index=0):
        self.name, self.parent, self.position = name, parent, index
        self.key = (parent.key + '/' if parent and parent.key else '') + name
        self.children = []
        self.lookup = {}
        self.rows = []

    def insert(self, relative, row):
        node = self
        node.rows.append(row)
        for part in relative.split("/"):
            if not part:
                continue
            if part not in node.lookup:
                child = PathNode(part, node, len(node.children))
                node.lookup[part] = child
                node.children.append(child)
            node = node.lookup[part]
            node.rows.append(row)


class ArchitectureModel(QAbstractItemModel):
    """An expandable tree; leaves retain all mapping row indices."""
    def __init__(self, entries=(), flagged=(), collisions=(), parent=None):
        super().__init__(parent)
        self.root = PathNode()
        self.flagged = set(flagged)
        self.collisions = set(collisions)
        for relative, row in sorted(entries):
            self.root.insert(relative, row)

    def columnCount(self, parent=QModelIndex()):
        return 2

    def rowCount(self, parent=QModelIndex()):
        if parent.isValid() and parent.column() != 0:
            return 0
        node = parent.internalPointer() if parent.isValid() else self.root
        return len(node.children)

    def index(self, row, column, parent=QModelIndex()):
        if not self.hasIndex(row, column, parent):
            return QModelIndex()
        node = parent.internalPointer() if parent.isValid() else self.root
        return self.createIndex(row, column, node.children[row])

    def parent(self, index):
        if not index.isValid():
            return QModelIndex()
        parent = index.internalPointer().parent
        if parent is None or parent is self.root:
            return QModelIndex()
        return self.createIndex(parent.position, 0, parent)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return ("Path", "Mappings / review")[section] if 0 <= section < 2 else None
        return None

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        node = index.internalPointer()
        if role == Qt.DisplayRole:
            if index.column() == 0:
                return node.name + ("/" if node.children else "")
            count = len(node.rows)
            issues = sum(i in self.flagged for i in node.rows)
            if not node.children and count > 1 and any(i in self.collisions for i in node.rows):
                return f"{count} · collision"
            return f"{count} · {issues} review" if issues else str(count)
        if role == Qt.ToolTipRole:
            return "Double-click to review the mapping rows for this path."
        return None


class TransformerWorkspaceMixin:
    def create_transformer_tree(self):
        tree = QTreeView()
        tree.setObjectName("TransformerArchitectureTree")
        tree.setMinimumHeight(265)
        tree.setAlternatingRowColors(True)
        tree.setUniformRowHeights(True)
        tree.setModel(ArchitectureModel(parent=tree))
        tree.header().setSectionResizeMode(0, QHeaderView.Stretch)
        tree.header().setSectionResizeMode(1, QHeaderView.Fixed)
        tree.setColumnWidth(1, 125)
        tree._expanded_paths = set()
        tree.expanded.connect(lambda i, t=tree: t._expanded_paths.add(i.internalPointer().key))
        tree.collapsed.connect(lambda i, t=tree: t._expanded_paths.discard(i.internalPointer().key))
        tree.doubleClicked.connect(lambda index, t=tree: self.review_transformer_branch(t, index))
        return tree

    def review_transformer_branch(self, tree, index=None):
        index = index if index is not None else tree.currentIndex()
        if not index.isValid():
            QMessageBox.information(self, "Select a branch", "Select a folder or file to review its mappings.")
            return
        self.transform_branch_rows = set(index.internalPointer().rows)
        self.transform_branch_label.setText(f"Branch: {index.internalPointer().name} · {len(self.transform_branch_rows):,} mappings")
        self.reset_transformer_filters()
        self.apply_transformer_table_filter()
        self.reveal_transformer_mappings()
        self.transform_scroll.ensureWidgetVisible(self.transform_table)

    def clear_transformer_branch(self):
        self.transform_branch_rows = None
        self.transform_branch_label.setText("All architecture branches")
        self.apply_transformer_table_filter()

    def transformer_rows(self):
        model = self.transform_model
        return [[model.item(row, col).text() for col in range(len(HEADERS))]
                for row in range(model.rowCount())]

    def install_transformer_tree(self, tree, entries, flagged, collisions=()):
        previous = tree.model()
        expanded = set(tree._expanded_paths)
        model = ArchitectureModel(entries, flagged, collisions, tree)
        tree.setModel(model)
        if previous is not None:
            previous.deleteLater()
        tree.header().setSectionResizeMode(0, QHeaderView.Stretch)
        tree.header().setSectionResizeMode(1, QHeaderView.Fixed)
        tree.setColumnWidth(1, 125)
        if not expanded:
            tree.expandToDepth(0)
        else:
            for path in sorted(expanded, key=lambda x: x.count("/")):
                node, index = model.root, QModelIndex()
                for part in path.split("/"):
                    node = node.lookup.get(part)
                    if node is None:
                        break
                    index = model.index(node.position, 0, index)
                else:
                    tree.expand(index)

    def rebuild_transformer_architecture(self):
        if not hasattr(self, "transform_source_tree"):
            return
        rows = self.transformer_rows()
        roots = self.transformer_roots()
        output = self.transform_output.text().strip()
        info = architecture_data(rows, roots, output)
        self.transform_architecture_info = info
        flagged = info["unknown"] | info["review"] | info["collisions"] | info["deferred"]
        self.install_transformer_tree(self.transform_source_tree, info["source"], flagged)
        self.install_transformer_tree(self.transform_proposal_tree, info["target"], flagged, info["collisions"])
        self.transform_quality_label.setText(
            f"{len(rows):,} inventoried mappings  ·  {info['included']:,} included  ·  "
            f"{info['unique_targets']:,} distinct destinations  ·  {len(info['review']):,} review  ·  "
            f"{len(info['unknown']):,} unresolved  ·  {info['collision_groups']:,} collision groups  ·  "
            f"{len(info['deferred']):,} conversion deferred"
        )
        self.transform_review_issues_button.setText(f"Review ({len(info['review'] | info['unknown']):,})")
        self.transform_collision_issues_button.setText(f"Collisions ({info['collision_groups']:,})")
        if hasattr(self, 'transform_group_table'):
            self.refresh_transformer_groups(rows, roots)
        self.refresh_transformer_external_status()
        self.apply_transformer_table_filter()

    def refresh_transformer_external_status(self):
        for side, label in getattr(self, "transform_validator_labels", {}).items():
            field = self.transform_output if side else self.transform_source
            path = Path(field.text()).expanduser().resolve() if field.text().strip() else None
            label.setText(self.transform_validator_results.get(path, "Actual validation: not run"))
        if not hasattr(self, "transform_coin_status_label"):
            return
        self.transform_coin_status_label.setText("BIDScoin: " + self.transform_coin_probe)
        self.transform_filename_status_label.setText("BIDS Validator: " + self.transform_filename_result)
        info = self.transform_architecture_info
        has_rows = self.transform_model.rowCount() and not self.transform_plan_stale
        for side, (coin, validator) in self.transform_tool_panels.items():
            field = self.transform_output if side else self.transform_source
            path = Path(field.text()).expanduser().resolve() if field.text().strip() else None
            actual = self.transform_validator_results.get(path, "Not run — select an actual BIDS root")
            if not has_rows:
                coin.update_values(["Not assessed", "Not assessed", "No conversion executed"])
                validator.update_values(["Not assessed", "Not assessed", "Not assessed", actual])
                continue
            coin.update_values([
                f"{len(info.get('target', [])):,} proposed paths" if side else f"{len(self.transform_groups):,} source patterns (NIM)",
                f"{len(info.get('unknown', [])):,} unresolved included mappings",
                f"{len(info.get('deferred', [])):,} deferred; no conversion executed",
            ])
            validator.update_values([
                "Virtual hierarchy" if side else "Observed paths; not validated",
                self.transform_filename_result if side else "Source conventions not verified",
                "Metadata and companion links require assessment",
                actual,
            ])

    def reset_transformer_filters(self, issue=0):
        self._transform_suppress_filter = True
        try:
            self.transform_filter_status.setCurrentIndex(0)
            self.transform_filter_modality.clear()
            self.transform_filter_search.clear()
            self.transform_show_warnings_only.setChecked(False)
            self.transform_issue_filter.setCurrentIndex(issue)
        finally:
            self._transform_suppress_filter = False

    def choose_transformer_issue(self, index):
        self.transform_branch_rows = None
        self.transform_branch_label.setText("All architecture branches")
        self.reset_transformer_filters(index)
        self.apply_transformer_table_filter()
        self.reveal_transformer_mappings()
        self.transform_scroll.ensureWidgetVisible(self.transform_table)

    def start_transformer_scan(self, roots, output, modality):
        if getattr(self, "_transform_busy", False):
            return
        self._transform_busy = True
        self._transform_cancel_requested = False
        self.transformer_tab.setEnabled(False)
        self.transform_dry_run_done = False
        self.transform_review_checkbox.setChecked(False)
        self.transform_missing_architecture = []
        self.transform_architecture_preview.setPlainText("Scan in progress. No files are modified.")
        self.transform_quality_label.setText("Assessment in progress — previous mapping is not current.")
        self.transform_plan_stale = True
        self.transform_filename_result = "Not run — assessment in progress."
        self.refresh_transformer_external_status()
        self.clear_transformer_branch()
        self.processing_status.update_stage("Starting source assessment…")
        detector = FrozenDetector(self.selected_bep_route_keywords(), self.get_custom_extension_folders())
        self._transform_scan_worker = TransformerScanWorker(
            roots, output, detector, modality,
            self.transform_subject_mode.currentText() == "Renumber detected subjects sequentially",
            self.transform_subject_digits.value(), self, direct=self.transformer_direct_mode(),
        )
        self._transform_scan_worker.progress.connect(self.transformer_scan_progress)
        self._transform_scan_worker.finished.connect(self.transformer_scan_finished)
        self._transform_scan_worker.start()

    def transformer_scan_progress(self, label, count, total):
        if not self._transform_cancel_requested or label.startswith("Rolling back"):
            self.processing_status.update_stage(label, count, total)
            if self._transform_cancel_requested:
                self.processing_status.cancel.setEnabled(False)

    def transformer_scan_finished(self):
        worker = self._transform_scan_worker
        self._transform_scan_worker = None
        result, error = worker.result, worker.error
        evidence = worker.evidence
        cancelled = self._transform_cancel_requested or worker.cancelled
        worker.deleteLater()
        if cancelled or error or result is None:
            self.finish_transformer_operation("Assessment cancelled" if cancelled else "Assessment failed")
            if error and not cancelled:
                QMessageBox.warning(self, "Assessment failed", error)
            return
        rows, errors = result
        self._transform_partial_errors = errors
        self.transform_source_evidence = evidence
        self.load_transformer_rows(rows, from_import=False)

    def load_transformer_rows(self, rows, from_import=False):
        """Populate a detached model in bounded GUI batches, then swap once."""
        self._transform_busy = True
        self._transform_cancel_requested = False
        self.transformer_tab.setEnabled(False)
        self.transform_plan_stale = True
        self.transform_direct_plan = None
        self._transform_pending_rows = rows
        self._transform_from_import = from_import
        if from_import:
            self.transform_direct_plan = None
            self._transform_partial_errors = []
            self.transform_source_evidence = {}
            self.transform_filename_result = "Not run — imported mapping."
        self._transform_build_index = 0
        self._transform_pending_model = QStandardItemModel(self)
        self._transform_pending_model.setHorizontalHeaderLabels(list(HEADERS))
        self._transform_build_timer = QTimer(self)
        self._transform_build_timer.timeout.connect(self.transformer_populate_batch)
        self.processing_status.update_stage("Preparing mapping table…", 0, len(rows))
        self._transform_build_timer.start(0)

    def transformer_populate_batch(self):
        try:
            self._transformer_populate_batch()
        except Exception as exc:
            self._transform_build_timer.stop()
            self._transform_build_timer.deleteLater()
            pending = getattr(self, "_transform_pending_model", None)
            if pending is not None and pending is not self.transform_model:
                pending.deleteLater()
            self._transform_pending_model = None
            self._transform_pending_rows = []
            self.transform_plan_stale = True
            self.finish_transformer_operation("Mapping preparation failed")
            QMessageBox.warning(self, "Mapping preparation failed", str(exc))

    def _transformer_populate_batch(self):
        if self._transform_cancel_requested:
            self._transform_build_timer.stop()
            self._transform_build_timer.deleteLater()
            self._transform_pending_model.deleteLater()
            self._transform_pending_model = None
            self._transform_pending_rows = []
            self.finish_transformer_operation("Mapping preparation cancelled")
            return
        rows = self._transform_pending_rows
        end = min(len(rows), self._transform_build_index + 128)
        model = self._transform_pending_model
        for row_values in rows[self._transform_build_index:end]:
            items = []
            for index, value in enumerate(row_values):
                item = QStandardItem(str(value))
                item.setEditable(index in EDITABLE_COLUMNS)
                items.append(item)
            model.appendRow(items)
        self._transform_build_index = end
        self.processing_status.update_stage("Preparing mapping table…", end, len(rows))
        if end < len(rows):
            return
        self._transform_build_timer.stop()
        self._transform_build_timer.deleteLater()
        # Never block the structural model signals of a model attached to a view.
        previous = self.transform_model
        self.transform_model = model
        self.transform_table.setModel(model)
        model.itemChanged.connect(self.on_transformer_table_changed)
        previous.deleteLater()
        self._transform_pending_rows = []
        self._transform_pending_model = None
        self.transform_branch_rows = None
        self.transform_branch_label.setText("All architecture branches")
        self.reset_transformer_filters()
        self.transform_plan_stale = False
        self.transform_missing_architecture = []
        self.transform_dry_run_done = False
        self.transform_review_checkbox.setChecked(False)
        self.transform_dry_run_label.setText("Dry-run status: not performed — review mappings")
        self.transform_architecture_preview.setPlainText(
            "Source mapping ready. Use Validate destination to inspect the actual destination components."
        )
        self.update_transformer_summary()
        self.finish_transformer_operation(f"Assessment complete · {end:,} mappings", success=True)
        if not self._transform_from_import and getattr(self, "_transform_partial_errors", []):
            QMessageBox.warning(self, "Partial source inventory", "Some entries could not be read. Review the scan before applying.")

    def cancel_transformer_operation(self):
        if not getattr(self, "_transform_busy", False):
            return
        self._transform_cancel_requested = True
        self.processing_status.cancelling()
        worker = getattr(self, "_transform_scan_worker", None)
        if worker is not None:
            worker.requestInterruption()

    def finish_transformer_operation(self, message, success=False):
        self._transform_busy = False
        self.transformer_tab.setEnabled(True)
        if not success:
            self.transform_quality_label.setText(message + ". Reassess before reviewing or applying a mapping.")
        self.processing_status.finish(message, success)
        self.update_transform_execute_state()

    def bulk_edit_transformer_rows(self):
        indices = sorted({i.row() for i in self.transform_table.selectedIndexes()
                          if not self.transform_table.isRowHidden(i.row())})
        if not indices:
            QMessageBox.information(self, "Select mappings", "Select one or more visible rows to edit.")
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Edit {len(indices):,} selected mappings")
        layout = QVBoxLayout(dialog)
        note = QLabel("Blank fields keep their existing values. Changes apply to every selected row; review the new mapping before transfer.")
        note.setWordWrap(True)
        layout.addWidget(note)
        modality = QComboBox()
        modality.addItems(["Keep existing"] + sorted(set(BIDS_MODALITIES) | {"phenotype", "sourcedata/vendor"}))
        layout.addWidget(QLabel("Datatype / routing"))
        layout.addWidget(modality)
        fields = {}
        for column, title in ((6, "Participant ID"), (7, "Session"), (8, "Task"), (9, "Run"), (10, "Suffix")):
            field = QLineEdit()
            field.setPlaceholderText("Keep existing")
            layout.addWidget(QLabel(title))
            layout.addWidget(field)
            fields[column] = field
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        execute = getattr(dialog, "exec", None) or dialog.exec_
        if execute() != QDialog.Accepted:
            return
        values = {column: field.text().strip() for column, field in fields.items() if field.text().strip()}
        if any(not re.fullmatch(r"[A-Za-z0-9]+", value) for value in values.values()):
            QMessageBox.warning(self, "Invalid entity", "Use alphanumeric BIDS labels; omit the sub-/ses- prefix.")
            return
        if modality.currentIndex() > 0:
            values[5] = modality.currentText()
        if not values:
            return
        if len(indices) > 1 and QMessageBox.question(
            self, "Apply group correction", f"Apply these values to all {len(indices):,} selected mappings?"
        ) != QMessageBox.Yes:
            return
        self.transform_filter_active = True
        self.transform_table.setUpdatesEnabled(False)
        try:
            for row in indices:
                for column, value in values.items():
                    self.transform_model.item(row, column).setText(value)
                if values.get(5) == "sourcedata/vendor":
                    self.transform_model.item(row, 10).setText("vendor")
                self.transform_model.item(row, 2).setText("review")
                self.recompute_transformer_row(row, check_exists=False)
        finally:
            self.transform_filter_active = False
            self.transform_table.setUpdatesEnabled(True)
        self.invalidate_transformer_plan()
        self.update_transformer_summary()

    def select_visible_transformer_rows(self):
        """Select all currently visible rows, not hidden/unfiltered rows."""
        self.transform_table.clearSelection()
        selection = self.transform_table.selectionModel()
        if selection is None:
            return
        try:
            from PySide6.QtCore import QItemSelection, QItemSelectionModel
        except ImportError:
            from PySide2.QtCore import QItemSelection, QItemSelectionModel
        spans = QItemSelection()
        start = None
        count = self.transform_model.rowCount()
        for row in range(count + 1):
            visible = row < count and not self.transform_table.isRowHidden(row)
            if visible and start is None:
                start = row
            elif not visible and start is not None:
                spans.select(self.transform_model.index(start, 0),
                             self.transform_model.index(row - 1, len(HEADERS) - 1))
                start = None
        selection.select(spans, QItemSelectionModel.Select | QItemSelectionModel.Rows)
