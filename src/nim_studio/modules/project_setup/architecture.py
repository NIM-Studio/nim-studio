"""Extracted beta methods; shared application state retained for compatibility."""
from nim_studio.core.compat import Path, QFileDialog, QMessageBox, QPrinter, QTextDocument


class ProjectArchitectureMixin:
    def generate_project_architecture_markdown(self):
        try:
            root = self.get_root()
        except Exception:
            parent_text = self.project_parent_path.text().strip() if hasattr(self, "project_parent_path") else str(Path.cwd())
            parent = Path(parent_text).expanduser()
            name = self.project_root_name.text().strip() if hasattr(self, "project_root_name") else "project"
            root = parent / name if name else parent

        project_name = root.name or "project"
        branches = self.get_project_branches()

        lines = [
            f"# {project_name}",
            "",
            "Current save path:",
            str(root),
            "",
            "Project architecture:",
            f"{project_name}/"
        ]

        for branch, children in branches.items():
            lines.append(f"├── {branch}/")
            for child in children:
                lines.append(f"│   ├── {child}/")

        return chr(10).join(lines)

    def export_project_architecture_markdown(self):
        text = self.project_markdown_preview.toPlainText().strip()
        if not text:
            QMessageBox.warning(self, "Nothing to export", "Generate a project architecture preview first.")
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Project Architecture",
            "project_architecture.md",
            "Markdown files (*.md);;Text files (*.txt)"
        )

        if not path:
            return

        Path(path).write_text(text, encoding="utf-8")
        QMessageBox.information(self, "Export complete", "Project architecture exported successfully.")

    def export_project_architecture_pdf(self):
        text = self.project_markdown_preview.toPlainText().strip()
        if not text:
            QMessageBox.warning(self, "Nothing to export", "Generate a project architecture preview first.")
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Project Architecture PDF",
            "project_architecture.pdf",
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

        QMessageBox.information(self, "Export complete", "Project architecture PDF exported successfully.")
