"""Optional Qt smoke tests; run in the developer virtualenv."""
import unittest
try:
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication
    from nim_studio.modules.bids_transformer.workspace import ArchitectureModel, FrozenDetector
except ImportError:
    ArchitectureModel = None


@unittest.skipIf(ArchitectureModel is None, "PySide6 unavailable")
class TransformerArchitectureQtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import os
        import sys
        if sys.platform.startswith("linux") and not os.environ.get("DISPLAY"):
            os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        cls.app = QApplication.instance() or QApplication([])

    def test_expandable_path_and_collision(self):
        model = ArchitectureModel([
            ("sub-01/ses-01/eeg/a.edf", 0), ("sub-01/ses-01/eeg/a.edf", 1),
            ("sub-02/ses-01/eeg/b.edf", 2),
        ], {0, 1}, {0, 1})
        self.assertEqual(model.rowCount(), 2)
        subject = model.index(0, 0)
        session = model.index(0, 0, subject)
        datatype = model.index(0, 0, session)
        file_index = model.index(0, 0, datatype)
        count = model.index(0, 1, datatype)
        self.assertEqual(file_index.internalPointer().rows, [0, 1])
        self.assertEqual(model.parent(file_index), datatype)
        self.assertEqual(model.data(count, Qt.DisplayRole), "2 · collision")

    def test_real_detector_uses_legacy_labels_without_approval(self):
        from pathlib import Path
        detector = FrozenDetector([], [])
        result = detector.detect_transformer_file(Path("test/eeg/sub_01/ses_1/record.fif"))
        self.assertEqual(result["subject"], "01")
        self.assertEqual(result["session"], "01")
        self.assertEqual(result["status"], "review")
        self.assertEqual(result["modality"], "eeg")
        self.assertIn("FIFF", result["warning"])


if __name__ == "__main__":
    unittest.main()
