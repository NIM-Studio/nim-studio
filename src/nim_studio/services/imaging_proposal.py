"""Conservative NIfTI naming candidates from relative paths and bounded headers.

A shape alone cannot identify contrast, sequence, or acquisition protocol.
These rules never read the tutorial's reference answers or modify source data.
"""
import re
from collections import defaultdict
from pathlib import Path

IMAGE_EXTENSIONS = {".nii", ".nii.gz"}
GRADIENT_EXTENSIONS = {".bval", ".bvec"}
ANAT_TOKENS = {
    "t1": "T1w", "t1w": "T1w", "mprage": "T1w", "spgr": "T1w",
    "t2": "T2w", "t2w": "T2w", "flair": "FLAIR", "pdw": "PDw",
}
FUNC_TOKENS = {"fmri", "rfmri", "rsfmri", "bold"}
DWI_TOKENS = {"dwi", "dti", "diffusion"}
DIRECTIONS = {"ap", "pa", "lr", "rl", "si", "is"}


def tokens(relative):
    return set(re.findall(r"[a-z0-9]+", str(relative).lower()))


def direction_candidate(relative):
    explicit = re.findall(r"(?:^|[/_])dir[-_]([A-Za-z0-9]+)(?=[_/.-]|$)", str(relative), re.I)
    if explicit:
        return explicit[0] if len(set(v.casefold() for v in explicit)) == 1 else ""
    # Only use directional filename tokens in a verified field-map context.
    name = Path(relative).name.lower()
    found = tokens(name) & DIRECTIONS
    return next(iter(found)).upper() if len(found) == 1 else ""


def session_candidate(relative):
    # Common visit labels, NOT an assumption that V1 = baseline or FollowUp = 12 months.
    # Preserve the specific visit number/time where one is present.
    aliases = {"bl": "BL", "baseline": "BL", "first": "BL", "followup": "FU", "fu": "FU"}
    labels = set()
    for token in tokens(relative):
        if token in aliases:
            labels.add(aliases[token])
        elif re.fullmatch(r"(?:month|m)\d+", token):
            labels.add("M" + str(int(re.search(r"\d+", token).group())))
        elif re.fullmatch(r"(?:visit|v)\d+", token):
            labels.add("V" + str(int(re.search(r"\d+", token).group())))
    return (next(iter(labels)), False) if len(labels) == 1 else ("", len(labels) > 1)


def imaging_candidate(row, ev, add_reason):
    ext = row["extension"]
    if ext not in IMAGE_EXTENSIONS | {".json"} | GRADIENT_EXTENSIONS:
        return
    if row["modality"] in {"dataset", "sourcedata/vendor"} or (ext == ".json" and ev.family in {"eeg", "meg", "ieeg", "eye", "beh", "clinical", "physio"}):
        return
    all_tokens = tokens(ev.relative)
    reverse = bool(re.search(r"(?:^|[/_-])(?:reverse[_-]?pe|revpe|blipup|blipdown)(?=[/_.-]|$)", ev.relative, re.I))
    anatomical = {ANAT_TOKENS[t] for t in all_tokens if t in ANAT_TOKENS}
    candidates = set()
    if reverse or ("fmap" in all_tokens and "epi" in all_tokens):
        candidates.add(("fmap", "epi"))
    elif all_tokens & DWI_TOKENS or ext in GRADIENT_EXTENSIONS:
        candidates.add(("dwi", "dwi"))
    if anatomical:
        candidates.update(("anat", suffix) for suffix in anatomical)
    if (all_tokens & FUNC_TOKENS or ev.family == "func") and not reverse:
        candidates.add(("func", "bold"))
    # Explicit non-BOLD suffixes take precedence over a generic functional folder.
    if row["modality"] == "func" and row["suffix"] in {"sbref", "cbv"}:
        candidates.discard(("func", "bold"))
        candidates.add(("func", row["suffix"]))
    if not candidates:
        return
    if len(candidates) != 1:
        row.update(modality="unknown", suffix="unknown")
        add_reason(row, "Conflicting imaging sequence patterns; inspect protocol metadata.")
        return
    modality, suffix = next(iter(candidates))
    if ext in IMAGE_EXTENSIONS:
        if ev.format != "NIfTI-1":
            # Never elevate an unverified imaging extension into a high-confidence classification.
            add_reason(row, "Imaging filename pattern found, but NIfTI header is not verified.")
            return
        shape = [int(n) for n in re.findall(r"\d+", ev.fingerprint)]
        multi = len(shape) > 3 and shape[3] > 1
        if (modality == "anat" and multi) or (suffix in {"bold", "dwi"} and not multi):
            row.update(modality="unknown", suffix="unknown")
            add_reason(row, "NIfTI dimensions conflict with proposed imaging sequence.")
            return
    already_explicit = row["status"] == "ok" and (row["modality"], row["suffix"]) == (modality, suffix)
    row.update(modality=modality, suffix=suffix)
    row["warning"] = row.get("warning", "").replace("Low confidence. Please verify manually.", "").strip()
    row["confidence"] = max(int(row["confidence"]), 80)
    if "backup" in {p.lower() for p in Path(ev.relative).parts[:-1]}:
        row.update(modality="sourcedata/vendor", suffix="vendor")
        add_reason(row, "Backup folder: preserve the original copy separately; review potential duplicates.")
        return
    if suffix == "epi":
        row["direction"] = direction_candidate(ev.relative)
        add_reason(row, "Reverse phase-encoding candidate; verify direction, IntendedFor, and acquisition metadata.")
    elif not already_explicit:
        add_reason(row, f"Automatic {modality}/{suffix} candidate from source sequence tokens"
                   + (" and NIfTI dimensions." if ext in IMAGE_EXTENSIONS else "; verify acquisition companion."),
                   "imaging pattern")


def match_detached_gradients(rows, evidence, cancelled):
    """Propose detached gradients only for a unique DWI acquisition with no same-type companion."""
    from nim_studio.services.transformer_scan import check_cancelled
    from nim_studio.services.automatic_proposal import add_reason, stem_key
    anchors = defaultdict(list)
    attached = defaultdict(set)
    for row in rows:
        check_cancelled(cancelled)
        if row["status"] == "excluded" or row["modality"] != "dwi":
            continue
        ev = evidence.get(str(row["source_path"]))
        if ev is None or row["subject"] in {"", "unknown"}:
            continue
        key = (ev.root_number, row["subject"].casefold())
        if row["extension"] in IMAGE_EXTENSIONS:
            anchors[key].append(row)
        elif row["extension"] in GRADIENT_EXTENSIONS:
            attached[stem_key(row["source_path"], row["extension"])].add(row["extension"])
    proposed = defaultdict(list)
    for row in rows:
        check_cancelled(cancelled)
        if row["extension"] not in GRADIENT_EXTENSIONS or row["modality"] != "dwi" or row["status"] == "excluded":
            continue
        ev = evidence.get(str(row["source_path"]))
        if ev is None or row["subject"] in {"", "unknown"}:
            continue
        options = [a for a in anchors[(ev.root_number, row["subject"].casefold())]
                   if not row["session"] or row["session"] == a["session"]]
        own_key = stem_key(row["source_path"], row["extension"])
        if any(stem_key(a["source_path"], a["extension"]) == own_key for a in options):
            continue  # Normal companion grouping handles it.
        if len(options) == 1:
            anchor = options[0]
            key = stem_key(anchor["source_path"], anchor["extension"])
            if row["extension"] not in attached[key]:
                proposed[(key, row["extension"])].append((row, anchor))
    for candidates in proposed.values():
        if len(candidates) == 1:
            row, anchor = candidates[0]
            row.update(subject=anchor["subject"], session=anchor["session"], task=anchor["task"], run=anchor["run"])
            add_reason(row, "Detached diffusion gradient: one matching participant/acquisition candidate; verify gradient count, orientation and association.",
                       "detached gradient candidate")
