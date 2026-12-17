"""Stand-alone local data management, live assessment and visual reports."""
from collections import Counter
from html import escape
from pathlib import Path

from nim_studio.ui.styles.theme import THEMES
from nim_studio.modules.data_management.overview_actions import (
    FRAMEWORKS, PRINCIPLES, wrap_overview, render_actions,
)
from nim_studio.ui.styles.components import page_heading, compact_row

from nim_studio.core.compat import (
    QCheckBox, QComboBox, QFileDialog, QGridLayout, QGroupBox, QHBoxLayout, QLabel,
    QLineEdit, QMessageBox, QPushButton, QTabWidget, QTextEdit, QVBoxLayout, QWidget,
    QTimer, QPrinter, QTextDocument, Qt, QScrollArea,
)
from nim_studio.modules.data_management.worker import AssessmentWorker
from nim_studio.services.assessment import compare_snapshots, observed_manifest_rows
from nim_studio.services.assessment_report import export_report, format_ratio, report_data, report_html


class DataManagementViewMixin:
    def build_data_management_tab(self):
        outer = QVBoxLayout(self.data_management_tab)
        outer.setContentsMargins(20, 16, 20, 20)
        outer.setSpacing(12)
        outer.addWidget(page_heading("Data Management & Governance",
                                     "Assess, improve and document the quality of a research dataset."))
        box = QGroupBox("Dataset and assessment scope")
        grid = QGridLayout(box)
        self.dm_root_path = QLineEdit()
        self.dm_root_path.setPlaceholderText("Select a project or existing dataset root")
        self.dm_browse_button = QPushButton("Browse")
        self.dm_browse_button.clicked.connect(self.browse_data_management_root)
        self.dm_manifest_path = QLineEdit()
        self.dm_manifest_path.setPlaceholderText("Optional: confirmed Nipoppy manifest.tsv")
        manifest_button = QPushButton("Select manifest")
        manifest_button.clicked.connect(lambda: self.dm_choose_file(self.dm_manifest_path, "TSV files (*.tsv)"))
        self.dm_validator_path = QLineEdit()
        self.dm_validator_path.setPlaceholderText("Optional local executable; defaults to bids-validator on PATH")
        validator_button = QPushButton("Select validator")
        validator_button.clicked.connect(lambda: self.dm_choose_file(self.dm_validator_path, "All files (*)"))
        self.dm_validate = QCheckBox("Run local Brain Imaging Data Structure validator")
        self.dm_validate.setChecked(True)
        self.dm_auto_refresh = QCheckBox("Auto-refresh every 60 seconds while this module is open")
        self.dm_scan_button = QPushButton("Refresh assessment")
        self.dm_scan_button.setObjectName("PrimaryAction")
        self.dm_scan_button.clicked.connect(self.start_dm_assessment)
        self.dm_summary_label = QLabel("No assessment yet. No data is modified.")
        self.dm_summary_label.setWordWrap(True)
        for r, label, field, button in [(0, "Dataset root", self.dm_root_path, self.dm_browse_button),
                                       (1, "Expected inventory", self.dm_manifest_path, manifest_button),
                                       (2, "Reference engine", self.dm_validator_path, validator_button)]:
            grid.addWidget(QLabel(label), r, 0)
            grid.addWidget(field, r, 1)
            grid.addWidget(button, r, 2)
        grid.addWidget(self.dm_validate, 3, 0, 1, 2)
        grid.addWidget(self.dm_auto_refresh, 4, 0, 1, 2)
        grid.addWidget(self.dm_scan_button, 3, 2)
        grid.addWidget(self.dm_summary_label, 5, 0, 1, 3)
        outer.addWidget(box)

        self.dm_cards = {}
        cards = QHBoxLayout()
        for name in ("BIDS", "FAIR", "Expected datatype coverage"):
            card = QLabel(FRAMEWORKS.get(name, name) + "\nNot assessed")
            card.setWordWrap(True)
            card.setObjectName("ScoreCard")
            card.setMinimumHeight(65)
            cards.addWidget(card, 1)
            self.dm_cards[name] = card
        outer.addLayout(cards)

        self.dm_tabs = QTabWidget()
        self.dm_overview = QTextEdit()
        self.dm_overview.setReadOnly(True)
        self.dm_overview.setPlainText("Select a dataset and refresh the assessment.")
        overview_page = QWidget()
        overview_layout = QVBoxLayout(overview_page)
        radar_box = QGroupBox("Research data evidence dashboard")
        radar_layout = QVBoxLayout(radar_box)
        chart_row = QHBoxLayout()
        self.dm_evidence_radars = []
        for heading in ("Satisfaction among assessed criteria", "Assessment coverage"):
            chart = QLabel(heading + "\nNot assessed")
            chart.setAlignment(Qt.AlignCenter)
            chart.setFixedHeight(260)
            chart.setMinimumWidth(320)
            chart_row.addWidget(chart, 1)
            self.dm_evidence_radars.append((heading, chart))
        radar_layout.addLayout(chart_row)
        radar_layout.setSpacing(10)
        radar_hint = QLabel("Satisfaction is calculated only among assessed criteria; coverage shows the proportion assessed. "
                            "No assessed evidence means not assessed, not zero satisfaction. These indicators do not certify compliance.")
        radar_hint.setWordWrap(True)
        radar_hint.setObjectName("HintLabel")
        radar_layout.addWidget(radar_hint)
        overview_layout.addWidget(radar_box)
        # Keep the charts and legend at their natural height even on small displays.
        # Scroll the complete overview instead of compressing its contents.
        self.dm_overview.setMinimumHeight(220)
        overview_layout.addWidget(self.dm_overview, 1)
        overview_scroll = QScrollArea()
        overview_scroll.setWidgetResizable(True)
        overview_scroll.setWidget(overview_page)
        self.dm_tabs.addTab(wrap_overview(self, overview_scroll), "Overview")
        self.dm_clear_evidence_radars()
        self.dm_flow = QTextEdit()
        self.dm_flow.setReadOnly(True)
        self.dm_flow.setPlainText("Scan a dataset to inspect the observed organization.")
        self.dm_tabs.addTab(self.dm_flow, "Data flow")
        findings_page = QWidget()
        findings_layout = QVBoxLayout(findings_page)
        filters = QHBoxLayout()
        self.dm_framework = QComboBox()
        self.dm_framework.addItem("All frameworks", "All frameworks")
        for key in ("BIDS", "FAIR", "Quality"):
            self.dm_framework.addItem(FRAMEWORKS[key], key)
        self.dm_severity = QComboBox()
        self.dm_severity.addItems(["All severities", "error", "warning", "review", "ignore"])
        for widget in (self.dm_framework, self.dm_severity):
            filters.addWidget(widget)
            widget.currentIndexChanged.connect(self.dm_render)
        filters.addStretch()
        findings_layout.addLayout(filters)
        self.dm_findings = QTextEdit()
        self.dm_findings.setReadOnly(True)
        findings_layout.addWidget(self.dm_findings)
        self.dm_tabs.addTab(findings_page, "Findings")
        report_page = QWidget()
        report_layout = QVBoxLayout(report_page)
        buttons = QHBoxLayout()
        self.dm_detail = QCheckBox("Include sensitive relative paths in export")
        self.dm_detail.toggled.connect(self.dm_render)
        buttons.addWidget(self.dm_detail)
        buttons.addStretch()
        self.dm_export_buttons = []
        for kind in ("html", "json", "tsv", "csv", "pdf"):
            button = QPushButton(kind.upper())
            button.clicked.connect(lambda checked=False, k=kind: self.dm_export(k))
            button.setEnabled(False)
            self.dm_export_buttons.append(button)
            buttons.addWidget(button)
        report_layout.addLayout(buttons)
        self.dm_report_text = QTextEdit()
        self.dm_report_text.setReadOnly(True)
        self.dm_report_text.setStyleSheet("QTextEdit { background: white; color: #202b3a; }")
        report_layout.addWidget(self.dm_report_text)
        self.dm_tabs.addTab(report_page, "Report preview")
        method = QTextEdit()
        method.setReadOnly(True)
        method.setPlainText(
            "Methodology and references\n\n"
            "Brain Imaging Data Structure: official local validator, structured findings; no self-defined compliance percentage.\n"
            "https://github.com/bids-standard/bids-validator\n\n"
            "Findability, accessibility, interoperability and reusability: selected local evidence indicators aligned with Research Data Alliance principles, not the complete model. "
            "Satisfied / assessed and assessed / all criteria; unassessed evidence is not a failure.\n"
            "https://doi.org/10.15497/rda00050\n\n"
            "Availability: observed expected participant/session/datatype tuples / confirmed expected tuples.\n"
            "https://nipoppy.readthedocs.io/en/latest/explanations/manifest.html\n\n"
            "Full supplementary methods: docs/assessment-methodology.md. "
            "Zero/unknown denominators are not assessed. No permanent history is required."
        )
        self.dm_tabs.addTab(method, "Methodology")
        outer.addWidget(self.dm_tabs, 1)
        self.dm_observed_button = QPushButton("Export observed manifest draft")
        self.dm_observed_button.setEnabled(False)
        self.dm_observed_button.clicked.connect(self.dm_export_observed)
        outer.addLayout(compact_row(self.dm_observed_button))
        self.dm_snapshot = None
        self.dm_baseline = None
        self.dm_comparison = None
        self.dm_worker = None
        self.dm_stale = False
        self.dm_scan_summary = self.empty_data_management_summary()
        for field in (self.dm_root_path, self.dm_manifest_path, self.dm_validator_path):
            field.textChanged.connect(self.dm_mark_stale)
        self.dm_validate.toggled.connect(self.dm_mark_stale)
        self.dm_refresh_timer = QTimer(self)
        self.dm_refresh_timer.setInterval(60000)
        self.dm_refresh_timer.timeout.connect(self.dm_auto_tick)
        self.dm_auto_refresh.toggled.connect(lambda enabled: self.dm_refresh_timer.start() if enabled else self.dm_refresh_timer.stop())

    def browse_data_management_root(self):
        folder = QFileDialog.getExistingDirectory(self, "Select project or dataset root")
        if folder:
            self.dm_root_path.setText(folder)

    def dm_choose_file(self, field, filters):
        path, _ = QFileDialog.getOpenFileName(self, "Select file", "", filters)
        if path:
            field.setText(path)

    def dm_mark_stale(self, *_):
        self.dm_stale = True
        self.dm_clear_evidence_radars()
        self.dm_summary_label.setText("Assessment settings changed. Refresh to obtain a current snapshot.")
        self.dm_set_export_enabled(False)

    def dm_set_export_enabled(self, enabled):
        for button in self.dm_export_buttons:
            button.setEnabled(enabled)
        self.dm_observed_button.setEnabled(enabled)

    def dm_auto_tick(self):
        if self.tabs.currentWidget() is self.data_management_tab and self.dm_root_path.text().strip():
            self.start_dm_assessment()

    def start_dm_assessment(self):
        if self.dm_worker and self.dm_worker.isRunning():
            return
        root = self.dm_root_path.text().strip()
        if not root or not Path(root).expanduser().is_dir():
            QMessageBox.warning(self, "Dataset root", "Select an existing dataset root.")
            return
        self.dm_scan_button.setEnabled(False)
        self.dm_set_export_enabled(False)
        self.dm_summary_label.setText("Assessing local inventory and selected reference engine…")
        self.dm_clear_evidence_radars()
        self.dm_stale = False
        self.dm_worker = AssessmentWorker(root, self.dm_manifest_path.text().strip() or None,
                                          self.dm_validator_path.text().strip() or None,
                                          self.dm_validate.isChecked(), self)
        self.dm_worker.completed.connect(self.dm_assessment_complete)
        self.dm_worker.failed.connect(self.dm_assessment_failed)
        self.dm_worker.finished.connect(self.dm_worker_finished)
        self.dm_worker.start()

    def dm_worker_finished(self):
        self.dm_scan_button.setEnabled(True)
        worker, self.dm_worker = self.dm_worker, None
        if worker is not None:
            worker.deleteLater()
        if not self.dm_stale and self.dm_snapshot:
            self.dm_render()

    def dm_assessment_complete(self, snapshot):
        if self.dm_stale:
            self.dm_summary_label.setText("Settings changed during the scan. Refresh again.")
            return
        comparable = compare_snapshots(self.dm_baseline, snapshot)
        if not self.dm_baseline or not comparable["comparable"]:
            self.dm_baseline = snapshot
        self.dm_snapshot = snapshot
        self.dm_comparison = comparable
        self.dm_summary_label.setText("Completed " + snapshot["timestamp"] +
                                      f" · {snapshot['inventory']['files']} files · Refresh after dataset edits.")
        self.dm_render()
        self.show_transformer_validator_snapshot(snapshot)
        self.dm_set_export_enabled(True)

    def dm_assessment_failed(self, message):
        self.dm_stale = True
        self.dm_summary_label.setText("Assessment unsuccessful: " + message)
        self.dm_clear_evidence_radars()
        self.dm_set_export_enabled(False)

    def refresh_data_management_dashboard(self):
        self.dm_render()

    def refresh_data_management_view(self):
        self.dm_render()

    def dm_clear_evidence_radars(self):
        for title, label in getattr(self, "dm_evidence_radars", []):
            label.clear()
            label.setPixmap(self.dm_make_evidence_radar(title, {k: None for k in "FAIR"}))
            label.setToolTip("No current assessment. Refresh to obtain evidence.")
        for key, card in getattr(self, "dm_cards", {}).items():
            card.setText(FRAMEWORKS.get(key, key) + "\nNot assessed")
        if hasattr(self, "dm_overview"):
            self.dm_overview.setPlainText("Select an existing dataset and refresh the assessment. Previous results are not current.")
        render_actions(self, None)

    def dm_render(self, *_):
        snapshot = self.dm_snapshot
        if not snapshot or self.dm_stale or (self.dm_worker and self.dm_worker.isRunning()):
            self.dm_clear_evidence_radars()
            return
        render_actions(self, snapshot)
        if not self.dm_stale and not (self.dm_worker and self.dm_worker.isRunning()):
            fair = snapshot["fair"]
            satisfaction = {k: item["satisfaction"]["percent"]
                            if item["assessment_coverage"]["percent"] else None
                            for k, item in fair.items()}
            coverage = {k: item["assessment_coverage"]["percent"] for k, item in fair.items()}
            for (title, label), values in zip(self.dm_evidence_radars, (satisfaction, coverage)):
                label.setPixmap(self.dm_make_evidence_radar(title, values))
                label.setToolTip("Selected local FAIR evidence indicators; not a compliance score.")
        elif self.dm_stale:
            self.dm_clear_evidence_radars()
        v = snapshot["validator"]
        b = v["counts"]
        self.dm_cards["BIDS"].setText(f"Brain Imaging Data Structure\n{v['status'].replace('_', ' ')}\n{b.get('error', 0)} errors · {b.get('warning', 0)} warnings"
                                      if v["complete"] else f"Brain Imaging Data Structure\n{v['status'].replace('_',' ')}")
        self.dm_cards["FAIR"].setText("Research data evidence (limited subset)\n" + " · ".join(
            PRINCIPLES.get(k, k) + ": " + (f"{x['satisfaction']['percent']:g}%" if x['satisfaction']['percent'] is not None else "Not assessed")
            for k, x in snapshot["fair"].items()))
        self.dm_cards["Expected datatype coverage"].setText("Expected datatype coverage\n" +
            format_ratio(snapshot["quality"]["expected_datatype_coverage"]))
        i = snapshot["inventory"]
        compare = self.dm_comparison
        counts = Counter(f["severity"] for f in snapshot["findings"])
        t = THEMES[self.theme_mode]
        def h(value):
            return escape(str(value))
        def table(rows):
            return ("<table width='100%' cellspacing='3' cellpadding='9'>" +
                    "".join("<tr>" + "".join(f"<td bgcolor='{t['soft']}'>{h(value)}</td>" for value in row)
                            + "</tr>" for row in rows) + "</table>")
        def document(content):
            return f"<html><body style='color:{t['text']};font-size:13px'>{content}</body></html>"
        self.dm_overview.setHtml(document(
            f"<h2>Dataset overview</h2><p>{h(snapshot['root'])}</p>" +
            table([("Files", i["files"], "Participants identified from standard paths", i["participants"]),
                   ("Sessions identified from standard paths", i["sessions"], "Observed participant–session–data type combinations", i["observed_tuples"]),
                   ("Total bytes", i["bytes"], "Inventory", "Incomplete" if i["incomplete"] else "Scan completed")]) +
            f"<p>Data types recognized from standard paths: {h(', '.join(i['datatypes']) or 'none recognized')}</p>" +
            "<p>Unrecognized participant, session or data type labels do not establish that the dataset contains no participants or recordings. Review non-standard organization separately.</p>" +
            ("<h2>Candidate inventory from source recognition</h2>" +
             table([("Proposed participants", i.get("candidate_participants",0), "Proposed sessions", i.get("candidate_sessions",0)),
                    ("Proposed data type combinations", i.get("candidate_tuples",0), "Data types", ', '.join(i.get("candidate_datatypes",[])) or 'None proposed')]) +
             "<p>Candidate identities and modalities require review. They are not validated standardized availability and are excluded from coverage ratings.</p>" +
             ("<p>Source recognition incomplete; ordinary file inventory is still available.</p>" if i.get("candidate_incomplete") else "") if i.get("candidate_tuples") or i.get("candidate_incomplete") or not i["observed_tuples"] else "") +
            f"<h2>Reference validator</h2><p>{h(v['detail'].replace('BIDS', 'Brain Imaging Data Structure'))}</p>" +
            "<h2>Findings and verified change</h2>" +
            table([("Errors", counts["error"], "Warnings", counts["warning"]),
                   ("Review", counts["review"], "Resolved", len(compare["resolved"]) if compare["comparable"] else "Not assessed"),
                   ("New", len(compare["new"]), "Persistent", len(compare["persistent"])),
                   ("Unverified", len(compare["unverified"]), "Verified resolution rate",
                    format_ratio(compare["verified_resolved_rate"]) if compare["comparable"] else "Not assessed")]) +
            "<h2>Research data evidence indicators</h2>" +
            "".join(f"<h3>{h(PRINCIPLES.get(principle, principle))} — {h(format_ratio(item['satisfaction']))}</h3>"
                    f"<p>Assessment coverage: {h(format_ratio(item['assessment_coverage']))}</p>" +
                    table([(c["name"], c["status"].replace("_", " ")) for c in item["criteria"]])
                    for principle, item in snapshot["fair"].items())
        ))
        stages = i["stage_counts"]
        self.dm_flow.setPlainText("Observed directory stages (not verified processing provenance)\n\n" +
            "\n    ↓\n".join(f"{stage}: {stages[stage]} files" for stage in
                ("Source data", "Subject-organized data", "Derivatives", "Analysis", "Outputs", "Other / dataset support")
                if stage in stages))
        findings = [f for f in snapshot["findings"] if (self.dm_framework.currentData() == "All frameworks" or f["framework"] == self.dm_framework.currentData())
                    and (self.dm_severity.currentText() == "All severities" or f["severity"] == self.dm_severity.currentText())]
        self.dm_findings.setHtml(document(
            f"<h2>{len(findings)} findings in selected filter</h2>" +
            ("".join(
                f"<table width='100%' cellpadding='10' cellspacing='0'><tr><td bgcolor='{t['soft']}'>"
                f"<b style='color:{t['bad'] if f['severity'] == 'error' else t['warn']}'>{h(f['severity'].upper())}</b>"
                f" · <b>{h(FRAMEWORKS.get(f['framework'], f['framework']))} / {h(f['rule'])}</b><br>"
                f"<span style='color:{t['muted']}'>{h(f['location'] or 'Dataset-level')}</span><br>"
                f"{h(f['message'])}<br><b>Recommended action:</b> {h(f['action'])}</td></tr></table><p></p>"
                for f in findings) or "<p>No findings in this filter.</p>")
        ))
        self.dm_report_text.setHtml(report_html(report_data(snapshot, compare, self.dm_detail.isChecked())))

    def dm_export(self, kind):
        if not self.dm_snapshot or self.dm_stale:
            return
        data = report_data(self.dm_snapshot, self.dm_comparison, self.dm_detail.isChecked())
        filename, _ = QFileDialog.getSaveFileName(self, "Export dated assessment", f"nim-assessment.{kind}",
                                                  f"{kind.upper()} files (*.{kind})")
        if not filename:
            return
        path = Path(filename)
        if path.suffix.lower() != "." + kind:
            path = path.with_suffix("." + kind)
        try:
            if kind == "pdf":
                doc = QTextDocument()
                doc.setHtml(report_html(data))
                printer = QPrinter(QPrinter.HighResolution)
                printer.setOutputFormat(QPrinter.PdfFormat)
                printer.setOutputFileName(str(path))
                doc.print_(printer)
            else:
                export_report(path, data, kind)
            QMessageBox.information(self, "Report exported", str(path))
        except OSError as exc:
            QMessageBox.warning(self, "Export failed", str(exc))

    def export_data_management_pdf(self):
        self.dm_export("pdf")

    def dm_export_observed(self):
        import csv
        if not self.dm_snapshot or self.dm_stale:
            return
        filename, _ = QFileDialog.getSaveFileName(self, "Export observed draft — not expected inventory",
                                                 "manifest_observed_DRAFT.tsv", "TSV files (*.tsv)")
        if filename:
            try:
                with Path(filename).open("w", encoding="utf-8", newline="") as file:
                    writer = csv.writer(file, delimiter="\t")
                    writer.writerow(["participant_id", "visit_id", "session_id", "datatype"])
                    writer.writerows(observed_manifest_rows(self.dm_snapshot))
                QMessageBox.information(self, "Observed manifest", "Review visit/session labels and expected availability before use.")
            except OSError as exc:
                QMessageBox.warning(self, "Export failed", str(exc))
