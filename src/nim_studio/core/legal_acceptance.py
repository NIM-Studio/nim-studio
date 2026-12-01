"""Extracted beta methods; shared application state retained for compatibility."""
from nim_studio.core.compat import Path, QStandardPaths, datetime, hashlib, json, os, timezone
from nim_studio.core.constants import APP_NAME, APP_VERSION, LEGAL_ACCEPTANCE_FILENAME, LEGAL_ACCEPTANCE_SCHEMA, LEGAL_DOCUMENTS


class LegalAcceptanceMixin:
    def legal_document_path(self, document_key):
        if document_key not in LEGAL_DOCUMENTS:
            raise KeyError(
                f"Unknown legal document: {document_key}"
            )

        filename = LEGAL_DOCUMENTS[document_key]["filename"]

        return self.app_resource_path(
            Path("legal") / filename
        )

    def read_legal_document(self, document_key):
        path = self.legal_document_path(document_key)

        if not path.exists():
            raise FileNotFoundError(
                f"Required document could not be found:\n{path}"
            )

        try:
            return path.read_text(
                encoding="utf-8-sig"
            )

        except UnicodeDecodeError:
            return path.read_text(
                encoding="utf-8",
                errors="replace"
            )

    def legal_acceptance_path(self):
        if os.name == "nt":
            local_app_data = os.environ.get(
                "LOCALAPPDATA"
            )

            if local_app_data:
                app_data_directory = (
                    Path(local_app_data)
                    / "NIM-Studio"
                )
            else:
                app_data_directory = (
                    Path.home()
                    / "AppData"
                    / "Local"
                    / "NIM-Studio"
                )

        else:
            standard_location = (
                QStandardPaths.writableLocation(
                    QStandardPaths.AppLocalDataLocation
                )
            )

            if standard_location:
                app_data_directory = Path(
                    standard_location
                )
            else:
                app_data_directory = (
                    Path.home()
                    / ".nim-studio"
                )

        return (
            app_data_directory
            / LEGAL_ACCEPTANCE_FILENAME
        )

    def calculate_legal_document_hashes(self):
        document_hashes = {}

        for document_key, document_info in LEGAL_DOCUMENTS.items():
            if not document_info["required"]:
                continue

            path = self.legal_document_path(document_key)

            if not path.exists():
                raise FileNotFoundError(
                    "A required legal document is missing:\n"
                    f"{path}"
                )

            document_hashes[document_key] = (
                hashlib.sha256(path.read_bytes()).hexdigest()
            )

        return document_hashes

    def load_legal_acceptance(self):
        acceptance_path = self.legal_acceptance_path()

        if not acceptance_path.exists():
            return None

        try:
            return json.loads(
                acceptance_path.read_text(
                    encoding="utf-8"
                )
            )

        except (
            OSError,
            UnicodeDecodeError,
            json.JSONDecodeError,
        ):
            return None

    def legal_acceptance_is_current(self):
        acceptance = self.load_legal_acceptance()

        if not acceptance:
            return False

        try:
            current_hashes = (
                self.calculate_legal_document_hashes()
            )
        except (FileNotFoundError, OSError):
            return False

        return (
            acceptance.get("schema")
            == LEGAL_ACCEPTANCE_SCHEMA
            and acceptance.get("application_version")
            == APP_VERSION
            and acceptance.get("documents")
            == current_hashes
            and bool(acceptance.get("accepted_at_utc"))
        )

    def save_legal_acceptance(self):
        acceptance_path = self.legal_acceptance_path()
        acceptance_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        acceptance_record = {
            "schema": LEGAL_ACCEPTANCE_SCHEMA,
            "application": APP_NAME,
            "application_version": APP_VERSION,
            "accepted_at_utc": datetime.now(
                timezone.utc
            ).isoformat(),
            "documents": (
                self.calculate_legal_document_hashes()
            ),
        }

        temporary_path = acceptance_path.with_suffix(
            ".tmp"
        )

        temporary_path.write_text(
            json.dumps(
                acceptance_record,
                indent=2,
                sort_keys=True,
            ),
            encoding="utf-8",
        )

        os.replace(
            temporary_path,
            acceptance_path,
        )

        return acceptance_path
