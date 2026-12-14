"""Extracted beta methods; shared application state retained for compatibility."""
from nim_studio.core.compat import QCheckBox, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget, Qt

from nim_studio.core.constants import APP_VERSION
from nim_studio.ui.workspace_hub import WorkspaceHub


class StartPageMixin:
    def build_start_tab(self):
        outer = QVBoxLayout()
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        content = QWidget()
        main_layout = QHBoxLayout(content)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(22)

        left_content = QWidget()
        layout = QVBoxLayout(left_content)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(18)

        intro = QLabel(
            "NIM Studio is a local neuroinformatics utility for creating project hierarchies, "
            "BIDS-like study folders, metadata templates, governance frameworks, and safe "
            "duplicate-audit reports. It runs locally on your computer and is designed for "
            "research teams who need transparent, reproducible, scalable, and well-structured "
            "data-organization workflows." + chr(10) + chr(10) +
            "The platform is intended to facilitate workflows aligned with BIDS-compatible "
            "organization standards, FAIR data principles, GDPR-conscious research data "
            "management practices, and broader research governance and data stewardship strategies." + chr(10) + chr(10) +
            "Use at your own discretion. NIM Studio does not connect to an external database, "
            "does not upload data, and does not provide legal, ethical, institutional, or full "
            "BIDS-compliance approval. Always verify outputs before using them with real research data."
        )
        intro.setWordWrap(True)
        intro.setObjectName("HintLabel")

        self.enable_project_builder = QCheckBox(
            "Research project directory structure: admin, governance, code, analyses, workspaces, and data structure"
        )
        self.enable_study_builder = QCheckBox(
            "BIDS dataset: cohort database with raw BIDS, sourcedata, derivatives, and modalities"
        )
        self.enable_bids_transformer = QCheckBox(
            "BIDS Transformer: scan existing sourcedata/raw folders and propose BIDS-compliant file organization"
        )
        self.enable_metadata_builder = QCheckBox(
            "Metadata builder: BIDS dataset metadata, and BIDS aligned dataset documentation automation"
        )

        self.enable_data_management = QCheckBox(
            "Data Management Dashboard: FAIR assessment, dataset health, and data-flow dashboard"
        )
        self.enable_duplicate_audit = QCheckBox(
            "Duplicate Audit: scan directories for duplicates and quaranteen files with documentation"
        )

        modules = [
            ("Research project builder", "Create project architecture", "folder", self.enable_project_builder),
            ("BIDS dataset builder", "Design cohorts and modalities", "database", self.enable_study_builder),
            ("BIDS transformer", "Map and organize source data", "transform", self.enable_bids_transformer),
            ("Metadata builder", "Extract and curate metadata", "document", self.enable_metadata_builder),
            ("Duplicate audit", "Find and review redundant files", "fingerprint", self.enable_duplicate_audit),
            ("Data management", "Assess research data governance", "shield", self.enable_data_management),
        ]
        for _, _, _, cb in modules:
            cb.setParent(self.start_tab)
            cb.hide()
            cb.setChecked(False)
            cb.stateChanged.connect(self.update_tab_visibility)

        heading = QLabel("Research workspace")
        heading.setObjectName("PageTitle")
        layout.addWidget(heading)
        instruction = QLabel("Select the modules you need. Enabled modules appear in the sidebar.")
        instruction.setObjectName("HintLabel")
        layout.addWidget(instruction)
        self.workspace_hub = WorkspaceHub(self, modules)
        layout.addWidget(self.workspace_hub)
        actions = QHBoxLayout()
        count = QLabel()
        toggle_all = QPushButton()
        def refresh_selection():
            n = sum(cb.isChecked() for _, _, _, cb in modules)
            count.setText(f"{n} of 6 modules enabled")
            toggle_all.setText("Disable all modules" if n == 6 else "Enable all modules")
        def select_all():
            enabled = not all(cb.isChecked() for _, _, _, cb in modules)
            for _, _, _, cb in modules:
                cb.setChecked(enabled)
        for _, _, _, cb in modules:
            cb.toggled.connect(refresh_selection)
        toggle_all.clicked.connect(select_all)
        refresh_selection()
        actions.addWidget(count)
        actions.addStretch()
        actions.addWidget(toggle_all)
        layout.addLayout(actions)
        layout.addWidget(intro)

        layout.addStretch(1)

        footer_widget = QWidget()
        footer_widget.setObjectName("StartFooter")
        footer_layout = QHBoxLayout(footer_widget)
        footer_layout.setContentsMargins(0, 4, 0, 2)
        footer_layout.setSpacing(6)

        wiki_btn = QPushButton("Wiki")
        license_btn = QPushButton("License")
        betapolicy_btn = QPushButton("Beta Policy")
        rights_btn = QPushButton("Rights")
        thirdparty_btn = QPushButton("Third-Party")
        citation_btn = QPushButton("Citation")
        about_btn = QPushButton("About")

        wiki_btn.clicked.connect(self.open_wiki)
        license_btn.clicked.connect(self.open_license)
        betapolicy_btn.clicked.connect(self.open_beta_policy)
        rights_btn.clicked.connect(self.open_rights)
        thirdparty_btn.clicked.connect(self.open_third_party)
        citation_btn.clicked.connect(self.open_citation)
        about_btn.clicked.connect(self.open_about)

        footer_buttons = [
            wiki_btn,
            license_btn,
            betapolicy_btn,
            rights_btn,
            thirdparty_btn,
            citation_btn,
            about_btn,
        ]

        for btn in footer_buttons:
            btn.setFlat(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setObjectName("FooterLink")
            btn.setMinimumHeight(22)
            btn.setMaximumHeight(24)

        footer_layout.addStretch(1)

        for btn in footer_buttons:
            footer_layout.addWidget(btn)

        footer_layout.addStretch(1)

        copyright_label = QLabel(f"© 2026 Sara Monteiro | NIM Studio {APP_VERSION} | GNU GPL v3")
        copyright_label.setAlignment(Qt.AlignCenter)
        copyright_label.setObjectName("FooterCopyright")

        layout.addWidget(footer_widget)
        layout.addWidget(copyright_label)

        main_layout.addWidget(left_content, 3)

        scroll.setWidget(content)
        outer.addWidget(scroll)

        self.start_tab.setLayout(outer)
