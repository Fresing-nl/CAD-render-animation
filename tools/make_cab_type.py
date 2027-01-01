"""Rebuild the six OFL outline sets with fontTools, off line.

Run with the Blender test Python and a folder containing the latin and latin-ext
normal .woff files under files/ in each @fontsource/<family> 5.2.5 package.
See THIRD-PARTY-NOTICES.md. No font reader is needed in the app.
"""
from pathlib import Path
import json
import sys

import bpy  # noqa: F401
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fresing_render.core.vehicles.cab_things_list import _plates as P

SOURCES = dict(block=("barlow-semi-condensed", 700), heavy=("caladea", 700),
               slanted=("pacifico", 400), narrow=("oswald", 700),
               round=("nunito", 700), dotted=("saira-stencil-one", 400))


class Outline(BasePen):
    """Sample quadratic and cubic segments in units of 1/1000 em."""
    def __init__(self, font, char):
        super().__init__(font.getGlyphSet())
        self.contours = []
        self.scale = 1000 / font["head"].unitsPerEm
        glyph = self.glyphSet[font.getBestCmap()[ord(char)]]
        self.advance = round(glyph.width * self.scale)
        glyph.draw(self)

    def _moveTo(self, p):
        self.contours.append([])
        self._lineTo(p)

    def _lineTo(self, p):
        self.contours[-1].append(tuple(round(a*self.scale) for a in p))

    def _curveToOne(self, a, b, c):
        start = self._getCurrentPoint()
        for i in range(1, 7):
            t = i/6
            self._lineTo([u*(1-t)**3 + 3*v*t*(1-t)**2 + 3*w*t*t*(1-t) + x*t**3
                          for u, v, w, x in zip(start, a, b, c)])


def build(folder):
    sets = {}
    for style, (name, weight) in SOURCES.items():
        fonts = [TTFont(next(folder.rglob(f"*{name}-{region}-{weight}-normal.woff")))
                 for region in ("latin", "latin-ext")]
        face = []
        for char in P.TEXT.letters:
            # Vietnamese E tilde falls outside both subsets. Use the tilde from
            # the same face and case, centred on the ink, including the script.
            if char in "ẽẼ":
                lower = char.islower()
                pen = Outline(fonts[0], "e" if lower else "E")
                donor = Outline(fonts[0], "õ" if lower else "Õ")
                top = max(max(y for x, y in path) for path in pen.contours)
                mark = max(donor.contours, key=lambda path: min(y for x, y in path))
                dx = round((pen.advance - donor.advance)/2)
                dy = max(0, top + 36 - min(y for x, y in mark))
                pen.contours.append([(x + dx, y + dy) for x, y in mark])
            else:
                pen = Outline(next(f for f in fonts if ord(char) in f.getBestCmap()), char)
            face.append([pen.advance, pen.contours])
        sets[style] = face
    path = Path(P.__file__).with_name("_outlines.json")
    path.write_text(json.dumps(sets, separators=(",", ":")) + "\n", encoding="ascii")


if __name__ == "__main__":
    build(Path(sys.argv[1]))
