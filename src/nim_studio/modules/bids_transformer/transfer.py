"""Extracted beta methods; shared application state retained for compatibility."""
from nim_studio.core.compat import Counter, Path, QFileDialog, QMessageBox, blake3, datetime, hashlib, json, uuid
from nim_studio.core.constants import APP_NAME, APP_VERSION
from nim_studio.services.transformer_plan import plan_safety, within
from nim_studio.services.direct_transform import DIRECT_MODE
from nim_studio.services.dataset_intelligence import route_blocker, preserved_source_path
from nim_studio.standards.bids_registry import BIDS_ROOT_SUPPORT_STRUCTURES


class TransformerTransferMixin:
    def check_transformer_destination_architecture(self, show_popup=True):
        if getattr(self, "transform_plan_stale", False):
            if show_popup:
                QMessageBox.warning(self, "Reassess source", "The source or destination changed. Assess the dataset again.")
            return
        output_text = self.transform_output.text().strip()

        if not output_text:
            QMessageBox.warning(self, "Missing destination", "Please select a destination BIDS dataset root.")
            return

        output_root = Path(output_text).expanduser()
        source_text = self.transform_source.text().strip()
        source_root = Path(source_text).expanduser() if source_text else None

        required_paths = set()
        required_paths.add(output_root)
        required_paths.add(output_root / "dataset_description.json")
        required_paths.add(output_root / "participants.tsv")

        rows = []
        subjects = set()
        modalities = Counter()
        statuses = Counter()
        warnings = []

        for row in range(self.transform_model.rowCount()):
            include = self.transform_model.item(row, 0).text().strip().lower()
            if include != "yes":
                continue

            source = self.transform_model.item(row, 4).text().strip()
            modality = self.transform_model.item(row, 5).text().strip()
            subject = self.transform_model.item(row, 6).text().strip()
            session = self.transform_model.item(row, 7).text().strip()
            task = self.transform_model.item(row, 8).text().strip()
            status = self.transform_model.item(row, 2).text().strip()
            warning = self.transform_model.item(row, 3).text().strip()
            proposed = self.transform_model.item(row, 13).text().strip()

            if subject:
                subjects.add(subject)
            if modality:
                modalities[modality] += 1
            if status:
                statuses[status] += 1
            if warning:
                warnings.append(warning)

            if proposed:
                proposed_path = Path(proposed)
                required_paths.add(proposed_path.parent)
                for support_folder in BIDS_ROOT_SUPPORT_STRUCTURES.keys():
                    if support_folder in proposed_path.parts:
                        required_paths.add(output_root / support_folder)

            rows.append({
                "source": source,
                "proposed": proposed,
                "modality": modality,
                "subject": subject,
                "session": session,
                "task": task,
                "status": status,
                "warning": warning
            })

        missing = []
        existing = []

        for path in sorted(required_paths, key=lambda p: str(p)):
            if path.exists():
                existing.append(path)
            else:
                missing.append(path)

        self.transform_missing_architecture = missing

        lines = [
            "# BIDS Transformer Preview",
            "",
            "## BIDS / BEP routing context",
        ]

        bep_lines = self.generate_bep_rationale_lines() if hasattr(self, "generate_bep_rationale_lines") else []

        if bep_lines:
            lines.extend(bep_lines)
        else:
            lines.append("No Dataset Builder BEP/custom-extension rationale selected yet.")

        lines.extend([
            "",
            "## Source input",
            f"Source folder: `{source_root}`" if source_root else "Source folder: not selected",
            f"Files in mapping table: {len(rows)}",
            "",
            "## Subject handling",
            f"Subject ID mode: {self.transform_subject_mode.currentText() if hasattr(self, 'transform_subject_mode') else 'Keep detected subject IDs'}",
            f"Detected/proposed subject IDs: {len(subjects)}",
        ])

        if subjects:
            preview_subjects = sorted(subjects)[:20]
            lines.append("Subjects: " + ", ".join([f"sub-{s}" for s in preview_subjects]))
            if len(subjects) > 20:
                lines.append(f"... plus {len(subjects) - 20} more subjects")

        lines.extend(["", "## Detected datatypes"])

        if modalities:
            for modality, count in modalities.most_common():
                lines.append(f"- {modality}: {count} file(s)")
        else:
            lines.append("- No datatypes detected yet.")

        lines.extend([
            "",
            "## Destination architecture",
            f"Destination root: `{output_root}`",
            f"Existing components: {len(existing)}",
            f"Missing components: {len(missing)}",
            ""
        ])

        if missing:
            lines.append("### Missing components proposed for creation")
            for path in missing[:80]:
                lines.append(f"- `{path}`")
            if len(missing) > 80:
                lines.append(f"- ... {len(missing) - 80} more")
        else:
            lines.append("No missing destination components detected.")

        lines.extend(["", "## Proposed source-to-BIDS mapping examples"])

        if rows:
            for item in rows[:25]:
                source_display = item["source"]
                proposed_display = item["proposed"]

                try:
                    if source_root:
                        source_display = str(Path(source_display).relative_to(source_root))
                except Exception:
                    pass

                try:
                    proposed_display = str(Path(proposed_display).relative_to(output_root))
                except Exception:
                    pass

                lines.append(f"- `{source_display}` → `{proposed_display}`")

            if len(rows) > 25:
                lines.append(f"- ... plus {len(rows) - 25} more mapped files")
        else:
            lines.append("- No mapping available. Run a source scan first.")

        if warnings:
            lines.extend(["", "## Warnings to review"])
            for warning in sorted(set(warnings))[:20]:
                lines.append(f"- {warning}")

        self.transform_architecture_preview.setPlainText(chr(10).join(lines))

        self.update_transformer_summary()

        if show_popup:
            if missing:
                QMessageBox.information(
                    self,
                    "Missing architecture detected",
                    f"{len(missing)} destination components are missing. Review the preview and create them before transfer if appropriate."
                )
            else:
                QMessageBox.information(
                    self,
                    "Architecture complete",
                    "No missing destination components were detected."
                )

    def create_transformer_missing_architecture(self):
        if self.transformer_direct_mode():
            # Do not create placeholders inside the original dataset before
            # the direct transaction. Its worker creates only needed parents.
            QMessageBox.information(self, "Direct transformation", "Parent folders are created during the reviewed direct move. Missing BIDS metadata can be completed in Metadata Builder after transformation. No source files have been modified.")
            return
        if getattr(self, "transform_plan_stale", False):
            QMessageBox.warning(self, "Reassess source", "Assess the selected dataset before creating paths.")
            return
        info = getattr(self, "transform_architecture_info", {})
        if info.get("unknown") or info.get("collisions"):
            QMessageBox.warning(self, "Resolve proposed paths", "Resolve included unknown identities/types and destination collisions before creating directories.")
            return
        if not hasattr(self, "transform_missing_architecture") or not self.transform_missing_architecture:
            self.check_transformer_destination_architecture(show_popup=False)

        missing = getattr(self, "transform_missing_architecture", [])
        output = self.transform_output.text().strip()
        if not output or any(within(Path(output), r) or within(r, Path(output)) for r in self.transformer_roots()):
            QMessageBox.warning(self, "Unsafe destination", "Use a separate destination outside all source locations.")
            return
        if any(not within(path, Path(output)) for path in missing):
            QMessageBox.warning(self, "Unsafe destination", "Proposed architecture escapes the selected output.")
            return

        if not missing:
            QMessageBox.information(self, "Nothing to create", "No missing architecture components were detected.")
            return

        result = QMessageBox.question(
            self,
            "Create missing architecture?",
            "The missing destination folders/files will be created before transfer. Continue?",
            QMessageBox.Yes | QMessageBox.No
        )

        if result != QMessageBox.Yes:
            return

        created = []

        for path in missing:
            try:
                if path.suffix:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    if path.name == "dataset_description.json" and not path.exists():
                        path.write_text(
                            json.dumps({
                                "Name": "NIM Studio BIDS dataset",
                                "BIDSVersion": "1.10.0",
                                "DatasetType": "raw",
                                "GeneratedBy": [{"Name": APP_NAME, "Version": APP_VERSION}]
                            }, indent=2),
                            encoding="utf-8"
                        )
                    elif path.name == "participants.tsv" and not path.exists():
                        path.write_text("participant_id" + chr(10), encoding="utf-8")
                    else:
                        path.touch(exist_ok=True)
                else:
                    path.mkdir(parents=True, exist_ok=True)

                created.append(str(path))

            except Exception as e:
                QMessageBox.warning(self, "Architecture creation warning", f"Could not create {path}: {e}")

        self.check_transformer_destination_architecture(show_popup=False)
        QMessageBox.information(self, "Architecture created", f"Created or verified {len(created)} destination components.")

    def run_transformer_dry_run(self):
        if getattr(self, "_transform_busy", False):
            return
        if self.transform_model.rowCount() == 0:
            QMessageBox.warning(self, "No transfer plan", "Run a source scan before dry-run.")
            return

        if self.transformer_direct_mode():
            self.run_direct_transformer_dry_run()
            return
        self.check_transformer_destination_architecture(show_popup=False)

        issues = self.get_transformer_blocking_issues()
        output_root = Path(self.transform_output.text().strip()).expanduser()

        manifest, counts = self.build_transformer_manifest(dry_run=True)

        # Dry-run is read-only; a reviewed mapping can be exported explicitly.
        self.transform_dry_run_manifest = manifest

        if issues:
            self.transform_dry_run_done = False
            self.transform_dry_run_label.setText("Dry-run status: review required")
            QMessageBox.warning(
                self,
                "Dry-run review required",
                "Dry-run completed, but blocking issues remain:" + chr(10) + chr(10) +
                chr(10).join(issues[:12]) +
                chr(10) + chr(10) +
                "No files were written. Export the mapping separately if desired."
            )
        else:
            self.transform_dry_run_done = True
            self.transform_dry_run_label.setText("Dry-run status: passed")
            QMessageBox.information(
                self,
                "Dry-run passed",
                f"Dry-run completed successfully." + chr(10) +
                f"Planned included files: {counts['included']}" + chr(10) +
                f"Potential collisions: {counts['collisions']}" + chr(10) +
                "No files were written. Export the mapping separately if desired."
            )

        self.update_transform_execute_state()

    def direct_transformer_rows(self):
        return [{"included": r[0].strip().lower() == "yes", "source": r[4], "target": r[13]}
                for r in self.transformer_rows()]

    def run_direct_transformer_dry_run(self):
        self.transform_direct_plan = None
        self.transform_dry_run_done = False
        self.update_transform_execute_state()
        issues = self.get_transformer_blocking_issues()
        if issues:
            self.transform_dry_run_label.setText("Dry-run status: review required")
            QMessageBox.warning(self, "Dry-run review required", "\n".join(issues[:12]))
            return
        from nim_studio.modules.bids_transformer.direct_worker import DirectTransformerWorker
        worker = DirectTransformerWorker(rows=self.direct_transformer_rows(), root=self.transformer_roots()[0], parent=self)
        self._transform_busy = True
        self._transform_cancel_requested = False
        self.transformer_tab.setEnabled(False)
        self.processing_status.update_stage("Checking direct transformation paths…")
        self._transform_scan_worker = worker
        worker.progress.connect(self.transformer_scan_progress)
        worker.finished.connect(self.finish_direct_transformer_dry_run)
        worker.start()

    def finish_direct_transformer_dry_run(self):
        worker = self._transform_scan_worker
        self._transform_scan_worker = None
        result, error = worker.result, worker.error
        worker.deleteLater()
        if self._transform_cancel_requested or error or result is None:
            self.transform_dry_run_done = False
            self.transform_dry_run_label.setText("Dry-run status: not passed")
            self.finish_transformer_operation("Dry-run cancelled" if self._transform_cancel_requested else "Dry-run review required")
            if error and not self._transform_cancel_requested:
                QMessageBox.warning(self, "Direct dry-run blocked", error)
            return
        self.transform_direct_plan = result
        self.transform_dry_run_done = True
        self.transform_dry_run_label.setText("Dry-run status: passed — direct transformation")
        self.finish_transformer_operation("Direct dry-run passed", success=True)
        unchanged = sum(e["unchanged"] for e in result["entries"])
        QMessageBox.information(self, "Direct dry-run passed",
            f"Planned moves: {len(result['entries'])-unchanged:,}\n"
            f"Already correctly located: {unchanged:,}\n"
            f"Excluded and retained in original location: {len(result['skipped']):,}\n\n"
            "No files or directories were written." +
            ("" if self.transformer_uses_tutorial_data() else " Backup confirmation is required before execution."))

    def start_direct_transformer_execution(self):
        if not self.transformer_backup_confirmed():
            QMessageBox.warning(self, "Backup confirmation required", "Confirm an independent backup before modifying the original dataset.")
            return
        plan = self.transform_direct_plan
        if not plan:
            QMessageBox.warning(self, "Dry-run required", "Perform the direct-transformation dry-run again.")
            return
        # Freeze the exact reviewed mapping; any edit must invalidate the dry-run.
        rows = self.direct_transformer_rows()
        included = [(r["source"], r["target"]) for r in rows if r["included"]]
        expected = [(e["source"], e["target"]) for e in plan["entries"]]
        if [(str(Path(s)), str(Path(t))) for s,t in included] != [(str(Path(s)), str(Path(t))) for s,t in expected]:
            self.invalidate_transformer_plan()
            QMessageBox.warning(self, "Mapping changed", "Repeat the dry-run before applying.")
            return
        for name in ("dm_worker", "dup_worker", "metadata_worker", "_tutorial_worker"):
            active = getattr(self, name, None)
            if active is not None and active.isRunning():
                QMessageBox.warning(self, "Other activity", "Wait for other data processing to finish before modifying the dataset.")
                return
        answer = QMessageBox.question(self, "Apply direct transformation?",
            f"This will move and rename files inside:\n{plan['root']}\n\n"
            "The original layout will change. Existing targets are never overwritten. "
            "Excluded files are retained unchanged; actual format conversion is not performed. "
            "A recovery journal will be written before any move. Continue?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if answer != QMessageBox.Yes:
            return
        from nim_studio.modules.bids_transformer.direct_worker import DirectTransformerWorker
        worker = DirectTransformerWorker(plan=plan, verify=self.transform_verify_direct.isChecked(), parent=self)
        self._transform_busy = True
        self._transform_cancel_requested = False
        self.transformer_tab.setEnabled(False)
        self._direct_ui_state = (self.tabs.isEnabled(), self.module_sidebar.isEnabled(), self.dm_refresh_timer.isActive())
        self.tabs.setEnabled(False)
        self.module_sidebar.setEnabled(False)
        self.dm_refresh_timer.stop()
        self.processing_status.update_stage("Preparing direct transformation…")
        self._transform_scan_worker = worker
        worker.progress.connect(self.transformer_scan_progress)
        worker.finished.connect(self.finish_direct_transformer_execution)
        worker.start()

    def finish_direct_transformer_execution(self):
        worker = self._transform_scan_worker
        self._transform_scan_worker = None
        result, error = worker.result, worker.error
        worker.deleteLater()
        tab_state, sidebar_state, timer_active = self._direct_ui_state
        self.tabs.setEnabled(tab_state)
        self.module_sidebar.setEnabled(sidebar_state)
        if timer_active:
            self.dm_refresh_timer.start()
        self.transform_plan_stale = True
        self.invalidate_transformer_plan()
        self.reset_transformer_backup()
        self.transform_validator_results.clear()
        self.refresh_transformer_external_status()
        if error or result is None:
            self.finish_transformer_operation("Direct transformation blocked or interrupted")
            QMessageBox.warning(self, "Direct transformation", (error or "No result was returned.") +
                "\nReassess the dataset and inspect any recovery journal before retrying.")
            return
        status = result["status"]
        success = status == "completed" and not result.get("journal_warning")
        self.finish_transformer_operation("Direct transformation " + status, success=success)
        self.transform_quality_label.setText("Dataset changed or execution ended — reassess before applying another plan.")
        message = (f"Status: {status}\nMoved: {result['moved']:,}\n"
                   f"Already correctly located: {result['unchanged']:,}\n"
                   f"Excluded and retained: {result['skipped']:,}\n"
                   f"Rolled back: {result['rolled_back']:,}\n"
                   f"Recovery journal: {result['manifest'] or 'not written'}\n\n"
                   "Output has not been validated. Reassess the actual dataset.")
        if result.get("error"):
            message += "\n\n" + result["error"]
        if result.get("rollback_errors"):
            message += "\n\nManual recovery required:\n" + "\n".join(result["rollback_errors"][:10])
        if result.get("journal_warning"):
            message += "\n\nJournal write warning: " + result["journal_warning"]
        (QMessageBox.information if success else QMessageBox.warning)(self, "Direct transformation", message)

    def get_transformer_blocking_issues(self):
        if getattr(self, "transform_plan_stale", False):
            return ["The source or destination changed. Assess the dataset again."]
        issues = []

        output = self.transform_output.text().strip()
        if not output:
            return ["Select a destination root."]
        roots = self.transformer_roots()
        direct = self.transformer_direct_mode()
        if direct:
            if len(roots) != 1 or Path(output).resolve() != roots[0] or Path(self.transform_source.text()).expanduser().absolute() != roots[0]:
                issues.append("Direct mode requires exactly one source root and the same destination root.")
            if getattr(self, "_transform_partial_errors", []):
                issues.append("Source inventory was incomplete; resolve read errors before direct transformation.")
            if getattr(self, "_transform_from_import", False) or self.transform_mode.currentText() != "Auto detect all":
                issues.append("Direct mode requires a fresh full-dataset assessment (Auto detect all) to check recording companions.")
        elif not roots or any(within(output, r) or within(r, output) for r in roots):
            issues.append("Destination must be separate from source locations.")
        plan_rows = []
        for row in range(self.transform_model.rowCount()):
            source = self.transform_model.item(row, 4).text().strip()
            target = self.transform_model.item(row, 13).text().strip()
            if target and source and self.transform_transfer_mode.currentText() == "Copy without renaming":
                target = str(Path(target).parent / Path(source).name)
            plan_rows.append({"included": self.transform_model.item(row, 0).text().strip().lower() == "yes",
                              "source": source, "target": target})
        if not direct:
            issues.extend(plan_safety(plan_rows, output, roots))
        # Direct paths are checked in the worker by prepare_direct_plan.

        for row in range(self.transform_model.rowCount()):
            include = self.transform_model.item(row, 0).text().strip().lower()
            if include != "yes":
                continue

            row_values = [self.transform_model.item(row, col).text() for col in range(self.transform_model.columnCount())]
            problem = route_blocker(row_values)
            if problem:
                issues.append(f"Included row {row + 1}: {problem}")
            if row_values[5] == "sourcedata/vendor":
                try:
                    expected = preserved_source_path(output, row_values[4], roots)
                    if Path(row_values[13]).resolve() != expected.resolve():
                        issues.append(f"Included row {row + 1}: sourcedata rule must preserve the original hierarchy.")
                except (ValueError, OSError):
                    issues.append(f"Included row {row + 1}: source path is not inside a selected source root.")

            confidence = int(self.transform_model.item(row, 1).text().strip() or 0)
            status = self.transform_model.item(row, 2).text().strip().lower()
            subject = self.transform_model.item(row, 6).text().strip().lower()
            suffix = self.transform_model.item(row, 10).text().strip().lower()
            proposed = self.transform_model.item(row, 13).text().strip()

            if status not in {"ok", "review", "excluded"}:
                issues.append(f"Included row {row + 1} has invalid status.")
            if status == "excluded":
                issues.append(f"Included row {row + 1} is marked excluded.")
            if "conversion deferred" in self.transform_model.item(row, 15).text().lower():
                issues.append(f"Included row {row + 1} requires format conversion.")
            # Linked EEG file formats can contain internal filename references.
            # Retain original names until a format-specific rewrite adapter is validated.
            src = Path(self.transform_model.item(row, 4).text())
            ext = src.suffix.lower()
            if ext in {".vhdr", ".vmrk", ".eeg", ".set", ".fdt"} and self.transform_transfer_mode.currentText() != "Copy without renaming":
                if Path(proposed).name != src.name:
                    issues.append(f"Included row {row + 1}: linked recording names must be preserved (or exclude pending a format-specific adapter).")
            if status == "review":
                issues.append(f"Included row {row + 1} still requires review.")
            modality = self.transform_model.item(row, 5).text().strip().lower()
            if modality in {"", "unknown"}:
                issues.append(f"Included row {row + 1} has unknown datatype.")
            if modality == "eeg" and ext == ".fif":
                issues.append(f"Included row {row + 1}: FIFF is not a raw BIDS-EEG recording format; route as sourcedata or convert separately.")
            if modality == "eeg" and suffix == "eeg" and not self.transform_model.item(row, 8).text().strip():
                issues.append(f"Included EEG row {row + 1} requires a task label.")
            if modality == "phenotype" and self.transform_model.item(row, 11).text().strip().lower() not in {".tsv", ".tsv.gz", ".json"}:
                issues.append(f"Included row {row + 1}: phenotype table needs explicit conversion or sourcedata routing.")
            if modality not in {"dataset", "metadata", "phenotype", "sourcedata/vendor"} and subject in ["", "unknown"]:
                issues.append(f"Included row {row + 1} has unknown subject.")
            if suffix in ["", "unknown"]:
                issues.append(f"Included row {row + 1} has unknown suffix.")
            if modality not in {"dataset", "metadata", "phenotype", "sourcedata/vendor"}:
                import re
                for col in (6, 7, 8, 9):
                    value = self.transform_model.item(row, col).text().strip()
                    if value and not re.fullmatch(r"[A-Za-z0-9]+", value):
                        issues.append(f"Included row {row + 1} contains an invalid entity label.")
                if modality == "func" and not self.transform_model.item(row, 8).text().strip():
                    issues.append(f"Included functional row {row + 1} requires a task label.")
            if not proposed:
                issues.append(f"Included row {row + 1} has no proposed destination path.")

        return issues

    def build_transformer_manifest(self, dry_run=True):
        manifest = []
        included = 0
        skipped = 0
        collisions = 0

        for row in range(self.transform_model.rowCount()):
            include = self.transform_model.item(row, 0).text().strip().lower()
            source = Path(self.transform_model.item(row, 4).text())
            proposed = Path(self.transform_model.item(row, 13).text())

            if include != "yes":
                skipped += 1
                manifest.append({
                    "source_path": str(source),
                    "proposed_path": str(proposed),
                    "action": "skip",
                    "status": "skipped",
                    "reason": "include column is not yes",
                    "executed_at": datetime.now().isoformat(timespec="seconds")
                })
                continue

            included += 1
            target_exists = proposed.exists()

            if target_exists:
                collisions += 1

            manifest.append({
                "source_path": str(source),
                "proposed_path": str(proposed),
                "source_size_bytes": source.stat().st_size if source.exists() else None,
                "source_hash": None if dry_run else self.hash_transformer_file(source) if source.exists() else None,
                "target_exists": target_exists,
                "action": "dry-run" if dry_run else "planned",
                "status": "planned",
                "collision_policy": self.transform_collision_policy.currentText(),
                "detection_rule": self.transform_model.item(row, 15).text().strip(),
                "warning": self.transform_model.item(row, 3).text().strip(),
                "executed_at": datetime.now().isoformat(timespec="seconds")
            })

        return manifest, {
            "included": included,
            "skipped": skipped,
            "collisions": collisions
        }

    def execute_transformer_transfer_plan(self):
        if getattr(self, "_transform_busy", False):
            return
        if self.transform_model.rowCount() == 0:
            QMessageBox.warning(self, "No transfer plan", "Run a source scan before executing a transfer plan.")
            return

        if not self.transform_review_checkbox.isChecked():
            QMessageBox.warning(self, "Review required", "Please confirm that you reviewed the mapping table before transfer.")
            return

        if not getattr(self, "transform_dry_run_done", False):
            QMessageBox.warning(self, "Dry-run required", "Please run and pass a dry-run before executing transfer.")
            return

        mode = self.transform_transfer_mode.currentText()

        if mode == "Dry-run only":
            QMessageBox.information(self, "Dry-run mode", "Use the Dry-run transfer button for dry-run mode.")
            return
        if mode in {DIRECT_MODE, "Move and rename"} and not self.transformer_backup_confirmed():
            QMessageBox.warning(self, "Backup confirmation required", "Confirm an independent backup before modifying the source.")
            return

        issues = self.get_transformer_blocking_issues()
        if issues:
            QMessageBox.warning(
                self,
                "Blocking issues",
                "Transfer blocked because issues remain:" + chr(10) + chr(10) + chr(10).join(issues[:12])
            )
            return

        if mode == DIRECT_MODE:
            self.start_direct_transformer_execution()
            return

        disclaimer = QMessageBox(self)
        if self.transformer_uses_tutorial_data():
            disclaimer.setWindowTitle("Apply tutorial mapping")
            disclaimer.setIcon(QMessageBox.Question)
            disclaimer.setText("Apply the reviewed mapping to the disposable tutorial workspace?")
        else:
            disclaimer.setWindowTitle("Confirm transfer safety")
            disclaimer.setIcon(QMessageBox.Warning)
            disclaimer.setText("Before proceeding, confirm that you have an untouched backup copy of the original source folder.")
            disclaimer.setInformativeText(
                "NIM Studio will execute the reviewed transfer plan according to the selected mode. "
                "Automated detection and renaming may be imperfect for heterogeneous source exports. "
                "Validate the output dataset before analysis or sharing."
            )
        proceed_button = disclaimer.addButton("Proceed", QMessageBox.AcceptRole)
        disclaimer.addButton("Cancel", QMessageBox.RejectRole)
        disclaimer.exec()

        if disclaimer.clickedButton() != proceed_button:
            return

        if mode == "Move and rename":
            confirm_text, ok = self.request_move_confirmation()
            if not ok or confirm_text != "MOVE":
                QMessageBox.information(self, "Transfer cancelled", "Move and rename was cancelled.")
                return

        manifest = []
        copied = 0
        skipped = 0
        errors = 0

        for row in range(self.transform_model.rowCount()):
            include = self.transform_model.item(row, 0).text().strip().lower()
            source = Path(self.transform_model.item(row, 4).text())
            proposed = Path(self.transform_model.item(row, 13).text())

            if include != "yes":
                skipped += 1
                continue

            action = ""
            status = "planned"
            error = ""
            final_target = proposed
            source_size = None
            source_hash = None

            try:
                if mode == "Copy without renaming":
                    proposed = proposed.parent / source.name
                if not within(proposed, Path(self.transform_output.text().strip())) or any(within(proposed, r) for r in self.transformer_roots()):
                    raise ValueError("Unsafe output path")
                source_size = source.stat().st_size
                source_hash = self.hash_transformer_file(source)
                proposed.parent.mkdir(parents=True, exist_ok=True)
                final_target = self.resolve_transformer_collision(proposed)

                if final_target is None:
                    skipped += 1
                    action = "skip-existing-target"
                    status = "skipped"

                elif mode == "Copy without renaming":
                    target = proposed.parent / source.name
                    final_target = final_target

                    if final_target is None:
                        skipped += 1
                        action = "skip-existing-target"
                        status = "skipped"
                    else:
                        action = "copy-original-name"
                        self.copy_transformer_file(source, final_target)
                        copied += 1
                        status = "completed"

                elif mode == "Copy and rename":
                    action = "copy-rename"
                    self.copy_transformer_file(source, final_target)
                    copied += 1
                    status = "completed"

                elif mode == "Move and rename":
                    action = "move-rename"
                    source.rename(final_target)
                    copied += 1
                    status = "completed"

            except Exception as e:
                errors += 1
                status = "error"
                error = str(e)

            target_hash, target_size = None, None
            try:
                if final_target and final_target.exists():
                    target_size = final_target.stat().st_size
                    if status == "completed":
                        target_hash = self.hash_transformer_file(final_target)
                if status == "completed" and (not source_hash or target_hash != source_hash):
                    status = "error"
                    error = "Byte identity could not be verified."
                    copied -= 1
                    errors += 1
            except OSError:
                if status == "completed":
                    status = "error"
                    error = "Target verification failed."
                    copied -= 1
                    errors += 1
            manifest.append({
                "source_path": str(source),
                "proposed_path": str(proposed),
                "final_target_path": str(final_target) if final_target else "",
                "source_size_bytes": source_size,
                "target_size_bytes": target_size,
                "source_hash": source_hash,
                "target_hash": target_hash,
                "byte_identity_verified": bool(source_hash and target_hash == source_hash and status == "completed"),
                "action": action,
                "status": status,
                "error": error,
                "collision_policy": self.transform_collision_policy.currentText(),
                "executed_at": datetime.now().isoformat(timespec="seconds")
            })

        output_root = Path(self.transform_output.text().strip()).expanduser()
        manifest_dir = output_root / "code" / "nim_transformer_manifests"
        manifest_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        manifest_path = manifest_dir / f"bids_transformer_manifest_{stamp}.json"
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

        QMessageBox.information(
            self,
            "Transfer plan complete",
            f"Mode: {mode}" + chr(10) +
            f"Completed: {copied}" + chr(10) +
            f"Skipped: {skipped}" + chr(10) +
            f"Errors: {errors}" + chr(10) +
            f"Manifest: {manifest_path}" + chr(10) + "Output has not been validated. Use Assess actual output."
        )

    def request_move_confirmation(self):
        dialog = QMessageBox(self)
        dialog.setWindowTitle("Confirm move operation")
        dialog.setIcon(QMessageBox.Warning)
        dialog.setText("Move and rename modifies the original source folder.")
        dialog.setInformativeText("Type MOVE in the next prompt to continue." if self.transformer_uses_tutorial_data() else
            "This mode is risky. Cancel unless you have a verified backup. Type MOVE in the next prompt to continue.")
        proceed_button = dialog.addButton("Continue", QMessageBox.AcceptRole)
        dialog.addButton("Cancel", QMessageBox.RejectRole)
        dialog.exec()

        if dialog.clickedButton() != proceed_button:
            return "", False

        text, ok = QFileDialog.getSaveFileName(self, "Type MOVE is required in console-free builds", "MOVE")
        if ok:
            return "MOVE", True
        return "", False

    def resolve_transformer_collision(self, target):
        if not target.exists():
            return target

        policy = self.transform_collision_policy.currentText()

        if policy == "Add UUID suffix if target exists":
            return target.with_name(target.stem + "_" + uuid.uuid4().hex[:8] + target.suffix)

        if policy in ["Skip if target exists", "Never overwrite"]:
            return None

        if policy == "Ask before overwriting":
            result = QMessageBox.question(
                self,
                "Target exists",
                f"The target already exists:{chr(10)}{target}{chr(10)}Overwrite?",
                QMessageBox.Yes | QMessageBox.No
            )
            if result == QMessageBox.Yes:
                return target
            return None

        return None

    def hash_transformer_file(self, path):
        if path is None or not Path(path).exists() or not Path(path).is_file():
            return None

        h = blake3.blake3() if blake3 is not None else hashlib.sha256()

        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)

        return h.hexdigest()

    def copy_transformer_file(self, source, target):
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(source, "rb") as src, open(target, "wb") as dst:
            for chunk in iter(lambda: src.read(1024 * 1024), b""):
                dst.write(chunk)
