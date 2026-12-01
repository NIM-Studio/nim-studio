"""Extracted beta methods; shared application state retained for compatibility."""
from nim_studio.core.compat import Path, QMessageBox


class ProjectOperationsMixin:
    def confirm_and_create_project_structure(self):
        try:
            self.create_project_structure()

        except AttributeError:
            QMessageBox.warning(
                self,
                "Not implemented",
                "Project structure creation function is missing."
            )

        except Exception as e:
            QMessageBox.critical(
                self,
                "Project creation error",
                str(e)
            )

    def get_root(self):
        if self.project_mode.currentText() == "use existing project directory":
            text = self.project_existing_path.text().strip()
            if not text:
                raise ValueError("Please select an existing project directory.")
            return Path(text).expanduser()

        parent_text = self.project_parent_path.text().strip()
        name = self.project_root_name.text().strip()
        if not parent_text:
            raise ValueError("Please select a project parent path.")
        if not name:
            raise ValueError("Please enter a new project folder name.")
        return Path(parent_text).expanduser() / name

    def get_project_branches(self):
        branches = {}
        if hasattr(self, "project_component_checks"):
            for branch, cb in self.project_component_checks.items():
                if cb.isChecked():
                    children = []
                    for child_cb in self.project_subfolder_checks.get(branch, []):
                        if child_cb.isChecked():
                            children.append(child_cb.text())
                    custom_text = self.project_custom_subfolder_fields.get(branch).text().strip() if branch in self.project_custom_subfolder_fields else ""
                    if custom_text:
                        children.extend([x.strip() for x in custom_text.split(",") if x.strip()])
                    branches[branch] = children
        return branches

    def create_project_structure(self):
        root = self.get_root()
        root.mkdir(parents=True, exist_ok=True)
        branches = self.get_project_branches()
        created = [str(root)]

        for branch, children in branches.items():
            branch_path = root / branch
            branch_path.mkdir(parents=True, exist_ok=True)
            created.append(str(branch_path))
            for child in children:
                child_path = branch_path / child
                child_path.mkdir(parents=True, exist_ok=True)
                created.append(str(child_path))

        self.last_project_root = root
        if hasattr(self, "use_current_project_path"):
            self.use_current_project_path.setEnabled(True)
            self.use_current_project_path.setChecked(True)
            self.database_parent_path.setText(str(root))

        self.report_text.setPlainText("Project structure created:\n\n" + "\n".join(created))
        QMessageBox.information(self, "Project created", "Project structure created or updated successfully.")
