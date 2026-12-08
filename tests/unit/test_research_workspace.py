"""Qt smoke test; runs in NIM Studio's installed Python environment."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
try:
    from PySide6.QtWidgets import QApplication, QWidget
    from nim_studio.modules.metadata_builder.research_view import ResearchWorkspace
except ImportError:
    QApplication = None
from nim_studio.services.research_metadata import make_entry

@unittest.skipIf(QApplication is None, "PySide6 unavailable")
class ResearchWorkspaceTests(unittest.TestCase):
    def test_inventory_and_manual_exports(self):
        app=QApplication.instance() or QApplication([])
        owner=QWidget()
        workspace=ResearchWorkspace(owner)
        with TemporaryDirectory() as folder:
            root=Path(folder)
            entry=make_entry("sub-001/eeg/sub-001_task-rest_eeg.vhdr",100)
            summary={"subjects":{"sub-001":{}}, "scans":[{"relative_path":entry.path,"participant_id":"sub-001","session_id":"n/a","bids_metadata":{"SamplingFrequency":500},"metadata_sources":{"SamplingFrequency":"fixture"}}]}
            workspace.accept_inventory(root,[entry],summary,[])
            workspace.inventory.selectRow(0)
            self.assertEqual(workspace.current_id,entry.path)
            self.assertEqual(workspace.field_table.rowCount()>0,True)
            workspace.include.setChecked(True)
            self.assertIn("nim_recordings.tsv",workspace.output_names())
            self.assertIn("500",workspace.outputs({"nim_recordings.tsv"})["nim_recordings.tsv"])
            workspace.cohort_mode.setCurrentIndex(2)
            workspace.cohort_values["group"]={"sub-001":"HC"}
            workspace.cohort_selected.add("group")
            self.assertEqual(workspace.active_cohort_columns([]),["group"])
            self.assertEqual(workspace.participant_value("sub-001","group","n/a"),"HC")
            workspace.reset()
            self.assertNotIn("nim_recordings.tsv",workspace.output_names())
        owner.close()
        app.processEvents()

if __name__=="__main__":
    unittest.main()
