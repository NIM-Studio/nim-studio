"""Interactive module map for Start; module visibility stays in NavigationMixin."""
try:
    from PySide6.QtCore import Qt, QRectF, QPointF
    from PySide6.QtGui import QColor, QPainter, QPen, QPainterPath, QPixmap, QFont
    from PySide6.QtWidgets import QWidget, QPushButton, QGridLayout, QVBoxLayout, QLabel
except ImportError:
    from PySide2.QtCore import Qt, QRectF, QPointF
    from PySide2.QtGui import QColor, QPainter, QPen, QPainterPath, QPixmap, QFont
    from PySide2.QtWidgets import QWidget, QPushButton, QGridLayout, QVBoxLayout, QLabel

from nim_studio.ui.styles.theme import THEMES


def theme(widget):
    return THEMES.get(getattr(widget.window(), "theme_mode", "dark"), THEMES["dark"])


def accent(widget, left):
    dark = getattr(widget.window(), "theme_mode", "dark") == "dark"
    return QColor(("#6cbdf2" if dark else "#2675af") if left else
                  ("#ad9aff" if dark else "#7659ca"))


class ModuleCard(QPushButton):
    def __init__(self, title, description, glyph, left, checkbox, parent):
        super().__init__(parent)
        self.title, self.description, self.glyph, self.left = title, description, glyph, left
        self.setText(title)
        self.setAccessibleName(title)
        self.setToolTip(description + " — click to enable or disable this module.")
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumSize(190, 110)
        self.setChecked(checkbox.isChecked())
        self.toggled.connect(checkbox.setChecked)
        checkbox.toggled.connect(self.setChecked)

    def paintEvent(self, event):
        t = theme(self)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = accent(self, self.left)
        p.setPen(QPen(c if self.isChecked() or self.underMouse() or self.hasFocus() else QColor(t["line"]), 1.4))
        p.setBrush(QColor(t["soft"] if self.underMouse() else t["panel"]))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 12, 12)
        p.save()
        p.translate(14, (self.height()-30)/2)
        p.scale(1.25, 1.25)
        p.setPen(QPen(c, 1.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        def poly(points):
            path = QPainterPath(QPointF(*points[0]))
            for point in points[1:]:
                path.lineTo(QPointF(*point))
            p.drawPath(path)
        if self.glyph == "folder":
            poly([(2,7),(9,7),(11,10),(22,10),(22,21),(2,21),(2,7)])
            poly([(5,4),(12,4),(15,7),(22,7)])
        elif self.glyph == "database":
            p.drawEllipse(QRectF(3,2,18,6))
            poly([(3,5),(3,19)])
            poly([(21,5),(21,19)])
            p.drawArc(QRectF(3,10,18,6),180*16,180*16)
            p.drawArc(QRectF(3,16,18,6),180*16,180*16)
        elif self.glyph == "transform":
            poly([(2,5),(6,5),(13,12),(22,12),(18,8)])
            poly([(18,16),(22,12)])
            poly([(2,19),(6,19),(13,12)])
            poly([(2,12),(7,12)])
        elif self.glyph == "document":
            poly([(4,2),(14,2),(20,8),(20,22),(4,22),(4,2)])
            poly([(14,2),(14,8),(20,8)])
            poly([(10,11),(7,14),(10,17)])
            poly([(14,11),(17,14),(14,17)])
        elif self.glyph == "fingerprint":
            p.drawEllipse(QRectF(2,2,20,20))
            for d in (4,7,10):
                p.drawArc(QRectF(d,d,24-2*d,24-2*d),0,290*16)
            poly([(12,11),(12,17)])
        else:
            poly([(12,2),(21,6),(21,13),(18,18),(12,22),(6,18),(3,13),(3,6),(12,2)])
            poly([(8,12),(11,15),(16,9)])
        p.restore()
        f = QFont(self.font())
        x = 58
        f.setPixelSize(14)
        f.setBold(True)
        p.setFont(f)
        p.setPen(QColor(t["text"]))
        p.drawText(QRectF(x, 12, self.width()-x-8, 36), Qt.AlignLeft | Qt.AlignVCenter | Qt.TextWordWrap, self.title)
        f.setPixelSize(11)
        f.setBold(False)
        p.setFont(f)
        p.setPen(QColor(t["muted"]))
        p.drawText(QRectF(x, 48, self.width()-x-8, 34), Qt.AlignLeft | Qt.TextWordWrap, self.description)
        p.setPen(QColor(t["good"] if self.isChecked() else t["muted"]))
        p.drawText(QRectF(x, 82, self.width()-x-8, 22), Qt.AlignLeft | Qt.AlignVCenter,
                   "✓ Enabled" if self.isChecked() else "+ Enable module")
        p.end()


class HubCenter(QWidget):
    def __init__(self, logo, parent):
        super().__init__(parent)
        self.setMinimumSize(205, 215)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 22, 8, 22)
        layout.setAlignment(Qt.AlignCenter)
        image = QLabel()
        image.setStyleSheet("background: transparent; border: none;")
        image.setPixmap(QPixmap(str(logo)).scaled(66, 66, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        image.setAlignment(Qt.AlignCenter)
        title = QLabel("NIM Studio")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 19px; font-weight: 700; background: transparent;")
        subtitle = QLabel("Neuroinformatics\nManagement Studio")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setObjectName("HintLabel")
        for item in (image, title, subtitle):
            layout.addWidget(item)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        path = QPainterPath()
        path.moveTo(w/2, 3)
        for x, y in ((w-4, h*.26), (w-4, h*.74), (w/2, h-3), (4, h*.74), (4, h*.26)):
            path.lineTo(x, y)
        path.closeSubpath()
        p.setPen(QPen(accent(self, False), 2))
        p.setBrush(QColor(theme(self)["panel"]))
        p.drawPath(path)
        p.end()


class WorkspaceHub(QWidget):
    def __init__(self, owner, modules):
        super().__init__(owner.start_tab)
        self.cards = []
        grid = QGridLayout(self)
        grid.setContentsMargins(6, 8, 6, 8)
        grid.setHorizontalSpacing(28)
        grid.setVerticalSpacing(18)
        grid.setColumnStretch(0, 3)
        grid.setColumnStretch(1, 2)
        grid.setColumnStretch(2, 3)
        self.center = HubCenter(owner.get_asset_path("NIMicon.png"), self)
        grid.addWidget(self.center, 0, 1, 3, 1, Qt.AlignCenter)
        for i, (title, desc, glyph, checkbox) in enumerate(modules):
            left = i < 3
            card = ModuleCard(title, desc, glyph, left, checkbox, self)
            self.cards.append(card)
            grid.addWidget(card, i % 3, 0 if left else 2)
        self.setMinimumHeight(380)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        center = self.center.geometry()
        for i, card in enumerate(self.cards):
            r = card.geometry()
            left = i < 3
            x = r.right() if left else r.left()
            y = r.center().y()
            end_x = center.left() if left else center.right()
            end_y = center.top() + center.height() * (.30 + .20*(i % 3))
            mid = (x + end_x)/2
            path = QPainterPath(QPointF(x, y))
            path.cubicTo(QPointF(mid, y), QPointF(mid, end_y), QPointF(end_x, end_y))
            p.setPen(QPen(accent(self, left), 1.5))
            p.drawPath(path)
        p.end()
