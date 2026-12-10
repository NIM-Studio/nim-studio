"""Extracted beta methods; shared application state retained for compatibility."""
from nim_studio.core.compat import QComboBox, QFileDialog, QGridLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QTextEdit, QVBoxLayout, Qt


class DataManagementViewMixin:
    def build_data_management_tab(self):
        outer = QHBoxLayout()
        outer.setContentsMargins(12, 12, 12, 12)
        outer.setSpacing(12)

        left = QVBoxLayout()
        left.setContentsMargins(8, 8, 8, 8)
        left.setSpacing(12)

        info = QLabel(
            "Data Management Dashboard evaluates dataset governance readiness. "
            "It does not create BIDS metadata; it scans a project or dataset root and shows "
            "FAIR scores, dataset health, and a data-flow overview."
        )
        info.setWordWrap(True)
        info.setObjectName("HintLabel")

        scan_box = QGroupBox("1. Scan project or dataset")
        scan_layout = QGridLayout()
        scan_layout.setContentsMargins(18, 12, 18, 18)
        scan_layout.setHorizontalSpacing(12)
        scan_layout.setVerticalSpacing(10)
        scan_layout.setColumnMinimumWidth(0, 160)
        scan_layout.setColumnStretch(1, 1)

        self.dm_root_path = QLineEdit()
        self.dm_root_path.setPlaceholderText("Select project root, raw BIDS root, derivative root, or study folder")
        self.dm_root_path.setMinimumHeight(32)

        self.dm_browse_button = QPushButton("Browse")
        self.dm_browse_button.setMinimumHeight(32)
        self.dm_browse_button.clicked.connect(self.browse_data_management_root)

        self.dm_scan_button = QPushButton("Scan Dashboard")
        self.dm_scan_button.setObjectName("CreateButton")
        self.dm_scan_button.setMinimumHeight(36)
        self.dm_scan_button.clicked.connect(self.scan_data_management_root)

        self.dm_summary_label = QLabel("No project scanned yet.")
        self.dm_summary_label.setWordWrap(True)
        self.dm_summary_label.setObjectName("HintLabel")

        scan_layout.addWidget(QLabel("Root"), 0, 0)
        scan_layout.addWidget(self.dm_root_path, 0, 1)
        scan_layout.addWidget(self.dm_browse_button, 0, 2)
        scan_layout.addWidget(self.dm_scan_button, 1, 2)
        scan_layout.addWidget(self.dm_summary_label, 2, 0, 1, 3)
        scan_box.setLayout(scan_layout)

        cards_box = QGroupBox("2. Dashboard scores")
        cards_layout = QGridLayout()
        cards_layout.setContentsMargins(18, 12, 18, 18)
        cards_layout.setHorizontalSpacing(12)
        cards_layout.setVerticalSpacing(10)

        self.dm_health_card = QLabel("Health\nn/a")
        self.dm_fair_card = QLabel("FAIR\nn/a")
        self.dm_metadata_card = QLabel("Metadata\nn/a")
        self.dm_bids_card = QLabel("BIDS\nn/a")

        for card in [
            self.dm_health_card,
            self.dm_fair_card,
            self.dm_metadata_card,
            self.dm_bids_card
        ]:
            card.setAlignment(Qt.AlignCenter)
            card.setMinimumHeight(70)
            card.setObjectName("ScoreCard")

        cards_layout.addWidget(self.dm_health_card, 0, 0)
        cards_layout.addWidget(self.dm_fair_card, 0, 1)
        cards_layout.addWidget(self.dm_metadata_card, 0, 2)
        cards_layout.addWidget(self.dm_bids_card, 0, 3)
        cards_box.setLayout(cards_layout)

        fair_box = QGroupBox("3. FAIR assessment")
        fair_layout = QVBoxLayout()
        fair_layout.setContentsMargins(18, 12, 18, 18)
        fair_layout.setSpacing(10)

        self.dm_fair_score_label = QLabel(
            "Findable n/a    Accessible n/a    Interoperable n/a    Reusable n/a"
        )
        self.dm_fair_score_label.setObjectName("HintLabel")

        radar_layout = QHBoxLayout()
        self.dm_findable_radar = QLabel()
        self.dm_accessible_radar = QLabel()
        self.dm_interoperable_radar = QLabel()
        self.dm_reusable_radar = QLabel()

        for radar in [
            self.dm_findable_radar,
            self.dm_accessible_radar,
            self.dm_interoperable_radar,
            self.dm_reusable_radar
        ]:
            radar.setMinimumSize(180, 180)
            radar.setAlignment(Qt.AlignCenter)
            radar.setText("Scan dataset")
            radar.setObjectName("RadarCard")
            radar_layout.addWidget(radar)

        fair_layout.addWidget(self.dm_fair_score_label)
        fair_layout.addLayout(radar_layout)
        fair_box.setLayout(fair_layout)

        left.addWidget(info)
        left.addWidget(scan_box)
        left.addWidget(cards_box)
        left.addWidget(fair_box)
        left.addStretch()

        right = QVBoxLayout()
        right.setContentsMargins(8, 8, 8, 8)
        right.setSpacing(12)

        view_controls = QHBoxLayout()
        self.dm_view_selector = QComboBox()
        self.dm_view_selector.addItems([
            "Dataset Health",
            "FAIR Report",
            "Data Flow",
            "Export Summary"
        ])
        self.dm_view_selector.currentIndexChanged.connect(self.refresh_data_management_view)

        self.dm_export_pdf_button = QPushButton("Print / Export PDF")
        self.dm_export_pdf_button.clicked.connect(self.export_data_management_pdf)

        view_controls.addWidget(self.dm_view_selector)
        view_controls.addStretch()
        view_controls.addWidget(self.dm_export_pdf_button)

        self.dm_report_text = QTextEdit()
        self.dm_report_text.setReadOnly(True)
        self.dm_report_text.setMinimumHeight(720)
        self.dm_report_text.setPlainText("Scan a project or dataset root to generate the dashboard.")

        right.addLayout(view_controls)
        right.addWidget(self.dm_report_text)

        outer.addLayout(left, 2)
        outer.addLayout(right, 2)

        self.data_management_tab.setLayout(outer)
        self.dm_scan_summary = self.empty_data_management_summary()

    def browse_data_management_root(self):
        folder = QFileDialog.getExistingDirectory(self, "Select project or dataset root")
        if folder:
            self.dm_root_path.setText(folder)

    def refresh_data_management_dashboard(self):
        summary = getattr(self, "dm_scan_summary", self.empty_data_management_summary())
        fair = summary["fair_scores"]
        health = summary["health_scores"]

        root = summary.get("root", "")
        datatypes = ", ".join(sorted(summary["datatypes"].keys())) or "none"

        self.dm_summary_label.setText(
            f"Root: {root}\n"
            f"Dataset type: {summary.get('dataset_type', 'unknown')}\n"
            f"Subjects: {len(summary['subjects'])} | Sessions: {len(summary['sessions'])} | "
            f"Files: {len(summary['files'])} | Modalities: {datatypes}\n"
            f"Total size: {self.dm_format_bytes(summary.get('total_size_bytes', 0))}"
        )

        overall_fair = self.dm_average_score(fair)
        self.dm_health_card.setText(f"Health\n{health.get('Overall', 0)}%")
        self.dm_fair_card.setText(f"FAIR\n{overall_fair}%")
        self.dm_metadata_card.setText(f"Metadata\n{health.get('Metadata', 0)}%")
        self.dm_bids_card.setText(f"BIDS\n{health.get('BIDS', 0)}%")

        self.dm_fair_score_label.setText(
            f"Findable {fair.get('Findable', 0)}%    "
            f"Accessible {fair.get('Accessible', 0)}%    "
            f"Interoperable {fair.get('Interoperable', 0)}%    "
            f"Reusable {fair.get('Reusable', 0)}%"
        )

        self.dm_findable_radar.setPixmap(self.dm_make_radar_pixmap("Findable", summary["fair_subscores"].get("Findable", {})))
        self.dm_accessible_radar.setPixmap(self.dm_make_radar_pixmap("Accessible", summary["fair_subscores"].get("Accessible", {})))
        self.dm_interoperable_radar.setPixmap(self.dm_make_radar_pixmap("Interoperable", summary["fair_subscores"].get("Interoperable", {})))
        self.dm_reusable_radar.setPixmap(self.dm_make_radar_pixmap("Reusable", summary["fair_subscores"].get("Reusable", {})))

        self.refresh_data_management_view()

    def refresh_data_management_view(self):
        if not hasattr(self, "dm_report_text"):
            return

        selected = self.dm_view_selector.currentText()

        if selected == "Dataset Health":
            text = self.build_dataset_health_report()
        elif selected == "FAIR Report":
            text = self.build_fair_report()
        elif selected == "Data Flow":
            text = self.build_data_flow_report()
        elif selected == "Export Summary":
            text = self.build_data_management_export_summary()
        else:
            text = ""

        self.dm_report_text.setPlainText(text)
