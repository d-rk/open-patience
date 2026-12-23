#!/usr/bin/env python3
"""Generate the jack, queen and king pictures shown on the playing cards.

Art Deco figures, drawn purely in code as SVG: frontal, built from arcs and
rays, and double-ended -- the lower half *is* the upper half, turned by 180
degrees. Black suits wear slate, red suits wear red.

The app paints the corner rank and suit itself, so clubs/spades share one
picture and hearts/diamonds the other: six images in total. This script is
their single source of truth. It writes inspectable SVGs next to itself and
rasterises them (via Inkscape and cwebp) into the images the app bundles:

  * assets/images/cards/{jack,queen,king}_{black,red}.webp

Shapes are separated by thin gaps in the card colour rather than outlines, so
``CREAM`` must equal ``GamePalette.cardFace`` (a unit test checks this).

Run it::

    python3 tools/cards/build_cards.py
"""

import math
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, os.pardir, os.pardir))
OUT_DIR = os.path.join(REPO, "assets", "images", "cards")

# Rendered size; the drawing space is 100 x 140, the app's 1:1.4 card.
WIDTH, HEIGHT = 480, 672

RANKS = ("jack", "queen", "king")
COLOURS = ("black", "red")

# Centres of the small belt lozenges, mirrored about x = 50.
BAND_LOZENGES = (15, 24, 33, 67, 76, 85)

# --- Palette ---
CREAM = "#FFF8EC"  # GamePalette.cardFace
INK = "#1C2833"
GOLD, GOLD_LIGHT, GOLD_DARK = "#DDA63F", "#F2CF85", "#B47F27"
SKIN, SKIN_SHADE = "#F6D3B3", "#E3B48F"
STEEL, STEEL_LIGHT, STEEL_DARK = "#8C9EAA", "#C9D3D9", "#5F7481"
HAIR, HAIR_LIGHT = "#8E5530", "#C98B58"  # the jack's
LIPS, LIPS_SOFT = "#B5382B", "#9C4A38"
STEM, LEAF, LEAF_DARK = "#4B6B57", "#5F8570", "#3B5746"
ROSE, ROSE_LIGHT = "#B5382B", "#CF6455"

# Robe shades per card colour, and the contrasting jewel colour.
ROBES = {
    "black": {"main": "#2F4A60", "dark": "#1D3142", "light": "#5E7C93",
              "jewel": "#B5382B"},
    "red": {"main": "#B5382B", "dark": "#8A271E", "light": "#CF6455",
            "jewel": "#2F4A60"},
}

GAP = 1.1  # width of the cream gap around each shape

# --- SVG helpers ---


def _n(value):
    return f"{value:.3f}".rstrip("0").rstrip(".")


def _stroke(colour, width):
    return (f' stroke="{colour}" stroke-width="{_n(width)}"'
            ' stroke-linejoin="round" stroke-linecap="round"')


def shape(d, fill, opacity=None):
    extra = f' opacity="{opacity}"' if opacity else ""
    return f'<path d="{d}" fill="{fill}"{extra}/>'


def cut(d, fill):
    """A filled shape surrounded by the cream gap."""
    return f'<path d="{d}" fill="{fill}"{_stroke(CREAM, GAP)}/>'


def line(d, colour, width):
    return f'<path d="{d}" fill="none"{_stroke(colour, width)}/>'


def dot(x, y, r, fill, gap=0):
    stroke = _stroke(CREAM, gap) if gap else ""
    return f'<circle cx="{_n(x)}" cy="{_n(y)}" r="{r}" fill="{fill}"{stroke}/>'


def lozenge(x, y, rx, ry, fill):
    return shape(f"M{_n(x)} {_n(y - ry)} {_n(x + rx)} {_n(y)} "
                 f"{_n(x)} {_n(y + ry)} {_n(x - rx)} {_n(y)}Z", fill)


def group(content, transform):
    return f'<g transform="{transform}">{content}</g>'


def mirror(content):
    """[content] plus its reflection about the card's centre line."""
    return content + group(content, "matrix(-1 0 0 1 100 0)")


def clip(clip_id, d, content):
    return (f'<clipPath id="{clip_id}"><path d="{d}"/></clipPath>'
            f'<g clip-path="url(#{clip_id})">{content}</g>')


# --- Held objects, drawn around x = 0 ---


def _axe():
    return (
        cut("M-1.5 8H1.5V84H-1.5Z", GOLD_DARK)
        + cut("M0 1.5 2.7 6 0 11 -2.7 6Z", STEEL)
        + cut("M-1 13.5C-4.5 13.5 -7 11.5 -8.5 8 -13.5 16 -13.5 27 -8.5 35 "
              "-7 31 -4.5 28 -1 27.5Z", STEEL)
        + shape("M-8.5 8C-13.5 16 -13.5 27 -8.5 35L-7.7 32.5C-11 25.5 -11 17.5 "
                "-7.7 10.3Z", STEEL_LIGHT)
        + dot(-5, 20.7, 1.3, CREAM)
        + cut("M1 15C4 15.5 6 17.5 9 16.5 7.5 20 7.5 21.5 9 25 6 24 4 25.5 "
              "1 26Z", STEEL)
        + cut("M-2.4 12.5H2.4V28.5H-2.4Z", GOLD)
        + line("M-2.2 16.5H2.2M-2.2 24.5H2.2", GOLD_DARK, 0.8))


def _petals(radius, spread, fill):
    r, a = radius, spread
    petal = cut(
        f"M0 {_n(-r * .25)}C{_n(-a)} {_n(-r * .45)} {_n(-a)} {_n(-r)} "
        f"{_n(-a * .35)} {_n(-r)}Q0 {_n(-r * .84)} {_n(a * .35)} {_n(-r)}"
        f"C{_n(a)} {_n(-r)} {_n(a)} {_n(-r * .45)} 0 {_n(-r * .25)}Z", fill)
    return "".join(group(petal, f"translate(0 17) rotate({q})")
                   for q in range(0, 360, 72))


def _rose():
    sepal = cut("M-1.7 -7 0 -12 1.7 -7Z", STEM)
    return (
        line("M0 26C1 44 -1 60 0 84", STEM, 2)
        + cut("M0 54C-3 46 -8 44.5 -11.5 45 -11 50.5 -6 55 0 54Z", LEAF)
        + line("M-1 53.5Q-6 50 -10 46.3", LEAF_DARK, 0.7)
        + cut("M0 42C2 35 6 33 9.5 33.5 9 39 5 43 0 42Z", LEAF)
        + line("M1 41.5Q5 38.5 8.3 35", LEAF_DARK, 0.7)
        + "".join(group(sepal, f"translate(0 17) rotate({q})")
                  for q in range(36, 360, 72))
        + _petals(11, 6.8, ROSE) + _petals(6.5, 4, ROSE_LIGHT)
        + dot(0, 17, 2.3, GOLD, GAP))


def _sword(robe):
    return (
        cut("M-3.3 50V13L0 4.5V50Z", STEEL_LIGHT)
        + cut("M3.3 50V13L0 4.5V50Z", STEEL)
        + cut("M-1.9 54H1.9V70H-1.9Z", robe["dark"])
        + line("M-1.7 58 1.7 56.5M-1.7 61.5 1.7 60M-1.7 65 1.7 63.5",
               GOLD_LIGHT, 0.7)
        + cut("M-9 51.5C-10.5 48 -7 47 -5.5 49 -2 50.5 2 50.5 5.5 49 7 47 "
              "10.5 48 9 51.5 4 55.5 -4 55.5 -9 51.5Z", GOLD)
        + dot(0, 52, 1.2, robe["jewel"])
        + dot(0, 72, 3, GOLD, GAP) + dot(0, 72, 1.1, robe["jewel"]))


# --- Heads, drawn full size around x = 50 and scaled down by `_half` ---

FACE = "M37 20H63V32C63 41 56.5 47.5 50 47.5S37 41 37 32Z"
NECK = "M44.5 40H55.5V53Q50 58 44.5 53Z"


def _face(brow):
    return (
        shape(NECK, SKIN_SHADE) + cut(FACE, SKIN)
        + clip("face", FACE, shape("M50 18H66V50H50Z", SKIN_SHADE, 0.45))
        + mirror(
            shape("M39.3 27.3C41.5 24.7 45 24.7 47.5 26.7L47 28C44.5 26.7 42 "
                  "26.7 39.3 27.3Z", brow)
            + shape("M39.8 31.3C41.7 29 45 29 47 31.3 45 33.3 41.7 33.3 39.8 "
                    "31.3Z", CREAM)
            + dot(43.5, 31, 1.45, INK)
            + line("M39.5 31.2C41.7 28.8 45 28.8 47.2 31.2", INK, 0.9)))


def _nose(tip):
    return line(f"M50.3 28V{tip}", SKIN_SHADE, 1.1)


def _jack(robe):
    hair = (cut("M39 18C32 20 31.5 30 32.5 38 33 43 33.5 46 36.5 47.5 40.5 47 "
                "40.5 42 39.5 37Z", HAIR)
            + line("M36.5 24C35 31 36.5 37 36.5 43", HAIR_LIGHT, 0.9))
    fringe = shape("M36.5 20H50V23.5C45.5 23 40.5 25 37 30.5Z", HAIR)
    feather = (cut("M60 13C62 5 66 0 71.5 .5 73 7 69 15 63 17Z", GOLD_LIGHT)
               + line("M62.5 15.5C65 11 67.5 6.5 70.3 2.8", GOLD_DARK, 0.9))
    cap = (cut("M35 16C34.5 8 42 3.5 50 3.5S65.5 8 65 16Z", robe["main"])
           + shape("M50 3.5C58 3.5 65.5 8 65 16H50Z", robe["dark"])
           + mirror(line("M50 5.5V14M45 6C43 8.5 42 11 41.8 14",
                         robe["light"], 0.9))
           + cut("M33.5 15.5Q50 11.5 66.5 15.5V21Q50 17 33.5 21Z", GOLD)
           + lozenge(50, 16.3, 1.9, 2.3, robe["jewel"]))
    return (mirror(hair) + _face(HAIR) + mirror(fringe)
            + _nose("36Q49.5 37.3 47.8 36.5")
            + line("M46.8 42Q50 43.8 53.2 42", LIPS_SOFT, 1.3)
            + feather + cap)


def _queen(robe):
    hair = (cut("M50 14C37 14 33.5 24 34.5 34 35 42 32 46 31.5 52.5 33 59 40.5 "
                "58 42 51 42 46 39 42 39 36Z", INK)
            + line("M38 24C36 31 39 38 37.5 44 36.5 48 35.5 50 35.5 54",
                   robe["light"], 0.9))
    parting = (cut("M50 15C40 15 35.5 22 36.5 33 38 28 43 25.5 50 19.5Z", INK)
               + line("M48 17.8C42.5 20 39.5 23 38.3 26.5", robe["light"], 0.8))
    earring = (dot(37, 41, 1.3, GOLD, 0.6)
               + shape("M37 42.5 38.3 46 37 48 35.7 46Z", GOLD))
    rays = ""
    for angle in (-56, -28, 0, 28, 56):
        tip = 5 if angle else 3
        rays += group(cut(f"M50 17C46 12 47 7 50 {tip} 53 7 54 12 50 17Z",
                          GOLD_LIGHT if angle % 56 else GOLD),
                      f"rotate({angle} 50 17)")
    tiara = (rays
             + cut("M37.5 18.5Q50 11.5 62.5 18.5L61.5 21Q50 15 38.5 21Z",
                   robe["main"])
             + dot(50, 16.5, 1.2, GOLD_LIGHT))
    return (mirror(hair) + _face(INK) + _nose("36.5Q49.5 37.8 47.8 37")
            + mirror(parting + earring)
            + shape("M46 41.5Q48.5 39.5 50 40.7 51.5 39.5 54 41.5 50 45.5 46 "
                    "41.5Z", LIPS)
            + dot(50, 57.5, 1.9, robe["jewel"], 0.7) + tiara)


def _king(robe):
    hair = (cut("M38 19C32.5 21 31.5 28 33 34 31 38 32.5 43 34 47 37.5 49 40 "
                "46 39.5 42Z", STEEL)
            + line("M36.5 24C34.5 30 37 35 35.5 42", STEEL_DARK, 0.9))
    beard = (cut("M37 29.5C39 36 43 38.5 50 38.5S61 36 63 29.5V41C62.5 52 55.5 "
                 "60.5 50 65.5 44.5 60.5 37.5 52 37 41Z", STEEL_LIGHT)
             + mirror(line("M47.5 47C47 53 48.5 57.5 50 60.5M44 45.5C43 50 44.5 "
                           "54 46 57M40.5 42.5C40 46 41 49 42.3 51.5",
                           STEEL, 0.9))
             + mirror(cut("M50 38C46 35.5 40.5 37.5 37.5 43 42.5 44.5 48.5 "
                          "43.5 50 39.5Z", STEEL_LIGHT))
             + line("M47.5 44.5H52.5", LIPS, 1.3))
    crown = (cut("M37 16 34.5 5.5 42.3 10 50 2 57.7 10 65.5 5.5 63 16Z", GOLD)
             + shape("M50 2 57.7 10 65.5 5.5 63 16H50Z", GOLD_DARK, 0.5)
             + mirror(dot(34.5, 5.5, 1.5, GOLD_LIGHT, 0.7))
             + dot(50, 3, 1.8, GOLD_LIGHT, 0.7)
             + cut("M35.5 15.5H64.5V21.5H35.5Z", robe["main"])
             + "".join(lozenge(x, 18.5, 1.7, 2, GOLD_LIGHT)
                       for x in (41, 50, 59)))
    return (mirror(hair) + _face(STEEL_DARK) + _nose("36.5Q49.5 37.8 47.8 37")
            + beard + crown)


# --- Assembly ---

ROBE = "M7 72C8 59 22 53 38 50.5H62C78 53 92 59 93 72Z"


def _robe(rank, robe):
    pleats = ""
    for i in range(13):
        a, b = math.radians(i * 15 - 7.5), math.radians(i * 15)
        pleats += shape(
            f"M50 44L{_n(50 + 80 * math.cos(a))} {_n(44 + 80 * math.sin(a))} "
            f"{_n(50 + 80 * math.cos(b))} {_n(44 + 80 * math.sin(b))}Z",
            robe["light"])
    collar = (dot(50, 44, 21, GOLD, GAP) + dot(50, 44, 17.5, robe["dark"], GAP)
              + dot(50, 44, 14, STEEL_LIGHT if rank == "king" else GOLD_LIGHT,
                    GAP))
    jewels = "".join(
        dot(50 + 19.3 * math.cos(a), 44 + 19.3 * math.sin(a), 1, robe["jewel"])
        for a in (math.radians(i * 22.5) for i in range(1, 8)))
    return (cut(ROBE, robe["main"]) + clip("pleats", ROBE, pleats)
            + clip("collar", ROBE, collar) + jewels)


def _half(rank, robe):
    held = {"jack": _axe, "queen": _rose, "king": lambda: _sword(robe)}[rank]()
    head = {"jack": _jack, "queen": _queen, "king": _king}[rank](robe)
    # Scaled down so the figure stays clear of the app's corner rank and suit.
    return (group(held, "translate(87 1)") + _robe(rank, robe)
            + group(head, "translate(10.5 10.5) scale(.79)"))


def _belt(robe):
    return (
        shape("M0 65.5H100V74.5H0Z", CREAM)
        + shape("M7 67H93V73H7Z", robe["dark"])
        + line("M7 67H93M7 73H93", GOLD, 1)
        + "".join(lozenge(x, 70, 2.3, 1.9, GOLD_LIGHT) for x in BAND_LOZENGES)
        + lozenge(50, 70, 9, 7.5, CREAM) + lozenge(50, 70, 7.5, 6, GOLD)
        + lozenge(50, 70, 4, 3.2, robe["jewel"]))


def court_svg(rank, colour):
    """The whole double-ended figure for one rank and card colour."""
    robe = ROBES[colour]
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 100 140">'
        '<clipPath id="top"><path d="M0 0H100V70H0Z"/></clipPath>'
        f'<g id="half" clip-path="url(#top)">{_half(rank, robe)}</g>'
        '<use xlink:href="#half" transform="rotate(180 50 70)"/>'
        f"{_belt(robe)}</svg>\n")


def outputs():
    """Base names of the generated files."""
    return [f"{rank}_{colour}" for rank in RANKS for colour in COLOURS]


def _require(tool):
    exe = shutil.which(tool)
    if not exe:
        sys.exit(f"error: {tool} not found; install it to rasterise the cards.")
    return exe


def main():
    inkscape, cwebp = _require("inkscape"), _require("cwebp")
    os.makedirs(OUT_DIR, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for name in outputs():
            svg_path = os.path.join(HERE, f"{name}.svg")
            with open(svg_path, "w", encoding="utf-8") as f:
                f.write(court_svg(*name.split("_")))
            png_path = os.path.join(tmp, f"{name}.png")
            subprocess.run(
                [inkscape, svg_path, "--export-type=png",
                 f"--export-filename={png_path}",
                 "-w", str(WIDTH), "-h", str(HEIGHT)],
                check=True, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL)
            out_path = os.path.join(OUT_DIR, f"{name}.webp")
            subprocess.run(
                [cwebp, "-quiet", "-lossless", png_path, "-o", out_path],
                check=True)
            print("wrote", out_path)


if __name__ == "__main__":
    main()
