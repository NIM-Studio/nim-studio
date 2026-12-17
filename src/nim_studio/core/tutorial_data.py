"""Version-pinned tutorial downloads and fresh, local working copies.

This service never reads or modifies any normal research workspace.
The separate tutorial archive contains artificial engineering fixtures only.
"""
import hashlib
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import tempfile
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4
import zipfile

TUTORIAL_VERSION = "0.1.0"
ARCHIVE_NAME = f"nim-syn-lite-v{TUTORIAL_VERSION}.zip"
ARCHIVE_SHA256 = "59d026789de28c41f0864e9943ceb20a9675bf1b68d1b08f2b4d6a7d955c0e20"
# Versioned ordinary Git file in the separate public tutorial repository.
# The pinned SHA-256 also protects against a moved tag or substituted asset.
ARCHIVE_REF = f"nim-syn-lite-v{TUTORIAL_VERSION}"
ARCHIVE_URL = (
    "https://raw.githubusercontent.com/NIM-Studio/tutorial/"
    f"{ARCHIVE_REF}/datasets/{ARCHIVE_NAME}"
)
MAX_DOWNLOAD = 25 * 1024 * 1024
MAX_EXTRACTED = 50 * 1024 * 1024
MAX_ENTRIES = 2000


class TutorialCancelled(Exception):
    pass


def check_cancelled(cancelled):
    if cancelled():
        raise TutorialCancelled("Tutorial preparation cancelled.")


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verified(path):
    return (
        path.is_file()
        and path.stat().st_size <= MAX_DOWNLOAD
        and sha256_file(path) == ARCHIVE_SHA256
    )


def cache_archive(root, cancelled=lambda: False, local_archive=None,
                  report=lambda *_: None):
    """Reuse a verified cache or stream a pinned archive into a temporary file."""
    cache = Path(root) / "cache" / TUTORIAL_VERSION
    cache.mkdir(parents=True, exist_ok=True)
    target = cache / ARCHIVE_NAME
    check_cancelled(cancelled)
    report("Checking local cache…", 0, 0)
    if verified(target):
        report("Using verified cached archive", 1, 1)
        return target
    local_archive = local_archive or os.environ.get("NIM_STUDIO_TUTORIAL_ARCHIVE")
    fd, name = tempfile.mkstemp(prefix=".download-", dir=cache)
    os.close(fd)
    temporary = Path(name)
    try:
        if local_archive:
            local_path = Path(local_archive).expanduser()
            expected = local_path.stat().st_size
            label = "Loading local dataset…"
            report(label, 0, expected)
            resource = local_path.open("rb")
        else:
            label = "Fetching data from GitHub…"
            report(label, 0, 0)
            request = Request(ARCHIVE_URL, headers={"User-Agent": "NIM-Studio-Tutorial"})
            try:
                resource = urlopen(request, timeout=15)
            except HTTPError as exc:
                exc.close()
                raise RuntimeError(
                    f"GitHub tutorial download failed (HTTP {exc.code}). "
                    f"Check that the public dataset tag and ZIP exist: {ARCHIVE_URL}"
                ) from exc
            except (URLError, TimeoutError) as exc:
                raise RuntimeError(
                    f"Could not reach the tutorial dataset on GitHub: {exc}. "
                    "Check your internet connection or use a previously verified archive."
                ) from exc
            try:
                expected = int(resource.headers.get("Content-Length", "0"))
                if not 0 < expected <= MAX_DOWNLOAD:
                    expected = 0
            except (TypeError, ValueError):
                expected = 0
        with resource, temporary.open("wb") as output:
            total = 0
            while True:
                check_cancelled(cancelled)
                chunk = resource.read(128 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_DOWNLOAD:
                    raise ValueError("Tutorial archive exceeds the download size limit.")
                output.write(chunk)
                report(label, total, expected)
        check_cancelled(cancelled)
        report("Verifying dataset integrity…", 0, 0)
        if not verified(temporary):
            raise ValueError("Tutorial archive checksum mismatch. No data loaded.")
        os.replace(temporary, target)
        return target
    finally:
        temporary.unlink(missing_ok=True)


def safe_unpack(archive, destination, cancelled=lambda: False, report=lambda *_: None):
    """Extract only the known layout, refusing traversal, links, or ZIP bombs."""
    total = 0
    seen = set()
    with zipfile.ZipFile(archive) as z:
        members = z.infolist()
        if len(members) > MAX_ENTRIES:
            raise ValueError("Too many archive entries.")
        report("Preparing tutorial workspace…", 0, len(members))
        for index, member in enumerate(members, 1):
            check_cancelled(cancelled)
            name = member.filename
            p = PurePosixPath(name)
            if (
                p.is_absolute() or "\\" in name or ":" in name or
                any(part in {"", ".", ".."} for part in name.rstrip("/").split("/")) or
                any(part.endswith((" ", ".")) for part in p.parts) or
                not p.parts or (
                    p.parts[0] not in {"source", "reference"} and str(p) != "README.txt"
                )
            ):
                raise ValueError(f"Unexpected tutorial archive path: {name}")
            key = str(p).casefold()
            if key in seen:
                raise ValueError(f"Duplicate tutorial archive entry: {name}")
            seen.add(key)
            mode = (member.external_attr >> 16) & 0xFFFF
            if stat.S_ISLNK(mode) or (mode and stat.S_IFMT(mode) not in (0, stat.S_IFREG, stat.S_IFDIR)):
                raise ValueError(f"Unsupported tutorial archive entry: {name}")
            total += member.file_size
            if total > MAX_EXTRACTED:
                raise ValueError("Tutorial archive exceeds the extraction size limit.")
            target = destination.joinpath(*p.parts)
            if member.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                report("Preparing tutorial workspace…", index, len(members))
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(member) as source, target.open("xb") as output:
                count = 0
                while True:
                    check_cancelled(cancelled)
                    chunk = source.read(128 * 1024)
                    if not chunk:
                        break
                    count += len(chunk)
                    if count > member.file_size:
                        raise ValueError("Archive entry exceeded declared size.")
                    output.write(chunk)
            report("Preparing tutorial workspace…", index, len(members))
    if not (destination / "source" / "Clinical files" / "subjects.csv").is_file():
        raise ValueError("Tutorial archive is missing the expected inventory.")
    if not (destination / "reference" / "expected_imaging.tsv").is_file():
        raise ValueError("Tutorial archive is missing the exercise reference.")


def prepare_workspace(root, cancelled=lambda: False, local_archive=None,
                      report=lambda *_: None):
    """Return a fresh writable session; verified cache stays untouched."""
    root = Path(root)
    archive = cache_archive(root, cancelled, local_archive, report)
    sessions = root / "workspaces"
    sessions.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".prepare-", dir=sessions))
    destination = sessions / f"nim-syn-lite-{TUTORIAL_VERSION}-{uuid4().hex[:12]}"
    try:
        safe_unpack(archive, staging, cancelled, report)
        for folder in ("project", "exports"):
            (staging / folder).mkdir()
        check_cancelled(cancelled)
        staging.rename(destination)
        report("Dataset prepared", 1, 1)
        return destination
    finally:
        if staging.exists():
            shutil.rmtree(staging)
