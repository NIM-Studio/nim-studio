"""Tests use synthetic paths/headers only. No acquisition content is transformed."""
from pathlib import Path
import tempfile
import unittest
import struct
import gzip

from nim_studio.services.dataset_intelligence import (
    identify_source, normalized_pattern, enhance_detection, group_inventory,
    group_rule_preview, route_blocker, preserved_source_path, header_evidence,
)
from nim_studio.services.transformer_scan import scan_rows, architecture_data
from nim_studio.services.transformer_external import probe_bidscoin, filename_preflight


class FixtureDetector:
    def detect_transformer_file(self, path, allowed):
        from nim_studio.services.transformer_scan import legacy_entity
        return dict(source_path=path, modality="unknown", suffix="unknown", extension=".tsv.gz" if path.name.endswith(".tsv.gz") else path.suffix,
            subject=legacy_entity(path, "sub"), session=legacy_entity(path, "ses"), task="", run="",
            status="review", confidence=20, warning="Fixture", detection_rule="fixture")

    def build_transformer_proposed_path(self, root, d):
        name = f"sub-{d['subject'] or 'unknown'}_ses-{d['session'] or 'unknown'}"
        if d.get("task"):
            name += "_task-" + d["task"]
        if d.get("run"):
            name += "_run-" + d["run"]
        if d.get("recording"):
            name += "_recording-" + d["recording"]
        base = root / ("sub-"+(d["subject"] or "unknown"))
        if d["session"]:
            base /= "ses-"+d["session"]
        return base / d["modality"] / (name+"_"+d["suffix"]+d["extension"])


class IntelligenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "raw"
        self.root.mkdir()
        self.output = self.root.parent / "bids"

    def file(self, relative, contents):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(contents)
        return path

    def scan(self, paths):
        evidence = {}
        rows, errors = scan_rows([self.root], self.output, FixtureDetector(),
            lambda root, errors: ((p, None) for p in paths), evidence_by_path=evidence)
        self.assertFalse(errors)
        return rows, evidence

    def test_family_header_evidence_and_no_payload_leak(self):
        beh = self.file("bhv/1_raw/sub_01/ses_1/sub_01_SHAM_1_1_probe_2024_Apr_26_1003.csv",
                        b"trial,response,accuracy\n1,SECRET PARTICIPANT VALUE,1\n")
        eye = self.file("eye/sub_01/ses_1/gaze.asc", b"** EYELINK export\nSTART\nSAMPLES\n")
        eeg = self.file("eeg/sub_01/ses_1/record.fif", struct.pack(">iiii",100,31,20,0)+b"\x00"*32)
        rows, ev = self.scan([beh, eye, eeg])
        self.assertEqual([ev[str(p)].family for p in (beh, eye, eeg)], ["beh", "eye", "eeg"])
        self.assertIn("trial", ev[str(beh)].header)
        self.assertNotIn("SECRET", repr(ev))
        self.assertIn("EyeLink", ev[str(eye)].format)
        self.assertEqual(ev[str(eeg)].format, "FIFF")
        self.assertEqual(rows[0][5], "beh")
        self.assertIn("conversion deferred", rows[0][15])
        self.assertEqual(rows[1][5], "eeg")
        self.assertEqual(rows[2][5], "eeg")
        self.assertTrue(route_blocker(rows[2]))
        self.assertFalse(self.output.exists())

    def test_patterns_preserve_condition_but_group_participant_session_and_timestamp(self):
        a = normalized_pattern("bhv/sub_01/ses_1/sub_01_SHAM_1_1_probe_2024_Apr_26_1003.csv")
        b = normalized_pattern("bhv/sub_20/ses_2/sub_20_SHAM_3_1_probe_2025_Jun_05_1205.csv")
        self.assertEqual(a,b)
        self.assertNotEqual(a,b.replace("SHAM","tACS"))

    def test_6393_file_fixture_groups_without_per_file_review(self):
        paths=[]
        # Three modality families with exact observed counts; generated
        # naming and headers are deliberately simple, not participant data.
        for family, count, ext, contents in (
            ("bhv",218,"csv",b"trial,response\n1,2\n"),
            ("eeg",4651,"fif",b"not a verified recording"),
            ("eye",1524,"asc",b"** EYELINK ASCII\nSAMPLES\n"),
        ):
            for i in range(count):
                paths.append(self.file(f"{family}/sub_{i%20+1:02d}/ses_{i%2+1}/record_{i}.{ext}", contents))
        rows, ev = self.scan(paths)
        groups = group_inventory(rows,[self.root],ev)
        self.assertEqual(len(rows),6393)
        self.assertEqual(len(groups),3)
        counts = {e.family:len(ids) for e,ids in groups}
        self.assertEqual(counts, {"beh":218,"eeg":4651,"eye":1524})
        self.assertEqual(sorted(i for _, ids in groups for i in ids),list(range(6393)))
        self.assertFalse(self.output.exists())

    def test_column_signatures_and_derived_path_are_separate(self):
        a=self.file("bhv/sub_01/ses_1/log_1.csv",b"trial,response\n1,2\n")
        b=self.file("bhv/sub_02/ses_1/log_2.csv",b"trial,response,accuracy\n1,2,1\n")
        c=self.file("eeg/processed/sub_01/ses_1/record.fif",b"not verified")
        rows, ev = self.scan([a,b,c])
        self.assertEqual(len(group_inventory(rows,[self.root],ev)),3)
        self.assertEqual(ev[str(c)].layer,"derived candidate")
        self.assertEqual(rows[2][5],"sourcedata/vendor")

    def test_group_source_preserves_all_original_paths_and_is_not_approval(self):
        a = self.file("eye/sub_01/ses_1/foo.asc",b"EYELINK")
        b = self.file("eye/sub_02/ses_1/foo.asc",b"EYELINK")
        rows, _ = self.scan([a,b])
        result=group_rule_preview(rows,[0,1],[self.root],self.output,FixtureDetector().build_transformer_proposed_path,route="source")
        for i,path in enumerate([a,b]):
            self.assertEqual(Path(result[i][13]),preserved_source_path(self.output,path,[self.root]))
            self.assertEqual(result[i][2],"review")
            self.assertFalse(route_blocker(result[i]))
            self.assertEqual(rows[i][5],"beh")
        self.assertNotEqual(result[0][13],result[1][13])

    def test_regex_rule_requires_every_match_preserves_variable_ids(self):
        paths=[self.file(f"bhv/sub_{i:02}/ses_1/sub_{i:02}_run{i}.tsv",b"trial\tresponse\n1\t2\n") for i in range(1,3)]
        rows,_=self.scan(paths)
        build=FixtureDetector().build_transformer_proposed_path
        good=group_rule_preview(rows,[0,1],[self.root],self.output,build,route="beh",task="probe",
            capture=r"sub_(?P<subject>[0-9]+)_run(?P<run>[0-9]+)\.tsv")
        self.assertEqual([good[0][6],good[1][6]],["01","02"])
        self.assertEqual([good[0][9],good[1][9]],["1","2"])
        self.assertFalse(route_blocker(good[0]))
        with self.assertRaises(ValueError):
            group_rule_preview(rows,[0,1],[self.root],self.output,build,route="beh",capture=r"sub_(?P<subject>01).*")
        self.assertEqual(rows[0][9],"01")

    def test_eye_physio_requires_explicit_recording_and_conversion(self):
        path=self.file("eye/sub_01/ses_1/gaze.asc",b"EYELINK")
        rows,_=self.scan([path])
        build=FixtureDetector().build_transformer_proposed_path
        with self.assertRaises(ValueError):
            group_rule_preview(rows,[0],[self.root],self.output,build,route="eeg-physio",task="probe")
        rule=group_rule_preview(rows,[0],[self.root],self.output,build,route="eeg-physio",task="probe",recording="eye1")[0]
        self.assertIn("recording-eye1_physio",rule[12])
        self.assertEqual(rule[11],".asc")
        self.assertIn("conversion deferred",rule[15])
        self.assertTrue(route_blocker(rule))
        self.assertFalse(self.output.exists())

    def test_event_header_and_nifti_header(self):
        tsv=self.file("eeg/sub_01/ses_1/task.tsv",b"onset\tduration\n0\t1\n")
        rows,ev=self.scan([tsv])
        self.assertEqual(ev[str(tsv)].role,"event table candidate")
        self.assertEqual(rows[0][5:6],["eeg"])
        self.assertEqual(rows[0][10],"events")
        header=bytearray(352)
        struct.pack_into("<i", header,0,348)
        struct.pack_into("<8h",header,40,4,8,8,8,5,1,1,1)
        header[344:348]=b"n+1\x00"
        p=self.file("anat/test.nii",header)
        self.assertIn("(8, 8, 8, 5)",header_evidence(p,".nii")[2])

    def test_automatic_cross_modality_proposed_names_and_transfer_block(self):
        edf=bytearray(b" "*512)
        edf[:8]=b"0       "
        edf[252:256]=b"2   "
        edf[256:288]=b"F3              F4              "
        paths=[
            self.file("recordings/sub_01/ses_1/sub_01_task-rest_run-01_eeg.edf",edf),
            self.file("bhv/sub_01/ses_1/sub_01_task-rest_run-01_events.csv", b"onset,duration,trial_type\n1,2,go\n"),
            self.file("eye/sub_01/ses_1/sub_01_task-rest_run-01_eye.asc",b"EYELINK\nSTART\nSAMPLES\n"),
            self.file("bhv/sub_02/ses_1/sub_02_task-probe_run-01.csv",b"trial,response\n1,2\n"),
        ]
        rows, evidence=self.scan(paths)
        self.assertEqual(evidence[str(paths[0])].family,"eeg")
        self.assertEqual([r[5] for r in rows],["eeg","eeg","eeg","beh"])
        self.assertEqual([r[12] for r in rows],[
            "sub-01_ses-01_task-rest_run-01_eeg.edf",
            "sub-01_ses-01_task-rest_run-01_events.tsv",
            "sub-01_ses-01_task-rest_run-01_recording-eye1_physio.tsv.gz",
            "sub-02_ses-01_task-probe_run-01_beh.tsv"])
        self.assertEqual(rows[0][2],"ok")
        self.assertEqual([r[11] for r in rows],[".edf",".csv",".asc",".csv"])
        self.assertTrue(all(route_blocker(r) for r in rows[1:]))
        self.assertFalse(route_blocker(rows[0]))
        info=architecture_data(rows,[self.root],self.output)
        self.assertEqual(len(info["target"]),4)
        self.assertEqual(info["deferred"],{1,2,3})
        self.assertFalse(info["collisions"])
        self.assertFalse(self.output.exists())

    def test_distinct_timestamps_propose_runs_only_when_unambiguous(self):
        paths=[self.file(f"bhv/sub_01/ses_1/sub_01_SHAM_probe_2024_Apr_26_{t}.csv",
                         b"trial,response\n1,2\n") for t in ("1003","0950")]
        rows,_=self.scan(paths)
        self.assertEqual([r[9] for r in rows],["02","01"])
        self.assertEqual([r[8] for r in rows],["probe","probe"])
        self.assertFalse(architecture_data(rows,[self.root],self.output)["collisions"])
        other=self.file("bhv/sub_01/ses_1/sub_01_other_probe_2024_Apr_26_1003.csv",b"trial,response\n1,2\n")
        rows,_=self.scan(paths+[other])
        self.assertTrue(all(not r[9] for r in rows))
        self.assertEqual(architecture_data(rows,[self.root],self.output)["collisions"],{0,1,2})

    def test_ambiguous_labels_and_substrings(self):
        from nim_studio.services.automatic_proposal import explicit_subject, task_candidate
        self.assertEqual(explicit_subject("Patient01/scan.edf"), ("01",False))
        self.assertEqual(explicit_subject("sub_01/sub-02_file.edf"), ("",True))
        self.assertEqual(task_candidate("interest.csv"),("",False,False))
        self.assertEqual(task_candidate("sub-03_task-rest_run-1.csv"),("rest",True,False))
        self.assertEqual(task_candidate("rest_probe.csv"),("",False,True))

    def test_unmatched_and_conflicting_recordings_do_not_become_raw(self):
        eye=self.file("eeg/sub_01/ses_1/eye.asc",b"EYELINK")
        bad_fiff=self.file("eeg/sub_01/ses_1/rest.fif", b"invalid")
        paths=[eye,bad_fiff]
        rows,_=self.scan(paths)
        for row,path in zip(rows,paths):
            self.assertEqual(row[5],"sourcedata/vendor")
            self.assertEqual(Path(row[13]),preserved_source_path(self.output,path,[self.root]))
        self.assertFalse(self.output.exists())

    def test_existing_physiological_host_preserved(self):
        p=self.file("eeg/sub-01/ses-01/sub-01_ses-01_task-rest_recording-eye1_physio.json",
                    b'{"PhysioType":"eyetrack","RecordedEye":"left"}')
        rows,_=self.scan([p])
        self.assertEqual(rows[0][5],"eeg")
        self.assertEqual(rows[0][10],"physio")
        self.assertIn("recording-eye1_physio.json",rows[0][12])

    def test_in_place_existing_support_data_not_reclassified(self):
        p=self.file("sourcedata/source-1/eeg/sub-01/task-rest_record.fif",
                    struct.pack(">iiii",100,31,20,0)+b"\x00"*32)
        rows,errors=scan_rows([self.root],self.root,FixtureDetector(),
                             lambda *_: ((p,None),),evidence_by_path={})
        self.assertFalse(errors)
        self.assertEqual(rows[0][5],"sourcedata/vendor")
        self.assertEqual(rows[0][2],"ok")
        self.assertEqual(Path(rows[0][13]),p)

    def test_external_results_not_invented(self):
        no=lambda _:None
        self.assertEqual(probe_bidscoin(which=no)["status"],"not installed")
        self.assertEqual(filename_preflight(["sub-01/a"],which=no)["status"],"not installed")
        calls=[]
        def runner(args, input_text, cancelled, timeout):
            calls.append((args,input_text))
            return 0,'{"issues":[{"severity":"warning","code":"X"}]}',""
        result=filename_preflight(["sub-01/eeg/a","sub-01/eeg/a"],which=lambda _: "/local/validator",run=runner)
        self.assertEqual(result["status"],"checked")
        self.assertEqual(result["warnings"],1)
        self.assertEqual(calls[0][1],"/sub-01/eeg/a\n")
        malformed=lambda *args: (0,"not-json","")
        self.assertEqual(filename_preflight(["sub-01/a"],which=lambda _: "/local/validator",run=malformed)["status"],"incomplete")


if __name__ == "__main__":
    unittest.main()
