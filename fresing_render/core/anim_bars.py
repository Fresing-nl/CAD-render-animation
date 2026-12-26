"""The animation's steps as bars on Blender's time line (task 0480d, study 0480 picks D + E) – no Blender here.

``blender/anim_bars.py`` draws what ``lay_out`` gives and asks ``hit`` where a press landed; ``ops_anim_bars.py`` moves
and stretches a step with ``moved`` / ``stretched`` / ``snap``. Everything is in pixels of the time line's region
(x to the right, y up from its bottom, as Blender's ``gpu`` draws) and seconds of the animation.

The drawing test of task 0480d: the app's time line is short (71 px of region at 100 %; the frame numbers take 22 px
at its top, the step markers with their names ~29 px at its bottom: 20 px for the bars, two rows with names), so the bars are packed into as few rows as their times allow: a
step goes into the first row where it overlaps no other bar, in the list's order. Steps that play one after another share a
row; steps that play together get rows of their own. When even rows of ``ROW_MIN`` px do not fit, the rows that fit
are drawn and ``Layout.hidden`` says how many steps are left out (the time line then asks to be made taller).

**Two ways to draw the same steps (task 0856c, study 0601).** "Moves" = the bars above. "States" (``lay_out_states``):
what is REACHED – a state (a pose, a camera, a view at 60 %) is a key at its end with its name, the move into it the bar
before it, a hold a thin line; what plays stays a bar, a mark a tick. A row per kind of track while names fit, else
packed. The roles, tracks and rules are ``core/key_states.py``'s; the ghost of a drag is the layout of ``previewed``.

**What is not a step (task 0856g):** labels shown during one step, picture cards, the title and end card and the music
(``blender/film_extras.py``) are bars too, with row numbers from ``EXTRA`` down, in rows of their own under the steps
(``Layout.extras``) – only where every row still shows names; ``Layout.unseen`` counts the ones left out.
"""

from __future__ import annotations

import math
from bisect import bisect_right
from dataclasses import dataclass, field, replace

from . import key_states as KS

ROW_MAX = 12.0          # px at UI scale 1: a row's height when there is room (a name fits from ROW_TEXT)
ROW_MIN = 5.0           # px: thinner than this a bar cannot be clicked
ROW_TEXT = 9.0          # px: a row this tall or taller shows the step's name in its bar
GAP = 1.0               # px between rows
TOP = 22.0              # px under the region's top: the frame numbers (Blender's time scrub strip, 22 px)
BOTTOM = 29.0           # px over the region's bottom: the markers with their names (each step is a marker), the scroll bar
INSTANT_W = 6.0         # px: a step with no length (Show, Hide, Cut to) is drawn this wide, centred on its time
END_W = 5.0             # px at the bar's right end: a press there stretches the step
HANDLE_W = 12.0         # px at the bar's left end: the scrub handle (only on bars at least SCRUB_MIN wide)
SCRUB_MIN = 36.0        # px: a bar narrower than this has no scrub handle (its body is for moving)
SNAP_PX = 8.0           # px: with Shift a moved start or end jumps to another step's start or end this near

BODY, END, SCRUB = "BODY", "END", "SCRUB"
KEY, START = "KEY", "START"             # States: a state's key (drag it in time), the left end of its move
MOVES, STATES = "MOVES", "STATES"       # the two ways to draw the steps (``FRSceneSettings.bars_view``)

KEY_R = 5.0             # px: half a key's width as drawn (never more than half its row)
KEY_HIT = 7.0           # px: a press this near a key's middle is on it
KEY_HIT_NEXT = 3.0      # px: … at its right side, where the next move starts at that very moment
START_W = 11.0          # px at a move's left end: a press there changes when the move starts
MORE = 280.0            # px at UI scale 1: how high "More rows" makes the time line (more when its rows need more)
LOW = 83.0              # px at UI scale 1: … and the app's own time line ("Fewer rows" when nobody knows what it was)
EDGE_PX = 28.0          # px: a drag this near the time line's side scrolls it

# what a step whose length is not its own says when its end is dragged (CLAUDE.md: refuse in words)
FIXED_LENGTH = {
    "GCODE": "A G-code step lasts as its program: change the program or its speed in the step",
    "SEQUENCE": "An Assembly sequence lasts as its parts: change Time per part in the step",
}
EXTRA = -10             # ``Bar.index`` of the first bar that is no step; the next is one lower
NO_LENGTH = "has no length (it happens at one moment): drag its bar to move it"


@dataclass
class Bar:
    """One switched-on step as the time line shows it."""
    index: int                    # its row in the steps list (``blocks``)
    start: float                  # s, worked out (``animation.step_times_of``)
    duration: float               # s
    label: str = ""
    kind: str = "JOINT"
    instant: bool = False         # Show / Hide / Cut to
    with_above: bool = False      # Starts "with the one above" (0480b): drawn lighter
    selected: bool = False
    # -- States only (task 0856c)
    role: str = ""                # KS.STATE / PLAY / MARK; "" = its kind does not say (it cannot be dragged)
    track: tuple = ()
    covers: tuple = ()            # tracks it moves as well (a full pose puts the exploded parts back)
    fixed: bool = False           # its length follows from its program or its parts
    grips: tuple = ()             # not a step (``index`` <= EXTRA): the ends that can be dragged, START / END

    @property
    def is_key(self) -> bool:
        return self.role == KS.STATE

    @property
    def end(self) -> float:
        return self.start if self.instant else self.start + self.duration


@dataclass
class Placed:
    bar: Bar
    row: int
    x0: float
    x1: float
    y0: float
    y1: float
    key: float | None = None      # States: the x of its key
    hold: float | None = None     # States: the thin line runs from its key to here

    @property
    def width(self) -> float:
        return self.x1 - self.x0

    def has_handle(self, scale: float = 1.0) -> bool:
        return not self.bar.instant and self.width >= SCRUB_MIN * scale


@dataclass
class Layout:
    placed: list = field(default_factory=list)
    rows: int = 0                 # rows the steps need
    shown_rows: int = 0           # rows that fit (the rest are left out)
    row_h: float = 0.0
    hidden: int = 0               # steps left out because their row did not fit
    scale: float = 1.0
    states: bool = False          # drawn as States
    extras: list = field(default_factory=list)     # what is not a step, in rows under the steps
    unseen: int = 0               # … left out: there is no room for their rows

    @property
    def text(self) -> bool:
        return self.row_h >= ROW_TEXT * self.scale


def rows_of(bars: list[Bar], eps: float = 1e-6) -> list[int]:
    """The row of every bar: the first row where it overlaps no bar already there, in the list's order. An instant
    step takes a moment of 1e-3 s so two at the same time do not share a row."""
    rows: list[list[tuple[float, float]]] = []
    out = []
    for b in bars:
        a, e = b.start, max(b.end, b.start + 1e-3)
        for r, spans in enumerate(rows):
            if all(e <= s0 + eps or a >= s1 - eps for s0, s1 in spans):
                spans.append((a, e))
                out.append(r)
                break
        else:
            rows.append([(a, e)])
            out.append(len(rows) - 1)
    return out


def lay_out(bars: list[Bar], x_of, height: float, scale: float = 1.0) -> Layout:
    """Where each bar goes in a region ``height`` px tall. ``x_of(seconds)`` is the region's x of a moment."""
    rows = rows_of(bars)
    n = (max(rows) + 1) if rows else 0
    room = height - (TOP + BOTTOM) * scale
    lay = Layout(rows=n, scale=scale)
    if n == 0 or room < ROW_MIN * scale:
        lay.hidden = len(bars)
        return lay
    h = min(ROW_MAX * scale, (room - GAP * scale * (n - 1)) / n)
    shown = n
    if h < ROW_MIN * scale:
        h = ROW_MIN * scale
        shown = max(1, int((room + GAP * scale) // (h + GAP * scale)))
    lay.row_h, lay.shown_rows = h, shown
    top = height - TOP * scale
    for b, r in zip(bars, rows):
        if r >= shown:
            lay.hidden += 1
            continue
        y1 = top - r * (h + GAP * scale)
        if b.instant:
            x = x_of(b.start)
            x0, x1 = x - INSTANT_W * scale / 2, x + INSTANT_W * scale / 2
        else:
            x0, x1 = x_of(b.start), x_of(b.end)
            x1 = max(x1, x0 + 2 * scale)
        lay.placed.append(Placed(b, r, x0, x1, y1 - h, y1))
    return lay


def hit(lay: Layout, x: float, y: float):
    """(placed bar, BODY / END / SCRUB) under a press, or None. Of bars on one row the later one wins at a shared
    edge (its start sits on the earlier one's end)."""
    s = lay.scale
    if lay.states:
        return _hit_states(lay, x, y)
    for p in reversed(lay.placed):
        if not (p.y0 <= y <= p.y1 and p.x0 - 1 <= x <= p.x1 + 1):
            continue
        if not p.bar.instant and x >= p.x1 - END_W * s:
            return p, END
        if p.has_handle(s) and x <= p.x0 + HANDLE_W * s:
            return p, SCRUB
        return p, BODY
    return None


def to_frame(seconds: float, fps: int) -> float:
    """As ``animation.frame_of`` without the rounding: frame 1 is 0 s."""
    return 1.0 + seconds * fps


def whole_frames(seconds: float, fps: int) -> float:
    """Seconds put on a whole frame (never below 0)."""
    return max(0.0, math.floor(seconds * fps + 0.5) / fps)       # half a frame up (round() goes to even)


def snap(seconds: float, targets, px_per_s: float, scale: float = 1.0):
    """The nearest of ``targets`` (other steps' starts and ends, s) within ``SNAP_PX``, else None."""
    best, dist = None, SNAP_PX * scale
    for t in targets:
        d = abs(t - seconds) * px_per_s
        if d <= dist:
            best, dist = t, d
    return best


def moved(start: float, delta: float, fps: int, targets=(), snapping: bool = False, px_per_s: float = 1.0,
          scale: float = 1.0, length: float = 0.0) -> float:
    """A step's new start when its bar is dragged by ``delta`` s: on whole frames; with ``snapping`` its start or its
    end lands on another step's start or end when one is near."""
    want = max(0.0, start + delta)
    if snapping:
        a = snap(want, targets, px_per_s, scale)
        b = snap(want + length, targets, px_per_s, scale) if length > 0 else None
        if a is not None and (b is None or abs(a - want) <= abs(b - length - want)):
            return max(0.0, a)
        if b is not None:
            return max(0.0, b - length)
    return whole_frames(want, fps)


def stretched(start: float, duration: float, delta: float, fps: int, targets=(), snapping: bool = False,
              px_per_s: float = 1.0, scale: float = 1.0) -> float:
    """A step's new duration when its bar's right end is dragged by ``delta`` s: its end on a whole frame (or, with
    ``snapping``, on another step's start or end), at least one frame long."""
    end = start + duration + delta
    if snapping:
        s = snap(end, targets, px_per_s, scale)
        if s is not None:
            end = s
        else:
            end = start + whole_frames(end - start, fps)
    else:
        end = start + whole_frames(end - start, fps)
    return max(1.0 / fps, end - start)


def targets_of(bars: list[Bar], skip: int) -> list[float]:
    """Starts and ends of every bar but the one with list row ``skip`` (what Shift snaps to), and 0 s."""
    out = {0.0}
    for b in bars:
        if b.index != skip:
            out.add(round(b.start, 6))
            out.add(round(b.end, 6))
    return sorted(out)


def seconds_text(s: float) -> str:
    return f"{s:.2f} s"


def tip(bar: Bar, problem: str = "") -> str:
    """The hover line: name, start, duration (and why a rule could not be worked out)."""
    if bar.instant:
        text = f"{bar.label} · at {seconds_text(bar.start)}"
    else:
        text = f"{bar.label} · {seconds_text(bar.start)} – {seconds_text(bar.end)} · lasts {seconds_text(bar.duration)}"
    return text + (f" · {problem}" if problem else "")


def frame_in(x: float, frame_of_x, first: int, last: int) -> int:
    """The whole frame under ``x`` held inside one step's frames (the scrub handle, pick E)."""
    f = int(round(frame_of_x(x)))
    return min(max(f, first), last)


# ---------------------------------------------------------------------------
# States: the steps as what is reached (task 0856c)
# ---------------------------------------------------------------------------

GROUPS = {"motion": 0, "motor": 0, "drive": 0, "camera": 1}     # row groups: the machine, the camera, the rest (2)
HEADS = ("motion", "motor", "drive", "camera", "xview", "parts", "fade", "weather", "vessel")


def head(bar: Bar) -> str:
    """The kind of track ("motion", "camera", "xview" …; "" = none: a mark)."""
    return bar.track[0] if bar.track else ""


def group(bar: Bar) -> int:
    return GROUPS.get(head(bar), 2)


def key_moment(bar: Bar) -> float | None:
    """Where the step has a sign of its own on the time line: a state's key, a mark's tick."""
    return bar.end if bar.is_key else bar.start if bar.instant else None


def _in_the_way(a: Bar, b: Bar, near: float) -> bool:
    """May the two not share a row? ``near``: seconds two keys of different tracks need between them."""
    if a.start < b.end - 1e-6 and b.start < a.end - 1e-6:
        return True
    ka, kb = key_moment(a), key_moment(b)
    if ka is not None and kb is not None and abs(ka - kb) < (near if a.track != b.track or not a.track else 1e-6):
        return True
    return False


def _pack(bars: list[Bar], groups: list[int], near: float) -> list[int]:
    """First fit, group under group: the row of every bar."""
    out = [0] * len(bars)
    top = 0
    for g in sorted(set(groups)):
        rows: list[list[Bar]] = []
        for i in sorted((i for i in range(len(bars)) if groups[i] == g), key=lambda i: (group(bars[i]), i)):
            for r, there in enumerate(rows):
                if not any(_in_the_way(bars[i], o, near) for o in there):
                    there.append(bars[i])
                    out[i] = top + r
                    break
            else:
                rows.append([bars[i]])
                out[i] = top + len(rows) - 1
        top += len(rows)
    return out


def state_rows(bars: list[Bar], room: float, px_per_s: float, scale: float = 1.0) -> list[int]:
    """The row of every bar as States: a row per track where the time line is high enough for full rows (task 0856f), else a
    row per kind of track, else machine / camera / the rest, else all packed – the first of them whose rows are tall enough
    for names; when none is, the one with the fewest rows."""
    if not bars:
        return []
    near = 2 * KEY_R * scale / max(px_per_s, 1e-6)
    heads = [HEADS.index(head(b)) if head(b) in HEADS else len(HEADS) for b in bars]
    rows = _pack(bars, track_groups(bars), near)
    if (max(rows) + 1) * (ROW_MAX + GAP) - GAP <= room / scale:
        return rows
    best = None
    for groups in (heads, [group(b) for b in bars], [0] * len(bars)):
        rows = _pack(bars, groups, near)
        n = max(rows) + 1
        if (room - GAP * scale * (n - 1)) / n >= ROW_TEXT * scale:
            return rows
        if best is None or n < max(best) + 1:
            best = rows
    return best


def track_groups(bars: list[Bar]) -> list[int]:
    """A group per track, the machine first (``HEADS``), what has no track last."""
    order = sorted({(HEADS.index(head(b)) if head(b) in HEADS else len(HEADS), b.track) for b in bars},
                   key=lambda k: (k[0], tuple(map(str, k[1]))))
    at = {track: i for i, (_h, track) in enumerate(order)}
    return [at[b.track] for b in bars]


def full_height(rows: int, scale: float = 1.0) -> float:
    """The region's height in which ``rows`` rows stand with their names, as high as a row gets."""
    return (TOP + BOTTOM + rows * ROW_MAX + max(0, rows - 1) * GAP) * scale


def rows_wanted(bars: list[Bar], extras, states: bool, px_per_s: float, scale: float = 1.0) -> int:
    """How many rows show everything: a row per track (States) or as Moves packs them, and those of what is no step."""
    if not states:
        return max(rows_of(bars), default=-1) + 1
    near = 2 * KEY_R * scale / max(px_per_s, 1e-6)
    return max(_pack(bars, track_groups(bars), near), default=-1) + 1 + max(rows_of(extras), default=-1) + 1


def more_height(rows: int, header: float, window: float, scale: float = 1.0) -> int:
    """How high "More rows" makes the time line's area: ``MORE``, or what its rows need, never over half the window."""
    return int(min(max(MORE * scale, header + full_height(rows, scale)), window / 2))


def rows_with(bars: list[Bar], extra_rows: int, room: float, px_per_s: float, scale: float = 1.0) -> tuple:
    """(the row of every step, how many of ``extra_rows`` more rows fit under them). The steps come first: a row that
    would cost any of them its name is not given."""
    for more in range(extra_rows, 0, -1):
        rows = state_rows(bars, room - more * (ROW_TEXT + GAP) * scale, px_per_s, scale)
        if _names_fit(max(rows, default=-1) + 1 + more, room, scale):
            return rows, more
    return state_rows(bars, room, px_per_s, scale), 0


def _names_fit(n: int, room: float, scale: float) -> bool:
    return n < 1 or (room - GAP * scale * (n - 1)) / n >= ROW_TEXT * scale


def related(a: Bar, b: Bar) -> bool:
    """Can the two move the same thing? (``core/key_states.related`` on bars)"""
    if not a.track or not b.track:
        return False
    return KS.under(a.track, b.track) or KS.under(b.track, a.track) or \
        any(KS.under(b.track, c) for c in a.covers) or any(KS.under(a.track, c) for c in b.covers)


def holds(bars: list[Bar], last: float) -> dict:
    """{place in ``bars``: the second until which a state stands}: the next step that moves the same, else ``last``
    (the film's end)."""
    out = {}
    tracks: dict = {}
    for b in bars:
        if b.track:
            tracks.setdefault((b.track, b.covers), []).append(b)
    near = {k: [b for t, those in tracks.items() if related(tracks[k][0], those[0]) for b in those] for k in tracks}
    for i, b in enumerate(bars):
        if not b.is_key:
            continue
        nxt = min((o.start for o in near.get((b.track, b.covers), ()) if o is not b and o.start >= b.end - 1e-4),
                  default=max(last, b.end))
        out[i] = max(nxt, b.end)
    return out


def lay_out_states(bars: list[Bar], x_of, height: float, scale: float = 1.0, rows: list[int] | None = None,
                   hold: dict | None = None, extras=(), extra_rows: int | None = None) -> Layout:
    """``lay_out`` as States. ``rows``: every bar's row (a drag keeps the rows it began with); ``hold``: ``holds``.
    ``extras``: bars that are no steps; ``extra_rows``: how many rows there are for them (``rows_with``)."""
    room = height - (TOP + BOTTOM) * scale
    lay = Layout(scale=scale, states=True)
    if not bars or room < ROW_MIN * scale:
        lay.hidden, lay.unseen = len(bars), len(extras)
        return lay
    under = rows_of(extras) if extras else []
    need = max(under, default=-1) + 1
    if rows is None:
        rows, extra_rows = rows_with(bars, need, room, x_of(1.0) - x_of(0.0), scale)
    n = max(rows) + 1
    more = min(need, extra_rows if extra_rows is not None else need)
    while more and not _names_fit(n + more, room, scale):
        more -= 1
    lay.rows = shown = n
    h = min(ROW_MAX * scale, (room - GAP * scale * (n + more - 1)) / (n + more))
    if h < ROW_MIN * scale:
        h = ROW_MIN * scale
        shown = max(1, int((room + GAP * scale) // (h + GAP * scale)))
    lay.row_h, lay.shown_rows = h, shown
    if hold is None:
        hold = holds(bars, max(b.end for b in bars))
    top = height - TOP * scale
    zero, per_s = x_of(0.0), x_of(1.0) - x_of(0.0)        # (the time line is straight: worked out here, not asked 3 x a bar)
    starts: dict = {}                                     # row -> the x where its bars start (a hold stops there)
    for i, (b, r) in enumerate(zip(bars, rows)):
        if r >= shown:
            lay.hidden += 1
            continue
        y1 = top - r * (h + GAP * scale)
        end = b.end
        p = Placed(b, r, zero + b.start * per_s, zero + end * per_s, y1 - h, y1)
        if b.role == KS.STATE:
            p.key = p.x1
            p.hold = zero + hold.get(i, end) * per_s
        elif b.instant:
            p.x0, p.x1 = p.x0 - 1.5 * scale, p.x0 + 1.5 * scale
        else:
            p.x1 = max(p.x1, p.x0 + 2 * scale)
        starts.setdefault(r, []).append(p.x0)
        lay.placed.append(p)
    for b, k in zip(extras, under):
        if k >= more:
            lay.unseen += 1
            continue
        y1 = top - (n + k) * (h + GAP * scale)
        x0 = zero + b.start * per_s
        lay.extras.append(Placed(b, n + k, x0, max(zero + b.end * per_s, x0 + 2 * scale), y1 - h, y1))
    for row in starts.values():
        row.sort()
    for p in lay.placed:
        if p.hold is not None:
            row, n = starts[p.row], bisect_right(starts[p.row], p.key + 0.5)
            if n < len(row):
                p.hold = min(p.hold, row[n])
            if p.hold - p.key < 1.0:
                p.hold = None
    return lay


def _hit_states(lay: Layout, x: float, y: float):
    """KEY first (the nearest one; of two on one spot the later in the list), then the parts of the bars."""
    s = lay.scale
    row = [p for p in lay.placed if p.y0 <= y <= p.y1]
    moves = [p.x0 for p in row if p.bar.is_key and not p.bar.instant]
    keys = [(abs(p.key - x), -n, p) for n, p in enumerate(row) if p.key is not None and abs(p.key - x) <= s * (
        KEY_HIT_NEXT if x > p.key and any(abs(x0 - p.key) < 1.0 for x0 in moves) else KEY_HIT)]
    if keys:
        return min(keys)[2], KEY
    for p in reversed(row):
        slack = 3 * s if p.bar.instant else 1
        if not (p.x0 - slack <= x <= p.x1 + slack) or (p.bar.is_key and p.bar.instant):
            continue
        if p.bar.instant:
            return p, BODY
        if p.bar.is_key:
            if x <= p.x0 + START_W * s:
                return p, START
            if handle(p, s) and x <= p.x0 + (START_W + HANDLE_W) * s:
                return p, SCRUB
            return p, KEY                                 # its move: dragging it drags its key
        if x >= p.x1 - END_W * s:
            return p, END
        if handle(p, s) and x <= p.x0 + HANDLE_W * s:
            return p, SCRUB
        return p, BODY
    for p in reversed(lay.extras):
        if p.y0 <= y <= p.y1 and p.x0 - 1 <= x <= p.x1 + 1:
            if END in p.bar.grips and x >= p.x1 - END_W * s:
                return p, END
            return p, START if START in p.bar.grips and x <= p.x0 + START_W * s else BODY
    return None


def handle(p: Placed, scale: float = 1.0) -> float | None:
    """The x of a step's scrub handle as States, or None when its bar is too short for one."""
    if p.bar.instant or p.width < (SCRUB_MIN + (START_W if p.bar.is_key else 0.0)) * scale:
        return None
    return p.x0 + (START_W * scale if p.bar.is_key else 0.0)


# -- a drag ------------------------------------------------------------------

def snap_key(seconds: float, ends, playhead: float | None, fps: int, px_per_s: float, scale: float = 1.0,
             free: bool = False) -> float:
    """Where a dragged key lands: half seconds, the ends of bars and the playhead, whichever is nearest within
    ``SNAP_PX`` (an end before a half second beside it); ``free`` (Shift): the whole frame under the mouse."""
    want = max(0.0, seconds)
    if free:
        return whole_frames(want, fps)
    half = math.floor(want * 2.0 + 0.5) / 2.0
    marks = [(abs(t - want) * px_per_s, 0, t) for t in (*ends, *(() if playhead is None else (playhead,)))]
    marks.append((abs(half - want) * px_per_s, 1, half))
    dist, _n, t = min(marks)
    return t if dist <= SNAP_PX * scale else whole_frames(want, fps)


def ends_of(bars: list[Bar], skip: int | None = None) -> list[float]:
    """What a key snaps to: the starts and ends of every bar but ``skip``."""
    return sorted({round(t, 6) for b in bars if b.index != skip for t in (b.start, b.end)})


def start_plan(spans, index: int, frame: int) -> KS.Plan:
    """The move into state ``index`` starts on ``frame``: between where the state before it ended and one frame before
    its key."""
    spans = list(spans)
    me = next(s for s in spans if s.index == index)
    lo = min(KS.lowest(me, spans), me.f1 - 1)
    return KS.Plan(f0=min(max(frame, lo), me.f1 - 1), f1=me.f1)


def end_plan(spans, index: int, frame: int) -> KS.Plan:
    """What plays (``index``) lasts to ``frame``: at least one frame, never over the next one that moves the same; a
    move that started at its end, or that it comes into, starts at the new end."""
    was = {s.index: s for s in spans}
    me = was[index]
    hi = None
    for o in was.values():
        if o.index == index or not KS.related(me, o):
            continue
        if o.role == KS.PLAY:
            stop = o.f0 if o.f0 >= me.f1 else None
        else:
            stop = (o.f1 if o.instant else o.f1 - 1) if o.f1 >= me.f1 and (o.instant or o.f1 > me.f1) else None
        if stop is not None:
            hi = stop if hi is None else min(hi, stop)
    f1 = max(frame if hi is None else min(frame, hi), me.f0 + 1)
    new = replace(me, f1=f1)
    out = KS.Plan(f0=me.f0, f1=f1)
    for i, o in was.items():
        if i == index or not KS.related(me, o) or o.role != KS.STATE or o.instant or o.f1 <= f1:
            continue
        if o.f0 == me.f1:
            f0 = KS.ended(o, [new if k == index else s for k, s in was.items()])
        elif me.f1 < o.f0 < f1:
            f0 = f1
        else:
            continue
        if f0 != o.f0:
            out.spans[i] = (f0, o.f1)
    return out


def previewed(bars: list[Bar], result, new: Bar | None = None, index: int | None = None) -> list[Bar]:
    """The bars as an edit would leave them. ``result``: ``blender/key_states``' ``Result`` of a preview. ``index``:
    the row of the step that is dragged; ``new``: a step that is not there yet (its ``index`` becomes ``KS.NEW``; on a
    key that takes it, that key's row). Every bar keeps the row number it has now."""
    if new is not None and result.replaced:
        index, new = result.index, replace(new, index=result.index)
        bars = [new if b.index == index else b for b in bars]
    n = max([b.index for b in bars] + [index if index is not None else -1, result.index, *result.changed]) + 2
    rows = [i for i in range(n) if new is None or result.replaced or i != n - 1]      # rows before, in their new order
    if new is not None and not result.replaced:
        rows.insert(result.index, KS.NEW)
        bars = [*bars, replace(new, index=KS.NEW)]
        index = KS.NEW
    elif index is not None and rows.index(index) != result.index:
        rows.remove(index)
        rows.insert(result.index, index)
    times = {rows[k]: v for k, v in result.changed.items()}
    times[index] = (result.start, result.end)
    return [replace(b, start=times[b.index][0], duration=max(0.0, times[b.index][1] - times[b.index][0]))
            if b.index in times else b for b in bars]


def short(seconds: float) -> str:
    """3.0 -> "3 s", 3.52 -> "3.52 s"."""
    return f"{seconds:.2f}".rstrip("0").rstrip(".") + " s"


def key_words(label: str, role: str, start: float, end: float, instant: bool = False) -> str:
    """What is said beside the mouse: "Lifted at 3.5 s · the move takes 1.5 s", "Orbit 90° from 6 s · 2 s"."""
    if role == KS.PLAY:
        return f"{label} from {short(start)} · {short(end - start)}"
    if role == KS.STATE and not instant:
        return f"{label} at {short(end)} · the move takes {short(end - start)}"
    return f"{label} at {short(end if role == KS.STATE else start)}"


def scroll_px(x: float, width: float, pressed: float, scale: float = 1.0) -> float:
    """How far (px, + = to later) one tick of a drag scrolls the time line when the mouse is at ``x``: near its right
    or left side or past it, and only when it was moved that way since the press at ``pressed``."""
    edge = EDGE_PX * scale
    if x > width - edge and x > pressed + 3 * scale:
        return min(x - (width - edge), 2 * edge) * 0.4
    if x < edge and x < pressed - 3 * scale:
        return -min(edge - x, 2 * edge) * 0.4
    return 0.0
