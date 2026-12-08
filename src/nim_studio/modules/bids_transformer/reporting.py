"""Extracted beta methods; shared application state retained for compatibility."""
from nim_studio.core.compat import Path, QFileDialog, QMessageBox, QPrinter, QStandardItem, QTextDocument, Qt, csv


class TransformerReportingMixin:
    def export_transformer_architecture_markdown(self):
        text = self.transform_architecture_preview.toPlainText().strip()
        if not text:
            QMessageBox.warning(self, "Nothing to export", "Run an architecture check first.")
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export transformer architecture preview",
            "bids_transformer_architecture_preview.md",
            "Markdown files (*.md);;Text files (*.txt)"
        )

        if not path:
            return

        Path(path).write_text(text, encoding="utf-8")
        QMessageBox.information(self, "Export complete", "Transformer architecture preview exported successfully.")

    def export_transformer_architecture_pdf(self):
        text = self.transform_architecture_preview.toPlainText().strip()
        if not text:
            QMessageBox.warning(self, "Nothing to export", "Run an architecture check first.")
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export transformer architecture preview PDF",
            "bids_transformer_architecture_preview.pdf",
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

        QMessageBox.information(self, "Export complete", "Transformer architecture preview PDF exported successfully.")

    def export_transformer_csv(self):
        if self.transform_model.rowCount() == 0:
            QMessageBox.warning(self, "Nothing to export", "Run a transformer scan first.")
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export transformer mapping CSV",
            "bids_transformer_mapping.csv",
            "CSV files (*.csv)"
        )

        if not path:
            return

        headers = [
            self.transform_model.headerData(i, Qt.Horizontal)
            for i in range(self.transform_model.columnCount())
        ]

        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            for row in range(self.transform_model.rowCount()):
                writer.writerow([
                    self.transform_model.item(row, col).text()
                    for col in range(self.transform_model.columnCount())
                ])

        QMessageBox.information(self, "Export complete", "Transformer mapping exported successfully.")

    def import_transformer_csv(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Import reviewed transformer mapping CSV",
            "",
            "CSV files (*.csv)"
        )

        if not path:
            return

        with open(path, "r", newline="", encoding="utf-8") as f:
            reader = csv.reader(f)
            rows = list(reader)

        if not rows:
            QMessageBox.warning(self, "Empty CSV", "The selected CSV file is empty.")
            return

        headers = rows[0]
        expected = [
            self.transform_model.headerData(i, Qt.Horizontal)
            for i in range(self.transform_model.columnCount())
        ]

        if headers != expected:
            QMessageBox.warning(
                self,
                "Header mismatch",
                "The CSV headers do not match the current transformer mapping table."
            )
            return

        if any(len(row) != len(expected) for row in rows[1:]):
            QMessageBox.warning(self, "Malformed mapping", "Every mapping row must contain exactly the expected columns.")
            return

        self.transform_model.blockSignals(True)
        self.transform_model.removeRows(0, self.transform_model.rowCount())

        for row_values in rows[1:]:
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

        self.transform_dry_run_done = False
        self.transform_review_checkbox.setChecked(False)
        self.transform_dry_run_label.setText("Dry-run status: imported mapping requires review and dry-run")

        self.update_transformer_summary()
        self.apply_transformer_table_filter()
        self.update_transform_execute_state()

        QMessageBox.information(self, "Import complete", "Reviewed transformer mapping imported successfully.")
