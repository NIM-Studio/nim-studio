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

        if hasattr(self, "custom_pipeline_names"):
            selected.extend(x.strip() for x in self.custom_pipeline_names.text().split(",") if x.strip())
        return sorted(set(selected))

    def generate_dataset_architecture_markdown(self):
        try:
            return self.get_dataset_plan().render()
        except (ValueError, OSError) as exc:
            return f"Dataset plan unavailable: {exc}"

    def get_dataset_container_names(self):
        from nim_studio.modules.dataset_setup.plan import unique_names
        if self.use_multiple_cohorts.isChecked():
            names = unique_names(field.text() for field in self.cohort_name_fields)
            if len(names) < 2:
                raise ValueError("Provide at least two distinct dataset names.")
            return names
        return unique_names([self.dataset_container_name.text()])
