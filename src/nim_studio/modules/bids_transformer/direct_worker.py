"""GUI-thread independent wrappers around the direct move service."""
try:
    from PySide6.QtCore import QThread, Signal
except ImportError:
    from PySide2.QtCore import QThread, Signal

from nim_studio.services.direct_transform import prepare_direct_plan, execute_direct_plan


class DirectTransformerWorker(QThread):
    progress = Signal(str, int, int)

    def __init__(self, *, rows=None, root=None, plan=None, verify=False, parent=None):
        super().__init__(parent)
        self.rows, self.root, self.plan, self.verify = rows, root, plan, verify
        self.result = None
        self.error = None

    def run(self):
        try:
            if self.rows is not None:
                self.progress.emit("Checking direct transformation paths…", 0, 0)
                self.result = prepare_direct_plan(self.rows, self.root, self.isInterruptionRequested)
            else:
                self.result = execute_direct_plan(self.plan, self.verify, self.isInterruptionRequested, self.progress.emit)
        except Exception as exc:
            self.error = str(exc)
