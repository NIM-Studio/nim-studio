"""Read-only Transformer scan and architecture indexing (no GUI objects)."""
import os
from pathlib import Path
import re


HEADERS = (
    "include", "confidence", "status", "warning", "source_path",
    "detected_modality", "detected_subject", "detected_session", "detected_task",
    "detected_run", "detected_suffix", "extension", "proposed_bids_name",
    "proposed_bids_path", "destination_exists", "detection_rule",
)
EDITABLE_COLUMNS = {0, 2, 5, 6, 7, 8, 9, 10, 12, 13}
ROOT_LEVEL = {"dataset", "metadata", "phenotype", "sourcedata/vendor"}
UNKNOWN = {"", "unknown"}
ANCHOR_EXTENSIONS = {".nii", ".nii.gz", ".edf", ".bdf", ".vhdr", ".fif", ".set", ".snirf"}
COMPANION_EXTENSIONS = {".json", ".bval", ".bvec", ".vmrk", ".eeg", ".fdt"}


class ScanCancelled(Exception):
    pass


def check_cancelled(cancelled):
    if cancelled():
        raise ScanCancelled()


def lexical_key(path):
    return os.path.normcase(os.path.abspath(os.fspath(path)))


def scan_rows(roots, output_root, detector, walk_files, allowed_modality=None,
              renumber=False, digits=3, cancelled=lambda: False, report=lambda *_: None,
              evidence_by_path=None):
    """Scan on a worker; detector is a plain object with frozen scan settings."""
    seen, detected_rows, errors = set(), [], []
    direct_root = len(roots) == 1 and Path(roots[0]) == Path(output_root)
    if evidence_by_path is not None:
        from nim_studio.services.dataset_intelligence import identify_source, enhance_detection, inspect_representative
        sampled = set()
    report("Inspecting source paths and headers…" if evidence_by_path is not None else "Inventorying source files…", 0, 0)
    for root in roots:
        check_cancelled(cancelled)
        for file_path, _ in walk_files(root, errors):
            check_cancelled(cancelled)
            key = lexical_key(file_path)
            if key in seen:
                continue
            seen.add(key)
            detected = detector.detect_transformer_file(file_path, None if evidence_by_path is not None else allowed_modality)
            if evidence_by_path is not None:
                evidence = identify_source(file_path, roots, detected["extension"])
                if evidence.format in {"DICOM", "FIFF"} and evidence.group_key not in sampled and len(sampled) < 24:
                    sampled.add(evidence.group_key)
                    evidence = inspect_representative(file_path, evidence)
                detected = enhance_detection(detected, evidence)
                if direct_root and Path(evidence.relative).parts[0] in {"sourcedata", "derivatives"}:
                    # Already preserved support data must not be reinterpreted
                    # as raw inputs on the next in-place assessment.
                    detected.update(modality="sourcedata/vendor", suffix="vendor",
                                    existing_support=True, status="ok", confidence=100,
                                    warning="Existing sourcedata/derivatives path retained unchanged; not a BIDS validation.",
                                    detection_rule="existing support hierarchy retained")
                evidence_by_path[str(file_path)] = evidence
            if evidence_by_path is not None or allowed_modality is None or detected["modality"] == allowed_modality:
                detected_rows.append(detected)
            if len(seen) % 64 == 0:
                report("Inspecting source paths and headers…" if evidence_by_path is not None else "Inventorying source files…", len(seen), 0)

    if evidence_by_path is not None:
        from nim_studio.services.automatic_proposal import infer_recordings, project_conversion
        infer_recordings(detected_rows, evidence_by_path, cancelled, report)

    report("Grouping recording companions…", 0, len(detected_rows))
    def stem(row):
        path = Path(row["source_path"])
        extension = row["extension"]
        return path.parent, path.name[:-len(extension)] if extension else path.name

    anchors = {}
    for detected in detected_rows:
        check_cancelled(cancelled)
        if detected["extension"] in ANCHOR_EXTENSIONS:
            anchors.setdefault(stem(detected), []).append(detected)
    for i, detected in enumerate(detected_rows, 1):
        check_cancelled(cancelled)
        if detected["extension"] in COMPANION_EXTENSIONS and detected["status"] != "excluded":
            candidates = anchors.get(stem(detected), [])
            if len(candidates) == 1:
                anchor = candidates[0]
                if evidence_by_path is not None:
                    own = evidence_by_path.get(str(detected["source_path"]))
                    anchor_ev = evidence_by_path.get(str(anchor["source_path"]))
                    if (own and anchor_ev and own.family != anchor_ev.family
                            and own.family != "unclassified"):
                        continue
                    if ("conversion deferred" in detected.get("detection_rule", "").lower()
                            or detected["modality"] == "sourcedata/vendor"
                            or anchor["modality"] == "sourcedata/vendor"
                            or detected["suffix"] in {"channels","electrodes","coordsystem","events","physio"}):
                        continue
                    if anchor.get("target_extension") and detected["extension"] != ".json":
                        # A converter must rewrite binary companion formats.
                        continue
                for key in ("subject", "session", "task", "run", "modality", "suffix"):
                    detected[key] = anchor[key]
                if anchor.get("direction"):
                    detected["direction"] = anchor["direction"]
                detected["confidence"] = anchor["confidence"]
                detected["status"] = anchor["status"]
                detected["detection_rule"] = "same-stem recording companion"
                detected["warning"] = (anchor["warning"] + " Verify companion grouping.").strip()
                if evidence_by_path is not None:
                    if detected["modality"] != "sourcedata/vendor":
                        project_conversion(detected)
        if i % 128 == 0:
            report("Grouping recording companions…", i, len(detected_rows))

    if evidence_by_path is not None and allowed_modality is not None:
        detected_rows = [r for r in detected_rows if r["modality"] == allowed_modality]
    subject_map = {}
    if renumber:
        subjects = sorted({r["subject"] for r in detected_rows if r["subject"] not in UNKNOWN})
        subject_map = {subject: str(i).zfill(digits) for i, subject in enumerate(subjects, 1)}

    rows = []
    report("Building BIDS mapping…", 0, len(detected_rows))
    for i, item in enumerate(detected_rows, 1):
        check_cancelled(cancelled)
        detected = dict(item)
        original = detected["subject"]
        if original in subject_map:
            detected["subject"] = subject_map[original]
            if original != detected["subject"]:
                detected["warning"] = (detected["warning"] + f" Subject remapped from sub-{original}.").strip()
        destination_fields = dict(detected)
        if detected.get("target_extension"):
            destination_fields["extension"] = detected["target_extension"]
        if evidence_by_path is not None and detected["modality"] == "sourcedata/vendor":
            from nim_studio.services.dataset_intelligence import preserved_source_path
            proposed = preserved_source_path(output_root, detected["source_path"], roots)
        else:
            proposed = detector.build_transformer_proposed_path(output_root, destination_fields)
        rows.append([
            "yes" if detected["status"] != "excluded" else "no",
            str(detected["confidence"]), detected["status"], detected["warning"],
            str(detected["source_path"]), detected["modality"], detected["subject"],
            detected["session"], detected["task"], detected["run"], detected["suffix"],
            detected["extension"], proposed.name, str(proposed),
            "yes" if proposed.exists() else "no", detected.get("detection_rule", ""),
        ])
        if i % 64 == 0 or i == len(detected_rows):
            report("Building BIDS mapping…", i, len(detected_rows))
    return rows, errors


def lexical_relative(path, root):
    """Display-only relative path; transfer safety still uses resolved paths."""
    try:
        return Path(path).relative_to(Path(root))
    except (ValueError, TypeError):
        return None


def architecture_data(rows, roots, output):
    """Keep every mapping, including repeated target paths and excluded files."""
    source_entries, target_entries = [], []
    unknown, review, deferred, collisions = set(), set(), set(), set()
    targets = {}
    included = 0
    for i, row in enumerate(rows):
        if row[4]:
            for n, root in enumerate(roots, 1):
                rel = lexical_relative(row[4], root)
                if rel is not None:
                    source_entries.append((f"source-{n}/" + rel.as_posix(), i))
                    break
            else:
                source_entries.append(("Unmatched source/" + Path(row[4]).name, i))
        if "conversion deferred" in row[15].lower():
            deferred.add(i)
        if row[0].strip().lower() != "yes":
            continue
        included += 1
        modality, subject, suffix = (row[c].strip().lower() for c in (5, 6, 10))
        if modality in UNKNOWN or suffix in UNKNOWN or (modality not in ROOT_LEVEL and subject in UNKNOWN):
            unknown.add(i)
        if row[2].strip().lower() != "ok":
            review.add(i)
        if row[13] and output:
            rel = lexical_relative(row[13], output)
            if rel is not None and (i not in deferred or "planned target" in row[15].lower()):
                target_entries.append((rel.as_posix(), i))
                targets.setdefault(lexical_key(row[13]), []).append(i)
    for group in targets.values():
        if len(group) > 1:
            collisions.update(group)
    return {
        "source": source_entries, "target": target_entries, "unknown": unknown,
        "review": review, "deferred": deferred, "collisions": collisions,
        "included": included, "unique_targets": len(targets),
        "collision_groups": sum(len(g) > 1 for g in targets.values()),
    }


def legacy_entity(path, entity):
    """Explicit legacy token only: sub_01/ses_1; reject conflicting candidates."""
    text = str(path).replace("\\", "/")
    values = re.findall(rf"(?:^|[/_]){entity}_([A-Za-z0-9]+)(?=[_/\.]|$)", text, re.I)
    unique = set(values)
    return values[0] if len(unique) == 1 else ""
