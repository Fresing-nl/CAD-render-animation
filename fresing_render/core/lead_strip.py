"""The edit window's strip of bars (task 0572c; study 0572 picks 2, 3, 4, 7, 10) – no Blender.

One bar per row of the selected lead motion on a 0–100 % strip – a joint row's bar too (pick 2) – in the rows' order,
one lane each, under a ruler (0 / 25 / 50 / 75 / 100 %). The lead motion's named stops are ticks on the ruler, the
places where no bar runs ("Pause") a light band, the slider's "Now" a line across. All sizes are in pixels at UI
scale 1 and multiplied by ``scale``; y counts up from the region's bottom (Blender's ``POST_PIXEL``).

Hit parts: ``START`` / ``END`` = a bar's ends (``END_PX`` wide, inside the bar, never both on a short bar),
``BODY`` = the rest of the bar, ``STOP`` = a stop's tick on the ruler (a drag moves the stop), ``RULER`` = the rest of
the ruler (a drag there moves the slider – the model follows). A bar of 0 % is drawn ``MIN_PX`` wide, so it can be
seen and grabbed.

Drag (``dragged``): a body moves the bar as it is, kept inside 0–100 %; an end moves that end, the bar at least
``MIN_W`` % wide. Whole per cent while dragging (``STEP``); with Shift an end or a start goes to the nearest other bar
start / end, stop or quarter within ``SNAP_PX``.
"""

from __future__ import annotations

from dataclasses import dataclass, field

RULER_H = 22          # px: the ruler with its numbers and the stop ticks
LANE_H = 20           # px: one bar's lane
LANE_GAP = 3          # px between lanes
LANE_MIN = 9          # px: lanes squeeze down to this before the strip scrolls (names left out below 14)
PAD_X = 14            # px left / right of 0 % and 100 %
HINT_H = 20           # px: the hover / help line at the bottom of the strip
END_PX = 6            # px: a bar's end handle
MIN_W = 1.0           # %: the narrowest bar
STEP = 1.0            # %: a drag moves in whole per cent
SNAP_PX = 8           # px: Shift snaps within this
MIN_PX = 4            # px: the narrowest drawn bar (a bar of 0 %, e.g. a jump recorded by a click)
STOP_PX = 5           # px each side of a stop's tick that grabs it
STOP_H = 9            # px: a stop's tick, from the ruler's bottom up

BODY, START, END, RULER, STOP = "body", "start", "end", "ruler", "stop"


@dataclass
class Bar:
    index: int                 # the row's index in the lead motion
    start: float
    end: float
    label: str
    child: bool = False        # a row that runs another lead motion
    bad: str = ""              # the row's problem (drawn red, the sentence in the hover line)
    selected: bool = False


@dataclass
class Placed:
    bar: Bar
    x0: float
    x1: float
    y0: float
    y1: float


@dataclass
class Layout:
    width: float
    height: float
    scale: float
    lane_h: float
    placed: list = field(default_factory=list)
    hidden: int = 0            # lanes that did not fit (the strip says so)
    stops: list = field(default_factory=list)      # [(index, at %)] of the stops' ticks

    @property
    def left(self) -> float:
        return PAD_X * self.scale

    @property
    def right(self) -> float:
        return self.width - PAD_X * self.scale

    def x_of(self, pct: float) -> float:
        return self.left + (self.right - self.left) * float(pct) / 100.0

    def pct_of(self, x: float) -> float:
        return (float(x) - self.left) * 100.0 / max(1.0, self.right - self.left)

    def px_per_pct(self) -> float:
        return (self.right - self.left) / 100.0

    @property
    def ruler(self) -> tuple:
        """(y0, y1) of the ruler: the top of the region."""
        return self.height - RULER_H * self.scale, self.height

    @property
    def names(self) -> bool:
        return self.lane_h >= 14 * self.scale


def layout(bars, width: float, height: float, scale: float = 1.0, stops=()) -> Layout:
    """Where each bar goes: lane k under the ruler, lanes squeezed to fit (not below ``LANE_MIN``). ``stops``: the
    stops' places in % (their ticks on the ruler, in this order)."""
    n = len(bars)
    room = height - (RULER_H + HINT_H) * scale
    lane = LANE_H * scale
    if n and n * (lane + LANE_GAP * scale) > room:
        lane = max(LANE_MIN * scale, room / n - LANE_GAP * scale)
    lay = Layout(width, height, scale, lane, stops=[(k, float(a)) for k, a in enumerate(stops)])
    y = height - RULER_H * scale - LANE_GAP * scale
    for b in bars:
        if y - lane < HINT_H * scale - 1e-6:            # (a lane squeezed to exactly the room left fits)
            lay.hidden += 1
            continue
        a, e = sorted((float(b.start), float(b.end)))   # a row typed with Starts at after Ends at: its window
        x0, x1 = lay.x_of(a), lay.x_of(e)
        if x1 - x0 < MIN_PX * scale:                    # a bar of (nearly) 0 %: still to be seen and grabbed
            m = (x0 + x1) / 2
            x0, x1 = m - MIN_PX * scale / 2, m + MIN_PX * scale / 2
        lay.placed.append(Placed(b, x0, x1, y - lane, y))
        y -= lane + LANE_GAP * scale
    return lay


def hit(lay: Layout, x: float, y: float):
    """(Placed or None, part) under the mouse, or None; for a stop's tick (the stop's index, ``STOP``)."""
    r0, r1 = lay.ruler
    if r0 <= y <= r1 and lay.left - END_PX * lay.scale <= x <= lay.right + END_PX * lay.scale:
        if y <= r0 + (STOP_H + 2) * lay.scale:          # a stop's tick: the nearest within STOP_PX
            best = None
            for k, at in lay.stops:
                d = abs(lay.x_of(at) - x)
                if d <= STOP_PX * lay.scale and (best is None or d < best[0]):
                    best = (d, k)
            if best is not None:
                return best[1], STOP
        return None, RULER
    e = END_PX * lay.scale
    for p in lay.placed:
        if not (p.y0 <= y <= p.y1):
            continue
        if not (p.x0 - e * 0.5 <= x <= p.x1 + e * 0.5):
            continue
        w = p.x1 - p.x0
        if w >= 3 * e:                       # room for both ends and a body
            if x <= p.x0 + e:
                return p, START
            if x >= p.x1 - e:
                return p, END
            return p, BODY
        # a short bar: its right end only (a bar can always be made wider)
        return p, END if x >= p.x0 + w * 0.5 else BODY
    return None


def snap_points(bars, index: int, stops=()) -> list:
    """Where Shift snaps to: the other bars' starts and ends, the stops, the quarters."""
    out = {0.0, 25.0, 50.0, 75.0, 100.0}
    for b in bars:
        if b.index != index:
            out.update((float(b.start), float(b.end)))
    out.update(float(s) for s in stops)
    return sorted(out)


def _snap(v: float, points, px_per_pct: float, scale: float = 1.0) -> float | None:
    """The point within ``SNAP_PX`` (screen px at UI scale 1) of ``v``, or None."""
    best = None
    for p in points:
        d = abs(p - v) * px_per_pct
        if d <= SNAP_PX * scale and (best is None or d < best[0]):
            best = (d, p)
    return best[1] if best else None


def _place(v: float, shift: bool, points, px_per_pct: float, scale: float) -> float:
    """Shift: the nearest point in reach; else (and when none is in reach) whole per cent."""
    p = _snap(v, points, px_per_pct, scale) if shift else None
    return p if p is not None else round(v / STEP) * STEP


def dragged(start: float, end: float, part: str, d_pct: float, shift: bool = False, points=(),
            px_per_pct: float = 1.0, scale: float = 1.0) -> tuple[float, float]:
    """The bar's new (start, end) after the mouse moved ``d_pct`` % since the press: whole per cent (Shift: the nearest
    other bar's end, stop or quarter in reach), always inside 0–100 % and at least ``MIN_W`` wide when an end moved."""
    s0, e0 = sorted((float(start), float(end)))
    w = e0 - s0
    if part == BODY:
        s = s0 + d_pct
        a = _snap(s, points, px_per_pct, scale) if shift else None
        b = _snap(s + w, points, px_per_pct, scale) if shift and a is None else None
        if a is not None:
            s = a
        elif b is not None:
            s = b - w
        else:
            s = round(s / STEP) * STEP
        s = min(max(s, 0.0), 100.0 - w)
        return round(s, 3), round(s + w, 3)
    if part == START:
        s, e = min(_place(s0 + d_pct, shift, points, px_per_pct, scale), e0 - MIN_W), e0
        if s < 0.0:                                     # a bar under 1 % at 0 %: its end goes along
            s, e = 0.0, max(e0, MIN_W)
        return round(s, 3), round(e, 3)
    if part == END:
        s, e = s0, max(_place(e0 + d_pct, shift, points, px_per_pct, scale), s0 + MIN_W)
        if e > 100.0:                                   # a bar under 1 % at 100 %: its start goes along
            s, e = min(s0, 100.0 - MIN_W), 100.0
        return round(s, 3), round(e, 3)
    return s0, e0


def stop_dragged(at: float, d_pct: float, shift: bool = False, points=(), px_per_pct: float = 1.0,
                 scale: float = 1.0) -> float:
    """A stop's new place after the mouse moved ``d_pct`` % since the press: whole per cent inside 0–100 %, Shift
    snaps to the bars' ends and the quarters in reach."""
    v = _place(float(at) + d_pct, shift, points, px_per_pct, scale)
    return round(min(max(v, 0.0), 100.0), 3)


def bar_text(name: str, a: float, b: float, unit=None) -> str:
    """The words on a bar: "Boom up · 0 → 100 %" (a child), "Boom · 0° → 30°" (a joint, through ``unit``)."""
    if unit is None:
        return f"{name} · {a:.0f} → {b:.0f} %"
    return f"{name} · {unit(a)} → {unit(b)}"


def hover_text(bar: Bar) -> str:
    """The hover line: the bar's words, its window, or its problem."""
    if bar.bad:
        return bar.bad
    return f"{bar.label}   runs {bar.start:.0f}–{bar.end:.0f} % of the slider"
