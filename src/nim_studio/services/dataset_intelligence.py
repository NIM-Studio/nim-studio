"""Read-only, bounded inspection and reusable source-pattern mapping.

Folder names and header evidence are separate from target BIDS compatibility.
This service does not transform recordings, transmit data, or validate datasets.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
import re
import struct
import zlib
from collections import defaultdict
from dataclasses import dataclass, replace
from pathlib import Path

HEADER_LIMIT = 16384
FAMILIES = {
    "eeg": {"eeg", "electroencephalography"},
    "eye": {"eye", "eyetrack", "eyetracking", "eye_tracking", "eye-tracking", "eyelink", "gaze"},
    "beh": {"bhv", "beh", "behavior", "behaviour", "behavioral", "behavioural", "psychopy", "presentation"},
    "anat": {"anat", "anatomical", "structural"},
    "func": {"func", "fmri", "functional"},
    "dwi": {"dwi", "dti", "diffusion"},
    "pet": {"pet"}, "meg": {"meg"}, "ieeg": {"ieeg", "ecog"},
    "mrs": {"mrs", "spectroscopy"}, "nirs": {"nirs", "fnirs"},
    "emg": {"emg"}, "motion": {"motion"}, "physio": {"physio", "physiology"},
    "clinical": {"clinical", "phenotype", "questionnaires", "demographics"},
}
ALIASES = {alias: family for family, aliases in FAMILIES.items() for alias in aliases}
DERIVED = {"derivatives", "derivative", "processed", "preprocessed", "analysis", "results", "epochs", "evoked"}
EEG_EXT = {".edf", ".bdf", ".vhdr", ".vmrk", ".eeg", ".set", ".fdt"}
TABLE_EXT = {".csv", ".tsv", ".tsv.gz", ".txt"}
ENTITIES = {"subject": 6, "session": 7, "task": 8, "run": 9}


@dataclass(frozen=True)
class SourceEvidence:
    root_number: int
    relative: str
    family: str
    pattern: str
    extension: str
    format: str
    role: str
    header: str
    fingerprint: str
    layer: str
    suggestion: str

    @property
    def group_key(self):
        return (self.root_number, self.family, self.pattern, self.extension,
                self.format, self.role, self.fingerprint, self.layer)


def relative_source(path, roots):
    path = Path(path)
    for n, root in enumerate(roots, 1):
        try:
            return n, path.relative_to(Path(root))
        except ValueError:
            continue
    return 0, Path(path.name)


def preserved_source_path(output, source, roots):
    """Keep the original hierarchy and filenames, including linked recordings."""
    number, relative = relative_source(source, roots)
    if not number or ".." in relative.parts:
        raise ValueError("Source is not inside one of the selected roots.")
    if Path(output) == Path(roots[number-1]) and relative.parts[0] in {"sourcedata", "derivatives"}:
        return Path(source)
    return Path(output) / "sourcedata" / f"source-{number}" / relative


def normalized_pattern(relative):
    """A display/grouping template; never use generalized tokens as confirmed IDs."""
    text = str(relative).replace("\\", "/")
    for entity, alias in (("sub", "subject"), ("ses", "session"), ("run", "run")):
        text = re.sub(rf"(?i)(?<![A-Za-z0-9]){entity}[-_]([A-Za-z0-9]+)(?=[_./-]|$)",
                      lambda m: entity + "-{" + alias + "}", text)
    text = re.sub(r"(?i)(?<!\d)20\d{2}[_-](?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[_-]\d{1,2}[_-]\d{3,6}(?!\d)", "{timestamp}", text)
    text = re.sub(r"(?<!\d)20\d{2}[-_]\d{2}[-_]\d{2}(?!\d)", "{date}", text)
    # Preserve condition/task text; generalize isolated numeric fields only.
    text = re.sub(r"(?<![A-Za-z0-9{])\d+(?![A-Za-z0-9}])", "{n}", text)
    return text


def _digest(values):
    return hashlib.sha256("\x1f".join(values).encode("utf-8")).hexdigest()[:16]


def bounded_header(path, extension):
    """Read at most HEADER_LIMIT decompressed bytes, never load a signal array."""
    path = Path(path)
    try:
        opener = gzip.open if extension in {".nii.gz", ".tsv.gz"} else open
        with opener(path, "rb") as stream:
            return stream.read(HEADER_LIMIT), True
    except (OSError, EOFError, ValueError, zlib.error):
        return b"", False


def header_evidence(path, extension):
    buf, readable = bounded_header(path, extension)
    ext = extension.lower()
    if not readable:
        return "Unavailable", "unverified", "Header unavailable", "", ""
    if not buf:
        return "Empty", "unverified", "Empty file", "", ""
    if len(buf) >= 132 and buf[128:132] == b"DICM":
        return "DICOM", "recording candidate", "DICOM preamble", "dicom", ""
    if ext in {".nii", ".nii.gz"} and len(buf) >= 348:
        for endian in ("<", ">"):
            if struct.unpack_from(endian+"i", buf)[0] == 348 and buf[344:348] in {b"n+1\x00", b"ni1\x00"}:
                dims = struct.unpack_from(endian+"8h", buf, 40)
                if 1 <= dims[0] <= 7:
                    shape = tuple(dims[1:dims[0]+1])
                    return "NIfTI-1", "image candidate", f"NIfTI header; shape {shape}", str(shape), ""
    if ext == ".fif" and len(buf) >= 16:
        kind, dtype, size, _ = struct.unpack_from(">iiii", buf)
        if kind == 100 and dtype == 31 and size == 20:
            return "FIFF", "recording or derived object", "FIFF container header; channel types not yet verified", "fiff", ""
    if ext in {".edf", ".bdf"} and len(buf) >= 256:
        if buf[:8] == b"0       " or buf[:8] == b"\xffBIOSEMI":
            try:
                signals = int(buf[252:256].decode("ascii").strip())
                if signals > 0:
                    labels = [buf[256+i*16:256+(i+1)*16].decode("ascii",errors="ignore").strip().upper()
                              for i in range(min(signals, max(0,(len(buf)-256)//16), 256))]
                    eeg_labels = {"FP1","FP2","FPZ","FZ","CZ","PZ","OZ","C3","C4","F3","F4","P3","P4","O1","O2"}
                    # Multiple standard scalp electrodes or an explicit EEG channel prefix.
                    hinted = "eeg" if any(label.startswith("EEG ") for label in labels) or len(set(labels)&eeg_labels)>=2 else ""
                    return ext[1:].upper(), "recording candidate", f"Recording header; {signals} signals" + ("; EEG channel labels" if hinted else ""), str(signals), hinted
            except (UnicodeError, ValueError):
                pass
    if ext == ".vhdr" and b"Brain Vision Data Exchange Header File" in buf[:200]:
        return "BrainVision header", "recording companion", "BrainVision header signature", "brainvision", ""
    if ext == ".vmrk" and b"Brain Vision Data Exchange Marker File" in buf[:200]:
        return "BrainVision markers", "recording companion", "BrainVision marker signature", "brainvision", ""
    if ext == ".asc":
        upper = buf.upper()
        if b"EYELINK" in upper or (b"SAMPLES" in upper and b"START" in upper):
            return "EyeLink ASCII candidate", "eye-tracking export", "EyeLink / sample markers", "eye-ascii", "eye"
    if ext == ".json" or ext == ".json.txt":
        try:
            # Truncated JSON is NOT treated as a valid header.
            obj = json.loads(buf)
            if isinstance(obj, dict):
                keys = sorted(str(k).lower() for k in obj)
                recognized = [k for k in ("samplingfrequency", "taskname", "physiotype", "recordedeye", "manufacturer", "columns") if k in keys]
                return "JSON", "metadata", ("Recognized keys: " + ", ".join(recognized)) if recognized else "JSON object", _digest(keys), "eye" if obj.get("PhysioType") == "eyetrack" else ""
        except (ValueError, UnicodeError, RecursionError):
            pass
    if ext in TABLE_EXT:
        try:
            lines = buf.decode("utf-8-sig").splitlines()
            first = next((line for line in lines if line.strip() and not line.startswith("#")), "")
            delimiter = "\t" if ext.startswith(".tsv") else ";" if first.count(";") > first.count(",") else ","
            if delimiter in first and len(first) <= 8192:
                cols = next(csv.reader([first], delimiter=delimiter))
                # Never retain data rows or print arbitrary header values. Hash
                # column names for grouping, surface only known semantic markers.
                names = {re.sub(r"[^a-z0-9]", "", col.strip().lower()) for col in cols}
                flags = []
                for key in ("onset", "duration", "trialtype", "trial", "response", "reactiontime",
                            "accuracy", "timestamp", "gaze", "gazex", "gazey", "pupil", "pupilsize", "x", "y", "z",
                            "name", "type", "units", "samplingfrequency", "status"):
                    if key in names:
                        flags.append(key)
                if names & {"gazex", "gazey", "gaze", "pupil", "pupilsize"}:
                    role, family = "gaze/pupil table", "eye"
                elif {"onset", "duration"} <= names:
                    role, family = "event table candidate", ""
                elif {"name","type","units"} <= names:
                    role, family = "channel table candidate", ""
                elif {"name","x","y","z"} <= names:
                    role, family = "electrode table candidate", ""
                elif names & {"trialtype", "trial", "response", "reactiontime", "accuracy"}:
                    role, family = "behavioural table candidate", "beh"
                else:
                    role, family = "tabular export", ""
                detail = f"{len(cols)} columns; " + (", ".join(flags) if flags else "semantics unconfirmed")
                return "Delimited table", role, detail, _digest([delimiter]+[c.strip().lower() for c in cols]), family
        except (UnicodeError, csv.Error, StopIteration, ValueError):
            pass
    known = {".fif":"FIFF", ".edf":"EDF", ".bdf":"BDF", ".vhdr":"BrainVision",
             ".vmrk":"BrainVision", ".eeg":"EEG companion", ".set":"EEGLAB", ".fdt":"EEGLAB companion",
             ".nii":"NIfTI", ".nii.gz":"NIfTI", ".asc":"ASCII", ".dcm":"DICOM", ".ima":"DICOM",
             ".json":"JSON", ".xlsx":"Spreadsheet", ".csv":"CSV", ".tsv":"TSV", ".tsv.gz":"TSV"}
    return known.get(ext, ext or "No extension"), "unverified", "Extension only; content not confirmed", "", ""


def identify_source(path, roots, extension):
    n, relative = relative_source(path, roots)
    directories = [p.lower() for p in relative.parts[:-1]]
    if n:
        directories.insert(0, Path(roots[n-1]).name.lower())
    families = {ALIASES[p] for p in directories if p in ALIASES}
    fmt, role, header, fingerprint, hinted = header_evidence(path, extension)
    # Eye/beh paths can be nested inside a multimodal EEG acquisition. They
    # are distinct families; real conflicting evidence stays visible.
    nearest = next((ALIASES[p] for p in reversed(directories) if p in ALIASES), "")
    family = nearest or hinted or "unclassified"
    if hinted == "eye" and nearest in {"eeg","meg","ieeg","func","beh"} and re.search(r"_physio\.(?:tsv\.gz|json)$",path.name,re.I):
        # A BIDS physiological stream can be hosted inside a neural datatype.
        family = "eye"
        header += "; explicit physiological recording in host datatype"
    elif hinted and nearest and hinted != nearest:
        header += f"; header suggests {hinted}, folder suggests {nearest}"
        role = "conflicting evidence"
    elif len(families) > 1:
        header += "; nested modality folders"
    layer = "derived candidate" if (DERIVED.intersection(directories) or any(
        re.fullmatch(r"[0-9]+[_-](?:processed|preprocessed|derivatives|analysis|results|epochs|evoked)", part)
        for part in directories)) else "unconfirmed raw/derived"
    if layer == "derived candidate":
        suggestion = "Review as derivative or retain original"
    elif family == "eye":
        suggestion = "Physio + JSON; confirm recording link and convert if needed"
    elif family == "beh":
        suggestion = "beh/ or recording-linked events; confirm context"
    elif family == "eeg":
        suggestion = "EEG recording, companions, events or derived data"
    elif family == "clinical":
        suggestion = "Study-level phenotype or retain original"
    elif family == "unclassified":
        suggestion = "Inspect representative evidence"
    else:
        suggestion = f"Review {family} target against BIDS"
    return SourceEvidence(n, relative.as_posix(), family, normalized_pattern(relative.as_posix()),
                          extension, fmt, role, header, fingerprint, layer, suggestion)



def inspect_representative(path, evidence):
    """Optional format-reader evidence for a representative, never infer every file."""
    detail = ""
    if evidence.format == "DICOM":
        try:
            import pydicom
            ds = pydicom.dcmread(str(path), stop_before_pixels=True,
                                specific_tags=["Modality", "Rows", "Columns"])
            mod = str(getattr(ds, "Modality", ""))
            if mod in {"MR", "PT", "CT", "NM", "OT", "US"}:
                detail = "DICOM Modality=" + mod
            if hasattr(ds, "Rows") and hasattr(ds, "Columns"):
                detail += f"; matrix {int(ds.Rows)} x {int(ds.Columns)}"
        except Exception:
            pass
    elif evidence.format == "FIFF":
        try:
            import mne
            info = mne.io.read_info(str(path), verbose="ERROR")
            types = sorted({mne.channel_type(info, i) for i in range(len(info["chs"]))})
            detail = f"{len(info['chs'])} channels; {float(info['sfreq']):g} Hz; " + ", ".join(types)
        except Exception:
            pass
    if detail:
        return replace(evidence, header=evidence.header + "; representative reader: " + detail)
    return evidence

def enhance_detection(detected, evidence):
    """Conservative candidate routing; no converter or classifier certification."""
    r = dict(detected)
    family, ext = evidence.family, r["extension"]
    if r["modality"] in {"dataset", "metadata"} or r["status"] == "excluded":
        return r
    warning = ""
    if evidence.layer == "derived candidate" and family in {"eeg", "beh", "eye"}:
        r.update(modality="unknown", suffix="unknown")
        warning = "Derived-data folder; do not map as raw BIDS automatically."
    elif family == "eye":
        # The host datatype and synchronized recording are not inferable from
        # an eye folder or ASC/EDF extension. Do not invent an eye/ BIDS folder.
        r.update(modality="unknown", suffix="unknown")
        warning = "Eye-tracking family identified; confirm host recording and physio conversion."
    elif family == "beh" and r["modality"] in {"unknown", "beh", "func"}:
        r.update(modality="beh", suffix="beh")
        warning = "Behavioural family identified; confirm standalone behaviour versus linked events."
        if ext not in {".tsv", ".json"}:
            warning += " Conversion deferred: source format is not a BIDS behavioural table."
            r["detection_rule"] = "conversion deferred; behavioural folder/header evidence"
    elif family == "eeg" and evidence.role == "event table candidate" and r["modality"] in {"unknown", "eeg", "func"}:
        r.update(modality="eeg", suffix="events")
        warning = "Event-table header in EEG source; confirm task/run synchronization and time reference."
        if ext not in {".tsv", ".json"}:
            warning += " Conversion deferred: source event table needs TSV conversion."
            r["detection_rule"] = "conversion deferred; event-table header evidence"
    elif family == "eeg" and ext in EEG_EXT | {".fif"} and r["modality"] == "unknown":
        r.update(modality="eeg", suffix="eeg")
        warning = "EEG folder and recording-format candidate; verify recording, task and raw/derived status."
    elif evidence.role == "conflicting evidence":
        warning = "Source folder and header evidence conflict; inspect representative."
    if warning:
        r["status"] = "review"
        r["confidence"] = min(int(r.get("confidence", 50)), 80)
        r["warning"] = (r.get("warning", "") + " " + warning).strip()
        if "conversion deferred" not in r.get("detection_rule", "").lower():
            r["detection_rule"] = "source-pattern evidence; candidate requires review"
    return r


def group_inventory(rows, roots, evidence_by_path):
    """Each input row belongs to exactly one review group; never lose a path."""
    buckets = defaultdict(list)
    evidence_for = {}
    for i, row in enumerate(rows):
        source = row[4]
        evidence = evidence_by_path.get(source)
        if evidence is None:
            number, relative = relative_source(source, roots)
            evidence = SourceEvidence(number, relative.as_posix(), "unclassified",
                normalized_pattern(relative.as_posix()), row[11], row[11] or "Unknown",
                "unverified", "Header not inspected (imported mapping)", "",
                "unconfirmed raw/derived", "Review imported mapping")
        key = evidence.group_key
        buckets[key].append(i)
        if key not in evidence_for or 'representative reader:' in evidence.header:
            evidence_for[key] = evidence
    return [(evidence_for[key], indices) for key, indices in sorted(buckets.items())]


def group_rule_preview(rows, indices, roots, output, build_path, *, route="keep",
                       task="", capture="", recording=""):
    """Build a complete, non-mutating proposal. Capture must match every basename."""
    if task and not re.fullmatch(r"[A-Za-z0-9]+", task):
        raise ValueError("Task must be an alphanumeric BIDS label.")
    if recording and not re.fullmatch(r"[A-Za-z0-9]+", recording):
        raise ValueError("Recording label must be alphanumeric, for example eye1.")
    if route.endswith("-physio") and not recording:
        raise ValueError("Eye-tracking physiology requires a recording label, for example eye1.")
    regex = re.compile(capture) if capture else None
    if regex and (not regex.groupindex or set(regex.groupindex) - set(ENTITIES)):
        raise ValueError("Use named captures subject, session, task or run.")
    prepared = {}
    target_options = {"anat-T1w": ("anat", "T1w"), "anat-T2w": ("anat", "T2w"),
                      "anat-FLAIR": ("anat", "FLAIR"), "func-bold": ("func", "bold"),
                      "dwi": ("dwi", "dwi"), "beh": ("beh", "beh"), "eeg-events": ("eeg", "events"),
                      "func-events": ("func", "events"), "eeg": ("eeg", "eeg"),
                      "eeg-physio": ("eeg", "physio"), "func-physio": ("func", "physio"),
                      "beh-physio": ("beh", "physio")}
    for i in indices:
        row = list(rows[i])
        if regex:
            match = regex.fullmatch(Path(row[4]).name)
            if not match:
                raise ValueError(f"Pattern does not match every filename: {Path(row[4]).name}")
            for name, value in match.groupdict().items():
                if not value or not re.fullmatch(r"[A-Za-z0-9]+", value):
                    raise ValueError(f"Invalid captured {name}: use alphanumeric values.")
                row[ENTITIES[name]] = value
        if task:
            row[8] = task
        if route == "source":
            row[5], row[10], row[0] = "sourcedata/vendor", "vendor", "yes"
            target = preserved_source_path(output, row[4], roots)
            row[15] = "user group rule: preserve original hierarchy"
        else:
            if route in target_options:
                row[5], row[10] = target_options[route]
                row[0] = "yes"
                row[15] = "user group rule: " + route
                allowed_ext = ({".tsv.gz", ".json"} if route.endswith("-physio")
                               else EEG_EXT | {".json"} if route == "eeg"
                               else {".nii", ".nii.gz", ".json", ".bval", ".bvec"} if route == "dwi"
                               else {".nii", ".nii.gz", ".json"} if route.startswith("anat-") or route == "func-bold"
                               else {".tsv", ".json"})
                if row[11].lower() not in allowed_ext:
                    row[15] += "; conversion deferred"
            detected = dict(zip(("modality", "subject", "session", "task", "run", "suffix", "extension"), row[5:12]))
            detected["source_path"] = Path(row[4])
            if row[10] == "physio":
                previous = re.search(r"_recording-([A-Za-z0-9]+)_physio", row[12])
                detected["recording"] = recording or (previous.group(1) if previous else "")
            if row[10] == "epi":
                direction = re.search(r"_dir-([A-Za-z0-9]+)(?=_)", row[12])
                if direction:
                    detected["direction"] = direction.group(1)
            if "conversion deferred" in row[15].lower():
                from nim_studio.services.automatic_proposal import plan_extension
                projected = plan_extension(row[11], row[5], row[10])
                if projected != row[11]:
                    detected["extension"] = projected
                    if "planned target" not in row[15].lower():
                        row[15] += "; planned target"
            target = build_path(Path(output), detected)
        row[12:15] = [target.name, str(target), "not checked"]
        row[2] = "review"
        row[3] = (row[3] + " Group rule applied; review target and companion links.").strip()
        prepared[i] = row
    return prepared


def route_blocker(row):
    """Conservative format checks, in addition to the original transfer guards."""
    if row[0].strip().lower() != "yes":
        return ""
    modality, subject, _, task, run, suffix, ext = [v.strip() for v in row[5:12]]
    if modality == "sourcedata/vendor":
        return ""
    if modality in {"", "unknown", "eyetrack"} or suffix in {"", "unknown"}:
        return "Resolve the BIDS datatype and suffix (eye tracking needs recording context)."
    if "conversion deferred" in row[15].lower():
        return "Format conversion required."
    if ext and row[13] and not Path(row[13]).name.lower().endswith(ext.lower()):
        return "Target extension differs from source; real conversion is required."
    if modality not in {"dataset", "metadata", "phenotype"} and subject in {"", "unknown"}:
        return "Participant identity unresolved."
    if modality in {"beh", "eeg", "func"} and suffix in {"beh", "eeg", "events", "bold", "physio"} and not task:
        return "Task label required."
    if suffix == "epi" and not re.search(r"_dir-[A-Za-z0-9]+(?=_)", row[12]):
        return "Phase-encoding direction label required."
    if run and not run.isdigit():
        return "Run must be a numeric index."
    if suffix in {"beh", "events", "channels", "electrodes"} and ext.lower() not in {".tsv", ".json"}:
        return "Tabular format needs conversion to a BIDS-compatible TSV/JSON."
    if suffix == "physio" and ext.lower() not in {".tsv.gz", ".json"}:
        return "Physiological recordings require TSV.GZ and companion JSON."
    if suffix == "physio" and "-physio" in row[15] and not re.search(r"_recording-[A-Za-z0-9]+_physio", row[12]):
        return "Eye-tracking physiology requires a confirmed recording label."
    if modality == "eeg" and suffix == "eeg" and ext.lower() not in EEG_EXT | {".json"}:
        return "Not an accepted raw EEG recording format; conversion or sourcedata routing required."
    return ""
