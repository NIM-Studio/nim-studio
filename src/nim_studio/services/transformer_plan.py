"""Read-only plan helpers for Transformer architecture and safety."""
from pathlib import Path
from collections import Counter


def within(path, root):
    try:
        Path(path).resolve().relative_to(Path(root).resolve())
        return True
    except (ValueError, OSError):
        return False


def tree_lines(paths, limit=300):
    tree = {}
    for rel in sorted(set(paths)):
        current = tree
        for part in str(rel).replace("\\", "/").split("/"):
            if part:
                current = current.setdefault(part, {})
    out = []
    def visit(node, prefix=""):
        for i, (name, children) in enumerate(sorted(node.items())):
            if len(out) >= limit:
                return
            last = i == len(node)-1
            out.append(prefix + ("└── " if last else "├── ") + name + ("/" if children else ""))
            if children:
                visit(children, prefix + ("    " if last else "│   "))
    visit(tree)
    if len(out) >= limit:
        out.append("… preview limited; mapping table retains all rows")
    return "\n".join(out)


def plan_safety(rows, root, sources=()):
    issues = []
    root = Path(root).resolve()
    targets = Counter()
    source_paths = {Path(r["source"]).resolve() for r in rows if r.get("source")}
    for index, row in enumerate(rows, 1):
        if not row.get("included"):
            continue
        if not row.get("target") or not row.get("source"):
            issues.append(f"Row {index}: missing source or destination.")
            continue
        source, target = Path(row["source"]), Path(row["target"])
        if not source.is_file() or source.is_symlink():
            issues.append(f"Row {index}: source is missing or is a symlink.")
        if sources and not any(within(source, r) for r in sources):
            issues.append(f"Row {index}: source is outside the selected locations.")
        if not within(target, root) or target.resolve() == root:
            issues.append(f"Row {index}: destination escapes the output root or names the root.")
        if target.resolve() in source_paths or any(within(target, s) for s in sources):
            issues.append(f"Row {index}: destination overlaps source data.")
        if source.suffix.lower() in {".dcm", ".ima", ".par", ".rec"}:
            issues.append(f"Row {index}: raw conversion is deferred; exclude this object.")
        targets[str(target.resolve())] += 1
    if any(n > 1 for n in targets.values()):
        issues.append("Multiple included rows map to the same destination. Resolve collisions before applying.")
    return issues
