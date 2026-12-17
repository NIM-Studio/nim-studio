"""Background metadata inventory; extraction is independent of GUI state."""
from time import monotonic
from nim_studio.core.compat import Counter
from nim_studio.modules.metadata_builder.extraction import MetadataExtractionMixin
from nim_studio.services.research_metadata import make_entry, candidate_header, extension
from nim_studio.services.assessment import walk_files
try:
    from PySide6.QtCore import QThread, Signal
except ImportError:
    from PySide2.QtCore import QThread, Signal


class MetadataScanCancelled(Exception):
    pass


class MetadataScanner(MetadataExtractionMixin):
    progress_callback = None
    interruption_check = None

    def check_cancelled(self):
        if self.interruption_check and self.interruption_check():
            raise MetadataScanCancelled()

    def scan(self, root, summary):
        self._sidecar_cache = {}

        scan_errors = []
        inventory = []
        research_headers = {}
        header_reads = json_files = 0
        last_report = monotonic()

        def report(force=False):
            nonlocal last_report
            if self.progress_callback and (force or monotonic() - last_report >= .2):
                self.progress_callback((len(inventory), len(summary["subjects"]), json_files, header_reads))
                last_report = monotonic()
        # Reuse the Transformer detector only where standardized participant paths do not already describe the source.
        from nim_studio.services.shared_inventory import proposals
        from nim_studio.services.assessment import entities
        from nim_studio.services.transformer_scan import ScanCancelled
        inferred = {}
        try:
            inferred, inference_errors = proposals(root, walk_files, self.interruption_check or (lambda: False))
            scan_errors.extend(inference_errors)
        except ScanCancelled:
            raise MetadataScanCancelled()
        except Exception as exc:
            summary["inferred_inventory_error"] = str(exc)
        summary["inferred_inventory"] = {p: r for p, r in inferred.items() if not entities(p)}
        for file_path, file_stat in walk_files(root, scan_errors):
            self.check_cancelled()
            inventory.append(make_entry(file_path.relative_to(root), file_stat.st_size))
            if file_path.relative_to(root).parts[0] in {"derivatives", "sourcedata", "code", "stimuli", "phenotype"}:
                report()
                continue

            row = self.infer_metadata_scan_row(root, file_path)
            candidate = summary["inferred_inventory"].get(row["relative_path"])
            if candidate:
                for key in ("participant_id", "session_id", "datatype", "suffix", "task", "run"):
                    if candidate[key] not in ("", "n/a", "unknown"):
                        row[key] = candidate[key]
                row["identity_source"] = "Transformer proposal; review required"
            if extension(file_path.name) in {".edf", ".bdf", ".vhdr", ".snirf", ".nwb", ".tif", ".tiff", ".ome.tif", ".ome.tiff"}:
                research_headers[row["relative_path"]] = candidate_header(file_path)

            if file_path.suffix.lower() == ".json":
                existing_json = self.load_existing_sidecar_json_for_file(file_path, root)
            else:
                from nim_studio.services.metadata_sources import inherited_metadata
                existing_json = inherited_metadata(root, file_path, self._sidecar_cache)
            nifti_metadata, nifti_sources = self.extract_nifti_bids_metadata(file_path)
            dicom_metadata, dicom_sources = self.extract_dicom_bids_metadata(file_path)
            filename_metadata, filename_sources = self.extract_filename_bids_metadata(row)
            if candidate:
                filename_sources = {key: "Transformer proposal; review required" for key in filename_metadata}
            header_reads += int(bool(nifti_metadata or dicom_metadata or research_headers.get(row["relative_path"], ({}, ""))[0]))
            json_files += int(file_path.suffix.lower() == ".json")

            merged, sources = self.merge_bids_metadata_with_sources([
                (filename_metadata, filename_sources),
                (nifti_metadata, nifti_sources),
                (dicom_metadata, dicom_sources),
                (existing_json, {k: "existing_json" for k in existing_json.keys()})
            ])

            required, recommended = self.get_bids_requirements_for_row(row)
            missing_required = [field for field in required if self.is_missing_metadata_value(merged.get(field))]
            missing_recommended = [field for field in recommended if self.is_missing_metadata_value(merged.get(field))]

            row["existing_json_detected"] = "yes" if existing_json else "no"
            row["bids_metadata"] = merged
            row["metadata_sources"] = sources
            row["required_fields"] = required
            row["recommended_fields"] = recommended
            row["missing_required_fields"] = missing_required
            row["missing_recommended_fields"] = missing_recommended
            row["manual_review_required"] = "yes"

            summary["scans"].append(row)

            if file_path.suffix.lower() == ".json":
                summary["existing_jsons"].append(row["relative_path"])

            if row["extension"] in [".nii", ".nii.gz"]:
                summary["nifti_files"] += 1
                for key, value in nifti_metadata.items():
                    summary["header_availability"]["nifti"][key] += 1
                    if value not in [None, "", "n/a"]:
                        summary["header_values"].setdefault(key, Counter())[str(value)] += 1

            if self.is_dicom_candidate(file_path):
                if dicom_metadata:
                    summary["dicom_files"] += 1
                    for key, value in dicom_metadata.items():
                        summary["header_availability"]["dicom"][key] += 1
                        if value not in [None, "", "n/a"]:
                            summary["header_values"].setdefault(key, Counter())[str(value)] += 1

            subject = row.get("participant_id", "")
            if subject:
                entry = summary["subjects"].setdefault(subject, {
                    "sessions": set(),
                    "datatypes": set(),
                    "tasks": set(),
                    "acqs": set(),
                    "runs": set(),
                    "files_detected": 0
                })
                entry["files_detected"] += 1
                for key, target in [
                    ("session_id", "sessions"),
                    ("datatype", "datatypes"),
                    ("task", "tasks"),
                    ("acq", "acqs"),
                    ("run", "runs")
                ]:
                    value = row.get(key, "")
                    if value and value != "n/a":
                        entry[target].add(value)

            session_key = row.get("session_id", "")
            if subject and session_key and session_key != "n/a":
                summary["sessions"].setdefault((subject, session_key), {
                    "participant_id": subject,
                    "session_id": session_key,
                    "datatypes": set(),
                    "tasks": set(),
                    "files_detected": 0
                })
                summary["sessions"][(subject, session_key)]["files_detected"] += 1
                if row.get("datatype") != "n/a":
                    summary["sessions"][(subject, session_key)]["datatypes"].add(row["datatype"])
                if row.get("task") != "n/a":
                    summary["sessions"][(subject, session_key)]["tasks"].add(row["task"])

            if row.get("datatype") not in ["", "n/a"]:
                summary["datatypes"][row["datatype"]] += 1
            if row.get("task") not in ["", "n/a"]:
                summary["tasks"].add(row["task"])
            if row.get("acq") not in ["", "n/a"]:
                summary["acqs"].add(row["acq"])
            if row.get("run") not in ["", "n/a"]:
                summary["runs"].add(row["run"])
            if row.get("suffix") not in ["", "n/a"]:
                summary["suffixes"].add(row["suffix"])

            for field in missing_required:
                summary["validation"]["missing_required"][field] += 1
            for field in missing_recommended:
                summary["validation"]["missing_recommended"][field] += 1

            template_name = self.infer_modality_json_template_name(row)
            if template_name:
                template = summary["modality_json_templates"].setdefault(template_name, {
                    "datatype": row.get("datatype", "n/a"),
                    "suffix": row.get("suffix", "n/a"),
                    "task": row.get("task", "n/a"),
                    "files_detected": 0,
                    "metadata_candidates": [],
                    "missing_required_fields": set(),
                    "missing_recommended_fields": set()
                })
                template["files_detected"] += 1
                template["metadata_candidates"].append(merged)
                template["missing_required_fields"].update(missing_required)
                template["missing_recommended_fields"].update(missing_recommended)

            report()
        self.check_cancelled()
        report(force=True)
        return summary, inventory, scan_errors, research_headers


class MetadataScanWorker(QThread):
    completed = Signal(object)
    failed = Signal(str)
    cancelled = Signal()
    progress = Signal(object)

    def __init__(self, root, summary, parent=None):
        super().__init__(parent)
        self.root, self.summary = root, summary

    def run(self):
        try:
            scanner = MetadataScanner()
            scanner.interruption_check = self.isInterruptionRequested
            scanner.progress_callback = self.progress.emit
            result = scanner.scan(self.root, self.summary)
            if self.isInterruptionRequested():
                self.cancelled.emit()
            else:
                self.completed.emit(result)
        except MetadataScanCancelled:
            self.cancelled.emit()
        except Exception as exc:
            self.failed.emit(str(exc))
