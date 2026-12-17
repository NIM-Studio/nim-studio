"""Read-only evidence status panel and explicit navigation to existing modules."""
from pathlib import Path
from html import escape
try:
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
        QScrollArea, QSplitter, QFrame, QMessageBox, QSizePolicy)
except ImportError:
    from PySide2.QtCore import Qt
    from PySide2.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
        QScrollArea, QSplitter, QFrame, QMessageBox, QSizePolicy)
from nim_studio.ui.styles.theme import THEMES

PRINCIPLES = {'F': 'Findability', 'A': 'Accessibility', 'I': 'Interoperability', 'R': 'Reusability'}
FRAMEWORKS = {'BIDS': 'Brain Imaging Data Structure', 
              'FAIR': 'Findability, Accessibility, Interoperability and Reusability', 'Quality': 'Data quality'}


def metric_text(metric):
    p = metric.get('percent')
    if p is None:
        return 'Not assessed'
    return f"{p:g}% ({metric['numerator']}/{metric['denominator']})"


def evidence_status(group):
    states = [c['status'] for c in group['criteria']]
    if not any(s != 'not_assessed' for s in states):
        return 'Not assessed', 'muted'
    if 'not_satisfied' in states:
        return 'Needs attention', 'bad'
    if 'not_assessed' in states:
        return 'Partially assessed', 'warn'
    return 'Satisfied', 'good'


def open_action(owner, action):
    """Never transfer, scan, export or modify a file on a navigation click."""
    if action in ('validation_findings', 'evidence_findings', 'quality_findings'):
        key = {'validation_findings':'BIDS','evidence_findings':'FAIR','quality_findings':'Quality'}[action]
        idx = owner.dm_framework.findData(key)
        if idx < 0:
            idx = owner.dm_framework.findText(key)
        if idx >= 0:
            owner.dm_framework.setCurrentIndex(idx)
        owner.dm_severity.setCurrentIndex(0)
        for i in range(owner.dm_tabs.count()):
            if owner.dm_tabs.tabText(i) == 'Findings':
                owner.dm_tabs.setCurrentIndex(i)
                break
        return
    targets = {
        'structure': ('transformer_tab', 'enable_bids_transformer', 'transform_source', None, ('_transform_scan_worker','_transform_transfer_worker')),
        'metadata': ('metadata_tab', 'enable_metadata_builder', 'metadata_scan_root', 'Metadata templates', ('metadata_worker',)),
        'manifest': ('metadata_tab', 'enable_metadata_builder', 'metadata_scan_root', 'Manifest', ('metadata_worker',)),
        'duplicates': ('duplicate_tab', 'enable_duplicate_audit', 'dup_path', None, ('dup_worker',)),
    }
    tab_name, enabled_name, field_name, subtab, workers = targets[action]
    if any(w is not None and w.isRunning() for w in (getattr(owner, n, None) for n in workers)):
        QMessageBox.information(owner, 'Processing in progress', 'Finish or cancel the current operation before changing the dataset.')
        return
    root_text = owner.dm_root_path.text().strip()
    root = Path(root_text).expanduser() if root_text else None
    if root is None or not root.is_dir():
        QMessageBox.information(owner, 'Select dataset', 'Choose an existing dataset folder in Data Management first.')
        return
    field = getattr(owner, field_name)
    if not field.isEnabled() or field.isReadOnly():
        QMessageBox.information(owner, 'Dataset path locked', 'Finish the current operation before changing the selected folder.')
        return
    selected = field.text().strip()
    if selected and Path(selected).expanduser().resolve() != root.resolve():
        if QMessageBox.question(owner, 'Use assessed dataset?',
                'This module currently points to another dataset. Switch its selected folder to:\n' + str(root) +
                '\n\nChanging a dataset may reset an existing review draft. Continue?') != QMessageBox.Yes:
            return
    tab = getattr(owner, tab_name)
    index = owner.tabs.indexOf(tab)
    if index < 0:
        return
    if not owner.tabs.isTabVisible(index):
        if QMessageBox.question(owner, 'Enable module?', 'This module is currently disabled. Enable it and open the review workspace?') != QMessageBox.Yes:
            return
        getattr(owner, enabled_name).setChecked(True)
        owner.update_tab_visibility()
    if not selected or Path(selected).expanduser().resolve() != root.resolve():
        field.setText(str(root))
    owner.tabs.setCurrentWidget(tab)
    if subtab:
        for i in range(owner.metadata_workspaces.count()):
            if owner.metadata_workspaces.tabText(i) == subtab:
                owner.metadata_workspaces.setCurrentIndex(i)
                break


def wrap_overview(owner, existing_overview):
    """Keep the existing scrollable overview and add an independently scrollable right panel."""
    splitter = QSplitter(Qt.Horizontal)
    splitter.setChildrenCollapsible(False)
    splitter.addWidget(existing_overview)
    side = QScrollArea()
    side.setWidgetResizable(True)
    side.setMinimumWidth(300)
    body = QWidget()
    owner.dm_action_layout = QVBoxLayout(body)
    owner.dm_action_layout.setContentsMargins(8, 8, 8, 8)
    owner.dm_action_layout.setSpacing(10)
    side.setWidget(body)
    splitter.addWidget(side)
    splitter.setStretchFactor(0, 3)
    splitter.setStretchFactor(1, 2)
    splitter.setSizes([780, 440])
    render_actions(owner, None)
    return splitter


def render_actions(owner, snapshot):
    layout = getattr(owner, 'dm_action_layout', None)
    if layout is None:
        return
    while layout.count():
        child = layout.takeAt(0)
        if child.widget():
            child.widget().hide()
            child.widget().deleteLater()
    t = THEMES[owner.theme_mode]
    def label(value):
        w = QLabel(value); w.setTextFormat(Qt.PlainText); w.setWordWrap(True)
        w.setMinimumWidth(0)
        w.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        return w
    def text(value, muted=False):
        w = label(value)
        if muted: w.setObjectName('HintLabel')
        layout.addWidget(w)
    def card(title, status, color, detail, action, button, criteria=()):
        frame = QFrame()
        frame.setObjectName('EvidenceActionCard')
        frame.setStyleSheet('QFrame#EvidenceActionCard { background-color: %s; border: 1px solid %s; border-left: 4px solid %s; border-radius: 8px; }' % (t['panel'], t['line'], t[color]))
        v = QVBoxLayout(frame); v.setContentsMargins(10, 9, 10, 9); v.setSpacing(5)
        heading = label(title); heading.setStyleSheet('font-weight: 600;'); v.addWidget(heading)
        row = QHBoxLayout()
        rating = label(status); rating.setStyleSheet('color: %s; font-weight: 600;' % t[color]); row.addWidget(rating, 1)
        btn = QPushButton(button); btn.clicked.connect(lambda checked=False, a=action: open_action(owner,a)); row.addWidget(btn)
        v.addLayout(row)
        if detail:
            note = label(detail); note.setObjectName('HintLabel'); v.addWidget(note)
        for criterion, state in criteria:
            words, shade = {'satisfied':('Satisfied','good'),'not_satisfied':('Not satisfied','bad'),'not_assessed':('Not assessed','muted')}.get(state,('Not assessed','muted'))
            line = QHBoxLayout(); name = label(criterion); line.addWidget(name, 1)
            result = QLabel(words); result.setStyleSheet('color: %s;' % t[shade]); line.addWidget(result)
            v.addLayout(line)
        layout.addWidget(frame)
    title=QLabel('Assessment & recommended actions'); title.setWordWrap(True); title.setStyleSheet('font-size: 15px; font-weight: 600;'); layout.addWidget(title)
    if not snapshot:
        text('Refresh the assessment to obtain current evidence and ratings. No compliance score has been assigned.', True)
    else:
        text('Satisfaction measures only assessed criteria. Coverage measures how much of the indicator set was assessed. These are local evidence indicators, not certification.', True)
        v = snapshot['validator']; counts = v.get('counts', {})
        if not v['complete']:
            status, color, action, btn = 'Not assessed', 'muted', 'structure', 'Review structure'
        elif counts.get('error',0):
            status, color, action, btn = 'Errors detected', 'bad', 'validation_findings', 'Review findings'
        elif counts.get('warning',0):
            status, color, action, btn = 'Warnings detected', 'warn', 'validation_findings', 'Review findings'
        else:
            status, color, action, btn = 'No errors reported', 'good', 'validation_findings', 'Review findings'
        card('Brain Imaging Data Structure', status,color,
             f"{counts.get('error',0)} errors · {counts.get('warning',0)} warnings" if v['complete'] else v['detail'].replace('BIDS','Brain Imaging Data Structure'),action,btn)
        for key in ('F','A','I','R'):
            group = snapshot['fair'][key]; state, shade = evidence_status(group)
            action, button = {'F':('metadata','Review metadata'),'A':('evidence_findings','Review evidence'),
                              'I':('structure','Review structure'),'R':('metadata','Review metadata')}[key]
            criteria = [(c['name'].replace('PID','Persistent identifier').replace('BIDS','Brain Imaging Data Structure'),c['status']) for c in group['criteria']]
            card(PRINCIPLES[key],state,shade,'Satisfaction: '+metric_text(group['satisfaction'])+'\nAssessment coverage: '+metric_text(group['assessment_coverage']),action,button,criteria)
        coverage = snapshot['quality']['expected_datatype_coverage']; score = coverage['percent']
        card('Expected data type coverage', 'Not assessed' if score is None else 'Complete' if score == 100 else 'Missing expected data',
             'muted' if score is None else 'good' if score == 100 else 'warn',metric_text(coverage), 'manifest','Review manifest')
    text('Additional tools',True)
    for caption, action in [('Review dataset structure','structure'),('Review metadata','metadata'),('Review study manifest','manifest'),('Check for duplicate files','duplicates')]:
        button=QPushButton(caption); button.clicked.connect(lambda checked=False,a=action:open_action(owner,a)); layout.addWidget(button)
    layout.addStretch(1)
