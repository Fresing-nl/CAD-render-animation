"""The picture sheet of task 0870c: a cable lifted from a rack onto a quadrant, drawn from the film's own numbers (Pillow).

    ~/venv/bin/python tasks/0870/make_lift_sheet.py [file.jpg]
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

import cable_lift_scenes as scenes  # noqa: E402

W, H, BIG = 760, 400, 2                                             # a picture's size; drawn twice as large, then shrunk
EYE, LOOK, LENS = np.array([15.0, -13.0, 9.5]), np.array([0.3, 2.6, 1.1]), 1.55


def view(p):
    """World points -> (pixels, how many pixels a metre is there)."""
    f = (LOOK - EYE) / np.linalg.norm(LOOK - EYE)
    r = np.cross(f, [0.0, 0.0, 1.0])
    r /= np.linalg.norm(r)
    q = np.atleast_2d(p) - EYE
    s = LENS * 0.5 * W * BIG / np.maximum(q @ f, 0.1)
    return np.stack([0.5 * W * BIG + s * (q @ r), 0.5 * H * BIG - s * (q @ np.cross(r, f))], 1), s


def line(d, p, wide, colour):
    xy, s = view(p)
    for a, b, k in zip(xy[:-1], xy[1:], s):
        w = max(wide * k, 1.5)
        d.line([*a, *b], fill=colour, width=int(round(w)))
        d.ellipse([b[0] - w / 2, b[1] - w / 2, b[0] + w / 2, b[1] + w / 2], fill=colour)


def solid(d, faces, colour):
    """Flat faces, the farthest first, a little darker the more they turn from the light."""
    for p in sorted(faces, key=lambda q: -np.linalg.norm(np.mean(q, axis=0) - EYE)):
        n = np.cross(p[1] - p[0], p[2] - p[0])
        k = 0.62 + 0.38 * abs(n @ [0.25, -0.35, 0.9]) / max(np.linalg.norm(n), 1e-9)
        c = tuple(int(v * k) for v in colour)
        d.polygon([tuple(q) for q in view(p)[0]], fill=c, outline=c)


def box(b):
    c = np.array([[(b.lo, b.hi)[i][0], (b.lo, b.hi)[j][1], (b.lo, b.hi)[k][2]] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
    out = [c[f] for f in ([0, 1, 3, 2], [4, 5, 7, 6], [0, 1, 5, 4], [2, 3, 7, 6], [0, 2, 6, 4], [1, 3, 7, 5])]
    for y in (b.lo[1] + 0.1, b.hi[1] - 0.1):                      # two posts down to the deck
        x = 0.5 * (b.lo[0] + b.hi[0])
        out.append(np.array([[x - 0.06, y, 0], [x + 0.06, y, 0], [x + 0.06, y, b.lo[2]], [x - 0.06, y, b.lo[2]]]))
    return out


def drum(b, m):
    a0, a1 = (b.arc[0] - b.arc[1], b.arc[0] + b.arc[1]) if b.arc else (0.0, 2.0 * np.pi)
    t = np.linspace(a0, a1, 49)
    ring = [np.stack([b.r * np.cos(t), b.r * np.sin(t), np.full_like(t, z)], 1) @ m[:3, :3].T + m[:3, 3] for z in (b.z0, b.z1)]
    mid = [m[:3, :3] @ [0, 0, z] + m[:3, 3] for z in (b.z0, b.z1)]
    out = [np.array([ring[0][i], ring[0][i + 1], ring[1][i + 1], ring[1][i]]) for i in range(len(t) - 1)]
    for r, c in zip(ring, mid):
        out += [np.array([c, r[i], r[i + 1]]) for i in range(len(t) - 1)]
    return out


def picture(film, k, words):
    im = Image.new("RGB", (W * BIG, H * BIG), (236, 238, 240))
    d = ImageDraw.Draw(im)
    x = film.fine(k)
    deck = np.array([[-15, -2.5, 0], [15, -2.5, 0], [15, 8, 0], [-15, 8, 0]], float)
    # (a corner behind the eye would turn over: the deck is drawn in strips)
    for a in np.arange(-15.0, 13.0, 1.0):
        q = deck.copy()
        q[[0, 3], 0], q[[1, 2], 0] = a, a + 1.0
        d.polygon([tuple(p) for p in view(q)[0]], fill=(206, 209, 212))
    line(d, x * [1, 1, 0] + [0, 0, 0.002], 2 * film.radius, (178, 182, 186))
    parts = []
    for s in film.supports:
        name, b = type(s.body).__name__, s.body
        m = np.eye(4) if s.matrix is None else s.matrix
        if name == "Box":
            parts.append((0.5 * (b.lo + b.hi), box(b), (176, 128, 74)))
        elif name == "Drum":
            parts.append((m[:3, 3] + m[:3, 2] * 0.5 * (b.z0 + b.z1), drum(b, m), (112, 134, 158)))
    # what lies farther along the view than the cable is drawn before it: by y, the eye stands at low y
    cable = float(np.median(x[np.abs(x[:, 0]) < 3.0][:, 1]))
    parts.sort(key=lambda p: -p[0][1])
    for c, f, colour in parts:
        if c[1] >= cable - 0.02:
            solid(d, f, colour)
    line(d, x, 2 * film.radius, (28, 30, 33))
    line(d, x + [0, 0, 0.35 * film.radius], 0.5 * film.radius, (92, 96, 102))
    for c, f, colour in parts:
        if c[1] < cable - 0.02:
            solid(d, f, colour)
            if 0.0 < cable - c[1] < 0.9 and colour[0] == 176:     # it lies on the beam, not behind it
                line(d, x, 2 * film.radius, (28, 30, 33))
    for lf in film.lifts:
        p = lf.way[k] if not lf.take <= k <= lf.let_go else film.at(k, lf.at)
        line(d, np.array([p, p + [0, 0, 5.0]]), 0.03, (214, 90, 40))
        line(d, np.array([p + [0, 0, 0.02], p + [0, 0, 0.3]]), 0.16, (214, 90, 40))
    im = im.resize((W, H), Image.LANCZOS)
    ImageDraw.Draw(im).text((12, 10), words, fill=(30, 34, 38), font=ImageFont.load_default(17))
    return im


def main(out):
    one = scenes.make(scenes.standard()).run()
    two = scenes.make(scenes.two_hooks(scenes.standard())).run()
    shots = [(one, k, f"One hook, picture {k}") for k in (20, 90, 140, 200, 245, 299)]
    shots += [(two, k, f"Two hooks, one 0.8 m higher, picture {k}") for k in (90, 150, 230, 280)]
    sheet = Image.new("RGB", (2 * W + 6, 5 * H + 24), "white")
    for i, s in enumerate(shots):
        sheet.paste(picture(*s), ((i % 2) * (W + 6), (i // 2) * (H + 6)))
    sheet.save(out, quality=86)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).with_name("lift.jpg"))
