"""Standard-library tests also runnable without the graphical dependencies."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from nim_studio.services.manifest import (
    observed_rows, scan_manifest, load_manifest, reconcile, serialize_manifest, validate_manifest,
    nipoppy_study_root, resolve_metadata_root, default_manifest_destination
)
from nim_studio.services.metadata_sources import inherited_metadata

class ManifestCheckpointTests(unittest.TestCase):
    def test_inventory_excludes_support_and_preserves_zeroes(self):
        rows = observed_rows([
            "sub-001/ses-BL/anat/sub-001_ses-BL_T1w.nii.gz",
            "sub-001/ses-BL/func/sub-001_ses-BL_task-rest_bold.nii.gz",
            "sub-001/ses-BL/func/sub-001_ses-BL_task-rest_bold.json",
            "sub-002/ses-BL/eeg/sub-002_ses-BL_task-rest_channels.tsv",
            "derivatives/sub-003/ses-BL/anat/sub-003_ses-BL_T1w.nii.gz",
        ])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["participant_id"], "001")
        self.assertEqual(rows[0]["expected_datatypes"], "")
        self.assertEqual(rows[0]["observed_datatypes"], "['anat', 'func']")
        self.assertTrue(validate_manifest(rows)[0])

    def test_import_expected_and_reconcile(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "manifest.tsv"
            path.write_text("participant_id\tvisit_id\tsession_id\tdatatype\n001\tBL\tBL\t['anat','func']\n001\tM06\t\t\n")
            rows = load_manifest(path)
            self.assertEqual(rows[1]["expected_datatypes"], "[]")
            rows = reconcile(rows, observed_rows(["sub-001/ses-BL/anat/sub-001_ses-BL_T1w.nii.gz"]))
            for row in rows:
                row["reviewed"] = "yes"
            errors, warnings = validate_manifest(rows)
            self.assertEqual(errors, [])
            self.assertIn("func", warnings[0])
            self.assertIn("001\tM06\t\t\n", serialize_manifest(rows, True))
            self.assertTrue(validate_manifest(rows + rows)[0])

    def test_sessionless_not_invented(self):
        rows = observed_rows(["sub-01/anat/sub-01_T1w.nii.gz"])
        self.assertEqual(rows[0]["session_id"], "")
        self.assertTrue(validate_manifest(rows)[0])

    def test_read_only(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            file = root / "sub-001/ses-BL/anat/sub-001_ses-BL_T1w.nii.gz"
            file.parent.mkdir(parents=True)
            file.write_bytes(b"synthetic path only")
            before = list(root.rglob("*"))
            rows, errors = scan_manifest(root)
            self.assertEqual(len(rows), 1)
            self.assertEqual(errors, [])
            self.assertEqual(before, list(root.rglob("*")))
            self.assertEqual(file.read_bytes(), b"synthetic path only")

    def test_nipoppy_default_layout_and_export_destination(self):
        with TemporaryDirectory() as folder:
            study = Path(folder) / "study"
            bids = study / "bids"
            bids.mkdir(parents=True)
            self.assertIsNone(nipoppy_study_root(bids))
            (study / "global_config.json").write_text("{}")
            self.assertEqual(nipoppy_study_root(study), study)
            self.assertEqual(nipoppy_study_root(bids), study)
            self.assertEqual(resolve_metadata_root(study), bids)
            self.assertEqual(default_manifest_destination(bids, True, study), study / "manifest.tsv")
            existing = study / "manifest.tsv"
            existing.write_text("original")
            self.assertEqual(default_manifest_destination(bids, True, study), study / "manifest.nim-review.tsv")
            (study / "manifest.nim-review.tsv").write_text("first draft")
            self.assertEqual(default_manifest_destination(bids, True, study), study / "manifest.nim-review-2.tsv")
            self.assertEqual(existing.read_text(), "original")
            self.assertEqual(default_manifest_destination(bids, False, study), study / "nim_manifest.tsv")

    def test_inheritance(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "sub-01/ses-BL/func/sub-01_ses-BL_task-rest_bold.nii.gz"
            path.parent.mkdir(parents=True)
            (root / "task-rest_bold.json").write_text('{"RepetitionTime": 2, "TaskName": "rest"}')
            (path.parent / "sub-01_ses-BL_task-rest_bold.json").write_text('{"RepetitionTime": 1.5}')
            (root / "task-other_bold.json").write_text('{"EchoTime": 999}')
            self.assertEqual(inherited_metadata(root, path), {"RepetitionTime": 1.5, "TaskName": "rest"})

if __name__ == "__main__":
    unittest.main()
