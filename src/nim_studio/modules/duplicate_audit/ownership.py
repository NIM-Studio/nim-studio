"""Extracted beta methods; shared application state retained for compatibility."""
from nim_studio.core.compat import Path, QMessageBox


class DuplicateOwnershipMixin:
    def get_file_owner_record(self, path):
        try:
            owner = path.owner()
            if owner and str(owner).strip() and str(owner).strip() not in ["0", "UNKNOWN", "None"]:
                return {
                    "owner_username": str(owner),
                    "owner_resolution_method": "pathlib.owner"
                }
        except Exception:
            pass

        try:
            import pwd
            uid = path.stat().st_uid
            owner = pwd.getpwuid(uid).pw_name
            if owner and str(owner).strip():
                return {
                    "owner_username": str(owner),
                    "owner_resolution_method": "pwd.getpwuid"
                }
        except Exception:
            pass

        try:
            import win32security
            sd = win32security.GetFileSecurity(
                str(path),
                win32security.OWNER_SECURITY_INFORMATION
            )
            owner_sid = sd.GetSecurityDescriptorOwner()
            name, domain, _ = win32security.LookupAccountSid(None, owner_sid)
            owner = f"{domain}\\{name}" if domain else name
            if owner and str(owner).strip():
                return {
                    "owner_username": str(owner),
                    "owner_resolution_method": "win32security"
                }
        except Exception:
            pass

        try:
            import getpass
            owner = getpass.getuser()
            if owner and str(owner).strip():
                return {
                    "owner_username": str(owner),
                    "owner_resolution_method": "getpass fallback"
                }
        except Exception:
            pass

        try:
            uid = path.stat().st_uid
            return {
                "owner_username": f"UID:{uid}",
                "owner_resolution_method": "numeric uid"
            }
        except Exception:
            return {
                "owner_username": "UNKNOWN",
                "owner_resolution_method": "unavailable"
            }

    def get_file_owner_username(self, path):
        return self.get_file_owner_record(path).get("owner_username", "UNKNOWN")

    def discover_duplicate_users(self):
        try:
            root = Path(self.dup_path.text().strip()).expanduser().resolve()
            if not root.exists() or not root.is_dir():
                raise ValueError("Please provide a valid folder path before discovering owners.")

            owners = {}
            self.update_duplicate_progress(stage="Discovering owners", progress=0)

            for path in root.rglob("*"):
                try:
                    if not path.is_file():
                        continue

                    if hasattr(self, "dup_skip_symlinks") and self.dup_skip_symlinks.isChecked() and path.is_symlink():
                        continue
                    if hasattr(self, "dup_skip_system_folders") and self.dup_skip_system_folders.isChecked() and self.is_excluded_system_path(path):
                        continue
                    if hasattr(self, "dup_skip_cloud_files") and self.dup_skip_cloud_files.isChecked() and self.is_cloud_placeholder(path):
                        continue

                    owner_record = self.get_file_owner_record(path)
                    owner = owner_record.get("owner_username", "UNKNOWN")
                    method = owner_record.get("owner_resolution_method", "unknown")
                    stat = path.stat()

                    record = owners.setdefault(owner, {
                        "owner_username": owner,
                        "owner_resolution_method": method,
                        "file_count": 0,
                        "total_bytes": 0,
                        "newest_modified": 0,
                        "oldest_modified": None,
                    })

                    record["file_count"] += 1
                    record["total_bytes"] += stat.st_size
                    record["newest_modified"] = max(record["newest_modified"], stat.st_mtime)
                    if record["oldest_modified"] is None:
                        record["oldest_modified"] = stat.st_mtime
                    else:
                        record["oldest_modified"] = min(record["oldest_modified"], stat.st_mtime)

                    if record["file_count"] % 1000 == 0:
                        self.update_duplicate_progress(
                            stage="Discovering owners",
                            files_seen=sum(r["file_count"] for r in owners.values()),
                            progress=0
                        )

                except Exception:
                    continue

            self.dup_user_records = sorted(
                owners.values(),
                key=lambda x: x["total_bytes"],
                reverse=True
            )

            self.populate_duplicate_user_table(self.dup_user_records)
            self.populate_duplicate_owner_filter_combo(self.dup_user_records)
            self.append_duplicate_log(f"Owner discovery complete: {len(self.dup_user_records)} owner(s) detected.")

        except Exception as e:
            QMessageBox.critical(self, "Owner discovery error", str(e))
