"""Extracted beta methods; shared application state retained for compatibility."""
from nim_studio.core.compat import Counter, Path, json, os, re
from nim_studio.standards.bids_modalities import BIDS_MODALITIES
from nim_studio.services.research_metadata import BIDS_DATATYPES


class MetadataExtractionMixin:
    def empty_metadata_scan_summary(self):
        return {
            "root": "",
            "dataset_type": "raw",
            "subjects": {},
            "sessions": {},
            "scans": [],
            "datatypes": Counter(),
            "tasks": set(),
            "acqs": set(),
            "runs": set(),
            "suffixes": set(),
            "modality_json_templates": {},
            "existing_jsons": [],
            "nifti_files": 0,
            "dicom_files": 0,
            "header_availability": {
                "nifti": Counter(),
                "dicom": Counter()
            },
            "header_values": {},
            "validation": {
                "missing_required": Counter(),
                "missing_recommended": Counter()
            }
        }

    def infer_dataset_type_from_root(self, root):
        root_name = root.name.lower()
        root_parts = [p.lower() for p in root.parts]

        if "derivatives" in root_parts:
            return "derivative"
        if root_name in ["derivatives", "fmriprep", "freesurfer", "petprep", "qsiprep", "synthstrip", "mriqc"]:
            return "derivative"
        if any(p.name.startswith("sub-") for p in root.iterdir() if p.is_dir()):
            return "raw"
        if any(p.name == "derivatives" for p in root.iterdir() if p.is_dir()):
            return "study"
        return "raw"

    def infer_metadata_scan_row(self, root, file_path):
        try:
            relative = file_path.relative_to(root)
        except Exception:
            relative = Path(file_path.name)

        subject = self.extract_bids_entity_from_path(relative, "sub")
        session = self.extract_bids_entity_from_path(relative, "ses")
        task = self.extract_bids_entity_from_name(file_path.name, "task")
        acq = self.extract_bids_entity_from_name(file_path.name, "acq")
        run = self.extract_bids_entity_from_name(file_path.name, "run")
        desc = self.extract_bids_entity_from_name(file_path.name, "desc")
        space = self.extract_bids_entity_from_name(file_path.name, "space")
        datatype = self.extract_datatype_from_path(relative)
        suffix = self.extract_suffix_from_filename(file_path.name)
        extension = self.get_file_extension(file_path)

        return {
            "relative_path": str(relative).replace(os.sep, "/"),
            "filename": file_path.name,
            "participant_id": f"sub-{subject}" if subject else "",
            "session_id": f"ses-{session}" if session else "n/a",
            "datatype": datatype or "n/a",
            "suffix": suffix or "n/a",
            "task": task or "n/a",
            "acq": acq or "n/a",
            "run": run or "n/a",
            "desc": desc or "n/a",
            "space": space or "n/a",
            "extension": extension or "n/a",
            "absolute_path": str(file_path)
        }

    def extract_bids_entity_from_path(self, file_path, entity):
        pattern = re.compile(rf"{entity}-([A-Za-z0-9]+)")
        for part in file_path.parts:
            match = pattern.match(part)
            if match:
                return match.group(1)
        return ""

    def extract_bids_entity_from_name(self, filename, entity):
        pattern = re.compile(rf"(?:^|_){entity}-([A-Za-z0-9+]+)(?=[_.]|$)")
        match = pattern.search(filename)
        return match.group(1) if match else ""

    def extract_datatype_from_path(self, file_path):
        known = set(BIDS_MODALITIES.keys()) if "BIDS_MODALITIES" in globals() else set([
            "anat", "func", "dwi", "fmap", "perf", "pet", "eeg", "meg", "ieeg", "mrs", "beh", "nirs", "motion"
        ])
        for part in file_path.parts:
            if part in known:
                return part
        return ""

    def extract_suffix_from_filename(self, filename):
        name = filename
        for ext in [
            ".nii.gz", ".nii", ".json", ".tsv", ".tsv.gz", ".bval", ".bvec", ".edf", ".vhdr",
            ".vmrk", ".eeg", ".fif", ".ds", ".set", ".fdt", ".bdf", ".nwb", ".mefd", ".dcm", ".ima"
        ]:
            if name.lower().endswith(ext):
                name = name[: -len(ext)]
                break
        last = name.split("_")[-1]
        if "-" in last:
            return ""
        return last

    def get_file_extension(self, file_path):
        name = file_path.name.lower()
        if name.endswith(".nii.gz"):
            return ".nii.gz"
        if name.endswith(".tsv.gz"):
            return ".tsv.gz"
        return file_path.suffix.lower()

    def infer_modality_json_template_name(self, row):
        datatype = row.get("datatype", "")
        suffix = row.get("suffix", "")
        task = row.get("task", "")
        if datatype not in BIDS_DATATYPES or not suffix or suffix == "n/a":
            return ""
        if suffix in ["bval", "bvec"]:
            return ""
        if suffix in ["events", "channels", "electrodes", "coordsystem", "physio", "stim"]:
            base = suffix
            if task and task != "n/a" and suffix in ["events", "physio", "stim"]:
                return f"task-{task}_{base}.json"
            return f"{base}.json"
        if suffix == "bold" and task and task != "n/a":
            return f"task-{task}_bold.json"
        if suffix in ["eeg", "meg", "ieeg"] and task and task != "n/a":
            return f"task-{task}_{suffix}.json"
        return f"{suffix}.json"

    def is_missing_metadata_value(self, value):
        return value is None or value == "" or value == "n/a" or value == [] or value == {}

    def merge_bids_metadata_with_sources(self, metadata_sources):
        merged = {}
        sources = {}
        for metadata, source_map in metadata_sources:
            if not metadata:
                continue
            for key, value in metadata.items():
                if self.is_missing_metadata_value(value):
                    continue
                merged[key] = value
                sources[key] = source_map.get(key, "unknown") if source_map else "unknown"
        return merged, sources

    def extract_filename_bids_metadata(self, row):
        data = {}
        sources = {}
        if row.get("task") not in ["", "n/a"]:
            data["TaskName"] = row["task"]
            sources["TaskName"] = "filename"
        if row.get("datatype") not in ["", "n/a"]:
            data["BIDSDataType"] = row["datatype"]
            sources["BIDSDataType"] = "folder"
        if row.get("suffix") not in ["", "n/a"]:
            data["BIDSSuffix"] = row["suffix"]
            sources["BIDSSuffix"] = "filename"
        return data, sources

    def load_existing_sidecar_json_for_file(self, file_path, root=None):
        if root is not None and file_path.suffix.lower() != ".json":
            from nim_studio.services.metadata_sources import inherited_metadata
            return inherited_metadata(root, file_path)
        candidates = []
        name = file_path.name
        if name.endswith(".nii.gz"):
            candidates.append(file_path.with_name(name[:-7] + ".json"))
        elif file_path.suffix.lower() != ".json":
            candidates.append(file_path.with_suffix(".json"))
        elif file_path.suffix.lower() == ".json":
            candidates.append(file_path)

        for candidate in candidates:
            if candidate.exists() and candidate.is_file():
                try:
                    value = json.loads(candidate.read_text(encoding="utf-8"))
                    return value if isinstance(value, dict) else {}
                except Exception:
                    return {}
        return {}

    def extract_nifti_bids_metadata(self, file_path):
        metadata = {}
        sources = {}
        if not str(file_path).lower().endswith((".nii", ".nii.gz")):
            return metadata, sources
        try:
            import nibabel as nib
        except ImportError:
            return metadata, sources
        try:
            img = nib.load(str(file_path))
            header = img.header
            zooms = header.get_zooms()
            metadata["ImageShape"] = list(img.shape)
            sources["ImageShape"] = "nifti_header"
            if len(zooms) >= 3:
                metadata["VoxelSize"] = [float(zooms[0]), float(zooms[1]), float(zooms[2])]
                sources["VoxelSize"] = "nifti_header"
            # A fourth axis is not necessarily time. BIDS TR is in seconds.
            _, time_unit = header.get_xyzt_units()
            scale = {"sec": 1.0, "msec": 0.001, "usec": 0.000001}.get(time_unit)
            if scale and len(zooms) >= 4 and float(zooms[3]) > 0 and "_bold.nii" in file_path.name.lower():
                metadata["RepetitionTime"] = float(zooms[3]) * scale
                sources["RepetitionTime"] = "nifti_header_seconds_inferred"
            metadata["NIfTIDataType"] = str(header.get_data_dtype())
            sources["NIfTIDataType"] = "nifti_header"
        except Exception:
            pass
        return metadata, sources

    def is_dicom_candidate(self, file_path):
        suffix = file_path.suffix.lower()
        if suffix in [".dcm", ".ima"]:
            return True
        if suffix == "" and file_path.is_file():
            return True
        return False

    def extract_dicom_bids_metadata(self, file_path):
        metadata = {}
        sources = {}
        if not self.is_dicom_candidate(file_path):
            return metadata, sources
        try:
            import pydicom
        except ImportError:
            return metadata, sources
        try:
            ds = pydicom.dcmread(str(file_path), stop_before_pixels=True, force=True)
        except Exception:
            return metadata, sources

        def add(dicom_attr, bids_key, converter=None):
            if hasattr(ds, dicom_attr):
                value = getattr(ds, dicom_attr)
                if converter:
                    try:
                        value = converter(value)
                    except Exception:
                        return
                if not self.is_missing_metadata_value(value):
                    metadata[bids_key] = value
                    sources[bids_key] = "dicom_header"

        add("Manufacturer", "Manufacturer")
        add("ManufacturerModelName", "ManufacturersModelName")
        add("SoftwareVersions", "SoftwareVersions")
        add("MagneticFieldStrength", "MagneticFieldStrength", lambda x: float(x))
        add("ReceiveCoilName", "ReceiveCoilName")
        add("ScanningSequence", "ScanningSequence")
        add("SequenceVariant", "SequenceVariant")
        add("ScanOptions", "ScanOptions")
        add("SequenceName", "SequenceName")
        add("MRAcquisitionType", "MRAcquisitionType")
        add("RepetitionTime", "RepetitionTime", lambda x: float(x) / 1000.0)
        add("EchoTime", "EchoTime", lambda x: float(x) / 1000.0)
        add("InversionTime", "InversionTime", lambda x: float(x) / 1000.0)
        add("FlipAngle", "FlipAngle", lambda x: float(x))
        add("AcquisitionDuration", "AcquisitionDuration", lambda x: float(x))
        add("BodyPartExamined", "BodyPart")
        add("PixelBandwidth", "PixelBandwidth", lambda x: float(x))
        add("SpacingBetweenSlices", "SpacingBetweenSlices", lambda x: float(x))
        add("SliceThickness", "SliceThickness", lambda x: float(x))
        add("Rows", "DICOMRows", lambda x: int(x))
        add("Columns", "DICOMColumns", lambda x: int(x))

        # PET-oriented DICOM fields. Availability varies strongly by vendor/export.
        if hasattr(ds, "RadiopharmaceuticalInformationSequence"):
            try:
                item = ds.RadiopharmaceuticalInformationSequence[0]
                if hasattr(item, "Radiopharmaceutical"):
                    metadata["TracerName"] = str(item.Radiopharmaceutical)
                    sources["TracerName"] = "dicom_header"
                if hasattr(item, "RadionuclideTotalDose"):
                    metadata["InjectedRadioactivity"] = float(item.RadionuclideTotalDose)
                    sources["InjectedRadioactivity"] = "dicom_header"
                    metadata["InjectedRadioactivityUnits"] = "Bq"
                    sources["InjectedRadioactivityUnits"] = "dicom_header_units"
                if hasattr(item, "RadionuclideHalfLife"):
                    metadata["TracerRadionuclideHalfLife"] = float(item.RadionuclideHalfLife)
                    sources["TracerRadionuclideHalfLife"] = "dicom_header"
            except Exception:
                pass

        return metadata, sources

    def get_bids_requirements_for_row(self, row):
        registry = self.bids_field_registry()
        datatype = row.get("datatype", "n/a")
        suffix = row.get("suffix", "n/a")
        key = (datatype, suffix)
        if key in registry:
            return registry[key].get("required", []), registry[key].get("recommended", [])
        if (datatype, "*") in registry:
            return registry[(datatype, "*")].get("required", []), registry[(datatype, "*")].get("recommended", [])
        return [], []

    def bids_field_registry(self):
        common_mri_recommended = [
            "Manufacturer", "ManufacturersModelName", "DeviceSerialNumber", "StationName",
            "SoftwareVersions", "MagneticFieldStrength", "ReceiveCoilName", "InstitutionName",
            "InstitutionAddress", "InstitutionalDepartmentName", "PulseSequenceType", "ScanningSequence",
            "SequenceVariant", "SequenceName", "MRAcquisitionType", "EchoTime", "FlipAngle"
        ]
        return {
            ("anat", "*"): {
                "required": [],
                "recommended": common_mri_recommended
            },
            ("func", "bold"): {
                "required": ["TaskName", "RepetitionTime"],
                "recommended": common_mri_recommended + [
                    "SliceTiming", "PhaseEncodingDirection", "TotalReadoutTime", "EffectiveEchoSpacing",
                    "TaskDescription", "Instructions", "MultibandAccelerationFactor"
                ]
            },
            ("func", "sbref"): {
                "required": ["TaskName"],
                "recommended": common_mri_recommended + ["PhaseEncodingDirection", "TotalReadoutTime"]
            },
            ("dwi", "dwi"): {
                "required": [],
                "recommended": common_mri_recommended + ["PhaseEncodingDirection", "TotalReadoutTime", "EffectiveEchoSpacing", "B0FieldSource"]
            },
            ("dwi", "sbref"): {
                "required": [],
                "recommended": common_mri_recommended + ["PhaseEncodingDirection", "TotalReadoutTime"]
            },
            ("fmap", "epi"): {
                "required": ["PhaseEncodingDirection"],
                "recommended": common_mri_recommended + ["TotalReadoutTime", "EffectiveEchoSpacing", "IntendedFor", "B0FieldIdentifier"]
            },
            ("fmap", "phasediff"): {
                "required": ["EchoTime1", "EchoTime2"],
                "recommended": ["B0FieldIdentifier", "IntendedFor"] + common_mri_recommended
            },
            ("fmap", "fieldmap"): {
                "required": ["Units"],
                "recommended": ["B0FieldIdentifier", "IntendedFor"] + common_mri_recommended
            },
            ("perf", "asl"): {
                "required": [
                    "ArterialSpinLabelingType", "PostLabelingDelay", "BackgroundSuppression",
                    "M0Type", "TotalAcquiredPairs"
                ],
                "recommended": common_mri_recommended + ["VascularCrushing", "AcquisitionVoxelSize"]
            },
            ("pet", "pet"): {
                "required": [],
                "recommended": [
                    "TracerName", "TracerRadionuclide", "InjectedRadioactivity", "InjectedRadioactivityUnits",
                    "TimeZero", "FrameTimesStart", "FrameDuration", "Manufacturer", "ManufacturersModelName"
                ]
            },
            ("eeg", "eeg"): {
                "required": ["TaskName", "EEGReference", "SamplingFrequency", "PowerLineFrequency", "SoftwareFilters"],
                "recommended": [
                    "Manufacturer", "ManufacturersModelName", "SoftwareVersions", "DeviceSerialNumber",
                    "CapManufacturer", "CapManufacturersModelName", "EEGChannelCount", "RecordingDuration",
                    "RecordingType", "EEGPlacementScheme", "HardwareFilters", "Instructions", "TaskDescription"
                ]
            },
            ("meg", "meg"): {
                "required": [
                    "TaskName", "SamplingFrequency", "PowerLineFrequency", "DewarPosition",
                    "SoftwareFilters", "DigitizedLandmarks", "DigitizedHeadPoints"
                ],
                "recommended": [
                    "Manufacturer", "ManufacturersModelName", "SoftwareVersions", "DeviceSerialNumber",
                    "MEGChannelCount", "MEGREFChannelCount", "RecordingDuration", "RecordingType",
                    "ContinuousHeadLocalization", "HardwareFilters", "Instructions", "TaskDescription"
                ]
            },
            ("ieeg", "ieeg"): {
                "required": ["TaskName", "iEEGReference", "SamplingFrequency", "PowerLineFrequency", "SoftwareFilters"],
                "recommended": [
                    "Manufacturer", "ManufacturersModelName", "SoftwareVersions", "DeviceSerialNumber",
                    "ECOGChannelCount", "SEEGChannelCount", "RecordingDuration", "RecordingType",
                    "iEEGGround", "iEEGPlacementScheme", "HardwareFilters", "Instructions", "TaskDescription"
                ]
            },
            ("physio", "physio"): {
                "required": ["SamplingFrequency", "StartTime", "Columns"],
                "recommended": ["Manufacturer", "ManufacturersModelName", "SoftwareVersions", "DeviceSerialNumber"]
            },
            ("mrs", "*"): {
                "required": [],
                "recommended": [
                    "Manufacturer", "ManufacturersModelName", "MagneticFieldStrength", "EchoTime",
                    "RepetitionTime", "ResonantNucleus", "SpectrometerFrequency"
                ]
            }
        }

    def build_header_availability_text(self):
        summary = getattr(self, "metadata_scan_summary", self.empty_metadata_scan_summary())
        lines = []
        lines.append("Header availability and mapped values")
        lines.append("")
        lines.append(f"NIfTI files detected: {summary.get('nifti_files', 0)}")
        if summary["header_availability"]["nifti"]:
            for key, count in sorted(summary["header_availability"]["nifti"].items()):
                values = summary.get("header_values", {}).get(key, {})
                top_values = ", ".join(f"{v} ({c})" for v, c in values.most_common(3)) if values else ""
                lines.append(f"  {key}: available in {count} file(s)" + (f" | examples: {top_values}" if top_values else ""))
        else:
            lines.append("  No NIfTI header fields detected or nibabel is not installed.")

        lines.append("")
        lines.append(f"DICOM files with readable metadata: {summary.get('dicom_files', 0)}")
        if summary["header_availability"]["dicom"]:
            for key, count in sorted(summary["header_availability"]["dicom"].items()):
                values = summary.get("header_values", {}).get(key, {})
                top_values = ", ".join(f"{v} ({c})" for v, c in values.most_common(3)) if values else ""
                lines.append(f"  {key}: mapped in {count} file(s)" + (f" | examples: {top_values}" if top_values else ""))
        else:
            lines.append("  No DICOM header fields detected or pydicom is not installed.")

        return chr(10).join(lines)

    def build_validation_report_text(self):
        summary = getattr(self, "metadata_scan_summary", self.empty_metadata_scan_summary())
        lines = []
        lines.append("Metadata validation summary")
        lines.append("")
        dataset_missing = self.validate_dataset_description_before_save()
        if dataset_missing:
            lines.append("dataset_description.json missing required fields:")
            for field in dataset_missing:
                lines.append(f"  - {field}")
        else:
            lines.append("dataset_description.json required fields: complete")

        lines.append("")
        missing_required = summary.get("validation", {}).get("missing_required", Counter())
        missing_recommended = summary.get("validation", {}).get("missing_recommended", Counter())

        if missing_required:
            lines.append("Required modality fields missing across scanned files:")
            for field, count in missing_required.most_common():
                lines.append(f"  - {field}: {count} file(s)")
        else:
            lines.append("Required modality fields: no missing required fields detected from current registry")

        lines.append("")
        if missing_recommended:
            lines.append("Recommended fields missing across scanned files:")
            for field, count in missing_recommended.most_common(20):
                lines.append(f"  - {field}: {count} file(s)")
        else:
            lines.append("Recommended fields: no missing recommended fields detected from current registry")

        lines.append("")
        lines.append("Note: Missing recommended fields do not block saving. Missing required modality fields are reported for manual review.")
        return chr(10).join(lines)
