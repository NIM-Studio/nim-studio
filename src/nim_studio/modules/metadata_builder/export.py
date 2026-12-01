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

    def save_metadata_files_dialog(self):
        missing = self.validate_dataset_description_before_save()
        if self.metadata_create_dataset_description.isChecked() and missing:
            QMessageBox.warning(
                self,
                "Required BIDS fields missing",
                "Please complete the following required dataset_description.json field(s) before saving:\n\n" + "\n".join(missing)
            )
            return

        if not self.confirm_save_with_modality_warnings():
            return

        default_root = self.suggest_metadata_save_root()
        folder = QFileDialog.getExistingDirectory(
            self,
            "Select folder where metadata files should be saved",
            default_root
        )
        if not folder:
            return

        root = Path(folder).expanduser()
        root.mkdir(parents=True, exist_ok=True)
        written = []

        try:
            if self.metadata_create_dataset_description.isChecked():
                path = root / "dataset_description.json"
                path.write_text(json.dumps(self.build_dataset_description_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
                written.append(str(path))

            if self.metadata_create_participants_tsv.isChecked():
                path = root / "participants.tsv"
                path.write_text(self.build_participants_tsv_text(), encoding="utf-8")
                written.append(str(path))

            if self.metadata_create_participants_json.isChecked():
                path = root / "participants.json"
                path.write_text(json.dumps(self.build_participants_json_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
                written.append(str(path))

            if self.metadata_create_sessions_tsv.isChecked():
                path = root / "sessions.tsv"
                path.write_text(self.build_sessions_tsv_text(), encoding="utf-8")
                written.append(str(path))

            if self.metadata_create_sessions_json.isChecked():
                path = root / "sessions.json"
                path.write_text(json.dumps(self.build_sessions_json_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
                written.append(str(path))

            if self.metadata_create_scans_tsv.isChecked():
                path = root / "scans.tsv"
                path.write_text(self.build_scans_tsv_text(), encoding="utf-8")
                written.append(str(path))

            if self.metadata_create_scans_json.isChecked():
                path = root / "scans.json"
                path.write_text(json.dumps(self.build_scans_json_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
                written.append(str(path))

            if self.metadata_create_modality_jsons.isChecked():
                templates = self.build_modality_json_templates_dict()
                for filename, content in templates.items():
                    path = root / filename
                    path.write_text(json.dumps(content, indent=2, ensure_ascii=False), encoding="utf-8")
                    written.append(str(path))

            if self.metadata_create_master_csv.isChecked():
                path = root / "metadata_master.csv"
                path.write_text(self.build_metadata_master_csv_text(), encoding="utf-8")
                written.append(str(path))

            if self.metadata_create_master_xlsx.isChecked():
                path = root / "metadata_master.xlsx"
                self.write_metadata_master_xlsx(path)
                written.append(str(path))

            if hasattr(self, "report_text"):
                self.report_text.setPlainText("Metadata files saved:" + chr(10) + chr(10) + chr(10).join(written))

            QMessageBox.information(self, "Metadata saved", "Selected metadata files were saved successfully.")

        except Exception as e:
            QMessageBox.critical(self, "Metadata save error", str(e))
