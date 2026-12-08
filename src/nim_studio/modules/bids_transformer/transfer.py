"""Extracted beta methods; shared application state retained for compatibility."""
from nim_studio.core.compat import Counter, Path, QFileDialog, QMessageBox, blake3, datetime, hashlib, json, uuid
from nim_studio.core.constants import APP_NAME, APP_VERSION
from nim_studio.services.transformer_plan import plan_safety, within
from nim_studio.standards.bids_registry import BIDS_ROOT_SUPPORT_STRUCTURES


class TransformerTransferMixin:
    def check_transformer_destination_architecture(self, show_popup=True):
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
        if self.transform_model.rowCount() == 0:
            QMessageBox.warning(self, "No transfer plan", "Run a source scan before dry-run.")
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

    def get_transformer_blocking_issues(self):
        issues = []

        output = self.transform_output.text().strip()
        if not output:
            return ["Select a destination root."]
        roots = self.transformer_roots()
        if not roots or any(within(output, r) or within(r, output) for r in roots):
            issues.append("Destination must be separate from source locations.")
        plan_rows = []
        for row in range(self.transform_model.rowCount()):
            source = self.transform_model.item(row, 4).text().strip()
            target = self.transform_model.item(row, 13).text().strip()
            if target and source and self.transform_transfer_mode.currentText() == "Copy without renaming":
                target = str(Path(target).parent / Path(source).name)
            plan_rows.append({"included": self.transform_model.item(row, 0).text().strip().lower() == "yes",
                              "source": source, "target": target})
        issues.extend(plan_safety(plan_rows, output, roots))

        for row in range(self.transform_model.rowCount()):
            include = self.transform_model.item(row, 0).text().strip().lower()
            if include != "yes":
                continue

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

        issues = self.get_transformer_blocking_issues()
        if issues:
            QMessageBox.warning(
                self,
                "Blocking issues",
                "Transfer blocked because issues remain:" + chr(10) + chr(10) + chr(10).join(issues[:12])
            )
            return

        disclaimer = QMessageBox(self)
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
        dialog.setInformativeText("This mode is risky. Cancel unless you have a verified backup. Type MOVE in the next prompt to continue.")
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
