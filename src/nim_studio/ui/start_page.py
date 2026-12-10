"""Extracted beta methods; shared application state retained for compatibility."""
from nim_studio.core.compat import QCheckBox, QGroupBox, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget, Qt

from nim_studio.core.constants import APP_VERSION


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

        structure_box = QGroupBox("Database structure modules")
        structure_layout = QVBoxLayout()
        structure_layout.setContentsMargins(18, 12, 18, 18)
        structure_layout.setSpacing(10)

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

        governance_box = QGroupBox("Governance modules")
        governance_layout = QVBoxLayout()
        governance_layout.setContentsMargins(18, 12, 18, 18)
        governance_layout.setSpacing(10)

        self.enable_data_management = QCheckBox(
            "Data Management Dashboard: FAIR assessment, dataset health, and data-flow dashboard"
        )
        self.enable_duplicate_audit = QCheckBox(
            "Duplicate Audit: scan directories for duplicates and quaranteen files with documentation"
        )

        for cb in [
            self.enable_project_builder,
            self.enable_study_builder,
            self.enable_bids_transformer,
            self.enable_metadata_builder
        ]:
            cb.setChecked(False)
            cb.setMinimumHeight(28)
            cb.stateChanged.connect(self.update_tab_visibility)
            structure_layout.addWidget(cb)

        for cb in [
            self.enable_data_management,
            self.enable_duplicate_audit
        ]:
            cb.setChecked(False)
            cb.setMinimumHeight(28)
            cb.stateChanged.connect(self.update_tab_visibility)
            governance_layout.addWidget(cb)

        structure_box.setLayout(structure_layout)
        governance_box.setLayout(governance_layout)

        notes = QLabel(     ) # fill for notes below module selection
        notes.setWordWrap(True)
        notes.setObjectName("HintLabel")

        layout.addWidget(intro)
        layout.addWidget(structure_box)
        layout.addWidget(governance_box)
        layout.addWidget(notes)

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
