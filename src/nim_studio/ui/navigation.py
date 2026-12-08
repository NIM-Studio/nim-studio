"""Extracted beta methods; shared application state retained for compatibility."""


class NavigationMixin:
    def hide_tab_by_text(self, label):
        for i in range(self.tabs.count()):
            if self.tabs.tabText(i) == label:
                self.tabs.setTabVisible(i, False)
                if hasattr(self, "module_sidebar"):
                    self.module_sidebar.item(i).setHidden(True)
                return

    def set_tab_visible_by_text(self, label, visible):
        for i in range(self.tabs.count()):
            if self.tabs.tabText(i) == label:
                self.tabs.setTabVisible(i, visible)
                if hasattr(self, "module_sidebar"):
                    self.module_sidebar.item(i).setHidden(not visible)
                return

    def update_tab_visibility(self):
        try:
            project_enabled = self.enable_project_builder.isChecked()
            study_enabled = self.enable_study_builder.isChecked()
            transformer_enabled = self.enable_bids_transformer.isChecked()
            metadata_enabled = self.enable_metadata_builder.isChecked()
            data_management_enabled = self.enable_data_management.isChecked()
            duplicate_enabled = self.enable_duplicate_audit.isChecked()

        except (RuntimeError, AttributeError):
            return

        self.set_tab_visible_by_text("Project Setup", project_enabled)
        self.set_tab_visible_by_text("Dataset Setup", study_enabled)
        self.set_tab_visible_by_text("BIDS Transformer", transformer_enabled)
        self.set_tab_visible_by_text("Metadata Builder", metadata_enabled)
        self.set_tab_visible_by_text("Data Management", data_management_enabled)
        self.set_tab_visible_by_text("Duplicate Audit", duplicate_enabled)

        self.hide_tab_by_text("Preview")
        self.hide_tab_by_text("Build Report")

        self.update_top_action_button()
        self.schedule_preview()

    def update_top_action_button(self):
        current_index = self.tabs.currentIndex()
        current_label = self.tabs.tabText(current_index)

        visible_tabs = {
            "Project Setup": "CREATE PROJECT STRUCTURE",
            "Dataset Setup": "BUILD DATA STRUCTURE",
            "Metadata Builder": "SAVE METADATA FILES",
            "Data Management": "DATA MANAGEMENT DASHBOARD"
        }

        self.create_button_top.setVisible(False)
        self.create_button_top.setEnabled(False)

    def handle_top_action_button(self):
        current_label = self.tabs.tabText(self.tabs.currentIndex())

        if current_label == "Project Setup":
            self.confirm_and_create_project_structure()
        elif current_label == "Dataset Setup":
            self.confirm_and_create_study_structure()
        elif current_label == "Metadata Builder":
            self.save_metadata_files_dialog()
