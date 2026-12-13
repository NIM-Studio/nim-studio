"""Extracted beta methods; shared application state retained for compatibility."""
from nim_studio.core.compat import QDialog, Counter, Path, QApplication, QCheckBox, QComboBox, QFileDialog, QGridLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QProgressBar, QPushButton, QScrollArea, QSpinBox, QStandardItem, QStandardItemModel, QTableView, QTextEdit, QVBoxLayout, QWidget, Qt, blake3, datetime

from nim_studio.modules.duplicate_audit.evidence import audit_statistics
from nim_studio.modules.duplicate_audit.worker import AuditWorker
try:
    from PySide6.QtWidgets import QTreeWidget, QTreeWidgetItem
except ImportError:
    from PySide2.QtWidgets import QTreeWidget, QTreeWidgetItem


class DuplicateViewMixin:
    def build_duplicate_tab(self):
        outer = QVBoxLayout()

        main_area = QHBoxLayout()
        main_area.setSpacing(14)

        left_scroll = QScrollArea()
        left_scroll.setWidgetResizable(True)
        left_content = QWidget()
        layout = QVBoxLayout(left_content)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(14)

        intro = QLabel(
            "Duplicate Audit scans local folders for duplicate candidates. It can compare filenames, version-like copies, "
            "and exact file content using a local hash fingerprint. The scanner reads existing local files only. "
            "It does not upload data, does not connect to external services, and never intentionally downloads cloud files."
        )
        intro.setWordWrap(True)
        intro.setObjectName("HintLabel")

        path_box = QGroupBox("Audit path")
        path_layout = QGridLayout()
        path_layout.setContentsMargins(18, 12, 18, 18)
        path_layout.setHorizontalSpacing(12)
        path_layout.setVerticalSpacing(10)
        path_layout.setColumnMinimumWidth(0, 160)
        path_layout.setColumnStretch(1, 1)

        self.dup_path = QLineEdit()
        self.dup_path.setPlaceholderText("Choose a project folder, user folder, mounted drive, ISS path, or network share")
        self.dup_path.setMinimumHeight(34)

        self.dup_browse = QPushButton("Browse")
        self.dup_browse.setMinimumHeight(34)
        self.dup_browse.clicked.connect(self.browse_duplicate_path)

        self.dup_scan_scope = QComboBox()
        self.dup_scan_scope.addItems(["Standard recursive scan", "Deep system/storage scan"])
        self.dup_scan_scope.setMinimumHeight(34)
        self.dup_scan_scope.currentIndexChanged.connect(self.update_duplicate_scope_ui)

        self.dup_deep_scan_confirm = QCheckBox("I understand this may take a long time and should remain search-only")
        self.dup_deep_scan_confirm.setChecked(False)
        self.dup_deep_scan_confirm.setVisible(False)

        self.dup_scope_note = QLabel(
            "Recommended: start with project folders, Downloads, Documents, Desktop, or a specific ISS project root. Avoid scanning C:\\ unless Deep system/storage scan is enabled."
        )
        self.dup_scope_note.setWordWrap(True)
        self.dup_scope_note.setObjectName("HintLabel")

        path_layout.addWidget(QLabel("Folder"), 0, 0)
        path_layout.addWidget(self.dup_path, 0, 1)
        path_layout.addWidget(self.dup_browse, 0, 2)
        path_layout.addWidget(QLabel("Scan scope"), 1, 0)
        path_layout.addWidget(self.dup_scan_scope, 1, 1, 1, 2)
        path_layout.addWidget(self.dup_deep_scan_confirm, 2, 0, 1, 3)
        path_layout.addWidget(self.dup_scope_note, 3, 0, 1, 3)
        path_box.setLayout(path_layout)

        mode_box = QGroupBox("Duplicate detection modes")
        mode_layout = QVBoxLayout()
        mode_layout.setContentsMargins(18, 12, 18, 18)
        mode_layout.setSpacing(8)

        self.dup_same_name = QCheckBox("Same filename across different folders")
        self.dup_same_name.setChecked(True)
        same_name_note = QLabel("Fast metadata-only scan. Does not open file contents.")
        same_name_note.setWordWrap(True)
        same_name_note.setObjectName("HintLabel")

        self.dup_version_like = QCheckBox("Version-like files in the same folder")
        self.dup_version_like.setChecked(True)
        version_note = QLabel("Looks for names such as final, copy, old, backup, v2 in the same directory.")
        version_note.setWordWrap(True)
        version_note.setObjectName("HintLabel")

        self.dup_same_hash = QCheckBox("Exact same content fingerprint")
        self.dup_same_hash.setChecked(False)
        self.dup_same_hash.setToolTip("Enable to verify byte-identical copies. Filename matches alone never authorize quarantine.")
        hash_note = QLabel("Strongest evidence. Reads local file bytes, groups by size first, then hashes only same-size candidates. Works even when filenames differ.")
        hash_note.setWordWrap(True)
        hash_note.setObjectName("HintLabel")

        hash_options = QGridLayout()
        hash_options.setContentsMargins(28, 0, 0, 0)
        hash_options.setHorizontalSpacing(12)
        hash_options.setVerticalSpacing(8)

        self.dup_hash_algorithm = QComboBox()
        self.dup_hash_algorithm.setMinimumHeight(34)
        self.dup_hash_algorithm.addItems(["BLAKE3", "SHA256"])
        self.dup_hash_algorithm.setToolTip("BLAKE3 is recommended for fast large-storage scans. SHA256 is built into Python and always available.")

        self.dup_hash_status = QLabel()
        self.dup_hash_status.setWordWrap(True)
        self.dup_hash_status.setObjectName("HintLabel")
        if blake3 is None:
            self.dup_hash_status.setText("BLAKE3 package not detected. Install with: pip install blake3. You can use SHA256 immediately.")
        else:
            self.dup_hash_status.setText("BLAKE3 is available and recommended for exact-content duplicate scans.")

        hash_options.addWidget(QLabel("Hash algorithm"), 0, 0)
        hash_options.addWidget(self.dup_hash_algorithm, 0, 1)
        hash_options.addWidget(self.dup_hash_status, 1, 0, 1, 2)

        mode_layout.addWidget(self.dup_same_name)
        mode_layout.addWidget(same_name_note)
        mode_layout.addSpacing(4)
        mode_layout.addWidget(self.dup_version_like)
        mode_layout.addWidget(version_note)
        mode_layout.addSpacing(4)
        mode_layout.addWidget(self.dup_same_hash)
        mode_layout.addWidget(hash_note)
        mode_layout.addLayout(hash_options)
        mode_box.setLayout(mode_layout)

        safety_box = QGroupBox("Safety")
        safety_layout = QGridLayout()
        safety_layout.setContentsMargins(18, 12, 18, 18)
        safety_layout.setHorizontalSpacing(12)
        safety_layout.setVerticalSpacing(10)
        safety_layout.setColumnMinimumWidth(0, 260)
        safety_layout.setColumnStretch(1, 1)

        self.dup_exclude_hidden = QCheckBox("Ignore hidden folders and .nim_quarantine")
        self.dup_exclude_hidden.setChecked(True)

        self.dup_skip_system_folders = QCheckBox("Exclude system, application, cache, and environment folders")
        self.dup_skip_system_folders.setChecked(True)

        self.dup_skip_cloud_files = QCheckBox("Skip cloud-only/offline files to avoid OneDrive/SharePoint/iCloud downloads")
        self.dup_skip_cloud_files.setChecked(True)

        self.dup_skip_symlinks = QCheckBox("Skip symbolic links and shortcuts to avoid scanning linked external locations")
        self.dup_skip_symlinks.setChecked(True)

        self.dup_dry_run_only = QCheckBox("Search only / preview only; do not quarantine")
        self.dup_dry_run_only.setChecked(True)

        self.dup_max_file_mb = QSpinBox()
        self.dup_max_file_mb.setMinimum(1)
        self.dup_max_file_mb.setMaximum(100000)
        self.dup_max_file_mb.setValue(2000)
        self.dup_max_file_mb.setMinimumHeight(32)

        self.dup_use_custom_quarantine = QCheckBox("Use custom quarantine location")
        self.dup_use_custom_quarantine.setChecked(False)
        self.dup_use_custom_quarantine.stateChanged.connect(self.update_quarantine_location_ui)

        self.dup_quarantine_path = QLineEdit()
        self.dup_quarantine_path.setPlaceholderText("Default: <audit root>/.nim_quarantine")
        self.dup_quarantine_path.setMinimumHeight(32)

        self.dup_quarantine_browse = QPushButton("Browse quarantine")
        self.dup_quarantine_browse.setMinimumHeight(32)
        self.dup_quarantine_browse.clicked.connect(self.browse_quarantine_path)

        safety_layout.addWidget(self.dup_exclude_hidden, 0, 0, 1, 3)
        safety_layout.addWidget(self.dup_skip_system_folders, 1, 0, 1, 3)
        safety_layout.addWidget(self.dup_skip_cloud_files, 2, 0, 1, 3)
        safety_layout.addWidget(self.dup_skip_symlinks, 3, 0, 1, 3)
        safety_layout.addWidget(self.dup_dry_run_only, 4, 0, 1, 3)
        safety_layout.addWidget(QLabel("Max file size for content hashing, MB"), 5, 0)
        safety_layout.addWidget(self.dup_max_file_mb, 5, 1, 1, 2)
        safety_layout.addWidget(self.dup_use_custom_quarantine, 6, 0, 1, 3)
        safety_layout.addWidget(QLabel("Quarantine folder"), 7, 0)
        safety_layout.addWidget(self.dup_quarantine_path, 7, 1)
        safety_layout.addWidget(self.dup_quarantine_browse, 7, 2)
        safety_box.setLayout(safety_layout)
        self.update_quarantine_location_ui()

        owner_filter_box = QGroupBox("Optional owner filter")
        owner_filter_layout = QGridLayout()
        owner_filter_layout.setContentsMargins(18, 12, 18, 18)
        owner_filter_layout.setHorizontalSpacing(12)
        owner_filter_layout.setVerticalSpacing(8)
        owner_filter_layout.setColumnStretch(1, 1)

        self.dup_use_user_filter = QCheckBox("Filter duplicate audit by file owner")
        self.dup_use_user_filter.setChecked(False)
        self.dup_use_user_filter.stateChanged.connect(self.update_duplicate_owner_filter_ui)

        self.dup_discover_users_button = QPushButton("Discover owners")
        self.dup_discover_users_button.setMinimumHeight(30)
        self.dup_discover_users_button.clicked.connect(self.discover_duplicate_users)

        self.dup_owner_filter_combo = QComboBox()
        self.dup_owner_filter_combo.addItem("all discovered owners")
        self.dup_owner_filter_combo.setMinimumHeight(30)

        self.dup_user_filter_note = QLabel(
            "Optional workflow: tick owner filtering, discover owners from file metadata, then select an owner here. "
            "The duplicate audit will only include files owned by the selected owner. Owner discovery is metadata-only and does not hash file contents."
        )
        self.dup_user_filter_note.setWordWrap(True)
        self.dup_user_filter_note.setObjectName("HintLabel")

        self.dup_user_table = QTableView()
        self.dup_user_table.setMinimumHeight(120)
        self.dup_user_model = QStandardItemModel()
        self.dup_user_table.setModel(self.dup_user_model)

        owner_filter_layout.addWidget(self.dup_use_user_filter, 0, 0, 1, 3)
        owner_filter_layout.addWidget(self.dup_discover_users_button, 1, 0)
        owner_filter_layout.addWidget(QLabel("Audit owner filter"), 1, 1)
        owner_filter_layout.addWidget(self.dup_owner_filter_combo, 1, 2)
        owner_filter_layout.addWidget(self.dup_user_filter_note, 2, 0, 1, 3)
        owner_filter_layout.addWidget(self.dup_user_table, 3, 0, 1, 3)
        owner_filter_box.setLayout(owner_filter_layout)
        self.update_duplicate_owner_filter_ui()


        progress_box = QGroupBox("Scan progress")
        progress_layout = QGridLayout()
        progress_layout.setContentsMargins(18, 12, 18, 18)
        progress_layout.setHorizontalSpacing(12)
        progress_layout.setVerticalSpacing(8)

        self.dup_progress_stage = QLabel("Stage: idle")
        self.dup_progress_stage.setObjectName("HintLabel")

        self.dup_progress_bar = QProgressBar()
        self.dup_progress_bar.setRange(0, 100)
        self.dup_progress_bar.setValue(0)
        self.dup_progress_bar.setFormat("Progress: %p%")

        self.dup_progress_counts = QLabel(
            "Files seen: 0 | kept: 0 | candidates: 0 | hashed: 0 | duplicate groups: 0"
        )
        self.dup_progress_counts.setWordWrap(True)
        self.dup_progress_counts.setObjectName("HintLabel")

        self.dup_live_log = QTextEdit()
        self.dup_live_log.setReadOnly(True)
        self.dup_live_log.setMinimumHeight(80)
        self.dup_live_log.setMaximumHeight(110)
        self.dup_live_log.setPlaceholderText("Live scan log will appear here.")

        progress_layout.addWidget(self.dup_progress_stage, 0, 0, 1, 2)
        progress_layout.addWidget(self.dup_progress_bar, 1, 0, 1, 2)
        progress_layout.addWidget(self.dup_progress_counts, 2, 0, 1, 2)
        progress_layout.addWidget(self.dup_live_log, 3, 0, 1, 2)
        progress_box.setLayout(progress_layout)


        layout.addWidget(intro)
        layout.addWidget(path_box)
        guidance = QPushButton("Audit guidance & best practices")
        guidance.setCheckable(True)
        guidance.setToolTip("Show practical instructions for a safe, targeted audit.")
        guidance_text = QLabel(
            "Start with a project, dataset or backup directory rather than an entire drive. "
            "Filename matches and version-like names are not proof of duplicate content. "
            "Repeated BIDS metadata can be intentional. Enable exact hashing for verified copies; "
            "keep cloud placeholders and links excluded. Review provenance and retain an authoritative "
            "copy before quarantine. Search-only mode is recommended."
        )
        guidance_text.setWordWrap(True)
        guidance_text.setObjectName("HintLabel")
        guidance_text.hide()
        guidance.toggled.connect(guidance_text.setVisible)
        layout.addWidget(guidance)
        layout.addWidget(guidance_text)
        layout.addWidget(mode_box)
        layout.addWidget(safety_box)
        layout.addWidget(owner_filter_box)
        layout.addWidget(progress_box)
        layout.addStretch()
        left_scroll.setWidget(left_content)

        dashboard_box = QGroupBox("Duplicate dashboard")
        dashboard_layout = QVBoxLayout()
        dashboard_layout.setContentsMargins(18, 12, 18, 18)
        dashboard_layout.setSpacing(10)

        top_action_layout = QHBoxLayout()
        top_action_layout.setSpacing(6)

        self.dup_summary_label = QLabel("Audit summary: scan not yet run")
        self.dup_summary_label.setWordWrap(True)
        self.dup_summary_label.setObjectName("HintLabel")

        self.dup_clean_bar = QProgressBar()
        self.dup_clean_bar.setRange(0, 100)
        self.dup_clean_bar.setValue(0)
        self.dup_clean_bar.setFormat("Eligible files: %p%")

        self.dup_duplicate_bar = QProgressBar()
        self.dup_duplicate_bar.setRange(0, 100)
        self.dup_duplicate_bar.setValue(0)
        self.dup_duplicate_bar.setFormat("Confirmed redundant copies: %p%")

        self.dup_type_summary = QTextEdit()
        self.dup_type_summary.setReadOnly(True)
        self.dup_type_summary.setMinimumHeight(60)
        self.dup_type_summary.setMaximumHeight(80)
        self.dup_type_summary.setPlaceholderText("Duplicate type counts will appear here after scanning.")

        self.dup_scan_button = QPushButton("Scan")
        self.dup_cancel_button = QPushButton("Cancel scan")
        self.dup_cancel_button.setEnabled(False)
        self.dup_cancel_button.clicked.connect(self.cancel_duplicate_scan)
        self.dup_quarantine_button = QPushButton("Quarantine Selected")
        self.dup_undo_button = QPushButton("Undo")
        self.dup_export_csv_button = QPushButton("Export CSV")
        self.dup_export_reports_button = QPushButton("Export Audit Package")
        self.dup_manifest_button = QPushButton("Export Quarantine Manifest")
        self.dup_preview_quarantine_button = QPushButton("Preview Quarantine")

        self.dup_scan_button.setStyleSheet("background-color: #2E8B57; color: white; padding: 3px 6px; font-size: 11px; font-weight: bold;")
        self.dup_quarantine_button.setStyleSheet("background-color: #C73535; color: white; padding: 3px 6px; font-size: 11px; font-weight: bold;")

        self.dup_scan_button.clicked.connect(self.scan_duplicates)
        self.dup_quarantine_button.clicked.connect(self.quarantine_duplicates)
        self.dup_undo_button.clicked.connect(self.undo_last_quarantine)
        self.dup_export_csv_button.clicked.connect(self.export_duplicate_csv)
        self.dup_export_reports_button.clicked.connect(self.export_duplicate_reports)
        self.dup_manifest_button.clicked.connect(self.export_quarantine_manifest)
        self.dup_preview_quarantine_button.clicked.connect(self.preview_quarantine_manifest)

        for button in [
            self.dup_scan_button,
            self.dup_cancel_button,
            self.dup_undo_button,
            self.dup_export_csv_button,
        ]:
            button.setMinimumHeight(28)
            button.setMaximumHeight(36)
            if button not in [self.dup_scan_button, self.dup_quarantine_button]:
                button.setStyleSheet("padding: 3px 6px; font-size: 11px;")
            top_action_layout.addWidget(button)

        dashboard_layout.addLayout(top_action_layout)
        dashboard_layout.addWidget(self.dup_summary_label)
        dashboard_layout.addWidget(self.dup_clean_bar)
        dashboard_layout.addWidget(self.dup_duplicate_bar)
        dashboard_layout.addWidget(self.dup_type_summary)
        dashboard_layout.addStretch()
        dashboard_box.setLayout(dashboard_layout)
        dashboard_box.setMaximumWidth(520)
        dashboard_box.setMinimumWidth(420)
        dashboard_box.setMinimumWidth(360)

        main_area.addWidget(left_scroll, 3)
        main_area.addWidget(dashboard_box, 1)

        table_box = QGroupBox("Duplicate audit report")
        table_layout = QVBoxLayout()
        table_layout.setContentsMargins(18, 12, 18, 18)
        filter_layout = QGridLayout()
        filter_layout.setHorizontalSpacing(8)
        filter_layout.setVerticalSpacing(8)

        self.dup_filter_min_mb = QLineEdit()
        self.dup_filter_min_mb.setPlaceholderText("minimum size in MB")
        self.dup_filter_date = QLineEdit()
        self.dup_filter_date.setPlaceholderText("modified after YYYY-MM-DD")
        self.dup_filter_reason = QComboBox()
        self.dup_filter_reason.addItems(["all reasons", "confirmed exact", "potential only", "same filename across folders", "version-like duplicate in same folder"])
        self.dup_filter_search = QLineEdit()
        self.dup_filter_search.setPlaceholderText("Search file path, owner or group")
        self.dup_filter_search.textChanged.connect(self.apply_duplicate_filters)
        filter_layout.addWidget(QLabel("Search"), 3, 0)
        filter_layout.addWidget(self.dup_filter_search, 3, 1, 1, 5)
        self.dup_expand_button = QPushButton("Expand results")
        self.dup_expand_button.clicked.connect(self.expand_duplicate_results)
        filter_layout.addWidget(self.dup_expand_button, 3, 6, 1, 2)

        self.dup_sort_field = QComboBox()
        self.dup_sort_field.addItems(["none", "size_mb", "size_gb", "modified"])

        self.dup_sort_order = QComboBox()
        self.dup_sort_order.addItems(["descending", "ascending"])

        self.dup_apply_filter_button = QPushButton("Apply")
        self.dup_clear_filter_button = QPushButton("Clear filters")
        self.dup_apply_sort_button = QPushButton("Sort")
        self.dup_select_all_button = QPushButton("Select all")
        self.dup_clear_selection_button = QPushButton("Clear all")
        self.dup_select_older_button = QPushButton("Select older")
        self.dup_clear_older_button = QPushButton("Clear older")
        self.dup_select_newer_button = QPushButton("Select newer")
        self.dup_clear_newer_button = QPushButton("Clear newer")
        self.dup_selection_rule = QComboBox()
        self.dup_selection_rule.addItems([
            "select older",
            "select newer",
            "select shorter path",
            "select longer path"
        ])

        self.dup_apply_selection_rule_button = QPushButton("Apply selection rule")

        self.dup_apply_filter_button.clicked.connect(self.apply_duplicate_filters)
        self.dup_clear_filter_button.clicked.connect(self.clear_duplicate_filters)
        self.dup_apply_sort_button.clicked.connect(self.apply_duplicate_sorting)
        self.dup_select_all_button.clicked.connect(self.select_all_duplicate_rows)
        self.dup_clear_selection_button.clicked.connect(self.clear_all_duplicate_rows)
        self.dup_select_older_button.clicked.connect(self.select_older_duplicate_column)
        self.dup_clear_older_button.clicked.connect(self.clear_older_duplicate_column)
        self.dup_select_newer_button.clicked.connect(self.select_newer_duplicate_column)
        self.dup_clear_newer_button.clicked.connect(self.clear_newer_duplicate_column)
        self.dup_apply_selection_rule_button.clicked.connect(self.apply_duplicate_selection_rule)

        compact_buttons = [
            self.dup_apply_filter_button,
            self.dup_clear_filter_button,
            self.dup_apply_sort_button,
            self.dup_select_all_button,
            self.dup_clear_selection_button,
            self.dup_select_older_button,
            self.dup_clear_older_button,
            self.dup_select_newer_button,
            self.dup_clear_newer_button,
            self.dup_apply_selection_rule_button,
        ]
        for button in compact_buttons:
            button.setMinimumHeight(28)
            button.setMaximumHeight(34)

        filter_layout.addWidget(QLabel("Min MB"), 0, 0)
        filter_layout.addWidget(self.dup_filter_min_mb, 0, 1)
        filter_layout.addWidget(QLabel("After"), 0, 2)
        filter_layout.addWidget(self.dup_filter_date, 0, 3)
        filter_layout.addWidget(QLabel("Reason"), 0, 4)
        filter_layout.addWidget(self.dup_filter_reason, 0, 5)
        filter_layout.addWidget(self.dup_apply_filter_button, 0, 6)
        filter_layout.addWidget(self.dup_clear_filter_button, 0, 7)

        filter_layout.addWidget(QLabel("Sort by"), 1, 0)
        filter_layout.addWidget(self.dup_sort_field, 1, 1)
        filter_layout.addWidget(QLabel("Order"), 1, 2)
        filter_layout.addWidget(self.dup_sort_order, 1, 3)
        filter_layout.addWidget(self.dup_apply_sort_button, 1, 4)
        filter_layout.addWidget(self.dup_select_all_button, 1, 5)
        filter_layout.addWidget(self.dup_clear_selection_button, 1, 6)
        filter_layout.addWidget(self.dup_select_older_button, 2, 0)
        filter_layout.addWidget(self.dup_clear_older_button, 2, 1)
        filter_layout.addWidget(self.dup_select_newer_button, 2, 2)
        filter_layout.addWidget(self.dup_clear_newer_button, 2, 3)
        filter_layout.addWidget(QLabel("Selection rule"), 2, 4)
        filter_layout.addWidget(self.dup_selection_rule, 2, 5)
        filter_layout.addWidget(self.dup_apply_selection_rule_button, 2, 6, 1, 2)

        self.dup_table = QTableView()
        self.dup_table.setMinimumHeight(280)
        self.dup_model = QStandardItemModel()
        self.dup_table.setModel(self.dup_model)
        self.dup_model.itemChanged.connect(self.remember_duplicate_selection)
        self.dup_table.horizontalHeader().sectionClicked.connect(self.toggle_duplicate_column)
        self.dup_report = QTextEdit()
        self.dup_report.setReadOnly(True)
        self.dup_report.setVisible(False)
        self.dup_candidates = []
        self.filtered_dup_candidates = []
        self.dup_selected_paths = set()

        self.dup_filter_note = QLabel(
            "No files are selected by default. Only verified redundant copies are selectable; the reference is protected. Potential matches are review-only. Filters preserve selections; exports include selected files even if hidden."
        )
        self.dup_filter_note.setWordWrap(True)
        self.dup_filter_note.setObjectName("HintLabel")

        # dup_report_action_bar_added_marker
        report_action_layout = QHBoxLayout()
        report_action_layout.setSpacing(8)

        self.dup_selection_summary_label = QLabel("Selected: 0 file(s), 0.000 GB")
        self.dup_selection_summary_label.setObjectName("HintLabel")
        self.dup_selection_summary_label.setWordWrap(True)

        report_action_layout.addWidget(self.dup_selection_summary_label)
        report_action_layout.addStretch()
        report_action_layout.addWidget(self.dup_export_reports_button)
        report_action_layout.addWidget(self.dup_manifest_button)
        report_action_layout.addWidget(self.dup_preview_quarantine_button)
        report_action_layout.addWidget(self.dup_quarantine_button)

        table_layout.addLayout(filter_layout)
        table_layout.addWidget(self.dup_filter_note)
        table_layout.addLayout(report_action_layout)
        table_layout.addWidget(self.dup_table)
        table_box.setLayout(table_layout)

        outer.addLayout(main_area)
        outer.addWidget(table_box)
        self.duplicate_tab.setLayout(outer)

    def update_quarantine_location_ui(self):
        enabled = hasattr(self, "dup_use_custom_quarantine") and self.dup_use_custom_quarantine.isChecked()

        if hasattr(self, "dup_quarantine_path"):
            self.dup_quarantine_path.setEnabled(enabled)
            if enabled:
                self.dup_quarantine_path.setPlaceholderText("Select custom quarantine folder")
            else:
                self.dup_quarantine_path.setPlaceholderText("Default: <audit root>/.nim_quarantine")

        if hasattr(self, "dup_quarantine_browse"):
            self.dup_quarantine_browse.setEnabled(enabled)

    def update_duplicate_scope_ui(self):
        if not hasattr(self, "dup_scan_scope"):
            return
        deep_scan = self.dup_scan_scope.currentText() == "Deep system/storage scan"
        if hasattr(self, "dup_deep_scan_confirm"):
            self.dup_deep_scan_confirm.setVisible(deep_scan)
        if hasattr(self, "dup_scope_note"):
            if deep_scan:
                self.dup_scope_note.setText(
                    "Deep scan is intended for whole drives or large storage roots. System/cache exclusions, cloud-placeholder skipping, symlink skipping, and search-only mode are strongly recommended."
                )
            else:
                self.dup_scope_note.setText(
                    "Recommended: start with project folders, Downloads, Documents, Desktop, or a specific ISS project root. Avoid scanning C:\\ unless Deep system/storage scan is enabled."
                )

    def browse_duplicate_path(self):
        folder = QFileDialog.getExistingDirectory(self, "Select folder to audit")
        if folder:
            self.dup_path.setText(folder)

    def browse_quarantine_path(self):
        folder = QFileDialog.getExistingDirectory(self, "Select quarantine location")
        if folder:
            self.dup_quarantine_path.setText(folder)

    def is_drive_root(self, path):
        try:
            resolved = Path(path).resolve()
            anchor = resolved.anchor
            return str(resolved) == anchor.rstrip("\\/") or str(resolved) == anchor
        except Exception:
            return False

    def scan_duplicates(self):
        if getattr(self, "dup_worker", None) is not None and self.dup_worker.isRunning():
            return
        try:
            if not self.dup_path.text().strip():
                raise ValueError("Choose an audit folder first.")
            root = Path(self.dup_path.text().strip()).expanduser().resolve()
            if not root.exists() or not root.is_dir():
                raise ValueError("Please provide a valid folder path.")

            deep_scan = hasattr(self, "dup_scan_scope") and self.dup_scan_scope.currentText() == "Deep system/storage scan"
            if self.is_drive_root(root) and not deep_scan:
                QMessageBox.warning(
                    self,
                    "Whole-drive scan blocked",
                    "You selected a whole drive/root. To prevent freezing, select Deep system/storage scan and confirm the warning, or choose a smaller folder such as Downloads, Documents, Desktop, or a project root."
                )
                return

            if deep_scan:
                if not self.dup_deep_scan_confirm.isChecked():
                    QMessageBox.warning(
                        self,
                        "Deep scan confirmation required",
                        "Deep system/storage scan can take a long time. Please tick the confirmation checkbox before starting."
                    )
                    return
                self.dup_dry_run_only.setChecked(True)

            if self.dup_same_hash.isChecked():
                algorithm = self.get_duplicate_hash_algorithm()
                if algorithm == "BLAKE3" and blake3 is None:
                    raise ImportError(
                        "BLAKE3 is selected but the optional 'blake3' Python package is not installed."
                        "Install it in the same Python environment that runs NIM Studio with:"
                        "pip install blake3"
                        "Or select SHA256 for a standard-library hash scan."
                    )

                reply = QMessageBox.warning(
                    self,
                    "Hash scan reads local file contents",
                    f"The content/hash scan must open existing local files to compute {algorithm} fingerprints."


                    "It never downloads files intentionally. To avoid cloud-file hydration, keep cloud-placeholder skipping enabled "
                    "and scan only locally available folders."

                    "Continue with hash scanning?",
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No
                )
                if reply != QMessageBox.Yes:
                    return

            settings = {name: getattr(self, name).isChecked() for name in (
                "dup_same_name", "dup_version_like", "dup_same_hash",
                "dup_exclude_hidden", "dup_skip_system_folders", "dup_skip_cloud_files",
                "dup_skip_symlinks", "dup_use_user_filter",
            )}
            if not any(settings[name] for name in ("dup_same_name", "dup_version_like", "dup_same_hash")):
                raise ValueError("Select at least one detection mode.")
            self.dup_scan_diagnostics = {}
            self.dup_selected_paths = set()
            self.dup_candidates = []
            self.populate_duplicate_table([])
            self.dup_summary_label.setText("Scan in progress")
            self.dup_worker = AuditWorker(root, settings, self.get_selected_duplicate_users(),
                                          self.get_duplicate_hash_algorithm(), self.dup_max_file_mb.value(), self)
            self.dup_worker.progress.connect(self.on_duplicate_worker_progress)
            self.dup_worker.log.connect(self.append_duplicate_log)
            self.dup_worker.completed.connect(self.finish_duplicate_scan)
            self.dup_worker.failed.connect(self.fail_duplicate_scan)
            self.dup_worker.cancelled.connect(self.cancelled_duplicate_scan)
            self.dup_worker.finished.connect(self.reset_duplicate_scan_controls)
            self.dup_scan_button.setEnabled(False)
            self.dup_cancel_button.setEnabled(True)
            self.dup_quarantine_button.setEnabled(False)
            self.dup_worker.start()
        except Exception as e:
            QMessageBox.critical(self, "Duplicate scan error", str(e))

    def on_duplicate_worker_progress(self, values):
        self.update_duplicate_progress(**values)

    def cancel_duplicate_scan(self):
        if getattr(self, "dup_worker", None):
            self.dup_worker.requestInterruption()

    def finish_duplicate_scan(self, result):
        root, files, candidates, diagnostics = result
        self.dup_scan_diagnostics = diagnostics
        self.dup_audit_root = root
        self.dup_audit_files = files
        self.dup_candidates = self.assign_duplicate_recommendations(candidates)
        self.update_duplicate_summary(files, self.dup_candidates)
        self.dup_report.setPlainText(self.format_duplicate_report(root, files, self.dup_candidates))
        self.update_duplicate_progress(stage="Complete", progress=100)

    def fail_duplicate_scan(self, error):
        self.dup_summary_label.setText("Scan failed; no results available.")
        QMessageBox.critical(self, "Duplicate scan error", error)

    def cancelled_duplicate_scan(self):
        self.dup_summary_label.setText("Scan cancelled; no partial results retained.")
        self.update_duplicate_progress(stage="Cancelled", progress=0)

    def reset_duplicate_scan_controls(self):
        self.dup_scan_button.setEnabled(True)
        self.dup_cancel_button.setEnabled(False)
        self.dup_quarantine_button.setEnabled(True)

    def populate_duplicate_table(self, candidates):
        if not hasattr(self, "dup_model"):
            return

        columns = [
            "Older",
            "Newer",
            "older_path",
            "newer_path",
            "recommended_action",
            "owner",
            "reason",
            "group",
            "size_mb",
            "size_gb",
            "modified",
            "hash",
        ]
        self.dup_model.blockSignals(True)
        self.dup_model.clear()
        self.dup_model.setHorizontalHeaderLabels(columns)

        for item in candidates:
            path = Path(item.get("path", ""))
            older_path = Path(item.get("older_path", path))
            newer_path = Path(item.get("newer_path", item.get("reference_path", path)))

            try:
                stat = path.stat()
                size_mb = f"{stat.st_size / (1024 ** 2):.2f}"
                size_gb = f"{stat.st_size / (1024 ** 3):.4f}"
                modified = datetime.fromtimestamp(stat.st_mtime).isoformat(timespec="seconds")
            except Exception:
                size_mb = ""
                size_gb = ""
                modified = ""

            older_check = QStandardItem()
            older_check.setCheckable(bool(item.get("content_hash")) and older_path == path)
            older_check.setEditable(False)
            older_check.setCheckState(Qt.Checked if str(older_path) in self.dup_selected_paths and older_check.isCheckable() else Qt.Unchecked)

            newer_check = QStandardItem()
            newer_check.setCheckable(bool(item.get("content_hash")) and newer_path == path)
            newer_check.setEditable(False)
            newer_check.setCheckState(Qt.Checked if str(newer_path) in self.dup_selected_paths and newer_check.isCheckable() else Qt.Unchecked)

            row_items = [
                older_check,
                newer_check,
                QStandardItem(str(older_path)),
                QStandardItem(str(newer_path)),
                QStandardItem(item.get("recommended_action", "REVIEW")),
                QStandardItem(item.get("owner_username", "")),
                QStandardItem(item.get("reason", "")),
                QStandardItem(str(item.get("group", ""))),
                QStandardItem(size_mb),
                QStandardItem(size_gb),
                QStandardItem(modified),
                QStandardItem(item.get("content_hash", "")),
            ]
            self.dup_model.appendRow(row_items)

        self.dup_model.blockSignals(False)
        self.update_duplicate_selection_summary()

        if hasattr(self, "dup_table"):
            self.dup_table.resizeColumnsToContents()

    def refresh_duplicate_column_headers(self):
        if not hasattr(self, "dup_model"):
            return
        for col, label in [(0, "Older"), (1, "Newer")]:
            total = self.dup_model.rowCount()
            if total == 0:
                marker = "☐"
            else:
                checked = 0
                for row in range(total):
                    item = self.dup_model.item(row, col)
                    if item is not None and item.checkState() == Qt.Checked:
                        checked += 1
                if checked == total:
                    marker = "☑"
                elif checked == 0:
                    marker = "☐"
                else:
                    marker = "◩"
            self.dup_model.setHeaderData(col, Qt.Horizontal, f"{marker} {label}")

    def toggle_duplicate_column(self, col):
        if not hasattr(self, "dup_model") or col not in [0, 1]:
            return
        total = self.dup_model.rowCount()
        if total == 0:
            return
        checked = 0
        for row in range(total):
            item = self.dup_model.item(row, col)
            if item is not None and item.checkState() == Qt.Checked:
                checked += 1
        new_state = Qt.Unchecked if checked == total else Qt.Checked
        for row in range(total):
            item = self.dup_model.item(row, col)
            if item is not None and item.isCheckable():
                item.setCheckState(new_state)
        self.refresh_duplicate_column_headers()

    def update_duplicate_summary(self, files, candidates):
        stats = audit_statistics(files, candidates)
        self.dup_scan_diagnostics.update(stats)
        total_files = len(files)
        duplicate_count = stats["redundant_copies"]
        duplicate_percent = round(100 * duplicate_count / max(1, total_files), 2)
        eligible_percent = round(100 * total_files / max(1, self.dup_scan_diagnostics.get("files_seen", total_files)), 2)

        reason_counts = Counter()
        for item in candidates:
            for reason in item.get("reason", "unknown").split("; "):
                reason_counts[reason] += 1

        reason_text = chr(10).join([f"{reason}: {count}" for reason, count in reason_counts.items()]) or "none"

        if hasattr(self, "dup_summary_label"):
            self.dup_summary_label.setText(
                f"Eligible files: {total_files} | Exact groups: {stats['exact_groups']} | Files in exact groups: {stats['exact_group_files']} | Redundant copies: {duplicate_count} | Potential candidates: {stats['potential_candidates']} | Potential savings: {stats['potential_savings_bytes'] / 1024**3:.3f} GiB"
            )

        if hasattr(self, "dup_clean_bar"):
            self.dup_clean_bar.setValue(int(eligible_percent))

        if hasattr(self, "dup_duplicate_bar"):
            self.dup_duplicate_bar.setValue(int(duplicate_percent))

        if hasattr(self, "dup_type_summary"):
            self.dup_type_summary.setPlainText(
                reason_text + "\n" + f"Hashed: {self.dup_scan_diagnostics.get('candidate_files_hashed', 0)} | "
                f"Hash errors: {self.dup_scan_diagnostics.get('hash_errors', 0) + self.dup_scan_diagnostics.get('permission_hash_errors', 0)} | "
                f"Over size limit: {self.dup_scan_diagnostics.get('skipped_large_for_hash', 0)} | "
                f"Empty excluded: {self.dup_scan_diagnostics.get('skipped_empty_for_hash', 0)} | "
                f"Aliases excluded: {self.dup_scan_diagnostics.get('skipped_aliases_for_hash', 0)}"
            )

        self.filtered_dup_candidates = list(candidates)
        if hasattr(self, "populate_duplicate_table"):
            self.populate_duplicate_table(self.filtered_dup_candidates)

    def get_filtered_duplicate_candidates(self):
        candidates = list(getattr(self, "dup_candidates", []))

        if hasattr(self, "dup_filter_min_mb"):
            min_text = self.dup_filter_min_mb.text().strip()
            if min_text:
                try:
                    min_mb = float(min_text.replace(",", "."))
                    filtered = []
                    for item in candidates:
                        try:
                            size_mb = Path(item.get("path", "")).stat().st_size / (1024 ** 2)
                            if size_mb >= min_mb:
                                filtered.append(item)
                        except Exception:
                            pass
                    candidates = filtered
                except ValueError:
                    QMessageBox.warning(self, "Invalid size filter", "Minimum size must be a number in MB.")

        if hasattr(self, "dup_filter_date"):
            date_text = self.dup_filter_date.text().strip()
            if date_text:
                try:
                    cutoff = datetime.fromisoformat(date_text).timestamp()
                    candidates = [
                        item for item in candidates
                        if Path(item.get("path", "")).exists()
                        and Path(item.get("path", "")).stat().st_mtime >= cutoff
                    ]
                except ValueError:
                    QMessageBox.warning(self, "Invalid date filter", "Date must use YYYY-MM-DD format.")

        if hasattr(self, "dup_filter_reason"):
            reason = self.dup_filter_reason.currentText()
            if reason and reason != "all reasons":
                if reason == "confirmed exact":
                    candidates = [item for item in candidates if item.get("content_hash")]
                elif reason == "potential only":
                    candidates = [item for item in candidates if not item.get("content_hash")]
                else:
                    candidates = [item for item in candidates if reason in item.get("reason", "")]
        query = self.dup_filter_search.text().strip().casefold()
        if query:
            candidates = [item for item in candidates if query in " ".join(
                str(item.get(k, "")) for k in ("path", "reference_path", "owner_username", "group")
            ).casefold()]

        return candidates

    def apply_duplicate_filters(self):
        filtered = self.get_filtered_duplicate_candidates()
        self.filtered_dup_candidates = list(filtered)
        self.populate_duplicate_table(self.filtered_dup_candidates)
    def clear_duplicate_filters(self):
        self.dup_filter_search.clear()
        if hasattr(self, "dup_filter_min_mb"):
            self.dup_filter_min_mb.clear()
        if hasattr(self, "dup_filter_date"):
            self.dup_filter_date.clear()
        if hasattr(self, "dup_filter_reason"):
            self.dup_filter_reason.setCurrentIndex(0)
        self.filtered_dup_candidates = list(getattr(self, "dup_candidates", []))
        self.populate_duplicate_table(self.filtered_dup_candidates)

    def apply_duplicate_sorting(self):
        if not hasattr(self, "dup_sort_field"):
            return

        field = self.dup_sort_field.currentText()
        if field == "none":
            return

        reverse = True
        if hasattr(self, "dup_sort_order"):
            reverse = self.dup_sort_order.currentText() == "descending"

        def sort_value(item):
            path = Path(item.get("path", ""))
            try:
                stat = path.stat()
                if field == "modified":
                    return stat.st_mtime
                if field == "size_mb":
                    return stat.st_size / (1024 ** 2)
                if field == "size_gb":
                    return stat.st_size / (1024 ** 3)
            except Exception:
                return -1
            return -1

        self.filtered_dup_candidates = sorted(
            list(getattr(self, "filtered_dup_candidates", [])),
            key=sort_value,
            reverse=reverse
        )
        self.populate_duplicate_table(self.filtered_dup_candidates)

    def set_duplicate_row_checks(self, checked):
        self.set_duplicate_column_checks([0, 1], checked)

    def set_duplicate_column_checks(self, columns, checked):
        if not hasattr(self, "dup_model"):
            return
        state = Qt.Checked if checked else Qt.Unchecked
        for row in range(self.dup_model.rowCount()):
            for col in columns:
                item = self.dup_model.item(row, col)
                if item is not None and item.isCheckable():
                    item.setCheckState(state)
        self.refresh_duplicate_column_headers()

    def select_all_duplicate_rows(self):
        self.set_duplicate_row_checks(True)

    def clear_all_duplicate_rows(self):
        self.set_duplicate_row_checks(False)

    def select_older_duplicate_column(self):
        self.set_duplicate_column_checks([0], True)

    def clear_older_duplicate_column(self):
        self.set_duplicate_column_checks([0], False)

    def select_newer_duplicate_column(self):
        self.set_duplicate_column_checks([1], True)

    def clear_newer_duplicate_column(self):
        self.set_duplicate_column_checks([1], False)

    def apply_duplicate_selection_rule(self):
        if not hasattr(self, "dup_model") or not hasattr(self, "dup_selection_rule"):
            return

        rule = self.dup_selection_rule.currentText()

        for row in range(self.dup_model.rowCount()):
            older_item = self.dup_model.item(row, 0)
            newer_item = self.dup_model.item(row, 1)
            older_path_item = self.dup_model.item(row, 2)
            newer_path_item = self.dup_model.item(row, 3)

            if older_item is None or newer_item is None or older_path_item is None or newer_path_item is None:
                continue

            older_path = older_path_item.text()
            newer_path = newer_path_item.text()

            older_item.setCheckState(Qt.Unchecked)
            newer_item.setCheckState(Qt.Unchecked)

            if rule == "select older":
                older_item.setCheckState(Qt.Checked if older_item.isCheckable() else Qt.Unchecked)
            elif rule == "select newer":
                newer_item.setCheckState(Qt.Checked if newer_item.isCheckable() else Qt.Unchecked)
            elif rule == "select shorter path":
                if len(older_path) <= len(newer_path):
                    older_item.setCheckState(Qt.Checked if older_item.isCheckable() else Qt.Unchecked)
                else:
                    newer_item.setCheckState(Qt.Checked if newer_item.isCheckable() else Qt.Unchecked)
            elif rule == "select longer path":
                if len(older_path) >= len(newer_path):
                    older_item.setCheckState(Qt.Checked if older_item.isCheckable() else Qt.Unchecked)
                else:
                    newer_item.setCheckState(Qt.Checked if newer_item.isCheckable() else Qt.Unchecked)

        self.refresh_duplicate_column_headers()
        self.update_duplicate_selection_summary()

    def update_duplicate_owner_filter_ui(self):
        enabled = (
            hasattr(self, "dup_use_user_filter")
            and self.dup_use_user_filter.isChecked()
        )

        for widget_name in [
            "dup_discover_users_button",
            "dup_owner_filter_combo",
            "dup_user_table",
        ]:
            if hasattr(self, widget_name):
                getattr(self, widget_name).setEnabled(enabled)

        if hasattr(self, "dup_user_filter_note"):
            if enabled:
                self.dup_user_filter_note.setText(
                    "Owner filter enabled. Click Discover owners, review the detected owners, "
                    "then choose one owner in the audit filter dropdown before scanning."
                )
            else:
                self.dup_user_filter_note.setText(
                    "Owner filter disabled. The duplicate audit will scan all files within the selected root, "
                    "subject to the safety filters above."
                )

    def update_duplicate_user_filter_ui(self):
        self.update_duplicate_owner_filter_ui()

    def populate_duplicate_owner_filter_combo(self, records):
        if not hasattr(self, "dup_owner_filter_combo"):
            return

        current_data = self.dup_owner_filter_combo.currentData()
        self.dup_owner_filter_combo.clear()
        self.dup_owner_filter_combo.addItem("all discovered owners", "")

        for record in records:
            owner = record.get("owner_username", "UNKNOWN")
            size_gb = record.get("total_bytes", 0) / (1024 ** 3)
            files = record.get("file_count", 0)
            self.dup_owner_filter_combo.addItem(
                f"{owner}  |  {files} files  |  {size_gb:.3f} GB",
                owner
            )

        if current_data:
            for idx in range(self.dup_owner_filter_combo.count()):
                if self.dup_owner_filter_combo.itemData(idx) == current_data:
                    self.dup_owner_filter_combo.setCurrentIndex(idx)
                    break

    def populate_duplicate_user_table(self, records):
        if not hasattr(self, "dup_user_model"):
            return

        self.dup_user_model.clear()
        self.dup_user_model.setHorizontalHeaderLabels([
            "owner_username", "files", "size_gb", "oldest_modified", "newest_modified", "owner_source"
        ])

        for record in records:
            oldest = ""
            newest = ""
            try:
                if record.get("oldest_modified") is not None:
                    oldest = datetime.fromtimestamp(record["oldest_modified"]).isoformat(timespec="seconds")
                if record.get("newest_modified"):
                    newest = datetime.fromtimestamp(record["newest_modified"]).isoformat(timespec="seconds")
            except Exception:
                pass

            row = [
                QStandardItem(record.get("owner_username", "")),
                QStandardItem(str(record.get("file_count", 0))),
                QStandardItem(f"{record.get('total_bytes', 0) / (1024 ** 3):.3f}"),
                QStandardItem(oldest),
                QStandardItem(newest),
                QStandardItem(record.get("owner_resolution_method", "")),
            ]
            self.dup_user_model.appendRow(row)

        if hasattr(self, "dup_user_table"):
            self.dup_user_table.resizeColumnsToContents()

    def get_selected_duplicate_users(self):
        users = set()

        if not (
            hasattr(self, "dup_use_user_filter")
            and self.dup_use_user_filter.isChecked()
            and hasattr(self, "dup_owner_filter_combo")
        ):
            return users

        owner = self.dup_owner_filter_combo.currentData()
        if owner:
            users.add(owner)

        return users

    def assign_duplicate_recommendations(self, candidates):
        normalized = []
        for idx, item in enumerate(candidates, start=1):
            item.setdefault("duplicate_group_id", item.get("group", idx))
            item.setdefault("recommended_action", "REVIEW")
            item.setdefault("keep_file", item.get("reference_path", item.get("newer_path", "")))
            item.setdefault("candidate_file", item.get("path", item.get("older_path", "")))
            item.setdefault("owner_username", self.get_file_owner_username(Path(item.get("path", ""))) if item.get("path") else "")
            normalized.append(item)
        return normalized

    def update_duplicate_progress(
        self,
        stage=None,
        files_seen=None,
        files_kept=None,
        candidate_files=None,
        hashed_files=None,
        duplicate_groups=None,
        progress=None
    ):
        if stage is not None and hasattr(self, "dup_progress_stage"):
            self.dup_progress_stage.setText(f"Stage: {stage}")

        if progress is not None and hasattr(self, "dup_progress_bar"):
            self.dup_progress_bar.setValue(max(0, min(100, int(progress))))

        diag = getattr(self, "dup_scan_diagnostics", {})
        if files_seen is not None:
            diag["files_seen"] = files_seen
        if files_kept is not None:
            diag["files_kept"] = files_kept
        if candidate_files is not None:
            diag["total_candidate_files"] = candidate_files
        if hashed_files is not None:
            diag["candidate_files_hashed"] = hashed_files
        if duplicate_groups is not None:
            diag["live_duplicate_groups"] = duplicate_groups
        self.dup_scan_diagnostics = diag

        if hasattr(self, "dup_progress_counts"):
            self.dup_progress_counts.setText(
                f"Files seen: {diag.get('files_seen', 0)} | "
                f"kept: {diag.get('files_kept', 0)} | "
                f"candidates: {diag.get('total_candidate_files', 0)} | "
                f"hashed: {diag.get('candidate_files_hashed', 0)} | "
                f"duplicate groups: {diag.get('live_duplicate_groups', diag.get('exact_duplicate_groups', 0))}"
            )



    def append_duplicate_log(self, message):
        if not hasattr(self, "dup_live_log"):
            return
        stamp = datetime.now().strftime("%H:%M:%S")
        self.dup_live_log.append(f"{stamp}  {message}")


    def remember_duplicate_selection(self, item):
        if item.column() not in (0, 1) or not item.isCheckable():
            return
        path = self.dup_model.item(item.row(), item.column() + 2).text()
        if item.checkState() == Qt.Checked:
            self.dup_selected_paths.add(path)
        else:
            self.dup_selected_paths.discard(path)
        self.update_duplicate_selection_summary()

    def expand_duplicate_results(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Duplicate Audit — expanded results")
        dialog.resize(1200, 750)
        layout = QVBoxLayout(dialog)
        note = QLabel("Shared results and selections. Select verified redundant copies only.")
        layout.addWidget(note)
        search = QLineEdit()
        search.setPlaceholderText("Search path, group or owner")
        search.setText(self.dup_filter_search.text())
        search.textChanged.connect(self.dup_filter_search.setText)
        layout.addWidget(search)
        groups = QTreeWidget()
        groups.setHeaderLabels(["Evidence group / file path", "Classification", "Files"])
        grouped = {}
        for row in self.dup_candidates:
            group = row["group"]
            entry = grouped.setdefault(group, {"paths": set(), "exact": bool(row.get("content_hash"))})
            entry["paths"].update((str(row["path"]), str(row["reference_path"])))
        for number, (group, entry) in enumerate(grouped.items(), 1):
            item = QTreeWidgetItem(groups, [f"{number:04d} — {group}", "Exact" if entry["exact"] else "Review", str(len(entry["paths"]))])
            item.setData(0, Qt.UserRole, group)
            for path in sorted(entry["paths"]):
                child = QTreeWidgetItem(item, [path])
                child.setData(0, Qt.UserRole, group)
        groups.itemClicked.connect(lambda item, col: search.setText(item.data(0, Qt.UserRole)))
        group_actions = QHBoxLayout()
        retain = QPushButton("Retain selected file")
        retain.setToolTip("Choose a different reference in a confirmed exact group. Clears selections for that group.")
        def change_reference():
            item = groups.currentItem()
            if item is None or item.parent() is None:
                return
            group = item.data(0, Qt.UserRole)
            try:
                self.set_duplicate_reference(group, Path(item.text(0)))
                note.setText(f"Retained reference: {item.text(0)}")
            except ValueError as exc:
                QMessageBox.warning(dialog, "Reference selection", str(exc))
        retain.clicked.connect(change_reference)
        expand = QPushButton("Expand all groups")
        collapse = QPushButton("Collapse all groups")
        clear = QPushButton("Show all rows")
        expand.clicked.connect(groups.expandAll)
        collapse.clicked.connect(groups.collapseAll)
        clear.clicked.connect(search.clear)
        for button in (expand, collapse, clear, retain):
            group_actions.addWidget(button)
        layout.addLayout(group_actions)
        layout.addWidget(groups)
        table = QTableView()
        table.setModel(self.dup_model)
        table.horizontalHeader().sectionClicked.connect(self.toggle_duplicate_column)
        layout.addWidget(table)
        table.resizeColumnsToContents()
        close = QPushButton("Close")
        close.clicked.connect(dialog.accept)
        layout.addWidget(close)
        dialog.exec()

    def set_duplicate_reference(self, group, reference):
        exact = [r for r in self.dup_candidates if r["group"] == group and r.get("content_hash")]
        if not exact:
            raise ValueError("Only confirmed exact groups support reference selection.")
        paths = {p for r in exact for p in (r["path"], r["reference_path"])}
        if reference not in paths:
            raise ValueError("Choose a file belonging to this group.")
        template = exact[0]
        if all(r["reference_path"] == reference for r in exact):
            return
        if not all(p.is_file() for p in paths):
            raise ValueError("Group files changed; rescan before selecting a reference.")
        self.dup_selected_paths.difference_update(str(p) for p in paths)
        replacements = []
        for path in sorted(paths - {reference}):
            row = self.duplicate_pair_payload(path, reference, f"same {template['hash_algorithm']} content hash", group)
            row.update(content_hash=template["content_hash"], hash_algorithm=template["hash_algorithm"],
                       recommended_action="QUARANTINE_RECOMMENDED",
                       reclaimable=path.stat().st_nlink == 1 and not path.is_symlink(),
                       duplicate_group_id=group)
            replacements.append(row)
        self.dup_candidates = [r for r in self.dup_candidates if r not in exact] + replacements
        self.update_duplicate_summary(self.dup_audit_files, self.dup_candidates)
        self.apply_duplicate_filters()

    def update_duplicate_selection_summary(self, *args):
        if not hasattr(self, "dup_model"):
            return
        selected = getattr(self, "dup_selected_paths", set())
        sizes = {str(r["path"]): r["size_bytes"] for r in self.dup_candidates if r.get("content_hash")}
        selected_gb = sum(sizes.get(path, 0) for path in selected) / 1024**3
        if hasattr(self, "dup_selection_summary_label"):
            self.dup_selection_summary_label.setText(
                f"Selected: {len(selected)} file(s), {selected_gb:.3f} GiB (including hidden selections)"
            )
        self.refresh_duplicate_column_headers()
