"""Dataset Setup: portable study packages or standalone BIDS skeletons."""
import csv
try:
    from PySide6.QtWidgets import QTableWidget, QTableWidgetItem
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QColor, QBrush
except ImportError:
    from PySide2.QtWidgets import QTableWidget, QTableWidgetItem
    from PySide2.QtCore import Qt
    from PySide2.QtGui import QColor, QBrush
from .design import coverage_enabled
from nim_studio.core.compat import (Path, QCheckBox, QComboBox, QFileDialog, QGridLayout,
    QGroupBox, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QScrollArea,
    QSpinBox, QTextEdit, QVBoxLayout, QWidget, QDialog, QDialogButtonBox)
from nim_studio.standards.bids_extensions import DERIVATIVE_BEP_FOLDERS
from nim_studio.modules.project_setup.profiles import COMPACT as PROJECT_BRANCHES, PROJECT_BRANCH_RATIONALE
STUDY_BRANCHES = {k:v for k,v in PROJECT_BRANCHES.items() if k != "data"}
STUDY_BRANCH_RATIONALE = PROJECT_BRANCH_RATIONALE
from nim_studio.modules.project_setup.widgets import ResearchComponentCard, architecture_link
from nim_studio.standards.bids_modalities import BIDS_MODALITIES
from nim_studio.modules.dataset_setup.plan import RAW_TYPES, bids_labels
from nim_studio.ui.widgets.modality_config import ModalityConfigBox
from nim_studio.ui.styles.components import hint, page_heading
from nim_studio.modules.project_setup.preview import configure_preview, update_preview, create_setup_splitter, export_preview

def spin(minimum, maximum, value):
    w = QSpinBox()
    w.setRange(minimum, maximum)
    w.setValue(value)
    w.setMaximumWidth(110)
    return w

def checkbox(text, checked=False):
    w = QCheckBox(text)
    w.setChecked(checked)
    return w

def field_label(text, widget):
    label = QLabel(text + ("  ⓘ" if widget.toolTip() else ""))
    label.setToolTip(widget.toolTip())
    label.setBuddy(widget)
    return label

def collapsible_body(parent_layout, title, body, expanded=False):
    button = QPushButton(title + (" ▾" if expanded else " ▸"))
    button.setCheckable(True)
    button.setChecked(expanded)
    body.setVisible(expanded)
    button.toggled.connect(body.setVisible)
    button.toggled.connect(lambda checked: button.setText(title + (" ▾" if checked else " ▸")))
    parent_layout.addWidget(button)
    parent_layout.addWidget(body)
    return button

class DatasetViewMixin:
    def build_study_tab(self):
        outer = QVBoxLayout(self.study_tab)
        outer.addWidget(page_heading("Dataset Setup",
            "Build a structural scaffold for one or more studies. Preview exact paths before writing anything."))
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        layout = QVBoxLayout(content)
        scroll.setWidget(content)

        destination = QGroupBox("1 · Dataset location")
        grid = QGridLayout(destination)
        self.dataset_layout = QComboBox()
        self.dataset_layout.addItems(["BIDS study dataset", "Standalone BIDS root", "Legacy study package (raw_bids)"])
        self.dataset_mode = QComboBox()
        self.dataset_mode.addItems(["Create new dataset/cohort", "Add to existing data parent", "Edit or extend existing dataset"])
        self.use_current_project_path = checkbox("Use current Project Setup path")
        self.use_current_project_path.setEnabled(self.last_project_root is not None)
        self.database_parent_path = QLineEdit()
        self.database_parent_path.setPlaceholderText("Select an existing parent directory")
        self.database_browse_button = QPushButton("Browse…")
        self.database_browse_button.clicked.connect(self.browse_database_parent_path)
        self.dataset_container_name = QLineEdit("dataset_01")
        self.dataset_name_label = QLabel("Dataset name")
        self.use_multiple_cohorts = checkbox("Create multiple named datasets/cohorts")
        self.cohort_count = spin(2, 100, 2)
        self.multi_cohort_details = QWidget()
        multi = QVBoxLayout(self.multi_cohort_details)
        cohort_head = QHBoxLayout()
        cohort_head.addWidget(QLabel("Cohort N"))
        cohort_head.addWidget(self.cohort_count)
        cohort_head.addStretch()
        multi.addLayout(cohort_head)
        self.cohort_names_container = QVBoxLayout()
        multi.addLayout(self.cohort_names_container)
        self.cohort_name_fields = []
        self.cohort_subject_counts = []
        self.cohort_rows = []
        self.design_coverage = {}
        grid.addWidget(QLabel("Placement"), 0, 0)
        grid.addWidget(self.dataset_layout, 0, 1, 1, 2)
        grid.addWidget(QLabel("Action"), 1, 0)
        grid.addWidget(self.dataset_mode, 1, 1, 1, 2)
        grid.addWidget(self.use_current_project_path, 2, 1, 1, 2)
        grid.addWidget(QLabel("Parent folder"), 3, 0)
        grid.addWidget(self.database_parent_path, 3, 1)
        grid.addWidget(self.database_browse_button, 3, 2)
        grid.addWidget(self.dataset_name_label, 4, 0)
        grid.addWidget(self.dataset_container_name, 4, 1, 1, 2)
        grid.addWidget(hint("Study: data/<name>/rawbids/. Standalone: <name>/. Legacy: data/<name>/raw_bids/. For an existing BIDS root, choose Standalone and enter its parent and name."), 7, 0, 1, 3)
        layout.addWidget(destination)

        blocks = QGroupBox("6 · Building blocks")
        b = QVBoxLayout(blocks)
        self.include_raw_bids_block = checkbox("BIDS root + metadata stubs", True)
        self.include_sourcedata_block = checkbox("sourcedata/ · original device or vendor exports")
        self.include_derivatives_block = checkbox("derivatives/ · processing outputs")
        self.include_analysis_block = checkbox("Project analysis/ · results")
        self.include_workspace_block = checkbox("Project workspaces/ · exploratory work")
        for cb in (self.include_raw_bids_block, self.include_sourcedata_block,
                   self.include_derivatives_block, self.include_analysis_block, self.include_workspace_block):
            b.addWidget(cb)
        self.root_support_checks = {name: checkbox(name + "/") for name in ("code", "stimuli", "phenotype")}
        support_row = QHBoxLayout()
        for cb in self.root_support_checks.values():
            support_row.addWidget(cb)
        b.addLayout(support_row)
        b.addWidget(hint("Source and derivative folders are siblings of rawbids/ in study placement; inside the root in standalone placement. Project-wide analysis stays outside BIDS."))
        layout.addWidget(blocks)
        self.study_support_box = QGroupBox("Study academic organization (optional)")
        sp = QVBoxLayout(self.study_support_box)
        self.study_readme = checkbox("Study README", True)
        sp.addWidget(self.study_readme)
        sp.addWidget(hint("Attach study-specific academic components to each named study package. These folders are siblings of the raw dataset, never part of the BIDS root. Shared materials can remain at project level."))
        sp.addWidget(architecture_link())
        self.study_branch_checks = {}
        self.study_component_cards = {}
        study_options = QPushButton("Customize study components ▸")
        study_options.setCheckable(True)
        self.study_selection_summary = hint("No study-specific components selected")
        sp.addWidget(self.study_selection_summary)
        sp.addWidget(study_options)
        study_details = QWidget()
        study_layout = QVBoxLayout(study_details)
        study_layout.setContentsMargins(0, 0, 0, 0)
        for name, children in STUDY_BRANCHES.items():
            card = ResearchComponentCard(name.capitalize(), STUDY_BRANCH_RATIONALE[name],
                                         children, selected=False, defaults=())
            self.study_branch_checks[name] = card.component
            self.study_component_cards[name] = card
            card.component.toggled.connect(self.update_study_component_summary)
            study_layout.addWidget(card)
        study_details.hide()
        study_options.toggled.connect(study_details.setVisible)
        study_options.toggled.connect(lambda checked: study_options.setText(
            "Customize study components ▾" if checked else "Customize study components ▸"))
        sp.addWidget(study_details)
        layout.addWidget(self.study_support_box)

        subjects = QGroupBox("2 · Study design")
        s = QVBoxLayout(subjects)
        grid.addWidget(self.use_multiple_cohorts, 5, 0, 1, 3)
        grid.addWidget(self.multi_cohort_details, 6, 0, 1, 3)
        self.create_subject_folders_global = checkbox("Create participant and modality folders", True)
        s.addWidget(self.create_subject_folders_global)
        self.subject_details = QWidget()
        design_columns = QGridLayout(self.subject_details)
        participant_card = QGroupBox("Participants")
        g = QGridLayout(participant_card)
        session_card = QGroupBox("Sessions")
        session_card_layout = QVBoxLayout(session_card)
        design_columns.addWidget(participant_card, 0, 0)
        design_columns.addWidget(session_card, 0, 1)
        design_columns.setColumnStretch(0, 1)
        design_columns.setColumnStretch(1, 1)
        self.subject_prefix = QLineEdit("sub")
        self.subject_prefix.setReadOnly(True)
        self.subject_digits = spin(1, 10, 3)
        self.global_subject_count = spin(1, 100000, 1)
        self.import_subject_csv_button = QPushButton("Import IDs (CSV/TSV)…")
        self.clear_subject_csv_button = QPushButton("Clear imported IDs")
        self.subject_csv_info = hint("No IDs imported; sequential pseudonymous labels")
        self.global_subject_count.setToolTip("Number of participants generated per cohort by default.")
        self.subject_digits.setToolTip("Minimum numeric digits, e.g. 3 gives sub-001.")
        g.addWidget(field_label("Subject N", self.global_subject_count), 0, 0)
        g.addWidget(self.global_subject_count, 0, 1)
        g.addWidget(field_label("ID digits", self.subject_digits), 1, 0)
        g.addWidget(self.subject_digits, 1, 1)
        self.use_sessions = checkbox("Use session folders")
        session_card_layout.addWidget(self.use_sessions)
        self.session_details = QWidget()
        sg = QGridLayout(self.session_details)
        self.session_count = spin(1, 1000, 2)
        self.session_digits = spin(1, 10, 2)
        self.session_label_fields = []
        self.session_label_rows = []
        self.session_count.setToolTip("Number of automatically numbered sessions, unless custom labels are supplied.")
        self.session_digits.setToolTip("Minimum session digits, e.g. 2 gives ses-01.")
        sg.addWidget(QLabel("Session N"), 0, 0)
        sg.addWidget(self.session_count, 0, 1)
        sg.addWidget(QLabel("Session digits"), 1, 0)
        sg.addWidget(self.session_digits, 1, 1)
        self.session_label_layout = QVBoxLayout()
        sg.addLayout(self.session_label_layout, 2, 0, 1, 2)
        add_session = QPushButton("Add custom session label")
        add_session.setToolTip("Custom labels replace automatic session numbering; each row is one session.")
        add_session.clicked.connect(lambda: self.add_custom_session())
        sg.addWidget(add_session, 3, 0, 1, 2)
        session_card_layout.addWidget(self.session_details)
        session_card_layout.addStretch()
        self.custom_subject_labels = QLineEdit()
        self.custom_subject_labels.setPlaceholderText("Optional prefix, e.g. CTRL")
        self.custom_subject_labels.setToolTip("Letters/numbers before the automatically generated numeric ID. Imported IDs override this.")
        self.import_subject_csv_button.setToolTip("CSV/TSV with one column headed subject_id or participant_id; one pseudonymous ID per row. Leading zeros preserved. Imported IDs are used in every cohort.")
        g.addWidget(field_label("ID prefix", self.custom_subject_labels), 2, 0)
        g.addWidget(self.custom_subject_labels, 2, 1)
        g.addWidget(self.import_subject_csv_button, 3, 0)
        g.addWidget(self.clear_subject_csv_button, 3, 1)
        g.addWidget(self.subject_csv_info, 4, 0, 1, 2)
        self.subject_id_preview = hint("Participant ID preview")
        self.subject_id_preview.setWordWrap(True)
        design_columns.addWidget(self.subject_id_preview, 1, 0, 1, 2)
        full_ids = QPushButton("Review all participant IDs…")
        full_ids.clicked.connect(self.show_all_design_ids)
        design_columns.addWidget(full_ids, 2, 0, 1, 2)
        s.addWidget(self.subject_details)
        s.addWidget(hint("Use pseudonymous identifiers only. Imported labels are checked and receive the sub- prefix if needed. No recordings are generated."))
        layout.addWidget(subjects)

        modalities = QGroupBox("3 · Data types")
        m = QVBoxLayout(modalities)
        self.modality_checks = {}
        groups = [
            ("MRI", ["anat", "func", "dwi", "fmap", "perf", "mrs"]),
            ("PET and microscopy", ["pet", "micr"]),
            ("Electrophysiology and optical", ["eeg", "ieeg", "meg", "emg", "nirs"]),
            ("Behavior, motion and tables", ["beh", "motion", "phenotype"]),
            ("Other research data · stored in sourcedata, not BIDS data types",
             [k for k in BIDS_MODALITIES if k not in RAW_TYPES and k != "phenotype"] + ["stimulation"]),
        ]
        for heading, keys in groups:
            modality_group = QGroupBox(heading)
            grid = QGridLayout(modality_group)
            for i, key in enumerate(keys):
                label, _, detail = BIDS_MODALITIES.get(key, "Stimulation / stimulation (Non-invasive stimulation, e.g. tDCS/TMS source records)").partition(" (")
                cb = checkbox(label)
                cb.setToolTip(detail.removesuffix(")"))
                cb.setAccessibleDescription(detail.removesuffix(")"))
                self.modality_checks[key] = cb
                grid.addWidget(cb, i//2, i%2)
            m.addWidget(modality_group)
        m.addWidget(hint("Hover over a modality for examples. Some listed examples are derived data, not raw BIDS suffixes."))
        m.addWidget(hint("Phenotype is at the dataset root. Physiology and eye tracking require recording-context-specific BIDS placement; source files are staged here, not converted."))
        layout.addWidget(modalities)

        self.derivative_extension_box = QGroupBox("8 · Derivative pipeline folders (optional)")
        d = QVBoxLayout(self.derivative_extension_box)
        d.addWidget(hint("Convenient NIM folder names inspired by research workflows; not required BEP directories. Pipeline metadata must be supplied by the actual workflow."))
        self.bep_checks = {}
        for key, record in DERIVATIVE_BEP_FOLDERS.items():
            cb = checkbox(record["folder"])
            cb.setToolTip(record["title"] + " · " + key)
            self.bep_checks[key] = cb
            d.addWidget(cb)
        self.custom_pipeline_names = QLineEdit()
        self.custom_pipeline_names.setPlaceholderText("Custom pipelines, comma-separated (e.g. fmriprep, qsiprep)")
        d.addWidget(self.custom_pipeline_names)
        layout.addWidget(self.derivative_extension_box)

        advanced = QGroupBox("5 · Advanced planning (optional)")
        a = QVBoxLayout(advanced)
        self.enable_shared_entities = checkbox("Shared acquisition context")
        self.global_acquisition_card = QGroupBox("Acquisitions and BIDS entities")
        acquisition_layout = QVBoxLayout(self.global_acquisition_card)
        self.shared_entities_details = QWidget()
        g = QGridLayout(self.shared_entities_details)
        self.same_entities_all_modalities = checkbox("Prefill newly selected modality configurations")
        self.global_task, self.global_acq, self.global_extra_entities = QLineEdit(), QLineEdit(), QLineEdit()
        self.global_runs = spin(1, 1000, 1)
        self.global_run_digits = spin(1, 10, 2)
        self.global_runs.setToolTip("Number of repetitions; run entity shown when greater than one.")
        self.global_run_digits.setToolTip("Minimum digits for run numbering.")
        for i, (label, widget) in enumerate([("Task", self.global_task), ("Acquisition", self.global_acq),
                                             ("Run N", self.global_runs), ("Other context", self.global_extra_entities)]):
            g.addWidget(QLabel(label), i, 0)
            g.addWidget(widget, i, 1)
        g.addWidget(QLabel("Run digits"), 6, 0)
        g.addWidget(self.global_run_digits, 6, 1)
        g.addWidget(self.same_entities_all_modalities, 4, 0, 1, 2)
        self.apply_global_entities_button = QPushButton("Prefill selected modality settings")
        g.addWidget(self.apply_global_entities_button, 5, 0, 1, 2)
        self.enable_per_modality_config = checkbox("Customize participant coverage per BIDS data type")
        self.per_modality_details = QWidget()
        self.modality_config_container = QVBoxLayout(self.per_modality_details)
        acquisition_layout.addWidget(self.enable_shared_entities)
        acquisition_layout.addWidget(self.shared_entities_details)
        s.addWidget(self.global_acquisition_card)
        self.design_visits = QTableWidget()
        self.design_visits.setMaximumHeight(180)
        self.design_visits.setToolTip("Visits apply to the selected cohort; participant exceptions may override them.")
        overview = QGroupBox("Study design overview · cohort × session")
        overview_layout = QVBoxLayout(overview)
        overview_layout.addWidget(hint("Uncheck visits that are not planned."))
        overview_layout.addWidget(self.design_visits)
        s.addWidget(overview)
        self.design_visits.itemChanged.connect(self.change_design_coverage)
        advanced_body = QWidget()
        advanced_layout = QVBoxLayout(advanced_body)
        advanced_layout.addWidget(self.enable_per_modality_config)
        advanced_layout.addWidget(self.per_modality_details)
        collapsible_body(a, "Per-modality settings", advanced_body)
        a.addWidget(hint("Task/acq/run values produce virtual filename examples, never actual recordings or guaranteed BIDS filenames."))
        layout.addWidget(advanced)
        coverage = QGroupBox("4 · Acquisition coverage")
        c = QVBoxLayout(coverage)
        self.design_cohort = QComboBox()
        self.design_scope = QComboBox()
        self.design_scope.addItems(["Cohort defaults", "Participant exceptions"])
        self.design_page = spin(1, 1, 1)
        coverage_controls = QGridLayout()
        for i, (label, w) in enumerate((("Cohort", self.design_cohort), ("Scope", self.design_scope), ("Page (50 rows)", self.design_page))):
            coverage_controls.addWidget(QLabel(label), 0, i)
            coverage_controls.addWidget(w, 1, i)
            self.connect_widget_preview(w)
        c.addLayout(coverage_controls)
        self.design_matrix = QTableWidget()
        self.design_matrix.setMinimumHeight(190)
        self.design_matrix.itemChanged.connect(self.change_design_coverage)
        c.addWidget(self.design_matrix)
        c.addWidget(hint("Participant exceptions override cohort defaults. Modality count limits below still apply."))
        reset = QPushButton("Reset coverage overrides")
        reset.clicked.connect(self.reset_design_coverage)
        c.addWidget(reset)
        for w in (subjects, modalities, advanced, blocks, self.study_support_box, self.derivative_extension_box):
            layout.removeWidget(w)
        for w in (subjects, modalities, coverage, advanced):
            layout.addWidget(w)
        organization = QGroupBox("6 · Dataset organization")
        org = QVBoxLayout(organization)
        org.addWidget(blocks)
        blocks.setTitle("Building blocks")
        org.addWidget(self.study_support_box)
        org.addWidget(self.derivative_extension_box)
        self.derivative_extension_box.setTitle("Derivative pipeline folders (optional)")
        layout.addWidget(organization)
        layout.addStretch()

        preview = QGroupBox("Live architecture preview")
        p = QVBoxLayout(preview)
        self.dataset_preview_status = hint("No files written")
        self.dataset_preview_status.setWordWrap(True)
        p.addWidget(self.dataset_preview_status)
        self.dataset_preview_show_project = checkbox("Include matching project plan (context only)")
        p.addWidget(self.dataset_preview_show_project)
        self.dataset_markdown_preview = QTextEdit()
        configure_preview(self.dataset_markdown_preview)
        p.addWidget(self.dataset_markdown_preview, 1)
        exports = QHBoxLayout()
        self.export_dataset_markdown_button = QPushButton("Full Markdown")
        self.export_dataset_markdown_button.setToolTip("Export the complete dataset plan, without the optional project context.")
        self.export_dataset_pdf_button = QPushButton("Preview PDF")
        self.export_dataset_markdown_button.clicked.connect(self.export_dataset_architecture_markdown)
        self.export_dataset_pdf_button.clicked.connect(self.export_dataset_architecture_pdf)
        exports.addWidget(self.export_dataset_markdown_button)
        exports.addWidget(self.export_dataset_pdf_button)
        p.addLayout(exports)
        self.create_dataset_preview_button = QPushButton("Review and build dataset")
        self.create_dataset_preview_button.setObjectName("CreateButton")
        self.create_dataset_preview_button.clicked.connect(self.confirm_and_create_study_structure)
        p.addWidget(self.create_dataset_preview_button)
        self.dataset_handoff_box = QGroupBox("Continue with a built BIDS dataset")
        h = QVBoxLayout(self.dataset_handoff_box)
        self.dataset_handoff_root = QComboBox()
        h.addWidget(self.dataset_handoff_root)
        for label, destination in (("Populate with BIDS Transformer", "transformer"),
                                   ("Edit metadata / manifest", "metadata"),
                                   ("Assess in Data Management", "management")):
            button = QPushButton(label)
            button.clicked.connect(lambda checked=False, module=destination: self.handoff_dataset(module))
            h.addWidget(button)
        self.dataset_handoff_box.hide()
        p.addWidget(self.dataset_handoff_box)
        self.dataset_setup_splitter = create_setup_splitter(scroll, preview)
        outer.addWidget(self.dataset_setup_splitter, 1)

        self.database_parent_path.textChanged.connect(self.schedule_preview)
        self.use_current_project_path.toggled.connect(self.update_database_destination_visibility)
        self.dataset_layout.currentIndexChanged.connect(self.update_database_destination_visibility)
        self.use_multiple_cohorts.toggled.connect(self.update_multi_cohort_visibility)
        self.cohort_count.valueChanged.connect(self.rebuild_cohort_name_fields)
        for cb in (self.include_raw_bids_block, self.include_derivatives_block,
                   self.create_subject_folders_global, self.use_sessions,
                   self.enable_shared_entities, self.enable_per_modality_config):
            cb.toggled.connect(self.update_optional_dataset_sections)
        for cb in self.modality_checks.values():
            cb.toggled.connect(self.rebuild_modality_config_boxes)
        self.import_subject_csv_button.clicked.connect(self.import_subjects_from_csv)
        self.clear_subject_csv_button.clicked.connect(self.clear_imported_subjects)
        self.apply_global_entities_button.clicked.connect(self.prefill_modality_boxes)
        self.rebuild_cohort_name_fields()
        self.update_multi_cohort_visibility()
        self.update_database_destination_visibility()
        self.update_optional_dataset_sections()
        self.refresh_dataset_architecture_preview()

    def update_study_component_summary(self, *_):
        names = [name.capitalize() for name, cb in self.study_branch_checks.items() if cb.isChecked()]
        self.study_selection_summary.setText("Included: " + ", ".join(names) if names else "No study-specific components selected")

    def browse_database_parent_path(self):
        folder = QFileDialog.getExistingDirectory(self, "Select existing parent directory")
        if folder:
            self.use_current_project_path.setChecked(False)
            self.database_parent_path.setText(folder)

    def update_database_destination_visibility(self):
        package = self.use_project_package()
        available = self.last_project_root is not None and package
        self.use_current_project_path.setEnabled(available)
        if not available:
            self.use_current_project_path.setChecked(False)
        use_project = available and self.use_current_project_path.isChecked()
        if use_project:
            self.database_parent_path.setText(str(self.last_project_root))
        self.database_parent_path.setEnabled(not use_project)
        self.database_browse_button.setEnabled(not use_project)
        for cb in (self.include_analysis_block, self.include_workspace_block):
            cb.setEnabled(package)
            if not package:
                cb.setChecked(False)
        self.dataset_preview_show_project.setEnabled(package)
        if not package:
            self.include_raw_bids_block.setChecked(True)
        self.include_raw_bids_block.setEnabled(package)
        self.study_support_box.setVisible(package)
        self.schedule_preview()

    def update_multi_cohort_visibility(self):
        multiple = self.use_multiple_cohorts.isChecked()
        self.multi_cohort_details.setVisible(multiple)
        self.dataset_container_name.setVisible(not multiple)
        self.dataset_name_label.setVisible(not multiple)
        self.schedule_preview()

    def rebuild_cohort_name_fields(self):
        count = self.cohort_count.value()
        while len(self.cohort_name_fields) > count:
            self.cohort_name_fields.pop()
            self.cohort_subject_counts.pop()
            row = self.cohort_rows.pop()
            self.cohort_names_container.removeWidget(row)
            row.deleteLater()
        while len(self.cohort_name_fields) < count:
            row = QWidget()
            line = QHBoxLayout(row)
            name = QLineEdit(f"dataset_{len(self.cohort_name_fields)+1:02d}")
            n = spin(0, 100000, 0)
            n.setSpecialValueText("Shared Subject N")
            n.setToolTip("Subject N for this cohort; zero uses the shared Subject N. Imported IDs take precedence for every cohort.")
            for w in (name, n):
                line.addWidget(w)
                self.connect_widget_preview(w)
            self.cohort_name_fields.append(name)
            self.cohort_subject_counts.append(n)
            self.cohort_rows.append(row)
            self.cohort_names_container.addWidget(row)
        self.schedule_preview()

    def add_custom_session(self):
        row = QWidget()
        lay = QHBoxLayout(row)
        field = QLineEdit(f"{len(self.session_label_fields)+1:02d}")
        delete = QPushButton("Remove")
        lay.addWidget(field)
        lay.addWidget(delete)
        self.session_label_fields.append(field)
        self.session_label_rows.append(row)
        self.session_label_layout.addWidget(row)
        self.connect_widget_preview(field)
        def remove():
            self.session_label_fields.remove(field)
            self.session_label_rows.remove(row)
            self.session_label_layout.removeWidget(row)
            row.deleteLater()
            self.schedule_preview()
        delete.clicked.connect(remove)
        self.schedule_preview()

    def show_all_design_ids(self):
        try:
            cohorts = self.get_cohort_subjects()
        except ValueError as exc:
            QMessageBox.warning(self, "Participant IDs", str(exc))
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("Participant ID review")
        dialog.resize(640, 480)
        lay = QVBoxLayout(dialog)
        text = QTextEdit()
        text.setReadOnly(True)
        text.setPlainText("\n\n".join(name + " · " + str(len(ids)) + " IDs\n" + "\n".join(ids) for name, ids in cohorts.items()))
        lay.addWidget(text)
        close = QPushButton("Close")
        close.clicked.connect(dialog.accept)
        lay.addWidget(close)
        dialog.exec()

    def reset_design_coverage(self):
        self.design_coverage.clear()
        self.schedule_preview()

    def change_design_coverage(self, item):
        key = item.data(Qt.UserRole)
        if key is not None:
            self.design_coverage[tuple(key)] = item.checkState() == Qt.Checked
            self.schedule_preview()

    def refresh_design_matrices(self):
        cohorts = self.get_cohort_subjects()
        self.subject_id_preview.setText("\n".join(f"{n}: {len(ids)} IDs · " + ", ".join(ids[:8]) + (" …" if len(ids)>8 else "") for n,ids in cohorts.items()))
        sessions = self.get_session_ids_for_structure()
        self.session_count.setEnabled(not self.session_label_fields)
        self.session_digits.setEnabled(not self.session_label_fields)
        mods = [m for m in self.get_selected_modalities() if m in RAW_TYPES]
        combo = self.design_cohort
        old = combo.currentText()
        if [combo.itemText(i) for i in range(combo.count())] != list(cohorts):
            combo.blockSignals(True)
            combo.clear()
            combo.addItems(list(cohorts))
            if old in cohorts:
                combo.setCurrentText(old)
            combo.blockSignals(False)
        def fill(table, row_names, col_names, keys):
            table.blockSignals(True)
            try:
                table.clear()
                table.setRowCount(len(row_names))
                table.setColumnCount(len(col_names))
                table.setVerticalHeaderLabels(row_names)
                table.setHorizontalHeaderLabels(col_names)
                for r, row in enumerate(keys):
                    for c, key in enumerate(row):
                        item = QTableWidgetItem()
                        item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsUserCheckable | Qt.ItemIsSelectable)
                        item.setData(Qt.UserRole, list(key))
                        item.setCheckState(Qt.Checked if coverage_enabled(self.design_coverage, *key) else Qt.Unchecked)
                        item.setBackground(QBrush(QColor(48, 155, 112, 45) if item.checkState() == Qt.Checked else QColor(180, 90, 90, 35)))
                        table.setItem(r, c, item)
            finally:
                table.blockSignals(False)
        if len(cohorts)*len(sessions) > 10000:
            raise ValueError("Too many cohort visits for the interactive matrix; split the design.")
        fill(self.design_visits, [f"{n} · N={len(ids)}" for n, ids in cohorts.items()], [v or "No session" for v in sessions],
             [[(name, "*", v, "*") for v in sessions] for name in cohorts])
        name = combo.currentText()
        if name not in cohorts:
            return
        ids = cohorts[name] if self.design_scope.currentIndex() else ["*"]
        total = len(ids)*len(sessions)
        self.design_page.blockSignals(True)
        self.design_page.setMaximum(max(1, (total+49)//50))
        self.design_page.blockSignals(False)
        offset = (self.design_page.value()-1)*50
        rows = [(ids[i//len(sessions)], sessions[i%len(sessions)]) for i in range(offset, min(offset+50,total))]
        fill(self.design_matrix, [f"{sub} · {ses or 'No session'}" for sub,ses in rows], mods,
             [[(name,sub,ses,m) for m in mods] for sub,ses in rows])

    def update_optional_dataset_sections(self):
        raw = self.include_raw_bids_block.isChecked()
        self.subject_details.setVisible(raw and self.create_subject_folders_global.isChecked())
        self.session_details.setVisible(raw and self.use_sessions.isChecked())
        self.derivative_extension_box.setVisible(self.include_derivatives_block.isChecked())
        self.shared_entities_details.setVisible(raw and self.enable_shared_entities.isChecked())
        self.per_modality_details.setVisible(raw and self.enable_per_modality_config.isChecked())
        self.create_subject_folders_global.setEnabled(raw)
        self.enable_shared_entities.setEnabled(raw)
        self.enable_per_modality_config.setEnabled(raw)
        for cb in list(self.modality_checks.values()) + list(self.root_support_checks.values()):
            cb.setEnabled(raw)
        self.schedule_preview()

    def update_bep_visibility(self):
        self.update_optional_dataset_sections()

    def update_derivative_extension_visibility(self):
        self.update_optional_dataset_sections()

    def rebuild_modality_config_boxes(self):
        selected = set(self.get_selected_modalities()) & RAW_TYPES
        # Hide deselected boxes rather than discarding configured settings.
        for key, box in self.modality_boxes.items():
            box.setVisible(key in selected)
        for key in sorted(selected - self.modality_boxes.keys()):
            label, _, detail = BIDS_MODALITIES[key].partition(" (")
            box = ModalityConfigBox(key, label)
            box.setToolTip(detail.removesuffix(")"))
            if self.enable_shared_entities.isChecked() and self.same_entities_all_modalities.isChecked():
                box.apply_global_entities(self.global_task.text(), self.global_acq.text(),
                                          self.global_runs.value(), self.global_extra_entities.text())
            self.modality_boxes[key] = box
            self.modality_config_container.addWidget(box)
            for kind in (QLineEdit, QCheckBox, QSpinBox):
                for widget in box.findChildren(kind):
                    self.connect_widget_preview(widget)
        self.schedule_preview()

    def prefill_modality_boxes(self):
        for key in self.get_selected_modalities():
            if key in self.modality_boxes:
                self.modality_boxes[key].apply_global_entities(self.global_task.text(), self.global_acq.text(),
                    self.global_runs.value(), self.global_extra_entities.text())
        self.schedule_preview()

    def import_subjects_from_csv(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select participant IDs", "", "CSV/TSV (*.csv *.tsv)")
        if not path:
            return
        try:
            with open(path, newline="", encoding="utf-8-sig") as file:
                sample = file.read(65536)
                file.seek(0)
                try:
                    delimiter = csv.Sniffer().sniff(sample, delimiters=",;\t").delimiter
                except csv.Error:
                    delimiter = "\t" if path.lower().endswith(".tsv") else ","
                reader = csv.DictReader(file, delimiter=delimiter)
                if reader.fieldnames:
                    reader.fieldnames = [name.strip() for name in reader.fieldnames]
                    if len(set(reader.fieldnames)) != len(reader.fieldnames):
                        raise ValueError("Duplicate column names in participant ID file.")
                if not reader.fieldnames:
                    raise ValueError("No columns found.")
                column = self.ask_column(reader.fieldnames)
                if column is None:
                    return
                values = [row.get(column, "") or "" for row in reader]
            ids = bids_labels(values, "sub")
            if not ids or len(ids) > 100000:
                raise ValueError("Import between 1 and 100,000 participant IDs.")
            self.imported_subjects = ids
            self.global_subject_count.setValue(len(ids))
            self.global_subject_count.setEnabled(False)
            self.custom_subject_labels.setEnabled(False)
            self.subject_digits.setEnabled(False)
            self.subject_csv_info.setText(f"{len(ids)} checked participant IDs imported")
            self.schedule_preview()
        except (ValueError, OSError, csv.Error) as exc:
            QMessageBox.critical(self, "Import failed", str(exc))

    def clear_imported_subjects(self):
        self.imported_subjects = []
        self.global_subject_count.setEnabled(True)
        self.custom_subject_labels.setEnabled(True)
        self.subject_digits.setEnabled(True)
        self.subject_csv_info.setText("No IDs imported; sequential pseudonymous labels")
        self.schedule_preview()

    def ask_column(self, columns):
        dialog = QDialog(self)
        dialog.setWindowTitle("Participant ID column")
        layout = QVBoxLayout(dialog)
        combo = QComboBox()
        combo.addItems(columns)
        if "subject_id" in columns:
            combo.setCurrentText("subject_id")
        elif "participant_id" in columns:
            combo.setCurrentText("participant_id")
        layout.addWidget(combo)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        return combo.currentText() if dialog.exec() == QDialog.Accepted else None

    def refresh_dataset_architecture_preview(self):
        if not hasattr(self, "dataset_markdown_preview"):
            return
        try:
            self.refresh_design_matrices()
            plan = self.get_dataset_plan()
            small = len(plan.directories) + len(plan.files) <= 2000
            if small:
                plan.preflight()
            text = plan.render()
            if self.dataset_preview_show_project.isChecked() and self.use_project_package():
                try:
                    project = self.get_project_plan()
                    if project.root == plan.root:
                        from copy import deepcopy
                        combined = deepcopy(plan)
                        combined.directories.update(project.directories)
                        combined.files.update({k:v for k,v in project.files.items() if k not in combined.files})
                        combined.notes.append("Project entries shown for context only; Build Dataset applies only the dataset plan.")
                        text = combined.render()
                    else:
                        text += "\n\nProject proposal targets a different location; not included."
                except (ValueError, OSError):
                    text += "\n\nNo matching project proposal."
            status = f"{len(plan.directories):,} folders · {len(plan.files)} files"
            status += " · ready to review" if small else " · full conflict check on review"
            valid = True
        except (ValueError, OSError) as exc:
            text = "Configure your dataset\n\n" + str(exc)
            status = "Action required"
            valid = False
        update_preview(self.dataset_markdown_preview, text)
        self.dataset_preview_status.setText(status)
        for widget in (self.create_dataset_preview_button, self.export_dataset_markdown_button, self.export_dataset_pdf_button):
            widget.setEnabled(valid)

    def export_dataset_architecture_markdown(self):
        self.refresh_dataset_architecture_preview()
        if self.export_dataset_markdown_button.isEnabled():
            try:
                plan = self.get_dataset_plan()
                plan.preflight()
                export_preview(self, self.dataset_markdown_preview, "dataset_architecture", text=plan.render(limit=None))
            except (ValueError, OSError) as exc:
                QMessageBox.critical(self, "Export failed", str(exc))

    def export_dataset_architecture_pdf(self):
        self.refresh_dataset_architecture_preview()
        if self.export_dataset_pdf_button.isEnabled():
            export_preview(self, self.dataset_markdown_preview, "dataset_architecture", pdf=True)

    def update_dataset_handoff(self):
        roots = getattr(self, "last_dataset_roots", [])
        self.dataset_handoff_root.clear()
        for root in roots:
            self.dataset_handoff_root.addItem(str(root))
        self.dataset_handoff_box.setVisible(bool(roots))

    def handoff_dataset(self, module):
        root = Path(self.dataset_handoff_root.currentText())
        if not (root / "dataset_description.json").is_file():
            QMessageBox.warning(self, "Dataset not found", "The selected built BIDS root is no longer available.")
            return
        if module == "transformer":
            self.enable_bids_transformer.setChecked(True)
            self.set_tab_visible_by_text("BIDS Transformer", True)
            source = (root.parent if root.name in {"rawbids", "raw_bids"} else root) / "sourcedata"
            if source.is_dir() and source.parent != root:
                self.transform_source.setText(str(source))
            self.transform_output.setText(str(root))
            self.tabs.setCurrentWidget(self.transformer_tab)
        elif module == "metadata":
            self.enable_metadata_builder.setChecked(True)
            self.set_tab_visible_by_text("Metadata Builder", True)
            self.metadata_scan_root.setText(str(root))
            self.tabs.setCurrentWidget(self.metadata_tab)
        else:
            self.enable_data_management.setChecked(True)
            self.set_tab_visible_by_text("Data Management", True)
            self.dm_root_path.setText(str(root))
            self.tabs.setCurrentWidget(self.data_management_tab)
