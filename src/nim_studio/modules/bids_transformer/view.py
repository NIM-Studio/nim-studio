"""Extracted beta methods; shared application state retained for compatibility."""
from nim_studio.core.compat import Path, QCheckBox, QComboBox, QFileDialog, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QScrollArea, QSpinBox, QStandardItem, QStandardItemModel, QTableView, QTextEdit, QVBoxLayout, QWidget
from nim_studio.ui.styles.components import ToolGoals, compact_row, page_heading
from nim_studio.services.transformer_plan import tree_lines, within
from nim_studio.standards.bids_modalities import BIDS_TRANSFORMER_DETECTION_MODES


class TransformerViewMixin:
    def build_transformer_tab(self):
        outer = QVBoxLayout()
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(12)

        left_scroll = QScrollArea()
        left_scroll.setWidgetResizable(True)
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
            "Dry-run only",
            "Copy and rename",
            "Copy without renaming",
            "Move and rename"
        ])
        self.transform_transfer_mode.currentIndexChanged.connect(self.update_transform_execute_state)

        self.transform_export_button = QPushButton("Export mapping CSV")
        self.transform_export_button.setMinimumHeight(34)
        self.transform_export_button.clicked.connect(self.export_transformer_csv)

        self.transform_import_button = QPushButton("Import reviewed CSV")
        self.transform_import_button.setMinimumHeight(34)
        self.transform_import_button.clicked.connect(self.import_transformer_csv)

        transfer_layout.addWidget(transfer_hint)
        transfer_layout.addWidget(QLabel("Transfer mode"))
        transfer_layout.addWidget(self.transform_transfer_mode)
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

        self.transform_show_warnings_only = QCheckBox("Warnings only")
        self.transform_show_warnings_only.stateChanged.connect(self.apply_transformer_table_filter)

        self.transform_filter_modality.textChanged.connect(self.apply_transformer_table_filter)
        self.transform_filter_search.textChanged.connect(self.apply_transformer_table_filter)

        filter_layout.addWidget(self.transform_filter_status)
        filter_layout.addWidget(self.transform_filter_modality)
        filter_layout.addWidget(self.transform_filter_search, 1)
        filter_layout.addWidget(self.transform_show_warnings_only)
        filter_box.setLayout(filter_layout)

        table_box = QGroupBox("Mapping table")
        table_layout = QVBoxLayout()
        table_layout.setContentsMargins(12, 18, 12, 12)

        self.transform_table = QTableView()
        self.transform_model = QStandardItemModel()
        self.transform_model.setHorizontalHeaderLabels([
            "include",
            "confidence",
            "status",
            "warning",
            "source_path",
            "detected_modality",
            "detected_subject",
            "detected_session",
            "detected_task",
            "detected_run",
            "detected_suffix",
            "extension",
            "proposed_bids_name",
            "proposed_bids_path",
            "destination_exists",
            "detection_rule"
        ])
        self.transform_table.setModel(self.transform_model)
        self.transform_table.setMinimumHeight(300)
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
        table_controls.addWidget(confirm_rows)
        table_controls.addWidget(exclude_rows)
        table_controls.addStretch()
        table_layout.addLayout(table_controls)
        table_layout.addWidget(self.transform_table)
        table_box.setLayout(table_layout)

        left_layout.addWidget(page_heading("BIDS Transformer", "Inspect your dataset and propose an organized BIDS structure. Review before applying any changes."))
        left_layout.addWidget(setup_box)
        split = QHBoxLayout()
        self.transform_source_tree = QTextEdit()
        self.transform_source_tree.setPlainText("Select a source dataset and assess.")
        self.transform_proposal_tree = QTextEdit()
        self.transform_proposal_tree.setPlainText("The virtual BIDS proposal will appear here.")
        self.transform_quality_label = QLabel("Assess the source to see a virtual proposal. Official validation is only performed on an actual BIDS dataset.")
        self.transform_quality_label.setWordWrap(True)
        self.transform_tool_panels = {}
        self.transform_validator_results = {}
        for name, widget, output in (("Current architecture — observed", self.transform_source_tree, False),
                                      ("Proposed BIDS architecture — virtual", self.transform_proposal_tree, True)):
            group = QGroupBox(name)
            lay = QVBoxLayout(group)
            lay.setContentsMargins(14, 14, 14, 14)
            lay.setSpacing(9)
            widget.setReadOnly(True)
            widget.setObjectName("ArchitectureTree")
            widget.setMinimumHeight(185)
            lay.addWidget(widget)
            goals = QLabel("Predefined quality goals")
            goals.setObjectName("SectionTitle")
            lay.addWidget(goals)
            coin = ToolGoals(self, "BIDScoin", "Mapping interoperability — planned, not executed",
                             "BIDScoin-reference.png",
                             ("File identification", "Participant identity", "Format conversion"))
            validator = ToolGoals(self, "BIDS Validator", "Reference validation — actual datasets only",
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
        left_layout.addWidget(filter_box)
        left_layout.addWidget(table_box)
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
        self.transform_transfer_mode.currentIndexChanged.connect(self.invalidate_transformer_plan)
        self.transform_collision_policy.currentIndexChanged.connect(self.invalidate_transformer_plan)

    def invalidate_transformer_plan(self, *_):
        self.transform_dry_run_done = False
        self.transform_review_checkbox.setChecked(False)
        self.transform_dry_run_label.setText("Dry-run status: settings changed; reassess and review")
        self.update_transform_execute_state()

    def invalidate_transformer_visuals(self, *_):
        """Mark the display stale without rewalking the existing mapping on each keystroke."""
        if not hasattr(self, "transform_tool_panels"):
            return
        if self.transform_model.rowCount():
            self.transform_source_tree.setPlainText("Dataset selection changed — reassess to refresh.")
            self.transform_proposal_tree.setPlainText("Dataset selection changed — reassess to refresh.")
            self.transform_quality_label.setText("Previous mapping is stale. Assess the selected dataset again.")
        for side, (coin, validator) in self.transform_tool_panels.items():
            field = self.transform_output if side else self.transform_source
            path = Path(field.text()).expanduser().resolve() if field.text().strip() else None
            actual = self.transform_validator_results.get(path, "Not run — select an actual BIDS root")
            coin.update_values(["Not assessed"] * 3)
            validator.update_values(["Not assessed"] * 3 + [actual])

    def confirm_transformer_rows(self, exclude=False):
        rows = {index.row() for index in self.transform_table.selectedIndexes()}
        if not rows:
            QMessageBox.information(self, "Select mappings", "Select one or more mapping rows first.")
            return
        for row in sorted(rows):
            if exclude:
                self.transform_model.item(row, 0).setText("no")
            elif self.transform_model.item(row, 15).text() == "conversion deferred":
                continue
            else:
                self.transform_model.item(row, 2).setText("ok")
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
            self.transform_model.blockSignals(True)
            self.transform_model.item(row, 2).setText("review")
            self.transform_model.blockSignals(False)

        self.transform_review_checkbox.setChecked(False)
        self.transform_dry_run_done = False
        if hasattr(self, "transform_dry_run_label"):
            self.transform_dry_run_label.setText("Dry-run status: mapping changed after last dry-run")
        self.update_transformer_summary()
        self.update_transform_execute_state()

    def recompute_transformer_row(self, row):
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

            proposed = self.build_transformer_proposed_path(output_root, detected)
            self.transform_model.blockSignals(True)
            self.transform_model.setItem(row, 12, QStandardItem(proposed.name))
            self.transform_model.setItem(row, 13, QStandardItem(str(proposed)))
            self.transform_model.setItem(row, 14, QStandardItem("yes" if proposed.exists() else "no"))
            self.transform_model.blockSignals(False)

        except Exception:
            self.transform_model.blockSignals(False)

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

        self.refresh_transformer_trees()
        self.transform_summary_label.setText(
            f"Files: {files} | Included: {included} | OK: {ok} | Review: {review} | "
            f"Excluded: {excluded} | Unknown subject: {unknown_subject} | Missing destination: {missing_destination}"
        )

    def update_transform_execute_state(self):
        if not hasattr(self, "transform_execute_button"):
            return

        has_rows = hasattr(self, "transform_model") and self.transform_model.rowCount() > 0
        reviewed = hasattr(self, "transform_review_checkbox") and self.transform_review_checkbox.isChecked()
        dry_run_done = getattr(self, "transform_dry_run_done", False)
        mode = self.transform_transfer_mode.currentText() if hasattr(self, "transform_transfer_mode") else "Dry-run only"

        if mode == "Dry-run only":
            self.transform_execute_button.setEnabled(False)
        else:
            self.transform_execute_button.setEnabled(has_rows and reviewed and dry_run_done)

    def apply_transformer_table_filter(self):
        if not hasattr(self, "transform_model"):
            return

        self.transform_filter_active = True

        status_filter = self.transform_filter_status.currentText().strip().lower()
        modality_filter = self.transform_filter_modality.text().strip().lower()
        search_filter = self.transform_filter_search.text().strip().lower()
        warnings_only = self.transform_show_warnings_only.isChecked()

        for row in range(self.transform_model.rowCount()):
            status = self.transform_model.item(row, 2).text().strip().lower()
            warning = self.transform_model.item(row, 3).text().strip().lower()
            source = self.transform_model.item(row, 4).text().strip().lower()
            modality = self.transform_model.item(row, 5).text().strip().lower()
            proposed = self.transform_model.item(row, 13).text().strip().lower()

            visible = True

            if status_filter != "all statuses" and status != status_filter:
                visible = False

            if modality_filter and modality_filter not in modality:
                visible = False

            if search_filter and search_filter not in source and search_filter not in proposed:
                visible = False

            if warnings_only and not warning:
                visible = False

            self.transform_table.setRowHidden(row, not visible)

        self.transform_filter_active = False

    def add_transform_source(self):
        folder = QFileDialog.getExistingDirectory(self, "Add source location")
        if folder and folder not in self.transform_extra_roots:
            self.transform_extra_roots.append(folder)
            self.transform_extra_label.setText("\n".join(self.transform_extra_roots))
            self.transform_dry_run_done = False
            self.update_transform_execute_state()

    def clear_transform_sources(self):
        self.transform_extra_roots.clear()
        self.transform_extra_label.setText("No additional source folders")
        self.transform_dry_run_done = False
        self.update_transform_execute_state()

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
        self.refresh_transformer_trees()

    def refresh_transformer_trees(self):
        if not hasattr(self, "transform_source_tree"):
            return
        roots = self.transformer_roots()
        output = self.transform_output.text().strip()
        sources, targets, reviews, deferred = [], [], 0, 0
        included, unknown, mapped = 0, 0, 0
        for r in range(self.transform_model.rowCount()):
            source = Path(self.transform_model.item(r, 4).text())
            for idx, root in enumerate(roots, 1):
                if within(source, root):
                    sources.append(f"source-{idx}/" + source.resolve().relative_to(root).as_posix())
                    break
            include = self.transform_model.item(r, 0).text().lower() == "yes"
            status = self.transform_model.item(r, 2).text().lower()
            if "conversion deferred" in self.transform_model.item(r, 15).text().lower():
                deferred += 1
            if include:
                included += 1
                subject = self.transform_model.item(r, 6).text().strip()
                unknown += subject.lower() in ("", "unknown")
                mapped += subject.lower() not in ("", "unknown")
            if include and output:
                target = Path(self.transform_model.item(r, 13).text())
                if "conversion deferred" not in self.transform_model.item(r, 15).text().lower() and within(target, Path(output)):
                    targets.append(target.resolve().relative_to(Path(output).resolve()).as_posix())
                reviews += status != "ok"
        self.transform_source_tree.setPlainText(tree_lines(sources) or "No observed files")
        self.transform_proposal_tree.setPlainText(tree_lines(targets) or "No eligible proposed files")
        if not hasattr(self, "transform_tool_panels"):
            return
        for side, (coin, validator) in self.transform_tool_panels.items():
            field = self.transform_output if side else self.transform_source
            path = Path(field.text()).expanduser().resolve() if field.text().strip() else None
            actual = self.transform_validator_results.get(path, "Not run — select an actual BIDS root")
            if not self.transform_model.rowCount():
                coin.update_values(["Not assessed", "Not assessed", "Not assessed"])
                validator.update_values(["Not assessed", "Not assessed", "Not assessed", actual])
                continue
            coin.update_values([
                f"{len(targets)} proposed file paths" if side else f"{len(sources)} inventoried file paths",
                f"{mapped} mapped / {unknown} unknown included files",
                f"{deferred} files deferred; no conversion" if deferred else "No conversion performed",
            ])
            validator.update_values([
                "Virtual BIDS hierarchy" if side else "Observed paths; not validated",
                f"{reviews} included mappings require review" if side else "Source conventions not verified",
                "Required fields and companion links not verified",
                actual,
            ])
        self.transform_quality_label.setText(
            f"Observed mappings: {len(sources)} | Proposed files: {len(targets)} | "
            f"Included requiring review: {reviews} | Raw conversion deferred: {deferred} | "
            "Official BIDS validator: not run on this virtual proposal. Use actual source/output assessment. "
            "BIDScoin interoperability is planned; no conversion is executed.")

    def select_transform_source(self):
        folder = QFileDialog.getExistingDirectory(self, "Select source folder")
        if folder:
            self.transform_source.setText(folder)

    def select_transform_output(self):
        folder = QFileDialog.getExistingDirectory(self, "Select destination BIDS dataset root")
        if folder:
            self.transform_output.setText(folder)

    def scan_transformer(self):
        self.transform_model.blockSignals(True)
        self.transform_model.removeRows(0, self.transform_model.rowCount())
        self.transform_model.blockSignals(False)

        self.transform_dry_run_done = False
        self.transform_review_checkbox.setChecked(False)
        self.transform_dry_run_label.setText("Dry-run status: not performed")

        source_text = self.transform_source.text().strip()
        output_text = self.transform_output.text().strip()

        if not source_text:
            QMessageBox.warning(self, "Missing source folder", "Please select a source folder to scan.")
            return

        source_root = Path(source_text).expanduser()

        if not source_root.exists() or not source_root.is_dir():
            QMessageBox.warning(self, "Invalid source folder", "The selected source folder does not exist.")
            return

        if output_text:
            output_root = Path(output_text).expanduser()
        else:
            output_root = source_root.parent / "bids_output"
            self.transform_output.setText(str(output_root))

        selected_mode = self.transform_mode.currentText()
        allowed_modality = None if selected_mode == "Auto detect all" else selected_mode

        scanned = 0
        detected_rows = []

        from nim_studio.services.assessment import walk_files
        roots = self.transformer_roots()
        if any(not root.is_dir() for root in roots) or any(within(output_root, root) or within(root, output_root) for root in roots):
            QMessageBox.warning(self, "Source/destination overlap", "Use existing source folders and a separate output root.")
            return
        visited, scan_errors = set(), []
        for root in roots:
            for file_path, _ in walk_files(root, scan_errors):
                if file_path.resolve() in visited:
                    continue
                visited.add(file_path.resolve())
                detected = self.detect_transformer_file(file_path, allowed_modality)
                if allowed_modality is not None and detected["modality"] != allowed_modality:
                    continue
                detected_rows.append(detected)
                scanned += 1
        if scan_errors:
            QMessageBox.warning(self, "Partial source inventory", "Some entries could not be read. Review the scan before applying.")

        # Exact same-directory, same-stem recording companions inherit the anchor's
        # proposed entities, never a guessed match across participants or folders.
        anchor_extensions = {".nii", ".nii.gz", ".edf", ".bdf", ".vhdr", ".fif", ".set", ".snirf"}
        companion_extensions = {".json", ".bval", ".bvec", ".vmrk", ".eeg", ".fdt"}
        anchors = {}
        def stem(row):
            path = Path(row["source_path"])
            extension = row["extension"]
            return (path.parent, path.name[:-len(extension)] if extension else path.name)
        for detected in detected_rows:
            if detected["extension"] in anchor_extensions:
                anchors.setdefault(stem(detected), []).append(detected)
        for detected in detected_rows:
            if detected["extension"] not in companion_extensions or detected["status"] == "excluded":
                continue
            candidates = anchors.get(stem(detected), [])
            if len(candidates) == 1:
                anchor = candidates[0]
                for key in ("subject", "session", "task", "run", "modality", "suffix"):
                    detected[key] = anchor[key]
                detected["confidence"] = anchor["confidence"]
                detected["status"] = anchor["status"]
                detected["detection_rule"] = "same-stem recording companion"
                detected["warning"] = (anchor["warning"] + " Verify companion grouping.").strip()
        subject_map = self.build_transformer_subject_map(detected_rows)

        self.transform_model.blockSignals(True)

        for detected in detected_rows:
            detected = dict(detected)
            source_path = detected.get("source_path")
            original_subject = detected.get("subject", "")

            if original_subject in subject_map:
                detected["subject"] = subject_map[original_subject]
                if original_subject != detected["subject"]:
                    note = f"Subject remapped from sub-{original_subject} to sub-{detected['subject']}."
                    detected["warning"] = (detected.get("warning", "") + " " + note).strip()

            proposed_path = self.build_transformer_proposed_path(output_root, detected)

            row_values = [
                "yes" if detected["status"] != "excluded" else "no",
                str(detected["confidence"]),
                detected["status"],
                detected["warning"],
                str(source_path),
                detected["modality"],
                detected["subject"],
                detected["session"],
                detected["task"],
                detected["run"],
                detected["suffix"],
                detected["extension"],
                proposed_path.name,
                str(proposed_path),
                "yes" if proposed_path.exists() else "no",
                detected.get("detection_rule", "")
            ]

            items = []
            for idx, value in enumerate(row_values):
                item = QStandardItem(value)
                if idx in {0, 2, 5, 6, 7, 8, 9, 10, 12, 13}:
                    item.setEditable(True)
                else:
                    item.setEditable(False)
                items.append(item)

            self.transform_model.appendRow(items)

        self.transform_model.blockSignals(False)

        if scanned == 0:
            QMessageBox.information(self, "No files detected", "No files matched the selected scan settings.")
        else:
            self.check_transformer_destination_architecture(show_popup=False)

        self.update_transformer_summary()
        self.apply_transformer_table_filter()
        self.update_transform_execute_state()
