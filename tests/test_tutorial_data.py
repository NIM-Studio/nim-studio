"""Non-GUI tests for pinned fixture and isolated tutorial workspaces."""
import csv
import importlib.util
import io
from pathlib import Path
import struct
import tempfile
import unittest
import zipfile

from nim_studio.core import tutorial_data as td


GENERATOR = Path(__file__).resolve().parents[1] / "scripts" / "build_tutorial_fixture.py"
SPEC = importlib.util.spec_from_file_location("tutorial_fixture_generator", GENERATOR)
generator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(generator)


class TutorialDataTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.archive = self.root / td.ARCHIVE_NAME
        self.assertEqual(generator.build(self.archive), td.ARCHIVE_SHA256)

    def test_inventory_and_nifti(self):
        with zipfile.ZipFile(self.archive) as z:
            names = z.namelist()
            images = [p for p in names if p.endswith(".nii")]
            self.assertEqual(len(images), 17)
            for path in images:
                data = z.read(path)
                self.assertEqual(struct.unpack_from("<i", data)[0], 348)
                dims = struct.unpack_from("<8h", data, 40)
                self.assertEqual(data[344:348], b"n+1\0")
                self.assertEqual(struct.unpack_from("<f", data, 108)[0], 352)
                self.assertEqual(len(data), 352 + 2*dims[1]*dims[2]*dims[3]*(dims[4] if dims[0]==4 else 1))
            table = csv.DictReader(io.StringIO(z.read("source/Clinical files/subjects.csv").decode()))
            cohort = list(table)
            self.assertEqual(len(cohort), 20)
            self.assertEqual(sum(r["phenotype"] == "HC" for r in cohort), 10)
            self.assertEqual(sum(r["imaging_subset"] == "yes" for r in cohort), 4)
            self.assertEqual(
                z.read("source/Backup/Patient01_MPRAGE_copy.nii"),
                z.read("source/MRI_scans/Structural/T1/Patient01_first_MPRAGE.nii")
            )

    def test_cache_and_fresh_workspaces(self):
        storage = self.root / "app"
        first = td.prepare_workspace(storage, local_archive=self.archive)
        relative = Path("source/Clinical files/subjects.csv")
        original = (first / relative).read_bytes()
        (first / relative).write_text("edited in tutorial")
        self.archive.unlink()
        second = td.prepare_workspace(storage)
        self.assertNotEqual(first, second)
        self.assertEqual((second / relative).read_bytes(), original)
        self.assertEqual((first / relative).read_text(), "edited in tutorial")
        self.assertFalse((second / "bids_output").exists())

    def test_progress_reports_real_local_and_cache_stages(self):
        storage = self.root / "app"
        stages = []
        td.prepare_workspace(storage, local_archive=self.archive,
                             report=lambda *args: stages.append(args))
        self.assertIn(("Loading local dataset…", self.archive.stat().st_size,
                       self.archive.stat().st_size), stages)
        self.assertIn(("Verifying dataset integrity…", 0, 0), stages)
        self.assertIn(("Dataset prepared", 1, 1), stages)
        self.assertTrue(any(label == "Preparing tutorial workspace…" and done == total
                            for label, done, total in stages))
        cached_stages = []
        td.prepare_workspace(storage, report=lambda *args: cached_stages.append(args))
        self.assertIn(("Using verified cached archive", 1, 1), cached_stages)
        self.assertFalse(any(label.startswith("Fetching") for label, _, _ in cached_stages))

    def test_fetch_pinned_github_zip_and_cache(self):
        import os
        from unittest.mock import patch
        storage = self.root / "downloaded"
        payload = self.archive.read_bytes()
        response = io.BytesIO(payload)
        response.headers = {"Content-Length": str(len(payload))}
        with patch.dict(os.environ, {}, clear=True), patch.object(td, "urlopen", return_value=response) as fetch:
            first = td.prepare_workspace(storage)
            requested = fetch.call_args.args[0]
            self.assertEqual(requested.full_url,
                "https://raw.githubusercontent.com/NIM-Studio/tutorial/"
                "nim-syn-lite-v0.1.0/datasets/nim-syn-lite-v0.1.0.zip")
            self.assertTrue((first / "source" / "Clinical files" / "subjects.csv").is_file())
            self.assertTrue(td.verified(storage / "cache" / td.TUTORIAL_VERSION / td.ARCHIVE_NAME))
            second = td.prepare_workspace(storage)
            self.assertNotEqual(first, second)
            self.assertEqual(fetch.call_count, 1)

    def test_missing_github_tag_explains_download_failure(self):
        import os
        from urllib.error import HTTPError
        from unittest.mock import patch
        storage = self.root / "missing"
        missing = HTTPError(td.ARCHIVE_URL, 404, "Not Found", None, None)
        with patch.dict(os.environ, {}, clear=True), patch.object(td, "urlopen", side_effect=missing):
            with self.assertRaisesRegex(RuntimeError, r"HTTP 404.*public dataset tag"):
                td.prepare_workspace(storage)
        self.assertFalse((storage / "workspaces").exists())
        self.assertFalse(list((storage / "cache" / td.TUTORIAL_VERSION).glob(".download-*")))

    def test_corrupt_archive_rejected(self):
        self.archive.write_bytes(b"not the approved archive")
        with self.assertRaisesRegex(ValueError, "checksum"):
            td.prepare_workspace(self.root / "app", local_archive=self.archive)
        self.assertFalse((self.root / "app" / "workspaces").exists())

    def test_cancelled(self):
        with self.assertRaises(td.TutorialCancelled):
            td.prepare_workspace(self.root / "app", lambda: True, self.archive)

    def test_unsafe_zip_path_rejected(self):
        malicious = self.root / "bad.zip"
        with zipfile.ZipFile(malicious, "w") as archive:
            archive.writestr("source/../../escape.txt", "no")
        destination = self.root / "extraction"
        destination.mkdir()
        with self.assertRaisesRegex(ValueError, "Unexpected"):
            td.safe_unpack(malicious, destination)
        self.assertFalse((self.root / "escape.txt").exists())

    def test_case_collision_rejected(self):
        malicious = self.root / "case.zip"
        with zipfile.ZipFile(malicious, "w") as archive:
            archive.writestr("source/ABC.txt", "one")
            archive.writestr("source/abc.txt", "two")
        destination = self.root / "extraction"
        destination.mkdir()
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            td.safe_unpack(malicious, destination)


if __name__ == "__main__":
    unittest.main()
