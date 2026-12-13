"""Extracted beta methods; shared application state retained for compatibility."""


class DuplicateScannerMixin:
    def collect_audit_files(self, root):
        files = []
        selected_users = self.get_selected_duplicate_users()
        owner_filter_enabled = (
            hasattr(self, "dup_use_user_filter")
            and self.dup_use_user_filter.isChecked()
        )
        use_user_filter = owner_filter_enabled and bool(selected_users)
        if owner_filter_enabled and not selected_users:
            self.append_duplicate_log("Owner filter is enabled but no owner is selected. Scanning all files.")

        diagnostics = {
            "dirs_scanned": 0,
            "files_seen": 0,
            "files_kept": 0,
            "skipped_hidden": 0,
            "skipped_system": 0,
            "skipped_cloud_placeholder": 0,
            "skipped_symlink": 0,
            "skipped_user_filter": 0,
            "skipped_permission": 0,
            "skipped_unreadable": 0,
        }

        for path in root.rglob("*"):
            getattr(self, "check_cancelled", lambda: None)()
            try:
                if path.is_dir():
                    diagnostics["dirs_scanned"] += 1
                    continue

                diagnostics["files_seen"] += 1

                if not path.is_file():
                    continue

                if hasattr(self, "dup_skip_symlinks") and self.dup_skip_symlinks.isChecked() and path.is_symlink():
                    diagnostics["skipped_symlink"] += 1
                    continue

                if self.dup_exclude_hidden.isChecked():
                    parts = path.relative_to(root).parts
                    if ".nim_quarantine" in parts or any(part.startswith(".") for part in parts):
                        diagnostics["skipped_hidden"] += 1
                        continue

                if hasattr(self, "dup_skip_system_folders") and self.dup_skip_system_folders.isChecked():
                    if self.is_excluded_system_path(path):
                        diagnostics["skipped_system"] += 1
                        continue

                if self.dup_skip_cloud_files.isChecked() and self.is_cloud_placeholder(path):
                    diagnostics["skipped_cloud_placeholder"] += 1
                    continue

                if use_user_filter:
                    owner = self.get_file_owner_username(path)
                    if owner not in selected_users:
                        diagnostics["skipped_user_filter"] += 1
                        continue

                files.append(path)
                diagnostics["files_kept"] += 1

                if diagnostics["files_seen"] % 500 == 0:
                    self.update_duplicate_progress(
                        stage="Discovery",
                        files_seen=diagnostics["files_seen"],
                        files_kept=diagnostics["files_kept"],
                        progress=0
                    )

            except PermissionError:
                diagnostics["skipped_permission"] += 1
                continue
            except Exception:
                diagnostics["skipped_unreadable"] += 1
                continue

        self.dup_scan_diagnostics = {
            **getattr(self, "dup_scan_diagnostics", {}),
            **diagnostics
        }
        self.append_duplicate_log(
            f"Discovery complete: {diagnostics['files_seen']} seen, {diagnostics['files_kept']} kept."
        )
        return files

    def is_excluded_system_path(self, path):
        excluded = {
            "$recycle.bin", "system volume information", "windows", "program files", "program files (x86)",
            "programdata", "appdata", "node_modules", "site-packages", "__pycache__", ".git",
            ".venv", "venv", "env", ".cache", ".idea", ".vscode", ".nim_quarantine",
            "quarantined_duplicates", "user_reports"
        }
        try:
            parts = [p.lower() for p in path.parts]
            return any(part in excluded for part in parts)
        except Exception:
            return False

    def is_cloud_placeholder(self, path):
        try:
            attrs = getattr(path.stat(), "st_file_attributes", 0)
            return bool(attrs & (0x1000 | 0x400000 | 0x40000))
        except Exception:
            return False
