"""Generate GritBoxOPS icon as .ico file and base64 string for embedding."""
from PIL import Image, ImageDraw, ImageFont
import base64, io, os

SIZES = [16, 32, 48, 64, 128, 256]
BG = "#1a1a2e"
ACCENT = "#e94560"
TEXT_COLOR = "#ffffff"


def make_icon_image(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), BG)
    draw = ImageDraw.Draw(img)

    # Red accent bar across the top ~20%
    bar_h = max(size // 5, 3)
    draw.rectangle([0, 0, size, bar_h], fill=ACCENT)

    # Bold "G" in the center
    font_size = int(size * 0.55)
    try:
        font = ImageFont.truetype("segoeuib.ttf", font_size)
    except (OSError, IOError):
        try:
            font = ImageFont.truetype("arialbd.ttf", font_size)
        except (OSError, IOError):
            font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), "G", font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = (size - tw) // 2 - bbox[0]
    y = (size - th) // 2 - bbox[1] + bar_h // 3
    draw.text((x, y), "G", fill=TEXT_COLOR, font=font)

    # Thin red border
    bw = max(size // 32, 1)
    draw.rectangle([0, 0, size - 1, size - 1], outline=ACCENT, width=bw)

    return img


def main():
    images = [make_icon_image(s) for s in SIZES]

    # Save .ico
    ico_path = os.path.join(os.path.dirname(__file__), "gritboxops.ico")
    images[-1].save(ico_path, format="ICO", sizes=[(s, s) for s in SIZES], append_images=images[:-1])
    print(f"Saved {ico_path}")

    # Generate base64 of the 64px PNG for embedding in the script
    buf = io.BytesIO()
    make_icon_image(64).save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")

    b64_path = os.path.join(os.path.dirname(__file__), "icon_b64.txt")
    with open(b64_path, "w") as f:
        f.write(b64)
    print(f"Saved base64 to {b64_path} ({len(b64)} chars)")


if __name__ == "__main__":
    main()
