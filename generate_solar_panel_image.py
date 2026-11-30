"""Script to generate an ultra-realistic, high-resolution transparent solar panel PNG."""

import os
from pathlib import Path
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import (
    QImage,
    QPainter,
    QColor,
    QPen,
    QBrush,
    QLinearGradient,
    QRadialGradient,
    QPainterPath,
)

def create_photorealistic_panel():
    out_dir = Path("assets/images")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "solar_panel_real.png"

    width = 1200
    height = 540
    img = QImage(width, height, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)

    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.SmoothPixmapTransform)

    # Frame outer geometry
    fx, fy, fw, fh = 60, 40, 1080, 420

    # 1. Soft ambient shadow behind frame
    shadow_path = QPainterPath()
    shadow_path.addRoundedRect(QRectF(fx - 6, fy - 2, fw + 12, fh + 16), 14, 14)
    p.fillPath(shadow_path, QColor(0, 0, 0, 50))

    # 2. Heavy-duty brushed anodized aluminum outer frame
    frame_grad = QLinearGradient(fx, fy, fx, fy + fh)
    frame_grad.setColorAt(0.0, QColor("#E2E8F0"))
    frame_grad.setColorAt(0.1, QColor("#94A3B8"))
    frame_grad.setColorAt(0.5, QColor("#64748B"))
    frame_grad.setColorAt(0.9, QColor("#CBD5E1"))
    frame_grad.setColorAt(1.0, QColor("#475569"))

    frame_path = QPainterPath()
    frame_path.addRoundedRect(QRectF(fx, fy, fw, fh), 10, 10)
    p.fillPath(frame_path, QBrush(frame_grad))

    # Inner bezel
    border_w = 16
    inner_x = fx + border_w
    inner_y = fy + border_w
    inner_w = fw - (border_w * 2)
    inner_h = fh - (border_w * 2)

    # Dark background under cells (EVA backsheet)
    p.fillRect(QRectF(inner_x, inner_y, inner_w, inner_h), QColor("#090D16"))

    # 3. Monocrystalline Photovoltaic Cells (6 columns x 4 rows = 24 cells)
    cols = 6
    rows = 4
    cell_gap = 6
    cell_w = (inner_w - (cell_gap * (cols + 1))) / cols
    cell_h = (inner_h - (cell_gap * (rows + 1))) / rows

    for r in range(rows):
        for c in range(cols):
            cx = inner_x + cell_gap + c * (cell_w + cell_gap)
            cy = inner_y + cell_gap + r * (cell_h + cell_gap)

            # Cell silicon body with rich deep blue / navy anti-reflective coating
            cell_grad = QLinearGradient(cx, cy, cx + cell_w, cy + cell_h)
            cell_grad.setColorAt(0.0, QColor("#142A4A"))
            cell_grad.setColorAt(0.3, QColor("#0B1B33"))
            cell_grad.setColorAt(0.7, QColor("#081426"))
            cell_grad.setColorAt(1.0, QColor("#0F223D"))

            # Monocrystalline pseudo-square cell (chamfered corners)
            chamfer = 12
            cell_path = QPainterPath()
            cell_path.moveTo(cx + chamfer, cy)
            cell_path.lineTo(cx + cell_w - chamfer, cy)
            cell_path.lineTo(cx + cell_w, cy + chamfer)
            cell_path.lineTo(cx + cell_w, cy + cell_h - chamfer)
            cell_path.lineTo(cx + cell_w - chamfer, cy + cell_h)
            cell_path.lineTo(cx + chamfer, cy + cell_h)
            cell_path.lineTo(cx, cy + cell_h - chamfer)
            cell_path.lineTo(cx, cy + chamfer)
            cell_path.closeSubpath()

            p.fillPath(cell_path, QBrush(cell_grad))

            # Subtle cell border
            p.setPen(QPen(QColor(255, 255, 255, 25), 1.0))
            p.drawPath(cell_path)

            # Fine micro-grid fingers (horizontal lines)
            p.setPen(QPen(QColor(200, 220, 255, 28), 0.6))
            num_fingers = 16
            for f in range(1, num_fingers):
                fing_y = cy + (f * cell_h / num_fingers)
                p.drawLine(QPointF(cx + 2, fing_y), QPointF(cx + cell_w - 2, fing_y))

            # 5 Metallic Silver Busbar ribbons per cell (vertical lines)
            num_busbars = 5
            for b in range(1, num_busbars + 1):
                bus_x = cx + (b * cell_w / (num_busbars + 1))
                # Busbar shadow
                p.setPen(QPen(QColor(0, 0, 0, 70), 2.2))
                p.drawLine(QPointF(bus_x + 0.8, cy + 2), QPointF(bus_x + 0.8, cy + cell_h - 2))
                # Busbar silver reflection
                p.setPen(QPen(QColor("#E2E8F0"), 1.6))
                p.drawLine(QPointF(bus_x, cy + 2), QPointF(bus_x, cy + cell_h - 2))

    # 4. Realistic glass diagonal sunlight reflection sheen across the whole array
    sheen_grad = QLinearGradient(inner_x, inner_y, inner_x + inner_w, inner_y + inner_h)
    sheen_grad.setColorAt(0.0, QColor(255, 255, 255, 0))
    sheen_grad.setColorAt(0.35, QColor(255, 255, 255, 10))
    sheen_grad.setColorAt(0.48, QColor(255, 255, 255, 95))
    sheen_grad.setColorAt(0.52, QColor(140, 210, 255, 60))
    sheen_grad.setColorAt(0.65, QColor(255, 255, 255, 15))
    sheen_grad.setColorAt(1.0, QColor(255, 255, 255, 0))

    sheen_path = QPainterPath()
    sheen_path.addRect(QRectF(inner_x, inner_y, inner_w, inner_h))
    p.fillPath(sheen_path, QBrush(sheen_grad))

    # 5. Silver frame bevel highlight
    p.setPen(QPen(QColor(255, 255, 255, 160), 1.5))
    p.drawRect(QRectF(inner_x, inner_y, inner_w, inner_h))

    # 6. Corner reinforcement clips & mounting screw rivets
    for cx in (fx + 8, fx + fw - 8):
        for cy in (fy + 8, fy + fh - 8):
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#334155"))
            p.drawEllipse(QPointF(cx, cy), 4.5, 4.5)
            p.setBrush(QColor("#94A3B8"))
            p.drawEllipse(QPointF(cx - 0.5, cy - 0.5), 3, 3)

    # 7. Central heavy steel torque tube axle mount visible beneath the panel
    axle_cx = width / 2
    axle_cy = fy + fh
    p.setPen(Qt.NoPen)

    # Pivot bracket flange
    p.setBrush(QColor("#1E293B"))
    p.drawRoundedRect(QRectF(axle_cx - 48, axle_cy - 12, 96, 36), 6, 6)

    # Steel axle cylinder
    axle_grad = QLinearGradient(axle_cx - 24, axle_cy, axle_cx + 24, axle_cy)
    axle_grad.setColorAt(0.0, QColor("#334155"))
    axle_grad.setColorAt(0.3, QColor("#94A3B8"))
    axle_grad.setColorAt(0.6, QColor("#E2E8F0"))
    axle_grad.setColorAt(1.0, QColor("#1E293B"))
    p.setBrush(QBrush(axle_grad))
    p.drawRoundedRect(QRectF(axle_cx - 24, axle_cy, 48, 54), 8, 8)

    # Pivot bolt center
    p.setBrush(QColor("#0F172A"))
    p.drawEllipse(QPointF(axle_cx, axle_cy + 26), 9, 9)
    p.setBrush(QColor("#06B6D4"))
    p.drawEllipse(QPointF(axle_cx, axle_cy + 26), 4.5, 4.5)

    p.end()

    img.save(str(out_path), "PNG")
    print(f"Generated realistic solar panel asset at: {out_path} ({width}x{height})")

if __name__ == "__main__":
    create_photorealistic_panel()
