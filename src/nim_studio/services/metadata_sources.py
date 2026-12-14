"""Conservative local BIDS sidecar inheritance, not a complete schema validator."""
from pathlib import Path
from nim_studio.services.assessment import read_json

def identity(name):
    name = name[:-7] if name.endswith(".nii.gz") else name.split(".", 1)[0]
    tokens = name.split("_")
    return tokens[-1], frozenset(t for t in tokens[:-1] if "-" in t)

def sidecar_index(folder):
    """Index one directory; callers may cache this for one scan only."""
    entries = []
    for candidate in sorted(folder.glob("*.json")):
        if candidate.is_symlink():
            continue
        try:
            value = read_json(candidate)
        except (OSError, ValueError):
            continue
        suffix, tokens = identity(candidate.name)
        entries.append((suffix, tokens, value))
    return entries


def inherited_metadata(root, path, cache=None):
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
        if cache is None:
            entries = sidecar_index(folder)
        else:
            if folder not in cache:
                cache[folder] = sidecar_index(folder)
            entries = cache[folder]
        for other_suffix, other_tokens, value in entries:
            if other_suffix == suffix and other_tokens.issubset(tokens):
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
