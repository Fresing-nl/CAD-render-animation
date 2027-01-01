"""Loose supports. Length across the load (Y), width along it (X), base at Z=0, metres."""

import math
from dataclasses import dataclass

import numpy as np

from . import heavy_materials as M, support_shapes as S
from .heavy_parts._kit import slab
from .kit import FRONT, rbox, revolve, tube

TITLES = {
    "beam": "Sawn beam",
    "stack": "Stacked beams",
    "crib": "Crossed crib",
    "vee": "V notch",
    "round": "Round notch",
    "wedge": "Wedge",
    "chock": "Chock",
    "plank": "Plank",
    "ribs": "Ribbed mat",
    "studs": "Studded mat",
    "strip": "Rubber strip",
    "pad": "Foot pad",
    "strap": "Strap pad",
    "plastic": "Plastic spreader plate",
    "corner": "Corner protector",
    "plate": "Steel plate",
    "saddle": "Lined saddle",
    "stand": "Screw stand",
    "stool": "Steel stool",
    "spreader": "Spreader beam",
}
WOOD = tuple(TITLES)[:8]
CUT = ("round", "vee", "saddle")


@dataclass(frozen=True)
class Piece:
    kind: str
    l: float = 1.4
    w: float = 0.32
    h: float = 0.25
    r: float = 0.5
    soft: bool = False
    handles: bool = False

    @property
    def half(self):
        # Leave shoulders, and solid wood under even a deep cut.
        d = min(0.55 * self.h, 0.52 * self.r)
        return min(0.43 * self.l, math.sqrt(d * (2 * self.r - d)))

    @property
    def slope(self):
        return min(0.9, self.half / self.r * 0.75)

    @property
    def bearing(self):
        if self.kind == "vee":
            return self.h - self.slope * self.half + self.r * (math.hypot(1, self.slope) - 1)
        if self.kind in CUT:
            return self.h - self.r + math.sqrt(self.r**2 - self.half**2)
        return self.h


def seat(p):
    if p.kind == "vee":
        return [(-p.half, p.h), (0, p.h - p.slope * p.half), (p.half, p.h)]
    return [(y, p.bearing + p.r - math.sqrt(p.r**2 - y * y)) for y in np.linspace(-p.half, p.half, 65)]


def pattern(p):
    return min(80, max(2, round(p.l / 0.04))), min(50, max(2, round(p.w / 0.04)))


def area(p):
    """Nominal projected contact. A pair of narrow contact bands for the V."""
    n, m = pattern(p)
    if p.kind == "studs":
        return n * m * math.pi * (0.35 * min(p.l / n, p.w / m)) ** 2
    if p.kind == "ribs":
        return 0.56 * 0.96 * p.l * p.w
    if p.kind in CUT:
        return 2 * p.w * (min(0.01, 0.1 * p.half) if p.kind == "vee" else p.half)
    if p.kind == "crib":
        return 0.36**2 * p.l * p.w
    if p.kind == "stand":
        return math.pi * (0.44 * min(p.w, p.l)) ** 2
    fraction = {"wedge": 0.05, "chock": 0.32, "corner": 0.12, "stool": 0.72**2}.get(p.kind, 1)
    return p.w * p.l * fraction


def pressure(p, tonnes, contact=0):
    a = min(contact or area(p), area(p))
    if tonnes <= 0 or a <= 0:
        raise ValueError("Give a positive weight and bearing area")
    if p.kind in WOOD:
        material = "soft" if p.soft else "hard"
    elif p.kind in ("stool", "stand", "plate", "spreader"):
        material = "steel"
    elif p.kind in ("plastic", "corner"):
        return tonnes * M.G / a, 6.0, "guess, plastic"
    else:
        material = "rubber"
    b = M.BODIES[material]
    return tonnes * M.G / a, b.press, "guess, " + b.label if b.press_from == M.EST else b.press_from


def message(p, tonnes, contact=0):
    value, limit, source = pressure(p, tonnes, contact)
    return f"{'OVER ' if value > limit else ''}{value:.3g} MPa / {limit:g} MPa ({source})"


def _loop(l, w, h):
    r = min(0.009, w / 30, h / 8)
    a = min(0.095, w * 0.32)
    pts = [(a * math.cos(t), -l / 2 - a * math.sin(t), h / 2) for t in np.linspace(0, math.pi, 25)]
    return [tube("ROPE", "timber_new_pale", pts, r), tube("GRIP", "pad_rubber", pts[7:18], 1.45 * r)]


def _wood(p, mat):
    l, w, h = p.l, p.w, p.h
    b = l / 2
    if p.kind == "stack":
        return [
            rbox("STACK", col, (w, l, h / 3), (0, 0, (i + 0.5) * h / 3), min(0.004, h / 24))
            for i, col in enumerate(S.LOGS["soft" if p.soft else "hard"])
        ]
    if p.kind == "crib":
        out = []
        for i in range(4):
            for side in (-0.36, 0.36):
                size, at = ((w, 0.18 * l), (0, l * side)) if i % 2 else ((0.18 * w, l), (w * side, 0))
                cross = "timber_new_pale" if p.soft else "timber_pale"
                out.append(rbox("CRIB", cross if i % 2 else mat, (*size, h / 4), (*at, (i + 0.5) * h / 4), min(0.003, h / 30)))
        return out
    top = [(-b, h), (b, h)]
    if p.kind in CUT:
        top[1:1] = seat(p)
    elif p.kind in ("wedge", "chock"):
        top = [(-b, 0.06 * h), ((0.45 if p.kind == "wedge" else 0.18) * l, h), (b, h)]
    outline = [(-b, 0), (b, 0), *reversed(top)]
    out = [slab("SAWN", mat, outline, FRONT, -w / 2, w / 2, min(0.002, h / 40, w / 40), sides=2)]
    # Open arcs on the end face, with a checking split running out from the heart.
    for sign in (-1, 1):
        if sign < 0 and p.kind in ("wedge", "chock"):
            continue
        d = min(w, h)
        for i in range(1, 9):
            arc = [
                (0.06 * w + i * 0.047 * d * math.cos(t), sign * (b + 0.00005), 0.48 * h + i * 0.042 * d * math.sin(t))
                for t in np.linspace(0.2 * i, 0.2 * i + 6.05, 38)
            ]
            out.append(tube("END GRAIN", "timber_dark", arc, min(0.00055, 0.003 * d), 5))
        out.append(
            tube(
                "CHECK",
                "bongossi_dark",
                [(x * w, sign * b, z * h) for x, z in ((0.38, 0.98), (0.23, 0.77), (0.24, 0.74), (0.08, 0.51))],
                min(0.0012, 0.005 * d),
                6,
            )
        )
    return out


def draw(p):
    l, w, h, k = p.l, p.w, p.h, p.kind
    if min(l, w, h, p.r) <= 0:
        raise ValueError("Give positive dimensions")
    steel, rubber, blue = "support_galv", "pad_rubber", "support_blue"

    def box(name, mat, x, y, z, bottom=0):
        return rbox(name, mat, (x, y, z), (0, 0, bottom + z / 2), min(0.004, x / 10, y / 10, z / 6))

    if k in WOOD:
        out = _wood(p, "timber_new" if p.soft else "timber")
    elif k in ("ribs", "studs"):
        n, m = pattern(p)
        dz = min(0.005, h * 0.25)
        out = [box("MAT", rubber, w, l, h - dz)]
        for i in range(n):
            y = l * ((i + 0.5) / n - 0.5)
            if k == "ribs":
                out.append(box("RIB", rubber, 0.96 * w, 0.56 * l / n, dz, h - dz).moved(t=(0, y, 0)))
            else:
                r = 0.35 * min(l / n, w / m)
                stud = revolve("STUD", rubber, [(0, h - dz), (r, h - dz), (r, h), (0, h)], 12, "z")
                out.extend(stud.moved(t=(w * ((j + 0.5) / m - 0.5), y, 0)) for j in range(m))
    elif k == "corner":
        t = min(h, l) * 0.12
        out = [
            slab(
                "ANGLE",
                "support_yellow",
                [(-l / 2, 0), (l / 2, 0), (l / 2, t), (t - l / 2, t), (t - l / 2, h), (-l / 2, h)],
                FRONT,
                -w / 2,
                w / 2,
                0.08 * t,
                sides=2,
            )
        ]
    elif k == "spreader":
        out = [
            a.moved(S.TURN) for a in S._i_beam("SPREADER", blue, l, h, w, 0, [-0.38 * l, 0, 0.38 * l], min(0.018, w * 0.1), min(0.028, h * 0.15))
        ]
    elif k == "saddle":
        t = min(0.014, 0.12 * p.bearing)
        path = seat(p)
        out = [box("SOLE", blue, w, l, t)]
        for x in (-0.4 * w, 0, 0.4 * w):
            out.append(slab("WEB", blue, [(-p.half, t), (p.half, t), *((y, z - 2 * t) for y, z in reversed(path))], FRONT, x - t / 2, x + t / 2))
        for i, mat in enumerate((rubber, steel)):
            out.append(
                slab(
                    "LINING" if not i else "SHELL",
                    mat,
                    [(y, z - i * t) for y, z in path] + [(y, z - (i + 1) * t) for y, z in reversed(path)],
                    FRONT,
                    -w / 2,
                    w / 2,
                )
            )
    elif k in ("stand", "stool"):
        d = min(l, w)
        t = min(0.025, h * 0.1)
        out = [box("FOOT", blue, w, l, t)]
        if k == "stool":
            out.append(box("HEAD", blue, 0.72 * w, 0.72 * l, t, h - t))
            for x in (-0.27 * w, 0.27 * w):
                for y in (-0.27 * l, 0.27 * l):
                    out.append(box("POST", blue, 0.14 * d, 0.14 * d, h - 2 * t, t).moved(t=(x, y, 0)))
        else:
            for a, b, r, mat in [
                (t, 0.6 * h, 0.21, blue),
                (0.56 * h, 0.66 * h, 0.26, steel),
                (0.66 * h, h - t, 0.13, steel),
                (h - t, h, 0.44, blue),
            ]:
                out.append(revolve("JACK", mat, [(0, a), (r * d, a), (r * d, b), (0, b)], 32, "z"))
            out.append(
                tube(
                    "THREAD",
                    "support_bare",
                    [
                        (0.131 * d * math.cos(u), 0.131 * d * math.sin(u), 0.66 * h + (0.33 * h - t) * u / (24 * math.pi))
                        for u in np.linspace(0, 24 * math.pi, 241)
                    ],
                    min(0.003, 0.005 * h),
                )
            )
    else:
        out = [box(k.upper(), {"plastic": "support_yellow", "plate": steel}.get(k, rubber), w, l, h)]
    return out + (_loop(l, w, h) if p.handles else [])


def proposal(shape):
    if shape.tube():
        return "round", "Round underside. A matching cut keeps it from rolling."
    return "ribs", "Rubber protects paint and grips a flat underside."


def size(shape, kind, x, y, length=0, width=0, height=0, radius=0, **options):
    from .heavy_edit import round_at

    if kind == "auto":
        kind = proposal(shape)[0]
    hit = round_at(shape, x, y) if kind in CUT else None
    r = radius or (hit[0] if hit else shape.wide / 2)
    l = 1.1 * (2 * r if hit else shape.wide)
    w = min(0.4, 0.18 * shape.long)
    h = min(0.4, max(0.10, 0.45 * r))
    if kind in ("pad", "stand", "stool", "crib", "plastic"):
        l = w = min(0.9, 0.4 * min(shape.long, shape.wide))
    if kind in ("wedge", "chock", "corner", "strap"):
        l = min(0.45, l)
    if kind in ("ribs", "studs"):
        w = 0.34 * shape.long
    h = {
        "ribs": 0.025,
        "studs": 0.025,
        "strip": 0.012,
        "pad": 0.03,
        "strap": 0.008,
        "plastic": 0.065,
        "plate": 0.018,
        "corner": 0.12,
        "plank": 0.04,
        "stool": 0.6,
        "stand": 0.8,
        "stack": 0.45,
        "crib": 0.52,
    }.get(kind, h)
    return Piece(kind, length or l, width or w, height or h, r, **options)


def on_face(shape, p, x, y, turn):
    """Lowest face above the footprint and projected area actually covered by that face."""
    a, b = math.cos(turn), math.sin(turn)
    # Sample in support coordinates so thin pads and very long models still have a footprint.
    u, v = np.meshgrid((np.arange(24) + 0.5) / 24 - 0.5, (np.arange(96) + 0.5) / 96 - 0.5)
    i, j = shape.cell(x + a * u * p.w - b * v * p.l, y + b * u * p.w + a * v * p.l)
    ok = (i >= 0) & (i < shape.n[0]) & (j >= 0) & (j < shape.n[1])
    z = shape.low[i[ok], j[ok]]
    if not np.isfinite(z).any():
        return 0.0, 0.0
    low = float(z.min())
    if p.kind in CUT:
        covered = (np.abs(v[ok] * p.l) <= p.half) & np.isfinite(z)
        fraction = covered.sum() / max(1, (np.abs(v * p.l) <= p.half).sum())
    else:
        fraction = (z < low + 0.003).sum() / u.size
    return low, float(area(p) * fraction)
