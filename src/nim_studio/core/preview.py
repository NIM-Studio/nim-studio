"""Extracted beta methods; shared application state retained for compatibility."""
from nim_studio.core.compat import QCheckBox, QComboBox, QLineEdit, QSpinBox, QTextEdit, QVBoxLayout


class PreviewMixin:
    def schedule_preview(self):
        self.preview_timer.start(150)

    def refresh_preview(self):
        try:
            if hasattr(self, "preview_text"):
                self.preview_text.setPlainText(
                    chr(10).join(self.generate_tree_lines())
                )

        except Exception as e:
            if hasattr(self, "preview_text"):
                self.preview_text.setPlainText(
                    f"Preview unavailable: {e}"
                )

        if hasattr(self, "dataset_markdown_preview"):
            self.refresh_dataset_architecture_preview()

        if hasattr(self, "project_markdown_preview"):
            self.refresh_project_architecture_preview()

        if hasattr(self, "metadata_preview_text"):
            self.refresh_metadata_preview()

    def connect_widget_preview(self, widget):
        if isinstance(widget, QLineEdit):
            widget.textChanged.connect(self.schedule_preview)

        elif isinstance(widget, QTextEdit):
            widget.textChanged.connect(self.schedule_preview)

        elif isinstance(widget, QCheckBox):
            widget.stateChanged.connect(self.schedule_preview)

        elif isinstance(widget, QSpinBox):
            widget.valueChanged.connect(self.schedule_preview)

        elif isinstance(widget, QComboBox):
            widget.currentIndexChanged.connect(self.schedule_preview)

    def connect_auto_preview(self):
        widget_types = [
            QLineEdit,
            QTextEdit,
            QCheckBox,
            QSpinBox,
            QComboBox
        ]

        for widget_type in widget_types:
            for widget in self.findChildren(widget_type):
                self.connect_widget_preview(widget)

    def build_preview_tab(self):
        layout = QVBoxLayout()
        self.preview_text = QTextEdit()
        self.preview_text.setReadOnly(True)
        layout.addWidget(self.preview_text)
        self.preview_tab.setLayout(layout)

    def build_report_tab(self):
        layout = QVBoxLayout()
        self.report_text = QTextEdit()
        self.report_text.setReadOnly(True)
        layout.addWidget(self.report_text)
        self.report_tab.setLayout(layout)

    def generate_tree_lines(self):
        lines = ["NIM Studio preview"]
        if hasattr(self, "generate_project_architecture_markdown"):
            lines.append(self.generate_project_architecture_markdown())
        if hasattr(self, "generate_dataset_architecture_markdown"):
            lines.append(self.generate_dataset_architecture_markdown())
        return lines
