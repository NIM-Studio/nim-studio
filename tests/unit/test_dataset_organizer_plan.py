import json
import tempfile
import unittest
from pathlib import Path
from nim_studio.modules.dataset_setup.plan import dataset_plan, bids_labels
from nim_studio.standards.bids_modalities import BIDS_MODALITIES

class DatasetOrganizerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
    def test_custom_labels_and_independent_coverage(self):
        from nim_studio.modules.dataset_setup.design import participant_labels
        self.assertEqual(participant_labels("A7, sub-PILOT", 2, 3), ["sub-A7", "sub-PILOT"])
        p = dataset_plan(self.root, ["CTRL", "PAT"], modalities=["anat","func"],
            cohort_subjects={"CTRL":["C1","C2"],"PAT":["P7"]}, sessions=["BL","FU"],
            coverage={("CTRL","*","ses-FU","*"):False,("CTRL","sub-C2","ses-FU","func"):True},
            acquisition_configs={"func":{"task":"rest","acq":"fast","runs":2}})
        self.assertIn("sub-C2_ses-FU_task-rest_acq-fast_run-02_bold.nii.gz [virtual]",p.render())
        p.apply()
        self.assertFalse((self.root/"data/CTRL/rawbids/sub-C1/ses-FU").exists())
        self.assertTrue((self.root/"data/CTRL/rawbids/sub-C2/ses-FU/func").is_dir())
        self.assertTrue((self.root/"data/PAT/rawbids/sub-P7/ses-FU/anat").is_dir())
        self.assertFalse(list(self.root.rglob("*.nii.gz")))

    def test_study_exact_plan(self):
        p = dataset_plan(self.root, ["FTD"], modalities=["anat","pet","phenotype","eyetrack"],
            subjects=["001","002"], sessions=["BL","M032"], modality_subjects={"pet":["001"]},
            source=True, derivatives=True, pipelines=["atlases"])
        self.assertIn("rawbids/", p.render())
        self.assertFalse((self.root/"data").exists())
        p.apply()
        b=self.root/"data/FTD"
        self.assertEqual(json.loads((b/"dataset_description.json").read_text())["DatasetType"],"study")
        self.assertEqual(json.loads((b/"rawbids/dataset_description.json").read_text())["DatasetType"],"raw")
        self.assertTrue((b/"rawbids/sub-001/ses-M032/pet").is_dir())
        self.assertFalse((b/"rawbids/sub-002/ses-M032/pet").exists())
        self.assertTrue((b/"rawbids/phenotype").is_dir())
        self.assertTrue((b/"sourcedata/eyetrack").is_dir())
        self.assertTrue((b/"derivatives/atlases").is_dir())
        self.assertEqual((b/"rawbids/participants.tsv").read_text(),"participant_id\n")
        self.assertEqual({x.relative_to(self.root).parts for x in self.root.rglob("*")}, (p.directories|p.files.keys())-{()})
    def test_standalone(self):
        p=dataset_plan(self.root,["dataset"],package=False,modalities=["anat"],subjects=["a"])
        p.apply()
        self.assertTrue((self.root/"dataset/sub-a/anat").is_dir())
    def test_legacy_and_preservation(self):
        p=dataset_plan(self.root,["old"],legacy=True,subjects=["001"])
        p.apply()
        f=self.root/"data/old/raw_bids/participants.tsv"
        f.write_text("participant_id\nsub-001\n")
        prior=f.stat().st_mtime_ns
        dataset_plan(self.root,["old"],legacy=True,mode="extend",modalities=["eeg"],subjects=["001"]).apply()
        self.assertEqual(f.stat().st_mtime_ns,prior)
        with self.assertRaises(ValueError): dataset_plan(self.root,["old"],mode="extend")
    def test_modes_and_label_checks(self):
        for bad in ["../escape","a/b","sub-A_B"]:
            with self.assertRaises(ValueError): bids_labels([bad],"sub")
        with self.assertRaises(ValueError): dataset_plan(self.root,["x"],mode="extend")
        with self.assertRaises(ValueError): dataset_plan(self.root,["x"],mode="add")
        with self.assertRaises(ValueError): dataset_plan(self.root,["A","a"])
    def test_tooltip_content_preserved(self):
        for item in BIDS_MODALITIES.values():
            label, marker, description=item.partition(" (")
            self.assertTrue(label and marker and description.endswith(")"))
            self.assertNotIn("(",label)
