"""Pure study-design rules; expected acquisitions are never synthetic recordings."""
import re
from itertools import product
from .plan import bids_labels, RAW_TYPES
from nim_studio.standards.bids_registry import BIDS_DEFAULT_SUFFIX

def labels(text):
    return [v.strip() for v in re.split(r"[,;\n]+", text) if v.strip()]

def participant_labels(text, count, digits, imported=()):
    if text.strip():
        return bids_labels(labels(text), "sub")
    if imported:
        return bids_labels(imported, "sub")
    return [f"sub-{n:0{digits}d}" for n in range(1, count+1)]

def generated_subjects(prefix, count, digits, imported=()):
    if imported:
        return bids_labels(imported, "sub")
    prefix = prefix.strip().removeprefix("sub-")
    if prefix and not re.fullmatch(r"[a-zA-Z0-9]+", prefix):
        raise ValueError("Subject ID prefix must contain letters and numbers only.")
    return [f"sub-{prefix}{n:0{digits}d}" for n in range(1, count+1)]

def coverage_enabled(overrides, cohort, subject, session, modality):
    for key in ((cohort, subject, session, modality), (cohort, subject, session, "*"),
                (cohort, "*", session, modality), (cohort, "*", session, "*")):
        if key in overrides:
            return overrides[key]
    return True

def filename_patterns(subject, session, modality, config):
    """Illustrative acquisition names only, not a schema validator."""
    suffix=BIDS_DEFAULT_SUFFIX.get(modality,modality)
    # No generic extension invented for electrophysiology/microscopy etc.
    ext=".nii.gz" if modality in {"anat","func","dwi","fmap","perf","mrs","pet"} else ".<format>"
    tasks=labels(config.get("task","")) or [""]
    acqs=labels(config.get("acq","")) or [""]
    extra=config.get("extra_entities","").strip()
    runs=int(config.get("runs",1))
    # Restrict size of inline illustration; full design retained in notes.
    result=[]
    for task,acq,run in product(tasks,acqs,range(1,runs+1)):
        parts=[subject]+([session] if session else [])
        if task: parts.append("task-"+task)
        if acq: parts.append("acq-"+acq)
        if runs>1: parts.append(f"run-{run:0{int(config.get('run_digits',2))}d}")
        if extra: parts.extend(extra.split())
        parts.append(suffix)
        result.append("_".join(parts)+ext)
        if len(result)>=3: break
    return result, len(tasks)*len(acqs)*runs
