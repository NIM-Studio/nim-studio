"""Extracted beta methods; shared application state retained for compatibility."""
from pathlib import Path
import re
from nim_studio.standards.bids_modalities import BIDS_MODALITIES
from nim_studio.standards.bids_registry import BIDS_DEFAULT_SUFFIX, BIDS_ROOT_SUPPORT_STRUCTURES, BIDS_SUFFIX_REGISTRY
from nim_studio.services.transformer_scan import legacy_entity


class TransformerDetectionMixin:
    def build_transformer_subject_map(self, detected_rows):
        if not hasattr(self, "transform_subject_mode"):
            return {}
        if self.transform_subject_mode.currentText() != "Renumber detected subjects sequentially":
            return {}

        subjects = sorted({
            row.get("subject", "")
            for row in detected_rows
            if row.get("subject", "") and row.get("subject", "") != "unknown"
        })

        digits = self.transform_subject_digits.value() if hasattr(self, "transform_subject_digits") else 3
        mapping = {}

        for idx, subject in enumerate(subjects, start=1):
            mapping[subject] = str(idx).zfill(digits)

        return mapping

    def selected_bep_route_keywords(self):
        keywords = set()

        for _, record in self.get_selected_bep_records() if hasattr(self, "get_selected_bep_records") else []:
            for route in record.get("routes", []):
                if route:
                    keywords.add(str(route).lower())
            for folder in record.get("folders", []):
                if folder:
                    keywords.add(str(folder).lower())

        for entry in self.get_custom_bep_entries() if hasattr(self, "get_custom_bep_entries") else []:
            folder = self.sanitize_custom_folder_name(entry) if hasattr(self, "sanitize_custom_folder_name") else str(entry).lower()
            if folder:
                keywords.add(folder)

        return keywords

    def apply_selected_bep_routing_hint(self, detected, source_path):
        keywords = self.selected_bep_route_keywords()
        if not keywords:
            return detected

        text = str(source_path).lower()
        warning = detected.get("warning", "")

        for keyword in sorted(keywords):
            if keyword and keyword in text:
                if keyword in BIDS_MODALITIES:
                    detected["modality"] = keyword
                    detected["suffix"] = detected.get("suffix") if detected.get("suffix") not in ["", "unknown"] else self.default_suffix_for_datatype(keyword, source_path)
                    detected["confidence"] = max(int(detected.get("confidence", 0)), 82)
                    detected["status"] = "review"
                    detected["detection_rule"] = f"selected BEP/custom extension hint: {keyword}"
                    detected["warning"] = (warning + f" Routed using selected BEP/custom extension hint: {keyword}.").strip()
                    return detected

                if keyword in BIDS_ROOT_SUPPORT_STRUCTURES or keyword in self.get_custom_extension_folders():
                    detected["modality"] = keyword
                    detected["suffix"] = detected.get("suffix") if detected.get("suffix") not in ["", "unknown"] else keyword
                    detected["confidence"] = max(int(detected.get("confidence", 0)), 75)
                    detected["status"] = "review"
                    detected["detection_rule"] = f"selected BEP/custom folder hint: {keyword}"
                    detected["warning"] = (warning + f" Routed using selected BEP/custom folder hint: {keyword}.").strip()
                    return detected

        return detected

    def detect_transformer_file(self, file_path, allowed_modality=None):
        source_path = Path(file_path)
        path_text = str(source_path).lower()
        name_lower = source_path.name.lower()

        extension = self.get_transformer_extension(source_path)
        subject = self.extract_transformer_subject(source_path)
        session = self.extract_transformer_session(source_path)
        legacy_subject = legacy_entity(source_path, "sub") if not subject else ""
        legacy_session = legacy_entity(source_path, "ses") if not session else ""
        subject = subject or legacy_subject
        session = session or self.normalize_transformer_label(legacy_session, "session")
        task = self.extract_transformer_task(source_path)
        run = self.extract_transformer_run(source_path)

        modality = "unknown"
        suffix = "unknown"
        confidence = 20
        warning = "Low confidence. Please verify manually."
        status = "review"
        detection_rule = "low-confidence fallback"

        bids_suffix = self.extract_transformer_suffix(source_path)
        datatype_hint = self.extract_transformer_datatype_from_path(source_path)

        if name_lower in ["participants.tsv", "participants.json", "dataset_description.json", "readme", "changes"]:
            modality = "dataset"
            suffix = source_path.name
            confidence = 100
            warning = "Dataset-level metadata detected. This should be placed at the BIDS dataset root."
            status = "ok"
            detection_rule = "dataset-level metadata filename"

        elif self.is_transformer_root_sidecar_template(source_path):
            modality = "metadata"
            suffix = source_path.name
            confidence = 95
            warning = "BIDS inheritance sidecar/template detected. Keep at dataset root unless a narrower scope is intended."
            status = "ok"
            detection_rule = "root-level sidecar template"

        elif datatype_hint:
            modality = datatype_hint
            suffix = self.default_suffix_for_datatype(datatype_hint, source_path)
            confidence = 95
            warning = ""
            status = "ok"
            detection_rule = "explicit BIDS datatype folder"
            if suffix == "unknown":
                status = "review"
                warning = "Modality folder recognized; suffix could not be inferred reliably."
            if datatype_hint == "eeg":
                if extension in {".edf", ".bdf", ".vhdr", ".vmrk", ".eeg", ".set", ".fdt", ".fif"}:
                    suffix = "eeg"
                    status = "review"
                    warning = "EEG folder and recording extension are candidate evidence; verify recording and task."
                elif bids_suffix not in {"eeg", "channels", "electrodes", "coordsystem", "events"}:
                    modality, suffix, status = "unknown", "unknown", "review"
                    warning = "File in EEG folder has an unresolved type; review or retain in sourcedata."

        elif bids_suffix in ["T1w", "T2w", "FLAIR", "PDw", "PDT2", "angio", "T2star", "FLASH", "inplaneT1", "inplaneT2"]:
            modality = "anat"
            suffix = bids_suffix
            confidence = 92
            warning = ""
            status = "ok"
            detection_rule = f"BIDS suffix: {bids_suffix}"

        elif bids_suffix in ["bold", "cbv", "sbref"]:
            modality = "func"
            suffix = bids_suffix
            confidence = 92
            warning = ""
            status = "ok"
            detection_rule = f"BIDS suffix: {bids_suffix}"
            if not task:
                task = "rest" if "task-rest" in name_lower or "rest" in name_lower else ""
                if not task:
                    status = "review"
                    warning = "Task entity requires explicit confirmation."

        elif bids_suffix in ["events", "physio", "stim"]:
            modality = "func"
            suffix = bids_suffix
            confidence = 88
            warning = "Task-linked tabular sidecar detected. Please verify task/run linkage."
            status = "review"
            detection_rule = f"task-linked BIDS suffix: {bids_suffix}"

        elif bids_suffix == "dwi" or extension in [".bvec", ".bval"]:
            modality = "dwi"
            suffix = "dwi"
            confidence = 92
            warning = ""
            status = "ok"
            detection_rule = "DWI suffix or bvec/bval extension"

        elif bids_suffix in ["phasediff", "phase1", "phase2", "magnitude1", "magnitude2", "fieldmap", "epi"]:
            modality = "fmap"
            suffix = bids_suffix
            confidence = 90
            warning = "Fieldmap detected. Please verify IntendedFor metadata manually."
            status = "review"
            detection_rule = f"fieldmap suffix: {bids_suffix}"

        elif bids_suffix == "pet":
            modality = "pet"
            suffix = "pet"
            confidence = 92
            warning = ""
            status = "ok"
            detection_rule = "PET suffix"

        elif bids_suffix in ["eeg", "meg", "ieeg", "nirs", "motion", "emg", "beh"]:
            modality = bids_suffix
            suffix = bids_suffix
            confidence = 90
            warning = ""
            status = "ok"
            detection_rule = f"BIDS electrophysiology/behavior suffix: {bids_suffix}"

        elif any(token in path_text for token in ["empatica", "wearable", "wearables", "accelerometer", "gyroscope", "actigraphy", "fitbit", "applewatch", "oura"]):
            modality = "wearables"
            suffix = self.default_suffix_for_datatype("wearables", source_path)
            confidence = 80
            warning = "Wearable sensor stream detected. Verify whether this should remain in sourcedata or be harmonized."
            status = "review"
            detection_rule = "token match: wearable sensor"

        elif any(token in path_text for token in ["physio", "ecg", "gsr", "eda", "ibi", "ppg", "resp", "cardiac", "pulse", "hrv"]):
            modality = "physio"
            suffix = self.default_suffix_for_datatype("physio", source_path)
            confidence = 80
            warning = "Physiological stream detected. Verify synchronization, units, sampling rate, and sidecar metadata."
            status = "review"
            detection_rule = "token match: physio"

        elif any(token in path_text for token in ["eyetrack", "eye_tracking", "eye-tracking", "gaze", "pupil", "saccade", "fixation"]):
            modality = "eyetrack"
            suffix = self.default_suffix_for_datatype("eyetrack", source_path)
            confidence = 80
            warning = "Eye-tracking output detected. Verify task linkage, sampling rate, coordinate system, and calibration metadata."
            status = "review"
            detection_rule = "token match: eye tracking"

        elif any(token in path_text for token in ["ema", "momentary", "experience_sampling", "esm", "daily_diary"]):
            modality = "ema"
            suffix = self.default_suffix_for_datatype("ema", source_path)
            confidence = 78
            warning = "EMA/ESM stream detected. Verify timestamp format, participant IDs, session linkage, and timezone metadata."
            status = "review"
            detection_rule = "token match: EMA/ESM"

        elif any(token in path_text for token in ["mobile", "smartphone", "phone", "android", "ios", "screenuse", "appusage", "gps", "typing", "touchscreen", "notification", "call_log", "sms"]):
            modality = "mobile"
            suffix = self.default_suffix_for_datatype("mobile", source_path)
            confidence = 80
            warning = "Mobile app/smartphone stream detected. Verify privacy-sensitive fields, consent, timestamps, and metadata."
            status = "review"
            detection_rule = "token match: mobile"

        elif any(token in path_text for token in ["digital", "passive_sensing", "digital_phenotyping", "keyboard", "keystroke", "online_activity"]):
            modality = "digital"
            suffix = self.default_suffix_for_datatype("digital", source_path)
            confidence = 78
            warning = "Digital phenotyping stream detected. Verify privacy-sensitive fields and metadata before sharing."
            status = "review"
            detection_rule = "token match: digital phenotyping"

        elif any(token in path_text for token in ["speech", "voice", "transcript"]):
            modality = "speech"
            suffix = self.default_suffix_for_datatype("speech", source_path)
            confidence = 78
            warning = "Speech/voice output detected. Verify consent, privacy, transcript linkage, and audio metadata."
            status = "review"
            detection_rule = "token match: speech"

        elif any(token in path_text for token in ["vr", "virtual_reality", "headset", "controller", "scene"]):
            modality = "vr"
            suffix = self.default_suffix_for_datatype("vr", source_path)
            confidence = 75
            warning = "VR stream detected. Verify task linkage, coordinate system, units, and synchronization metadata."
            status = "review"
            detection_rule = "token match: VR"

        elif any(token in path_text for token in ["biomech", "gait", "kinematic", "marker", "forceplate"]):
            modality = "biomech"
            suffix = self.default_suffix_for_datatype("biomech", source_path)
            confidence = 75
            warning = "Biomechanics stream detected. Verify marker definitions, coordinate system, units, and sampling rate."
            status = "review"
            detection_rule = "token match: biomechanics"

        elif any(token in path_text for token in ["psychopy", "eprime", "opensesame", "tasklog"]):
            modality = "beh"
            suffix = "beh"
            confidence = 75
            warning = "Behavioral/task export detected. Consider conversion to events.tsv or beh.tsv with JSON dictionary."
            status = "review"
            detection_rule = "token match: behavioral task export"

        elif extension in [".tsv", ".csv", ".json", ".xlsx"] and any(token in path_text for token in ["phenotype", "questionnaire", "clinical", "demographics", "group"]):
            modality = "phenotype"
            suffix = "phenotype"
            confidence = 75
            warning = "Aggregate or phenotype table detected. Root-level phenotype/ may be more appropriate than subject folders."
            status = "review"
            detection_rule = "token match: phenotype table"

        detected_tmp = {
            "source_path": source_path,
            "modality": modality,
            "subject": subject or "",
            "session": session or "",
            "task": task or "",
            "run": run or "",
            "suffix": suffix,
            "extension": extension,
            "confidence": confidence,
            "warning": warning,
            "status": status,
            "detection_rule": detection_rule
        }

        detected_tmp = self.apply_selected_bep_routing_hint(detected_tmp, source_path)

        modality = detected_tmp["modality"]
        subject = detected_tmp["subject"]
        session = detected_tmp["session"]
        task = detected_tmp["task"]
        run = detected_tmp["run"]
        suffix = detected_tmp["suffix"]
        confidence = detected_tmp["confidence"]
        warning = detected_tmp["warning"]
        status = detected_tmp["status"]
        detection_rule = detected_tmp.get("detection_rule", detection_rule)

        # Raw conversion is deliberately outside the lightweight organization workflow.
        is_raw = extension in {".dcm", ".ima", ".par", ".rec"}
        if not extension and source_path.is_file():
            try:
                from pydicom.misc import is_dicom
                is_raw = is_dicom(source_path)
            except (ImportError, OSError):
                pass
        if is_raw:
            status = "excluded"
            warning = "Raw format requires external conversion; original retained."
            detection_rule = "conversion deferred"
        elif source_path.is_file() and extension in {".nii", ".nii.gz"}:
            # Header-only evidence can expose conflicting filenames, not prove modality.
            try:
                import nibabel as nib
                shape = nib.load(str(source_path)).shape
                if suffix in {"T1w", "T2w", "FLAIR"} and len(shape) > 3 and shape[3] > 1:
                    status = "review"
                    warning = (warning + " 4D header conflicts with anatomical suffix; verify modality.").strip()
                elif suffix in {"bold", "dwi"} and (len(shape) < 4 or shape[3] <= 1):
                    status = "review"
                    warning = (warning + " Header does not show expected multi-volume recording; verify.").strip()
            except Exception:
                status = "review"
                warning = (warning + " Header not verified; inspect recording.").strip()

        if status != "excluded" and (legacy_subject or legacy_session):
            status = "review"
            warning = (warning + " Explicit legacy sub_/ses_ identity candidate; confirm before transfer.").strip()

        # EEG recordings require task context; FIFF is not a raw BIDS-EEG
        # recording format. Keep it reviewable; no format conversion occurs here.
        if status != "excluded" and modality == "eeg":
            if extension == ".fif":
                status = "review"
                warning = (warning + " FIFF requires a verified conversion or original-format sourcedata routing for raw EEG.").strip()
            if suffix == "eeg" and not task:
                status = "review"
                warning = (warning + " EEG recording requires a confirmed task label.").strip()

        if allowed_modality is not None and modality != allowed_modality:
            status = "excluded"
            warning = "Excluded by modality filter."
            detection_rule = "excluded by selected detection mode"

        if status != "excluded" and modality not in ["dataset", "metadata", "phenotype", "sourcedata/vendor"] and not subject:
            candidate = re.search(r"(?:^|[_-])([A-Za-z]?[0-9]{2,})(?=[_.-]|$)", source_path.name)
            subject = candidate.group(1) if candidate else "unknown"
            if candidate:
                warning = (warning + " Candidate identifier inferred from filename; confirm participant identity.").strip()
            warning = (warning + " Missing subject ID; please correct before transfer.").strip()
            status = "review"

        return {
            "source_path": source_path,
            "modality": modality,
            "subject": subject or "",
            "session": session or "",
            "task": task or "",
            "run": run or "",
            "suffix": suffix,
            "extension": extension,
            "confidence": confidence,
            "warning": warning,
            "status": status,
            "detection_rule": detection_rule
        }

    def get_transformer_extension(self, file_path):
        name = file_path.name.lower()
        if name.endswith(".nii.gz"):
            return ".nii.gz"
        if name.endswith(".tsv.gz"):
            return ".tsv.gz"
        if name.endswith(".json.txt"):
            return ".json"
        return file_path.suffix.lower()

    def normalize_transformer_label(self, value, kind="label"):
        if value is None:
            return ""
        value = str(value).strip()
        value = value.replace("sub-", "").replace("ses-", "").replace("run-", "")
        value = value.strip("_-")
        if kind in ["session", "run"] and value.isdigit():
            return value.zfill(2)
        return value

    def get_bids_entity_from_name(self, file_path, entity):
        text = str(file_path).replace("\\", "/")
        pattern = rf"(?:^|[\/_]){entity}-([A-Za-z0-9+]+)(?=[_\/.]|$)"
        matches = re.findall(pattern, text)
        if matches:
            return matches[-1]
        return ""

    def extract_transformer_subject(self, file_path):
        value = self.get_bids_entity_from_name(file_path, "sub")
        return self.normalize_transformer_label(value, "subject") if value else ""

    def extract_transformer_session(self, file_path):
        value = self.get_bids_entity_from_name(file_path, "ses")
        return self.normalize_transformer_label(value, "session") if value else ""

    def extract_transformer_task(self, file_path):
        value = self.get_bids_entity_from_name(file_path, "task")
        if value:
            return self.normalize_transformer_label(value, "label")
        text = file_path.name.lower()
        if "rest" in text:
            return "rest"
        if "nback" in text:
            return "nback"
        if "stroop" in text:
            return "stroop"
        return ""

    def extract_transformer_run(self, file_path):
        value = self.get_bids_entity_from_name(file_path, "run")
        return self.normalize_transformer_label(value, "run") if value else ""

    def extract_transformer_suffix(self, file_path):
        name = file_path.name
        lower = name.lower()
        for ending in [".nii.gz", ".tsv.gz", ".json.txt", ".nii", ".json", ".tsv", ".bvec", ".bval", ".csv", ".txt", ".edf", ".bdf", ".vhdr", ".vmrk", ".eeg", ".fif", ".set", ".fdt", ".nwb", ".mefd", ".snirf"]:
            if lower.endswith(ending):
                name = name[:-len(ending)]
                break
        if "_" in name:
            return name.split("_")[-1]
        if name in ["T1w", "T2w", "FLAIR", "bold", "dwi", "pet", "events"]:
            return name
        return ""

    def extract_transformer_datatype_from_path(self, file_path):
        valid = set(BIDS_MODALITIES.keys())
        for part in Path(file_path).parts:
            if part.lower() in valid:
                return part.lower()
        return ""

    def is_transformer_root_sidecar_template(self, file_path):
        name = file_path.name
        lower = name.lower()
        if not (lower.endswith(".json") or lower.endswith(".json.txt")):
            return False
        if self.extract_transformer_subject(file_path) or legacy_entity(file_path, "sub"):
            return False
        if lower in ["dataset_description.json", "participants.json"]:
            return False
        suffix = self.extract_transformer_suffix(file_path)
        return any(suffix.lower() == item.lower() for values in BIDS_SUFFIX_REGISTRY.values() for item in values) if suffix else False

    def default_suffix_for_datatype(self, datatype, file_path):
        suffix = self.extract_transformer_suffix(file_path)
        if datatype in {"anat", "func", "dwi", "fmap", "perf", "eeg", "meg", "ieeg", "beh", "pet", "nirs"}:
            valid = list(BIDS_SUFFIX_REGISTRY.get(datatype, ()))
            if datatype in {"eeg", "meg", "ieeg"}:
                valid.append("physio")
            canonical = next((v for v in valid if v.lower() == suffix.lower()), "")
            if canonical:
                return canonical
            extension = self.get_transformer_extension(file_path)
            name = file_path.name.lower()
            if datatype == "anat" and extension in {".nii",".nii.gz",".json"}:
                for pattern, candidate in ((r"(?:^|[_-])(?:t1w?|mprage)(?=[_.-]|$)", "T1w"),
                                           (r"(?:^|[_-])(?:t2w?|space)(?=[_.-]|$)", "T2w"),
                                           (r"(?:^|[_-])flair(?=[_.-]|$)", "FLAIR")):
                    if re.search(pattern,name):
                        return candidate
                return "unknown"
            if datatype == "func" and extension in {".nii",".nii.gz"}:
                return "bold"
            if datatype == "fmap" or datatype == "perf":
                return "unknown"
            if datatype in {"eeg","meg","ieeg","beh","pet","dwi","nirs"}:
                return BIDS_DEFAULT_SUFFIX.get(datatype,"unknown")
            return "unknown"
        return suffix or BIDS_DEFAULT_SUFFIX.get(datatype, "unknown")

    def build_transformer_proposed_path(self, output_root, detected):
        modality = detected["modality"] or "unknown"
        extension = detected["extension"] or ""
        source_path = detected.get("source_path")

        if modality == "dataset":
            name = source_path.name
            if name.endswith(".txt") and name[:-4].endswith(".json"):
                name = name[:-4]
            return output_root / name

        if modality == "metadata":
            name = source_path.name
            if name.endswith(".txt") and name[:-4].endswith(".json"):
                name = name[:-4]
            return output_root / name

        if modality == "phenotype":
            safe_name = self.sanitize_transformer_label(source_path.stem if source_path else "phenotype")
            if extension == ".json":
                return output_root / "phenotype" / f"{safe_name}.json"
            return output_root / "phenotype" / f"{safe_name}{extension or '.txt'}"

        if modality == "sourcedata/vendor":
            from nim_studio.services.dataset_intelligence import preserved_source_path
            roots = self.transformer_roots() if hasattr(self, "transformer_roots") else getattr(self, "source_roots", [])
            if roots and source_path:
                return preserved_source_path(output_root, source_path, roots)
            subject = detected["subject"] or "unknown"
            session = detected["session"] or ""
            vendor = "vendor"
            if source_path and "empatica" in str(source_path).lower():
                vendor = "empatica"
            elif source_path and "psychopy" in str(source_path).lower():
                vendor = "psychopy"
            base = output_root / "sourcedata" / f"sub-{subject}"
            if session:
                base = base / f"ses-{session}"
            return base / vendor / source_path.name

        if modality in ["ema", "digital", "wearables", "eyetrack", "physio", "biomech", "mobile", "vr", "audio_behavior", "speech"] or modality in self.get_custom_extension_folders():
            subject = detected["subject"] or "unknown"
            session = detected["session"] or ""
            suffix = detected["suffix"] or self.default_suffix_for_datatype(modality, source_path)
            entities = [f"sub-{subject}"]
            if session:
                entities.append(f"ses-{session}")
            if detected.get("task"):
                entities.append(f"task-{detected['task']}")
            if detected.get("run"):
                entities.append(f"run-{detected['run']}")
            name = "_".join(entities) + f"_{suffix}{extension}"
            base = output_root / f"sub-{subject}"
            if session:
                base = base / f"ses-{session}"
            return base / modality / name

        subject = detected["subject"] or "unknown"
        session = detected["session"] or ""
        suffix = detected["suffix"] or "unknown"

        entities = [f"sub-{subject}"]
        if session:
            entities.append(f"ses-{session}")

        if modality in ["func", "beh", "eeg", "meg", "ieeg", "nirs"] and detected.get("task"):
            entities.append(f"task-{detected['task']}")

        if suffix == "epi" and detected.get("direction"):
            entities.append(f"dir-{detected['direction']}")
        if detected.get("run"):
            entities.append(f"run-{detected['run']}")
        if suffix == "physio" and detected.get("recording"):
            entities.append(f"recording-{detected['recording']}")

        name = "_".join(entities) + f"_{suffix}{extension}"
        base = output_root / f"sub-{subject}"
        if session:
            base = base / f"ses-{session}"
        return base / modality / name

    def sanitize_transformer_label(self, text):
        cleaned = []
        for char in str(text):
            if char.isalnum() or char in ["_", "-", "+"]:
                cleaned.append(char)
            else:
                cleaned.append("_")
        value = "".join(cleaned).strip("_")
        return value or "table"