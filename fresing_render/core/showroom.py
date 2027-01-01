"""Task 0643: the exhibition stand – one background ("Exhibition stand", number 12). No Blender here.

A stand sized from the machine: a raised floor with an edge, a back wall (+y) and one side wall (-x), a light frame
above, all in the company's own colours. The default cameras look from the front right (+x, -y), so both walls stand
behind the machine. Coordinates: metres, the machine's middle at x = y = 0, z = 0 the top of the stand's floor.

``dims(w, d, h)`` -> ``Stand``: every size; ``build(lay, …)`` writes the shapes into a ``surroundings.Layout``.
``logo_spot``: where on the back wall the logo is seen best from the app's own camera views (not behind the machine, not
outside the picture). ``to_scene(rgb)``: the light a surface has to send so the picture shows exactly ``rgb`` – the
picture's tone curve (AgX) makes a brand's colour greyer and darker, this undoes it.

Stored in a project: the background, ``env_stand_style``, ``env_stand_kit`` (a name) and ``env_stand_things``. The rest is
worked out again.
"""

from __future__ import annotations

import math
import os
from dataclasses import dataclass, field

import numpy as np

from . import view_colours

KIND = "SHOWROOM"
STYLES = ("WHITE", "DARK", "WOOD")
STYLE_ITEMS = (
    ("WHITE", "Clean white", "White walls and light floor tiles: calm and bright, the machine is the only thing that "
                             "stands out", 0),
    ("DARK", "Dark with light lines", "Dark walls and a dark, glossy floor with lines of light along the walls and the "
                                      "floor's edge", 1),
    ("WOOD", "Wood and plants", "A back wall of oak slats, a wooden floor and green plants in planters", 2),
)
BIG = 40.0                   # m: a machine longer (or taller) than this gets the hall floor, without walls
RISE = 0.10                  # m: the stand's floor above the hall floor
STRIP = 1.7                  # m: room along the side wall for the counter and the plants
WALL_LOW, WALL_HIGH = 3.0, 12.0
WALL_T = 0.12                # m: how thick the walls are
RIM = 0.09                   # m: the coloured rim round the floor
LOGO_FILL = 0.62             # share of the panel's height the logo may take (the contact line below it)
VERSION = 1                  # raise it when the shapes change: older stands are made again

# what the camera sees behind the stand, as shown in the picture (sRGB 0 … 1)
BACKDROP = {"WHITE": (0.80, 0.815, 0.83), "DARK": (0.055, 0.06, 0.068), "WOOD": (0.77, 0.755, 0.73)}


@dataclass
class Stand:
    style: str
    size: tuple                       # the machine (x, y, z)
    x0: float
    x1: float
    y0: float
    y1: float
    height: float                     # the walls
    walls: bool
    band: tuple = (0.0, 0.0)          # z from, z to: the band in the first colour
    panel: tuple = (0.0, 0.0, 0.0, 0.0)      # the logo's light box on the back wall: middle x, middle z, width, height
    seen: float = 0.0                 # share of it seen from the app's camera views
    beam: float = 0.1                 # the frame's thickness
    radius: float = 80.0              # how far the hall floor reaches
    lamp: tuple = (0.0, 0.0, 5.0, 4.0, 4.0)  # the soft light: middle x, y, z, size x, y
    plants: list = field(default_factory=list)      # (x, y, z, height, variant, turn, side)
    person: tuple | None = None       # (x, y, turn)

    @property
    def middle(self) -> tuple:
        return (self.x0 + self.x1) / 2, (self.y0 + self.y1) / 2


def _clip(v, lo, hi):
    return min(hi, max(lo, v))


def dims(w: float, d: float, h: float, style: str = "WHITE") -> Stand:
    m = max(w, d)
    near = max(1.3, 0.12 * m)                # behind and beside the machine: room to walk
    front = max(2.0, 0.2 * m)
    walls = max(w, d, h) <= BIG + 1e-6
    st = Stand(style if style in STYLES else "WHITE", (w, d, h), -w / 2 - near - STRIP, w / 2 + front, -d / 2 - front,
               d / 2 + near, _clip(1.25 * h + 0.8, WALL_LOW, WALL_HIGH), walls)
    if not walls:
        st.x0 = -st.x1
        st.y1 = -st.y0
    st.beam = _clip(0.028 * st.height, 0.08, 0.25)
    st.radius = max(80.0, 12.0 * max(w, d, h))
    cx, cy = st.middle                       # (half the stand's size: soft, but the machine still throws a shadow)
    st.lamp = (cx, cy, max(st.height, h) + max(0.8, 0.15 * h), 0.5 * (st.x1 - st.x0), 0.5 * (st.y1 - st.y0))
    return st


# ---------------------------------------------------------------------------
# where the logo is seen
# ---------------------------------------------------------------------------

# the app's camera views and how much each counts: the hero shot leads
VIEWS = (((1.0, -1.6, 0.25), 6.0), ((0.0, -1.0, 0.12), 1.5), ((1.0, -1.0, 0.75), 0.6), ((1.0, -1.6, 1.1), 0.4))
HALF_W, HALF_H = 18.0 / 50.0, 18.0 / 50.0 * 9.0 / 16.0        # a 50 mm lens, a 16:9 picture
SAFE = 0.95                       # the logo keeps off the picture's border
MOST_BOXES = 40                   # of the machine's parts, the biggest: what may hide the logo


def corners(lo, hi) -> np.ndarray:
    return np.array([(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], float)


def _camera(pts, direction, margin: float = 1.06):
    """(eye, right, up, back) of the app's camera on ``pts``: the nearest eye that sees them all (``cameras.fit``)."""
    back = np.asarray(direction, float)
    back /= np.linalg.norm(back)
    right = np.cross((0.0, 0.0, 1.0), back)
    right /= np.linalg.norm(right)
    up = np.cross(back, right)
    r, u, b = pts @ right, pts @ up, pts @ back
    tw, th = HALF_W / margin, HALF_H / margin
    dist = max((np.max(r + tw * b) - np.min(r - tw * b)) / (2 * tw), (np.max(u + th * b) - np.min(u - th * b)) / (2 * th))
    ar = (np.max(r + tw * b) + np.min(r - tw * b)) / 2
    au = (np.max(u + th * b) + np.min(u - th * b)) / 2
    return right * ar + up * au + back * dist, right, up, back


def seen(boxes, pts, direction) -> np.ndarray:
    """Which of ``pts`` are in the picture of the app's camera from ``direction`` and behind none of the machine's
    ``boxes`` (n x 2 x 3: least and greatest corner)."""
    boxes = np.asarray(boxes, float).reshape(-1, 2, 3)
    eye, right, up, back = _camera(np.concatenate([corners(lo, hi) for lo, hi in boxes]), direction)
    v = np.asarray(pts, float) - eye
    depth = -(v @ back)
    ok = (depth > 0.01) & (np.abs(v @ right) <= SAFE * HALF_W * depth) & (np.abs(v @ up) <= SAFE * HALF_H * depth)
    v = np.where(np.abs(v) < 1e-9, 1e-9, v)
    big = boxes[np.argsort(-np.prod(np.maximum(boxes[:, 1] - boxes[:, 0], 1e-3), axis=1), kind="stable")[:MOST_BOXES]]
    for lo, hi in big:
        a, b = (lo - eye) / v, (hi - eye) / v
        t0, t1 = np.minimum(a, b).max(1), np.maximum(a, b).min(1)
        ok &= ~((t0 < t1) & (t1 > 0.0) & (t0 < 1.0))
    return ok


def hidden(box, pts, machine, direction) -> bool:
    """Whether ``box`` stands before any of ``pts`` for the app's camera of ``direction`` round the ``machine``."""
    lo, hi = np.asarray(machine, float)
    eye = _camera(corners(lo, hi), direction)[0]
    v = np.asarray(pts, float) - eye
    v = np.where(np.abs(v) < 1e-9, 1e-9, v)
    a, b = (np.asarray(box[0], float) - eye) / v, (np.asarray(box[1], float) - eye) / v
    t0, t1 = np.minimum(a, b).max(1), np.maximum(a, b).min(1)
    return bool(((t0 < t1) & (t1 > 0.0) & (t0 < 1.0)).any())


def logo_spot(st: Stand, aspect: float, boxes=None) -> None:
    """Sets ``st.band`` and ``st.panel``: the light box that is seen best – large, whole, not behind the machine – from
    the app's camera views, the hero shot first. ``boxes``: the machine's parts (else its own box)."""
    H = st.height
    w, d, h = st.size
    if boxes is None or not len(boxes):
        boxes = [((-w / 2, -d / 2, 0.0), (w / 2, d / 2, h))]
    room = st.x1 - st.x0 - 0.6
    spots, pts = [], []
    grid = np.array([(a, 0.0, b) for a in np.linspace(-0.5, 0.5, 7) for b in (-0.45, 0.0, 0.45)])
    for tall in (0.32, 0.27, 0.22, 0.18, 0.14):
        bh = _clip(tall * H, 0.42, 2.8)
        full = min(max(1.2 * bh, bh * (LOGO_FILL * aspect + 0.5)), 0.6 * room)
        for pw in (full, 0.85 * full, 0.72 * full):          # (narrower: a wide logo gets smaller in it, but fits beside)
            if pw < 1.2 * bh and pw < full:
                continue
            logo = min(LOGO_FILL * bh, (pw - 0.3 * bh) / aspect)
            for top in (0.93, 0.86, 0.78, 0.70, 0.62, 0.54, 0.46, 0.40, 0.34):
                for i in range(25):
                    x, z = st.x0 + 0.3 + pw / 2 + (room - pw) * i / 24, top * H - bh / 2
                    spots.append((x, z, pw, bh, top, logo * logo * aspect))
                    pts.append(grid * (pw, 1.0, bh) + (x, st.y1, z))
    pts = np.concatenate(pts)
    n, whole, share = len(grid), 0.0, 0.0
    for view, k in VIEWS:
        got = seen(boxes, pts, view).reshape(-1, n).mean(1)
        share = share + k * got
        whole = whole + k * got ** 4                    # (a logo cut in half is worth little)
    total = sum(k for _v, k in VIEWS)
    a = np.array(spots)
    best = int(np.argmax(whole / total * a[:, 5] ** 0.25 * (0.85 + 0.15 * a[:, 4]) + 1e-3 * a[:, 4]))
    x, z, pw, bh, _top, _logo = spots[best]
    st.seen = float(share[best] / total)
    st.band = (z - bh / 2, z + bh / 2)
    st.panel = (x, z, pw, bh)


# ---------------------------------------------------------------------------
# the shapes
# ---------------------------------------------------------------------------

# a role's side: the wall's outward direction. Seen from outside it (the camera behind the wall) the role is not drawn;
# the frame's front and right beams only when the camera is also above them (from below they close the picture)
SIDES = {"back": (0.0, 1.0), "brand": (0.0, 1.0), "side": (-1.0, 0.0), "things": (-1.0, 0.0),
         "frame_front": (0.0, -1.0), "frame_right": (1.0, 0.0)}
ABOVE_ONLY = ("frame_front", "frame_right")


def plane(st: Stand, role: str) -> tuple | None:
    """(x, y of the outward direction, the wall's distance along it, the height above which it counts)."""
    if role not in SIDES:
        return None
    nx, ny = SIDES[role]
    far = nx * (st.x1 if nx > 0 else st.x0) + ny * (st.y1 if ny > 0 else st.y0)
    return nx, ny, far, (st.height - st.beam if role in ABOVE_ONLY else -1e6)


def _aisle(st: Stand) -> list:
    from .surroundings import Loft, Patch
    R, n = st.radius, 64
    rings = [0.0, 0.05, 0.12, 0.25, 0.5, 1.0]
    pts, faces = [], []
    for r in rings[1:]:
        pts += [(R * r * math.cos(2 * math.pi * i / n), R * r * math.sin(2 * math.pi * i / n), -RISE) for i in range(n)]
    pts.append((0.0, 0.0, -RISE))
    mid = len(pts) - 1
    faces += [(mid, 2 * i, (2 * i + 1) % n, (2 * i + 2) % n) for i in range(n // 2)]
    for k in range(len(rings) - 2):
        faces += [(k * n + i, (k + 1) * n + i, (k + 1) * n + (i + 1) % n, k * n + (i + 1) % n) for i in range(n)]
    dome = Loft("st_backdrop", tuple(tuple((R * 0.999 * math.cos(e) * math.cos(2 * math.pi * i / n),
                                            R * 0.999 * math.cos(e) * math.sin(2 * math.pi * i / n),
                                            -RISE - 0.01 + R * math.sin(e)) for i in range(n))
                                     for e in np.linspace(0.0, math.radians(84.0), 9)))
    return [Patch("st_aisle", pts, faces, smooth=False)], [dome]


def build(lay, w: float, d: float, h: float, detailed: bool, style: str = "WHITE", things: bool = False,
          aspect: float = 3.0, boxes=None) -> None:
    from .surroundings import Beam, Box, Quad
    st = dims(w, d, h, style)
    lay.stand = st
    style = st.style
    kx, ky = w / 2 + max(1.3, 0.12 * max(w, d)), d / 2 + max(1.3, 0.12 * max(w, d))
    lay.keepout = (kx - max(0.15, st.beam), ky - max(0.15, st.beam), h + max(0.2, 0.05 * h))       # (off the wall: the light box, the frame)
    lay.extent = st.radius
    aisle, dome = _aisle(st)
    lay.add("aisle", aisle)
    lay.add("backdrop", dome)
    x0, x1, y0, y1 = st.x0, st.x1, st.y0, st.y1
    cx, cy = st.middle
    sx, sy = x1 - x0, y1 - y0
    # the floor and its coloured rim (proud of the floor by 3 mm, so the edge reads from above too)
    lay.add("floor", [Box("st_floor", cx, cy, -RISE, sx - 2 * RIM, sy - 2 * RIM, RISE)])
    lay.add("rim", [Box("st_edge", cx, y0 + RIM / 2, -RISE, sx, RIM, RISE + 0.003),
                    Box("st_edge", cx, y1 - RIM / 2, -RISE, sx, RIM, RISE + 0.003),
                    Box("st_edge", x0 + RIM / 2, cy, -RISE, RIM, sy - 2 * RIM, RISE + 0.003),
                    Box("st_edge", x1 - RIM / 2, cy, -RISE, RIM, sy - 2 * RIM, RISE + 0.003)])
    lx, ly, lz, lw, ld = st.lamp
    lay.add("soft_light", [Quad("st_lamp", ((lx - lw / 2, ly - ld / 2, lz), (lx - lw / 2, ly + ld / 2, lz),
                                            (lx + lw / 2, ly + ld / 2, lz), (lx + lw / 2, ly - ld / 2, lz)))])
    if style == "DARK":                                  # a line of light under the floor's edge
        g = 0.02
        lay.add("rim", [Box("st_led", cx, y0 - g / 2, -RISE + 0.005, sx, g, g), Box("st_led", x1 + g / 2, cy, -RISE + 0.005,
                                                                                   g, sy, g)])
    if not st.walls:
        _styled(lay, style)
        return
    logo_spot(st, aspect, boxes)
    H, T, b = st.height, WALL_T, st.beam
    z0, z1 = st.band
    back, side = [], []
    # the walls: their inner faces at y1 and x0
    slats = style == "WOOD"
    back.append(Box("st_slat_back" if slats else "st_wall", cx - T / 2, y1 + T / 2, -RISE, sx + T, T, H + RISE))
    side.append(Box("st_plaster" if slats else "st_wall", x0 - T / 2, cy, -RISE, T, sy, H + RISE))
    if slats:
        pitch = max(0.09, sx / (420 if detailed else 160))
        n = int((sx - 0.02) / pitch)
        off = (sx - n * pitch) / 2
        for i in range(n):
            x = x0 + off + (i + 0.5) * pitch
            for a, e in ((0.0, z0), (z1, H)):
                if e - a > 0.02:
                    back.append(Box("st_slat", x, y1 - 0.02, a, 0.58 * pitch, 0.04, e - a))
    # the band in the first colour, on both walls
    back.append(Box("st_band", cx, y1 - 0.025, z0, sx, 0.05, z1 - z0))
    side.append(Box("st_band", x0 + 0.025, cy - 0.025, z0, 0.05, sy - 0.05, z1 - z0))
    if style == "DARK":
        g = 0.025
        for z in (z0 - g, z1):
            back.append(Box("st_led", cx, y1 - 0.03, z, sx, 0.06, g))
            side.append(Box("st_led", x0 + 0.03, cy, z, 0.06, sy, g))
        back.append(Box("st_led", cx, y1 - g / 2, 0.005, sx, g, g))
        side.append(Box("st_led", x0 + g / 2, cy, 0.005, g, sy, g))
        if detailed:                                     # upright lines between the wall's panels
            for x in _between(x0, x1, 2.4):
                back.append(Box("st_led_soft", x, y1 - 0.006, 0.03, 0.012, 0.012, z0 - 0.06))
            for y in _between(y0, y1, 2.4):
                side.append(Box("st_led_soft", x0 + 0.006, y, 0.03, 0.012, 0.012, z0 - 0.06))
    # the logo's light box: 8 cm proud of the band, in a thin frame
    px, pz, pw, ph = st.panel
    lay.add("brand", [Box("st_box", px, y1 - 0.09, pz - ph / 2 - 0.02, pw + 0.04, 0.08, ph + 0.04)])
    # the frame above, with a line of light under it
    zf = H - b / 2
    beam = "st_frame"
    back.append(Beam(beam, (x0, y1 - b / 2, zf), (x1, y1 - b / 2, zf), b, b))
    side.append(Beam(beam, (x0 + b / 2, y0, zf), (x0 + b / 2, y1 - b, zf), b, b))
    lay.add("frame_front", [Beam(beam, (x0 + b, y0 + b / 2, zf), (x1, y0 + b / 2, zf), b, b)])
    lay.add("frame_right", [Beam(beam, (x1 - b / 2, y0 + b, zf), (x1 - b / 2, y1 - b, zf), b, b)])
    g = 0.35 * b
    back.append(Box("st_led", cx, y1 - b / 2, zf - b / 2 - 0.012, sx - 2 * b, g, 0.012))
    side.append(Box("st_led", x0 + b / 2, cy, zf - b / 2 - 0.012, g, sy - 2 * b, 0.012))
    lay.add("back", back)
    lay.add("side", side)
    if style == "WOOD":
        _planters(lay, st)
    if things:
        _things(lay, st, detailed)
    _styled(lay, style)


# the surfaces that look different in each style: their key carries the style ("st_floor.dark")
STYLED = ("st_floor", "st_wall", "st_aisle", "st_backdrop", "st_frame", "st_counter")


def _styled(lay, style: str) -> None:
    for shapes in lay.parts.values():
        for sh in shapes:
            if sh.mat in STYLED:
                sh.mat = f"{sh.mat}.{style.lower()}"


def _between(a: float, b: float, step: float) -> list:
    n = max(1, int(round((b - a) / step)))
    return [a + (b - a) * i / n for i in range(1, n)]


def _planters(lay, st: Stand) -> None:
    """Troughs with the app's own bushes: in the corner, along the back wall, at the side wall's front end."""
    from .surroundings import Box
    L, D, T = 1.3, 0.38, 0.46
    spots = [(st.x0 + 0.35 + L / 2, st.y1 - 0.12 - D / 2, True, "back")]
    n = int(_clip((st.x1 - st.x0) // 5.0, 1, 6))
    for i in range(n):
        spots.append((st.x1 - 0.35 - L / 2 - i * (st.x1 - st.x0 - 2 * L - 1.0) / max(1, n), st.y1 - 0.12 - D / 2, True, "back"))
    spots.append((st.x0 + 0.14 + D / 2, st.y0 + 0.4 + L / 2, False, "side"))
    px, pz, pw, ph = st.panel
    logo = np.array([(px + a * pw, st.y1, pz + b * ph) for a in np.linspace(-0.5, 0.5, 9) for b in (-0.5, 0.0, 0.5)])
    w, d, h = st.size
    machine = ((-w / 2, -d / 2, 0.0), (w / 2, d / 2, h))
    k = 0
    for x, y, along, side in spots:
        sx, sy = (L, D) if along else (D, L)
        bush = ((x - sx / 2 - 0.2, y - sy / 2 - 0.2, 0.0), (x + sx / 2 + 0.2, y + sy / 2 + 0.05, T + 0.85))
        if any(hidden(bush, logo, machine, view) for view, _k in VIEWS):
            continue                                  # it would stand before the logo
        role = "back" if side == "back" else "side"
        lay.add(role, [Box("st_planter", x, y, 0.0, sx, sy, T), Box("st_soil", x, y, T, sx - 0.05, sy - 0.05, 0.004)])
        for j in (-1, 0, 1):
            off = j * L * 0.31
            st.plants.append((x + (off if along else 0.0), y + (0.0 if along else off), T,
                              0.62 + 0.10 * ((k * 7) % 3), 1 + k % 3, 1.9 * k, side))
            k += 1


def _things(lay, st: Stand, detailed: bool) -> None:
    """Counter, two stools, a leaflet stand and one person, in the strip along the side wall."""
    from .surroundings import Beam, Box, Tube
    x, y = st.x0 + 1.2, st.y1 - 2.05
    out = [Box("st_counter", x, y, 0.0, 0.46, 1.5, 1.04), Box("st_edge", x + 0.232, y, 0.1, 0.006, 1.38, 0.05),
           Box("st_top", x, y, 1.04, 0.58, 1.62, 0.04)]
    seg = 24 if detailed else 12
    for sy in (-0.42, 0.42):                             # two bar stools in front of it
        a, b = x + 0.68, y + sy
        out += [Tube("st_metal", (a, b, 0.0), (a, b, 0.02), 0.2, seg), Tube("st_metal", (a, b, 0.02), (a, b, 0.72), 0.026, seg),
                Tube("st_metal", (a, b, 0.27), (a, b, 0.285), 0.14, seg), Tube("st_seat", (a, b, 0.72), (a, b, 0.79), 0.18, seg)]
    a, b = st.x0 + 0.42, y - 1.55                        # the leaflet stand
    if b - 0.3 < st.y0 + 0.2:
        b = st.y0 + 0.5
    if st.style == "WOOD":                               # (the planter stands at the front end there)
        b = max(b, st.y0 + 0.4 + 1.3 + 0.35)
    out += [Tube("st_metal", (a, b, 0.0), (a, b, 0.025), 0.17, seg), Tube("st_metal", (a, b, 0.0), (a, b, 1.5), 0.018, seg)]
    for i, z in enumerate((0.72, 0.98, 1.24)):
        out += [Beam("st_metal", (a + 0.05, b, z), (a - 0.0, b, z + 0.27), 0.27, 0.008),
                Beam("st_paper" if i % 2 else "st_leaflet", (a + 0.062, b, z + 0.015), (a + 0.014, b, z + 0.3), 0.21, 0.012),
                Box("st_metal", a + 0.065, b, z, 0.045, 0.27, 0.02)]
    lay.add("things", out)
    st.person = (st.x0 + 0.62, y + 0.1, math.pi / 2)


# ---------------------------------------------------------------------------
# colours: what to send so the picture shows the brand's own
# ---------------------------------------------------------------------------

_LIGHT = None


def to_scene(rgb, true_colours: bool = False) -> np.ndarray:
    """Scene-linear light whose picture is the sRGB colour ``rgb`` (0 … 1) at exposure 0: with the new colours (task
    0855a) worked backwards from their formula, else under the older look (AgX, Medium High Contrast). From a table worked out with Blender's own curve (tools/make_brand_light.py); a colour the
    curve cannot show (a strong yellow or orange) comes as near as the eye can tell."""
    if true_colours:
        return view_colours.light_for(np.clip(np.asarray(rgb, np.float64), 0.0, 1.0))
    global _LIGHT
    if _LIGHT is None:
        with np.load(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data",
                                  "brand_light.npz")) as z:
            _LIGHT = z["log2"].astype(np.float64)
    n = _LIGHT.shape[0] - 1
    v = np.clip(np.asarray(rgb, np.float64), 0.0, 1.0)
    shape = v.shape
    colours, back = np.unique(np.round(v.reshape(-1, 3) * 1020.0).astype(np.int32), axis=0, return_inverse=True)
    p = colours / 1020.0 * n                                      # (a logo has few colours: each is worked out once)
    i = np.minimum(p.astype(int), n - 1)
    t = p - i
    out = np.zeros_like(p)
    for c in range(8):
        d = np.array((c & 1, c >> 1 & 1, c >> 2 & 1))
        k = np.prod(np.where(d, t, 1.0 - t), axis=1)[:, None]
        out += k * _LIGHT[tuple((i + d).T)]
    out = 2.0 ** out
    out[out < 2.0 ** -11.5] = 0.0
    return out[back.reshape(-1)].reshape(shape)


def luminance(rgb) -> float:
    v = np.asarray(rgb, float)[:3]
    v = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
    return float(v @ (0.2126, 0.7152, 0.0722))


def contrast(a, b) -> float:
    """How well one colour reads on another (1 = not at all … 21), as for text on a page (WCAG)."""
    x, y = sorted((luminance(a), luminance(b)))
    return (y + 0.05) / (x + 0.05)


READS = 3.0                       # below this a logo gets a plain plate behind it
PLATES = ((1.0, 1.0, 1.0), (0.08, 0.09, 0.105))


def ink_on(ground) -> tuple:
    """White or near black: what reads best on ``ground`` (the name, the contact line)."""
    return max(PLATES, key=lambda p: contrast(p, ground))


def panel_colour(color1, px) -> tuple:
    """The light box's colour behind the logo ``px`` (h, w, 4; sRGB 0 … 1; None = no logo): the brand's first colour;
    a logo picture without see-through has a ground of its own: that one; a logo that does not read on it: a plate."""
    if px is None:
        return tuple(float(c) for c in color1[:3])
    a = px[..., 3]
    if float(a.min()) > 0.97:
        edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])[:, :3]
        return tuple(float(v) for v in np.median(edge, axis=0))
    solid = px[a > 0.5][:, :3]
    if not len(solid):
        return tuple(float(c) for c in color1[:3])

    def reads(ground):                      # the share of the logo that reads on it
        lum = np.where(solid <= 0.04045, solid / 12.92, ((solid + 0.055) / 1.055) ** 2.4) @ (0.2126, 0.7152, 0.0722)
        g = luminance(ground)
        return float(np.mean((np.maximum(lum, g) + 0.05) / (np.minimum(lum, g) + 0.05) >= READS))
    if reads(color1) >= 0.8:
        return tuple(float(c) for c in color1[:3])
    best = max(PLATES, key=reads)
    return best if reads(best) > reads(color1) + 0.05 else tuple(float(c) for c in color1[:3])


def picture_on(px, ground, width: int = 2048, true_colours: bool = False) -> np.ndarray:
    """The logo laid on its ground as light to send (h, w, 3; float32), at most ``width`` pixels wide."""
    k = max(1, int(math.ceil(px.shape[1] / width)))
    if k > 1:                                                     # averaged down with its see-through weighed in
        h, w = px.shape[0] // k * k, px.shape[1] // k * k
        q = np.concatenate([px[:h, :w, :3] * px[:h, :w, 3:], px[:h, :w, 3:]], axis=2)
        q = q.reshape(h // k, k, w // k, k, 4).mean((1, 3))
        q[..., :3] /= np.maximum(q[..., 3:], 1e-6)
        px = q
    a = px[..., 3:]
    return to_scene(px[..., :3] * a + np.asarray(ground, float)[:3] * (1.0 - a), true_colours).astype(np.float32)


def trim(px):
    """The logo without its see-through border (an empty picture stays as it is)."""
    solid = px[..., 3] > 0.02
    if not solid.any():
        return px
    r, c = np.nonzero(solid.any(1))[0], np.nonzero(solid.any(0))[0]
    return px[r[0]:r[-1] + 1, c[0]:c[-1] + 1]
