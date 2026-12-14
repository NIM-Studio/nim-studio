"""Regression tests for duplicate audit content hashing."""

import hashlib

import blake3
import pytest

from nim_studio.modules.duplicate_audit.hashing import (
    DuplicateHashingMixin,
)


@pytest.mark.parametrize("algorithm", ["SHA256", "BLAKE3"])
@pytest.mark.parametrize(
    "content",
    [b"", b"synthetic neuroscience data", b"x" * 2_100_000],
)
def test_content_hash(tmp_path, algorithm, content):
    path = tmp_path / "synthetic.bin"
    path.write_bytes(content)

    audit = DuplicateHashingMixin()

    expected = (
        hashlib.sha256(content).hexdigest()
        if algorithm == "SHA256"
        else blake3.blake3(content).hexdigest()
    )

    assert audit.file_content_hash(path, algorithm) == expected
    assert path.read_bytes() == content


@pytest.mark.parametrize("algorithm", ["SHA256", "BLAKE3"])
def test_identical_and_distinct_files(tmp_path, algorithm):
    first = tmp_path / "first.bin"
    second = tmp_path / "second.bin"
    third = tmp_path / "third.bin"

    first.write_bytes(b"identical")
    second.write_bytes(b"identical")
    third.write_bytes(b"different")

    audit = DuplicateHashingMixin()

    assert audit.file_content_hash(
        first, algorithm
    ) == audit.file_content_hash(second, algorithm)

    assert audit.file_content_hash(
        first, algorithm
    ) != audit.file_content_hash(third, algorithm)


def test_default_algorithm():
    assert (
        DuplicateHashingMixin().get_duplicate_hash_algorithm()
        == "BLAKE3"
    )


def test_unsupported_algorithm(tmp_path):
    with pytest.raises(ValueError):
        DuplicateHashingMixin().file_content_hash(
            tmp_path / "synthetic.bin", "unsupported"
        )


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        DuplicateHashingMixin().file_content_hash(
            tmp_path / "missing.bin", "SHA256"
        )


from nim_studio.modules.duplicate_audit.evidence import audit_statistics, merge_evidence
from nim_studio.modules.duplicate_audit.matching import DuplicateMatchingMixin


class AuditHarness(DuplicateMatchingMixin, DuplicateHashingMixin):
    def get_file_owner_username(self, path):
        return "test"

    def get_duplicate_hash_algorithm(self):
        return "SHA256"

    def update_duplicate_progress(self, **kwargs):
        pass

    def append_duplicate_log(self, text):
        pass

    def is_cloud_placeholder(self, path):
        return False

    dup_max_file_mb = type("Spin", (), {"value": lambda self: 1})()
    dup_skip_cloud_files = type("Check", (), {"isChecked": lambda self: True})()


def test_evidence_keeps_reference_and_hash(tmp_path):
    import os
    files = []
    for i, (name, data) in enumerate([("a/data.txt", b"AAA"), ("b/data.txt", b"BBB"), ("c/renamed.txt", b"AAA")]):
        path = tmp_path / name
        path.parent.mkdir()
        path.write_bytes(data)
        os.utime(path, (100+i, 100+i))
        files.append(path)
    audit = AuditHarness()
    rows = merge_evidence(audit.find_same_name_duplicates(files) + audit.find_same_hash_duplicates(files))
    assert len(rows) == 2
    exact = next(r for r in rows if r["content_hash"])
    potential = next(r for r in rows if not r["content_hash"])
    assert exact["reference_path"] == files[2]
    assert potential["reference_path"] == files[1]
    assert potential["recommended_action"] == "REVIEW"
    stats = audit_statistics(files, rows)
    assert stats["exact_groups"] == 1
    assert stats["redundant_copies"] == 1
    assert stats["potential_savings_bytes"] == 3


def test_four_identical_files(tmp_path):
    paths = [tmp_path / f"{i}.nii.gz" for i in range(4)]
    for path in paths:
        path.write_bytes(b"data")
    audit = AuditHarness()
    rows = audit.find_same_hash_duplicates(paths)
    stats = audit_statistics(paths, rows)
    assert stats["exact_groups"] == 1
    assert stats["exact_group_files"] == 4
    assert stats["redundant_copies"] == 3
    assert stats["potential_savings_bytes"] == 12


def test_compound_extension(tmp_path):
    audit = AuditHarness()
    assert audit.version_base_name(tmp_path / "T1w_copy.nii.gz") == "t1w.nii.gz"


def test_hardlinks_not_counted_as_redundant(tmp_path):
    import os
    a, b = tmp_path / "a", tmp_path / "b"
    a.write_bytes(b"data")
    try:
        os.link(a, b)
    except OSError:
        pytest.skip("Filesystem does not support hard links")
    audit = AuditHarness()
    assert audit.find_same_hash_duplicates([a, b]) == []
    assert audit.dup_scan_diagnostics["skipped_aliases_for_hash"] == 1


def test_same_pair_preserves_exact_evidence(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    a.write_bytes(b"data")
    b.write_bytes(b"data")
    audit = AuditHarness()
    exact = audit.find_same_hash_duplicates([a, b])[0]
    potential = audit.duplicate_pair_payload(exact["path"], exact["reference_path"], "version", "version:a")
    merged = merge_evidence([potential, exact])
    assert len(merged) == 1
    assert merged[0]["content_hash"] == exact["content_hash"]
    assert merged[0]["group"] == exact["group"]


def test_worker_background_scan(qtbot, tmp_path):
    from nim_studio.modules.duplicate_audit.worker import AuditWorker
    (tmp_path / "a").write_bytes(b"same")
    (tmp_path / "b").write_bytes(b"same")
    settings = dict.fromkeys((
        "dup_same_name", "dup_version_like", "dup_same_hash", "dup_exclude_hidden",
        "dup_skip_system_folders", "dup_skip_cloud_files", "dup_skip_symlinks",
        "dup_use_user_filter",
    ), False)
    settings["dup_same_hash"] = True
    worker = AuditWorker(tmp_path, settings, [], "SHA256", 1)
    with qtbot.waitSignal(worker.completed, timeout=5000) as signal:
        worker.start()
    assert worker.wait(5000)
    _, files, rows, _ = signal.args[0]
    assert audit_statistics(files, rows)["redundant_copies"] == 1
