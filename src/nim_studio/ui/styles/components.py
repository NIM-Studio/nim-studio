"""Reusable native presentation components; no dataset processing or file writes."""
from nim_studio.core.compat import QLabel, QHBoxLayout, QVBoxLayout, QPixmap, Qt, QWidget
try:
    from PySide6.QtWidgets import QFrame
except ImportError:
    from PySide2.QtWidgets import QFrame


def hint(text):
    label = QLabel(text)
    label.setObjectName("HintLabel")
    label.setWordWrap(True)
    return label


def page_heading(title, description):
    box = QWidget()
    layout = QVBoxLayout(box)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(3)
    label = QLabel(title)
    label.setObjectName("PageTitle")
    layout.addWidget(label)
    layout.addWidget(hint(description))
    return box


def compact_row(*widgets):
    row = QHBoxLayout()
    row.setSpacing(8)
    for widget in widgets:
        row.addWidget(widget)
    row.addStretch()
    return row


class ToolGoals(QFrame):
    """One tool's goals, with a measured/proposed/not-run status supplied by the caller."""

    def __init__(self, studio, name, subtitle, logo, goals):
        super().__init__()
        self.setObjectName("QualityPanel")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 9, 12, 9)
        layout.setSpacing(4)
        header = QHBoxLayout()
        image = QLabel()
        image.setFixedSize(34, 34)
        pixmap = QPixmap(str(studio.get_asset_path(logo)))
        if not pixmap.isNull():
            image.setPixmap(pixmap.scaled(34, 34, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            image.setText("•")
        header.addWidget(image)
        titles = QVBoxLayout()
        titles.setSpacing(0)
        title = QLabel(name)
        title.setObjectName("ToolTitle")
        titles.addWidget(title)
        titles.addWidget(hint(subtitle))
        header.addLayout(titles, 1)
        layout.addLayout(header)
        self.labels = []
        for goal in goals:
            row = QHBoxLayout()
            key = QLabel(goal)
            key.setWordWrap(True)
            value = hint("Not assessed")
            value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            row.addWidget(key, 2)
            row.addWidget(value, 3)
            layout.addLayout(row)
            self.labels.append(value)

    def update_values(self, values):
        for label, value in zip(self.labels, values):
            label.setText(value)
