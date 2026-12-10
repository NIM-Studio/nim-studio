"""Bundled, reusable NIM Studio document and form templates."""
from importlib.resources import files


def template_bytes(name: str) -> bytes:
    """Read a bundled template without requiring a source checkout."""
    if not name or "/" in name or "\\" in name or name in {".", ".."}:
        raise ValueError("Expected a single template filename.")
    return files(__package__).joinpath(name).read_bytes()
