#!/usr/bin/env python3
"""Compose docs/images/ from the frames rendered by scenes.py: captions, titles and the "not a screenshot" notice.

    python -I tools/visuals/compose.py [--only street,door] [--out DIR]

Needs Pillow. The texts have the layout of the Thieves Guild Trophy Placeholders pictures: same font, sizes, places and
colours. FACE names another variable font than Bahnschrift, with the same styles.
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
WHITE, GREY, GLASS, INK = (238, 238, 232), (186, 190, 192), (170, 214, 240), (8, 10, 12)
CREAM = (226, 214, 184)

NOTICE = "Rendered in Blender from the files of the game and of the mods, not an in-game screenshot"
TITLE = ("Astronomer's Loft", "JK's Skyrim Fix")
PITCH = "A gate in the wall. A paved path to the door."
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

    def mark(self, motif, middle, height, colour=CREAM):
        """A motif over a soft halo, drawn on a 1000-unit square, then reduced."""
        drawn = Image.new("L", (1000, 1000))
        motif(ImageDraw.Draw(drawn))
        mask = Image.new("L", self.size)
        mask.paste(drawn.resize((height, height), Image.Resampling.LANCZOS), [round(v - height / 2) for v in middle])
        self.halo(mask, height / 16)
        self.fill(colour, mask)

    def rule(self, x, y, width):
        """A thin line that fades at its right end."""
        fade = Image.linear_gradient("L").rotate(-90).resize((round(width), 3))
        self.image.paste(Image.new("RGB", fade.size, GLASS), (round(x), round(y)), fade)

    def caption(self, left, title, line, motif, colour=CREAM):
        height = self.size[1]
        self.mark(motif, (left + 112, height - 108), 124, colour)
        self.text((left + 172, height - 118), title, 60, style=BOLD, spacing=0.02)
        self.text((left + 172, height - 66), line, 34, GREY)

    def finish(self):
        width, height = self.size
        self.text((width - 20, height - 14), NOTICE, max(13, round(height / 62)), GREY, anchor="rs")
        return self.image


def star(pen, x, y, radius):
    waist = radius * 0.22
    pen.polygon([(x, y - radius), (x + waist, y - waist), (x + radius, y), (x + waist, y + waist),
                 (x, y + radius), (x - waist, y + waist), (x - radius, y), (x - waist, y - waist)], fill=255)


def arch(pen):
    """The outline of a gateway, as wide for its height as the mark of the Thieves Guild pictures."""
    pen.arc((210, 0, 790, 580), 180, 360, fill=255, width=36)
    for x in (228, 772):
        pen.line((x, 285, x, 1000), fill=255, width=36)


def gate(pen):
    """The mark of the fix: a gateway with a star in it."""
    arch(pen)
    star(pen, 500, 470, 190)


def wall(pen):
    """The same gateway, walled up."""
    arch(pen)
    for y in (290, 520, 750, 982):
        pen.line((228, y, 772, y), fill=255, width=36)
    for x, y in ((500, 520), (410, 290), (590, 290), (410, 750), (590, 750)):
        pen.line((x, y, x, y + 230), fill=255, width=36)


CAPTIONED = [(0, 0), (0.7, 0), (1, 225)]


def compare(shot, before, after):
    """The same view twice, each with its caption."""
    views = frame("before", shot), frame("after", shot)
    right = views[0].width + GAP
    image = Image.new("RGB", (right + views[1].width, views[0].height), INK)
    image.paste(views[0], (0, 0))
    image.paste(views[1], (right, 0))
    picture = Picture(image)
    picture.shade(CAPTIONED)
    picture.caption(0, "Before", before, wall, GREY)
    picture.caption(right, "With the fix", after, gate)
    return picture.finish()


def captioned(shot, title, line):
    picture = Picture(frame("after", shot))
    picture.shade(CAPTIONED)
    picture.caption(0, title, line, gate)
    return picture.finish()


def titled(shot, scale, top, lines, sigil=0):
    """The name of the mod on the left, over a shade."""
    picture = Picture(frame("after", shot))
    picture.shade([(0, 235), (0.3, 180), (0.56, 0), (1, 0)], horizontal=True)
    left, y = round(76 * scale), top
    if sigil:
        picture.mark(gate, (left + sigil * 0.29, y - sigil * 0.78), sigil)
    picture.text((left, y), "SKYRIM SPECIAL EDITION", round(27 * scale), GREY, spacing=0.22)
    for words in TITLE:
        y += round(104 * scale)
        width = picture.text((left, y), words, round(100 * scale), style=BOLD, spacing=0.01)
    y += round(34 * scale)
    picture.rule(left, y, width)
    for line in lines:
        y += round(54 * scale)
        picture.text((left, y), line, round(38 * scale), WHITE if line == lines[0] else GREY)
    return picture.finish()


IMAGES = {
    "street": lambda: compare("street", "A wall between the street and the loft", "A gate and a paved path to the door"),
    "door": lambda: compare("door", "The loft door, hidden behind plants", "A clear doorstep"),
    "garden": lambda: compare("garden", "No way in from this side of the garden", "The gate opens in front of the loft door"),
    "gate": lambda: captioned("gate", "A gate to the loft", "A paved path from the street to the door"),
    "nexus-cover": lambda: titled("gate", 0.98, 372, [PITCH, "No script, light plugin"], sigil=170),
    "banner": lambda: titled("banner", 0.66, 98, [PITCH]),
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
