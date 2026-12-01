"""Extracted beta methods; shared application state retained for compatibility."""
from nim_studio.core.compat import Path, QCheckBox, QComboBox, QFileDialog, QGridLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPrinter, QPushButton, QScrollArea, QSpinBox, QTextDocument, QTextEdit, QVBoxLayout, QWidget, Qt, csv
from nim_studio.standards.bids_extensions import DERIVATIVE_BEP_FOLDERS
from nim_studio.standards.bids_modalities import BIDS_MODALITIES, BIDS_SUBJECT_LEVEL_DATATYPES
from nim_studio.ui.widgets.modality_config import ModalityConfigBox


class DatasetViewMixin:
    def browse_custom_study_location(self):
        folder = QFileDialog.getExistingDirectory(self, "Select custom study data location")
        if folder:
            self.custom_study_data_parent.setText(folder)
            self.study_data_parent.setCurrentText("custom")

    def build_study_tab(self):
        outer = QHBoxLayout()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        layout = QVBoxLayout(content)

        intro = QLabel(
            "Build a BIDS-compatible dataset directory architecture. "
            "The preview updates automatically and shows the entire BIDS compatible configuration "
            "to reflect the resulting dataset structure. Only directories and no files are created."
        )
        intro.setWordWrap(True)
        intro.setObjectName("HintLabel")

        layout.addWidget(intro)

        database_destination_box = QGroupBox("Data root and dataset container")
        database_destination_layout = QGridLayout()
        database_destination_layout.setContentsMargins(18, 12, 18, 18)
        database_destination_layout.setHorizontalSpacing(12)
        database_destination_layout.setVerticalSpacing(10)
        database_destination_layout.setColumnMinimumWidth(0, 220)
        database_destination_layout.setColumnStretch(1, 1)

        self.use_current_project_path = QCheckBox("Use current Project Setup path")
        self.use_current_project_path.setChecked(self.last_project_root is not None)
        self.use_current_project_path.setEnabled(self.last_project_root is not None)
        self.use_current_project_path.stateChanged.connect(self.update_database_destination_visibility)

        self.database_location_mode = QComboBox()
        self.database_location_mode.addItems([
            "Use current Project Setup path",
            "Browse another root path"
        ])
        self.database_location_mode.setVisible(False)
        if self.last_project_root is None:
            item = self.database_location_mode.model().item(0)
            if item is not None:
                item.setEnabled(False)
            self.database_location_mode.setCurrentText("Browse another root path")

        self.dataset_mode = QComboBox()
        self.dataset_mode.addItems([
            "Create new dataset/cohort",
            "Add another dataset/cohort to existing data folder",
            "Edit or extend existing dataset/cohort"
        ])
        self.dataset_mode.setMinimumHeight(32)
        self.dataset_mode.currentIndexChanged.connect(self.update_database_destination_visibility)
        self.database_location_mode.setMinimumHeight(32)
        self.database_location_mode.currentIndexChanged.connect(self.update_database_destination_visibility)

        self.database_parent_path = QLineEdit()
        self.database_parent_path.setPlaceholderText("Root path where the Data folder will be created")
        self.database_parent_path.setMinimumHeight(32)

        self.database_browse_button = QPushButton("Browse")
        self.database_browse_button.setMinimumHeight(32)
        self.database_browse_button.clicked.connect(self.browse_database_parent_path)

        self.database_data_folder_display = QLineEdit()
        self.database_data_folder_display.setText("data/")
        self.database_data_folder_display.setReadOnly(True)
        self.database_data_folder_display.setMinimumHeight(32)

        self.dataset_container_name = QLineEdit()
        self.dataset_container_name.setPlaceholderText("Dataset or cohort folder name")
        self.dataset_container_name.setText("dataset_01")
        self.dataset_container_name.setMinimumHeight(32)
        self.dataset_container_name.textChanged.connect(self.schedule_preview)

        database_destination_help = QLabel(
            "Dataset action meaning: create new = create a new dataset/cohort container; add another = add an additional container inside the same data/ folder; edit or extend = add missing selected building blocks to an existing container. For multiple datasets/cohorts, use the multi-cohort section below."
        )
        database_destination_help.setWordWrap(True)
        database_destination_help.setObjectName("HintLabel")

        database_destination_layout.addWidget(QLabel("Dataset action"), 0, 0)
        database_destination_layout.addWidget(self.dataset_mode, 0, 1, 1, 2)
        database_destination_layout.addWidget(QLabel("Root path source"), 1, 0)
        database_destination_layout.addWidget(self.use_current_project_path, 1, 1, 1, 2)
        self.database_parent_label = QLabel("Root path")
        self.database_data_folder_label = QLabel("Data folder")
        database_destination_layout.addWidget(self.database_parent_label, 2, 0)
        database_destination_layout.addWidget(self.database_parent_path, 2, 1)
        database_destination_layout.addWidget(self.database_browse_button, 2, 2)
        database_destination_layout.addWidget(self.database_data_folder_label, 3, 0)
        database_destination_layout.addWidget(self.database_data_folder_display, 3, 1, 1, 2)
        database_destination_layout.addWidget(database_destination_help, 4, 0, 1, 3)
        database_destination_box.setLayout(database_destination_layout)

        multi_cohort_box = QGroupBox("Dataset specifications")
        multi_cohort_layout = QVBoxLayout()
        multi_cohort_layout.setContentsMargins(18, 12, 18, 18)
        multi_cohort_layout.setSpacing(8)

        self.use_multiple_cohorts = QCheckBox("Create one or more sub-dataset directories inside data/")
        self.use_multiple_cohorts.setChecked(False)
        self.use_multiple_cohorts.stateChanged.connect(self.update_multi_cohort_visibility)
        self.use_multiple_cohorts.stateChanged.connect(self.schedule_preview)

        self.multi_cohort_details = QWidget()
        multi_cohort_details_layout = QGridLayout(self.multi_cohort_details)
        multi_cohort_details_layout.setContentsMargins(0, 0, 0, 0)
        multi_cohort_details_layout.setHorizontalSpacing(12)
        multi_cohort_details_layout.setVerticalSpacing(8)

        self.cohort_count = QSpinBox()
        self.cohort_count.setMinimum(2)
        self.cohort_count.setMaximum(100)
        self.cohort_count.setValue(2)
        self.cohort_count.valueChanged.connect(self.rebuild_cohort_name_fields)
        self.cohort_count.valueChanged.connect(self.schedule_preview)

        self.cohort_names_container = QVBoxLayout()

        multi_cohort_details_layout.addWidget(QLabel("Number of datasets/cohorts"), 0, 0)
        multi_cohort_details_layout.addWidget(self.cohort_count, 0, 1)
        multi_cohort_details_layout.addWidget(QLabel("Dataset/cohort names"), 1, 0, 1, 2)
        multi_cohort_details_layout.addLayout(self.cohort_names_container, 2, 0, 1, 2)

        multi_cohort_note = QLabel(
            "When enabled, each listed sub-dataset directory inherits the same selected building blocks, subject/session settings, and modality structure. For different architectures, run Dataset Setup separately."
        )
        multi_cohort_note.setWordWrap(True)
        multi_cohort_note.setObjectName("HintLabel")

        multi_cohort_layout.addWidget(self.use_multiple_cohorts)
        multi_cohort_layout.addWidget(self.multi_cohort_details)
        multi_cohort_layout.addWidget(multi_cohort_note)
        multi_cohort_box.setLayout(multi_cohort_layout)
        self.cohort_name_fields = []
        self.rebuild_cohort_name_fields()
        self.update_multi_cohort_visibility()

        data_blocks_box = QGroupBox("Database building blocks")
        data_blocks_layout = QVBoxLayout()
        data_blocks_layout.setContentsMargins(18, 12, 18, 18)
        data_blocks_layout.setSpacing(8)
        self.include_raw_bids_block = QCheckBox("raw/: BIDS dataset root with participants.tsv, dataset_description.json, sub/ses/modality folders")
        self.include_sourcedata_block = QCheckBox("sourcedata/: original scanner/device/vendor exports before BIDS conversion")
        self.include_derivatives_block = QCheckBox("derivatives/: standardized pipeline outputs such as fMRIPrep, PETPrep, connectomes")
        self.include_analysis_block = QCheckBox("analyses: exploratory scripts, notebooks, student projects, figures")
        self.include_workspace_block = QCheckBox("workspaces/: exploratory scripts, notebooks, student projects, figures")
        self.include_raw_bids_block.setChecked(False)
        self.include_sourcedata_block.setChecked(False)
        self.include_derivatives_block.setChecked(False)
        self.include_analysis_block.setChecked(False)
        self.include_workspace_block.setChecked(False)
        for cb in [
            self.include_raw_bids_block,
            self.include_sourcedata_block,
            self.include_derivatives_block,
            self.include_analysis_block,
            self.include_workspace_block
        ]:
            cb.setMinimumHeight(28)
            cb.stateChanged.connect(self.schedule_preview)
            cb.stateChanged.connect(self.refresh_dataset_architecture_preview)
            cb.stateChanged.connect(self.update_bep_visibility)
            data_blocks_layout.addWidget(cb)
        data_blocks_box.setLayout(data_blocks_layout)
        self.include_derivatives_block.stateChanged.connect(self.update_derivative_extension_visibility)

        subject_box = QGroupBox("Subject configuration")
        subject_layout = QVBoxLayout()
        subject_layout.setContentsMargins(18, 12, 18, 18)
        subject_layout.setSpacing(8)

        self.create_subject_folders_global = QCheckBox("Enable subject-level folders and subject ID settings")
        self.create_subject_folders_global.setChecked(False)
        self.create_subject_folders_global.stateChanged.connect(self.rebuild_modality_config_boxes)
        self.create_subject_folders_global.stateChanged.connect(self.update_subject_config_visibility)

        subject_help = QLabel(
            "When enabled, NIM uses sub-XXX folders and subject identifiers for the selected modalities. You can still override behavior per modality."
        )
        subject_help.setWordWrap(True)
        subject_help.setObjectName("HintLabel")

        self.subject_details = QWidget()
        subject_details_layout = QGridLayout(self.subject_details)
        subject_details_layout.setContentsMargins(0, 0, 0, 0)
        subject_details_layout.setHorizontalSpacing(12)
        subject_details_layout.setVerticalSpacing(8)

        self.subject_prefix = QLineEdit()
        self.subject_prefix.setPlaceholderText("sub")
        self.subject_prefix.setText("sub")

        self.subject_digits = QSpinBox()
        self.subject_digits.setMinimum(1)
        self.subject_digits.setMaximum(10)
        self.subject_digits.setValue(3)

        self.global_subject_count = QSpinBox()
        self.global_subject_count.setMinimum(1)
        self.global_subject_count.setMaximum(100000)
        self.global_subject_count.setValue(1)

        self.import_subject_csv_button = QPushButton("Import subject IDs from CSV/TSV")
        self.import_subject_csv_button.clicked.connect(self.import_subjects_from_csv)
        self.clear_subject_csv_button = QPushButton("Clear imported subjects")
        self.clear_subject_csv_button.clicked.connect(self.clear_imported_subjects)
        self.subject_csv_info = QLabel("No CSV imported")

        subject_details_layout.addWidget(QLabel("Subject prefix"), 0, 0)
        subject_details_layout.addWidget(self.subject_prefix, 0, 1)
        subject_details_layout.addWidget(QLabel("Number of digits"), 1, 0)
        subject_details_layout.addWidget(self.subject_digits, 1, 1)
        subject_details_layout.addWidget(QLabel("Default number of subjects"), 2, 0)
        subject_details_layout.addWidget(self.global_subject_count, 2, 1)
        subject_details_layout.addWidget(self.import_subject_csv_button, 3, 0)
        subject_details_layout.addWidget(self.clear_subject_csv_button, 3, 1)
        subject_details_layout.addWidget(self.subject_csv_info, 4, 0, 1, 2)

        subject_layout.addWidget(self.create_subject_folders_global)
        subject_layout.addWidget(subject_help)
        subject_layout.addWidget(self.subject_details)
        subject_box.setLayout(subject_layout)

        session_box = QGroupBox("Session configuration")
        session_layout = QVBoxLayout()
        session_layout.setContentsMargins(18, 12, 18, 18)
        session_layout.setSpacing(8)

        self.use_sessions = QCheckBox("Use session folders")
        self.use_sessions.setChecked(False)
        self.use_sessions.stateChanged.connect(self.update_session_config_visibility)

        session_help = QLabel(
            "When enabled, NIM creates ses-XX folders inside each subject folder for longitudinal or repeated-measure datasets."
        )
        session_help.setWordWrap(True)
        session_help.setObjectName("HintLabel")

        self.session_details = QWidget()
        session_details_layout = QGridLayout(self.session_details)
        session_details_layout.setContentsMargins(0, 0, 0, 0)
        session_details_layout.setHorizontalSpacing(12)
        session_details_layout.setVerticalSpacing(8)

        self.session_count = QSpinBox()
        self.session_count.setMinimum(1)
        self.session_count.setMaximum(1000)
        self.session_count.setValue(1)
        self.session_digits = QSpinBox()
        self.session_digits.setMinimum(1)
        self.session_digits.setMaximum(10)
        self.session_digits.setValue(2)

        session_details_layout.addWidget(QLabel("Number of sessions"), 0, 0)
        session_details_layout.addWidget(self.session_count, 0, 1)
        session_details_layout.addWidget(QLabel("Session digits"), 1, 0)
        session_details_layout.addWidget(self.session_digits, 1, 1)

        session_layout.addWidget(self.use_sessions)
        session_layout.addWidget(session_help)
        session_layout.addWidget(self.session_details)
        session_box.setLayout(session_layout)

        modality_selector_box = QGroupBox("Select modalities")
        modality_selector_layout = QVBoxLayout()
        modality_selector_layout.setContentsMargins(18, 12, 18, 18)
        modality_selector_layout.setSpacing(10)
        self.modality_checks = {}

        modality_groups = {
            "Magnetic Resonance Imaging (MRI)": ["anat", "func", "dwi", "fmap", "perf", "mrs"],
            "Positron Emission Tomography (PET)": ["pet"],
            "Microscopy": ["micr"],
            "X-Ray imaging": ["ct"],
            "Electrophysiology": ["eeg", "ieeg", "meg", "emg", "nirs"],
            "BIDS extensions": [
                "beh", "phenotype", "physio", "eyetrack", "motion",
                "wearables", "biomech", "ema", "digital", "mobile",
                "vr", "audio_behavior", "speech"
            ],
        }

        shown_modalities = set()
        for group_name, modality_keys in modality_groups.items():
            group_box = QGroupBox(group_name)
            group_layout = QGridLayout()
            group_layout.setContentsMargins(12, 12, 12, 12)
            group_layout.setHorizontalSpacing(12)
            group_layout.setVerticalSpacing(8)

            row = 0
            col = 0
            for key in modality_keys:
                if key not in BIDS_MODALITIES:
                    continue
                shown_modalities.add(key)
                cb = QCheckBox(BIDS_MODALITIES[key])
                cb.stateChanged.connect(self.rebuild_modality_config_boxes)
                cb.stateChanged.connect(self.refresh_dataset_architecture_preview)
                cb.stateChanged.connect(self.update_bep_visibility)
                self.modality_checks[key] = cb
                group_layout.addWidget(cb, row, col)
                col += 1
                if col > 1:
                    col = 0
                    row += 1

            group_box.setLayout(group_layout)
            modality_selector_layout.addWidget(group_box)

        remaining_modalities = [key for key in BIDS_MODALITIES.keys() if key not in shown_modalities]
        if remaining_modalities:
            group_box = QGroupBox("Other modalities")
            group_layout = QGridLayout()
            group_layout.setContentsMargins(12, 12, 12, 12)
            group_layout.setHorizontalSpacing(12)
            group_layout.setVerticalSpacing(8)

            row = 0
            col = 0
            for key in remaining_modalities:
                cb = QCheckBox(BIDS_MODALITIES[key])
                cb.stateChanged.connect(self.rebuild_modality_config_boxes)
                cb.stateChanged.connect(self.refresh_dataset_architecture_preview)
                cb.stateChanged.connect(self.update_bep_visibility)
                self.modality_checks[key] = cb
                group_layout.addWidget(cb, row, col)
                col += 1
                if col > 1:
                    col = 0
                    row += 1

            group_box.setLayout(group_layout)
            modality_selector_layout.addWidget(group_box)

        modality_selector_box.setLayout(modality_selector_layout)

        bep_box = QGroupBox("Derivative extension folders")
        bep_layout = QVBoxLayout()
        bep_layout.setContentsMargins(18, 12, 18, 18)
        bep_layout.setSpacing(8)

        derivative_info = QLabel(
            "Select derivative BEP-style folders to create inside derivatives/. "
            "This section is shown only when derivatives/ is selected in Database building blocks."
        )
        derivative_info.setWordWrap(True)
        derivative_info.setObjectName("HintLabel")

        self.bep_checks = {}

        derivative_grid = QGridLayout()
        derivative_grid.setContentsMargins(12, 12, 12, 12)
        derivative_grid.setHorizontalSpacing(12)
        derivative_grid.setVerticalSpacing(8)

        row = 0
        col = 0
        for key, record in DERIVATIVE_BEP_FOLDERS.items():
            label_text = f"{record['title']} / derivatives/{record['folder']}/"
            cb = QCheckBox(label_text)
            cb.setToolTip(key)
            cb.stateChanged.connect(self.refresh_dataset_architecture_preview)
            cb.stateChanged.connect(self.schedule_preview)
            self.bep_checks[key] = cb
            derivative_grid.addWidget(cb, row, col)

            col += 1
            if col > 1:
                col = 0
                row += 1

        bep_layout.addWidget(derivative_info)
        bep_layout.addLayout(derivative_grid)
        bep_box.setLayout(bep_layout)
        bep_box.setVisible(False)
        self.derivative_extension_box = bep_box

        global_entities_box = QGroupBox("Shared optional BIDS entities")
        global_entities_layout = QGridLayout()
        self.enable_shared_entities = QCheckBox("Configure shared BIDS entities for selected modalities")
        self.enable_shared_entities.setChecked(False)
        self.enable_shared_entities.stateChanged.connect(self.update_optional_dataset_sections)
        self.enable_shared_entities.stateChanged.connect(self.schedule_preview)

        self.shared_entities_details = QWidget()
        shared_entities_details_layout = QGridLayout(self.shared_entities_details)
        shared_entities_details_layout.setContentsMargins(0, 0, 0, 0)

        self.same_entities_all_modalities = QCheckBox("Use same task/acq/run/custom entities for all selected modalities")
        self.same_entities_all_modalities.setChecked(False)
        self.global_task = QLineEdit()
        self.global_task.setPlaceholderText("rest, memory, nback")
        self.global_acq = QLineEdit()
        self.global_acq.setPlaceholderText("7T, highres, tracer")
        self.global_runs = QSpinBox()
        self.global_runs.setMinimum(1)
        self.global_runs.setMaximum(1000)
        self.global_runs.setValue(1)
        self.global_extra_entities = QLineEdit()
        self.global_extra_entities.setPlaceholderText("rec-v1 desc-raw")
        self.apply_global_entities_button = QPushButton("Prefill selected modality boxes")
        self.apply_global_entities_button.clicked.connect(self.prefill_modality_boxes)
        shared_entities_details_layout.addWidget(self.same_entities_all_modalities, 0, 0, 1, 2)
        shared_entities_details_layout.addWidget(QLabel("task-"), 1, 0)
        shared_entities_details_layout.addWidget(self.global_task, 1, 1)
        shared_entities_details_layout.addWidget(QLabel("acq-"), 2, 0)
        shared_entities_details_layout.addWidget(self.global_acq, 2, 1)
        shared_entities_details_layout.addWidget(QLabel("Runs"), 3, 0)
        shared_entities_details_layout.addWidget(self.global_runs, 3, 1)
        shared_entities_details_layout.addWidget(QLabel("Extra entities"), 4, 0)
        shared_entities_details_layout.addWidget(self.global_extra_entities, 4, 1)
        shared_entities_details_layout.addWidget(self.apply_global_entities_button, 5, 0, 1, 2)

        global_entities_layout.addWidget(self.enable_shared_entities, 0, 0, 1, 2)
        global_entities_layout.addWidget(self.shared_entities_details, 1, 0, 1, 2)
        global_entities_box.setLayout(global_entities_layout)

        storage_box = QGroupBox("sourcedata and derivatives")
        storage_layout = QGridLayout()
        self.create_sourcedata = QCheckBox("Create sourcedata/")
        self.create_derivatives = QCheckBox("Create derivatives/")
        self.create_code_folder = QCheckBox("Create code/")
        self.create_sourcedata_subjects = QCheckBox("Use same subject/session structure inside sourcedata/")
        self.create_derivatives_subjects = QCheckBox("Use same subject/session structure inside derivatives/")
        self.create_code_folder.setChecked(False)
        self.create_sourcedata.setChecked(False)
        self.create_derivatives.setChecked(False)
        storage_layout.addWidget(self.create_sourcedata, 0, 0)
        storage_layout.addWidget(self.create_sourcedata_subjects, 0, 1)
        storage_layout.addWidget(self.create_derivatives, 1, 0)
        storage_layout.addWidget(self.create_derivatives_subjects, 1, 1)
        storage_layout.addWidget(self.create_code_folder, 2, 0)
        storage_box.setLayout(storage_layout)

        self.modality_config_container = QVBoxLayout()
        modality_config_wrapper = QGroupBox("Per-modality configuration")
        modality_config_layout = QVBoxLayout()
        modality_config_layout.setContentsMargins(18, 12, 18, 18)
        self.enable_per_modality_config = QCheckBox("Configure modality-specific entities and subject-folder behavior")
        self.enable_per_modality_config.setChecked(False)
        self.enable_per_modality_config.stateChanged.connect(self.update_optional_dataset_sections)
        self.enable_per_modality_config.stateChanged.connect(self.schedule_preview)
        self.per_modality_details = QWidget()
        self.per_modality_details.setLayout(self.modality_config_container)
        modality_config_layout.addWidget(self.enable_per_modality_config)
        modality_config_layout.addWidget(self.per_modality_details)
        modality_config_wrapper.setLayout(modality_config_layout)

        layout.addWidget(database_destination_box)
        layout.addWidget(multi_cohort_box)
        layout.addWidget(data_blocks_box)
        layout.addWidget(subject_box)
        layout.addWidget(session_box)
        layout.addWidget(modality_selector_box)
        layout.addWidget(bep_box)
        layout.addWidget(global_entities_box)
        # The old sourcedata/derivatives storage selector is kept internally for compatibility, but hidden from the current Dataset Setup UI.
        layout.addWidget(modality_config_wrapper)

        dataset_preview_box = QGroupBox("Dataset architecture preview")
        dataset_preview_layout = QVBoxLayout()
        dataset_preview_layout.setContentsMargins(18, 12, 18, 18)
        dataset_preview_layout.setSpacing(10)

        dataset_preview_controls = QHBoxLayout()
        self.dataset_preview_show_project = QCheckBox("project")
        self.dataset_preview_show_data = QCheckBox("data")
        self.dataset_preview_show_project.setChecked(False)
        self.dataset_preview_show_data.setChecked(True)
        self.dataset_preview_show_project.stateChanged.connect(self.refresh_dataset_architecture_preview)
        self.dataset_preview_show_data.stateChanged.connect(self.refresh_dataset_architecture_preview)
        self.create_dataset_preview_button = QPushButton("Build Dataset Structure")
        self.create_dataset_preview_button.setObjectName("CreateButton")
        self.create_dataset_preview_button.clicked.connect(self.confirm_and_create_study_structure)
        dataset_preview_controls.addWidget(self.dataset_preview_show_project)
        dataset_preview_controls.addWidget(self.dataset_preview_show_data)
        dataset_preview_controls.addStretch()
        dataset_preview_controls.addWidget(self.create_dataset_preview_button)

        dataset_preview_buttons = QHBoxLayout()
        self.export_dataset_markdown_button = QPushButton("Export Markdown")
        self.export_dataset_pdf_button = QPushButton("Export PDF")
        self.export_dataset_markdown_button.clicked.connect(self.export_dataset_architecture_markdown)
        self.export_dataset_pdf_button.clicked.connect(self.export_dataset_architecture_pdf)
        dataset_preview_buttons.addWidget(self.export_dataset_markdown_button)
        dataset_preview_buttons.addWidget(self.export_dataset_pdf_button)

        self.dataset_markdown_preview = QTextEdit()
        self.dataset_markdown_preview.setLineWrapMode(QTextEdit.WidgetWidth)
        self.dataset_markdown_preview.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.dataset_markdown_preview.setReadOnly(True)
        self.dataset_markdown_preview.setMinimumHeight(520)
        self.dataset_markdown_preview.setMaximumWidth(560)

        dataset_preview_layout.addLayout(dataset_preview_controls)
        dataset_preview_layout.addLayout(dataset_preview_buttons)
        dataset_preview_layout.addWidget(self.dataset_markdown_preview)
        dataset_preview_box.setLayout(dataset_preview_layout)
        dataset_preview_box.setMaximumWidth(520)
        dataset_preview_box.setMinimumWidth(420)

        layout.addStretch()
        scroll.setWidget(content)
        outer.addWidget(scroll, 3)
        outer.addWidget(dataset_preview_box, 1)
        self.study_tab.setLayout(outer)
        self.update_optional_dataset_sections()
        self.update_subject_config_visibility()
        self.update_session_config_visibility()
        self.update_bep_visibility()
        self.update_derivative_extension_visibility()
        self.refresh_dataset_architecture_preview()

    def update_bep_visibility(self):
        self.update_derivative_extension_visibility()

    def update_derivative_extension_visibility(self):
        if not hasattr(self, "derivative_extension_box"):
            return

        visible = (
            hasattr(self, "include_derivatives_block")
            and self.safe_is_checked(self.include_derivatives_block)
        )

        self.derivative_extension_box.setVisible(visible)
        self.refresh_dataset_architecture_preview()

    def refresh_dataset_architecture_preview(self):
        if not hasattr(self, "dataset_markdown_preview"):
            return
        parts = []
        if hasattr(self, "dataset_preview_show_project") and self.dataset_preview_show_project.isChecked():
            parts.append(self.generate_project_architecture_markdown())
        if not hasattr(self, "dataset_preview_show_data") or self.dataset_preview_show_data.isChecked():
            parts.append(self.generate_dataset_architecture_markdown())
        scrollbar = self.dataset_markdown_preview.verticalScrollBar()
        scroll_value = scrollbar.value()
        self.dataset_markdown_preview.setPlainText((chr(10) + chr(10)).join(parts))
        scrollbar.setValue(scroll_value)

    def export_dataset_architecture_markdown(self):
        text = self.dataset_markdown_preview.toPlainText().strip()
        if not text:
            QMessageBox.warning(self, "Nothing to export", "Generate a dataset architecture preview first.")
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Dataset Architecture",
            "dataset_architecture.md",
            "Markdown files (*.md);;Text files (*.txt)"
        )
        if not path:
            return
        Path(path).write_text(text, encoding="utf-8")
        QMessageBox.information(self, "Export complete", "Dataset architecture exported successfully.")

    def export_dataset_architecture_pdf(self):
        text = self.dataset_markdown_preview.toPlainText().strip()
        if not text:
            QMessageBox.warning(self, "Nothing to export", "Generate a dataset architecture preview first.")
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Dataset Architecture PDF",
            "dataset_architecture.pdf",
            "PDF files (*.pdf)"
        )
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path = path + ".pdf"

        html = "<pre>" + text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;") + "</pre>"
        document = QTextDocument()
        document.setHtml(html)
        printer = QPrinter(QPrinter.HighResolution)
        printer.setOutputFormat(QPrinter.PdfFormat)
        printer.setOutputFileName(path)
        document.print_(printer)
        QMessageBox.information(self, "Export complete", "Dataset architecture PDF exported successfully.")

    def update_subject_config_visibility(self):
        if hasattr(self, "subject_details"):
            self.subject_details.setVisible(self.create_subject_folders_global.isChecked())
        self.schedule_preview()

    def update_session_config_visibility(self):
        if hasattr(self, "session_details"):
            self.session_details.setVisible(self.use_sessions.isChecked())
        self.schedule_preview()

    def update_multi_cohort_visibility(self):
        if hasattr(self, "multi_cohort_details"):
            self.multi_cohort_details.setVisible(self.use_multiple_cohorts.isChecked())
        self.refresh_dataset_architecture_preview()

    def rebuild_cohort_name_fields(self):
        if not hasattr(self, "cohort_names_container"):
            return

        while self.cohort_names_container.count():
            item = self.cohort_names_container.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)

        self.cohort_name_fields = []
        count = self.cohort_count.value() if hasattr(self, "cohort_count") else 2
        for idx in range(1, count + 1):
            field = QLineEdit()
            field.setPlaceholderText(f"dataset_{idx:02d}")
            field.setText(f"dataset_{idx:02d}")
            field.textChanged.connect(self.schedule_preview)
            field.textChanged.connect(self.refresh_dataset_architecture_preview)
            self.cohort_name_fields.append(field)
            self.cohort_names_container.addWidget(field)

        self.refresh_dataset_architecture_preview()

    def update_optional_dataset_sections(self):
        if hasattr(self, "shared_entities_details"):
            self.shared_entities_details.setVisible(self.enable_shared_entities.isChecked())
        if hasattr(self, "per_modality_details"):
            self.per_modality_details.setVisible(self.enable_per_modality_config.isChecked())
        self.refresh_dataset_architecture_preview()

    def browse_database_parent_path(self):
        folder = QFileDialog.getExistingDirectory(self, "Select root path where Data folder should be created")
        if folder:
            self.database_parent_path.setText(folder)
            self.database_location_mode.setCurrentText("Browse another root path")
            self.schedule_preview()

    def update_database_destination_visibility(self):
        if not hasattr(self, "use_current_project_path"):
            return

        current_project_available = self.last_project_root is not None
        self.use_current_project_path.setEnabled(current_project_available)

        if not current_project_available:
            self.use_current_project_path.setChecked(False)
            if hasattr(self, "database_project_warning"):
                self.database_project_warning.setVisible(True)
        else:
            if hasattr(self, "database_project_warning"):
                self.database_project_warning.setVisible(False)

        use_project_builder = self.use_current_project_path.isChecked() and current_project_available

        if use_project_builder:
            self.database_parent_path.setText(str(self.last_project_root))

        self.database_parent_path.setEnabled(not use_project_builder)
        self.database_browse_button.setEnabled(not use_project_builder)
        self.schedule_preview()

    def rebuild_modality_config_boxes(self):
        selected = self.get_selected_modalities()
        for key in list(self.modality_boxes.keys()):
            if key not in selected:
                box = self.modality_boxes.pop(key)
                box.setParent(None)
        for key in selected:
            if key not in self.modality_boxes:
                box = ModalityConfigBox(key, BIDS_MODALITIES[key])
                box.create_subject_folders.setChecked(
                    self.create_subject_folders_global.isChecked() and key in BIDS_SUBJECT_LEVEL_DATATYPES
                )
                if self.same_entities_all_modalities.isChecked():
                    box.apply_global_entities(
                        self.global_task.text().strip(),
                        self.global_acq.text().strip(),
                        self.global_runs.value(),
                        self.global_extra_entities.text().strip()
                    )
                self.modality_boxes[key] = box
                self.modality_config_container.addWidget(box)

                widget_types = [QLineEdit, QTextEdit, QCheckBox, QSpinBox, QComboBox]
                for widget_type in widget_types:
                    for widget in box.findChildren(widget_type):
                        self.connect_widget_preview(widget)
        self.schedule_preview()

    def prefill_modality_boxes(self):
        for box in self.modality_boxes.values():
            box.apply_global_entities(
                self.global_task.text().strip(),
                self.global_acq.text().strip(),
                self.global_runs.value(),
                self.global_extra_entities.text().strip()
            )
        self.schedule_preview()

    def import_subjects_from_csv(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select CSV/TSV file", "", "CSV/TSV Files (*.csv *.tsv);;All Files (*)")
        if not path:
            return
        try:
            delimiter = "	" if path.lower().endswith(".tsv") else ","
            with open(path, newline="", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f, delimiter=delimiter)
                columns = reader.fieldnames or []
                if not columns:
                    raise ValueError("No columns found in CSV/TSV.")
                column = self.ask_column(columns)
                if column is None:
                    return
                subjects = [str(row.get(column, "")).strip() for row in reader if str(row.get(column, "")).strip()]
            if not subjects:
                raise ValueError("Selected column does not contain subject IDs.")
            self.imported_subjects = subjects
            self.global_subject_count.setValue(len(subjects))
            for box in self.modality_boxes.values():
                if not box.custom_subjects.isChecked():
                    box.subject_count.setValue(len(subjects))
            self.subject_csv_info.setText(f"Imported {len(subjects)} subject IDs from {Path(path).name}")
            self.schedule_preview()
        except Exception as e:
            QMessageBox.critical(self, "CSV import error", str(e))

    def clear_imported_subjects(self):
        self.imported_subjects = []
        self.subject_csv_info.setText("No CSV imported")
        self.schedule_preview()

    def ask_column(self, columns):
        box = QMessageBox(self)
        box.setWindowTitle("Select subject ID column")
        box.setText("Select the column containing subject IDs.")
        combo = QComboBox()
        combo.addItems(columns)
        box.layout().addWidget(combo, 1, 1)
        box.setStandardButtons(QMessageBox.Ok | QMessageBox.Cancel)
        result = box.exec()
        if result == QMessageBox.Ok:
            return combo.currentText()
        return None
