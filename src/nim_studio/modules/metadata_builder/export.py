"""Extracted beta methods; shared application state retained for compatibility."""
from nim_studio.core.compat import Counter, Path, QFileDialog, QMessageBox, json


class MetadataExportMixin:
    def suggest_metadata_save_root(self):
        summary = getattr(self, "metadata_scan_summary", self.empty_metadata_scan_summary())
        root_text = summary.get("root", "") or self.metadata_scan_root.text().strip()
        if root_text:
            return str(Path(root_text).expanduser())
        try:
            return str(self.get_study_root() / "raw_bids")
        except Exception:
            return str(Path.cwd())

    def confirm_save_with_modality_warnings(self):
        summary = getattr(self, "metadata_scan_summary", self.empty_metadata_scan_summary())
        missing_required = summary.get("validation", {}).get("missing_required", Counter())
        if not missing_required:
            return True
        box = QMessageBox(self)
        box.setWindowTitle("Required modality metadata missing")
        box.setIcon(QMessageBox.Warning)
        box.setText("Some modality-specific required fields are missing.")
        details = [f"{field}: {count} file(s)" for field, count in missing_required.most_common(20)]
        box.setInformativeText(
            "The metadata files can still be exported as review templates, but they should not be treated as complete BIDS metadata until reviewed.\n\n"
            + "\n".join(details)
        )
        proceed = box.addButton("Export review templates", QMessageBox.AcceptRole)
        box.addButton("Cancel", QMessageBox.RejectRole)
        box.exec()
        return box.clickedButton() == proceed

    def metadata_output_flags(self):
        return {
            "dataset_description.json": self.metadata_create_dataset_description,
            "participants.tsv": self.metadata_create_participants_tsv,
            "participants.json": self.metadata_create_participants_json,
            "sessions.tsv": self.metadata_create_sessions_tsv,
            "sessions.json": self.metadata_create_sessions_json,
            "scans.tsv": self.metadata_create_scans_tsv,
            "scans.json": self.metadata_create_scans_json,
            "metadata_master.csv": self.metadata_create_master_csv,
            "metadata_master.xlsx": self.metadata_create_master_xlsx,
        }

    def metadata_text_output(self, name):
        overrides = getattr(self, "metadata_overrides", {})
        research = getattr(self, "research_workspace", None)
        if research is not None and name.startswith("nim_"):
            return research.outputs({name})[name]
        if name in overrides:
            return overrides[name]
        json_builders = {
            "dataset_description.json": self.build_dataset_description_dict,
            "participants.json": self.build_participants_json_dict,
            "sessions.json": self.build_sessions_json_dict,
            "scans.json": self.build_scans_json_dict,
        }
        text_builders = {
            "participants.tsv": self.build_participants_tsv_text,
            "sessions.tsv": self.build_sessions_tsv_text,
            "scans.tsv": self.build_scans_tsv_text,
            "metadata_master.csv": self.build_metadata_master_csv_text,
        }
        if name in json_builders:
            return json.dumps(json_builders[name](), indent=2, ensure_ascii=False)
        if name in text_builders:
            return text_builders[name]()
        return json.dumps(self.build_modality_json_templates_dict()[name], indent=2, ensure_ascii=False)

    def save_metadata_files_dialog(self):
        missing = self.validate_dataset_description_before_save()
        if not self.confirm_save_with_modality_warnings():
            return
        names = [name for name, flag in self.metadata_output_flags().items() if flag.isChecked()]
        if self.metadata_create_modality_jsons.isChecked():
            names.extend(self.build_modality_json_templates_dict())
        # Every generated output can be selected individually. Research files are opt-in.
        from PySide6.QtWidgets import QDialog, QVBoxLayout, QListWidget, QListWidgetItem, QDialogButtonBox
        from PySide6.QtCore import Qt
        candidates = list(dict.fromkeys([*self.metadata_output_flags(), *self.build_modality_json_templates_dict()]))
        research = getattr(self, "research_workspace", None)
        if research is not None:
            candidates.extend(research.output_names())
        dialog = QDialog(self)
        dialog.setWindowTitle("Select individual metadata exports")
        dialog.resize(640, 520)
        layout = QVBoxLayout(dialog)
        checklist = QListWidget()
        for name in candidates:
            entry = QListWidgetItem(name)
            entry.setFlags(entry.flags() | Qt.ItemIsUserCheckable)
            entry.setCheckState(Qt.Checked if name in names else Qt.Unchecked)
            checklist.addItem(entry)
        layout.addWidget(checklist)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if not dialog.exec():
            return
        names = [checklist.item(i).text() for i in range(checklist.count()) if checklist.item(i).checkState() == Qt.Checked]
        if "dataset_description.json" in names and missing:
            QMessageBox.warning(self, "Required BIDS fields missing", "\n".join(missing))
            return
        if not names:
            QMessageBox.information(self, "No outputs selected", "Select at least one metadata template.")
            return
        from nim_studio.services.research_metadata import plan_export_paths
        source_text = self.metadata_scan_root.text().strip()
        source = Path(source_text).expanduser().resolve() if source_text else None
        summary = getattr(self, "metadata_scan_summary", {})
        existing = summary.get("existing_description", {})
        recognized = bool(source and summary.get("root") and Path(summary["root"]).resolve() == source
                          and existing.get("BIDSVersion") and existing.get("DatasetType", "raw") == "raw")
        # Verify the generated TSV/dictionary pair before proposing a direct root write.
        import csv, io, re
        try:
            if recognized and {"participants.tsv", "participants.json"}.issubset(names):
                rows = list(csv.reader(io.StringIO(self.metadata_text_output("participants.tsv")), delimiter="\t"))
                dictionary = json.loads(self.metadata_text_output("participants.json"))
                recognized = bool(rows and rows[0] and rows[0][0] == "participant_id"
                    and set(rows[0]) == set(dictionary)
                    and len(rows[0]) == len(set(rows[0]))
                    and all(len(r) == len(rows[0]) and re.fullmatch(r"sub-[A-Za-z0-9]+",r[0]) for r in rows[1:])
                    and len({r[0] for r in rows[1:]}) == len(rows)-1)
        except (ValueError,TypeError,IndexError,csv.Error):
            recognized = False
        # No writes to existing BIDS files. A new complete participants pair is the only
        # direct dataset route; the legacy aggregate templates remain separate review files.
        standard = False
        if recognized and {"participants.tsv", "participants.json"}.issubset(names):
            standard = QMessageBox.question(self, "Standard BIDS location",
                "The selected root has an existing raw BIDS description (not a validation result). "
                "Place a new participant TSV/JSON pair in the dataset root if BOTH files are absent? "
                "Existing files and all other templates remain in the separate review folder.") == QMessageBox.Yes
        default_root = (source.parent / (source.name + "_nim_metadata_review")) if source else Path(self.suggest_metadata_save_root()).parent / "nim_metadata_review"
        if QMessageBox.question(self, "Review destination", "Use the default review folder?\n" + str(default_root)) == QMessageBox.Yes:
            root = default_root
        else:
            folder = QFileDialog.getExistingDirectory(self, "Select a separate metadata review export folder", str(default_root.parent))
            if not folder:
                return
            root = Path(folder).expanduser().resolve()
        try:
            paths = plan_export_paths(names, root, source, standard)
        except ValueError as exc:
            QMessageBox.warning(self, "Destination not valid", str(exc))
            return
        collisions = [str(path) for path in paths.values() if path.exists() or path.is_symlink()]
        if collisions:
            QMessageBox.warning(self, "Existing files protected", "Select an empty review folder. Existing files: " + "\n".join(collisions))
            return
        confirmation = QMessageBox(self)
        confirmation.setWindowTitle("Confirm selected metadata destinations")
        confirmation.setText("Review the exact paths before export. Existing files will never be overwritten. Check selected columns and file paths for identifying or sensitive information.")
        confirmation.setDetailedText("\n".join(f"{name} → {path}" for name,path in paths.items()))
        confirmation.setStandardButtons(QMessageBox.Yes | QMessageBox.Cancel)
        if confirmation.exec() != QMessageBox.Yes:
            return
        written = []
        try:
            # Materialize all outputs before making any writes.
            contents = {name: self.metadata_text_output(name) for name in names if name != "metadata_master.xlsx"}
            workbook = None
            if "metadata_master.xlsx" in names:
                import io
                workbook = io.BytesIO()
                self.write_metadata_master_xlsx(workbook)
            for name in names:
                path = paths[name]
                path.parent.mkdir(parents=True, exist_ok=True)
                if name == "metadata_master.xlsx":
                    # Exclusive reservation prevents accidental overwrite.
                    with path.open("xb") as stream:
                        stream.write(workbook.getvalue())
                else:
                    with path.open("x", encoding="utf-8", newline="") as stream:
                        stream.write(contents[name])
                written.append(str(path))
            if hasattr(self, "report_text"):
                self.report_text.setPlainText("Metadata files saved:\n\n" + "\n".join(written))
            QMessageBox.information(self, "Metadata saved", "Selected metadata review files were saved.")
        except Exception as exc:
            QMessageBox.critical(self, "Metadata save error", str(exc) + "\nFiles already written: " + str(len(written)))
