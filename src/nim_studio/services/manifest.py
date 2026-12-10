"""Read-only observed inventory and editable NIM manifest; no pipeline execution."""
import ast
import csv
import io
import re
from pathlib import Path
from nim_studio.services.assessment import DATATYPES, entities, walk_files

COLUMNS = ("participant_id", "visit_id", "session_id", "expected_datatypes",
           "observed_datatypes", "reviewed")
NIPOPPY_COLUMNS = ("participant_id", "visit_id", "session_id", "datatype")
LABEL = re.compile(r"[A-Za-z0-9]+")
TYPES = DATATYPES | {"micr"}

def nipoppy_study_root(path):
    """Recognize the published default layout, not arbitrary/custom layouts."""
    path = Path(path).expanduser().absolute()
    candidates = (path, path.parent) if path.name == "bids" else (path,)
    for study in candidates:
        if (study / "bids").is_dir() and (study / "global_config.json").is_file():
            if path == study or path == study / "bids":
                return study
    return None

def resolve_metadata_root(path):
    path = Path(path).expanduser()
    study = nipoppy_study_root(path)
    return study / "bids" if study else path

def default_manifest_destination(root, nipoppy, study=None):
    """Prefer the standard study path without proposing replacement of existing files."""
    if nipoppy and study:
        folder = Path(study)
    elif root:
        folder = Path(root).absolute().parent
    else:
        folder = Path.cwd()
    name = "manifest.tsv" if nipoppy else "nim_manifest.tsv"
    target = folder / name
    if target.exists() or target.is_symlink():
        stem = target.stem + ".nim-review"
        target = folder / (stem + ".tsv")
        count = 2
        while target.exists() or target.is_symlink():
            target = folder / (stem + "-" + str(count) + ".tsv")
            count += 1
    return target

def observed_rows(paths):
    groups = {}
    for relative in paths:
        relative = str(relative).replace("\\", "/")
        found = entities(relative)
        if not found:
            continue
        sub, ses, datatype = found
        if relative.lower().endswith((".tsv", ".tsv.gz")) and not any(
            marker in relative.rsplit("/", 1)[-1] for marker in ("_beh.", "_physio.", "_stim.", "_motion.")
        ):
            continue
        groups.setdefault((sub, ses), set()).add(datatype)
    return [dict(zip(COLUMNS, (sub, ses, ses, "", repr(sorted(types)), "no")))
            for (sub, ses), types in sorted(groups.items())]

def scan_manifest(root):
    root = Path(root)
    if not root.is_dir():
        raise ValueError("Select an existing dataset directory.")
    errors = []
    rows = observed_rows(path.relative_to(root).as_posix() for path, _ in walk_files(root, errors))
    return rows, errors

def parse_types(value):
    if not value.strip():
        return None
    data = ast.literal_eval(value)
    if not isinstance(data, list) or not all(isinstance(x, str) and x in TYPES for x in data):
        raise ValueError("Use a list of supported BIDS datatypes, e.g. ['anat', 'func'].")
    return sorted(set(data))

def reconcile(imported, observed):
    """Match actual files by subject/session, not visit labels or imported claims."""
    by_key = {(r["participant_id"], r["session_id"]): r for r in observed}
    result = []
    matched = set()
    for row in imported:
        row = dict(row)
        key = (row["participant_id"], row["session_id"])
        actual = by_key.get(key, {}).get("observed_datatypes", "[]")
        if actual != row.get("observed_datatypes"):
            row["reviewed"] = "no"
        row["observed_datatypes"] = actual
        matched.add(key)
        result.append(row)
    result.extend(r for k, r in by_key.items() if k not in matched)
    return result

def load_manifest(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="," if str(path).lower().endswith(".csv") else "\t")
        headers = set(reader.fieldnames or [])
        if not {"participant_id", "session_id"}.issubset(headers):
            raise ValueError("Expected participant_id and session_id columns.")
        rows = []
        for raw in reader:
            row = {k: (raw.get(k) or "").strip() for k in COLUMNS}
            if "expected_datatypes" not in headers:
                value = (raw.get("datatype") or "").strip()
                row["expected_datatypes"] = value or ("[]" if "datatype" in headers and not row["session_id"] else "")
            for column, prefix in (("participant_id", "sub-"), ("session_id", "ses-")):
                if row[column].startswith(prefix):
                    row[column] = row[column][len(prefix):]
            row["observed_datatypes"] = "[]"
            row["reviewed"] = "no"
            rows.append(row)
        return rows

def validate_manifest(rows):
    errors, warnings = [], []
    visits, sessions = set(), set()
    if not rows:
        errors.append("No manifest rows.")
    for i, row in enumerate(rows, 1):
        p, v, s = (row[k].strip() for k in COLUMNS[:3])
        prefix = f"Row {i}: "
        if not LABEL.fullmatch(p) or not LABEL.fullmatch(v) or (s and not LABEL.fullmatch(s)):
            errors.append(prefix + "Participant and visit are required alphanumeric labels; session is optional only for non-imaging visits.")
        if (p, v) in visits:
            errors.append(prefix + "Duplicate participant/visit.")
        visits.add((p, v))
        if s and (p, s) in sessions:
            errors.append(prefix + "Duplicate participant/session.")
        if s:
            sessions.add((p, s))
        try:
            expected = parse_types(row["expected_datatypes"])
            actual = parse_types(row["observed_datatypes"]) or []
            if expected is None:
                errors.append(prefix + "Expected datatypes unknown; enter a list or [] for no expected data.")
            else:
                if bool(expected) != bool(s):
                    errors.append(prefix + "Nipoppy requires a session label for imaging visits and no session for non-imaging visits.")
                missing = set(expected) - set(actual)
                extra = set(actual) - set(expected)
                if missing:
                    warnings.append(prefix + "Expected but not observed: " + ", ".join(sorted(missing)))
                if extra:
                    errors.append(prefix + "Observed but not expected: " + ", ".join(sorted(extra)))
        except (ValueError, SyntaxError):
            errors.append(prefix + "Invalid datatype list.")
        if row["reviewed"].strip().lower() != "yes":
            errors.append(prefix + "Review not confirmed.")
    return errors, warnings

def serialize_manifest(rows, nipoppy=False):
    if nipoppy:
        errors, _ = validate_manifest(rows)
        if errors:
            raise ValueError("\n".join(errors))
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=NIPOPPY_COLUMNS if nipoppy else COLUMNS, lineterminator="\n", delimiter="\t")
    writer.writeheader()
    for r in rows:
        if nipoppy:
            writer.writerow({**{k: r[k].strip() for k in COLUMNS[:3]}, "datatype": repr(parse_types(r["expected_datatypes"])) if parse_types(r["expected_datatypes"]) else ""})
        else:
            writer.writerow({k: r[k] for k in COLUMNS})
    return stream.getvalue()
