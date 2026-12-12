"""تولید آیکون‌های PWA (اجرا: python scripts/generate_icons.py)"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ICONS_DIR = ROOT / "frontend" / "public" / "icons"
FONT_CANDIDATES = [
    Path("C:/Windows/Fonts/tahomabd.ttf"),
    Path("C:/Windows/Fonts/tahoma.ttf"),
    Path("C:/Windows/Fonts/seguisb.ttf"),
]

BRAND = (15, 118, 110)  # teal-700
WHITE = (255, 255, 255)


def load_font(size: int) -> ImageFont.FreeTypeFont:
    for path in FONT_CANDIDATES:
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def draw_icon(size: int, pad_ratio: float) -> Image.Image:
    img = Image.new("RGBA", (size, size), BRAND + (255,))
    draw = ImageDraw.Draw(img)

    # دایره روشن پس‌زمینه داخلی
    pad = int(size * pad_ratio)
    draw.rounded_rectangle([pad, pad, size - pad, size - pad], radius=int(size * 0.22), fill=WHITE)

    # حرف ش
    font = load_font(int(size * 0.42))
    text = "ش"
    bbox = draw.textbbox((0, 0), text, font=font)
    w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(
        ((size - w) / 2 - bbox[0], (size - h) / 2 - bbox[1]),
        text,
        font=font,
        fill=BRAND,
    )
    return img


def main() -> None:
    ICONS_DIR.mkdir(parents=True, exist_ok=True)
    targets = [
        ("icon-192.png", 192, 0.08),
        ("icon-512.png", 512, 0.08),
        ("maskable-512.png", 512, 0.2),
        ("apple-touch-icon.png", 180, 0.0),
    ]
    for name, size, pad in targets:
        path = ICONS_DIR / name
        draw_icon(size, pad).save(path, "PNG")
        print(f"generated {path}")


if __name__ == "__main__":
    main()
