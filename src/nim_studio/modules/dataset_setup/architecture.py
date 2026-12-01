"""Extracted beta methods; shared application state retained for compatibility."""
from nim_studio.standards.bids_extensions import BEP_REGISTRY, DERIVATIVE_BEP_FOLDERS
from nim_studio.standards.bids_modalities import BIDS_MODALITIES
from nim_studio.standards.bids_registry import BIDS_DEFAULT_SUFFIX, BIDS_ROOT_SUPPORT_STRUCTURES


class DatasetArchitectureMixin:
    def safe_is_checked(self, widget):
        try:
            return bool(widget is not None and widget.isChecked())
        except RuntimeError:
            return False

    def safe_widget_text(self, widget, default=""):
        try:
            if widget is None:
                return default
            return widget.text().strip()
        except RuntimeError:
            return default

    def safe_combo_text(self, widget, default=""):
        try:
            if widget is None:
                return default
            return widget.currentText().strip()
        except RuntimeError:
            return default

    def get_selected_bep_records(self):
        selected = []
        if hasattr(self, "bep_checks"):
            stale = []
            for key, cb in list(self.bep_checks.items()):
                try:
                    checked = cb.isChecked()
                except RuntimeError:
                    stale.append(key)
                    continue
                if checked and key in BEP_REGISTRY:
                    selected.append((key, BEP_REGISTRY[key]))
            for key in stale:
                self.bep_checks.pop(key, None)
        return selected

    def get_custom_bep_entries(self):
        if not hasattr(self, "custom_bep_entries"):
            return []
        text = self.custom_bep_entries.text().strip()
        if not text:
            return []
        return [x.strip() for x in text.split(",") if x.strip()]

    def sanitize_custom_folder_name(self, text):
        cleaned = []
        for char in str(text).strip().lower():
            if char.isalnum():
                cleaned.append(char)
            elif char in ["_", "-", " "]:
                cleaned.append("_")
        value = "".join(cleaned).strip("_")
        while "__" in value:
            value = value.replace("__", "_")
        return value

    def get_custom_extension_folders(self):
        folders = []
        for entry in self.get_custom_bep_entries():
            folder = self.sanitize_custom_folder_name(entry)
            if folder and folder not in BIDS_MODALITIES and folder not in BIDS_ROOT_SUPPORT_STRUCTURES:
                folders.append(folder)
        return sorted(set(folders))

    def get_selected_root_support_folders(self):
        folders = set()
        if hasattr(self, "root_support_checks"):
            stale = []
            for key, cb in list(self.root_support_checks.items()):
                try:
                    checked = cb.isChecked()
                except RuntimeError:
                    stale.append(key)
                    continue
                if checked:
                    folders.add(key)
            for key in stale:
                self.root_support_checks.pop(key, None)
        for _, record in self.get_selected_bep_records():
            for folder in record.get("folders", []):
                folders.add(folder)
        if hasattr(self, "include_sourcedata_block") and self.safe_is_checked(self.include_sourcedata_block):
            folders.add("sourcedata")
        if hasattr(self, "include_derivatives_block") and self.safe_is_checked(self.include_derivatives_block):
            folders.add("derivatives")
        if hasattr(self, "create_code_folder") and self.safe_is_checked(self.create_code_folder):
            folders.add("code")
        for folder in self.get_custom_extension_folders():
            folders.add(folder)
        return sorted(folders)

    def get_enabled_dataset_blocks(self):
        blocks = set()
        if hasattr(self, "include_raw_bids_block") and self.safe_is_checked(self.include_raw_bids_block):
            blocks.add("raw")
            blocks.add("raw_bids")
        if hasattr(self, "include_sourcedata_block") and self.safe_is_checked(self.include_sourcedata_block):
            blocks.add("sourcedata")
        if hasattr(self, "include_derivatives_block") and self.safe_is_checked(self.include_derivatives_block):
            blocks.add("derivatives")
        if hasattr(self, "include_analysis_block") and self.safe_is_checked(self.include_analysis_block):
            blocks.add("analyses")
        if hasattr(self, "include_workspace_block") and self.safe_is_checked(self.include_workspace_block):
            blocks.add("workspaces")
        return blocks

    def get_selected_root_support_folders_direct(self):
        folders = set()
        if hasattr(self, "root_support_checks"):
            for key, cb in list(self.root_support_checks.items()):
                if self.safe_is_checked(cb):
                    folders.add(key)
        return folders

    def bep_is_relevant_to_current_dataset(self, record):
        routes = set(record.get("routes", []))
        content = str(record.get("content", "")).lower()
        selected_modalities = set(self.get_selected_modalities())
        enabled_blocks = self.get_enabled_dataset_blocks()
        selected_support = self.get_selected_root_support_folders_direct()

        if not routes:
            return True

        if "custom" in routes:
            return True

        if content.startswith("raw") and "raw" not in enabled_blocks:
            return False

        if "derivative" in content and "derivatives" not in enabled_blocks:
            return False

        if "raw" in content and not content.startswith("raw") and "raw" not in enabled_blocks:
            return False

        if routes.intersection(selected_modalities):
            return True

        if "derivatives" in routes and "derivatives" in enabled_blocks:
            return True

        if "sourcedata" in routes and "sourcedata" in enabled_blocks:
            return True

        if routes.intersection(selected_support):
            return True

        if "phenotype" in routes and ("phenotype" in selected_modalities or "phenotype" in selected_support):
            return True

        if "stimuli" in routes and "stimuli" in selected_support:
            return True

        if "code" in routes and "code" in selected_support:
            return True

        return False

    def get_selected_derivative_extension_folders(self):
        if not (
            hasattr(self, "include_derivatives_block")
            and self.safe_is_checked(self.include_derivatives_block)
        ):
            return []

        selected = []

        if not hasattr(self, "bep_checks"):
            return selected

        for key, cb in list(self.bep_checks.items()):
            if key not in DERIVATIVE_BEP_FOLDERS:
                continue
            if self.safe_is_checked(cb):
                selected.append(DERIVATIVE_BEP_FOLDERS[key]["folder"])

        return sorted(set(selected))

    def generate_dataset_setup_summary_lines(self):
        selected_modalities = self.get_selected_modalities()

        if hasattr(self, "create_subject_folders_global") and self.safe_is_checked(self.create_subject_folders_global):
            subject_count = len(self.get_subject_ids_for_structure())
        else:
            subject_count = 0

        if hasattr(self, "use_sessions") and self.safe_is_checked(self.use_sessions):
            session_count = len(self.get_session_ids_for_structure())
        else:
            session_count = 0

        task_values = set()
        acq_values = set()
        run_count = 0

        if hasattr(self, "global_task"):
            value = self.global_task.text().strip()
            if value:
                task_values.add(value)

        if hasattr(self, "global_acq"):
            value = self.global_acq.text().strip()
            if value:
                acq_values.add(value)

        if hasattr(self, "global_runs"):
            run_count = max(run_count, self.global_runs.value())

        if hasattr(self, "modality_boxes"):
            for box in self.modality_boxes.values():
                task = box.task.text().strip()
                acq = box.acq.text().strip()

                if task:
                    task_values.add(task)

                if acq:
                    acq_values.add(acq)

                run_count = max(run_count, box.run_count.value())

        lines = [
            "",
            "Dataset setup summary:",
            f"- Selected modalities: {len(selected_modalities)}",
            f"- Subject folders: {subject_count if subject_count else 'not enabled'}",
            f"- Session folders per subject: {session_count if session_count else 'not enabled'}",
            f"- Task entity values configured: {len(task_values)}",
            f"- Acquisition entity values configured: {len(acq_values)}",
            f"- Maximum run folders/files per configured modality: {run_count if run_count else 'not configured'}",
        ]

        if task_values:
            lines.append("- Task labels: " + ", ".join(sorted(task_values)))

        if acq_values:
            lines.append("- Acquisition labels: " + ", ".join(sorted(acq_values)))

        if hasattr(self, "include_derivatives_block") and self.safe_is_checked(self.include_derivatives_block):
            derivative_folders = self.get_selected_derivative_extension_folders()
            lines.append(f"- Derivative extension folders: {len(derivative_folders)}")
            for folder in derivative_folders:
                lines.append(f"  - derivatives/{folder}/")

        return lines

    def generate_bep_rationale_lines(self):
        lines = []
        derivative_folders = self.get_selected_derivative_extension_folders()

        if not derivative_folders:
            return lines

        lines.extend(["", "Selected derivative extension folders:"])

        for folder in derivative_folders:
            lines.append(f"- derivatives/{folder}/")

        return lines

    def generate_dataset_architecture_markdown(self):
        try:
            dataset_root = self.get_study_root()
            data_root = dataset_root.parent
            project_root = data_root.parent
            dataset_names = self.get_dataset_container_names()
            title = "multiple_datasets" if len(dataset_names) > 1 else "data"

            selected_modalities = self.get_selected_modalities()
            root_support_folders = self.get_selected_root_support_folders()
            derivative_folders = self.get_selected_derivative_extension_folders()

            subject_count = 0
            session_count = 0

            if hasattr(self, "create_subject_folders_global") and self.safe_is_checked(self.create_subject_folders_global):
                subject_count = len(self.get_subject_ids_for_structure())

            if hasattr(self, "use_sessions") and self.safe_is_checked(self.use_sessions):
                session_count = len(self.get_session_ids_for_structure())

            lines = [
                f"# {title}",
                "",
                "Target placement:",
                str(project_root),
                "",
                "Resulting architecture:",
                f"{project_root.name}/",
                "├── data/"
            ]

            lines.extend(self.generate_dataset_setup_summary_lines())
            lines.append("")

            def make_file_template(modality_key):
                suffix = BIDS_DEFAULT_SUFFIX.get(modality_key, modality_key)

                task = ""
                acq = ""
                runs = 1
                extra = ""

                if hasattr(self, "modality_boxes") and modality_key in self.modality_boxes:
                    box = self.modality_boxes[modality_key]
                    task = box.task.text().strip()
                    acq = box.acq.text().strip()
                    runs = box.run_count.value()
                    extra = box.extra_entities.text().strip()
                else:
                    if hasattr(self, "global_task"):
                        task = self.global_task.text().strip()
                    if hasattr(self, "global_acq"):
                        acq = self.global_acq.text().strip()
                    if hasattr(self, "global_runs"):
                        runs = self.global_runs.value()
                    if hasattr(self, "global_extra_entities"):
                        extra = self.global_extra_entities.text().strip()

                parts = ["sub-*"]

                if session_count:
                    parts.append("ses-*")

                if task:
                    parts.append(f"task-{task}")

                if acq:
                    parts.append(f"acq-{acq}")

                if runs and runs > 1:
                    parts.append("run-01..run-%02d" % runs)
                elif runs == 1:
                    parts.append("run-01")

                if extra:
                    parts.append(extra)

                parts.append(suffix)

                return "_".join(parts)

            for dataset_name in dataset_names:
                multi_dataset = bool(dataset_name)

                if multi_dataset:
                    lines.append(f"│   ├── {dataset_name}/")
                    prefix = "│   │   ├── "
                    raw_prefix = "│   │   │   ├── "
                    raw_last_prefix = "│   │   │   └── "
                    subject_prefix = "│   │   │   │   ├── "
                    subject_last_prefix = "│   │   │   │   └── "
                    session_prefix = "│   │   │   │   │   ├── "
                    session_last_prefix = "│   │   │   │   │   └── "
                    derivative_prefix = "│   │   │   ├── "
                else:
                    prefix = "│   ├── "
                    raw_prefix = "│   │   ├── "
                    raw_last_prefix = "│   │   └── "
                    subject_prefix = "│   │   │   ├── "
                    subject_last_prefix = "│   │   │   └── "
                    session_prefix = "│   │   │   │   ├── "
                    session_last_prefix = "│   │   │   │   └── "
                    derivative_prefix = "│   │   ├── "

                if hasattr(self, "include_raw_bids_block") and self.include_raw_bids_block.isChecked():
                    lines.append(f"{prefix}raw_bids/")
                    lines.append(f"{raw_prefix}dataset_description.json")
                    lines.append(f"{raw_prefix}participants.tsv")

                    if hasattr(self, "include_genetic_descriptor") and self.include_genetic_descriptor.isChecked():
                        lines.append(f"{raw_prefix}genetic_info.json")

                    for support_folder in root_support_folders:
                        if support_folder in ["sourcedata", "derivatives"]:
                            continue
                        lines.append(f"{raw_prefix}{support_folder}/")

                    if subject_count:
                        lines.append(f"{raw_prefix}sub-* folders x {subject_count}/")

                        if session_count:
                            lines.append(f"{subject_prefix}ses-* folders per subject x {session_count}/")

                            for idx, modality_key in enumerate(selected_modalities):
                                is_last = idx == len(selected_modalities) - 1
                                modality_prefix = session_last_prefix if is_last else session_prefix
                                lines.append(f"{modality_prefix}{modality_key}/")
                                lines.append(f"{modality_prefix}  file pattern: {make_file_template(modality_key)}")
                        else:
                            for idx, modality_key in enumerate(selected_modalities):
                                is_last = idx == len(selected_modalities) - 1
                                modality_prefix = subject_last_prefix if is_last else subject_prefix
                                lines.append(f"{modality_prefix}{modality_key}/")
                                lines.append(f"{modality_prefix}  file pattern: {make_file_template(modality_key)}")
                    else:
                        lines.append(f"{raw_last_prefix}sub-*/")
                        for modality_key in selected_modalities:
                            lines.append(f"{raw_prefix}{modality_key}/")
                            lines.append(f"{raw_prefix}  file pattern: {make_file_template(modality_key)}")

                if hasattr(self, "include_sourcedata_block") and self.include_sourcedata_block.isChecked():
                    lines.append(f"{prefix}sourcedata/")

                if hasattr(self, "include_derivatives_block") and self.include_derivatives_block.isChecked():
                    lines.append(f"{prefix}derivatives/")
                    for folder in derivative_folders:
                        lines.append(f"{derivative_prefix}{folder}/")

            lines.extend(self.generate_bep_rationale_lines())

            if hasattr(self, "include_analysis_block") and self.include_analysis_block.isChecked():
                lines.append("├── analyses/")

            if hasattr(self, "include_workspace_block") and self.include_workspace_block.isChecked():
                lines.append("└── workspaces/")

            try:
                if project_root.exists():
                    existing_items = sorted([
                        p.name + ("/" if p.is_dir() else "")
                        for p in project_root.iterdir()
                    ])[:40]

                    lines.append("")
                    lines.append("Existing content in selected root path:")
                    if existing_items:
                        for item in existing_items:
                            lines.append("- " + item)
                    else:
                        lines.append("- No existing files or folders detected.")

                if data_root.exists():
                    data_items = sorted([
                        p.name + ("/" if p.is_dir() else "")
                        for p in data_root.iterdir()
                    ])[:40]
                    lines.append("")
                    lines.append("Existing content in data/:")
                    if data_items:
                        for item in data_items:
                            lines.append("- " + item)
                    else:
                        lines.append("- data/ exists but is currently empty.")
                else:
                    lines.append("")
                    lines.append("Existing content in data/:")
                    lines.append("- data/ does not exist yet and will be created.")
            except Exception:
                pass

            return chr(10).join(lines)

        except Exception as e:
            return "Dataset preview unavailable: " + str(e)

    def get_dataset_container_names(self):
        if hasattr(self, "use_multiple_cohorts") and self.use_multiple_cohorts.isChecked():
            names = []
            for field in self.cohort_name_fields:
                name = field.text().strip()
                if name:
                    names.append(name)
            if not names:
                raise ValueError("Please provide at least two dataset/cohort names.")
            return names

        return [""]
