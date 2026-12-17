"""Regression tests for the worker's read-only planning and tree indexing."""
import tempfile
import unittest
from pathlib import Path

from nim_studio.services.transformer_scan import (
    HEADERS, ScanCancelled, architecture_data, legacy_entity, scan_rows,
)


class FixtureDetector:
    def detect_transformer_file(self, path, allowed):
        extension = path.suffix
        # deliberately induce unresolved paths and collisions
        subject = path.parent.name.removeprefix("sub-")
        return {
            "source_path": path, "modality": "eeg" if subject != "unknown" else "unknown",
            "subject": subject, "session": "01", "task": "rest", "run": "",
            "suffix": "eeg" if subject != "unknown" else "unknown",
            "extension": extension, "confidence": 80, "warning": "Review fixture",
            "status": "review", "detection_rule": "fixture",
        }

    def build_transformer_proposed_path(self, root, row):
        subject = row["subject"]
        return root / ("sub-"+subject) / row["modality"] / f"sub-{subject}_task-rest_{row['suffix']}{row['extension']}"


class TransformerScanTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "source"
        self.output = self.root / "output"
        self.source.mkdir()

    def test_scale_and_collision_visibility(self):
        paths = [self.source / ("sub-"+str(i%20+1).zfill(2)) / f"run_{i}.edf"
                 for i in range(6393)]
        progress = []
        rows, errors = scan_rows([self.source], self.output, FixtureDetector(),
            lambda root, errors: ((p, None) for p in paths),
            report=lambda *args: progress.append(args))
        self.assertEqual(len(rows), 6393)
        self.assertEqual(len(rows[0]), len(HEADERS))
        self.assertFalse(errors)
        self.assertFalse(self.output.exists(), "assessment must be read-only")
        info = architecture_data(rows, [self.source], self.output)
        self.assertEqual(len(info["source"]), 6393)
        self.assertEqual(len(info["target"]), 6393)
        self.assertEqual(info["unique_targets"], 20)
        self.assertEqual(len(info["collisions"]), 6393)
        self.assertEqual(info["collision_groups"], 20)
        self.assertEqual(len(info["review"]), 6393)
        self.assertTrue(any(label == "Building BIDS mapping…" and n == total == 6393
                            for label, n, total in progress))

    def test_deduplicated_source_and_companions(self):
        anchor = self.source / "sub-01" / "record.edf"
        companion = anchor.with_suffix(".json")
        rows, _ = scan_rows([self.source, self.source], self.output, FixtureDetector(),
                             lambda root, errors: ((p, None) for p in (anchor, companion)))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1][15], "same-stem recording companion")
        self.assertEqual(rows[0][6:11], rows[1][6:11])

    def test_unknown_and_excluded_distinct(self):
        paths = [self.source / "sub-unknown" / "a.asc", self.source / "sub-01" / "b.edf"]
        rows, _ = scan_rows([self.source], self.output, FixtureDetector(),
                            lambda root, errors: ((p, None) for p in paths))
        rows[1][0] = "no"
        info = architecture_data(rows, [self.source], self.output)
        self.assertEqual(info["unknown"], {0})
        self.assertEqual(info["included"], 1)
        self.assertEqual(len(info["source"]), 2)
        self.assertEqual(len(info["target"]), 1)

    def test_cancel_during_inventory(self):
        paths = [self.source / "sub-01" / f"r{i}.edf" for i in range(10)]
        checks = iter([False, False, False, True])
        with self.assertRaises(ScanCancelled):
            scan_rows([self.source], self.output, FixtureDetector(),
                      lambda root, errors: ((p, None) for p in paths),
                      cancelled=lambda: next(checks, True))
        self.assertFalse(self.output.exists())

    def test_legacy_entity_review_candidates(self):
        self.assertEqual(legacy_entity("E:/EEG/bhv/sub_01/ses_1/file.csv", "sub"), "01")
        self.assertEqual(legacy_entity("E:/EEG/bhv/sub_01/ses_1/file.csv", "ses"), "1")
        self.assertEqual(legacy_entity("sub_01/sub_02/data.csv", "sub"), "")
        self.assertEqual(legacy_entity("random_01.csv", "sub"), "")


if __name__ == "__main__":
    unittest.main()
