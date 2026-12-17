"""Backup exemption applies only to the disposable tutorial working copy."""
from pathlib import Path


def is_tutorial_selection(workspace, sources, destination, tutorial_active):
    if not tutorial_active or not workspace or not destination or not sources:
        return False
    try:
        root = Path(workspace).resolve()
        sample = root / "source"
        if sample.resolve() != sample or not sample.is_dir():
            return False
        return (all(str(source).strip() and Path(source).expanduser().resolve().is_relative_to(sample)
                    for source in sources)
                and Path(destination).expanduser().resolve().is_relative_to(root))
    except (OSError, RuntimeError, TypeError, ValueError):
        return False
