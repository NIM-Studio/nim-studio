"""Direct-mode safety and integrity tests using disposable synthetic files."""
import json
import os
from pathlib import Path
import tempfile
import unittest

from nim_studio.services.direct_transform import (
    AUDIT_REL, DirectPlanError, prepare_direct_plan, execute_direct_plan,
    move_no_replace,
)


class DirectTransformTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve() / "data"
        self.root.mkdir()

    def file(self, name, payload=b"fixture"):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(payload)
        return p

    def row(self, src, dest, included=True):
        return {"source": str(src), "target": str(self.root / dest), "included": included}

    def plan(self, rows):
        return prepare_direct_plan(rows, self.root)

    def test_move_no_copy_with_audit_and_preserved_excluded(self):
        a = self.file("raw/a.edf")
        b = self.file("unknown/vendor.dat")
        target = self.root / "sub-01/eeg/sub-01_task-rest_eeg.edf"
        before = a.stat()
        plan = self.plan([self.row(a, target), self.row(b, "unused.dat", False)])
        self.assertTrue(a.exists())
        self.assertFalse(target.exists())
        self.assertFalse((self.root / AUDIT_REL).exists(), "dry run is read-only")
        result = execute_direct_plan(plan)
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["moved"], 1)
        self.assertEqual(result["skipped"], 1)
        self.assertFalse(a.exists())
        self.assertEqual(target.read_bytes(), b"fixture")
        self.assertEqual(target.stat().st_ino, before.st_ino)
        self.assertTrue(b.exists())
        events = [json.loads(line) for line in Path(result["manifest"]).read_text().splitlines()]
        self.assertEqual([e["event"] for e in events], ["plan", "moved", "result"])
        self.assertEqual(events[0]["entries"][0]["source"], str(a))
        self.assertIsNone(events[1]["sha256"], "default does not read full contents")

    def test_existing_bids_path_unchanged(self):
        p = self.file("sub-01/eeg/sub-01_task-rest_eeg.edf")
        r = execute_direct_plan(self.plan([self.row(p, p)]), verify=True)
        self.assertEqual(r["unchanged"], 1)
        self.assertEqual(r["moved"], 0)
        self.assertTrue(p.exists())

    def test_checksum_optional(self):
        a = self.file("raw/a.edf")
        r = execute_direct_plan(self.plan([self.row(a, "sub-01/a.edf")]), verify=True)
        events = [json.loads(line) for line in Path(r["manifest"]).read_text().splitlines()]
        self.assertEqual(len(events[1]["sha256"]), 64)

    def test_collisions_and_cross_root_are_rejected(self):
        a, b = self.file("raw/a.edf"), self.file("raw/b.edf")
        with self.assertRaisesRegex(DirectPlanError, "already exists"):
            self.plan([self.row(a, b)])
        with self.assertRaisesRegex(DirectPlanError, "same path"):
            self.plan([self.row(a, "out/a.edf"), self.row(b, "out/a.edf")])
        with self.assertRaisesRegex(DirectPlanError, "outside"):
            self.plan([self.row(a, self.root.parent / "a.edf")])
        with self.assertRaisesRegex(DirectPlanError, "Extension"):
            self.plan([self.row(a, "out/a.tsv")])
        self.assertTrue(a.is_file() and b.is_file())

    def test_symlink_is_rejected(self):
        a = self.file("raw/a.edf")
        outside = self.root.parent / "outside"
        outside.mkdir()
        try:
            (self.root / "link").symlink_to(outside, target_is_directory=True)
        except OSError:
            self.skipTest("symlinks unavailable")
        with self.assertRaisesRegex(DirectPlanError, "link|junction"):
            self.plan([self.row(a, "link/a.edf")])

    def test_changed_source_blocks_before_any_mutation(self):
        a = self.file("raw/a.edf")
        plan = self.plan([self.row(a, "out/a.edf")])
        a.write_bytes(b"new content")
        with self.assertRaisesRegex(DirectPlanError, "changed"):
            execute_direct_plan(plan)
        self.assertFalse((self.root / AUDIT_REL).exists())
        self.assertTrue(a.exists())

    def test_cancel_rolls_back_and_leaves_journal(self):
        a, b = self.file("raw/a.edf"), self.file("raw/b.edf")
        plan = self.plan([self.row(a, "out/a.edf"), self.row(b, "out/b.edf")])
        called = []
        def mover(s, t):
            move_no_replace(s, t)
            called.append((s, t))
        r = execute_direct_plan(plan, cancelled=lambda: bool(called), mover=mover)
        self.assertEqual(r["status"], "cancelled")
        self.assertEqual(r["moved"], 0)
        self.assertEqual(r["rolled_back"], 1)
        self.assertTrue(a.exists() and b.exists())
        self.assertTrue(Path(r["manifest"]).exists())
        self.assertFalse((self.root / "out").exists())

    def test_failure_does_not_overwrite_new_target(self):
        a, b = self.file("raw/a.edf"), self.file("raw/b.edf")
        plan = self.plan([self.row(a, "out/a.edf"), self.row(b, "out/b.edf")])
        def mover(s, t):
            move_no_replace(s, t)
            if s == a:
                (self.root / "out/b.edf").write_bytes(b"external")
        r = execute_direct_plan(plan, mover=mover)
        self.assertEqual(r["status"], "failed")
        self.assertEqual(r["rolled_back"], 1)
        self.assertEqual((self.root / "out/b.edf").read_bytes(), b"external")
        self.assertTrue(a.exists() and b.exists())

    def test_linked_components_cannot_be_separated(self):
        a = self.file("raw/scan.nii.gz")
        b = self.file("raw/scan.json")
        with self.assertRaisesRegex(DirectPlanError, "must move together"):
            self.plan([self.row(a, "anat/t1.nii.gz"), self.row(b, "", False)])
        with self.assertRaisesRegex(DirectPlanError, "inconsistent target"):
            self.plan([self.row(a, "anat/t1.nii.gz"), self.row(b, "anat/different.json")])
        p = self.plan([self.row(a, "anat/t1.nii.gz"), self.row(b, "anat/t1.json")])
        self.assertEqual(len(p["entries"]), 2)
        c = self.file("raw/linked.vhdr")
        with self.assertRaisesRegex(DirectPlanError, "companion-aware"):
            self.plan([self.row(c, "eeg/linked.vhdr")])

    def test_case_only_move_requires_review(self):
        a = self.file("raw/A.edf")
        with self.assertRaisesRegex(DirectPlanError, "Case-only"):
            self.plan([self.row(a, "raw/a.edf")])

    def test_root_reserved_audit_and_file_parent_collisions(self):
        a,b = self.file("raw/a.edf"), self.file("raw/b.edf")
        with self.assertRaisesRegex(DirectPlanError, "audit files"):
            self.plan([self.row(a, str(AUDIT_REL / "a.edf"))])
        with self.assertRaisesRegex(DirectPlanError, "file and a directory"):
            self.plan([self.row(a, "out/a.edf"), self.row(b, "out/a.edf/b.edf")])

if __name__ == "__main__":
    unittest.main()
