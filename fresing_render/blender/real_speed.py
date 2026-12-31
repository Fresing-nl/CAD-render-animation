"""Real speed in the project (task 0856e; the sums: ``core/real_speed.py``): the seconds each step needs because the machine
is no faster, for "Lasts: At real speed" and the line "Faster than real".

A joint's speed is ``FRJoint.real_turn`` (°/s) or ``real_slide`` (m/min); 0 = not known. The lifting plan reads the same
fields (``lifting_path.speeds_of``).

    needs(scene, anim)      {row in the steps list: Need}      what each step's joints need
    too_fast(scene, anim)   {row: Need}                        only those with less time than that (for the bars, 0856b / c)
    note(scene, anim, b)    ("At real speed: 1.7 s (Boom)", False) | ("Faster than real: Boom needs 1.7 s", True) | ("", False)

**How a step is read:** from first to last, as Build takes them, with the joints' values kept from step to step. Each kind
that moves joints says how in its file (``steps.Kind.ways``): ``ways(w, b)`` gets this ``Walk`` and answers with a ``Way``.
A joint that follows another one counts too, by its own speed. One that a closed ring works out (0857f) does not: how fast
it goes is the ring's answer, not read here. Parts moved by hand in a pose have no speed: they arrive
with the joints. Nothing is written, nothing runs while playing; the answer is kept until something it was made from is
another one (``_key``), and a project without a speed pays only for looking.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import animation, joints, steps
from ..core import real_speed as core
from ..core.words import plural

LEAD_PIECES = 200                    # a lead motion's joints move in windows of its slider: read finer
CURVE_PIECES = 512                   # a follower by a curve or a table (a cam may go to and fro many times): finer still
JUMP = 0.9                           # one piece of so many with this share of the way = a jump (a row without a window)
_KEPT: dict = {}


@dataclass
class Way:
    """What one step does to the joints that move by themselves."""
    values: dict = field(default_factory=dict)     # joint -> its values along the motion (2 = a straight line)
    part: float = 1.0                              # the joints move only in this last part of the step (Back to CAD)
    pace: dict = field(default_factory=dict)       # a motor: joint -> its own speed (rad/s, m/s); its values are the way
    ends: dict = field(default_factory=dict)       # where joints stand after it, when it is no way (a program)


@dataclass
class Need:
    seconds: float = 0.0             # 0 = nothing with a known speed moves
    who: str = ""                    # the joint that needs them
    unknown: tuple = ()              # joints it moves whose speed is not known


class Walk:
    """The joints' values from step to step, for the kinds' ``ways``."""

    def __init__(self, scene, anim):
        from . import lead_motions, loops
        self.scene, self.anim, self.s = scene, anim, scene.fresing
        self.worked = {j.name for j in self.s.joints if loops.is_worked(j)}
        self.at = lead_motions.start_state(scene, anim)
        self.lead_pos: dict = {}
        self.speed = {j.name: speed_of(j) for j in self.s.joints}
        self.with_it: list = []                    # (follower with a speed, the joints it goes with, its values from theirs)
        for j in self.s.joints:
            if j.follows and self.speed[j.name] > 0.0:
                if joints.has_more(scene, j):      # (task 0857b: a curve, two leaders, a stop)
                    self.with_it.append((j.name, [t.name for t in joints.tops(scene, j)],
                                         lambda at, j=j: joints.worked_out(scene, j, at)))
                else:
                    top, m = joints.chain_map(scene, j)
                    if top is not None:
                        self.with_it.append((j.name, [top.name], lambda at, m=m, n=top.name: m(at[n])))

    def free(self, name: str):
        """The joint, when a step can move it."""
        j = self.s.joints.get(name) if name else None
        return j if j is not None and not j.follows and j.name in self.at and j.name not in self.worked else None

    def step(self, b) -> Need:
        kind = steps.get(b.kind)
        way = kind.ways(self, b) if kind is not None and kind.ways is not None else None
        if way is None:
            return Need()
        for n in self.worked & set(way.values):               # (Back to CAD and a pose name every joint)
            del way.values[n]
        need = self._need(way, b)
        self.at.update(way.ends)
        self.at.update({n: v[-1] for n, v in way.values.items() if v})
        return need

    def _need(self, way: Way, b) -> Need:
        known, unknown = [], []
        for n, values in way.values.items():
            if max(values, default=0.0) - min(values, default=0.0) < 1e-9:
                continue
            if self.speed.get(n, 0.0) > 0.0:
                known.append((n, values, self.speed[n]))
            else:
                unknown.append(n)
        share = np.linspace(0.0, 1.0, CURVE_PIECES + 1)
        for f, names, value in self.with_it:
            if any(n in way.values for n in names):            # (its other leader may stand still)
                v = value({n: np.interp(share, np.linspace(0.0, 1.0, len(g)), g)
                           for n in names for g in (way.values.get(n) or [self.at.get(n, 0.0)] * 2,)})
                if v is not None:
                    known.append((f, _straight(np.broadcast_to(v, share.shape)), self.speed[f]))
        if way.pace:                                           # a motor has a speed of its own: that one is asked
            best, who = 0.0, ""
            for n, pace in way.pace.items():
                gone = abs(way.values[n][-1] - way.values[n][0])
                for f, values, speed in known if gone > 1e-12 else ():
                    ratio = core.seconds(values, speed, "LINEAR") * abs(pace) / gone      # (needed / the time it has)
                    if ratio > best:
                        best, who = ratio, f
            return Need(best * float(b.duration), who, tuple(unknown))
        seconds, who = core.needed([(n, _no_jumps(v), s) for n, v, s in known], b.easing, animation.machine_ramp(b))
        return Need(seconds / way.part, who, tuple(unknown))


def _straight(values) -> list:
    """The values as a list; an even way as its two ends (then its numbers are exact, not the sum of small pieces)."""
    v = [float(x) for x in values]
    n, way = len(v) - 1, v[-1] - v[0]
    even = all(abs(x - v[0] - way * i / n) <= 1e-7 * (1.0 + abs(way)) for i, x in enumerate(v))
    return [v[0], v[-1]] if even else v


def _no_jumps(values: list) -> list:
    """The way without a piece it does at once (a lead motion's row without a window): that is no speed."""
    if len(values) < core.PIECES:
        return values
    steps_ = [z - a for a, z in zip(values, values[1:])]
    total = sum(abs(d) for d in steps_)
    if not any(abs(d) > JUMP * total for d in steps_):
        return values
    out = [values[0]]
    for d in steps_:
        out.append(out[-1] + (0.0 if abs(d) > JUMP * total else d))
    return out


def speed_of(j) -> float:
    """How fast the real machine moves joint ``j``, in rad/s or m/s; 0 = not known."""
    return math.radians(float(j.real_turn)) if j.kind == "ROTATE" else float(j.real_slide) / 60.0


def any_known(scene) -> bool:
    return any(speed_of(j) > 0.0 for j in scene.fresing.joints)


_STEP = ("kind", "start", "duration", "easing", "machine_ramp", "ramp", "joint", "pose", "use_from", "from_angle", "to_angle",
         "from_dist", "to_dist", "speed_rpm", "speed_mms", "cylinder", "from_stroke", "to_stroke", "mechanism",
         "from_height", "to_height", "lead", "lead_use_from", "lead_from", "lead_to", "lead_stop", "gcode_file", "gcode_from",
         "gcode_to", "cad_whole", "target_uid", "seq_mode")


def _key(scene, anim) -> tuple:
    """Everything the answer is made from, but the shapes of cylinders, lifts and programs (``again``)."""
    from . import lead_motions, loops
    s = scene.fresing
    on = [b for b in anim.blocks if b.enabled]
    poses = {b.pose for b in on if b.kind == "POSE"}
    leads = any(b.kind == "LEAD" for b in on)
    return (scene.session_uid, anim.name, tuple((i,) + tuple(getattr(b, k, None) for k in _STEP)
                                         for i, b in enumerate(anim.blocks) if b.enabled),
            tuple((j.name, j.kind, speed_of(j), j.follows, loops.is_worked(j), joints.limits(j),
                   joints._signature(scene, j) if j.follows and speed_of(j) > 0.0 else None) for j in s.joints),
            tuple(lead_motions.start_state(scene, anim).items()),
            tuple((p.name, tuple((v.joint, v.value) for v in p.joints)) for p in s.poses if p.name in poses),
            repr(lead_motions.all_core(scene)) if leads else "",
            tuple((c.name, c.closed_length, c.full_stroke) for c in s.cylinders))


def needs(scene, anim) -> dict:
    """{row in the steps list: ``Need``} for every switched-on step."""
    if not any_known(scene):
        return {}
    key = _key(scene, anim)
    if _KEPT.get("key") == key:
        return _KEPT["needs"]
    out = travel(scene, anim, ((i, b, b.start) for i, b in enumerate(anim.blocks) if b.enabled))
    _KEPT.update(key=key, needs=out)
    return out


def travel(scene, anim, rows) -> dict:
    """Needs for (row, step, start) in list order. A ghost can supply its proposed steps without changing the cache."""
    w = Walk(scene, anim)
    return {i: w.step(b) for i, b, start in sorted(rows, key=lambda row: row[2])}


def again() -> None:
    """Forget the kept answer (Build works it out from the model as it is; another project)."""
    _KEPT.clear()


def is_short(b, need: Need, fps: float) -> bool:
    """Has the step clearly less time than the machine needs? (Half a frame is no difference: Build puts it on frames.)"""
    return need.seconds > 0.0 and not animation.is_instant(b) and float(b.duration) < need.seconds - 0.5 / fps


def too_fast(scene, anim) -> dict:
    """{row: ``Need``} of the steps that are faster than the real machine."""
    fps = animation.fps_of(anim)
    return {i: n for i, n in needs(scene, anim).items() if is_short(anim.blocks[i], n, fps)}


def note(scene, anim, b) -> tuple[str, bool]:
    """The line under a step's times (text, is it faster than the machine); "" while no speed it needs is known."""
    n = next((n for i, n in needs(scene, anim).items() if anim.blocks[i] == b), None)
    if n is None or n.seconds <= 0.0:
        return "", False
    if is_short(b, n, animation.fps_of(anim)):
        return f"Faster than real: {n.who} needs {seconds_text(n.seconds)}", True
    more = f"; no speed known for {plural(len(n.unknown), 'joint')}" if n.unknown else ""
    return f"At real speed: {seconds_text(n.seconds)} ({n.who}{more})", False


def seconds_text(t: float) -> str:
    return f"{t:.1f} s" if t >= 9.95 else f"{t:.2f} s"


def speeds_changed(scene) -> None:
    """A joint got another real speed: the steps that last as long as the machine needs follow at once."""
    if scene is None or animation._RESOLVING[0] or animation._BAKING[0]:
        return
    for a in scene.fresing.animations:
        if any(b.length_rule == "REAL" for b in a.blocks) and animation.resolve_times(a):
            animation.steps_changed(scene, a)
