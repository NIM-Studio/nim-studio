"""Extracted beta methods; shared application state retained for compatibility."""
from nim_studio.core.compat import Path, QFileDialog, QMessageBox, QPrinter, QTextDocument


class DataManagementReportingMixin:
    def build_dataset_health_report(self):
        summary = getattr(self, "dm_scan_summary", self.empty_data_management_summary())
        health = summary["health_scores"]
        findings = summary["findings"]

        lines = [
            "DATASET HEALTH ASSESSMENT",
            "",
            f"Overall health: {health.get('Overall', 0)}%",
            "",
            "Dimensions:",
        ]

        for key in ["Structure", "Metadata", "Completeness", "Governance", "BIDS"]:
            lines.append(f"  {key}: {health.get(key, 0)}%")

        lines.extend(["", "WHAT IS ALREADY GOOD"])
        if findings["healthy"]:
            for item in findings["healthy"]:
                lines.append(f"  - {item}")
        else:
            lines.append("  - No positive checks detected yet.")

        lines.extend(["", "OPPORTUNITIES FOR IMPROVEMENT"])
        if findings["improve"]:
            for item in findings["improve"]:
                lines.append(f"  - {item}")
        else:
            lines.append("  - No improvement items detected.")

        lines.extend(["", "CRITICAL ISSUES"])
        if findings["critical"]:
            for item in findings["critical"]:
                lines.append(f"  - {item}")
        else:
            lines.append("  - No critical issues detected.")

        return chr(10).join(lines)

    def build_fair_report(self):
        summary = getattr(self, "dm_scan_summary", self.empty_data_management_summary())
        fair = summary["fair_scores"]
        subscores = summary["fair_subscores"]

        lines = [
            "FAIR ASSESSMENT",
            "",
            f"Findable: {fair.get('Findable', 0)}%",
            f"Accessible: {fair.get('Accessible', 0)}%",
            f"Interoperable: {fair.get('Interoperable', 0)}%",
            f"Reusable: {fair.get('Reusable', 0)}%",
            "",
            "Subscores:"
        ]

        for dimension, values in subscores.items():
            lines.append("")
            lines.append(dimension)
            for key, value in values.items():
                lines.append(f"  {key}: {value}%")

        return chr(10).join(lines)

    def build_data_flow_report(self):
        summary = getattr(self, "dm_scan_summary", self.empty_data_management_summary())

        has_source = any(x in Path(summary["root"]).parts for x in ["sourcedata"]) or (Path(summary["root"]) / "sourcedata").exists()
        has_raw = summary["dataset_type"] in ["raw", "study"] or bool(summary["subjects"])
        has_derivatives = bool(summary["derivatives"])
        has_analysis = bool(summary["analysis_dirs"])
        has_outputs = bool(summary["output_dirs"])

        lines = ["DATA FLOW OVERVIEW", ""]

        if has_source:
            lines.append("Source Data / DICOM")
            lines.append("  ↓")
        if has_raw:
            lines.append("Raw BIDS Dataset")
            lines.append("  ↓")
        if has_derivatives:
            lines.append("Derivatives")
            for d in sorted(summary["derivatives"]):
                lines.append(f"  - {d}")
            lines.append("  ↓")
        if has_analysis:
            lines.append("Analysis")
            for d in sorted(summary["analysis_dirs"]):
                lines.append(f"  - {d}")
            lines.append("  ↓")
        if has_outputs:
            lines.append("Outputs / Figures / Publication")
            for d in sorted(summary["output_dirs"]):
                lines.append(f"  - {d}")

        if len(lines) <= 2:
            lines.append("No recognizable project data-flow stages were detected yet.")

        return chr(10).join(lines)

    def build_data_management_export_summary(self):
        summary = getattr(self, "dm_scan_summary", self.empty_data_management_summary())

        lines = [
            "EXPORT SUMMARY",
            "",
            "Suggested exports for this dashboard:",
            "",
            "- Dataset health report: PDF",
            "- FAIR assessment report: PDF or CSV",
            "- Data flow diagram/report: PDF",
            "",
            "Current scan:",
            f"Root: {summary.get('root', '')}",
            f"Dataset type: {summary.get('dataset_type', 'unknown')}",
            f"Subjects: {len(summary['subjects'])}",
            f"Sessions: {len(summary['sessions'])}",
            f"Files: {len(summary['files'])}",
            f"Modalities: {', '.join(sorted(summary['datatypes'].keys())) or 'none'}"
        ]

        return chr(10).join(lines)

    def export_data_management_pdf(self):
        if not hasattr(self, "dm_report_text"):
            return

        default_name = "nim_studio_data_management_report.pdf"
        try:
            root = Path(self.dm_scan_summary.get("root", ""))
            default_path = str(root / default_name) if root.exists() else str(Path.cwd() / default_name)
        except Exception:
            default_path = str(Path.cwd() / default_name)

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export data management report as PDF",
            default_path,
            "PDF files (*.pdf)"
        )

        if not path:
            return

        if not path.lower().endswith(".pdf"):
            path += ".pdf"

        try:
            printer = QPrinter(QPrinter.HighResolution)
            printer.setOutputFormat(QPrinter.PdfFormat)
            printer.setOutputFileName(path)

            doc = QTextDocument()
            doc.setPlainText(self.dm_report_text.toPlainText())
            doc.print_(printer)

            QMessageBox.information(self, "PDF exported", f"Report saved to:\n{path}")

        except Exception as e:
            QMessageBox.critical(self, "PDF export error", str(e))

    def dm_format_bytes(self, n):
        try:
            n = float(n)
        except Exception:
            return "n/a"

        units = ["B", "KB", "MB", "GB", "TB"]
        idx = 0
        while n >= 1024 and idx < len(units) - 1:
            n /= 1024
            idx += 1
        return f"{n:.1f} {units[idx]}"
