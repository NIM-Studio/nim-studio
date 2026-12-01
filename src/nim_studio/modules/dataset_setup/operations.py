"""Extracted beta methods; shared application state retained for compatibility."""
from nim_studio.core.compat import Path, QMessageBox


class DatasetOperationsMixin:
    def confirm_and_create_study_structure(self):
        try:
            self.create_study_structure()

        except AttributeError:
            QMessageBox.warning(
                self,
                "Not implemented",
                "Dataset structure creation function is missing."
            )

        except Exception as e:
            QMessageBox.critical(
                self,
                "Dataset creation error",
                str(e)
            )

    def get_study_root(self):
        if hasattr(self, "use_current_project_path") and self.use_current_project_path.isChecked() and self.last_project_root is not None:
            root = self.last_project_root
        else:
            text = self.database_parent_path.text().strip()
            if not text:
                raise ValueError("Please select a root path for the dataset.")
            root = Path(text).expanduser()

        data_root = root / "data"
        dataset_name = self.dataset_container_name.text().strip() if hasattr(self, "dataset_container_name") else "dataset_01"
        if not dataset_name:
            dataset_name = "dataset_01"
        return data_root / dataset_name

    def get_selected_modalities(self):
        if not hasattr(self, "modality_checks"):
            return []
        selected = []
        stale = []
        for key, cb in list(self.modality_checks.items()):
            try:
                if cb.isChecked():
                    selected.append(key)
            except RuntimeError:
                stale.append(key)
        for key in stale:
            self.modality_checks.pop(key, None)
        return selected

    def get_subject_ids_for_structure(self, count=None):
        if self.imported_subjects:
            return self.imported_subjects
        if count is None:
            count = self.global_subject_count.value()
        prefix = self.subject_prefix.text().strip() or "sub"
        digits = self.subject_digits.value()
        return [f"{prefix}-{str(i).zfill(digits)}" for i in range(1, count + 1)]

    def get_session_ids_for_structure(self):
        if not self.use_sessions.isChecked():
            return [None]
        digits = self.session_digits.value()
        return [f"ses-{str(i).zfill(digits)}" for i in range(1, self.session_count.value() + 1)]

    def create_study_structure(self):
        dataset_names = self.get_dataset_container_names()
        selected_modalities = self.get_selected_modalities()
        created = []

        if not any([
            self.include_raw_bids_block.isChecked(),
            self.include_sourcedata_block.isChecked(),
            self.include_derivatives_block.isChecked(),
            self.include_analysis_block.isChecked(),
            self.include_workspace_block.isChecked()
        ]):
            raise ValueError("Please select at least one database building block.")

        base_dataset_root = self.get_study_root()
        data_root = base_dataset_root.parent
        project_root = data_root.parent

        for dataset_name in dataset_names:
            dataset_root = data_root / dataset_name
            dataset_root.mkdir(parents=True, exist_ok=True)
            created.append(str(dataset_root))

            if self.include_raw_bids_block.isChecked():
                raw_root = dataset_root / "raw_bids"
                raw_root.mkdir(parents=True, exist_ok=True)
                created.append(str(raw_root))
                (raw_root / "dataset_description.json").touch(exist_ok=True)
                (raw_root / "participants.tsv").touch(exist_ok=True)
                created.extend([str(raw_root / "dataset_description.json"), str(raw_root / "participants.tsv")])
                self.create_modality_subject_structure(raw_root, selected_modalities, created)

            if self.include_sourcedata_block.isChecked():
                source_root = dataset_root / "sourcedata"
                source_root.mkdir(parents=True, exist_ok=True)
                created.append(str(source_root))

            if self.include_derivatives_block.isChecked():
                der_root = dataset_root / "derivatives"
                der_root.mkdir(parents=True, exist_ok=True)
                created.append(str(der_root))

            for folder in self.get_selected_derivative_extension_folders():
                der_subfolder = der_root / folder
                der_subfolder.mkdir(parents=True, exist_ok=True)
                created.append(str(der_subfolder))

            for support_folder in self.get_selected_root_support_folders():
                support_root = dataset_root / support_folder
                support_root.mkdir(parents=True, exist_ok=True)
                created.append(str(support_root))

        if self.include_analysis_block.isChecked():
            for folder in ["analyses"]:
                path = project_root / folder
                path.mkdir(parents=True, exist_ok=True)
                created.append(str(path))

        if self.include_workspace_block.isChecked():
            for folder in ["workspaces"]:
                path = project_root / folder
                path.mkdir(parents=True, exist_ok=True)
                created.append(str(path))

        self.report_text.setPlainText("Dataset structure created:\n\n" + "\n".join(created))
        QMessageBox.information(self, "Dataset created", "Dataset structure created or updated successfully.")

    def create_modality_subject_structure(self, root, selected_modalities, created):
        if not self.create_subject_folders_global.isChecked():
            for modality in selected_modalities:
                path = root / modality
                path.mkdir(parents=True, exist_ok=True)
                created.append(str(path))
            return

        subjects = self.get_subject_ids_for_structure()
        sessions = self.get_session_ids_for_structure()

        for subject in subjects:
            for session in sessions:
                base = root / subject
                if session:
                    base = base / session
                for modality in selected_modalities:
                    path = base / modality
                    path.mkdir(parents=True, exist_ok=True)
                    created.append(str(path))
