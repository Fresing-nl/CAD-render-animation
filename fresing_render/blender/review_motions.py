"""The motion checks on a real project (task 0778, review RV2; study 0749 DESIGN sections 5 and 6, v2 / v3).

``core/review_checks.py`` holds the rules and the words; this module measures with the app's own functions:

* ``steps(scene)`` – every motion in the order of the list, **from the base outwards**: a joint after the joint that
  carries it (the nearest joint above its arrow in Blender's parent chain) and after the joint it follows; right after
  a joint its mechanism and its cylinders; then the lead motions (one that runs others after them), then every
  animation's motion steps. A step is plain data ({"kind", "name"[, "anim", "index"], "depth", "below", "link",
  "words"}); the scene's own item is looked up again at every call (``ref``).
* ``checks(scene, step)`` – the checks of one motion in words. ``deep`` adds the ones that need the **test move**
  (``sweep``): the joint taken through a few values with ``joints.set_value`` (couplings, cylinders and mechanisms
  follow as they will), every part's world place read in one ``foreach_get``, the pose put back. Only the parts the
  motion moves and what is near them are looked at (boxes first); a test move is kept until the motion's print, the
  values, the other joints or the file change (``forget`` at load and undo).
* ``Job(scene)`` – ``check_all`` as a job: ``step(seconds)`` does work for about that long and says how far it is
  (``progress``, ``words``), ``stop()`` ends it at the next motion (a test move is never left half way: the pose is
  always put back first), ``results`` / ``summary``. ``check_all(scene)`` runs one to the end. A remark that a motion
  lower in the chain already made is said there only (``core.said_once``).
* ``write(scene, results)`` – each motion's checks as a ``check`` line in the review folder (task 0776's store).
* ``mark_checked`` / ``marks_now`` – the "checked" mark: a ``mark`` line with the motion's print; worked out again when
  the list is read, it stands while the print is the same and falls off by itself, saying why, when the motion or
  anything it hangs on changed (its axis, limits, leader, parts, their CAD places, the axis below, its values).

Nothing here is a button or changes the project (the test move puts every joint back; ids are given only when a check
or a mark is written to the review folder, rule L1). The list and the cards are task 0779's.
"""

from __future__ import annotations

import json
import math
import os
import time

import bpy
import numpy as np
from bpy.app.handlers import persistent

from ..core import review_checks as C
from ..core import review_things as T
from . import review_things as R

MOMENTS = 5                        # values of a motion the test move looks at (its two ends included)
PAIR_BUDGET = 400                  # pair tests at most for one motion's "clashes on the way"
TOUCH = 0.001                      # m: touching, as drawn in CAD
GAP_POINTS = 400                   # points of a part at most for a gap (0593)
TIMES: dict = {}                   # the last measured times (ms), by what
_SWEEPS: dict = {}                 # (scene name, joint name) -> the kept test move
_HELD: list = []                   # the film as walked (``_step_windows``) while one motion is checked
_LOADS = [0]                       # + 1 at every load / undo: a kept test move holds objects of that moment


def _app():
    from . import animation, build, clash, cylinders, joints, lead_motions, linkages, logic
    return animation, build, clash, cylinders, joints, lead_motions, linkages, logic


def forget() -> None:
    """Drop what was worked out for another file or another undo step (kept test moves hold its objects)."""
    _SWEEPS.clear()
    _GEO.clear()
    from . import film_walk
    film_walk.forget()
    _LOADS[0] += 1


@persistent
def _on_change(*_args):
    forget()


_HANDLERS = ("load_post", "undo_post", "redo_post")


def register():
    for h in _HANDLERS:
        lst = getattr(bpy.app.handlers, h)
        if _on_change not in lst:
            lst.append(_on_change)


def unregister():
    for h in _HANDLERS:
        lst = getattr(bpy.app.handlers, h)
        if _on_change in lst:
            lst.remove(_on_change)
    forget()


# =====================================================================================================================
# looking things up (by name, every time)
# =====================================================================================================================

def ref(scene, step: dict):
    """The scene's own item of a step, looked up now (None when it is gone)."""
    s = scene.fresing
    k = step["kind"]
    if k in ("joint", "coupling"):
        return s.joints.get(step["name"])
    if k == "cylinder":
        return s.cylinders.get(step["name"])
    if k == "mechanism":
        return s.mechanisms.get(step["name"])
    if k == "lead":
        return s.lead_motions.get(step["name"])
    if k == "step":
        a = s.animations.get(step.get("anim", ""))
        i = step.get("index", -1)
        if a is None or not 0 <= i < len(a.blocks):
            return None
        return a.blocks[i]
    return None


def link_of(scene, step: dict, give: bool = False) -> dict:
    """The step's link (``core/review_things``); ``give`` = it gets its lasting id now (rule L1: when first written
    to the review folder – never on a project that may not be written)."""
    r = ref(scene, step)
    kind = C.LINK_KIND.get(step["kind"], step["kind"])
    if r is None:
        return T.link(kind, "", step["name"])
    inside = scene.fresing.animations.get(step["anim"]) if kind == "step" else None
    if give and R.may_write():
        return R.link_to(scene, kind, r, inside, give=True)
    # listing: the id the thing holds, read directly (``link_to`` looks every other thing of its kind up again: a
    # film of 120 steps took 7.6 s to list); a copy's doubled id is sorted out when it is written (rule L1)
    ins = T.link("animation", R.id_of("animation", inside), inside.name) if inside is not None else None
    return T.link(kind, R.id_of(kind, r), R._name(kind, r), ins)


def step_of_link(scene, lk: dict, all_steps: list | None = None):
    """The review step a link points at now (by id, then by name – rule L2), or None when the thing is gone."""
    r = R.resolve(scene, lk, write=False)
    if r["thing"] is None:
        return None
    for st in all_steps if all_steps is not None else steps(scene):
        if C.LINK_KIND.get(st["kind"], st["kind"]) != lk.get("kind"):
            continue
        x = ref(scene, st)
        if x is not None and x == r["thing"].ref:
            return st
    return None


def _motions(scene) -> dict:
    """{motion helper object's name: joint} – one pass (a joint is found from the empty above a part)."""
    return {j.motion.name: j for j in scene.fresing.joints if j.motion is not None}


def carrier(scene, j, motions: dict | None = None):
    """The joint that carries joint ``j``: the nearest joint above its arrow in Blender's own parent chain (it rides
    on that joint, or sits on a part that joint moves). None for a joint on the standing model."""
    motions = motions if motions is not None else _motions(scene)
    p = j.frame.parent if j.frame is not None else None
    seen = 0
    while p is not None and seen < 10000:
        seen += 1
        k = motions.get(p.name)
        if k is not None and k.motion == p and k.name != j.name:
            return k
        p = p.parent
    return None


def _below(scene, j, motions: dict) -> list:
    """The names of the joints ``j`` hangs on: its carriers down to the standing model, and its leaders."""
    from . import loops
    joints = _app()[4]
    out, seen = [], {j.name}
    todo = [j]
    while todo:
        x = todo.pop(0)
        for y in (carrier(scene, x, motions), *joints.leaders(scene, x),
                  *loops.movers(scene, x)):               # (task 0857f: the ring's own joints before what it works out)
            if y is not None and y.name not in seen:
                seen.add(y.name)
                out.append(y.name)
                todo.append(y)
    return out


def _step_words(scene, b) -> str:
    animation = _app()[0]
    try:
        return b.name or animation.block_label(b, scene)
    except Exception:  # noqa: BLE001 – a step the label cannot read: its kind
        return b.name or b.kind.title()


def steps(scene) -> list:
    """The review steps in order – **from the base outwards** (B5, ``core.base_outwards``), then the lead motions
    (one that runs others after those), then every animation's motion steps in the film's order."""
    animation, build, clash, cylinders, joints, lead_motions, linkages, logic = _app()
    from . import loops
    from . import steps as step_kinds
    t0 = time.perf_counter()
    s = scene.fresing
    motions = _motions(scene)
    names = [j.name for j in s.joints]
    car, fol, below = {}, {}, {}
    for j in s.joints:
        k = carrier(scene, j, motions) if j.frame is not None else None
        car[j.name] = k.name if k is not None else ""
        fol[j.name] = j.follows or next((x.name for x in loops.movers(scene, j)), "")       # (task 0857f)
        below[j.name] = _below(scene, j, motions)
    arms: dict = {}
    loose_c, loose_m = [], []
    for c in s.cylinders:
        try:
            aj, _why = cylinders.arm_joint(scene, c)
        except Exception:  # noqa: BLE001 – a broken cylinder: listed on its own
            aj = None
        (arms.setdefault(aj.name, {"c": [], "m": []})["c"] if aj is not None else loose_c).append(c.name)
    for m in s.mechanisms:
        try:
            ij = linkages.input_joint(scene, m)
        except Exception:  # noqa: BLE001
            ij = None
        (arms.setdefault(ij.name, {"c": [], "m": []})["m"] if ij is not None else loose_m).append(m.name)
    owner = {}
    for jn, a in arms.items():
        for c in a["c"]:
            owner[("cylinder", c)] = jn
        for m in a["m"]:
            owner[("mechanism", m)] = jn
    out = []
    for kind, name, depth in C.base_outwards(names, car, fol, arms, loose_c, loose_m):
        if kind in ("joint", "coupling"):
            bl = below[name]
        else:
            jn = owner.get((kind, name), "")
            bl = ([jn] + below.get(jn, [])) if jn else []
        out.append({"kind": kind, "name": name, "depth": depth, "below": bl})
    lead_done: set = set()
    leads = [lm.name for lm in s.lead_motions]
    for _round in range(len(leads) + 1):
        for lm in s.lead_motions:
            if lm.name in lead_done:
                continue
            need = {r.child for r in lm.rows if lead_motions.is_child(r) and r.child in leads}
            if need <= lead_done or _round == len(leads):
                lead_done.add(lm.name)
                out.append({"kind": "lead", "name": lm.name, "depth": 0, "below": []})
    motion = set(step_kinds.ids(motion=True)) | {"LEAD"}      # a Lead motion step moves joints too
    for a in s.animations:
        for i, b in enumerate(a.blocks):
            if b.kind in motion:
                out.append({"kind": "step", "name": _step_words(scene, b), "depth": 0, "below": [], "anim": a.name,
                            "index": i, "step_kind": b.kind})
    for st in out:
        st["link"] = link_of(scene, st)
        st["words"] = f'{C.KIND_WORDS[st["kind"]]} "{st["name"]}"' + (f' in "{st["anim"]}"' if "anim" in st else "")
    TIMES["steps_ms"] = (time.perf_counter() - t0) * 1000.0
    return out


def find_step(scene, kind: str, name: str, anim: str = "", index: int | None = None, all_steps=None) -> dict:
    for st in all_steps if all_steps is not None else steps(scene):
        if kind == "step":
            if st["kind"] == "step" and st["anim"] == anim and (st["index"] == index if index is not None
                                                                 else st["name"] == name):
                return st
        elif st["kind"] == kind and st["name"] == name:
            return st
    if kind == "joint":
        return find_step(scene, "coupling", name, all_steps=all_steps)
    raise KeyError(f"no {kind} '{name}'")


# =====================================================================================================================
# the test move
# =====================================================================================================================

def _label(ob) -> str:
    return str(ob.get("fr_name") or ob.name)


def settle(scene) -> None:
    """Blender works the scene out; mechanisms, hoses and cables follow the joints (in a background run nothing asks
    them to – ``lead_motions.follow`` is what Go to pose and the lead slider use)."""
    lead_motions = _app()[5]
    bpy.context.view_layer.update()
    if len(scene.fresing.mechanisms) or len(scene.fresing.loops):
        try:
            lead_motions.follow(scene)
        except Exception:  # noqa: BLE001 – a mechanism that cannot follow says so in its own status
            pass
        bpy.context.view_layer.update()


_GEO: dict = {}
RING = ("ring",)                 # task 0857f: the closed rings' own row among a test move's mechanisms


def geo_of(scene) -> "Geo":
    """The kept ``Geo`` of the scene (made again when the scene's objects or the file changed)."""
    g = _GEO.get(scene.name)
    if g is None or not g.still_good(scene):
        g = Geo(scene)
        _GEO.clear()
        _GEO[scene.name] = g
    g.read_shown()
    return g


class Geo:
    """The parts the clash check compares, with their boxes, read in bulk; meshes read when a test needs them."""

    def __init__(self, scene):
        clash = _app()[2]
        self.scene = scene
        self.parts = clash.objects(scene)
        self.names = [o.name for o in self.parts]
        index = {ob.name: i for i, ob in enumerate(scene.objects)}
        self.sel = np.array([index[n] for n in self.names], dtype=np.int64)
        self.n_all = len(scene.objects)
        box: dict = {}
        lo = np.zeros((len(self.parts), 3))
        hi = np.zeros((len(self.parts), 3))
        for i, o in enumerate(self.parts):
            me = o.data
            b = box.get(me.name)
            if b is None:
                v = np.empty(len(me.vertices) * 3, dtype=np.float32)
                me.vertices.foreach_get("co", v)
                v = v.reshape(-1, 3)
                b = (v.min(axis=0), v.max(axis=0)) if len(v) else (np.zeros(3), np.zeros(3))
                box[me.name] = b
            lo[i], hi[i] = b
        self.lo, self.hi = lo, hi
        self.labels = {o.name: _label(o) for o in self.parts}
        self.read_shown()
        self._mesh: dict = {}
        self._buf = np.empty(self.n_all * 16, dtype=np.float64)
        self.key = (scene.name, self.n_all, len(self.parts), _LOADS[0], scene.get("fr_shapes", ""))

    def read_shown(self) -> None:
        """Which parts are shown now (a part hidden after a check is no longer looked at)."""
        self.shown = np.array([not o.hide_render for o in self.parts], dtype=bool)

    def still_good(self, scene) -> bool:
        return self.key == (scene.name, len(scene.objects), self.key[2], _LOADS[0], scene.get("fr_shapes", "")) and \
            len(_app()[2].objects(scene)) == len(self.parts)

    def mats(self) -> np.ndarray:
        """Every part's world matrix now, (P, 4, 4)."""
        self.scene.objects.foreach_get("matrix_world", self._buf)
        return self._buf.reshape(self.n_all, 4, 4)[self.sel].transpose(0, 2, 1).copy()

    def boxes(self, mats: np.ndarray, idx=None) -> tuple:
        """World boxes of the parts ``idx`` (all) under ``mats``: (lo, hi)."""
        lo, hi = (self.lo, self.hi) if idx is None else (self.lo[idx], self.hi[idx])
        m = mats if idx is None else mats[idx]
        if not len(lo):
            return np.zeros((0, 3)), np.zeros((0, 3))
        bits = np.array([[(k >> a) & 1 for a in range(3)] for k in range(8)], dtype=bool)      # (8, 3)
        corners = np.where(bits[None], hi[:, None, :], lo[:, None, :])                         # (P, 8, 3)
        w = np.einsum("pij,pkj->pki", m[:, :3, :3], corners) + m[:, None, :3, 3]
        return w.min(axis=1), w.max(axis=1)

    def mesh(self, i: int):
        clash = _app()[2]
        me = self.parts[i].data
        m = self._mesh.get(me.name)
        if m is None:
            m = clash._mesh_from(me)
            self._mesh[me.name] = m
        return m


def _asks(scene, j) -> list:
    """[(who asks, value, step or None)] – what the film and the lead motions ask of joint ``j``: Move joint steps'
    targets, a saved pose's value, lead rows' ends, a scissor lift step's height as the drive joint's value, where a
    cylinder step takes its arm, a program's travel."""
    animation, build, clash, cylinders, joints, lead_motions, linkages, logic = _app()
    s = scene.fresing
    out = []
    moves = _film(scene).moves
    for a in s.animations:
        mine = {m.index: m for m in moves.get(a.name, ()) if m.joint == j.name}
        for i, b in enumerate(a.blocks):
            if not b.enabled:
                continue
            who = f"the step '{_step_words(scene, b)}' of '{a.name}'"
            st = {"kind": "step", "name": _step_words(scene, b), "anim": a.name, "index": i}
            if b.kind == "JOINT" and b.joint == j.name:
                frm, to = animation._block_values(j, b)
                out.append((who, float(to), st))
                if not b.use_from:
                    out.append((who + " (its From)", float(frm), st))
            elif b.kind == "MECHANISM" and b.mechanism:
                m = linkages.find(scene, b.mechanism)
                if m is not None and linkages.is_valid(m) and linkages.has_height(m):
                    ij = linkages.input_joint(scene, m)
                    if ij is not None and ij.name == j.name:
                        v = _height_value(scene, m, b.to_height)
                        if v is not None:
                            out.append((who, v, st))
            elif b.kind == "GCODE" and i in mine:
                m = mine[i]
                out += [(f"the program of '{a.name}' (line {line})", v, st)
                        for v, line in zip((m.low, m.high), m.lines)]
            elif b.kind == "POSE" and i in mine and not joints.is_motor(j):    # as saved, before its limit cuts it
                out += [(who, float(v.value), st) for v in s.poses[b.pose].joints if v.joint == j.name][-1:]
            elif b.kind == "CYLINDER" and i in mine:
                out += [(who + " (its From)", mine[i].start, st), (who, mine[i].to, st)]
    for lm in s.lead_motions:
        for r in lm.rows:
            if not lead_motions.is_child(r) and r.joint == j.name:
                st = {"kind": "lead", "name": lm.name}
                out.append((f"the lead motion '{lm.name}'", float(r.v0), st))
                out.append((f"the lead motion '{lm.name}'", float(r.v1), st))
    return out


def _height_value(scene, m, height: float):
    """The drive joint's value for a platform height, WITHOUT the joint's limits (what the step asks; the limits are
    the question). None when the mechanism cannot reach it at all."""
    linkages = _app()[6]
    from ..core import linkages as K
    try:
        lk, h, sign = linkages.linkage_of(m)
        lo, hi = linkages.reach(lk, h)
        sol = linkages.solver(m).copy()
        margin = 1e-4
        return sign * sol.value_for(h, height, lo + margin, hi - margin)
    except (K.Unreachable, K.SetupError, RuntimeError, ValueError, TypeError, AttributeError):
        return None


def mechanism_way(scene, m) -> str:
    """'' or the sentence: the driving joint no longer agrees with the mechanism it drives (its axis was turned round
    or moved after the mechanism was made – the app's buttons refuse that, ``joints.flip`` / ``set_axis`` and an old
    file do not). The mechanism keeps solving for the way round it was set up with: its links no longer meet."""
    from mathutils import Vector

    joints, linkages = _app()[4], _app()[6]
    j = linkages.input_joint(scene, m)
    if j is None or not linkages.is_valid(m) or m.frame is None:
        return ""
    try:
        lk, _h, sign = linkages.linkage_of(m)
        fw = m.frame.matrix_world
        origin, direction, kind = linkages._input_axis_world(fw, lk, fw.to_3x3() @ Vector((0.0, 0.0, 1.0)))
        o, d = joints.axis_world(j)
    except Exception:  # noqa: BLE001 – a mechanism that cannot be read says so in its own check
        return ""
    if d.dot(direction) * sign < 0:
        return (f"The wrong way round: '{j.name}' {'turns' if j.kind == 'ROTATE' else 'slides'} the other way than its "
                f"mechanism '{m.name}' was set up for – its links no longer meet")
    if kind == "ROTATE":
        off = (origin - o) - d * (origin - o).dot(d)
        if off.length > 1e-4:
            return (f"The pivot of '{j.name}' was moved {round(off.length * 1000, 1):g} mm away from the pin of its "
                    f"mechanism '{m.name}' – its links no longer meet")
    return ""


def _made_crane(scene, j) -> bool:
    """A joint of a crane the app made (task 0831b): its 0 is one end of its track or arm, no place a CAD file drew – what
    lies between there and where the film uses it, nobody asked for."""
    from . import workshop_crane
    ob = next(iter(_app()[4].moved_objects(scene, j)), None)
    while ob is not None and not workshop_crane.is_crane(ob):
        ob = ob.parent
    return ob is not None


def asked_range(scene, j, asks: list | None = None, drawn: bool = True) -> tuple:
    """(lowest, highest) value the film and the lead motions ask of joint ``j`` – with where it stands now and its CAD
    place (0; ``drawn`` False: not a made crane's). A remark inside this range is a problem; one only beyond it is something
    to look at."""
    joints = _app()[4]
    asks = asks if asks is not None else _asks(scene, j)
    vals = [v for _w, v, _t in asks] + [float(joints.get_value(j))]
    if drawn or not asks or not _made_crane(scene, j):
        vals.append(0.0)
    if j.use_limits and not joints.is_motor(j):
        a, b = joints.limits(j)
        vals = [min(max(v, a), b) for v in vals]
    return min(vals), max(vals)


def sweep_values(scene, j, asks: list | None = None) -> tuple:
    """(reference value, [values looked at], words): the joint's limits when it has them, else what the film and the
    lead motions ask of it, else a small move; the ends of what the film asks are looked at too."""
    joints = _app()[4]
    asks = asks if asks is not None else _asks(scene, j)
    now = float(joints.get_value(j))
    if j.use_limits and not joints.is_motor(j):
        lo, hi = joints.limits(j)
        said = "its limits"
        from . import platforms                        # task 0857e: a platform's cylinders all go along, as far as their
        reach = platforms.reach_now(scene, j)          # strokes let them from where it stands now
        if reach is not None:
            lo, hi = max(lo, reach[0]), min(hi, reach[1])
            said = "how far its cylinders reach"
        from . import swashplate                       # task 0857g: as far as every link and cylinder reaches from here
        reach = swashplate.reach_now(scene, j)
        if reach is not None:
            lo, hi = max(lo, reach[0]), min(hi, reach[1])
            said = "how far its links and cylinders reach"
    elif joints.is_motor(j) and j.kind == "ROTATE" and not asks:
        lo, hi = now, now + 2 * math.pi                # a motor turns without end: one whole turn
        said = "one full turn"
    else:
        vals = [v for _w, v, _t in asks] + [0.0, now]
        lo, hi = min(vals), max(vals)
        said = "what the film asks of it"
        if hi - lo < 1e-6:
            lo, hi = (0.0, math.radians(30)) if j.kind == "ROTATE" else (0.0, 0.1 * max(0.1, joints._model_size(scene)))
            said = "a small move (it has no limits and nothing asks for it)"
        if j.kind == "ROTATE" and hi - lo > 2 * math.pi:
            hi = lo + 2 * math.pi
            said = "one full turn"
    n = MOMENTS if not (j.kind == "ROTATE" and hi - lo >= 2 * math.pi - 1e-6) else 8
    vals = [lo + (hi - lo) * i / (n - 1) for i in range(n)]
    rng = asked_range(scene, j, asks)
    extra = [v for _w, _way, _st, _sg, ends in _promises(scene, j) if ends for v in ends]
    for v in (*rng, 0.0, *extra):      # the film's ends, the CAD pose (its overlaps are the model's own), the values a
        if lo - 1e-9 <= v <= hi + 1e-9 and min(abs(v - x) for x in vals) > 1e-6:   # step that promises a way moves
            vals.append(v)
    return now, sorted(vals), said


def _state_sig(scene, jname: str) -> tuple:
    """What else a test move depends on: the other free joints' values and the cylinders' sizes."""
    from . import loops
    joints = _app()[4]
    return tuple((x.name, round(float(joints.get_value(x)), 6)) for x in scene.fresing.joints
                 if not x.follows and x.name != jname) + \
        tuple((x.name, x.follows, x.frame.parent.name if x.frame is not None and x.frame.parent else "",
               len(x.members), loops.mark(x), *([repr(joints.more_of(x))] if joints.more_of(x) else []))
              for x in scene.fresing.joints) + \
        tuple((t.name, t.rod, tuple(t.point)) for t in scene.fresing.loops) + \
        tuple((c.name, round(c.full_stroke, 6), round(c.closed_length, 6)) for c in scene.fresing.cylinders)


def sweep(scene, jname: str, geo: Geo | None = None, fresh: bool = False, asks: list | None = None) -> dict:
    """The test move of joint ``jname`` (see the module's text). Nothing is recorded – a pose belongs to nobody. The
    pose is put back in every case (also when a step of it fails)."""
    animation, build, clash, cylinders, joints, lead_motions, linkages, logic = _app()
    j = scene.fresing.joints.get(jname)
    asks = asks if asks is not None else _asks(scene, j)
    ref_v, vals, said = sweep_values(scene, j, asks)
    t0 = time.perf_counter()
    with logic.awake(scene):
        if geo is None or not geo.still_good(scene):
            geo = geo_of(scene)
        else:
            geo.read_shown()
        settle(scene)
        m_ref = geo.mats()
    # what the kept test move stands for: the motion, its values, the other joints, every part's place and whether it
    # is shown (a part moved or hidden by hand after a check is seen by the next one)
    places = hash(np.round(m_ref, 6).tobytes()) ^ hash(geo.shown.tobytes())
    sig = (print_now(scene, {"kind": "joint", "name": jname})["print"], tuple(round(v, 7) for v in vals),
           round(ref_v, 7), len(scene.objects), _state_sig(scene, jname), bpy.data.filepath, _LOADS[0], places,
           scene.get("fr_shapes", ""))
    hit = _SWEEPS.get((scene.name, jname))
    if hit is not None and hit["sig"] == sig and not fresh:
        return hit
    before = {x.name: float(joints.get_value(x)) for x in scene.fresing.joints if not x.follows}
    # (task 0857f: also what a closed ring works out – put back with the rest, the ring stands as it stood)
    with logic.awake(scene):
        mats, strokes, status = [], [], []
        try:
            for v in vals:
                joints.set_value(scene.fresing.joints.get(jname), v, use_limits=False)
                settle(scene)
                mats.append(geo.mats())
                strokes.append({c.name: float(cylinders.length_now(c) - c.closed_length)
                                for c in scene.fresing.cylinders if cylinders.is_valid(c)})
                status.append({m.name: m.status for m in scene.fresing.mechanisms})
                if len(scene.fresing.loops) and scene.fresing.loops_note:         # task 0857f
                    status[-1][RING] = scene.fresing.loops_note
        finally:
            for name, v in before.items():
                x = scene.fresing.joints.get(name)
                if x is not None and abs(joints.get_value(x) - v) > 0:
                    joints.set_value(x, v, use_limits=False)
            settle(scene)
    mats = np.array(mats) if mats else np.zeros((0, len(geo.names), 4, 4))
    moved = (np.abs(mats - m_ref[None]).max(axis=(0, 2, 3)) > joints.MOVE_EPS) if len(vals) and len(geo.names) \
        else np.zeros(len(geo.names), dtype=bool)
    j = scene.fresing.joints.get(jname)                  # (settling may have changed the joint list)
    out = {"sig": sig, "joint": jname, "kind": j.kind, "ref": ref_v, "values": vals, "said": said, "geo": geo,
           "m_ref": m_ref, "mats": mats, "moved": moved, "strokes": strokes, "status": status,
           "read_ms": (time.perf_counter() - t0) * 1000.0}
    _measure_way(scene, j, out)
    _SWEEPS[(scene.name, jname)] = out
    return out


def _centre(geo: Geo, mats: np.ndarray, idx: np.ndarray) -> np.ndarray:
    lo, hi = geo.boxes(mats, idx)
    return ((lo + hi) / 2.0).mean(axis=0)


def _seat(scene, j, sw: dict) -> np.ndarray:
    joints = _app()[4]
    car = carrier(scene, j)
    if car is not None:
        return np.array(joints.axis_world(car)[0])
    still = np.flatnonzero(~sw["moved"])
    return _centre(sw["geo"], sw["m_ref"], still) if len(still) else np.zeros(3)


def _done_between(scene, j, sw: dict, a: float, b: float):
    """What the move from value ``a`` to ``b`` does (``core.way_done``), read from the test move's moments at those
    values; None when the test move has no moment there (beyond the limits: the limits check says so)."""
    vals = sw["values"]
    idx = np.flatnonzero(sw["moved"])
    if not len(idx) or not vals or abs(b - a) < 1e-9:
        return None
    ka = min(range(len(vals)), key=lambda k: abs(vals[k] - a))
    kb = min(range(len(vals)), key=lambda k: abs(vals[k] - b))
    if abs(vals[ka] - a) > 1e-6 or abs(vals[kb] - b) > 1e-6:
        return None
    c0 = _centre(sw["geo"], sw["mats"][ka], idx)
    c1 = _centre(sw["geo"], sw["mats"][kb], idx)
    seat = _seat(scene, j, sw)
    return C.way_done(c1 - c0, float(np.linalg.norm(c1 - seat) - np.linalg.norm(c0 - seat)))


def _measure_way(scene, j, sw: dict) -> None:
    """What "+" does, measured on the test move: how far the moved parts' middle goes, and whether it gets further
    from what the joint sits on."""
    joints = _app()[4]
    idx = np.flatnonzero(sw["moved"])
    sw["done"] = C.way_done((0.0, 0.0, 0.0), 0.0)
    sw["plus_words"] = "+ moves nothing that can be measured"
    vals = sw["values"]
    if not len(idx) or len(vals) < 2:
        return
    k_lo = int(np.argmin(vals))
    higher = [k for k in range(len(vals)) if vals[k] > vals[k_lo] + 1e-9]
    if not higher:
        return
    k_near = min(higher, key=lambda k: vals[k])     # a small step: a turn's direction is clear for a small angle
    c0 = _centre(sw["geo"], sw["mats"][k_lo], idx)
    c1 = _centre(sw["geo"], sw["mats"][k_near], idx)
    car = carrier(scene, j)
    if car is not None:
        seat = np.array(joints.axis_world(car)[0])
    else:
        still = np.flatnonzero(~sw["moved"])
        seat = _centre(sw["geo"], sw["m_ref"], still) if len(still) else np.zeros(3)
    d = c1 - c0
    away = float(np.linalg.norm(c1 - seat) - np.linalg.norm(c0 - seat))
    sw["done"] = C.way_done(d, away)
    sw["plus_words"] = C.plus_words(j.kind, d, away)


# =====================================================================================================================
# the checks that need the test move
# =====================================================================================================================

def _box_gap(lo_a, hi_a, lo_b, hi_b) -> np.ndarray:
    """Gap between boxes a (N, 3) and one box b (3,), 0 when they meet: (N,)."""
    g = np.maximum(0.0, np.maximum(lo_a - hi_b, lo_b - hi_a))
    return np.linalg.norm(g, axis=1)


def _near_any(lo_a, hi_a, lo_b, hi_b, reach: float) -> np.ndarray:
    """(len a,) – which boxes of a lie within ``reach`` of any box of b (in blocks: never a full a x b table)."""
    out = np.zeros(len(lo_a), dtype=bool)
    if not len(lo_a) or not len(lo_b):
        return out
    step = max(1, 2_000_000 // len(lo_b))
    for s in range(0, len(lo_a), step):
        e = min(len(lo_a), s + step)
        ok = np.all((lo_a[s:e, None, :] <= hi_b[None] + reach) & (lo_b[None] <= hi_a[s:e, None, :] + reach), axis=2)
        out[s:e] = ok.any(axis=1)
    return out


def _gaps(geo: Geo, mats: np.ndarray, moved: np.ndarray, cands: np.ndarray) -> dict:
    """{part index: nearest distance (m) from the part to the moved parts}, 0593's way: up to 400 points of the part
    against the moved parts' surfaces (only the moved parts whose boxes are near it are put in the tree)."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    if not len(cands) or not len(moved):
        return {}
    mlo, mhi = geo.boxes(mats, moved)
    clo, chi = geo.boxes(mats, cands)
    reach = max(C.NEAR * 4.0, 1.0)
    use = moved[_near_any(mlo, mhi, clo, chi, reach)]
    if not len(use):
        return {int(c): math.inf for c in cands}
    verts, polys, n = [], [], 0
    for i in use:
        m = geo.mesh(int(i))
        if not len(m.t):
            continue
        w = m.v @ mats[i][:3, :3].T + mats[i][:3, 3]
        verts += w.tolist()
        polys += (m.t.astype(np.int64) + n).tolist()
        n += len(w)
    if not polys:
        return {int(c): math.inf for c in cands}
    tree = BVHTree.FromPolygons(verts, polys)
    out = {}
    for c in cands:
        v = geo.mesh(int(c)).v
        if len(v) > GAP_POINTS:
            v = v[::max(1, len(v) // GAP_POINTS)]
        w = v @ mats[c][:3, :3].T + mats[c][:3, 3]
        best = math.inf
        for p in w:
            hit = tree.find_nearest(Vector(p))
            if hit[3] is not None and hit[3] < best:
                best = hit[3]
        out[int(c)] = best
    return out


def owned(scene, geo: Geo) -> np.ndarray:
    """(P,) – the parts some motion of the project moves (a joint, a cylinder, a mechanism) or that the app draws as
    it moves (hoses, cables, chains, tracks: a Geometry Nodes modifier of the app's): such a part is never "left
    behind" by another motion. Worked out again for every test move (a joint made again changes it)."""
    cylinders, joints, linkages = _app()[3], _app()[4], _app()[6]
    from . import tree_maps
    maps = tree_maps.Maps()
    names: set = set()

    def under(obs):
        for ob in obs:
            if ob is None:
                continue
            names.add(ob.name)
            names.update(x.name for x in maps.children_recursive(ob))
    for j in scene.fresing.joints:
        under(joints.moved_objects(scene, j))
    for c in scene.fresing.cylinders:
        under(cylinders.members(c) if cylinders.is_valid(c) else ())
    for m in scene.fresing.mechanisms:
        under(linkages.all_link_objs(m))
    for i, ob in enumerate(geo.parts):
        if any(md.type == "NODES" and md.name.startswith("FR ") for md in ob.modifiers):
            names.add(ob.name)
    return np.array([n in names for n in geo.names], dtype=bool)


def sits_on_nothing(scene, j, sw: dict) -> list:
    """Another joint's parts rest on what ``j`` moves, but that joint sits on nothing (the app's own "Sits on" hint,
    ``joints.rest_hints``): its parts stay where they were when ``j`` moves."""
    joints = _app()[4]
    try:
        hints = joints.rest_hints(scene, j)
    except (RuntimeError, ReferenceError, ValueError):
        return []
    moved = {n for n, m in zip(sw["geo"].names, sw["moved"]) if m}
    mine = {o.name for o in joints.moved_objects(scene, j)}
    out = []
    for h in hints:
        if h.get("sitter") == j.name or h.get("onto") not in mine | moved:
            continue
        k = scene.fresing.joints.get(h["sitter"])
        theirs = {o.name for o in _parts_of(scene, k)} & set(sw["geo"].names) if k is not None else set()
        if k is None or (theirs and theirs <= moved):
            continue                     # it moves along all the same (it follows, or rides another way)
        onto = scene.objects.get(h["onto"])
        out.append(C.check("left_behind", C.LOOK,       # the app's own hint is a touch of boxes: to look at
                           f"Left behind: '{h['sitter']}' rests on {_label(onto) if onto else h['onto']}, which '{j.name}' "
                           f"moves, but it sits on nothing – it stays where it was when '{j.name}' moves. Sits on, in "
                           "Joints, puts it on", (), {"sitter": h["sitter"], "onto": h["onto"]}))
    return out


def _own_model(scene, j, geo: Geo, moved: np.ndarray) -> np.ndarray:
    """The ``moved`` parts that belong to the joint's own model(s) (task 0807b): a load of another model hanging on the
    hook was never drawn beside the crane – with only the slew back at 0 it swings through the driver's cab."""
    def top(ob):
        while ob.parent is not None:
            ob = ob.parent
        return ob.name
    roots = {top(o) for o in _app()[4].moved_objects(scene, j)}
    return np.array([i for i in moved if top(geo.parts[int(i)]) in roots], dtype=np.int64)


def check_left_behind(scene, j, sw: dict, asks: list | None = None) -> dict:
    """0593's rule on the test move: a part that stands (no motion moves it, the app does not draw it) within 150 mm
    of the moved parts in the pose the film starts from (the reference) that is more than 3 x + 100 mm away at the far
    end of what the film asks stayed behind (a problem); only at the far end of the limits: to look at."""
    t0 = time.perf_counter()
    geo, moved = sw["geo"], np.flatnonzero(sw["moved"])
    if not len(moved):
        return C.fine("left_behind", "Nothing moves, so nothing can stay behind")
    vals = sw["values"]
    rng = asked_range(scene, j, asks)
    span = max(vals) - min(vals)
    ins = [k for k, v in enumerate(vals) if C.inside(v, rng, span)]
    if sw.get("owned") is None:
        sw["owned"] = owned(scene, geo)
    still = np.flatnonzero(~sw["moved"] & ~sw["owned"] & geo.shown)
    name = geo.names
    out = C.fine("left_behind", "Nothing that was close stays behind")
    # two poses say what belongs together: the one it stands in (0593's rule: within 150 mm), and as drawn in CAD
    # (value 0) where a part TOUCHES the moved parts (a slider left at its far end must not hide a wheel left behind;
    # in CAD many parts are packed close – a tyre beside a folded outrigger – so there only touching counts)
    cad = next((k for k, v in enumerate(vals) if abs(v) < 1e-9), None)
    bases = [(sw["m_ref"], C.NEAR, moved)]
    if cad is not None and abs(vals[cad] - sw["ref"]) > 1e-9:
        bases.append((sw["mats"][cad], TOUCH, _own_model(scene, j, geo, moved)))
    for base, near_d, by in bases:                  # by: the moved parts that count as neighbours in that pose
        if not len(by):
            continue
        # the far moment = where the moved parts are furthest from that pose (a full turn ends where it started)
        shift = [float(np.abs(sw["mats"][k][moved, :3, 3] - base[moved, :3, 3]).max()) for k in range(len(vals))]
        far = max(ins or [0], key=lambda k: shift[k])
        far_all = int(np.argmax(shift))
        mlo, mhi = geo.boxes(base, by)
        slo, shi = geo.boxes(base, still) if len(still) else (np.zeros((0, 3)), np.zeros((0, 3)))
        near = still[_near_any(slo, shi, mlo, mhi, near_d)] if len(still) else still
        g0 = _gaps(geo, base, by, near)
        close = np.array([c for c in near if g0.get(int(c), math.inf) < near_d], dtype=np.int64)
        for k in ([far] if ins else []) + ([far_all] if far_all != far or not ins else []):
            if not len(close):
                break
            g1 = _gaps(geo, sw["mats"][k], moved, close)
            out = C.left_behind(j.name, {name[c]: g0[int(c)] for c in close}, {name[c]: g1[int(c)] for c in close},
                                geo.labels, at=C.show(j.kind, vals[k]))
            if out["level"] != C.FINE:
                if k != far or not ins:
                    out = C.beyond(out, j.kind, rng)
                break
        if out["level"] != C.FINE:
            break
    out["numbers"]["ms"] = round((time.perf_counter() - t0) * 1000.0, 1)
    return out


def _bodies(sw: dict, idx: np.ndarray) -> np.ndarray:
    """For the moved parts ``idx``: a number per part, the same for parts that move as one rigid body over the test
    move (their place relative to each other never changes)."""
    if not len(idx):
        return np.zeros(0, dtype=np.int64)
    ref = sw["m_ref"][idx]
    inv = np.linalg.inv(ref)
    delta = np.einsum("kpij,pjl->kpil", sw["mats"][:, idx], inv)     # each moment's world move of each part
    keyed = np.round(delta[:, :, :3, :].transpose(1, 0, 2, 3).reshape(len(idx), -1), 4)
    _u, inverse = np.unique(keyed, axis=0, return_inverse=True)
    return inverse.reshape(-1)


def clash_pairs_on_the_way(scene, j, sw: dict, depth: float = C.CLASH_DEPTH, budget: int = PAIR_BUDGET) -> tuple:
    """([(part a, part b, value, depth, depth at the start)], pair tests made, cut short?) – the clash check's own pair
    test (``core.clash_pairs.narrow``) on this motion's parts only: against what does not move with them, and moved
    bodies against each other (v2), at the test move's moments. The start depth (a pin in its bore) is taken at the
    reference pose. A tool in its workpiece is left out (and counted)."""
    from ..core import clash_pairs
    clash = _app()[2]
    geo = sw["geo"]
    moved = np.flatnonzero(sw["moved"] & geo.shown)
    still = np.flatnonzero(~sw["moved"] & geo.shown)
    rows, tests, cut = [], 0, False
    sw["cutting_left_out"] = 0
    if not len(moved):
        return rows, tests, cut
    names = geo.names
    try:
        wps, tools = clash.workpieces(scene), set(clash.tools_of(scene))
    except Exception:  # noqa: BLE001 – no milling set up
        wps, tools = set(), set()
    body = dict(zip(moved.tolist(), _bodies(sw, moved).tolist()))
    todo = []
    for k in range(len(sw["values"])):
        mats = sw["mats"][k]
        mlo, mhi = geo.boxes(mats, moved)
        slo, shi = geo.boxes(mats, still) if len(still) else (np.zeros((0, 3)), np.zeros((0, 3)))
        for a in range(len(moved)):
            cand = []
            if len(still):
                over = np.all((slo <= mhi[a] + 1e-6) & (shi >= mlo[a] - 1e-6), axis=1)
                cand += [(int(still[b]), slo[b], shi[b]) for b in np.flatnonzero(over)]
            over = np.all((mlo[a + 1:] <= mhi[a] + 1e-6) & (mhi[a + 1:] >= mlo[a] - 1e-6), axis=1)
            cand += [(int(moved[a + 1 + b]), mlo[a + 1 + b], mhi[a + 1 + b]) for b in np.flatnonzero(over)
                     if body[int(moved[a + 1 + b])] != body[int(moved[a])]]
            for b, blo, bhi in cand:
                na, nb = names[moved[a]], names[b]
                if (na in tools and nb in wps) or (nb in tools and na in wps):
                    sw["cutting_left_out"] += 1
                    continue
                lo = np.maximum(blo, mlo[a])
                hi = np.minimum(bhi, mhi[a])
                todo.append((-float(np.prod(np.maximum(hi - lo, 1e-6))), k, int(moved[a]), b))
    todo.sort()
    start: dict = {}
    cad = next((k for k, v in enumerate(sw["values"]) if abs(v) < 1e-9), None)
    for _vol, k, a, b in todo:
        if tests >= budget:
            cut = True
            break
        ma, mb = geo.mesh(a), geo.mesh(b)
        rel = np.linalg.inv(sw["mats"][k][a]) @ sw["mats"][k][b]
        tests += 1
        d, _gap = clash_pairs.narrow(ma, mb, rel)
        if d <= depth:
            continue
        if (a, b) not in start:          # as deep as in the pose it starts from, or as drawn in CAD: the model's own
            d0 = 0.0
            for m0 in [sw["m_ref"]] + ([sw["mats"][cad]] if cad is not None else []):
                tests += 1
                d0 = max(d0, clash_pairs.narrow(ma, mb, np.linalg.inv(m0[a]) @ m0[b], fine=True)[0])
            start[(a, b)] = d0
        rows.append((names[a], names[b], sw["values"][k], float(d), float(start[(a, b)])))
    return rows, tests, cut


def elsewhere_in_the_film(scene, j, value: float | None = None) -> str:
    """'' when a step of the film takes ``j`` (to ``value``, when given) while every other joint stands where it stands
    now (the test move's pose is one the film reaches), or no step does; else words for what is different then:
    "'Travel' at 10500 mm", "'Trolley' moving too" (a pose or a lead motion moves several at once)."""
    joints = _app()[4]
    from . import loops
    s = scene.fresing
    now = {x.name: float(joints.get_value(x)) for x in s.joints if not x.follows and not loops.is_worked(x)
           and x.name != j.name and not joints.is_motor(x)}             # (a motor that turned stands as well as before)
    first = ""
    for moves in _film(scene).moves.values():
        for m in moves:
            if m.joint != j.name or value is not None and not m.covers(value):
                continue
            too = [o for o in moves if o.joint in now and o.joint != j.name and o.t0 < m.t1 and o.t1 > m.t0
                   and o.high - o.low > 1e-6]
            running = {o.joint for o in too}
            off = [(n, m.before[n]) for n in now if n not in running and n in m.before
                   and abs(m.before[n] - now[n]) > 1e-4]
            if not off and not too:
                return ""
            if not first:
                first = f"'{off[0][0]}' at {C.show(s.joints[off[0][0]].kind, off[0][1])}" if off \
                    else f"'{too[0].joint}' moving too"
    return first


def _film_print(scene, j) -> list:
    """What ``check_clash`` reads of the film: ``j``'s moves with the others' places and moves beside them."""
    return [(m.low, m.high, sorted(m.before.items()),
             [o.joint for o in moves if o.t0 < m.t1 and o.t1 > m.t0 and o.high - o.low > 1e-6])
            for moves in _film(scene).moves.values() for m in moves if m.joint == j.name]


def check_clash(scene, j, sw: dict, asks: list | None = None) -> dict:
    t0 = time.perf_counter()
    clash = _app()[2]
    try:
        depth = float(clash.settings(scene).depth)
    except Exception:  # noqa: BLE001
        depth = C.CLASH_DEPTH
    rows, tests, cut = clash_pairs_on_the_way(scene, j, sw, depth)
    rng = asked_range(scene, j, asks, drawn=False)
    span = max(sw["values"]) - min(sw["values"]) if sw["values"] else 0.0
    inner = [r for r in rows if C.inside(r[2], rng, span)]
    out = C.clash_on_the_way(j.name, j.kind, inner, len(sw["values"]), sw["geo"].labels, depth)
    if out["level"] == C.FINE and len(inner) < len(rows):
        full = C.clash_on_the_way(j.name, j.kind, rows, len(sw["values"]), sw["geo"].labels, depth)
        if full["level"] != C.FINE:
            out = C.beyond(full, j.kind, rng)
    elif out["level"] != C.FINE:
        places: dict = {r[2]: "" for r in inner}                       # the values looked at -> the film's words there
        for v in places:
            places[v] = elsewhere_in_the_film(scene, j, v)
        sure = [r for r in inner if not places[r[2]]]
        surely = C.clash_on_the_way(j.name, j.kind, sure, len(sw["values"]), sw["geo"].labels, depth)
        other = "" if surely["level"] != C.FINE else \
            next((places[a[2]] for a in C.clash_rows(inner, depth) if places[a[2]]), "")
        out = surely if surely["level"] != C.FINE else out
        if other:
            out = dict(out, level=C.LOOK, numbers=dict(out["numbers"], others=other))
            out["says"] += (f" – with the other joints as they stand now; the film moves '{j.name}' with "
                            f"{other} – look at it in the film")
    if sw.get("cutting_left_out"):
        out["numbers"]["cutting_left_out"] = sw["cutting_left_out"]
    out["numbers"].update({"pair_tests": tests, "cut_short": cut, "ms": round((time.perf_counter() - t0) * 1000.0, 1),
                           "moved_parts": int(sw["moved"].sum())})
    if cut and out["level"] == C.FINE:
        out["level"] = C.LOOK
        out["says"] = (f"Not all of the way was looked at ({tests} pair tests): run Check for clashes on an animation "
                       "of this motion")
    return out


def check_rod(scene, c, sw: dict | None, jname: str = "", asks: list | None = None) -> dict:
    """The rod over the arm joint's test move (``sw``), or where it stands now when nothing moves it."""
    cylinders = _app()[3]
    if sw is None:
        try:
            now = float(cylinders.stroke_now(scene, c))
        except Exception:  # noqa: BLE001 – a broken cylinder: nothing to measure
            return C.fine("rod_stroke", f"'{c.name}': no motion to check")
        return C.ball_rod(c.name, [(0.0, now)]) if c.one_part else C.rod_stroke(c.name, c.full_stroke, [(0.0, now)])
    pts = [(v, st[c.name]) for v, st in zip(sw["values"], sw["strokes"]) if c.name in st]
    j = scene.fresing.joints.get(jname)
    rng = asked_range(scene, j, asks) if j is not None else (-math.inf, math.inf)
    span = max(sw["values"]) - min(sw["values"]) if sw["values"] else 0.0

    def judge(p):
        return (C.ball_rod(c.name, p, jname, sw["kind"]) if c.one_part            # task 0857a: no stroke, one length
                else C.rod_stroke(c.name, c.full_stroke, p, jname, sw["kind"]))
    out = judge([p for p in pts if C.inside(p[0], rng, span)])
    if out["level"] == C.FINE:
        full = judge(pts)
        if full["level"] != C.FINE:
            out = C.beyond(full, sw["kind"], rng)
    return out


def _status_checks(scene, j, sw: dict, only: str = "", asks: list | None = None) -> list:
    """A mechanism that stops short somewhere on its driving joint's way – a problem inside what the film asks,
    something to look at when only the limits allow it."""
    rng = asked_range(scene, j, asks)
    span = max(sw["values"]) - min(sw["values"]) if sw["values"] else 0.0
    seen, out = set(), []
    for v, st in zip(sw["values"], sw["status"]):
        for m, s in st.items():
            if not s or (only and m != only) or m in seen:
                continue
            seen.add(m)
            c = C.check("limits", C.PROBLEM, f"The closed ring does not follow '{j.name}' all the way: at "
                                             f"{C.show(j.kind, v)} {s}") if m == RING else \
                C.check("limits", C.PROBLEM, f"The mechanism '{m}' cannot follow '{j.name}' all the way: at "
                                             f"{C.show(j.kind, v)} {s}")
            out.append(c if C.inside(v, rng, span) else C.beyond(c, j.kind, rng))
    return out


# =====================================================================================================================
# the checks from the settings
# =====================================================================================================================

class Film(dict):
    """{animation name: [(joint, who, t0, t1, step)]} – when each switched-on step moves which joint; ``moves`` = {name:
    [``film_walk.Move``]}, the same with where it finds and leaves the joint."""

    def __init__(self):
        super().__init__()
        self.moves: dict = {}


def _step_windows(scene) -> Film:
    """Every animation walked as Build does (``film_walk.walk``)."""
    from . import film_walk
    out = Film()
    for a in scene.fresing.animations:
        moves = out.moves[a.name] = film_walk.walk(scene, a)
        rows = out[a.name] = []
        for m in moves:
            words = _step_words(scene, a.blocks[m.index])
            rows.append((m.joint, f"'{words}' (step {m.index + 1})", m.t0, m.t1,
                         {"kind": "step", "name": words, "anim": a.name, "index": m.index}))
    return out


def _film(scene) -> Film:
    """The film the motion being checked was given (``checks``), else walked now."""
    return _HELD[-1] if _HELD else _step_windows(scene)


def _against_for_joint(scene, j, windows: dict) -> list:
    out = []
    for aname, rows in windows.items():
        mine = [(jn, who, t0, t1) for jn, who, t0, t1, _st in rows if jn == j.name]
        out += C.against_steps(mine, where=f" (animation '{aname}')")
    return out


def _promises(scene, j) -> list:
    """Who says where "+" of joint ``j`` should go: its role on a crane, its own name, a Move joint step's label, a
    one-row lead motion's name – each with the sign of its move and, for a step or a lead row, the two values it moves
    between (its way is measured there: a boom over the top lifts at first and lowers later)."""
    lead_motions = _app()[5]
    out = []
    role = getattr(j, "role", "NONE")
    if role in C.ROLE_WAYS:
        out.append((f"the crane's {role} joint '{j.name}'", C.ROLE_WAYS[role], None, 1, None))
    moves = _film(scene).moves
    radial = role in C.OUT_ROLES            # "out" / "in" in words is clear only where out = away from the base

    def heard(text):
        w = C.way_in_words(text)
        return w if w in (C.UP, C.DOWN) or radial else ""
    way = heard(j.name)
    if way:
        out.append((C.BY_NAME, way, None, 1, None))
    for a in scene.fresing.animations:
        for m in moves.get(a.name, ()):
            b = a.blocks[m.index]
            if m.kind != "JOINT" or m.joint != j.name:
                continue
            way = heard(b.name)
            if way and abs(m.to - m.start) > 1e-9:            # from where the film has brought the joint
                st = {"kind": "step", "name": _step_words(scene, b), "anim": a.name, "index": m.index}
                out.append((f"the step '{b.name}' of '{a.name}'", way, st, 1 if m.to > m.start else -1,
                            (m.start, m.to)))
    for lm in scene.fresing.lead_motions:
        rows = [r for r in lm.rows if not lead_motions.is_child(r)]
        if len(lm.rows) == 1 and len(rows) == 1 and rows[0].joint == j.name:
            way = heard(lm.name)
            if way and abs(rows[0].v1 - rows[0].v0) > 1e-9:
                out.append((f"the lead motion '{lm.name}'", way, {"kind": "lead", "name": lm.name},
                            1 if rows[0].v1 > rows[0].v0 else -1, (float(rows[0].v0), float(rows[0].v1))))
    return out


def _thing(scene, st):
    return link_of(scene, st) if st else None


def _parts_of(scene, j) -> list:
    """The mesh parts joint ``j`` moves by its parenting (members, what is under them, what rides on it) – one map of
    the file (never ``children_recursive`` per part)."""
    joints = _app()[4]
    from . import tree_maps
    maps = tree_maps.Maps()
    out, seen = [], set()
    for ob in joints.moved_objects(scene, j):
        for x in [ob, *maps.children_recursive(ob)]:
            if x.type == "MESH" and x.get("fr_uid") and x.name not in seen:
                seen.add(x.name)
                out.append(x)
    return out


def checks(scene, step: dict, deep: bool = True, geo: Geo | None = None, merge: bool = True,
           windows: Film | None = None) -> list:
    """The checks of one review step, in words. ``deep`` = also the ones that need the test move (left behind,
    clashes on the way, the way round, the rod); without it only what the settings say. ``merge`` = several remarks of
    one kind become one line. ``windows`` = the film walked once for a whole list (``_step_windows``)."""
    _HELD.append(windows if windows is not None else _step_windows(scene))
    try:
        return _checks(scene, step, deep, geo, merge, _HELD[-1])
    finally:
        _HELD.pop()


def _checks(scene, step, deep, geo, merge, windows) -> list:
    animation, build, clash, cylinders, joints, lead_motions, linkages, logic = _app()
    t0 = time.perf_counter()
    r = ref(scene, step)
    k = step["kind"]
    out: list = []
    if r is None:
        return [C.check("nothing_moves", C.LOOK, f"The {step.get('words', step['name'])} is no longer in the project")]
    if k in ("joint", "coupling"):
        out += _joint_checks(scene, r, deep, geo, windows)
    elif k == "cylinder":
        out += _cylinder_checks(scene, r, deep, geo)
    elif k == "mechanism":
        out += _mechanism_checks(scene, r, deep, geo)
    elif k == "lead":
        out += _lead_checks(scene, r)
    elif k == "step":
        out += _step_checks(scene, step, r, windows)
    if merge:
        out = C.merged(out)
    TIMES["checks_ms"] = (time.perf_counter() - t0) * 1000.0
    return out


def _joint_checks(scene, j, deep, geo, windows) -> list:
    animation, build, clash, cylinders, joints, lead_motions, linkages, logic = _app()
    from . import loops
    out = []
    lo, hi = (j.rot_min, j.rot_max) if j.kind == "ROTATE" else (j.slide_min, j.slide_max)
    motor = joints.is_motor(j)
    from . import lifting_hook_choice
    if lifting_hook_choice.stands(scene, j.name):              # task 0833e: a loader crane's fixed hook hangs there
        return out + [C.fine("limits", "Stands still: the crane's fixed hook is in use, no rope runs")]
    lim = [] if motor else C.limits_settings(j.name, j.kind, j.use_limits, lo, hi,
                                             float(joints.get_value(j)) if not j.follows else None)
    asks = _asks(scene, j)
    if loops.is_worked(j):                                # task 0857f: a closed ring sets it
        out += [C.check("against", C.PROBLEM, f"{C.capital(w)} moves '{j.name}', but {loops.why_not(scene, j)}",
                        [_thing(scene, st)]) for w, _v, st in asks if st["kind"] == "step"]
    elif not j.follows and not motor:
        lim += C.limits_wanted(j.name, j.kind, j.use_limits, lo, hi, [(w, v, _thing(scene, st)) for w, v, st in asks])
    from . import platforms
    out += [C.check("limits", C.PROBLEM, line) for line in platforms.said_by_the_film(scene, j)]        # task 0857e
    if j.follows:
        tops, why = joints.tops(scene, j), joints.cannot(scene, j)
        if tops and why:                                       # task 0857b
            out.append(C.check("against", C.PROBLEM, f"'{j.name}' follows {joints.leader_words(j)}: {why}"))
        elif not tops or not joints.has_more(scene, j) and joints.chain_map(scene, j)[0] is None:
            out.append(C.check("against", C.PROBLEM, f"'{j.name}' follows '{j.follows}', which is no longer in the "
                                                     "project (or the chain of followers loops): it does not move"))
        elif any(t.use_limits for t in tops) and not joints.holds(j):
            lim += C.follower_limits(j.name, j.kind, j.use_limits, lo, hi, joints.reach_of(
                scene, j, {t.name: joints.limits(t) for t in tops if t.use_limits}))
        for w, _v, st in asks:
            if st["kind"] == "step":
                out.append(C.against_follower(w, j.name, j.follows, _thing(scene, st)))
    out += lim or [C.fine("limits", "Inside its limits, and they are enough for what the film asks"
                          if j.use_limits else ("A motor: it turns without limits" if motor else "No limits set"))]
    out += _against_for_joint(scene, j, windows)
    parts = _parts_of(scene, j)
    shown = sum(1 for p in parts if not p.hide_render)
    gone = sum(1 for m in j.members if m.obj is None)
    out.append(C.nothing_moves(j.name, len(parts), shown,
                               f"the {C.plural(gone, 'part')} it moved {'is' if gone == 1 else 'are'} no longer in the "
                               "project" if gone and not parts else ""))
    if not deep or not parts or j.follows or loops.is_worked(j):
        return out
    sw = sweep(scene, j.name, geo, asks=asks)
    asked = (asked_range(scene, j, asks), _film_print(scene, j))
    if sw.get("kept_for") != asked:                     # kept with the test move: next / back costs nothing
        sw["kept"] = [check_left_behind(scene, j, sw, asks), check_clash(scene, j, sw, asks)]
        sw["kept"] += sits_on_nothing(scene, j, sw)
        sw["kept_for"] = asked
    out += [dict(c, numbers=dict(c["numbers"])) for c in sw["kept"]]
    m = linkages.drives(scene, j)
    mw = mechanism_way(scene, m) if m is not None else ""
    promises = _promises(scene, j)
    wr = [C.check("way_round", C.PROBLEM, mw)] if mw else []
    if not wr:
        for w, way, st, sg, ends in promises:
            done = _done_between(scene, j, sw, *ends) if ends else sw["done"]
            if done is None:
                continue
            wr += C.way_round(j.name, [(w, way, _thing(scene, st) if st else None, 1 if ends else sg)], done)
    out += wr or [C.fine("way_round", C.capital(sw["plus_words"]) + (" – as its name and steps say" if promises else
                                                                      " – nothing says which way it should go: look "
                                                                      "at it"))]
    for c in scene.fresing.cylinders:
        if not _moves_rod(sw, c.name):           # the rods this joint's move works (its own arm, or a follower's)
            continue
        if True:
            rc = check_rod(scene, c, sw, j.name, asks)
            if rc["level"] != C.FINE:
                out.append(rc)
    out += _status_checks(scene, j, sw, asks=asks)
    return out


def _cylinder_checks(scene, c, deep, geo) -> list:
    cylinders = _app()[3]
    out = []
    if not cylinders.is_valid(c):
        return [C.check("nothing_moves", C.PROBLEM, f"'{c.name}' is broken: its parts or pins are no longer there")]
    try:
        aj, why = cylinders.arm_joint(scene, c)
    except Exception as exc:  # noqa: BLE001
        aj, why = None, str(exc)
    if aj is None and c.ends == "BALLS":
        return _ball_checks(scene, c, deep, geo)
    if aj is None:
        kept = next((sw for (sn, _jn), sw in _SWEEPS.items() if sn == scene.name and _moves_rod(sw, c.name)), None)
        if kept is not None:                     # its arm follows another joint: that joint's test move works it
            out.append(check_rod(scene, c, kept, kept["joint"]))
            return out
        out.append(check_rod(scene, c, None))
        out.append(C.check("nothing_moves", C.LOOK, f"Nothing moves the rod of '{c.name}'" + (f": {why}" if why else "")))
    else:
        top = _driver(scene, aj)          # an arm joint that follows another moves when its leader does
        out.append(check_rod(scene, c, sweep(scene, top.name, geo) if deep else None, top.name))
    return out


def _ball_checks(scene, c, deep, geo) -> list:
    """Task 0857a: a rod or cylinder with ball ends that no single joint drives (a platform tilts two ways, both ends of
    a tie rod move): the test move of every joint above its two ends."""
    cylinders = _app()[3]
    tops = cylinders.tops_above(scene, c)
    if not tops:
        return [check_rod(scene, c, None), C.check("nothing_moves", C.LOOK, f"Nothing moves the ends of '{c.name}'")]
    if not deep:
        return [check_rod(scene, c, None)]
    got = [check_rod(scene, c, sweep(scene, n, geo), n) for n in tops]
    return [max(got, key=lambda x: C.LEVELS.index(x["level"]))]


def _moves_rod(sw: dict, cname: str) -> bool:
    got = [st[cname] for st in sw.get("strokes") or () if cname in st]
    return len(got) > 1 and max(got) - min(got) > 1e-5


def _driver(scene, j):
    """The joint whose value moves ``j``: the top of its chain of leaders (``j`` itself when it follows nothing)."""
    from . import loops
    for x in loops.movers(scene, j):                     # task 0857f: the first of the user's joints of its closed ring
        return x if x == j or not x.follows else _driver(scene, x)
    if not j.follows:
        return j
    try:
        tops = _app()[4].tops(scene, j)
    except Exception:  # noqa: BLE001 – a broken chain: the joint itself
        tops = []
    return tops[0] if tops else j


def _mechanism_checks(scene, m, deep, geo) -> list:
    linkages = _app()[6]
    out = []
    j = linkages.input_joint(scene, m)
    if not linkages.is_valid(m):
        out.append(C.check("nothing_moves", C.PROBLEM, f"'{m.name}' is broken: {linkages.broken_reason(scene, m)}"))
    elif m.status:
        out.append(C.check("limits", C.PROBLEM, f"'{m.name}' does not fit together where it stands: {m.status}"))
    mw = mechanism_way(scene, m)
    if mw:
        out.append(C.check("way_round", C.PROBLEM, mw))
    if j is not None and deep and linkages.is_valid(m):
        out += _status_checks(scene, j, sweep(scene, j.name, geo), only=m.name)
    if not out:
        out.append(C.fine("limits", f"'{m.name}' fits together all the way of its driving joint"))
    return out


def _lead_checks(scene, lm) -> list:
    from . import loops
    joints, lead_motions = _app()[4], _app()[5]
    from ..core import lead_motions as LC
    out = []
    try:
        lib = lead_motions.lib_of(scene)
        core_lm = lead_motions.to_core(lm)
        for o in LC.overlaps(core_lm, lib):
            out.append(C.check("against", C.PROBLEM, f"Two rows of '{lm.name}' work against each other: " + o.text))
        for jp in LC.jumps(core_lm, lib, unit_of=lambda jn, v: lead_motions.unit_text(scene, jn, v)):
            out.append(C.check("against", C.LOOK, f"In '{lm.name}': " + jp.text))     # (its own: said here)
        for p in lead_motions.problems(scene, lm):
            out.append(C.check("nothing_moves", C.PROBLEM, str(p)))
    except Exception as exc:  # noqa: BLE001 – the lead motion cannot be read: said, the list goes on
        out.append(C.check("nothing_moves", C.LOOK, f"'{lm.name}' could not be read: {exc}"))
    for row in lm.rows:
        if lead_motions.is_child(row):
            continue
        j = scene.fresing.joints.get(row.joint)
        if j is None:
            if row.joint:
                out.append(C.check("nothing_moves", C.PROBLEM, f"A row of '{lm.name}' moves the joint '{row.joint}', "
                                                               "which is no longer in the project"))
            continue
        lo, hi = (j.rot_min, j.rot_max) if j.kind == "ROTATE" else (j.slide_min, j.slide_max)
        if j.follows:
            out.append(C.against_follower(f"the lead motion '{lm.name}'", j.name, j.follows))
        elif loops.is_worked(j):
            out.append(C.against_ring(f"the lead motion '{lm.name}'", j.name, loops.why_not(scene, j)))
        else:
            out += C.limits_wanted(j.name, j.kind, j.use_limits and not joints.is_motor(j), lo, hi,
                                   [(f"the lead motion '{lm.name}'", float(row.v0), None),
                                    (f"the lead motion '{lm.name}'", float(row.v1), None)])
    if not out:
        out.append(C.fine("against", "Its rows do not get in each other's way and stay inside the limits"))
    return out


def _step_checks(scene, step, b, windows) -> list:
    from . import loops
    animation, build, clash, cylinders, joints, lead_motions, linkages, logic = _app()
    out = []
    a = scene.fresing.animations.get(step["anim"])
    who = f"the step '{_step_words(scene, b)}' of '{a.name}'"
    if not b.enabled:
        return [C.fine("nothing_moves", "This step is switched off")]
    film = windows if isinstance(windows, Film) else _film(scene)
    moves = [m for m in film.moves.get(a.name, ()) if m.index == step["index"]]
    if b.kind == "JOINT":
        j = scene.fresing.joints.get(b.joint)
        if j is None:
            out.append(C.check("nothing_moves", C.PROBLEM, f"{C.capital(who)} moves the joint '{b.joint}', which is no "
                                                           "longer in the project" if b.joint else
                                                           f"{C.capital(who)} has no joint"))
        else:
            lo, hi = (j.rot_min, j.rot_max) if j.kind == "ROTATE" else (j.slide_min, j.slide_max)
            frm, to = animation._block_values(j, b)
            wants = [(who, float(to), None)] + ([] if b.use_from else [(who + " (its From)", float(frm), None)])
            if j.follows:
                out.append(C.against_follower(who, j.name, j.follows))
            elif loops.is_worked(j):
                out.append(C.against_ring(who, j.name, loops.why_not(scene, j)))
            else:
                out += C.limits_wanted(j.name, j.kind, j.use_limits and not joints.is_motor(j), lo, hi, wants)
    elif b.kind == "MECHANISM":
        m = linkages.find(scene, b.mechanism) if b.mechanism else None
        j = linkages.input_joint(scene, m) if m is not None else None
        if m is None or j is None:
            out.append(C.check("nothing_moves", C.PROBLEM, f"{C.capital(who)} has no mechanism"))
        elif linkages.has_height(m):
            v = _height_value(scene, m, b.to_height)
            if v is None:
                out.append(C.check("limits", C.PROBLEM, f"{C.capital(who)} wants the platform at "
                                                        f"{round(b.to_height * 1000):g} mm: the mechanism cannot reach "
                                                        "that"))
            else:
                lo, hi = (j.rot_min, j.rot_max) if j.kind == "ROTATE" else (j.slide_min, j.slide_max)
                out += C.limits_wanted(j.name, j.kind, j.use_limits, lo, hi, [(who, v, None)])
    elif b.kind == "POSE":
        pose = scene.fresing.poses.get(b.pose) if b.pose else None
        if pose is None:
            out.append(C.check("nothing_moves", C.PROBLEM, f"{C.capital(who)} has no pose"
                                                           + (f" ('{b.pose}' is no longer in the project)" if b.pose
                                                              else "")))
        moved = {m.joint for m in moves}
        for name, v in ({v.joint: float(v.value) for v in pose.joints} if pose is not None else {}).items():
            j = scene.fresing.joints.get(name)
            if j is not None and name in moved:
                lo, hi = (j.rot_min, j.rot_max) if j.kind == "ROTATE" else (j.slide_min, j.slide_max)
                out += C.limits_wanted(j.name, j.kind, j.use_limits and not joints.is_motor(j), lo, hi, [(who, v, None)])
    elif b.kind == "GCODE":
        try:
            from . import gcode
            for x in gcode.Machine(scene).joints:
                lo, hi = (x.rot_min, x.rot_max) if x.kind == "ROTATE" else (x.slide_min, x.slide_max)
                out += C.limits_wanted(x.name, x.kind, x.use_limits, lo, hi,
                                       [(f"the program of '{a.name}' (line {line})", v, None)
                                        for m in moves if m.joint == x.name for v, line in zip((m.low, m.high), m.lines)])
        except Exception as exc:  # noqa: BLE001
            out.append(C.check("nothing_moves", C.LOOK, f"The machine is not set up: {exc}"))
    elif b.kind == "CYLINDER":
        c = scene.fresing.cylinders.get(b.cylinder) if b.cylinder else None
        if c is None:
            out.append(C.check("nothing_moves", C.PROBLEM, f"{C.capital(who)} has no cylinder"
                                                           + (f" ('{b.cylinder}' is no longer in the project)"
                                                              if b.cylinder else "")))
        else:
            asked = [("To", float(b.to_stroke))] + ([] if b.use_from else [("From", float(b.from_stroke))])
            for what, v in asked:
                if v > c.full_stroke + 1e-5 + 1e-4 * c.full_stroke:
                    out.append(C.check("rod_stroke", C.PROBLEM,
                                       f"Rod past its stroke: {who} asks '{c.name}' {round(v * 1000):g} mm out ({what}), "
                                       f"its stroke is {round(c.full_stroke * 1000):g} mm – Build stops it at the end",
                                       (), {"wanted_mm": round(v * 1000, 1), "full_mm": round(c.full_stroke * 1000, 1)}))
    elif b.kind == "LEAD":
        if not b.lead or scene.fresing.lead_motions.get(b.lead) is None:
            out.append(C.check("nothing_moves", C.PROBLEM, f"{C.capital(who)} has no lead motion"
                                                           + (f" ('{b.lead}' is no longer in the project)"
                                                              if b.lead else "")))
    mine = windows.get(a.name, [])
    me = {w[0] for w in mine if w[4]["index"] == step["index"]}
    tag = f"(step {step['index'] + 1})"
    for jn, wa, wb, lo, hi in C.overlapping([(w[0], w[1], w[2], w[3]) for w in mine if w[0] in me]):
        if wa.endswith(tag) or wb.endswith(tag):
            out.append(C.check("against", C.PROBLEM,
                               f"Two motions work against each other: {wa} and {wb} both move '{jn}' between "
                               f"{round(lo, 2):g} s and {round(hi, 2):g} s – the later one takes over"
                               f" (animation '{a.name}')"))
    if not out:
        out.append(C.fine("limits", "Inside the limits, and nothing else moves the same joint at that time"))
    return out


# =====================================================================================================================
# check_all: a job with progress and Stop
# =====================================================================================================================

class Job:
    """Every motion of the project checked, from the base outwards, as a job: ``step(seconds)`` works for about that
    long (at least one motion) and returns True while there is more; ``stop()`` ends it at the next motion – a test
    move is never left half way, so the pose is back as it was. ``progress`` (0 … 1), ``words`` ("Checking joint
    'Boom' (3 of 27)"), ``results`` (in the order of the list, ``core.said_once`` applied when done), ``summary``."""

    def __init__(self, scene, deep: bool = True, only=None):
        self.scene = scene
        self.scene_name = scene.name
        self.loads = _LOADS[0]                  # another project opened (or an undo) ends the job
        self.deep = deep
        self.t0 = time.perf_counter()
        self.steps = steps(scene) if only is None else list(only)
        self.raw: list = []
        self.results: list = []
        self.done = False
        self.stopped = False
        self.words = f"Checking {C.plural(len(self.steps), 'motion')}"
        self.geo: Geo | None = None
        self._windows = _step_windows(scene)
        self.ms: dict = {}
        self.closed = False

    @property
    def progress(self) -> float:
        return 1.0 if self.done else len(self.raw) / max(1, len(self.steps))

    def stop(self) -> None:
        """End at the next motion; what was checked so far stays in ``results`` (marked "stopped")."""
        self.stopped = True

    def _one(self) -> None:
        st = self.steps[len(self.raw)]
        t = time.perf_counter()
        if self.deep and self.geo is None and st["kind"] in ("joint", "coupling", "cylinder", "mechanism"):
            self.geo = Geo(self.scene)
        try:
            cs = checks(self.scene, st, self.deep, self.geo, merge=False, windows=self._windows)
        except Exception as exc:  # noqa: BLE001 – one motion that cannot be checked never stops the list
            cs = [C.check("nothing_moves", C.LOOK, f"Could not be checked: {exc}")]
        ms = (time.perf_counter() - t) * 1000.0
        self.raw.append({"step": st, "checks": cs, "ms": round(ms, 1)})

    def step(self, seconds: float = 0.1) -> bool:
        """Work for about ``seconds`` (at least one motion). True = there is more to do."""
        if self.done:
            return False
        try:
            gone = self.scene.name != self.scene_name or self.loads != _LOADS[0]
        except ReferenceError:
            gone = True
        if gone:
            self.stopped = True
            self.closed = True
        end = time.perf_counter() + seconds
        while not self.stopped and len(self.raw) < len(self.steps):
            if self.loads != _LOADS[0]:
                self.stopped = self.closed = True
                break
            nxt = self.steps[len(self.raw)]
            self.words = f"Checking the {nxt['words']} ({len(self.raw) + 1} of {len(self.steps)})"
            self._one()
            if time.perf_counter() >= end:
                break
        if self.stopped or len(self.raw) >= len(self.steps):
            self._finish()
            return False
        return True

    def _finish(self) -> None:
        self.results = [dict(r, checks=C.merged(r["checks"])) for r in C.said_once(self.raw)]
        self.done = True
        n = len(self.results)
        total = (time.perf_counter() - self.t0)
        self.ms["total"] = round(total * 1000.0, 1)
        if self.closed:
            self.results = []
            self.words = "Stopped: the project was closed (or undone) while it was checked – check again"
        elif self.stopped:
            self.words = (f"Stopped: {C.plural(n, 'motion')} of {len(self.steps)} checked")
        else:
            self.words = C.summary(self.results)

    @property
    def summary(self) -> str:
        return C.summary(self.results) if self.done else self.words

    def run(self) -> list:
        while self.step(3600.0):
            pass
        return self.results


def check_all(scene, deep: bool = True) -> list:
    """Every motion checked to the end (a background run, the tests): [{"step", "checks", "ms"}]."""
    return Job(scene, deep).run()


# =====================================================================================================================
# results and marks in the review folder
# =====================================================================================================================

def write(scene, results: list, store=None) -> int:
    """Each motion's checks as one ``check`` line in the review folder (task 0776's store), with the print it was
    checked at. Ids are given now (rule L1), when the project may be written. Returns the lines written."""
    store = store if store is not None else R.store(scene)
    kids = _cad_children(scene)
    give = R.may_write()
    n = 0
    for r in results:
        st = r["step"]
        lk = link_of(scene, st, give=give)
        body = C.check_body(lk, r["checks"], print_now(scene, st, kids), r.get("ms", 0.0),
                            any(c["numbers"].get("cut_short") for c in r["checks"]))
        store.append("check", C.about(lk, "c"), body)
        n += 1
    return n


def last_checks(scene, store) -> dict:
    """{about id: the newest ``check`` line} – what the review folder last said about each motion."""
    out = {}
    for ln in store.lines():
        if ln.get("e") == "check":
            out[ln["id"]] = ln
    return out


def _cad_children(scene) -> dict:
    """{parent object name: [children in the CAD structure]} – one pass over the scene."""
    build = _app()[1]
    kids: dict = {}
    for ob in scene.objects:
        if not ob.get(build.PROP_UID):
            continue
        p = build.logical_parent(ob)
        if p is not None:
            kids.setdefault(p.name, []).append(ob)
    return kids


def _flat(m) -> list:
    return [float(x) for row in m for x in row]


def _places(members, kids: dict) -> list:
    """The CAD places of the parts under ``members``: [(part id, its CAD matrix on its CAD parent, corners)]."""
    build = _app()[1]
    out, todo, seen = [], list(members), set()
    while todo:
        ob = todo.pop()
        if ob is None or ob.name in seen:
            continue
        seen.add(ob.name)
        basis = build.get_mat(ob, build.PROP_CAD_BASIS)
        out.append((str(ob.get(build.PROP_UID) or "@" + ob.name), _flat(basis if basis is not None else ob.matrix_basis),
                    0 if ob.type != "MESH" or ob.data is None else len(ob.data.vertices) if "fr_part_key" not in ob
                    else ob.data.name.split(".")[0]))        # task 0859a: a library part's mesh name tells its shape
        todo += kids.get(ob.name, [])
    return sorted(out, key=lambda r: r[0])


def _seat_id(scene, ob) -> str:
    build = _app()[1]
    if ob is None:
        return ""
    if ob.get(build.PROP_UID):
        return str(ob.get(build.PROP_UID))
    for j in scene.fresing.joints:
        if j.motion == ob:
            return "joint:" + (R.id_of("joint", j) or j.name)
    return ob.name


def _axis_print(scene, j) -> list:
    from . import xviews
    seat = j.frame.parent if j.frame is not None else None
    return [j.kind, _flat(xviews.own_basis(j.frame)) if j.frame is not None else [], _seat_id(scene, seat)]


def _joint_on(scene, j) -> list:
    """A joint as something else works on it: its axis and its limits (the "on" part of a print)."""
    if j is None:
        return []
    return [_axis_print(scene, j), [bool(j.use_limits), j.rot_min, j.rot_max, j.slide_min, j.slide_max,
                                    bool(j.is_motor)]]


def _more_print(scene, j) -> list:
    """A curve, a second leader, a stop (task 0857b), the second leader by its id; nothing for a joint without them, so
    the prints of older marks stay as they are."""
    joints = _app()[4]
    more = joints.more_of(j) if j.follows else {}
    if more.get("follows2"):
        two = scene.fresing.joints.get(j.follows2)
        more["follows2"] = (R.id_of("joint", two) or two.name) if two is not None else j.follows2
    return [more] if more else []


def _uid(ob) -> str:
    return str(ob.get("fr_uid") or "@" + ob.name)


def print_inputs(scene, step: dict, kids: dict | None = None) -> dict:
    """What makes the motion what it is (DESIGN section 6), as plain data – never its value right now."""
    animation, build, clash, cylinders, joints, lead_motions, linkages, logic = _app()
    r = ref(scene, step)
    k = step["kind"]
    if r is None:
        return {"kind": "gone"}
    kids = kids if kids is not None else _cad_children(scene)
    if k in ("joint", "coupling"):
        j = r
        lead = joints.leader(scene, j) if j.follows else None
        below, x, seen = [], carrier(scene, j), set()
        while x is not None and x.name not in seen:
            seen.add(x.name)
            below.append(_axis_print(scene, x))
            x = carrier(scene, x)
        return {"kind": "joint", "axis": _axis_print(scene, j),
                "limits": [bool(j.use_limits), j.rot_min, j.rot_max, j.slide_min, j.slide_max, bool(j.is_motor)],
                "follows": [(R.id_of("joint", lead) or lead.name) if lead is not None else j.follows,
                            j.couple_ratio, j.couple_offset_angle, j.couple_offset_dist, j.couple_table,
                            *_more_print(scene, j)],
                "parts": sorted(_uid(m) for m in joints.members(j)),
                "places": _places(joints.members(j), kids), "below": below,
                "on": _joint_on(scene, lead)}
    if k == "cylinder":
        c = r
        try:
            aj, _why = cylinders.arm_joint(scene, c)
        except Exception:  # noqa: BLE001
            aj = None
        return {"kind": "cylinder",
                "axis": [_flat(c.frame.matrix_basis) if c.frame is not None else [],
                         _flat(c.pin.matrix_basis) if c.pin is not None else [],
                         _seat_id(scene, c.frame.parent) if c.frame is not None else "",
                         _seat_id(scene, c.pin.parent) if c.pin is not None else ""],
                "limits": [c.closed_length, c.full_stroke, c.mode],
                "parts": sorted(_uid(o) for o in cylinders.members(c)),
                "places": _places(cylinders.members(c), kids),
                "below": [_axis_print(scene, aj)] if aj is not None else [],
                "on": _joint_on(scene, _driver(scene, aj)) if aj is not None else []}
    if k == "mechanism":
        m = r
        j = linkages.input_joint(scene, m)
        try:
            setup = json.loads(m.setup) if m.setup else {}
        except ValueError:
            setup = m.setup
        objs = linkages.all_link_objs(m)
        return {"kind": "mechanism", "axis": [m.kind, setup],
                "limits": [bool(j.use_limits), j.rot_min, j.rot_max, j.slide_min, j.slide_max] if j is not None else [],
                "parts": sorted(_uid(o) for o in objs if o is not None),
                "places": _places(objs, kids),
                "below": [_axis_print(scene, j)] if j is not None else []}
    if k == "lead":
        rows = []
        for row in r.rows:
            if lead_motions.is_child(row):
                ch = scene.fresing.lead_motions.get(row.child)
                rows.append(["lead", (R.id_of("lead", ch) or row.child) if ch is not None else row.child, row.start,
                             row.end, row.child_from, row.child_to])
            else:
                j = scene.fresing.joints.get(row.joint)
                rows.append(["joint", (R.id_of("joint", j) or row.joint) if j is not None else row.joint, row.v0,
                             row.v1, row.start, row.end, row.easing])
        return {"kind": "lead", "values": [r.seconds, rows]}
    if k == "step":
        b = r
        j = scene.fresing.joints.get(b.joint) if b.joint else None
        on: list = _joint_on(scene, j) if b.kind in ("JOINT", "MOTOR") else []
        if b.kind == "CYLINDER" and scene.fresing.cylinders.get(b.cylinder) is not None:
            c = scene.fresing.cylinders[b.cylinder]
            on = [c.closed_length, c.full_stroke, c.mode]
        elif b.kind == "MECHANISM" and b.mechanism:
            m = linkages.find(scene, b.mechanism)
            on = _joint_on(scene, linkages.input_joint(scene, m)) if m is not None else []
        elif b.kind == "LEAD" and scene.fresing.lead_motions.get(b.lead) is not None:
            on = print_inputs(scene, {"kind": "lead", "name": b.lead}, kids).get("values", [])
        return {"kind": "step", "on": on,
                "values": [b.kind, (R.id_of("joint", j) or b.joint) if j is not None else b.joint, bool(b.enabled),
                           b.start_rule, b.length_rule, b.start, b.duration, b.easing, bool(b.use_from), b.from_angle,
                           b.to_angle, b.from_dist, b.to_dist, b.from_height, b.to_height, b.mechanism, b.pose,
                           b.cylinder, b.lead, b.from_stroke, b.to_stroke, bool(b.lead_use_from), b.lead_from,
                           b.lead_to] + ([b.machine_ramp] if b.easing == "MACHINE" else [])}
    return {"kind": k}


def print_now(scene, step: dict, kids: dict | None = None) -> dict:
    """{"print", "parts"} of a step, worked out now (about one hash per motion)."""
    return C.print_of(print_inputs(scene, step, kids))


def mark_checked(scene, step: dict, store=None) -> dict:
    """"Checked by <who> on <date>": one ``mark`` line in the review folder (never in the project). The ids the print
    holds on to are given first (rule L1) – the motion's, its leader's, its carriers', its rows' joints' – so a later
    rename changes nothing."""
    joints, lead_motions = _app()[4], _app()[5]
    store = store if store is not None else R.store(scene)
    r = ref(scene, step)
    give = R.may_write()
    if give and r is not None:
        if step["kind"] in ("joint", "coupling"):
            for lead in joints.leaders(scene, r):
                R.give_id(scene, "joint", lead)
            x = carrier(scene, r)
            while x is not None:
                R.give_id(scene, "joint", x)
                x = carrier(scene, x)
        elif step["kind"] == "lead":
            for row in r.rows:
                x = (scene.fresing.lead_motions.get(row.child) if lead_motions.is_child(row)
                     else scene.fresing.joints.get(row.joint))
                if x is not None:
                    R.give_id(scene, "lead" if lead_motions.is_child(row) else "joint", x)
        elif step["kind"] == "step" and r.joint and scene.fresing.joints.get(r.joint) is not None:
            R.give_id(scene, "joint", scene.fresing.joints.get(r.joint))
    lk = link_of(scene, step, give=give)
    p = print_now(scene, step)
    mark = {"thing": lk, "print": p["print"], "parts": p["parts"], "scene": scene.name}   # 0779: a copied scene says so
    store.append("mark", C.about(lk, "m"), mark)
    return mark


def marks_now(scene, store=None, all_steps: list | None = None) -> list:
    """Every mark in the review folder against the project as it is NOW: [{"thing", "state": stands | fell | gone,
    "says", "by", "when", "step"}]. Nothing in any button: the print is worked out when the list is read."""
    t0 = time.perf_counter()
    store = store if store is not None else R.store(scene, make=False)
    latest: dict = {}
    for ln in store.lines():
        if ln.get("e") == "mark":
            latest[ln["id"]] = ln
    kids = _cad_children(scene) if latest else {}
    all_steps = all_steps if all_steps is not None else (steps(scene) if latest else [])
    out = []
    for ln in latest.values():
        lk = ln.get("thing") or {}
        try:
            st = step_of_link(scene, lk, all_steps) if T.is_link(lk) else None
        except Exception:  # noqa: BLE001 – a damaged line: this one mark, never the whole list (task 0835h)
            continue
        who = str(ln.get("by", ""))
        row = {"thing": lk, "by": who, "when": ln.get("t", ""), "step": st, "scene": str(ln.get("scene", ""))}
        if st is None:
            row.update(state="gone", says=f"{T.words(lk) if T.is_link(lk) else 'A motion'} is no longer in the "
                                          "project – its mark went with it")
        else:
            p = print_now(scene, st, kids)
            if p["print"] == ln.get("print"):
                row.update(state="stands", says=f"checked by {who}")
            else:
                was = ln.get("parts")
                try:
                    why = C.why_fell(was if isinstance(was, dict) else {}, p["parts"])
                except Exception:  # noqa: BLE001 – the line's own parts are damaged
                    why = ["its line in the review notes cannot be read whole"]
                row.update(state="fell", says=f"The {st['words']} is no longer checked: " + " and ".join(why))
        out.append(row)
    TIMES["marks_ms"] = (time.perf_counter() - t0) * 1000.0
    return out


def unchecked(scene, store=None) -> list:
    """The filter "only what is not checked yet": the steps without a standing mark."""
    all_steps = steps(scene)
    stands = {(m["step"]["kind"], m["step"]["name"], m["step"].get("anim"), m["step"].get("index"))
              for m in marks_now(scene, store, all_steps) if m["state"] == "stands"}
    return [st for st in all_steps if (st["kind"], st["name"], st.get("anim"), st.get("index")) not in stands]
