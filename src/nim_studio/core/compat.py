"""Original runtime imports and Qt compatibility layer."""
import sys
import os
import json
import csv
import hashlib
import uuid
import re
import math
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import ctypes

try:
    from PySide6.QtCore import Qt, QTimer, QUrl, QPointF, QStandardPaths
    from PySide6.QtGui import QPixmap, QIcon, QStandardItemModel, QStandardItem, QTextDocument, QDesktopServices, QPainter, QPen, QBrush, QColor, QPolygonF
    from PySide6.QtPrintSupport import QPrinter
    from PySide6.QtWidgets import (
        QApplication, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
        QLabel, QLineEdit, QCheckBox, QPushButton, QMessageBox,
        QGroupBox, QTabWidget, QTextEdit, QSpinBox, QComboBox,
        QFileDialog, QScrollArea, QTableView, QProgressBar,
        QDialog, QDialogButtonBox, QTextBrowser
    )
except ImportError:
    try:
        from PySide2.QtCore import Qt, QTimer, QUrl, QPointF, QStandardPaths
        from PySide2.QtGui import QPixmap, QIcon, QStandardItemModel, QStandardItem, QTextDocument, QDesktopServices, QPainter, QPen, QBrush, QColor, QPolygonF
        from PySide2.QtPrintSupport import QPrinter
        from PySide2.QtWidgets import (
            QApplication, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
            QLabel, QLineEdit, QCheckBox, QPushButton, QMessageBox,
            QGroupBox, QTabWidget, QTextEdit, QSpinBox, QComboBox,
            QFileDialog, QScrollArea, QTableView, QProgressBar,
            QDialog, QDialogButtonBox, QTextBrowser
        )
    except ImportError:
        raise ImportError("PySide6 or PySide2 is required to run this application")

try:
    import blake3
except ImportError:
    blake3 = None
