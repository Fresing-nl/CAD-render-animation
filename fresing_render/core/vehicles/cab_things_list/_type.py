"""Private, numeric glyph runs. Font coordinates are in thousandths of an em."""
from functools import lru_cache
import json
from pathlib import Path

import numpy as np

from .. import kit


@lru_cache(maxsize=1)
def faces():
    return json.loads(Path(__file__).with_name("_outlines.json").read_bytes())


@lru_cache(maxsize=1024)
def glyph(style, index):
    advance, paths = faces()[style][index]
    return advance, tuple(np.array(p) for p in paths)


def letters(glyphs, style, width, height, centre):
    """Fit the union of the ink, including script joins, holes and accents."""
    x = 0
    paths = []
    for index, in glyphs:
        advance, contours = glyph(style, index)
        if contours and style != "slanted":
            # The diaeresis on a narrow i can overhang both bearings.
            x -= min(0, min(p[:, 0].min() for p in contours))
            advance = max(advance, max(p[:, 0].max() for p in contours))
        paths.extend(p + (x, 0) for p in contours)
        x += advance + (0 if style == "slanted" else 22)
    ink = kit.m3.CrossSection(paths, kit.m3.FillRule.NonZero)
    a, b, c, d = ink.bounds()
    scale = min(width/(c-a), height/max(d-b, 600))
    # A long run needs fewer facets per curve. Simplify in em space to keep marks.
    ink = ink.simplify(min(15, max(2, .115/scale)))
    return ink.translate((-(a+c)/2, -(b+d)/2)).scale((scale*.001, scale*.001)).translate((0, centre*.001))


def neon(d, ink):
    """Open each outline at its longest straight, with two ferrules returning into the board."""
    dense = ink.num_vert() > 900 or ink.num_contour() > 90
    if dense:
        # Keep the small marks separate. Stop as soon as reducing a curve
        # would cost a whole contour (e.g. the centre of a ring accent).
        for tolerance in (.00013, .00016, .00020, .00024):
            if ink.num_vert() <= 2100:
                break
            lighter = ink.simplify(tolerance)
            if lighter.num_contour() != ink.num_contour():
                break
            ink = lighter
    paths = ink.to_polygons()
    sides = 3 if dense else 8
    tubes = []
    for loop in paths:
        p = loop*1000
        lengths = np.linalg.norm(p - np.roll(p, 1, axis=0), axis=1)
        p = np.roll(p, -lengths.argmax(), axis=0)
        mid = (p[0]+p[-1])/2
        r = min(.92, np.ptp(p, axis=0).min()*.068, lengths.max()*.12)
        along = (p[0]-p[-1])/lengths.max()
        ends = mid+1.6*r*along, mid-1.6*r*along
        # The cross section stays normal to the sign at a tight turn.
        path = np.vstack((ends[0], p, ends[1]))
        normal = np.gradient(path, axis=0)
        normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-10)
        t = np.arange(sides)*2*np.pi/sides
        rings = np.empty((len(path), sides, 3))
        rings[:, :, 0] = 8.6+r*np.cos(t)
        rings[:, :, 1:] = path[:, None, :] + normal[:, None, ::-1]*(1, -1)*r*np.sin(t)[None, :, None]
        a = np.arange((len(path)-1)*sides)
        b = a + 1 - sides*(a%sides == sides-1)
        cap = np.array([(0, j+1, j) for j in range(1, sides-1)])
        tris = np.vstack((np.stack((a, b, b+sides), 1), np.stack((a, b+sides, a+sides), 1),
                          cap, cap[:, ::-1]+len(a)))
        tubes.append(kit.part("NAME LETTERS", d.tint, rings.reshape(-1, 3)*.001, tris, 75))
        if dense:
            # On very small letters the two contacts share one mounting block.
            d.pipe("TUBE CLIP", "steel", [(6, *mid), (8.55, *mid)], r*1.9, 3)
            continue
        for end in ends:
            d.pipe("TUBE END", "black", [(6, *end), (8.65, *end)], r*1.1, 5)
        for y, z in p[::max(1, len(p)//2)][:2]:
            d.pipe("TUBE CLIP", "steel", [(6, y, z), (8.4, y, z)], r*1.2, 5)
    text = kit.join(tubes)
    d.parts.append(text)
    return text


def embroidery(d, ink):
    """Short raised stitches across the edge of the appliqué, spaced by arc length."""
    stitches = []
    loops = ink.to_polygons()
    lengths = [np.linalg.norm(loop-np.roll(loop, 1, axis=0), axis=1).sum()*1000 for loop in loops]
    pitch = max(2.8, sum(lengths)/275)
    for loop in loops:
        p = np.vstack((loop, loop[0]))*1000
        dist = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        for t in np.arange(0, dist[-1], pitch):
            i = np.searchsorted(dist, t, side="right")-1
            tangent = (p[i+1]-p[i])/(dist[i+1]-dist[i])
            y, z = p[i]+(t-dist[i])*tangent
            a, b = .54*tangent[::-1]*(1, -1)
            stitches.append(kit.tube("SATIN STITCH", d.tint,
                             np.array([(5, y-a, z-b), (5.66, y, z), (5, y+a, z+b)])*.001, .00019, 4))
    if stitches:
        d.parts.append(kit.join(stitches))
