#!/usr/bin/env python3
"""Compose docs/images/ from the frames rendered by scenes.py: captions, titles and the "not a screenshot" notice.

    python -I tools/visuals/compose.py [--only street,door] [--out DIR]

Needs Pillow. The texts follow those of the Thieves Guild Trophy Placeholders pictures. FACE names another variable font
than Bahnschrift, with the same styles.
"""
import argparse
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
FRAMES = ROOT / "work" / "scenes" / "frames"
OUT = ROOT / "docs" / "images"

FACE = os.environ.get("FACE", "bahnschrift.ttf")
LIGHT, BOLD = "Light Condensed", "SemiBold Condensed"
WHITE, GREY, CREAM, INK = (238, 238, 232), (186, 190, 192), (226, 214, 184), (8, 10, 12)

NOTICE = "Rendered in Blender from the files of the game and of the mods, not an in-game screenshot"
TITLE = "Garden Gate"
GAP = 12


def frame(scene, shot):
    return Image.open(FRAMES / scene / f"{shot}.png").convert("RGB")


def font(size, style):
    face = ImageFont.truetype(FACE, size)
    face.set_variation_by_name(style)
    return face


class Picture:
    """An image on which shades, marks and text are laid."""

    def __init__(self, image):
        self.image, self.size = image, image.size
        self.shade([(0, 0), (0.92, 0), (1, 170)])  # under the notice that every picture carries

    def shade(self, stops, horizontal=False):
        """Darken along one axis: (position 0..1, strength 0..255) stops."""
        length = self.size[0] if horizontal else self.size[1]
        line = []
        for i in range(length):
            at = i / (length - 1)
            (p0, v0), (p1, v1) = next((a, b) for a, b in zip(stops, stops[1:]) if at <= b[0])
            line.append(round(v0 + (v1 - v0) * (at - p0) / (p1 - p0)))
        mask = Image.new("L", (length, 1) if horizontal else (1, length))
        mask.putdata(line)
        self.fill(INK, mask.resize(self.size))

    def fill(self, colour, mask):
        self.image.paste(Image.new("RGB", self.size, colour), mask=mask)

    def halo(self, mask, blur):
        self.fill(INK, mask.filter(ImageFilter.GaussianBlur(max(2, blur))))

    def text(self, at, words, size, colour=WHITE, style=LIGHT, anchor="ls", spacing=0.0):
        """One line over a soft halo, letters `spacing` ems apart. Returns its width."""
        face, (x, y) = font(size, style), at
        widths = [face.getlength(letter) + size * spacing for letter in words]
        total = sum(widths) - size * spacing
        left = x - total if anchor[0] == "r" else x
        mask = Image.new("L", self.size)
        pen = ImageDraw.Draw(mask)
        for i, letter in enumerate(words):
            pen.text((left + sum(widths[:i]), y), letter, 255, face, anchor="l" + anchor[1])
        self.halo(mask, size / 9)
        self.fill(colour, mask)
        return total

    def mark(self, motif, middle, height):
        """A cream motif over a soft halo, drawn on a 1000-unit square, then reduced."""
        drawn = Image.new("L", (1000, 1000))
        motif(ImageDraw.Draw(drawn))
        mask = Image.new("L", self.size)
        mask.paste(drawn.resize((height, height), Image.Resampling.LANCZOS), [round(v - height / 2) for v in middle])
        self.halo(mask, height / 16)
        self.fill(CREAM, mask)

    def rule(self, x, y, width):
        """A thin line that fades at its right end."""
        fade = Image.linear_gradient("L").rotate(-90).resize((round(width), 3))
        self.image.paste(Image.new("RGB", fade.size, CREAM), (round(x), round(y)), fade)

    def caption(self, left, title, line, motif=None):
        height = self.size[1]
        if motif:
            self.mark(motif, (left + 46, height - 102), 116)
            left += 122
        self.text((left, height - 118), title, 60, style=BOLD, spacing=0.02)
        self.text((left, height - 66), line, 34, GREY)

    def finish(self):
        width, height = self.size
        self.text((width - 20, height - 14), NOTICE, max(13, round(height / 62)), GREY, anchor="rs")
        return self.image


def star(pen, x, y, radius):
    waist = radius * 0.22
    pen.polygon([(x, y - radius), (x + waist, y - waist), (x + radius, y), (x + waist, y + waist),
                 (x, y + radius), (x - waist, y + waist), (x - radius, y), (x - waist, y - waist)], fill=255)


def gate(pen):
    """The mark of the patch: a gateway with a star in it."""
    pen.arc((190, 50, 810, 670), 180, 360, fill=255, width=40)
    for x in (210, 790):
        pen.line((x, 355, x, 950), fill=255, width=40)
        pen.line((x - 90, 950, x + 90, 950), fill=255, width=40)
    star(pen, 500, 480, 185)


def telescope(pen):
    for start, end, width in (((270, 585), (440, 487), 75), ((410, 505), (700, 338), 125), ((715, 330), (745, 312), 165)):
        pen.line((*start, *end), fill=255, width=width)
    for foot in (320, 470, 620):
        pen.line((470, 520, foot, 800), fill=255, width=28)
    for x, y, radius in ((330, 300, 85), (510, 215, 50), (750, 570, 50)):
        star(pen, x, y, radius)


def village(pen):
    for x in (255, 745):
        pen.polygon([(x - 85, 740), (x - 85, 600), (x, 490), (x + 85, 600), (x + 85, 740)], fill=255)
        pen.line((x - 125, 625, x + 18, 440), fill=255, width=26)
        pen.line((x + 125, 625, x - 18, 440), fill=255, width=26)
    pen.polygon([(350, 740), (350, 520), (500, 335), (650, 520), (650, 740)], fill=255, outline=0, width=12)
    pen.polygon([(445, 740), (445, 600), (500, 555), (555, 600), (555, 740)], fill=0)
    pen.line((285, 565, 535, 235), fill=255, width=42)
    pen.line((715, 565, 465, 235), fill=255, width=42)
    pen.line((150, 755, 850, 755), fill=255, width=26)


# Emblems drawn for this patch: neither mod has a logo, and the pictures of their pages belong to their authors.
MODS = (("Astronomer's Loft", telescope), ("JK's Skyrim", village))


def ringed(motif):
    def drawn(pen):
        motif(pen)
        pen.ellipse((20, 20, 980, 980), outline=255, width=30)
    return drawn


CAPTIONED = [(0, 0), (0.7, 0), (1, 225)]


def compare(shot, before, after):
    """The same view twice. Only the side with the patch carries its mark."""
    views = frame("before", shot), frame("after", shot)
    right = views[0].width + GAP
    image = Image.new("RGB", (right + views[1].width, views[0].height), INK)
    image.paste(views[0], (0, 0))
    image.paste(views[1], (right, 0))
    picture = Picture(image)
    picture.shade(CAPTIONED)
    picture.caption(60, "Before", before)
    picture.caption(right + 60, "With the patch", after, gate)
    return picture.finish()


def captioned(shot, title, line):
    picture = Picture(frame("after", shot))
    picture.shade(CAPTIONED)
    picture.caption(66, title, line, gate)
    return picture.finish()


def titled(shot, scale, top, shade, sigil=0):
    """The name of the patch on the left, then the two mods it brings together."""
    picture = Picture(frame("after", shot))
    picture.shade(shade, horizontal=True)
    left, y = round(76 * scale), top
    if sigil:
        picture.mark(gate, (left + sigil * 0.4, y - sigil * 0.82), sigil)
    picture.text((left, y), "SKYRIM SPECIAL EDITION", round(27 * scale), GREY, spacing=0.22)
    y += round(124 * scale)
    width = picture.text((left, y), TITLE, round(128 * scale), style=BOLD, spacing=0.01)
    y += round(36 * scale)
    picture.rule(left, y, width)
    size = round(78 * scale)
    y += round(72 * scale)
    for name, motif in MODS:
        picture.mark(ringed(motif), (left + size / 2, y), size)
        picture.text((left + size + round(22 * scale), y), name, round(46 * scale), anchor="lm")
        y += round(98 * scale)
    return picture.finish()


IMAGES = {
    "street": lambda: compare("street", "A wall between the street and the loft", "A gate and a paved path to the door"),
    "door": lambda: compare("door", "The loft door, hidden behind plants", "A clear doorstep"),
    "garden": lambda: compare("garden", "No way in from this side of the garden", "The gate opens in front of the loft door"),
    "gate": lambda: captioned("gate", "A gate to the loft", "A paved path from the street to the door"),
    "nexus-cover": lambda: titled("gate", 0.98, 372, [(0, 235), (0.26, 190), (0.47, 0), (1, 0)], sigil=170),
    "banner": lambda: titled("banner", 0.66, 98, [(0, 225), (0.28, 180), (0.5, 0), (1, 0)]),
    "nexus-header": lambda: Picture(frame("after", "header")).finish(),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", help="comma-separated image names")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for name in args.only.split(",") if args.only else IMAGES:
        target = args.out / f"{name}.jpg"
        IMAGES[name]().save(target, quality=90, optimize=True, subsampling=0)
        print(f"{target.name}: {target.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
