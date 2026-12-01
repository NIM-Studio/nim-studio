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
