"""Same-filesystem, no-overwrite dataset moves with a durable recovery plan.

No GUI or content conversion; no full-file reads unless verification is selected.
Only regular files are moved. Original directories are intentionally retained.
"""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import stat
import time
import uuid

DIRECT_MODE = "Transform in place (move and rename)"
AUDIT_REL = Path("code") / "nim_transformer_manifests"


class DirectPlanError(ValueError):
    pass


def key(path):
    # Be conservative even on case-sensitive filesystems: BIDS datasets are
    # commonly shared with case-insensitive Windows volumes.
    return os.path.normcase(os.path.abspath(os.fspath(path))).casefold()


def lexical(path):
    p = Path(path).expanduser()
    if not p.is_absolute() or ".." in p.parts:
        raise DirectPlanError("Use absolute paths without parent traversal.")
    return p


def linklike(path):
    # Junctions/reparse points can cross the selected directory/volume.
    s = path.lstat()
    return stat.S_ISLNK(s.st_mode) or bool(getattr(s, "st_file_attributes", 0) & 0x400)


def safe_path(path, root):
    """Validate path and every existing ancestor; do not follow links."""
    p = lexical(path)
    try:
        rel = p.relative_to(root)
    except ValueError:
        raise DirectPlanError("A path is outside the selected source root.") from None
    if not rel.parts:
        raise DirectPlanError("A file cannot be the dataset root.")
    cursor = root
    for part in rel.parts:
        cursor /= part
        if os.path.lexists(cursor):
            if linklike(cursor):
                raise DirectPlanError(f"Symbolic link or junction: {cursor}")
            if cursor != p and not cursor.is_dir():
                raise DirectPlanError(f"Parent is not a directory: {cursor}")
        # A non-existent directory is allowed, but every existing component
        # must remain on the root filesystem.
    return p


def extension(path):
    name = path.name.lower()
    for ext in (".nii.gz", ".tsv.gz", ".json.txt"):
        if name.endswith(ext):
            return ext
    return path.suffix.lower()


def identity(path):
    s = path.lstat()
    if not stat.S_ISREG(s.st_mode) or linklike(path):
        raise DirectPlanError(f"Not a regular file: {path}")
    return {"device": s.st_dev, "inode": s.st_ino, "size": s.st_size, "mtime_ns": s.st_mtime_ns}


def same_identity(path, expected):
    try:
        return identity(path) == expected
    except (OSError, DirectPlanError):
        return False


def nearest_existing(path):
    while not os.path.lexists(path):
        path = path.parent
    return path


def audit_path(root):
    path = safe_path(root / AUDIT_REL, root)
    existing = nearest_existing(path)
    if not existing.is_dir() or existing.stat().st_dev != root.stat().st_dev:
        raise DirectPlanError("Audit directory is not on the selected filesystem.")
    return path


def prepare_direct_plan(rows, source_root, cancelled=lambda: False):
    """Read-only preflight. Existing targets are never overwritten.

    A target occupied by another source (including rename cycles) blocks the
    plan rather than scheduling an unsafe overwrite or silently adding suffixes.
    """
    root = lexical(source_root)
    if not root.is_dir() or linklike(root) or root.resolve() != root:
        raise DirectPlanError("Select an existing canonical directory, not a link or junction.")
    audit = audit_path(root)
    device = root.stat().st_dev
    entries, skipped, issues = [], [], []
    sources, targets = Counter(), Counter()
    for i, row in enumerate(rows, 1):
        if cancelled():
            raise InterruptedError("Cancelled")
        try:
            if not row.get("included"):
                skipped.append({"row": i, "source": str(row.get("source", "")), "reason": "Not included; retained unchanged."})
                continue
            if not row.get("source") or not row.get("target"):
                raise DirectPlanError("Missing source or target.")
            src, dst = safe_path(row["source"], root), safe_path(row["target"], root)
            if src.is_relative_to(audit) or dst.is_relative_to(audit):
                raise DirectPlanError("NIM Studio audit files cannot be transformed.")
            snapshot = identity(src)
            existing_parent = nearest_existing(dst.parent)
            if snapshot["device"] != device or existing_parent.stat().st_dev != device:
                raise DirectPlanError("Cross-filesystem moves are not supported in direct mode.")
            if not os.access(src.parent, os.W_OK) or not os.access(existing_parent, os.W_OK):
                raise DirectPlanError("Source or destination directory is not writable.")
            exact = str(src) == str(dst)
            if not exact and key(src) == key(dst):
                raise DirectPlanError("Case-only rename needs a separately reviewed intermediate name.")
            if not exact and os.path.lexists(dst):
                raise DirectPlanError(f"Destination already exists: {dst}")
            if not exact and src.suffix.lower() in {".dcm", ".ima", ".par", ".rec"}:
                raise DirectPlanError("Raw conversion is required.")
            # Full filename extension checks are performed by route_blocker
            # in the GUI. Protect the worker from extension-changing plans too.
            if extension(src) != extension(dst):
                raise DirectPlanError("Extension-changing rename requires an actual converter.")
            if not exact and extension(src) in {".vhdr", ".vmrk", ".eeg", ".set", ".fdt"}:
                raise DirectPlanError("Linked recording format requires a verified companion-aware adapter; leave the group unchanged.")
            sources[key(src)] += 1
            targets[key(dst)] += 1
            entries.append({"row": i, "source": str(src), "target": str(dst),
                            "identity": snapshot, "unchanged": exact})
        except (OSError, DirectPlanError, ValueError) as exc:
            issues.append(f"Row {i}: {exc}")
    if any(v > 1 for v in sources.values()):
        issues.append("A source file is included more than once.")
    if any(v > 1 for v in targets.values()):
        issues.append("Multiple files target the same path.")
    target_keys = set(targets)
    for entry in entries:
        if cancelled():
            raise InterruptedError("Cancelled")
        target = Path(entry["target"])
        if any(key(p) in target_keys for p in target.parents if p != root):
            issues.append(f"Row {entry['row']}: target would be both a file and a directory.")
    # Do not detach same-stem metadata or diffusion companions from an
    # acquisition if the operator chooses to leave part of the group behind.
    from collections import defaultdict
    bundles = defaultdict(list)
    by_source = {key(e["source"]): e for e in entries}
    for row in rows:
        if not row.get("source"):
            continue
        p = Path(row["source"])
        ext = extension(p)
        if ext in {".nii", ".nii.gz", ".edf", ".bdf", ".fif", ".json", ".bvec", ".bval"}:
            bundles[key(p.parent / p.name[:-len(ext)])].append((p, ext))
    for bundle in bundles.values():
        if len(bundle) < 2 or not any(ext in {".nii", ".nii.gz", ".edf", ".bdf", ".fif"} for _, ext in bundle):
            continue
        selected = [by_source[key(p)] for p, _ in bundle if key(p) in by_source]
        if not any(not e["unchanged"] for e in selected):
            continue
        if len(selected) != len(bundle):
            issues.append(f"Recording and same-stem companions must move together: {bundle[0][0]}")
        else:
            stems = {key(Path(e["target"]).parent / Path(e["target"]).name[:-len(extension(Path(e["target"])))]) for e in selected}
            if len(stems) != 1:
                issues.append(f"Recording companions have inconsistent target names: {bundle[0][0]}")
    if not entries:
        issues.append("No eligible included files.")
    if issues:
        raise DirectPlanError("\n".join(issues[:20]))
    return {"root": str(root), "entries": entries, "skipped": skipped}


def hash_file(path, cancelled=lambda: False):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            if cancelled():
                raise InterruptedError("Cancelled")
            h.update(chunk)
    return h.hexdigest()


def move_no_replace(source, target):
    """Move a regular file within a volume without overwriting an existing file.

    Windows rename refuses an occupied target. On POSIX, hard-link then
    unlink uses an atomic no-replace destination creation rather than an
    overwrite-capable rename. If unlink fails, retain/restore the original.
    No data payload is copied. Unsupported filesystems fail safely.
    """
    if os.name == "nt":
        os.rename(source, target)
    else:
        os.link(source, target, follow_symlinks=False)
        try:
            source.unlink()
        except BaseException:
            # Remove only the new hardlink if the source still refers to it.
            if source.exists() and target.exists() and os.path.samefile(source, target):
                target.unlink()
            raise


def make_parents(path, root, created):
    missing = []
    while not path.exists():
        missing.append(path)
        path = path.parent
    for directory in reversed(missing):
        safe_path(directory, root)
        directory.mkdir(exist_ok=False)
        created.append(directory)


def execute_direct_plan(plan, verify=False, cancelled=lambda: False,
                        report=lambda *_: None, mover=move_no_replace):
    """Execute the frozen plan with a write-ahead manifest and best-effort rollback.

    After a process/power failure, the full original/target path list and file
    identities remain in the journal. Recovery is deliberately not automatic
    across app restarts because the user may have changed files in the meantime.
    """
    root = Path(plan["root"])
    current = prepare_direct_plan(
        [{"included": True, "source": e["source"], "target": e["target"]} for e in plan["entries"]] +
        [{"included": False, "source": e["source"]} for e in plan["skipped"]], root, cancelled)
    # Reject any changes between dry-run and execution (including replaced files).
    if [e["identity"] for e in current["entries"]] != [e["identity"] for e in plan["entries"]]:
        raise DirectPlanError("Source files changed after dry-run. Reassess the dataset.")
    if cancelled():
        return {"status": "cancelled", "moved": 0, "unchanged": 0, "skipped": len(plan["skipped"]),
                "rolled_back": 0, "rollback_errors": [], "manifest": None, "error": "Cancelled before writing."}
    audit = audit_path(root)
    audit.mkdir(parents=True, exist_ok=True)
    audit_path(root)
    journal = audit / f"direct_transform_{time.strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}.jsonl"
    moved, created, rollback_errors = [], [], []
    unchanged, rolled_back = 0, 0
    status, error = "completed", ""
    with journal.open("x", encoding="utf-8") as handle:
        def record(event, sync=False, **fields):
            handle.write(json.dumps({"event": event, **fields}, ensure_ascii=False) + "\n")
            handle.flush()
            if sync:
                os.fsync(handle.fileno())
        # Entire plan is durable BEFORE the first move. Per-file events are
        # flushed, and periodic fsync avoids two disk barriers per file.
        record("plan", sync=True, verify_sha256=verify, **plan)
        total = len(plan["entries"])
        try:
            stage = "Moving and checksumming…" if verify else "Moving without copying…"
            started = time.monotonic()
            report(stage, 0, total)
            for i, entry in enumerate(plan["entries"], 1):
                if cancelled():
                    raise InterruptedError("Cancelled")
                source = safe_path(entry["source"], root)
                target = safe_path(entry["target"], root)
                if not same_identity(source, entry["identity"]):
                    raise DirectPlanError(f"Source changed: {source}")
                if entry["unchanged"]:
                    unchanged += 1
                    if i % 128 == 0:
                        report("Checking already-correct files…", i, total)
                    continue
                if os.path.lexists(target):
                    raise DirectPlanError(f"Target appeared after dry-run: {target}")
                make_parents(target.parent, root, created)
                if target.parent.stat().st_dev != entry["identity"]["device"]:
                    raise DirectPlanError("Target filesystem changed.")
                source_hash = hash_file(source, cancelled) if verify else None
                if not same_identity(source, entry["identity"]):
                    raise DirectPlanError(f"Source changed during verification: {source}")
                if cancelled():
                    raise InterruptedError("Cancelled")
                mover(source, target)
                moved.append(entry)
                if not same_identity(target, entry["identity"]) or os.path.lexists(source):
                    raise DirectPlanError(f"Move could not be verified: {target}")
                target_hash = hash_file(target, cancelled) if verify else None
                if source_hash != target_hash or not same_identity(target, entry["identity"]):
                    raise DirectPlanError(f"Checksum or file identity mismatch: {target}")
                record("moved", sync=i % 64 == 0, row=entry["row"],
                       source=str(source), target=str(target), sha256=target_hash)
                if i % 16 == 0 or i == total:
                    elapsed = max(time.monotonic()-started, 0.001)
                    rate = i / elapsed
                    remaining = int(max(total-i, 0) / rate)
                    report(f"{stage} {rate:,.0f} files/s · ~{remaining//60}m {remaining%60:02}s left", i, total)
            report("Transformation complete", total, total)
        except Exception as exc:
            status = "cancelled" if isinstance(exc, InterruptedError) else "failed"
            error = str(exc)
            report("Rolling back completed moves…", 0, len(moved))
            # Rollback is not cancellable. Never overwrite another file.
            for i, entry in enumerate(reversed(moved), 1):
                try:
                    src = safe_path(entry["source"], root)
                    dst = safe_path(entry["target"], root)
                    if os.path.lexists(src) or not same_identity(dst, entry["identity"]):
                        raise DirectPlanError("Original path occupied or moved file changed.")
                    mover(dst, src)
                    if not same_identity(src, entry["identity"]):
                        raise DirectPlanError("Restored file identity could not be verified.")
                    rolled_back += 1
                    try:
                        record("rolled_back", row=entry["row"])
                    except OSError:
                        pass  # The full write-ahead plan remains available.
                except Exception as rollback_exc:
                    rollback_errors.append(f"{entry['target']}: {rollback_exc}")
                if i % 16 == 0 or i == len(moved):
                    report("Rolling back completed moves…", i, len(moved))
            for directory in reversed(created):
                try:
                    directory.rmdir()  # only remove directories created here if empty
                except OSError:
                    pass
        result = {"status": status, "moved": len(moved)-rolled_back, "unchanged": unchanged,
                  "skipped": len(plan["skipped"]), "rolled_back": rolled_back,
                  "rollback_errors": rollback_errors, "manifest": str(journal), "error": error}
        try:
            record("result", sync=True, **result)
        except OSError as exc:
            result["journal_warning"] = str(exc)
        return result
