"""Background audit using immutable settings, never accessing GUI widgets."""
from types import SimpleNamespace
try:
    from PySide6.QtCore import QThread, Signal
except ImportError:
    from PySide2.QtCore import QThread, Signal

from .scanner import DuplicateScannerMixin
from .matching import DuplicateMatchingMixin
from .hashing import DuplicateHashingMixin
from .ownership import DuplicateOwnershipMixin
from .evidence import merge_evidence


class AuditCancelled(BaseException):
    """Cancellation must propagate through per-file exception handlers."""


class AuditWorker(QThread, DuplicateScannerMixin, DuplicateMatchingMixin,
                  DuplicateHashingMixin, DuplicateOwnershipMixin):
    completed = Signal(object)
    failed = Signal(str)
    cancelled = Signal()
    progress = Signal(object)
    log = Signal(str)

    def __init__(self, root, settings, users, algorithm, limit, parent=None):
        super().__init__(parent)
        self.root = root
        self.users = users
        self.algorithm = algorithm
        self.dup_scan_diagnostics = {}
        for name, value in settings.items():
            setattr(self, name, SimpleNamespace(isChecked=lambda value=value: value))
        self.dup_max_file_mb = SimpleNamespace(value=lambda: limit)

    def check_cancelled(self):
        if self.isInterruptionRequested():
            raise AuditCancelled()

    def get_selected_duplicate_users(self):
        return self.users

    def get_duplicate_hash_algorithm(self):
        return self.algorithm

    def update_duplicate_progress(self, **kwargs):
        self.check_cancelled()
        self.progress.emit(kwargs)

    def append_duplicate_log(self, message):
        self.check_cancelled()
        self.log.emit(message)

    def run(self):
        try:
            files = self.collect_audit_files(self.root)
            rows = []
            for option, method in (
                (self.dup_same_name, self.find_same_name_duplicates),
                (self.dup_version_like, self.find_version_like_duplicates),
                (self.dup_same_hash, self.find_same_hash_duplicates),
            ):
                self.check_cancelled()
                if option.isChecked():
                    rows.extend(method(files))
            self.check_cancelled()
            self.dup_scan_diagnostics["exact_hash_enabled"] = self.dup_same_hash.isChecked()
            self.completed.emit((self.root, files, merge_evidence(rows), self.dup_scan_diagnostics))
        except AuditCancelled:
            self.cancelled.emit()
        except Exception as exc:
            self.failed.emit(str(exc))
