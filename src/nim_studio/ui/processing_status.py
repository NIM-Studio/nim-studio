"""Compact shared bottom-left processing indicator; no change to other modules."""
from nim_studio.core.compat import QHBoxLayout, QLabel, QPushButton, QProgressBar, QVBoxLayout
try:
    from PySide6.QtWidgets import QFrame
except ImportError:
    from PySide2.QtWidgets import QFrame


class ProcessingStatus(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("ProcessingStatusCard")
        self.setFixedWidth(200)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(11, 9, 11, 9)
        layout.setSpacing(5)
        header = QHBoxLayout()
        title = QLabel("Data processing")
        title.setObjectName("ProcessingStatusTitle")
        header.addWidget(title)
        header.addStretch(1)
        self.cancel = QPushButton("Cancel")
        self.cancel.setObjectName("ProcessingStatusCancel")
        self.cancel.setFixedHeight(21)
        header.addWidget(self.cancel)
        layout.addLayout(header)
        self.label = QLabel("Ready")
        self.label.setObjectName("ProcessingStatusLabel")
        self.label.setWordWrap(True)
        layout.addWidget(self.label)
        self.track = QProgressBar()
        self.track.setObjectName("ProcessingStatusTrack")
        self.track.setFixedHeight(5)
        self.track.setTextVisible(False)
        layout.addWidget(self.track)
        self.cancel.hide()
        self.track.setRange(0, 1)
        self.track.setValue(0)

    def update_stage(self, message, done=0, total=0):
        self.label.setText(f"{message}\n{done:,} / {total:,}" if total > 0 else
                           f"{message}\n{done:,} files" if done else message)
        self.track.setRange(0, total if total else 0)
        if total:
            self.track.setValue(min(done, total))
        self.cancel.show()
        self.cancel.setEnabled(True)

    def cancelling(self):
        self.label.setText("Cancelling…")
        self.cancel.setEnabled(False)

    def finish(self, message, success=False):
        self.label.setText(message)
        self.track.setRange(0, 1)
        self.track.setValue(1 if success else 0)
        self.cancel.hide()
