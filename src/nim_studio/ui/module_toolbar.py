"""Shared, additive module header. Existing controls remain the source of truth."""
from pathlib import Path
from PySide6.QtCore import QByteArray, QSize, QTimer, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QApplication, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QPushButton, QSizePolicy, QVBoxLayout, QWidget)
from nim_studio.ui.styles.theme import THEMES

# Attribute names intentionally point to the existing native buttons and fields.
MODULES = {
    'Project Setup': ('create_project_preview_button', 'Review and create project', 'SP_DirIcon',
        [('Project location','project_parent_path','project_browse_button'), ('Existing project','project_existing_path','project_browse_button')], None),
    'Dataset Setup': ('create_dataset_preview_button', 'Review and build dataset', 'SP_DirIcon',
        [('Dataset location','database_parent_path','database_browse_button')], None),
    'BIDS Transformer': ('transform_execute_button', 'Apply reviewed proposal', 'SP_ArrowRight',
        [('Source','transform_source','transform_source_button'), ('Destination','transform_output','transform_output_button')], ('transform_scan_button','Assess and propose')),
    'Metadata Builder': ('save_metadata_button', 'Save metadata outputs', 'SP_DialogSaveButton',
        [('Dataset root','metadata_scan_root','metadata_browse_scan_button')], ('metadata_scan_button','Scan dataset')),
    'Data Management': ('dm_scan_button', 'Refresh assessment', 'SP_BrowserReload',
        [('Dataset root','dm_root_path','dm_browse_button')], None),
    'Duplicate Audit': ('dup_scan_button', 'Start audit', 'SP_FileDialogContentsView',
        [('Scan location','dup_path','dup_browse')], None),
}


# Self-contained vector icons; no external assets, no emoji or platform-specific icons.
ICON_PATHS = {
    "Start": '<path d="M3 10.5 12 3l9 7.5V21h-6v-6H9v6H3z"/>',
    "Project Setup": '<path d="m12 3 9 5-9 5-9-5z M3 12l9 5 9-5 M3 16l9 5 9-5"/>',
    "Dataset Setup": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 10h18M9 10v10M6 7h.01M9 7h.01"/>',
    "BIDS Transformer": '<path d="M3 7h18l-4-4M21 7l-4 4M21 17H3l4-4M3 17l4 4"/>',
    "Metadata Builder": '<path d="M6 3h8l4 4v14H6z M14 3v5h5 M9 12h6 M9 16h6"/>',
    "Data Management": '<path d="M4 20V4 M4 20h17 M8 16v-5 M13 16V6 M18 16V9"/>',
    "Duplicate Audit": '<rect x="8" y="3" width="12" height="14" rx="2"/><path d="M16 21H6a2 2 0 0 1-2-2V9"/>',
    "folder": '<path d="M3 7h7l2 2h9v11H3z M3 7V5h7l2 2h7v2"/>',
    "copy": '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V4H4v12h4"/>',
    "arrow": '<path d="M4 12h15m-6-6 6 6-6 6"/>',
    "search": '<circle cx="10" cy="10" r="6"/><path d="m15 15 5 5"/>',
}

def vector_icon(name, color="#b7a5ff", size=24):
    path = ICON_PATHS.get(name, ICON_PATHS["folder"])
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24">'
           f'<g fill="none" stroke="{color}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{path}</g></svg>')
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    pix = QPixmap(size*2,size*2); pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix); renderer.render(painter); painter.end(); pix.setDevicePixelRatio(2)
    return QIcon(pix)

class PathProxy(QLineEdit):
    """Friendly display only; never commit an alias or an untouched stale path."""
    def __init__(self, source):
        super().__init__(source.text()); self.source = source; self.alias = None
        self.dirty = False; self.edit_start = source.text()
        self.textEdited.connect(self.mark_dirty)

    def mark_dirty(self, *_):
        self.dirty = True; self.alias = None

    def display_path(self, alias=None):
        if self.hasFocus() or self.dirty: return
        self.alias = alias
        value = alias or self.source.text()
        if self.text() != value: self.setText(value)

    def focusInEvent(self, event):
        self.edit_start = self.source.text()
        if not self.dirty:
            self.alias = None; self.setText(self.edit_start)
        super().focusInEvent(event)
        self.setCursorPosition(0)




class ModuleToolbar(QFrame):
    def __init__(self, owner):
        super().__init__(owner)
        self.owner = owner
        self.setObjectName('ModuleActionToolbar')
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        outer = QVBoxLayout(self); outer.setContentsMargins(8,5,8,4); outer.setSpacing(5)
        row = QHBoxLayout(); row.setSpacing(12)
        self.icon = QLabel(); self.icon.setFixedSize(32,32); row.addWidget(self.icon,0,Qt.AlignmentFlag.AlignTop)
        title_column = QVBoxLayout(); title_column.setContentsMargins(0,0,0,0); title_column.setSpacing(3)
        self.heading = QLabel(); self.heading.setObjectName('ModuleActionHeading'); title_column.addWidget(self.heading)
        self.description = QLabel(); self.description.setObjectName('ModuleDescription'); self.description.setWordWrap(True)
        self.description.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred); title_column.addWidget(self.description)
        row.addLayout(title_column,1)
        self.action_card = QFrame(); self.action_card.setObjectName('ModuleActionCard')
        card = QVBoxLayout(self.action_card); card.setContentsMargins(10,6,10,7); card.setSpacing(4)
        self.status = QLabel(); self.status.setObjectName('ModuleActionStatus'); self.status.setWordWrap(False); card.addWidget(self.status)
        actions = QHBoxLayout(); actions.setSpacing(6)
        self.secondary = QPushButton(); self.secondary.setObjectName('ModuleSecondaryAction'); self.secondary.setMinimumHeight(34); actions.addWidget(self.secondary)
        self.primary = QPushButton(); self.primary.setObjectName('ModulePrimaryAction'); self.primary.setMinimumHeight(40); self.primary.setMinimumWidth(228); self.primary.setIconSize(QSize(19,19)); actions.addWidget(self.primary)
        card.addLayout(actions); row.addWidget(self.action_card,0,Qt.AlignmentFlag.AlignRight)
        self.primary.clicked.connect(lambda: self.invoke(False)); self.secondary.clicked.connect(lambda: self.invoke(True))
        outer.addLayout(row)
        paths_row = QHBoxLayout(); paths_row.setContentsMargins(0,0,0,0); paths_row.setSpacing(8)
        self.path_area = QWidget(); self.path_layout = QVBoxLayout(self.path_area); self.path_layout.setContentsMargins(0,0,0,0); self.path_layout.setSpacing(3); paths_row.addWidget(self.path_area,1)
        self.details = QPushButton('Path details'); self.details.setObjectName('ModulePathTool'); self.details.setCheckable(True); self.details.setToolTip('Reveal the original full path controls in the workspace. Other advanced controls are always available.'); self.details.toggled.connect(self.sync_native_paths); paths_row.addWidget(self.details,0,Qt.AlignmentFlag.AlignTop)
        outer.addLayout(paths_row)
        self.hidden_native = []
        self.path_icons = []
        self.native_widgets = []
        self.rows = []; self.key = None; self.mode = None; self.theme = None
        self.timer = QTimer(self); self.timer.setInterval(300); self.timer.timeout.connect(self.refresh)
        owner.tabs.currentChanged.connect(self.rebuild)
        owner.project_mode.currentIndexChanged.connect(self.project_mode_changed)
        self.rebuild(); self.timer.start()

    def original(self, name):
        return getattr(self.owner, name, None)

    def invoke(self, secondary):
        spec = MODULES.get(self.key)
        if not spec: return
        target = spec[4][0] if secondary and spec[4] else spec[0] if not secondary else None
        button = self.original(target) if target else None
        if button is not None and button.isEnabled(): button.click()

    def active_paths(self):
        spec = MODULES.get(self.key)
        if not spec: return []
        paths = spec[3]
        if self.key == 'Project Setup':
            mode = self.owner.project_mode.currentIndex()
            paths = [paths[1 if mode == 1 else 0]]
        return paths

    def commit_path(self, source, proxy):
        if not proxy.dirty: return
        if source.isEnabled() and not source.isReadOnly():
            if source.text() != proxy.edit_start and source.text() != proxy.text():
                QMessageBox.information(self, 'Path changed', 'The original path changed while editing. The original value has been retained. Please edit the current path again.')
            elif source.text() != proxy.text():
                source.setText(proxy.text())
        proxy.dirty = False; proxy.alias = None; proxy.setText(source.text())
        proxy.edit_start = source.text()

    def restore_native_paths(self):
        for widget, was_hidden in self.hidden_native:
            widget.setHidden(was_hidden)
        self.hidden_native.clear()

    def find_path_label(self, original):
        # Match only the label in the exact same row/layout as the path field.
        parent = original.parentWidget()
        if parent is None: return None
        allowed = {'Parent folder','Existing project','Source folder','Destination BIDS root','Destination folder','Dataset root','Audit folder','Source','Destination','Source dataset','Project location','Dataset location','Scan location','Dataset location','Dataset folder','Dataset path','Output folder','Destination root','Project path'}
        def visit(layout):
            if layout is None: return None
            for i in range(layout.count()):
                item = layout.itemAt(i)
                if item.widget() is original:
                    if isinstance(layout,QGridLayout):
                        r,c,_,_ = layout.getItemPosition(i)
                        candidates = [layout.itemAt(j).widget() for j in range(layout.count()) if layout.getItemPosition(j)[0] == r and layout.getItemPosition(j)[1] < c]
                    else:
                        candidates = [layout.itemAt(j).widget() for j in range(i)]
                    return next((w for w in reversed(candidates) if isinstance(w,QLabel) and w.text().strip().rstrip(':') in allowed),None)
                if item.layout() is not None:
                    found = visit(item.layout())
                    if found is not None: return found
            return None
        return visit(parent.layout())

    def sync_native_paths(self, *_):
        if not hasattr(self,'hidden_native'): return
        if self.details.isChecked():
            self.restore_native_paths(); return
        existing = {id(w) for w,_ in self.hidden_native}
        for original,proxy,browse,browse_proxy,tutorial_btn in self.rows:
            if browse is None: continue  # Never hide a field if the replacement lacks a Browse action.
            label = self.find_path_label(original)
            if label is None: continue  # Unknown layout: retain native controls rather than hide unrelated widgets.
            for widget in (original,browse,label):
                if id(widget) not in existing:
                    self.hidden_native.append((widget,widget.isHidden())); existing.add(id(widget))
                if not widget.isHidden(): widget.hide()

    def restore_title(self):
        for widget,hidden in self.native_widgets: widget.setHidden(hidden)
        self.native_widgets.clear()

    def integrate_title(self):
        # Only exact existing page titles; never hide a section heading or other buttons.
        tab = self.owner.tabs.currentWidget()
        accepted = {self.key}
        if self.key == 'Data Management': accepted.add('Data Management & Governance')
        if tab is None: return
        title = next((w for w in tab.findChildren(QLabel) if w.objectName() == 'PageTitle' and w.text() in accepted),None)
        self.heading.setText(title.text() if title is not None else self.key)
        self.description.clear(); self.description.hide()
        if title is None: return
        self.native_widgets.append((title,title.isHidden())); title.hide()
        parent = title.parentWidget(); layout = parent.layout() if parent else None
        if layout is not None and layout.count() == 2 and layout.itemAt(0).widget() is title:
            hint = layout.itemAt(1).widget()
            if isinstance(hint,QLabel) and hint.objectName() == 'HintLabel':
                self.description.setText(hint.text()); self.description.show()
                self.native_widgets.append((hint,hint.isHidden())); hint.hide()

    def style_sidebar(self, dark):
        sidebar = self.owner.module_sidebar
        if dark:
            a,b,c,fg,selected,hover,border = '#24203b','#191b29','#12141e','#c5c6d6','#6951bf','#29263c','#353047'
        else:
            a,b,c,fg,selected,hover,border = '#f0e9ff','#f4f3fc','#f7f8fb','#42425a','#d7c7fb','#eae5f8','#ded8ee'
        # Scoped to the navigation list; header, logos, footer widgets and workspace stay unchanged.
        sidebar.setStyleSheet(f"""
QListWidget#ModuleSidebar {{background:qlineargradient(x1:0,y1:0,x2:0.9,y2:1,stop:0 {a},stop:0.48 {b},stop:1 {c});border:1px solid {border};border-radius:8px;padding:5px;color:{fg};outline:none;}}
QListWidget#ModuleSidebar::item {{border:1px solid transparent;border-radius:6px;padding:10px 8px;min-height:28px;color:{fg};}}
QListWidget#ModuleSidebar::item:hover {{background:{hover};}}
QListWidget#ModuleSidebar::item:selected {{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {selected},stop:1 {hover});color:{'#ffffff' if dark else '#292040'};border-left:3px solid #aa91ff;}}
""")
        sidebar.setIconSize(QSize(20,20))
        for i in range(sidebar.count()):
            item = sidebar.item(i); item.setIcon(vector_icon(item.text(), '#baa7ff' if dark else '#6446b7',20))

    def use_tutorial(self, source):
        root = getattr(self.owner, 'tutorial_root', None)
        if not root or not source.isEnabled() or source.isReadOnly(): return
        tutorial = Path(root) / 'source'
        if not tutorial.is_dir():
            QMessageBox.information(self, 'Tutorial source', 'The tutorial source is unavailable. Use the existing Tutorial Mode fetch control.'); return
        if source.text().strip() and Path(source.text()).resolve() != tutorial.resolve():
            if QMessageBox.question(self, 'Change dataset?', 'Use the tutorial source in this module? Changing paths may invalidate the current assessment or draft. Saved files will not be deleted.') != QMessageBox.Yes: return
        source.setText(str(tutorial))

    def project_mode_changed(self, *_):
        if self.key != 'Project Setup' or self.mode == self.owner.project_mode.currentIndex(): return
        # Native mode handler was connected during module construction, before this toolbar.
        for widget,was_hidden in self.hidden_native:
            if widget is getattr(self.owner,'project_browse_button',None): widget.setHidden(was_hidden)
        self.hidden_native.clear()
        self.rebuild()

    def rebuild(self, *_):
        # Restore the previous tab's controls before switching or changing project mode.
        self.restore_native_paths(); self.restore_title()
        for original,proxy,_,_,_ in self.rows:
            self.commit_path(original,proxy)
        self.key = self.owner.tabs.tabText(self.owner.tabs.currentIndex())
        spec = MODULES.get(self.key); self.setVisible(spec is not None)
        if not spec:
            self.refresh(); return
        self.integrate_title()
        self.primary.setText(spec[1]); self.primary.setIcon(vector_icon(self.key,'#ffffff',19))
        self.secondary.setVisible(spec[4] is not None)
        if spec[4]:
            self.secondary.setText(spec[4][1]); self.secondary.setIcon(vector_icon('search','#a992ff',17))
        while self.path_layout.count():
            item = self.path_layout.takeAt(0)
            if item.widget(): item.widget().hide(); item.widget().deleteLater()
        self.rows.clear(); self.path_icons.clear()
        self.mode = self.owner.project_mode.currentIndex() if self.key == 'Project Setup' else None
        for label, field, browse in self.active_paths():
            original, browse_button = self.original(field), self.original(browse)
            if original is None: continue
            line = QWidget(); layout = QHBoxLayout(line); layout.setContentsMargins(0,0,0,0); layout.setSpacing(5)
            folder = QLabel(); folder.setFixedSize(18,18); layout.addWidget(folder)
            name = QLabel(label); name.setMinimumWidth(94); name.setObjectName('ModulePathLabel'); layout.addWidget(name)
            proxy = PathProxy(original); proxy.setObjectName('ModulePathField'); proxy.setMinimumWidth(80); proxy.setPlaceholderText('Select folder'); proxy.setClearButtonEnabled(True)
            proxy.editingFinished.connect(lambda s=original,p=proxy: self.commit_path(s,p)); layout.addWidget(proxy,1)
            copy = QPushButton(); copy.setObjectName('ModulePathTool'); copy.setAccessibleName('Copy full path'); copy.setFixedWidth(30); copy.setToolTip('Copy full path'); copy.clicked.connect(lambda checked=False,s=original: QApplication.clipboard().setText(s.text())); layout.addWidget(copy)
            browse_proxy = QPushButton('Browse'); browse_proxy.setObjectName('ModulePathTool'); layout.addWidget(browse_proxy)
            self.path_icons.append((folder,copy,browse_proxy))
            if browse_button is not None: browse_proxy.clicked.connect(lambda checked=False,b=browse_button: b.click() if b.isEnabled() else None)
            else: browse_proxy.setEnabled(False)
            tutorial_btn = None
            if field in ('transform_source','metadata_scan_root','dm_root_path','dup_path'):
                tutorial_btn = QPushButton('Tutorial source'); tutorial_btn.setObjectName('ModulePathTool'); tutorial_btn.clicked.connect(lambda checked=False,s=original: self.use_tutorial(s)); layout.addWidget(tutorial_btn)
            self.path_layout.addWidget(line); self.rows.append((original,proxy,browse_button,browse_proxy,tutorial_btn))
        self.sync_native_paths(); self.refresh()

    def refresh(self):
        theme = getattr(self.owner,'theme_mode','dark')
        if theme not in THEMES: theme = 'dark'
        dark = theme == 'dark'; t = THEMES[theme]; accent = '#b7a5ff' if dark else '#6446b7'
        if theme != self.theme:
            self.theme = theme
            self.style_sidebar(dark)
            panel = '#1c1b2b' if dark else '#f7f4ff'
            self.setStyleSheet(f"""
QFrame#ModuleActionToolbar {{background:transparent;border:0;}}
QFrame#ModuleActionCard {{background:{panel};border:1px solid {'#65518d' if dark else '#c3b0ed'};border-radius:9px;}}
QLabel#ModuleActionHeading {{font-size:23px;font-weight:600;color:{t['text']};background:transparent;}}
QLabel#ModuleDescription,QLabel#ModulePathLabel {{color:{t['muted']};background:transparent;}}
QLabel#ModuleActionStatus {{color:{t['muted']};font-size:11px;background:transparent;}}
QPushButton#ModulePrimaryAction {{color:white;border:1px solid #a48aff;border-radius:8px;padding:8px 15px;font-size:13px;font-weight:600;background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #7956df,stop:1 #465dc8);}}
QPushButton#ModulePrimaryAction:hover {{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #8b68ed,stop:1 #5c72e0);}}
QPushButton#ModulePrimaryAction:disabled {{background:{t['soft']};color:{t['muted']};border-color:{t['line']};}}
QPushButton#ModuleSecondaryAction {{padding:5px 8px;border:1px solid {t['line']};border-radius:5px;}}
QPushButton#ModulePathTool {{padding:3px 7px;min-height:23px;border:1px solid {t['line']};border-radius:5px;}}
QPushButton#ModulePathTool:checked {{border-color:{accent};}}
QLineEdit#ModulePathField {{padding:3px 7px;min-height:22px;border:1px solid {t['line']};border-radius:5px;}}
""")
        spec = MODULES.get(self.key)
        if not spec: return
        if self.key == 'Project Setup' and self.mode != self.owner.project_mode.currentIndex():
            self.project_mode_changed(); return
        if not self.details.isChecked(): self.sync_native_paths()
        if getattr(self,'icon_key',None) != (self.key,theme,id(self.path_icons[0][0]) if self.path_icons else 0):
            self.icon_key = (self.key,theme,id(self.path_icons[0][0]) if self.path_icons else 0)
            self.icon.setPixmap(vector_icon(self.key,accent,28).pixmap(QSize(28,28)))
            for folder,copy,browse_proxy in self.path_icons:
                folder.setPixmap(vector_icon('folder',accent,16).pixmap(QSize(16,16)))
                copy.setIcon(vector_icon('copy',accent,16)); browse_proxy.setIcon(vector_icon('folder',accent,16))
            if spec[4]: self.secondary.setIcon(vector_icon('search',accent,17))
        primary = self.original(spec[0]); enabled = bool(primary is not None and primary.isEnabled())
        self.primary.setEnabled(enabled)
        if spec[4]:
            secondary = self.original(spec[4][0]); self.secondary.setEnabled(bool(secondary is not None and secondary.isEnabled()))
        root = getattr(self.owner,'tutorial_root',None)
        source_ready = bool(root and (Path(root)/'source').is_dir())
        for original,proxy,browse,browse_proxy,tutorial_btn in self.rows:
            alias = None
            if source_ready and original.text().strip():
                try:
                    selected = Path(original.text()).resolve()
                    workspace = Path(root).resolve()
                    if selected == workspace / 'source': alias = 'NIM_Synth_Tut_01 / Source dataset'
                    elif selected == workspace / 'bids_output': alias = 'NIM_Synth_Tut_01 / Output workspace'
                    elif selected == workspace: alias = 'NIM_Synth_Tut_01 / Workspace'
                    elif selected == workspace / 'project': alias = 'NIM_Synth_Tut_01 / Project location'
                    elif selected.is_relative_to(workspace): alias = 'NIM_Synth_Tut_01 / ' + selected.relative_to(workspace).as_posix()
                except (OSError, ValueError): pass
            proxy.display_path(alias)
            proxy.setToolTip(original.text()); proxy.setReadOnly(original.isReadOnly() or not original.isEnabled())
            browse_proxy.setEnabled(bool(browse is not None and browse.isEnabled()))
            if tutorial_btn is not None: tutorial_btn.setVisible(source_ready); tutorial_btn.setEnabled(original.isEnabled() and not original.isReadOnly())
        self.status.setText(('Tutorial workspace  ·  ' if source_ready else '') + ('Action available — review inputs' if enabled else 'Complete required steps'))
