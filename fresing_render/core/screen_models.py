"""Ready-made screens made by the app's code (task 0579e; study 0579 §5, picks 8 and 9) – no Blender.

A ready-made screen is worked out from the user's choices alone – what (one monitor, a control desk, a video wall),
the style of monitor (``screens.KINDS``: HMI touch panel, desktop monitor, wall TV, pendant / tablet, status
display), its diagonal (inches), its shape (16:9 …) and how it stands (on its stand, or flat on a face / a wall).
``make`` gives the triangles (``Model``) and, for every lit picture, where it lies (``ScreenFace``); the app turns
those into one object whose screens are ordinary screen items. Every millimetre of a frame comes from
``screens.Monitor`` (a 7" HMI keeps its sturdy 17 mm frame, a 55" TV its thin 13 mm one) – nothing is scaled.

Model coordinates, metres: x to the right, z up, the picture looks along -y (towards a viewer standing at -y).
* On its stand (``STAND``): the origin is under the stand, on the surface it stands on (z = 0).
* Flat (``FLAT``): the origin is the middle of the back, which lies on the face or wall (y = 0); the body is in
  front of it (y < 0).

The triangles come grouped by face (``Model.starts``, as a CAD part's ``fr_face_starts``); every lit picture is a face
of its own (``ScreenFace.face``), so a screen item names its face as on any part.
Invented shapes only – no maker's monitor, panel or pendant.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import screens as S
from . import units

# what is made
MONITOR, DESK, WALL = "MONITOR", "DESK", "WALL"
WHATS: tuple[str, ...] = (MONITOR, DESK, WALL)
WHAT_TITLES = {MONITOR: "Monitor", DESK: "Control desk", WALL: "Video wall"}
STAND, FLAT = "STAND", "FLAT"
MOUNT_TITLES = {STAND: "On its stand", FLAT: "Flat on a face or wall"}
# the way a style is usually mounted (where a click does not say: a horizontal surface means its stand)
DEFAULT_MOUNT = {S.HMI: FLAT, S.DESKTOP: STAND, S.TV: FLAT, S.PENDANT: STAND, S.STATUS: FLAT}

# material slots of the made mesh (the app gives each its look)
BODY, STAND_METAL, WINDOW, RED, YELLOW, KEYS, DESK_TOP = range(7)
SLOTS = ("body", "stand", "window", "red", "yellow", "keys", "desk")

MAKER_VERSION = 1          # raise when a shape changes: a project's ready-made screens are made again when it opens

# limits of the typed diagonal (inches): a 3.5" status display … a 110" wall TV
DIAG_MIN, DIAG_MAX = 3.5, 110.0
DESK_MONITORS = (2, 3)
WALL_MAX = 6               # up to 6 x 6 screens
WALL_BEZEL = 0.00175       # m per side of a video-wall screen: thin seams of 3.5 mm (narrow-bezel panels)
WALL_FRAME = 0.006         # m: the wall's outer frame
WALL_DEPTH = 0.075
DESK_HMI_IN = 15.6         # the HMI in the control desk's sloped face


# ------------------------------------------------------------------------------------------------- what comes out
@dataclass
class ScreenFace:
    """A lit picture: its face, the middle of the picture on that face, the face's outward normal, the picture's
    up, and the picture's width and height (m) – in model coordinates."""

    face: int
    centre: tuple
    normal: tuple
    up: tuple
    w: float
    h: float
    style: str


@dataclass
class Model:
    v: np.ndarray                 # (V, 3) float64
    t: np.ndarray                 # (T, 3) int – triangles grouped by face
    slot: np.ndarray              # (T,) int – material slot per triangle
    smooth: np.ndarray            # (T,) bool
    starts: np.ndarray            # (F + 1,) first triangle of every face, then T
    screens: list[ScreenFace] = field(default_factory=list)

    def box(self) -> tuple[np.ndarray, np.ndarray]:
        return self.v.min(axis=0), self.v.max(axis=0)


class _Builder:
    def __init__(self):
        self.v: list = []
        self.t: list = []
        self.face: list = []
        self.slot: list = []
        self.smooth: list = []
        self.n = 0
        self.faces = 0

    def new_face(self) -> int:
        self.faces += 1
        return self.faces - 1

    def add(self, pts, tris, face: int, slot: int, smooth: bool = False) -> None:
        pts = np.asarray(pts, dtype=np.float64).reshape(-1, 3)
        tris = np.asarray(tris, dtype=np.int64).reshape(-1, 3)
        if not len(tris):
            return
        self.v.append(pts)
        self.t.append(tris + self.n)
        self.n += len(pts)
        k = len(tris)
        self.face.append(np.full(k, face))
        self.slot.append(np.full(k, slot))
        self.smooth.append(np.full(k, smooth))

    def merge(self, other: "_Builder", M: np.ndarray) -> None:
        """Another builder's triangles moved by the 4 x 4 matrix ``M`` (a proper turn: windings stay), its faces
        numbered after this one's."""
        base = self.faces
        start = 0
        for pts, tris, fc, sl, sm in zip(other.v, other.t, other.face, other.slot, other.smooth):
            self.v.append(pts @ M[:3, :3].T + M[:3, 3])
            self.t.append(tris - start + self.n)
            start += len(pts)
            self.n += len(pts)
            self.face.append(fc + base)
            self.slot.append(sl)
            self.smooth.append(sm)
        self.faces += other.faces

    def model(self, screens: list[ScreenFace]) -> Model:
        v = np.concatenate(self.v) if self.v else np.zeros((0, 3))
        t = np.concatenate(self.t) if self.t else np.zeros((0, 3), np.int64)
        face = np.concatenate(self.face) if self.face else np.zeros(0, np.int64)
        slot = np.concatenate(self.slot) if self.slot else np.zeros(0, np.int64)
        smooth = np.concatenate(self.smooth) if self.smooth else np.zeros(0, bool)
        order = np.argsort(face, kind="stable")
        t, face, slot, smooth = t[order], face[order], slot[order], smooth[order]
        counts = np.bincount(face, minlength=self.faces)
        starts = np.concatenate([[0], np.cumsum(counts)]).astype(np.int64)
        return Model(v, t.astype(np.int64), slot.astype(np.int64), smooth.astype(bool), starts, screens)


# ------------------------------------------------------------------------------------------------------- outlines
def rrect(w: float, h: float, r: float, cx: float = 0.0, cz: float = 0.0, n: int = 6) -> np.ndarray:
    """A rounded rectangle (x, z), counter-clockwise seen from the front (-y), 4 x (n + 1) points: the same
    structure for any size, so two of them can be joined point to point."""
    r = max(1e-5, min(r, w / 2 - 1e-6, h / 2 - 1e-6))
    hw, hh = w / 2 - r, h / 2 - r
    pts = []
    for k, (ox, oz) in enumerate(((hw, -hh), (hw, hh), (-hw, hh), (-hw, -hh))):
        a0 = -math.pi / 2 + k * math.pi / 2
        for i in range(n + 1):
            a = a0 + (math.pi / 2) * i / n
            pts.append((cx + ox + r * math.cos(a), cz + oz + r * math.sin(a)))
    return np.array(pts)


def _ring(xz: np.ndarray, y: float) -> np.ndarray:
    return np.column_stack([xz[:, 0], np.full(len(xz), y), xz[:, 1]])


def _band(b: _Builder, a: np.ndarray, c: np.ndarray, face: int, slot: int, smooth: bool = True) -> None:
    """The side between two rings (``a`` in front of ``c``), facing out of a counter-clockwise outline."""
    n = len(a)
    i = np.arange(n)
    j = (i + 1) % n
    tris = np.concatenate([np.column_stack([i, n + i, n + j]), np.column_stack([i, n + j, j])])
    b.add(np.concatenate([a, c]), tris, face, slot, smooth)


def _cap(b: _Builder, ring: np.ndarray, face: int, slot: int, front: bool) -> None:
    """A flat cap over a convex ring: facing -y (``front``) or +y."""
    n = len(ring)
    pts = np.concatenate([ring, ring.mean(axis=0, keepdims=True)])
    i = np.arange(n)
    j = (i + 1) % n
    tris = np.column_stack([np.full(n, n), i, j]) if front else np.column_stack([np.full(n, n), j, i])
    b.add(pts, tris, face, slot)


def _between(b: _Builder, outer: np.ndarray, inner: np.ndarray, face: int, slot: int) -> None:
    """A flat front ring between two outlines of the same structure (facing -y)."""
    n = len(outer)
    i = np.arange(n)
    j = (i + 1) % n
    tris = np.concatenate([np.column_stack([i, j, n + j]), np.column_stack([i, n + j, n + i])])
    b.add(np.concatenate([outer, inner]), tris, face, slot)


def slab(b: _Builder, w: float, h: float, r: float, y0: float, y1: float, *, cx: float = 0.0, cz: float = 0.0,
         chamfer: float = 0.0, back_chamfer: float | None = None, slot: int = BODY,
         window=None, recess: float = 0.0, window_face: int | None = None, n: int = 6,
         open_window: bool = False) -> None:
    """A rounded slab (x, z outline) from ``y0`` (its front) back to ``y1``, with chamfered edges; ``window`` =
    (w, h, cx, cz) of a lit picture let into the front ``recess`` deep (its face ``window_face``); ``open_window``:
    the hole stays open (a frame round a picture that lies behind it)."""
    c0 = min(chamfer, (y1 - y0) / 3, w / 4, h / 4)
    c1 = c0 if back_chamfer is None else min(back_chamfer, (y1 - y0) / 3, w / 4, h / 4)
    full = rrect(w, h, r, cx, cz, n)
    front = rrect(w - 2 * c0, h - 2 * c0, r - c0, cx, cz, n) if c0 > 0 else full
    back = rrect(w - 2 * c1, h - 2 * c1, r - c1, cx, cz, n) if c1 > 0 else full
    side = b.new_face()
    if c0 > 0:
        _band(b, _ring(front, y0), _ring(full, y0 + c0), side, slot)
    _band(b, _ring(full, y0 + c0), _ring(full, y1 - c1), side, slot)
    if c1 > 0:
        _band(b, _ring(full, y1 - c1), _ring(back, y1), side, slot)
    _cap(b, _ring(back, y1), b.new_face(), slot, front=False)
    if window is None:
        _cap(b, _ring(front, y0), b.new_face(), slot, front=True)
        return
    ww, wh, wx, wz = window
    hole = rrect(ww, wh, 0.0005, wx, wz, n)
    _between(b, _ring(front, y0), _ring(hole, y0), b.new_face(), slot)
    if open_window:
        _band(b, _ring(hole, y1), _ring(hole, y0), b.new_face(), slot, smooth=False)
        return
    if recess > 0:
        _band(b, _ring(hole, y0 + recess), _ring(hole, y0), b.new_face(), slot, smooth=False)
    _cap(b, _ring(hole, y0 + recess), window_face if window_face is not None else b.new_face(), WINDOW, front=True)


def _rect_window(b: _Builder, face: int, w: float, h: float, cx: float, cz: float, y: float) -> None:
    """A plain rectangle facing -y (a lit picture's face over seams)."""
    pts = [(cx - w / 2, y, cz - h / 2), (cx + w / 2, y, cz - h / 2), (cx + w / 2, y, cz + h / 2),
           (cx - w / 2, y, cz + h / 2)]
    b.add(pts, [(0, 1, 2), (0, 2, 3)], face, WINDOW)


def box(b: _Builder, lo, hi, slot: int, chamfer: float = 0.0, r: float = 0.0) -> None:
    """A box from ``lo`` to ``hi`` (its x-z outline rounded by ``r``)."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    w, h = hi[0] - lo[0], hi[2] - lo[2]
    slab(b, w, h, max(r, 1e-4), lo[1], hi[1], cx=(lo[0] + hi[0]) / 2, cz=(lo[2] + hi[2]) / 2, chamfer=chamfer,
         slot=slot, n=2 if r <= 1e-4 else 6)


def lying(b: _Builder, w: float, d: float, r: float, z0: float, z1: float, cx: float = 0.0, cy: float = 0.0,
          chamfer: float = 0.0, slot: int = STAND_METAL) -> None:
    """A rounded plate lying flat (x, y outline) from height ``z0`` up to ``z1`` – a stand's foot."""
    sub = _Builder()
    slab(sub, w, d, r, -z1, -z0, cx=cx, cz=cy, chamfer=chamfer, back_chamfer=chamfer * 0.3, slot=slot)
    b.merge(sub, _rot_x(-math.pi / 2))


def disc(b: _Builder, radius: float, y0: float, y1: float, cx: float, cz: float, slot: int,
         chamfer: float = 0.0) -> None:
    """A round knob facing -y."""
    slab(b, 2 * radius, 2 * radius, radius, y0, y1, cx=cx, cz=cz, chamfer=chamfer, back_chamfer=0.0, slot=slot)


def _rot_x(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    M = np.eye(4)
    M[1:3, 1:3] = [[c, -s], [s, c]]
    return M


def _rot_y(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    M = np.eye(4)
    M[0, 0], M[0, 2], M[2, 0], M[2, 2] = c, s, -s, c
    return M


def _move(x: float, y: float, z: float) -> np.ndarray:
    M = np.eye(4)
    M[:3, 3] = (x, y, z)
    return M


# ------------------------------------------------------------------------------------------------------ the monitor
RADIUS_MM = {S.DESKTOP: 3.0, S.HMI: 4.0, S.TV: 2.0, S.PENDANT: 16.0, S.STATUS: 3.0}
RECESS_MM = {S.DESKTOP: 0.8, S.HMI: 1.6, S.TV: 0.6, S.PENDANT: 1.4, S.STATUS: 1.2}
CHAMFER_MM = {S.DESKTOP: 1.2, S.HMI: 1.5, S.TV: 0.8, S.PENDANT: 4.0, S.STATUS: 1.2}
PENDANT_GRIP = 0.048       # m: the pendant's wider right-hand frame with the emergency stop
TILT_DEG = {S.DESKTOP: 4.0, S.HMI: 12.0, S.TV: 0.0, S.PENDANT: 22.0, S.STATUS: 8.0}


def _aspect(aspect) -> tuple[int, int]:
    return S.ASPECTS[aspect] if isinstance(aspect, str) else tuple(aspect)


def monitor_body(style: str, diagonal_in: float, aspect="16:9", turns: int = 0) -> tuple[_Builder, ScreenFace, dict]:
    """The screen's body alone, flat: its back on y = 0, the middle of its back at x = z = 0 (``turns`` x 90° about
    the normal – a portrait screen; the picture's up stays +z). Returns (builder, the lit picture, sizes)."""
    m = S.Monitor(diagonal_in=float(diagonal_in), aspect=_aspect(aspect), kind=style)
    aw, ah = m.active
    bz, chin, depth = m.bezel, m.chin, m.depth
    grip = PENDANT_GRIP if style == S.PENDANT else 0.0
    ow, oh = aw + 2 * bz + grip, ah + bz + chin
    # the picture's middle against the outline's middle (the chin below, the grip on the right)
    wx, wz = -grip / 2, (chin - bz) / 2
    r = RADIUS_MM[style] / 1000
    ch = CHAMFER_MM[style] / 1000
    rec = RECESS_MM[style] / 1000
    b = _Builder()
    pic = b.new_face()
    if style in (S.DESKTOP, S.TV):                      # a thin panel and a housing behind it
        panel = max(0.008, 0.32 * depth)
        slab(b, ow, oh, r, -depth, -depth + panel, chamfer=ch, back_chamfer=ch * 0.6, window=(aw, ah, wx, wz),
             recess=rec, window_face=pic)
        hw, hh = ow * 0.64, oh * 0.62
        slab(b, hw, hh, min(0.04, hh / 3), -depth + panel, 0.0, cz=-oh * 0.04, chamfer=min(0.012, (depth - panel) / 3),
             back_chamfer=min(0.008, (depth - panel) / 3))
    elif style == S.HMI:                                # a front plate and a box behind (made for a cut-out)
        plate = 0.006
        slab(b, ow, oh, r, -depth, -depth + plate, chamfer=ch, back_chamfer=0.0005, window=(aw, ah, wx, wz),
             recess=rec, window_face=pic)
        inset = min(0.012, bz * 0.7)
        slab(b, ow - 2 * inset, oh - 2 * inset, r, -depth + plate, 0.0, chamfer=0.0015, back_chamfer=0.002)
    elif style == S.PENDANT:                            # one grip frame, a hump behind for the hand
        slab(b, ow, oh, r, -depth * 0.62, 0.0 - depth * 0.0, chamfer=ch, back_chamfer=ch,
             window=(aw, ah, wx, wz), recess=rec, window_face=pic)
        # the emergency stop on the grip: a yellow collar and a red mushroom (invented shape)
        ex, ez = aw / 2 + bz / 2, oh / 2 - 0.036
        y_front = -depth * 0.62
        disc(b, 0.019, y_front - 0.004, y_front + 0.001, ex, ez, YELLOW, chamfer=0.0015)
        disc(b, 0.0085, y_front - 0.011, y_front - 0.004, ex, ez, RED, chamfer=0.0005)
        disc(b, 0.015, y_front - 0.024, y_front - 0.011, ex, ez, RED, chamfer=0.006)
        # three keys under it
        for k in range(3):
            disc(b, 0.0065, y_front - 0.0025, y_front + 0.001, ex, ez - 0.042 - k * 0.022, KEYS, chamfer=0.0012)
    else:                                               # STATUS: one small box
        slab(b, ow, oh, r, -depth, 0.0, chamfer=ch, back_chamfer=ch * 0.5, window=(aw, ah, wx, wz), recess=rec,
             window_face=pic)
    y_pic = -depth + rec if style != S.PENDANT else -depth * 0.62 + rec
    face = ScreenFace(pic, (wx, y_pic, wz), (0.0, -1.0, 0.0), (0.0, 0.0, 1.0), aw, ah, style)
    sizes = dict(outer=(ow, oh), depth=depth, bezel=bz, chin=chin)
    turns %= 4
    if turns:
        R = _rot_y(-turns * math.pi / 2)            # about the normal (-y): seen from the front, counter-clockwise
        out = _Builder()
        out.merge(b, R)
        c = R[:3, :3] @ np.asarray(face.centre)
        w, h = (ah, aw) if turns % 2 else (aw, ah)
        face = ScreenFace(face.face, tuple(c), face.normal, face.up, w, h, style)
        sizes["outer"] = (oh, ow) if turns % 2 else (ow, oh)
        b = out
    return b, face, sizes


def _stand(b: _Builder, style: str, diagonal_in: float, outer, depth: float) -> tuple[np.ndarray, float]:
    """The stand of a monitor on a surface; returns (where its body goes: a 4 x 4 matrix for the flat body, the
    stand's own height)."""
    ow, oh = outer
    k = max(0.55, min(1.9, (diagonal_in / 24.0) ** 0.7))
    tilt = math.radians(TILT_DEG.get(style, 0.0))
    if style == S.TV:
        lift = 0.07 * k
        fw, fd = 0.36 * k, 0.24 * k
        neck_w, neck_t = 0.10 * k, 0.026 * k
    elif style == S.PENDANT:
        lift = 0.0
        fw, fd = 0.0, 0.0
        neck_w, neck_t = 0.0, 0.0
    elif style == S.STATUS:
        lift = 0.04
        fw, fd = 0.09, 0.07
        neck_w, neck_t = 0.03, 0.012
    else:                                                # desktop, HMI
        lift = 0.085 * k
        fw, fd = 0.25 * k, 0.19 * k
        neck_w, neck_t = 0.07 * k, 0.024 * k
    if style == S.PENDANT:                               # lying back on a wedge, its bottom edge on the surface
        lean = math.radians(68.0)
        L = oh * 0.62
        yb, zb = L * math.sin(lean), L * math.cos(lean)
        _prism_x(b, [(0.004, 0.0), (yb, 0.0), (yb, zb)], -ow * 0.3, ow * 0.3, STAND_METAL)
        M = _rot_x(-lean) @ _move(0.0, 0.0, oh / 2)
        return M, zb
    plate = 0.012 if style != S.STATUS else 0.006
    lying(b, fw, fd, min(fw, fd) * 0.22, 0.0, plate, cy=0.0, chamfer=min(0.003, plate / 3))
    neck_top = lift + oh * 0.5
    ny = fd * 0.5 - neck_t - 0.01 * k                    # the neck stands towards the foot's back
    box(b, (-neck_w / 2, ny, plate), (neck_w / 2, ny + neck_t, neck_top), STAND_METAL, chamfer=0.0015,
        r=min(neck_w, neck_t) * 0.3)
    # the body hangs on the neck's front at its middle, tilted back about that point
    M = _move(0.0, ny, neck_top) @ _rot_x(-tilt)
    return M, neck_top + oh * 0.5


def monitor(style: str, diagonal_in: float, aspect="16:9", mount: str = STAND, turns: int = 0) -> Model:
    """One monitor of this style and size, on its stand or flat (see the module's coordinates)."""
    body, face, sizes = monitor_body(style, diagonal_in, aspect, turns)
    b = _Builder()
    if mount == FLAT:
        b.merge(body, np.eye(4))
        return b.model([face])
    stand = _Builder()
    M, _h = _stand(stand, style, diagonal_in, sizes["outer"], sizes["depth"])
    b.merge(body, M)                                 # the body first: its faces keep their numbers
    b.merge(stand, np.eye(4))
    return b.model([_moved(face, M)])


def _moved(face: ScreenFace, M: np.ndarray, face_offset: int = 0) -> ScreenFace:
    R = M[:3, :3]
    c = R @ np.asarray(face.centre) + M[:3, 3]
    return ScreenFace(face.face + face_offset, tuple(c), tuple(R @ np.asarray(face.normal)),
                      tuple(R @ np.asarray(face.up)), face.w, face.h, face.style)


# --------------------------------------------------------------------------------------------------- the control desk
DESK_H, DESK_SHELF, DESK_FRONT, DESK_BACK = 0.74, 0.90, -0.46, 0.42
DESK_SLOPE_END = -0.06


def _prism_x(b: _Builder, profile, x0: float, x1: float, slot: int) -> None:
    """A prism of a (y, z) outline (counter-clockwise seen from +x) from x0 to x1: flat shaded."""
    p = np.asarray(profile, float)
    n = len(p)
    side_face = b.new_face()
    for i in range(n):
        a, c = p[i], p[(i + 1) % n]
        pts = [(x0, a[0], a[1]), (x0, c[0], c[1]), (x1, c[0], c[1]), (x1, a[0], a[1])]
        b.add(pts, [(0, 1, 2), (0, 2, 3)], side_face, slot)
    tris = _ear_clip(p)
    left = [(x0, y, z) for y, z in p]
    right = [(x1, y, z) for y, z in p]
    b.add(left, [(a, c, d) for a, d, c in tris], b.new_face(), slot)
    b.add(right, tris, b.new_face(), slot)


def _ear_clip(p: np.ndarray) -> list[tuple[int, int, int]]:
    """Triangles of a simple polygon (counter-clockwise)."""
    idx = list(range(len(p)))
    out = []

    def cross(o, a, c):
        return (a[0] - o[0]) * (c[1] - o[1]) - (a[1] - o[1]) * (c[0] - o[0])

    guard = 0
    while len(idx) > 3 and guard < 1000:
        guard += 1
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, c, d = p[i0], p[i1], p[i2]
            if cross(a, c, d) <= 1e-12:
                continue
            if any(cross(a, c, p[j]) > 0 and cross(c, d, p[j]) > 0 and cross(d, a, p[j]) > 0
                   for j in idx if j not in (i0, i1, i2)):
                continue
            out.append((i0, i1, i2))
            idx.pop(k)
            break
    out.append(tuple(idx))
    return out


def desk(monitors: int = 2, diagonal_in: float = 24.0, aspect="16:9") -> Model:
    """A control desk (the study's desk): a sloped console face with a 15.6" HMI let into it and ``monitors`` (2 or
    3) desktop monitors on stands on its shelf. Its origin is the floor under the middle of its front edge's line;
    the operator sits at -y."""
    monitors = max(DESK_MONITORS[0], min(DESK_MONITORS[-1], int(monitors)))
    mon = S.Monitor(diagonal_in=float(diagonal_in), aspect=_aspect(aspect), kind=S.DESKTOP)
    gap = 0.04
    row = monitors * mon.outer[0] + (monitors - 1) * gap
    width = max(1.2, row + 0.30)
    b = _Builder()
    shots: list[ScreenFace] = []
    # the HMI first (picture 0), then the monitors (pictures 1 …): their faces must come first in the model
    slope = math.atan2(DESK_SHELF - DESK_H, DESK_SLOPE_END - DESK_FRONT)
    hmi, hface, hs = monitor_body(S.HMI, DESK_HMI_IN, "16:9")
    mid_y = (DESK_FRONT + DESK_SLOPE_END) / 2
    mid_z = (DESK_H + DESK_SHELF) / 2
    # the HMI's back on the sloped face: its -y along the face's outward normal, its +z up the slope
    M_h = _move(0.0, mid_y, mid_z) @ _rot_x(slope - math.pi / 2)
    pieces = [(hmi, M_h, hface)]
    x = -row / 2 + mon.outer[0] / 2
    for _k in range(monitors):
        sb = _Builder()
        mb, mface, ms = monitor_body(S.DESKTOP, diagonal_in, aspect)
        M_s, _ = _stand(sb, S.DESKTOP, diagonal_in, ms["outer"], ms["depth"])
        whole = _Builder()
        whole.merge(mb, M_s)                         # the body first: its picture is face 0 of this piece
        whole.merge(sb, np.eye(4))
        M = _move(x, 0.16, DESK_SHELF)
        pieces.append((whole, M, _moved(mface, M_s)))
        x += mon.outer[0] + gap
    for piece, M, face in pieces:
        base = b.faces
        b.merge(piece, M)
        f = _moved(face, M, base)
        shots.append(f)
    # the desk itself
    prof = [(DESK_BACK, 0.0), (DESK_BACK, DESK_SHELF), (DESK_SLOPE_END, DESK_SHELF), (DESK_FRONT, DESK_H),
            (DESK_FRONT, DESK_H - 0.05), (-0.12, DESK_H - 0.05), (-0.12, 0.08), (-0.09, 0.0)]
    # counter-clockwise seen from +x in (y, z): y to the left there, so reverse if needed
    pr = np.asarray(prof)
    area = 0.5 * np.sum(pr[:, 0] * np.roll(pr[:, 1], -1) - np.roll(pr[:, 0], -1) * pr[:, 1])
    if area < 0:
        prof = prof[::-1]
    _prism_x(b, prof, -width / 2, width / 2, DESK_TOP)
    return b.model(shots)


# ------------------------------------------------------------------------------------------------------ the video wall
def wall_sizes(cols: int, rows: int, diagonal_in: float, aspect="16:9") -> dict:
    """The wall's numbers: one screen's picture (w, h), the seam, the whole picture, the outline."""
    w, h = S.Monitor(diagonal_in=float(diagonal_in), aspect=_aspect(aspect), kind=S.TV).active
    seam = 2 * WALL_BEZEL
    pw, ph = cols * w + (cols - 1) * seam, rows * h + (rows - 1) * seam
    return dict(tile=(w, h), seam=seam, picture=(pw, ph), outer=(pw + 2 * WALL_FRAME, ph + 2 * WALL_FRAME))


def wall(cols: int = 3, rows: int = 3, diagonal_in: float = 55.0, aspect="16:9", one_picture: bool = True,
         mount: str = FLAT) -> Model:
    """A video wall of ``cols`` x ``rows`` wall TVs with thin seams. ``one_picture``: one lit picture over the
    whole wall (the seams drawn over it), else one per screen. Flat: its back on the wall at y = 0, the middle of
    its back at x = z = 0; on its stand: two feet on the floor."""
    cols = max(1, min(WALL_MAX, int(cols)))
    rows = max(1, min(WALL_MAX, int(rows)))
    z = wall_sizes(cols, rows, diagonal_in, aspect)
    (w, h), seam, (pw, ph), (ow, oh) = z["tile"], z["seam"], z["picture"], z["outer"]
    depth = WALL_DEPTH
    rec = 0.0006
    b = _Builder()
    n = 1 if one_picture else cols * rows
    pics = [b.new_face() for _ in range(n)]
    shots = []
    y_pic = -depth + rec
    if one_picture:
        _rect_window(b, pics[0], pw, ph, 0.0, 0.0, y_pic)
        shots.append(ScreenFace(pics[0], (0.0, y_pic, 0.0), (0.0, -1.0, 0.0), (0.0, 0.0, 1.0), pw, ph, S.TV))
        # the seams in front of the picture (the screen's own quad lies 0.2 mm out; these 0.5 mm)
        ys = y_pic - 0.0005
        seam_face = b.new_face()
        for i in range(1, cols):
            x = -pw / 2 + i * w + (i - 0.5) * seam
            _strip(b, seam_face, x - seam / 2, -ph / 2, x + seam / 2, ph / 2, ys)
        for j in range(1, rows):
            zz = -ph / 2 + j * h + (j - 0.5) * seam
            _strip(b, seam_face, -pw / 2, zz - seam / 2, pw / 2, zz + seam / 2, ys)
    # one slab per screen (its frame ring = half a seam), the outer frame round them
    k = 0
    for j in range(rows):
        for i in range(cols):
            cx = -pw / 2 + w / 2 + i * (w + seam)
            cz = ph / 2 - h / 2 - j * (h + seam)
            tw, th = w + seam - 0.0003, h + seam - 0.0003
            if one_picture:                         # behind the one picture (its face lies in front of them)
                slab(b, tw, th, 0.0006, y_pic + 0.0008, -depth + 0.03, cx=cx, cz=cz, chamfer=0.0002,
                     back_chamfer=0.0)
            else:
                slab(b, tw, th, 0.0006, -depth, -depth + 0.03, cx=cx, cz=cz, chamfer=0.0002, back_chamfer=0.0,
                     window=(w, h, cx, cz), recess=rec, window_face=pics[k])
                shots.append(ScreenFace(pics[k], (cx, y_pic, cz), (0.0, -1.0, 0.0), (0.0, 0.0, 1.0), w, h, S.TV))
            k += 1
    # the frame round the wall and the box behind
    slab(b, ow, oh, 0.002, -depth - 0.002, -depth + 0.03, chamfer=0.0008, back_chamfer=0.0,
         window=(pw + 0.0004, ph + 0.0004, 0.0, 0.0), open_window=True)
    slab(b, ow - 0.06, oh - 0.06, 0.01, -depth + 0.03, 0.0, chamfer=0.004, back_chamfer=0.004, slot=STAND_METAL)
    if mount == STAND:
        lift = 0.45
        out = _Builder()
        out.merge(b, _move(0.0, 0.0, lift + oh / 2))
        for sx in (-1, 1):
            x = sx * min(ow / 2 - 0.15, ow * 0.35)
            lying(out, 0.12, 0.7, 0.02, 0.0, 0.03, cx=x, cy=-0.1)
            box(out, (x - 0.03, 0.0, 0.03), (x + 0.03, 0.06, lift + oh * 0.7), STAND_METAL, chamfer=0.002)
        M = _move(0.0, 0.0, lift + oh / 2)
        shots = [_moved(s, M) for s in shots]
        return out.model(shots)
    return b.model(shots)


def _strip(b: _Builder, face: int, x0: float, z0: float, x1: float, z1: float, y: float) -> None:
    pts = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
    b.add(pts, [(0, 1, 2), (0, 2, 3)], face, KEYS)


# ---------------------------------------------------------------------------------------------------------- choices
@dataclass
class Choices:
    """Everything a ready-made screen is made from (what a project stores)."""

    what: str = MONITOR
    style: str = S.DESKTOP
    diagonal_in: float = 24.0
    aspect: str = "16:9"
    mount: str = STAND
    turns: int = 0
    monitors: int = 2          # control desk
    cols: int = 3              # video wall
    rows: int = 3
    one_picture: bool = True

    def key(self) -> str:
        """The choices as text, with the maker's version: a mesh made for other text is made again."""
        return (f"v{MAKER_VERSION}|{self.what}|{self.style}|{self.diagonal_in:.4f}|{self.aspect}|{self.mount}|"
                f"{self.turns % 4}|{self.monitors}|{self.cols}|{self.rows}|{int(self.one_picture)}")


def make(c: Choices) -> Model:
    """The ready-made screen these choices describe."""
    d = max(DIAG_MIN, min(DIAG_MAX, float(c.diagonal_in)))
    if c.what == DESK:
        return desk(c.monitors, d, c.aspect)
    if c.what == WALL:
        return wall(c.cols, c.rows, d, c.aspect, c.one_picture, c.mount)
    return monitor(c.style, d, c.aspect, c.mount, c.turns)


def title(c: Choices) -> str:
    """"Desktop monitor 24″ · 610 mm", "Control desk, 3 monitors", "Video wall 3 × 3 of 55″ · 1397 mm"."""
    if c.what == DESK:
        return f"Control desk, {c.monitors} monitors {S.size_text(c.diagonal_in)} + HMI {S.size_text(DESK_HMI_IN)}"
    if c.what == WALL:
        return f"Video wall {c.cols} × {c.rows} of {S.size_text(c.diagonal_in)}"
    return f"{S.KIND_TITLES[c.style]} {S.size_text(c.diagonal_in)}"


def short_name(c: Choices) -> str:
    """The object's name: "Desktop monitor 24″"."""
    inch = f"{c.diagonal_in:.1f}".rstrip("0").rstrip(".")
    if c.what == DESK:
        return "Control desk"
    if c.what == WALL:
        return f"Video wall {c.cols}×{c.rows}"
    return f"{S.KIND_TITLES[c.style]} {inch}″"


def read_size(text: str) -> float:
    """The diagonal in inches from what the user typed: a bare number is inches ("24", "15,6"); with a unit it is read
    as that unit ("610 mm", "24 in", "24″", "2 ft"); the shown text typed back ("24″ · 610 mm") reads its inches.
    ValueError with the reason."""
    t = (text or "").strip()
    if "·" in t:
        t = t.split("·")[0].strip()
    t = t.replace("″", " in").replace('"', " in")
    try:
        return float(t.replace(",", "."))
    except ValueError:
        pass
    try:
        return round(units.read(t, "size") / S.INCH, 6)
    except Exception as exc:  # noqa: BLE001 - units' ReadError and friends
        raise ValueError(str(exc)) from exc


def glass_of(style: str) -> str:
    return S.GLASS_BY_KIND.get(style, S.FACE_GLASS)
