"""Standard-library tests for the multimodal research checkpoint."""
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from nim_studio.services.research_metadata import (
    BIDS_DATATYPES, FAMILIES, INTERVENTIONS, candidate_header,
    classify, cohort_import, make_entry, read_table, role, schema_catalog, tsv, plan_export_paths
)

class ResearchMetadataTests(unittest.TestCase):
    def test_catalogue_stimulation_never_an_official_datatype(self):
        for key in ("tdcs", "tes", "tms", "neuromodulation", "pharmacology"):
            self.assertIn(key, INTERVENTIONS)
            self.assertNotIn(key, BIDS_DATATYPES)
        for key in ("eeg","pet","mrs","emg","meg","nirs","micr"):
            self.assertIn(key, BIDS_DATATYPES)
        self.assertGreaterEqual(len(FAMILIES),40)

    def test_generic_inventory_classification(self):
        examples={"sub-001/eeg/sub-001_task-rest_eeg.edf":"eeg",
            "source/tdcs/p01.log":"tdcs", "sub-001/pet/a.nii.gz":"pet",
            "data/subject.raw":"custom","data/anonymous.fastq.gz":"genomics",
            "data/sub-01_task-TMS_eeg.edf":"eeg"}
        for path,expected in examples.items():
            self.assertEqual(classify(path)[0],expected)
        e=make_entry("derivatives/sub-01/eeg/record.fif",100)
        self.assertEqual((e.family,e.scope,e.size),("eeg","derivatives",100))
        self.assertEqual(role("sub-01_task-rest_channels.tsv"),"companion/documentation")

    def test_brainvision_and_edf_headers_do_not_read_patient_information(self):
        with TemporaryDirectory() as folder:
            p=Path(folder).resolve()/"test.vhdr"
            p.write_text("Brain Vision Data Exchange Header File Version 1.0\nSamplingInterval=2000\nNumberOfChannels=32\nPatientName=Private Name")
            result,_=candidate_header(p)
            self.assertEqual(result,{"SamplingFrequency":500.0,"ChannelCount":32})
            edf=Path(folder).resolve()/"test.edf"
            h=bytearray(b" "*256)
            h[8:88]=b"Private Name".ljust(80)
            h[236:244]=b"2".ljust(8)
            h[244:252]=b"1".ljust(8)
            h[252:256]=b"1".ljust(4)
            edf.write_bytes(h+b" "*216+b"256".ljust(8)+b" "*32)
            before=edf.read_bytes()
            fields,status=candidate_header(edf)
            self.assertEqual(fields["RecordingDuration"],2)
            self.assertEqual(fields["SamplingFrequency"],256)
            self.assertNotIn("Private",json.dumps(fields))
            self.assertEqual(before,edf.read_bytes())
            edf.write_bytes(b"bad")
            self.assertEqual(candidate_header(edf)[0],{})

    def test_unknown_format(self):
        self.assertEqual(candidate_header("missing.vendor")[0],{})

    def test_cohort_import_preserves_zeros_and_requires_explicit_matches(self):
        with TemporaryDirectory() as folder:
            p=Path(folder).resolve()/"cohort.tsv"
            p.write_text("ID\tgroup\n001\tHC\n002\tFTD\n")
            cols,rows=read_table(p)
            self.assertEqual(rows[0]["ID"],"001")
            result=cohort_import(rows,"ID",["sub-001","sub-002"])
            self.assertEqual(result["sub-001"]["group"],"HC")
            with self.assertRaises(ValueError): cohort_import(rows,"ID",["sub-001"])
            with self.assertRaises(ValueError): cohort_import(rows+rows,"ID",["sub-001","sub-002"])
            self.assertEqual(tsv([{"participant_id":"sub-001","group":"HC"}],["participant_id","group"]),"participant_id\tgroup\nsub-001\tHC\n")

    def test_export_plan_protects_existing_and_pairs(self):
        with TemporaryDirectory() as folder:
            source=Path(folder).resolve()/"bids"; source.mkdir()
            review=Path(folder).resolve()/"review"
            names=["participants.tsv","participants.json","nim_interventions.tsv"]
            result=plan_export_paths(names,review,source,True)
            self.assertEqual(result["participants.tsv"],source/"participants.tsv")
            self.assertEqual(result["nim_interventions.tsv"],review/"nim_interventions.tsv")
            (source/"participants.tsv").write_text("existing")
            self.assertEqual(plan_export_paths(names,review,source,True)["participants.json"],review/"participants.json")
            with self.assertRaises(ValueError): plan_export_paths(names,source/"review",source)
            with self.assertRaises(ValueError): plan_export_paths(["../bad"],review,source)

    def test_official_schema_catalog_reader(self):
        with TemporaryDirectory() as folder:
            p=Path(folder).resolve()/"schema.json"
            p.write_text(json.dumps({"bids_version":"1.11.2","objects":{"metadata":{"TaskName":{"name":"TaskName","description":"Example"}}}}))
            version,defs=schema_catalog(p)
            self.assertEqual(version,"1.11.2")
            self.assertIn("TaskName",defs)
            p.write_text("{}")
            with self.assertRaises(ValueError): schema_catalog(p)

if __name__=="__main__":
    unittest.main()
