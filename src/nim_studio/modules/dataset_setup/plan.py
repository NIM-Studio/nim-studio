"""Dataset scaffolding: same plan drives preview and creation."""
from dataclasses import dataclass, field
import json
import re
from nim_studio.modules.project_setup.plan import ArchitecturePlan, component, unique_names, nested_components, MAX_ENTRIES
from nim_studio.modules.project_setup.profiles import PROJECT_BRANCH_RATIONALE, NIM_ARCHITECTURE_URL

@dataclass
class DatasetPlan(ArchitecturePlan):
    bids_roots: list = field(default_factory=list)
    expected: dict = field(default_factory=dict)

    def render(self, title=None, limit=500):
        if limit is None:
            limit = len(self.directories) + len(self.files)
        children = {}
        for path in self.directories | self.files.keys():
            if path:
                children.setdefault(path[:-1], []).append(path)
        lines = [f"# {title or self.root.name}", "", "Target: " + str(self.root),
                 f"Plan: {len(self.directories):,} folders (including root) · {len(self.files):,} files",
                 "Additive only · existing files are preserved", "", self.root.name + "/"]
        lines.insert(4, "Virtual filename examples are not created or validated.")
        if self.existing:
            lines.insert(4, f"{len(self.existing):,} existing entries preserved (others planned)")
        shown = 0
        def walk(parent, pad):
            nonlocal shown
            order = {name: i for i, name in enumerate(self.preferred_root_order)} if not parent else {}
            ordered = sorted(children.get(parent, []), key=lambda p: (p in self.files, order.get(p[-1], len(order)), p[-1].casefold()))
            for i, path in enumerate(ordered):
                if shown >= limit:
                    return
                last = i == len(ordered)-1
                lines.append(pad + ("└── " if last else "├── ") + path[-1] +
                             ("/" if path in self.directories else "") +
                             ("  [exists]" if path in self.existing else ""))
                shown += 1
                child_pad = pad + ("    " if last else "│   ")
                if path in self.expected:
                    patterns, count = self.expected[path]
                    examples = [v + " [virtual]" for v in patterns]
                    if count > len(patterns):
                        examples.append(f"… {count-len(patterns)} more virtual patterns")
                    for j, example in enumerate(examples):
                        lines.append(child_pad + ("└── " if j == len(examples)-1 else "├── ") + example)
                walk(path, child_pad)
        walk((), "")
        total = len(self.directories) + len(self.files) - 1
        if shown < total:
            lines += [f"… {total-shown:,} additional planned entries not shown."]
        if self.notes:
            lines += ["", "Planning notes:"] + ["- " + note for note in self.notes]
        return "\n".join(lines)


def bids_labels(values, prefix):
    labels = []
    for value in values:
        value = str(value).strip()
        if value.startswith(prefix + "-"):
            value = value[len(prefix)+1:]
        if not re.fullmatch(r"[a-zA-Z0-9]+", value):
            raise ValueError(f"Invalid {prefix} label: {value!r}; use letters and numbers only.")
        labels.append(prefix + "-" + value)
    return unique_names(labels)

# Stable BIDS 1.11.2 datatype directories; the broader recognition registry is not a schema.
RAW_TYPES = frozenset("anat func dwi fmap perf mrs pet micr eeg ieeg meg emg nirs beh motion".split())
BIDS_VERSION = "1.11.2"

def dataset_plan(root, containers, *, package=True, mode="new", raw=True, source=False,
                 derivatives=False, analyses=False, workspaces=False, modalities=(),
                 subjects=(), sessions=(None,), modality_subjects=None, pipelines=(),
                 support=(), scaffold=True, study_branches=(), study_readme=False, study_children=None, legacy=False, cohort_subjects=None, coverage=None, acquisition_configs=None, modality_counts=None):
    plan = DatasetPlan(root)
    plan.must_exist.append(plan.root)
    containers = unique_names(containers)
    modalities = unique_names(modalities)
    if mode not in {"new", "add", "extend"}:
        raise ValueError("Unrecognized dataset action.")
    if not containers:
        raise ValueError("Provide at least one dataset name.")
    if not any((raw, source, derivatives, analyses, workspaces, study_branches, study_readme)):
        raise ValueError("Select at least one building block.")
    if not package and not raw:
        raise ValueError("Standalone BIDS placement requires the BIDS root building block.")
    if not raw and (modalities or support):
        raise ValueError("Enable the BIDS root to configure modalities and root support.")
    if not package and (analyses or workspaces or study_branches or study_readme):
        raise ValueError("Study/project organization requires project package placement.")
    study_children = study_children or {}
    if set(study_children) - set(study_branches):
        raise ValueError("Study subfolders must belong to selected study components.")
    subjects = tuple(bids_labels(subjects, "sub"))
    sessions = tuple(bids_labels(sessions, "ses")) if sessions and sessions[0] is not None else (None,)
    modality_subjects = {m: bids_labels(ids, "sub") for m, ids in (modality_subjects or {}).items()}
    cohort_subjects = {k:bids_labels(v,"sub") for k,v in (cohort_subjects or {}).items()}
    from .design import coverage_enabled, filename_patterns
    coverage = coverage or {}
    acquisition_configs = acquisition_configs or {}
    modality_counts = modality_counts or {}
    if scaffold and sum(len(cohort_subjects.get(n,subjects)) for n in containers)*len(sessions)*max(1,len(modalities)) > MAX_ENTRIES:
        raise ValueError("Requested structure is too large; split by dataset or participant batch.")
    if scaffold and raw:
        # Calculate expansion before constructing any paths.
        count = sum(len(modality_subjects.get(m, subjects)) for m in modalities if m in RAW_TYPES)
        if not any(m in RAW_TYPES for m in modalities):
            count = len(subjects)
        if count * len(sessions) * len(containers) > MAX_ENTRIES:
            raise ValueError("Requested structure is too large; split by dataset or participant batch.")
    for name in containers:
        base = ("data", name) if package else (name,)
        target = plan.root.joinpath(*base)
        if mode in {"new", "add"}:
            plan.must_be_new.append(target)
        if mode == "extend":
            plan.must_exist.append(target)
        if mode == "add":
            plan.must_exist.append(target.parent)
        if mode == "extend" and not target.is_dir():
            raise ValueError(f"Existing dataset not found: {target}")
        if mode == "add" and not target.parent.is_dir():
            raise ValueError(f"Existing data parent not found: {target.parent}")
        plan.directory(*base)
        for branch in unique_names(study_branches):
            plan.directory(*base, branch)
            for child in study_children.get(branch, ()):
                plan.directory(*base, branch, *nested_components(child))
        if study_readme:
            roles = "\n".join(f"- `{branch}/`: {PROJECT_BRANCH_RATIONALE.get(branch, 'Study-specific materials.')}" for branch in study_branches)
            plan.file(base + ("README.md",), f"# {name}\n\nDraft study package overview.\n\n"
                      "## Study objective and responsible team\n\n## Dataset and provenance\n\n"
                      "## Access conditions and DMP reference\n\n## Processing and analysis outputs\n\n"
                      f"## Study-specific academic components\n\n{roles or 'No supporting components selected.'}\n\nBIDS data (if selected) are located in the raw dataset subdirectory. This README is outside the BIDS dataset.\n\n[NIM Studio architecture and principles]({NIM_ARCHITECTURE_URL})\n")
        bids = base + (("raw_bids" if legacy else "rawbids"),) if package else base
        if package and legacy and (target / "rawbids").exists():
            raise ValueError("Formal rawbids/ detected; select BIDS study placement.")
        if package and not legacy:
            if (target / "raw_bids").exists():
                raise ValueError("Legacy raw_bids/ detected; select Legacy placement.")
            plan.file(base + ("dataset_description.json",), json.dumps({"Name": name, "BIDSVersion": BIDS_VERSION, "DatasetType": "study"}, indent=2) + "\n")
        if package and (target / "dataset_description.json").is_file():
            existing_type = json.loads((target / "dataset_description.json").read_text(encoding="utf-8")).get("DatasetType", "raw")
            if existing_type != "study":
                raise ValueError(f"{target} is not a study dataset; use standalone placement.")

        if raw:
            plan.directory(*bids)
            plan.bids_roots.append(plan.root.joinpath(*bids))
            plan.file(bids + ("dataset_description.json",), json.dumps(
                {"Name": name, "BIDSVersion": BIDS_VERSION, "DatasetType": "raw"}, indent=2) + "\n")
            # Header only: planned subjects must not be reported as observed participants.
            plan.file(bids + ("participants.tsv",), "participant_id\n")
            for folder in support:
                plan.directory(*bids, folder)
            if "phenotype" in modalities:
                plan.directory(*bids, "phenotype")
            for modality in modalities:
                if modality not in RAW_TYPES and modality != "phenotype":
                    plan.directory(*(base if package else bids), "sourcedata", modality)
            if scaffold:
                cohort_ids = cohort_subjects.get(name, subjects)
                for modality in modalities:
                    if modality not in RAW_TYPES:
                        continue
                    for subject in cohort_ids[:modality_counts.get(modality, len(cohort_ids))]:
                        if modality in modality_subjects and subject not in modality_subjects[modality]:
                            continue
                        for session in sessions:
                            if not coverage_enabled(coverage,name,subject,session,modality):
                                continue
                            parts = bids + (subject,) + ((session,) if session else ()) + (modality,)
                            plan.directory(*parts)
                            plan.expected[parts] = filename_patterns(subject,session,modality,acquisition_configs.get(modality,{}))
                if not any(m in RAW_TYPES for m in modalities):
                    for subject in cohort_ids:
                        for session in sessions:
                            if coverage_enabled(coverage,name,subject,session,"*"):
                                plan.directory(*bids,subject,*((session,) if session else ()))
        if source:
            plan.directory(*(base if package else bids), "sourcedata")
        if derivatives:
            plan.directory(*(base if package else bids), "derivatives")
            for pipeline in unique_names(pipelines):
                plan.directory(*(base if package else bids), "derivatives", pipeline)
    if analyses:
        plan.directory("analysis")
    if workspaces:
        plan.directory("workspaces")
    plan.notes += ["The preview lists planned entries only; unrelated existing content is untouched.",
                   "Existing metadata is never repaired or replaced by this builder; use Metadata Builder for review.",
                   "Structural scaffold only; no recordings or dummy image files are created.",
                   "Metadata stubs contain no invented participant records. Validate populated data separately.",
                   "Non-BIDS modality folders are routed to sourcedata; derivative folders are optional pipeline placeholders."]
    return plan
