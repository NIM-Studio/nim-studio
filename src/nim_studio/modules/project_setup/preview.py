"""Shared setup-only live preview presentation and export."""
from pathlib import Path
from nim_studio.core.compat import QFileDialog, QMessageBox, QPrinter, QTextDocument, QTextEdit, Qt
try:
    from PySide6.QtWidgets import QSplitter, QSizePolicy
except ImportError:
    from PySide2.QtWidgets import QSplitter, QSizePolicy

def create_setup_splitter(configuration, preview):
    """Keep both panels at the same available height, with independent scroll areas."""
    split = QSplitter(Qt.Horizontal)
    split.setChildrenCollapsible(False)
    configuration.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
    preview.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
    split.addWidget(configuration)
    split.addWidget(preview)
    split.setStretchFactor(0, 5)
    split.setStretchFactor(1, 4)
    split.setSizes([550, 440])
    return split

def configure_preview(widget):
    widget.setObjectName("ArchitectureTree")
    widget.setReadOnly(True)
    widget.setLineWrapMode(QTextEdit.NoWrap)

def update_preview(widget, text):
    if widget.toPlainText() == text:
        return
    vertical, horizontal = widget.verticalScrollBar(), widget.horizontalScrollBar()
    y, x = vertical.value(), horizontal.value()
    blocked = widget.blockSignals(True)
    try:
        widget.setPlainText(text)
    finally:
        widget.blockSignals(blocked)
    vertical.setValue(y)
    horizontal.setValue(x)

def export_preview(owner, widget, name, pdf=False, text=None):
    text = widget.toPlainText() if text is None else text
    extension = ".pdf" if pdf else ".md"
    path, _ = QFileDialog.getSaveFileName(owner, "Export architecture", name + extension,
                                          "PDF (*.pdf)" if pdf else "Markdown (*.md)")
    if not path:
        return
    if not path.lower().endswith(extension):
        path += extension
    try:
        if pdf:
            document = QTextDocument()
            try:
                from PySide6.QtGui import QFont, QTextOption
            except ImportError:
                from PySide2.QtGui import QFont, QTextOption
            font = QFont("monospace", 9)
            font.setStyleHint(QFont.Monospace)
            document.setDefaultFont(font)
            option = document.defaultTextOption()
            option.setWrapMode(QTextOption.WrapAtWordBoundaryOrAnywhere)
            document.setDefaultTextOption(option)
            document.setPlainText(text)
            printer = QPrinter(QPrinter.HighResolution)
            printer.setOutputFormat(QPrinter.PdfFormat)
            printer.setOutputFileName(path)
            document.print_(printer)
            if not Path(path).is_file() or not Path(path).stat().st_size:
                raise OSError("PDF output could not be verified.")
        else:
            Path(path).write_text(text + "\n", encoding="utf-8")
    except OSError as exc:
        QMessageBox.critical(owner, "Export failed", str(exc))
        return
    QMessageBox.information(owner, "Export complete", path)
