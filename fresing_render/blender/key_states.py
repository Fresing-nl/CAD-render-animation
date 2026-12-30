"""Key states in the project: put a pose, a camera, a view … on the time line at a moment, drag it, take it off (task
0856a, study 0601; the rules without Blender: ``core/key_states.py``; for the tasks that build on it:
tasks/0856/KEYS-API.md).

    thing = key_states.pose("Lifted")
    key_states.preview(scene, anim, thing, 3.0)     # what a drop would do (the ghost bar): nothing is written
    key_states.drop(scene, anim, thing, 3.0)        # an ordinary Go to pose step that ends at 3.0 s
    key_states.move(scene, anim, index, 4.2)        # drag its key
    key_states.remove(scene, anim, index)
    key_states.keys(scene, anim)                    # every step as the bars draw it
    key_states.preview_all / drop_all(scene, anim, things, t)     # several at one moment (a saved scene: scene_keys.py)

Each answers a ``Result``; a refusal writes nothing and says why in plain words. **No undo step is made here**: the
button (an operator with ``UNDO``) or the drag's release makes the one step. Nothing new is saved: a key state is an
ordinary step with "At a time" and its own time, and every step kind says itself what it is and on which track
(``steps.OnTimeLine``).
"""

from __future__ import annotations

import math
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
    read: bool = False              # ``seconds`` was read (``sized``); ``drop`` reads it again where the thing lands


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


def camera_move(scene, anim, move: str, part=None, seconds: float | None = None, **options) -> Thing:
    """A ready-made camera move (task 0854b): ``move`` = "ORBIT", "PUSH_IN" … (``core.camera_moves.KINDS``), round or
    towards ``part`` (an object), ``options`` = ``height="HIGH"`` … It plays as long as the pace rule says."""
    from . import camera_moves
    settings, pace = camera_moves.settings_of(scene, anim, move, part, **options)
    return Thing(camera_moves.KIND, settings, pace if seconds is None else seconds)


def view(name: str, percent: float = 100.0) -> Thing:
    """An exploded view at so many %."""
    return Thing("XVIEW", {"xview": name, "xview_to": float(percent)})


def lead_to(name: str, percent: float = 100.0, stop: str = "") -> Thing:
    """A lead motion's slider at a named stop, else at so many %: a state."""
    return Thing("LEAD", {"lead": name, "lead_use_from": True, "lead_stop": stop, "lead_to": float(percent)})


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


def drive(name: str) -> Thing:
    """A thing along its path (4 Motion > Drive along a path); its length is the plan's."""
    return Thing("DRIVE", {"drive": name})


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


def unsaved(kind: str, settings: dict) -> _New:
    """A step that is not in the project, to read as one."""
    return _New(Thing(kind, settings))


def _checked(thing: Thing) -> None:
    """A setting the step does not have, or a value it cannot take, is a fault of the caller: said before anything is
    written (``ValueError``)."""
    from .props import FRAnimBlock
    for name, value in thing.settings.items():
        p = FRAnimBlock.bl_rna.properties.get(name)
        if p is None or p.is_readonly or p.type == "COLLECTION":
            raise ValueError(f"{thing.kind}: a step has no setting '{name}'")
        if p.type == "ENUM":
            ok = value in p.enum_items.keys() if len(p.enum_items) else isinstance(value, str)
        elif p.type == "POINTER":
            ok = value is None or getattr(value, "bl_rna", None) is not None
        elif p.type == "STRING":
            ok = isinstance(value, str)
        else:
            ok = isinstance(value, (bool, int, float)) if not getattr(p, "is_array", False) else True
            ok = ok and not (isinstance(value, float) and not math.isfinite(value))
        if not ok:
            raise ValueError(f"{thing.kind}: '{name}' cannot be {value!r}")
    if thing.seconds is not None and not math.isfinite(thing.seconds):
        raise ValueError(f"{thing.kind}: {thing.seconds} is no length")


def _span(scene, i: int, b, f0: int = 0, f1: int = 0):
    """The step on the time line, or None when its kind does not say how it sits there."""
    k = steps.get(b.kind)
    line = k.time_line if k is not None else None
    if line is None:
        return None
    role = line.role_of(scene, b)
    return core.Span(i, role, tuple(line.track_of(scene, b)), f0, f1, tuple(tuple(c) for c in line.covers_of(scene, b)),
                     role == core.STATE and k.is_instant(b), b.length_rule == step_times.REAL)


class _Read:
    """The animation's steps, read once per edit."""

    def __init__(self, scene, anim):
        self.scene, self.anim, self.fps = scene, anim, animation.fps_of(anim)
        self.blocks = list(anim.blocks)
        self.rules = animation.rules_of(anim)
        self.times = [(t.start, t.duration) for t in step_times.work_out(self.rules, self.fps)]
        self.spans, self.silent = {}, []
        for i, b in enumerate(self.blocks):
            if not self.rules[i].enabled:
                continue
            sp = _span(scene, i, b, *self.frames(b.kind, *self.times[i]))
            if sp is None:
                self.silent.append(i)
            else:
                self.spans[i] = sp

    def frames(self, kind: str, start: float, duration: float) -> tuple[int, int]:
        k = steps.get(kind)
        return core.frames_of(start, duration, self.fps, k is not None and k.length != steps.LASTS)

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


def _silent_words(kind, kind_id: str) -> str:
    return f"'{kind.label if kind is not None else kind_id}' does not say how it sits on the time line: use its Start and Duration in the list"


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

    def __init__(self, r: _Read, plan: core.Plan, me: core.Span, seconds: float | None, gone: int | None = None,
                 dropped: bool = False):
        """``me``: the step itself (its row, or ``core.NEW``). ``seconds``: a play's own length. ``gone``: the row
        that is taken out. ``dropped``: a new state on ``me`` (a key that is replaced too)."""
        self.r, self.said = r, []
        fps, slowed = r.fps, None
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
                rules[core.NEW] = step_times.Step(start, dur, instant=me.instant or me.role == core.MARK, span=me)
            else:
                new = {"instant": me.instant or me.role == core.MARK, "span": me}
                if dropped and rules[me.index].length_rule == step_times.REAL:     # (another way, other seconds)
                    new["length_rule"] = step_times.OWN
                    slowed = me.index
                rules[me.index] = replace(rules[me.index], **new)
        touched = {me.index} | set(plan.spans)
        exact = self._order(rows, want, None if gone is not None else me.index, touched)
        self.rows, self.want = rows, want
        # the steps' own rules: one that still gives the right time stays, any other becomes the typed time
        free = [k for k, i in enumerate(rows) if i not in touched
                and step_times.length_rule_of(rules[i]) == step_times.WHOLE
                and not (i in self.spans and any(core.related(self.spans[i], self.spans[o]) for o in touched
                                                 if o in self.spans))]
        wanted = {k: want[i] for k, i in enumerate(rows) if i in want}
        loose = [k for k, i in enumerate(rows) if i in touched and i not in exact]
        while True:
            self.steps, gave = core.settle([rules[i] for i in rows], wanted, fps, free, loose)
            self.times = [(t.start, t.duration) for t in step_times.work_out(self.steps, fps)]
            grown = {rows[k]: replace(self.spans[rows[k]], f0=f0, f1=f1) for k in free if rows[k] in self.spans
                     for f0, f1 in [r.frames(r.blocks[rows[k]].kind, *self.times[k])]}
            now = {**self.spans, **grown}
            over = [k for k in free if rows[k] in grown and any(
                core.meet(now[rows[k]], o) for o in now.values() if o.index != rows[k])]
            if not over:
                break
            free = [k for k in free if k not in over]          # (it would run over what comes after it)
        self.spans = now
        pinned: dict = {}
        for k, what in gave:
            if rows[k] not in touched:
                pinned.setdefault(rows[k], []).append(what)
        for i, what in pinned.items():
            words = {"start": "“Starts” is now At a time", "length": "“Lasts” is now Own time"}
            self.said.append(f"'{r.label(i)}' stays where it was: its " + " and its ".join(words[w] for w in what))
        real = [rows[k] for k, what in gave if what == "length" and rows[k] in touched
                and rules[rows[k]].length_rule == step_times.REAL] + ([slowed] if slowed is not None else [])
        for i in real:                                          # (task 0856e: the time it has now is no longer the real one)
            self.said.append(f"'{r.label(i)}' no longer goes at real speed: its “Lasts” is now Own time")
        for k in free:
            i = rows[k]
            was, now = sum(r.times[i]), sum(self.times[k])
            if i in want and abs(was - now) > 1e-3:
                self.said.append(f"'{r.label(i)}' lasts to the end of the film: it now ends at {_s(now)}")
        self.links = []
        for i, s in self.spans.items():
            line = steps.get(r.blocks[i].kind).time_line if i != core.NEW else None
            if (i == me.index and dropped) or line is None or line.link is None or not s.track:
                continue
            if line.link(r.scene, r.blocks[i], [r.blocks[o.index] for o in r.above(i, r.spans)], False):
                self.links.append(i)                                    # it started where the one before left it

    def _order(self, rows: list, want: dict, me: int | None, touched: set) -> set:
        """Build takes the steps by their start, those that start together in the list's order. Of two related steps on
        one start frame the one that ends first must come first (a cut, then the move that starts there). Returns the
        steps whose start is exactly as it says here."""
        exact = set()

        def start_at(k: int, t: float) -> None:
            start, dur = want[k]
            t = round(t, 4)
            want[k] = (t, 0.0 if self.spans[k].instant else round(max(0.0, start + dur - t), 4))
            exact.add(k)

        for i in sorted(touched & set(self.spans)):
            for j, o in list(self.spans.items()):
                mine = self.spans[i]
                if j == i or o.f0 != mine.f0 or o.f1 == mine.f1 or not core.related(o, mine):
                    continue
                first, second = (i, j) if mine.f1 < o.f1 else (j, i)
                if want[first][0] > want[second][0]:           # (the same frame, a hair apart)
                    if second in touched:
                        start_at(second, want[first][0])
                    else:
                        start_at(first, want[second][0])
                if want[first][0] == want[second][0] and rows.index(first) > rows.index(second):
                    if me in (i, j):
                        other = j if me == i else i
                        rows.remove(me)
                        rows.insert(rows.index(other) + (0 if first == me else 1), me)
                    else:
                        start_at(second, want[second][0] + 0.002)
        return exact

    def pose_travel(self, me: int, new: _New) -> str:
        """A different starting pose can change the next real move. Keep later fixed keys where they are,
        shortening the move into one if necessary, just as when dropping a key inside that move."""
        from . import real_speed
        if not any(st.enabled and st.length_rule == step_times.REAL for st in self.steps):
            return ""
        r = self.r
        blocks = [new if i == me else r.blocks[i] for i in self.rows]
        rows = ((k, b, self.times[k][0]) for k, b in enumerate(blocks) if self.steps[k].enabled)
        travel = real_speed.travel(r.scene, r.anim, rows)
        for k, need in travel.items():
            if self.steps[k].length_rule == step_times.REAL:
                self.steps[k].real = need.seconds or None
        times = step_times.work_out(self.steps, r.fps)

        def span_at(k):
            span = self.spans[self.rows[k]]
            f0, f1 = r.frames(blocks[k].kind, times[k].start, times[k].duration)
            return replace(span, f0=f0, f1=f1)

        for k, t in enumerate(times):
            i = self.rows[k]
            if i not in self.spans or self.steps[k].length_rule != step_times.REAL:
                continue
            move = span_at(k)
            if move.f1 <= self.spans[i].f1:
                continue
            for j, other in enumerate(times):
                row = self.rows[j]
                if row == i or row not in self.spans:
                    continue
                span = span_at(j)
                if not core.meet(move, span):
                    continue
                st = self.steps[j]
                if (row != me and span.role == core.STATE and move.f0 <= span.f0 < move.f1 < span.f1
                        and st.start_rule == step_times.AT and st.length_rule == step_times.OWN):
                    st.start, st.duration = t.end, round(other.end - t.end, 4)
                else:
                    return f"'{r.label(i)}' needs until {_s(t.end)} at real speed. Leave more room for it."
        self.times = [(t.start, t.duration) for t in step_times.work_out(self.steps, r.fps)]
        return ""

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

    def write(self, me: int, thing: Thing | None = None, gone: int | None = None) -> int:
        """Into the project, in one go. Returns the step's row. ``thing``: what is dropped – on a key that is there, a
        new step takes its row (none of the old settings shine through; its times' rules and its easing stay)."""
        r, anim = self.r, self.r.anim
        animation._RESOLVING[0] += 1               # (no rule is worked out and nothing follows half-way)
        animation._BAKING[0] += 1
        try:
            now = [i for i in range(len(r.blocks)) if i != gone and (thing is None or i != me)]
            if thing is not None:
                b = anim.blocks.add()
                try:
                    self._settings(b, thing, anim.blocks[me] if me != core.NEW else None)
                except Exception:
                    anim.blocks.remove(len(anim.blocks) - 1)
                    raise
                now.append(me)
            old = gone if gone is not None else me if thing is not None and me != core.NEW else None
            if old is not None:
                anim.blocks.remove(old)
            if now != self.rows:                   # (one step takes another row)
                anim.blocks.move(now.index(me), self.rows.index(me))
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
            for i in dict.fromkeys([*self.links, *([me] if thing is not None else [])]):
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
            if r.scene.fresing.anim_baked == anim.name:
                r.scene[animation.STALE] = True
        return row

    def _settings(self, b, thing: Thing, old) -> None:
        b.kind = thing.kind
        if old is not None:
            for name in ("start_rule", "length_rule", "easing"):
                _set(b, name, getattr(old, name))
        for name, value in thing.settings.items():
            _set(b, name, value)
        k = steps.get(b.kind)
        if k.id == "SEQUENCE":
            import uuid
            b.seq_id = uuid.uuid4().hex[:12]       # (its own trail lines, as + gives)
        if k.time_line.read is not None:           # (what its box says about the parts or the program)
            k.time_line.read(self.r.scene, b, [])


# ---------------------------------------------------------------------------
# the edits
# ---------------------------------------------------------------------------

def sized(scene, anim, thing: Thing, t: float | None = None) -> Thing:
    """The thing with its length read – a program's and an Assembly sequence's follow from the file and the parts, and
    reading them takes longer than a mouse move. A drag asks once at its start and passes the answer on; ``drop`` reads
    it again at its moment ``t`` (a program starts from where the axes stand there)."""
    k = steps.get(thing.kind)
    if (thing.seconds is not None and not thing.read) or k is None or k.time_line is None or k.time_line.read is None:
        return thing
    _checked(thing)
    before = [] if t is None else [(b.start, i) for i, b in enumerate(anim.blocks) if b.enabled and b.start <= t]
    keep = anim.blocks_index
    animation._RESOLVING[0] += 1
    animation._BAKING[0] += 1
    b = anim.blocks.add()                          # (these read a real step: one for a moment, then gone)
    try:
        b.kind = thing.kind
        b["_busy"] = True
        for name, value in thing.settings.items():
            _set(b, name, value)
        b.duration = 0.0
        k.time_line.read(scene, b, [anim.blocks[i] for _start, i in sorted(before)])
        seconds = float(b.duration)
    finally:
        anim.blocks.remove(len(anim.blocks) - 1)
        animation._BAKING[0] -= 1
        animation._RESOLVING[0] -= 1
        if anim.blocks_index != keep:
            anim.blocks_index = keep
    return replace(thing, seconds=seconds, read=True)


def _check(scene, b) -> str:
    """Why this step cannot be on the time line ("" = it can)."""
    k = steps.get(b.kind)
    if k is None or k.time_line is None:
        return _silent_words(k, b.kind)
    why = k.time_line.check(scene, b) if k.time_line.check is not None else ""
    return f"{k.label}: {why}" if why else ""


def _drop(scene, anim, thing: Thing, t: float, mode: str | None, write: bool) -> Result:
    if mode not in (None, FILL, OWN):
        raise ValueError(f"mode is FILL or OWN, not {mode!r}")
    why = _no_time(t, anim)
    k = steps.get(thing.kind)
    if not why and k is not None:
        _checked(thing)
    why = why or _check(scene, _New(thing))
    if why:
        return Result(False, why)
    if k.length != steps.LASTS and (write or thing.seconds is None):
        thing = sized(scene, anim, thing, t)       # (before the steps are read: it adds one for a moment)
    r = _Read(scene, anim)
    frame = core.nearest_frame(t, r.fps)
    me = _span(scene, core.NEW, _New(thing))
    if thing.first_cuts:
        old = core.key_at(r.spans.values(), me.track, frame)
        cut = old.instant if old is not None else frame == core.FIRST
        thing = replace(thing, settings={**thing.settings, "camera_mode": "CUT" if cut else "MOVE"})
        me = replace(me, instant=cut)
    if k.length != steps.LASTS and (not thing.seconds or thing.seconds <= 0.0):
        return Result(False, f"{k.label}: its length cannot be read – look at the program or the parts it needs")
    mode = mode or (FILL if k.time_line.fills and thing.seconds is None else OWN)
    seconds = thing.seconds if thing.seconds is not None else k.new_duration
    if me.role == core.PLAY and seconds * r.fps < 0.5:
        return Result(False, f"{k.label}: it needs a length to play")
    length = 0
    if me.role == core.PLAY:
        f0, f1 = r.frames(thing.kind, core.seconds_of(frame, r.fps), seconds)
        length = f1 - f0
    elif me.role == core.STATE and mode == OWN:
        length = max(1, int(round(seconds * r.fps)))
    plan = core.drop(r.spans.values(), me, frame, length, mode)
    if plan.refused:
        return Result(False, _why(r, plan), free=plan.free / r.fps if plan.refused == core.TOO_LONG else 0.0)
    if plan.onto is not None:
        me = replace(me, index=plan.onto)
    edit = _Edit(r, plan, me, seconds, dropped=True)
    if thing.kind == "POSE":
        why = edit.pose_travel(me.index, _New(thing))
        if why:
            return Result(False, why)
    said = edit.said
    if me.role == core.STATE and plan.f1 > frame:
        said.append(_AT_START)
    if plan.onto is not None and r.blocks[plan.onto].name:     # (its own Label told of the state that is gone)
        said.append(f"The label “{r.blocks[plan.onto].name}” is gone with the old one")
    said += _beside(edit, me.index, _New(thing))
    out = Result(True, "", edit.rows.index(me.index), me.role, me.track, *_bar(edit, me.index),
                 plan.onto is not None, edit.changed(me.index), said)
    if write:
        line = r.blocks[me.index].path_obj if me.index != core.NEW else None
        out.index = edit.write(me.index, thing)
        if line is not None:                       # (the camera path that key flew before)
            from . import camera_path
            camera_path.tidy_paths(scene)
    return out


_AT_START = ("A move needs a moment: it arrives one frame after the start. To begin the film like this, give it a start "
             "scene")
_AT_NEIGHBOUR = "It stops at its neighbour on the time line"
LONGEST = 1_048_574                                # the last frame Blender counts to


def _no_time(t: float, anim) -> str:
    if not math.isfinite(t):
        return "That is not a moment on the time line"
    return "A film cannot be that long" if t * animation.fps_of(anim) > LONGEST - 1 else ""


def _bar(edit: _Edit, i: int) -> tuple[float, float]:
    start, dur = edit.times[edit.rows.index(i)]
    return start, round(start + dur, 4)


def _beside(edit: _Edit, i: int, new=None) -> list:
    """What the rules cannot judge about step ``i`` and the steps round it: they would have to look at the parts."""
    r, me = edit.r, edit.spans[i]
    out = []

    def name(k: int) -> str:
        return f"'{r.label(k)}'" if k != i else "this one"

    def poses_parts(k: int) -> bool:
        b = new if k == i and new is not None else r.blocks[k]
        p = r.scene.fresing.poses.get(b.pose) if b.kind == "POSE" else None
        return p is not None and not p.joints_only and len(p.places) > 0

    for k in r.silent:
        f0, f1 = core.frames_of(*r.times[k], r.fps)
        if f0 < me.f1 and f1 > me.f0:
            out.append(f"'{r.label(k)}' does not say what it moves: check it yourself")
    follows = []
    for k, s in edit.spans.items():
        if k == i or not s.track or not me.track:
            continue
        for a, b in ((me, s), (s, me)):
            if a.track == ("motion",) and b.track[0] == "motor" and a.f0 < b.f1 and b.f0 < a.f1:
                out.append(f"{name(k)} " + ("runs" if b is s else "goes on") + f" meanwhile: if both move "
                           f"'{b.track[1]}', the later one takes over")
            if a.track[0] == "xview" and b.f1 == a.f0 and b.role == core.STATE and b.track == ("motion",) and \
                    poses_parts(b.index):
                out.append(f"The pose of {name(b.index)} has parts moved by hand: those that {name(a.index)} moves too "
                           "jump to its places when it starts")
        heads = {me.track[0], s.track[0]}
        if me.track != s.track and (heads <= {"xview", "parts"} or heads == {"fade"}) and me.f0 <= s.f1 and \
                s.f0 <= me.f1:
            out.append(f"{name(k)} is at work at the same time: a part that both "
                       f"{'fade' if heads == {'fade'} else 'move'} follows only one of them")
        if me.f1 <= s.f0 and me.track[0] == s.track[0] == "motion":
            follows.append(s)
    after = min(follows, key=lambda s: s.f0, default=None)
    if after is not None and r.blocks[after.index].kind == "GCODE":
        out.append(f"{name(after.index)} now starts from another place: Build works its length out again, so it may end "
                   "a little earlier or later")
    return out


def drop(scene, anim, thing: Thing, t: float, mode: str | None = None) -> Result:
    """Put ``thing`` on the time line at ``t`` seconds (the nearest frame). ``mode``: FILL = the move into it takes the
    whole gap, OWN = ``thing.seconds``, held before that; None: what its kind does."""
    return _drop(scene, anim, thing, t, mode, True)


def preview(scene, anim, thing: Thing, t: float, mode: str | None = None) -> Result:
    """What ``drop`` would do; writes nothing. Give a program or a sequence with its length (``sized``)."""
    return _drop(scene, anim, thing, t, mode, False)


# -- several things at one moment (task 0856g: a saved scene) ----------------

def preview_all(scene, anim, things, t: float) -> str:
    """Would every one of ``things`` go to ``t``, dropped one after another? "" = yes, else why not, in words. Writes
    nothing: the drops are played through on the steps as they were read. (States and marks: what has to be read from a
    file first – a program, a sequence – is not in a saved scene.)"""
    why = _no_time(t, anim)
    if why:
        return why
    r = _Read(scene, anim)
    frame = core.nearest_frame(t, r.fps)
    spans, names = dict(r.spans), {}
    for n, thing in enumerate(things):
        _checked(thing)
        k, b = steps.get(thing.kind), _New(thing)
        why = _check(scene, b)
        if why:
            return why
        if thing.kind == "POSE" and any(st.length_rule == step_times.REAL for st in r.rules):
            why = preview(scene, anim, thing, t).refused
            if why:
                return why
        me = _span(scene, core.NEW, b)
        if thing.first_cuts:
            old = core.key_at(spans.values(), me.track, frame)
            me = replace(me, instant=old.instant if old is not None else frame == core.FIRST)
        own = me.role == core.STATE and not (k.time_line.fills and thing.seconds is None)
        seconds = thing.seconds if thing.seconds is not None else k.new_duration
        plan = core.drop(spans.values(), me, frame, max(1, int(round(seconds * r.fps))) if own else 0, OWN if own else FILL)
        if plan.refused:
            return _why(r, plan) if plan.by is None or plan.by in r.spans else \
                f"'{names[plan.by]}' arrives at that very moment too: put it a little later"
        i = plan.onto if plan.onto is not None else len(r.blocks) + n
        names[i] = k.label_of(b) if k.label_of is not None else k.label
        for j, (f0, f1) in plan.spans.items():
            spans[j] = replace(spans[j], f0=f0, f1=f1)
        spans[i] = replace(me, index=i, f0=plan.f0, f1=plan.f1)
    return ""


def drop_all(scene, anim, things, t: float) -> list:
    """Every one of ``things`` at ``t``, in this order, after ``preview_all`` said yes: a ``Result`` each. It stops at
    one that is refused all the same (the last ``Result`` says why)."""
    out = []
    for thing in things:
        out.append(drop(scene, anim, thing, t))
        if not out[-1].ok:
            break
    return out


def _known(scene, anim, index: int):
    """(the steps, "") or (None, why this one cannot be moved or taken off)."""
    if not 0 <= index < len(anim.blocks):
        return None, "That step is gone"
    b = anim.blocks[index]
    k = steps.get(b.kind)
    if k is None or k.time_line is None:
        return None, _silent_words(k, b.kind)
    if not b.enabled:
        return None, "This step is switched off: switch it on first"
    return _Read(scene, anim), ""


def _move(scene, anim, index: int, t: float, write: bool) -> Result:
    r, why = _known(scene, anim, index)
    why = why or _no_time(t, anim)
    if why:
        return Result(False, why)
    me = r.spans[index]
    kind, (start, dur) = r.blocks[index].kind, r.times[index]

    def end_of(frame):
        return r.frames(kind, round(start + (frame - me.f0) / r.fps, 4), dur)[1]

    frame = core.nearest_frame(t, r.fps)
    plan = core.move(r.spans.values(), index, frame, end_of if me.role == core.PLAY else None)
    if plan.refused:
        return Result(False, _why(r, plan))
    edit = _Edit(r, plan, me, dur)
    out = Result(True, "", edit.rows.index(index), me.role, me.track, *_bar(edit, index), False, edit.changed(index),
                 edit.said + _beside(edit, index))
    at = plan.f1 if me.role == core.STATE else plan.f0
    if at != frame:
        lowest = core.bounds(r.spans.values(), index)[0]
        out.said.insert(0, _AT_START if frame == core.FIRST and at == lowest == core.FIRST + 1 and not any(
            s.f1 == core.FIRST and core.related(s, me) for s in r.spans.values() if s.index != index) else _AT_NEIGHBOUR)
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
