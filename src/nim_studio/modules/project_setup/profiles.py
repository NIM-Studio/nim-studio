"""Research-project presets; neither preset changes the BIDS standard."""
from nim_studio.standards.project_structure import PROJECT_BRANCHES

NIM_ARCHITECTURE_URL = "https://nim-studio.readthedocs.io/en/latest/framework/nim_architecture.html"
BIDS_STUDY_URL = "https://bids-specification.readthedocs.io/en/stable/common-principles.html#study-dataset"
# Read-only reference: not an executable project plan.
BIDS_STUDY_REFERENCE = (
    "data/<study-name>/",
    "  ├─ dataset_description.json  (DatasetType: study)",
    "  ├─ sourcedata/               (original acquisitions, optional)",
    "  ├─ rawbids/                  (raw BIDS dataset)",
    "  │  ├─ dataset_description.json",
    "  │  ├─ participants.tsv       (optional)",
    "  │  └─ sub-<label>/",
    "  │     └─ [ses-<label>/]<datatype>/",
    "  └─ derivatives/              (optional)",
    "     └─ <pipeline>/            (own dataset_description.json if BIDS)",
    "        └─ tpl-<label>/         (study-generated atlases/templates)",
)
BETA = {key: tuple(value) for key, value in PROJECT_BRANCHES.items()}
COMPACT = {
    "org": ("recruitment", "ethics", "dmp", "preregistration", "budget", "team",
              "communication", "design/protocol", "design/tasks", "design/stimuli",
              "design/instruments", "design/case_report_forms", "recruitment/planning",
              "dmp/sops", "design/tasks/instructions", "design/tasks/scripts", "design/tasks/stimuli"),
    "code": ("pipelines", "scripts", "notebooks", "configs", "temp", "archive"),
    "data": (),  # Dataset Setup owns all dataset-specific folders.
    "analysis": ("exploratory", "confirmatory", "statistics", "figures", "tables", "final", "models", "temp"),
    "manuscript": ("drafts", "submissions", "cover_letters", "reviews", "responses", "literature", "figures", "tables"),
    "references": ("atlases", "templates", "masks", "brainmaps", "lookup_tables", "reference_datasets", "documentation", "standards", "papers"),
}
PROFILES = {"Compact research package": COMPACT, "Beta / original hierarchy": BETA}
PROJECT_BRANCH_RATIONALE = {
    "org": "Organization, governance, study design, approvals, recruitment and planning.",
    "admin": "Legacy administration and governance.",
    "design": "Study protocols, tasks, instruments and experimental materials (beta layout).",
    "code": "Reusable scripts, pipelines, notebooks and execution configuration.",
    "data": "Study/dataset container. Dataset Setup defines its internal architecture; project setup does not create BIDS roots.",
    "analysis": "Research analyses and publication-facing outputs, not BIDS derivative datasets.",
    "manuscript": "Writing, submissions, reviewer responses and manuscript-specific materials.",
    "references": "Reusable external atlases, templates, masks and brain maps shared across studies. Record provenance and licenses. Study-generated atlases belong in BIDS derivatives, organized by spatial template (tpl-<label>).",
}
OPTIONAL_PROJECT_CHILDREN = frozenset(("temp", "archive", "models", "recruitment/planning", "dmp/sops",
    "design/tasks/instructions", "design/tasks/scripts", "design/tasks/stimuli", "documentation", "standards", "papers"))

def recommended_child(path):
    return path not in OPTIONAL_PROJECT_CHILDREN

def default_branches(name):
    profile = PROFILES[name]
    return {branch: [child for child in children if name == "Beta / original hierarchy" or (branch != "data" and recommended_child(child))]
            for branch, children in profile.items()}


def folder_paths(paths):
    """Expand relative paths into ordered, unique nodes, including parents."""
    result = {}
    for path in paths:
        parts = path.split("/")
        for depth in range(1, len(parts) + 1):
            result.setdefault("/".join(parts[:depth]), None)
    return tuple(result)


def change_path_selection(selected, path, checked):
    """Selecting a child selects its ancestors; clearing a parent clears descendants."""
    selected = set(selected)
    if checked:
        selected.update(folder_paths([path]))
    else:
        selected = {p for p in selected if p != path and not p.startswith(path + "/")}
    return selected


COMPLETE_PRESET = "Complete research project repository"
LEGACY_PRESET = "NIM-Studio Legacy Version"
COMPACT_PROFILE = "Compact research package"
BETA_PROFILE = "Beta / original hierarchy"
PRESETS = {
    COMPLETE_PRESET: None,
    "Organization only": ("org", "admin", "design"),
    "BIDS data only": ("data",),
    "Core research package (code + data)": ("code", "data"),
    LEGACY_PRESET: None,
    "Custom": (),
}
PRESET_DESCRIPTIONS = {
    COMPLETE_PRESET: "Research components with default subfolders; Data is a container for BIDS study datasets configured in Dataset Setup.",
    "Organization only": "Governance, study design, ethics, recruitment and planning.",
    "BIDS data only": "Creates data/ only. Group source, raw BIDS and derived data per study in Dataset Setup.",
    "Core research package (code + data)": "Research code and the data/ container. BIDS study groups are configured in Dataset Setup.",
    LEGACY_PRESET: "Original beta hierarchy and predefined folders; these legacy Data paths are not a BIDS study dataset.",
    "Custom": "Choose any components or subfolders.",
}

def preset_branches(hierarchy, preset):
    """Return standard selections only; free-text customizations are independent."""
    if preset == "Custom":
        raise ValueError("Custom preserves the current selection rather than replacing it.")
    defaults = default_branches(hierarchy)
    allowed = PRESETS[preset]
    selected = {b: children for b, children in defaults.items() if allowed is None or b in allowed}
    if preset in ("BIDS data only", "Core research package (code + data)"):
        selected["data"] = []
    return selected


def preset_hierarchy(preset, current=COMPACT_PROFILE):
    """One visible selector chooses both purpose and layout; Custom keeps layout."""
    if preset == "Custom":
        return current
    return BETA_PROFILE if preset == LEGACY_PRESET else COMPACT_PROFILE
