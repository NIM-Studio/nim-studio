"""Extracted beta methods; shared application state retained for compatibility."""
from time import monotonic
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QSizePolicy
from nim_studio.core.compat import QTimer, QProgressBar, Path, QCheckBox, QComboBox, QDialog, QFileDialog, QGridLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QScrollArea, QTabWidget, QTextEdit, QVBoxLayout, QWidget, json


from nim_studio.modules.metadata_builder.manifest_view import ManifestWorkspace
from nim_studio.modules.metadata_builder.research_view import ResearchWorkspace
from nim_studio.modules.metadata_builder.worker import MetadataScanWorker
from nim_studio.modules.duplicate_audit.widgets import AuditSpinner
from nim_studio.services.manifest import observed_rows, resolve_metadata_root
from nim_studio.services.assessment import read_json


class MetadataViewMixin:
    def build_metadata_tab(self):
        outer = QVBoxLayout()
        outer.setContentsMargins(12, 12, 12, 12)
        outer.setSpacing(12)

        left_scroll = QScrollArea()
        left_scroll.setWidgetResizable(True)
        left_content = QWidget()
        layout = QVBoxLayout(left_content)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        info = QLabel(
            "Scan a dataset, review metadata and prepare export files. "
            "NIM reads paths, existing sidecars and supported headers. Inferred values require review; source files are not changed."
        )
        info.setWordWrap(True)
        info.setObjectName("HintLabel")

        scan_box = QGroupBox("1. Dataset scan")
        scan_layout = QGridLayout()
        scan_layout.setContentsMargins(18, 12, 18, 18)
        scan_layout.setHorizontalSpacing(12)
        scan_layout.setVerticalSpacing(10)
        scan_layout.setColumnMinimumWidth(0, 180)
        scan_layout.setColumnStretch(1, 1)

        self.metadata_scan_root = QLineEdit()
        self.metadata_scan_root.setPlaceholderText("Select raw BIDS root, derivative root, or study dataset root")
        self.metadata_scan_root.setMinimumHeight(32)
        self.metadata_scan_root.setMinimumWidth(0)
        self.metadata_scan_root.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self.metadata_scan_root.textChanged.connect(self.metadata_scan_root.setToolTip)

        self.metadata_browse_scan_button = QPushButton("Browse")
        self.metadata_browse_scan_button.setMinimumHeight(32)
        self.metadata_browse_scan_button.clicked.connect(self.browse_metadata_scan_root)

        self.metadata_scan_button = QPushButton("Scan Dataset")
        self.metadata_scan_button.setObjectName("CreateButton")
        self.metadata_scan_button.setMinimumHeight(36)
        self.metadata_scan_button.clicked.connect(self.scan_metadata_source)

        self.metadata_detected_type_label = QLabel("Detected dataset type: not scanned")
        self.metadata_detected_type_label.setObjectName("HintLabel")
        self.metadata_detected_type_label.setWordWrap(True)
        self.metadata_detected_type_label.setTextFormat(Qt.PlainText)

        self.metadata_scan_summary_label = QLabel("No dataset scanned yet.")
        self.metadata_scan_summary_label.setWordWrap(True)
        self.metadata_scan_summary_label.setTextFormat(Qt.PlainText)
        self.metadata_scan_summary_label.setObjectName("HintLabel")

        scan_layout.addWidget(QLabel("Dataset root"), 0, 0)
        scan_layout.addWidget(self.metadata_scan_root, 0, 1)
        scan_layout.addWidget(self.metadata_browse_scan_button, 0, 2)
        scan_layout.addWidget(self.metadata_scan_button, 1, 2)
        use_current = QPushButton("Use current NIM dataset")
        use_current.clicked.connect(self.use_current_metadata_dataset)
        scan_layout.addWidget(use_current, 1, 1)
        scan_layout.addWidget(self.metadata_detected_type_label, 2, 0, 1, 3)
        scan_layout.addWidget(self.metadata_scan_summary_label, 3, 0, 1, 3)
        status_row = QHBoxLayout()
        self.metadata_cancel_button = QPushButton("Cancel scan")
        self.metadata_cancel_button.setEnabled(False)
        self.metadata_cancel_button.clicked.connect(self.cancel_metadata_scan)
        self.metadata_stage = QLabel("Idle")
        self.metadata_stage.setObjectName("HintLabel")
        self.metadata_spinner = AuditSpinner(scan_box)
        self.metadata_spinner.setAccessibleName("Metadata scan idle")
        self.metadata_elapsed = QLabel("Elapsed: —")
        self.metadata_elapsed.setObjectName("HintLabel")
        status_row.addWidget(self.metadata_cancel_button)
        status_row.addWidget(self.metadata_stage)
        status_row.addStretch()
        status_row.addWidget(self.metadata_spinner)
        status_row.addWidget(self.metadata_elapsed)
        scan_layout.addLayout(status_row, 4, 0, 1, 3)
        self.metadata_progress = QProgressBar()
        self.metadata_progress.setRange(0, 1)
        self.metadata_progress.setValue(0)
        self.metadata_progress.setTextVisible(False)
        self.metadata_progress.setFixedHeight(5)
        scan_layout.addWidget(self.metadata_progress, 5, 0, 1, 3)
        metrics = QGridLayout()
        self.metadata_metrics = []
        for title in ("Files inspected", "Participants detected", "JSON files inspected", "Successful header reads"):
            label = QLabel(title + "\n—")
            label.setObjectName("ScoreCard")
            label.setWordWrap(True)
            self.metadata_metrics.append((title, label))
            index = len(self.metadata_metrics) - 1
            metrics.addWidget(label, index // 2, index % 2)
        metrics.setColumnStretch(0, 1)
        metrics.setColumnStretch(1, 1)
        scan_layout.addLayout(metrics, 6, 0, 1, 3)
        guidance = QLabel("ⓘ How metadata is extracted")
        guidance.setObjectName("HintLabel")
        guidance.setToolTip(
            "NIM inventories the selected folder and reads BIDS paths, filenames, existing JSON sidecars "
            "and supported recording headers (NIfTI, DICOM and selected multimodal formats). "
            "Existing sidecars take precedence over inferred values. Missing and inferred fields require review. "
            "Hidden and symlinked entries are excluded. Recording files are not modified."
        )
        scan_layout.addWidget(guidance, 7, 0, 1, 3)
        self.metadata_elapsed_timer = QTimer(self)
        self.metadata_elapsed_timer.setInterval(500)
        self.metadata_elapsed_timer.timeout.connect(self.update_metadata_elapsed)
        self.metadata_scan_started = None
        self.metadata_use_current = use_current
        scan_box.setLayout(scan_layout)

        dataset_box = QGroupBox("2. Dataset description: dataset_description.json")
        dataset_layout = QGridLayout()
        dataset_layout.setContentsMargins(18, 12, 18, 18)
        dataset_layout.setHorizontalSpacing(12)
        dataset_layout.setVerticalSpacing(10)
        dataset_layout.setColumnMinimumWidth(0, 210)
        dataset_layout.setColumnStretch(1, 1)

        self.metadata_dataset_name = QLineEdit()
        self.metadata_dataset_name.setPlaceholderText("Required: dataset name")
        self.metadata_dataset_name.setMinimumHeight(32)

        self.metadata_bids_version = QLineEdit()
        self.metadata_bids_version.setText("1.11.2")
        self.metadata_bids_version.setMinimumHeight(32)

        self.metadata_dataset_type = QComboBox()
        self.metadata_dataset_type.addItems(["raw", "derivative", "study"])
        self.metadata_dataset_type.setMinimumHeight(32)

        self.metadata_license = QLineEdit()
        self.metadata_license.setPlaceholderText("Recommended, e.g. CC0, CC-BY-4.0")
        self.metadata_license.setMinimumHeight(32)

        self.metadata_authors = QTextEdit()
        self.metadata_authors.setPlaceholderText("Recommended if CITATION.cff is absent; one author per line")
        self.metadata_authors.setMinimumHeight(70)

        self.metadata_keywords = QLineEdit()
        self.metadata_keywords.setPlaceholderText("Optional keywords, comma-separated")
        self.metadata_keywords.setMinimumHeight(32)

        self.metadata_acknowledgements = QTextEdit()
        self.metadata_acknowledgements.setPlaceholderText("Optional acknowledgements")
        self.metadata_acknowledgements.setMinimumHeight(70)

        self.metadata_how_to_acknowledge = QTextEdit()
        self.metadata_how_to_acknowledge.setPlaceholderText("Optional citation or acknowledgement instructions")
        self.metadata_how_to_acknowledge.setMinimumHeight(70)

        self.metadata_funding = QTextEdit()
        self.metadata_funding.setPlaceholderText("Optional funding sources; one entry per line")
        self.metadata_funding.setMinimumHeight(70)

        self.metadata_ethics = QTextEdit()
        self.metadata_ethics.setPlaceholderText("Optional ethics approvals; one entry per line")
        self.metadata_ethics.setMinimumHeight(70)

        self.metadata_references = QTextEdit()
        self.metadata_references.setPlaceholderText("Optional references or links; one entry per line")
        self.metadata_references.setMinimumHeight(70)

        self.metadata_dataset_doi = QLineEdit()
        self.metadata_dataset_doi.setPlaceholderText("Optional dataset DOI URI")
        self.metadata_dataset_doi.setMinimumHeight(32)

        self.metadata_generated_by_name = QLineEdit()
        self.metadata_generated_by_name.setPlaceholderText("Required for derivatives: pipeline name, e.g. fmriprep")
        self.metadata_generated_by_name.setMinimumHeight(32)

        self.metadata_generated_by_version = QLineEdit()
        self.metadata_generated_by_version.setPlaceholderText("Recommended: pipeline version")
        self.metadata_generated_by_version.setMinimumHeight(32)

        self.metadata_generated_by_description = QTextEdit()
        self.metadata_generated_by_description.setPlaceholderText("Optional pipeline/process description")
        self.metadata_generated_by_description.setMinimumHeight(70)

        self.metadata_source_dataset_url = QLineEdit()
        self.metadata_source_dataset_url.setPlaceholderText("Recommended for derivatives: source dataset URL")
        self.metadata_source_dataset_url.setMinimumHeight(32)

        self.metadata_source_dataset_doi = QLineEdit()
        self.metadata_source_dataset_doi.setPlaceholderText("Recommended for derivatives: source dataset DOI")
        self.metadata_source_dataset_doi.setMinimumHeight(32)

        self.metadata_source_dataset_version = QLineEdit()
        self.metadata_source_dataset_version.setPlaceholderText("Recommended for derivatives: source dataset version")
        self.metadata_source_dataset_version.setMinimumHeight(32)

        dataset_layout.addWidget(QLabel("REQUIRED: Name"), 0, 0)
        dataset_layout.addWidget(self.metadata_dataset_name, 0, 1)
        dataset_layout.addWidget(QLabel("REQUIRED: BIDSVersion"), 1, 0)
        dataset_layout.addWidget(self.metadata_bids_version, 1, 1)
        dataset_layout.addWidget(QLabel("RECOMMENDED: DatasetType"), 2, 0)
        dataset_layout.addWidget(self.metadata_dataset_type, 2, 1)
        dataset_layout.addWidget(QLabel("RECOMMENDED: License"), 3, 0)
        dataset_layout.addWidget(self.metadata_license, 3, 1)
        dataset_layout.addWidget(QLabel("RECOMMENDED: Authors"), 4, 0)
        dataset_layout.addWidget(self.metadata_authors, 4, 1)
        dataset_layout.addWidget(QLabel("OPTIONAL: Keywords"), 5, 0)
        dataset_layout.addWidget(self.metadata_keywords, 5, 1)
        dataset_layout.addWidget(QLabel("OPTIONAL: Acknowledgements"), 6, 0)
        dataset_layout.addWidget(self.metadata_acknowledgements, 6, 1)
        dataset_layout.addWidget(QLabel("OPTIONAL: HowToAcknowledge"), 7, 0)
        dataset_layout.addWidget(self.metadata_how_to_acknowledge, 7, 1)
        dataset_layout.addWidget(QLabel("OPTIONAL: Funding"), 8, 0)
        dataset_layout.addWidget(self.metadata_funding, 8, 1)
        dataset_layout.addWidget(QLabel("OPTIONAL: EthicsApprovals"), 9, 0)
        dataset_layout.addWidget(self.metadata_ethics, 9, 1)
        dataset_layout.addWidget(QLabel("OPTIONAL: ReferencesAndLinks"), 10, 0)
        dataset_layout.addWidget(self.metadata_references, 10, 1)
        dataset_layout.addWidget(QLabel("OPTIONAL: DatasetDOI"), 11, 0)
        dataset_layout.addWidget(self.metadata_dataset_doi, 11, 1)
        dataset_layout.addWidget(QLabel("DERIVATIVE REQUIRED: GeneratedBy.Name"), 12, 0)
        dataset_layout.addWidget(self.metadata_generated_by_name, 12, 1)
        dataset_layout.addWidget(QLabel("DERIVATIVE RECOMMENDED: Version"), 13, 0)
        dataset_layout.addWidget(self.metadata_generated_by_version, 13, 1)
        dataset_layout.addWidget(QLabel("DERIVATIVE OPTIONAL: Description"), 14, 0)
        dataset_layout.addWidget(self.metadata_generated_by_description, 14, 1)
        dataset_layout.addWidget(QLabel("DERIVATIVE RECOMMENDED: Source URL"), 15, 0)
        dataset_layout.addWidget(self.metadata_source_dataset_url, 15, 1)
        dataset_layout.addWidget(QLabel("DERIVATIVE RECOMMENDED: Source DOI"), 16, 0)
        dataset_layout.addWidget(self.metadata_source_dataset_doi, 16, 1)
        dataset_layout.addWidget(QLabel("DERIVATIVE RECOMMENDED: Source Version"), 17, 0)
        dataset_layout.addWidget(self.metadata_source_dataset_version, 17, 1)
        dataset_box.setLayout(dataset_layout)

        outputs_box = QGroupBox("3. Metadata outputs")
        outputs_layout = QGridLayout()
        outputs_layout.setContentsMargins(18, 12, 18, 18)
        outputs_layout.setHorizontalSpacing(12)
        outputs_layout.setVerticalSpacing(8)

        self.metadata_create_dataset_description = QCheckBox("dataset_description.json")
        self.metadata_create_dataset_description.setChecked(True)
        self.metadata_create_participants_tsv = QCheckBox("participants.tsv")
        self.metadata_create_participants_tsv.setChecked(True)
        self.metadata_create_participants_json = QCheckBox("participants.json")
        self.metadata_create_participants_json.setChecked(True)
        self.metadata_create_sessions_tsv = QCheckBox("sessions.tsv (consolidated review)")
        self.metadata_create_sessions_tsv.setChecked(True)
        self.metadata_create_sessions_json = QCheckBox("sessions.json (review dictionary)")
        self.metadata_create_sessions_json.setChecked(True)
        self.metadata_create_scans_tsv = QCheckBox("scans.tsv (consolidated review)")
        self.metadata_create_scans_tsv.setChecked(True)
        self.metadata_create_scans_json = QCheckBox("scans.json (review dictionary)")
        self.metadata_create_scans_json.setChecked(True)
        self.metadata_create_modality_jsons = QCheckBox("modality sidecar JSON templates")
        self.metadata_create_modality_jsons.setChecked(True)
        self.metadata_create_master_csv = QCheckBox("metadata_master.csv")
        self.metadata_create_master_csv.setChecked(True)
        self.metadata_create_master_xlsx = QCheckBox("metadata_master.xlsx")
        self.metadata_create_master_xlsx.setChecked(False)

        outputs_layout.addWidget(QLabel("Dataset metadata"), 0, 0)
        outputs_layout.addWidget(self.metadata_create_dataset_description, 0, 1)
        outputs_layout.addWidget(QLabel("Participant metadata"), 1, 0)
        outputs_layout.addWidget(self.metadata_create_participants_tsv, 1, 1)
        outputs_layout.addWidget(self.metadata_create_participants_json, 1, 2)
        outputs_layout.addWidget(QLabel("Session metadata"), 2, 0)
        outputs_layout.addWidget(self.metadata_create_sessions_tsv, 2, 1)
        outputs_layout.addWidget(self.metadata_create_sessions_json, 2, 2)
        outputs_layout.addWidget(QLabel("Scan metadata"), 3, 0)
        outputs_layout.addWidget(self.metadata_create_scans_tsv, 3, 1)
        outputs_layout.addWidget(self.metadata_create_scans_json, 3, 2)
        outputs_layout.addWidget(QLabel("Modality metadata"), 4, 0)
        outputs_layout.addWidget(self.metadata_create_modality_jsons, 4, 1, 1, 2)
        outputs_layout.addWidget(QLabel("Merged metadata table"), 5, 0)
        outputs_layout.addWidget(self.metadata_create_master_csv, 5, 1)
        outputs_layout.addWidget(self.metadata_create_master_xlsx, 5, 2)
        outputs_box.setLayout(outputs_layout)

        participant_options_box = QGroupBox("4. Participant/session/scan table options")
        participant_options_layout = QGridLayout()
        participant_options_layout.setContentsMargins(18, 12, 18, 18)
        participant_options_layout.setHorizontalSpacing(12)
        participant_options_layout.setVerticalSpacing(8)

        self.metadata_include_sessions = QCheckBox("Include detected sessions")
        self.metadata_include_sessions.setChecked(True)
        self.metadata_include_datatypes = QCheckBox("Include detected modalities/datatypes")
        self.metadata_include_datatypes.setChecked(True)
        self.metadata_include_tasks = QCheckBox("Include detected tasks")
        self.metadata_include_tasks.setChecked(True)
        self.metadata_include_acqs = QCheckBox("Include detected acquisitions")
        self.metadata_include_acqs.setChecked(True)
        self.metadata_include_runs = QCheckBox("Include detected runs")
        self.metadata_include_runs.setChecked(True)
        self.metadata_include_file_counts = QCheckBox("Include file counts")
        self.metadata_include_file_counts.setChecked(True)

        self.metadata_custom_participant_columns = QLineEdit()
        self.metadata_custom_participant_columns.setPlaceholderText("Researcher-defined participant columns, comma-separated, e.g. age, sex, diagnosis, site")
        self.metadata_custom_participant_columns.setMinimumHeight(32)

        participant_options_layout.addWidget(self.metadata_include_sessions, 0, 0)
        participant_options_layout.addWidget(self.metadata_include_datatypes, 0, 1)
        participant_options_layout.addWidget(self.metadata_include_tasks, 1, 0)
        participant_options_layout.addWidget(self.metadata_include_acqs, 1, 1)
        participant_options_layout.addWidget(self.metadata_include_runs, 2, 0)
        participant_options_layout.addWidget(self.metadata_include_file_counts, 2, 1)
        participant_options_layout.addWidget(QLabel("Custom columns"), 3, 0)
        participant_options_layout.addWidget(self.metadata_custom_participant_columns, 3, 1)
        participant_options_box.setLayout(participant_options_layout)

        validation_box = QGroupBox("5. Validation and header explorer")
        validation_layout = QVBoxLayout()
        validation_layout.setContentsMargins(18, 12, 18, 18)
        validation_layout.setSpacing(8)
        self.metadata_validation_text = QTextEdit()
        self.metadata_validation_text.setReadOnly(True)
        self.metadata_validation_text.setMinimumHeight(150)
        self.metadata_validation_text.setPlainText("Scan a dataset to view BIDS metadata validation and missing required fields.")
        self.metadata_header_status_text = QTextEdit()
        self.metadata_header_status_text.setReadOnly(True)
        self.metadata_header_status_text.setMinimumHeight(180)
        self.metadata_header_status_text.setPlainText("Scan a dataset to view available NIfTI/DICOM header values.")
        validation_layout.addWidget(QLabel("Validation summary"))
        validation_layout.addWidget(self.metadata_validation_text)
        validation_layout.addWidget(QLabel("Header values and DICOM to BIDS mapping"))
        validation_layout.addWidget(self.metadata_header_status_text)
        validation_box.setLayout(validation_layout)

        for widget in [
            self.metadata_dataset_name,
            self.metadata_bids_version,
            self.metadata_dataset_type,
            self.metadata_license,
            self.metadata_authors,
            self.metadata_keywords,
            self.metadata_acknowledgements,
            self.metadata_how_to_acknowledge,
            self.metadata_funding,
            self.metadata_ethics,
            self.metadata_references,
            self.metadata_dataset_doi,
            self.metadata_generated_by_name,
            self.metadata_generated_by_version,
            self.metadata_generated_by_description,
            self.metadata_source_dataset_url,
            self.metadata_source_dataset_doi,
            self.metadata_source_dataset_version,
            self.metadata_custom_participant_columns
        ]:
            self.connect_widget_preview(widget)

        for cb in [
            self.metadata_create_dataset_description,
            self.metadata_create_participants_tsv,
            self.metadata_create_participants_json,
            self.metadata_create_sessions_tsv,
            self.metadata_create_sessions_json,
            self.metadata_create_scans_tsv,
            self.metadata_create_scans_json,
            self.metadata_create_modality_jsons,
            self.metadata_create_master_csv,
            self.metadata_create_master_xlsx,
            self.metadata_include_sessions,
            self.metadata_include_datatypes,
            self.metadata_include_tasks,
            self.metadata_include_acqs,
            self.metadata_include_runs,
            self.metadata_include_file_counts
        ]:
            cb.stateChanged.connect(self.refresh_metadata_preview)

        layout.addWidget(info)
        outer.addWidget(scan_box)
        layout.addWidget(dataset_box)
        layout.addWidget(outputs_box)
        layout.addWidget(participant_options_box)
        layout.addWidget(validation_box)
        layout.addStretch()
        left_scroll.setWidget(left_content)

        preview_box = QGroupBox("Preview and save")
        preview_layout = QVBoxLayout()
        preview_layout.setContentsMargins(18, 12, 18, 18)
        preview_layout.setSpacing(10)

        self.metadata_preview_selector = QComboBox()
        self.metadata_preview_selector.addItems([
            "dataset_description.json",
            "participants.tsv",
            "participants.json",
            "sessions.tsv",
            "sessions.json",
            "scans.tsv",
            "scans.json",
            "modality sidecar JSONs",
            "metadata_master.csv",
            "metadata_master.xlsx (table preview)",
            "nim_manifest.tsv",
            "manifest.tsv (Nipoppy profile)",
            "validation report"
        ])
        self.metadata_preview_selector.currentIndexChanged.connect(self.refresh_metadata_preview)

        self.save_metadata_button = QPushButton("Save Metadata Outputs")
        self.save_metadata_button.setObjectName("CreateButton")
        self.save_metadata_button.clicked.connect(self.save_metadata_files_dialog)

        self.metadata_preview_text = QTextEdit()
        self.metadata_preview_text.setReadOnly(True)
        self.metadata_preview_text.setMinimumHeight(250)

        preview_controls = QHBoxLayout()
        self.metadata_preview_selector.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.metadata_preview_selector.setMinimumContentsLength(18)
        preview_layout.addWidget(self.metadata_preview_selector)
        edit_output = QPushButton("Edit selected file")
        edit_output.clicked.connect(self.edit_metadata_output)
        revert_output = QPushButton("Reset file to template")
        revert_output.clicked.connect(self.reset_metadata_output)
        preview_controls.addWidget(edit_output)
        preview_controls.addWidget(revert_output)
        preview_controls.addStretch()
        preview_controls.addWidget(self.save_metadata_button)

        preview_layout.addLayout(preview_controls)
        preview_hint = QLabel("Select an output to preview or edit its draft. Save metadata here; save NIM and Nipoppy manifests in the Manifest tab. Review generated sessions, scans and sidecars before use.")
        preview_hint.setWordWrap(True)
        preview_layout.addWidget(preview_hint)
        preview_layout.addWidget(self.metadata_preview_text)
        preview_box.setLayout(preview_layout)
        self.metadata_workspaces = QTabWidget()
        self.metadata_workspaces.addTab(left_scroll, "Metadata templates")
        self.research_workspace = ResearchWorkspace(self)
        def scroll_workspace(widget):
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setWidget(widget)
            return scroll
        self.metadata_workspaces.addTab(scroll_workspace(self.research_workspace), "Data types & cohort")
        self.manifest_workspace = ManifestWorkspace(self)
        self.metadata_workspaces.addTab(scroll_workspace(self.manifest_workspace), "Manifest")
        self.metadata_workspaces.addTab(scroll_workspace(preview_box), "Export preview")
        self.metadata_workspaces.currentChanged.connect(self.refresh_metadata_preview)
        outer.addWidget(self.metadata_workspaces, 1)
        self.metadata_tab.setLayout(outer)

        self.metadata_scan_summary = self.empty_metadata_scan_summary()
        self.metadata_overrides = {}
        self._metadata_previous_module = self.tabs.currentWidget()
        self.tabs.currentChanged.connect(self.metadata_module_changed)
        self.metadata_scan_root.textChanged.connect(self.metadata_path_changed)
        self.refresh_metadata_preview()

    def tutorial_metadata_source(self):
        workspace = getattr(self, "tutorial_root", None)
        if not workspace:
            return None
        root = Path(workspace).resolve()
        source = root / "source"
        return source if source.is_dir() and source.resolve().parent == root else None

    def current_metadata_dataset(self, preferred=None):
        def existing(path):
            if not path or not str(path).strip():
                return None
            root = Path(path).expanduser()
            if not root.is_dir():
                return None
            if (root / "dataset_description.json").is_file() or any(p.is_dir() for p in root.glob("sub-*")):
                return root
            raw = root / "raw_bids"
            if raw.is_dir() and ((raw / "dataset_description.json").is_file() or any(p.is_dir() for p in raw.glob("sub-*"))):
                return raw
            return None
        fields = ["transform_output", "transform_source", "dm_root_path"]
        if preferred is not None and preferred is getattr(self, "data_management_tab", None):
            fields = ["dm_root_path", "transform_output", "transform_source"]
        for field in fields:
            widget = getattr(self, field, None)
            candidate = existing(widget.text()) if widget is not None else None
            if candidate:
                return candidate
        source = self.tutorial_metadata_source()
        if source is not None and Path(self.transform_source.text()).resolve() == source.resolve():
            return source
        try:
            return existing(self.get_study_root())
        except Exception:
            return None

    def metadata_module_changed(self, index):
        previous = self._metadata_previous_module
        self._metadata_previous_module = self.tabs.currentWidget()
        if self.tabs.currentWidget() is self.metadata_tab and not self.metadata_scan_root.text().strip():
            candidate = self.current_metadata_dataset(previous)
            if candidate:
                self.metadata_scan_root.setText(str(candidate))

    def use_current_metadata_dataset(self):
        candidate = self.current_metadata_dataset()
        if candidate:
            self.metadata_scan_root.setText(str(candidate))
        else:
            QMessageBox.information(self, "Current dataset", "No existing BIDS dataset selected in another module. Browse for a dataset.")

    def metadata_path_changed(self):
        summary = self.metadata_scan_summary
        if summary.get("root") and Path(summary["root"]).resolve() != Path(self.metadata_scan_root.text() or ".").resolve():
            self.metadata_scan_summary = self.empty_metadata_scan_summary()
            self.metadata_overrides.clear()
            self.research_workspace.reset()
            for field in ("dataset_name", "license", "authors", "keywords", "acknowledgements",
                          "how_to_acknowledge", "funding", "ethics", "references", "dataset_doi",
                          "generated_by_name", "generated_by_version", "generated_by_description",
                          "source_dataset_url", "source_dataset_doi", "source_dataset_version"):
                getattr(self, "metadata_" + field).clear()
            self.metadata_bids_version.setText("1.11.2")
            self.metadata_dataset_type.setCurrentText("raw")
            self.metadata_scan_summary_label.setText("Dataset changed. Scan this path to refresh metadata.")
        self.manifest_workspace.changed()

    def browse_metadata_scan_root(self):
        folder = QFileDialog.getExistingDirectory(self, "Select dataset root")
        if folder:
            self.metadata_scan_root.setText(folder)
            self.schedule_preview()

    def get_metadata_scan_root(self):
        text = self.metadata_scan_root.text().strip()
        if not text:
            try:
                return resolve_metadata_root(self.get_study_root() / "raw_bids")
            except Exception:
                raise ValueError("Please select a dataset root.")
        selected = Path(text).expanduser()
        source = self.tutorial_metadata_source()
        if source is not None and not selected.exists() and selected.resolve() == source.parent / "bids_output":
            # Older tutorial sessions prefilled an output which was not created yet.
            return source
        return resolve_metadata_root(selected)

    def scan_metadata_source(self):
        if getattr(self, "metadata_worker", None) is not None:
            return
        try:
            root = self.get_metadata_scan_root()
        except Exception as e:
            QMessageBox.warning(self, "Dataset root missing", str(e))
            return

        if not root.exists() or not root.is_dir():
            QMessageBox.warning(self, "Invalid dataset root", "The selected dataset root does not exist.")
            return

        if self.metadata_overrides and QMessageBox.question(self, "Refresh templates", "A new scan will discard manual export-only edits. Continue?") != QMessageBox.Yes:
            return
        summary = self.empty_metadata_scan_summary()
        summary["root"] = str(root)
        summary["dataset_type"] = self.infer_dataset_type_from_root(root)
        self.metadata_scan_root.setText(str(root))
        self.metadata_scan_button.setEnabled(False)
        self.metadata_scan_root.setEnabled(False)
        self.metadata_browse_scan_button.setEnabled(False)
        self.metadata_use_current.setEnabled(False)
        self.metadata_cancel_button.setEnabled(True)
        self.metadata_scan_started = monotonic()
        self.metadata_elapsed_timer.start()
        self.update_metadata_elapsed()
        self.metadata_spinner.set_status("running")
        self.metadata_spinner.setAccessibleName("Metadata scan running")
        self.metadata_stage.setText("Reading inventory and headers…")
        self.metadata_progress.setRange(0, 0)
        self.update_metadata_metrics((0, 0, 0, 0))
        self.metadata_scan_summary_label.setText("Scanning metadata…")
        self.metadata_worker = MetadataScanWorker(root, summary, self)
        self.metadata_worker.completed.connect(self.metadata_scan_complete)
        self.metadata_worker.failed.connect(self.metadata_scan_failed)
        self.metadata_worker.cancelled.connect(self.metadata_scan_cancelled)
        self.metadata_worker.progress.connect(self.update_metadata_metrics)
        self.metadata_worker.finished.connect(self.metadata_worker_finished)
        self.metadata_worker.start()

    def update_metadata_elapsed(self):
        if self.metadata_scan_started is not None:
            seconds = int(monotonic() - self.metadata_scan_started)
            self.metadata_elapsed.setText(f"Elapsed: {seconds // 60:02d}:{seconds % 60:02d}")

    def update_metadata_metrics(self, counts):
        for (title, label), count in zip(self.metadata_metrics, counts):
            label.setText(f"{title}\n{count:,}")

    def cancel_metadata_scan(self):
        worker = getattr(self, "metadata_worker", None)
        if worker is not None and worker.isRunning():
            worker.requestInterruption()
            self.metadata_cancel_button.setEnabled(False)
            self.metadata_stage.setText("Cancelling…")

    def metadata_scan_cancelled(self):
        self.metadata_spinner.set_status("cancelled")
        self.metadata_spinner.setAccessibleName("Metadata scan cancelled")
        self.metadata_stage.setText("Cancelled")
        self.metadata_scan_summary_label.setText("Scan cancelled. No partial inventory was applied.")

    def metadata_worker_finished(self):
        worker, self.metadata_worker = self.metadata_worker, None
        self.metadata_scan_button.setEnabled(True)
        self.metadata_scan_root.setEnabled(True)
        self.metadata_browse_scan_button.setEnabled(True)
        self.metadata_use_current.setEnabled(True)
        self.metadata_cancel_button.setEnabled(False)
        self.metadata_elapsed_timer.stop()
        self.update_metadata_elapsed()
        self.metadata_progress.setRange(0, 1)
        self.metadata_progress.setValue(1 if self.metadata_spinner.status == "complete" else 0)
        if self.metadata_spinner.status == "running":
            self.metadata_spinner.set_status("idle")
        if worker is not None:
            worker.deleteLater()

    def metadata_scan_failed(self, message):
        self.metadata_spinner.set_status("failed")
        self.metadata_spinner.setAccessibleName("Metadata scan failed")
        self.metadata_stage.setText("Failed")
        self.metadata_scan_summary_label.setText("Metadata scan failed: " + message)

    def metadata_scan_complete(self, result):
        summary, inventory, scan_errors, research_headers = result
        root = Path(summary["root"])
        if Path(self.metadata_scan_root.text() or ".").resolve() != root.resolve():
            return  # Do not publish results for a dataset no longer selected.
        self.metadata_overrides.clear()
        self.import_existing_dataset_description(root, summary)
        self.import_existing_participants(root, summary)

        if not self.metadata_dataset_name.text().strip():
            self.metadata_dataset_name.setText(root.name)

        self.metadata_dataset_type.setCurrentText(summary["dataset_type"])

        if summary["dataset_type"] == "derivative" and not self.metadata_generated_by_name.text().strip():
            self.metadata_generated_by_name.setText(root.name)

        self.metadata_spinner.set_status("complete")
        self.metadata_spinner.setAccessibleName("Metadata scan complete")
        self.metadata_stage.setText("Complete")
        self.metadata_scan_summary = summary
        self.research_workspace.accept_inventory(root, inventory, summary, scan_errors, research_headers)
        from nim_studio.services.shared_inventory import draft_manifest
        observed = observed_rows(r["relative_path"] for r in summary["scans"])
        inferred = summary.get("inferred_inventory", {})
        draft = draft_manifest(inferred, observed)
        self.manifest_workspace.update_inventory(root, draft, not scan_errors and not inferred and not summary.get("inferred_inventory_error"))
        self.update_metadata_scan_status()
        if summary.get("inferred_inventory_error"):
            self.metadata_scan_summary_label.setText(self.metadata_scan_summary_label.text() + "\nAutomatic source recognition was incomplete; ordinary header and file inventory remains available.")
        if inferred:
            note = f"\n{len(inferred):,} non-standard file mappings are proposed, not validated. Review inferred participant/session identities and modalities. Manifest expectations remain unknown until reviewed; Nipoppy export requires standardized observed data."
            self.metadata_scan_summary_label.setText(self.metadata_scan_summary_label.text() + note)
            self.manifest_workspace.status.setText(self.manifest_workspace.status.text() + note)
        if scan_errors:
            self.metadata_scan_summary_label.setText(self.metadata_scan_summary_label.text() + "\nWarning: some paths could not be read.")

        self.refresh_metadata_preview()

        QMessageBox.information(
            self,
            "Metadata scan complete",
            f"Detected {len(summary['subjects'])} participant(s), "
            f"{len(summary['sessions'])} participant-session row(s), "
            f"{len(summary['scans'])} file row(s), and "
            f"{len(summary['modality_json_templates'])} modality JSON template(s)."
        )

    def import_existing_dataset_description(self, root, summary):
        try:
            data = read_json(root / "dataset_description.json")
        except (OSError, ValueError):
            return
        summary["existing_description"] = data
        for key, widget in {
            "Name": self.metadata_dataset_name, "BIDSVersion": self.metadata_bids_version,
            "License": self.metadata_license, "DatasetDOI": self.metadata_dataset_doi,
        }.items():
            if isinstance(data.get(key), str):
                widget.setText(data[key])
        for key, widget in {
            "Authors": self.metadata_authors, "Funding": self.metadata_funding,
            "EthicsApprovals": self.metadata_ethics, "ReferencesAndLinks": self.metadata_references,
            "Acknowledgements": self.metadata_acknowledgements, "HowToAcknowledge": self.metadata_how_to_acknowledge,
        }.items():
            value = data.get(key)
            if isinstance(value, list):
                widget.setPlainText("\n".join(map(str, value)))
            elif isinstance(value, str):
                widget.setPlainText(value)
        if isinstance(data.get("Keywords"), list):
            self.metadata_keywords.setText(", ".join(map(str, data["Keywords"])))
        if data.get("DatasetType") in ("raw", "derivative"):
            summary["dataset_type"] = data["DatasetType"]
        for key, group in (("GeneratedBy", {"Name": self.metadata_generated_by_name, "Version": self.metadata_generated_by_version, "Description": self.metadata_generated_by_description}), ("SourceDatasets", {"URL": self.metadata_source_dataset_url, "DOI": self.metadata_source_dataset_doi, "Version": self.metadata_source_dataset_version})):
            values = data.get(key)
            if isinstance(values, list) and values and isinstance(values[0], dict):
                for field, widget in group.items():
                    value = str(values[0].get(field, ""))
                    if isinstance(widget, QTextEdit):
                        widget.setPlainText(value)
                    else:
                        widget.setText(value)

    def import_existing_participants(self, root, summary):
        import csv
        path = root / "participants.tsv"
        if path.is_file():
            try:
                with path.open(encoding="utf-8-sig", newline="") as stream:
                    reader = csv.DictReader(stream, delimiter="\t")
                    if "participant_id" in (reader.fieldnames or []):
                        records = list(reader)
                        ids = [r.get("participant_id") for r in records]
                        if any(not identifier for identifier in ids) or len(set(ids)) != len(ids):
                            QMessageBox.warning(self, "Participant inventory requires review", "Existing participants.tsv has missing or duplicate participant IDs. It was not auto-merged; the original file is untouched.")
                            return
                        summary["existing_participant_columns"] = reader.fieldnames
                        summary["existing_participants"] = {r["participant_id"]: r for r in records}
            except (OSError, ValueError, csv.Error):
                pass
        try:
            summary["existing_participants_json"] = read_json(root / "participants.json")
        except (OSError, ValueError):
            pass

    def update_metadata_scan_status(self):
        summary = getattr(self, "metadata_scan_summary", self.empty_metadata_scan_summary())
        self.metadata_detected_type_label.setText(
            f"Detected dataset type: {summary.get('dataset_type', 'not scanned')}"
        )
        datatypes = ", ".join(sorted(summary.get("datatypes", {}).keys())) or "none"
        self.metadata_scan_summary_label.setText(
            f"Root: {summary.get('root', '')}\n"
            f"Participants: {len(summary.get('subjects', {}))}\n"
            f"Participant-session rows: {len(summary.get('sessions', {}))}\n"
            f"Files detected: {len(summary.get('scans', []))}\n"
            f"Datatypes/modalities: {datatypes}\n"
            f"Existing JSON files: {len(summary.get('existing_jsons', []))}\n"
            f"NIfTI files: {summary.get('nifti_files', 0)}\n"
            f"DICOM files with readable metadata: {summary.get('dicom_files', 0)}"
        )
        self.metadata_header_status_text.setPlainText(self.build_header_availability_text())
        self.metadata_validation_text.setPlainText(self.build_validation_report_text())

    def editable_metadata_output(self):
        selected = self.metadata_preview_selector.currentText()
        if selected.startswith("Sidecar: "):
            return selected[9:]
        if selected in ("participants.tsv", "participants.json", "sessions.tsv", "sessions.json", "scans.tsv", "scans.json"):
            return selected
        return None

    def edit_metadata_output(self):
        import csv
        import io
        name = self.editable_metadata_output()
        if not name:
            QMessageBox.information(self, "Edit output", "Edit dataset description using the template form, manifest using its table, and generated master inventories via a refreshed scan. Select an individual participant/session/scan or sidecar file to edit its contents.")
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("Edit review output: " + name)
        dialog.resize(850, 600)
        layout = QVBoxLayout(dialog)
        note = QLabel("This is an export-only edit, not a change to the source dataset. The edited file replaces the generated preview until reset.")
        note.setWordWrap(True)
        layout.addWidget(note)
        editor = QTextEdit()
        editor.setPlainText(self.metadata_text_output(name))
        layout.addWidget(editor)
        save = QPushButton("Use edited content")
        def apply():
            value = editor.toPlainText()
            try:
                if name.endswith(".json"):
                    if not isinstance(json.loads(value), dict):
                        raise ValueError("JSON must contain an object.")
                else:
                    records = list(csv.reader(io.StringIO(value), delimiter="\t"))
                    if not records or len(set(records[0])) != len(records[0]) or any(len(r) != len(records[0]) for r in records[1:]):
                        raise ValueError("Use tab-separated rows with the same number of columns and unique headers.")
                    if name == "participants.tsv":
                        if not records[0] or records[0][0] != "participant_id":
                            raise ValueError("The first column must be participant_id.")
                        ids = [r[0] for r in records[1:]]
                        if len(set(ids)) != len(ids) or any(not x.startswith("sub-") for x in ids):
                            raise ValueError("Participant IDs must be unique and use sub- labels.")
                self.metadata_overrides[name] = value
                dialog.accept()
            except (ValueError, csv.Error) as exc:
                QMessageBox.warning(dialog, "Invalid review output", str(exc))
        save.clicked.connect(apply)
        layout.addWidget(save)
        dialog.exec()
        self.refresh_metadata_preview()

    def reset_metadata_output(self):
        name = self.editable_metadata_output()
        if name:
            self.metadata_overrides.pop(name, None)
            self.refresh_metadata_preview()

    def refresh_metadata_preview(self):
        if not hasattr(self, "metadata_preview_text"):
            return
        selected = self.metadata_preview_selector.currentText()
        try:
            selector = self.metadata_preview_selector
            names = sorted(getattr(self, "metadata_scan_summary", {}).get("modality_json_templates", {}))
            selector.blockSignals(True)
            for i in reversed(range(selector.count())):
                if selector.itemText(i).startswith(("Sidecar: ", "Research: ")):
                    selector.removeItem(i)
            selector.addItems(["Sidecar: " + name for name in names])
            if hasattr(self, "research_workspace"):
                selector.addItems(["Research: " + name for name in self.research_workspace.output_names()])
            selector.setCurrentText(selected)
        finally:
            self.metadata_preview_selector.blockSignals(False)
        selected = self.metadata_preview_selector.currentText()
        try:
            if selected in ("nim_manifest.tsv", "manifest.tsv (Nipoppy profile)"):
                text = self.manifest_workspace.preview(selected.startswith("manifest.tsv"))
            elif selected == "validation report":
                text = self.build_validation_report_text()
            elif selected == "modality sidecar JSONs":
                text = json.dumps({name: json.loads(self.metadata_text_output(name)) for name in names}, indent=2, ensure_ascii=False)
            elif selected == "metadata_master.xlsx (table preview)":
                text = self.build_metadata_master_csv_text()
            elif selected.startswith("Sidecar: "):
                text = self.metadata_text_output(selected[9:])
            elif selected.startswith("Research: "):
                text = self.research_workspace.outputs({selected[10:]})[selected[10:]]
            else:
                text = self.metadata_text_output(selected)
        except Exception as exc:
            text = "Metadata preview unavailable: " + str(exc)
        self.metadata_preview_text.setPlainText(text)
