"""Key states: the rules for putting things on the time line, pose to pose (task 0856a, study 0601 section 3).

No Blender here, no words about projects: ``drop``, ``move`` and ``remove`` take the animation's steps as ``Span``s and
answer which of them get which frames. ``blender/key_states.py`` reads the steps, asks here, and writes.

**A state at a moment is an ordinary step whose END is that moment**; the move into it starts at the state before it on
the same track. Nothing new is saved. Everything is counted in the film's frames (frame 1 = 0 s, the frame Build puts a
key on): two states on one frame are one key, and half a frame never makes two steps overlap.

Roles
    STATE   arrives at its moment (a pose, a camera, a view at 60 %): a move leads to it
    PLAY    starts at its moment and has a length of its own (a program, a whole lead motion)
    MARK    happens at its moment; no track, no neighbours (Show, Hide, a screen)

Tracks are paths, written as tuples: ``("motion",)``, ``("motion", <joint>)``, ``("camera",)``, ``("xview", <view>)`` …
Two steps are **related** when they can move the same thing: their tracks are the same or one lies under the other (a
pose and one joint), or one ``covers`` the other's track (a pose or Back to CAD puts every part back, so it covers the
exploded views). Related steps never
overlap. One exception keeps "the pose and the view arrive together" possible: a step and one it covers may end on the
same frame; the covered one then starts at least one frame later, so that Build works it out last.

The three write rules
    drop at t       a new step ending at t; a related move that runs through t starts at t from now on (its end stays);
                    on a key of the same track: that key takes the new state
    move a key      its move ends earlier / later, the next one starts there; it stops at its neighbours
    remove a key    the next move starts where the removed one started
"""

from __future__ import annotations

import math
import struct
from dataclasses import dataclass, field, replace

from . import step_times as T

STATE, PLAY, MARK = "STATE", "PLAY", "MARK"
FILL, OWN = "FILL", "OWN"          # the move into a state: the whole gap | its own seconds, held before
FIRST = 1                          # the film's first frame
NEW = -1                           # ``Span.index`` of a step that is not in the list yet


@dataclass(frozen=True)
class Span:
    """One switched-on step on the time line."""
    index: int                     # its row in the steps list
    role: str
    track: tuple                   # () = none (a mark)
    f0: int                        # the frames of its start and end, as Build rounds them
    f1: int
    covers: tuple = ()             # tracks (and everything under them) it moves as well
    instant: bool = False          # a state without a move into it (a camera cut)
    own: bool = False              # its move keeps its length when it is dragged (task 0856e: at real speed)

    @property
    def at(self) -> int:
        """The frame the user puts it on: a state's end, anything else's start."""
        return self.f1 if self.role == STATE else self.f0


@dataclass
class Plan:
    """What an edit does. ``refused`` set: nothing."""
    refused: str = ""              # one of the reasons below
    by: int | None = None          # the step the refusal is about
    free: int = 0                  # frames there were for it (a PLAY that is too long)
    f0: int = 0                    # the step itself
    f1: int = 0
    onto: int | None = None        # a drop on this key: it takes the new state
    spans: dict = field(default_factory=dict)      # index -> (f0, f1) of every OTHER step that changes


PLAYS = "PLAYS"                    # something plays there
TOO_LONG = "TOO_LONG"              # it does not fit before the next one
SAME_MOMENT = "SAME_MOMENT"        # a related step of another track arrives on that very frame
NO_ROOM = "NO_ROOM"                # between its neighbours there is no frame left


# ---------------------------------------------------------------------------
# frames
# ---------------------------------------------------------------------------

def frame_of(seconds: float, fps: int) -> int:
    """The frame Build puts a moment on (the same sum as ``animation.frame_of``)."""
    return FIRST + int(round(max(0.0, seconds) * fps))


def frames_of(start: float, duration: float, fps: int, keyed: bool = False) -> tuple[int, int]:
    """The frames Build puts a step's start and end on. Blender keeps both numbers in 32 bits: 28.2 + 1.5 s end just
    past a half frame there, and exactly on it in 64 bits – one frame of difference. ``keyed``: its last key lies at
    the very moment (a program, a sequence), so what follows starts on the next whole frame."""
    a, d = struct.unpack("2f", struct.pack("2f", start, duration))
    if keyed:
        return frame_of(a, fps), max(frame_of(a, fps), FIRST + math.ceil((max(0.0, a) + d) * fps - 1e-3))
    return frame_of(a, fps), frame_of(a + d, fps)


def nearest_frame(seconds: float, fps: int) -> int:
    """The frame of a moment the user picks: half a frame goes up, always (``round`` goes to the even one)."""
    return FIRST + int(max(0.0, seconds) * fps + 0.5 + 1e-6)


def seconds_of(frame: int, fps: int) -> float:
    return round((frame - FIRST) / fps, 4)


# ---------------------------------------------------------------------------
# which steps meet
# ---------------------------------------------------------------------------

def under(track: tuple, top: tuple) -> bool:
    return bool(track and top) and track[:len(top)] == top


def covers(a: Span, b: Span) -> bool:
    return any(under(b.track, c) for c in a.covers)


def related(a: Span, b: Span) -> bool:
    if not a.track or not b.track:
        return False
    return under(a.track, b.track) or under(b.track, a.track) or covers(a, b) or covers(b, a)


def meet(a: Span, b: Span) -> bool:
    """Do two related steps overlap in time in a way Build cannot play?"""
    if not related(a, b):
        return False
    if a.instant or b.instant:                                 # a cut in the middle breaks the other off
        cut, o = (a, b) if a.instant else (b, a)
        return o.f0 < cut.f1 < o.f1
    if min(a.f1, b.f1) <= max(a.f0, b.f0):
        return False
    if a.role == b.role == STATE and a.f1 == b.f1:
        return not ((covers(a, b) and b.f0 > a.f0) or (covers(b, a) and a.f0 > b.f0))
    return True


def ended(me: Span, others) -> int:
    """Where the last related step before state ``me`` ended (the film's first frame when there is none)."""
    return max((o.f1 for o in others if o.index != me.index and o.f1 < me.f1 and related(me, o)), default=FIRST)


def lowest(me: Span, others) -> int:
    """The first frame the move into state ``me`` may start on: ``ended``, and after the one that covers it when the
    two arrive together."""
    others = list(others)
    return max([ended(me, others)] + [o.f0 + 1 for o in others if o.index != me.index and o.role == STATE
                                      and o.f1 == me.f1 and covers(o, me)])


def _refuse(why: str, by: int | None = None, free: int = 0) -> Plan:
    return Plan(refused=why, by=by, free=free)


def _tuck(now: dict) -> int | None:
    """A covered state arriving together with the one that covers it starts after it. Returns the step that has no
    frame left for that, or None."""
    for c in list(now.values()):
        if c.role != STATE or not c.covers:
            continue
        for i, u in list(now.items()):
            if i != c.index and u.role == STATE and not u.instant and u.f1 == c.f1 and covers(c, u) and u.f0 <= c.f0:
                if c.f0 + 1 >= u.f1:
                    return i
                now[i] = replace(u, f0=c.f0 + 1)
    return None


def _done(me: Span, was: dict, now: dict, onto: int | None = None) -> Plan:
    tight = _tuck(now)
    if tight is not None:
        return _refuse(NO_ROOM, tight if tight != me.index else None)
    out = Plan(onto=onto)
    if me.index in now:
        out.f0, out.f1 = now[me.index].f0, now[me.index].f1
    out.spans = {i: (s.f0, s.f1) for i, s in now.items()
                 if i != me.index and i in was and (s.f0, s.f1) != (was[i].f0, was[i].f1)}
    return out


# ---------------------------------------------------------------------------
# the three edits
# ---------------------------------------------------------------------------

def key_at(spans, track: tuple, frame: int) -> Span | None:
    """The state of this very track on ``frame``."""
    return next((s for s in spans if s.role == STATE and s.track == track and s.f1 == frame), None)


def drop(spans, new: Span, frame: int, length: int = 0, mode: str = FILL) -> Plan:
    """Put ``new`` on ``frame``. ``length``: its own frames (a play's; a state's with ``mode`` OWN)."""
    frame = max(FIRST, frame)
    if new.role == MARK:
        return Plan(f0=frame, f1=frame)
    if new.role == PLAY:
        return _drop_play(spans, replace(new, f0=frame, f1=frame + max(0, length)))
    if not new.instant:
        frame = max(frame, FIRST + 1)                          # (a move needs a frame)
    old = key_at(spans, new.track, frame)
    was = {s.index: s for s in spans if old is None or s.index != old.index}
    me = replace(new, index=old.index if old is not None else NEW, f0=frame, f1=frame)
    for o in was.values():
        if not related(me, o):
            continue
        if o.role == PLAY and (o.f0 < frame < o.f1 or (frame == o.f1 > o.f0 and not me.instant)):
            return _refuse(PLAYS, o.index)
        if o.role == STATE and o.f1 == frame and not (covers(o, me) or covers(me, o)):
            return _refuse(SAME_MOMENT, o.index)
    if not me.instant:
        lo = lowest(me, was.values())
        if lo >= frame:
            return _refuse(NO_ROOM)
        if old is not None and not old.instant and old.f1 > old.f0:      # the key keeps the move it had
            lo = max(lo, old.f0)
        elif mode == OWN:
            lo = max(lo, frame - max(1, length))
        me = replace(me, f0=lo)
    now = dict(was)
    now[me.index] = me
    for i, o in was.items():
        if related(me, o) and o.role == STATE and o.f0 < frame < o.f1:
            now[i] = replace(o, f0=frame)
    return _done(me, was, now, old.index if old is not None else None)


def _drop_play(spans, me: Span) -> Plan:
    was = {s.index: s for s in spans}
    now = dict(was)
    now[me.index] = me
    end = None                                                 # (the first thing in its way, the frame it may last to)
    for i, o in was.items():
        if not related(me, o):
            continue
        if o.role == PLAY:
            if o.f0 <= me.f0 < o.f1:
                return _refuse(PLAYS, i)
            if o.f0 > me.f0:
                end = min(end or (o.f0, i), (o.f0, i))
        elif o.f1 > me.f0:
            stop = o.f1 if o.instant else o.f1 - 1
            end = min(end or (stop, i), (stop, i))
            if o.f0 < me.f1:
                now[i] = replace(o, f0=me.f1)
    if end is not None and me.f1 > end[0]:
        return _refuse(TOO_LONG, end[1], end[0] - me.f0)
    return _done(me, was, now)


def bounds(spans, index: int) -> tuple[int, int | None]:
    """(first, last) frame a step can be moved to between its neighbours; last None = no end."""
    was = {s.index: s for s in spans}
    me = was[index]
    if me.role == MARK or not me.track:
        return FIRST, None
    lo, hi = FIRST, None
    for o in was.values():
        if o.index == index or not related(me, o):
            continue
        if me.role == STATE:
            if o.f1 < me.f1 or (o.role == PLAY and o.f1 == me.f1 > o.f0):      # (a cut as an orbit ends)
                lo = max(lo, o.f1 + (0 if me.instant and o.role == PLAY else 1))
            elif o.role == PLAY and o.f0 >= me.f1:
                hi = min(hi or o.f0, o.f0)
            elif o.role == STATE and o.f1 > me.f1:
                hi = min(hi or o.f1 - 1, o.f1 - 1)
        else:
            if o.f1 <= me.f0:
                lo = max(lo, o.f1)
            elif o.f0 >= me.f1 or (o.role == STATE and o.f1 > me.f1):
                stop = (o.f0 if o.role == PLAY or o.instant else o.f1 - 1) - (me.f1 - me.f0)
                hi = min(stop if hi is None else hi, stop)
    if me.role == STATE and not me.instant:
        lo = max(lo, FIRST + 1)
    return lo, hi


def move(spans, index: int, frame: int, end_of=None) -> Plan:
    """Drag a step to ``frame`` (a state's end, a play's or a mark's start). ``end_of(frame)``: the frame a play ends on
    when it starts there (1.5 s are 37 or 38 frames at 25 fps, by where they start); None: as long as it is now."""
    was = {s.index: s for s in spans}
    me = was[index]
    lo, hi = bounds(spans, index)
    if hi is not None and hi < lo:
        return _refuse(NO_ROOM)
    frame = max(frame, lo) if hi is None else min(max(frame, lo), hi)
    if me.role != STATE:
        end_of = end_of or (lambda f: f + me.f1 - me.f0)
        if hi is not None and end_of(frame) > hi + me.f1 - me.f0:
            frame -= 1                                         # (its last half frame does not fit)
            if frame < lo:
                return _refuse(NO_ROOM)
        new = replace(me, f0=frame, f1=max(frame, end_of(frame)))
    elif me.instant:
        new = replace(me, f0=frame, f1=frame)
    else:
        new = replace(me, f1=frame)
        start = lowest(new, was.values())
        if me.own or me.f0 != lowest(me, was.values()):        # held before it: it keeps its own time
            start = max(start, frame - (me.f1 - me.f0))
        if start >= frame:
            return _refuse(NO_ROOM)
        new = replace(new, f0=start)
    now = dict(was)
    now[index] = new
    if me.track:
        for i, o in was.items():
            if i == index or not related(me, o) or o.role != STATE or o.instant or o.f1 <= new.f1:
                continue
            if o.f0 == me.f1 and o.f1 > me.f1:                 # it started at this key
                now[i] = replace(o, f0=ended(o, [new if k == index else s for k, s in was.items()]))
            elif o.f1 >= me.f1 and me.f1 <= o.f0 < new.f1:     # it was held; the key comes into its move
                now[i] = replace(o, f0=new.f1)
            elif o.f1 == me.f1 and o.f0 < new.f1:              # they arrived together; this one now comes first
                now[i] = replace(o, f0=new.f1)
    return _done(new, was, now)


def remove(spans, index: int) -> Plan:
    was = {s.index: s for s in spans}
    me = was.pop(index)
    now = dict(was)
    if me.track:
        for i, o in was.items():
            if not related(me, o) or o.role != STATE or o.instant:
                continue
            if o.f0 == me.f1 and o.f1 > me.f1:
                now[i] = replace(o, f0=max(me.f0, ended(o, was.values())))
            elif o.f1 == me.f1 and covers(me, o) and o.f0 == me.f0 + 1:       # it had stood back a frame for it
                now[i] = replace(o, f0=lowest(o, was.values()))
    return _done(me, was, now)


# ---------------------------------------------------------------------------
# the steps' own rules (Starts after / with the one above, Lasts to the end / as the one above)
# ---------------------------------------------------------------------------

def settle(steps: list, want: dict, fps: int, free_length=(), touched=()) -> tuple[list, list]:
    """Which rules must give way so that every step has the times it should have.

    ``steps``: ``step_times.Step`` per row, top to bottom, as they are after the edit. ``want``: row -> (start,
    duration) in seconds, for every row that counts. ``free_length``: rows whose length may follow (a step that lasts
    to the end of the film does just that). ``touched``: rows the edit changes itself (the right frame is enough).
    A rule that still gives the right time stays. Returns (the steps with their new rules and typed times,
    [(row, "start" | "length")] of the rules that became a typed time)."""
    steps = [replace(s) for s in steps]
    for i, (start, dur) in want.items():                       # what is typed already is typed right
        if T.start_rule_of(steps[i]) in (T.AT, T.STATE):       # (which state is before it goes by where it is)
            steps[i].start = start
        if T.length_rule_of(steps[i]) == T.OWN and not steps[i].instant:
            steps[i].duration = dur
    gone = []

    def same(i: int, t: T.Times, end: bool) -> bool:
        start, dur = want[i]
        off = t.end - start - dur if end else t.start - start
        return (i in touched or abs(off) < 1e-3) and \
            frames_of(t.start, t.duration, fps)[end] == frames_of(start, dur, fps)[end]

    for _ in range(2 * len(steps) + 1):
        for i, t in enumerate(T.work_out(steps, fps)):         # the first one that is off: those under it may follow it
            if i not in want:                                  # (switched off: it is nowhere)
                continue
            start, dur = want[i]
            if not same(i, t, False) and T.start_rule_of(steps[i]) != T.AT:
                steps[i].start_rule, steps[i].start = T.AT, start
                gone.append((i, "start"))
                break
            if i not in free_length and not same(i, t, True) and \
                    T.length_rule_of(steps[i]) != T.OWN:
                steps[i].length_rule, steps[i].duration = T.OWN, dur
                gone.append((i, "length"))
                break
        else:
            break
    return steps, gone
