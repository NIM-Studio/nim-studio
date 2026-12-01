"""Extracted beta methods; shared application state retained for compatibility."""
from nim_studio.core.compat import QBrush, QColor, QPainter, QPen, QPixmap, QPointF, QPolygonF, Qt, math


class RadarChartMixin:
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
