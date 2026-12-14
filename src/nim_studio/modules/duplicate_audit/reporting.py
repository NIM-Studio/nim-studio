"""Extracted beta methods; shared application state retained for compatibility."""
from nim_studio.core.compat import Path, QFileDialog, QMessageBox, Qt, csv, datetime, json


class DuplicateReportingMixin:
    def get_selected_duplicate_export_rows(self):
        rows = []
        selected = getattr(self, "dup_selected_paths", set())
        seen = set()
        for item in getattr(self, "dup_candidates", []):
            path = str(item["path"])
            if path not in selected or path in seen or not item.get("content_hash"):
                continue
            seen.add(path)
            older = item["path"] == item["older_path"]
            rows.append({
                "export_older": older,
                "export_newer": not older,
                "older_path": path if older else "",
                "newer_path": "" if older else path,
                "selected_paths": path,
                "recommended_action": item["recommended_action"],
                "user_selected_action": "QUARANTINE_SELECTED",
                "owner_username": item.get("owner_username", ""),
                "reason": item["reason"],
                "group": item["group"],
                "size_mb": item["size_mb"],
                "size_gb": item["size_gb"],
                "modified": "",
                "content_hash": item["content_hash"],
            })
        return rows

    def export_duplicate_csv(self):
        selected_rows = self.get_selected_duplicate_export_rows()
        if not selected_rows:
            QMessageBox.information(
                self,
                "Nothing to export",
                "Select at least one older/newer file checkbox in the displayed table."
            )
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export duplicate audit CSV",
            "duplicate_audit_report.csv",
            "CSV files (*.csv);;All files (*)"
        )
        if not path:
            return

        columns = [
            "export_older",
            "export_newer",
            "older_path",
            "newer_path",
            "selected_paths",
            "recommended_action",
            "user_selected_action",
            "owner_username",
            "reason",
            "group",
            "size_mb",
            "size_gb",
            "modified",
            "content_hash",
        ]

        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=columns)
            writer.writeheader()
            for row in selected_rows:
                writer.writerow(row)

        QMessageBox.information(
            self,
            "Export complete",
            "Duplicate audit CSV exported successfully."
        )

    def format_duplicate_report(self, root, files, candidates):
        lines = [
            f"Audit root: {root}",
            f"Files scanned: {len(files)}",
            f"Evidence rows: {len(candidates)}",
            f"Confirmed redundant copies: {getattr(self, 'dup_scan_diagnostics', {}).get('redundant_copies', 0)}",
            "",
            "Nothing has been moved or deleted. Review candidates before quarantine.",
            ""
        ]
        for idx, item in enumerate(candidates, 1):
            lines.append(f"{idx:04d}. {item.get('path', '')}")
            lines.append(f"      Reason: {item.get('reason', '')}")
            lines.append(f"      Older: {item.get('older_path', '')}")
            lines.append(f"      Newer: {item.get('newer_path', '')}")
        return chr(10).join(lines)

    def write_duplicate_rows_csv(self, rows, path):
        if not rows:
            Path(path).write_text("", encoding="utf-8")
            return
        columns = list(rows[0].keys())
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=columns)
            writer.writeheader()
            writer.writerows(rows)

    def export_duplicate_reports(self):
        try:
            if not getattr(self, "dup_candidates", []):
                QMessageBox.information(self, "No report", "Run a duplicate scan first.")
                return

            folder = QFileDialog.getExistingDirectory(self, "Select folder for audit package export")
            if not folder:
                return
            outdir = Path(folder).expanduser()
            outdir.mkdir(parents=True, exist_ok=True)

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            selected_rows = self.get_selected_duplicate_export_rows()
            all_rows = self.build_all_duplicate_report_rows()
            owner_rows = self.build_duplicate_owner_summary_rows(all_rows)
            diagnostics = getattr(self, "dup_scan_diagnostics", {})

            self.write_duplicate_rows_csv(all_rows, outdir / f"duplicate_report_all_{timestamp}.csv")
            self.write_duplicate_rows_csv(selected_rows, outdir / f"duplicate_report_selected_{timestamp}.csv")
            self.write_duplicate_rows_csv(owner_rows, outdir / f"duplicate_owner_summary_{timestamp}.csv")

            (outdir / f"duplicate_scan_diagnostics_{timestamp}.json").write_text(
                json.dumps(diagnostics, indent=2, ensure_ascii=False),
                encoding="utf-8"
            )

            manifest_rows = self.build_quarantine_manifest_rows(selected_rows)
            self.write_duplicate_rows_csv(manifest_rows, outdir / f"quarantine_manifest_preview_{timestamp}.csv")

            QMessageBox.information(
                self,
                "Reports exported",
                f"Duplicate audit reports exported to:\n{outdir}"
            )

        except Exception as e:
            QMessageBox.critical(self, "Report export error", str(e))

    def build_all_duplicate_report_rows(self):
        rows = []
        for item in getattr(self, "dup_candidates", []):
            path = Path(item.get("path", ""))
            try:
                stat = path.stat()
                modified = datetime.fromtimestamp(stat.st_mtime).isoformat(timespec="seconds")
                accessed = datetime.fromtimestamp(stat.st_atime).isoformat(timespec="seconds")
                changed = datetime.fromtimestamp(stat.st_ctime).isoformat(timespec="seconds")
                size_bytes = stat.st_size
            except Exception:
                modified = ""
                accessed = ""
                changed = ""
                size_bytes = int(item.get("size_bytes", 0) or 0)

            rows.append({
                "duplicate_group_id": item.get("duplicate_group_id", item.get("group", "")),
                "recommended_action": item.get("recommended_action", "QUARANTINE_RECOMMENDED"),
                "keep_file": str(item.get("keep_file", item.get("reference_path", ""))),
                "candidate_file": str(item.get("candidate_file", item.get("path", ""))),
                "owner_username": item.get("owner_username", ""),
                "last_opened": accessed,
                "modified": modified,
                "created_or_metadata_changed": changed,
                "hash_algorithm": item.get("hash_algorithm", ""),
                "content_hash": item.get("content_hash", ""),
                "size_bytes": size_bytes,
                "reclaimable": item.get("reclaimable", False),
                "size_mb": round(size_bytes / (1024 ** 2), 3),
                "size_gb": round(size_bytes / (1024 ** 3), 3),
                "reason": item.get("reason", ""),
            })
        return rows

    def build_duplicate_owner_summary_rows(self, rows):
        stats = {}
        for row in rows:
            owner = row.get("owner_username") or "UNKNOWN"
            rec = stats.setdefault(owner, {
                "owner_username": owner,
                "duplicate_rows_all": 0,
                "quarantine_candidates": 0,
                "duplicate_capacity_bytes_all": 0,
                "quarantine_capacity_bytes": 0,
            })
            size = int(float(row.get("size_bytes", 0) or 0))
            rec["duplicate_rows_all"] += 1
            rec["duplicate_capacity_bytes_all"] += size
            if row.get("recommended_action") == "QUARANTINE_RECOMMENDED":
                rec["quarantine_candidates"] += 1
                rec["quarantine_capacity_bytes"] += size if row.get("reclaimable") else 0

        output = []
        for rec in stats.values():
            duplicate_bytes = rec["duplicate_capacity_bytes_all"]
            quarantine_bytes = rec["quarantine_capacity_bytes"]
            output.append({
                **rec,
                "duplicate_capacity_mb_all": round(duplicate_bytes / (1024 ** 2), 3),
                "duplicate_capacity_gb_all": round(duplicate_bytes / (1024 ** 3), 3),
                "quarantine_capacity_mb": round(quarantine_bytes / (1024 ** 2), 3),
                "quarantine_capacity_gb": round(quarantine_bytes / (1024 ** 3), 3),
            })

        return sorted(output, key=lambda r: r["quarantine_capacity_gb"], reverse=True)
