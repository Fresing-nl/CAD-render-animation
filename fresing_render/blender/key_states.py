"""Key states in the project: put a pose, a camera, a view … on the time line at a moment, drag it, take it off (task
0856a, study 0601; the rules without Blender: ``core/key_states.py``; for the tasks that build on it:
tasks/0856/KEYS-API.md).

    thing = key_states.pose("Lifted")
    key_states.preview(scene, anim, thing, 3.0)     # what a drop would do (the ghost bar): nothing is written
    key_states.drop(scene, anim, thing, 3.0)        # an ordinary Go to pose step that ends at 3.0 s
    key_states.move(scene, anim, index, 4.2)        # drag its key
    key_states.remove(scene, anim, index)
    key_states.keys(scene, anim)                    # every step as the bars draw it

Each answers a ``Result``; a refusal writes nothing and says why in plain words. **No undo step is made here**: the
button (an operator with ``UNDO``) or the drag's release makes the one step. Nothing new is saved: a key state is an
ordinary step with "At a time" and its own time, and every step kind says itself what it is and on which track
(``steps.OnTimeLine``).
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from ..core import key_states as core
from ..core import step_times
from . import animation, steps

FILL, OWN = core.FILL, core.OWN


# ---------------------------------------------------------------------------
# what can be put on the time line
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Thing:
    """A step that is not there yet: its kind and the settings that differ from a new step's (``FRAnimBlock``)."""
    kind: str
    settings: dict = field(default_factory=dict)
    seconds: float | None = None    # how long it plays / its own time (None: the kind's; a program's is read)
    first_cuts: bool = False        # a camera on the film's first frame cuts to it: there is nothing to fly from


def pose(name: str) -> Thing:
    return Thing("POSE", {"pose": name})


def home() -> Thing:
    """The machine as the CAD file has it."""
    return Thing("CAD", {"cad_whole": True})


def camera(cam, cut: bool | None = None) -> Thing:
    """A saved camera: it flies there (``cut`` None: at the film's very start it cuts), or cuts to it."""
    return Thing("CAMERA", {"camera_mode": "CUT" if cut else "MOVE", "camera": cam}, first_cuts=cut is None)


def orbit(angle: float | None = None, seconds: float | None = None) -> Thing:
    return Thing("CAMERA", {"camera_mode": "ORBIT", **({} if angle is None else {"orbit_angle": angle})}, seconds)


def view(name: str, percent: float = 100.0) -> Thing:
    """An exploded view at so many %."""
    return Thing("XVIEW", {"xview": name, "xview_to": float(percent)})


def lead_to(name: str, percent: float | None = None, stop: str = "") -> Thing:
    """A lead motion's slider at a named stop or at so many %: a state."""
    return Thing("LEAD", {"lead": name, "lead_use_from": True, "lead_stop": stop,
                          **({} if percent is None else {"lead_to": float(percent)})})


def lead_whole(scene, name: str, back: bool = False, seconds: float | None = None) -> Thing:
    """A whole lead motion, 0 → 100 % (``back``: 100 → 0 %), at its own pace: it plays."""
    lm = scene.fresing.lead_motions.get(name)
    if seconds is None and lm is not None:
        seconds = float(lm.seconds)
    a, z = (100.0, 0.0) if back else (0.0, 100.0)
    return Thing("LEAD", {"lead": name, "lead_use_from": False, "lead_from": a, "lead_to": z}, seconds)


def joint(scene, name: str, value: float) -> Thing:
    """One joint at a value (radians or metres)."""
    j = scene.fresing.joints.get(name)
    return Thing("JOINT", {"joint": name, "to_dist" if j is not None and j.kind == "SLIDE" else "to_angle": value})


def program(path: str, **settings) -> Thing:
    """A G-code program; its length is read from it."""
    return Thing("GCODE", {"easing": "LINEAR", "gcode_file": path, **settings})


def show(ob, hide: bool = False) -> Thing:
    return Thing("HIDE" if hide else "SHOW", _target(ob))


def fade(ob, out: bool = True, **settings) -> Thing:
    return Thing("FADE_OUT" if out else "FADE_IN", {**_target(ob), **settings})


def _target(ob) -> dict:
    from . import build
    return {"target_uid": ob.get(build.PROP_UID, ""), "target_name": str(ob.get(build.PROP_NAME, ob.name))}


# ---------------------------------------------------------------------------
# what comes back
# ---------------------------------------------------------------------------

@dataclass
class Result:
    """What an edit did (``preview``: would do)."""
    ok: bool
    refused: str = ""               # why not, in words for the user
    index: int = -1                 # the step's row in the list (after ``remove``: the row it had)
    role: str = ""                  # STATE / PLAY / MARK
    track: tuple = ()
    start: float = 0.0              # its bar: from where its move starts …
    end: float = 0.0                # … to where it arrives (seconds)
    replaced: bool = False          # it took the place of the key that was there
    changed: dict = field(default_factory=dict)     # row -> (start, end) of every other step whose bar changes
    said: list = field(default_factory=list)        # what else the user should know, in words
    free: float = 0.0               # refused because it is too long: the seconds there are


@dataclass(frozen=True)
class Key:
    """One switched-on step as the time line shows it."""
    index: int
    kind: str
    label: str
    role: str                       # "" = its kind does not say (it cannot be dragged)
    track: tuple
    start: float
    end: float
    instant: bool                   # a cut, a Show: no bar, only its moment
    held: bool                      # a state that waits before its move: it has its own time

    @property
    def at(self) -> float:
        """The moment the user puts it on."""
        return self.end if self.role == core.STATE else self.start


# ---------------------------------------------------------------------------
# reading the steps
# ---------------------------------------------------------------------------

class _New:
    """A step that is not in the project, as the kinds' functions read one: the settings of a ``Thing`` over a new
    step's own defaults."""

    def __init__(self, thing: Thing):
        self.__dict__.update(thing.settings, kind=thing.kind)

    def __getattr__(self, name):                   # (only what is not set)
        from .props import FRAnimBlock
        p = FRAnimBlock.bl_rna.properties.get(name) if not name.startswith("__") else None
        if p is None:
            raise AttributeError(name)
        return () if p.type == "COLLECTION" else None if p.type == "POINTER" else p.default


def _span(scene, i: int, b, f0: int = 0, f1: int = 0):
    """The step on the time line, or None when its kind does not say how it sits there."""
    k = steps.get(b.kind)
    line = k.time_line if k is not None else None
    if line is None:
        return None
    role = line.role_of(scene, b)
    return core.Span(i, role, tuple(line.track_of(scene, b)), f0, f1, tuple(tuple(c) for c in line.covers_of(scene, b)),
                     role == core.STATE and k.is_instant(b))


class _Read:
    """The animation's steps, read once per edit."""

    def __init__(self, scene, anim):
        self.scene, self.anim, self.fps = scene, anim, animation.fps_of(anim)
        self.blocks = list(anim.blocks)
        self.rules = [animation._step_of(b) for b in self.blocks]
        self.times = [(t.start, t.duration) for t in step_times.work_out(self.rules)]
        self.spans, self.silent = {}, []
        for i, b in enumerate(self.blocks):
            if not self.rules[i].enabled:
                continue
            sp = _span(scene, i, b, *core.frames_of(*self.times[i], self.fps))
            if sp is None:
                self.silent.append(i)
            else:
                self.spans[i] = sp

    def label(self, i: int) -> str:
        return animation.block_label(self.blocks[i], self.scene)

    def above(self, i: int, spans: dict) -> list:
        """The steps that can move what step ``i`` moves and end before it, first to last (a pose that arrives together
        with a view is not one: the view starts from where it stood before both)."""
        me = spans[i]
        near = [s for s in spans.values() if s.index != i and core.related(s, me) and s.f1 < me.f1]
        return sorted(near, key=lambda s: (s.f1, s.f0))


def keys(scene, anim) -> list:
    """Every switched-on step as the time line shows it, in the list's order."""
    r = _Read(scene, anim)
    out = []
    for i, (start, dur) in enumerate(r.times):
        if not r.rules[i].enabled:
            continue
        sp = r.spans.get(i)
        held = sp is not None and sp.role == core.STATE and bool(sp.track) and not sp.instant and \
            sp.f0 > core.lowest(sp, r.spans.values())
        out.append(Key(i, r.blocks[i].kind, r.label(i), sp.role if sp else "", sp.track if sp else (), start,
                       start + dur, r.rules[i].instant, held))
    return out


# ---------------------------------------------------------------------------
# words
# ---------------------------------------------------------------------------

def _s(seconds: float) -> str:
    return f"{seconds:.2f}".rstrip("0").rstrip(".") + " s"


def _silent_words(kind) -> str:
    name = kind.label if kind is not None else "This step"
    return f"'{name}' does not say how it sits on the time line: use its Start and Duration in the list"


def _why(r: _Read, p: core.Plan) -> str:
    who = f"'{r.label(p.by)}'" if p.by is not None else ""
    if p.refused == core.PLAYS:
        start, dur = r.times[p.by]
        return f"{who} plays from {_s(start)} to {_s(start + dur)}: put it before or after that"
    if p.refused == core.TOO_LONG:
        return f"It is too long to fit before {who}: there are {_s(p.free / r.fps)}"
    if p.refused == core.SAME_MOMENT:
        return f"{who} arrives at that very moment and moves the same: put it a little earlier or later"
    return "There is no time left between its neighbours"


# ---------------------------------------------------------------------------
# writing
# ---------------------------------------------------------------------------

def _set(b, name: str, value) -> None:
    """Only what differs is written: some settings make Blender work the whole scene out again when they are set."""
    if getattr(b, name) != value:
        setattr(b, name, value)


class _Edit:
    """One plan turned into step times: what every row gets, which rules give way, what is said about it."""

    def __init__(self, r: _Read, plan: core.Plan, me: core.Span, seconds: float | None, gone: int | None = None):
        """``me``: the step itself (its row, or ``core.NEW``). ``seconds``: a play's own length. ``gone``: the row
        that is taken out."""
        self.r, self.said = r, []
        fps = r.fps
        rows = [i for i in range(len(r.blocks)) if i != gone]          # row in the list before, in its new order
        rules = {i: r.rules[i] for i in rows}
        self.spans = dict(r.spans)
        want = {i: r.times[i] for i in rows if r.rules[i].enabled}
        for i, (f0, f1) in plan.spans.items():
            end = r.times[i][0] + r.times[i][1]                         # (its end stays, to the hundredth)
            start = core.seconds_of(f0, fps)
            self.spans[i] = replace(self.spans[i], f0=f0, f1=f1)
            want[i] = (start, round(end - start, 4))
        if gone is not None:
            self.spans.pop(gone, None)
        else:
            start, end = core.seconds_of(plan.f0, fps), core.seconds_of(plan.f1, fps)
            old = r.spans.get(me.index)
            if old is not None:                                         # (a time that stays keeps its hundredths)
                t0, d0 = r.times[me.index]
                start = t0 if plan.f0 == old.f0 else \
                    round(t0 + (plan.f0 - old.f0) / fps, 4) if me.role == core.PLAY else start
                end = t0 + d0 if plan.f1 == old.f1 and me.role == core.STATE else end
            if me.role == core.STATE:
                dur = round(end - start, 4)
            else:
                dur = 0.0 if me.role == core.MARK else float(seconds or 0.0)
            want[me.index] = (start, dur)
            self.spans[me.index] = replace(me, f0=plan.f0, f1=plan.f1)
            if me.index == core.NEW:
                rows.append(core.NEW)
                rules[core.NEW] = step_times.Step(start, dur, instant=me.instant or me.role == core.MARK)
            else:
                rules[me.index] = replace(rules[me.index], instant=me.instant or me.role == core.MARK)
            self._order(rows, want, me.index)
        self.rows, self.want = rows, want
        # the steps' own rules: one that still gives the right time stays, any other becomes the typed time
        touched = {me.index} | set(plan.spans)
        free = [k for k, i in enumerate(rows) if i not in touched
                and step_times.length_rule_of(rules[i]) == step_times.WHOLE
                and not (i in self.spans and any(core.related(self.spans[i], self.spans[o]) for o in touched
                                                 if o in self.spans))]
        self.steps, gave = core.settle([rules[i] for i in rows], {k: want[i] for k, i in enumerate(rows) if i in want},
                                       fps, free, [k for k, i in enumerate(rows) if i in touched])
        self.times = [(t.start, t.duration) for t in step_times.work_out(self.steps)]
        pinned: dict = {}
        for k, what in gave:
            if rows[k] not in touched:
                pinned.setdefault(rows[k], []).append(what)
        for i, what in pinned.items():
            words = {"start": "“Starts” is now At a time", "length": "“Lasts” is now Own time"}
            self.said.append(f"'{r.label(i)}' stays where it was: its " + " and its ".join(words[w] for w in what))
        for k in free:
            i = rows[k]
            was, now = sum(r.times[i]), sum(self.times[k])
            if i in want and abs(was - now) > 1e-3:
                self.said.append(f"'{r.label(i)}' lasts to the end of the film: it now ends at {_s(now)}")
        self.links = []
        for i, s in self.spans.items():
            line = steps.get(r.blocks[i].kind).time_line if i != core.NEW else None
            if i == me.index or line is None or line.link is None or not s.track:
                continue
            if line.link(r.scene, r.blocks[i], [r.blocks[o.index] for o in r.above(i, r.spans)], False):
                self.links.append(i)                                    # it started where the one before left it

    def _order(self, rows: list, want: dict, me: int) -> None:
        """Build takes steps that start together in the list's order: a cut stands above the move that starts there."""
        mine = self.spans[me]
        if not mine.track:
            return
        for i, o in self.spans.items():
            if i == me or o.f0 != mine.f0 or not core.related(o, mine):
                continue
            first, second = (me, i) if (mine.f1, mine.f0) < (o.f1, o.f0) else (i, me)
            grid = core.seconds_of(mine.f0, self.r.fps)
            for k in (first, second):                                   # (the same frame, a hair apart)
                start, dur = want[k]
                if start != grid:
                    want[k] = (grid, round(max(0.0, start + dur - grid), 4))
            if rows.index(first) > rows.index(second):
                rows.remove(me)
                rows.insert(rows.index(i) + (0 if first == me else 1), me)

    def changed(self, me: int) -> dict:
        """Row after the edit -> (start, end) of every other step whose bar is another now."""
        out = {}
        for k, i in enumerate(self.rows):
            if i in (me, core.NEW) or i not in self.want:
                continue
            (s0, d0), (s1, d1) = self.r.times[i], self.times[k]
            if abs(s0 - s1) > 1e-3 or abs(s0 + d0 - s1 - d1) > 1e-3:
                out[k] = (s1, s1 + d1)
        return out

    def write(self, me: int, thing: Thing | None = None, gone: int | None = None, fresh=()) -> int:
        """Into the project, in one go. Returns the step's row. ``fresh``: rows whose link is made anew."""
        r, anim = self.r, self.r.anim
        animation._RESOLVING[0] += 1               # (no rule is worked out and nothing follows half-way)
        animation._BAKING[0] += 1
        try:
            if gone is not None:
                anim.blocks.remove(gone)
            order = list(range(len(r.blocks) if gone is None else len(r.blocks) - 1))
            now = [i if gone is None or i < gone else i + 1 for i in order]           # row -> the row it had before
            if me == core.NEW:
                b = anim.blocks.add()
                b.kind = thing.kind
                now.append(core.NEW)
            if now != self.rows:                   # (one step takes another row)
                src = now.index(me)
                dst = self.rows.index(me)
                anim.blocks.move(src, dst)
            if thing is not None:
                self._settings(anim.blocks[self.rows.index(me)], thing, me == core.NEW)
            for k, st in enumerate(self.steps):
                b = anim.blocks[k]
                if self.rows[k] in self.want:
                    _set(b, "start_rule", st.start_rule)
                    _set(b, "length_rule", st.length_rule)
                    start, dur = self.times[k]
                    if abs(b.start - start) > 1e-5:
                        b.start = start
                    if abs(b.duration - dur) > 1e-5:
                        b.duration = dur
            for i in dict.fromkeys([*self.links, *fresh]):
                b = anim.blocks[self.rows.index(i)]
                line = steps.get(b.kind).time_line
                if line.link is not None and i in self.spans:
                    line.link(r.scene, b, [anim.blocks[self.rows.index(o.index)] for o in r.above(i, self.spans)], True)
        finally:
            animation._BAKING[0] -= 1
            animation._RESOLVING[0] -= 1
        row = self.rows.index(me) if gone is None else min(gone, len(anim.blocks) - 1)
        if anim.blocks_index != max(0, row):
            anim.blocks_index = max(0, row)
        if len(anim.blocks):
            animation.timing_changed(r.scene, anim.blocks[max(0, row)])
        else:
            animation.steps_changed(r.scene, anim)
        return row

    def _settings(self, b, thing: Thing, new: bool) -> None:
        if not new:
            if b.name:                             # (its own Label told of the state that is gone)
                self.said.append(f"Its label “{b.name}” is gone with the old one")
                b.name = ""
            _set(b, "kind", thing.kind)
        for name, value in thing.settings.items():
            _set(b, name, value)
        k = steps.get(b.kind)
        if k.id == "SEQUENCE":
            import uuid
            b.seq_id = uuid.uuid4().hex[:12]       # (its own trail lines, as + gives)
        if k.time_line.read is not None:           # (what its box says about the parts or the program)
            k.time_line.read(self.r.scene, b)


# ---------------------------------------------------------------------------
# the edits
# ---------------------------------------------------------------------------

def sized(scene, anim, thing: Thing) -> Thing:
    """The thing with its length read – a program's and an Assembly sequence's follow from the file and the parts, and
    reading them takes longer than a mouse move. A drag asks once at its start and passes the answer on."""
    k = steps.get(thing.kind)
    if thing.seconds is not None or k is None or k.length == steps.LASTS or k.time_line is None or \
            k.time_line.read is None:
        return thing
    s = scene.fresing
    keep = anim.blocks_index
    animation._RESOLVING[0] += 1
    animation._BAKING[0] += 1
    b = anim.blocks.add()                          # (these two read a real step: one for a moment, then gone)
    try:
        b.kind = thing.kind
        b["_busy"] = True
        for name, value in thing.settings.items():
            _set(b, name, value)
        b.duration = 0.0
        k.time_line.read(scene, b)
        seconds = float(b.duration)
    finally:
        anim.blocks.remove(len(anim.blocks) - 1)
        animation._BAKING[0] -= 1
        animation._RESOLVING[0] -= 1
        if s.animations and anim.blocks_index != keep:
            anim.blocks_index = keep
    return replace(thing, seconds=seconds)


def _check(scene, b) -> str:
    """Why this step cannot be on the time line ("" = it can)."""
    k = steps.get(b.kind)
    if k is None or k.time_line is None:
        return _silent_words(k)
    why = k.time_line.check(scene, b) if k.time_line.check is not None else ""
    return f"{k.label}: {why}" if why else ""


def _drop(scene, anim, thing: Thing, t: float, mode: str | None, write: bool) -> Result:
    why = _check(scene, _New(thing))
    if why:
        return Result(False, why)
    k = steps.get(thing.kind)
    r = _Read(scene, anim)
    frame = core.nearest_frame(t, r.fps)
    me = _span(scene, core.NEW, _New(thing))
    if thing.first_cuts:
        old = core.key_at(r.spans.values(), me.track, frame)
        cut = old.instant if old is not None else frame == core.FIRST
        thing = replace(thing, settings={**thing.settings, "camera_mode": "CUT" if cut else "MOVE"})
        me = replace(me, instant=cut)
    if k.length != steps.LASTS:
        thing = sized(scene, anim, thing)
        if not thing.seconds or thing.seconds <= 0.0:
            return Result(False, f"{k.label}: its length cannot be read – look at the program or the parts it needs")
    line = k.time_line
    mode = mode or (FILL if line.fills and thing.seconds is None else OWN)
    seconds = thing.seconds if thing.seconds is not None else k.new_duration
    length = 0
    if me.role == core.PLAY:
        f0, f1 = core.frames_of(core.seconds_of(frame, r.fps), seconds, r.fps)
        length = f1 - f0
    elif me.role == core.STATE and mode == OWN:
        length = max(1, int(round(seconds * r.fps)))
    plan = core.drop(r.spans.values(), me, frame, length, mode)
    if plan.refused:
        return Result(False, _why(r, plan), free=plan.free / r.fps if plan.refused == core.TOO_LONG else 0.0)
    if plan.onto is not None:
        me = replace(me, index=plan.onto)
    edit = _Edit(r, plan, me, seconds)
    said = edit.said
    if me.role == core.STATE and plan.f1 > frame:
        said.append("A move needs a moment: it arrives one frame after the start. To begin the film like this, give "
                    "it a start scene")
    said += _beside(r, me, plan)
    out = Result(True, "", edit.rows.index(me.index), me.role, me.track, *_bar(edit, me.index),
                 plan.onto is not None, edit.changed(me.index), said)
    if write:
        out.index = edit.write(me.index, thing, fresh=[me.index])
    return out


def _bar(edit: _Edit, i: int) -> tuple[float, float]:
    start, dur = edit.times[edit.rows.index(i)]
    return start, round(start + dur, 4)


def _beside(r: _Read, me: core.Span, plan: core.Plan) -> list:
    """What plays at the same time and the rules cannot judge."""
    out = []
    for i in r.silent:
        f0, f1 = core.frames_of(*r.times[i], r.fps)
        if f0 < plan.f1 and f1 > plan.f0:
            out.append(f"'{r.label(i)}' does not say what it moves: check it yourself")
    for s in r.spans.values():
        if s.index == me.index or s.f0 >= plan.f1 or s.f1 <= plan.f0:
            continue
        for whole, motor in ((me, s), (s, me)):
            if whole.track == ("motion",) and motor.track[:1] == ("motor",):
                out.append(f"'{r.label(s.index)}' " + ("runs" if motor is s else "goes on") + " meanwhile: if both "
                           f"move '{motor.track[1]}', the later one takes over")
    return out


def drop(scene, anim, thing: Thing, t: float, mode: str | None = None) -> Result:
    """Put ``thing`` on the time line at ``t`` seconds (the nearest frame). ``mode``: FILL = the move into it takes the
    whole gap, OWN = ``thing.seconds``, held before that; None: what its kind does."""
    return _drop(scene, anim, thing, t, mode, True)


def preview(scene, anim, thing: Thing, t: float, mode: str | None = None) -> Result:
    """What ``drop`` would do; writes nothing. A thing whose length is read (``sized``) is given with it."""
    return _drop(scene, anim, thing, t, mode, False)


def _known(scene, anim, index: int):
    """(the steps, "") or (None, why this one cannot be moved or taken off)."""
    if not 0 <= index < len(anim.blocks):
        return None, "That step is gone"
    b = anim.blocks[index]
    k = steps.get(b.kind)
    if k is None or k.time_line is None:
        return None, _silent_words(k)
    if not b.enabled:
        return None, "This step is switched off: switch it on first"
    return _Read(scene, anim), ""


def _move(scene, anim, index: int, t: float, write: bool) -> Result:
    r, why = _known(scene, anim, index)
    if r is None:
        return Result(False, why)
    me = r.spans[index]
    start, dur = r.times[index]

    def end_of(frame):
        return core.frames_of(round(start + (frame - me.f0) / r.fps, 4), dur, r.fps)[1]

    plan = core.move(r.spans.values(), index, core.nearest_frame(t, r.fps), end_of if me.role == core.PLAY else None)
    if plan.refused:
        return Result(False, _why(r, plan))
    edit = _Edit(r, plan, me, dur)
    out = Result(True, "", edit.rows.index(index), me.role, me.track, *_bar(edit, index), False, edit.changed(index),
                 edit.said + _beside(r, me, plan))
    if write and (plan.spans or (plan.f0, plan.f1) != (me.f0, me.f1)):
        out.index = edit.write(index)
    return out


def move(scene, anim, index: int, t: float) -> Result:
    """Drag a step to ``t``: a state's moment, a play's or a mark's start. It stops at its neighbours."""
    return _move(scene, anim, index, t, True)


def preview_move(scene, anim, index: int, t: float) -> Result:
    return _move(scene, anim, index, t, False)


def remove(scene, anim, index: int) -> Result:
    """Take a step off the time line: the next state's move starts where this one's started."""
    r, why = _known(scene, anim, index)
    if r is None:
        return Result(False, why)
    me, kind, line = r.spans[index], anim.blocks[index].kind, anim.blocks[index].path_obj
    plan = core.remove(r.spans.values(), index)
    if plan.refused:
        return Result(False, _why(r, plan))
    edit = _Edit(r, plan, me, None, gone=index)
    out = Result(True, "", index, me.role, me.track, r.times[index][0], sum(r.times[index]), False,
                 edit.changed(index), edit.said)
    edit.write(index, gone=index)
    if kind == "CAMERA" and line is not None:      # (it looks at every object of the file)
        from . import camera_path
        camera_path.tidy_paths(scene)              # a Fly a path step's line goes with it (task 0087)
    elif kind == "SEQUENCE":
        from . import sequence
        sequence.end_preview(scene)
        sequence.tidy_trails(scene)                # an Assembly sequence's trail lines too (task 0100)
    return out
