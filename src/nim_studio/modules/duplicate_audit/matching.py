"""Extracted beta methods; shared application state retained for compatibility."""


class DuplicateMatchingMixin:
    def duplicate_pair_payload(self, candidate, reference, reason, group):
        try:
            candidate_mtime = candidate.stat().st_mtime
            reference_mtime = reference.stat().st_mtime
            older = candidate if candidate_mtime <= reference_mtime else reference
            newer = reference if candidate_mtime <= reference_mtime else candidate
        except Exception:
            older = candidate
            newer = reference

        try:
            owner = self.get_file_owner_username(candidate)
        except Exception:
            owner = ""

        try:
            stat = candidate.stat()
            size_bytes = stat.st_size
            size_mb = round(size_bytes / (1024 ** 2), 3)
            size_gb = round(size_bytes / (1024 ** 3), 3)
        except Exception:
            size_bytes = 0
            size_mb = 0
            size_gb = 0

        return {
            "path": candidate,
            "older_path": older,
            "newer_path": newer,
            "reference_path": reference,
            "keep_file": reference,
            "candidate_file": candidate,
            "recommended_action": "REVIEW",
            "reclaimable": False,
            "owner_username": owner,
            "reason": reason,
            "group": group,
            "size_bytes": size_bytes,
            "size_mb": size_mb,
            "size_gb": size_gb,
            "content_hash": group if "content hash" in reason else "",
        }

    def find_same_name_duplicates(self, files):
        by_name = {}
        for path in files:
            getattr(self, "check_cancelled", lambda: None)()
            by_name.setdefault(path.name.lower(), []).append(path)

        candidates = []
        for name, paths in by_name.items():
            getattr(self, "check_cancelled", lambda: None)()
            if len(paths) > 1 and len({p.parent for p in paths}) > 1:
                ordered = sorted(paths, key=lambda p: (p.stat().st_mtime_ns, str(p)), reverse=True)
                reference = ordered[0]
                for p in ordered[1:]:
                    candidates.append(self.duplicate_pair_payload(
                        p,
                        reference,
                        "same filename across folders",
                        f"name:{name}",
                    ))
        return candidates

    def version_base_name(self, path):
        suffix = ".nii.gz" if path.name.lower().endswith(".nii.gz") else path.suffix.lower()
        stem = path.name[:-len(suffix)].lower() if suffix else path.name.lower()
        tokens = [
            "_copy", "-copy", " copy", "_old", "-old", " old", "_new", "-new", " new",
            "_final", "-final", " final", "_backup", "-backup", " backup", "_bak", "-bak"
        ]
        changed = True
        while changed:
            changed = False
            for token in tokens:
                if stem.endswith(token):
                    stem = stem[:-len(token)]
                    changed = True
        for prefix in ["_v", "-v", " v", "_version", "-version", " version"]:
            pos = stem.rfind(prefix)
            if pos > 0 and stem[pos + len(prefix):].isdigit():
                stem = stem[:pos]
        return stem + suffix

    def find_version_like_duplicates(self, files):
        by_key = {}
        for path in files:
            getattr(self, "check_cancelled", lambda: None)()
            key = (str(path.parent), self.version_base_name(path))
            by_key.setdefault(key, []).append(path)

        candidates = []
        for key, paths in by_key.items():
            getattr(self, "check_cancelled", lambda: None)()
            if len(paths) > 1:
                ordered = sorted(paths, key=lambda p: (p.stat().st_mtime_ns, str(p)), reverse=True)
                reference = ordered[0]
                for p in ordered[1:]:
                    candidates.append(self.duplicate_pair_payload(
                        p,
                        reference,
                        "version-like duplicate in same folder",
                        f"version:{key[0]}/{key[1]}",
                    ))
        return candidates

    def find_same_hash_duplicates(self, files):
        max_bytes = self.dup_max_file_mb.value() * 1024 * 1024
        algorithm = self.get_duplicate_hash_algorithm()

        by_size = {}
        identities = set()
        skipped_aliases = 0
        skipped_large = 0
        skipped_empty = 0

        self.update_duplicate_progress(stage="Grouping by file size", progress=10)

        for path in files:
            getattr(self, "check_cancelled", lambda: None)()
            try:
                stat = path.stat()
                identity = (stat.st_dev, stat.st_ino)
                if path.is_symlink() or (stat.st_ino and identity in identities):
                    skipped_aliases += 1
                    continue
                if stat.st_ino:
                    identities.add(identity)
                size = stat.st_size
                if size <= 0:
                    skipped_empty += 1
                    continue
                if size > max_bytes:
                    skipped_large += 1
                    continue
                by_size.setdefault(size, []).append(path)
            except Exception:
                continue

        candidate_size_groups = {
            size: same_size_files
            for size, same_size_files in by_size.items()
            if len(same_size_files) >= 2
        }

        total_candidate_files = sum(len(v) for v in candidate_size_groups.values())
        by_hash = {}
        hashed_files = 0
        hash_errors = 0
        permission_hash_errors = 0

        self.append_duplicate_log(
            f"Hash candidates: {len(candidate_size_groups)} size groups, {total_candidate_files} files."
        )

        for same_size_files in candidate_size_groups.values():
            for path in same_size_files:
                getattr(self, "check_cancelled", lambda: None)()
                try:
                    if self.dup_skip_cloud_files.isChecked() and self.is_cloud_placeholder(path):
                        continue
                    before = path.stat()
                    digest = self.file_content_hash(path, algorithm)
                    after = path.stat()
                    if (before.st_size, before.st_mtime_ns, before.st_ino) != (after.st_size, after.st_mtime_ns, after.st_ino):
                        hash_errors += 1
                        continue
                    key = (after.st_size, digest)
                    by_hash.setdefault(key, []).append(path)
                    hashed_files += 1

                    if total_candidate_files:
                        progress = 10 + int(80 * hashed_files / total_candidate_files)
                    else:
                        progress = 100
                    if hashed_files % 10 == 0 or hashed_files == total_candidate_files:
                        self.update_duplicate_progress(
                            stage=f"Hashing candidate files with {algorithm}",
                            candidate_files=total_candidate_files,
                            hashed_files=hashed_files,
                            progress=progress
                        )

                except PermissionError:
                    permission_hash_errors += 1
                except Exception:
                    hash_errors += 1
                    continue

        candidates = []
        duplicate_groups = 0
        for (size, digest), paths in by_hash.items():
            getattr(self, "check_cancelled", lambda: None)()
            if len(paths) > 1:
                duplicate_groups += 1
                ordered = sorted(paths, key=lambda p: (p.stat().st_mtime_ns, str(p)), reverse=True)
                reference = ordered[0]
                for p in ordered[1:]:
                    payload = self.duplicate_pair_payload(
                        p,
                        reference,
                        f"same {algorithm} content hash",
                        f"hash:{algorithm}:{size}:{digest}",
                    )
                    payload["content_hash"] = digest
                    payload["hash_algorithm"] = algorithm
                    payload["recommended_action"] = "QUARANTINE_RECOMMENDED"
                    # Hard links and symlinks are not independently reclaimable copies.
                    try:
                        stat = p.stat()
                        payload["reclaimable"] = stat.st_nlink == 1 and not p.is_symlink()
                    except OSError:
                        payload["reclaimable"] = False
                    candidates.append(payload)

        self.dup_scan_diagnostics = {
            **getattr(self, "dup_scan_diagnostics", {}),
            "skipped_empty_for_hash": skipped_empty,
            "skipped_aliases_for_hash": skipped_aliases,
            "skipped_large_for_hash": skipped_large,
            "candidate_size_groups": len(candidate_size_groups),
            "candidate_files_hashed": hashed_files,
            "total_candidate_files": total_candidate_files,
            "hash_errors": hash_errors,
            "permission_hash_errors": permission_hash_errors,
            "exact_duplicate_groups": duplicate_groups,
            "hash_algorithm": algorithm,
        }

        self.update_duplicate_progress(
            stage="Hashing complete",
            candidate_files=total_candidate_files,
            hashed_files=hashed_files,
            duplicate_groups=duplicate_groups,
            progress=100
        )

        return candidates
