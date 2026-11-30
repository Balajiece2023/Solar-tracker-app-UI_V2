"""High-performance antialiased mini sparkline widget."""

from typing import List
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QPainter, QPen, QColor, QPainterPath, QLinearGradient
from PySide6.QtWidgets import QWidget
from core.constants import COLOR_PRIMARY_BLUE


class SparklineWidget(QWidget):
    """
    Renders a lightweight real-time micro-chart showing trend history.
    Features subtle area gradient, smooth Bézier/polyline interpolation, and latest pulse point.
    """

    def __init__(self, color: str = COLOR_PRIMARY_BLUE, max_points: int = 30, parent=None):
        super().__init__(parent)
        self.line_color = QColor(color)
        self.max_points = max_points
        self.values: List[float] = []
        self.setFixedHeight(36)
        self.setMinimumWidth(80)

    def add_value(self, val: float):
        self.values.append(val)
        if len(self.values) > self.max_points:
            self.values.pop(0)
        self.update()

    def set_values(self, vals: List[float]):
        self.values = list(vals[-self.max_points:])
        self.update()

    def paintEvent(self, event):
        if len(self.values) < 2:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w = self.width()
        h = self.height()
        padding = 4

        min_val = min(self.values)
        max_val = max(self.values)
        v_range = max_val - min_val if max_val != min_val else 1.0

        points: List[QPointF] = []
        n = len(self.values)
        step_x = (w - 2 * padding) / (n - 1)

        for i, val in enumerate(self.values):
            x = padding + i * step_x
            normalized_y = (val - min_val) / v_range
            y = (h - padding) - normalized_y * (h - 2 * padding)
            points.append(QPointF(x, y))

        # Build path
        path = QPainterPath()
        path.moveTo(points[0])
        for pt in points[1:]:
            path.lineTo(pt)

        # Draw filled gradient under line
        fill_path = QPainterPath(path)
        fill_path.lineTo(points[-1].x(), h)
        fill_path.lineTo(points[0].x(), h)
        fill_path.closeSubpath()

        grad = QLinearGradient(0, 0, 0, h)
        top_color = QColor(self.line_color)
        top_color.setAlpha(60)
        bottom_color = QColor(self.line_color)
        bottom_color.setAlpha(5)
        grad.setColorAt(0.0, top_color)
        grad.setColorAt(1.0, bottom_color)

        painter.fillPath(fill_path, grad)

        # Draw stroke
        pen = QPen(self.line_color, 1.8)
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        painter.setPen(pen)
        painter.drawPath(path)

        # Draw latest value point
        last_pt = points[-1]
        painter.setBrush(self.line_color)
        painter.setPen(QPen(Qt.white, 1.5))
        painter.drawEllipse(last_pt, 3.0, 3.0)
