import tempfile
import unittest
from pathlib import Path
from nim_studio.services.tutorial_safety import is_tutorial_selection


class TutorialSafetyTests(unittest.TestCase):
    def test_backup_exempt_only_inside_active_sample_workspace(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "workspace"
            source = root / "source"
            source.mkdir(parents=True)
            external = Path(temp) / "real_data"
            external.mkdir()
            dest = root / "bids_output"
            self.assertTrue(is_tutorial_selection(root, [source], dest, True))
            self.assertTrue(is_tutorial_selection(root, [source], source, True))
            self.assertFalse(is_tutorial_selection(root, [source], dest, False))
            self.assertFalse(is_tutorial_selection(root, [external], dest, True))
            self.assertFalse(is_tutorial_selection(root, [source, external], dest, True))
            self.assertFalse(is_tutorial_selection(root, [source], external, True))
            self.assertFalse(is_tutorial_selection(root, [""], dest, True))

    def test_symlink_escape_is_not_exempt(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "workspace"
            root.mkdir()
            outside = Path(temp) / "real_data"
            outside.mkdir()
            sample = root / "source"
            try:
                sample.symlink_to(outside, target_is_directory=True)
            except OSError:
                self.skipTest("directory symlinks unavailable")
            self.assertFalse(is_tutorial_selection(root, [sample], root / "bids", True))
            sample.unlink()
            sample.mkdir()
            (root / "out").symlink_to(outside, target_is_directory=True)
            self.assertFalse(is_tutorial_selection(root, [sample], root / "out", True))
