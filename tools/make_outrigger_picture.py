"""The small picture of the outrigger words in Make a crane's Outriggers / Stabilisers fold (task 0533, user tests L3).

A plain top view of an invented crane on outriggers drawn with ImageMagick primitives (no font file of anyone's but the
system's DejaVu Sans, no photo, no real crane): the carrier, the four beams and pads, and the words the dialog uses –
"Spread (across)", "Front to rear pads", "Pad size" – with their measuring lines. Run it again after a change of words:

    python3 tools/make_outrigger_picture.py

writes ``fresing_render/data/lifting_pictures/outrigger_words.png`` (480 x 300 px, 8-bit RGB). A test checks the file
is there and has that size.
"""

from __future__ import annotations

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "fresing_render", "data", "lifting_pictures", "outrigger_words.png")
W, H = 480, 300


def commands() -> list:
    ink, grey, blue = "#2a2a2a", "#9a9a9a", "#2f6fb0"
    d = []

    def rect(x0, y0, x1, y1, fill="none", stroke=ink, sw=2):
        d.extend(["-fill", fill, "-stroke", stroke, "-strokewidth", str(sw), "-draw",
                  f"rectangle {x0},{y0} {x1},{y1}"])

    def line(x0, y0, x1, y1, stroke=ink, sw=2):
        d.extend(["-fill", "none", "-stroke", stroke, "-strokewidth", str(sw), "-draw", f"line {x0},{y0} {x1},{y1}"])

    def text(x, y, s, size=15, fill=ink):
        d.extend(["-stroke", "none", "-fill", fill, "-pointsize", str(size), "-draw", f"text {x},{y} '{s}'"])

    def arrow(x0, y0, x1, y1):
        line(x0, y0, x1, y1, blue, 2)
        for (ax, ay, bx, by) in ((x0, y0, x1, y1), (x1, y1, x0, y0)):
            if ay == by:                                  # across: ticks
                line(ax, ay - 6, ax, ay + 6, blue, 2)
            else:
                line(ax - 6, ay, ax + 6, ay, blue, 2)

    # the carrier (front to the right), cab, slew ring + boom stub
    rect(110, 120, 330, 170, fill="#e4e4e4")
    rect(330, 124, 362, 166, fill="#d0d0d0")
    d.extend(["-fill", "none", "-stroke", ink, "-strokewidth", "2", "-draw", "circle 220,145 220,165"])
    line(220, 145, 300, 145, ink, 6)
    # beams and pads: front pair at x=300, rear at x=140
    for x in (140, 300):
        line(x, 120, x, 64, grey, 6)
        line(x, 170, x, 226, grey, 6)
        rect(x - 14, 50, x + 14, 78, fill="#bcd3ea")
        rect(x - 14, 212, x + 14, 240, fill="#bcd3ea")
    # spread across (pad centre to pad centre)
    arrow(455, 64, 455, 226)
    text(388, 205, "Spread", 15, blue)
    text(384, 222, "(across)", 13, blue)
    # front to rear pads
    arrow(140, 272, 300, 272)
    text(158, 294, "Front to rear pads", 15, blue)
    # pad size
    arrow(286, 30, 314, 30)
    text(320, 35, "Pad size", 15, blue)
    text(14, 24, "Seen from above, front to the right", 13, grey)
    text(14, 150, "Rear", 13, grey)
    text(372, 115, "Front", 13, grey)
    return d


def main() -> int:
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    cmd = (["convert", "-size", f"{W}x{H}", "xc:white", "-font", "DejaVu-Sans"] + commands()
           + ["-strip", "-depth", "8", "-type", "TrueColor", "-define", "png:color-type=2", OUT])
    subprocess.run(cmd, check=True)
    print("wrote", os.path.normpath(OUT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
