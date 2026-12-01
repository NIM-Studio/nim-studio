"""Extracted beta methods; shared application state retained for compatibility."""
from nim_studio.core.compat import Path, sys
from nim_studio.core.paths import PACKAGE_ROOT


class ResourceMixin:
    def app_resource_path(self, relative_path):
        relative_path = Path(relative_path)

        candidate_paths = []

        if hasattr(sys, "_MEIPASS"):
            bundle_root = Path(sys._MEIPASS)

            candidate_paths.extend(
                [
                    bundle_root / "nim_studio" / relative_path,
                    bundle_root / relative_path,
                ]
            )

        source_root = PACKAGE_ROOT

        candidate_paths.extend(
            [
                source_root / relative_path,
                Path.cwd() / relative_path,
            ]
        )

        for candidate in candidate_paths:
            if candidate.exists():
                return candidate

        # Return the expected primary location so that error messages
        # show where the application attempted to find the resource.
        if hasattr(sys, "_MEIPASS"):
            return (
                Path(sys._MEIPASS)
                / "nim_studio"
                / relative_path
            )

        return source_root / relative_path
