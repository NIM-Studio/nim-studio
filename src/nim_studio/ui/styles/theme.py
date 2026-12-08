"""Extracted beta methods; shared application state retained for compatibility."""


class ThemeMixin:
    def apply_style(self):
        self.setStyleSheet(
            """
            QWidget {
                background-color: #0B0F14;
                color: #E8EEF5;
                font-family: Arial, Helvetica, sans-serif;
                font-size: 13px;
            }

            QListWidget#ModuleSidebar {
                background: #101722;
                border: 1px solid #263241;
                border-radius: 8px;
                padding: 7px;
                outline: none;
            }
            QListWidget#ModuleSidebar::item {
                padding: 11px 6px;
                border-radius: 5px;
                color: #B8C7D9;
            }
            QListWidget#ModuleSidebar::item:selected {
                background: #0B6FB8;
                color: white;
                font-weight: bold;
            }
            QListWidget#ModuleSidebar::item:hover {
                background: #164C78;
            }

            QTabWidget::pane {
                border: 1px solid #263241;
                background: #0B0F14;
                border-radius: 8px;
            }

            QTabBar::tab {
                background: #121A24;
                color: #B8C7D9;
                padding: 8px 16px;
                margin-right: 4px;
                border: 1px solid #263241;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
            }

            QTabBar::tab:selected {
                background: #0B6FB8;
                color: white;
                font-weight: bold;
            }

            QTabBar::tab:hover {
                background: #164C78;
                color: white;
            }

            QGroupBox {
                background-color: #101722;
                color: #E8EEF5;
                font-weight: bold;
                border: 1px solid #2A3A4B;
                border-radius: 8px;
                margin-top: 18px;
                padding-top: 18px;
            }

            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                left: 14px;
                padding: 0px 6px 0px 6px;
                color: #66B2FF;
            }

            QLabel {
                color: #E8EEF5;
                background: transparent;
            }

            QLabel#TitleLabel {
                font-size: 24px;
                font-weight: bold;
                color: #0B9CFF;
            }

            QLabel#SubtitleLabel {
                font-size: 13px;
                color: #B8C7D9;
            }

            QLabel#VersionLabel,
            QLabel#CopyrightLabel,
            QLabel#HintLabel {
                font-size: 12px;
                color: #9FB1C5;
            }

            QLabel#WarningLabel {
                color: #FF5A5A;
                font-size: 12px;
                font-weight: bold;
            }

            QLineEdit, QSpinBox, QComboBox {
                min-height: 28px;
                background-color: #06090D;
                color: #F2F7FF;
                padding: 4px 8px;
                border: 1px solid #32475C;
                border-radius: 5px;
                selection-background-color: #0B6FB8;
                selection-color: white;
            }

            QTextEdit {
                min-height: 90px;
                background-color: #06090D;
                color: #F2F7FF;
                padding: 6px 8px;
                border: 1px solid #32475C;
                border-radius: 5px;
                selection-background-color: #0B6FB8;
                selection-color: white;
            }

            QLineEdit:focus, QTextEdit:focus, QSpinBox:focus, QComboBox:focus {
                border: 1px solid #0B9CFF;
                background-color: #080D13;
            }

            QComboBox QAbstractItemView {
                background-color: #06090D;
                color: #F2F7FF;
                border: 1px solid #32475C;
                selection-background-color: #0B6FB8;
                selection-color: white;
            }

            QCheckBox {
                color: #E8EEF5;
                spacing: 8px;
                background: transparent;
            }

            QCheckBox::indicator {
                width: 14px;
                height: 14px;
                border-radius: 3px;
                border: 1px solid #49657D;
                background-color: #06090D;
            }

            QCheckBox::indicator:checked {
                background-color: #0B6FB8;
                border: 1px solid #0B9CFF;
            }

            QPushButton {
                background-color: #2E6F95;
                color: white;
                padding: 8px;
                border-radius: 7px;
                border: 1px solid #3E84B0;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #245B7A;
                border: 1px solid #4EA3D8;
            }

            QPushButton:disabled {
                background-color: #111820;
                color: #697A8B;
                border: 1px solid #233140;
            }

            QPushButton#CreateButton {
                background-color: #C73535;
                color: white;
                padding: 10px 18px;
                border-radius: 8px;
                border: 1px solid #E24A4A;
                font-weight: bold;
            }

            QPushButton#CreateButton:hover {
                background-color: #A82727;
                border: 1px solid #FF5A5A;
            }

            QPushButton#FooterLink {
                border: none;
                background: transparent;
                color: #8e98a3;
                padding: 0px 4px;
                font-size: 9pt;
            }

            QPushButton#FooterLink:hover {
                background-color: #333333;
                border: 1px solid #5a5a5a;
            }

            QTableView {
                background-color: #06090D;
                color: #F2F7FF;
                alternate-background-color: #0D141D;
                border: 1px solid #2A3A4B;
                gridline-color: #1B2734;
                selection-background-color: #0B6FB8;
                selection-color: white;
            }

            QHeaderView::section {
                background-color: #121A24;
                color: #E8EEF5;
                border: 1px solid #2A3A4B;
                padding: 6px;
                font-weight: bold;
            }

            QScrollArea {
                background-color: #0B0F14;
                border: none;
            }

            QScrollBar:vertical {
                background: #0B0F14;
                border: none;
                width: 7px;
                margin: 0px;
            }

            QScrollBar:horizontal {
                background: #0B0F14;
                border: none;
                height: 7px;
                margin: 0px;
            }

            QScrollBar::handle:vertical,
            QScrollBar::handle:horizontal {
                background: #2E6F95;
                border-radius: 3px;
                min-height: 24px;
                min-width: 24px;
            }

            QScrollBar::handle:vertical:hover,
            QScrollBar::handle:horizontal:hover {
                background: #0B9CFF;
            }

            QScrollBar::add-line,
            QScrollBar::sub-line,
            QScrollBar::add-page,
            QScrollBar::sub-page {
                background: transparent;
                border: none;
                width: 0px;
                height: 0px;
            }

            QProgressBar {
                background-color: #06090D;
                color: #E8EEF5;
                border: 1px solid #32475C;
                border-radius: 6px;
                text-align: center;
            }

            QProgressBar::chunk {
                background-color: #2E8B57;
                border-radius: 6px;
            }

            QPushButton#ScanGreenButton {
                background-color: #1CBD75;
                color: white;
                border: 1px solid #2fbf7f;
                border-radius: 8px;
                padding: 8px 14px;
                font-weight: 600;
            }

            QPushButton#ScanGreenButton:hover {
                background-color: #1CBD75;
            }

            QPushButton#ScanGreenButton:pressed {
                background-color: #176b49;
            }
            """
        )
