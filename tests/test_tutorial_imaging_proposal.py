"""End-to-end read-only scan of the actual reproducible tutorial fixture."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
import zipfile

from nim_studio.services.transformer_scan import scan_rows, architecture_data
from nim_studio.services.imaging_proposal import session_candidate
from nim_studio.services.dataset_intelligence import group_rule_preview, route_blocker

try:
    from nim_studio.modules.bids_transformer.detection import TransformerDetectionMixin
except ImportError:
    TransformerDetectionMixin = None


class EvidenceOnlyDetector:
    """Neutral detector for isolated service tests (no Qt or BIDS registry)."""
    def detect_transformer_file(self, path, allowed):
        clinical = "Clinical files" in path.parts
        return dict(source_path=path, modality="phenotype" if clinical else "unknown",
                    suffix="phenotype" if clinical else "unknown", extension=path.suffix,
                    subject="unknown", session="", task="", run="", status="review",
                    confidence=20, warning="Fixture", detection_rule="fixture")

    def build_transformer_proposed_path(self, root, d):
        if d["modality"] == "phenotype":
            return root / "phenotype" / d["source_path"].name
        name = "sub-" + d["subject"]
        target = root / name
        if d["session"]:
            name += "_ses-" + d["session"]
            target /= "ses-" + d["session"]
        if d["modality"] == "func" and d["task"]:
            name += "_task-" + d["task"]
        if d.get("direction"):
            name += "_dir-" + d["direction"]
        return target / d["modality"] / (name + "_" + d["suffix"] + d["extension"])


if TransformerDetectionMixin is not None:
    class RealDetector(TransformerDetectionMixin):
        def selected_bep_route_keywords(self):
            return set()

        def get_custom_extension_folders(self):
            return []


class TutorialImagingTests(unittest.TestCase):
    def assert_fixture(self, detector):
        generator_path = Path(__file__).resolve().parents[1] / "scripts" / "build_tutorial_fixture.py"
        spec = importlib.util.spec_from_file_location("tutorial_builder", generator_path)
        generator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(generator)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "fixture.zip"
            generator.build(archive)
            with zipfile.ZipFile(archive) as z:
                z.extractall(root)
            source = root / "source"
            output = root / "bids_output"
            before = {p: p.read_bytes() for p in source.rglob("*") if p.is_file()}
            rows, errors = scan_rows([source], output, detector,
                lambda r, e: ((p, None) for p in sorted(before)), evidence_by_path={})
            self.assertFalse(errors)
            self.assertEqual(len(rows), 29)
            by_name = {Path(r[4]).relative_to(source).as_posix(): r for r in rows}
            expected = {
                "MRI_scans/Structural/T1/Patient01_first_MPRAGE.nii": ("anat", "01", "BL", "T1w"),
                "MRI_scans/Structural/T1/Patient01_month12_MPRAGE.nii": ("anat", "01", "M12", "T1w"),
                "MRI_scans/Structural/T1/p11_first_MPRAGE.nii": ("anat", "11", "BL", "T1w"),
                "MRI_scans/FLAIR/Patient01_baseline_flair.nii": ("anat", "01", "BL", "FLAIR"),
                "Site_A/S002/Baseline/T1_scan.nii": ("anat", "002", "BL", "T1w"),
                "Site_A/S002/FollowUp/T1_scan.nii": ("anat", "002", "FU", "T1w"),
                "Functional/rest/p11/BL/rfMRI.nii": ("func", "11", "BL", "bold"),
                "Diffusion/DWI/p11_first_DTI.nii": ("dwi", "11", "BL", "dwi"),
                "Scanner_exports/gradients/p11_grad.bval": ("dwi", "11", "BL", "dwi"),
                "Diffusion/reverse_PE/p11_baseline_PA.json": ("fmap", "11", "BL", "epi"),
            }
            for path, values in expected.items():
                with self.subTest(path=path):
                    row = by_name[path]
                    self.assertEqual((row[5], row[6], row[7], row[10]), values)
            self.assertIn("_task-rest_bold.nii", by_name["Functional/rest/p11/BL/rfMRI.nii"][12])
            self.assertIn("_dir-PA_epi.json", by_name["Diffusion/reverse_PE/p11_baseline_PA.json"][12])
            self.assertEqual(by_name["Backup/Patient01_MPRAGE_copy.nii"][5], "sourcedata/vendor")
            ambiguous = [r for r in rows if Path(r[4]).name == "scan1.nii"]
            self.assertEqual(len(ambiguous), 2)
            self.assertTrue(all(r[10] == "unknown" and r[2] == "review" for r in ambiguous))
            info = architecture_data(rows, [source], output)
            self.assertEqual(len(info["unknown"]), 2)
            self.assertEqual(info["collision_groups"], 0)
            # If a researcher confirms that the anonymous scans are T1w,
            # the existing group rule can apply that suffix to both.
            fixed = group_rule_preview(rows, sorted(info["unknown"]), [source], output,
                                      detector.build_transformer_proposed_path, route="anat-T1w")
            self.assertEqual(len(fixed), 2)
            self.assertTrue(all(r[5] == "anat" and r[10] == "T1w" and r[2] == "review"
                                and not route_blocker(r) for r in fixed.values()))
            self.assertFalse(output.exists())
            self.assertEqual(before, {p: p.read_bytes() for p in source.rglob("*") if p.is_file()})

    def test_exact_fixture_evidence_only(self):
        self.assert_fixture(EvidenceOnlyDetector())

    @unittest.skipIf(TransformerDetectionMixin is None, "Full BIDS registry unavailable")
    def test_exact_fixture_actual_detector(self):
        self.assert_fixture(RealDetector())

    def test_visit_labels_not_fabricated(self):
        self.assertEqual(session_candidate("participant01/FollowUp/T1.nii"), ("FU", False))
        self.assertEqual(session_candidate("participant01/V1/T1.nii"), ("V1", False))
        self.assertEqual(session_candidate("participant01/BL/scan_month12.nii"), ("", True))
