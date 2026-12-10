"""Extracted beta methods; shared application state retained for compatibility."""
from nim_studio.core.compat import csv, json, re
import io
from nim_studio.core.constants import APP_NAME, APP_VERSION


class MetadataGenerationMixin:
    def metadata_lines_to_list(self, text):
        return [x.strip() for x in text.splitlines() if x.strip()]

    def metadata_comma_list(self, text):
        return [x.strip() for x in text.split(",") if x.strip()]

    def build_dataset_description_dict(self):
        summary = getattr(self, "metadata_scan_summary", self.empty_metadata_scan_summary())
        data = {
            "Name": self.metadata_dataset_name.text().strip(),
            "BIDSVersion": self.metadata_bids_version.text().strip(),
            "DatasetType": self.metadata_dataset_type.currentText()
        }

        if self.metadata_license.text().strip():
            data["License"] = self.metadata_license.text().strip()

        authors = self.metadata_lines_to_list(self.metadata_authors.toPlainText())
        if authors:
            data["Authors"] = authors

        keywords = self.metadata_comma_list(self.metadata_keywords.text())
        detected_keywords = self.detected_modality_keywords()
        for keyword in detected_keywords:
            if keyword not in keywords:
                keywords.append(keyword)
        if keywords:
            data["Keywords"] = keywords

        if self.metadata_acknowledgements.toPlainText().strip():
            data["Acknowledgements"] = self.metadata_acknowledgements.toPlainText().strip()
        if self.metadata_how_to_acknowledge.toPlainText().strip():
            data["HowToAcknowledge"] = self.metadata_how_to_acknowledge.toPlainText().strip()

        funding = self.metadata_lines_to_list(self.metadata_funding.toPlainText())
        if funding:
            data["Funding"] = funding
        ethics = self.metadata_lines_to_list(self.metadata_ethics.toPlainText())
        if ethics:
            data["EthicsApprovals"] = ethics
        references = self.metadata_lines_to_list(self.metadata_references.toPlainText())
        if references:
            data["ReferencesAndLinks"] = references
        if self.metadata_dataset_doi.text().strip():
            data["DatasetDOI"] = self.metadata_dataset_doi.text().strip()

        generated_by_name = self.metadata_generated_by_name.text().strip()
        if self.metadata_dataset_type.currentText() == "derivative" or generated_by_name:
            generated_by = {"Name": generated_by_name or "Manual"}
            if self.metadata_generated_by_version.text().strip():
                generated_by["Version"] = self.metadata_generated_by_version.text().strip()
            if self.metadata_generated_by_description.toPlainText().strip():
                generated_by["Description"] = self.metadata_generated_by_description.toPlainText().strip()
            data["GeneratedBy"] = [generated_by]

        source = {}
        if self.metadata_source_dataset_url.text().strip():
            source["URL"] = self.metadata_source_dataset_url.text().strip()
        if self.metadata_source_dataset_doi.text().strip():
            source["DOI"] = self.metadata_source_dataset_doi.text().strip()
        if self.metadata_source_dataset_version.text().strip():
            source["Version"] = self.metadata_source_dataset_version.text().strip()
        if source:
            data["SourceDatasets"] = [source]

        if summary.get("scans"):
            data["GeneratedBy"] = data.get("GeneratedBy", [])
            if self.metadata_dataset_type.currentText() != "derivative":
                data["GeneratedBy"].append({
                    "Name": APP_NAME,
                    "Version": APP_VERSION,
                    "Description": "Metadata templates generated from dataset scan; user verification required."
                })
            data["DatasetStructureSummary"] = {
                "ParticipantsDetected": len(summary.get("subjects", {})),
                "ParticipantSessionRowsDetected": len(summary.get("sessions", {})),
                "FilesDetected": len(summary.get("scans", [])),
                "DatatypesDetected": sorted(summary.get("datatypes", {}).keys())
            }
        original = summary.get("existing_description", {})
        # Keep extension fields and all existing provenance entries. Form values
        # control the fields exposed by the UI.
        managed = {"Name", "BIDSVersion", "DatasetType", "License", "Authors", "Keywords",
                   "Acknowledgements", "HowToAcknowledge", "Funding", "EthicsApprovals",
                   "ReferencesAndLinks", "DatasetDOI", "GeneratedBy", "SourceDatasets"}
        for key in ("GeneratedBy", "SourceDatasets"):
            existing = original.get(key)
            if isinstance(existing, list) and existing and isinstance(existing[0], dict):
                if data.get(key):
                    data[key] = [{**existing[0], **data[key][0]}, *existing[1:], *data[key][1:]]
                else:
                    data[key] = existing
        return {**{k: v for k, v in original.items() if k not in managed}, **data}

    def detected_modality_keywords(self):
        summary = getattr(self, "metadata_scan_summary", self.empty_metadata_scan_summary())
        datatypes = set(summary.get("datatypes", {}).keys())
        keywords = []
        mapping = {
            "anat": "MRI", "func": "fMRI", "dwi": "diffusion MRI", "fmap": "fieldmap",
            "perf": "ASL", "pet": "PET", "eeg": "EEG", "meg": "MEG", "ieeg": "iEEG", "mrs": "MRS"
        }
        for datatype in sorted(datatypes):
            if datatype in mapping:
                keywords.append(mapping[datatype])
        if keywords:
            keywords.append("BIDS")
            keywords.append("neuroimaging")
        return keywords

    def validate_dataset_description_before_save(self):
        missing = []
        if not self.metadata_dataset_name.text().strip():
            missing.append("Name")
        if not self.metadata_bids_version.text().strip():
            missing.append("BIDSVersion")
        if self.metadata_dataset_type.currentText() == "derivative":
            if not self.metadata_generated_by_name.text().strip():
                missing.append("GeneratedBy.Name")
        return missing

    def participant_columns(self):
        summary = getattr(self, "metadata_scan_summary", {})
        existing_cols = [c for c in summary.get("existing_participant_columns", []) if c != "participant_id"]
        workspace = getattr(self, "research_workspace", None)
        if workspace is not None:
            existing_cols = workspace.active_cohort_columns(existing_cols)
        cols = list(dict.fromkeys(["participant_id", *existing_cols]))
        if self.metadata_include_sessions.isChecked():

            if "sessions" not in cols:
                cols.append("sessions")
        if self.metadata_include_datatypes.isChecked():

            if "datatypes" not in cols:
                cols.append("datatypes")
        if self.metadata_include_tasks.isChecked():

            if "tasks" not in cols:
                cols.append("tasks")
        if self.metadata_include_acqs.isChecked():

            if "acquisitions" not in cols:
                cols.append("acquisitions")
        if self.metadata_include_runs.isChecked():

            if "runs" not in cols:
                cols.append("runs")
        if self.metadata_include_file_counts.isChecked():

            if "files_detected" not in cols:
                cols.append("files_detected")
        custom = self.metadata_comma_list(self.metadata_custom_participant_columns.text())
        for col in custom:
            clean = re.sub(r"[^A-Za-z0-9_]", "_", col.strip())
            if clean and clean not in cols:
                cols.append(clean)
        return cols

    def build_participants_tsv_text(self):
        summary = getattr(self, "metadata_scan_summary", self.empty_metadata_scan_summary())
        cols = self.participant_columns()
        existing = summary.get("existing_participants", {})
        output = io.StringIO(newline="")
        writer = csv.DictWriter(output, fieldnames=cols, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for participant_id in sorted(set(summary["subjects"]) | set(existing)):
            entry = summary["subjects"].get(participant_id, {})
            original = existing.get(participant_id, {})
            values = {}
            for col in cols:
                if col == "participant_id":
                    values[col] = participant_id
                elif col in original:
                    values[col] = original[col] if original[col] not in ("", None) else "n/a"
                elif col in {"sessions", "datatypes", "tasks", "acquisitions", "runs"}:
                    values[col] = ",".join(sorted(entry.get("acqs" if col == "acquisitions" else col, []))) or "n/a"
                elif col == "files_detected":
                    values[col] = str(entry["files_detected"]) if "files_detected" in entry else "n/a"
                else:
                    values[col] = "n/a"
            workspace = getattr(self, "research_workspace", None)
            if workspace is not None:
                for col in cols:
                    if col != "participant_id":
                        values[col] = workspace.participant_value(participant_id, col, values[col])
            writer.writerow(values)
        return output.getvalue()

    def build_participants_json_dict(self):
        descriptions = {
            "participant_id": "Unique participant identifier corresponding to sub-<label> folders.",
            "sessions": "Comma-separated session labels detected for the participant.",
            "datatypes": "Comma-separated BIDS datatypes/modalities detected for the participant.",
            "tasks": "Comma-separated task labels inferred from filenames.",
            "acquisitions": "Comma-separated acquisition labels inferred from filenames.",
            "runs": "Comma-separated run labels inferred from filenames.",
            "files_detected": "Number of files detected for this participant."
        }
        generated = {
            col: {"Description": descriptions.get(col, f"Researcher-defined participant variable: {col}")}
            for col in self.participant_columns()
        }
        original = getattr(self, "metadata_scan_summary", {}).get("existing_participants_json", {})
        workspace = getattr(self, "research_workspace", None)
        for col in generated:
            generated[col] = original.get(col, generated[col])
            if workspace is not None:
                generated[col] = workspace.participant_dictionary(col, generated[col])
        return generated

    def build_sessions_tsv_text(self):
        summary = getattr(self, "metadata_scan_summary", self.empty_metadata_scan_summary())
        cols = ["participant_id", "session_id", "datatypes", "tasks", "files_detected"]
        lines = ["\t".join(cols)]
        for key, entry in sorted(summary["sessions"].items()):
            lines.append("\t".join([
                entry["participant_id"],
                entry["session_id"],
                ",".join(sorted(entry["datatypes"])) or "n/a",
                ",".join(sorted(entry["tasks"])) or "n/a",
                str(entry["files_detected"])
            ]))
        return chr(10).join(lines) + chr(10)

    def build_sessions_json_dict(self):
        return {
            "participant_id": {"Description": "Participant identifier."},
            "session_id": {"Description": "Session identifier."},
            "datatypes": {"Description": "Comma-separated datatypes detected in this session."},
            "tasks": {"Description": "Comma-separated task labels detected in this session."},
            "files_detected": {"Description": "Number of files detected for this participant-session row."}
        }

    def build_scans_tsv_text(self):
        summary = getattr(self, "metadata_scan_summary", self.empty_metadata_scan_summary())
        cols = [
            "filename", "participant_id", "session_id", "datatype", "suffix", "task", "acq", "run",
            "desc", "space", "extension", "existing_json_detected", "missing_required_fields", "manual_review_required"
        ]
        lines = ["\t".join(cols)]
        for row in summary["scans"]:
            values = []
            for col in cols:
                value = row.get(col, "n/a")
                if isinstance(value, list):
                    value = ",".join(value)
                values.append(str(value))
            lines.append("\t".join(values))
        return chr(10).join(lines) + chr(10)

    def build_scans_json_dict(self):
        return {
            "filename": {"Description": "Relative file path from the scanned dataset root."},
            "participant_id": {"Description": "Participant identifier inferred from sub-<label>."},
            "session_id": {"Description": "Session identifier inferred from ses-<label>, if present."},
            "datatype": {"Description": "BIDS datatype folder inferred from path."},
            "suffix": {"Description": "BIDS suffix inferred from filename."},
            "task": {"Description": "Task entity inferred from filename."},
            "acq": {"Description": "Acquisition entity inferred from filename."},
            "run": {"Description": "Run entity inferred from filename."},
            "desc": {"Description": "Description entity inferred from filename."},
            "space": {"Description": "Space entity inferred from filename."},
            "extension": {"Description": "File extension."},
            "existing_json_detected": {"Description": "Whether an existing sidecar JSON was detected for this file."},
            "missing_required_fields": {"Description": "Required BIDS metadata fields missing according to the current NIM Studio registry."},
            "manual_review_required": {"Description": "Whether the row requires manual verification before use."}
        }

    def build_modality_json_templates_dict(self):
        summary = getattr(self, "metadata_scan_summary", self.empty_metadata_scan_summary())
        templates = {}
        for template_name, record in sorted(summary["modality_json_templates"].items()):
            datatype = record.get("datatype", "n/a")
            suffix = record.get("suffix", "n/a")
            task = record.get("task", "n/a")
            required, recommended = self.get_bids_requirements_for_row({"datatype": datatype, "suffix": suffix})

            merged = {}
            sources = {}
            candidates = record.get("metadata_candidates", [])
            conflicts = set()
            for candidate in candidates:
                for key, value in candidate.items():
                    if self.is_missing_metadata_value(value):
                        continue
                    if key in merged and merged[key] != value:
                        conflicts.add(key)
                    elif key not in merged:
                        merged[key] = value
                        sources[key] = "consistent_available_candidates"
            for key in conflicts:
                merged.pop(key, None)
                sources.pop(key, None)

            if task != "n/a" and "TaskName" not in merged:
                merged["TaskName"] = task
                sources["TaskName"] = "filename"

            data = {}
            for field in required + recommended:
                if field in merged:
                    data[field] = merged[field]

            data["GeneratedBy"] = {
                "Name": APP_NAME,
                "Version": APP_VERSION,
                "Description": "Template generated from detected BIDS structure and available headers; user verification required."
            }
            data["NIMStudioMetadataStatus"] = {
                "ManualReviewRequired": True,
                "Datatype": datatype,
                "Suffix": suffix,
                "FilesDetected": record.get("files_detected", 0),
                "RequiredFields": required,
                "RecommendedFields": recommended,
                "MissingRequiredFields": sorted(record.get("missing_required_fields", [])),
                "MissingRecommendedFields": sorted(record.get("missing_recommended_fields", [])),
                "ConflictingFieldsOmitted": sorted(conflicts),
                "FieldSources": sources
            }
            templates[template_name] = data
        return templates

    def build_metadata_master_rows(self):
        summary = getattr(self, "metadata_scan_summary", self.empty_metadata_scan_summary())
        rows = []
        for row in summary.get("scans", []):
            metadata = row.get("bids_metadata", {})
            sources = row.get("metadata_sources", {})
            out = {
                "dataset_root": summary.get("root", ""),
                "dataset_type": summary.get("dataset_type", ""),
                "participant_id": row.get("participant_id", ""),
                "session_id": row.get("session_id", "n/a"),
                "datatype": row.get("datatype", "n/a"),
                "suffix": row.get("suffix", "n/a"),
                "task": row.get("task", "n/a"),
                "acq": row.get("acq", "n/a"),
                "run": row.get("run", "n/a"),
                "desc": row.get("desc", "n/a"),
                "space": row.get("space", "n/a"),
                "extension": row.get("extension", "n/a"),
                "filename": row.get("filename", ""),
                "relative_path": row.get("relative_path", ""),
                "json_exists": row.get("existing_json_detected", "no"),
                "manufacturer": metadata.get("Manufacturer", ""),
                "scanner_model": metadata.get("ManufacturersModelName", ""),
                "magnetic_field_strength": metadata.get("MagneticFieldStrength", ""),
                "institution_name": metadata.get("InstitutionName", ""),
                "sequence_name": metadata.get("SequenceName", ""),
                "protocol_name": metadata.get("ProtocolName", ""),
                "series_description": metadata.get("SeriesDescription", ""),
                "repetition_time": metadata.get("RepetitionTime", ""),
                "echo_time": metadata.get("EchoTime", ""),
                "inversion_time": metadata.get("InversionTime", ""),
                "flip_angle": metadata.get("FlipAngle", ""),
                "phase_encoding_direction": metadata.get("PhaseEncodingDirection", ""),
                "total_readout_time": metadata.get("TotalReadoutTime", ""),
                "voxel_size": json.dumps(metadata.get("VoxelSize", ""), ensure_ascii=False),
                "image_shape": json.dumps(metadata.get("ImageShape", ""), ensure_ascii=False),
                "tracer_name": metadata.get("TracerName", ""),
                "injected_radioactivity": metadata.get("InjectedRadioactivity", ""),
                "metadata_sources": json.dumps(sources, ensure_ascii=False),
                "mapped_bids_fields": json.dumps(metadata, ensure_ascii=False),
                "required_fields": ",".join(row.get("required_fields", [])),
                "recommended_fields": ",".join(row.get("recommended_fields", [])),
                "missing_required_fields": ",".join(row.get("missing_required_fields", [])),
                "missing_recommended_fields": ",".join(row.get("missing_recommended_fields", [])),
                "manual_review_required": row.get("manual_review_required", "yes")
            }
            rows.append(out)
        return rows

    def build_metadata_master_csv_text(self):
        rows = self.build_metadata_master_rows()
        headers = self.metadata_master_headers()
        try:
            import io
            import csv
            stream = io.StringIO()
            writer = csv.DictWriter(stream, fieldnames=headers, extrasaction="ignore")
            writer.writeheader()
            for row in rows:
                writer.writerow(row)
            return stream.getvalue()
        except Exception:
            lines = [",".join(headers)]
            for row in rows:
                lines.append(",".join(str(row.get(h, "")).replace(",", ";") for h in headers))
            return chr(10).join(lines) + chr(10)

    def metadata_master_headers(self):
        return [
            "dataset_root", "dataset_type", "participant_id", "session_id", "datatype", "suffix", "task", "acq",
            "run", "desc", "space", "extension", "filename", "relative_path", "json_exists", "manufacturer",
            "scanner_model", "magnetic_field_strength", "institution_name", "sequence_name", "protocol_name",
            "series_description", "repetition_time", "echo_time", "inversion_time", "flip_angle",
            "phase_encoding_direction", "total_readout_time", "voxel_size", "image_shape", "tracer_name",
            "injected_radioactivity", "metadata_sources", "mapped_bids_fields", "required_fields", "recommended_fields",
            "missing_required_fields", "missing_recommended_fields", "manual_review_required"
        ]

    def write_metadata_master_xlsx(self, path):
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font
            from openpyxl.utils import get_column_letter
        except ImportError:
            raise RuntimeError("openpyxl is not installed. Save metadata_master.csv instead, or add openpyxl to dependencies.")

        rows = self.build_metadata_master_rows()
        headers = self.metadata_master_headers()
        wb = Workbook()
        ws = wb.active
        ws.title = "metadata_master"
        ws.append(headers)
        for cell in ws[1]:
            cell.font = Font(bold=True)
        for row in rows:
            ws.append([row.get(h, "") for h in headers])
        for idx, header in enumerate(headers, start=1):
            width = min(max(len(header) + 2, 12), 45)
            ws.column_dimensions[get_column_letter(idx)].width = width
        wb.save(path)
