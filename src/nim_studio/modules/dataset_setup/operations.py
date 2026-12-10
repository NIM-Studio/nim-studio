"""Dataset controller: one plan drives preview, export and creation."""
from pathlib import Path
from nim_studio.modules.dataset_setup.plan import bids_labels, component, dataset_plan, unique_names, RAW_TYPES

class DatasetOperationsMixin:
    def get_dataset_parent(self):
        if self.use_current_project_path.isChecked() and self.last_project_root is not None:
            root = self.last_project_root
        else:
            text = self.database_parent_path.text().strip()
            if not text:
                raise ValueError("Select an existing parent directory.")
            root = Path(text).expanduser().absolute()
        if not root.is_dir():
            raise ValueError("Select an existing parent directory.")
        return root

    def use_project_package(self):
        return self.dataset_layout.currentIndex() != 1

    def get_study_root(self):
        names = self.get_dataset_container_names()
        if len(names) != 1:
            raise ValueError("Multiple datasets configured; select an individual dataset in the next module.")
        return self.get_dataset_parent() / ("data" if self.use_project_package() else "") / names[0]

    def get_bids_root(self):
        root = self.get_study_root()
        return root / ("raw_bids" if self.dataset_layout.currentIndex() == 2 else "rawbids") if self.use_project_package() else root

    def get_selected_modalities(self):
        return [key for key, cb in getattr(self, "modality_checks", {}).items() if cb.isChecked()]

    def get_subject_ids_for_structure(self, count=None):
        from .design import generated_subjects
        ids = generated_subjects(self.custom_subject_labels.text(), self.global_subject_count.value(),
                                 self.subject_digits.value(), self.imported_subjects)
        return ids if count is None else ids[:count]

    def get_cohort_subjects(self):
        from .design import generated_subjects
        names = self.get_dataset_container_names()
        shared = self.get_subject_ids_for_structure()
        if not self.use_multiple_cohorts.isChecked():
            return {names[0]: shared}
        return {name: generated_subjects(self.custom_subject_labels.text(), count.value() or self.global_subject_count.value(),
                                         self.subject_digits.value(), self.imported_subjects)
                for name, count in zip(names, self.cohort_subject_counts)}


    def get_session_ids_for_structure(self):
        if not self.use_sessions.isChecked():
            return [None]
        custom = [field.text().strip() for field in self.session_label_fields]
        if custom:
            return bids_labels(custom, "ses")
        digits = self.session_digits.value()
        return [f"ses-{i:0{digits}d}" for i in range(1, self.session_count.value()+1)]

    def get_dataset_plan(self):
        raw = self.include_raw_bids_block.isChecked()
        modalities = self.get_selected_modalities() if raw else []
        scaffold = raw and self.create_subject_folders_global.isChecked()
        subjects = self.get_subject_ids_for_structure() if scaffold else []
        sessions = self.get_session_ids_for_structure() if scaffold else [None]
        custom = {}
        counts = {}
        configs = {}
        shared = dict(task=self.global_task.text(), acq=self.global_acq.text(), runs=self.global_runs.value(), run_digits=self.global_run_digits.value(), extra_entities=self.global_extra_entities.text()) if self.enable_shared_entities.isChecked() else {}
        configs = {m: shared for m in modalities}
        context_notes = []
        if raw and self.enable_per_modality_config.isChecked():
            for modality in modalities:
                box = self.modality_boxes.get(modality)
                if box is None or modality not in RAW_TYPES:
                    continue
                cfg = box.get_config()
                if scaffold:
                    if not cfg["create_subject_folders"]:
                        custom[modality] = []
                    elif cfg["custom_subjects"]:
                        counts[modality] = cfg["subject_count"]
                configs[modality] = cfg
                if cfg["task"] or cfg["acq"] or cfg["extra_entities"] or cfg["runs"] > 1:
                    context_notes.append(f"{modality}: task={cfg['task'] or 'unset'}, acq={cfg['acq'] or 'unset'}, runs={cfg['runs']}, extra={cfg['extra_entities'] or 'none'}")
        if raw and self.enable_shared_entities.isChecked():
            context_notes.append(f"Shared context: task={self.global_task.text().strip() or 'unset'}, acq={self.global_acq.text().strip() or 'unset'}, runs={self.global_runs.value()}, extra={self.global_extra_entities.text().strip() or 'none'}")
        study_children = {}
        if self.use_project_package():
            for name, card in self.study_component_cards.items():
                if card.component.isChecked():
                    study_children[name] = card.selected_paths()
                    study_children[name] += [v.strip() for v in card.custom.text().split(",") if v.strip()]
        plan = dataset_plan(self.get_dataset_parent(), self.get_dataset_container_names(),
            package=self.use_project_package(), legacy=self.dataset_layout.currentIndex() == 2, mode=("new", "add", "extend")[self.dataset_mode.currentIndex()],
            raw=raw, source=self.include_sourcedata_block.isChecked(),
            derivatives=self.include_derivatives_block.isChecked(),
            analyses=self.include_analysis_block.isChecked(), workspaces=self.include_workspace_block.isChecked(),
            modalities=modalities, subjects=subjects, sessions=sessions, modality_subjects=custom,
            pipelines=self.get_selected_derivative_extension_folders(), scaffold=scaffold,
            support=self.get_selected_root_support_folders_direct() if raw else [],
            study_branches=list(study_children), study_children=study_children,
            study_readme=self.study_readme.isChecked() and self.use_project_package(),
            cohort_subjects=self.get_cohort_subjects() if scaffold else {}, coverage=self.design_coverage,
            acquisition_configs=configs, modality_counts=counts)
        if raw and not scaffold:
            plan.notes.append("No participant folders requested. Subject-level data types will be placed later; no datatype directories at the BIDS root.")
        if context_notes:
            plan.notes.append("Acquisition context (illustrative filename patterns only, not validated or created):")
            plan.notes.extend(context_notes)
        if self.imported_subjects and custom:
            plan.notes.append("Custom modality counts select the first N imported IDs; verify the cohort order.")
        return plan

    def confirm_and_create_study_structure(self):
        from nim_studio.core.compat import QMessageBox
        try:
            self.refresh_dataset_architecture_preview()
            plan = self.get_dataset_plan()
            plan.preflight()
            if QMessageBox.question(self, "Review dataset plan",
                f"Apply the displayed dataset plan at {plan.root}?\n{len(plan.directories) + len(plan.files) - len(plan.existing):,} new entries · {len(plan.existing):,} preserved.\nExisting files will not be overwritten.") != QMessageBox.Yes:
                return
            self.create_study_structure(plan)
        except Exception as exc:
            QMessageBox.critical(self, "Dataset creation error", str(exc))

    def create_study_structure(self, plan=None):
        from nim_studio.core.compat import QMessageBox
        plan = plan or self.get_dataset_plan()
        created, preserved = plan.apply()
        self.last_dataset_roots = list(plan.bids_roots)
        self.update_dataset_handoff()
        self.dataset_mode.setCurrentIndex(2)
        report = f"Dataset scaffold ready: {len(created):,} created · {len(preserved):,} preserved\n"
        report += "\n".join(str(path) for path in plan.bids_roots)
        self.report_text.setPlainText(report)
        self.refresh_dataset_architecture_preview()
        QMessageBox.information(self, "Dataset ready", report)
