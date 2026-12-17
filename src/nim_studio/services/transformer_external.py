"""Optional external-tool probes/filename preflight. No automatic installation."""
import json
import shutil
import subprocess
import time
from pathlib import PurePosixPath


def _run(command, input_text, cancelled, timeout):
    if cancelled():
        return None, "", "Cancelled"
    try:
        process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    except OSError:
        return None, "", "Could not start the installed command."
    end = time.monotonic() + timeout
    pending = input_text
    try:
        while True:
            if cancelled() or time.monotonic() >= end:
                process.kill()
                process.communicate()
                return None, "", "Cancelled" if cancelled() else "Command timed out."
            try:
                stdout, stderr = process.communicate(input=pending, timeout=0.25)
                return process.returncode, stdout, stderr
            except subprocess.TimeoutExpired:
                pending = None
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate()


def probe_bidscoin(cancelled=lambda: False, which=shutil.which, run=_run):
    coin = which("bidscoin")
    mapper, coiner = which("bidsmapper"), which("bidscoiner")
    if not coin:
        return {"status": "not installed", "detail": "BIDScoin executable not found on PATH."}
    code, stdout, stderr = run([coin, "--version"], "", cancelled, 20)
    if code != 0:
        return {"status": "incomplete", "detail": "BIDScoin version probe did not complete."}
    detail = (stdout or stderr).strip()[:160]
    return {"status": "available", "detail": f"{detail}; mapper {'found' if mapper else 'missing'}; coiner {'found' if coiner else 'missing'}. No conversion executed."}


def _issues(payload):
    if not isinstance(payload, dict):
        return None
    issues = payload.get("issues")
    if isinstance(issues, dict):
        if isinstance(issues.get("issues"), list):
            issues = issues["issues"]
        elif all(isinstance(issues.get(k), list) for k in ("errors", "warnings")):
            if any(not isinstance(item, dict) for name in ("errors", "warnings") for item in issues[name]):
                return None
            issues = [dict(item, severity=severity) for name, severity in (("errors","error"),("warnings","warning")) for item in issues[name]]
    if not isinstance(issues, list) or any(not isinstance(i, dict) or i.get("severity") not in {"error","warning","ignore"} for i in issues):
        return None
    return issues


def filename_preflight(relative_paths, cancelled=lambda: False, which=shutil.which, run=_run):
    """Run the official local filename-only check; no data files are supplied."""
    exe = which("bids-validator")
    if not exe:
        return {"status": "not installed", "detail": "Official bids-validator executable not found on PATH."}
    paths = sorted(set(relative_paths))
    if not paths or any("\n" in p or "\r" in p or PurePosixPath(p).is_absolute() or ".." in PurePosixPath(p).parts for p in paths):
        return {"status": "not run", "detail": "No eligible, safe virtual filenames."}
    # The current validator accepts newline-separated virtual paths on stdin.
    payload = "\n".join("/"+p for p in paths) + "\n"
    code, stdout, stderr = run([exe, "--filenameMode", "--json"], payload, cancelled, 120)
    if code not in {0, 1}:
        return {"status": "incomplete", "detail": "Filename-only invocation failed or was cancelled."}
    try:
        issues = _issues(json.loads(stdout))
    except (ValueError, TypeError):
        issues = None
    if issues is None:
        return {"status": "incomplete", "detail": "Installed validator returned unsupported filename-mode output. No compliance claim made."}
    errors = sum(i["severity"] == "error" for i in issues)
    warnings = sum(i["severity"] == "warning" for i in issues)
    if code == 1 and not errors:
        return {"status": "incomplete", "detail": "Validator reported unsuccessful execution without recognized error findings."}
    return {"status": "checked", "detail": f"{len(paths):,} distinct proposed paths; {errors} errors / {warnings} warnings. Filename-only, not dataset validation.",
            "issues": issues, "errors": errors, "warnings": warnings}
