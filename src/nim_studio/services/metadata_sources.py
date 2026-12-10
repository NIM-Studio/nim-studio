"""Conservative local BIDS sidecar inheritance, not a complete schema validator."""
from pathlib import Path
from nim_studio.services.assessment import read_json

def identity(name):
    name = name[:-7] if name.endswith(".nii.gz") else name.split(".", 1)[0]
    tokens = name.split("_")
    return tokens[-1], frozenset(t for t in tokens[:-1] if "-" in t)

def inherited_metadata(root, path):
    root, path = Path(root), Path(path)
    if path.suffix.lower() == ".json":
        return {}
    try:
        relative = path.relative_to(root)
    except ValueError:
        return {}
    suffix, tokens = identity(path.name)
    if not suffix or not tokens:
        return {}
    dirs = [root]
    for part in relative.parts[:-1]:
        dirs.append(dirs[-1] / part)
    result = {}
    for folder in dirs:
        groups = {}
        for candidate in sorted(folder.glob("*.json")):
            if candidate.is_symlink():
                continue
            other_suffix, other_tokens = identity(candidate.name)
            if other_suffix != suffix or not other_tokens.issubset(tokens):
                continue
            try:
                value = read_json(candidate)
            except (OSError, ValueError):
                continue
            groups.setdefault(len(other_tokens), []).append(value)
        # Within a level, exclude conflicting same-specificity values rather
        # than choosing an arbitrary sidecar. More-specific data can resolve it.
        for specificity in sorted(groups):
            values, conflicts = {}, set()
            for data in groups[specificity]:
                for key, value in data.items():
                    if key in values and values[key] != value:
                        conflicts.add(key)
                    else:
                        values[key] = value
            for key in conflicts:
                result.pop(key, None)
                values.pop(key, None)
            result.update(values)
    return result
