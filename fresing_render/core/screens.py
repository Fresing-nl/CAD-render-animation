"""Screens: a video playing on a screen – the rules, no Blender (task 0579a, from study 0579's prototype).

What the screen builds (0579b – 0579f) share:

* **Kinds and sizes** – the five kinds of ready-made screen (HMI panel, desktop monitor, wall TV, pendant / tablet,
  status display), their usual sizes, and ``Monitor``: a screen body worked out from its diagonal and shape where every
  part keeps its real millimetres (a 7" HMI keeps a sturdy 17 mm frame, a 55" TV a thin 13 mm one – a scaled model
  cannot). ``size_text`` gives "24″ · 610 mm".
* **Glass** – the six glass types as plain numbers for a Principled BSDF, and the glass each kind starts with.
* **Brightness** – from the scene's light (day, night, outdoors) times the user's slider.
* **The play plan** – the user's steps ("play from 0:12 at 2.0 s", "pause at 5 s", "go on", "standby", "off", "show a
  picture") → keys on the Image Texture's ``image_user.frame_offset`` and keys of the screen's state. Frames follow the
  clock: a 30 or 60 fps video in a 25 fps film plays at its own speed. ``shows_at`` says what a screen shows at a frame
  – the same answer the keys give, so a picture made outside the animation shows what the animation shows.
* **The rectangle on a face** – the video fitted in the screen (fit / fill / stretch), the largest rectangle of a shape
  on a face (an L-shaped face too), a corner dragged with the shape kept or free, snapped to the face's corners and
  edges, never off the face. Face-plane coordinates in metres, x to the face's right, y up.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from . import units

INCH = 0.0254                 # metres

# ----------------------------------------------------------------------------------------------------- shapes, kinds
ASPECTS: dict[str, tuple[int, int]] = {
    "16:9": (16, 9), "16:10": (16, 10), "4:3": (4, 3), "21:9": (21, 9), "5:4": (5, 4), "9:16": (9, 16),
}

HMI, DESKTOP, TV, PENDANT, STATUS = "HMI", "DESKTOP", "TV", "PENDANT", "STATUS"
KINDS: tuple[str, ...] = (HMI, DESKTOP, TV, PENDANT, STATUS)
KIND_TITLES: dict[str, str] = {
    HMI: "HMI touch panel", DESKTOP: "Desktop monitor", TV: "Wall TV", PENDANT: "Pendant / tablet",
    STATUS: "Status display",
}
# The sizes a kind offers (inches); the first is where a new screen of the kind starts.
SIZES: dict[str, tuple[float, ...]] = {
    HMI: (10.0, 7.0, 15.0, 21.0),
    DESKTOP: (24.0, 22.0, 27.0),
    TV: (55.0, 43.0, 65.0, 75.0),
    PENDANT: (10.0,),
    STATUS: (4.3, 5.0),
}
# The shape a kind starts with: a status display is 16:9 too (the common 4.3" / 5" panels).
DEFAULT_ASPECT: dict[str, str] = {HMI: "16:9", DESKTOP: "16:9", TV: "16:9", PENDANT: "16:10", STATUS: "16:9"}


def default_size(kind: str) -> float:
    """The diagonal (inches) a new screen of this kind starts with."""
    return SIZES[kind][0]


def size_text(diagonal_in: float) -> str:
    """A screen's size as the app shows it: "24″ · 610 mm" (screens are named in inches everywhere)."""
    inch = f"{diagonal_in:.1f}".rstrip("0").rstrip(".")
    return f"{inch}″ · {units.show(diagonal_in * INCH, 'size', unit='mm', decimals=0)}"


@dataclass
class Monitor:
    """A screen body worked out from its size. Lengths in metres.

    The bezel is a fixed part plus a little per inch, by kind (study 0579 §5): desktop 7 + 0.25 mm/" (with a chin
    1.6 x the bezel), HMI 14 + 0.45 mm/", wall TV 6 + 0.12 mm/", pendant 18 + 0.5 mm/" (a grip frame), status
    8 + 0.5 mm/"."""

    diagonal_in: float = 24.0
    aspect: tuple[int, int] = (16, 9)
    kind: str = DESKTOP

    BEZEL_MM = {DESKTOP: (7.0, 0.25), HMI: (14.0, 0.45), TV: (6.0, 0.12), PENDANT: (18.0, 0.5), STATUS: (8.0, 0.5)}
    CHIN = {DESKTOP: 1.6}

    @property
    def active(self) -> tuple[float, float]:
        """Width and height of the lit picture."""
        w, h = self.aspect
        k = self.diagonal_in * INCH / math.hypot(w, h)
        return w * k, h * k

    @property
    def bezel(self) -> float:
        fixed, per_inch = self.BEZEL_MM[self.kind]
        return (fixed + per_inch * self.diagonal_in) / 1000

    @property
    def chin(self) -> float:
        """The frame under the picture (a desktop monitor's is wider)."""
        return self.bezel * self.CHIN.get(self.kind, 1.0)

    @property
    def depth(self) -> float:
        d = self.diagonal_in
        return {HMI: 0.045 + 0.0015 * d, PENDANT: 0.055, TV: 0.03 + 0.0004 * d, STATUS: 0.03}.get(
            self.kind, 0.02 + 0.0008 * d)

    @property
    def outer(self) -> tuple[float, float]:
        """Width and height of the whole front, frame included."""
        w, h = self.active
        return w + 2 * self.bezel, h + self.bezel + self.chin

    def sizes_mm(self) -> dict:
        """The numbers in whole millimetres (bezel to 0.1 mm), for texts and tests."""
        w, h = self.active
        ow, oh = self.outer
        return {"diagonal_mm": round(self.diagonal_in * 25.4), "active_mm": (round(w * 1000), round(h * 1000)),
                "outer_mm": (round(ow * 1000), round(oh * 1000)), "bezel_mm": round(self.bezel * 1000, 1),
                "depth_mm": round(self.depth * 1000)}


# -------------------------------------------------------------------------------------------------------------- glass
@dataclass(frozen=True)
class Glass:
    """A glass type as Principled BSDF numbers."""

    title: str
    roughness: float               # the panel's top surface
    specular: float                # "Specular IOR Level" (0.5 = plain glass)
    coat: float = 0.0              # an extra clear layer over the picture
    coat_roughness: float = 0.0
    tint: float = 1.0              # light let through (the coat's tint)
    bump: float = 0.0              # the "orange peel" of a plastic film
    cover: bool = False            # a separate cover pane in front (rugged)
    cover_gap_mm: float = 0.0
    note: str = ""


GLASS: dict[str, Glass] = {
    "MATT": Glass("Matt / anti-glare", 0.38, 0.5, note="Reflections spread to a soft sheen – offices and HMI panels"),
    "GLOSSY": Glass("Normal glass (glossy)", 0.02, 0.5, coat=1.0, coat_roughness=0.0,
                    note="Sharp reflections of lamps and windows"),
    "FILM": Glass("Touch film (plastic)", 0.18, 0.45, bump=0.15, note="A slightly wavy sheen, as resistive panels"),
    "RUGGED": Glass("Rugged cover glass", 0.02, 0.5, cover=True, cover_gap_mm=4.0,
                    note="Thick glass a few mm in front: a double reflection and a little depth"),
    "DARK": Glass("Dark-tinted / privacy", 0.05, 0.5, coat=1.0, coat_roughness=0.02, tint=0.45,
                  note="Deeper blacks, the picture a little darker, reflections stand out"),
    "BARE": Glass("No glass (bare panel)", 0.55, 0.25, note="Almost no reflection – an e-paper or old-style look"),
}
# Pick 4: matt on HMI panels, desktop monitors, pendants and status displays; glossy on wall TVs (and tablets – a
# tablet is the PENDANT kind with glossy glass picked).
GLASS_BY_KIND: dict[str, str] = {HMI: "MATT", DESKTOP: "MATT", TV: "GLOSSY", PENDANT: "MATT", STATUS: "MATT"}
FACE_GLASS = "MATT"           # a screen on a picked CAD face


# --------------------------------------------------------------------------------------------------------- brightness
DAY, NIGHT, OUTDOOR = "DAY", "NIGHT", "OUTDOOR"
LIGHT_CLASSES: tuple[str, ...] = (DAY, NIGHT, OUTDOOR)
BRIGHTNESS: dict[str, float] = {DAY: 2.5, NIGHT: 1.0, OUTDOOR: 6.0}   # emission strength at slider 1
SLIDER_MIN, SLIDER_MAX = 0.25, 4.0


def strength(light_class: str, slider: float = 1.0) -> float:
    """Emission strength of a lit screen: the scene's light class (0579b maps each light look onto one) x the
    slider, which is held to 0.25 – 4. An unknown class counts as DAY."""
    s = min(SLIDER_MAX, max(SLIDER_MIN, float(slider)))
    return BRIGHTNESS.get(light_class, BRIGHTNESS[DAY]) * s


# ------------------------------------------------------------------------------------------------------ the video file
LIGHTER_ABOVE_PX = 1920


def needs_lighter_copy(width_px: int, height_px: int = 0) -> bool:
    """True when a video is larger than 1080p (its long side above 1920 px): the app offers "Make a lighter copy"
    (a 4K video costs ~0.28 s a frame in previews; a portrait 1080 x 1920 is not above)."""
    return max(int(width_px), int(height_px)) > LIGHTER_ABOVE_PX


def mmss(seconds: float) -> str:
    """A place in a video as m:ss (1:05; 0:12.5 when it is not a whole second)."""
    s = max(0.0, float(seconds))
    m = int(s // 60)
    rest = s - 60 * m
    if abs(rest - round(rest)) < 1e-6:
        r = int(round(rest))
        if r == 60:
            m, r = m + 1, 0
        return f"{m}:{r:02d}"
    txt = f"{rest:04.1f}" if rest < 10 else f"{rest:.1f}"
    return f"{m}:{txt}"


def seconds_of(text: str) -> float:
    """Read "1:05", "0:12.5", "75" or "1:02:03" back as seconds. Raises ValueError with a plain reason."""
    t = str(text).strip().replace(",", ".")
    if not t:
        raise ValueError("Type a time as m:ss, for example 0:12")
    try:
        parts = [float(p) for p in t.split(":")]
    except ValueError:
        raise ValueError(f"\"{text}\" is not a time – type it as m:ss, for example 0:12") from None
    if len(parts) > 3 or any(p < 0 or not math.isfinite(p) for p in parts):
        raise ValueError(f"\"{text}\" is not a time – type it as m:ss, for example 0:12")
    s = 0.0
    for p in parts:
        s = s * 60 + p
    return s


# ---------------------------------------------------------------------------------------------------------- play plan
OFF, STANDBY, VIDEO, PICTURE = 0, 1, 2, 3        # the screen's state (keyed CONSTANT, read by an Attribute node)
STATE_TITLES = {OFF: "Off", STANDBY: "Standby", VIDEO: "Video", PICTURE: "Picture"}

PLAY, PAUSE, GO_ON, SHOW_PICTURE, GO_STANDBY, TURN_OFF = "PLAY", "PAUSE", "GO_ON", "PICTURE", "STANDBY", "OFF"
# A Screen step's actions, in the order the step offers them (0579d).
ACTIONS: tuple[tuple[str, str], ...] = (
    (PLAY, "Play from"), (PAUSE, "Pause"), (GO_ON, "Go on"), (SHOW_PICTURE, "Show a picture"),
    (GO_STANDBY, "Standby"), (TURN_OFF, "Off"),
)
_STILL_STATE = {TURN_OFF: OFF, GO_STANDBY: STANDBY, SHOW_PICTURE: PICTURE}


@dataclass
class Event:
    """One thing the user asked of a screen. A step has a start and no length: it lasts until the next one."""

    at: float                      # film time, seconds from the animation's first frame
    what: str                      # one of ACTIONS' ids
    video_at: float | None = None  # PLAY: where in the video (seconds); None = where it stands
    speed: float = 1.0             # PLAY: 0.25 – 4; GO_ON keeps the speed it had


@dataclass
class Plan:
    """A screen's video and its steps. Before the first step the screen is off."""

    film_fps: float
    video_fps: float
    video_frames: int
    film_frames: int
    first_frame: int = 1           # the film's first frame (the image's frame_start)
    loop: bool = False
    events: list[Event] = field(default_factory=list)


def frame_of(t: float, fps: float) -> int:
    """The whole film frame (counted from 0) a time falls on; halves round up (as the 3D page's Math.round)."""
    return int(math.floor(t * fps + 0.5))


def _hold(plan: Plan, v: int) -> int:
    """A video frame as Blender shows it: wrapped when the video loops, else held at its first / last frame."""
    if plan.video_frames <= 0:
        return 0
    if plan.loop:
        return v % plan.video_frames
    return max(0, min(plan.video_frames - 1, v))


def video_frame_at(plan: Plan, f: int, raw: bool = False) -> tuple[int, int]:
    """(state, video frame from 0) at film frame f, worked out exactly – the rule the keys are made from.

    Steps happen on whole film frames. ``raw``: the frame before it is held at the ends (or wrapped)."""
    state, vpos, playing, speed, t_at = OFF, 0.0, False, 1.0, 0.0
    ev = sorted(((frame_of(e.at, plan.film_fps) / plan.film_fps, i, e) for i, e in enumerate(plan.events)),
                key=lambda x: (x[0], x[1]))
    t = (f - plan.first_frame) / plan.film_fps
    for at, _i, e in ev:
        if at > t + 1e-9:
            break
        if playing:
            vpos += (at - t_at) * speed
        t_at = at
        if e.what == PLAY:
            state, playing, speed = VIDEO, True, float(e.speed)
            if e.video_at is not None:
                vpos = float(e.video_at)
        elif e.what == PAUSE:
            playing = False
        elif e.what == GO_ON:
            state, playing = VIDEO, True
        elif e.what in _STILL_STATE:
            playing = False
            state = _STILL_STATE[e.what]
        else:
            raise ValueError(f"Unknown screen action {e.what!r}")
    if playing:
        vpos += (t - t_at) * speed
    v = int(math.floor(vpos * plan.video_fps + 1e-6))
    return (state, v) if raw else (state, _hold(plan, v))


Key = tuple[int, int, str]         # (film frame, value, interpolation of the stretch after it)


def plan_keys(plan: Plan) -> tuple[list[Key], list[Key]]:
    """Keys for ``image_user.frame_offset`` (with ``frame_start`` = the film's first frame) and for the screen's state.

    Blender shows video frame ``f - frame_start + offset`` (held at the ends, or wrapped when cyclic). Between two
    steps the wanted frame grows in a straight line with f, so two keys per stretch – LINEAR on its first frame,
    CONSTANT on its last – give every whole frame: exactly while paused or when the video plays at the film's rate,
    within one video frame otherwise (Blender rounds the keyed number; the exact frame is floored). The state is one
    CONSTANT key per stretch. Keys that repeat the CONSTANT value before them are left out."""
    first, end = plan.first_frame, plan.first_frame + plan.film_frames
    bounds = sorted({first, end} | {first + frame_of(e.at, plan.film_fps) for e in plan.events})
    bounds = [b for b in bounds if first <= b <= end]
    off: list[Key] = []
    st: list[Key] = []
    for a, b in zip(bounds, bounds[1:]):
        last = b - 1
        sa, va = video_frame_at(plan, a, raw=True)
        _sl, vl = video_frame_at(plan, last, raw=True)
        oa = va - (a - first)
        ol = vl - (last - first)
        if last == a or oa == ol:
            off.append((a, oa, "CONSTANT"))
        else:
            off.append((a, oa, "LINEAR"))
            off.append((last, ol, "CONSTANT"))
        st.append((a, sa, "CONSTANT"))

    def thin(keys: list[Key]) -> list[Key]:
        out: list[Key] = []
        for k in keys:
            if out and out[-1][2] == "CONSTANT" and k[2] == "CONSTANT" and out[-1][1] == k[1]:
                continue
            out.append(k)
        return out

    return thin(off), thin(st)


def eval_keys(keys: list[Key], f: int) -> int:
    """A key list's value at a whole frame, as Blender gives it for an int property: an F-curve with whole-number
    values rounds halves up (``floor(x + 0.5)``); before the first key / after the last the value is held."""
    if not keys:
        return 0
    if f <= keys[0][0]:
        return keys[0][1]
    for (fa, va, ia), (fb, vb, _ib) in zip(keys, keys[1:]):
        if fa <= f < fb:
            if ia == "CONSTANT":
                return va
            return int(math.floor(va + (vb - va) * (f - fa) / (fb - fa) + 0.5))
    return keys[-1][1]


@dataclass(frozen=True)
class Shown:
    """What a screen shows at a frame."""

    state: int                     # OFF / STANDBY / VIDEO / PICTURE
    video_frame: int               # the video frame (from 0) the movie image stands on – shown only in VIDEO


def shown_by_keys(plan: Plan, keys: tuple[list[Key], list[Key]], f: int) -> Shown:
    """What the keys ``plan_keys(plan)`` make the screen show at film frame f."""
    off, st = keys
    return Shown(eval_keys(st, f), _hold(plan, f - plan.first_frame + eval_keys(off, f)))


def shows_at(plan: Plan, f: int) -> Shown:
    """What the screen shows at film frame f – for a picture made outside the animation (Make > Picture, a saved shot)
    and for the Screens window. Worked out from the same keys Build writes, so it is always what the animation shows."""
    return shown_by_keys(plan, plan_keys(plan), f)


# ------------------------------------------------------------------------------------------------------ video on screen
FIT, FILL, STRETCH = "FIT", "FILL", "STRETCH"
FIT_MODES: tuple[str, ...] = (FIT, FILL, STRETCH)
DEFAULT_FIT = FIT              # pick 7: the whole video, black bars


def video_uv(screen_aspect: float, video_aspect: float, mode: str = DEFAULT_FIT) -> tuple[float, float, float, float]:
    """The UV rectangle (u0, v0, u1, v1) of a video (aspect w / h) on a screen (aspect w / h).

    FIT: the whole video, black bars (UVs beyond 0 – 1, the texture's CLIP extension draws black); FILL: the screen
    full, the video cropped (UVs inside 0 – 1); STRETCH: 0 – 1 both ways."""
    if mode not in FIT_MODES:
        raise ValueError(f"Unknown fit {mode!r}")
    if mode == STRETCH or abs(screen_aspect - video_aspect) < 1e-9:
        return (0.0, 0.0, 1.0, 1.0)
    r = video_aspect / screen_aspect
    if mode == FILL:
        if r > 1:
            m = (1 - 1 / r) / 2
            return (m, 0.0, 1 - m, 1.0)
        m = (1 - r) / 2
        return (0.0, m, 1.0, 1 - m)
    if r > 1:
        m = (r - 1) / 2
        return (0.0, -m, 1.0, 1 + m)
    m = (1 / r - 1) / 2
    return (-m, 0.0, 1 + m, 1.0)


# --------------------------------------------------------------------------------------------- the rectangle on a face
@dataclass
class Rect:
    """A screen on a face, axis-aligned in the face plane's coordinates (metres)."""

    x0: float
    y0: float
    x1: float
    y1: float

    @property
    def w(self) -> float:
        return self.x1 - self.x0

    @property
    def h(self) -> float:
        return self.y1 - self.y0

    def corners(self) -> list[tuple[float, float]]:
        """Bottom-left, bottom-right, top-right, top-left (the corner numbers of ``drag_corner``)."""
        return [(self.x0, self.y0), (self.x1, self.y0), (self.x1, self.y1), (self.x0, self.y1)]


EPS = 1e-9
FACE_MARGIN = 0.04            # a new screen keeps 4 % of the face's short side free all round


def _dist_seg(p, a, b) -> float:
    ax, ay = a
    dx, dy = b[0] - ax, b[1] - ay
    n = dx * dx + dy * dy
    t = 0.0 if n == 0 else max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / n))
    return math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy)


def _inside(pt, poly) -> bool:
    """Inside the outline or on it."""
    n = len(poly)
    for i in range(n):
        if _dist_seg(pt, poly[i], poly[(i + 1) % n]) < EPS:
            return True
    x, y = pt
    c = False
    for i in range(n):
        (xa, ya), (xb, yb) = poly[i], poly[(i + 1) % n]
        if (ya > y) != (yb > y) and xa + (y - ya) * (xb - xa) / (yb - ya) >= x - 1e-12:
            c = not c
    return c


def _crosses(a, b, c, d) -> bool:
    """Segments ab and cd cross in their insides (touching does not count)."""
    def o(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return o(c, d, a) * o(c, d, b) < -1e-18 and o(a, b, c) * o(a, b, d) < -1e-18


def rect_in(rect: Rect, poly, holes=()) -> bool:
    """The rectangle lies on the face (its outline ``poly``, a list of (x, y) in order); edges may touch. ``holes``
    (prep 0579b): loops of holes in the face – the rectangle may touch a hole's edge but never cover any of it."""
    if holes and not all(_clear_of(rect, h) for h in holes):
        return False
    cs = rect.corners()
    if not all(_inside(c, poly) for c in cs):
        return False
    n = len(poly)
    for i in range(4):
        for j in range(n):
            if _crosses(cs[i], cs[(i + 1) % 4], poly[j], poly[(j + 1) % n]):
                return False
    # a notch: a corner of the face strictly inside the rectangle
    return not any(rect.x0 + EPS < p[0] < rect.x1 - EPS and rect.y0 + EPS < p[1] < rect.y1 - EPS for p in poly)


def _clear_of(rect: Rect, hole) -> bool:
    """The rectangle covers no part of the hole (prep 0579b): no hole corner strictly inside it, no hole edge crossing
    its edges, and its middle not in the hole."""
    if any(rect.x0 + EPS < p[0] < rect.x1 - EPS and rect.y0 + EPS < p[1] < rect.y1 - EPS for p in hole):
        return False
    cs = rect.corners()
    n = len(hole)
    for i in range(4):
        for j in range(n):
            if _crosses(cs[i], cs[(i + 1) % 4], hole[j], hole[(j + 1) % n]):
                return False
    mid = ((rect.x0 + rect.x1) / 2, (rect.y0 + rect.y1) / 2)
    return not _inside(mid, hole) or any(_dist_seg(mid, hole[j], hole[(j + 1) % n]) < EPS for j in range(n))


def _grow(cx: float, cy: float, aspect: float, poly, hi: float, holes=()) -> float:
    """The largest height of a rectangle of the aspect centred at (cx, cy) that lies on the face (40 halvings)."""
    if not rect_in(Rect(cx - 1e-6, cy - 1e-6, cx + 1e-6, cy + 1e-6), poly, holes):
        return 0.0
    lo = 0.0
    for _ in range(40):
        m = (lo + hi) / 2
        w = m * aspect
        if rect_in(Rect(cx - w / 2, cy - m / 2, cx + w / 2, cy + m / 2), poly, holes):
            lo = m
        else:
            hi = m
    return lo


def fit_in(poly, aspect: float | None, margin: float = 0.0, grid: int = 13, holes=()) -> Rect:
    """The largest axis-aligned rectangle of the aspect (w / h) on the face – exact on a rectangular face, the
    largest that fits on another (an L-shape); ``aspect`` None = the face's own box when it lies on the face.
    ``margin`` (metres) is kept free on every side; the rectangle shrinks about its centre for it."""
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    bx0, bx1, by0, by1 = min(xs), max(xs), min(ys), max(ys)
    if aspect is None:
        r = Rect(bx0 + margin, by0 + margin, bx1 - margin, by1 - margin)
        if r.w > 0 and r.h > 0 and rect_in(r, poly, holes):
            return r
        aspect = (bx1 - bx0) / (by1 - by0)
    hi = max(bx1 - bx0, (by1 - by0), (bx1 - bx0) / aspect)
    best = (0.0, (bx0 + bx1) / 2, (by0 + by1) / 2)
    cands = [best[1:]] + [(bx0 + (bx1 - bx0) * (i + 0.5) / grid, by0 + (by1 - by0) * (j + 0.5) / grid)
                          for i in range(grid) for j in range(grid)]
    for cx, cy in cands:
        s = _grow(cx, cy, aspect, poly, hi, holes)
        if s > best[0] + 1e-12:
            best = (s, cx, cy)
    s, cx, cy = best
    sx, sy = (bx1 - bx0) / grid, (by1 - by0) / grid
    for _ in range(6):                     # refine round the best centre
        for dx in (-sx, 0.0, sx):
            for dy in (-sy, 0.0, sy):
                s2 = _grow(cx + dx, cy + dy, aspect, poly, hi, holes)
                if s2 > s + 1e-12:
                    s, cx, cy = s2, cx + dx, cy + dy
        sx, sy = sx / 2, sy / 2
    h = max(0.0, min(s - 2 * margin, (s * aspect - 2 * margin) / aspect))
    w = h * aspect
    return Rect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)


def face_margin(poly) -> float:
    """The margin a new screen keeps on a face: 4 % of the face box's short side."""
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    return FACE_MARGIN * min(max(xs) - min(xs), max(ys) - min(ys))


def snap(pt, poly, tol: float):
    """A dragged corner snapped to a face corner (first) or onto a straight horizontal / vertical face edge, within
    ``tol`` (metres). Returns (point, how) – how = "corner", "edge" or None."""
    for p in poly:
        if math.hypot(pt[0] - p[0], pt[1] - p[1]) <= tol:
            return (p[0], p[1]), "corner"
    x, y = pt
    best = None
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        if abs(a[0] - b[0]) < EPS and abs(x - a[0]) <= tol and min(a[1], b[1]) - tol <= y <= max(a[1], b[1]) + tol:
            d = abs(x - a[0])
            if best is None or d < best[0]:
                best = (d, (a[0], y))
        if abs(a[1] - b[1]) < EPS and abs(y - a[1]) <= tol and min(a[0], b[0]) - tol <= x <= max(a[0], b[0]) + tol:
            d = abs(y - a[1])
            if best is None or d < best[0]:
                best = (d, (x, a[1]))
    if best:
        return best[1], "edge"
    return (x, y), None


def drag_corner(rect: Rect, k: int, to, poly, aspect: float | None = None, tol: float = 0.0,
                min_size: float = 0.01) -> tuple[Rect, str | None]:
    """Corner k (0 bottom-left, 1 bottom-right, 2 top-right, 3 top-left) dragged to ``to``; the opposite corner stays.

    ``aspect`` (w / h) keeps the shape – the larger of the two pulls wins; None = free (Shift). ``tol`` snaps to the
    face's corners and edges. The result never leaves the face: it shrinks towards the fixed corner until it fits.
    Returns (rect, how) – how = None, "corner", "edge" or "clamped"."""
    q = rect.corners()[(k + 2) % 4]
    p, how = snap(to, poly, tol) if tol > 0 else ((to[0], to[1]), None)
    sx = 1 if p[0] >= q[0] else -1
    sy = 1 if p[1] >= q[1] else -1
    w = max(abs(p[0] - q[0]), min_size)
    h = max(abs(p[1] - q[1]), min_size)
    if aspect:
        if w / h > aspect:
            h = w / aspect
        else:
            w = h * aspect

    def make(s: float) -> Rect:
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


# ------------------------------------------------------------------------------- 0579b0: what the Blender side needs
def outline_loops(segments, tol: float = 1e-7) -> list[list[tuple[float, float]]]:
    """Unordered border edges of a face (pairs of 2-D points, as ``hover.face_shape`` gives them once charted onto
    the face plane) chained into closed loops, each a list of points in order. Points closer than ``tol`` are one."""
    def key(p):
        return (round(p[0] / tol), round(p[1] / tol))
    nbr: dict = {}
    pts: dict = {}
    for a, b in segments:
        ka, kb = key(a), key(b)
        if ka == kb:
            continue
        pts.setdefault(ka, (float(a[0]), float(a[1])))
        pts.setdefault(kb, (float(b[0]), float(b[1])))
        nbr.setdefault(ka, []).append(kb)
        nbr.setdefault(kb, []).append(ka)
    used: set = set()
    loops = []
    for start in nbr:
        for nxt in nbr[start]:
            if frozenset((start, nxt)) in used:
                continue
            loop, prev, cur = [start], start, nxt
            used.add(frozenset((start, nxt)))
            while cur != start:
                loop.append(cur)
                cand = [k for k in nbr[cur] if k != prev and frozenset((cur, k)) not in used]
                if not cand:
                    break
                prev, cur = cur, cand[0]
                used.add(frozenset((prev, cur)))
            if cur == start and len(loop) >= 3:
                loops.append([pts[k] for k in _drop_straight(loop, pts)])
    return loops


def _drop_straight(loop, pts):
    """Leave out points that lie on a straight line between their neighbours (a CAD face's triangles split edges)."""
    out = []
    n = len(loop)
    for i in range(n):
        a, b, c = pts[loop[i - 1]], pts[loop[i]], pts[loop[(i + 1) % n]]
        cross = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if abs(cross) > 1e-12 * max(1.0, math.hypot(c[0] - a[0], c[1] - a[1]) ** 2):
            out.append(loop[i])
    return out or loop


def loop_area(loop) -> float:
    """Signed area (anticlockwise positive)."""
    return 0.5 * sum(loop[i - 1][0] * loop[i][1] - loop[i][0] * loop[i - 1][1] for i in range(len(loop)))


def face_outline(segments, tol: float = 1e-7):
    """(outer loop, holes) of a flat face from its unordered border edges: the outer loop is the one of the largest
    area, every other loop is a hole. None when the edges make no closed loop."""
    loops = outline_loops(segments, tol)
    if not loops:
        return None
    loops.sort(key=lambda lp: -abs(loop_area(lp)))
    return loops[0], loops[1:]


# The scene's light → the screen's light class (pick 5). The app's light looks (core/studio.LOOKS) and backgrounds
# (core/surroundings.KINDS): a dark studio is night, the sun outdoors is outdoor, everything else a lit hall or studio.
OUTDOOR_BACKGROUNDS = ("SKY", "SEA", "DECK", "QUAY")


def light_class(lighting: str, background: str, weather: str = "SUN") -> str:
    """DAY, NIGHT or OUTDOOR for the scene's Lighting / Background / Weather settings."""
    if lighting == "DARK":
        return NIGHT
    if (lighting == "SKY" or background in OUTDOOR_BACKGROUNDS) and weather == "SUN":
        return OUTDOOR
    return DAY


# The calm standby picture (pick 12): made by the app – a dark slate field, a thin ring with the power mark and the
# word "Standby" under it in a soft blue-grey. No download, no licence entry (decal_art's shapes, Blender's own font).
STANDBY_SIZE = (640, 360)
STANDBY_FIELD = (0.010, 0.014, 0.020)      # linear colours
STANDBY_INK = (0.10, 0.16, 0.22)


def standby_art(glyphs=None, size: tuple[int, int] = STANDBY_SIZE):
    """The standby picture as an (h, w, 3) float32 array of linear colours, row 0 at the top. ``glyphs`` is a decal
    glyph source (``decals.glyph_source``); None draws the mark without the word."""
    import numpy as np

    from . import decal_art as A
    w, h = size
    m = A.canvas(w, h)
    cx, cy, r = w / 2, h * 0.42, h * 0.16
    A.paint(m, 0, [A.arc_band(cx, cy, r, r * 0.86, 120.0, 420.0)])   # the ring, open on top
    A.paint(m, 0, [A.rect(cx - r * 0.07, cy - r * 1.12, cx + r * 0.07, cy - r * 0.35)])       # the bar (y down)
    if glyphs is not None:
        polys, _w = A.text_triangles(glyphs, "Standby", cx, h * 0.80, h * 0.085, max_width=w * 0.6, align="CENTER")
        A.paint(m, 0, polys)
    ink = m[..., 0:1]
    field = np.asarray(STANDBY_FIELD, dtype=np.float32)
    col = field + (np.asarray(STANDBY_INK, dtype=np.float32) - field) * ink
    return col.astype(np.float32)



# ---- the test video's frame code (task 0579b4) ------------------------------------------------------------------
# tools/make_test_video.py draws the frame number into a strip of 12 black / white blocks along the bottom edge, so a
# picture of a screen can be read back to the video frame it shows (tour stop "screen", PC-check line scene.screens).
CODE_BITS = 12
TEST_VIDEO = "hmi_720p25.mp4"          # in the package's data/ folder: 300 frames, 25 fps, 1280 x 720


def frame_code(rgb) -> int:
    """The frame number read from a picture of the whole screen (H x W x 3, 0..1 or 0..255, top row first)."""
    import numpy as _np
    h, w = rgb.shape[:2]
    a = _np.asarray(rgb, dtype=float)
    if a.max() > 1.5:
        a = a / 255.0
    bw = w // (CODE_BITS + 4)
    y0 = h - max(8, h // 30)
    n = 0
    for i in range(CODE_BITS):
        x0, x1 = (i + 2) * bw, (i + 3) * bw - 2
        v = a[y0 + 1:h - 3, x0 + 1:x1 - 1].mean()
        if v > 0.5:
            n |= 1 << i
    return n
