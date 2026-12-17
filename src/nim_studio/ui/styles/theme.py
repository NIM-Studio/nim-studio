"""Shared presentation only: theme tokens, Qt styles, and global theme toggle.

Module layouts and processing code are independent of this stylesheet.
"""
try:
    from PySide6.QtCore import QSettings
    from PySide6.QtGui import QColor, QPalette
except ImportError:
    from PySide2.QtCore import QSettings
    from PySide2.QtGui import QColor, QPalette

from nim_studio.core.compat import QPushButton

THEMES = {
    "dark": dict(bg="#101117", panel="#181a22", soft="#20232e", text="#e9eaf0",
                 muted="#9ca2b5", line="#303443", accent="#a99aff", primary="#7763e7",
                 good="#63d3a7", warn="#e6bf78", bad="#f28a96",
                 noticebg="#29251c", noticeedge="#78602f", noticeband="#f0c65c",
                 noticetitle="#f3ce76", noticedetail="#c8bda2"),
    "light": dict(bg="#f5f6fa", panel="#ffffff", soft="#eef0f6", text="#232638",
                  muted="#697186", line="#dce0e8", accent="#7057c6", primary="#755ce1",
                  good="#167952", warn="#916017", bad="#aa364d",
                  noticebg="#fff7df", noticeedge="#d6b563", noticeband="#f0c65c",
                  noticetitle="#714b0a", noticedetail="#705c3a"),
}


def stylesheet(t, check_icon=""):
    # Keep the original object names so every existing module inherits the theme.
    # Use Qt's platform font instead of forcing Arial.
    return """
    QWidget { background: @bg; color: @text; font-size: 13px; }
    QLabel { background: transparent; color: @text; }
    QLabel#TitleLabel { font-size: 24px; font-weight: 700; color: @accent; }
    QLabel#PageTitle { font-size: 24px; font-weight: 650; color: @text; }
    QLabel#SubtitleLabel, QLabel#VersionLabel, QLabel#CopyrightLabel,
    QLabel#HintLabel { color: @muted; }
    QLabel#HintLabel { font-size: 12px; }
    QLabel#WarningLabel { color: @bad; font-weight: 600; }
    QLabel#SectionTitle { font-size: 15px; font-weight: 650; }
    QLabel#Badge, QLabel#MetricValue {
        background: @soft; border: 1px solid @line; border-radius: 6px;
        padding: 4px 8px; color: @muted;
    }
    QLabel#MetricValue { color: @text; font-size: 17px; font-weight: 650; }
    QLabel#ScoreCard {
        background: @panel; border: 1px solid @line; border-radius: 10px;
        padding: 12px; font-weight: 600; font-size: 14px;
    }
    QLabel#ToolTitle { font-size: 14px; font-weight: 650; }
    QFrame#QualityPanel {
        background: @soft; border: 1px solid @line; border-radius: 8px;
    }
    QFrame#QualityPanel QLabel, QFrame#QualityPanel QWidget { background: transparent; }
    QListWidget#ModuleSidebar {
        background: @panel; border: 1px solid @line; border-radius: 10px;
        padding: 7px; outline: none;
    }
    QListWidget#ModuleSidebar::item {
        padding: 11px 10px; border-radius: 6px; color: @muted;
        border-left: 3px solid transparent;
    }
    QListWidget#ModuleSidebar::item:selected {
        background: @soft; color: @accent; font-weight: 650;
        border-left: 3px solid @accent;
    }
    QListWidget#ModuleSidebar::item:hover { background: @soft; color: @text; }
    QFrame#ProcessingStatusCard {
        background: @panel; border: 1px solid @line; border-radius: 10px;
    }
    QLabel#ProcessingStatusTitle { background: transparent; color: @text; font-size: 12px; font-weight: 650; }
    QLabel#ProcessingStatusLabel { background: transparent; color: @muted; font-size: 11px; }
    QPushButton#ProcessingStatusCancel { background: transparent; color: @accent; font-size: 10px; padding: 1px 5px; }
    QProgressBar#ProcessingStatusTrack { background: @line; border: none; border-radius: 2px; padding: 0; }
    QProgressBar#ProcessingStatusTrack::chunk { background: @accent; border-radius: 2px; }
    QTreeView#TransformerArchitectureTree {
        background: @panel; alternate-background-color: @soft; color: @text;
        border: 1px solid @line; border-radius: 7px; selection-background-color: @primary;
    }
    /* Direct-transform disclaimer only. All other group boxes retain their style. */
    QGroupBox#TransformerBackupNotice {
        background: @noticebg; border: 1px solid @noticeedge; border-radius: 9px;
        margin: 0; padding: 0;
    }
    QLabel#TransformerBackupBand {
        background: @noticeband; color: #34270e; font-size: 30px; font-weight: 750;
        border-top-left-radius: 8px; border-bottom-left-radius: 8px;
    }
    QLabel#TransformerBackupTitle {
        color: @noticetitle; font-size: 14px; font-weight: 700;
    }
    QLabel#TransformerBackupMessage { color: @text; font-weight: 500; }
    QLabel#TransformerBackupDetail { color: @noticedetail; font-weight: 400; font-size: 12px; }
    QCheckBox#TransformerBackupConfirmation {
        background: transparent; color: @noticetitle; font-weight: 650;
    }
    QCheckBox#TransformerBackupConfirmation::indicator {
        border: 1px solid @noticeedge; background: @noticebg;
    }
    QCheckBox#TransformerBackupConfirmation::indicator:checked {
        border: 1px solid @noticeedge; background: @primary;
    }
    /* Tutorial control only; the rest of the global theme is unchanged. */
    QFrame#TutorialModeCard {
        background: @panel; border: 1px solid @line; border-radius: 10px;
    }
    QLabel#TutorialModeTitle {
        background: transparent; color: @text; font-size: 13px; font-weight: 650;
    }
    QLabel#TutorialModeStatus {
        background: transparent; color: @muted; font-size: 11px;
    }
    QPushButton#TutorialModeToggle {
        background: @soft; color: @muted; border: 1px solid @line;
        border-radius: 12px; padding: 0; font-size: 10px; font-weight: 650;
    }
    QPushButton#TutorialModeToggle:checked {
        background: @primary; color: white; border-color: @primary;
    }
    QPushButton#TutorialModeToggle:hover, QPushButton#TutorialModeToggle:focus {
        border-color: @accent;
    }
    QPushButton#TutorialModeToggle:disabled {
        background: @soft; color: @muted; border-color: @line;
    }
    QProgressBar#TutorialModeTrack {
        background: @line; border: none; border-radius: 2px; padding: 0;
    }
    QProgressBar#TutorialModeTrack::chunk {
        background: @accent; border-radius: 2px;
    }
    QTabWidget::pane { border: 0; background: @bg; }
    QTabBar::tab {
        background: @panel; color: @muted; padding: 8px 15px;
        margin-right: 4px; border: 1px solid @line; border-radius: 6px;
    }
    QTabBar::tab:selected { background: @soft; color: @accent; border-color: @accent; font-weight: 600; }
    QTabBar::tab:hover { color: @accent; }
    QGroupBox {
        background: @panel; border: 1px solid @line; border-radius: 10px;
        font-weight: 650; margin-top: 12px; padding-top: 8px;
    }
    QGroupBox::title {
        subcontrol-origin: margin; subcontrol-position: top left;
        left: 11px; padding: 0 6px; color: @text;
    }
    QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QTextEdit, QTextBrowser,
    QPlainTextEdit {
        background: @soft; color: @text; border: 1px solid @line;
        border-radius: 7px; padding: 5px 9px;
        selection-background-color: @primary; selection-color: white;
    }
    QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox { min-height: 23px; }
    QTextEdit#ArchitectureTree { background: @bg; font-family: Consolas, Menlo, monospace; font-size: 12px; }
    QLineEdit:focus, QTextEdit:focus, QSpinBox:focus, QComboBox:focus { border-color: @accent; }
    QComboBox QAbstractItemView {
        background: @panel; color: @text; border: 1px solid @line;
        selection-background-color: @primary; selection-color: white;
    }
    QCheckBox, QRadioButton { background: transparent; spacing: 7px; color: @text; }
    QCheckBox::indicator, QRadioButton::indicator {
        width: 15px; height: 15px; background: @bg; border: 1px solid @muted;
    }
    QCheckBox::indicator { border-radius: 3px; }
    QRadioButton::indicator { border-radius: 8px; }
    QCheckBox::indicator:checked, QRadioButton::indicator:checked {
        background: @primary; border: 1px solid @accent;
    }
    QCheckBox::indicator:checked { image: url("@check"); }
    QCheckBox::indicator:disabled, QRadioButton::indicator:disabled {
        background: @soft; border-color: @line;
    }
    QPushButton {
        background: @soft; color: @text; border: 1px solid @line;
        border-radius: 7px; padding: 7px 12px; font-weight: 500;
    }
    QPushButton:hover, QPushButton:focus { border-color: @accent; }
    QPushButton:pressed, QPushButton:checked { background: @panel; color: @accent; }
    QPushButton#PrimaryAction, QPushButton#ScanGreenButton, QPushButton#CreateButton {
        background: @primary; color: white; border: 1px solid @primary; font-weight: 650;
    }
    QPushButton#PrimaryAction:hover, QPushButton#ScanGreenButton:hover,
    QPushButton#CreateButton:hover { border-color: @accent; }
    QPushButton:disabled, QPushButton#PrimaryAction:disabled,
    QPushButton#ScanGreenButton:disabled, QPushButton#CreateButton:disabled {
        background: @panel; color: @muted; border: 1px solid @line;
    }
    QPushButton#DuplicateQuarantineAction { background: @bad; color: @bg; border: 1px solid @bad; font-weight: 650; }
    QPushButton#DuplicateQuarantineAction:disabled { background: @panel; color: @muted; border: 1px solid @line; }
    QPushButton#ThemeToggle { background: @soft; color: @accent; padding: 7px 14px; }
    QPushButton#FooterLink { border: none; background: transparent; color: @muted; padding: 0 4px; font-size: 9pt; }
    QPushButton#FooterLink:hover { color: @accent; }
    QTableView, QTreeWidget#DuplicateGroupTree {
        background: @panel; alternate-background-color: @soft; color: @text;
        border: 1px solid @line; border-radius: 6px; gridline-color: @line;
        selection-background-color: @primary; selection-color: white;
    }
    QSplitter#DuplicateWorkspaceSplitter::handle { background: @line; border-radius: 4px; }
    QSplitter#DuplicateWorkspaceSplitter::handle:hover { background: @accent; }
    QTreeWidget#DuplicateGroupTree::indicator { width: 15px; height: 15px; border: 1px solid @muted; border-radius: 3px; background: @bg; }
    QTreeWidget#DuplicateGroupTree::indicator:checked { background: @primary; border-color: @accent; image: url("@check"); }
    QTreeWidget#DuplicateGroupTree::item { padding: 5px 2px; min-height: 19px; }
    QHeaderView::section { background: @soft; color: @muted; border: 0;
        border-bottom: 1px solid @line; padding: 8px; font-weight: 600; }
    QScrollArea { border: none; background: @bg; }
    QScrollBar:vertical { background: @bg; border: none; width: 9px; }
    QScrollBar:horizontal { background: @bg; border: none; height: 9px; }
    QScrollBar::handle:vertical, QScrollBar::handle:horizontal {
        background: @line; border-radius: 4px; min-height: 24px; min-width: 24px;
    }
    QScrollBar::handle:hover { background: @muted; }
    QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
    QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
    QProgressBar { background: @soft; border: 1px solid @line; border-radius: 6px; text-align: center; }
    QProgressBar::chunk { background: @primary; border-radius: 5px; }
    QLabel#DuplicateRateValue { color: @text; font-weight: 650; font-size: 12px; }
    QProgressBar#DuplicateScanTrack, QProgressBar#DuplicateRateEligible,
    QProgressBar#DuplicateRateConfirmed, QProgressBar#DuplicateRatePotential {
        background: @line; border: none; border-radius: 2px; padding: 0;
    }
    QProgressBar#DuplicateScanTrack::chunk { background: @accent; border-radius: 2px; }
    QProgressBar#DuplicateRateEligible::chunk { background: @good; border-radius: 2px; }
    QProgressBar#DuplicateRateConfirmed::chunk { background: @bad; border-radius: 2px; }
    QProgressBar#DuplicateRatePotential::chunk { background: @warn; border-radius: 2px; }
    QProgressBar#DuplicateRateEligible, QProgressBar#DuplicateRateConfirmed,
    QProgressBar#DuplicateRatePotential { color: @text; font-weight: 600; }
    """.replace("@bg", t["bg"]).replace("@panel", t["panel"]).replace("@soft", t["soft"]).replace(
        "@text", t["text"]).replace("@muted", t["muted"]).replace("@line", t["line"]).replace(
        "@accent", t["accent"]).replace("@primary", t["primary"]).replace("@good", t["good"]).replace(
        "@warn", t["warn"]).replace("@bad", t["bad"]).replace("@check", check_icon).replace(
        "@noticebg", t["noticebg"]).replace("@noticeedge", t["noticeedge"]).replace(
        "@noticeband", t["noticeband"]).replace("@noticetitle", t["noticetitle"]).replace(
        "@noticedetail", t["noticedetail"])


class ThemeMixin:
    def create_theme_toggle(self):
        self._theme_settings = QSettings("NIM-Studio", "NIM Studio UI")
        self.theme_mode = self._theme_settings.value("appearance/theme", "dark")
        if self.theme_mode not in THEMES:
            self.theme_mode = "dark"
        self.theme_toggle = QPushButton()
        self.theme_toggle.setObjectName("ThemeToggle")
        self.theme_toggle.setToolTip("Change appearance throughout NIM Studio")
        self.theme_toggle.clicked.connect(lambda: self.set_theme(
            "light" if self.theme_mode == "dark" else "dark"))
        return self.theme_toggle

    def set_theme(self, mode):
        if mode not in THEMES:
            raise ValueError("Unknown NIM Studio theme")
        self.theme_mode = mode
        self._theme_settings.setValue("appearance/theme", mode)
        self.apply_style()

    def apply_style(self):
        t = THEMES[self.theme_mode]
        palette = QPalette()
        for role, key in ((QPalette.Window, "bg"), (QPalette.WindowText, "text"),
                          (QPalette.Base, "soft"), (QPalette.AlternateBase, "panel"),
                          (QPalette.Text, "text"), (QPalette.Button, "soft"),
                          (QPalette.ButtonText, "text"), (QPalette.Highlight, "primary"),
                          (QPalette.Link, "accent"), (QPalette.ToolTipBase, "panel"),
                          (QPalette.ToolTipText, "text")):
            palette.setColor(role, QColor(t[key]))
        palette.setColor(QPalette.HighlightedText, QColor("white"))
        palette.setColor(QPalette.Disabled, QPalette.Text, QColor(t["muted"]))
        palette.setColor(QPalette.Disabled, QPalette.ButtonText, QColor(t["muted"]))
        self.setPalette(palette)
        self.setStyleSheet(stylesheet(t, self.get_asset_path("theme-check.svg").as_posix()))
        self.theme_toggle.setText("☀  Light mode" if self.theme_mode == "dark" else "☾  Dark mode")
        if getattr(self, "dm_snapshot", None):
            self.dm_render()
