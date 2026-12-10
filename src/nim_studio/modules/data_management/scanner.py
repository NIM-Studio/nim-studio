"""Extracted beta methods; shared application state retained for compatibility."""
from nim_studio.core.compat import Counter, Path, QMessageBox, json, os, re


class DataManagementScannerMixin:
    def empty_data_management_summary(self):
        return {
            "root": "",
            "dataset_type": "unknown",
            "files": [],
            "subjects": set(),
            "sessions": set(),
            "datatypes": Counter(),
            "tasks": set(),
            "suffixes": Counter(),
            "json_files": set(),
            "nifti_files": set(),
            "dicom_files": set(),
            "sidecar_pairs": {},
            "empty_folders": [],
            "derivatives": set(),
            "analysis_dirs": set(),
            "output_dirs": set(),
            "metadata_files": set(),
            "dataset_description": {},
            "derivative_descriptions": {},
            "bids_like_files": 0,
            "non_bids_like_files": 0,
            "total_size_bytes": 0,
            "findings": {
                "healthy": [],
                "improve": [],
                "critical": []
            },
            "fair_subscores": {},
            "fair_scores": {},
            "health_scores": {}
        }

    def scan_data_management_root(self):
        return self.start_dm_assessment()

    def scan_legacy_data_management_root(self):
        root_text = self.dm_root_path.text().strip()
        if not root_text:
            try:
                root = self.get_study_root()
            except Exception:
                QMessageBox.warning(self, "Root missing", "Please select a project or dataset root.")
                return
        else:
            root = Path(root_text).expanduser()

        if not root.exists() or not root.is_dir():
            QMessageBox.warning(self, "Invalid root", "The selected root folder does not exist.")
            return

        summary = self.empty_data_management_summary()
        summary["root"] = str(root)
        summary["dataset_type"] = self.infer_dm_dataset_type(root)

        for folder in root.rglob("*"):
            if folder.is_dir() and not any(folder.iterdir()):
                summary["empty_folders"].append(str(folder.relative_to(root)).replace(os.sep, "/"))

        for file_path in root.rglob("*"):
            if not file_path.is_file():
                continue
            if any(part.startswith(".") for part in file_path.parts):
                continue

            rel = str(file_path.relative_to(root)).replace(os.sep, "/")
            ext = self.dm_file_extension(file_path)
            size = file_path.stat().st_size if file_path.exists() else 0
            summary["total_size_bytes"] += size

            row = self.dm_infer_file_row(root, file_path)
            summary["files"].append(row)

            if row["participant_id"]:
                summary["subjects"].add(row["participant_id"])
            if row["session_id"] != "n/a":
                summary["sessions"].add(row["session_id"])
            if row["datatype"] != "n/a":
                summary["datatypes"][row["datatype"]] += 1
            if row["task"] != "n/a":
                summary["tasks"].add(row["task"])
            if row["suffix"] != "n/a":
                summary["suffixes"][row["suffix"]] += 1

            if ext == ".json":
                summary["json_files"].add(rel)
                self.dm_try_load_dataset_description(summary, root, file_path)
            if ext in [".nii", ".nii.gz"]:
                summary["nifti_files"].add(rel)
            if self.dm_is_dicom_candidate(file_path):
                summary["dicom_files"].add(rel)

            if self.dm_is_bids_like_file(file_path):
                summary["bids_like_files"] += 1
            else:
                summary["non_bids_like_files"] += 1

            parts_lower = [p.lower() for p in file_path.parts]
            if "derivatives" in parts_lower:
                idx = parts_lower.index("derivatives")
                if len(file_path.parts) > idx + 1:
                    summary["derivatives"].add(file_path.parts[idx + 1])

            for key in ["analysis", "analyses", "stats", "models"]:
                if key in parts_lower:
                    summary["analysis_dirs"].add(key)

            for key in ["results", "figures", "outputs", "manuscript", "publication"]:
                if key in parts_lower:
                    summary["output_dirs"].add(key)

            if file_path.name in [
                "dataset_description.json",
                "participants.tsv",
                "participants.json",
                "sessions.tsv",
                "sessions.json",
                "scans.tsv",
                "scans.json",
                "LICENSE",
                "LICENSE.md",
                "README",
                "README.md",
                "CITATION.cff"
            ]:
                summary["metadata_files"].add(file_path.name)

        self.dm_compute_sidecar_pairs(summary)
        self.dm_compute_assessments(summary)

        self.dm_scan_summary = summary
        self.refresh_data_management_dashboard()

        QMessageBox.information(
            self,
            "Dashboard scan complete",
            f"Detected {len(summary['subjects'])} subject(s), "
            f"{len(summary['sessions'])} session(s), "
            f"{len(summary['files'])} file(s), and "
            f"{len(summary['datatypes'])} datatype(s)."
        )

    def infer_dm_dataset_type(self, root):
        parts = [p.lower() for p in root.parts]
        if "derivatives" in parts:
            return "derivative"
        if (root / "dataset_description.json").exists() and any(p.name.startswith("sub-") for p in root.iterdir() if p.is_dir()):
            return "raw"
        if (root / "derivatives").exists():
            return "study"
        if any(p.name.startswith("sub-") for p in root.iterdir() if p.is_dir()):
            return "raw"
        return "project"

    def dm_file_extension(self, file_path):
        name = file_path.name.lower()
        if name.endswith(".nii.gz"):
            return ".nii.gz"
        if name.endswith(".tsv.gz"):
            return ".tsv.gz"
        return file_path.suffix.lower()

    def dm_infer_file_row(self, root, file_path):
        rel = str(file_path.relative_to(root)).replace(os.sep, "/")
        return {
            "relative_path": rel,
            "filename": file_path.name,
            "participant_id": self.dm_extract_entity(file_path, "sub", from_parts=True),
            "session_id": self.dm_extract_entity(file_path, "ses", from_parts=True) or "n/a",
            "datatype": self.dm_extract_datatype(file_path) or "n/a",
            "suffix": self.dm_extract_suffix(file_path) or "n/a",
            "task": self.dm_extract_entity(file_path, "task") or "n/a",
            "acq": self.dm_extract_entity(file_path, "acq") or "n/a",
            "run": self.dm_extract_entity(file_path, "run") or "n/a",
            "extension": self.dm_file_extension(file_path),
            "size_bytes": file_path.stat().st_size if file_path.exists() else 0
        }

    def dm_extract_entity(self, file_path, entity, from_parts=False):
        pattern = re.compile(rf"(?:^|_){entity}-([A-Za-z0-9+]+)(?=[_.]|$)")
        if from_parts:
            for part in file_path.parts:
                if part.startswith(entity + "-"):
                    return part
        match = pattern.search(file_path.name)
        return match.group(1) if match else ""

    def dm_extract_datatype(self, file_path):
        known = {
            "anat", "func", "dwi", "fmap", "perf", "pet", "eeg", "meg", "ieeg",
            "beh", "physio", "stimuli", "motion", "mrs", "nirs"
        }
        for part in file_path.parts:
            if part in known:
                return part
        return ""

    def dm_extract_suffix(self, file_path):
        name = file_path.name
        for ext in [
            ".nii.gz", ".nii", ".json", ".tsv", ".tsv.gz", ".bval", ".bvec",
            ".edf", ".vhdr", ".vmrk", ".eeg", ".fif", ".set", ".bdf", ".dcm"
        ]:
            if name.endswith(ext):
                name = name[:-len(ext)]
                break
        suffix = name.split("_")[-1]
        if "-" in suffix:
            return ""
        return suffix

    def dm_is_bids_like_file(self, file_path):
        name = file_path.name
        return bool(re.search(r"sub-[A-Za-z0-9]+", str(file_path))) or name in [
            "dataset_description.json", "participants.tsv", "participants.json"
        ]

    def dm_is_dicom_candidate(self, file_path):
        ext = file_path.suffix.lower()
        if ext in [".dcm", ".ima"]:
            return True
        if ext == "" and file_path.is_file():
            return True
        return False

    def dm_try_load_dataset_description(self, summary, root, file_path):
        if file_path.name != "dataset_description.json":
            return

        try:
            data = json.loads(file_path.read_text(encoding="utf-8"))
        except Exception:
            return

        rel = str(file_path.relative_to(root)).replace(os.sep, "/")
        if "/derivatives/" in "/" + rel:
            summary["derivative_descriptions"][rel] = data
        else:
            summary["dataset_description"] = data

    def dm_compute_sidecar_pairs(self, summary):
        json_set = summary["json_files"]
        pairs = {}

        for row in summary["files"]:
            if row["extension"] not in [".nii", ".nii.gz", ".edf", ".vhdr", ".set", ".bdf", ".fif"]:
                continue

            rel = row["relative_path"]
            base = rel
            for ext in [".nii.gz", ".nii", ".edf", ".vhdr", ".set", ".bdf", ".fif"]:
                if base.endswith(ext):
                    base = base[:-len(ext)]
                    break

            sidecar = base + ".json"
            pairs[rel] = sidecar in json_set

        summary["sidecar_pairs"] = pairs
