"""Ready joints (task 0857c): joints made and shown together – a ball, a universal joint, a screw, a cylindrical joint, a
flat one, a pin in a slot. The sums are ``core/joint_sets.py``; here the clicks become ordinary joints of
``blender/joints.py``, so poses, steps, copies, the model update, the 3D page and the clash check work on them as they are.

**What a set is:** joints with one ``set_id``; each says its ``set_role``. ``of(scene, j)`` gives the set only while it is
**whole**: every role there, of the right type, riding on each other as made, the worked ones still following. Anything that
takes it apart (a joint removed, an axis's type changed by a tool, a step back to an older app) leaves ordinary joints –
nothing has to be repaired, nothing is written. The first shaft of a universal joint and the spindle of a screw may be a
joint that was there before (``JointSet.lead``, not a member): a second universal joint on the other end of a shaft.

``make`` builds one from its clicks; ``remove``, ``take_apart``, ``rename``; ``set_moves`` (screw); ``refresh`` = the worked
joints' numbers from where the lines stand (after a model update); ``copied_names`` / ``new_ids`` for whoever makes joints
again from specs under other names; ``Hand`` = turning a ball by hand.
"""

from __future__ import annotations

import math
import uuid
from typing import NamedTuple

import bpy
import numpy as np
from bpy.props import EnumProperty, FloatProperty, StringProperty
from mathutils import Matrix, Vector

from ..core import joint_sets as J
from . import ball_pick, build, joints, logic

SAME_LINE = 5e-4              # m: two round faces on one line
_BUSY: set = set()


def _renamed(self, context):
    """The set's name typed in the list or the panel."""
    if self.set_id in _BUSY:
        return
    scene = self.id_data
    st = of(scene, self)
    if st is not None:
        rename(scene, st, self.set_name)


def _screw_changed(self, context):
    if self.set_id in _BUSY:
        return
    scene = self.id_data
    st = of(scene, self)
    if st is not None and st.kind.key == J.SCREW:
        _write_screw(scene, st)


JOINT_PROPS = {
    "set_id": StringProperty(default="", options={"HIDDEN"}),
    "set_kind": StringProperty(default="", options={"HIDDEN"}),
    "set_role": StringProperty(default="", options={"HIDDEN"}),
    "set_name": StringProperty(
        name="Name", default="", update=_renamed,
        description="Name of this ready joint. The joints it is made of are called after it: 'Hook: tilt 1'. "
                    "Double-click to rename"),
    "set_pitch": FloatProperty(
        name="Pitch", default=4.0, min=0.001, soft_min=0.1, soft_max=50.0, max=10000.0, precision=3, step=10,
        update=_screw_changed,
        description="How far the screw goes in one turn, in mm. It starts as the usual pitch of a spindle that thick: "
                    "type the real one (more starts: pitch times the number of starts)"),
    "set_hand": EnumProperty(
        name="Thread", default="RIGHT", update=_screw_changed,
        description="Which way the thread runs. Nearly every screw is right-hand",
        items=[("RIGHT", "Right-hand", "Goes in when it is turned clockwise: nearly every screw"),
               ("LEFT", "Left-hand", "Goes in when it is turned anticlockwise")]),
    "set_moves": StringProperty(default="", options={"HIDDEN"}),       # screw: core NUT_SLIDES / SPINDLE_MOVES / NUT_MOVES
    "set_other": StringProperty(default="", options={"HIDDEN"}),       # … the part that stands still then (its fr_uid)
}
STAMPS = tuple(JOINT_PROPS)


# ---------------------------------------------------------------------------------------------------------------------
# what is a set
# ---------------------------------------------------------------------------------------------------------------------

class JointSet(NamedTuple):
    """Read for a moment: its joints are list items (dead once the list grows) – keep ``id`` or names."""
    id: str
    kind: J.Kind
    name: str
    by: dict                  # role key -> joint
    lead: object              # UNIVERSAL / SCREW: the joint all follows (a member, or one that was there before); else None

    @property
    def joints(self) -> list:
        return [self.by[r.key] for r in self.kind.roles if r.key in self.by]

    @property
    def names(self) -> list:
        return [j.name for j in self.joints]

    @property
    def sliders(self) -> list:
        """[(role, joint)] – what the user moves."""
        return [(r, self.by[r.key]) for r in self.kind.roles if r.key in self.by and not r.worked]

    @property
    def top(self):
        """The joint that holds the moving parts of a set that moves one thing."""
        return self.by[order(self)[-1]]


def order(st: JointSet) -> tuple:
    """The roles, bottom of the stack first."""
    if st.kind.key == J.SLOT and joints.rides_on(st.by["along"].id_data, st.by["along"]) == st.by["turn"]:
        return ("turn", "along")
    if st.kind.key == J.UNIVERSAL:
        return ("in", "cross", "out")
    return tuple(r.key for r in st.kind.roles)


def _on(scene, a, b) -> bool:
    return a.frame is not None and b.motion is not None and a.frame.parent == b.motion


def _whole(scene, kind: J.Kind, by: dict):
    """(whole?, lead) of joints that say they are one."""
    roles = {r.key: r for r in kind.roles}
    if any(k not in roles or j.kind != roles[k].kind or not joints.is_valid(j) for k, j in by.items()):
        return False, None
    if any(r.worked and r.key not in by for r in kind.roles):
        return False, None
    if kind.key in (J.UNIVERSAL, J.SCREW):
        own, last = ("in", "out") if kind.key == J.UNIVERSAL else ("turn", "along")
        w = by[last]
        lead = by.get(own) or (joints.find(scene, w.follows) if w.follows else None)
        if lead is None or lead.kind != "ROTATE" or not joints.is_valid(lead):
            return False, None
        for r in kind.roles:
            if r.worked:
                x = by[r.key]
                if x.follows != lead.name or x.follows2 or x.couple_table or x.hold_at_limits or \
                        bool(len(x.curve)) != (kind.key == J.UNIVERSAL):
                    return False, None
        if kind.key == J.UNIVERSAL:
            return _on(scene, by["cross"], lead), lead
        moves = by["along"].set_moves
        return (moves == J.NUT_SLIDES or own in by) and _on(scene, by["along"], lead) == (moves != J.NUT_SLIDES), lead
    if len(by) != len(roles):
        return False, None
    if kind.key == J.SLOT:
        return _on(scene, by["turn"], by["along"]) or _on(scene, by["along"], by["turn"]), None
    keys = [r.key for r in kind.roles]
    return all(_on(scene, by[b], by[a]) for a, b in zip(keys, keys[1:])), None


def _read(scene, js: list) -> JointSet | None:
    kind = J.KINDS.get(js[0].set_kind)
    by = {j.set_role: j for j in js}
    if kind is None or len(by) != len(js) or any(j.set_kind != kind.key for j in js):
        return None
    good, lead = _whole(scene, kind, by)
    return JointSet(js[0].set_id, kind, js[0].set_name or js[0].name, by, lead) if good else None


def of(scene, j) -> JointSet | None:
    """The whole set ``j`` is one of, or None (an ordinary joint, or a set that was taken apart)."""
    if j is None or not j.set_id:
        return None
    return _read(scene, [x for x in scene.fresing.joints if x.set_id == j.set_id])


def every(scene) -> list:
    """All whole sets."""
    by: dict = {}
    for j in scene.fresing.joints:
        if j.set_id:
            by.setdefault(j.set_id, []).append(j)
    return [st for st in (_read(scene, js) for js in by.values()) if st is not None]


def find(scene, name: str) -> JointSet | None:
    return next((st for st in every(scene) if st.name == name), None)


def led_by(scene, j) -> list:
    """The sets that ``j``, a joint of its own or of another set, turns (its worked joints follow it)."""
    if j is None:
        return []
    return [st for st in every(scene) if st.lead is not None and st.lead.name == j.name and
            j.name not in st.names]


def shown(scene, j):
    """The joint the panel and its buttons work on when ``j`` is picked: a worked joint of a set gives the set's first
    slider; anything else itself."""
    st = of(scene, j)
    if st is None or not st.sliders or any(x.name == j.name for _r, x in st.sliders):
        return j
    return st.sliders[0][1]


def picked(scene):
    """The joint picked in 4 Motion > Joints as the panel shows it (``shown``), or None: every button of the panel reads
    this one, never ``joints[joints_index]`` itself (the index may stand on a joint its set works out)."""
    s = scene.fresing
    return shown(scene, s.joints[s.joints_index]) if 0 <= s.joints_index < len(s.joints) else None


def holder(scene, j):
    """The joint that takes and gives parts for ``j``: of a set that moves one thing its top one."""
    st = of(scene, j)
    if st is None or st.kind.key == J.UNIVERSAL or (st.kind.key == J.SCREW and st.by["along"].set_moves == J.NUT_SLIDES):
        return j
    return st.top


def holders(st: JointSet) -> list:
    """[(words, joint)] – what the set moves, one row for each thing."""
    if st.kind.key == J.UNIVERSAL:
        return [(w, st.by[k]) for k, w in (("in", "First shaft"), ("cross", "Cross"), ("out", "Second shaft")) if k in st.by]
    if st.kind.key == J.SCREW and st.by["along"].set_moves == J.NUT_SLIDES:
        return [(w, st.by[k]) for k, w in (("turn", "Spindle"), ("along", "Nut")) if k in st.by]
    return [("", st.top)]


def seats(st: JointSet) -> list:
    """[(words, joint)] – the joints of the set that sit on a part (the others ride on those)."""
    if len(holders(st)) > 1 or st.kind.key == J.UNIVERSAL:
        return [(w, j) for w, j in holders(st) if j.set_role != "cross"]
    return [("", next(st.by[k] for k in order(st) if k in st.by))]      # (a screw's turn may be a joint outside the set)


def depth(scene, j) -> int:
    """How many joints ``j`` rides on, a set counted as one (for a row of the list)."""
    d, seen, here = 0, {j.name}, j
    below = joints.rides_on(scene, here)
    while below is not None and below.name not in seen:
        if not (here.set_id and here.set_id == below.set_id and of(scene, here) is not None):
            d += 1
        seen.add(below.name)
        here, below = below, joints.rides_on(scene, below)
    return d


def rows(scene, active: int = -1) -> tuple:
    """(order: the joints' indices as listed, hidden: the indices that get no row of their own). A set has one row: the
    picked joint of it, else its first."""
    seq, _d = joints.tree_order(scene)
    js = scene.fresing.joints
    index = {j.name: i for i, j in enumerate(js)}
    row_of, hidden = {}, set()
    for st in every(scene):
        mine = [index[n] for n in st.names]
        row = active if active in mine else index[(st.sliders[0][1] if st.sliders else st.by["out" if "out" in st.by else
                                                                                       "along"]).name]
        row_of.update({i: (row, mine) for i in mine})
        hidden |= set(mine) - {row}
    out, done = [], set()
    for i in seq:
        for k in ([i] if i not in row_of else [row_of[i][0], *(x for x in row_of[i][1] if x != row_of[i][0])]):
            if k not in done:
                done.add(k)
                out.append(k)
    return out, hidden


def count(scene) -> int:
    """How many joints the list shows: a set is one."""
    js = scene.fresing.joints
    return len(js) - sum(len(st.by) - 1 for st in every(scene)) if any(j.set_id for j in js) else len(js)


def below(scene, st: JointSet):
    """The joint the whole set rides on, or None."""
    for _w, j in seats(st):
        x = joints.rides_on(scene, j)
        if x is not None and x.name not in st.names:
            return x
    return None


def is_worked(scene, j) -> bool:
    """``j`` is worked out by its set (it has no slider)."""
    st = of(scene, j)
    return st is not None and any(r.worked for r in st.kind.roles if r.key == j.set_role)


def why_not(scene, j, what: str = "change it") -> str:
    """'' or why ``j``'s axis, type, order or how it follows cannot be changed by itself."""
    st = of(scene, j)
    if st is not None:
        return (f"'{j.name}' belongs to '{st.name}' ({st.kind.name.lower()}): press Take apart first to {what}, or remove "
                "it and add it again")
    led = led_by(scene, j)
    if led:
        return (f"'{j.name}' turns '{led[0].name}' ({led[0].kind.name.lower()}), which is worked out from its axis: remove "
                f"that one first to {what}")
    return ""


# ---------------------------------------------------------------------------------------------------------------------
# reading the clicks
# ---------------------------------------------------------------------------------------------------------------------

class Click(NamedTuple):
    """A click kept on its part: it stays right whatever the joints do before the set is made."""
    ob: object
    polygon: int
    loc: Vector               # in the part's own coordinates
    normal: Vector


def click(ob, polygon: int, loc, normal) -> Click:
    M = logic.world(ob).inverted()
    return Click(ob, int(polygon), M @ Vector(loc), (M.to_3x3() @ Vector(normal)).normalized())


def label(ob) -> str:
    return ob.get(build.PROP_NAME, ob.name)


class _Round(NamedTuple):
    point: np.ndarray         # world, m
    axis: np.ndarray
    radius: float
    points: np.ndarray
    index: int


def _rounds(ob, W, only: int = -1) -> list:
    """The round faces of a part (balls' faces are none)."""
    me = ob.data if ob is not None and ob.type == "MESH" else None
    if me is None:
        return []
    faces = ball_pick._faces(me, only)
    if not faces:
        return []
    axes = np.asarray(me["fr_axes"], float).reshape(-1, 7)
    rows_ = np.asarray(me["fr_axis_faces"], int).reshape(-1, 3)
    balls = {k for b in ball_pick._own(me) for k in b.faces}
    M = np.array(W)
    R, t = M[:3, :3], M[:3, 3]
    out = []
    for f in faces:
        if f.index in balls:
            continue
        a = axes[rows_[f.index, 2]]
        p, d = R @ a[:3] + t, J.unit(R @ a[3:6])
        pts = f.points @ R.T + t
        r = float(np.median(np.linalg.norm(np.cross(pts - p, d), axis=1)))
        out.append(_Round(p, d, r, pts, f.index))
    return out


def round_at(ob, polygon: int) -> int:
    """The number of the round face under a click, or -1 (flat, or a ball)."""
    me = ob.data if ob is not None and ob.type == "MESH" else None
    if me is None:
        return -1
    k = ball_pick._round_face(me, polygon)
    return -1 if k >= 0 and any(k in b.faces for b in ball_pick._own(me)) else k


def _line(c: Click, W) -> _Round | None:
    k = round_at(c.ob, c.polygon)
    got = _rounds(c.ob, W, k) if k >= 0 else []
    if not got:
        return None
    r = got[0]
    at = np.array(W @ c.loc)
    return r._replace(point=r.point + r.axis * float((at - r.point) @ r.axis))      # at the click, on the line


def _off(point, line: _Round) -> float:
    return float(np.linalg.norm(np.cross(np.asarray(point) - line.point, line.axis)))


def _on_line(a: _Round, b: _Round) -> bool:
    return abs(float(a.axis @ b.axis)) > J.SAME_WAY and _off(b.point, a) < SAME_LINE


def _all_rounds(scene, objs, W_of) -> list:
    return [r for p in ball_pick.parts_of(objs) for r in _rounds(p, W_of(p))]


def _middle(objs) -> tuple:
    lo, hi = build.world_bounds(ball_pick.parts_of(objs))
    return (np.asarray(lo, float) + np.asarray(hi, float)) / 2.0, float(np.linalg.norm(np.asarray(hi) - np.asarray(lo)))


def _holds(top, ob) -> bool:
    return top == ob or joints._is_cad_ancestor(top, ob)


def apart(scene, parts: list) -> list:
    """What each clicked part moves with: what a click on it picks at the user's level, or the biggest sub-assembly below
    that that holds no other clicked part."""
    out = []
    for i, ob in enumerate(parts):
        rest = [p for k, p in enumerate(parts) if k != i]
        if ob in rest:
            raise RuntimeError(f"'{label(ob)}' was clicked twice: click a different part each time")
        t = logic.pick_target(scene, ob, level=logic.pick_level(scene))
        while t != ob and any(_holds(t, p) for p in rest):
            t = next((k for k in logic.cached_tree(scene).children(t) if _holds(k, ob)), ob)
        out.append(t)
    return out


def _edge_way(c: Click, W, normal) -> np.ndarray:
    """The way of the longest straight edge of the clicked flat face (else a model axis), square to ``normal``."""
    from . import hover
    n = J.unit(normal)
    best, most = None, 0.0
    try:
        _n, starts, _t, _c = hover._mesh(c.ob.data)
        face = int(np.searchsorted(starts, c.polygon, side="right") - 1)
        _fill, edges = hover.face_shape(c.ob.data, face)
        e = np.asarray(edges, float).reshape(-1, 2, 3)
        v = (e[:, 1] - e[:, 0]) @ np.array(W)[:3, :3].T
        size = np.linalg.norm(v, axis=1)
        if len(size):
            v = v / np.maximum(size, 1e-12)[:, None]
            near = np.abs(v @ v.T) > 0.9999
            total = near @ size                                # (an edge is cut into pieces by the triangles)
            k = int(np.argmax(total))
            best, most = v[k], float(total[k]) / max(float(size.sum()), 1e-12)
    except (AttributeError, IndexError, KeyError, ValueError):
        best = None
    if best is None or most < 0.2:                             # a round face: nothing says which way
        best = np.eye(3)[int(np.argmin(np.abs(n)))]
    d = best - n * float(best @ n)
    d = J.unit(d)
    k = int(np.argmax(np.abs(d)))
    return d if d[k] > 0 else -d


# ---------------------------------------------------------------------------------------------------------------------
# what to make
# ---------------------------------------------------------------------------------------------------------------------

class _Piece(NamedTuple):
    role: str
    objs: list
    point: np.ndarray
    way: np.ndarray
    on: str | None = None     # the role it rides on (None: what is there; "lead": the joint that was there before)
    limits: tuple | None = None


class _Plan(NamedTuple):
    pieces: list
    who: str                  # what the name starts with
    lead: str = ""            # a joint that was there before
    cross: J.Cross | None = None
    settings: dict = {}
    notes: list = []


def _turns_already(scene, objs, line: _Round) -> str:
    """The joint that turns ``objs`` about ``line`` already, or ''."""
    js = {j.name for ob in objs for j in (joints.joint_of_object(scene, ob),) if j is not None}
    for n in js:
        j = joints.find(scene, n)
        if j.kind != "ROTATE" or not joints.is_valid(j):
            continue
        at = joints._place(scene, j.frame)
        p, d = at.translation, at.to_3x3().col[2]
        if abs(float(np.array(d.normalized()) @ line.axis)) > J.SAME_WAY and _off(p, line) < SAME_LINE:
            return n
    return ""


def _no_joint_yet(scene, objs) -> None:
    for ob in objs:
        j = joints.joint_of_object(scene, ob)
        if j is not None:
            raise RuntimeError(f"'{label(ob)}' already moves with joint '{j.name}': remove that joint first, or take '"
                               f"{label(ob)}' out of it (Set-up)")


def _need_round(line, c: Click, what: str) -> None:
    if line is None:
        raise RuntimeError(f"That is no round face: click a round face of {what}")


def _plan_ball(scene, clicks, movers, W_of) -> _Plan:
    c = clicks[0]
    end = ball_pick.at(c.ob, c.polygon, W_of(c.ob) @ c.loc)
    if end.kind == "PIN":
        raise RuntimeError(f"That is {end.words}, no ball: click the ball, or the socket it sits in")
    centre = np.array(end.point)
    mid, size = _middle(movers)
    a, b, own = J.ball_axes(J.stem(centre, mid, size))
    notes = [] if end.kind == "BALL" else [f"It turns about the middle of {end.words}: look whether that is right"]
    return _Plan([_Piece("tilt1", [], centre, a), _Piece("tilt2", [], centre, b, "tilt1"),
                  _Piece("turn", movers, centre, own, "tilt2")], label(movers[0]), notes=notes)


def _pins(lines: list, first: _Round, second: _Round) -> list:
    """[(middle, pin a, pin b)] – pairs of round faces of the cross that are square to each other and meet on both shafts."""
    out = []
    for i, p in enumerate(lines):
        for q in lines[i + 1:]:
            if abs(float(p.axis @ q.axis)) > J.SQUARE:
                continue
            m, gap = J.meet((p.point, p.axis), (q.point, q.axis))
            if gap < J.MEET and _off(m, first) < J.MEET and _off(m, second) < J.MEET:
                out.append((m, p.axis, q.axis))
    return out


def _plan_universal(scene, clicks, movers, W_of) -> _Plan:
    a, b, mid = (_line(c, W_of(c.ob)) for c in clicks)
    _need_round(a, clicks[0], "the first shaft")
    _need_round(b, clicks[1], "the second shaft")
    ma, mb, mc = apart(scene, [c.ob for c in clicks])
    _no_joint_yet(scene, [mb, mc])
    lead = _turns_already(scene, [ma], a)
    if not lead:
        _no_joint_yet(scene, [ma])
    m, gap = J.meet((a.point, a.axis), (b.point, b.axis))
    if abs(float(a.axis @ b.axis)) < math.cos(J.STRAIGHT) and gap > J.MEET:
        raise RuntimeError(f"The two shafts' lines pass each other {gap * 1000:.1f} mm apart: a universal joint sits where "
                           "they meet. Click a round face of the shaft itself")
    pairs = _pins(_rounds(clicks[2].ob, W_of(clicks[2].ob)), a, b) or _pins(_all_rounds(scene, [mc], W_of), a, b)
    if not pairs:
        raise RuntimeError(f"'{label(clicks[2].ob)}' has no two round pins, square to each other, where the two shafts meet: "
                           "click the cross that sits between their forks")
    # (more pairs than one: the same two pins as several faces)
    m = pairs[0][0]
    first = a.axis if float((m - _middle([ma])[0]) @ a.axis) >= 0 else -a.axis
    if lead:
        first = np.array(joints._place(scene, joints.find(scene, lead).frame).to_3x3().col[2].normalized())
    second = b.axis if float(first @ b.axis) >= 0 else -b.axis
    if abs(float(first @ second)) < math.cos(J.MOST_BEND):
        J.cross(first, second, pairs[0][1])                              # says why not
    own = [r.axis for r in _all_rounds(scene, [ma], W_of) if _off(m, r) < J.MEET]
    pin = J.pin_of(first, second, [d for p in pairs for d in p[1:]], own)
    if pin is None:
        raise RuntimeError(f"The pins of '{label(clicks[2].ob)}' stand square to neither shaft as it is drawn: a universal "
                           "joint has one pin square to each shaft")
    x = J.cross(first, second, pin)
    pieces = [] if lead else [_Piece("in", [ma], m, x.first)]
    pieces += [_Piece("cross", [mc], m, x.pin, "lead" if lead else "in"), _Piece("out", [mb], m, x.second)]
    notes = [f"The shafts stand at {math.degrees(x.bend):.1f}° to each other, and it is worked out for that angle"]
    if lead:
        notes.append(f"Turned by '{lead}', which was there already")
    return _Plan(pieces, label(ma), lead, x, notes=notes)


def _plan_screw(scene, clicks, movers, W_of, moves=J.NUT_SLIDES, hand=J.RIGHT, pitch=None) -> _Plan:
    a = _line(clicks[0], W_of(clicks[0].ob))
    _need_round(a, clicks[0], "the spindle")
    ma, mb = apart(scene, [c.ob for c in clicks])
    holes = [r for r in _rounds(clicks[1].ob, W_of(clicks[1].ob)) if _on_line(a, r)] or \
            [r for r in _all_rounds(scene, [mb], W_of) if _on_line(a, r)]
    if not holes:
        raise RuntimeError(f"'{label(clicks[1].ob)}' has no hole on the spindle's line: click the nut that runs on it")
    lead = _turns_already(scene, [ma], a) if moves == J.NUT_SLIDES else ""
    _no_joint_yet(scene, ([] if lead or moves == J.NUT_MOVES else [ma]) + ([] if moves == J.SPINDLE_MOVES else [mb]))
    way = a.axis if a.axis[int(np.argmax(np.abs(a.axis)))] > 0 else -a.axis
    if lead:
        way = np.array(joints._place(scene, joints.find(scene, lead).frame).to_3x3().col[2].normalized())
    pitch = pitch or J.pitch_for(min(r.radius for r in holes) * 2000.0)
    if moves == J.NUT_SLIDES:
        n = holes[0]                                             # (its arrow at the nut)
        at = a.point + a.axis * float((n.points.mean(0) - a.point) @ a.axis)
        pieces = ([] if lead else [_Piece("turn", [ma], a.point, way)]) + [_Piece("along", [mb], at, way)]
    else:
        pieces = [_Piece("turn", [], a.point, way), _Piece("along", [ma if moves == J.SPINDLE_MOVES else mb], a.point, way,
                                                            "turn")]
    other = "" if moves == J.NUT_SLIDES else (mb if moves == J.SPINDLE_MOVES else ma).get(build.PROP_UID, "")
    notes = [f"Turned by '{lead}', which was there already"] if lead else []
    return _Plan(pieces, label(ma), lead, settings={"set_pitch": float(pitch), "set_hand": hand, "set_moves": moves,
                                                    "set_other": other}, notes=notes)


def _plan_cylindrical(scene, clicks, movers, W_of) -> _Plan:
    a = _line(clicks[0], W_of(clicks[0].ob))
    _need_round(a, clicks[0], "the shaft, or the hole it runs in")
    way = a.axis if a.axis[int(np.argmax(np.abs(a.axis)))] > 0 else -a.axis
    return _Plan([_Piece("along", [], a.point, way), _Piece("turn", movers, a.point, way, "along")], label(movers[0]))


def _plan_flat(scene, clicks, movers, W_of) -> _Plan:
    c = clicks[0]
    if ball_pick._round_face(c.ob.data, c.polygon) >= 0:
        raise RuntimeError("That is a round face: click the flat face it lies on")
    W = W_of(c.ob)
    n = np.array((W.to_3x3() @ c.normal).normalized())
    x = _edge_way(c, W, n)
    if float(np.abs(n).max()) > J.SAME_WAY and n[int(np.argmax(np.abs(n)))] < 0:
        n = -n                                                 # (the underside of what lies on it was clicked)
    y = np.cross(n, x)
    at = np.array(W @ c.loc)
    m = _middle(movers)[0]
    m = m - n * float((m - at) @ n)
    return _Plan([_Piece("x", [], m, x), _Piece("y", [], m, y, "x"), _Piece("turn", movers, m, n, "y")], label(movers[0]))


def _plan_slot(scene, clicks, movers, W_of) -> _Plan:
    pin, slot = clicks
    a = _line(pin, W_of(pin.ob))
    _need_round(a, pin, "the pin")
    if pin.ob == slot.ob:
        raise RuntimeError(f"'{label(pin.ob)}' was clicked twice: click the pin on one part and the slot in the other")
    rides, slides = (any(_holds(m, o) for m in movers) for o in (pin.ob, slot.ob))
    if rides and slides:
        raise RuntimeError("The pin and the slot are both on what should move: select only one of the two parts first")
    if not rides and not slides:
        raise RuntimeError(f"Neither '{label(pin.ob)}' nor '{label(slot.ob)}' is on what should move ('{label(movers[0])}'): "
                           "select the part with the pin or the one with the slot first")
    W = W_of(slot.ob)
    arcs = J.arcs_of([(r.points, r.point, r.axis, r.radius, r.index) for r in _rounds(slot.ob, W)])
    # often only the pin's head can be clicked, and it is wider than the slot: then the thickest face on its line that fits
    on = sorted({round(r.radius, 6) for r in _rounds(pin.ob, W_of(pin.ob)) if _on_line(a, r) and r.radius < a.radius - 1e-5},
                reverse=True)
    s = why = None
    for radius in (a.radius, *on):
        try:
            s = J.find_slot(arcs, a.point, a.axis, radius, round_at(slot.ob, slot.polygon), np.array(W @ slot.loc))
            break
        except ValueError as exc:
            why = why or exc
    if s is None:
        raise RuntimeError(str(why)) from why
    way = a.axis if a.axis[int(np.argmax(np.abs(a.axis)))] > 0 else -a.axis
    k = int(np.argmax(np.abs(s.along)))
    along, lo, hi = (s.along, s.low, s.high) if s.along[k] > 0 else (-s.along, -s.high, -s.low)
    if rides:
        pieces = [_Piece("along", [], a.point, along, None, (lo, hi)), _Piece("turn", movers, a.point, way, "along")]
    else:                                                      # the slotted part: it turns about the pin and runs over it
        pieces = [_Piece("turn", [], a.point, way), _Piece("along", movers, a.point, along, "turn", (-hi, -lo))]
    return _Plan(pieces, label(movers[0]), notes=[f"It slides {(hi - lo) * 1000:.1f} mm, from end to end of the slot"])


_PLANS = {J.BALL: _plan_ball, J.UNIVERSAL: _plan_universal, J.SCREW: _plan_screw, J.CYLINDRICAL: _plan_cylindrical,
          J.FLAT: _plan_flat, J.SLOT: _plan_slot}


# ---------------------------------------------------------------------------------------------------------------------
# making, removing, changing
# ---------------------------------------------------------------------------------------------------------------------

def _names_taken(scene, but: str = "") -> tuple:
    js = [j for j in scene.fresing.joints if not but or j.set_id != but]
    return {j.name for j in js}, {j.set_name for j in js if j.set_id}


def _free(kind: J.Kind, base: str, taken, sets) -> bool:
    return base not in sets and not any(f"{base}: {r.words}" in taken for r in kind.roles)


def unique_name(scene, kind: J.Kind, base: str, but: str = "") -> str:
    """A name for a set: no other set has it and none of its joints' names is taken."""
    taken, sets = _names_taken(scene, but)
    name, n = base, 2
    while not _free(kind, name, taken, sets):
        name, n = f"{base} {n}", n + 1
    return name


def _in_words(exc) -> RuntimeError:
    return exc if isinstance(exc, RuntimeError) else RuntimeError(str(exc))


def make(scene, kind: str, clicks: list, movers=(), name: str = "", **more) -> dict:
    """Make a ready joint: ``{"name", "joints": [names], "notes": [words]}``. ``clicks``: ``Click``s, one per text of the
    kind; ``movers``: what moves (ball, cylindrical, flat, slot). ``more``: a screw's ``moves``, ``hand``, ``pitch``.
    RuntimeError in words when it cannot be; nothing is made then."""
    k = J.KINDS[kind]
    movers = [m for m in movers if m is not None]
    if k.moves_first:
        if not movers:
            raise RuntimeError("First click the subassembly (or subassemblies) that should move")
        _below, why = joints.stack_info(scene, movers)
        why = why or joints.check_members(scene, movers, None)
        if why:
            raise RuntimeError(why)
    touched = [*movers, *(c.ob for c in clicks)]
    alone = ""
    if kind == J.BALL:                                         # (asked in the pose shown: its socket is there in every pose)
        c = clicks[0]
        end = ball_pick.at(c.ob, c.polygon, logic.world(c.ob) @ c.loc)
        if end.kind == "BALL" and ball_pick.mated(scene, c.ob, end).kind == "UNSURE":
            alone = f"No socket round {end.words} found: look whether it is a ball that something sits on"
    done: list = []
    uid = uuid.uuid4().hex[:12]
    keep = scene.fresing.joints_index
    try:
        with joints._batch(scene, objs=touched):
            for ob in touched:                                 # (a chain that is not in its CAD pose: posed now)
                joints.world_of(scene, ob)
            try:
                p = _PLANS[kind](scene, clicks, movers, lambda ob: joints.world_of(scene, ob), **more)
            except ValueError as exc:
                raise _in_words(exc) from exc
            called = unique_name(scene, k, name or f"{p.who} {k.key.lower()}")
            _build(scene, k, p, called, uid, done)
        st = of(scene, joints.find(scene, done[-1]))
        if st is None:                                         # (never seen; better said than half made)
            raise RuntimeError("This ready joint could not be put together here")
    except (RuntimeError, ValueError) as exc:
        left = [n for n in reversed(done) if joints.find(scene, n) is not None]
        if left:
            joints.remove_many(scene, left)
        scene.fresing.joints_index = min(keep, len(scene.fresing.joints) - 1)
        raise _in_words(exc) from exc
    pick = (st.sliders[0][1] if st.sliders else st.joints[-1]).name
    scene.fresing.joints_index = scene.fresing.joints.find(pick)
    return {"name": called, "joints": list(done), "notes": [*p.notes, *([alone] if alone else [])], "id": uid}


def _build(scene, k: J.Kind, p: _Plan, called: str, uid: str, done: list) -> None:
    roles = {r.key: r for r in k.roles}
    names: dict = {"lead": p.lead}
    for x in p.pieces:
        r = roles[x.role]
        on = joints.find(scene, names[x.on]).motion if x.on else None
        if on is None and not x.objs:                          # the bottom of a stack: on what its parts sit on now
            objs = next(y.objs for y in reversed(p.pieces) if y.objs)
            below, why = joints.stack_info(scene, objs)
            if why:
                raise RuntimeError(why)
            on = below.motion if below is not None else joints.default_base(objs)
        j = joints.create(scene, r.kind, x.objs, Vector(x.point), Vector(x.way), name=f"{called}: {r.words}", base=on,
                          ref=on, allow_empty=not x.objs, stack=on is None)
        names[x.role] = j.name
        done.append(j.name)
        joints._set_raw(j, set_id=uid, set_kind=k.key, set_role=x.role, set_name=called)
        if x.limits is not None:
            lo, hi = x.limits
            joints._set_raw(j, use_limits=True, slide_min=float(lo), slide_max=float(hi))
            joints.apply_limits(j, joints._model_size(scene), clamp=False)
    if k.key == J.UNIVERSAL:
        lead = names["in"] if "in" in names else p.lead
        _write_curves(scene, names["cross"], names["out"], lead, p.cross)
    elif k.key == J.SCREW:
        j = joints.find(scene, names["along"])
        _put(j, uid, **p.settings)
        joints.set_follows(scene, j, names.get("turn") or p.lead,
                           J.advance(p.settings["set_pitch"], p.settings["set_hand"], p.settings["set_moves"]))


def _put(j, uid: str, **values) -> None:
    _BUSY.add(uid)
    try:
        for key, v in values.items():
            setattr(j, key, v)
    finally:
        _BUSY.discard(uid)


def _write_curves(scene, cross: str, out: str, lead: str, x: J.Cross) -> None:
    to, rock = J.curves(x)
    for name, points in ((out, to), (cross, rock)):
        j = joints.find(scene, name)
        if j.follows != lead:
            joints.set_follows(scene, j, lead, 1.0)
            j = joints.find(scene, name)
        if len(j.curve) and np.allclose(joints.curve_points(j), points, atol=1e-3) and j.curve_repeat:
            continue
        joints.set_curve(scene, joints.find(scene, name), points, True)


def _way(j) -> np.ndarray:
    return np.array(joints._here(j.frame).to_3x3().col[2].normalized())


def _write_screw(scene, st: JointSet) -> None:
    """The slide's mm per turn from pitch, hand and what moves (and which way the two arrows point)."""
    j = st.by["along"]
    k = J.advance(j.set_pitch, j.set_hand, j.set_moves)
    if st.lead.set_id != st.id and float(_way(st.lead) @ _way(j)) < 0:
        k = -k
    if abs(j.couple_ratio - k) > 1e-9 * max(1.0, abs(k)):
        j.couple_ratio = k                                     # (its callback writes the driver and takes keys off)


def set_moves(scene, st: JointSet, moves: str) -> dict:
    """The screw again with something else moving: the nut slides / the spindle turns and moves / the nut turns and
    moves. Name, pitch, hand and the turn's value and limits stay."""
    if st.kind.key != J.SCREW:
        raise RuntimeError(f"'{st.name}' is no screw")
    j = st.by["along"]
    was = j.set_moves
    if moves == was:
        return {"name": st.name}
    if "turn" not in st.by:
        raise RuntimeError(f"'{st.lead.name}' turned the spindle before this screw was made: only the nut can slide here")
    if joints.riders(scene, st.top) or (was == J.NUT_SLIDES and joints.riders(scene, st.by["turn"])):
        raise RuntimeError("Another joint rides on this one: remove that first")
    turn = st.by["turn"]
    if was == J.NUT_SLIDES:
        spindle, nut = joints.members(turn), joints.members(j)
    else:
        by_uid = {o.get(build.PROP_UID): o for o in scene.objects if o.get(build.PROP_KIND) in build.MODEL_KINDS}
        other = by_uid.get(j.set_other)
        if other is None:
            raise RuntimeError("The part that stands still is not in the model any more: remove this joint and add it again")
        spindle, nut = (joints.members(j), [other]) if was == J.SPINDLE_MOVES else ([other], joints.members(j))
    if len(spindle) != 1 or len(nut) != 1:
        raise RuntimeError("More than one part moves here now: remove this joint and add it again")
    _no_joint_yet(scene, [o for o in (spindle[0], nut[0]) if joints.joint_of_object(scene, o) not in (turn, j)])
    keep = {"value": joints.get_value(turn), "use_limits": turn.use_limits, "rot_min": turn.rot_min, "rot_max": turn.rot_max,
            "motor": turn.is_motor, "real": turn.real_turn}
    settings = {"set_pitch": j.set_pitch, "set_hand": j.set_hand, "set_moves": moves,
                "set_other": "" if moves == J.NUT_SLIDES else
                (nut if moves == J.SPINDLE_MOVES else spindle)[0].get(build.PROP_UID, "")}
    before = {k: getattr(j, k) for k in ("set_pitch", "set_hand", "set_moves", "set_other")}
    follows = {f.name: (f.couple_ratio, f.couple_offset_angle, f.couple_offset_dist, joints.more_of(f))
               for x in (turn, j) for f in joints.followers(scene, x) if f.name not in st.names}
    if turn.follows or follows:
        raise RuntimeError("This screw is coupled to another joint: let them move by themselves first")
    # what each of the two sits on, where the user chose it ("Sits on"); the one without a joint has no seat of its own
    seat = {"spindle": _own_seat(turn if was != J.NUT_MOVES else None, spindle),
            "nut": _own_seat(j if was == J.NUT_SLIDES else turn if was == J.NUT_MOVES else None, nut)}
    if was != J.NUT_SLIDES and moves == J.NUT_SLIDES:
        seat = dict.fromkeys(seat, seat["spindle"] or seat["nut"])
    carried = {"spindle": moves != J.NUT_MOVES, "nut": moves != J.SPINDLE_MOVES}
    for what, objs in (("spindle", spindle), ("nut", nut)):       # refused before anything is taken out
        on = seat[what] if seat[what] not in (*spindle, *nut) else None
        why = joints.check_members(scene, objs, on or joints.default_base(objs), joints.joint_of_object(scene, objs[0]))
        if carried[what] and why:
            raise RuntimeError(why)
    name, uid, kind = st.name, st.id, st.kind
    index = min(scene.fresing.joints.find(n) for n in st.names)
    steps = _steps_of(scene, st.names)
    with joints._batch(scene, objs=[*spindle, *nut]):
        frames = {"turn": joints._place(scene, turn.frame).copy(), "along": joints._place(scene, j.frame).copy()}
    joints.remove_many(scene, [st.top.name, *(n for n in st.names if n != st.top.name)])
    way = np.array(frames["turn"].to_3x3().col[2].normalized())
    at = np.array(frames["turn"].translation)

    def again(moves: str, settings: dict) -> list:
        if moves == J.NUT_SLIDES:
            pieces = [_Piece("turn", spindle, at, way), _Piece("along", nut, np.array(frames["along"].translation), way)]
        else:
            pieces = [_Piece("turn", [], at, way),
                      _Piece("along", spindle if moves == J.SPINDLE_MOVES else nut, at, way, "turn")]
        done: list = []
        try:
            with joints._batch(scene, objs=[*spindle, *nut]):
                _build(scene, kind, _Plan(pieces, name, settings=settings), name, uid, done)
            for role, on in ((("turn", seat["spindle"]), ("along", seat["nut"])) if moves == J.NUT_SLIDES else
                             (("turn", seat["spindle" if moves == J.SPINDLE_MOVES else "nut"]),)):
                x = joints.find(scene, f"{name}: {next(r.words for r in kind.roles if r.key == role)}")
                if on is not None and joints.rides_on(scene, x) is None:
                    joints.set_base(scene, x, on)
        except (RuntimeError, ValueError):
            joints.remove_many(scene, done[::-1])
            raise
        return done

    refused = None
    try:
        done = again(moves, settings)
    except (RuntimeError, ValueError) as exc:                  # (the screw as it was, whatever the reason)
        refused, moves = exc, was
        done = again(was, before)
    turn = joints.find(scene, f"{name}: turn")
    joints._set_raw(turn, use_limits=keep["use_limits"], rot_min=keep["rot_min"], rot_max=keep["rot_max"],
                    is_motor=keep["motor"], real_turn=keep["real"])
    joints.apply_limits(turn, joints._model_size(scene))
    joints.set_value(turn, keep["value"])
    _put_steps(scene, steps)
    js = scene.fresing.joints
    for n in reversed(done):                                   # (back at its place in the list)
        js.move(js.find(n), min(index, len(js) - 1))
    scene.fresing.joints_index = js.find(f"{name}: turn")
    joints._update(scene)
    if refused is not None:
        raise _in_words(refused)
    still = {J.SPINDLE_MOVES: "nut", J.NUT_MOVES: "spindle"}.get(moves)
    notes = [f"'{label((nut if still == 'nut' else spindle)[0])}' has no joint now: it no longer rides on "
             f"'{label(seat[still])}'"] if still and seat[still] is not None and was == J.NUT_SLIDES else []
    return {"name": name, "notes": notes}


def _own_seat(j, objs):
    """The part ``j`` sits on when the user chose it: None for the usual one, and on another joint."""
    return j.base if j is not None and j.base is not None and j.base != joints.default_base(objs) else None


def _steps_of(scene, names) -> list:
    """The animation steps that name one of ``names`` (a removed joint may clear them)."""
    return [(a, i, b.joint) for a, anim in enumerate(scene.fresing.animations) for i, b in enumerate(anim.blocks)
            if b.joint in names]


def _put_steps(scene, kept) -> None:
    for a, i, n in kept:
        b = scene.fresing.animations[a].blocks[i]
        if b.joint != n:
            b.joint = n


def remove(scene, st: JointSet) -> list:
    """Remove the whole set; the joints that followed one of its and move by themselves now (names)."""
    down = sorted(st.names, key=lambda n: -joints.depth(scene, joints.find(scene, n)))
    return joints.remove_many(scene, down)


def take_apart(scene, st: JointSet) -> list:
    """Its joints are ordinary ones from now on, as they are and where they are (names)."""
    names = st.names
    for j in st.joints:
        _put(j, st.id, set_kind="", set_role="", set_name="", set_moves="", set_other="")
        joints._set_raw(j, set_id="")
    return names


def rename(scene, st: JointSet, name: str) -> str:
    """The set and its joints under a new name (its old one when that is empty or taken)."""
    name, old = name.strip(), next(iter(st.by.values())).get("_old_set_name") or _name_from(st)
    taken, sets = _names_taken(scene, st.id)
    if not name or not _free(st.kind, name, taken, sets):
        name = old
    words = {r.key: r.words for r in st.kind.roles}
    for j in st.joints:
        _put(j, st.id, set_name=name)
        j["_old_set_name"] = name
        if j.name != f"{name}: {words[j.set_role]}":
            j.name = f"{name}: {words[j.set_role]}"            # (its callback renames it in poses, steps, couplings …)
    return name


def _name_from(st: JointSet) -> str:
    """The set's name as its joints' names say (the field itself was typed over already)."""
    for r in st.kind.roles:
        j = st.by.get(r.key)
        if j is not None and j.name.endswith(f": {r.words}"):
            return j.name[: -len(r.words) - 2]
    return st.name


def refresh(scene, names=None) -> list:
    """The worked joints' numbers again from where the lines stand (a new model revision moved a shaft, a set-up used on
    another machine): a universal joint's curves, a screw's direction. Words for what cannot be."""
    said = []
    todo = [st for st in every(scene) if st.lead is not None and (names is None or set(names) & set(st.names))]
    ids = [st.id for st in todo if st.kind.key == J.UNIVERSAL]
    for st in todo:
        if st.kind.key == J.SCREW:
            _write_screw(scene, st)
    if not ids:
        return said
    objs = [ob for st in every(scene) if st.id in ids for ob in [st.lead.frame, *(j.frame for j in st.joints)]]
    found = {}
    with joints.cad_pose(scene, objs=objs):
        for st in every(scene):
            if st.id in ids:
                found[st.id] = [joints._place(scene, j.frame).copy() for j in (st.lead, st.by["out"], st.by["cross"])]
    for uid, frames in found.items():
        st = next((s for s in every(scene) if s.id == uid), None)
        if st is None:
            continue
        a, b, pin = (np.array(F.to_3x3().col[2].normalized()) for F in frames)
        turned = float(a @ b) < 0
        try:
            x = J.cross(a, -b if turned else b, pin)
            m, gap = J.meet((frames[0].translation, a), (frames[1].translation, b))
            if gap > J.MEET:
                said.append(f"'{st.name}': its two shafts pass each other {gap * 1000:.1f} mm apart now")
        except ValueError as exc:
            said.append(f"'{st.name}': {str(exc)[0].lower()}{str(exc)[1:]}")
            continue
        if turned:                                             # (the second shaft's arrow points back: the other way round)
            to, _rock = J.curves(x)
            j = st.by["out"]
            back = [(d, -v) for d, v in to]
            if not np.allclose(joints.curve_points(j), back, atol=1e-3):
                joints.set_curve(scene, j, back, True)
            continue
        _write_curves(scene, st.by["cross"].name, st.by["out"].name, st.lead.name, x)
    return said


# ---------------------------------------------------------------------------------------------------------------------
# joints made again under other names (copy, Use this set-up on…)
# ---------------------------------------------------------------------------------------------------------------------

def copied_names(scene, specs: list, namer, taken: set) -> dict:
    """{old joint name: new one} for the joints of the whole sets among ``specs`` (``joints.to_specs``, also of another
    project): a copy of 'Hook' is 'Hook (2)' with 'Hook (2): tilt 1'. ``namer(name, taken)`` = how the caller names a copy;
    ``taken`` (joint names) grows."""
    by: dict = {}
    for sp in specs:
        own = sp.get("module") or {}
        if own.get("set_id"):
            by.setdefault(own["set_id"], {})[own.get("set_role")] = sp
    out = {}
    sets = {j.set_name for j in scene.fresing.joints if j.set_id}
    for own in by.values():
        first = next(iter(own.values()))["module"]
        kind, name = J.KINDS.get(first.get("set_kind")), first.get("set_name")
        words = {r.key: r.words for r in kind.roles} if kind else {}
        given = {J.UNIVERSAL: "in", J.SCREW: "turn"}.get(first.get("set_kind"))
        if not name or not set(own) <= set(words) or any(k not in own and k != given for k in words):
            continue
        name = namer(name, taken | sets)
        for _ in range(1000):
            if _free(kind, name, taken, sets):
                break
            name = namer(name, taken | sets | {name})
        new = {sp["name"]: f"{name}: {words[k]}" for k, sp in own.items()}
        if taken & set(new.values()):
            continue
        out.update(new)
        sets.add(name)
        taken |= set(new.values())
    return out


def new_ids(specs: list, uids=None) -> None:
    """Specs of joints that will stand beside their originals: a set of their own. ``uids``: old part ID -> new."""
    ids, counts = {}, {}
    for sp in specs:
        own = sp.get("module") or {}
        if own.get("set_id"):
            counts[own["set_id"]] = counts.get(own["set_id"], 0) + 1
    for sp in specs:
        own = sp.get("module") or {}
        if not own.get("set_id"):
            continue
        sp["module"] = own = dict(own)
        own["set_id"] = ids.setdefault(own["set_id"], uuid.uuid4().hex[:12])
        kind = J.KINDS.get(own.get("set_kind"))
        words = {r.key: r.words for r in kind.roles}.get(own.get("set_role")) if kind else None
        if words and sp["name"].endswith(f": {words}"):
            own["set_name"] = sp["name"][: -len(words) - 2]
        if own.get("set_other") and uids is not None:
            own["set_other"] = uids.get(own["set_other"], "")


# ---------------------------------------------------------------------------------------------------------------------
# a ball turned by hand
# ---------------------------------------------------------------------------------------------------------------------

def ball_lines(st: JointSet) -> tuple:
    """((3, 3) the lines of tilt 1, tilt 2 and the turn with all three at 0, in the world as its seat stands now; -1 where
    the third arrow points the other way round (a mirrored copy), else 1)."""
    F1 = st.by["tilt1"].frame.matrix_world
    F2 = F1 @ st.by["tilt2"].frame.matrix_basis
    F3 = F2 @ st.by["turn"].frame.matrix_basis
    A = np.array([F.to_3x3().col[2].normalized() for F in (F1, F2, F3)])
    sign = 1.0 if float(np.cross(A[0], A[1]) @ A[2]) >= 0 else -1.0
    A[2] *= sign
    return A, sign


def ball_values(st: JointSet) -> tuple:
    return tuple(joints.get_value(st.by[k]) for k in ("tilt1", "tilt2", "turn"))


def ball_way(st: JointSet) -> np.ndarray:
    """(3, 3) how the ball stands now, from its three values (world)."""
    A, sign = ball_lines(st)
    a, b, c = ball_values(st)
    return J.turned(A, (a, b, c * sign))


def ball_to(st: JointSet, R) -> bool:
    """Put the ball in the orientation ``R`` (world; ``ball_way`` gives where it stands). False: a limit, or a joint that
    follows another one, holds it back."""
    A, sign = ball_lines(st)
    a, b, c = ball_values(st)
    want = J.angles(A, R, (a, b, c * sign))
    got = True
    for key, v in zip(("tilt1", "tilt2", "turn"), (want[0], want[1], want[2] * sign)):
        j = st.by[key]
        if j.follows:
            got = False
            continue
        got = abs(joints.set_value(j, v) - v) < 1e-5 and got
    return got

