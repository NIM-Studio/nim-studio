"""One read-only plan for preview, export and additive directory creation."""
from dataclasses import dataclass, field
from pathlib import Path, PureWindowsPath
import json
import re
import stat
from nim_studio.modules.project_setup.profiles import PROJECT_BRANCH_RATIONALE, NIM_ARCHITECTURE_URL
from .dmp_template import dmp_template_bytes

MAX_ENTRIES = 100_000
PREVIEW_LIMIT = 500

def component(value):
    value = str(value).strip()
    if (not value or value in {".", ".."} or
        re.search(r'[<>:"/\\|?*\x00-\x1f]', value) or
        value.endswith(".") or len(value.encode("utf-8")) > 255 or PureWindowsPath(value).is_reserved()):
        raise ValueError(f"Invalid folder name: {value!r} (use a single portable name)")
    return value

def unique_names(values):
    result = []
    seen = set()
    for value in values:
        name = component(value)
        if name.casefold() in seen:
            raise ValueError(f"Duplicate name: {name}")
        seen.add(name.casefold())
        result.append(name)
    return result

def nested_components(value):
    parts = tuple(component(part) for part in value.split("/"))
    if len(parts) > 16:
        raise ValueError("Custom project paths may contain at most 16 levels.")
    return parts

def linked(path):
    if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
        return True
    try:
        return bool(getattr(path.lstat(), "st_file_attributes", 0) &
                    getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))
    except FileNotFoundError:
        return False

@dataclass
class ArchitecturePlan:
    root: Path
    directories: set = field(default_factory=set)
    files: dict = field(default_factory=dict)
    notes: list = field(default_factory=list)
    must_be_new: list = field(default_factory=list)
    must_exist: list = field(default_factory=list)
    existing: set = field(default_factory=set)
    preferred_root_order: tuple = ()

    def __post_init__(self):
        self.root = Path(self.root).expanduser().absolute()
        self.directories.add(())

    def directory(self, *parts):
        path = tuple(component(p) for p in parts)
        for i in range(len(path)+1):
            self.directories.add(path[:i])
        if len(self.directories) + len(self.files) > MAX_ENTRIES:
            raise ValueError(f"Plan exceeds {MAX_ENTRIES:,} entries. Split into smaller batches.")

    def file(self, parts, content):
        self.directory(*parts[:-1])
        self.files[tuple(component(p) for p in parts)] = content
        if len(self.directories) + len(self.files) > MAX_ENTRIES:
            raise ValueError("Plan exceeds the entry limit.")

    def preflight(self):
        # Check all planned targets before writing; no traversal through links.
        for ancestor in reversed(self.root.parents):
            if linked(ancestor) or (ancestor.exists() and not ancestor.is_dir()):
                raise ValueError(f"Unsafe destination ancestor: {ancestor}")
        for path in self.must_be_new:
            if path.exists() or linked(path):
                raise ValueError(f"Already exists: {path}. Select extend mode to add missing folders.")
        for path in self.must_exist:
            if not path.is_dir() or linked(path):
                raise ValueError(f"Required directory is no longer available: {path}")
        self.existing.clear()
        folded = {}
        existing_case = {}
        for parts in sorted(self.directories | self.files.keys(), key=lambda p: (len(p), p)):
            key = tuple(p.casefold() for p in parts)
            if key in folded and folded[key] != parts:
                raise ValueError(f"Case-insensitive path collision: {'/'.join(parts)}")
            folded[key] = parts
            path = self.root.joinpath(*parts)
            if path.name and path.parent.is_dir():
                if path.parent not in existing_case:
                    # Only inspect immediate child names, no recursive inventory.
                    names = {}
                    for child in path.parent.iterdir():
                        names.setdefault(child.name.casefold(), set()).add(child.name)
                    existing_case[path.parent] = names
                actual = existing_case[path.parent].get(path.name.casefold(), set())
                if actual and actual != {path.name}:
                    raise ValueError(f"Existing case-insensitive collision at {path.parent}: {sorted(actual)} vs {path.name}")
            if linked(path):
                raise ValueError(f"Symbolic link or junction in planned path: {path}")
            if path.exists() and not (path.is_dir() if parts in self.directories else path.is_file()):
                raise ValueError(f"File/folder conflict: {path}")
            if path.exists():
                self.existing.add(parts)
            if parts in self.files and parts in self.directories:
                raise ValueError(f"Conflicting planned path: {path}")
        return self

    def render(self, title=None, limit=PREVIEW_LIMIT):
        if limit is None:
            limit = len(self.directories) + len(self.files)
        children = {}
        for path in self.directories | self.files.keys():
            if path:
                children.setdefault(path[:-1], []).append(path)
        lines = [f"# {title or self.root.name}", "", "Target: " + str(self.root),
                 f"Plan: {len(self.directories):,} folders (including root) · {len(self.files):,} files",
                 "Additive only · existing files are preserved", "", self.root.name + "/"]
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
                walk(path, pad + ("    " if last else "│   "))
        walk((), "")
        total = len(self.directories) + len(self.files) - 1
        if shown < total:
            lines += [f"… {total-shown:,} additional planned entries not shown."]
        if self.notes:
            lines += ["", "Planning notes:"] + ["- " + note for note in self.notes]
        return "\n".join(lines)

    def apply(self):
        self.preflight()
        created, preserved = [], []
        try:
            self._apply_entries(created, preserved)
        except (OSError, ValueError) as exc:
            raise OSError(f"Creation stopped after {len(created)} new entries. Existing data was not overwritten. "
                          f"Partial new folders/files may remain; review the target and use extend mode to resume. {exc}") from exc
        return created, preserved

    def _apply_entries(self, created, preserved):
        for parts in sorted(self.directories, key=lambda p: (len(p), p)):
            path = self.root.joinpath(*parts)
            if linked(path):
                raise ValueError(f"Unsafe directory: {path}")
            if path.is_dir():
                preserved.append(path)
            else:
                path.mkdir(parents=not parts, exist_ok=False)
                created.append(path)
        for parts, content in sorted(self.files.items()):
            path = self.root.joinpath(*parts)
            if linked(path):
                raise ValueError(f"Unsafe file: {path}")
            try:
                if isinstance(content, bytes):
                    with path.open("xb") as stream:
                        stream.write(content)
                else:
                    with path.open("x", encoding="utf-8", newline="") as stream:
                        stream.write(content)
                created.append(path)
            except FileExistsError:
                if not path.is_file():
                    raise
                preserved.append(path)

def project_plan(root, branches, *, readme=False, governance=False):
    plan = ArchitecturePlan(root)
    plan.preferred_root_order = tuple(branches)
    for branch in unique_names(branches):
        plan.directory(branch)
        for child in branches[branch]:
            plan.directory(branch, *nested_components(child))
    if readme:
        lines = [f"# {plan.root.name}", "", "Draft research project overview — review before use.", "",
                 "## Study objectives and ownership", "To be completed by the research team.", "",
                 "## Directory roles"]
        lines += [f"- `{branch}/`: {PROJECT_BRANCH_RATIONALE.get(branch, 'Custom research component.')}" for branch in branches]
        lines += ["", "## Data handling", "Record access approvals, storage location, retention, data provenance, and dataset versions in the approved DMP.",
                  "Do not store personally identifying information in this document.", "",
                  "## Reproducibility", "Document software versions, execution instructions, input/output lineage, and citations."]
        lines += ["", f"[NIM Studio architecture and principles]({NIM_ARCHITECTURE_URL})"]
        plan.file(("README.md",), "\n".join(lines) + "\n")
    if governance:
        org_branch = "org" if "org" in branches else "admin"
        if org_branch not in branches:
            raise ValueError("Select the Org or legacy Admin branch to create a governance template.")
        plan.file((org_branch, "dmp", "data_management_plan_draft.docx"), dmp_template_bytes())
    plan.notes.append("Project-level organization is a NIM convention, not a BIDS requirement. The preview lists planned entries only; unrelated existing content is untouched.")
    if "data" in branches:
        plan.notes.append("Keep identifying records in separately access-controlled storage; folders do not enforce permissions.")
    return plan
