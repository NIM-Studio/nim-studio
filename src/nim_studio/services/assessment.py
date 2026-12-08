"""Local, read-only assessment services shared by the NIM Studio modules.

No filesystem writes, network calls, invented validator results, or persistent state.
The local indicator set is explicitly a subset of the RDA maturity model.
"""
from __future__ import annotations

import ast
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

DATATYPES = frozenset("anat func dwi fmap perf pet eeg meg ieeg beh physio motion mrs nirs microscopy".split())
RECORD_EXTENSIONS = (".nii.gz", ".nii", ".edf", ".bdf", ".vhdr", ".set", ".fif", ".snirf", ".nwb", ".mgh", ".mgz", ".con", ".sqd", ".tsv.gz", ".tsv")
SUPPORT_DIRS = {"sourcedata", "derivatives", "code", "stimuli", "phenotype"}
PRIVATE_KEYS = {"patientname", "patientid", "patientbirthdate", "patientaddress",
                "institutionaddress", "referringphysicianname", "patienttelephone",
                "firstname", "lastname", "fullname", "dateofbirth", "email", "phone", "address"}
KEY_NORMALIZE = re.compile(r"[^a-z0-9]")
SCHEMA_VERSION = "1.0"
MAX_METADATA = 2 * 1024 * 1024
MAX_FINDINGS = 20000


def ratio(n, d):
    return {"numerator": n, "denominator": d, "percent": round(100 * n / d, 1) if d else None}


def read_json(path):
    if path.stat().st_size > MAX_METADATA:
        raise ValueError("metadata size limit")
    with path.open(encoding="utf-8-sig") as f:
        value = json.load(f)
    if not isinstance(value, dict):
        raise ValueError("not an object")
    return value


def walk_files(root, errors):
    """Do not follow symlinks, including symlinked files."""
    for base, dirs, files in os.walk(root, followlinks=False, onerror=lambda _: errors.append("unreadable directory")):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and not (Path(base) / d).is_symlink())
        for name in sorted(files):
            path = Path(base) / name
            if name.startswith(".") or path.is_symlink():
                continue
            try:
                info = path.stat()
                if path.is_file():
                    yield path, info
            except OSError:
                errors.append("unreadable file")


def finding(framework, rule, severity, location, message, action, source="NIM", affects=()):
    # A stable identifier remains private; reports can replace it with an alias.
    identity = f"{framework}|{rule}|{location}|{message if source == 'NIM' else ''}"
    return {"id": hashlib.sha256(identity.encode()).hexdigest()[:24], "framework": framework,
            "rule": rule, "severity": severity, "location": location,
            "message": message, "action": action, "source": source,
            "affects": list(affects)}


def entities(relative):
    parts = relative.split("/")
    if len(parts) < 3 or parts[0] in SUPPORT_DIRS:
        return None
    sub = parts[0]
    if not re.fullmatch(r"sub-[A-Za-z0-9]+", sub):
        return None
    ses = parts[1] if len(parts) > 3 and re.fullmatch(r"ses-[A-Za-z0-9]+", parts[1]) else ""
    index = 2 if ses else 1
    datatype = parts[index]
    if datatype not in DATATYPES:
        return None
    name = parts[-1]
    if not name.startswith(sub + "_") or (ses and not name.startswith(sub + "_" + ses + "_")):
        return None
    if not name.lower().endswith(RECORD_EXTENSIONS):
        return None
    # TSV is a recording only for these supported tabular datatypes/suffixes.
    if name.lower().endswith((".tsv", ".tsv.gz")) and not (
        datatype in {"beh", "motion", "physio"} or "_physio." in name or "_stim." in name
    ):
        return None
    return sub[4:], ses[4:] if ses else "", datatype


def manifest_keys(path):
    """Read confirmed Nipoppy expected availability, never infer expectations."""
    expected = set()
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        required = {"participant_id", "visit_id", "session_id", "datatype"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Manifest requires participant_id, visit_id, session_id, datatype.")
        for row in reader:
            sub, ses, visit = (row[k].strip() for k in ("participant_id", "session_id", "visit_id"))
            raw = row["datatype"].strip()
            if not re.fullmatch(r"[A-Za-z0-9]+", sub) or sub.startswith("sub-") or not visit:
                raise ValueError("Invalid manifest participant or visit identifier.")
            if not raw or raw.lower() in {"n/a", "na"}:
                continue
            try:
                types = ast.literal_eval(raw)
            except (SyntaxError, ValueError) as exc:
                raise ValueError("Manifest datatype must be a list, e.g. ['anat', 'dwi'].") from exc
            if not isinstance(types, list) or not all(isinstance(x, str) and x in DATATYPES for x in types):
                raise ValueError("Manifest contains unsupported datatype values.")
            if types and not re.fullmatch(r"[A-Za-z0-9]+", ses):
                raise ValueError("Imaging rows require an alphanumeric session_id.")
            expected.update((sub, ses, dt) for dt in types)
    return expected


def run_bids_validator(root, executable=None, timeout=300):
    """Invoke a locally installed official validator CLI, not a downloaded service."""
    root = Path(root)
    result = {"status": "not_run", "version": None, "issues": [], "detail": "", "complete": False}
    if not (root / "dataset_description.json").is_file() and not any(
        p.is_dir() and re.fullmatch(r"sub-[A-Za-z0-9]+", p.name) for p in root.iterdir()
    ):
        result["detail"] = "No BIDS root evidence; select a BIDS dataset root."
        return result
    exe = executable or shutil.which("bids-validator")
    if not exe:
        result["detail"] = "Official bids-validator executable not found on PATH."
        return result
    try:
        version = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=15)
        if version.returncode == 0:
            result["version"] = version.stdout.strip()[:200]
        process = subprocess.run([exe, str(root.resolve()), "--json"], capture_output=True,
                                 text=True, timeout=timeout)
        payload = json.loads(process.stdout)
        if not isinstance(payload, dict):
            raise ValueError("Unsupported validator JSON structure")
        issues = payload.get("issues")
        # Current schema validator uses issues as an array; support legacy grouped output.
        if isinstance(issues, dict):
            if isinstance(issues.get("issues"), list):
                issues = issues["issues"]
            elif all(isinstance(issues.get(k), list) for k in ("errors", "warnings")):
                issues = [dict(x, severity=kind) for key, kind in (("errors", "error"), ("warnings", "warning"))
                          for x in issues[key]]
        if not isinstance(issues, list) or any(not isinstance(x, dict) for x in issues):
            raise ValueError("Unsupported validator JSON structure")
        if any(x.get("severity") not in {"error", "warning", "ignore"} or not isinstance(x.get("code"), str) or not isinstance(x.get("location"), str) for x in issues):
            raise ValueError("Unknown validator severity")
        if process.returncode not in (0, 1) or (process.returncode == 1 and not any(x.get("severity") == "error" for x in issues)):
            raise ValueError("Validator returned an unsuccessful execution status")
        result.update(issues=issues, complete=True,
                      status="errors_detected" if any(x["severity"] == "error" for x in issues) else "no_errors_reported",
                      detail="Official validator completed under its default configuration.")
    except (OSError, subprocess.TimeoutExpired, ValueError, TypeError, AttributeError):
        result.update(status="incomplete", detail="Validator invocation failed, timed out or returned unsupported output.")
    return result


def local_fair(description, files, validator):
    """NIM evidence indicators aligned to selected FAIR principles, not full RDA evaluation."""
    def state(condition):
        return "satisfied" if condition else "not_satisfied"
    criteria = {
        "F": [("Dataset description present", state(bool(description))),
              ("Persistent identifier documented", state(bool(description.get("DatasetDOI")))),
              ("PID resolvability / indexing", "not_assessed")],
        "A": [("Access conditions and authentication", "not_assessed"),
              ("Metadata persistence and protocol", "not_assessed")],
        "I": [("BIDS reference validation", state(validator["status"] == "no_errors_reported")
               if validator["complete"] else "not_assessed"),
              ("Controlled vocabularies / qualified references", "not_assessed")],
        "R": [("License documented", state(bool(description.get("License")) or
                                            bool({"LICENSE", "LICENSE.md"} & files))),
              ("Provenance documented", "satisfied" if description.get("GeneratedBy") or description.get("SourceDatasets") else "not_assessed"),
              ("Rich metadata / disciplinary completeness", "not_assessed")],
    }
    return {k: {"criteria": [{"name": name, "status": s} for name, s in v],
                "satisfaction": ratio(sum(s == "satisfied" for _, s in v), len(v)),
                "assessment_coverage": ratio(sum(s != "not_assessed" for _, s in v), len(v))}
            for k, v in criteria.items()}


def private_fields(value):
    stack = [value]
    while stack:
        obj = stack.pop()
        if isinstance(obj, dict):
            for k, v in obj.items():
                if KEY_NORMALIZE.sub("", k.lower()) in PRIVATE_KEYS and v not in (None, "", "n/a", "NA"):
                    return True
                stack.append(v)
        elif isinstance(obj, list):
            stack.extend(obj)
    return False


def assess_dataset(root, manifest=None, validator_executable=None, validate=True):
    root = Path(root).expanduser().resolve()
    if not root.is_dir():
        raise ValueError("Select an existing directory.")
    errors, findings = [], []
    files, observed, screened_paths = set(), set(), set()
    bytes_total = scanned_metadata = eligible_metadata = 0
    stages = Counter()
    description = {}
    for path, info in walk_files(root, errors):
        rel = path.relative_to(root).as_posix()
        files.add(rel)
        parts = rel.lower().split("/")
        if "sourcedata" in parts:
            stages["Source data"] += 1
        elif "derivatives" in parts:
            stages["Derivatives"] += 1
        elif any(x in parts for x in ("analysis", "analyses", "stats", "models")):
            stages["Analysis"] += 1
        elif any(x in parts for x in ("results", "figures", "outputs", "manuscript", "publication")):
            stages["Outputs"] += 1
        elif parts[0].startswith("sub-"):
            stages["Subject-organized data"] += 1
        else:
            stages["Other / dataset support"] += 1
        bytes_total += info.st_size
        entity = entities(rel)
        if entity:
            observed.add(entity)
        if path.suffix.lower() in {".json", ".tsv", ".csv", ".dcm", ".ima"}:
            eligible_metadata += 1
            try:
                flagged = False
                if path.suffix.lower() == ".json":
                    value = read_json(path)
                    flagged = private_fields(value)
                    if rel == "dataset_description.json":
                        description = value
                elif path.suffix.lower() in {".tsv", ".csv"}:
                    if info.st_size > MAX_METADATA:
                        continue
                    with path.open(encoding="utf-8-sig", newline="") as f:
                        header = next(csv.reader(f, delimiter="\t" if path.suffix.lower() == ".tsv" else ","), [])
                    flagged = any(KEY_NORMALIZE.sub("", x.lower()) in PRIVATE_KEYS for x in header)
                else:
                    import pydicom
                    ds = pydicom.dcmread(path, stop_before_pixels=True, specific_tags=["PatientName", "PatientID", "PatientBirthDate", "PatientAddress"])
                    flagged = any(str(ds.get(k, "")).strip() for k in ("PatientName", "PatientID", "PatientBirthDate", "PatientAddress"))
                scanned_metadata += 1
                screened_paths.add(rel)
                if flagged:
                    findings.append(finding("GDPR", "GDPR-01", "warning", rel,
                                            "Potential identifier field detected (value not retained).",
                                            "Review with an authorized data steward."))
            except (OSError, ValueError, ImportError, RecursionError):
                continue
            except Exception:
                # Parser failures must not be counted as successfully screened.
                continue
    validator = run_bids_validator(root, validator_executable) if validate else {
        "status": "not_run", "complete": False, "version": None, "issues": [], "detail": "Reference validation not requested."}
    error_paths = set()
    for issue in validator["issues"]:
        location = str(issue.get("location", "")).lstrip("/")
        affected_paths = tuple(str(x).lstrip("/") for x in (issue.get("affects") or []) if isinstance(x, str))
        if issue.get("severity") == "error":
            error_paths.update([location, *affected_paths])
        rule = str(issue.get("code", "UNKNOWN")) + (":" + str(issue["subCode"]) if issue.get("subCode") else "")
        # Raw validator messages may contain personal values. Retain only rule/location internally.
        findings.append(finding("BIDS", rule, issue["severity"], location,
                                "Reference validator reported " + rule + ".",
                                "Review the applicable BIDS rule and underlying file.", "official validator",
                                affected_paths))
    # Attribute only actual in-scope locations; global errors are never diluted.
    validator["distinct_inventory_error_locations"] = len(error_paths & files)
    if not validator["complete"]:
        findings.append(finding("BIDS", "BIDS-01", "review", "", validator["detail"],
                                "Run reference validation with a supported local validator."))
    for name in ("Lawful basis and special-category conditions", "Retention and minimization policy",
                 "Access control and security", "DPIA applicability and research safeguards"):
        findings.append(finding("GDPR", "GDPR-03", "review", "", name + " not assessed.",
                                "Review applicable evidence with the controller/DPO."))
    expected = manifest_keys(manifest) if manifest else None
    if expected is not None:
        for sub, ses, datatype in sorted(expected - observed):
            findings.append(finding("Quality", "NIM-01", "warning", f"sub-{sub}/ses-{ses}/{datatype}",
                                    "Expected datatype not observed in the selected root.",
                                    "Reconcile the confirmed manifest with the dataset."))
    if errors:
        findings.append(finding("Quality", "NIM-09", "review", "", "Inventory was incomplete.",
                                "Check read permissions and refresh."))
    fair = local_fair(description, files, validator)
    for principle, group in fair.items():
        for index, control in enumerate(group["criteria"], 1):
            control["id"] = f"FAIR-{principle}-{index:02}"
            if control["status"] != "satisfied":
                findings.append(finding("FAIR", control["id"],
                                        "warning" if control["status"] == "not_satisfied" else "review", "",
                                        control["name"] + " — " + control["status"].replace("_", " ") + ".",
                                        "Review the local evidence and relevant FAIR indicator."))
    # Avoid accidental loss of findings on large datasets; explicitly mark truncated reports.
    truncated = len(findings) > MAX_FINDINGS
    findings = findings[:MAX_FINDINGS]
    declared = description.get("BIDSVersion")
    validator["declared_bids_version"] = declared if isinstance(declared, str) and re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:[-+][A-Za-z0-9.]+)?", declared) else None
    raw_issues = validator.pop("issues")
    validator["counts"] = dict(Counter(i["severity"] for i in raw_issues))
    validator["issue_records"] = len(raw_issues)
    del raw_issues
    from nim_studio.core.constants import APP_VERSION
    return {"schema_version": SCHEMA_VERSION, "software_version": APP_VERSION,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "root": str(root), "manifest": str(Path(manifest).resolve()) if manifest else None,
            "manifest_fingerprint": hashlib.sha256(repr(sorted(expected)).encode()).hexdigest() if expected is not None else None,
            "inventory": {"files": len(files), "bytes": bytes_total,
                          "participants": len({x[0] for x in observed}),
                          "sessions": len({(x[0], x[1]) for x in observed if x[1]}),
                          "datatypes": sorted({x[2] for x in observed}), "observed_tuples": len(observed),
                          "incomplete": bool(errors), "stage_counts": dict(stages)},
            "observed": sorted(observed), "validator": validator, "fair": fair,
            "gdpr": {"screening_coverage": ratio(scanned_metadata, eligible_metadata),
                     "status": "review_required"},
            "quality": {"expected_datatype_coverage": ratio(len(expected & observed), len(expected)) if expected is not None and not errors else ratio(0, 0),
                        "unexpected_tuples": len(observed - expected) if expected is not None else None},
            "findings": findings, "truncated": truncated, "paths": files, "screened_paths": screened_paths}


def compare_snapshots(previous, current):
    empty = {"resolved": [], "new": [], "persistent": [], "unverified": [], "comparable": False}
    if not previous or any(previous.get(k) != current.get(k) for k in ("root", "manifest_fingerprint", "schema_version")):
        return empty
    if previous["truncated"] or current["truncated"] or previous["inventory"]["incomplete"] or current["inventory"]["incomplete"]:
        return empty
    old = {f["id"]: f for f in previous["findings"]}
    new = {f["id"]: f for f in current["findings"]}
    result = dict(empty, comparable=True, new=[new[k] for k in sorted(new.keys() - old.keys())],
                  persistent=[new[k] for k in sorted(new.keys() & old.keys())])
    for key in sorted(old.keys() - new.keys()):
        f = old[key]
        verified = f["framework"] == "Quality" and f["rule"] == "NIM-01"
        if f["framework"] == "BIDS":
            verified = (previous["validator"]["complete"] and current["validator"]["complete"] and
                        previous["validator"]["version"] == current["validator"]["version"] and
                        previous["validator"].get("declared_bids_version") == current["validator"].get("declared_bids_version") and
                        bool(current["validator"]["version"]) and
                        (not f["location"] or f["location"] in current["paths"]))
        # A privacy flag is only a screening finding, not a confirmed violation.
        # A disappeared flag counts as rechecked only when that same file was successfully screened again.
        if f["framework"] == "GDPR" and f["rule"] == "GDPR-01":
            verified = f["location"] in current["screened_paths"]
        if f["framework"] == "FAIR":
            verified = any(c["id"] == f["rule"] and c["status"] == "satisfied"
                           for group in current["fair"].values() for c in group["criteria"])
        result["resolved" if verified else "unverified"].append(f)
    result["baseline_counts"] = dict(Counter(f["severity"] for f in previous["findings"]))
    result["current_counts"] = dict(Counter(f["severity"] for f in current["findings"]))
    result["verified_resolved_rate"] = ratio(len(result["resolved"]), len(old))
    return result


def observed_manifest_rows(snapshot):
    grouped = {}
    for sub, ses, dt in snapshot["observed"]:
        grouped.setdefault((sub, ses), []).append(dt)
    return [(sub, ses or "unspecified", ses, repr(sorted(set(dts))))
            for (sub, ses), dts in sorted(grouped.items())]
