#!/usr/bin/env python3
"""Compose docs/images/ from the frames rendered by scenes.py: labels, titles and the "not a screenshot" notice.

    python -I tools/visuals/compose.py [--only street,door]

Needs Pillow. TITLE_FONT and TEXT_FONT name other typefaces than Georgia.
"""
import argparse
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
FRAMES = ROOT / "work" / "scenes" / "frames"
OUT = ROOT / "docs" / "images"

TITLE_FONT = os.environ.get("TITLE_FONT", "georgiab.ttf")
TEXT_FONT = os.environ.get("TEXT_FONT", "georgia.ttf")
WHITE, GOLD, DARK = (244, 240, 230), (222, 190, 120), (14, 12, 10)
# Okabe-Ito vermillion and bluish green: colour-blind safe, and always next to the words.
BEFORE, AFTER = (213, 94, 0), (0, 158, 115)

NOTICE = "Rendered in Blender from the game's and the mods' files, not an in-game screenshot"
TITLE = "Garden Gate"
GAP = 12


def frame(scene, shot):
    return Image.open(FRAMES / scene / f"{shot}.png").convert("RGB")


def shade(image, box, strength):
    """Darken a box with soft edges, so that text stays readable on any picture."""
    mask = Image.new("L", image.size, 0)
    ImageDraw.Draw(mask).rectangle(box, fill=strength)
    mask = mask.filter(ImageFilter.GaussianBlur(image.height / 18))
    return Image.composite(Image.new("RGB", image.size, DARK), image, mask)


def notice(image):
    draw = ImageDraw.Draw(image, "RGBA")
    font = ImageFont.truetype(TEXT_FONT, max(12, image.height // 60))
    left, top, right, bottom = draw.textbbox((image.width - 14, image.height - 10), NOTICE, font=font, anchor="rs")
    draw.rectangle((left - 8, top - 6, right + 8, bottom + 6), fill=(*DARK, 150))
    draw.text((image.width - 14, image.height - 10), NOTICE, font=font, anchor="rs", fill=(*WHITE, 225))
    return image


def label(image, x, text, colour):
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(TITLE_FONT, 38)
    left, top, right, bottom = draw.textbbox((x + 56, 58), text, font=font, anchor="lm")
    draw.rounded_rectangle((x + 32, 26, right + 24, 90), 10, fill=colour)
    draw.text((x + 56, 58), text, font=font, anchor="lm", fill=WHITE)


def compare(shot):
    before, after = frame("before", shot), frame("after", shot)
    image = Image.new("RGB", (before.width + GAP + after.width, before.height), DARK)
    image.paste(before, (0, 0))
    image.paste(after, (before.width + GAP, 0))
    label(image, 0, "BEFORE", BEFORE)
    label(image, before.width + GAP, "WITH THE PATCH", AFTER)
    return notice(image)


def star(draw, x, y, radius):
    waist = radius * 0.22
    draw.polygon([(x, y - radius), (x + waist, y - waist), (x + radius, y), (x + waist, y + waist),
                  (x, y + radius), (x - waist, y + waist), (x - radius, y), (x - waist, y - waist)], fill=GOLD)


def telescope(draw):
    for start, end, width in (((270, 585), (440, 487), 75), ((410, 505), (700, 338), 125), ((715, 330), (745, 312), 165)):
        draw.line((*start, *end), fill=GOLD, width=width)
    for foot in (320, 470, 620):
        draw.line((470, 520, foot, 800), fill=GOLD, width=28)
    for x, y, radius in ((330, 300, 85), (510, 215, 50), (750, 570, 50)):
        star(draw, x, y, radius)


def village(draw):
    for x in (255, 745):
        draw.polygon([(x - 85, 740), (x - 85, 600), (x, 490), (x + 85, 600), (x + 85, 740)], fill=GOLD)
        draw.line((x - 125, 625, x + 18, 440), fill=GOLD, width=26)
        draw.line((x + 125, 625, x - 18, 440), fill=GOLD, width=26)
    draw.polygon([(350, 740), (350, 520), (500, 335), (650, 520), (650, 740)], fill=GOLD, outline=DARK, width=12)
    draw.polygon([(445, 740), (445, 600), (500, 555), (555, 600), (555, 740)], fill=DARK)
    draw.line((285, 565, 535, 235), fill=GOLD, width=42)
    draw.line((715, 565, 465, 235), fill=GOLD, width=42)
    draw.line((150, 755, 850, 755), fill=GOLD, width=26)


# Emblems drawn for this patch: neither mod has a logo, and the pictures of their pages belong to their authors.
MODS = (("Astronomer's Loft", telescope), ("JK's Skyrim", village))


def paste_emblem(image, motif, centre, size):
    """A gold motif in a ring, drawn on a 1000-unit square, then reduced."""
    emblem = Image.new("RGBA", (1000, 1000))
    draw = ImageDraw.Draw(emblem)
    draw.ellipse((20, 20, 980, 980), fill=(*DARK, 215), outline=GOLD, width=22)
    draw.ellipse((60, 60, 940, 940), outline=(*GOLD, 130), width=7)
    motif(draw)
    emblem = emblem.resize((size, size), Image.LANCZOS)
    image.paste(emblem, (round(centre[0] - size / 2), round(centre[1] - size / 2)), emblem)


def write(image, position, text, size, anchor):
    font = ImageFont.truetype(TITLE_FONT, round(size))
    ImageDraw.Draw(image).text(position, text, font=font, anchor=anchor, fill=WHITE)


def cover():
    """The gate with the title on the roof and one mod on each pillar; the path stays clear."""
    image = frame("after", "gate")
    width, height = image.size
    image = shade(image, (width * 0.2, 0, width * 0.8, height * 0.15), 190)
    write(image, (width / 2, height * 0.095), TITLE, height * 0.125, "mm")
    for (name, motif), x in zip(MODS, (width * 0.193, width * 0.706)):
        image = shade(image, (x - width * 0.115, height * 0.52, x + width * 0.115, height * 0.86), 190)
        paste_emblem(image, motif, (x, height * 0.625), round(height * 0.23))
        write(image, (x, height * 0.80), name, height * 0.048, "mm")
    return notice(image)


def banner():
    image = frame("after", "banner")
    width, height = image.size
    image = shade(image, (-width * 0.1, -height * 0.2, width * 0.40, height * 1.2), 190)
    left, size = width * 0.045, round(height * 0.22)
    write(image, (left, height * 0.23), TITLE, height * 0.19, "lm")
    for (name, motif), y in zip(MODS, (height * 0.505, height * 0.765)):
        paste_emblem(image, motif, (left + size / 2, y), size)
        write(image, (left + size + height * 0.05, y), name, height * 0.092, "lm")
    return notice(image)


IMAGES = {
    "street": lambda: compare("street"),
    "door": lambda: compare("door"),
    "garden": lambda: compare("garden"),
    "gate": lambda: notice(frame("after", "gate")),
    "nexus-cover": cover,
    "banner": banner,
    "nexus-header": lambda: notice(frame("after", "header")),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", help="comma-separated image names")
    only = parser.parse_args().only
    OUT.mkdir(parents=True, exist_ok=True)
    for name in only.split(",") if only else IMAGES:
        target = OUT / f"{name}.jpg"
        IMAGES[name]().save(target, quality=90, optimize=True, subsampling=0)
        print(f"{target.relative_to(ROOT)}: {target.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
