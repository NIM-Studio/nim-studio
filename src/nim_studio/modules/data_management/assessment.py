"""Extracted beta methods; shared application state retained for compatibility."""


class DataManagementAssessmentMixin:
    def dm_compute_assessments(self, summary):
        healthy = []
        improve = []
        critical = []

        dataset_description = summary.get("dataset_description", {})
        has_dataset_description = bool(dataset_description)
        has_participants = "participants.tsv" in summary["metadata_files"]
        has_license = any(x in summary["metadata_files"] for x in ["LICENSE", "LICENSE.md"])
        has_citation = "CITATION.cff" in summary["metadata_files"]

        required_missing = []
        if not has_dataset_description:
            required_missing.append("dataset_description.json")
        else:
            if not dataset_description.get("Name"):
                required_missing.append("dataset_description.Name")
            if not dataset_description.get("BIDSVersion"):
                required_missing.append("dataset_description.BIDSVersion")

        if required_missing:
            critical.append("Missing required dataset metadata: " + ", ".join(required_missing))
        else:
            healthy.append("Required dataset_description.json fields are present.")

        if len(summary["subjects"]) > 0:
            healthy.append(f"{len(summary['subjects'])} participant(s) detected.")
        else:
            improve.append("No participant folders detected. This may be expected for project-level folders.")

        if has_participants:
            healthy.append("participants.tsv is present.")
        else:
            improve.append("participants.tsv was not detected.")

        sidecar_total = len(summary["sidecar_pairs"])
        sidecar_present = sum(1 for v in summary["sidecar_pairs"].values() if v)
        sidecar_pct = int(round(100 * sidecar_present / sidecar_total)) if sidecar_total else 100

        if sidecar_pct >= 90:
            healthy.append(f"Sidecar JSON coverage is strong ({sidecar_pct}%).")
        elif sidecar_total:
            improve.append(f"Sidecar JSON coverage can be improved ({sidecar_pct}%).")

        if summary["empty_folders"]:
            improve.append(f"{len(summary['empty_folders'])} empty folder(s) detected.")
        else:
            healthy.append("No empty folders detected.")

        if has_license:
            healthy.append("License file detected.")
        else:
            improve.append("No LICENSE file detected.")

        derivative_missing_generatedby = []
        for rel, data in summary["derivative_descriptions"].items():
            if not data.get("GeneratedBy"):
                derivative_missing_generatedby.append(rel)

        if derivative_missing_generatedby:
            improve.append(f"{len(derivative_missing_generatedby)} derivative dataset_description.json file(s) missing GeneratedBy.")
        elif summary["derivative_descriptions"]:
            healthy.append("Derivative dataset descriptions include GeneratedBy.")

        if summary["bids_like_files"] > 0:
            bids_pct = int(round(100 * summary["bids_like_files"] / max(1, summary["bids_like_files"] + summary["non_bids_like_files"])))
        else:
            bids_pct = 0

        if bids_pct >= 80:
            healthy.append(f"BIDS-like naming coverage is good ({bids_pct}%).")
        else:
            improve.append(f"BIDS-like naming coverage is low ({bids_pct}%).")

        summary["findings"]["healthy"] = healthy
        summary["findings"]["improve"] = improve
        summary["findings"]["critical"] = critical

        fair_subscores = self.dm_compute_fair_subscores(summary)
        summary["fair_subscores"] = fair_subscores
        summary["fair_scores"] = {
            key: self.dm_average_score(values)
            for key, values in fair_subscores.items()
        }

        summary["health_scores"] = self.dm_compute_health_scores(summary)

    def dm_compute_fair_subscores(self, summary):
        data = summary.get("dataset_description", {})
        sidecar_total = len(summary["sidecar_pairs"])
        sidecar_present = sum(1 for v in summary["sidecar_pairs"].values() if v)
        sidecar_pct = int(round(100 * sidecar_present / sidecar_total)) if sidecar_total else 100

        bids_pct = int(round(
            100 * summary["bids_like_files"] / max(1, summary["bids_like_files"] + summary["non_bids_like_files"])
        ))

        has_license = any(x in summary["metadata_files"] for x in ["LICENSE", "LICENSE.md"]) or bool(data.get("License"))
        has_participants = "participants.tsv" in summary["metadata_files"]
        has_generatedby = bool(data.get("GeneratedBy")) or bool(summary["derivative_descriptions"])
        has_sources = bool(data.get("SourceDatasets"))
        has_doi = bool(data.get("DatasetDOI"))
        has_keywords = bool(data.get("Keywords"))
        has_authors = bool(data.get("Authors"))

        return {
            "Findable": {
                "dataset_description": 100 if data else 0,
                "participants": 100 if has_participants else 0,
                "keywords": 100 if has_keywords else 40,
                "persistent_identifier": 100 if has_doi else 30,
                "clear_bids_naming": bids_pct,
                "indexed_structure": min(100, int(len(summary["datatypes"]) * 20))
            },
            "Accessible": {
                "license": 100 if has_license else 20,
                "access_conditions": 80 if has_license else 30,
                "responsible_authors": 100 if has_authors else 40,
                "storage_structure_clarity": 90 if summary["dataset_type"] in ["raw", "derivative", "study"] else 50,
                "restricted_data_notice": 70 if has_license else 40
            },
            "Interoperable": {
                "bids_structure": bids_pct,
                "sidecar_json_coverage": sidecar_pct,
                "standard_datatypes": min(100, int(len(summary["datatypes"]) * 20)),
                "machine_readable_metadata": 100 if data else 40,
                "consistent_entities": bids_pct
            },
            "Reusable": {
                "provenance_generatedby": 100 if has_generatedby else 30,
                "source_datasets": 100 if has_sources else 40,
                "license": 100 if has_license else 20,
                "authors": 100 if has_authors else 40,
                "metadata_completeness": sidecar_pct,
                "ethics_funding_references": self.dm_optional_doc_score(data)
            }
        }

    def dm_optional_doc_score(self, data):
        fields = ["EthicsApprovals", "Funding", "ReferencesAndLinks", "Acknowledgements", "HowToAcknowledge"]
        present = sum(1 for f in fields if data.get(f))
        return int(round(100 * present / len(fields)))

    def dm_average_score(self, values):
        if not values:
            return 0
        return int(round(sum(values.values()) / len(values)))

    def dm_compute_health_scores(self, summary):
        sidecar_total = len(summary["sidecar_pairs"])
        sidecar_present = sum(1 for v in summary["sidecar_pairs"].values() if v)
        sidecar_pct = int(round(100 * sidecar_present / sidecar_total)) if sidecar_total else 100

        bids_pct = int(round(
            100 * summary["bids_like_files"] / max(1, summary["bids_like_files"] + summary["non_bids_like_files"])
        ))

        metadata_score = self.dm_average_score({
            "dataset_description": 100 if summary["dataset_description"] else 0,
            "participants": 100 if "participants.tsv" in summary["metadata_files"] else 30,
            "sidecars": sidecar_pct,
            "derivative_generatedby": 100 if not summary["derivative_descriptions"] else (
                100 if all(d.get("GeneratedBy") for d in summary["derivative_descriptions"].values()) else 50
            )
        })

        structure_score = self.dm_average_score({
            "bids_naming": bids_pct,
            "subjects": 100 if summary["subjects"] else 50,
            "sessions": 100 if summary["sessions"] else 70,
            "empty_folders": 100 if not summary["empty_folders"] else max(0, 100 - len(summary["empty_folders"]) * 5)
        })

        completeness_score = self.dm_average_score({
            "sidecar_coverage": sidecar_pct,
            "participants_detected": 100 if summary["subjects"] else 50,
            "modalities_detected": min(100, len(summary["datatypes"]) * 20)
        })

        governance_score = self.dm_average_score({
            "license": 100 if any(x in summary["metadata_files"] for x in ["LICENSE", "LICENSE.md"]) else 30,
            "generatedby": 100 if summary["dataset_description"].get("GeneratedBy") or summary["derivative_descriptions"] else 40,
            "source_datasets": 100 if summary["dataset_description"].get("SourceDatasets") else 40,
            "authors": 100 if summary["dataset_description"].get("Authors") else 40
        })

        return {
            "Structure": structure_score,
            "Metadata": metadata_score,
            "Completeness": completeness_score,
            "Governance": governance_score,
            "BIDS": bids_pct,
            "Overall": self.dm_average_score({
                "Structure": structure_score,
                "Metadata": metadata_score,
                "Completeness": completeness_score,
                "Governance": governance_score,
                "BIDS": bids_pct
            })
        }
