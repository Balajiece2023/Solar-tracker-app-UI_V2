"""Generate high-resolution PNG and ICO app icon."""

import os
from pathlib import Path
from PIL import Image, ImageDraw

ICON_DIR = Path("assets/icons")
ICON_DIR.mkdir(parents=True, exist_ok=True)

PNG_PATH = ICON_DIR / "app_icon.png"
ICO_PATH = ICON_DIR / "app_icon.ico"


def create_app_icon():
    size = (256, 256)
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Background rounded container
    # Electric blue gradient simulation
    draw.rounded_rectangle([8, 8, 248, 248], radius=48, fill=(37, 99, 235, 255), outline=(29, 78, 216, 255), width=4)

    # Golden sun circle top-right
    draw.ellipse([140, 30, 220, 110], fill=(245, 158, 11, 255), outline=(253, 230, 138, 255), width=3)

    # Sun rays
    for angle in range(0, 360, 45):
        import math
        rad = math.radians(angle)
        x1 = 180 + 44 * math.cos(rad)
        y1 = 70 + 44 * math.sin(rad)
        x2 = 180 + 56 * math.cos(rad)
        y2 = 70 + 56 * math.sin(rad)
        draw.line([x1, y1, x2, y2], fill=(251, 191, 36, 255), width=4)

    # Solar panel base stanchion
    draw.polygon([(118, 160), (138, 160), (146, 215), (110, 215)], fill=(203, 213, 225, 255))
    draw.rounded_rectangle([95, 215, 161, 228], radius=4, fill=(148, 163, 184, 255))

    # Tilted solar PV panel (3D perspective)
    pv_poly = [(42, 168), (175, 120), (214, 150), (81, 198)]
    draw.polygon(pv_poly, fill=(15, 23, 42, 255), outline=(6, 182, 212, 255))

    # Inner PV grid cells
    draw.line([(108, 144), (147, 174)], fill=(37, 99, 235, 255), width=2)
    draw.line([(61, 183), (194, 135)], fill=(6, 182, 212, 255), width=2)

    # Save PNG
    img.save(PNG_PATH, "PNG")
    print(f"Saved {PNG_PATH}")

    # Save multi-size ICO
    img.save(ICO_PATH, format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print(f"Saved {ICO_PATH}")


if __name__ == "__main__":
    create_app_icon()
