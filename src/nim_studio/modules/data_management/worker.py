"""Background local assessment worker."""
try:
    from PySide6.QtCore import QThread, Signal
except ImportError:
    from PySide2.QtCore import QThread, Signal

from nim_studio.services.assessment import assess_dataset


class AssessmentWorker(QThread):
    completed = Signal(object)
    failed = Signal(str)

    def __init__(self, root, manifest, executable, validate, parent=None):
        super().__init__(parent)
        self.args = (root, manifest, executable, validate)

    def run(self):
        try:
            self.completed.emit(assess_dataset(*self.args))
        except Exception as exc:
            self.failed.emit(str(exc))
