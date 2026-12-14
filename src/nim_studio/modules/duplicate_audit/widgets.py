"""Small theme-aware status indicator for the Duplicate Audit dashboard."""
try:
    from PySide6.QtCore import QRectF, Qt, QTimer
    from PySide6.QtGui import QColor, QPainter, QPen
    from PySide6.QtWidgets import QWidget
except ImportError:
    from PySide2.QtCore import QRectF, Qt, QTimer
    from PySide2.QtGui import QColor, QPainter, QPen
    from PySide2.QtWidgets import QWidget

from nim_studio.ui.styles.theme import THEMES


class AuditSpinner(QWidget):
    """A narrow animated arc; stops immediately outside an active audit."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(19, 19)
        self.setAccessibleName("Audit idle")
        self.status = "idle"
        self.angle = 0
        self.timer = QTimer(self)
        self.timer.setInterval(32)
        self.timer.timeout.connect(self.advance)

    def advance(self):
        self.angle = (self.angle + 12) % 360
        self.update()

    def set_status(self, status):
        self.status = status
        self.setAccessibleName(f"Audit {status}")
        self.setToolTip(f"Audit {status}")
        if status == "running":
            self.timer.start()
        else:
            self.timer.stop()
        self.update()

    def paintEvent(self, event):
        theme = THEMES.get(getattr(self.window(), "theme_mode", "dark"), THEMES["dark"])
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(2.5, 2.5, 14, 14)
        pen = QPen(QColor(theme["line"]), 1.8)
        pen.setCapStyle(Qt.RoundCap)
        painter.setPen(pen)
        painter.drawEllipse(rect)
        if self.status == "running":
            pen.setColor(QColor(theme["accent"]))
            painter.setPen(pen)
            painter.drawArc(rect, self.angle * 16, 110 * 16)
        elif self.status == "complete":
            pen.setColor(QColor(theme["good"]))
            painter.setPen(pen)
            painter.drawLine(5, 10, 8, 13)
            painter.drawLine(8, 13, 14, 6)
        elif self.status in ("failed", "cancelled"):
            pen.setColor(QColor(theme["bad" if self.status == "failed" else "muted"]))
            painter.setPen(pen)
            painter.drawLine(6, 6, 13, 13)
            painter.drawLine(13, 6, 6, 13)
        painter.end()
