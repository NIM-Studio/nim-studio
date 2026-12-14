"""Evidence-preserving grouping and conservative audit statistics."""
from collections import defaultdict


def merge_evidence(rows):
    """Combine only identical pairs; never transfer evidence to another pair."""
    merged = {}
    for row in rows:
        key = frozenset((row["path"], row["reference_path"]))
        if len(key) != 2:
            continue
        previous = merged.get(key)
        if previous is None:
            merged[key] = dict(row)
            continue
        reasons = "; ".join(dict.fromkeys(
            (previous["reason"] + "; " + row["reason"]).split("; ")
        ))
        if row.get("content_hash"):
            merged[key] = dict(row)
        merged[key]["reason"] = reasons
    return list(merged.values())


def audit_statistics(files, rows):
    exact = [r for r in rows if r.get("content_hash")]
    groups = defaultdict(set)
    for row in exact:
        groups[row["group"]].update((row["path"], row["reference_path"]))
    redundant = {r["path"]: r for r in exact}
    involved = set().union(*groups.values()) if groups else set()
    suspected = {r["path"] for r in rows if not r.get("content_hash")}
    return {
        "eligible_files": len(files),
        "exact_groups": len(groups),
        "exact_group_files": len(involved),
        "redundant_copies": len(redundant),
        "potential_candidates": len(suspected),
        "potential_savings_bytes": sum(
            r["size_bytes"] for r in redundant.values() if r.get("reclaimable", False)
        ),
    }
