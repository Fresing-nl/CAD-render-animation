"""Study 0672 prototype (never merged): a view cube and mouse schemes for the 3D view – the maths and data, no Blender.

Built on 0564's ``core/view_nav.py`` (quaternions as (w, x, y, z), Blender's ``view_rotation`` / ``view_location`` /
``view_distance``). A build task would move this into ``fresing_render/core/view_cube.py``.

* **The cube's zones.** The cube is a box [-1, 1]^3 drawn turned like the view. A click is a ray along the view; where
  it enters the box, each coordinate past ``EDGE`` (in size) counts as a side: one side = a face, two = an edge, three
  = a corner – 6 + 12 + 8 = **26 directions**, the 3 x 3 grid on every face of most CAD cubes. ``zone_at``.
* **The view for a direction.** ``rotation_for(d)``: the view looks along -d with the world's up kept up (a turntable
  view, like Blender's numpad views); straight down / up the screen's up is +y / -y (Blender's Top / Bottom).
* **The turn.** ``turn_frames`` = the smooth turn (shortest-way slerp, eased) from the view now to the target, the
  pivot and distance moving with it (to the model's middle and a whole-model distance, or kept).
* **Schemes.** ``SCHEMES`` = neutral names; ``scheme_items`` = the add-on keymap items (0564's ``_ITEMS`` form).
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
from fresing_render.core import view_nav as nav  # noqa: E402

EDGE = 0.56            # a hit further than this from a face's middle line (in half-sizes) counts as the next side too
HOME = (1, -1, 1)      # the home direction: front, right, top (an isometric look from the front-right, above)

FACES = {(0, -1, 0): "Front", (0, 1, 0): "Back", (-1, 0, 0): "Left", (1, 0, 0): "Right", (0, 0, 1): "Top",
         (0, 0, -1): "Bottom"}


def zones() -> list:
    """All 26 sign vectors (faces, edges, corners)."""
    out = []
    for x in (-1, 0, 1):
        for y in (-1, 0, 1):
            for z in (-1, 0, 1):
                if (x, y, z) != (0, 0, 0):
                    out.append((x, y, z))
    return out


def name_of(signs) -> str:
    """'Front', 'Front Right', 'Top Front Right' … – plain words (neutral, every CAD program uses these words)."""
    parts = []
    for axis in ((0, 0, 1), (0, 0, -1), (0, -1, 0), (0, 1, 0), (-1, 0, 0), (1, 0, 0)):
        i = next(k for k in range(3) if axis[k])
        if signs[i] == axis[i]:
            parts.append(FACES[axis])
    return " ".join(parts)


def kind_of(signs) -> str:
    n = sum(1 for s in signs if s)
    return {1: "face", 2: "edge", 3: "corner"}[n]


def direction(signs):
    """The unit vector from the model towards the eye for a zone."""
    return nav._unit(tuple(float(s) for s in signs))


def rotation_for(d):
    """Blender's ``view_rotation`` for a view that looks along -d (d = towards the eye), the world's +z up on the
    screen; looking straight down the screen's up is +y, straight up -y (Blender's Top / Bottom views)."""
    z = nav._unit(d)
    if abs(z[2]) > 1 - 1e-9:
        up = (0.0, 1.0, 0.0) if z[2] > 0 else (0.0, -1.0, 0.0)
    else:
        up = (0.0, 0.0, 1.0)
    y = nav._unit(nav._sub(up, nav._mul(z, nav._dot(up, z))))
    x = nav._cross(y, z)
    return nav.q_from_matrix((x, y, z))


def axes(rotation):
    """The view's own x (right), y (up), z (towards the eye) in the world."""
    m = nav.q_matrix(rotation)                     # rows; columns = the view's axes in the world
    return tuple((m[0][i], m[1][i], m[2][i]) for i in range(3))


def to_screen(rotation, v):
    """A world vector seen in the view: (right, up, towards the eye)."""
    x, y, z = axes(rotation)
    return (nav._dot(v, x), nav._dot(v, y), nav._dot(v, z))


def zone_at(rotation, u: float, v: float):
    """The zone (sign vector) under a point (u, v) of the cube's drawing, in half-sizes from its middle (u right, v
    up), or None (beside the cube). The cube is drawn without perspective."""
    x, y, z = axes(rotation)
    o = nav._add(nav._add(nav._mul(x, u), nav._mul(y, v)), nav._mul(z, 10.0))
    dvec = nav._mul(z, -1.0)
    t0, t1 = -math.inf, math.inf
    for i in range(3):
        if abs(dvec[i]) < 1e-12:
            if abs(o[i]) > 1.0:
                return None
            continue
        a, b = (-1.0 - o[i]) / dvec[i], (1.0 - o[i]) / dvec[i]
        t0, t1 = max(t0, min(a, b)), min(t1, max(a, b))
    if t0 > t1:
        return None
    p = nav._add(o, nav._mul(dvec, t0))
    return tuple(1 if c > EDGE else -1 if c < -EDGE else 0 for c in p)


def face_cells(signs_face):
    """The 3 x 3 cells of one face as (sign vector, four corners in the cube's space) – what is drawn and lit up."""
    i = next(k for k in range(3) if signs_face[k])
    j, k = [a for a in range(3) if a != i]
    cuts = (-1.0, -EDGE, EDGE, 1.0)
    out = []
    for a in range(3):
        for b in range(3):
            s = [0, 0, 0]
            s[i] = signs_face[i]
            s[j] = (-1, 0, 1)[a]
            s[k] = (-1, 0, 1)[b]
            quad = []
            for ca, cb in ((cuts[a], cuts[b]), (cuts[a + 1], cuts[b]), (cuts[a + 1], cuts[b + 1]),
                           (cuts[a], cuts[b + 1])):
                p = [0.0, 0.0, 0.0]
                p[i] = float(signs_face[i])
                p[j] = ca
                p[k] = cb
                quad.append(tuple(p))
            out.append((tuple(s), quad))
    return out


# ---------------------------------------------------------------------------
# the smooth turn
# ---------------------------------------------------------------------------

def slerp(q0, q1, t: float):
    q0, q1 = nav.q_norm(q0), nav.q_norm(q1)
    dot = sum(a * b for a, b in zip(q0, q1))
    if dot < 0:                                     # the short way round
        q1, dot = tuple(-c for c in q1), -dot
    if dot > 0.9995:
        return nav.q_norm(tuple(a + (b - a) * t for a, b in zip(q0, q1)))
    th = math.acos(dot)
    s0, s1 = math.sin((1 - t) * th) / math.sin(th), math.sin(t * th) / math.sin(th)
    return tuple(a * s0 + b * s1 for a, b in zip(q0, q1))


def ease(t: float) -> float:
    """Slow start and stop (smoothstep)."""
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def angle_between(q0, q1) -> float:
    dot = abs(sum(a * b for a, b in zip(nav.q_norm(q0), nav.q_norm(q1))))
    return 2 * math.acos(min(1.0, dot))


def turn_frames(rot0, loc0, dist0, rot1, loc1, dist1, steps: int):
    """[(rotation, location, distance)] from now (exclusive) to the target (inclusive): the eye swings round the
    pivot as the pivot slides to its new place."""
    out = []
    for n in range(1, steps + 1):
        t = ease(n / steps)
        loc = tuple(a + (b - a) * t for a, b in zip(loc0, loc1))
        dist = dist0 * (dist1 / dist0) ** t if dist0 > 0 and dist1 > 0 else dist0 + (dist1 - dist0) * t
        out.append((slerp(rot0, rot1, t), loc, dist))
    return out


def steps_for(angle: float, ms: float, fps: float = 60.0) -> int:
    """How many frames a turn gets: Blender's Smooth View time (ms) for a half turn, shorter for a small one."""
    if ms <= 0:
        return 1
    share = 0.35 + 0.65 * min(1.0, angle / math.pi)
    return max(1, int(round(ms / 1000.0 * fps * share)))


def target(signs, box=None, loc=None, dist=None, lens_mm: float = 50.0, fit: bool = True):
    """(rotation, location, distance) of the view for a zone: with ``fit`` the whole model's box seen from that side
    (0564's ``frame``), else the pivot and distance kept (Blender's numpad: the view turns about its pivot)."""
    rot = rotation_for(direction(signs))
    if fit and box is not None:
        mid, d = nav.frame(box[0], box[1], lens_mm)
        return rot, mid, d
    return rot, tuple(loc), dist


# ---------------------------------------------------------------------------
# mouse schemes (neutral names; what each resembles is in others.md only)
# ---------------------------------------------------------------------------

SCHEMES = {
    "A": ("Middle drag turns", "Middle drag turns · Shift + middle pans · Ctrl + middle zooms (today, as Blender)",
          {"turn": {}, "pan": {"shift": True}, "zoom": {"ctrl": True}}),
    "B": ("Middle drag pans", "Middle drag pans · Shift + middle turns · Ctrl + middle zooms",
          {"pan": {}, "turn": {"shift": True}, "zoom": {"ctrl": True}}),
    "C": ("Middle drag turns, Ctrl pans", "Middle drag turns · Ctrl + middle pans · Shift + middle zooms",
          {"turn": {}, "pan": {"ctrl": True}, "zoom": {"shift": True}}),
}


def scheme_items(key: str) -> list:
    """The add-on keymap items of a scheme, in 0564's ``_ITEMS`` form (operator, key, value, modifiers, properties),
    in the order they go at the head of "3D View". The app's pivot item passes the event on; a drag that Blender's own
    keymap would give to another action gets Blender's operator right after it (pan: ``view3d.move``, zoom:
    ``view3d.zoom``)."""
    _title, _text, binds = SCHEMES[key]
    out = [("fresing.view_pivot", "WHEELINMOUSE", "PRESS", {}, {"kind": "IN"}),
           ("fresing.view_pivot", "WHEELOUTMOUSE", "PRESS", {}, {"kind": "OUT"}),
           ("fresing.view_pivot", "TRACKPADZOOM", "ANY", {}, {"kind": "DRAG"})]
    blender = {(): "turn", ("shift",): "pan", ("ctrl",): "zoom"}       # what Blender's own keymap does with each
    for what in ("zoom", "pan", "turn"):
        mods = binds[what]
        mk = tuple(sorted(mods))
        if what == "turn":
            out.append(("fresing.view_turn", "MIDDLEMOUSE", "PRESS", dict(mods), {}))
            continue
        out.append(("fresing.view_pivot", "MIDDLEMOUSE", "PRESS", dict(mods), {"kind": "DRAG" if what == "zoom"
                                                                               else "PAN"}))
        if blender.get(mk) != what:
            out.append(("view3d.zoom" if what == "zoom" else "view3d.move", "MIDDLEMOUSE", "PRESS", dict(mods), {}))
    out.append(("fresing.view_whole", "MIDDLEMOUSE", "DOUBLE_CLICK", {}, {}))
    out.append(("fresing.view_home", "HOME", "PRESS", {}, {}))
    return out


# ---------------------------------------------------------------------------
# view keys (a laptop without a numpad: the number row, outside Full access)
# ---------------------------------------------------------------------------

VIEW_KEYS = {
    # key on the number row: (sign vector, Ctrl: the opposite)
    "ONE": (0, -1, 0),       # Front (Ctrl: Back)
    "THREE": (1, 0, 0),      # Right (Ctrl: Left)
    "SEVEN": (0, 0, 1),      # Top (Ctrl: Bottom)
    "ZERO": HOME,            # the home view (front-right, above)
}
