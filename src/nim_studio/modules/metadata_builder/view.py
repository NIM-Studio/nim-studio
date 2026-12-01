"""Extracted beta methods; shared application state retained for compatibility."""
from nim_studio.core.compat import Counter, Path, QCheckBox, QComboBox, QFileDialog, QGridLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QScrollArea, QTextEdit, QVBoxLayout, QWidget, json


class MetadataViewMixin:
    def build_metadata_tab(self):
        outer = QHBoxLayout()
        outer.setContentsMargins(12, 12, 12, 12)
        outer.setSpacing(12)

        left_scroll = QScrollArea()
        left_scroll.setWidgetResizable(True)
        left_content = QWidget()
        layout = QVBoxLayout(left_content)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        info = QLabel(
            "Metadata Builder scans a raw, derivative, or study-level BIDS dataset and creates BIDS metadata outputs. "
            "It reads folder structure, filenames, existing sidecar JSONs, NIfTI headers, and DICOM headers where available. "
            "DICOM and NIfTI fields are mapped into BIDS-style metadata and all inferred values remain marked for review."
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

        self.metadata_browse_scan_button = QPushButton("Browse")
        self.metadata_browse_scan_button.setMinimumHeight(32)
        self.metadata_browse_scan_button.clicked.connect(self.browse_metadata_scan_root)

        self.metadata_scan_button = QPushButton("Scan Dataset")
        self.metadata_scan_button.setObjectName("CreateButton")
        self.metadata_scan_button.setMinimumHeight(36)
        self.metadata_scan_button.clicked.connect(self.scan_metadata_source)

        self.metadata_detected_type_label = QLabel("Detected dataset type: not scanned")
        self.metadata_detected_type_label.setObjectName("HintLabel")

        self.metadata_scan_summary_label = QLabel("No dataset scanned yet.")
        self.metadata_scan_summary_label.setWordWrap(True)
        self.metadata_scan_summary_label.setObjectName("HintLabel")

        scan_layout.addWidget(QLabel("Dataset root"), 0, 0)
        scan_layout.addWidget(self.metadata_scan_root, 0, 1)
        scan_layout.addWidget(self.metadata_browse_scan_button, 0, 2)
        scan_layout.addWidget(self.metadata_scan_button, 1, 2)
        scan_layout.addWidget(self.metadata_detected_type_label, 2, 0, 1, 3)
        scan_layout.addWidget(self.metadata_scan_summary_label, 3, 0, 1, 3)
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
        self.metadata_bids_version.setText("1.10.0")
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
        self.metadata_create_sessions_tsv = QCheckBox("sessions.tsv")
        self.metadata_create_sessions_tsv.setChecked(True)
        self.metadata_create_sessions_json = QCheckBox("sessions.json")
        self.metadata_create_sessions_json.setChecked(True)
        self.metadata_create_scans_tsv = QCheckBox("scans.tsv")
        self.metadata_create_scans_tsv.setChecked(True)
        self.metadata_create_scans_json = QCheckBox("scans.json")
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
        layout.addWidget(scan_box)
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
            "validation report"
        ])
        self.metadata_preview_selector.currentIndexChanged.connect(self.refresh_metadata_preview)

        self.save_metadata_button = QPushButton("Save Metadata Outputs")
        self.save_metadata_button.setObjectName("CreateButton")
        self.save_metadata_button.clicked.connect(self.save_metadata_files_dialog)

        self.metadata_preview_text = QTextEdit()
        self.metadata_preview_text.setReadOnly(True)
        self.metadata_preview_text.setMinimumHeight(620)
        self.metadata_preview_text.setMaximumWidth(700)

        preview_controls = QHBoxLayout()
        preview_controls.addWidget(self.metadata_preview_selector)
        preview_controls.addStretch()
        preview_controls.addWidget(self.save_metadata_button)

        preview_layout.addLayout(preview_controls)
        preview_layout.addWidget(self.metadata_preview_text)
        preview_box.setLayout(preview_layout)
        preview_box.setMaximumWidth(740)
        preview_box.setMinimumWidth(520)

        outer.addWidget(left_scroll, 3)
        outer.addWidget(preview_box, 1)
        self.metadata_tab.setLayout(outer)

        self.metadata_scan_summary = self.empty_metadata_scan_summary()
        self.refresh_metadata_preview()

    def browse_metadata_scan_root(self):
        folder = QFileDialog.getExistingDirectory(self, "Select dataset root")
        if folder:
            self.metadata_scan_root.setText(folder)
            self.schedule_preview()

    def get_metadata_scan_root(self):
        text = self.metadata_scan_root.text().strip()
        if not text:
            try:
                return self.get_study_root() / "raw_bids"
            except Exception:
                raise ValueError("Please select a dataset root.")
        return Path(text).expanduser()

    def scan_metadata_source(self):
        try:
            root = self.get_metadata_scan_root()
        except Exception as e:
            QMessageBox.warning(self, "Dataset root missing", str(e))
            return

        if not root.exists() or not root.is_dir():
            QMessageBox.warning(self, "Invalid dataset root", "The selected dataset root does not exist.")
            return

        summary = self.empty_metadata_scan_summary()
        summary["root"] = str(root)
        summary["dataset_type"] = self.infer_dataset_type_from_root(root)

        if not self.metadata_dataset_name.text().strip():
            self.metadata_dataset_name.setText(root.name)

        self.metadata_dataset_type.setCurrentText(summary["dataset_type"])

        if summary["dataset_type"] == "derivative" and not self.metadata_generated_by_name.text().strip():
            self.metadata_generated_by_name.setText(root.name)

        for file_path in root.rglob("*"):
            if not file_path.is_file():
                continue
            if any(part.startswith(".") for part in file_path.parts):
                continue

            row = self.infer_metadata_scan_row(root, file_path)

            existing_json = self.load_existing_sidecar_json_for_file(file_path)
            nifti_metadata, nifti_sources = self.extract_nifti_bids_metadata(file_path)
            dicom_metadata, dicom_sources = self.extract_dicom_bids_metadata(file_path)
            filename_metadata, filename_sources = self.extract_filename_bids_metadata(row)

            merged, sources = self.merge_bids_metadata_with_sources([
                (filename_metadata, filename_sources),
                (nifti_metadata, nifti_sources),
                (dicom_metadata, dicom_sources),
                (existing_json, {k: "existing_json" for k in existing_json.keys()})
            ])

            required, recommended = self.get_bids_requirements_for_row(row)
            missing_required = [field for field in required if self.is_missing_metadata_value(merged.get(field))]
            missing_recommended = [field for field in recommended if self.is_missing_metadata_value(merged.get(field))]

            row["existing_json_detected"] = "yes" if existing_json else "no"
            row["bids_metadata"] = merged
            row["metadata_sources"] = sources
            row["required_fields"] = required
            row["recommended_fields"] = recommended
            row["missing_required_fields"] = missing_required
            row["missing_recommended_fields"] = missing_recommended
            row["manual_review_required"] = "yes"

            summary["scans"].append(row)

            if file_path.suffix.lower() == ".json":
                summary["existing_jsons"].append(row["relative_path"])

            if row["extension"] in [".nii", ".nii.gz"]:
                summary["nifti_files"] += 1
                for key, value in nifti_metadata.items():
                    summary["header_availability"]["nifti"][key] += 1
                    if value not in [None, "", "n/a"]:
                        summary["header_values"].setdefault(key, Counter())[str(value)] += 1

            if self.is_dicom_candidate(file_path):
                if dicom_metadata:
                    summary["dicom_files"] += 1
                    for key, value in dicom_metadata.items():
                        summary["header_availability"]["dicom"][key] += 1
                        if value not in [None, "", "n/a"]:
                            summary["header_values"].setdefault(key, Counter())[str(value)] += 1

            subject = row.get("participant_id", "")
            if subject:
                entry = summary["subjects"].setdefault(subject, {
                    "sessions": set(),
                    "datatypes": set(),
                    "tasks": set(),
                    "acqs": set(),
                    "runs": set(),
                    "files_detected": 0
                })
                entry["files_detected"] += 1
                for key, target in [
                    ("session_id", "sessions"),
                    ("datatype", "datatypes"),
                    ("task", "tasks"),
                    ("acq", "acqs"),
                    ("run", "runs")
                ]:
                    value = row.get(key, "")
                    if value and value != "n/a":
                        entry[target].add(value)

            session_key = row.get("session_id", "")
            if subject and session_key and session_key != "n/a":
                summary["sessions"].setdefault((subject, session_key), {
                    "participant_id": subject,
                    "session_id": session_key,
                    "datatypes": set(),
                    "tasks": set(),
                    "files_detected": 0
                })
                summary["sessions"][(subject, session_key)]["files_detected"] += 1
                if row.get("datatype") != "n/a":
                    summary["sessions"][(subject, session_key)]["datatypes"].add(row["datatype"])
                if row.get("task") != "n/a":
                    summary["sessions"][(subject, session_key)]["tasks"].add(row["task"])

            if row.get("datatype") not in ["", "n/a"]:
                summary["datatypes"][row["datatype"]] += 1
            if row.get("task") not in ["", "n/a"]:
                summary["tasks"].add(row["task"])
            if row.get("acq") not in ["", "n/a"]:
                summary["acqs"].add(row["acq"])
            if row.get("run") not in ["", "n/a"]:
                summary["runs"].add(row["run"])
            if row.get("suffix") not in ["", "n/a"]:
                summary["suffixes"].add(row["suffix"])

            for field in missing_required:
                summary["validation"]["missing_required"][field] += 1
            for field in missing_recommended:
                summary["validation"]["missing_recommended"][field] += 1

            template_name = self.infer_modality_json_template_name(row)
            if template_name:
                template = summary["modality_json_templates"].setdefault(template_name, {
                    "datatype": row.get("datatype", "n/a"),
                    "suffix": row.get("suffix", "n/a"),
                    "task": row.get("task", "n/a"),
                    "files_detected": 0,
                    "metadata_candidates": [],
                    "missing_required_fields": set(),
                    "missing_recommended_fields": set()
                })
                template["files_detected"] += 1
                template["metadata_candidates"].append(merged)
                template["missing_required_fields"].update(missing_required)
                template["missing_recommended_fields"].update(missing_recommended)

        self.metadata_scan_summary = summary
        self.update_metadata_scan_status()
        self.refresh_metadata_preview()

        QMessageBox.information(
            self,
            "Metadata scan complete",
            f"Detected {len(summary['subjects'])} participant(s), "
            f"{len(summary['sessions'])} participant-session row(s), "
            f"{len(summary['scans'])} file row(s), and "
            f"{len(summary['modality_json_templates'])} modality JSON template(s)."
        )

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

    def refresh_metadata_preview(self):
        if not hasattr(self, "metadata_preview_text"):
            return
        selected = self.metadata_preview_selector.currentText()
        try:
            if selected == "dataset_description.json":
                text = json.dumps(self.build_dataset_description_dict(), indent=2, ensure_ascii=False)
            elif selected == "participants.tsv":
                text = self.build_participants_tsv_text()
            elif selected == "participants.json":
                text = json.dumps(self.build_participants_json_dict(), indent=2, ensure_ascii=False)
            elif selected == "sessions.tsv":
                text = self.build_sessions_tsv_text()
            elif selected == "sessions.json":
                text = json.dumps(self.build_sessions_json_dict(), indent=2, ensure_ascii=False)
            elif selected == "scans.tsv":
                text = self.build_scans_tsv_text()
            elif selected == "scans.json":
                text = json.dumps(self.build_scans_json_dict(), indent=2, ensure_ascii=False)
            elif selected == "modality sidecar JSONs":
                text = json.dumps(self.build_modality_json_templates_dict(), indent=2, ensure_ascii=False)
            elif selected == "metadata_master.csv":
                text = self.build_metadata_master_csv_text()
            elif selected == "validation report":
                text = self.build_validation_report_text()
            else:
                text = ""
        except Exception as e:
            text = "Metadata preview unavailable: " + str(e)
        self.metadata_preview_text.setPlainText(text)
