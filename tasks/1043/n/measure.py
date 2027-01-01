"""Measure silhouette samples in 36 photos. No images or geographic data stored.

Run from repository root with numpy. Optional argument is a scratch directory
of thumbnails named by the first column below, scaled to fit 320 x 240 and
centred on that canvas. Writes SVG overlays there for visual checking.
"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path.cwd()))
from fresing_render.core import landmarks

# Photo, x datum, y of tip and foot, azimuth in degrees, then (y, left and/or
# right edge in pixels) on visible rows. None = hidden or outside the picture.
# A negative azimuth projects the view through the other side. Bridge checks
# use an individual tower, cantilever or the steel arch.
TRACES = {
    "eiffel": [
        ("0-0", 159, 16, 215, 0, [(34, 154, 164), (100, 151, 167), (137, 144, 174), (173, 130, 188), (197, 120, 199)]),
        ("16-7", 158, 12, 231, 20, [(38, 151, 165), (100, 149, 166), (160, 138, 178), (208, 121, 199)]),
        ("15-13", 142, -313, 146, 0, [(18, 104, 181), (48, 82, 202), (74, 77, 206), (105, 57, 216)]),
    ],
    "khufu": [
        ("1-0", 158, 39, 179, 38, [(43, 151, 165), (64, 128, 190), (110, 76, 241), (163, 19, 300)]),
        ("12-0", 210, 100, 145, 12, [(105, 205, 216), (117, None, 229), (130, None, 241), (141, None, 253)]),
        ("14-0", 95, 102, 134, 25, [(106, 90, 100), (115, 81, 106), (125, 73, 112), (130, 71, 116)]),
    ],
    "golden": [
        ("2-0", 166, 37, 178, 78, [(45, 156, 176), (76, 156, 177), (114, 155, 177), (149, 155, 178)]),
        ("2-18", 121, 5, 201, 87, [(13, 107, 134), (65, 105, 135), (115, 104, 135), (163, 103, 136)]),
        ("2-20", 190, 84, 171, 83, [(88, 184, 196), (104, 183, 196), (124, 183, 196), (139, 182, 196)]),
    ],
    "erasmus": [
        ("3-0", 217, 75, 175, 0, [(83, 240, 243), (112, 237, 241), (139, 226, 234), (165, 214, 224)]),
        ("3-1", 81, 44, 213, 0, [(55, 114, 119), (88, 110, 119), (131, 102, 113), (180, 80, 97)]),
        ("3-8", 208, 46, 195, 180, [(55, 176, 180), (94, 178, 185), (135, 184, 199), (176, 192, 218)]),
    ],
    "tower": [
        ("4-0", 134, 28, 133, 43, [(48, 120, 149), (66, 119, 150), (95, 119, 150), (119, 117, 154)]),
        ("4-10", 92, 25, 190, 20, [(52, 75, 108), (86, 73, 109), (137, 73, 108), (170, 65, 117)]),
        ("4-14", 234, 36, 178, 10, [(59, 219, 248), (96, 218, 250), (139, 218, 251), (167, 214, 257)]),
    ],
    "forth": [
        ("5-0", 177, 87, 129, 68, [(90, 171, 190), (96, 161, 219), (101, 154, 232), (122, 164, 203)]),
        ("5-17", 166, 111, 128, 0, [(112, 157, 177), (114, 147, 189), (117, 134, 198), (124, 150, 184)]),
        ("5-15", 177, 24, 128, 90, [(32, 167, 190), (60, 161, 194), (90, 157, 198), (117, 154, 201)]),
    ],
    "sydney": [
        ("6-0", 158, 99, 164, 0, [(100, 131, 185), (109, 80, 235), (123, 46, 267), (135, 26, 286)]),
        ("6-1", 150, 59, 96, 55, [(60, 134, 149), (66, 119, 169), (74, 126, 185), (83, None, 194)]),
        ("6-2", 177, 97, 157, 38, [(100, 158, 195), (107, 113, 216), (118, 90, 239), (127, None, 250)]),
    ],
    "brandenburg": [
        ("7-1", 160, 30, 209, 0, [(67, 135, 185), (82, 50, 270), (94, 39, 281), (120, 48, 272)]),
        ("7-5", 186, 2, 214, 68, [(58, 125, 223), (86, 105, 239), (102, 116, 253), (141, 48, 263)]),
        ("7-26", 162, 27, 246, 0, [(55, 136, 189), (76, 38, 289), (91, 17, 309), (130, 28, 297)]),
    ],
    "arc": [
        ("8-1", 160, 53, 192, 0, [(58, 86, 234), (76, 79, 240), (115, 87, 232), (175, 87, 232)]),
        ("8-13", 140, 68, 187, 45, [(86, 95, 170), (103, 91, 187), (130, 95, 186), (165, 92, 188)]),
        ("8-15", 124, 23, 85, 0, [(30, 95, 153), (38, 93, 155), (50, 94, 153), (65, 95, 152)]),
    ],
    "pisa": [
        ("9-0", 171, 14, 219, 180, [(30, 132, 180), (61, 126, 187), (104, 129, 193), (162, 136, 200), (202, 143, 204)]),
        ("9-17", 160, 8, 247, 90, [(21, 141, 177), (51, 126, 192), (92, 112, 206), (131, 99, 217), (186, 88, 232)]),
        ("9-12", 164, 8, 205, 0, [(20, 159, 199), (53, 149, 204), (107, 145, 199), (152, 140, 196), (191, 137, 192)]),
    ],
    "atomium": [
        ("10-0", 160, 30, 201, 0, [(45, 146, 174), (74, 84, 236), (110, 104, 216), (138, 96, 224)]),
        ("10-11", 159, 28, 180, 0, [(44, 146, 173), (68, 87, 231), (101, 107, 211), (126, 98, 218)]),
        ("10-12", 160, 31, 219, 0, [(47, 141, 174), (102, 85, 231), (142, 76, 243), (196, 90, 230)]),
    ],
    "colosseum": [
        ("11-0", 161, 19, 196, 128, [(44, 44, 112), (71, 30, 130), (117, 26, 277), (161, 27, 295)]),
        ("11-29", 165, 124, 186, 0, [(137, 108, 222), (148, 109, 220), (161, 109, 218), (179, 112, 213)]),
        ("11-33", 157, 38, 198, 128, [(56, 60, 104), (80, 40, 120), (123, 36, 267), (167, 37, 276)]),
    ],
}
PART = {"golden": "portal/1", "erasmus": "swan", "tower": "tower/1", "forth": "cantilever/1", "sydney": "arch/"}
CENTRE = {"golden": 640, "erasmus": 80, "tower": 41}


TAPER = {
    "0-0": (1.3, 1),
    "15-13": (1.32, 1),
    "14-0": (0.69, 0.69),
    "4-0": (0.72, 0.72),
    "4-10": (0.65, 0.65),
    "4-14": (0.85, 0.85),
    "6-1": (0.77, 0.77),
    "7-1": (1.21, 1.04),
    "8-1": (1.16, 1.19),
    "9-17": (2.8, 0.66),
    "11-0": (0.48, 0.48),
    "11-29": (0.52, 0.52),
    "11-33": (0.47, 0.47),
}


def edges(model, key):
    out = []
    for name, p in model.parts.items():
        if not name.startswith(PART.get(key, "")):
            continue
        ends = p["counts"].cumsum() - 1
        following = np.arange(len(p["loops"])) + 1
        following[ends] -= p["counts"]
        co = p["co"] - [CENTRE.get(key, 0), 0, 0]
        out.append(co[p["loops"][np.column_stack([np.arange(len(following)), following])]])
    return np.concatenate(out)


def trace(e, key, case):
    photo, x, top, base, angle, samples = case
    height = e[:, :, 2].max()
    factor = (base - top) / height
    rad = np.radians(angle)
    u = x + factor * (e[:, :, 0] * np.cos(rad) + e[:, :, 1] * np.sin(rad))
    v = base - factor * e[:, :, 2]
    # Tilt and distance are unknown. Use a straight taper between the
    # apparent breadth scales of the bottom and top in the most oblique views.
    wide, narrow = TAPER.get(photo, (1, 1))
    u = x + (u - x) * (wide + (narrow - wide) * e[:, :, 2] / height)
    lo, hi = v.min(axis=1), v.max(axis=1)
    left, right = {}, {}
    for y in range(max(0, top + 1), min(base, 240)):
        take = (lo <= y) & (hi > y)
        if not take.any():
            continue
        a, b = u[take].T
        c, d = v[take].T
        row = a + (b - a) * (y - c) / (d - c)
        left[y], right[y] = row.min(), row.max()
    errors = []
    marks = []
    for y, l, r in samples:
        for point, edge in ((l, left), (r, right)):
            if point is None or y not in edge:
                continue
            # Closest projected point on the same side. A nearly horizontal
            # roof edge makes a same-row horizontal difference misleading.
            errors.append(min(np.hypot(point - u, y - v) for v, u in edge.items()) / factor)
            marks.append(f'<circle cx="{point}" cy="{y}" r="2" fill="yellow"/>')
    if len(sys.argv) > 1:
        folder = Path(sys.argv[1])
        svg = [
            '<svg width="320" height="240" xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink">',
            f'<image width="320" height="240" xlink:href="norm{photo}.jpg"/>',
        ]
        for edge in (left, right):
            xy = " ".join(f"{u:.1f},{y}" for y, u in edge.items())
            svg.append(f'<polyline points="{xy}" stroke="cyan" fill="none"/>')
        (folder / f"{photo}.svg").write_text("".join(svg + marks + ["</svg>"]))
    return len(errors), round(float(max(errors)), 2)


if __name__ == "__main__":
    for key, cases in TRACES.items():
        e = edges(landmarks.build(key), key)
        print(key, *(trace(e, key, c) for c in cases), flush=True)
