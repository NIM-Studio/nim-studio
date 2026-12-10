"""Expandable project components with a genuine parent/child folder tree."""
from html import escape
from nim_studio.core.compat import QCheckBox, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget
from .profiles import NIM_ARCHITECTURE_URL, folder_paths, change_path_selection
from nim_studio.ui.styles.components import hint

def architecture_link():
    label = QLabel(f'<a href="{escape(NIM_ARCHITECTURE_URL)}">NIM Studio architecture &amp; principles ↗</a>')
    label.setOpenExternalLinks(True)
    label.setWordWrap(True)
    return label

class ResearchComponentCard(QGroupBox):
    """Folder options are indented and collapsible; each branch retains free-text customization."""

    def __init__(self, title, rationale, children, *, selected=False, defaults=(), custom=True, changed=None):
        super().__init__()
        self.setObjectName("ResearchComponent")
        self.setContentsMargins(0, 0, 0, 0)
        self._changed = changed
        self._allows_custom = custom
        self._syncing = False
        self._paths = folder_paths(children)
        self._defaults = set(folder_paths(defaults))
        self._checks = {}
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 2, 8, 2)
        layout.setSpacing(6)
        top = QHBoxLayout()
        self.component = QCheckBox(title)
        self.component.setChecked(selected)
        self.expand = QPushButton("Customize ▸")
        self.expand.setCheckable(True)
        self.expand.setAccessibleName(f"Show or hide {title} folder options and custom entry")
        top.addWidget(self.component, 1)
        top.addWidget(self.expand)
        layout.addLayout(top)
        self.component.setToolTip(rationale)
        self.summary = hint("")
        self.details = QWidget()
        d = QVBoxLayout(self.details)
        d.setContentsMargins(0, 6, 0, 0)
        d.setSpacing(6)
        d.addWidget(hint(rationale))
        d.addWidget(self.summary)

        # The beta free-text field is deliberately above the tree, not buried
        # underneath dozens of selections. Nested paths and commas are supported.
        self.custom = QLineEdit()
        self.custom.setPlaceholderText("e.g. meetings, design/pilots")
        self.custom.setAccessibleName(f"Custom subfolders for {title}")
        self.custom.setToolTip("Comma-separated relative subfolder paths; / creates a nested folder")
        if custom:
            d.addWidget(QLabel("Custom subfolders"))
            d.addWidget(self.custom)
            d.addWidget(hint("Separate names with commas. Use / for nested folders."))
        else:
            self.custom.hide()
        if self._paths:
            d.addWidget(QLabel("Folder options"))
            self._build_level(d, "")
            if any("/" in p for p in self._paths):
                d.addWidget(hint("Expand a folder to see its children. Selecting a child includes its parent."))
        self.checks = list(self._checks.values())
        self.custom.textChanged.connect(self.update_summary)
        # Each component expands its own options directly beneath its header.
        layout.addWidget(self.details)
        self.details.hide()
        self.expand.toggled.connect(self.update_expansion)
        self.component.toggled.connect(self.update_summary)
        self.set_defaults()

    def _build_level(self, layout, parent):
        prefix = parent + "/" if parent else ""
        for path in self._paths:
            if not path.startswith(prefix) or "/" in path[len(prefix):]:
                continue
            has_children = any(p.startswith(path + "/") for p in self._paths)
            row = QHBoxLayout()
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(5)
            if has_children:
                disclose = QPushButton("▸")
                disclose.setCheckable(True)
                disclose.setFixedWidth(28)
                disclose.setStyleSheet("padding: 0px; min-width: 0px;")
                disclose.setAccessibleName(f"Expand or collapse {path}")
                row.addWidget(disclose)
            else:
                row.addSpacing(33)
            cb = QCheckBox(path.rsplit("/", 1)[-1])
            cb.setProperty("relativePath", path)
            cb.setToolTip(path)
            self._checks[path] = cb
            row.addWidget(cb, 1)
            if path not in self._defaults and not has_children:
                row.addWidget(hint("Optional"))
            layout.addLayout(row)
            cb.toggled.connect(lambda checked, p=path: self._toggle_path(p, checked))
            if has_children:
                nested = QWidget()
                sub = QVBoxLayout(nested)
                sub.setContentsMargins(22, 0, 0, 0)
                sub.setSpacing(4)
                self._build_level(sub, path)
                layout.addWidget(nested)
                nested.hide()
                def expand(checked, widget=nested, button=disclose):
                    widget.setVisible(checked)
                    button.setText("▾" if checked else "▸")
                disclose.toggled.connect(expand)

    def selected_paths(self):
        return [path for path, cb in self._checks.items() if cb.isChecked()]

    def _set_paths(self, paths):
        self._syncing = True
        try:
            for path, cb in self._checks.items():
                blocked = cb.blockSignals(True)
                cb.setChecked(path in paths)
                cb.blockSignals(blocked)
        finally:
            self._syncing = False
        self.update_summary()

    def _toggle_path(self, path, checked):
        if not self._syncing:
            self._set_paths(change_path_selection(self.selected_paths(), path, checked))

    def set_defaults(self):
        self._set_paths(self._defaults)

    def set_paths(self, paths):
        self._set_paths(set(folder_paths(paths)))

    def select_all(self):
        self._set_paths(set(self._paths))

    def update_expansion(self, expanded):
        self.expand.setText("Customize ▾" if expanded else "Customize ▸")
        self.details.setVisible(expanded)

    def update_summary(self, *_):
        count = len(self.selected_paths())
        custom_count = len([v for v in self.custom.text().split(",") if v.strip()]) if self._allows_custom else 0
        if self.component.isChecked():
            if count or custom_count:
                suffix = f" · {custom_count} custom paths" if self._allows_custom else ""
                self.summary.setText(f"{count} selected folders{suffix}")
            else:
                self.summary.setText("Included · main folder only")
        else:
            self.summary.setText("Not included · options are retained")
        for cb in self._checks.values():
            cb.setEnabled(self.component.isChecked())
        self.custom.setEnabled(self.component.isChecked())
        if self._changed:
            self._changed()
