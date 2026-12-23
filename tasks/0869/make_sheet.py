"""The picture sheet of task 0869a: slots that hold their walls, drawn from the numbers (plain colours, no chain, no cable:
the real look and the look into the ground are 0861c and 0869b).

    ~/venv/bin/python tasks/0869/make_sheet.py <folder> [name …]      # one PNG per scene, then sheet.jpg
"""

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tasks" / "0861")]

import make_sheet as pictures  # noqa: E402  (0861's: how a scene is drawn)

from fresing_render.core import soil  # noqa: E402
from tests.test_soil import at, box, prism  # noqa: E402

W, H = 760, 460


def boom(depth=8.0, width=1.0, lean=5.0, thick=1.2, up=1.5):
    """A digging boom that leans back from the ground at x = 0 … ``lean`` m behind, ``depth`` m deep."""
    k = lean / depth
    return prism([(-lean, -depth), (-lean + thick, -depth), (thick + up * k, up), (up * k, up)], -width / 2, width / 2)


def join(*parts):
    n = np.cumsum([0] + [len(v) for v, _t in parts])
    return np.concatenate([v for v, _t in parts]), np.concatenate([t + k for (_v, t), k in zip(parts, n)])


def machine(kind, slot, places, base=None, depth=8.0, width=1.0, lean=5.0, others=()):
    """A boom between two crawlers. Its places: (x, y, z, yaw) or None."""
    v, t = boom(depth, width, lean)
    tracks = [box(7.0, 0.9, 1.1, (4.5, y, 0.0)) for y in (-3.4, 3.4)]
    body = [box(7.0, 6.6, 1.2, (4.5, 0, 1.5)), box(2.2, 1.6, 1.6, (6.4, 1.4, 2.7))]
    c = soil.cell_for([(v, False, slot)])
    f = soil.Field(kind, base=base, cell=c)
    s = soil.Sim(f, [soil.Tool(v, t, cell=c, slot=slot)] + [soil.Tool(*b, press=True, cell=c) for b in tracks])
    for p in places:
        s.step([None] * 3 if p is None else [at(p[0], p[1], p[2], p[3])] + [track(p, k, base) for k in (-1, 1)],
               0.04)
    return s, [(*join((v, t), *body), False)] + [(*b, True) for b in tracks]


def track(p, side, base):
    """A crawler on the ground beside the slot (the machine keeps itself level)."""
    M = at(p[0], p[1], -0.03, p[3])
    if base is not None:
        lean = math.radians(14)
        M[:3, :3] = M[:3, :3] @ np.array([[1, 0, 0], [0, math.cos(lean), -math.sin(lean)], [0, math.sin(lean), math.cos(lean)]])
        y = 3.4 * side
        M[1, 3] = y - y * math.cos(lean)
        M[2, 3] = float(base(np.array(p[0] + 4.5), np.array(y))) - y * math.sin(lean) - 0.03
    return M


def straight(m, down=40, step=0.08, z=9.6):
    n = int(m / step)
    return [(0, 0, z * (1 - i / down), 0) for i in range(down)] + [(i * step, 0, 0, 0) for i in range(1, n + 1)]


def curve(r=16.0, angle=1.9, step=0.08, first=8.0):
    out = straight(first)
    n = int(r * angle / step)
    return out + [(first + r * math.sin(a), r * (1 - math.cos(a)), 0, a) for a in (np.arange(1, n + 1) * step / r)]


def sand():
    s, shapes = machine("Dry sand", soil.Slot(), straight(24))
    return dict(sim=s, shapes=shapes, box=(-10, -10, 34, 10), eye=(-8, -17, 13), look=(13, 0.5, -1))


def clay():
    s, shapes = machine("Clay", soil.Slot(), straight(24))
    return dict(sim=s, shapes=shapes, box=(-10, -12, 34, 12), eye=(-8, -17, 13), look=(13, 0.5, -1))


def near():
    s, shapes = machine("Wet sand", soil.Slot(hold=1.5), straight(17))
    return dict(sim=s, shapes=shapes, box=(-8, -9, 26, 9), eye=(2.5, -6.0, 7.5), look=(9.5, 0.3, -2.5))


def bend():
    s, shapes = machine("Dry sand", soil.Slot(heaps="left"), curve())
    return dict(sim=s, shapes=shapes, box=(-10, -10, 34, 34), eye=(-13, -8, 20), look=(14, 8, -1))


def hill(x, y):
    return np.asarray(y) * math.tan(math.radians(14)) + 0.25 * np.sin(np.asarray(x) * 0.35)


def slope():
    s, shapes = machine("Gravel", soil.Slot(), [(x, 0, z, 0) for x, _y, z, _a in straight(20, z=11)], base=hill)
    return dict(sim=s, shapes=shapes, box=(-10, -11, 30, 11), eye=(-9, -16, 11), look=(11, 0.5, -1))


def cross():
    """Its own slot once more, square across it, and the part pulled out at the end."""
    r, st = 7.0, 0.08
    out = straight(18)
    n = int(1.5 * math.pi * r / st)
    out += [(18 + r * math.sin(a), r * (1 - math.cos(a)), 0, a) for a in np.arange(1, n + 1) * st / r]
    x, y = out[-1][:2]
    out += [(x, y - i * st, 0, 1.5 * math.pi) for i in range(1, int(24 / st))]
    s, shapes = machine("Dry sand", soil.Slot(within=4), out, depth=5.0, width=0.6, lean=3.5)
    return dict(sim=s, shapes=shapes, box=(-8, -30, 30, 18), eye=(-13, -24, 22), look=(10, -4, 0))


pictures.SCENES = {
    "1-sand": ("Dry sand, 8 m deep, 1 m wide: shut 6 m behind the boom", sand),
    "2-clay": ("Clay: stays open, all of it comes up", clay),
    "3-near": ("Wet sand from near by: open round the boom, shut behind it", near),
    "4-bend": ("A bend, the heap on one side", bend),
    "5-slope": ("Gravel, across a slope of 14 degrees", slope),
    "6-cross": ("Across its own slot (5 m deep, 0.6 m wide)", cross),
}


# ---- the look into the ground, as Field.profile tells it ----------------------------------------------------------------


UNDUG, DUG, SKY, LINE = (176, 142, 98), (214, 186, 146), (222, 231, 240), (60, 45, 30)


def cut(f, a, b, low, top, px, bottom=True):
    """The ground cut open from a to b (world x, y): a picture ``px`` a metre."""
    from PIL import Image, ImageDraw
    far = math.hypot(b[0] - a[0], b[1] - a[1])
    n, h = int(far * px), int((top - low) * px)
    t = (np.arange(n) + 0.5) / n
    p = f.profile(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    z = top - (np.arange(h)[:, None] + 0.5) / px
    im = np.where((z > p.top)[..., None], SKY, np.where((z > p.firm)[..., None], DUG, UNDUG)).astype(np.uint8)
    im = Image.fromarray(im)
    dr = ImageDraw.Draw(im)
    if bottom:
        y = [(k, (top - v) * px) for k, v in enumerate(p.bottom) if np.isfinite(v)]
        for (k, u), (m, v) in zip(y, y[1:]):
            if m == k + 1:
                dr.line((k, u, m, v), fill=LINE, width=2)
    return im, dr


def along(font):
    """Down, on at 4 m, deeper to 8 m half way, up at the end."""
    from PIL import Image, ImageDraw
    step, out = 0.08, [(0, 0, 9.6 - 5.6 * i / 40, 0) for i in range(40)]
    for i in range(1, int(44 / step)):
        x = i * step
        z = float(np.interp(x, [0, 14, 19, 32, 38], [4.0, 4.0, 0.0, 0.0, 9.0]))
        out.append((x, 0, z, 0))
    stop = int(27 / step) + 40
    im = Image.new("RGB", (2 * W + 10, 690), "white")
    dr = ImageDraw.Draw(im)
    for row, (places, words) in enumerate(((out[:stop], "Cut open along the slot while it goes: 4 m deep, then 8 m. "
                                            "Light = disturbed soil, line = how deep the slot went"),
                                           (out, "The same at the end: the boom came up, the slot is shut"))):
        s, _shapes = machine("Dry sand", soil.Slot(), places)
        pic, d = cut(s.f, (-9, 0.03), (43, 0.03), -8.8, 1.8, (2 * W + 10) / 52)
        px = (2 * W + 10) / 52
        if row == 0:
            v, _t = boom()
            v = v[:4] + np.array((places[-1][0], 0, places[-1][2]))
            d.polygon([((x + 9) * px, (1.8 - z) * px) for x, _y, z in v], fill=(200, 90, 25))
        im.paste(pic, (0, row * 345))
        dr.text((8, row * 345 + pic.height + 4), words, fill=(30, 30, 30), font=font)
    return im


def square(font):
    """Cut across, for the soils and choices."""
    from PIL import Image, ImageDraw
    rows = [("Dry sand", soil.Slot(), "Dry sand"), ("Wet sand", soil.Slot(width=3.0), "Wet sand, 3 m wide"),
            ("Clay", soil.Slot(), "Clay: stays open"), ("Dry sand", soil.Slot(shuts=0.5), "Half of it stays open"),
            ("Dry sand", soil.Slot(up=0.4, heaps="right"), "40 % comes up, one side"),
            ("Dry sand", soil.Slot(up=0.3, heaps="away"), "30 % taken away")]
    w = (2 * W + 10) // 3
    im = Image.new("RGB", (2 * W + 10, 2 * 440), "white")
    dr = ImageDraw.Draw(im)
    for k, (kind, slot, words) in enumerate(rows):
        s, _shapes = machine(kind, slot, straight(22) + [(22, 0, 0, 0)] * 100, width=slot.width or 1.0)
        pic, _d = cut(s.f, (5, 7), (5, -7), -8.6, 2.6, (w - 8) / 14, bottom=False)
        im.paste(pic, (k % 3 * w, k // 3 * 440))
        dr.text((k % 3 * w + 8, k // 3 * 440 + pic.height + 3), words, fill=(30, 30, 30), font=font)
    return im


def sheet(out):
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 19)
    pictures.sheet(out)
    parts = [Image.open(out / "sheet.jpg"), along(font), square(font)]
    im = Image.new("RGB", (2 * W + 10, sum(p.height for p in parts) + 60), "white")
    ImageDraw.Draw(im).text((8, 10), "It looks right; it is no calculation of depth, forces or stability.", fill=(30, 30, 30), font=font)
    y = 42
    for p in parts:
        im.paste(p, (0, y))
        y += p.height
    im.save(out / "sheet.jpg", quality=84)


if __name__ == "__main__":
    folder = Path(sys.argv[1]).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[2:] or pictures.SCENES:
        if name != "sheet":
            pictures.render(name, folder, size=(W, H))
    if len(sys.argv) < 3 or "sheet" in sys.argv[2:]:
        sheet(folder)
