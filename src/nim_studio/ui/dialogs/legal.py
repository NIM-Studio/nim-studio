"""Extracted beta methods; shared application state retained for compatibility."""
from nim_studio.core.compat import Path, QCheckBox, QDesktopServices, QDialog, QDialogButtonBox, QLabel, QMessageBox, QTabWidget, QTextBrowser, QTimer, QUrl, QVBoxLayout, QWidget
from nim_studio.core.constants import APP_VERSION, LEGAL_DOCUMENTS


class LegalDialogsMixin:
    def create_legal_document_browser(self, document_key):
        document_info = LEGAL_DOCUMENTS[document_key]
        browser = QTextBrowser()

        browser.setReadOnly(True)
        browser.setOpenExternalLinks(True)
        browser.setMinimumSize(760, 500)

        try:
            content = self.read_legal_document(document_key)
            suffix = Path(
                document_info["filename"]
            ).suffix.lower()

            if suffix == ".md" and hasattr(browser, "setMarkdown"):
                browser.setMarkdown(content)
            else:
                browser.setPlainText(content)

        except (FileNotFoundError, OSError) as error:
            browser.setPlainText(
                "The requested document could not be loaded.\n\n"
                f"{error}"
            )

        return browser

    def show_legal_documents(self, initial_document="license"):
        if initial_document not in LEGAL_DOCUMENTS:
            initial_document = "license"

        dialog = QDialog(self)
        dialog.setWindowTitle(
            f"NIM Studio {APP_VERSION} - Documents"
        )
        dialog.setModal(True)
        dialog.resize(900, 680)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)

        heading = QLabel("NIM Studio documents")
        heading.setObjectName("TitleLabel")

        explanation = QLabel(
            "These documents describe the NIM Studio beta and its licensing. "
            "Use the tabs below to review each document."
        )
        explanation.setWordWrap(True)
        explanation.setObjectName("HintLabel")

        tabs = QTabWidget()
        document_indexes = {}

        for document_key, document_info in LEGAL_DOCUMENTS.items():
            browser = self.create_legal_document_browser(
                document_key
            )

            index = tabs.addTab(
                browser,
                document_info["title"]
            )

            document_indexes[document_key] = index

        tabs.setCurrentIndex(
            document_indexes[initial_document]
        )

        button_box = QDialogButtonBox(
            QDialogButtonBox.Close
        )
        button_box.rejected.connect(dialog.reject)

        layout.addWidget(heading)
        layout.addWidget(explanation)
        layout.addWidget(tabs, 1)
        layout.addWidget(button_box)

        if hasattr(dialog, "exec"):
            dialog.exec()
        else:
            dialog.exec_()

    def open_local_file(self, relative_path, label="file"):
        path = self.app_resource_path(relative_path)

        if path.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
        else:
            QMessageBox.warning(
                self,
                "File not found",
                f"The {label} could not be found:\n\n{path}"
            )

    def require_legal_acceptance(self):
        """Retained for compatibility; running GPL software requires no acceptance."""
        return True

    def open_wiki(self):
        self.open_local_file(
            "docs/build/html/index.html",
            "Wiki homepage"
        )

    def open_license(self):
        self.show_legal_documents("license")

    def open_beta_policy(self):
        self.show_legal_documents("beta_policy")

    def open_rights(self):
        self.show_legal_documents("rights")

    def open_third_party(self):
        self.show_legal_documents("third_party")

    def open_citation(self):
        self.show_legal_documents("citation")

    def open_about(self):
        QMessageBox.information(
            self,
            "About NIM Studio",
            (
                "NIM Studio\n"
                "Neuro Informatics Management Studio\n\n"
                f"Version: {APP_VERSION}\n"
                "Author: Sara Monteiro\n\n"
                "© 2026 Sara Monteiro\n"
                "License: GNU General Public License v3 (GPL-3.0-only)\n\n"
                "Research software for neuroinformatics, FAIR workflows, "
                "BIDS-compatible data organization, and research data governance.\n\n"
                "Open-source beta. "

            )
        )
