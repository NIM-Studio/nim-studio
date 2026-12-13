"""Extracted beta methods; shared application state retained for compatibility."""
import hashlib

from nim_studio.core.compat import Path, QFileDialog, QMessageBox, datetime


class DuplicateQuarantineMixin:
    def quarantine_duplicates(self):
        try:
            selected_rows = self.get_selected_duplicate_export_rows()
            if not selected_rows:
                QMessageBox.warning(
                    self,
                    "No selected files",
                    "Select at least one older/newer checkbox in the displayed table."
                )
                return

            manifest_rows = self.build_quarantine_manifest_rows(selected_rows)

            if self.dup_dry_run_only.isChecked() or getattr(self, "dup_result_search_only", False):
                QMessageBox.information(
                    self,
                    "Preview only enabled",
                    "Preview-only mode is enabled. No files were moved.\n\n"
                    f"Selected files in quarantine manifest: {len(manifest_rows)}\n\n"
                    "Use Export Quarantine Manifest to save the reviewable quarantine plan."
                )
                return

            audit_root = Path(self.dup_path.text().strip()).expanduser().resolve()
            quarantine_base = self.get_quarantine_base(audit_root)

            folder = QFileDialog.getExistingDirectory(
                self,
                "Select folder where the quarantine manifest should be written",
                str(quarantine_base)
            )
            if not folder:
                return

            manifest_dir = Path(folder).expanduser()
            manifest_dir.mkdir(parents=True, exist_ok=True)

            preview_lines = [
                "The selected files will be MOVED to quarantine, not deleted.",
                "",
                f"Selected files: {len(manifest_rows)}",
                f"Quarantine folder: {quarantine_base}",
                f"Manifest folder: {manifest_dir}",
                "",
                "Continue?"
            ]

            reply = QMessageBox.warning(
                self,
                "Confirm quarantine move",
                chr(10).join(preview_lines),
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            if reply != QMessageBox.Yes:
                return

            # Revalidate every pair after confirmation, before moving any file.
            self.validate_quarantine_manifest(manifest_rows)
            quarantine_base.mkdir(parents=True, exist_ok=True)

            moved_rows = []
            for row in manifest_rows:
                src = Path(row["candidate_file"])
                if not src.exists():
                    row["quarantine_status"] = "MISSING_SOURCE"
                    moved_rows.append(row)
                    continue

                target = Path(row["quarantine_target"])
                target.parent.mkdir(parents=True, exist_ok=True)

                final_target = target
                counter = 1
                while final_target.exists():
                    final_target = target.with_name(
                        f"{target.stem}__duplicate_{counter}{target.suffix}"
                    )
                    counter += 1

                try:
                    import shutil
                    shutil.move(str(src), str(final_target))
                    row["quarantine_target"] = str(final_target)
                    row["quarantine_status"] = "MOVED"
                    row["moved_at"] = datetime.now().isoformat(timespec="seconds")
                except Exception as e:
                    row["quarantine_status"] = f"FAILED: {e}"

                moved_rows.append(row)

            manifest_path = manifest_dir / f"quarantine_manifest_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            self.write_duplicate_rows_csv(moved_rows, manifest_path)

            QMessageBox.information(
                self,
                "Quarantine complete",
                f"Quarantine operation finished.\n\nManifest:\n{manifest_path}"
            )

        except Exception as e:
            QMessageBox.critical(self, "Quarantine error", str(e))

    def undo_last_quarantine(self):
        QMessageBox.information(self, "Undo", "Undo quarantine is available after a quarantine manifest has been generated.")

    def preview_quarantine_manifest(self):
        selected_rows = self.get_selected_duplicate_export_rows()
        if not selected_rows:
            QMessageBox.information(
                self,
                "Nothing selected",
                "Select at least one older/newer file checkbox in the displayed table."
            )
            return

        manifest_rows = self.build_quarantine_manifest_rows(selected_rows)

        lines = [
            "Quarantine Preview",
            "",
            "No files are moved from this preview.",
            "",
            f"Selected files: {len(manifest_rows)}",
            "",
        ]

        for idx, row in enumerate(manifest_rows[:200], start=1):
            lines.append(f"{idx:04d}. {row.get('candidate_file', '')}")
            lines.append(f"      Target: {row.get('quarantine_target', '')}")
            lines.append(f"      Reason: {row.get('reason', '')}")
            lines.append("")

        if len(manifest_rows) > 200:
            lines.append(f"... {len(manifest_rows) - 200} additional selected files not shown in preview.")

        dialog = QMessageBox(self)
        dialog.setWindowTitle("Quarantine Preview")
        dialog.setIcon(QMessageBox.Information)
        dialog.setText(f"Selected files for quarantine preview: {len(manifest_rows)}")
        dialog.setDetailedText(chr(10).join(lines))
        dialog.setStandardButtons(QMessageBox.Ok)
        dialog.exec()

    def build_quarantine_manifest_rows(self, selected_rows):
        try:
            audit_root = Path(self.dup_path.text().strip()).expanduser().resolve()
        except Exception:
            audit_root = Path.cwd()

        quarantine_base = self.get_quarantine_base(audit_root)
        manifest = []
        selected = set()
        exact = {str(r["path"]): r for r in getattr(self, "dup_candidates", []) if r.get("content_hash")}
        references = {str(r["reference_path"]) for r in exact.values()}

        for row in selected_rows:
            for path_key in ["older_path", "newer_path"]:
                src_text = row.get(path_key, "")
                if not src_text:
                    continue

                if src_text in selected:
                    continue
                if src_text not in exact or src_text in references:
                    raise ValueError("Only confirmed redundant copies may be quarantined; references are protected.")
                selected.add(src_text)
                src = Path(src_text)
                try:
                    relative = src.relative_to(audit_root)
                except ValueError:
                    raise ValueError("Selected file is outside the audit root.")

                group_key = hashlib.sha256(row["group"].encode()).hexdigest()
                target = quarantine_base / group_key / relative

                manifest.append({
                    "selected_column": path_key,
                    "candidate_file": str(src),
                    "reference_file": str(exact[src_text]["reference_path"]),
                    "hash_algorithm": exact[src_text]["hash_algorithm"],
                    "quarantine_target": str(target),
                    "owner_username": row.get("owner_username", ""),
                    "reason": row.get("reason", ""),
                    "group": row.get("group", ""),
                    "size_mb": row.get("size_mb", ""),
                    "size_gb": row.get("size_gb", ""),
                    "content_hash": row.get("content_hash", ""),
                    "quarantine_status": "PREVIEW_ONLY",
                })

        return manifest

    def validate_quarantine_manifest(self, rows):
        root = getattr(self, "dup_audit_root", None)
        if root is None or root != Path(self.dup_path.text().strip()).expanduser().resolve():
            raise ValueError("Audit path changed. Run a new scan.")
        selected = {row["candidate_file"] for row in rows}
        for row in rows:
            src, ref = Path(row["candidate_file"]), Path(row["reference_file"])
            if str(ref) in selected or src.is_symlink() or ref.is_symlink():
                raise ValueError("Reference must remain available outside quarantine.")
            for path in (src, ref):
                if not path.resolve().is_relative_to(root) or not path.is_file() or self.is_cloud_placeholder(path):
                    raise ValueError(f"File unavailable or outside audit root: {path}")
                if self.file_content_hash(path, row["hash_algorithm"]) != row["content_hash"]:
                    raise ValueError(f"File changed since audit: {path}. Run a new scan.")

    def export_quarantine_manifest(self):
        selected_rows = self.get_selected_duplicate_export_rows()
        if not selected_rows:
            QMessageBox.information(
                self,
                "Nothing to export",
                "Select at least one older/newer file checkbox in the displayed table."
            )
            return

        try:
            audit_root = Path(self.dup_path.text().strip()).expanduser().resolve()
            default_path = audit_root / f"quarantine_manifest_preview_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        except Exception:
            default_path = Path.cwd() / f"quarantine_manifest_preview_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Select where to write the quarantine manifest preview",
            str(default_path),
            "CSV files (*.csv);;All files (*)"
        )
        if not path:
            return

        if not path.lower().endswith(".csv"):
            path += ".csv"

        manifest_rows = self.build_quarantine_manifest_rows(selected_rows)
        self.write_duplicate_rows_csv(manifest_rows, Path(path))

        QMessageBox.information(
            self,
            "Manifest exported",
            "Quarantine manifest preview exported successfully. No files were moved."
        )

    def get_quarantine_base(self, audit_root):
        if self.dup_use_custom_quarantine.isChecked():
            custom = self.dup_quarantine_path.text().strip()
            if not custom:
                raise ValueError("Please choose a custom quarantine folder or untick custom quarantine location.")
            return Path(custom).expanduser().resolve() / ".nim_quarantine"
        return audit_root / ".nim_quarantine"
