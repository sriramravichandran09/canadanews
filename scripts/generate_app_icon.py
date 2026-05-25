"""Generate a 1024x1024 app icon for CanBrief.

Trendy minimalist: maple-red radial gradient + white newspaper glyph + small leaf accent.
Writes to ios/CanBriefApp/Assets.xcassets/AppIcon.appiconset/Icon-1024.png plus the Contents.json
so Xcode 14+ auto-generates all sizes from this single asset.

  python scripts/generate_app_icon.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "ios" / "CanBriefApp" / "Assets.xcassets" / "AppIcon.appiconset"
OUT_DIR.mkdir(parents=True, exist_ok=True)

SIZE = 1024


def radial_gradient(size: int, inner_rgb: tuple[int, int, int], outer_rgb: tuple[int, int, int]) -> Image.Image:
    img = Image.new("RGB", (size, size), outer_rgb)
    px = img.load()
    cx, cy = size / 2, size / 2
    max_d = math.hypot(cx, cy)
    for y in range(size):
        for x in range(size):
            d = math.hypot(x - cx, y - cy) / max_d
            d = min(1.0, d ** 0.8)
            px[x, y] = (
                int(inner_rgb[0] * (1 - d) + outer_rgb[0] * d),
                int(inner_rgb[1] * (1 - d) + outer_rgb[1] * d),
                int(inner_rgb[2] * (1 - d) + outer_rgb[2] * d),
            )
    return img


def draw_newspaper(img: Image.Image) -> None:
    d = ImageDraw.Draw(img)
    s = img.width

    # Slightly tilted "card stack" effect: two ghost rectangles behind
    cx, cy = s / 2, s / 2
    card_w, card_h = s * 0.56, s * 0.66
    rx = (s - card_w) / 2
    ry = (s - card_h) / 2 + s * 0.02

    # Back ghost card (tilted right)
    back = Image.new("RGBA", img.size, (0, 0, 0, 0))
    bd = ImageDraw.Draw(back)
    bd.rounded_rectangle(
        (rx - 6, ry + 10, rx + card_w - 6, ry + card_h + 10),
        radius=int(s * 0.04),
        fill=(255, 255, 255, 70),
    )
    back = back.rotate(-6, resample=Image.BICUBIC, center=(cx, cy))
    img.alpha_composite(back)

    # Middle ghost card
    mid = Image.new("RGBA", img.size, (0, 0, 0, 0))
    md = ImageDraw.Draw(mid)
    md.rounded_rectangle(
        (rx + 4, ry - 6, rx + card_w + 4, ry + card_h - 6),
        radius=int(s * 0.04),
        fill=(255, 255, 255, 130),
    )
    mid = mid.rotate(4, resample=Image.BICUBIC, center=(cx, cy))
    img.alpha_composite(mid)

    # Front card (the news card)
    d.rounded_rectangle(
        (rx, ry, rx + card_w, ry + card_h),
        radius=int(s * 0.045),
        fill=(255, 255, 255, 255),
    )

    # Headline bar (bold dark)
    headline_y = ry + card_h * 0.18
    d.rounded_rectangle(
        (rx + card_w * 0.10, headline_y, rx + card_w * 0.85, headline_y + s * 0.035),
        radius=int(s * 0.012),
        fill=(28, 28, 30, 255),
    )
    d.rounded_rectangle(
        (rx + card_w * 0.10, headline_y + s * 0.05, rx + card_w * 0.65, headline_y + s * 0.085),
        radius=int(s * 0.012),
        fill=(28, 28, 30, 255),
    )

    # Body text lines (lighter, shorter)
    for i in range(4):
        ty = ry + card_h * 0.38 + i * s * 0.038
        width_factor = 0.78 if i < 3 else 0.5
        d.rounded_rectangle(
            (rx + card_w * 0.10, ty, rx + card_w * width_factor, ty + s * 0.018),
            radius=int(s * 0.006),
            fill=(120, 120, 128, 200),
        )

    # Small accent dot (red — source indicator) bottom-left
    dot_r = s * 0.018
    dx = rx + card_w * 0.12
    dy = ry + card_h * 0.84
    d.ellipse((dx - dot_r, dy - dot_r, dx + dot_r, dy + dot_r), fill=(211, 47, 47, 255))
    d.rounded_rectangle(
        (dx + dot_r * 1.6, dy - s * 0.012, dx + s * 0.18, dy + s * 0.012),
        radius=int(s * 0.006),
        fill=(120, 120, 128, 220),
    )


def main() -> None:
    # Background: maple-red gradient (lighter center, deeper edges)
    bg = radial_gradient(SIZE, inner_rgb=(232, 90, 90), outer_rgb=(176, 30, 40))
    # Add a soft inner glow
    canvas = bg.convert("RGBA")
    glow = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((-SIZE * 0.2, -SIZE * 0.2, SIZE * 0.6, SIZE * 0.6), fill=(255, 220, 180, 70))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=SIZE * 0.12))
    canvas.alpha_composite(glow)

    draw_newspaper(canvas)

    icon_path = OUT_DIR / "Icon-1024.png"
    canvas.convert("RGB").save(icon_path, "PNG", optimize=True)
    print(f"wrote {icon_path.relative_to(ROOT)}  ({icon_path.stat().st_size // 1024} KB)")

    # AppIcon.appiconset/Contents.json — single 1024 asset for Xcode 14+ unified
    contents = {
        "images": [
            {"filename": "Icon-1024.png", "idiom": "universal", "platform": "ios", "size": "1024x1024"}
        ],
        "info": {"author": "xcode", "version": 1},
    }
    (OUT_DIR / "Contents.json").write_text(json.dumps(contents, indent=2))
    print(f"wrote {(OUT_DIR / 'Contents.json').relative_to(ROOT)}")

    # Top-level Assets.xcassets/Contents.json
    assets_contents = {"info": {"author": "xcode", "version": 1}}
    parent_contents = OUT_DIR.parent / "Contents.json"
    parent_contents.write_text(json.dumps(assets_contents, indent=2))
    print(f"wrote {parent_contents.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
