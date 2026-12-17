"""Native manifest workspace. Independent of Nipoppy installation."""
from pathlib import Path
import csv
import io
from nim_studio.core.compat import QDialog

try:
    from PySide6.QtWidgets import QTableWidget, QTableWidgetItem, QHeaderView, QFrame
    from PySide6.QtCore import Qt
except ImportError:
    from PySide2.QtWidgets import QTableWidget, QTableWidgetItem, QHeaderView, QFrame
    from PySide2.QtCore import Qt
from nim_studio.core.compat import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QFileDialog, QMessageBox, QPixmap
from nim_studio.services.manifest import COLUMNS, NIPOPPY_COLUMNS, parse_types, scan_manifest, load_manifest, reconcile, validate_manifest, serialize_manifest, nipoppy_study_root, default_manifest_destination

class ManifestWorkspace(QWidget):
    def __init__(self, owner):
        super().__init__(owner)
        self.owner = owner
        self.root = None
        self.study_root = None
        self.observed = []
        self.scan_complete = False
        layout = QVBoxLayout(self)
        hint = QLabel("Build a participant × visit inventory. Observed data are read-only; expected data are entered from the study design. Blank = unknown; [] = no expected data. Nipoppy export requires explicit review.")
        hint.setWordWrap(True)
        layout.addWidget(hint)
        actions = QHBoxLayout()
        for title, action in (
            ("Refresh inventory", self.scan), ("Import study inventory", self.import_rows),
            ("Add visit", self.add_row), ("Remove selected", self.remove_rows),
            ("Use observed as expected", self.use_observed),
        ):
            button = QPushButton(title)
            button.clicked.connect(action)
            actions.addWidget(button)
        layout.addLayout(actions)
        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels(["Participant ID", "Visit ID", "Session ID", "Expected datatypes", "Observed datatypes", "Reviewed (yes/no)"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.itemChanged.connect(self.changed)
        layout.addWidget(self.table, 1)
        self.status = QLabel("Scan a dataset or import a study inventory.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        # Matching native and interoperability profiles, with the original project assets.
        profiles = QHBoxLayout()
        profiles.setSpacing(10)
        native, self.native_status = self.profile_card(
            "NIM Studio manifest", "NIMlogo.png",
            "Six-column review inventory: expected and observed datatypes, visit mapping and review status.",
            "Save NIM manifest", False,
            "https://nim-studio.readthedocs.io/", "NIM Studio documentation",
        )
        nipoppy, self.nipoppy_status = self.profile_card(
            "Nipoppy manifest profile", "Nipoppy-reference.svg",
            "Four-column manifest.tsv for Nipoppy study setup. Local preflight only; no pipeline execution.",
            "Export Nipoppy manifest.tsv", True,
            "https://nipoppy.readthedocs.io/en/latest/how_to_guides/manifest/index.html",
            "Nipoppy manifest documentation",
        )
        profiles.addWidget(native, 1)
        profiles.addWidget(nipoppy, 1)
        layout.addLayout(profiles)

    def profile_card(self, heading, asset, description, button_text, nipoppy, url, link_text):
        card = QFrame()
        card.setObjectName("QualityPanel")
        panel = QVBoxLayout(card)
        panel.setContentsMargins(12, 10, 12, 10)
        panel.setSpacing(6)
        top = QHBoxLayout()
        logo = QLabel()
        logo.setFixedSize(52, 52)
        logo.setAlignment(Qt.AlignCenter)
        pixmap = QPixmap(str(self.owner.get_asset_path(asset)))
        if not pixmap.isNull():
            logo.setPixmap(pixmap.scaled(52, 52, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            logo.setText("NIP" if nipoppy else "NIM")
        logo.setToolTip("Nipoppy project logo · upstream attribution in Nipoppy-reference.NOTICE.txt"
                        if nipoppy else "NIM Studio original logo")
        top.addWidget(logo)
        title = QLabel(heading)
        title.setObjectName("ToolTitle")
        title.setWordWrap(True)
        top.addWidget(title, 1)
        panel.addLayout(top)
        details = QLabel(description)
        details.setWordWrap(True)
        panel.addWidget(details)
        status = QLabel("Scan and review the study inventory.")
        status.setObjectName("HintLabel")
        status.setWordWrap(True)
        panel.addWidget(status)
        link = QLabel(f'<a href="{url}">{link_text}</a>')
        link.setOpenExternalLinks(True)
        panel.addWidget(link)
        panel.addStretch(1)
        preview_button = QPushButton("Preview Nipoppy manifest" if nipoppy else "Preview NIM manifest")
        preview_button.clicked.connect(lambda checked=False: self.show_profile_preview(nipoppy))
        panel.addWidget(preview_button)
        button = QPushButton(button_text)
        button.setObjectName("CreateButton")
        button.clicked.connect(lambda checked=False: self.save(nipoppy))
        panel.addWidget(button)
        return card, status

    def show_profile_preview(self, nipoppy=False):
        dialog = QDialog(self)
        dialog.setWindowTitle("Nipoppy manifest preview" if nipoppy else "NIM manifest preview")
        dialog.resize(900, 520)
        layout = QVBoxLayout(dialog)
        errors, warnings = self.issues()
        if nipoppy and errors:
            hint = QLabel("DRAFT · Export blocked: " + str(len(errors)) + " checks require review. "
                          "Unknown or invalid expected datatypes are not treated as observed data. " + errors[0])
            hint.setObjectName("WarningLabel")
            hint.setToolTip("\n".join(errors + warnings))
        else:
            hint = QLabel("Read-only preview of the current draft. Nothing is written to disk.")
        hint.setWordWrap(True); hint.setTextFormat(Qt.PlainText); layout.addWidget(hint)
        columns = NIPOPPY_COLUMNS if nipoppy else COLUMNS
        if nipoppy and errors:
            # Preview even incomplete drafts. Do not call the guarded serializer or infer expectations.
            data = []
            for r in self.rows():
                try:
                    types = parse_types(r["expected_datatypes"])
                    value = "[unknown]" if types is None else (repr(types) if types else "")
                except (ValueError, SyntaxError, TypeError):
                    value = "[invalid] " + r["expected_datatypes"]
                data.append([r[k].strip() for k in columns[:3]] + [value])
        else:
            reader = csv.reader(io.StringIO(serialize_manifest(self.rows(), nipoppy)), delimiter="\t")
            next(reader, None)
            data = list(reader)
        table = QTableWidget(len(data), len(columns), dialog)
        table.setHorizontalHeaderLabels(list(columns))
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        for i, row in enumerate(data):
            for j, value in enumerate(row):
                cell = QTableWidgetItem(value)
                cell.setFlags(cell.flags() & ~Qt.ItemIsEditable)
                table.setItem(i, j, cell)
        layout.addWidget(table, 1)
        close = QPushButton("Close preview"); close.clicked.connect(dialog.accept); layout.addWidget(close)
        dialog.exec()

    def rows(self):
        return [{k: self.table.item(i, j).text() if self.table.item(i, j) else ""
                 for j, k in enumerate(COLUMNS)} for i in range(self.table.rowCount())]

    def set_rows(self, rows):
        self.table.blockSignals(True)
        try:
            self.table.setRowCount(len(rows))
            for i, row in enumerate(rows):
                for j, key in enumerate(COLUMNS):
                    item = QTableWidgetItem(row.get(key, ""))
                    if key == "observed_datatypes":
                        item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                    self.table.setItem(i, j, item)
        finally:
            self.table.blockSignals(False)
        self.changed()

    def update_inventory(self, root, observed, complete=True):
        study = nipoppy_study_root(root)
        root = Path(root).resolve()
        current = self.rows()
        if current and self.root != root and QMessageBox.question(
            self, "Change dataset", "Replace the manifest draft with the inventory of this dataset?"
        ) != QMessageBox.Yes:
            return
        self.observed = observed
        self.scan_complete = complete
        self.root = root
        self.study_root = study
        self.set_rows(reconcile(current, observed) if current and getattr(self, "_last_root", None) == root else observed)
        self._last_root = root

    def scan(self):
        try:
            root = self.owner.get_metadata_scan_root()
            self.owner.metadata_scan_root.setText(str(root))
            # Non-standard folders use the shared background inventory.
            if root.is_dir() and not any(p.is_dir() for p in root.glob("sub-*")):
                self.owner.scan_metadata_source()
                return
            rows, errors = scan_manifest(root)
            self.update_inventory(root, rows, not errors)
            if errors:
                QMessageBox.warning(self, "Incomplete scan", "Some paths were unreadable. Nipoppy export is blocked until a complete scan.")
        except Exception as exc:
            QMessageBox.warning(self, "Manifest scan", str(exc))

    def import_rows(self):
        path, _ = QFileDialog.getOpenFileName(self, "Import inventory", "", "Inventory (*.tsv *.csv)")
        if not path:
            return
        if self.rows() and QMessageBox.question(self, "Replace draft", "Replace the current editable manifest? Observed rows will be retained.") != QMessageBox.Yes:
            return
        try:
            self.set_rows(reconcile(load_manifest(path), self.observed))
        except Exception as exc:
            QMessageBox.warning(self, "Import", str(exc))

    def add_row(self):
        self.set_rows(self.rows() + [dict(zip(COLUMNS, ("", "", "", "", "[]", "no")))])

    def remove_rows(self):
        selected = {i.row() for i in self.table.selectedIndexes()}
        self.set_rows(reconcile([r for i, r in enumerate(self.rows()) if i not in selected], self.observed))

    def use_observed(self):
        if QMessageBox.question(self, "Confirm study expectations", "Copy observed datatypes only to unknown expectations? This cannot detect missing planned data. Review against your study protocol.") != QMessageBox.Yes:
            return
        rows = self.rows()
        for row in rows:
            if not row["expected_datatypes"] and row["observed_datatypes"] not in ("", "[]"):
                row["expected_datatypes"] = row["observed_datatypes"]
                row["reviewed"] = "no"
        self.set_rows(rows)

    def changed(self, item=None):
        if item is not None and item.column() != 5:
            self.table.blockSignals(True)
            try:
                self.table.item(item.row(), 5).setText("no")
                row = self.rows()[item.row()]
                actual = next((r["observed_datatypes"] for r in self.observed if (r["participant_id"], r["session_id"]) == (row["participant_id"], row["session_id"])), "[]")
                self.table.item(item.row(), 4).setText(actual)
            finally:
                self.table.blockSignals(False)
        errors, warnings = self.issues()
        rows = self.rows()
        reviewed = sum(r["reviewed"].strip().lower() == "yes" for r in rows)
        self.native_status.setText(f"{len(rows)} visits · {reviewed} reviewed · nim_manifest.tsv")
        self.status.setText(f"{self.table.rowCount()} visits | {len(errors)} blockers | {len(warnings)} warnings. " + (errors + warnings + ["Local profile checks passed."])[0])
        self.status.setToolTip("\n".join(errors + warnings))
        if errors:
            self.nipoppy_status.setText(f"Export blocked · {len(errors)} item(s) require review")
        else:
            self.nipoppy_status.setText(f"Local preflight passed · {len(warnings)} coverage warning(s)")
        if self.study_root and self.root == Path(self.owner.metadata_scan_root.text() or ".").resolve():
            self.nipoppy_status.setText(self.nipoppy_status.text() + "\nSuggested location: " + str(default_manifest_destination(self.root, True, self.study_root)))
        else:
            self.nipoppy_status.setText(self.nipoppy_status.text() + "\nNo default-layout Nipoppy study detected; choose an export destination.")

        self.owner.refresh_metadata_preview()

    def issues(self):
        rows = self.rows()
        errors, warnings = validate_manifest(rows)
        if not self.scan_complete or self.root != Path(self.owner.metadata_scan_root.text() or ".").resolve():
            errors.insert(0, "Scan the selected dataset before Nipoppy export.")
        keys = {(r["participant_id"], r["session_id"]) for r in rows}
        if any((r["participant_id"], r["session_id"]) not in keys for r in self.observed):
            errors.append("Some observed sessions are not represented in the draft; refresh inventory.")
        return errors, warnings

    def preview(self, nipoppy=False):
        if nipoppy:
            errors, warnings = self.issues()
            if errors:
                return "Nipoppy export blocked (local preflight):\n" + "\n".join(errors + warnings)
        return serialize_manifest(self.rows(), nipoppy)

    def save(self, nipoppy):
        if nipoppy:
            errors, warnings = self.issues()
            if errors:
                QMessageBox.warning(self, "Nipoppy export blocked", "\n".join(errors))
                return
            if warnings and QMessageBox.question(self, "Coverage warnings", "\n".join(warnings) + "\nExport anyway?") != QMessageBox.Yes:
                return
        default = default_manifest_destination(self.root, nipoppy, self.study_root if nipoppy else None)
        title = "Export Nipoppy manifest (existing files protected)" if nipoppy else "Save NIM manifest"
        path, _ = QFileDialog.getSaveFileName(self, title, str(default), "TSV (*.tsv)")
        if not path:
            return
        try:
            target = Path(path).expanduser().absolute()
            if target.is_symlink():
                raise ValueError("Existing files and symbolic links are protected.")
            target = target.resolve()
            source = self.root
            if source and source in target.parents:
                raise ValueError("Choose an export location outside the scanned BIDS dataset.")
            with target.open("x", encoding="utf-8", newline="") as stream:
                stream.write(serialize_manifest(self.rows(), nipoppy))
            note = "\n\nFor use in an initialized Nipoppy study, review and place the exported file at its study-root manifest.tsv. No pipeline has been started." if nipoppy else ""
            QMessageBox.information(self, "Saved", str(path) + note)
        except Exception as exc:
            QMessageBox.warning(self, "Save manifest", str(exc))
