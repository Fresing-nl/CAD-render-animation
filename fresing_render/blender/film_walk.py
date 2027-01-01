"""The film walked as Build does, without a Build (task 0835f): where every step finds each joint, where it takes it and
when. The motion check reads it (``review_motions``).

``walk(scene, anim)`` -> [``Move``], in the order Build works the steps out. It starts where Build starts
(``lead_motions.start_state``: the joints now, or the pose a standing Build puts back, then the start scene's pose) and
runs each step kind's own ``walk`` hook (``steps.Kind.walk``: the joints' part of its ``bake``, with ``animation.Bake``'s
own ``joint_move``), so a pose, a lead motion, a lift, a cylinder, a motor, Back to CAD and a program leave the joints where
Build leaves them. Nothing is written: no keys, no times, no ids.

Not in it: keys changed by hand, what a drive or a vessel does to wheels and thrusters, a tool changer's own steps inside a
program.
"""

from __future__ import annotations

import math
import os
from dataclasses import dataclass, field

import bpy
from mathutils import Matrix

from . import joints, steps

SAMPLES = 48                 # moments of a step that is worked out moment by moment (a lead motion, a lift, a cylinder)
SAME = 1e-6                  # rad / m: less than this is no move (a pose saved where the joint stands: 32-bit rounding)
_PROG: dict = {}             # a program's ends, kept by the machine's numbers


@dataclass
class Move:
    index: int               # the step's place in the animation's list
    kind: str
    joint: str
    t0: float                # seconds
    t1: float
    start: float             # the value the step starts from (Build's first key of it)
    to: float                # … and leaves the joint at
    low: float
    high: float
    before: dict = field(repr=False, default_factory=dict)      # every joint's value when the step starts
    lines: tuple = ()        # a program: the lines of ``low`` and ``high``

    def covers(self, v: float) -> bool:
        hair = SAME + 1e-3 * (self.high - self.low)
        return self.low - hair <= v <= self.high + hair


def walk(scene, anim) -> list:
    from . import animation, clamps, lead_motions, states
    st = lead_motions.start_state(scene, anim)
    try:
        times = animation.step_times_of(anim)
    except Exception:  # noqa: BLE001 – the film's own times cannot be worked out: the steps' typed ones
        times = list(anim.blocks)
    order = sorted((i for i, b in enumerate(anim.blocks) if b.enabled), key=lambda i: times[i].start)
    k = animation.Bake(scene=scene, anim=anim, s=scene.fresing, warnings=[], jstate=st, ostate={}, jkeys={}, okeys={},
                       vkeys={}, fkeys={}, fxray={}, tree=animation._LazyTree(scene),
                       uids=animation._Lazy(lambda: states.by_uid(scene)), ident=Matrix.Identity(4), busy_until={},
                       jwin={}, jsid={}, cur_step=[""], cur_ramp=[0.0], seq_home={}, jumps={},
                       merge=animation._merge, cam_blocks=[],
                       wx_blocks=[], vw_blocks=[], lead_pos={}, last_key=0.0, driven={}, late=0.0, lines={})
    out = []
    noted = list(clamps._PENDING)
    try:
        for i in order:
            b = anim.blocks[i]
            kind = steps.get(b.kind)
            if kind is None or kind.walk is None:
                continue
            before = dict(st)
            # the frames here only number the moments of ONE step: its place in the film is ``times``
            k.jkeys, k.busy_until, k.jwin, k.jsid, k.late, k.lines = {}, {}, {}, {}, 0.0, {}
            try:
                kind.walk(k, b, 2, 2 + SAMPLES)
            except Exception:  # noqa: BLE001 – a step whose thing cannot be read moves nothing (its own check says so)
                st.clear()
                st.update(before)
                continue
            t0, length = float(times[i].start), float(times[i].duration)
            stands = b.kind == "POSE" and t0 <= 0.0 and length <= 0.0        # (task 0847f: the film starts in this pose, as Build
            if stands:                                                       #  has it: nobody sees the joints go there)
                before = dict(st)
            for name, keys in k.jkeys.items():
                vals = [float(q[1]) for q in keys if q[0] >= 2]
                if stands:
                    vals = vals[-1:]
                if not vals or not all(math.isfinite(v) for v in vals):
                    continue
                if b.kind in ("POSE", "CAD") and not stands and abs(vals[-1] - vals[0]) <= SAME:
                    continue
                ends = vals[1:3] if name in k.lines else vals          # (a program: [stands, low, high, end])
                out.append(Move(i, b.kind, name, t0 + k.late * length, t0 + length, vals[0], vals[-1], min(ends),
                                max(ends), before, k.lines.get(name, ())))
    finally:
        clamps._PENDING[:] = noted
    return out


def program(scene, a, b, jstate: dict):
    """What a Run G-code step asks of the machine's axes when it starts with the joints at ``jstate``: ({joint name:
    (lowest value, its line, highest, its line)}, {joint name: where it ends}) read with the app's own reader and
    machine; None without a machine or a program that can be read (its own step says so)."""
    from . import gcode
    try:
        mach = gcode.Machine(scene)
        path = bpy.path.abspath(b.gcode_file)
        try:
            st = os.stat(path)
            stamp = (st.st_size, st.st_mtime_ns)               # an edited program is read again
        except OSError:
            stamp = None
        start, rot0 = gcode.step_start(mach, jstate)
        key = (scene.name, a.name, b.gcode_file, path)
        sig = (stamp, tuple(round(x, 6) for x in mach.g54), tuple(mach.sign), tuple(round(x, 6) for x in mach.home),
               tuple(round(x, 6) for x in start), tuple(round(x, 6) for x in rot0) if rot0 is not None else None,
               tuple(j.name for j in mach.joints), tuple(ax.joint.name for ax in mach.axes.values()))
        hit = _PROG.get(key)
        if hit is not None and hit[0] == sig:
            return hit[1]
        prog, _note = gcode.read_program(scene, b, mach, start=start, rot=rot0)
        sch = gcode.core.Schedule(prog, gcode.timing(scene, a, b, mach))
    except Exception:  # noqa: BLE001
        return None
    ends = [[math.inf, 0, -math.inf, 0] for _ in range(3)]
    for p in sch.pieces:
        m = p.move
        for pt in [m.b] + ([m.at(i / 8) for i in range(1, 8)] if m.kind == "ARC" else []):
            for e, v in zip(ends, mach.values_for(pt)):
                if v < e[0]:
                    e[0], e[1] = v, m.line
                if v > e[2]:
                    e[2], e[3] = v, m.line
    if not math.isfinite(ends[0][0]):
        return None
    last = {j.name: float(v) for j, v in zip(mach.joints, mach.values_for(sch.pieces[-1].move.b))}
    try:
        gcode._end_state(scene, mach, sch, last)               # (tool lengths and turning axes too, as Build)
    except Exception:  # noqa: BLE001 – the last move's own end stands
        pass
    got = ({j.name: tuple(e) for j, e in zip(mach.joints, ends)}, {n: float(v) for n, v in last.items()})
    if len(_PROG) > 64:
        _PROG.clear()
    _PROG[key] = (sig, got)
    return got


def forget() -> None:
    _PROG.clear()
