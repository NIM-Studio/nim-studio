"""Extracted beta methods; shared application state retained for compatibility."""
from nim_studio.core.compat import Path, QCheckBox, QComboBox, QFileDialog, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QScrollArea, QSpinBox, QStandardItemModel, QTableView, QTextEdit, QVBoxLayout, QWidget, Qt
from nim_studio.ui.styles.components import compact_row, page_heading, ToolGoals
from nim_studio.services.transformer_plan import within
from nim_studio.services.direct_transform import DIRECT_MODE
from nim_studio.standards.bids_modalities import BIDS_TRANSFORMER_DETECTION_MODES
from nim_studio.modules.bids_transformer.workspace import TransformerWorkspaceMixin
from nim_studio.modules.bids_transformer.intelligence_view import TransformerIntelligenceMixin
from nim_studio.services.transformer_scan import HEADERS


class TransformerViewMixin(TransformerWorkspaceMixin, TransformerIntelligenceMixin):
    def build_transformer_tab(self):
        outer = QVBoxLayout()
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(12)

        left_scroll = QScrollArea()
        left_scroll.setWidgetResizable(True)
        self.transform_scroll = left_scroll
        self._transform_busy = False
        self._transform_scan_worker = None
        self.transform_branch_rows = None
        self.transform_architecture_info = {}
        self.transform_plan_stale = False
        self.transform_direct_plan = None
        self.transform_separate_output = ""
        left_content = QWidget()
        left_layout = QVBoxLayout(left_content)
        left_layout.setContentsMargins(20, 16, 20, 20)
        left_layout.setSpacing(14)

        setup_box = QGroupBox("Dataset to organize")
        setup_layout = QVBoxLayout()
        setup_layout.setContentsMargins(14, 12, 14, 12)
        setup_layout.setSpacing(8)

        intro = QLabel(
            "Scan an existing source folder, review the proposed BIDS mapping, validate the destination architecture, "
            "run a dry-run transfer, and only then execute the reviewed transfer plan."
        )
        intro.setWordWrap(True)
        intro.setObjectName("HintLabel")

        transformer_bep_info = QLabel(
            "Transformer routing uses the central BIDS datatype/suffix registry and, when configured in Dataset Setup, "
            "the selected BEP/custom-extension rationale. Review is required before transfer."
        )
        transformer_bep_info.setWordWrap(True)
        transformer_bep_info.setObjectName("HintLabel")

        self.transform_source = QLineEdit()
        self.transform_source.setPlaceholderText("Select source folder to scan")
        self.transform_source.setMinimumHeight(34)

        self.transform_extra_roots = []
        self.transform_extra_label = QLabel("No additional source folders")
        self.transform_extra_label.setWordWrap(True)
        extra_button = QPushButton("Add source folder")
        extra_button.clicked.connect(self.add_transform_source)
        clear_sources = QPushButton("Clear additional")
        clear_sources.clicked.connect(self.clear_transform_sources)

        self.transform_output = QLineEdit()
        self.transform_output.setPlaceholderText("Select destination BIDS dataset root")
        self.transform_output.setMinimumHeight(34)

        self.transform_source_button = QPushButton("Browse source")
        self.transform_source_button.setMinimumHeight(34)
        self.transform_source_button.setMinimumWidth(170)
        self.transform_source_button.clicked.connect(self.select_transform_source)

        self.transform_output_button = QPushButton("Browse destination")
        self.transform_output_button.setMinimumHeight(34)
        self.transform_output_button.setMinimumWidth(170)
        self.transform_output_button.clicked.connect(self.select_transform_output)

        self.transform_mode = QComboBox()
        self.transform_mode.setMinimumHeight(34)
        self.transform_mode.addItems(BIDS_TRANSFORMER_DETECTION_MODES)

        self.transform_subject_mode = QComboBox()
        self.transform_subject_mode.setMinimumHeight(34)
        self.transform_subject_mode.addItems([
            "Keep detected subject IDs",
            "Renumber detected subjects sequentially"
        ])

        self.transform_subject_prefix = QLineEdit()
        self.transform_subject_prefix.setText("sub")
        self.transform_subject_prefix.setPlaceholderText("sub")
        self.transform_subject_prefix.setMinimumHeight(34)
        self.transform_subject_prefix.setMaximumWidth(90)

        self.transform_subject_digits = QSpinBox()
        self.transform_subject_digits.setMinimum(1)
        self.transform_subject_digits.setMaximum(10)
        self.transform_subject_digits.setValue(3)
        self.transform_subject_digits.setMinimumHeight(34)
        self.transform_subject_digits.setMaximumWidth(90)

        self.transform_collision_policy = QComboBox()
        self.transform_collision_policy.setMinimumHeight(34)
        self.transform_collision_policy.addItems([
            "Never overwrite",
            "Add UUID suffix if target exists",
            "Skip if target exists",
            "Ask before overwriting"
        ])

        def add_transformer_setup_row(label_text, field_widget, button_widget=None, layout=None):
            row = QHBoxLayout()
            row.setSpacing(12)
            label = QLabel(label_text)
            label.setMinimumWidth(170)
            label.setMaximumWidth(170)
            row.addWidget(label)
            row.addWidget(field_widget, 1)
            if button_widget is not None:
                row.addWidget(button_widget)
            (layout if layout is not None else setup_layout).addLayout(row)

        setup_layout.addWidget(intro)
        advanced_info = transformer_bep_info
        add_transformer_setup_row("Source folder", self.transform_source, self.transform_source_button)
        extra_row = QHBoxLayout()
        extra_row.addWidget(self.transform_extra_label, 1)
        extra_row.addWidget(extra_button)
        extra_row.addWidget(clear_sources)

        add_transformer_setup_row("Destination BIDS root", self.transform_output, self.transform_output_button)
        advanced_toggle = QPushButton("Advanced detection and mapping options")
        advanced_toggle.setCheckable(True)
        advanced = QWidget()
        advanced_layout = QVBoxLayout(advanced)
        advanced_layout.setContentsMargins(0, 0, 0, 0)
        advanced.setVisible(False)
        advanced_toggle.toggled.connect(advanced.setVisible)

        advanced_layout.addLayout(extra_row)
        advanced_layout.addWidget(advanced_info)
        add_transformer_setup_row("Detection mode", self.transform_mode, layout=advanced_layout)
        add_transformer_setup_row("Subject ID mode", self.transform_subject_mode, layout=advanced_layout)

        subject_format_row = QHBoxLayout()
        subject_format_row.setSpacing(12)
        subject_format_label = QLabel("Renumber format")
        subject_format_label.setMinimumWidth(170)
        subject_format_label.setMaximumWidth(170)
        subject_format_row.addWidget(subject_format_label)
        subject_format_row.addWidget(QLabel("Prefix"))
        subject_format_row.addWidget(self.transform_subject_prefix)
        subject_format_row.addWidget(QLabel("Digits"))
        subject_format_row.addWidget(self.transform_subject_digits)
        subject_format_row.addStretch()
        advanced_layout.addLayout(subject_format_row)

        add_transformer_setup_row("Collision policy", self.transform_collision_policy, layout=advanced_layout)

        setup_box.setLayout(setup_layout)

        summary_box = QGroupBox("Review status")
        summary_layout = QVBoxLayout()
        summary_layout.setContentsMargins(18, 14, 18, 14)
        summary_layout.setSpacing(8)

        self.transform_summary_label = QLabel(
            "Files: 0 | Included: 0 | OK: 0 | Review: 0 | Excluded: 0 | Unknown subject: 0 | Missing destination: 0"
        )
        self.transform_summary_label.setObjectName("HintLabel")
        self.transform_summary_label.setWordWrap(True)

        self.transform_review_checkbox = QCheckBox("I reviewed the mapping table, warnings, unknown labels, and proposed destination paths.")
        self.transform_review_checkbox.stateChanged.connect(self.update_transform_execute_state)

        self.transform_dry_run_done = False
        self.transform_dry_run_label = QLabel("Dry-run status: not performed")
        self.transform_dry_run_label.setObjectName("HintLabel")

        summary_layout.addWidget(self.transform_summary_label)
        summary_layout.addWidget(self.transform_review_checkbox)
        summary_layout.addWidget(self.transform_dry_run_label)
        summary_box.setLayout(summary_layout)

        step_row = QHBoxLayout()
        step_row.setSpacing(12)

        scan_box = QGroupBox("Workflow")
        scan_layout = QVBoxLayout()
        scan_layout.setContentsMargins(18, 18, 18, 18)
        scan_layout.setSpacing(10)

        scan_hint = QLabel(
            "Recommended order: scan source, review mapping, validate destination, create missing architecture, dry-run, then execute."
        )
        scan_hint.setWordWrap(True)
        scan_hint.setObjectName("HintLabel")

        self.transform_scan_button = QPushButton("1. Assess dataset and propose")
        self.transform_scan_button.setObjectName("PrimaryAction")
        self.transform_scan_button.setMinimumHeight(30)
        self.transform_scan_button.clicked.connect(self.scan_transformer)

        self.transform_check_architecture_button = QPushButton("2. Validate destination")
        self.transform_check_architecture_button.setMinimumHeight(30)
        self.transform_check_architecture_button.clicked.connect(self.check_transformer_destination_architecture)

        self.transform_create_missing_button = QPushButton("3. Create missing architecture")
        self.transform_create_missing_button.setMinimumHeight(30)
        self.transform_create_missing_button.clicked.connect(self.create_transformer_missing_architecture)

        self.transform_dry_run_button = QPushButton("4. Dry-run transfer")
        self.transform_dry_run_button.setMinimumHeight(30)
        self.transform_dry_run_button.clicked.connect(self.run_transformer_dry_run)

        self.transform_execute_button = QPushButton("5. Apply reviewed proposal")
        self.transform_execute_button.setObjectName("CreateButton")
        self.transform_execute_button.setMinimumHeight(30)
        self.transform_execute_button.clicked.connect(self.execute_transformer_transfer_plan)
        self.transform_execute_button.setEnabled(False)

        scan_layout.addWidget(scan_hint)
        setup_layout.addLayout(compact_row(self.transform_scan_button, advanced_toggle))
        setup_layout.addWidget(advanced)
        scan_layout.addLayout(compact_row(self.transform_check_architecture_button, self.transform_create_missing_button))
        scan_layout.addLayout(compact_row(self.transform_dry_run_button, self.transform_execute_button))
        scan_layout.addStretch()
        scan_box.setLayout(scan_layout)

        transfer_box = QGroupBox("Transfer settings")
        transfer_layout = QVBoxLayout()
        transfer_layout.setContentsMargins(18, 18, 18, 18)
        transfer_layout.setSpacing(10)

        transfer_hint = QLabel(
            "Dry-run never copies, moves, renames, or modifies files. Actual transfer is enabled only after review and dry-run."
        )
        transfer_hint.setWordWrap(True)
        transfer_hint.setObjectName("HintLabel")

        self.transform_transfer_mode = QComboBox()
        self.transform_transfer_mode.setMinimumHeight(34)
        self.transform_transfer_mode.addItems([
            DIRECT_MODE,
            "Dry-run only",
            "Copy and rename",
            "Copy without renaming",
            "Move and rename"
        ])
        self.transform_transfer_mode.currentIndexChanged.connect(self.update_transform_execute_state)
        self.transform_verify_direct = QCheckBox("Verify direct moves with SHA-256 (slower)")
        self.transform_verify_direct.setToolTip("Optional full reads before and after the move. By default file identity and size are checked without reading file contents.")
        self.transform_verify_direct.toggled.connect(self.invalidate_transformer_plan)

        self.transform_export_button = QPushButton("Export mapping CSV")
        self.transform_export_button.setMinimumHeight(34)
        self.transform_export_button.clicked.connect(self.export_transformer_csv)

        self.transform_import_button = QPushButton("Import reviewed CSV")
        self.transform_import_button.setMinimumHeight(34)
        self.transform_import_button.clicked.connect(self.import_transformer_csv)

        transfer_layout.addWidget(transfer_hint)
        transfer_layout.addWidget(QLabel("Transfer mode"))
        transfer_layout.addWidget(self.transform_transfer_mode)
        transfer_layout.addWidget(self.transform_verify_direct)
        transfer_layout.addLayout(compact_row(self.transform_export_button, self.transform_import_button))
        transfer_layout.addStretch()
        transfer_box.setLayout(transfer_layout)

        step_row.addWidget(scan_box, 1)
        step_row.addWidget(transfer_box, 1)

        filter_box = QGroupBox("Mapping filters")
        filter_layout = QHBoxLayout()
        filter_layout.setContentsMargins(18, 12, 18, 12)
        filter_layout.setSpacing(10)

        self.transform_filter_status = QComboBox()
        self.transform_filter_status.addItems(["All statuses", "ok", "review", "excluded"])
        self.transform_filter_status.currentIndexChanged.connect(self.apply_transformer_table_filter)

        self.transform_filter_modality = QLineEdit()
        self.transform_filter_modality.setPlaceholderText("Filter modality, e.g. anat, func, pet")

        self.transform_filter_search = QLineEdit()
        self.transform_filter_search.setPlaceholderText("Search source or proposed path")

        self.transform_issue_filter = QComboBox()
        self.transform_issue_filter.addItems(["All mapping issues", "Review / unresolved", "Unknown identity or type", "Destination collisions", "Deferred conversion"])
        self.transform_issue_filter.currentIndexChanged.connect(self.apply_transformer_table_filter)
        self.transform_show_warnings_only = QCheckBox("Warnings only")
        self.transform_show_warnings_only.stateChanged.connect(self.apply_transformer_table_filter)

        self.transform_filter_modality.textChanged.connect(self.apply_transformer_table_filter)
        self.transform_filter_search.textChanged.connect(self.apply_transformer_table_filter)

        filter_layout.addWidget(self.transform_issue_filter)
        filter_layout.addWidget(self.transform_filter_status)
        filter_layout.addWidget(self.transform_filter_modality)
        filter_layout.addWidget(self.transform_filter_search, 1)
        filter_layout.addWidget(self.transform_show_warnings_only)
        filter_box.setLayout(filter_layout)

        table_box = QGroupBox("Mapping table")
        table_layout = QVBoxLayout()
        table_layout.setContentsMargins(12, 18, 12, 12)

        self.transform_table = QTableView()
        self.transform_model = QStandardItemModel(self)
        self.transform_model.setHorizontalHeaderLabels(list(HEADERS))
        self.transform_table.setModel(self.transform_model)
        self.transform_table.setMinimumHeight(340)
        self.transform_table.setAlternatingRowColors(True)
        self.transform_table.setShowGrid(False)
        self.transform_table.verticalHeader().setDefaultSectionSize(30)
        self.transform_table.setHorizontalScrollMode(QTableView.ScrollPerPixel)
        self.transform_table.setVerticalScrollMode(QTableView.ScrollPerPixel)
        self.transform_model.itemChanged.connect(self.on_transformer_table_changed)

        table_controls = QHBoxLayout()
        confirm_rows = QPushButton("Confirm selected reviewed mapping(s)")
        confirm_rows.clicked.connect(lambda checked=False: self.confirm_transformer_rows())
        exclude_rows = QPushButton("Exclude selected")
        exclude_rows.clicked.connect(lambda: self.confirm_transformer_rows(exclude=True))
        edit_rows = QPushButton("Edit selected mappings…")
        edit_rows.clicked.connect(self.bulk_edit_transformer_rows)
        select_visible = QPushButton("Select visible")
        select_visible.clicked.connect(self.select_visible_transformer_rows)
        table_controls.addWidget(edit_rows)
        table_controls.addWidget(select_visible)
        table_controls.addWidget(confirm_rows)
        table_controls.addWidget(exclude_rows)
        table_controls.addStretch()
        self.transform_branch_label = QLabel("All architecture branches")
        self.transform_branch_label.setObjectName("HintLabel")
        self.transform_visible_label = QLabel("Showing 0 of 0 mappings")
        self.transform_visible_label.setObjectName("HintLabel")
        clear_branch = QPushButton("Clear branch filter")
        clear_branch.clicked.connect(self.clear_transformer_branch)
        table_layout.addLayout(compact_row(self.transform_branch_label, self.transform_visible_label, clear_branch))
        table_layout.addLayout(table_controls)
        table_layout.addWidget(self.transform_table)
        table_box.setLayout(table_layout)

        left_layout.addWidget(page_heading("BIDS Transformer", "Inspect your dataset and propose an organized BIDS structure. Review before applying any changes."))
        backup_box = QGroupBox()
        self.transform_backup_notice = backup_box
        backup_box.setObjectName("TransformerBackupNotice")
        notice_layout = QHBoxLayout(backup_box)
        notice_layout.setContentsMargins(1, 1, 1, 1)
        notice_layout.setSpacing(0)
        warning_band = QLabel("!")
        warning_band.setObjectName("TransformerBackupBand")
        warning_band.setFixedWidth(44)
        warning_band.setAlignment(Qt.AlignCenter)
        warning_band.setAccessibleName("Important warning")
        notice_layout.addWidget(warning_band)
        backup_layout = QVBoxLayout()
        backup_layout.setContentsMargins(15, 11, 15, 12)
        backup_layout.setSpacing(6)
        backup_title = QLabel("Important — Direct dataset transformation")
        backup_title.setObjectName("TransformerBackupTitle")
        backup_title.setWordWrap(True)
        backup_layout.addWidget(backup_title)
        backup_note = QLabel("Direct transformation moves and renames files inside the selected source dataset. Keep an independent backup before applying changes.")
        backup_note.setObjectName("TransformerBackupMessage")
        backup_note.setWordWrap(True)
        backup_layout.addWidget(backup_note)
        backup_detail = QLabel("Assessment, mapping, validation and dry-run are read-only. Separate-destination modes remain available in Transfer settings.")
        backup_detail.setObjectName("TransformerBackupDetail")
        backup_detail.setWordWrap(True)
        backup_layout.addWidget(backup_detail)
        self.transform_backup_checkbox = QCheckBox("I confirm that an independent backup of the selected dataset exists.")
        self.transform_backup_checkbox.setObjectName("TransformerBackupConfirmation")
        self.transform_backup_checkbox.toggled.connect(self.update_transform_execute_state)
        backup_layout.addWidget(self.transform_backup_checkbox)
        notice_layout.addLayout(backup_layout, 1)
        left_layout.addWidget(backup_box)
        left_layout.addWidget(setup_box)
        split = QHBoxLayout()
        self.transform_source_tree = self.create_transformer_tree()
        self.transform_proposal_tree = self.create_transformer_tree()
        self.transform_quality_label = QLabel("Assess a source folder to inspect the mappings and review issues.")
        self.transform_quality_label.setWordWrap(True)
        self.transform_validator_labels = {}
        self.transform_validator_results = {}
        self.transform_tool_panels = {}
        for name, widget, output in (("Current architecture — observed", self.transform_source_tree, False),
                                      ("Proposed BIDS architecture — virtual", self.transform_proposal_tree, True)):
            group = QGroupBox(name)
            lay = QVBoxLayout(group)
            lay.setContentsMargins(14, 14, 14, 14)
            lay.setSpacing(9)
            lay.addWidget(widget)
            review_branch = QPushButton("Review selected branch")
            review_branch.clicked.connect(lambda checked=False, t=widget: self.review_transformer_branch(t))
            collapse = QPushButton("Collapse")
            collapse.clicked.connect(widget.collapseAll)
            lay.addLayout(compact_row(review_branch, collapse))
            # Restore the original branded quality panels and their placement.
            goals = QLabel("Predefined quality goals")
            goals.setObjectName("SectionTitle")
            lay.addWidget(goals)
            coin = ToolGoals(self, "BIDScoin", "Mapping interoperability — local probe and NIM pattern intelligence",
                             "BIDScoin-reference.png",
                             ("File identification", "Participant identity", "Format conversion"))
            validator = ToolGoals(self, "BIDS Validator", "Reference validation — filename preflight / actual datasets",
                                  "BIDS-validator-reference.png",
                                  ("Directory organization", "Naming and entities", "Required metadata", "Actual validation"))
            lay.addWidget(coin)
            lay.addWidget(validator)
            self.transform_tool_panels[output] = (coin, validator)
            btn = QPushButton("Assess actual output" if output else "Assess actual source")
            btn.clicked.connect(lambda checked=False, o=output: self.open_transformer_assessment(o))
            lay.addLayout(compact_row(btn))
            split.addWidget(group, 1)
        left_layout.addLayout(split)
        self.transform_quality_label.setObjectName("HintLabel")
        left_layout.addWidget(self.transform_quality_label)
        self.transform_review_issues_button = QPushButton("Review (0)")
        self.transform_review_issues_button.clicked.connect(lambda: self.choose_transformer_issue(1))
        self.transform_collision_issues_button = QPushButton("Collisions (0)")
        self.transform_collision_issues_button.clicked.connect(lambda: self.choose_transformer_issue(3))
        left_layout.addLayout(compact_row(self.transform_review_issues_button, self.transform_collision_issues_button))
        left_layout.addWidget(self.build_transformer_intelligence_panel())
        self.transform_mapping_toggle = QPushButton("Show detailed file mappings")
        self.transform_mapping_toggle.setCheckable(True)
        self.transform_mapping_filter_box = filter_box
        self.transform_mapping_table_box = table_box
        filter_box.setVisible(False)
        table_box.setVisible(False)
        self.transform_mapping_toggle.toggled.connect(self.set_transformer_mapping_visibility)
        left_layout.addWidget(self.transform_mapping_toggle)
        left_layout.addWidget(filter_box)
        left_layout.addWidget(table_box)
        external = QGroupBox("External validation and conversion")
        external_layout = QVBoxLayout(external)
        note = QLabel("The proposal is a NIM Studio mapping, not a BIDS validation. Use the actual dataset assessment to run the configured reference validator. BIDScoin conversion is not executed.")
        note.setWordWrap(True)
        note.setObjectName("HintLabel")
        external_layout.addWidget(note)
        coin_button = QPushButton("Check BIDScoin installation")
        coin_button.clicked.connect(lambda: self.start_transformer_external_check("coin"))
        filename_button = QPushButton("Validate proposed filenames")
        filename_button.clicked.connect(lambda: self.start_transformer_external_check("filename"))
        external_layout.addLayout(compact_row(coin_button, filename_button))
        self.transform_coin_status_label = QLabel(self.transform_coin_probe)
        self.transform_filename_status_label = QLabel(self.transform_filename_result)
        for label in (self.transform_coin_status_label, self.transform_filename_status_label):
            label.setWordWrap(True)
            label.setObjectName("HintLabel")
            external_layout.addWidget(label)
        validation_row = QHBoxLayout()
        for output in (False, True):
            label = QLabel("Actual validation: not run")
            label.setWordWrap(True)
            self.transform_validator_labels[output] = label
            button = QPushButton("Assess actual output" if output else "Assess actual source")
            button.clicked.connect(lambda checked=False, o=output: self.open_transformer_assessment(o))
            column = QVBoxLayout()
            column.addWidget(button)
            column.addWidget(label)
            validation_row.addLayout(column, 1)
        external_layout.addLayout(validation_row)
        left_layout.addWidget(external)
        left_layout.addWidget(summary_box)
        left_layout.addWidget(page_heading("Apply reviewed proposal", "Validate the destination, create missing folders if needed, and dry-run before executing."))
        left_layout.addLayout(step_row)
        left_scroll.setWidget(left_content)

        preview_box = QGroupBox("Destination architecture preview")
        preview_layout = QVBoxLayout()
        preview_layout.setContentsMargins(18, 18, 18, 18)
        preview_layout.setSpacing(10)

        preview_buttons = QHBoxLayout()
        self.export_transformer_markdown_button = QPushButton("Export Markdown")
        self.export_transformer_pdf_button = QPushButton("Export PDF")
        self.export_transformer_markdown_button.clicked.connect(self.export_transformer_architecture_markdown)
        self.export_transformer_pdf_button.clicked.connect(self.export_transformer_architecture_pdf)
        preview_buttons.addWidget(self.export_transformer_markdown_button)
        preview_buttons.addWidget(self.export_transformer_pdf_button)

        self.transform_architecture_preview = QTextEdit()
        self.transform_architecture_preview.setReadOnly(True)
        self.transform_architecture_preview.setMinimumHeight(230)
        self.transform_architecture_preview.setPlainText(
            "# Destination architecture check" + chr(10) + chr(10) +
            "No architecture check has been performed yet." + chr(10) + chr(10) +
            "Run a source scan, review the mapping table, then click 'Validate destination'."
        )

        preview_layout.addLayout(preview_buttons)
        preview_layout.addWidget(self.transform_architecture_preview)
        preview_box.setLayout(preview_layout)
        left_layout.addWidget(preview_box)
        left_layout.addStretch()
        outer.addWidget(left_scroll)
        self.transformer_tab.setLayout(outer)

        self.transform_missing_architecture = []
        self.transform_filter_active = False
        for field in (self.transform_source, self.transform_output):
            field.textChanged.connect(self.invalidate_transformer_plan)
            field.textChanged.connect(self.invalidate_transformer_visuals)
        self.transform_transfer_mode.currentIndexChanged.connect(self.on_transformer_transfer_mode_changed)
        self.transform_source.textChanged.connect(self.on_transformer_source_changed)
        self.transform_output.textChanged.connect(self.reset_transformer_backup)
        self.transform_collision_policy.currentIndexChanged.connect(self.invalidate_transformer_plan)
        for option in (self.transform_mode, self.transform_subject_mode):
            option.currentIndexChanged.connect(self.invalidate_transformer_plan)
            option.currentIndexChanged.connect(self.invalidate_transformer_visuals)
        self.transform_subject_digits.valueChanged.connect(self.invalidate_transformer_plan)
        self.transform_subject_digits.valueChanged.connect(self.invalidate_transformer_visuals)
        self.on_transformer_transfer_mode_changed()

    def set_transformer_mapping_visibility(self, visible):
        self.transform_mapping_filter_box.setVisible(visible)
        self.transform_mapping_table_box.setVisible(visible)
        self.transform_mapping_toggle.setText("Hide detailed file mappings" if visible else "Show detailed file mappings")

    def reveal_transformer_mappings(self):
        self.transform_mapping_toggle.setChecked(True)

    def transformer_direct_mode(self):
        return self.transform_transfer_mode.currentText() == DIRECT_MODE

    def transformer_uses_tutorial_data(self):
        from nim_studio.services.tutorial_safety import is_tutorial_selection
        return is_tutorial_selection(
            getattr(self, "tutorial_root", None),
            [self.transform_source.text().strip(), *self.transform_extra_roots],
            self.transform_output.text().strip(),
            getattr(self, "_tutorial_owner", None) is not None,
        )

    def transformer_backup_confirmed(self):
        return self.transformer_uses_tutorial_data() or self.transform_backup_checkbox.isChecked()

    def reset_transformer_backup(self, *_):
        self.transform_backup_checkbox.setChecked(False)
        self.update_transform_execute_state()

    def on_transformer_source_changed(self, *_):
        self.reset_transformer_backup()
        if self.transformer_direct_mode():
            self.transform_output.setText(self.transform_source.text().strip())

    def on_transformer_transfer_mode_changed(self, *_):
        direct = self.transformer_direct_mode()
        if direct:
            if not self.transform_output.isReadOnly():
                self.transform_separate_output = self.transform_output.text()
            self.transform_output.setText(self.transform_source.text().strip())
        elif self.transform_output.isReadOnly():
            self.transform_output.setText(self.transform_separate_output)
        self.transform_output.setReadOnly(direct)
        self.transform_output_button.setEnabled(not direct)
        self.transform_verify_direct.setEnabled(direct)
        self.transform_collision_policy.setEnabled(not direct)
        self.reset_transformer_backup()
        self.invalidate_transformer_plan()
        self.invalidate_transformer_visuals()

    def invalidate_transformer_plan(self, *_):
        self.transform_dry_run_done = False
        self.transform_direct_plan = None
        self.transform_missing_architecture = []
        if hasattr(self, "transform_filename_result"):
            self.transform_filename_result = "Not run — mapping or settings changed."
            self.refresh_transformer_external_status()
        self.transform_review_checkbox.setChecked(False)
        self.transform_dry_run_label.setText("Dry-run status: settings changed; reassess and review")
        self.update_transform_execute_state()

    def invalidate_transformer_visuals(self, *_):
        if not hasattr(self, "transform_source_tree"):
            return
        if self.transform_model.rowCount():
            self.transform_plan_stale = True
            self.transform_quality_label.setText("Dataset selection changed — assess again before applying the previous mapping.")
        self.refresh_transformer_external_status()

    def confirm_transformer_rows(self, exclude=False):
        rows = {index.row() for index in self.transform_table.selectedIndexes()
                if not self.transform_table.isRowHidden(index.row())}
        if not rows:
            QMessageBox.information(self, "Select mappings", "Select one or more visible mapping rows first.")
            return
        self.transform_filter_active = True
        try:
            for row in sorted(rows):
                if exclude:
                    self.transform_model.item(row, 0).setText("no")
                elif "conversion deferred" in self.transform_model.item(row, 15).text().lower():
                    continue
                else:
                    self.transform_model.item(row, 2).setText("ok")
        finally:
            self.transform_filter_active = False
        self.invalidate_transformer_plan()
        self.update_transformer_summary()

    def on_transformer_table_changed(self, item):
        if getattr(self, "transform_filter_active", False):
            return

        row = item.row()
        col = item.column()

        editable_cols = {
            0, 2, 5, 6, 7, 8, 9, 10, 12, 13
        }

        if col not in editable_cols:
            return

        if col in {5, 6, 7, 8, 9, 10}:
            self.recompute_transformer_row(row)
        if col in {5, 6, 7, 8, 9, 10, 12, 13}:
            previous = self.transform_filter_active
            self.transform_filter_active = True
            try:
                self.transform_model.item(row, 2).setText("review")
            finally:
                self.transform_filter_active = previous

        self.transform_review_checkbox.setChecked(False)
        self.transform_dry_run_done = False
        self.transform_missing_architecture = []
        self.transform_filename_result = "Not run — mapping changed."
        if hasattr(self, "transform_dry_run_label"):
            self.transform_dry_run_label.setText("Dry-run status: mapping changed after last dry-run")
        self.update_transformer_summary()
        self.update_transform_execute_state()

    def recompute_transformer_row(self, row, check_exists=True):
        try:
            output_root = Path(self.transform_output.text().strip()).expanduser()
            source_path = Path(self.transform_model.item(row, 4).text().strip())

            detected = {
                "source_path": source_path,
                "modality": self.transform_model.item(row, 5).text().strip(),
                "subject": self.transform_model.item(row, 6).text().strip(),
                "session": self.transform_model.item(row, 7).text().strip(),
                "task": self.transform_model.item(row, 8).text().strip(),
                "run": self.transform_model.item(row, 9).text().strip(),
                "suffix": self.transform_model.item(row, 10).text().strip(),
                "extension": self.transform_model.item(row, 11).text().strip(),
                "confidence": int(self.transform_model.item(row, 1).text().strip() or 0),
                "warning": self.transform_model.item(row, 3).text().strip(),
                "status": self.transform_model.item(row, 2).text().strip()
            }

            if detected["suffix"] == "physio":
                import re
                match = re.search(r"_recording-([A-Za-z0-9]+)_physio", self.transform_model.item(row, 12).text())
                if match:
                    detected["recording"] = match.group(1)
            if detected["suffix"] == "epi":
                import re
                match = re.search(r"_dir-([A-Za-z0-9]+)(?=_)", self.transform_model.item(row, 12).text())
                if match:
                    detected["direction"] = match.group(1)
            rule = self.transform_model.item(row, 15).text()
            if "conversion deferred" in rule.lower():
                from nim_studio.services.automatic_proposal import plan_extension
                detected["extension"] = plan_extension(detected["extension"], detected["modality"], detected["suffix"])
            proposed = self.build_transformer_proposed_path(output_root, detected)
            previous = self.transform_filter_active
            self.transform_filter_active = True
            try:
                self.transform_model.item(row, 12).setText(proposed.name)
                self.transform_model.item(row, 13).setText(str(proposed))
                self.transform_model.item(row, 14).setText(("yes" if proposed.exists() else "no") if check_exists else "not checked")
            finally:
                self.transform_filter_active = previous
        except Exception:
            return

    def update_transformer_summary(self):
        if not hasattr(self, "transform_model") or not hasattr(self, "transform_summary_label"):
            return

        files = self.transform_model.rowCount()
        included = 0
        ok = 0
        review = 0
        excluded = 0
        unknown_subject = 0
        missing_destination = 0

        for row in range(files):
            include = self.transform_model.item(row, 0).text().strip().lower()
            status = self.transform_model.item(row, 2).text().strip().lower()
            subject = self.transform_model.item(row, 6).text().strip().lower()
            destination_exists = self.transform_model.item(row, 14).text().strip().lower()

            if include == "yes":
                included += 1
            if status == "ok":
                ok += 1
            elif status == "review":
                review += 1
            elif status == "excluded":
                excluded += 1
            if subject in ["", "unknown"]:
                unknown_subject += 1
            if destination_exists == "no":
                missing_destination += 1

        self.rebuild_transformer_architecture()
        self.transform_summary_label.setText(
            f"Files: {files} | Included: {included} | OK: {ok} | Review: {review} | "
            f"Excluded: {excluded} | Unknown subject: {unknown_subject} | Missing destination: {missing_destination}"
        )

    def update_transform_execute_state(self):
        if not hasattr(self, "transform_backup_notice"):
            return

        self.transform_backup_notice.setVisible(not self.transformer_uses_tutorial_data())
        has_rows = hasattr(self, "transform_model") and self.transform_model.rowCount() > 0
        reviewed = hasattr(self, "transform_review_checkbox") and self.transform_review_checkbox.isChecked()
        dry_run_done = getattr(self, "transform_dry_run_done", False)
        mode = self.transform_transfer_mode.currentText() if hasattr(self, "transform_transfer_mode") else "Dry-run only"

        if mode == "Dry-run only" or getattr(self, "_transform_busy", False) or self.transform_plan_stale:
            self.transform_execute_button.setEnabled(False)
        else:
            self.transform_execute_button.setEnabled(has_rows and reviewed and dry_run_done and
                (mode not in {DIRECT_MODE, "Move and rename"} or self.transformer_backup_confirmed()))

    def apply_transformer_table_filter(self):
        if (not hasattr(self, "transform_model") or not hasattr(self, "transform_visible_label")
                or getattr(self, "_transform_suppress_filter", False)):
            return
        previous = self.transform_filter_active
        self.transform_filter_active = True
        self.transform_table.setUpdatesEnabled(False)
        try:
            status_filter = self.transform_filter_status.currentText().strip().lower()
            modality_filter = self.transform_filter_modality.text().strip().lower()
            search_filter = self.transform_filter_search.text().strip().lower()
            warnings_only = self.transform_show_warnings_only.isChecked()
            issue = self.transform_issue_filter.currentIndex()
            info = self.transform_architecture_info
            issue_rows = {
                1: info.get("review", set()) | info.get("unknown", set()),
                2: info.get("unknown", set()),
                3: info.get("collisions", set()),
                4: info.get("deferred", set()),
            }.get(issue)
            visible_count = 0
            for row in range(self.transform_model.rowCount()):
                status = self.transform_model.item(row, 2).text().strip().lower()
                warning = self.transform_model.item(row, 3).text().strip().lower()
                source = self.transform_model.item(row, 4).text().strip().lower()
                modality = self.transform_model.item(row, 5).text().strip().lower()
                proposed = self.transform_model.item(row, 13).text().strip().lower()
                visible = (
                    (status_filter == "all statuses" or status == status_filter)
                    and (not modality_filter or modality_filter in modality)
                    and (not search_filter or search_filter in source or search_filter in proposed)
                    and (not warnings_only or bool(warning))
                    and (issue_rows is None or row in issue_rows)
                    and (self.transform_branch_rows is None or row in self.transform_branch_rows)
                )
                if self.transform_table.isRowHidden(row) == visible:
                    self.transform_table.setRowHidden(row, not visible)
                visible_count += int(visible)
            self.transform_visible_label.setText(f"Showing {visible_count:,} of {self.transform_model.rowCount():,} mappings")
        finally:
            self.transform_filter_active = previous
            self.transform_table.setUpdatesEnabled(True)

    def add_transform_source(self):
        folder = QFileDialog.getExistingDirectory(self, "Add source location")
        if folder and folder not in self.transform_extra_roots:
            self.transform_extra_roots.append(folder)
            self.reset_transformer_backup()
            self.transform_extra_label.setText("\n".join(self.transform_extra_roots))
            self.invalidate_transformer_plan()
            self.invalidate_transformer_visuals()

    def clear_transform_sources(self):
        self.transform_extra_roots.clear()
        self.reset_transformer_backup()
        self.transform_extra_label.setText("No additional source folders")
        self.invalidate_transformer_plan()
        self.invalidate_transformer_visuals()

    def transformer_roots(self):
        primary = self.transform_source.text().strip()
        return [Path(p).expanduser().resolve() for p in ([primary] if primary else []) + self.transform_extra_roots]

    def open_transformer_assessment(self, output):
        path = (self.transform_output if output else self.transform_source).text().strip()
        if not path or not Path(path).is_dir():
            QMessageBox.warning(self, "Assessment", "Select an existing actual dataset root.")
            return
        self.enable_data_management.setChecked(True)
        self.dm_root_path.setText(path)
        self.tabs.setCurrentWidget(self.data_management_tab)
        self.start_dm_assessment()

    def show_transformer_validator_snapshot(self, snapshot):
        """Display only the latest measured status for either currently selected root."""
        path = Path(snapshot["root"]).expanduser().resolve()
        selected = {Path(field.text()).expanduser().resolve() for field in
                    (self.transform_source, self.transform_output) if field.text().strip()}
        if path not in selected:
            return
        self.transform_validator_results = {
            root: value for root, value in self.transform_validator_results.items() if root in selected
        }
        validator = snapshot["validator"]
        status = validator["status"].replace("_", " ")
        counts = validator.get("counts", {})
        if validator["complete"]:
            status += f" · {counts.get('error', 0)} errors / {counts.get('warning', 0)} warnings"
        else:
            status += " · " + validator["detail"]
        self.transform_validator_results[path] = "Last actual: " + status + " | " + snapshot["timestamp"]
        self.refresh_transformer_external_status()

    def refresh_transformer_trees(self):
        self.rebuild_transformer_architecture()

    def select_transform_source(self):
        folder = QFileDialog.getExistingDirectory(self, "Select source folder")
        if folder:
            self.transform_source.setText(folder)

    def select_transform_output(self):
        folder = QFileDialog.getExistingDirectory(self, "Select destination BIDS dataset root")
        if folder:
            self.transform_output.setText(folder)

    def scan_transformer(self):
        if getattr(self, "_transform_busy", False):
            return
        source_text = self.transform_source.text().strip()
        output_text = self.transform_output.text().strip()
        if not source_text:
            QMessageBox.warning(self, "Missing source folder", "Please select a source folder to scan.")
            return
        source_root = Path(source_text).expanduser().resolve()
        if not source_root.is_dir():
            QMessageBox.warning(self, "Invalid source folder", "The selected source folder does not exist.")
            return
        roots = self.transformer_roots()
        if self.transformer_direct_mode():
            if len(roots) != 1:
                QMessageBox.warning(self, "Direct mode", "Select one source folder for direct transformation. Clear additional sources or choose a separate-destination mode.")
                return
            # Preserve the selected spelling; the move preflight rejects links.
            original = Path(source_text).expanduser().absolute()
            if original != source_root:
                QMessageBox.warning(self, "Direct mode", "Select the actual source directory, not a redirected path or symbolic link.")
                return
            output_root = source_root
            if self.transform_output.text() != str(output_root):
                self.transform_output.setText(str(output_root))
        else:
            output_root = Path(output_text).expanduser().resolve() if output_text else source_root.parent / "bids_output"
            if not output_text:
                self.transform_output.setText(str(output_root))
            if any(not root.is_dir() for root in roots) or any(within(output_root, root) or within(root, output_root) for root in roots):
                QMessageBox.warning(self, "Source/destination overlap", "Use existing source folders and a separate output root.")
                return
        selected_mode = self.transform_mode.currentText()
        allowed_modality = None if selected_mode == "Auto detect all" else selected_mode
        self.start_transformer_scan(roots, output_root, allowed_modality)
