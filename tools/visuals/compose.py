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
SUBTITLE = "Astronomer's Loft + JK's Skyrim"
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


def titled(shot, centre, size):
    """The view with the title, `centre` and `size` relative to the picture."""
    image = frame("after", shot)
    width, height = image.size
    x, y, title = width * centre[0], height * centre[1], round(height * size)
    half = title * 3.6
    image = shade(image, (x - half, y - title * 1.1, x + half, y + title * 1.35), 175)
    draw = ImageDraw.Draw(image)
    draw.text((x, y), TITLE, font=ImageFont.truetype(TITLE_FONT, title), anchor="mm", fill=WHITE)
    draw.text((x, y + title * 0.95), SUBTITLE, font=ImageFont.truetype(TEXT_FONT, round(title * 0.42)), anchor="mm", fill=GOLD)
    return notice(image)


IMAGES = {
    "street": lambda: compare("street"),
    "door": lambda: compare("door"),
    "garden": lambda: compare("garden"),
    "gate": lambda: notice(frame("after", "gate")),
    "nexus-cover": lambda: titled("gate", (0.5, 0.8), 0.11),
    "banner": lambda: titled("banner", (0.22, 0.44), 0.17),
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
