"""Extracted beta methods; shared application state retained for compatibility."""
from nim_studio.core.compat import Path, QCheckBox, QComboBox, QFileDialog, QGridLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QScrollArea, QTextEdit, QVBoxLayout, QWidget, Qt
from nim_studio.standards.project_structure import PROJECT_BRANCHES


class ProjectViewMixin:
    def build_project_tab(self):
        outer = QHBoxLayout()

        left_scroll = QScrollArea()
        left_scroll.setWidgetResizable(True)
        left_content = QWidget()
        layout = QVBoxLayout(left_content)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        info = QLabel(
            "Project Setup creates or selects the overall research project folder. "
            "A project can contain governance, design files, code, analyses, workspaces, manuscripts, and one or more BIDS datasets."
        )
        info.setWordWrap(True)
        info.setObjectName("HintLabel")

        destination_box = QGroupBox("Project destination")
        destination_layout = QGridLayout()
        destination_layout.setContentsMargins(18, 12, 18, 18)
        destination_layout.setHorizontalSpacing(12)
        destination_layout.setVerticalSpacing(10)
        destination_layout.setColumnMinimumWidth(0, 190)
        destination_layout.setColumnStretch(1, 1)

        self.project_mode = QComboBox()
        self.project_mode.addItems(["create new project", "use existing project directory"])
        self.project_mode.setMinimumHeight(32)
        self.project_mode.currentIndexChanged.connect(self.update_project_destination_visibility)

        self.project_root_name_label = QLabel("new project name")
        self.project_root_name = QLineEdit()
        self.project_root_name.setPlaceholderText("new project folder name")
        self.project_root_name.setMinimumHeight(32)
        self.project_root_name.textChanged.connect(self.refresh_project_architecture_preview)

        self.project_parent_path_label = QLabel("root path")
        self.project_parent_path = QLineEdit()
        self.project_parent_path.setPlaceholderText("root path where the new project will be created")
        self.project_parent_path.setMinimumHeight(32)
        self.project_parent_path.setText(str(Path.cwd()))
        self.project_parent_path.textChanged.connect(self.refresh_project_architecture_preview)

        self.project_existing_path_label = QLabel("existing project directory")
        self.project_existing_path = QLineEdit()
        self.project_existing_path.setPlaceholderText("existing project directory")
        self.project_existing_path.setMinimumHeight(32)
        self.project_existing_path.textChanged.connect(self.refresh_project_architecture_preview)

        self.project_browse_button = QPushButton("Browse")
        self.project_browse_button.setMinimumHeight(32)
        self.project_browse_button.clicked.connect(self.browse_project_location)

        destination_help = QLabel(
            "Create new project = NIM creates a new top-level folder. Use existing project directory = NIM adds selected architecture blocks to a folder that already exists. "
            "One run creates or updates one project; for multiple projects, run Project Setup once per project."
        )
        destination_help.setWordWrap(True)
        destination_help.setObjectName("HintLabel")

        destination_layout.addWidget(QLabel("project mode"), 0, 0)
        destination_layout.addWidget(self.project_mode, 0, 1, 1, 2)
        destination_layout.addWidget(self.project_root_name_label, 1, 0)
        destination_layout.addWidget(self.project_root_name, 1, 1, 1, 2)
        destination_layout.addWidget(self.project_parent_path_label, 2, 0)
        destination_layout.addWidget(self.project_parent_path, 2, 1)
        destination_layout.addWidget(self.project_browse_button, 2, 2)
        destination_layout.addWidget(self.project_existing_path_label, 3, 0)
        destination_layout.addWidget(self.project_existing_path, 3, 1, 1, 2)
        destination_layout.addWidget(destination_help, 4, 0, 1, 3)
        destination_box.setLayout(destination_layout)

        architecture_box = QGroupBox("Project architecture designer")
        architecture_layout = QVBoxLayout()
        architecture_layout.setContentsMargins(18, 12, 18, 18)
        architecture_layout.setSpacing(12)

        architecture_body = QHBoxLayout()
        architecture_body.setSpacing(18)

        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setSpacing(8)
        left_label = QLabel("core folders")
        left_label.setObjectName("HintLabel")
        left_layout.addWidget(left_label)

        self.project_component_checks = {}
        self.project_subfolder_checks = {}
        self.project_custom_subfolder_fields = {}
        self.project_subfolder_groups = {}

        right_scroll = QScrollArea()
        right_scroll.setWidgetResizable(True)
        right_scroll.setMinimumHeight(360)
        right_content = QWidget()
        right_layout = QVBoxLayout(right_content)
        right_layout.setSpacing(10)

        right_label = QLabel("selectable subfolders triggered by each core folder")
        right_label.setObjectName("HintLabel")
        right_layout.addWidget(right_label)

        for branch, children in PROJECT_BRANCHES.items():
            cb = QCheckBox(branch)
            cb.setChecked(False)
            cb.stateChanged.connect(self.update_project_branch_visibility)
            cb.stateChanged.connect(self.refresh_project_architecture_preview)
            self.project_component_checks[branch] = cb
            left_layout.addWidget(cb)

            group = QGroupBox(branch)
            group_layout = QVBoxLayout()
            group_layout.setContentsMargins(18, 12, 18, 18)
            group_layout.setSpacing(6)

            child_checks = []
            for child in children:
                child_cb = QCheckBox(child)
                child_cb.setChecked(True)
                child_cb.stateChanged.connect(self.refresh_project_architecture_preview)
                child_checks.append(child_cb)
                group_layout.addWidget(child_cb)

            custom_field = QLineEdit()
            custom_field.setPlaceholderText("custom subfolders, comma-separated")
            custom_field.textChanged.connect(self.refresh_project_architecture_preview)

            group_layout.addWidget(custom_field)
            group.setLayout(group_layout)
            group.setVisible(False)

            self.project_subfolder_checks[branch] = child_checks
            self.project_custom_subfolder_fields[branch] = custom_field
            self.project_subfolder_groups[branch] = group
            right_layout.addWidget(group)

        custom_project_box = QGroupBox("Additional custom project branches")
        custom_project_layout = QVBoxLayout()
        custom_project_layout.setContentsMargins(18, 12, 18, 18)
        custom_project_layout.setSpacing(8)

        custom_project_help = QLabel(
            "Add optional project-level folders that are not part of the BIDS dataset. "
            "Use this for project management, collaborations, meetings, funding, dissemination, or lab-specific folders."
        )
        custom_project_help.setWordWrap(True)
        custom_project_help.setObjectName("HintLabel")

        self.custom_project_branch_rows = []
        self.custom_branch_container = QVBoxLayout()

        add_custom_branch_button = QPushButton("Add custom project branch")
        add_custom_branch_button.clicked.connect(self.add_custom_project_branch_row)

        custom_project_layout.addWidget(custom_project_help)
        custom_project_layout.addLayout(self.custom_branch_container)
        custom_project_layout.addWidget(add_custom_branch_button)
        custom_project_box.setLayout(custom_project_layout)
        right_layout.addWidget(custom_project_box)

        left_layout.addStretch()
        right_layout.addStretch()
        right_scroll.setWidget(right_content)

        architecture_body.addWidget(left_widget, 1)
        architecture_body.addWidget(right_scroll, 4)

        naming_rules = QLabel(
            "Naming rules: use short lowercase folder names without spaces. Prefer underscores for project-level folders. "
            "Inside BIDS datasets, use BIDS-style lowercase entities such as sub-001, ses-01, anat, func, dwi, pet."
        )
        naming_rules.setWordWrap(True)
        naming_rules.setObjectName("HintLabel")

        architecture_layout.addLayout(architecture_body)
        architecture_layout.addWidget(naming_rules)
        architecture_box.setLayout(architecture_layout)

        layout.addWidget(info)
        layout.addWidget(destination_box)
        layout.addWidget(architecture_box)
        layout.addStretch()
        left_scroll.setWidget(left_content)

        preview_box = QGroupBox("Architecture preview")
        preview_layout = QVBoxLayout()
        preview_layout.setContentsMargins(18, 12, 18, 18)
        preview_layout.setSpacing(10)

        preview_controls = QHBoxLayout()
        self.project_preview_show_project = QCheckBox("project")
        self.project_preview_show_data = QCheckBox("data")
        self.project_preview_show_project.setChecked(True)
        self.project_preview_show_data.setChecked(True)
        self.project_preview_show_project.stateChanged.connect(self.refresh_project_architecture_preview)
        self.project_preview_show_data.stateChanged.connect(self.refresh_project_architecture_preview)
        self.create_project_preview_button = QPushButton("Create Project Structure")
        self.create_project_preview_button.setObjectName("CreateButton")
        self.create_project_preview_button.clicked.connect(self.confirm_and_create_project_structure)
        preview_controls.addWidget(self.project_preview_show_project)
        preview_controls.addWidget(self.project_preview_show_data)
        preview_controls.addStretch()
        preview_controls.addWidget(self.create_project_preview_button)

        preview_buttons = QHBoxLayout()
        self.export_project_markdown_button = QPushButton("Export Markdown")
        self.export_project_pdf_button = QPushButton("Export PDF")
        self.export_project_markdown_button.clicked.connect(self.export_project_architecture_markdown)
        self.export_project_pdf_button.clicked.connect(self.export_project_architecture_pdf)
        preview_buttons.addWidget(self.export_project_markdown_button)
        preview_buttons.addWidget(self.export_project_pdf_button)

        self.project_markdown_preview = QTextEdit()
        self.project_markdown_preview.setReadOnly(True)
        self.project_markdown_preview.setMinimumHeight(620)
        self.project_markdown_preview.setMaximumWidth(520)
        self.project_markdown_preview.setLineWrapMode(QTextEdit.WidgetWidth)
        self.project_markdown_preview.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        preview_layout.addLayout(preview_controls)
        preview_layout.addLayout(preview_buttons)
        preview_layout.addWidget(self.project_markdown_preview)
        preview_box.setLayout(preview_layout)
        preview_box.setMaximumWidth(560)
        preview_box.setMinimumWidth(420)

        outer.addWidget(left_scroll, 3)
        outer.addWidget(preview_box, 1)
        self.project_tab.setLayout(outer)
        self.update_project_destination_visibility()
        self.refresh_project_architecture_preview()

    def browse_project_location(self):
        if self.project_mode.currentText() == "use existing project directory":
            folder = QFileDialog.getExistingDirectory(self, "Select existing project directory")
            if folder:
                self.project_existing_path.setText(folder)
        else:
            folder = QFileDialog.getExistingDirectory(self, "Select root path for new project")
            if folder:
                self.project_parent_path.setText(folder)
        self.schedule_preview()
        self.refresh_project_architecture_preview()

    def update_project_destination_visibility(self):
        if not hasattr(self, "project_mode"):
            return
        create_new = self.project_mode.currentText() == "create new project"
        self.project_root_name_label.setVisible(create_new)
        self.project_root_name.setVisible(create_new)
        self.project_parent_path_label.setVisible(create_new)
        self.project_parent_path.setVisible(create_new)
        self.project_existing_path_label.setVisible(not create_new)
        self.project_existing_path.setVisible(not create_new)
        self.schedule_preview()
        self.refresh_project_architecture_preview()

    def update_project_branch_visibility(self):
        if not hasattr(self, "project_subfolder_groups"):
            return
        for branch, group in self.project_subfolder_groups.items():
            checked = self.project_component_checks[branch].isChecked()
            group.setVisible(checked)
        self.schedule_preview()
        self.refresh_project_architecture_preview()

    def browse_project_parent(self):
        self.browse_project_location()

    def refresh_project_architecture_preview(self):
        if not hasattr(self, "project_markdown_preview"):
            return
        parts = []
        if self.project_preview_show_project.isChecked():
            parts.append(self.generate_project_architecture_markdown())
        if self.project_preview_show_data.isChecked() and hasattr(self, "generate_dataset_architecture_markdown"):
            parts.append(self.generate_dataset_architecture_markdown())
        scrollbar = self.project_markdown_preview.verticalScrollBar()
        scroll_value = scrollbar.value()
        self.project_markdown_preview.setPlainText((chr(10) + chr(10)).join(parts))
        scrollbar.setValue(scroll_value)

    def add_custom_project_branch_row(self):
        row_widget = QWidget()
        row_layout = QHBoxLayout(row_widget)
        top = QLineEdit()
        top.setPlaceholderText("Top branch, e.g. Collaborations")
        children = QLineEdit()
        children.setPlaceholderText("Sub-branches comma-separated, e.g. Contracts, Meetings, Notes")
        remove = QPushButton("Remove")
        remove.clicked.connect(lambda: self.remove_custom_project_branch_row(row_widget))
        row_layout.addWidget(top)
        row_layout.addWidget(children)
        row_layout.addWidget(remove)
        self.custom_project_branch_rows.append((row_widget, top, children))
        self.custom_branch_container.addWidget(row_widget)
        self.connect_widget_preview(top)
        self.connect_widget_preview(children)
        self.schedule_preview()

    def remove_custom_project_branch_row(self, row_widget):
        self.custom_project_branch_rows = [r for r in self.custom_project_branch_rows if r[0] != row_widget]
        row_widget.setParent(None)
        self.schedule_preview()
