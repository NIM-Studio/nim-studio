"""Project Setup: design a research package beside a live, read-only plan."""
from nim_studio.core.compat import (Path, QCheckBox, QComboBox, QFileDialog, QGridLayout,
    QGroupBox, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QScrollArea, QTextEdit,
    QVBoxLayout, QWidget, QDesktopServices, QUrl)
from .profiles import (PROFILES, PROJECT_BRANCH_RATIONALE, default_branches,
    PRESETS, PRESET_DESCRIPTIONS, COMPLETE_PRESET, preset_branches,
    COMPACT_PROFILE, preset_hierarchy, NIM_ARCHITECTURE_URL, BIDS_STUDY_URL, BIDS_STUDY_REFERENCE)
from nim_studio.ui.styles.components import hint, page_heading
from .preview import configure_preview, update_preview, create_setup_splitter
from .widgets import ResearchComponentCard, architecture_link

class ProjectViewMixin:
    def build_project_tab(self):
        outer = QVBoxLayout(self.project_tab)
        heading = QHBoxLayout()
        heading.addWidget(page_heading("Project Setup",
            "Design a research project package, then build individual study datasets inside data/."), 1)
        rationale = QPushButton("ⓘ Architecture rationale")
        rationale.setAccessibleName("Project architecture rationale")
        rationale_text = (
            "<p><b>Why this project structure?</b></p>"
            "<p>The NIM Studio research package organizes the whole research lifecycle, "
            "not just a BIDS dataset. A project may contain multiple studies.</p>"
            "<p><b>Org:</b> organization, governance and study design (Admin in the legacy preset).<br>"
            "<b>Code:</b> reusable scripts and pipelines.<br>"
            "<b>Data:</b> study containers; Dataset Setup defines BIDS datasets.<br>"
            "<b>Analysis:</b> interpretation, figures and tables; BIDS derivative datasets stay within their dataset organization.<br>"
            "<b>Manuscript:</b> writing and publication materials.<br>"
            "<b>References:</b> external reference atlases, templates and brain maps; study-generated atlases belong in BIDS derivatives.</p>"
            "<p>The project layout is a NIM Studio convention, not a BIDS requirement. "
            "The legacy layout remains available. Folder names do not enforce access permissions.</p>"
        )
        rationale.setToolTip('<div style="width: 350px;">' + rationale_text + '</div>')
        rationale.clicked.connect(lambda: QMessageBox.information(
            self.project_tab, "Architecture rationale", rationale_text))
        heading.addWidget(rationale)
        wiki = QPushButton("Wiki ↗")
        wiki.setAccessibleName("Open NIM Studio architecture documentation")
        wiki.setToolTip("Open NIM Studio architecture and principles in your browser.")
        wiki.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(NIM_ARCHITECTURE_URL)))
        heading.addWidget(wiki)
        outer.addLayout(heading)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        layout = QVBoxLayout(content)
        scroll.setWidget(content)
        destination = QGroupBox("1 · Project destination")
        grid = QGridLayout(destination)
        self.project_destination_grid = grid
        self.project_mode = QComboBox()
        self.project_mode.addItems(["create new project", "use existing project directory"])
        self.project_root_name = QLineEdit()
        self.project_root_name.setPlaceholderText("e.g. longitudinal_memory")
        self.project_parent_path = QLineEdit(str(Path.cwd()))
        self.project_existing_path = QLineEdit()
        self.project_root_name_label = QLabel("Project name")
        self.project_parent_path_label = QLabel("Parent folder")
        self.project_existing_path_label = QLabel("Existing project")
        self.project_browse_button = QPushButton("Browse…")
        self.project_browse_button.clicked.connect(self.browse_project_location)
        grid.addWidget(QLabel("Action"), 0, 0)
        grid.addWidget(self.project_mode, 0, 1, 1, 2)
        grid.addWidget(self.project_root_name_label, 1, 0)
        grid.addWidget(self.project_root_name, 1, 1, 1, 2)
        grid.addWidget(self.project_parent_path_label, 2, 0)
        grid.addWidget(self.project_parent_path, 2, 1)
        grid.addWidget(self.project_existing_path_label, 3, 0)
        grid.addWidget(self.project_existing_path, 3, 1)
        grid.addWidget(self.project_browse_button, 2, 2)
        grid.setColumnStretch(1, 1)
        # Keep the first screen compact; preservation details are available on hover.
        destination.setToolTip("Existing projects are extended without moving, removing or overwriting anything.")
        layout.addWidget(destination)

        architecture = QGroupBox("2 · Academic research organization")
        body = QVBoxLayout(architecture)
        self._applying_project_preset = True
        self.active_project_profile = COMPACT_PROFILE
        self.project_preset = QComboBox()
        self.project_preset.addItems(list(PRESETS))
        body.addWidget(self.project_preset)
        self.project_preset_hint = hint(PRESET_DESCRIPTIONS[COMPLETE_PRESET])
        body.addWidget(self.project_preset_hint)
        buttons = QHBoxLayout()
        select_all = QPushButton("Select all")
        clear = QPushButton("Clear all")
        buttons.addWidget(select_all)
        buttons.addWidget(clear)
        body.addLayout(buttons)
        body.addWidget(QLabel("Project components · Customize to edit subfolders"))
        self.project_profiles = {}
        for profile_name, branches in PROFILES.items():
            container = QWidget()
            cards_layout = QVBoxLayout(container)
            cards_layout.setContentsMargins(0, 0, 0, 0)
            cards_layout.setSpacing(2)
            cards = {}
            for branch, children in branches.items():
                card = ResearchComponentCard(branch.capitalize(), ("Legacy project-wide data folders; Dataset Setup retains its own study layout." if branch == "data" and profile_name.startswith("Beta") else PROJECT_BRANCH_RATIONALE[branch]),
                    children, selected=True, defaults=default_branches(profile_name)[branch], custom=branch != "data", changed=self.project_selection_changed)
                if branch == "data":
                    # Only the Data component needs a dataset-specific handoff.
                    details = card.details.layout()
                    help_text = hint(
                        "Use Dataset Setup to customize participants, sessions, modalities "
                        "and BIDS-specific folders. Dataset Setup can reuse your confirmed "
                        "project path; select Imported BIDS tree to preview its current plan here."
                    )
                    details.insertWidget(1, help_text)
                    open_dataset = QPushButton("Open Dataset Setup ↗")
                    open_dataset.setToolTip("Open the BIDS dataset module without creating folders.")
                    open_dataset.clicked.connect(self.open_dataset_setup_from_project)
                    details.insertWidget(2, open_dataset)
                    details.insertWidget(3, hint(
                        "BIDS study dataset reference · illustrative only. "
                        "These paths are not created by Project Setup."
                    ))
                    reference = QTextEdit()
                    configure_preview(reference)
                    reference.setPlainText("\n".join(BIDS_STUDY_REFERENCE))
                    reference.setMinimumHeight(190)
                    reference.setMaximumHeight(240)
                    details.insertWidget(4, reference)
                    bids_link = QLabel(f'<a href="{BIDS_STUDY_URL}">BIDS specification · study dataset ↗</a>')
                    bids_link.setOpenExternalLinks(True)
                    bids_link.setWordWrap(True)
                    details.insertWidget(5, bids_link)
                cards[branch] = card
                cards_layout.addWidget(card)
            self.project_profiles[profile_name] = (container, cards)
            body.addWidget(container)
        self.activate_project_profile(COMPACT_PROFILE)
        self.project_preset.currentTextChanged.connect(self.apply_project_preset)
        select_all.clicked.connect(lambda: self.set_project_profile(True))
        clear.clicked.connect(lambda: self.set_project_profile(False))
        self._applying_project_preset = False
        body.addWidget(architecture_link())
        layout.addWidget(architecture)
        custom_box = QGroupBox("3 · Additional branches")
        custom_layout = QVBoxLayout(custom_box)
        self.custom_project_branch_rows = []
        self.custom_branch_container = QVBoxLayout()
        custom_layout.addLayout(self.custom_branch_container)
        add = QPushButton("Add custom branch")
        add.clicked.connect(self.add_custom_project_branch_row)
        custom_layout.addWidget(add)
        layout.addWidget(custom_box)
        documentation = QGroupBox("4 · Documentation")
        doc = QVBoxLayout(documentation)
        self.project_readme = QCheckBox("Project README with folder rationale")
        self.project_readme.setChecked(False)
        self.project_governance_template = QCheckBox("Draft data management plan (.docx)")
        doc.addWidget(self.project_readme)
        doc.addWidget(self.project_governance_template)
        doc.addWidget(hint("Optional document templates; existing documents are never overwritten."))
        layout.addWidget(documentation)
        layout.addWidget(hint("Privacy: folders do not enforce permissions. Use approved restricted storage for identifiable information."))
        layout.addStretch()

        preview = QGroupBox("Live architecture preview")
        p = QVBoxLayout(preview)
        self.project_preview_status = hint("No files written")
        p.addWidget(self.project_preview_status)
        controls = QVBoxLayout()
        self.project_preview_show_project = QCheckBox("Project plan")
        self.project_preview_show_project.setChecked(True)
        self.project_preview_show_data = QCheckBox("Imported BIDS tree")
        self.project_preview_show_data.setChecked(False)
        controls.addWidget(self.project_preview_show_project)
        controls.addWidget(self.project_preview_show_data)
        p.addLayout(controls)
        self.project_markdown_preview = QTextEdit()
        configure_preview(self.project_markdown_preview)
        p.addWidget(self.project_markdown_preview, 1)
        exports = QHBoxLayout()
        self.export_project_markdown_button = QPushButton("Markdown")
        self.export_project_pdf_button = QPushButton("PDF")
        self.export_project_markdown_button.clicked.connect(self.export_project_architecture_markdown)
        self.export_project_pdf_button.clicked.connect(self.export_project_architecture_pdf)
        exports.addWidget(self.export_project_markdown_button)
        exports.addWidget(self.export_project_pdf_button)
        p.addLayout(exports)
        self.create_project_preview_button = QPushButton("Review and create project")
        self.create_project_preview_button.setObjectName("CreateButton")
        self.create_project_preview_button.clicked.connect(self.confirm_and_create_project_structure)
        p.addWidget(self.create_project_preview_button)
        self.project_setup_splitter = create_setup_splitter(scroll, preview)
        outer.addWidget(self.project_setup_splitter, 1)
        self.project_mode.currentIndexChanged.connect(self.update_project_destination_visibility)
        self.update_project_destination_visibility()
        self.refresh_project_architecture_preview()

    def open_dataset_setup_from_project(self):
        """Switch modules through the existing navigation and keep both plans intact."""
        if hasattr(self, "enable_study_builder"):
            self.enable_study_builder.setChecked(True)
        self.set_tab_visible_by_text("Dataset Setup", True)
        self.tabs.setCurrentWidget(self.study_tab)
        self.schedule_preview()

    def activate_project_profile(self, name):
        self.active_project_profile = name
        for profile, (container, cards) in self.project_profiles.items():
            container.setVisible(profile == name)
        cards = self.project_profiles[name][1]
        self.active_project_cards = cards
        self.project_component_checks = {b: c.component for b, c in cards.items()}
        self.project_subfolder_checks = {b: c.checks for b, c in cards.items()}
        self.project_custom_subfolder_fields = {b: c.custom for b, c in cards.items() if b != "data"}
        self.project_subfolder_groups = {b: c.details for b, c in cards.items()}
        self.project_expand_buttons = {b: c.expand for b, c in cards.items()}
        if hasattr(self, "project_markdown_preview"):
            self.schedule_preview()

    def update_project_branch_visibility(self):
        self.schedule_preview()

    def set_preset_display(self, name):
        blocked = self.project_preset.blockSignals(True)
        self.project_preset.setCurrentText(name)
        self.project_preset.blockSignals(blocked)
        self.project_preset_hint.setText(PRESET_DESCRIPTIONS[name])

    def project_selection_changed(self, *_):
        if not self._applying_project_preset and hasattr(self, "active_project_cards"):
            self.set_preset_display("Custom")
        self.schedule_preview()

    def apply_project_preset(self, name):
        self.project_preset_hint.setText(PRESET_DESCRIPTIONS[name])
        if name == "Custom":
            return
        self._applying_project_preset = True
        try:
            self.activate_project_profile(preset_hierarchy(name, self.active_project_profile))
            selected = preset_branches(self.active_project_profile, name)
            for branch, card in self.active_project_cards.items():
                card.component.setChecked(branch in selected)
                # Retain selections on unselected branches for later manual use.
                if branch in selected:
                    card.set_paths(selected[branch])
        finally:
            self._applying_project_preset = False
        self.schedule_preview()

    def set_project_profile(self, selected):
        self._applying_project_preset = True
        try:
            for branch, card in self.active_project_cards.items():
                card.component.setChecked(selected)
                if selected:
                    card.select_all()
        finally:
            self._applying_project_preset = False
        self.set_preset_display("Custom")
        self.schedule_preview()

    def browse_project_location(self):
        existing = self.project_mode.currentIndex() == 1
        folder = QFileDialog.getExistingDirectory(self, "Select existing project" if existing else "Select parent folder")
        if folder:
            (self.project_existing_path if existing else self.project_parent_path).setText(folder)
        self.schedule_preview()

    def browse_project_parent(self):
        self.browse_project_location()

    def update_project_destination_visibility(self):
        new = self.project_mode.currentIndex() == 0
        for widget in (self.project_root_name_label, self.project_root_name,
                       self.project_parent_path_label, self.project_parent_path):
            widget.setVisible(new)
        for widget in (self.project_existing_path_label, self.project_existing_path):
            widget.setVisible(not new)
        self.project_destination_grid.addWidget(self.project_browse_button, 2 if new else 3, 2)
        self.schedule_preview()

    def refresh_project_architecture_preview(self):
        if not hasattr(self, "project_markdown_preview"):
            return
        try:
            plan = self.get_project_plan()
            plan.preflight()
            text = plan.render(limit=None)
            status = f"{len(plan.directories)} folders · {len(plan.files)} documents · ready to review"
            valid = True
        except (ValueError, OSError) as exc:
            from .plan import project_plan
            try:
                draft = project_plan(Path.cwd() / "project_name", self.get_project_branches(),
                    readme=self.project_readme.isChecked(), governance=self.project_governance_template.isChecked())
                text = "Draft only — " + str(exc) + "\n\n" + draft.render(limit=None)
            except (ValueError, OSError):
                text = "Configure your project\n\n" + str(exc)
            status = "Action required"
            valid = False
        parts = [text] if self.project_preview_show_project.isChecked() else []
        if self.project_preview_show_data.isChecked():
            if hasattr(self, "dataset_markdown_preview"):
                try:
                    parts.append("BIDS dataset tree — imported from Dataset Setup\n\n" +
                        self.generate_dataset_architecture_markdown())
                except Exception as exc:
                    parts.append("BIDS dataset tree unavailable: " + str(exc))
            else:
                parts.append("No BIDS dataset tree is available yet.")
        update_preview(self.project_markdown_preview, "\n\n".join(parts))
        # Creation always shows the actual project plan, never the dataset-only view.
        valid = valid and self.project_preview_show_project.isChecked()
        self.project_preview_status.setText(status)
        self.create_project_preview_button.setEnabled(valid)
        # Allow exporting a draft or dataset-only view without implying that it can be created.
        for button in (self.export_project_markdown_button, self.export_project_pdf_button):
            button.setEnabled(bool(parts))

    def add_custom_project_branch_row(self):
        row = QWidget()
        layout = QVBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        top, children = QLineEdit(), QLineEdit()
        top.setPlaceholderText("Branch name")
        children.setPlaceholderText("Subfolders, comma-separated")
        remove = QPushButton("Remove")
        remove.clicked.connect(lambda: self.remove_custom_project_branch_row(row))
        for widget in (top, children, remove):
            layout.addWidget(widget)
        self.custom_project_branch_rows.append((row, top, children))
        self.custom_branch_container.addWidget(row)
        self.connect_widget_preview(top)
        self.connect_widget_preview(children)
        self.schedule_preview()

    def remove_custom_project_branch_row(self, row):
        self.custom_project_branch_rows = [r for r in self.custom_project_branch_rows if r[0] != row]
        row.setParent(None)
        row.deleteLater()
        self.schedule_preview()
