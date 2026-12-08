"""Task 0579 prototype core (no Blender): a video on a screen.

Four pieces a build would put in ``core/screens.py``:

* ``Monitor`` – a screen made by code from its diagonal and aspect ratio; every part keeps its real millimetres
  (bezel, depth, buttons), so a 7" panel and a 55" wall screen both look right. A uniformly scaled model cannot.
* ``GLASS`` – the glass types as plain numbers for a Principled BSDF (+ an optional cover pane in front).
* ``plan_keys`` – the user's events ("play from 0:12 at 2.0 s", "pause at 5 s", "go on at 7 s", "off", "standby")
  -> keys on the Image Texture's ``image_user.frame_offset`` (LINEAR / CONSTANT, no driver, no Python at playback)
  and keys of the screen's state (0 off, 1 standby, 2 video) read by an Attribute node. Frames map by time, so a
  30 / 60 fps video in a 25 fps film plays at its own speed.
* ``Rect`` / ``fit_in`` / ``drag_corner`` – the screen as a rectangle on a CAD face (face-plane coordinates, metres):
  fit / fill / stretch of the video, an aspect ratio, a corner dragged with the aspect kept or free, snapping to
  the face's edges, never outside the face (a face that is not a rectangle: the largest rectangle that fits).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

INCH = 0.0254
ASPECTS = {"16:9": (16, 9), "16:10": (16, 10), "4:3": (4, 3), "21:9": (21, 9), "5:4": (5, 4), "9:16": (9, 16)}


# ---------------------------------------------------------------------------------------------------------------- size
@dataclass
class Monitor:
    """A screen body made by code. All lengths in metres."""
    diagonal_in: float = 24.0
    aspect: tuple = (16, 9)
    kind: str = "desktop"   # desktop | hmi | tv | pendant | status

    @property
    def active(self):
        w, h = self.aspect
        d = self.diagonal_in * INCH
        k = d / math.hypot(w, h)
        return w * k, h * k

    @property
    def bezel(self):
        """Bezel width: a fixed part plus a little per inch – a 7" HMI keeps a sturdy frame, a 55" TV a thin one."""
        d = self.diagonal_in
        if self.kind == "hmi":
            return (14.0 + 0.45 * d) / 1000      # 7": 17 mm, 15": 21 mm, 21": 23 mm
        if self.kind == "pendant":
            return (18.0 + 0.5 * d) / 1000       # a handheld grip frame
        if self.kind == "tv":
            return (6.0 + 0.12 * d) / 1000       # 55": 12.6 mm
        if self.kind == "status":
            return (8.0 + 0.5 * d) / 1000
        return (7.0 + 0.25 * d) / 1000           # desktop 24": 13 mm

    @property
    def depth(self):
        d = self.diagonal_in
        return {"hmi": 0.045 + 0.0015 * d, "pendant": 0.055, "tv": 0.03 + 0.0004 * d,
                "status": 0.03}.get(self.kind, 0.02 + 0.0008 * d)

    @property
    def outer(self):
        w, h = self.active
        b = self.bezel
        bottom = b * (1.6 if self.kind == "desktop" else 1.0)  # a desktop monitor's chin
        return w + 2 * b, h + b + bottom

    def describe(self):
        w, h = self.active
        ow, oh = self.outer
        return {"diagonal_in": self.diagonal_in, "diagonal_mm": round(self.diagonal_in * 25.4),
                "active_mm": (round(w * 1000), round(h * 1000)), "outer_mm": (round(ow * 1000), round(oh * 1000)),
                "bezel_mm": round(self.bezel * 1000, 1), "depth_mm": round(self.depth * 1000)}


def scaled_bezel(model: Monitor, diagonal_in: float) -> float:
    """What a uniformly scaled model would give at another size (to show why the app builds by code)."""
    return model.bezel * diagonal_in / model.diagonal_in


# --------------------------------------------------------------------------------------------------------------- glass
@dataclass(frozen=True)
class Glass:
    title: str
    roughness: float          # the panel's top surface
    specular: float           # Principled "Specular IOR Level" (0.5 = plain glass reflection)
    coat: float = 0.0         # an extra clear layer
    coat_roughness: float = 0.0
    tint: float = 1.0         # light let through (coat tint value)
    bump: float = 0.0         # "orange peel" of a plastic film
    cover: bool = False       # a separate cover pane in front (rugged)
    cover_gap_mm: float = 0.0
    note: str = ""


GLASS = {
    "matt": Glass("Matt / anti-glare", 0.38, 0.5, note="office and HMI default: reflections spread to a soft sheen"),
    "glossy": Glass("Normal glass (glossy)", 0.02, 0.5, coat=1.0, coat_roughness=0.0,
                    note="sharp reflections of lamps and windows"),
    "film": Glass("Touch film (plastic)", 0.18, 0.45, bump=0.15, note="a slightly wavy sheen, as resistive panels"),
    "rugged": Glass("Rugged cover glass", 0.02, 0.5, cover=True, cover_gap_mm=4.0,
                    note="thick glass a few mm in front: a double reflection and a little depth"),
    "dark": Glass("Dark-tinted / privacy", 0.05, 0.5, coat=1.0, coat_roughness=0.02, tint=0.45,
                  note="deeper blacks, the picture a little darker, reflections stand out"),
    "bare": Glass("No glass (bare panel)", 0.55, 0.25, note="old-style or e-paper look: almost no reflection"),
}


# ---------------------------------------------------------------------------------------------------- play plan
OFF, STANDBY, VIDEO, PICTURE = 0, 1, 2, 3


@dataclass
class Event:
    at: float                 # film time, seconds from the animation's start
    what: str                 # play | pause | go_on | off | standby | picture
    video_at: float | None = None   # play: where in the video (seconds); None = where it stands
    speed: float = 1.0


@dataclass
class Plan:
    film_fps: float
    video_fps: float
    video_frames: int
    film_frames: int
    first_frame: int = 1      # the film's first frame
    loop: bool = False
    events: list = field(default_factory=list)


def frame_of(t: float, fps: float) -> int:
    """The whole film frame (from 0) a time falls on: halves round up, as JavaScript's Math.round (the page agrees)."""
    return int(math.floor(t * fps + 0.5))


def video_frame_at(plan: Plan, f: int, raw: bool = False) -> tuple[int, int]:
    """(state, 0-based video frame) at film frame f – the rule the keys must reproduce.

    raw: the frame before Blender holds it at the ends (or wraps it, loop) – what the keys are made from."""
    state, vpos, playing, speed, t_at = OFF, 0.0, False, 1.0, None
    # events happen on whole film frames (a step starts on a frame)
    ev = sorted((Event(frame_of(e.at, plan.film_fps) / plan.film_fps, e.what, e.video_at, e.speed) for e in plan.events),
                key=lambda e: e.at)
    t = (f - plan.first_frame) / plan.film_fps
    for e in ev:
        if e.at > t + 1e-9:
            break
        if playing:
            vpos += (e.at - t_at) * speed
        t_at = e.at
        if e.what == "play":
            state, playing, speed = VIDEO, True, e.speed
            if e.video_at is not None:
                vpos = e.video_at
        elif e.what == "pause":
            playing = False
        elif e.what == "go_on":
            state, playing = VIDEO, True
        elif e.what in ("off", "standby", "picture"):
            playing = False
            state = {"off": OFF, "standby": STANDBY, "picture": PICTURE}[e.what]
    if playing:
        vpos += (t - t_at) * speed
    v = int(math.floor(vpos * plan.video_fps + 1e-6))
    if raw:
        return state, v
    if plan.loop:
        v %= plan.video_frames
    else:
        v = max(0, min(plan.video_frames - 1, v))
    return state, v


def plan_keys(plan: Plan):
    """Keys for ``image_user.frame_offset`` (frame_start = first_frame) and for the screen's state.

    Blender shows video frame ``f - frame_start + offset`` (0-based, held at the ends or wrapped with cyclic). Per
    stretch between events the wanted video frame is linear in f, so two keys per stretch – LINEAR on the first,
    CONSTANT on the last – give every whole frame: exactly when the video's frame rate is the film's (and while paused),
    within one video frame otherwise (Blender rounds the keyed int; the exact frame is floored). Returns (offset_keys, state_keys): lists of (frame, value, interpolation).
    """
    bounds = sorted({plan.first_frame, plan.first_frame + plan.film_frames}
                    | {plan.first_frame + frame_of(e.at, plan.film_fps) for e in plan.events})
    bounds = [b for b in bounds if plan.first_frame <= b <= plan.first_frame + plan.film_frames]
    off, st = [], []
    for a, b in zip(bounds, bounds[1:]):
        last = b - 1
        sa, va = video_frame_at(plan, a, raw=True)
        sl, vl = video_frame_at(plan, last, raw=True)
        oa = va - (a - plan.first_frame)
        ol = vl - (last - plan.first_frame)
        if last == a or oa == ol:
            off.append((a, oa, "CONSTANT"))
        else:
            off.append((a, oa, "LINEAR"))
            off.append((last, ol, "CONSTANT"))
        st.append((a, sa, "CONSTANT"))
    # drop keys that repeat the value before them with CONSTANT
    def thin(keys):
        out = []
        for k in keys:
            if out and out[-1][2] == "CONSTANT" and out[-1][1] == k[1] and k[2] == "CONSTANT":
                continue
            out.append(k)
        return out
    return thin(off), thin(st)


def eval_keys(keys, f):
    """Evaluate keys as Blender does at a whole frame (int property: rounded)."""
    if not keys:
        return 0
    if f <= keys[0][0]:
        return keys[0][1]
    for (fa, va, ia), (fb, vb, _ib) in zip(keys, keys[1:]):
        if fa <= f < fb:
            if ia == "CONSTANT":
                return va
            return int(round(va + (vb - va) * (f - fa) / (fb - fa)))
    return keys[-1][1]


def video_uv(screen_aspect: float, video_aspect: float, mode: str):
    """UV rectangle (u0, v0, u1, v1) of the video drawn on a screen of aspect w/h: fit (bars), fill (crop), stretch."""
    if mode == "stretch" or abs(screen_aspect - video_aspect) < 1e-9:
        return (0.0, 0.0, 1.0, 1.0)
    r = video_aspect / screen_aspect
    if mode == "fill":   # crop the video: UVs inside 0..1
        if r > 1:
            m = (1 - 1 / r) / 2
            return (m, 0.0, 1 - m, 1.0)
        m = (1 - r) / 2
        return (0.0, m, 1.0, 1 - m)
    # fit: UVs beyond 0..1 (CLIP extension = black bars)
    if r > 1:
        m = (r - 1) / 2
        return (0.0, -m, 1.0, 1 + m)
    m = (1 / r - 1) / 2
    return (-m, 0.0, 1 + m, 1.0)


# ------------------------------------------------------------------------------------------------ the rectangle
@dataclass
class Rect:
    """A screen on a face, in the face plane's coordinates (x along the face's right, y up), axis-aligned."""
    x0: float
    y0: float
    x1: float
    y1: float

    @property
    def w(self):
        return self.x1 - self.x0

    @property
    def h(self):
        return self.y1 - self.y0

    def corners(self):
        return [(self.x0, self.y0), (self.x1, self.y0), (self.x1, self.y1), (self.x0, self.y1)]


def _inside(pt, poly):
    x, y = pt
    c = False
    n = len(poly)
    for i in range(n):
        (xa, ya), (xb, yb) = poly[i], poly[(i + 1) % n]
        if (ya > y) != (yb > y):
            xx = xa + (y - ya) * (xb - xa) / (yb - ya)
            if xx >= x - 1e-12:
                c = not c
    # on the boundary counts as inside
    for i in range(n):
        if _dist_seg(pt, poly[i], poly[(i + 1) % n]) < 1e-9:
            return True
    return c


def _dist_seg(p, a, b):
    ax, ay = a
    bx, by = b
    px, py = p
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def _cross(a, b, c, d):
    def o(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    d1, d2, d3, d4 = o(c, d, a), o(c, d, b), o(a, b, c), o(a, b, d)
    return (d1 * d2 < -1e-18) and (d3 * d4 < -1e-18)


def rect_in(rect: Rect, poly) -> bool:
    cs = rect.corners()
    if not all(_inside(c, poly) for c in cs):
        return False
    n = len(poly)
    for i in range(4):
        for j in range(n):
            if _cross(cs[i], cs[(i + 1) % 4], poly[j], poly[(j + 1) % n]):
                return False
    # a hole-like notch: a polygon corner strictly inside the rectangle
    for p in poly:
        if rect.x0 + 1e-9 < p[0] < rect.x1 - 1e-9 and rect.y0 + 1e-9 < p[1] < rect.y1 - 1e-9:
            return False
    return True


def _grow(cx, cy, aspect, poly, hi):
    lo = 0.0
    if not rect_in(Rect(cx - 1e-6, cy - 1e-6, cx + 1e-6, cy + 1e-6), poly):
        return 0.0
    for _ in range(40):
        m = (lo + hi) / 2
        w, h = m * aspect, m
        if rect_in(Rect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), poly):
            lo = m
        else:
            hi = m
    return lo


def fit_in(poly, aspect: float | None, margin: float = 0.0, grid: int = 13) -> Rect:
    """The largest axis-aligned rectangle of the aspect (w/h; None = the face's own box) inside the face outline."""
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    bx0, bx1, by0, by1 = min(xs), max(xs), min(ys), max(ys)
    if aspect is None:
        r = Rect(bx0 + margin, by0 + margin, bx1 - margin, by1 - margin)
        if rect_in(r, poly):
            return r
        aspect = (bx1 - bx0) / (by1 - by0)
    hi = max(bx1 - bx0, by1 - by0)
    best = (0.0, (bx0 + bx1) / 2, (by0 + by1) / 2)
    cands = [((bx0 + bx1) / 2, (by0 + by1) / 2)]
    for i in range(grid):
        for j in range(grid):
            cands.append((bx0 + (bx1 - bx0) * (i + 0.5) / grid, by0 + (by1 - by0) * (j + 0.5) / grid))
    for cx, cy in cands:
        s = _grow(cx, cy, aspect, poly, hi)
        if s > best[0] + 1e-12:
            best = (s, cx, cy)
    # refine round the best centre
    s, cx, cy = best
    step = (bx1 - bx0) / grid
    for _ in range(4):
        for dx in (-step, 0, step):
            for dy in (-step, 0, step):
                s2 = _grow(cx + dx, cy + dy, aspect, poly, hi)
                if s2 > s + 1e-12:
                    s, cx, cy = s2, cx + dx, cy + dy
        step /= 2
    h = max(0.0, s - 2 * margin)
    w = h * aspect
    return Rect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)


def snap(pt, poly, tol):
    """Snap a dragged corner to a face corner (first) or to a face edge's line, within tol."""
    for p in poly:
        if math.hypot(pt[0] - p[0], pt[1] - p[1]) <= tol:
            return p, "corner"
    x, y = pt
    best = None
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        if abs(a[0] - b[0]) < 1e-9 and abs(x - a[0]) <= tol and min(a[1], b[1]) - tol <= y <= max(a[1], b[1]) + tol:
            d = abs(x - a[0])
            if best is None or d < best[0]:
                best = (d, (a[0], y))
        if abs(a[1] - b[1]) < 1e-9 and abs(y - a[1]) <= tol and min(a[0], b[0]) - tol <= x <= max(a[0], b[0]) + tol:
            d = abs(y - a[1])
            if best is None or d < best[0]:
                best = (d, (x, a[1]))
    if best:
        return best[1], "edge"
    return pt, None


def drag_corner(rect: Rect, k: int, to, poly, aspect: float | None = None, tol: float = 0.0, min_size=0.01):
    """Move corner k (0 bottom-left, 1 bottom-right, 2 top-right, 3 top-left) to ``to``; the opposite corner stays.

    aspect (w/h) keeps the ratio (the larger of the two pulls wins), None = free. The result never leaves the face:
    it shrinks towards the fixed corner until it fits. Returns (Rect, how) – how = None, 'corner', 'edge', 'clamped'.
    """
    cs = rect.corners()
    q = cs[(k + 2) % 4]
    p, how = snap(to, poly, tol) if tol > 0 else (to, None)
    sx = 1 if p[0] >= q[0] else -1
    sy = 1 if p[1] >= q[1] else -1
    w = max(abs(p[0] - q[0]), min_size)
    h = max(abs(p[1] - q[1]), min_size)
    if aspect:
        if w / h > aspect:
            h = w / aspect
        else:
            w = h * aspect

    def make(s):
        xa, xb = sorted((q[0], q[0] + sx * w * s))
        ya, yb = sorted((q[1], q[1] + sy * h * s))
        return Rect(xa, ya, xb, yb)

    r = make(1.0)
    if rect_in(r, poly):
        return r, how
    lo, hi = 0.0, 1.0
    for _ in range(40):
        m = (lo + hi) / 2
        if rect_in(make(m), poly):
            lo = m
        else:
            hi = m
    return make(lo), "clamped"
