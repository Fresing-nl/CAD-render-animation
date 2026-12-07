"""The animation's steps as bars on Blender's time line (task 0480d, study 0480 picks D + E) – no Blender here.

``blender/anim_bars.py`` draws what ``lay_out`` gives and asks ``hit`` where a press landed; ``ops_anim_bars.py`` moves
and stretches a step with ``moved`` / ``stretched`` / ``snap``. Everything is in pixels of the time line's region
(x to the right, y up from its bottom, as Blender's ``gpu`` draws) and seconds of the animation.

The drawing test of task 0480d: the app's time line is short (71 px of region at 100 %; the frame numbers take 22 px
at its top, the step markers with their names ~29 px at its bottom: 20 px for the bars, two rows with names), so the bars are packed into as few rows as their times allow: a
step goes into the first row where it overlaps no other bar, in the list's order. Steps that play one after another share a
row; steps that play together get rows of their own. When even rows of ``ROW_MIN`` px do not fit, the rows that fit
are drawn and ``Layout.hidden`` says how many steps are left out (the time line then asks to be made taller).
"""

from __future__ import annotations

import math

from dataclasses import dataclass, field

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

# what a step whose length is not its own says when its end is dragged (CLAUDE.md: refuse in words)
FIXED_LENGTH = {
    "GCODE": "A G-code step lasts as its program: change the program or its speed in the step",
    "SEQUENCE": "An Assembly sequence lasts as its parts: change Time per part in the step",
}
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
