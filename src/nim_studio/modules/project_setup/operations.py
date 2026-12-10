"""Project Setup controller; all writes use the same plan as the preview."""
from pathlib import Path
from .plan import component, project_plan

class ProjectOperationsMixin:
    def confirm_and_create_project_structure(self):
        from nim_studio.core.compat import QMessageBox
        try:
            self.refresh_project_architecture_preview()
            plan = self.get_project_plan()
            plan.preflight()
            if QMessageBox.question(self, "Review project plan",
                f"Apply the displayed project plan to {plan.root}?\n{len(plan.directories) + len(plan.files) - len(plan.existing)} new entries · {len(plan.existing)} preserved.") != QMessageBox.Yes:
                return
            self.create_project_structure(plan)
        except Exception as exc:
            QMessageBox.critical(self, "Project creation error", str(exc))

    def get_root(self):
        if self.project_mode.currentIndex() == 1:
            text = self.project_existing_path.text().strip()
            if not text or not Path(text).expanduser().is_dir():
                raise ValueError("Select an existing project directory.")
            return Path(text).expanduser().absolute()
        text = self.project_parent_path.text().strip()
        if not text or not Path(text).expanduser().is_dir():
            raise ValueError("Select an existing project parent directory.")
        return Path(text).expanduser().absolute() / component(self.project_root_name.text())

    def get_project_branches(self):
        branches = {}
        for branch, cb in self.project_component_checks.items():
            if cb.isChecked():
                children = self.active_project_cards[branch].selected_paths()
                custom = self.project_custom_subfolder_fields.get(branch)
                if branch != "data" and custom is not None:
                    children += [x.strip() for x in custom.text().split(",") if x.strip()]
                branches[branch] = children
        for _, name, children in self.custom_project_branch_rows:
            raw = name.text().strip()
            if not raw and not children.text().strip():
                continue
            name = component(raw)
            if name.casefold() in {key.casefold() for key in branches}:
                raise ValueError(f"Duplicate project branch: {name}")
            branches[name] = [x.strip() for x in children.text().split(",") if x.strip()]
        return branches

    def get_project_plan(self):
        plan = project_plan(self.get_root(), self.get_project_branches(),
                            readme=self.project_readme.isChecked(), governance=self.project_governance_template.isChecked())
        if self.project_mode.currentIndex() == 0:
            plan.must_be_new.append(plan.root)
        else:
            plan.must_exist.append(plan.root)
        return plan

    def create_project_structure(self, plan=None):
        from nim_studio.core.compat import QMessageBox
        plan = plan or self.get_project_plan()
        created, preserved = plan.apply()
        self.last_project_root = plan.root
        # Continuing to work on this project should not look like a new-root collision.
        self.project_existing_path.setText(str(plan.root))
        self.project_mode.setCurrentIndex(1)
        if hasattr(self, "use_current_project_path"):
            self.use_current_project_path.setEnabled(True)
            self.use_current_project_path.setChecked(True)
            self.database_parent_path.setText(str(plan.root))
            self.update_database_destination_visibility()
        report = f"Project ready: {plan.root}\n{len(created)} created · {len(preserved)} preserved"
        self.report_text.setPlainText(report)
        self.refresh_project_architecture_preview()
        QMessageBox.information(self, "Project ready", report)
