"""Joints: rotate or slide subassemblies about an axis.

How a joint is built in Blender (all native, so playback and background renders
need no add-on code):

    base (the subassembly it sits on)
     └─ joint frame   empty on the axis, local Z = axis direction, never moves
         └─ joint motion  empty that turns about / slides along its Z
              └─ moving subassemblies (re-parented, CAD parent remembered)

The joint value is a custom property ``fr_value`` on the motion empty (radians
or metres) with min/max from the joint limits; a driver copies it into the
motion's Z rotation or Z location. Animation keys go on ``fr_value``.

Joints whose base is moved by another joint follow it: that gives chains
(a trolley on a luffing boom). Changes to the joint structure are made in the
CAD pose (every joint at 0, no free moves) and the pose is restored after.

Stacks (several joints on one subassembly, the moves add up): a new joint added
to objects that already move with joint A *rides on* A – its frame is parented
to A's motion empty and the chosen objects move to the new joint's motion:

    A frame └─ A motion └─ B frame └─ B motion └─ the subassembly

The newer joint's axis moves with the older one (slew, then luff). Nothing extra
is stored: "B rides on A" is ``B.frame.parent is A.motion``, so projects made
before stacks open unchanged. Removing a joint from a stack puts what it moved
and the joints riding on it down onto what it sat on.

Couplings (task 0012): a joint can *follow* another one (gears, telescopes, jaws,
spindles, racks, rolling wheels). The follower's ``fr_value`` gets a driver
``a * k + c`` reading the leader's ``fr_value``: a *simple expression*, which
Blender evaluates without Python, so files work with "Auto Run Python Scripts" off.
``k`` is the ratio in internal units (rad / m), worked out from what the owner
types (turns per turn, mm per mm, mm per turn, degrees per mm); ``c`` is the
offset. Chains A -> B -> C work (B's value is driven, C reads it); loops are refused.
A follower is never moved by hand, by poses or by animation steps; its limits only
warn. The structure is changed in the CAD pose with the coupling drivers muted.
Task 0857b: a follower can also follow by a curve through points (``FRJoint.curve``), add a second leader
(``follows2`` x ``ratio2``) and stop at its limits (``hold_at_limits``); ``core/follow_curve.Value`` works the whole
chain out as at most two sums of leaders, each through one driver curve (linear keys, a Cycles modifier when it
repeats): the arrow's own channel and its delta channel. Without one of the three nothing is written differently.

Motors: a rotate joint marked "Motor" has no limits and turns without end; the
"Run motor" animation step turns it at a speed (rpm) for a while.
"""

from __future__ import annotations

import contextlib
import functools
import json
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import follow_curve as FC
from . import build, module_props, update_motion

VALUE = "fr_value"
EPS = 1e-7
# Matrices are stored in single precision by Blender: differences below this are rounding,
# not a move (1e-5 m = 0.01 mm; 1e-5 in a rotation entry = 0.0006 degrees).
MOVE_EPS = 1e-5


# ---------------------------------------------------------------------------
# units
# ---------------------------------------------------------------------------

def to_display(kind: str, value: float) -> float:
    """Internal value (rad / m) -> what the user reads (degrees / mm)."""
    return math.degrees(value) if kind == "ROTATE" else value * 1000.0


def from_display(kind: str, value: float) -> float:
    return math.radians(value) if kind == "ROTATE" else value / 1000.0


def unit_label(kind: str) -> str:
    return "°" if kind == "ROTATE" else "mm"


# ---------------------------------------------------------------------------
# lookups
# ---------------------------------------------------------------------------

def joints(scene):
    return scene.fresing.joints


def find(scene, name: str):
    return scene.fresing.joints.get(name)


def is_valid(j) -> bool:
    return j.frame is not None and j.motion is not None and j.motion.parent is j.frame


def joint_of_object(scene, ob):
    """The joint that moves ``ob`` directly (ob is one of its members), or None."""
    p = ob.parent
    if p is None or p.get(build.PROP_KIND) != "joint":
        return None
    for j in scene.fresing.joints:
        if j.motion is p:
            return j
    return None


def joint_for_empty(scene, ob):
    for j in scene.fresing.joints:
        if ob is j.frame or ob is j.motion:
            return j
    return None


def members(j) -> list:
    return [m.obj for m in j.members if m.obj is not None]


# ---------------------------------------------------------------------------
# stacks: joints riding on other joints
# ---------------------------------------------------------------------------

def _is_motion(ob) -> bool:
    return ob is not None and ob.get(build.PROP_KIND) == "joint"


def rides_on(scene, j):
    """The joint whose motion carries ``j`` (``j`` sits on top of it in a stack), or None."""
    p = j.frame.parent if j.frame is not None else None
    if not _is_motion(p):
        return None
    for other in scene.fresing.joints:
        if other.motion is p:
            return other
    return None


def riders(scene, j) -> list:
    """Joints riding directly on ``j`` (their frame sits on its motion)."""
    if j.motion is None:
        return []
    return [r for r in scene.fresing.joints if r.frame is not None and r.frame.parent is j.motion]


def depth(scene, j) -> int:
    """How many joints ``j`` rides on (0 for a joint that sits on a part)."""
    d = 0
    seen = {j.name}
    below = rides_on(scene, j)
    while below is not None and below.name not in seen:
        d += 1
        seen.add(below.name)
        below = rides_on(scene, below)
    return d


def all_riders(scene, j) -> list:
    """Every joint above ``j`` in its stack."""
    out, todo, seen = [], riders(scene, j), {j.name}
    while todo:
        r = todo.pop(0)
        if r.name in seen:
            continue
        seen.add(r.name)
        out.append(r)
        todo += riders(scene, r)
    return out


def moved_objects(scene, j) -> list:
    """Everything ``j`` moves directly: its members and, through the joints riding on it, theirs."""
    out = []
    todo, seen = [j], set()
    while todo:
        x = todo.pop(0)
        if x.name in seen:
            continue
        seen.add(x.name)
        out += members(x)
        todo += riders(scene, x)
    return out


def tree_order(scene) -> tuple[list[int], dict[int, int]]:
    """Joint indices in list order with every stack under the joint it rides on, and each one's depth."""
    js = list(scene.fresing.joints)
    by_motion = {j.motion.name: i for i, j in enumerate(js) if j.motion is not None}
    kids: dict[int, list] = {}
    roots = []
    for i, j in enumerate(js):
        p = j.frame.parent if j.frame is not None else None
        below = by_motion.get(p.name) if _is_motion(p) else None
        if below is None or below == i:
            roots.append(i)
        else:
            kids.setdefault(below, []).append(i)
    order: list[int] = []
    depths: dict[int, int] = {}

    def walk(i, d):
        if i in depths:
            return
        order.append(i)
        depths[i] = d
        for k in kids.get(i, []):
            walk(k, d + 1)

    for r in roots:
        walk(r, 0)
    for i in range(len(js)):            # a broken loop (never made by the app): still list everything
        if i not in depths:
            walk(i, 0)
    return order, depths


def stack_info(scene, objs) -> tuple:
    """(joint, reason): the joint a new joint on ``objs`` would ride on (all of them move directly
    with it), or None; reason is non-empty when that cannot be decided (a mixed selection)."""
    owners = [(ob, joint_of_object(scene, ob)) for ob in objs if ob is not None]
    moving = [(ob, o) for ob, o in owners if o is not None]
    if not moving:
        return None, ""
    first_ob, first = moving[0]

    def label(ob):
        return ob.get(build.PROP_NAME, ob.name)

    for ob, o in owners:
        if o is None:
            return None, (f"'{label(first_ob)}' already moves with joint '{first.name}' and '{label(ob)}' "
                          "does not: add the joint to them one at a time")
        if o.name != first.name:                     # (list items are new Python objects each time: no 'is')
            return None, (f"'{label(first_ob)}' moves with joint '{first.name}' and '{label(ob)}' with "
                          f"'{o.name}': add the joint to them one at a time")
    return first, ""


# ---------------------------------------------------------------------------
# values and limits
# ---------------------------------------------------------------------------

TURN = 2.0 * math.pi
# A motor turns without end. Blender keeps animation keys and driver results in single
# precision: 10,000 turns (62,832 rad) is still to 0.004 rad, and 12 rpm for 13 hours.
MOTOR_RANGE = 10000 * TURN
# A follower is never stopped by its limits (they only warn): the value keeps this range.
FOLLOW_RANGE = (10000 * TURN, 100000.0)


def is_motor(j) -> bool:
    return j.kind == "ROTATE" and bool(j.is_motor)


def get_value(j) -> float:
    """The joint's value (rad / m). A follower's is worked out from the joint at the top of its chain:
    the copy Blender's driver writes into the follower is not always up to date (drivers run on
    several threads); its motion is, because that reads the top joint directly."""
    if j.motion is None:
        return 0.0
    if j.follows:
        fc = _coupling_fcurve(j)
        if fc is not None and not fc.mute:
            if has_more(j.id_data, j):
                v = worked_out(j.id_data, j)
                return v if v is not None else float(j.motion.get(VALUE, 0.0))
            top, f = chain_map(j.id_data, j)
            if top is not None and top.motion is not None:
                return float(f(float(top.motion.get(VALUE, 0.0))))
    return float(j.motion.get(VALUE, 0.0))


def limits(j) -> tuple[float, float]:
    """The range the joint may be set to (rad / m)."""
    if is_motor(j):
        return (-MOTOR_RANGE, MOTOR_RANGE)
    if not j.use_limits:
        return (-math.radians(3600), math.radians(3600)) if j.kind == "ROTATE" else (-1000.0, 1000.0)
    lo, hi = (j.rot_min, j.rot_max) if j.kind == "ROTATE" else (j.slide_min, j.slide_max)
    return (min(lo, hi), max(lo, hi))


def outside_limits(j, value: float) -> bool:
    """True when ``value`` is beyond the limits the owner set (a little rounding allowed)."""
    if not j.use_limits or is_motor(j):
        return False
    lo, hi = limits(j)
    tol = 1e-6 if j.kind == "ROTATE" else 1e-7
    return value < lo - tol or value > hi + tol


def clamp(j, value: float) -> float:
    lo, hi = limits(j)
    return min(max(value, lo), hi)


def set_value(j, value: float, use_limits: bool = True) -> float:
    if j.motion is None:
        return 0.0
    if j.follows:
        fc = _coupling_fcurve(j)
        if fc is not None and not fc.mute:
            return get_value(j)              # its leader decides (only the CAD pose mutes that and sets 0)
    v = clamp(j, value) if use_limits else value
    j.motion[VALUE] = float(v)
    tag_moved(j.motion)
    return v


# What Blender's own slider tags when a custom property is dragged (transform + data). A bare ``update_tag()`` tags
# "everything changed": on the 11,228-part stress model that made Blender go over every object again – 82 ms per drag
# step instead of 16 ms, whatever the size of the joint (task 0326). Followers, mechanisms, cables and hoses follow
# the same way with this tag.
MOVED = frozenset({"OBJECT", "DATA"})


def tag_moved(motion) -> None:
    """Tell Blender that a joint's motion empty got a new value: its drivers and what hangs under it update."""
    motion.update_tag(refresh=MOVED)


def apply_limits(j, model_size: float = 10.0, clamp: bool = True) -> None:
    """Push the joint limits into the slider of the value property.

    Blender clamps keyed and driven values to the property's min/max: a motor gets a range
    without a practical end, a follower one its limits never cut (they only warn)."""
    if j.motion is None:
        return
    lo, hi = limits(j)
    following = bool(j.follows)
    if j.kind == "ROTATE":
        soft = (lo, hi) if j.use_limits and not is_motor(j) else (-math.pi, math.pi)
        subtype = "ANGLE"
        if following:
            lo, hi = -FOLLOW_RANGE[0], FOLLOW_RANGE[0]
    else:
        reach = max(0.1, model_size)
        soft = (lo, hi) if j.use_limits else (-reach, reach)
        subtype = "DISTANCE"
        if following:
            lo, hi = -FOLLOW_RANGE[1], FOLLOW_RANGE[1]
    if following:
        desc = "Follows another joint: move that one (this joint's set-up shows which)"
    elif is_motor(j):
        desc = "Motor angle, in degrees (turns without end; 360° is one turn). Drag it, or type a number"
    elif j.kind == "ROTATE":
        desc = "Angle of the joint, in degrees (0 = CAD position). Drag it, or type a number"
    else:
        desc = "Position of the joint, in mm (0 = CAD position). Drag it, or type a number"
    ui = j.motion.id_properties_ui(VALUE)
    ui.update(min=lo, max=hi, soft_min=soft[0], soft_max=soft[1], subtype=subtype,
              step=100 if j.kind == "ROTATE" else 1, precision=1 if j.kind == "ROTATE" else 1,
              description=desc)
    cur = get_value(j)
    if clamp and not following and j.use_limits and (cur < lo or cur > hi):
        set_value(j, cur)
    if following and j.hold_at_limits:               # task 0857b: the limits are in its drivers
        fc = _coupling_fcurve(j)
        if fc is not None and not fc.mute:
            write_coupling(j.id_data, j)


def set_limits(j, lo: float, hi: float) -> None:
    """The joint's lowest and highest value (rad / m) at once, switched on (task 0852j): one look at the slider instead of
    one per field."""
    if j.kind == "ROTATE":
        _set_raw(j, use_limits=True, rot_min=lo, rot_max=hi)
    else:
        _set_raw(j, use_limits=True, slide_min=lo, slide_max=hi)
    apply_limits(j, _model_size(j.id_data))


# ---------------------------------------------------------------------------
# couplings: one joint follows another
# ---------------------------------------------------------------------------

# what the owner types as the ratio, per (leader type, follower type)
RATIO_UNITS = {
    ("ROTATE", "ROTATE"): "turns per turn",
    ("SLIDE", "SLIDE"): "mm per mm",
    ("ROTATE", "SLIDE"): "mm per turn",
    ("SLIDE", "ROTATE"): "° per mm",
}
DEFAULT_RATIOS = {
    ("ROTATE", "ROTATE"): 1.0,                     # same speed
    ("SLIDE", "SLIDE"): 1.0,                       # telescope section: as far again
    ("ROTATE", "SLIDE"): 5.0,                      # a 5 mm ball screw
    ("SLIDE", "ROTATE"): 360.0 / (math.pi * 100),  # a wheel of Ø100 mm rolling along
}
COUPLING_PATH = f'["{VALUE}"]'


def leader(scene, j):
    """The joint ``j`` follows, or None (it moves by itself, or the leader is gone)."""
    return scene.fresing.joints.get(j.follows) if j.follows else None


def followers(scene, j) -> list:
    """Joints that follow ``j`` directly (also as their second leader, task 0857b)."""
    return [x for x in scene.fresing.joints if x.follows and (x.follows == j.name or x.follows2 == j.name)]


def leaders(scene, j) -> list:
    """The joints ``j`` follows directly: none, one, or two (task 0857b)."""
    if not j.follows:
        return []
    return [x for x in (scene.fresing.joints.get(n) for n in (j.follows, j.follows2) if n) if x is not None]


def follows_any(scene, j, names) -> bool:
    """Does ``j`` follow one of the joints ``names``, directly or down a chain, by either leader?"""
    todo, seen = [j], set()
    while todo:
        x = todo.pop()
        if x.name in seen or not x.follows:
            continue
        seen.add(x.name)
        if x.follows in names or x.follows2 and x.follows2 in names:
            return True
        todo += leaders(scene, x)
    return False


def tops(scene, j) -> list:
    """The joints that move by themselves and move ``j`` (``j`` itself when it follows none; more than one with a second
    leader); empty when a leader is gone or the chain loops."""
    out, todo, done = [], [(j, frozenset())], set()
    while todo:
        x, above = todo.pop(0)
        if x.name in above:
            return []
        if x.name in done:
            continue
        done.add(x.name)
        if not x.follows:
            out.append(x)
            continue
        mine = leaders(scene, x)
        if len(mine) < 1 + bool(x.follows2):
            return []
        todo += [(y, above | {x.name}) for y in mine]
    return out


def all_followers(scene, j) -> list:
    """Every joint ``j`` drives, also through other followers (A drives B drives C)."""
    out, todo, seen = [], followers(scene, j), {j.name}
    while todo:
        x = todo.pop(0)
        if x.name in seen:
            continue
        seen.add(x.name)
        out.append(x)
        todo += followers(scene, x)
    return out


def driver_of(scene, j):
    """The joint at the top of ``j``'s chain of leaders (the one that really moves it): ``j`` itself
    when it moves by itself; None when the chain is broken (a leader gone) or loops."""
    x, seen = j, set()
    while x is not None and x.follows:
        if x.name in seen:
            return None
        seen.add(x.name)
        x = leader(scene, x)
    return x


def ratio_unit(lead_kind: str, kind: str) -> str:
    return RATIO_UNITS[(lead_kind, kind)]


def default_ratio(lead_kind: str, kind: str) -> float:
    return DEFAULT_RATIOS[(lead_kind, kind)]


def factor(lead_kind: str, kind: str, ratio: float) -> float:
    """The ratio as the owner types it -> follower value per leader value in internal units."""
    if lead_kind == kind:
        return float(ratio)
    if lead_kind == "ROTATE":                       # mm per turn -> m per rad
        return float(ratio) / 1000.0 / TURN
    return math.radians(float(ratio)) * 1000.0      # degrees per mm -> rad per m


def offset(j) -> float:
    """The follower's value when its leader is at 0 (rad / m)."""
    return float(j.couple_offset_angle if j.kind == "ROTATE" else j.couple_offset_dist)


def expression(k, c: float) -> str:
    """The driver expression: plain arithmetic, so Blender evaluates it without Python (``k`` a list: a x the first + b
    x the second …)."""
    e = " + ".join(f"{n} * {float(v)!r}" for n, v in zip("abcdefgh", k if isinstance(k, list) else [k]))
    if c > 0:
        e += f" + {float(c)!r}"
    elif c < 0:
        e += f" - {-float(c)!r}"
    return e


def follow_check(scene, j, name: str) -> str:
    """'' when ``j`` may follow the joint called ``name`` ('' = by itself), else the reason."""
    if not name:
        return ""
    if name == j.name:
        return "A joint cannot follow itself: pick another joint"
    lead = find(scene, name)
    if lead is None:
        return f"There is no joint called '{name}'"
    if not is_valid(lead):
        return f"'{name}' is broken (its arrow was deleted): remove it first"
    came = {name: ""}                                # joint -> the one that follows it, on the way up from ``name``
    todo = [lead]
    while todo:
        x = todo.pop(0)
        if not x.follows:
            continue
        for up in (x.follows, x.follows2):
            if up == j.name:
                chain, n = [], x.name
                while n and n != name:
                    chain.insert(0, n)
                    n = came[n]
                via = " → ".join(f"'{n}'" for n in chain)
                through = f" (through {via})" if via else ""
                return (f"'{name}' already follows '{j.name}'{through}: two joints cannot follow each other. "
                        f"Let one of them move by itself")
            y = find(scene, up) if up and up not in came else None    # (an old loop further up: not this joint's doing)
            if y is not None:
                came[up] = x.name
                todo.append(y)
    return ""


def chain_affine(scene, j):
    """(top, K, C): ``j``'s value = K * top's value + C, through its whole chain of leaders (the
    ratios and offsets of a chain combine into one straight line). top is None when a leader is
    gone or the chain loops; ``j`` itself (K 1, C 0) when it moves by itself. No straight line of one joint (a table, a
    curve, two leaders, a stop): None too."""
    if has_more(scene, j):
        top, m = chain_map(scene, j)
        return (top, m.k, m.c) if top is not None and not m.is_table else (None, 1.0, 0.0)
    k, c = 1.0, 0.0
    x, seen = j, set()
    while x.follows:
        if x.name in seen:
            return None, 1.0, 0.0
        seen.add(x.name)
        lead = leader(scene, x)
        if lead is None or x.couple_table:
            return None, 1.0, 0.0                   # (a table in the chain: no straight line, see chain_map)
        c += k * offset(x)
        k *= factor(lead.kind, x.kind, x.couple_ratio)
        x = lead
    return x, k, c


# ---------------------------------------------------------------------------
# "follows by table" (task 0080): a follower's value is a piecewise-straight function of its leader's, given by
# keys (a spool's turn against the metres of cable paid out: one straight piece per layer). The keys live on the
# follower's motion empty (``TABLE``: x0, y0, x1, y1 … in internal units, leader -> follower; straight beyond the
# ends); ``couple_table`` names who wrote them ("spool:Drum"). The drivers read the joint at the top of the chain,
# as ratio couplings do, and carry the whole chain's table as F-curve keys: no Python, scripts off, any fps.
# ---------------------------------------------------------------------------

TABLE = "fr_table"


class Map:
    """A chain of couplings as one function of the top joint's value: a straight line (``xs`` None: k, c) or a
    piecewise-straight table (``xs``, ``ys``, straight on beyond its ends)."""
    __slots__ = ("k", "c", "xs", "ys", "repeat")

    def __init__(self, k: float = 1.0, c: float = 0.0, xs=None, ys=None, repeat: bool = False):
        self.k, self.c, self.xs, self.ys = float(k), float(c), xs, ys
        self.repeat = repeat                        # task 0857b: the table is one round, again and again

    @property
    def is_table(self) -> bool:
        return self.xs is not None

    def __call__(self, x):
        if self.xs is None:
            return self.k * np.asarray(x, dtype=float) + self.c if np.ndim(x) else self.k * float(x) + self.c
        if self.repeat:
            return FC.Fn(self.xs, self.ys, True)(x)
        return interp(self.xs, self.ys, x)

    def then(self, k: float, c: float) -> "Map":
        """This map followed by y -> k * y + c."""
        if self.xs is None:
            return Map(k * self.k, k * self.c + c)
        return Map(xs=self.xs, ys=k * self.ys + c, repeat=self.repeat)


def interp(xs, ys, x):
    """Piecewise-straight through (xs, ys) (xs rising), straight on beyond both ends (as an F-curve with linear
    extrapolation)."""
    xs, ys = np.asarray(xs, dtype=float), np.asarray(ys, dtype=float)
    xv = np.asarray(x, dtype=float)
    out = np.interp(xv, xs, ys)
    if len(xs) >= 2:
        lo, hi = xv < xs[0], xv > xs[-1]
        if np.any(lo):
            out = np.where(lo, ys[0] + (xv - xs[0]) * (ys[1] - ys[0]) / max(xs[1] - xs[0], 1e-300), out)
        if np.any(hi):
            out = np.where(hi, ys[-1] + (xv - xs[-1]) * (ys[-1] - ys[-2]) / max(xs[-1] - xs[-2], 1e-300), out)
    return float(out) if np.ndim(out) == 0 else out


def table_of(j):
    """(xs, ys) of a table follower (internal units, leader -> follower), or None."""
    if j.motion is None or not j.couple_table or TABLE not in j.motion:
        return None
    a = np.asarray(j.motion[TABLE], dtype=float)
    if a.size < 4 or a.size % 2:
        return None
    return a[0::2].copy(), a[1::2].copy()


def chain_map(scene, j):
    """(top, Map): ``j``'s value as a function of the value of the joint at the top of its chain. top is None when a
    leader is gone, the chain loops, a table is missing or a chain holds two tables – and when two joints that move by
    themselves move it (``tops``, ``driven_value``, ``map_from``: task 0857b)."""
    if has_more(scene, j):
        v = value_of(scene, j)
        if v is None:
            return None, Map()
        names = v.tops() or [t.name for t in tops(scene, j)[:1]]
        parts = v.merged()
        if len(names) != 1 or len(parts) != 1:
            return None, Map()
        return find(scene, names[0]), _map_of(parts[0], names[0])
    steps = []                                      # from j up: ("ratio", k, c) or ("table", xs, ys)
    x, seen = j, set()
    while x.follows:
        if x.name in seen:
            return None, Map()
        seen.add(x.name)
        lead = leader(scene, x)
        if lead is None:
            return None, Map()
        if x.couple_table:
            t = table_of(x)
            if t is None:
                return None, Map()
            steps.append(("table",) + t)
        else:
            steps.append(("ratio", factor(lead.kind, x.kind, x.couple_ratio), offset(x)))
        x = lead
    tables = [i for i, st in enumerate(steps) if st[0] == "table"]
    if len(tables) > 1:
        return None, Map()
    if not tables:
        k, c = 1.0, 0.0
        for st in steps:                            # (j's own step first: value = k1 * (k2 * top + c2) + c1)
            c += k * st[2]
            k *= st[1]
        return x, Map(k, c)
    t = tables[0]
    ki, ci = 1.0, 0.0                               # the steps between the top and the table: top -> table's input
    for st in steps[t + 1:]:
        ci += ki * st[2]
        ki *= st[1]
    ko, co = 1.0, 0.0                               # the steps between the table and j: table's output -> j
    for st in steps[:t]:
        co += ko * st[2]
        ko *= st[1]
    xs, ys = steps[t][1], steps[t][2]
    if abs(ki) < 1e-300:
        return None, Map()
    tx = (xs - ci) / ki                             # the table's keys seen from the top joint
    order = np.argsort(tx, kind="stable")
    return x, Map(xs=tx[order], ys=ko * ys[order] + co)


def has_table(scene, j) -> bool:
    """Is a table somewhere in ``j``'s chain of leaders?"""
    return any(x.couple_table for x in _chain(scene, j))


# ---------------------------------------------------------------------------
# a curve, a second leader, a stop at the limits (task 0857b)
# ---------------------------------------------------------------------------

SECOND = ("delta_rotation_euler", "delta_location")     # the arrow's second channel, for what does not fit in one curve
MORE_TOPS = 6                                           # a driver's expression holds 255 characters


def _chain(scene, j) -> list:
    """``j`` and every joint it follows, by either leader, that is itself a follower."""
    out, todo, seen = [], [j], set()
    while todo:
        x = todo.pop()
        if x.name in seen or not x.follows:
            continue
        seen.add(x.name)
        out.append(x)
        todo += leaders(scene, x)
    return out


def holds(j) -> bool:
    """Does this follower stop at its limits?"""
    return bool(j.follows and j.hold_at_limits and j.use_limits and not is_motor(j))


def by_curve(j) -> bool:
    return bool(j.follows and len(j.curve) and not j.couple_table)


def has_more(scene, j) -> bool:
    """Is there a curve, a second leader or a stop in ``j``'s chain? Without one everything is as before task 0857b."""
    return any(x.follows2 or len(x.curve) and not x.couple_table or holds(x) for x in _chain(scene, j))


def curve_points(j) -> list:
    """[(leader's value, this joint's value)] as typed (degrees / mm)."""
    n = len(j.curve)
    x, y = np.empty(n, dtype=np.float32), np.empty(n, dtype=np.float32)
    j.curve.foreach_get("x", x)
    j.curve.foreach_get("y", y)
    return [(float(a), float(b)) for a, b in zip(x, y)]


def round_of(j, lead) -> float:
    """What one round of ``j``'s curve is, in the leader's degrees / mm: a turn, or all its points."""
    if lead is None or lead.kind == "ROTATE":
        return 360.0
    xs = [p[0] for p in curve_points(j)]
    return max(max(xs) - min(xs), 0.0) if len(xs) > 1 else 0.0


def _repeats(j, lead) -> bool:
    return bool(j.curve_repeat) and round_of(j, lead) > FC.CLOSE


_PER = {"ROTATE": math.degrees(1.0), "SLIDE": 1000.0}      # what the user reads per rad / m


@functools.lru_cache(maxsize=512)
def _curve_fn(points: tuple, repeat: bool, turn: float, lead_kind: str, kind: str) -> "FC.Fn":
    """The points as a function in internal units (rad / m)."""
    return FC.smooth(points, repeat, turn).of(_PER[lead_kind]).then(1.0 / _PER[kind])


def _signature(scene, j):
    """All that decides ``j``'s value, leaders before followers, as one tuple – or None when a leader is gone, a table
    is missing or the chain loops."""
    out, at, on = [], {}, set()

    def add(x) -> bool:
        if x.name in at:
            return True
        if x.name in on or x.motion is None:
            return False
        if not x.follows:
            at[x.name] = len(out)
            out.append((x.name,))
            return True
        on.add(x.name)
        mine = leaders(scene, x)
        if len(mine) < 1 + bool(x.follows2) or not all(add(y) for y in mine):
            return False
        lead = mine[0]
        if x.couple_table:
            t = x.motion.get(TABLE)
            if table_of(x) is None:
                return False
            how = ("table", tuple(float(v) for v in t))
        elif len(x.curve):
            how = ("curve", tuple(curve_points(x)), _repeats(x, lead), round_of(x, lead), lead.kind, x.kind)
        else:
            how = ("ratio", factor(lead.kind, x.kind, x.couple_ratio))
        second = (at[mine[1].name], factor(mine[1].kind, x.kind, x.ratio2)) if len(mine) > 1 else None
        at[x.name] = len(out)
        out.append((at[lead.name], how, second, offset(x), limits(x) if holds(x) else None))
        return True

    return tuple(out) if add(j) else None


@functools.lru_cache(maxsize=2048)
def _work_out(sig):
    """The ``core.follow_curve.Value`` of a signature, checked that Blender can draw it; or the ``TooMuch`` it raised."""
    vals = []
    try:
        for e in sig:
            if len(e) == 1:
                vals.append(FC.Value({e[0]: 1.0}))
                continue
            lead, how, second, c, lim = e
            v = vals[lead]
            if how[0] == "ratio":
                v = v.scaled(how[1])
            elif how[0] == "table":
                v = v.through(FC.Fn(how[1][0::2], how[1][1::2]))
            else:
                v = v.through(_curve_fn(*how[1:]))
            if second is not None:
                v = v.plus(vals[second[0]].scaled(second[1]))
            v = v.scaled(1.0, c)
            if lim is not None:
                try:
                    v = v.through(FC.held(*lim))
                    v.channels()
                except FC.TooMuch as exc:
                    raise FC.TooMuch(f"With the stop at its limits: {exc}") from exc
            vals.append(v)
        if any(len(p.ks) > MORE_TOPS for p in vals[-1].channels()):
            raise FC.TooMuch(f"More than {MORE_TOPS} joints would move this one: let some of them follow each other")
    except FC.TooMuch as exc:
        return exc
    return vals[-1]


def value_of(scene, j):
    """``j``'s value from the joints that move by themselves (``core.follow_curve.Value``), or None when it cannot be
    worked out (``cannot`` says why)."""
    sig = _signature(scene, j)
    v = _work_out(sig) if sig is not None else None
    return None if isinstance(v, FC.TooMuch) else v


def cannot(scene, j) -> str:
    """'' or why ``j``'s chain cannot have its curve, second leader or stop: too much at once (it stands still), or the
    app keeps its ratio itself; in words."""
    if not j.follows or not has_more(scene, j):
        return ""
    sig = _signature(scene, j)
    v = _work_out(sig) if sig is not None else None
    return str(v) if isinstance(v, FC.TooMuch) else _plain_only(scene, j)


def _plain_only(scene, j) -> str:
    """'' or whose speed or wheel ``j`` is: the app works out its ratio, and reads it as one."""
    s, n = scene.fresing, j.name
    if j.couple_table:
        return f"'{n}' follows by a table that the app works out: it takes no curve, second joint or stop"
    for it in s.cables:
        if it.joint == n:
            return (f"'{n}' is the speed of the cable '{it.name}': it moves by itself or follows by a plain ratio, "
                    "without a curve, a second joint or a stop")
        if any(c.joint == n and (c.coupled or c.made_joint) for c in it.contacts):
            return f"'{n}' turns with the cable '{it.name}', at the ratio the app keeps: it takes only that"
    for it in s.tracks:
        if n in (it.joint, it.drive):
            return (f"'{n}' is the speed of the track '{it.name}': it moves by itself or follows by a plain ratio, "
                    "without a curve, a second joint or a stop")
        if any(w.joint == n and (w.coupled or w.made_joint) for w in it.wheels):
            return f"'{n}' turns with the track '{it.name}', at the ratio the app keeps: it takes only that"
    for c in s.waycovers:
        if any(sec.joint == n for sec in c.sections):
            return f"'{n}' is a section of a way cover: the app works out its share of the travel"
    return ""


def played(scene, j, frames) -> np.ndarray | None:
    """``j``'s value at each of ``frames`` from the keys of the joints that move it (one without keys stands where it
    is); None when it cannot be worked out."""
    from . import animation
    frames = np.asarray(frames, dtype=float)
    path, values = f'["{VALUE}"]', {}
    names = [t.name for t in tops(scene, j)]
    if not names:
        return None
    for n in names:
        m = find(scene, n).motion
        if m is None or m.animation_data is not None and any(d.data_path == path for d in m.animation_data.drivers):
            return None
        cb = animation._bag(m)
        fc = next((c for c in cb.fcurves if c.data_path == path), None) if cb is not None else None
        v = np.array([fc.evaluate(f) for f in frames]) if fc is not None else \
            np.full(len(frames), float(m.get(VALUE, 0.0)))
        lim = m.id_properties_ui(VALUE).as_dict()            # (Blender holds a keyed value between these)
        values[n] = np.clip(v, lim.get("min", -np.inf), lim.get("max", np.inf))
    if not j.follows:
        return values[names[0]]
    if has_more(scene, j):
        v = worked_out(scene, j, values)
        return None if v is None else np.broadcast_to(np.asarray(v, dtype=float), frames.shape)
    top, f = chain_map(scene, j)
    return None if top is None else np.asarray(f(values[top.name]), dtype=float)


def reach_of(scene, j, ranges: dict) -> tuple | None:
    """(lowest, highest value) of ``j`` while the joints that move it go anywhere in ``ranges`` ({name: (lo, hi)}; one
    not named stands where it is); None when it cannot be worked out."""
    names = [t.name for t in tops(scene, j)]
    if not names:
        return None
    box = {n: sorted(ranges.get(n) or (get_value(find(scene, n)),) * 2) for n in names}
    if len(names) == 1:
        f = map_from(scene, j, names[0])
        if f is None:
            return None
        lo, hi = box[names[0]]
        if f.is_table:
            return FC.Fn(f.xs, f.ys, f.repeat).range_over(lo, hi)
        a, b = float(f(lo)), float(f(hi))
        return min(a, b), max(a, b)
    rng = np.random.default_rng(857)                      # (two joints at once: tried at many places and the corners)
    share = np.concatenate([np.array(np.meshgrid(*[(0.0, 1.0)] * len(names))).reshape(len(names), -1).T,
                            rng.random((4000, len(names)))])
    v = worked_out(scene, j, {n: box[n][0] + share[:, i] * (box[n][1] - box[n][0]) for i, n in enumerate(names)})
    return None if v is None else (float(np.min(v)), float(np.max(v)))


def leader_words(j) -> str:
    """"'Boom'", or "'Sun' and 'Ring'" with a second leader: for the texts that say what ``j`` follows."""
    return f"'{j.follows}' and '{j.follows2}'" if j.follows2 else f"'{j.follows}'"


def worked_out(scene, j, values: dict | None = None):
    """``j``'s value with the joints that move by themselves at ``values`` (name -> rad / m or an array; else as they
    stand now); None when it cannot be worked out."""
    v = value_of(scene, j)
    if v is None:
        return None
    values = values or {}
    return v({n: values[n] if n in values else get_value(find(scene, n)) for n in v.tops()})


def map_from(scene, j, top_name: str) -> Map | None:
    """``j``'s value as a function of the one joint ``top_name`` while the others stand as they do now; None when that
    joint does not move it, or not as one curve."""
    if not has_more(scene, j):
        top, m = chain_map(scene, j)
        return m if top is not None and top.name == top_name else None
    v = value_of(scene, j)
    if v is None or top_name not in v.tops():
        return None
    now = {n: get_value(find(scene, n)) for n in v.tops() if n != top_name}

    def rest(ks):
        return sum(k * now[n] for n, k in ks if n != top_name)
    one = FC.Value({top_name: v.ks.get(top_name, 0.0)}, v.c + rest(v.ks.items()))
    for inner, f in v.curves:
        k = dict(inner).get(top_name, 0.0)
        one = one.plus(FC.Value({}, 0.0, ((((top_name, 1.0),), f.of(k, rest(inner))),)) if k else
                       FC.Value({}, f(rest(inner))))
    parts = one.merged()
    return _map_of(parts[0], top_name) if len(parts) == 1 else None


def _map_of(part, name: str) -> Map:
    if part.fn is None:
        return Map(part.ks.get(name, 0.0), part.c)
    return Map(xs=part.fn.xs, ys=part.fn.ys, repeat=part.fn.repeat)


def _part_driver(fc, scene, part, bias: float) -> None:
    """One driver: the sum of ``part``'s joints, through its curve; ``bias`` added and taken off again (see BIAS)."""
    names = list(part.ks) or [tops(scene, find(scene, fc.id_data["fr_joint"]))[0].name]
    ks = [part.ks.get(n, 0.0) for n in names]
    if part.fn is None:
        _scripted(fc, [find(scene, n).motion for n in names], expression(ks, part.c + bias))
        if bias:
            _unbias(fc, 1.0)
        return
    f = part.fn
    if f.repeat and f.rise:                          # (only with a second curve: ``channels`` takes it out else)
        f = f.begun(0.381966)                        # see below: its seam lies where no whole turn or round number does
    gap = float(np.diff(f.xs).min())                 # Blender merges keys closer than 0.01: read the sum larger
    # … and takes a place within 1e-4 of a key for the key: 1e-7 rad / m of the joint's own at x 1000
    s = next((q for q in (1e3, 1e4, 1e5, 1e6) if gap * q >= KEY_GAP), 1e6)
    _scripted(fc, [find(scene, n).motion for n in names], expression([k * s for k in ks], part.c * s + BIAS))
    x = f.xs * s
    keep = np.concatenate([[True], (np.diff(x[:-1]) >= KEY_GAP) & (x[-1] - x[1:-1] >= KEY_GAP), [True]])
    _linear_keys(fc, x[keep] + BIAS, f.ys[keep] + bias)
    if f.repeat:                                     # (Blender wants it first of the modifiers)
        m = fc.modifiers.new("CYCLES")
        # ("with offset" now and then counts the round and the place in it from two sides at the seam: a whole round wrong)
        m.mode_before = m.mode_after = "REPEAT_OFFSET" if f.rise else "REPEAT"
        m.cycles_before = m.cycles_after = 0
    _take_off(fc, bias)


def _write_more(scene, j) -> bool:
    """The drivers of a joint with a curve, a second leader or a stop in its chain (``_write_one`` took the old ones
    off). False when it cannot be worked out."""
    v = value_of(scene, j)
    if v is None:
        return False
    parts = v.channels()
    path, index = _channel(j.kind)
    _part_driver(j.motion.driver_add(path, index), scene, parts[0], BIAS)
    fc = j.motion.driver_add(COUPLING_PATH)
    if len(parts) == 1:
        _part_driver(fc, scene, parts[0], 0.0)
        return True
    _part_driver(j.motion.driver_add("delta_" + path, index), scene, parts[1], BIAS)
    _scripted(fc, [j.motion] * 2, "a + b", (f"{path}[{index}]", f"delta_{path}[{index}]"))
    return True


def more_of(j) -> dict:
    """The curve, second leader and stop of ``j`` as plain data ({} when it has none of them)."""
    out: dict = {}
    if len(j.curve):
        out["curve"] = [[x, y] for x, y in curve_points(j)]
        out["repeat"] = bool(j.curve_repeat)
    if j.follows2:
        out["follows2"], out["ratio2"] = j.follows2, float(j.ratio2)
    if j.hold_at_limits:
        out["hold"] = True
    return out


def put_more(j, more: dict | None) -> None:
    """``more_of`` back onto ``j`` ({} or None: none of them). The drivers are the caller's (``write_coupling``)."""
    more = more or {}
    _set_curve(j, more.get("curve") or (), more.get("repeat", False))
    _set_raw(j, follows2=str(more.get("follows2", "")), ratio2=float(more.get("ratio2", 1.0)),
             hold_at_limits=bool(more.get("hold", False)))


def _set_curve(j, points, repeat: bool) -> None:
    n = len(points)
    if len(j.curve) != n:
        j.curve.clear()
        for _ in range(n):
            j.curve.add()
    if n:
        j.curve.foreach_set("x", np.array([p[0] for p in points], dtype=np.float32))
        j.curve.foreach_set("y", np.array([p[1] for p in points], dtype=np.float32))
    j.curve_index = min(max(j.curve_index, 0), max(n - 1, 0))
    _set_raw(j, curve_repeat=bool(repeat))


_STATE = ("follows", "couple_table", "couple_ratio", "couple_offset_angle", "couple_offset_dist", "use_limits",
          "rot_min", "rot_max", "slide_min", "slide_max")
GOOD = "_good_follow"                                   # a joint's settings as they last could be worked out (JSON)


def _state(j) -> dict:
    """All that decides how ``j`` follows, as plain data."""
    return {**{k: getattr(j, k) for k in _STATE}, "more": more_of(j)}


def _put_state(j, was: dict) -> None:
    _set_raw(j, **{k: was[k] for k in _STATE})
    put_more(j, was["more"])


def _too_much(scene, j) -> str:
    """'' or why ``j`` stands still: its chain is more than Blender's curves can do."""
    sig = _signature(scene, j) if j.follows and has_more(scene, j) else None
    v = _work_out(sig) if sig is not None else None
    return str(v) if isinstance(v, FC.TooMuch) else ""


def _refusal(scene, j, stood=()) -> str:
    """'' or why ``j``, or a joint behind it that is not in ``stood``, cannot follow as set now."""
    for x in (j, *all_followers(scene, j)):
        why = cannot(scene, x) if x.name not in stood else ""
        if why:
            return why if x == j else f"'{x.name}' follows '{j.name}': {why}"
    return ""


def _try(scene, j, change) -> None:
    """RuntimeError in words when ``change()`` (settings only, no drivers) gives a chain that cannot be worked out.
    ``j`` is as before in any case."""
    was = _state(j)
    stood = {x.name for x in (j, *all_followers(scene, j)) if cannot(scene, x)}
    try:
        change()
        why = _refusal(scene, j, stood)
    finally:
        _put_state(j, was)
    if why:
        raise RuntimeError(why)


def _note_good(scene, j) -> None:
    """Remember how ``j`` and all above it follow while it can be worked out: what a refused number goes back to."""
    if not has_more(scene, j) or value_of(scene, j) is None:
        return
    for x in _chain(scene, j):
        now = json.dumps(_state(x))
        if x.get(GOOD) != now:
            x[GOOD] = now


def typed(scene, j) -> None:
    """A number of ``j``'s coupling was typed in the panel (its ratio, offset, a point, a limit it stops at). One that
    ``j`` or a joint behind it cannot take goes back to the last one that worked, with the reason in red."""
    from . import animation
    why = _refusal(scene, j)
    if why and j.get(GOOD):
        was = json.loads(j[GOOD])
        if was["follows"] == j.follows and was["couple_table"] == j.couple_table:
            _put_state(j, was)
            j["_follow_error"] = why
            write_coupling(scene, j)
            return
    if j.get("_follow_error"):
        j["_follow_error"] = ""
    if not in_batch(scene) and animation.has_keys(scene) and has_more(scene, j):
        animation.clear_keys(scene)                     # (what Build worked out behind it is no longer right)
    write_coupling(scene, j)


def _change_more(scene, j, change) -> None:
    """``change()`` alters ``j``'s curve, second leader or stop: kept when ``j`` and all that follow it can be worked
    out, else put back and RuntimeError in words. A built animation is taken off first."""
    _try(scene, j, change)
    from . import animation
    if not in_batch(scene) and animation.has_keys(scene):
        animation.clear_keys(scene)
    change()
    write_coupling(scene, j)
    apply_limits(j, _model_size(scene))
    if not in_batch(scene):
        _update(scene)


def _needs_leader(j) -> None:
    if not j.follows:
        raise RuntimeError(f"'{j.name}' moves by itself: let it follow a joint first")
    if j.couple_table:
        raise RuntimeError(f"'{j.name}' follows '{j.follows}' by a table that the app works out: it takes no curve and "
                           "no second joint")


def set_curve(scene, j, points, repeat: bool = False) -> None:
    """``j`` follows its leader by the smooth curve through ``points`` [(leader's value, ``j``'s value)] in degrees / mm;
    no points: by its ratio again. ``repeat``: again every turn of the leader (a sliding leader: every time it has gone
    past all points). Raises RuntimeError with the reason when it cannot."""
    points = [(float(x), float(y)) for x, y in points]
    if points:
        _needs_leader(j)
        if len(points) > FC.MOST_POINTS:
            raise RuntimeError(f"A curve has {FC.MOST_POINTS} points at most: this one has {len(points)}")
        if not all(math.isfinite(v) for p in points for v in p):
            raise RuntimeError("One of the points is not a number")
        if any(abs(v) > FC.BIGGEST for p in points for v in p):
            raise RuntimeError(f"A point lies further than {FC.BIGGEST:.0f}° or mm away: type a smaller number")
    _change_more(scene, j, lambda: _set_curve(j, points, repeat))


def second_check(scene, j, name: str) -> str:
    """'' when ``j`` may follow the joint ``name`` as its second leader, else the reason."""
    if name and name == j.follows:
        return f"'{j.name}' follows '{name}' already: pick another joint, or change the ratio above"
    return follow_check(scene, j, name)


def set_second(scene, j, name: str, ratio: float | None = None) -> None:
    """``j`` also follows the joint ``name``: what that one gives (x ``ratio``, as typed) is added. '' = no second one.
    Raises RuntimeError with the reason when not allowed."""
    if name:
        _needs_leader(j)
        why = second_check(scene, j, name)
        if why:
            raise RuntimeError(why)
        lead, old = find(scene, name), find(scene, j.follows2) if j.follows2 else None
        if ratio is None:
            ratio = float(j.ratio2) if old is not None and old.kind == lead.kind else default_ratio(lead.kind, j.kind)
    _change_more(scene, j, lambda: _set_raw(j, follows2=name, ratio2=float(ratio if ratio is not None else 1.0)))


def set_hold(scene, j, on: bool) -> None:
    """``j`` stops at its limits while its leader goes on (or goes past them again, as without)."""
    if on and j.follows and j.couple_table:
        raise RuntimeError(_plain_only(scene, j))
    _change_more(scene, j, lambda: _set_raw(j, hold_at_limits=bool(on)))


def _lose_leader(scene, f, name: str) -> bool:
    """The joint ``name`` that ``f`` follows is going: ``f`` stays where it is. True when it moves by itself from now
    on; False when only its second leader goes (what that one gave stays as part of the offset)."""
    if f.follows == name or f.follows2 != name:
        _free(scene, f)
        return True
    gave = factor(find(scene, name).kind, f.kind, f.ratio2) * get_value(find(scene, name))
    _set_raw(f, follows2="", ratio2=1.0,
             **{"couple_offset_angle" if f.kind == "ROTATE" else "couple_offset_dist": offset(f) + gave})
    write_coupling(scene, f)
    return False


def _drop_table(j) -> None:
    if j.couple_table:
        _set_raw(j, couple_table="")
    if j.motion is not None and TABLE in j.motion:
        del j.motion[TABLE]


def set_table(scene, j, name: str, xs, ys, owner: str) -> None:
    """Make ``j`` follow the joint called ``name`` by a table: ``j``'s value = the piecewise-straight function
    through (xs, ys) of the leader's value (internal units: rad / m; xs rising; straight on beyond the ends).
    ``owner`` says who wrote it ("spool:Drum"): the panel shows it, and only that owner replaces it. Raises
    RuntimeError with the reason when not allowed. A built animation is taken off first."""
    reason = follow_check(scene, j, name)
    if reason:
        raise RuntimeError(reason)
    xs, ys = np.asarray(xs, dtype=float), np.asarray(ys, dtype=float)
    if xs.ndim != 1 or xs.shape != ys.shape or len(xs) < 2 or not np.all(np.isfinite(xs)) or \
            not np.all(np.isfinite(ys)) or np.any(np.diff(xs) <= 0.0):
        raise RuntimeError(f"The table for '{j.name}' is not usable (it needs two or more rising keys)")
    lead = find(scene, name)
    if has_table(scene, lead) or any(x.couple_table for x in all_followers(scene, j)):
        raise RuntimeError(f"'{j.name}' cannot follow '{name}' by a table: a table is in that chain already")
    if has_more(scene, lead):                       # (task 0857b: a drum on a curve goes on for ever, or not evenly)
        raise RuntimeError(f"'{j.name}' cannot follow '{name}' by a table: '{name}' follows by a curve, two joints or "
                           "a stop. Pick a joint that moves by itself, or follows by a plain ratio")
    from . import animation
    if not in_batch(scene) and animation.has_keys(scene):
        animation.clear_keys(scene)
    from . import idprops
    idprops.store_array(j.motion, TABLE, np.column_stack([xs, ys]).reshape(-1), dtype=np.float64)
    put_more(j, None)
    _set_raw(j, follows=name, couple_table=str(owner), couple_ratio=1.0, couple_offset_angle=0.0,
             couple_offset_dist=0.0)
    write_coupling(scene, j)
    apply_limits(j, _model_size(scene))
    if not in_batch(scene):
        _update(scene)


KEY_GAP = 0.02                                      # Blender merges F-curve keys closer than 0.01 (CLAUDE.md 8)


def table_keys(xs, ys):
    """(keys x, keys y, k): the table as a driver curve's keys at k x the leader's value. Keys closer than
    ``KEY_GAP`` would be merged by Blender: the leader's value is read x 1000 (a slide's metres as mm, an angle as
    mrad) when that keeps them apart, and keys still closer than that are left out (their neighbours stay)."""
    xs, ys = np.asarray(xs, dtype=float), np.asarray(ys, dtype=float)
    gaps = np.diff(xs)
    k = 1000.0 if len(gaps) and float(gaps.min()) < KEY_GAP else 1.0
    x = xs * k
    keep = [0]
    for i in range(1, len(x) - 1):
        if x[i] - x[keep[-1]] >= KEY_GAP and x[-1] - x[i] >= KEY_GAP:
            keep.append(i)
    if len(x) > 1:
        keep.append(len(x) - 1)
    keep = np.asarray(keep)
    return x[keep], ys[keep], k


def _table_driver(fc, source, m: Map, bias: float) -> None:
    """A driver that reads ``source``'s value and maps it through the table: expression ``a + 2.0`` (never a small
    number), the keys moved by the same 2.0 along x and by ``bias`` along y, linear between and beyond them; an
    additive generator takes ``bias`` off again."""
    xs, ys, k = table_keys(m.xs, m.ys)
    _scripted(fc, source, expression(k, BIAS))
    _linear_keys(fc, xs + BIAS, ys + bias)
    _take_off(fc, bias)


def _linear_keys(fc, xs, ys) -> None:
    kp = fc.keyframe_points
    kp.clear()                                      # (a new driver curve may come with keys of its own)
    n = len(xs)
    kp.add(n)
    co = np.empty(2 * n, dtype=np.float32)
    co[0::2] = xs
    co[1::2] = ys
    kp.foreach_set("co", co)
    lin = bpy.types.Keyframe.bl_rna.properties["interpolation"].enum_items["LINEAR"].value
    kp.foreach_set("interpolation", np.full(n, lin, dtype=np.int32))
    kp.foreach_set("handle_left", co)
    kp.foreach_set("handle_right", co)
    fc.extrapolation = "LINEAR"


def _take_off(fc, bias: float) -> None:
    """An additive generator that takes ``bias`` off again."""
    if bias:
        g = fc.modifiers.new("GENERATOR")
        g.mode = "POLYNOMIAL"
        g.poly_order = 1
        g.use_additive = True
        g.coefficients = (-bias, 0.0)


def _channel(kind: str) -> tuple[str, int]:
    return ("rotation_euler", 2) if kind == "ROTATE" else ("location", 2)


def _coupling_fcurves(j) -> list:
    """A follower's drivers: on its value (what the panel shows) and on its motion (what moves)."""
    ad = j.motion.animation_data if j.motion is not None else None
    if ad is None:
        return []
    out = [fc for fc in (ad.drivers.find(COUPLING_PATH),) if fc is not None]
    path, index = _channel(j.kind)
    fc = ad.drivers.find(path, index=index)
    if fc is not None and fc.driver.type == "SCRIPTED":
        out.append(fc)
    fc = ad.drivers.find("delta_" + path, index=index)     # task 0857b: a second curve
    if fc is not None:
        out.append(fc)
    return out


def _drop_second(j) -> None:
    """The arrow's second channel empty again (task 0857b)."""
    ad = j.motion.animation_data
    if ad is None:
        return
    for path in SECOND:
        if ad.drivers.find(path, index=2) is not None:
            j.motion.driver_remove(path, 2)
            getattr(j.motion, path)[2] = 0.0


def _coupling_fcurve(j):
    ad = j.motion.animation_data if j.motion is not None else None
    return ad.drivers.find(COUPLING_PATH) if ad is not None else None


def _remove_coupling_driver(j) -> None:
    if j.motion is None:
        return
    try:
        j.motion.driver_remove(COUPLING_PATH)
    except TypeError:
        pass


def _scripted(fc, source, expr: str, paths=()) -> None:
    """``expr`` of a, b … = the values of ``source`` (one object, or a list with a letter each)."""
    for m in list(fc.modifiers):                    # (Blender may add an identity generator)
        fc.modifiers.remove(m)
    drv = fc.driver
    drv.type = "SCRIPTED"
    for v in list(drv.variables):
        drv.variables.remove(v)
    for i, ob in enumerate(source if isinstance(source, list) else [source]):
        var = drv.variables.new()
        var.name = "abcdefgh"[i]
        var.type = "SINGLE_PROP"
        var.targets[0].id_type = "OBJECT"
        var.targets[0].id = ob
        var.targets[0].data_path = paths[i] if paths else COUPLING_PATH
    drv.expression = expr


def _write_one(scene, j) -> bool:
    """One joint's drivers. A follower's value AND its motion both read the joint at the top of its
    chain (never the follower's own value, nor a leader in between): Blender evaluates drivers on
    several threads and does not always finish a driven value before another driver reads it, which
    showed as a follower one frame behind. Returns False when the chain is broken (no coupling then)."""
    if j.motion is None:
        return True
    _remove_coupling_driver(j)
    _drop_second(j)
    more = has_more(scene, j)
    if more and value_of(scene, j) is not None:             # task 0857b: a curve, a second leader, a stop
        j.motion.driver_remove(*_channel(j.kind))
        _write_more(scene, j)
        j.motion.update_tag()
        return True
    top, m = (None, Map()) if more else chain_map(scene, j) if j.follows else (j, Map())
    if not j.follows or top is None or top.motion is None:
        path, index = _channel(j.kind)
        ad = j.motion.animation_data
        fc = ad.drivers.find(path, index=index) if ad is not None else None
        if fc is None or fc.driver.type != "AVERAGE" or not driver_biased(j):
            _add_driver(j.motion, j.kind)               # back to "the motion follows its own value"
        j.motion.update_tag()
        return not j.follows
    path, index = _channel(j.kind)
    for p, i in (("rotation_euler", 2), ("location", 2)):
        try:
            j.motion.driver_remove(p, i)
        except TypeError:
            pass
    if m.is_table:                                  # (task 0080)
        _table_driver(j.motion.driver_add(COUPLING_PATH), top.motion, m, 0.0)
        _table_driver(j.motion.driver_add(path, index), top.motion, m, BIAS)
        if j.couple_table == "lifting:rope":        # task 0858d: a crane's drum also turns with what the winch pays out
            from . import lifting_rope
            lifting_rope.joint_written(scene, j)
        j.motion.update_tag()
        return True
    k, c = m.k, m.c
    _scripted(j.motion.driver_add(COUPLING_PATH), top.motion, expression(k, c))
    fc = j.motion.driver_add(path, index)
    _scripted(fc, top.motion, expression(k, c + BIAS))           # never a small number (see BIAS)
    _unbias(fc, 1.0)
    j.motion.update_tag()
    return True


def write_coupling(scene, j) -> bool:
    """Make the drivers of ``j`` and of every joint that follows it (through it) match their settings.
    Returns False when ``j`` follows a joint that is missing (it then moves by its own value)."""
    ok = _write_one(scene, j)
    behind = all_followers(scene, j)
    for x in behind:
        _write_one(scene, x)
    for x in (j, *behind):
        _note_good(scene, x)
    return ok


def _set_raw(j, **values) -> None:
    """Set joint settings without their update callbacks (no re-check, no driver rebuild)."""
    for k, v in values.items():
        j[k] = v
        if k in ("follows", "follows2"):
            j["_old_" + k] = v              # the panel's callback goes back to this one when refused


def _free(scene, j) -> None:
    """``j`` stops following and stays exactly where it is (also beyond its limits)."""
    v = get_value(j)
    _set_raw(j, follows="")
    _drop_table(j)
    if len(j.curve) or j.follows2:                # (nothing without a leader; the tick at the limits stays)
        put_more(j, {"hold": j.hold_at_limits})
    write_coupling(scene, j)                     # its own drivers, and those of the joints behind it
    set_value(j, v, use_limits=False)
    apply_limits(j, _model_size(scene), clamp=False)


def set_follows(scene, j, name: str, ratio: float | None = None, offset_value: float | None = None) -> None:
    """Make ``j`` follow the joint called ``name``, or move by itself again (``name`` = '').

    A new combination of joint types starts with its usual ratio (1, 5 mm per turn...) and no
    offset; ``ratio`` / ``offset_value`` (as typed: turns per turn, mm per turn, ° per mm...;
    offset in rad / m) set them at once. Raises RuntimeError with the reason when not allowed.
    A built animation is taken off first (as for every change to the joints)."""
    reason = follow_check(scene, j, name)
    if reason:
        raise RuntimeError(reason)
    old = leader(scene, j)
    lead = find(scene, name) if name else None

    def change():                                   # (settings only: tried first, so a refusal changes nothing)
        if lead is None:
            _set_raw(j, follows="", couple_table="")
            put_more(j, {"hold": j.hold_at_limits})
            return
        same = old is not None and old.kind == lead.kind and not j.couple_table
        _set_raw(j, couple_table="")                # (a ratio from now on; the table's owner writes it again)
        if not same:
            _set_raw(j, couple_ratio=default_ratio(lead.kind, j.kind), couple_offset_angle=0.0, couple_offset_dist=0.0)
            _set_curve(j, (), False)                # (its points were degrees or mm of another kind of joint)
        if j.follows2 == name:
            _set_raw(j, follows2="", ratio2=1.0)
        if ratio is not None:                       # (a plain coupling asked for: nothing beside it, task 0857b)
            put_more(j, None)
            _set_raw(j, couple_ratio=float(ratio))
        if offset_value is not None:
            _set_raw(j, **{"couple_offset_angle" if j.kind == "ROTATE" else "couple_offset_dist": float(offset_value)})
        _set_raw(j, follows=name)
    if name or j.follows:
        _try(scene, j, change)
    from . import animation
    if not in_batch(scene) and animation.has_keys(scene):      # (a batch's CAD pose took them off)
        animation.clear_keys(scene)
    if not name:
        if j.follows:
            _free(scene, j)
        if not in_batch(scene):              # a batch updates once at its end (task 0093)
            _update(scene)
        return
    change()
    _drop_table(j)
    write_coupling(scene, j)
    apply_limits(j, _model_size(scene))
    if not in_batch(scene):
        _update(scene)


def refresh_couplings(scene, names=None, update: bool = True) -> list[str]:
    """Rewrite every coupling driver (after a model update, a type change...). A follower whose
    leader is gone (or which would loop) moves by itself from then on; returns those warnings.

    Task 0686: ``names`` = only these joints and the joints that follow them (directly or down a chain) – a crane's
    own joints, not every joint of the project; ``update`` False leaves the scene update to the caller."""
    warnings = []
    size = _model_size(scene)
    js = list(scene.fresing.joints)
    if names is not None:
        want = set(names)
        grew = True
        while grew:                                  # the followers of the named joints, down their chains
            grew = False
            for j in js:
                if j.name not in want and j.follows and (j.follows in want or j.follows2 in want):
                    want.add(j.name)
                    grew = True
        js = [j for j in js if j.name in want]
    for j in js:
        if j.follows and follow_check(scene, j, j.follows):
            warnings.append(f"Joint '{j.name}' followed '{j.follows}', which is gone or not possible any more: "
                            "it moves by itself now")
            _set_raw(j, follows="")
            put_more(j, {"hold": j.hold_at_limits})
        elif j.follows and j.follows2 and second_check(scene, j, j.follows2):       # task 0857b
            warnings.append(f"Joint '{j.name}' also followed '{j.follows2}', which is gone or not possible any more: "
                            f"it follows only '{j.follows}' now")
            _set_raw(j, follows2="", ratio2=1.0)
    while True:                                      # task 0857b: a leader went, or became another type: the first one
        stuck = next((x for x in js if _too_much(scene, x)   # of a chain that this leaves with too much at once
                      and not any(_too_much(scene, y) for y in leaders(scene, x))), None)
        if stuck is None:
            break
        warnings.append(f"Joint '{stuck.name}' cannot follow {leader_words(stuck)} any more ({_too_much(scene, stuck)}): "
                        "it moves by itself now")
        _set_raw(stuck, follows="")
        put_more(stuck, {"hold": stuck.hold_at_limits})
    for j in js:
        if j.motion is None:
            continue
        _write_one(scene, j)
        if j.follows:
            apply_limits(j, size)
            _note_good(scene, j)
    if update:
        _update(scene)
    return warnings


def driven_value(scene, j, values: dict | None = None) -> float:
    """The value ``j`` has when the joints that move by themselves are at ``values`` (name -> value;
    a joint not in it: its current value). Works without the scene being updated."""
    values = values or {}
    if has_more(scene, j):
        v = worked_out(scene, j, values)
        return get_value(j) if v is None else v
    top, m = chain_map(scene, j)
    if top is None:                                 # a leader is gone: the driver is stale too
        return get_value(j)
    return float(m(values.get(top.name, get_value(top))))


def couplings_simple(scene) -> bool:
    """True when every coupling driver is a simple expression (works with scripts disabled)."""
    for j in scene.fresing.joints:
        for fc in _coupling_fcurves(j):
            if not fc.driver.is_simple_expression:
                return False
    return True


def _mute_couplings(scene, mute: bool, only=None) -> list[str]:
    """Mute (or un-mute) the coupling drivers; returns the motion names whose drivers changed.

    A muted follower's motion goes to its CAD place (its driven channel at 0)."""
    changed = []
    for j in scene.fresing.joints:
        if j.motion is None or (only is not None and j.motion.name not in only):
            continue
        fcs = [fc for fc in _coupling_fcurves(j) if fc.mute != mute]
        if not fcs:
            continue
        for fc in fcs:
            fc.mute = mute
        if mute:
            path, index = _channel(j.kind)
            getattr(j.motion, path)[index] = 0.0
            if len(fcs) > 2:
                getattr(j.motion, "delta_" + path)[index] = 0.0
        changed.append(j.motion.name)
        j.motion.update_tag()
    return changed


def set_motor(scene, j, on: bool) -> None:
    """Mark a rotate joint as a motor: no limits, it turns without end."""
    if on and j.kind != "ROTATE":
        raise RuntimeError("Only a rotate joint can be a motor")
    _set_raw(j, is_motor=bool(on))
    if on:
        _set_raw(j, use_limits=False)
    elif j.kind == "ROTATE":
        # no longer a motor: back within ±10 turns, at the same angle (no visible jump)
        v = get_value(j)
        lo, hi = limits(j)
        if not lo <= v <= hi:
            set_value(j, math.remainder(v, TURN), use_limits=False)
    apply_limits(j, _model_size(scene))


# ---------------------------------------------------------------------------
# the CAD pose (all joints at 0, no free moves)
# ---------------------------------------------------------------------------

def model_objects(scene):
    return [ob for ob in scene.objects if ob.get(build.PROP_KIND) in build.MODEL_KINDS]


def _is_identity(m: Matrix) -> bool:
    ident = Matrix.Identity(4)
    return all(abs(m[r][c] - ident[r][c]) < MOVE_EPS for r in range(4) for c in range(4))


def _same(a: Matrix, b: Matrix) -> bool:
    return all(abs(a[r][c] - b[r][c]) < MOVE_EPS for r in range(3) for c in range(4))


def _model_objs(scene, objs):
    """The model objects of ``objs`` (task 0686), or of the whole scene when ``objs`` is None."""
    if objs is None:
        return model_objects(scene)
    return [ob for ob in objs if ob is not None and ob.get(build.PROP_KIND) in build.MODEL_KINDS]


def free_moves(scene, objs=None) -> dict:
    """{object name: delta} for every object moved away from its rest position.

    A model's root is never a free move (task 0093): moved or turned by hand (a second copy of the same STEP
    placed beside the first), it keeps that place through Build, poses, saved scenes and model updates.
    ``objs`` (task 0686): only these objects (one model's), not every object of the scene."""
    out = {}
    for ob in _model_objs(scene, objs):
        if ob.get(build.PROP_ROOT):
            continue
        rest = build.rest_basis(ob)
        basis = ob.matrix_basis
        if _same(basis, rest):              # cheap test first: almost nothing is moved
            continue
        try:
            delta = rest.inverted() @ basis
        except ValueError:
            continue
        if not _is_identity(delta):
            out[ob.name] = delta
    return out


def apply_free_moves(scene, deltas: dict, reset_others: bool = True, objs=None) -> None:
    """Put the free moves ``deltas`` ({name: delta}) on; ``reset_others``: every other model object back on its rest
    place. ``objs`` (task 0686): only these objects are looked at."""
    for ob in _model_objs(scene, objs):
        if ob.get(build.PROP_ROOT):              # the root keeps where the user put it (also an old saved delta)
            continue
        d = deltas.get(ob.name)
        if d is not None:
            ob.matrix_basis = build.rest_basis(ob) @ d
        elif reset_others:
            rest = build.rest_basis(ob)
            if not _same(ob.matrix_basis, rest):
                ob.matrix_basis = rest


def _update(scene) -> None:
    try:
        bpy.context.view_layer.update()
    except Exception:
        pass


# ---------------------------------------------------------------------------
# the CAD pose of the touched chains only (task 0488)
# ---------------------------------------------------------------------------
#
# A joint's place depends only on the parts it touches (its moving parts, the part it sits on, the clicked part) and
# on what carries them: their parent chains (Blender's parents and the CAD parents). When nothing on those chains is
# out of its CAD place – every joint on them at 0 and leading itself, no free move, no mechanism link, no cylinder,
# no constraint below a model's top, no keys – the model already stands in its CAD pose there: nothing is changed,
# nothing is updated, and places are worked out from the chains (``_place``). Otherwise the whole model goes into its
# CAD pose the old way (study 0468 row 6: 12 s at 100k parts, 0.4 s this way).

BASES_OK = "fr_bases_ok"  # on a scene: ``build.ensure_bases`` ran (every model object has its CAD matrices; an import
#                           stores them itself), so a new joint does not walk every object again
_CHAIN = [0]            # > 0 while a chain pose is in force: places come from the parent chains, no scene update
CHAIN_STATS: list = []  # the last chain poses: {"chain": n objects, "fast": bool, "why": reason} (tests, PC check)


def chain_objects(objs) -> dict:
    """{name: object} of ``objs`` and everything that carries them: Blender's parents and the CAD parents (a part a
    joint moves keeps its CAD parent; when the joint lets it go, it goes back there)."""
    on: dict = {}
    todo = [ob for ob in objs if ob is not None]
    while todo:
        x = todo.pop()
        try:
            name = x.name
        except ReferenceError:
            continue
        if name in on:
            continue
        on[name] = x
        if x.parent is not None:
            todo.append(x.parent)
        cad = x.get(build.PROP_CAD_PARENT)
        if isinstance(cad, bpy.types.Object):
            todo.append(cad)
    return on


_TRANSFORM = ("location", "rotation_euler", "rotation_quaternion", "rotation_axis_angle", "scale", "delta_location",
              "delta_rotation_euler", "delta_rotation_quaternion", "delta_scale")


def _moves_by_itself(ob) -> bool:
    """True when keys or drivers set ``ob``'s place (a joint's own motion driver is not counted here)."""
    ad = ob.animation_data
    if ad is None:
        return False
    if ad.action is not None:
        return True
    return any(fc.data_path in _TRANSFORM for fc in ad.drivers)


def chain_reason(scene, on: dict) -> str:
    """'' when the chains ``on`` (``chain_objects``) already stand in their CAD pose and their places can be worked out
    from the parent chains; else why the whole model has to go into its CAD pose."""
    s = scene.fresing
    if s.anim_baked:
        return "a built animation"
    for a in s.animations:
        for b in a.blocks:
            if getattr(b, "seq_preview", 0.0) != 0.0:
                return "an assembly sequence preview"
    for x in on.values():
        kind = x.get(build.PROP_KIND)
        if kind == "joint":
            j = find(scene, x.get("fr_joint", ""))
            if j is None or j.motion is None or j.motion.name != x.name:
                return f"'{x.name}' belongs to no joint"
            if j.follows:
                return f"'{j.name}' follows another joint"
            if abs(get_value(j)) > 1e-9:
                return f"'{j.name}' is not at 0"
            if any(fc.data_path not in (f'["{VALUE}"]', "rotation_euler", "location") for fc in
                   (x.animation_data.drivers if x.animation_data is not None else ())):
                return f"'{j.name}' has other drivers"
            if x.animation_data is not None and x.animation_data.action is not None:
                return f"'{j.name}' has keys"
        elif kind in build.JOINT_KINDS and kind != "joint_frame":
            return f"'{x.name}' is part of a cylinder or a mechanism"
        elif _moves_by_itself(x):
            return f"'{x.name}' has keys or drivers"
        if x.parent is not None and x.parent_type != "OBJECT":
            return f"'{x.name}' hangs on a bone or a vertex"
        if any(c.enabled for c in x.constraints):
            if x.parent is not None:
                return f"'{x.name}' has a constraint"
            if x.hide_viewport:
                return f"'{x.name}' is hidden and has a constraint"
        if kind in build.MODEL_KINDS and not x.get(build.PROP_ROOT):
            if not _same(x.matrix_basis, build.rest_basis(x)):
                return f"'{x.name}' was moved by hand"
    for m in s.mechanisms:
        for ln in m.links:
            if ln.empty is not None and ln.empty.name in on:
                return f"mechanism '{m.name}'"
    return ""


def chained() -> bool:
    """True inside a chain pose: nothing was updated, read places with ``_place``."""
    return _CHAIN[0] > 0


def chain_world(ob) -> Matrix:
    """``ob``'s world place in the CAD pose of its chain, worked out from its parent chain (no scene update needed).
    A joint's motion sits on its frame (value 0); a model's top takes its evaluated place (vessel motion's Child Of on
    a model root, task 0085) when a constraint moves it, else its own matrix."""
    xs = []
    x = ob
    while x.parent is not None:
        xs.append(x)
        x = x.parent
    if any(c.enabled for c in x.constraints):
        M = x.matrix_world.copy()
    else:
        M = x.matrix_basis.copy()
    for y in reversed(xs):
        M = M @ y.matrix_parent_inverse
        if not _is_motion(y):
            M = M @ y.matrix_basis
    return M


def _place(scene, ob) -> Matrix:
    """World place of ``ob`` in the CAD pose in force. In a chain pose nothing on the chains changed since the last
    update, so it is Blender's own (``logic.world``: also for a part disabled in viewports) – the same numbers the axis
    was picked with; else ``world_of``."""
    if chained() and scene.name in _BATCH_CHAIN:
        return world_of(scene, ob)              # (checks its chain first; a new empty from its parents)
    if chained():
        from . import logic
        return logic.world(ob)
    return world_of(scene, ob)


def _evaluated(objs) -> str:
    """'' when Blender's places of ``objs`` are those their chains give now (the scene was updated since the last
    change); else why not – then the old way updates it."""
    from . import logic
    for ob in objs:
        if ob is None:
            continue
        a, b = logic.world(ob), chain_world(ob)
        tol = 1e-5 * (1.0 + a.translation.length)
        if any(abs(a[r][c] - b[r][c]) > (tol if c == 3 else 1e-5) for r in range(3) for c in range(4)):
            return f"'{ob.name}' was not updated yet"
    return ""


def _here(ob) -> Matrix:
    """Task 0488a: ``ob``'s place for remove / set_base – Blender's own in a chain pose (``logic.world``), else
    ``matrix_world`` exactly as before (``world_of`` differs by float noise: a failed model update gave a cylinder
    back 1e-6 m longer)."""
    if chained():
        from . import logic
        return logic.world(ob)
    return ob.matrix_world.copy()


def _settle(ob, world: Matrix) -> None:
    """In a chain pose: ``ob`` (a joint empty just made or moved) answers ``matrix_world`` with its new place at once,
    as after a scene update (its own numbers are already set; Blender works the rest out at its next update)."""
    if not chained():
        return
    basis = ob.matrix_basis.copy()
    ob.matrix_world = world             # the runtime place (also sets the numbers from a parent that may be stale …)
    ob.matrix_basis = basis             # … which are put back exactly


@contextlib.contextmanager
def cad_pose(scene, objs=None):
    """The model in its CAD pose for a moment (``_cad_pose``), the rope a crane's winch pays out at sea taken in (0858d)."""
    from . import winch_sea
    with winch_sea.slack(scene), _cad_pose(scene, objs):
        yield


@contextlib.contextmanager
def _cad_pose(scene, objs=None):
    """Temporarily put the model in its CAD pose; restore joint values and free moves after.

    ``objs`` (task 0488): the parts an edit touches (members, base, clicked part, the joint's motion). When their
    chains already stand in the CAD pose, nothing is changed or updated and ``chained()`` is True inside: read places
    with ``_place``. Otherwise (or with no ``objs``) the whole model goes into its CAD pose."""
    st = _BATCH_CHAIN.get(scene.name)
    if st is not None and st["chain"]:          # task 0532a: inside a chain batch
        if objs is None:
            _to_whole(scene, "a whole-model CAD pose was asked for")
        else:
            _cover(scene, objs)
        if chained():
            yield
            return
    sc_st = _SCOPE.get(scene.name)
    if sc_st is not None and not sc_st["whole"] and objs is not None and _scope_covers(scene, objs):
        yield                                   # task 0686: inside a model scope that holds these chains already
        return
    if objs is not None and not in_batch(scene):
        on = chain_objects(objs)
        why = chain_reason(scene, on) or _evaluated(objs)
        stat = {"chain": len(on), "fast": not why, "why": why, "scope": "chain" if not why else "whole",
                "objects": 0}
        CHAIN_STATS.append(stat)
        del CHAIN_STATS[:-20]
        if not why:
            _CHAIN[0] += 1
            try:
                yield
            finally:
                _CHAIN[0] -= 1
            return
        if MODEL_SCOPE[0] and sc_st is None:    # task 0686: the CAD pose of the models that hold them
            swhy, roots, objects, js = model_scope(scene, objs)
            _scope_stat(swhy, roots, objects, js, "cad_pose")
            if not swhy:
                stat.update(scope="model", objects=len(objects))
                _SCOPE[scene.name] = {"roots": set(roots), "objs": set(objects), "joints": {j.name for j in js},
                                      "stack": None, "stat": stat, "whole": False}
                try:
                    with _scope_cad_pose(scene, objects, js, read=objs):
                        yield
                finally:
                    _SCOPE.pop(scene.name, None)
                return
            stat["why"] = f"{why}; {swhy}"
    with _whole_cad_pose(scene):
        yield


@contextlib.contextmanager
def _whole_cad_pose(scene):
    """The whole model in its CAD pose: every joint at 0, no free move, every mechanism link on its CAD place."""
    from . import animation
    animation.clear_keys(scene)            # baked keys would fight the pose; rebuilt on demand
    values = {j.name: get_value(j) for j in scene.fresing.joints if not j.follows}
    deltas = free_moves(scene)
    muted = _mute_couplings(scene, True)     # a follower with an offset is not at 0 when its leader is
    for j in scene.fresing.joints:
        set_value(j, 0.0, use_limits=False)      # through set_value: tags the driver for an update
    apply_free_moves(scene, {}, reset_others=True)
    from . import linkages, logic
    links = linkages.cad_enter(scene)        # mechanisms (task 0014): every link on its CAD place
    wake = logic.awake(scene)                # task 0381a: hidden parts' places are read in the CAD pose too
    wake.__enter__()
    _update(scene)
    try:
        yield
    finally:
        try:
            linkages.cad_leave(scene, links)
            apply_free_moves(scene, {n: d for n, d in deltas.items() if n in bpy.data.objects}, reset_others=False)
            for j in scene.fresing.joints:
                if j.name in values and j.motion is not None:
                    set_value(j, values[j.name], use_limits=False)
            _mute_couplings(scene, False, only=muted)
            _update(scene)
        finally:
            wake.__exit__(None, None, None)  # disabled again on their right places


# ---------------------------------------------------------------------------
# the CAD pose of the models an edit touches (task 0686)
# ---------------------------------------------------------------------------
#
# When the chains of the parts an edit touches are NOT in their CAD pose (a joint on them not at 0, a follower – a
# crane's telescope –, a cylinder, a hand move), the old way put the WHOLE project into its CAD pose: every joint of
# every model at 0, every free move off, every hidden part woken – 8 s a time beside the 100k ship (study 0669: six of
# them when a library crane is placed). Only the models that hold those chains need it: their own joints at 0, their
# couplings muted, their free moves off, their hidden parts woken – the same places for every object of those models
# (their chains run through nothing else), and nothing of any other model is touched. A joint, follower or cylinder
# that reaches into another model takes that model in too; a mechanism, a built animation or keys, and an assembly
# sequence preview keep the whole-model way.

MODEL_SCOPE = [True]       # tests switch it off (``[False]``) to compare with the whole-model way
_SCOPE: dict = {}          # scene name -> {"roots", "objs", "joints", "stack", "stat", "whole"} while a model scope holds
SCOPE_STATS: list = []     # the last model scopes: {"roots": n, "objects": n, "joints": n, "why": reason} (tests)


def _root_of(ob, memo: dict):
    """The model root ``ob`` belongs to (its CAD structure; a joint empty: the part it sits on), or None."""
    try:
        return build.model_root_of(ob, memo)
    except ReferenceError:
        return None


def _scope_reason(scene) -> str:
    """'' when a model scope may be used at all; else why the whole model goes into its CAD pose."""
    s = scene.fresing
    if s.anim_baked:
        return "a built animation"
    for a in s.animations:
        for b in a.blocks:
            if getattr(b, "seq_preview", 0.0) != 0.0:
                return "an assembly sequence preview"
    return ""


def _cylinder_objs(c) -> list:
    out = [c.frame, c.pin, c.barrel_empty, c.rod_empty]
    for coll in (c.barrel, c.rod, c.stages, c.stage_empties):
        out.extend(r.obj for r in coll)
    return [o for o in out if o is not None]


def model_scope(scene, objs, maps=None) -> tuple:
    """(why not, roots, objects, joints) – the models that hold ``objs`` and the chains above them, as a scope for
    ``_scope_cad_pose``: ``roots`` {name: root}, ``objects`` {name: object} (every root with everything below it in
    Blender's parent tree), ``joints`` the joints whose motion lies in it. ``why`` '' when it can be used."""
    why = _scope_reason(scene)
    if why:
        return why, {}, {}, []
    from . import tree_maps
    maps = maps or tree_maps.Maps()
    memo: dict = {}
    roots: dict = {}
    for x in chain_objects(objs).values():
        r = _root_of(x, memo)
        if r is not None:
            roots[r.name] = r
    if not roots:
        return "outside every model", {}, {}, []
    s = scene.fresing
    objects: dict = {}
    js: list = []
    while True:
        for r in roots.values():
            if r.name in objects:
                continue
            objects[r.name] = r
            for o in maps.children_recursive(r):
                objects[o.name] = o
        more: dict = {}
        js = [j for j in s.joints if j.motion is not None and j.motion.name in objects]
        inside = {j.name for j in js}
        for j in s.joints:                          # a follower outside of a leader inside moves with it: its model too
            if j.name not in inside and j.follows and j.motion is not None and _leads(scene, j, inside):
                r = _root_of(j.motion, memo)
                if r is not None and r.name not in roots:
                    more[r.name] = r
        for c in s.cylinders:                       # a cylinder between two models: both
            cos = _cylinder_objs(c)
            if any(o.name in objects for o in cos):
                for o in cos:
                    if o.name not in objects:
                        r = _root_of(o, memo)
                        if r is not None and r.name not in roots:
                            more[r.name] = r
        if not more:
            break
        roots.update(more)
    for m in s.mechanisms:
        for ln in m.links:
            if ln.empty is not None and ln.empty.name in objects:
                return f"mechanism '{m.name}'", {}, {}, []
    return "", roots, objects, js


def _leads(scene, j, names) -> bool:
    """True when ``j`` follows one of ``names`` (directly or down its chain of leaders)."""
    seen = set()
    while j is not None and j.follows and j.name not in seen:
        if j.follows in names:
            return True
        seen.add(j.name)
        j = find(scene, j.follows)
    return False


@contextlib.contextmanager
def _scope_cad_pose(scene, objects: dict, js: list, read=()):
    """The models of a scope in their CAD pose (``_whole_cad_pose`` for those models only): their joints at 0, their
    couplings muted, their free moves off, their hidden parts woken; one update in, one out. When the scope already
    stands in its CAD pose (every joint at 0 – a crane just made –, no free move, nothing hidden) and Blender's places
    of ``read`` are evaluated, nothing is changed: only the update on the way out (what was made inside)."""
    obs = list(objects.values())
    names = {j.name for j in js}
    values = {j.name: get_value(j) for j in js if not j.follows}
    deltas = free_moves(scene, objs=obs)
    from . import logic
    if (not deltas and all(abs(get_value(j)) <= 1e-9 for j in js)
            and not any(logic.app_disabled(o) for o in obs) and not _evaluated([o for o in read if _alive(o)])):
        if SCOPE_STATS:
            SCOPE_STATS[-1]["still"] = True
        try:
            yield
        finally:
            _update(scene)                  # (what was made inside, as the old way's update on the way out)
        return
    muted = _mute_couplings(scene, True, only={j.motion.name for j in js})
    for j in js:
        set_value(j, 0.0, use_limits=False)
    apply_free_moves(scene, {}, reset_others=True, objs=obs)
    wake = logic.awake(scene, objs=obs)
    wake.__enter__()
    _update(scene)
    try:
        yield
    finally:
        try:
            alive = [o for o in obs if _alive(o)]
            apply_free_moves(scene, {n: d for n, d in deltas.items() if n in bpy.data.objects}, reset_others=False,
                             objs=alive)
            for j in scene.fresing.joints:
                if j.name in names and j.name in values and j.motion is not None:
                    set_value(j, values[j.name], use_limits=False)
            _mute_couplings(scene, False, only=muted)
            _update(scene)
        finally:
            wake.__exit__(None, None, None)


def _alive(ob) -> bool:
    try:
        ob.name
        return True
    except ReferenceError:
        return False


def _scope_stat(why, roots, objects, js, kind) -> dict:
    stat = {"kind": kind, "roots": len(roots), "objects": len(objects), "joints": len(js), "why": why}
    SCOPE_STATS.append(stat)
    del SCOPE_STATS[:-20]
    return stat


def _scope_covers(scene, objs) -> bool:
    """True when the scope in force holds the chains of ``objs`` (their models are in it)."""
    st = _SCOPE.get(scene.name)
    if st is None or st["whole"]:
        return False
    memo: dict = {}
    for x in chain_objects([o for o in objs if o is not None and _alive(o)]).values():
        if x.name in st["objs"]:
            continue
        r = _root_of(x, memo)
        if r is not None and r.name not in st["roots"]:
            return False
    return True


_BATCH: dict = {}          # scene name -> names of the joint empties made in its batch (model updates, the demo)
_BATCH_CHAIN: dict = {}    # scene name -> {"on": names checked, "stack": ExitStack} while its batch is a chain pose
BATCH_STATS: list = []     # the last batches: {"chain": bool, "why": reason, "grown": n, "whole_at": n} (tests)


@contextlib.contextmanager
def _batch(scene, objs=None):
    """Build several joints in one CAD pose with no scene update in between (task 0093: one update per joint cost
    0.1 s on the demo's 1,250 parts, 69 s for its 415 joints; task 0052: two each before that). The CAD pose is
    evaluated once on the way in; a joint empty made inside has no world matrix until the update on the way out, so
    ``create`` reads every place through ``world_of`` (works out the new empties' places from their parents).

    ``objs`` (task 0532a): the parts the batch touches. When their chains already stand in their CAD pose (0488's
    ``chain_reason``), nothing is posed: one scene update on the way out instead of two whole-model poses (0.85 s each
    beside the stress model). Every part read later in the batch (``create``, ``world_of``, ``_place``) is checked the
    same way when first met; one whose chain is not in its CAD pose turns the batch into the whole-model pose there
    (an update first, as between two separate edits). None = the whole-model pose, as before."""
    if objs is not None and not in_batch(scene) and not chained():
        on = chain_objects(objs)
        from . import animation
        why = (chain_reason(scene, on) or ("animation keys" if animation.has_keys(scene) else "")
               or _evaluated(list(on.values())))     # (keys: the whole pose takes them off, as before)
        stat = {"chain": not why, "why": why, "grown": 0, "whole_at": -1, "scope": "chain" if not why else "whole",
                "objects": 0}
        BATCH_STATS.append(stat)
        del BATCH_STATS[:-20]
        if not why:
            stack = contextlib.ExitStack()
            _BATCH[scene.name] = set()
            _BATCH_CHAIN[scene.name] = {"on": set(on), "stack": stack, "stat": stat, "chain": True}
            _CHAIN[0] += 1
            try:
                with stack:
                    yield
            finally:
                st = _BATCH_CHAIN.pop(scene.name, None)
                if st is not None and st["chain"]:
                    _CHAIN[0] -= 1
                    _BATCH.pop(scene.name, None)
                    _update(scene)               # the new empties, drivers and attached parts
                else:
                    _BATCH.pop(scene.name, None)  # (the whole pose's own exit updated)
            return
        if MODEL_SCOPE[0] and scene.name not in _SCOPE:   # task 0686: the CAD pose of the models that hold them
            swhy, roots, objects, js = model_scope(scene, list(on.values()))
            _scope_stat(swhy, roots, objects, js, "batch")
            stat.update(scope="model" if not swhy else "whole", objects=len(objects))
            if not swhy:
                stack = contextlib.ExitStack()
                with _scope_cad_pose(scene, objects, js, read=list(on.values())):
                    _BATCH[scene.name] = set()
                    _SCOPE[scene.name] = {"roots": set(roots), "objs": set(objects), "joints": {j.name for j in js},
                                          "stack": stack, "stat": stat, "whole": False}
                    try:
                        with stack:
                            yield
                    finally:
                        _SCOPE.pop(scene.name, None)
                        _BATCH.pop(scene.name, None)
                return
            stat["why"] = f"{why}; {swhy}"
    with cad_pose(scene):
        _BATCH[scene.name] = set()
        try:
            yield
        finally:
            _BATCH.pop(scene.name, None)


def _cover(scene, objs) -> None:
    """Task 0532a: in a chain batch, make sure the chains of ``objs`` stand in their CAD pose too; else turn the batch
    into the whole-model CAD pose from here on."""
    sc_st = _SCOPE.get(scene.name)
    if sc_st is not None and sc_st["stack"] is not None and not sc_st["whole"]:
        made = _BATCH.get(scene.name, ())
        if not _scope_covers(scene, [o for o in objs if o is not None and _alive(o) and o.name not in made]):
            _scope_to_whole(scene, "a part of another model was met in the batch")
        return
    st = _BATCH_CHAIN.get(scene.name)
    if st is None or not st["chain"]:
        return
    made = _BATCH.get(scene.name, ())
    todo = []
    for ob in objs:
        try:
            if ob is not None and ob.name not in st["on"]:
                todo.append(ob)
        except ReferenceError:                  # (deleted meanwhile: nothing of it is read)
            continue
    if not todo:
        return
    on = chain_objects(todo)
    fresh = {n: o for n, o in on.items() if n not in st["on"] and n not in made}
    if not fresh:
        return
    why = chain_reason(scene, fresh) or _evaluated(list(fresh.values()))
    if not why:
        st["on"].update(fresh)
        st["stat"]["grown"] += len(fresh)
        return
    _to_whole(scene, why)


def _to_whole(scene, why: str) -> None:
    """A chain batch goes on in the whole-model CAD pose (task 0532a)."""
    st = _BATCH_CHAIN.get(scene.name)
    if st is None or not st["chain"]:
        return
    made = _BATCH.get(scene.name, ())
    st["chain"] = False
    st["stat"]["why"] = why
    st["stat"]["whole_at"] = len(made)
    _CHAIN[0] -= 1
    _update(scene)                               # what the batch made so far, as between two separate edits
    st["stack"].enter_context(_whole_cad_pose(scene))


def _scope_to_whole(scene, why: str) -> None:
    """A model-scope batch goes on in the whole-model CAD pose (task 0686), as a chain batch does (``_to_whole``)."""
    st = _SCOPE.get(scene.name)
    if st is None or st["whole"]:
        return
    st["whole"] = True
    st["stat"]["why"] = why
    st["stat"]["scope"] = "whole"
    st["stat"]["whole_at"] = len(_BATCH.get(scene.name, ()))
    _update(scene)
    st["stack"].enter_context(_whole_cad_pose(scene))


def in_batch(scene) -> bool:
    return scene.name in _BATCH


def batch_made(scene, objs) -> None:
    """Tell the running batch that ``objs`` were made in it (task 0622a: the workshop's doors – their empties and parts
    are made, parented and placed in Python before their joints, and no scene update has run since). ``world_of``
    then works their places out from their parents' (``matrix_parent_inverse @ matrix_basis``) instead of reading a
    ``matrix_world`` that is still the identity. Only objects made since the batch began and whose parents are set
    (and themselves made in it, or evaluated before): anything else would be read from its basis, not from Blender."""
    new = _BATCH.get(scene.name)
    if new is None:
        raise RuntimeError("joints.batch_made: no joint batch is running for this scene")
    new.update(ob.name for ob in objs if ob is not None)


def world_of(scene, ob) -> Matrix:
    """``ob``'s world matrix, also for a joint empty made a moment ago in the same batch (Blender fills its
    ``matrix_world`` only at the next update). Everything else in a batch is in the CAD pose, evaluated on entry,
    and keeps its world place when a joint takes it over or lets it go. In a chain batch (task 0532a) it is
    Blender's own place (``logic.world``: also for a part disabled in viewports), once its chain was checked."""
    new = _BATCH.get(scene.name)
    if not new or ob.name not in new:
        if scene.name in _SCOPE:
            _cover(scene, [ob])                  # task 0686: a part of another model turns the batch whole
        if chained() and scene.name in _BATCH_CHAIN:
            _cover(scene, [ob])
            if chained():
                from . import logic
                return logic.world(ob)
        return ob.matrix_world.copy()
    parent = world_of(scene, ob.parent) if ob.parent is not None else Matrix.Identity(4)
    return parent @ ob.matrix_parent_inverse @ ob.matrix_basis


# ---------------------------------------------------------------------------
# building blocks
# ---------------------------------------------------------------------------

def axis_matrix(origin: Vector, direction: Vector) -> Matrix:
    d = Vector(direction).normalized()
    rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    return Matrix.Translation(Vector(origin)) @ rot


def _parent_world(ob) -> Matrix:
    if ob.parent is None:
        return Matrix.Identity(4)
    return ob.parent.matrix_world @ ob.matrix_parent_inverse


def _set_world(ob, world: Matrix, parent_world: Matrix | None = None) -> None:
    pw = _parent_world(ob) if parent_world is None else parent_world
    ob.matrix_basis = pw.inverted() @ world


def _moved_by(ob, motion) -> bool:
    """True when ``motion`` is above ``ob`` in the real (Blender) parent chain."""
    p = ob
    while p is not None:
        if p is motion:
            return True
        p = p.parent
    return False


def _model_size(scene) -> float:
    s = scene.fresing
    if s.bounds_valid:
        return max(0.1, (Vector(s.bounds_max) - Vector(s.bounds_min)).length)
    return 5.0


def _new_empty(name: str, kind: str, collection, size: float, display: str) -> bpy.types.Object:
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_type = display
    ob.empty_display_size = size
    ob[build.PROP_KIND] = kind
    ob.lock_location = (True,) * 3
    ob.lock_rotation = (True,) * 3
    ob.lock_scale = (True,) * 3
    collection.objects.link(ob)
    return ob


# Blender 5.2.3 writes 0 instead of a driver's result when that result is a small positive number (below
# about 0.0001: 0.1 mm for a slide, found by task 0026 – a joint 0.05 mm from its CAD position sat at it). So
# no motion driver ever gives a small number: it works out ``value + BIAS`` (an average with a constant second
# input, or the expression plus BIAS), and a generator modifier on the driver takes BIAS off again. No Python:
# files keep working with scripts off.
BIAS = 2.0
BIAS_PROP = "fr_bias"


def _unbias(fc, factor: float) -> None:
    """Generator on a motion driver: result = factor * raw - BIAS."""
    for m in list(fc.modifiers):
        fc.modifiers.remove(m)
    g = fc.modifiers.new("GENERATOR")
    g.mode = "POLYNOMIAL"
    g.poly_order = 1
    g.coefficients = (-BIAS, factor)


def _add_driver(motion, kind: str) -> None:
    path, index = ("rotation_euler", 2) if kind == "ROTATE" else ("location", 2)
    for p, i in (("rotation_euler", 2), ("location", 2)):
        try:
            motion.driver_remove(p, i)
        except TypeError:
            pass
    motion[BIAS_PROP] = BIAS
    fc = motion.driver_add(path, index)
    drv = fc.driver
    drv.type = "AVERAGE"                    # no Python expression: works with scripts disabled
    var = drv.variables.new()
    var.name = "v"
    var.type = "SINGLE_PROP"
    var.targets[0].id_type = "OBJECT"
    var.targets[0].id = motion
    var.targets[0].data_path = f'["{VALUE}"]'
    var = drv.variables.new()               # (value + BIAS) / 2 ...
    var.name = "b"
    var.type = "SINGLE_PROP"
    var.targets[0].id_type = "OBJECT"
    var.targets[0].id = motion
    var.targets[0].data_path = f'["{BIAS_PROP}"]'
    _unbias(fc, 2.0)                        # ... * 2 - BIAS = value


def driver_biased(j) -> bool:
    """True when the joint's motion driver has the small-number fix (see BIAS)."""
    ad = j.motion.animation_data if j.motion is not None else None
    path, index = _channel(j.kind)
    fc = ad.drivers.find(path, index=index) if ad is not None else None
    if fc is None:
        return True
    return any(m.type == "GENERATOR" and abs(m.coefficients[0] + BIAS) < 1e-9 for m in fc.modifiers)


def _attach(ob, motion, motion_world: Matrix, world: Matrix | None = None) -> None:
    """Make ``ob`` move with ``motion`` (call in the CAD pose). ``world``: ``ob``'s place in it (default: read now;
    in a chain pose from its parent chain)."""
    if world is None:
        if chained():                   # Blender's place, read before a re-parent changes nothing of it
            from . import logic
            world = logic.world(ob)
        else:
            world = ob.matrix_world.copy()
    if not isinstance(ob.get(build.PROP_CAD_PARENT), bpy.types.Object):
        if ob.parent is None or ob.parent.get(build.PROP_KIND) in build.JOINT_KINDS:
            raise RuntimeError(f"{ob.name} has no CAD parent")
        if build.PROP_CAD_BASIS not in ob:         # task 0884m: it came after ``ensure_bases``' one pass (a vehicle put down
            build.set_mat(ob, build.PROP_CAD_BASIS, ob.matrix_basis)       # later): ``_detach`` would leave it at the joint's place
        ob[build.PROP_CAD_PARENT] = ob.parent
        from . import logic
        logic.drop_tree_cache()
    ob.parent = motion
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.matrix_basis = motion_world.inverted() @ world
    build.set_mat(ob, build.PROP_REST_BASIS, ob.matrix_basis)


def _detach(ob) -> None:
    """Put ``ob`` back under its CAD parent at its CAD place (call in the CAD pose)."""
    cad_parent = ob.get(build.PROP_CAD_PARENT)
    if not isinstance(cad_parent, bpy.types.Object):
        return
    ob.parent = cad_parent
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.matrix_basis = build.cad_basis(ob)
    build.set_mat(ob, build.PROP_REST_BASIS, ob.matrix_basis)
    del ob[build.PROP_CAD_PARENT]


def unique_name(scene, base: str) -> str:
    names = {j.name for j in scene.fresing.joints}
    if base not in names:
        return base
    n = 2
    while f"{base} {n}" in names:
        n += 1
    return f"{base} {n}"


def _scale_problem(scene, base, objs) -> str:
    """Blender drops shear when writing matrix_basis. Check before detaching even one member."""
    for ob in (base, *objs):
        if ob is None:
            continue
        m = world_of(scene, ob).to_3x3()
        # A rigid world axis under a stretched base can need shear in its local frame.
        # Reflections are fine: compare the lengths of the three columns.
        scale = [axis.length for axis in m.col]
        if (min(scale) <= 0 or max(scale) - min(scale) > MOVE_EPS * max(scale)
                or not m.is_orthogonal_axis_vectors):
            return (f"To keep '{ob.get(build.PROP_NAME, ob.name)}' in place, use the same non-zero scale "
                    "on all three axes before changing the joint.")
    return ""


def check_members(scene, objs, base, joint=None, allow_empty: bool = False) -> str:
    """'' if ``objs`` can be moved by a joint sitting on ``base``, else a reason.

    ``allow_empty``: a joint may move nothing directly (the bottom of a stack moves the joints on it)."""
    if not objs and not allow_empty:
        return "Select the subassemblies that should move"
    from . import cylinders
    for ob in objs:
        if ob.get(build.PROP_KIND) not in build.MODEL_KINDS:
            return f"{ob.name} is not part of the model"
        cyl = cylinders.cylinder_of_object(scene, ob)
        if cyl is not None:
            return (f"'{ob.get(build.PROP_NAME, ob.name)}' is part of cylinder '{cyl.name}', which moves it. "
                    "Give the arm the joint: the cylinder follows")
    reason = cylinders.joint_conflict(scene, objs, base, joint)
    if reason:
        return reason
    from . import linkages
    reason = linkages.joint_conflict(scene, objs, base, joint)
    if reason:
        return reason
    for ob in objs:
        if build.logical_parent(ob) is None:
            return "The whole model cannot be a moving part; select subassemblies inside it"
        if base is not None and (base is ob or _moved_by(base, ob)):
            return f"'{ob.get(build.PROP_NAME, ob.name)}' cannot move itself: it carries the base of this joint"
    if joint is not None and base is not None and joint.motion is not None and _moved_by(base, joint.motion):
        return "A joint cannot sit on something it moves"
    return _scale_problem(scene, base, objs)


def default_base(objs):
    """The CAD parent shared by the moving objects (the first one's parent when they differ)."""
    first = build.logical_parent(objs[0])
    return first


# ---------------------------------------------------------------------------
# public operations
# ---------------------------------------------------------------------------

def create(scene, kind: str, objs, origin, direction, name: str = "", base=None, ref=None,
           stack: bool = True, allow_empty: bool = False, frame_world: Matrix | None = None):
    """New joint moving ``objs`` about/along the axis. Returns the joint item.

    ``origin``/``direction`` are world space in the current pose; they are stored relative
    to ``ref`` (the part that was clicked, default the base), so picking works with other
    joints moved or the model turned.

    ``stack``: when no base is given and the objects already move with joint A, the new joint
    rides on A (its frame on A's motion) and the moves add up. ``allow_empty``: build a joint that
    moves nothing directly (model updates rebuild the bottom of a stack that way).
    ``frame_world``: the exact axis matrix (world, current pose) instead of origin + direction. A
    direction alone leaves the turn of the arrow about its own axis open (unstable for a vertical
    axis); a joint riding on it would turn with it, so model updates pass the whole matrix.
    """
    objs = [ob for ob in objs if ob is not None]
    # members inside other members move with them anyway
    names = {ob.name for ob in objs}
    objs = [ob for ob in objs if not _is_cad_ancestor(names, ob)]
    if base is None and stack and objs:
        below, reason = stack_info(scene, objs)
        if reason:
            raise RuntimeError(reason)
        if below is not None:
            base = below.motion                 # an Object: stays valid when the joint list grows
    if base is None and objs:
        base = default_base(objs)
    reason = check_members(scene, objs, base, allow_empty=allow_empty)
    if reason:
        raise RuntimeError(reason)
    if not objs and base is None:
        raise RuntimeError("A joint that moves nothing needs something to sit on")
    s = scene.fresing
    if not scene.get(BASES_OK):                 # task 0488 (study 0468 row 5): a pass over every object, once
        build.ensure_bases(scene)
        scene[BASES_OK] = True
    label = objs[0].get(build.PROP_NAME, objs[0].name) if objs else (name or "Joint")
    name = unique_name(scene, name or f"{label} {'rotate' if kind == 'ROTATE' else 'slide'}")
    size = _model_size(scene) * 0.08
    collection = (base.users_collection[0] if base is not None and base.users_collection
                  else objs[0].users_collection[0])
    picked = ref
    ref = ref if ref is not None else base
    batch = in_batch(scene)
    if batch:
        _cover(scene, [*objs, base, ref if isinstance(ref, bpy.types.Object) else None])
    ref_world = world_of(scene, ref) if ref is not None else None      # current pose (the axis was picked in it)
    if frame_world is not None:
        local = ref_world.inverted() @ frame_world if ref is not None else frame_world.copy()
    else:
        local = _local_axis(ref_world, origin, direction)
    touched = [*objs, base, ref if isinstance(ref, bpy.types.Object) else None]
    with contextlib.nullcontext() if batch else cad_pose(scene, objs=touched):
        for ob in objs:                         # an object is moved directly by one joint only
            other = joint_of_object(scene, ob)
            if other is not None:
                _remove_member(other, ob)
                _detach(ob)                     # (in the CAD pose its world place does not change)
        if not batch and not chained():
            _update(scene)
        frame = _new_empty(f"Joint {name}", "joint_frame", collection, size, "SINGLE_ARROW")
        motion = _new_empty(f"Joint {name} (motion)", "joint", collection, size * 0.4, "PLAIN_AXES")
        if batch:
            _BATCH[scene.name].update((frame.name, motion.name))
        frame.parent = base
        frame.matrix_parent_inverse = Matrix.Identity(4)
        world = _world_axis(_place(scene, ref) if ref is not None else None, local)
        base_world = _place(scene, base) if base is not None else Matrix.Identity(4)
        # A rider's base is rigid even when its model was scaled or reflected.
        scaled = abs(base_world.to_3x3().determinant() - 1) > MOVE_EPS
        if _is_motion(base) and not scaled:
            scaled = any(abs(_place(scene, ob).to_3x3().determinant() - 1) > MOVE_EPS for ob in objs)
        inv = base_world.inverted()
        basis = inv @ world
        if scaled:
            # Subtract close origins before rotating, so stacking does not add rounding at every pivot.
            basis.translation = inv.to_3x3() @ (world.translation - base_world.translation)
        frame.matrix_basis = basis
        if scaled:
            # Attach to the frame Blender can represent after decomposing the scale.
            world = base_world @ frame.matrix_basis
        motion.parent = frame
        motion.matrix_parent_inverse = Matrix.Identity(4)
        motion.matrix_basis = Matrix.Identity(4)
        motion.rotation_mode = "XYZ"
        motion[VALUE] = 0.0
        _add_driver(motion, kind)
        try:
            motion.hide_set(True)
        except RuntimeError:
            pass
        j = s.joints.add()
        j["name"] = name                        # no rename callback on creation
        j["_old_name"] = name
        j.kind = kind
        j.frame = frame
        j.motion = motion
        frame["fr_joint"] = name
        motion["fr_joint"] = name
        update_motion.remember(motion, picked)
        _settle(frame, world)
        _settle(motion, world)
        made = _BATCH.get(scene.name, ()) if batch else ()
        for ob in objs:                         # (task 0622a: a member made in this batch – ``batch_made`` – has no
            _attach(ob, motion, world,          # place in Blender yet: it is worked out from its parents)
                    world_of(scene, ob) if ob.name in made else None)
            j = find(scene, name)               # (working a place out may change the joint list)
            m = j.members.add()
            m.obj = ob
    sync_base(j)
    apply_limits(j, _model_size(scene))
    s.joints_index = len(s.joints) - 1
    return j


def _ref_world(ref) -> Matrix | None:
    """``ref`` is an Object, its world matrix (``world_of`` inside a batch) or None."""
    return ref if ref is None or isinstance(ref, Matrix) else ref.matrix_world


def _local_axis(ref, origin, direction) -> Matrix:
    m = axis_matrix(origin, direction)
    rw = _ref_world(ref)
    return rw.inverted() @ m if rw is not None else m


def _world_axis(ref, local: Matrix) -> Matrix:
    rw = _ref_world(ref)
    m = rw @ local if rw is not None else local.copy()
    # keep it a clean rigid frame (no scale/shear from the reference)
    loc, rot, _scale = m.decompose()
    return Matrix.Translation(loc) @ rot.to_matrix().to_4x4()


def _is_cad_ancestor(a, b) -> bool:
    """Is a CAD parent of b the object a, or in the set of object names a?"""
    names = a if isinstance(a, set) else None
    p = build.logical_parent(b)
    while p is not None:
        if p is a or (names is not None and p.name in names):
            return True
        p = build.logical_parent(p)
    return False


def _remove_member(j, ob) -> None:
    for i in reversed(range(len(j.members))):
        if j.members[i].obj is ob or j.members[i].obj is None:
            j.members.remove(i)


def add_members(scene, j, objs) -> int:
    names = {ob.name for ob in members(j)}
    objs = [ob for ob in objs if ob is not None and ob.name not in names]
    names.update(ob.name for ob in objs)
    objs = [ob for ob in objs if not _is_cad_ancestor(names, ob)]
    reason = check_members(scene, objs, j.frame.parent if j.frame else None, j)
    if reason:
        raise RuntimeError(reason)
    above = {x.name for x in all_riders(scene, j)}
    for ob in objs:
        other = joint_of_object(scene, ob)
        if other is not None and other.name in above:
            # it already moves with this joint, through the joint on top: taking it off that one
            # would lose that move
            raise RuntimeError(f"'{ob.get(build.PROP_NAME, ob.name)}' already moves with this joint, through "
                               f"'{other.name}' on top of it")
    with cad_pose(scene, objs=[*objs, j.motion]):
        for ob in objs:
            other = joint_of_object(scene, ob)
            if other is not None:
                _remove_member(other, ob)
                _detach(ob)
        if not chained():
            _update(scene)
        world = _place(scene, j.motion)
        for ob in objs:
            _attach(ob, j.motion, world)
            j.members.add().obj = ob
    return len(objs)


def _release(scene, below, objs) -> None:
    """Objects leave their joint (call in the CAD pose): onto the joint ``below`` it when it rode
    on one (the moves of the stack under it stay), else back to their CAD parent."""
    for ob in objs:
        _detach(ob)
    if below is None or not objs:
        return
    if not chained():
        _update(scene)
    world = _place(scene, below.motion)
    for ob in objs:
        _attach(ob, below.motion, world)
        below.members.add().obj = ob


def remove_members(scene, j, objs) -> int:
    objs = [ob for ob in objs if ob in members(j)]
    with cad_pose(scene, objs=[*objs, j.motion]):
        below = rides_on(scene, j)
        for ob in objs:
            _remove_member(j, ob)
        _release(scene, below, objs)
    return len(objs)


def _true_frame_world(scene, r, seen=None):
    """Where ``r``'s frame belongs in the CAD pose, worked out from a part it moves (needed when
    the joint under it is broken: its own matrices then hang somewhere in the world)."""
    seen = seen or set()
    if r.name in seen:
        return None
    seen.add(r.name)
    for o in members(r):
        cad_parent = build.logical_parent(o)
        if cad_parent is None:
            continue
        cad_world = cad_parent.matrix_world @ build.cad_basis(o)
        return cad_world @ build.rest_basis(o).inverted()      # its motion sits on its frame in the CAD pose
    for up in riders(scene, r):
        w = _true_frame_world(scene, up, seen)
        if w is not None:
            return w @ up.frame.matrix_basis.inverted()
    return None


def _take_out(scene, j) -> None:
    """Everything ``j`` carries goes down onto what it sat on (call in the CAD pose)."""
    if j.frame is not None:
        seat = j.frame.parent
        above = [(r.frame, _here(r.frame)) for r in riders(scene, j)]
    else:
        # broken joint (its arrow was deleted): the joints on it go onto the CAD parent of what they
        # move, at the place their parts say
        moved = moved_objects(scene, j)
        seat = default_base(moved) if moved else None
        above = [(r.frame, _true_frame_world(scene, r) or r.frame.matrix_world.copy()) for r in riders(scene, j)]
    seat_world = _here(seat) if seat is not None else Matrix.Identity(4)
    below = rides_on(scene, j)
    objs = members(j)
    j.members.clear()
    _release(scene, below, objs)
    for frame, world in above:
        frame.parent = seat
        frame.matrix_parent_inverse = Matrix.Identity(4)
        frame.matrix_basis = seat_world.inverted() @ world
        _settle(frame, world)


def remove_many(scene, names, gone=(), keep=()) -> list[str]:
    """Remove the joints ``names`` together (task 0699: a workshop door taken out – one pass, review 0666 A 11: a
    ``remove`` per joint updated the whole scene up to three times and rewrote every coupling of the project, 2.9 s a
    door beside 25,000 objects).

    A joint whose moving parts are all in ``gone`` (objects the caller deletes right after) and whose riders are all in
    ``names`` is simply taken out: nothing that stays was moved by it, so there is no CAD pose and no scene update.
    Joints outside ``names`` that follow one of them move by themselves from where they stand (as ``remove``) – unless
    their leader's name is in ``keep``: the caller makes a joint of that name again at once and then calls
    ``refresh_couplings(names=keep)`` (a door made again keeps its joint's name and the couplings on it). Any other
    joint goes the old way (``remove``), with one rewrite of the couplings at the end. A built animation is taken off
    first, as by ``remove``. Returns the names of the joints set free."""
    s = scene.fresing
    names = [n for n in dict.fromkeys(names) if find(scene, n) is not None]
    if not names:
        return []
    from . import animation
    if animation.has_keys(scene):                  # first: the joints go back to where they were before
        animation.clear_keys(scene)
        _update(scene)
    out, keep = set(names), set(keep)
    gone = {ob for ob in gone if ob is not None}
    freed: list = []
    for n in names:                                # before a leader's motion goes: its followers keep their place
        if n in keep:
            continue
        for f in followers(scene, find(scene, n)):
            if f.name not in out and f.name not in freed and _lose_leader(scene, f, n):
                freed.append(f.name)
    # simply taken out: a joint whose parts all go, with every joint above it. One that moves nothing itself carries what
    # rides on it (the bottom of a stack, task 0857c): it goes this way only when all of that does
    fast = {}
    for n in names:
        j = find(scene, n)
        if j.frame is not None and j.motion is not None and all(ob in gone for ob in members(j)):
            fast[n] = [r.name for r in riders(scene, j)]
    while any(r not in fast for above in fast.values() for r in above):
        fast = {n: above for n, above in fast.items() if all(r in fast for r in above)}
    slow, empties = [], []
    for n in names:
        j = find(scene, n)
        if n not in fast:
            slow.append(n)
            continue
        _drop_table(j)
        j.members.clear()
        empties += [j.motion, j.frame]
        idx = next(i for i, x in enumerate(s.joints) if x == j)
        s.joints.remove(idx)
    if empties:
        from . import maker_workshop
        maker_workshop.throw_away(empties)         # one call (one by one: ~25 ms an object beside 25,000)
    for n in slow:
        j = find(scene, n)
        if j is not None:
            freed += [f for f in remove(scene, j, refresh=False) if f not in freed]
    s.joints_index = min(s.joints_index, len(s.joints) - 1)
    if slow:
        refresh_couplings(scene)
    return freed


def remove(scene, j, refresh: bool = True) -> list[str]:
    """Remove a joint. What it moved goes back to the joint it rode on (or its CAD place);
    joints riding on it move down onto what it sat on; joints that followed it move by themselves
    from now on (they stay where they are). Returns the names of those joints. ``refresh`` False (task 0699,
    ``remove_many``): the caller rewrites the couplings once at its end."""
    s = scene.fresing
    from . import animation
    if animation.has_keys(scene):                  # first: the joints go back to where they were before
        animation.clear_keys(scene)
        _update(scene)
    name = j.name
    freed = [x.name for x in followers(scene, j)]  # before the leader's motion goes: keep their place
    freed = [n for n in freed if _lose_leader(scene, find(scene, n), name)]
    j = find(scene, name)
    # task 0488a: only the chains it touches – its arrow, what it moves, the joints riding on it and what it sits on
    # (``chain_reason`` sends a joint not at 0, a follower, keys … the old whole-model way; a broken joint too)
    touched = ([j.motion, j.frame, *members(j), *(r.frame for r in riders(scene, j))]
               if j.frame is not None and j.motion is not None else None)
    with cad_pose(scene, objs=touched):
        j = find(scene, name)                      # (the CAD pose may change the joint list)
        pair = (j.motion, j.frame)
        _take_out(scene, j)
        for ob in pair:
            if ob is not None:
                bpy.data.objects.remove(ob, do_unlink=True)
        idx = next(i for i, x in enumerate(s.joints) if x.name == name)
        s.joints.remove(idx)
        for r in s.joints:                         # the joints that rode on it show their new seat
            if r.frame is not None:
                sync_base(r)
    s.joints_index = min(s.joints_index, len(s.joints) - 1)
    if refresh:
        refresh_couplings(scene)                   # (nothing should read the removed joint any more)
    return freed


def sync_base(j) -> None:
    """Show the frame's parent in the 'Sits on' field without triggering a move.

    A joint riding on another joint sits on no part: the field stays empty."""
    from . import props
    key = ("base", j.as_pointer())
    props._BUSY.add(key)
    try:
        p = j.frame.parent if j.frame is not None else None
        j.base = None if _is_motion(p) else p
    finally:
        props._BUSY.discard(key)


def set_base(scene, j, base) -> None:
    """Make the joint sit on (move with) another subassembly."""
    reason = check_members(scene, members(j), base, j, allow_empty=True)
    if reason:
        raise RuntimeError(reason)
    with cad_pose(scene, objs=[j.frame, j.motion, base, *members(j)]):     # task 0488a: its own chains only
        world = _here(j.frame)
        j.frame.parent = base
        j.frame.matrix_parent_inverse = Matrix.Identity(4)
        _set_world(j.frame, world, _here(base) if base is not None else Matrix.Identity(4))
        _settle(j.frame, world)
    sync_base(j)


def axis_world(j) -> tuple[Vector, Vector]:
    m = j.frame.matrix_world
    return m.translation.copy(), (m.to_3x3() @ Vector((0, 0, 1))).normalized()


def set_axis(scene, j, origin, direction, ref=None, *, keep_pick=False) -> None:
    """Move the joint axis (world space, current pose); the moving parts stay where they are."""
    reason = _scale_problem(scene, j.frame.parent, members(j))
    if reason:
        raise RuntimeError(reason)
    picked = ref
    ref = ref if ref is not None else j.frame.parent
    local = _local_axis(ref, origin, direction)
    above_js = riders(scene, j)
    with cad_pose(scene, objs=[j.motion, ref, *members(j), *(r.frame for r in above_js)]):
        worlds = {ob.name: _place(scene, ob) for ob in members(j)}
        above = [(r.frame, _place(scene, r.frame)) for r in above_js]
        new_world = _world_axis(_place(scene, ref) if ref is not None else None, local)
        seat = j.frame.parent
        seat_world = (_place(scene, seat) @ j.frame.matrix_parent_inverse if seat is not None
                      else Matrix.Identity(4))
        _set_world(j.frame, new_world, seat_world)
        for ob in members(j):
            ob.matrix_basis = new_world.inverted() @ worlds[ob.name]
            build.set_mat(ob, build.PROP_REST_BASIS, ob.matrix_basis)
        for frame, world in above:                  # joints riding on it stay where they are too
            frame.matrix_basis = new_world.inverted() @ world
        fast = chained()
        _settle(j.frame, new_world)
        _settle(j.motion, new_world)
    if not keep_pick:
        update_motion.remember(j.motion, picked)
    from . import cylinders
    if not fast or _drives(scene):
        _update(scene)
    cylinders.joint_changed(scene, j)              # a cylinder driving it: limits for the new direction


def _drives(scene) -> bool:
    """True when a cylinder drives a joint (its limits are worked out from the evaluated scene)."""
    return any(c.mode == "DRIVE" for c in scene.fresing.cylinders)


def swap_check(scene, j) -> str:
    """'' if ``j`` can swap places with the joint it rides on, else the reason."""
    below = rides_on(scene, j)
    if below is None:
        return f"'{j.name}' does not ride on another joint"
    if not is_valid(below) or not is_valid(j):
        broken = j.name if not is_valid(j) else below.name
        return f"'{broken}' is broken (its arrow was deleted): remove it first"
    if j.set_id or below.set_id:                     # task 0857c: a ready joint keeps its joints together
        from . import joint_sets
        why = joint_sets.why_not(scene, j, "swap them") or joint_sets.why_not(scene, below, "swap them")
        if why:
            return why
    others =[ob.get(build.PROP_NAME, ob.name) for ob in members(below)]
    others += [f"joint '{r.name}'" for r in riders(scene, below) if r.name != j.name]
    if others:
        listed = ", ".join(others[:2]) + (f" +{len(others) - 2}" if len(others) > 2 else "")
        return (f"'{below.name}' also moves {listed}: swapping would make that move with '{j.name}' too. "
                f"Swap works when '{below.name}' moves only what '{j.name}' moves")
    return _scale_problem(scene, below.frame.parent, members(j))


def swap(scene, j) -> None:
    """Swap ``j`` with the joint it rides on: ``j`` moves to the bottom, the other one rides on it.

    Built in the CAD pose; both keep their axis, type, limits and value. With two slides the
    result is the same; with a rotation it changes (turn-then-slide becomes slide-then-turn)."""
    reason = swap_check(scene, j)
    if reason:
        raise RuntimeError(reason)
    below = rides_on(scene, j)
    above_js = riders(scene, j)
    with cad_pose(scene, objs=[j.motion, below.motion, *members(j), *(r.frame for r in above_js)]):
        seat = below.frame.parent
        seat_world = _place(scene, seat) if seat is not None else Matrix.Identity(4)
        wj = _place(scene, j.frame)                # in the CAD pose a motion sits exactly on its frame
        wb = _place(scene, below.frame)
        objs = [(ob, _place(scene, ob)) for ob in members(j)]
        above = [(r.frame, _place(scene, r.frame)) for r in above_js]
        # j goes down onto the seat, the other joint onto j's motion
        j.frame.parent = seat
        j.frame.matrix_parent_inverse = Matrix.Identity(4)
        j.frame.matrix_basis = seat_world.inverted() @ wj
        below.frame.parent = j.motion
        below.frame.matrix_parent_inverse = Matrix.Identity(4)
        below.frame.matrix_basis = wj.inverted() @ wb
        # what j carried now rides on the top joint
        for ob, world in objs:
            ob.parent = below.motion
            ob.matrix_parent_inverse = Matrix.Identity(4)
            ob.matrix_basis = wb.inverted() @ world
            build.set_mat(ob, build.PROP_REST_BASIS, ob.matrix_basis)
            below.members.add().obj = ob
        j.members.clear()
        for frame, world in above:
            frame.parent = below.motion
            frame.matrix_parent_inverse = Matrix.Identity(4)
            frame.matrix_basis = wb.inverted() @ world
    sync_base(j)
    sync_base(below)


def flip(scene, j) -> None:
    o, d = axis_world(j)
    set_axis(scene, j, o, -d, keep_pick=True)


def set_kind(scene, j, kind: str) -> None:
    """Switch between rotate and slide. Couplings of this joint (as follower or leader) start again
    from the usual ratio of the new combination: the old number meant something else."""
    old_kind = j.kind
    if kind == old_kind and j.follows:               # (its value is its leader's, its drivers are right: task 0857b)
        return
    with cad_pose(scene, objs=[j.motion]):
        j.kind = kind
        _add_driver(j.motion, kind)
        j.motion.matrix_basis = Matrix.Identity(4)
        fast = chained()
    if kind != "ROTATE":
        _set_raw(j, is_motor=False)
    set_value(j, 0.0, use_limits=False)
    apply_limits(j, _model_size(scene))
    from . import cylinders
    if not fast or _drives(scene):
        _update(scene)
    cylinders.joint_changed(scene, j)
    if old_kind != kind:
        touched = ([j] if j.follows else []) + followers(scene, j)
        for x in touched:
            lead = leader(scene, x)
            two = scene.fresing.joints.get(x.follows2) if x.follows2 else None
            if two is not None and (x == j or two == j):         # task 0857b
                _set_raw(x, ratio2=default_ratio(two.kind, x.kind))
            if lead is not None and (x == j or lead == j):
                _set_curve(x, (), False)
                _set_raw(x, couple_ratio=default_ratio(lead.kind, x.kind), couple_offset_angle=0.0,
                         couple_offset_dist=0.0)
        if touched and (said := refresh_couplings(scene)):
            scene.fresing.last_message = said[0]


def rename(scene, j, old: str) -> None:
    for ob in (j.frame, j.motion):
        if ob is not None:
            ob["fr_joint"] = j.name
    if j.frame is not None:
        j.frame.name = f"Joint {j.name}"
    if j.motion is not None:
        j.motion.name = f"Joint {j.name} (motion)"
    for pose in scene.fresing.poses:
        for v in pose.joints:
            if v.joint == old:
                v.joint = j.name
    for anim in scene.fresing.animations:
        for b in anim.blocks:
            if b.joint == old:
                b.joint = j.name
    for x in scene.fresing.joints:                # followers name their leader (the driver needs no change)
        if x.follows and x.follows == old:
            _set_raw(x, follows=j.name)
        if x.follows2 and x.follows2 == old:
            _set_raw(x, follows2=j.name)
    from . import gcode
    gcode.renamed_joint(scene, old, j.name)        # the CNC machine's axes (task 0026)
    from . import waycover                        # the way cover keeps following the same joints (task 0034)
    waycover.joint_renamed(scene, old, j.name)
    from . import paths                           # cables, their contacts and swivels (task 0137)
    paths.joint_renamed(scene, old, j.name)
    from . import spool, tracks                   # drums, carousels, their followers; tracks (task 0160)
    spool.joint_renamed(scene, old, j.name)
    tracks.joint_renamed(scene, old, j.name)
    from . import lead_motions                    # lead motions' rows (task 0309)
    lead_motions.joint_renamed(scene, old, j.name)
    from . import track_ride                      # a machine on track sets that rides on it (task 0868a)
    track_ride.joint_renamed(scene, old, j.name)
    for x in scene.fresing.joints:                # task 0857b: what a refused number goes back to names its leaders
        if x.get(GOOD):
            _note_good(scene, x)


def reset_all(scene) -> None:
    for j in scene.fresing.joints:
        set_value(j, 0.0, use_limits=False)


# ---------------------------------------------------------------------------
# picking an axis on the model
# ---------------------------------------------------------------------------

def _shaft_end(me, index, hit, normal, radii):
    """Match the entire circular rim of a flat CAD face to the end of a cylinder in mesh space.
    A hole elsewhere in a plate, or a nearby parallel shaft, must never attract the click.
    """
    from . import faces, hover
    from ..core import axis_radii
    if faces.PROP_STARTS not in me or not 0 <= index < len(me.polygons):
        return None
    _, starts, tris, co = hover._mesh(me)
    face = int(np.searchsorted(starts, index, side="right") - 1)
    if starts[face + 1] - starts[face] < 6:
        return None
    _, rim = hover.face_shape(me, face)
    axes, spans = me["fr_axes"], me["fr_axis_faces"]
    for k in range(0, len(spans), 3):
        start, count, idx = spans[k:k + 3]
        a = axes[idx * 7:idx * 7 + 7]
        d = np.asarray(a[3:6])
        if abs(d @ normal) < 0.99999:
            continue
        r = abs(axis_radii.radius_of(axes, radii, k // 3, idx))
        tol = max(1e-6, r * 1e-4)
        centre = a[:3] + d * ((hit - a[:3]) @ d)
        if r <= tol or np.linalg.norm(hit - centre) > r + tol:
            continue
        if not len(rim) or np.any(abs((rim - centre) @ d) > tol) or np.any(abs(np.linalg.norm(rim - centre, axis=1) - r) > tol):
            continue
        # A clipped disc can have every vertex on the circle, but has a long chord across it.
        if np.max(np.linalg.norm(rim[::2] - rim[1::2], axis=1)) > r:
            continue
        ends = (co[tris[start:start + count].reshape(-1)] - centre) @ d
        if len(ends) and min(abs(ends.min()), abs(ends.max())) <= tol:
            return start
    return None


def axis_from_hit(ob, polygon_index: int, hit: Vector, normal: Vector, *, shaft_ends=True):
    """Axis under a click: the round face's axis when the click hit a hole/shaft, else the face normal.

    Returns (origin, direction, description); all world space. A cable or hose uses the face it hit,
    including an end cap. Pass shaft_ends=False to leave its rim pick to the cable tool.
    """
    me = ob.data if ob is not None and ob.type == "MESH" else None
    if me is not None and "fr_axes" in me and "fr_axis_faces" in me:
        faces = me["fr_axis_faces"]
        axes = me["fr_axes"]
        from ..core import axis_radii
        own = axis_radii.of_mesh(me)                   # task 0608: the face's own radius, not the line's largest
        for k in range(0, len(faces), 3):
            start, count, idx = faces[k], faces[k + 1], faces[k + 2]
            if start <= polygon_index < start + count:
                a = axes[idx * 7: idx * 7 + 7]
                mw = ob.matrix_world
                o = mw @ Vector(a[0:3])
                d = (mw.to_3x3() @ Vector(a[3:6])).normalized()
                o = o + d * (Vector(hit) - o).dot(d)      # put the axis point where the user clicked
                # the radius is measured across the axis, in the part's own scale there (a part stretched along
                # its axis: 0131 row 16b; a mirrored part has a negative scale: task 0117)
                u = Vector(a[3:6]).orthogonal().normalized()
                w = Vector(a[3:6]).cross(u).normalized()
                r = abs(axis_radii.radius_of(axes, own, k // 3, idx)) * 0.5 * (
                    (mw.to_3x3() @ u).length + (mw.to_3x3() @ w).length)
                desc = f"round face Ø{r * 2000:.1f} mm" if r > 0 else "round face"
                return o, d, desc
        if shaft_ends:
            mw = ob.matrix_world
            local = mw.inverted_safe() @ Vector(hit)
            n = (mw.to_3x3().transposed() @ Vector(normal)).normalized()
            side = _shaft_end(me, polygon_index, np.array(local), np.array(n), own)
            if side is not None:
                return axis_from_hit(ob, side, hit, normal, shaft_ends=False)
    return Vector(hit), Vector(normal).normalized(), "flat face (axis at right angles to it)"


# ---------------------------------------------------------------------------
# re-import support: joints as plain data
# ---------------------------------------------------------------------------

class PartLookup(dict):
    """Part ID -> object, for rebuilding from specs. A key ``"@<object name>"`` (see ``spec_key``) is an
    object of another model, looked up by itself: a joint or cylinder may link two models (task 0052)."""

    def get(self, key, default=None):
        if isinstance(key, str) and key.startswith("@"):
            ob = bpy.data.objects.get(key[1:])
            return ob if ob is not None else default
        return super().get(key, default)


def spec_key(ob, root=None):
    """How a spec names an object: its part ID, or ``"@<name>"`` when it is outside the model under
    ``root`` (that model is made again; the other models keep their objects)."""
    if ob is None:
        return None
    if root is not None and _root(ob) is not root:
        return "@" + ob.name
    return ob.get(build.PROP_UID)


SPEC_TAGS = (update_motion.PICK, update_motion.CHECK, "fr_atc", "fr_swash", "fr_cable", "fr_track", "fr_place_frame", "fr_rig", "fr_rig_own", "fr_rig_seat",
             "fr_tset", "fr_tset_old", "fr_tset_seat", "fr_plat")   # task 0292: Place moved the frame   # tags on a joint's motion empty that a model update keeps (task 0071: the double arm's)


def to_specs(scene, values: dict | None = None, only=None, root=None) -> list[dict]:
    """Joints as plain data (object references by stable part ID; objects outside the model under
    ``root`` by name, see ``spec_key``). Call in the CAD pose.

    A joint riding on another joint stores that joint's name in ``base_joint`` (and no part)."""
    out = []
    for j in scene.fresing.joints:
        if not is_valid(j) or (only is not None and j.name not in only):
            continue
        base = j.frame.parent
        below = rides_on(scene, j)
        out.append({
            "world": build.mat_to_list(j.frame.matrix_world),
            "name": j.name, "kind": j.kind, "value": (values or {}).get(j.name, get_value(j)),
            "use_limits": j.use_limits, "rot_min": j.rot_min, "rot_max": j.rot_max,
            "slide_min": j.slide_min, "slide_max": j.slide_max,
            "base": spec_key(base, root) if base is not None and below is None else None,
            "base_joint": below.name if below is not None else None,
            "base_local": build.mat_to_list(j.frame.matrix_basis),
            "members": [spec_key(ob, root) for ob in members(j)],
            # couplings and motors (task 0012); specs without them come from older versions
            "follows": j.follows, "ratio": j.couple_ratio, "offset_angle": j.couple_offset_angle,
            "offset_dist": j.couple_offset_dist, "motor": bool(j.is_motor),
            "swing": j.swing, "swing_top": j.swing_top,         # task 0803a: the load on this hoist swings
            "real_turn": j.real_turn, "real_slide": j.real_slide,       # task 0856e: how fast the real machine is
            # follows by a table (task 0080): its owner and the keys
            "table_owner": j.couple_table,
            "table": [float(v) for v in j.motion[TABLE]] if j.couple_table and j.motion is not None and
            TABLE in j.motion else None,
            "tags": {k: j.motion[k] for k in SPEC_TAGS if j.motion is not None and k in j.motion},
            # task 0776: the joint's lasting id (review links, hand keys) – a model update builds it again with it
            "id": _id_of(j),
            **({"more": more_of(j)} if more_of(j) else {}),     # task 0857b: a curve, a second leader, a stop
            **({"module": own} if (own := module_props.joint_values(j)) else {}),      # task 0880b: JOINT_PROPS
        })
    return out


ID_KEY = "fr_joint_id"           # = animation.JOINT_ID / review_things.JOINT_ID (task 0776; a test holds them equal)


def _id_of(j) -> str:
    v = j.motion.get(ID_KEY) if j.motion is not None else None
    return v if isinstance(v, str) else ""


def _carry_id(scene, j, wanted) -> None:
    """Task 0776: a joint built again from its spec takes its old id – unless another joint holds it now (a copy:
    Paste and Use this set-up on… drop the id first; this keeps a copy made some other way from sharing one)."""
    if not wanted or not isinstance(wanted, str) or j.motion is None:
        return
    if any(x.motion is not None and x.motion.get(ID_KEY) == wanted for x in scene.fresing.joints if x != j):
        return
    j.motion[ID_KEY] = wanted


def _root(ob):
    while True:
        p = build.logical_parent(ob)
        if p is None:
            return ob
        ob = p


def dissolve_all(scene, root=None) -> list[dict]:
    """Remove the joints (of the model under ``root``, or all) and return them as specs."""
    values = {j.name: get_value(j) for j in scene.fresing.joints}
    with cad_pose(scene):
        return dissolve_in_pose(scene, root, values)


def dissolve_in_pose(scene, root, values) -> list[dict]:
    """Take apart the joint stacks in the CAD pose, keeping their values from before it."""
    s = scene.fresing

    picks = {j.motion.get(update_motion.PICK) for j in s.joints if j.motion and update_motion.PICK in j.motion}
    on_root = {ob.get(build.PROP_UID) for ob in scene.objects
               if ob.get(build.PROP_UID) in picks and _root(ob) is root} if root and picks else set()

    def belongs(j) -> bool:
        if root is None or (j.motion and j.motion.get(update_motion.PICK) in on_root):
            return True
        # a bottom joint moves nothing itself: what rides on it tells which model it belongs to
        objs = moved_objects(scene, j) + ([j.frame.parent] if j.frame is not None and j.frame.parent is not None
                                          else [])
        return any(_root(o) is root for o in objs)

    chosen = {j.name for j in s.joints if belongs(j)}
    if root is not None:
        # a whole stack comes apart, also joints of another model riding on one of these (task 0052):
        # left in place they would sit on a part that is about to be deleted
        for name in list(chosen):
            chosen.update(r.name for r in all_riders(scene, find(scene, name)))
    for name in list(chosen):                 # never split a stack from below: take the joints under it too
        below = rides_on(scene, find(scene, name))
        while below is not None and below.name not in chosen:
            chosen.add(below.name)
            below = rides_on(scene, below)
    specs = to_specs(scene, values, only=chosen, root=root)
    # top of each stack first: a joint is never removed while another one still rides on it
    _order, depths = tree_order(scene)

    def key(x):                                   # list positions shift on removal; objects do not
        return x.motion or x.frame or x.name

    by_depth = sorted(range(len(s.joints)), key=lambda i: -depths.get(i, 0))
    todo = [key(s.joints[i]) for i in by_depth if s.joints[i].name in chosen]
    for k in todo:
        i = next(n for n, x in enumerate(s.joints) if key(x) == k)
        j = s.joints[i]
        for ob in members(j):
            _detach(ob)
        seat = j.frame.parent if j.frame is not None else None
        for r in riders(scene, j):               # (only when a stack spans two models)
            w = r.frame.matrix_world.copy()
            r.frame.parent = seat
            r.frame.matrix_parent_inverse = Matrix.Identity(4)
            _set_world(r.frame, w, seat.matrix_world if seat is not None else Matrix.Identity(4))
        for ob in (j.motion, j.frame):
            if ob is not None:
                bpy.data.objects.remove(ob, do_unlink=True)
        s.joints.remove(i)
    s.joints_index = min(s.joints_index, max(0, len(s.joints) - 1))
    return specs


def _stack_order(specs: list[dict]) -> list[dict]:
    """Specs with every joint after the joint it rides on (the order of the list otherwise kept)."""
    names = {sp["name"] for sp in specs}
    out, done, pending = [], set(), list(specs)
    while pending:
        ready = [sp for sp in pending if not sp.get("base_joint") or sp["base_joint"] not in names
                 or sp["base_joint"] in done]
        if not ready:                               # a loop (never made by the app): keep the rest as is
            ready = pending[:]
        for sp in ready:
            out.append(sp)
            done.add(sp["name"])
            pending.remove(sp)
    return out


def _find_last(scene, name: str):
    """The newest joint with this name (a rebuilt joint is added at the end of the list)."""
    for j in reversed(list(scene.fresing.joints)):
        if j.name == name:
            return j
    return None


def rebuild_from_specs(scene, specs: list[dict], by_uid: dict, objs=None) -> list[str]:
    """Re-create joints on a new model revision (stacks in the right order). Returns warnings.

    ``objs`` (task 0769, Use this set-up on…): the parts the new joints sit on and move, when the rest of the project
    stays as it is – the batch then poses only their chains (``_batch(objs=)``) and only the new joints' couplings are
    written again. None: the whole model, as a model update needs."""
    warnings = []
    values: dict[str, float] = {}
    built: list[str] = []
    riders_of: dict[str, list] = {}
    for sp in specs:
        if sp.get("base_joint"):
            riders_of.setdefault(sp["base_joint"], []).append(sp)

    def present(sp) -> list:
        return [o for o in (by_uid.get(u) for u in sp["members"]) if o is not None]

    def stack_objs(sp, seen=None) -> list:
        """What this joint moves, also through the joints riding on it."""
        seen = seen or set()
        if sp["name"] in seen:
            return []
        seen.add(sp["name"])
        out = present(sp)
        for r in riders_of.get(sp["name"], []):
            out += stack_objs(r, seen)
        return out

    with _batch(scene, objs):                       # one CAD pose for all of them (task 0052)
        for sp in _stack_order(specs):
            objs = present(sp)
            missing = len(sp["members"]) - len(objs)
            carries = bool(stack_objs(sp)) and not objs     # moves nothing itself, but carries other joints
            # made to move nothing (a cable's joint, task 0078: its value is the metres paid out)
            empty = not sp["members"] and not riders_of.get(sp["name"])
            if not objs and not carries and not empty:
                warnings.append(f"Joint '{sp['name']}' removed: its moving parts are no longer in the model")
                continue
            if missing:
                warnings.append(f"Joint '{sp['name']}': {missing} moving part(s) no longer in the model")
            below = _find_last(scene, sp["base_joint"]) if sp.get("base_joint") and sp["base_joint"] in built else None
            base = by_uid.get(sp["base"]) if sp.get("base") else None
            if below is not None:
                base = below.motion
                world = world_of(scene, base) @ build.list_to_mat(sp["base_local"])   # built in this batch
            else:
                if sp.get("base_joint"):
                    warnings.append(f"Joint '{sp['name']}': the joint it rode on ('{sp['base_joint']}') is gone; "
                                    "it now sits on its CAD parent")
                elif sp.get("base") and base is None:
                    warnings.append(f"Joint '{sp['name']}': the part it sat on is gone; it now sits on its CAD parent")
                if base is None and empty:
                    roots = build.model_roots(scene)
                    base = roots[0] if roots else None
                    world = build.list_to_mat(sp["world"])
                elif base is None:
                    base = default_base(objs or stack_objs(sp))
                    world = build.list_to_mat(sp["world"])     # where the axis was (the model did not move)
                else:
                    world = base.matrix_world @ build.list_to_mat(sp["base_local"])
            anchor = sp.get("anchor")
            if anchor:
                ref = by_uid.get(anchor[0])
                if ref is not None:
                    world = world_of(scene, ref) @ anchor[1]
            origin = world.translation
            direction = world.to_3x3() @ Vector((0, 0, 1))
            try:
                j = create(scene, sp["kind"], objs, origin, direction, name=sp["name"], base=base, stack=False,
                           allow_empty=carries or empty, frame_world=world)
            except RuntimeError as exc:
                warnings.append(f"Joint '{sp['name']}' could not be rebuilt: {exc}")
                continue
            if j.name != sp["name"]:
                j["name"] = sp["name"]
                j["_old_name"] = sp["name"]
                rename(scene, j, sp["name"])
            j.use_limits = sp["use_limits"]
            j.rot_min, j.rot_max = sp["rot_min"], sp["rot_max"]
            j.slide_min, j.slide_max = sp["slide_min"], sp["slide_max"]
            _set_raw(j, is_motor=bool(sp.get("motor", False)) and sp["kind"] == "ROTATE")
            if sp.get("swing", "NONE") != "NONE" or sp.get("swing_top"):                 # task 0803a (only then: each
                j.swing, j.swing_top = sp.get("swing", "NONE"), sp.get("swing_top", 0.0)  # set updates the scene)
            _set_raw(j, real_turn=sp.get("real_turn", 0.0), real_slide=sp.get("real_slide", 0.0))     # task 0856e
            module_props.put_joint_values(j, sp.get("module"))      # task 0880b: the modules' own settings
            for k, v in (sp.get("tags") or {}).items():         # (bug hunt 0068 row 14)
                j.motion[k] = v
            if anchor and ref is not None:
                update_motion.remember(j.motion, ref)
            if sp.get("axis_question"):
                j.motion[update_motion.CHECK] = sp["axis_question"]
                warnings.append(f"Joint '{j.name}': {sp['axis_question']}. Pick its axis again before playing.")
            _carry_id(scene, j, sp.get("id"))               # task 0776
            apply_limits(j, _model_size(scene))
            values[j.name] = sp["value"]                # (a follower's driver overrides it while its leader is there)
            built.append(sp["name"])
    s = scene.fresing
    n = len(s.joints)
    rebuilt = [x for x in (sp["name"] for sp in specs) if x in built]
    if len(rebuilt) == len(built) and n >= len(built):
        # the list in the order it had before the update (stacks were built bottom first)
        tail = list(range(n - len(built), n))
        for name in rebuilt:
            i = next(k for k in tail if s.joints[k].name == name)
            s.joints.move(i, n - 1)
    # couplings after every joint is there (a leader may be built after its follower)
    for sp in specs:
        if sp["name"] not in built or not sp.get("follows"):
            continue
        jj = _find_last(scene, sp["name"])
        if jj is None:
            continue
        if find(scene, sp["follows"]) is None:
            warnings.append(f"Joint '{sp['name']}' followed '{sp['follows']}', which is gone: "
                            "it moves by itself now")
            continue
        _set_raw(jj, follows=sp["follows"], couple_ratio=sp.get("ratio", 1.0),
                 couple_offset_angle=sp.get("offset_angle", 0.0), couple_offset_dist=sp.get("offset_dist", 0.0))
        if sp.get("table_owner") and sp.get("table"):
            from . import idprops
            idprops.store_array(jj.motion, TABLE, np.asarray(sp["table"], dtype=float), dtype=np.float64)
            _set_raw(jj, couple_table=sp["table_owner"])
        put_more(jj, sp.get("more"))                    # task 0857b (a second leader that is gone: refresh_couplings)
    for name, v in values.items():          # values last: every joint was built in the CAD pose
        jj = _find_last(scene, name)
        if jj is not None:
            set_value(jj, v, use_limits=not jj.follows)
    # every coupling driver again: also those of other models whose leader was just rebuilt
    warnings += refresh_couplings(scene, names=None if objs is None else [sp["name"] for sp in specs])
    if any((sp.get("module") or {}).get("set_id") for sp in specs):
        from . import joint_sets                     # task 0857c: a universal joint's curves from where its axes are now
        warnings += joint_sets.refresh(scene, [sp["name"] for sp in specs])
    return warnings


# ---------------------------------------------------------------------------
# task 0558 (0550 row 14): a new joint's parts touch parts another joint moves – "TROLLEY rests on BOOM – Sits on"
# ---------------------------------------------------------------------------

REST_HINTS: dict = {}            # {scene name: [hint dict]} made after a new joint (``note_rests``); not saved
REST_GAP = 0.002                 # m: boxes this close count as touching
REST_MOST = 4000                 # parts at most read per joint: a bigger joint is judged by the first 4000 mesh parts
#                                  below its members in tree order (task 0694: never a pass over all of them)


def _carried(a, b) -> bool:
    """True when joint ``a`` rides on joint ``b`` (at any depth): b's motion is above a's frame."""
    x = a.frame.parent if a.frame is not None else None
    seen = 0
    while x is not None and seen < 10000:
        if x is b.motion:
            return True
        x, seen = x.parent, seen + 1
    return False


def _boxes(objs) -> list:
    """(object, world 4x4, local lo, local hi, world lo, world hi) of the mesh parts in and below ``objs`` – only those
    (the big-model rule: never a pass over the whole model)."""
    from . import logic, own_chain
    out = []
    for ob in own_chain.parts_below(objs):
        if ob.type != "MESH" or ob.data is None or ob.get(build.PROP_EXCLUDED) or ob.get("fr_drawn"):
            continue
        c = np.array([tuple(v) for v in ob.bound_box], dtype=float)
        lo, hi = c.min(axis=0), c.max(axis=0)
        if not (hi - lo).any():
            continue
        m = np.array(logic.world(ob), dtype=float)
        w = c @ m[:3, :3].T + m[:3, 3]
        out.append((ob, m, lo, hi, w.min(axis=0), w.max(axis=0), w))
        if len(out) >= REST_MOST:
            break
    return out


def _apart(a, b, gap: float) -> bool:
    """b's box lies beyond one face of a's (a's own axes, ``gap`` in metres)."""
    m = a[1]
    try:
        inv = np.linalg.inv(m)
    except np.linalg.LinAlgError:
        return False
    p = b[6] @ inv[:3, :3].T + inv[:3, 3]
    sc = np.linalg.norm(m[:3, :3], axis=0)
    g = gap / np.where(sc > 1e-12, sc, 1.0)
    return bool(((p.max(axis=0) < a[2] - g) | (p.min(axis=0) > a[3] + g)).any())


def _touching(mine: list, theirs: list, gap: float):
    """The first (my part, their part) whose boxes touch, or None."""
    if not mine or not theirs:
        return None
    mlo = np.min([x[4] for x in mine], axis=0) - gap
    mhi = np.max([x[5] for x in mine], axis=0) + gap
    near = [t for t in theirs if (t[4] <= mhi).all() and (t[5] >= mlo).all()]
    for t in near:
        for a in mine:
            if (a[4] > t[5] + gap).any() or (a[5] < t[4] - gap).any():
                continue
            if not _apart(a, t, gap) and not _apart(t, a, gap):
                return a[0], t[0]
    return None


def _member_of(j, ob):
    """The member of ``j`` that is ``ob`` or holds it in the CAD tree (else ``ob``)."""
    tops = members(j)
    x = ob
    while x is not None:
        if x in tops:
            return x
        x = build.logical_parent(x)
    return ob


def _volume(boxes) -> float:
    return float(sum(np.prod(np.maximum(x[5] - x[4], 0.0)) for x in boxes))


def rest_hints(scene, j, gap: float = REST_GAP) -> list:
    """After a new joint ``j``: other joints whose parts touch j's while neither rides on the other. The smaller one
    is offered to sit on the bigger one's part it touches ("TROLLEY rests on BOOM – Sits on BOOM"). Reads only the
    parts these joints move. Returns dicts {sitter, onto, part, text}."""
    if j is None or j.motion is None:
        return []
    mine = None
    my_objs: set = set()
    out = []
    for k in scene.fresing.joints:
        if k == j or k.motion is None or k.frame is None or not k.members:
            continue
        if _carried(j, k) or _carried(k, j):
            continue
        if mine is None:
            objs = moved_objects(scene, j)                  # (task 0694: once, not again per part of the other joint)
            my_objs = set(objs)
            mine = _boxes(objs)
            if not mine:
                return []
        theirs = _boxes([o for o in moved_objects(scene, k) if o not in my_objs])
        hit = _touching(mine, theirs, gap)
        if hit is None:
            continue
        if _volume(mine) <= _volume(theirs):
            sitter, big, part = j, k, hit[1]
        else:
            sitter, big, part = k, j, hit[0]
        onto = _member_of(big, part)
        if sitter.base is onto:
            continue
        who = ", ".join(m.get(build.PROP_NAME, m.name) for m in members(sitter)[:2])
        name = onto.get(build.PROP_NAME, onto.name)
        out.append({"sitter": sitter.name, "onto": onto.name, "part": part.name, "by": (j.name, k.name),
                    "text": f"{who} rests on {name} but does not move with it"})
    return out


def note_rests(scene, j) -> list:
    """``rest_hints`` for a joint just made, kept for the side panel (replaces the scene's earlier ones)."""
    try:
        hints = rest_hints(scene, j)
    except (RuntimeError, ReferenceError, ValueError) as exc:        # a hint must never stop a joint
        print("Fresing Render: rest hints:", exc)
        hints = []
    REST_HINTS[scene.name] = hints
    return hints


def rest_hints_for(scene, j) -> list:
    """The kept hints that name joint ``j`` (as the new joint or the one that should sit) and still hold."""
    out = []
    s = scene.fresing
    for h in REST_HINTS.get(scene.name, []):
        sitter = s.joints.get(h["sitter"])
        onto = scene.objects.get(h["onto"])
        if sitter is None or onto is None or sitter.frame is None:
            continue
        if sitter.base is onto:
            continue
        x, carried = sitter.frame.parent, False
        while x is not None:                  # done another way (a stack, Sits on a part inside it)
            if x is onto:
                carried = True
                break
            x = x.parent
        if carried:
            continue
        if j.name == h["sitter"] or j.name in h.get("by", ()):
            out.append(h)
    return out
