"""NIM Studio application entry point."""
import sys

# Support execution of the original script entry point without installation.
if not __package__ and not getattr(sys, "frozen", False):
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nim_studio.core.compat import QApplication, ctypes, os, sys
from nim_studio.core.constants import APP_NAME, APP_VERSION
from nim_studio.ui.main_window import NIMStudio
from nim_studio.ui.widgets.modality_config import ModalityConfigBox


def main():
    if os.name == "nt":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "sara.monteiro.nimstudio"
            )
        except Exception:
            pass

    app = QApplication(sys.argv)

    app.setOrganizationName("NIM-Studio")
    app.setOrganizationDomain("nim-studio")
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)

    window = NIMStudio()

    window.show()

    if hasattr(app, "exec"):
        return app.exec()

    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
