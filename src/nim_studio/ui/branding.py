"""Extracted beta methods; shared application state retained for compatibility."""
from nim_studio.core.compat import Path, QApplication, QIcon, QPixmap, Qt, sys
from nim_studio.core.paths import PACKAGE_ROOT


class BrandingMixin:
    def get_asset_path(self, filename):
        return self.app_resource_path(Path("assets") / filename)

    def load_logo(self):
        candidate_paths = [
            self.get_asset_path("NIMlogo.png"),
            self.get_asset_path("NIMicon.png"),
            Path.cwd() / "NIMlogo.png",
            PACKAGE_ROOT / "NIMlogo.png",
        ]

        for path in candidate_paths:
            if path.exists():
                pixmap = QPixmap(str(path))

                if not pixmap.isNull():
                    self.logo_label.setPixmap(
                        pixmap.scaled(
                            76,
                            76,
                            Qt.KeepAspectRatio,
                            Qt.SmoothTransformation
                        )
                    )
                    return

        self.logo_label.setText("NIM")
        self.logo_label.setAlignment(Qt.AlignCenter)

    def load_window_icon(self):
        # macOS uses the native application bundle icon.
        if sys.platform == "darwin":
            return

        candidate_paths = [
            *([self.get_asset_path("NIMicon-windows.ico")] if sys.platform == "win32" else []),
            self.get_asset_path("NIMicon.png"),
            self.get_asset_path("NIMlogo.png"),
            Path.cwd() / "NIMicon.png",
            Path.cwd() / "NIMlogo.png",
            PACKAGE_ROOT / "NIMicon.png",
            PACKAGE_ROOT / "NIMlogo.png",
        ]

        for path in candidate_paths:
            if path.exists():
                icon = QIcon(str(path))

                if not icon.isNull():
                    self.setWindowIcon(icon)

                    app = QApplication.instance()
                    if app is not None:
                        app.setWindowIcon(icon)

                    return
