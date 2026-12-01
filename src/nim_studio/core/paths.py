"""Source package location, independent of extracted module locations."""
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
