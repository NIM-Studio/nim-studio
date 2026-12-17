"""Extracted beta methods; shared application state retained for compatibility."""
from nim_studio.core.compat import QBrush, QColor, QPainter, QPen, QPixmap, QPointF, QPolygonF, Qt, math


class RadarChartMixin:
    def dm_make_evidence_radar(self, title, values):
        """Four fully named axes; unassessed evidence is never plotted as zero."""
        from nim_studio.ui.styles.theme import THEMES
        t = THEMES[self.theme_mode]
        width, height = 320, 250
        pixmap = QPixmap(width, height)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        center, radius = QPointF(160, 125), 53
        keys = ("F", "A", "I", "R")
        def point(i, fraction):
            angle = -math.pi / 2 + i * math.pi / 2
            return QPointF(center.x() + radius * fraction * math.cos(angle),
                           center.y() + radius * fraction * math.sin(angle))
        painter.setPen(QPen(QColor(t["line"]), 1))
        for level in (.25, .50, .75, 1):
            painter.drawPolygon(QPolygonF([point(i, level) for i in range(4)]))
        for i in range(4):
            painter.drawLine(center, point(i, 1))
        pts = [None if values.get(k) is None else point(i, max(0, min(100, values[k])) / 100) for i,k in enumerate(keys)]
        ink = QColor(t["accent"])
        painter.setPen(QPen(ink, 2))
        if all(pt is not None for pt in pts):
            fill = QColor(ink); fill.setAlpha(50)
            painter.setBrush(QBrush(fill)); painter.drawPolygon(QPolygonF(pts))
        else:
            for i in range(4):
                j = (i + 1) % 4
                if pts[i] is not None and pts[j] is not None:
                    painter.drawLine(pts[i], pts[j])
        painter.setBrush(QBrush(ink))
        for pt in pts:
            if pt is not None: painter.drawEllipse(pt, 3.0, 3.0)
        painter.setPen(QPen(QColor(t["text"]), 1))
        painter.drawText(0, 0, width, 30, Qt.AlignCenter | Qt.TextWordWrap, title)
        positions = ((65, 30, 190, 39), (215, 101, 105, 48),
                     (65, 180, 190, 40), (0, 101, 105, 48))
        names = ("Findability", "Accessibility", "Interoperability", "Reusability")
        for i, (x, y, w, h) in enumerate(positions):
            value = values.get(keys[i])
            painter.drawText(x, y, w, h, Qt.AlignCenter | Qt.TextWordWrap,
                             names[i] + "\n" + ("Not assessed" if value is None else f"{value:g}%"))
        painter.setPen(QPen(QColor(t["muted"]), 1))
        painter.drawText(0, 224, width, 22, Qt.AlignCenter, "Scale: 0–100 percent")
        painter.end()
        return pixmap

    def dm_make_radar_pixmap(self, title, values):
        size = 180
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.transparent)

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)

        center = QPointF(size / 2, size / 2 + 8)
        radius = 55
        keys = list(values.keys())[:8]
        n = max(3, len(keys))

        painter.setPen(QPen(QColor(150, 150, 150), 1))
        for level in [0.25, 0.5, 0.75, 1.0]:
            points = []
            for i in range(n):
                angle = -math.pi / 2 + 2 * math.pi * i / n
                points.append(QPointF(
                    center.x() + radius * level * math.cos(angle),
                    center.y() + radius * level * math.sin(angle)
                ))
            painter.drawPolygon(QPolygonF(points))

        if keys:
            data_points = []
            for i, key in enumerate(keys):
                score = max(0, min(100, values.get(key, 0))) / 100
                angle = -math.pi / 2 + 2 * math.pi * i / n
                data_points.append(QPointF(
                    center.x() + radius * score * math.cos(angle),
                    center.y() + radius * score * math.sin(angle)
                ))
            painter.setPen(QPen(QColor(40, 90, 160), 2))
            painter.setBrush(QBrush(QColor(40, 90, 160, 60)))
            painter.drawPolygon(QPolygonF(data_points))

        painter.setPen(QPen(QColor(40, 40, 40), 1))
        painter.drawText(0, 8, size, 20, Qt.AlignCenter, title)

        mean = self.dm_average_score(values)
        painter.drawText(0, size - 24, size, 20, Qt.AlignCenter, f"{mean}%")

        painter.end()
        return pixmap
