"""Multi-crane lifts in the project (task 0610; study 0573 picks 1, 4, 6, 13) on 0609's core (``core/lifting_multi.py``,
``MM`` below).

* **The item** ``scene.fresing.lifting.multi_lifts`` (``props.FRMultiLift``) holds only choices: the cranes with their
  tandem limit + who, which crane holds which lift point, the limits + who, the load's poses (``MM.plan_to_data``), the
  user's event names. Everything else is worked out again from them, or is a lead motion the user may edit.
* **The core lift from the project** (``core_lift``): each placed crane as ``MM.Crane`` (its file, charts, the root's
  place, 0348's ``Plan`` numbers), the load at rest (mass x contingency, CoG, supports = the bottom corners of its
  box), one ``MM.Hold`` per held lift point (from Rigging's sling, or walked from a gear-window set:
  ``lifting_multi_sets``). After a reopen the lead motions are read back from the project (app units -> the file's
  degrees / mm) and the plan from the saved poses (``Lift.set_plan``) – no Propose.
* **Propose** writes each crane's lead motions (one per phase, ``in_menu`` off, ``made_by`` = the lift's id) and ONE
  master lead motion = the lift's slider: a LEAD row per crane phase + one JOINT row on a joint that moves nothing
  ("<lift> · slider", 0 -> 1 m over 0 -> 100 %). The crane joints go to ``pr.start_values``.
* **The load follows the slider without Python per frame**: ``lifting_multi_table`` (table drivers on the slider
  joint, one hang empty per load body).
* **Check** finds the events; their stops go on the master slider under the user's names (kept by event id).
* **Delete** takes the lift's lead motions, the slider joint, the empties and the constraints away: the load is back
  where it stood.

The master and the slider joint are found by their tag (``made_by`` / ``motion["fr_multi_lift"]``), the stored names
only as a hint: the user may rename the master in the lead-motion editor.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import math
import uuid

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import lead_motions as LMC
from ..core import lifting_multi as MM
from . import joints, lead_motions, lifting
from . import lifting_multi_table as T

TAG = T.TAG
HANG = T.HANG
SLIDER = " · slider"
ANCHOR = "FR multi slider "             # the empty the slider joint sits on (moves nothing, never driven)
TIMING = T.TIMING                       # the last call's times (tests, the report)


# ---------------------------------------------------------------------------------------------------------------------
# the item

def lifts(scene):
    return lifting.plan(scene).multi_lifts


def find(scene, name: str):
    return lifts(scene).get(name) if name else None


def by_uid(scene, uid: str):
    return next((it for it in lifts(scene) if it.uid == uid), None) if uid else None


def of_load(scene, load):
    """The multi-crane lift ``load`` (an FRLiftLoad or its name) is in, or None."""
    name = load if isinstance(load, str) else getattr(load, "name", "")
    return next((it for it in lifts(scene) if it.load == name), None) if name else None


def refusal(scene, load) -> str:
    """Rigging's Hang on the hook refuses a load in a multi-crane lift (lead's answer 1): this sentence, or ''."""
    it = of_load(scene, load)
    if it is None:
        return ""
    return (f"{it.load} is in the multi-crane lift “{it.name}”: it is lifted there (delete the lift to hang it on one "
            f"crane).")


def gone_words(crane: str) -> str:
    return f"“{crane}” is no longer in the lifting plan: pick another crane or delete the lift."


def add(scene, load, cranes, name: str = ""):
    """A new multi-crane lift of ``load`` (an FRLiftLoad) on ``cranes`` (FRLiftCrane, 1–3; 4+ refused in words)."""
    if len(cranes) >= 4:
        raise ValueError(MM.refused_words(len(cranes)))
    if of_load(scene, load) is not None:
        raise ValueError(refusal(scene, load))
    it = lifts(scene).add()
    base = name or f"Lift {load.name}"
    names = {x.name for x in lifts(scene)} | {m.name for m in scene.fresing.lead_motions}
    it.name = base
    k = 2
    while it.name in names - {it.name} or sum(1 for x in lifts(scene) if x.name == it.name) > 1 or \
            lead_motions.find(scene, it.name) is not None:
        it.name = f"{base} {k}"
        k += 1
    it.uid = uuid.uuid4().hex[:12]
    it.load = load.name
    for c in cranes:
        r = it.cranes.add()
        r.crane = c.name
    return it


def hold(it, point: str, crane: str) -> None:
    """``crane`` holds the load's lift point ``point`` (one leg)."""
    for h in it.holds:
        if h.point == point:
            h.crane = crane
            return
    h = it.holds.add()
    h.point, h.crane = point, crane


def _crane(scene, name):
    return next((c for c in lifting.plan(scene).cranes if c.name == name), None)


def _load(scene, it):
    return lifting.plan(scene).loads.get(it.load)


def body_objects(scene, it) -> list:
    """[[objects of body 0 (the load)], [objects of body 1 (a spreader)], …] – what each hang empty carries."""
    from . import lifting_rig as RG
    load = _load(scene, it)
    out = [list(RG.top_objects(load)) if load is not None else []]
    from . import lifting_multi_sets as S
    out += [list(objs) for objs in S.spreader_objects(scene, it)]
    return out


# ---------------------------------------------------------------------------------------------------------------------
# the lift's own lead motions and slider joint, found by tag

def generated(scene, it) -> list:
    return [m for m in scene.fresing.lead_motions if m.made_by == it.uid]


def _is_master(m) -> bool:
    return any(r.kind == "LEAD" for r in m.rows) or any(r.kind == "JOINT" and r.joint.endswith(SLIDER)
                                                        for r in m.rows)


def master_of(scene, it):
    """The lead motion that is the lift's slider: the stored name when it still is the lift's, else the one the lift
    made that runs the others (the user renamed it). Keeps ``it.master`` up to date."""
    if not it.uid:
        return None
    m = lead_motions.find(scene, it.master) if it.master else None
    if m is not None and m.made_by == it.uid:
        return m
    m = next((x for x in generated(scene, it) if _is_master(x)), None)
    if m is not None and it.master != m.name:
        try:
            it.master = m.name                      # (not while Blender draws: a draw may not write)
        except AttributeError:
            pass
    return m


def slider_of(scene, it):
    """The joint that carries the slider's %: by the stored name when its motion carries the lift's tag, else by the
    tag."""
    if not it.uid:
        return None
    j = joints.find(scene, it.slider_joint) if it.slider_joint else None
    if j is not None and j.motion is not None and j.motion.get(TAG) == it.uid:
        return j
    j = next((x for x in scene.fresing.joints if x.motion is not None and x.motion.get(TAG) == it.uid), None)
    if j is not None and it.slider_joint != j.name:
        try:
            it.slider_joint = j.name
        except AttributeError:
            pass
    return j


def problems(scene, it, fp: str | None = None) -> list:
    """What keeps the lift from playing as proposed, in plain words (0611's window and the drop-down show them)."""
    out = []
    if _load(scene, it) is None:
        return [f"The load “{it.load}” is no longer in the lifting plan: delete the lift."]
    from . import lifting_multi_sets as S
    try:
        out += S.problems(scene, it)            # a gear-window set: which start holds what
    except MM.LiftError as e:
        out.append(str(e))
    for r in it.cranes:
        c = _crane(scene, r.crane)
        if c is None or c.root is None:
            out.append(gone_words(r.crane))
    if not it.made:
        return out + ["Not proposed yet: Propose works out each crane's motions."]
    m = master_of(scene, it)
    if m is None:
        out.append("The lift's slider (its lead motion) was deleted: Propose again or delete the lift.")
        return out
    names = {x.name for x in scene.fresing.lead_motions}
    lost = [r.child for r in m.rows if r.kind == "LEAD" and r.child not in names]
    kids = [x for x in generated(scene, it) if x.name != m.name]
    if lost or len(kids) < _made_count(it, len([r for r in m.rows if r.kind == "LEAD"])):
        out.append("A crane's lead motion of the lift was deleted: Propose again or delete the lift.")
    elif touched(scene, it, fp):
        out.append("A crane's lead motion of the lift was changed by hand: Propose again to have it worked out.")
    if slider_of(scene, it) is None:
        out.append("The lift's slider joint is gone: Propose again.")
    from . import lifting_multi_sea                             # task 0858f: cranes on different things, a vessel that sails
    no = lifting_multi_sea.refused(scene, it)
    if no:
        out.append(no + ".")
    from . import lifting_multi_gear
    if lifting_multi_gear.changed(it, _load(scene, it)):        # task 0813
        out.append("The load's slings, leg lengths or lift points were changed: Propose again, the slings are drawn "
                   "as they were.")
    return out


# ---------------------------------------------------------------------------------------------------------------------
# the core lift from the project

def core_crane(scene, row, load) -> MM.Crane:
    from . import lifting_path
    c = _crane(scene, row.crane)
    if c is None or c.root is None:
        raise MM.LiftError(gone_words(row.crane))
    from . import lifting_hook_choice as HC
    data = lifting.item_at(lifting.path_of(c)).data
    if HC.in_use(c):                                 # task 0833e: the hook without rope: its hoist stands still
        data = HC.rig_data(c, data)
    plan = lifting_path.numbers(scene, c, load, clearance=False)
    plan.hung = False                                # the lift's own legs, not a single-crane hang
    # task 0688: the core's Load already carries the contingency and every moment hands the crane its share of it –
    # the plan's own contingency would count it twice. Its rigging is set by ``core_lift`` (its legs' share only).
    plan.contingency = 1.0
    plan.rigging_kg = 0.0
    return MM.Crane(c.name, data, lifting.charts_of(c), world=np.array(lifting._rest_matrix(c.root)), plan=plan,
                    start=lifting.values(scene, c), limit=(row.limit / 100.0) if row.limit > 0 else None,
                    limit_by=row.limit_by, drop=row.drop)


def _rest_box(load):
    """The load's box at rest: 8 corners (world, m) – of its box object, or of its parts' meshes."""
    from . import lifting_rig as RG, tree_maps
    objs = RG.top_objects(load)
    maps = tree_maps.active() or tree_maps.Maps()      # task 0688: one map, never ``children_recursive`` per object
    P = []
    for ob in objs:
        for o in [ob] + [x for x in maps.children_recursive(ob) if x.type == "MESH"]:
            if o.type != "MESH":
                continue
            M = _rest_world(o)
            for v in o.bound_box:
                P.append(np.array(M @ Vector(v)))
    return np.array(P) if P else np.zeros((0, 3))


def _rest_world(ob):
    """The object's place without the lift's constraint (the constraint's empty is the identity at rest)."""
    from . import vessel_motion
    if vessel_motion.rig("pivot") is not None:           # task 0817: on a moving ship its motion comes off too
        return vessel_motion.moved(ob).inverted() @ ob.matrix_world
    c = ob.constraints.get(T.CON)
    if c is None or c.target is None:
        return ob.matrix_world.copy()
    return c.target.matrix_world.inverted() @ ob.matrix_world


def core_load(scene, it) -> MM.Load:
    load = _load(scene, it)
    if load is None:
        raise MM.LiftError(f"The load “{it.load}” is no longer in the lifting plan.")
    m, _src = lifting.load_mass(scene, load)
    cog = _rest_cog(load)
    P = _rest_box(load)
    sup = []
    if len(P):
        z = float(P[:, 2].min())
        lo, hi = P[:, :2].min(axis=0), P[:, :2].max(axis=0)
        corners = [(lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1])]
        sup = [MM.Support((x, y, z), f"corner {i + 1}") for i, (x, y) in enumerate(corners)]
    return MM.Load(load.name, m * float(load.contingency), tuple(cog), supports=sup, stands_on=it.stands_on or "ground",
                   give=it.give if it.give > 0 else MM.GIVE)


def _rest_cog(load) -> np.ndarray:
    c = lifting.cog_world(load)
    if c is None:
        raise MM.LiftError("The load has no CoG: work it out again under Load.")
    inv = _rest_inv(load)
    if inv is not None:                                  # the marker rides on the load: take the lift's move off
        c = np.array(inv @ Vector(tuple(c)))
    return np.asarray(c, float)


def _rest_inv(load):
    """now -> rest (Matrix) of the load: the lift's move off and, on a moving ship, the ship's (task 0817); None: neither."""
    from . import lifting_rig as RG, vessel_motion
    emp = _hang_empty_of_load(load)
    if emp is not None:
        return emp.matrix_world.inverted()
    if vessel_motion.rig("pivot") is None:
        return None
    ob = next(iter(RG.top_objects(load)), None)
    return vessel_motion.moved(ob).inverted() if ob is not None else None


def _hang_empty_of_load(load):
    from . import lifting_rig as RG
    for ob in RG.top_objects(load):
        c = ob.constraints.get(T.CON)
        if c is not None and c.target is not None:
            return c.target
    return None


def core_holds(scene, it, load) -> list:
    """One ``MM.Hold`` per hold row: the lift point at rest, its leg's length from Rigging's sling."""
    from . import lifting_rig as RG
    if RG.has_wraps(load):                     # task 0604e: slings round a part are not held by lift-point rows
        raise MM.LiftError(RG.WRAPS_MULTI)
    sling = RG.sling_of(load)
    L = RG.lengths(load, sling)
    inv = _rest_inv(load)
    inv = np.array(inv) if inv is not None else np.eye(4)
    out = []
    by_name = {p.name: (p, L[i]) for i, p in enumerate(load.points)}
    for h in it.holds:
        if h.point not in by_name:
            raise MM.LiftError(f"The lift point “{h.point}” is no longer on {load.name}: pick it again in Rigging.")
        p, length = by_name[h.point]
        w = RG.pin_world(load, p)
        w = (inv @ np.r_[w, 1.0])[:3]
        out.append(MM.Hold(h.crane, tuple(w), float(length), p.name))
    return out


def _share_rigging(it, load, cranes, holds) -> None:
    """Each hook carries its own gear. A spreader body is already in the played shares."""
    from . import lifting_multi_sets as S, lifting_rig as RG
    kg = S.rigging_by_crane(it, load)
    if kg is None:
        # Rigging without a set: a leg and shackle per point. The master link
        # and any common spreader with its top legs belong to all the hooks.
        kg = {c.key: 0.0 for c in cranes}
        sling, shackle = RG.gear(load.sling), RG.gear(load.shackle)
        per_m = sling.mass_per_m if sling and not sling.problems else 0.0
        each = shackle.mass if shackle and not shackle.problems else 0.0
        for h in holds:
            if h.crane in kg:
                kg[h.crane] += h.length * per_m + each
        # Leave out unused legs even if only some of the points are held.
        legs = sum(length * per_m + each for length in RG.lengths(load, sling))
        shared = max(0.0, RG.rigging_mass(load) - legs)
        for k in kg:
            kg[k] += shared / len(kg)
    for c in cranes:
        c.plan.rigging_kg = kg[c.key]


def core_lift(scene, it, with_motions: bool = True) -> MM.Lift:
    """The core ``MM.Lift`` from the project; with ``with_motions`` and a Propose done, its lead motions and plan too
    (``lift.plan`` stays None when the lift's motions are gone)."""
    load = _load(scene, it)
    ld = core_load(scene, it)
    cranes = [core_crane(scene, r, load) for r in it.cranes]
    from . import lifting_multi_sets as S
    got = S.core_parts(scene, it, load)
    if got is not None:
        holds, spreaders, links = got
    else:
        holds, spreaders, links = core_holds(scene, it, load), (), ()
    _share_rigging(it, load, cranes, holds)
    lift = MM.Lift(it.name, ld, cranes, holds, spreaders=spreaders, links=links,
                   plumb_limit=it.plumb_limit if it.plumb_limit > 0 else None, plumb_by=it.plumb_by,
                   apart_m=it.apart_m if it.apart_m > 0 else None, apart_by=it.apart_by)
    if with_motions and master_of(scene, it) is not None:
        machines, seq, start = from_app(scene, it)
        lift.set_motions(machines, seq, start)
        if it.poses:
            lift.set_plan(MM.plan_from_data(json.loads(it.poses)), json.loads(it.lowered) if it.lowered else None)
        lift.names = {e.event: e.name for e in it.events}
    return lift


# ---------------------------------------------------------------------------------------------------------------------
# lead motions: core (the file's degrees / mm, (crane, joint)) <-> app (rad / m, "<crane> · <joint>")

def _to_app(scene, crane: str, joint: str, v: float) -> tuple[str, float]:
    name = crane + lifting.SEP + joint
    j = joints.find(scene, name)
    kind = j.kind if j is not None else "ROTATE"
    return name, (math.radians(v) if kind == "ROTATE" else v / 1000.0)


def _from_app(scene, name: str, v: float) -> tuple[str, str, float] | None:
    j = joints.find(scene, name)
    if j is None or lifting.SEP not in name:
        return None
    crane, joint = name.split(lifting.SEP, 1)
    return crane, joint, (math.degrees(v) if j.kind == "ROTATE" else v * 1000.0)


def _fingerprint(scene, it) -> str:
    d = sorted((m.name if not _is_master(m) else "", LMC.to_data(lead_motions.to_core(m)))
               for m in generated(scene, it) if not _is_master(m))
    master = master_of(scene, it)
    if master is not None:            # the master's rows count, not its name (a rename is no touch-up)
        core = LMC.to_data(lead_motions.to_core(master))
        d.append(("", {k: v for k, v in core.items() if k not in ("name", "stops", "description")}))
    return hashlib.sha1(json.dumps(d, sort_keys=True, default=float).encode()).hexdigest()[:16]


def _made_count(it, default: int) -> int:
    """How many crane lead motions Propose wrote (kept in ``made`` after the fingerprint: a deleted one also takes its
    bar out of the master, so the master's rows cannot tell)."""
    fp, _, n = it.made.partition(":")
    return int(n) if n.isdigit() else default


def touched(scene, it, fp: str | None = None) -> bool:
    """A lead motion of the lift was changed by hand since the lift wrote it (Propose again asks first). ``fp``: the
    lift's ``_fingerprint`` when the caller has it already (the share bars' draw works it out once)."""
    if not it.made:
        return False
    return (fp if fp is not None else _fingerprint(scene, it)) != it.made.partition(":")[0]


def from_app(scene, it) -> tuple[dict, object, dict]:
    """(machines, Sequence, start values) as the core plays them, read from the project's lead motions."""
    master = master_of(scene, it)
    machines: dict = {r.crane: {} for r in it.cranes}
    rows = []
    for r in master.rows:
        if r.kind != "LEAD":
            continue                                    # the slider joint's row: not a crane's
        child = lead_motions.find(scene, r.child)
        if child is None:
            continue
        crane = None
        crows = []
        for cr in child.rows:
            if cr.kind == "LEAD":
                continue                                # (a crane phase running another lead motion: a later level)
            got = _from_app(scene, cr.joint, cr.v0)
            got1 = _from_app(scene, cr.joint, cr.v1)
            if got is None:
                continue
            crane = got[0]
            crows.append(LMC.Row(got[1], got[2], got1[2], float(cr.start), float(cr.end), cr.easing, int(cr.stage)))
        if crane is None or crane not in machines:
            continue
        machines[crane][child.name] = LMC.LeadMotion(child.name, crows, float(child.seconds))
        rows.append(LMC.ChildRow((crane, child.name), float(r.start), float(r.end), float(r.child_from),
                                 float(r.child_to), r.easing, int(r.stage)))
    seq = LMC.Sequence(it.name, rows, [], float(master.seconds))
    start = {}
    for r in it.cranes:
        c = _crane(scene, r.crane)
        start[r.crane] = lifting.values(scene, c) if c is not None else {}
    # the joints a crane's lead motions move stand at their 0 % value before their bars: the start values of those
    # joints are the first bar's 0 % (the scene may show them anywhere along the slider)
    for (crane, name) in [cr.child for cr in sorted(rows, key=lambda x: -x.start)]:
        for row in machines[crane][name].rows:
            start[crane][row.joint] = row.v0
    return machines, seq, start


# ---------------------------------------------------------------------------------------------------------------------
# propose -> the project

def propose(scene, it, poses) -> MM.Proposal:
    """Propose the lift from the load's ``poses`` (0609's ``MM.propose``) and write it into the project. Raises
    ``MM.LiftError`` in words (nothing changed then)."""
    import time
    t0 = time.perf_counter()
    # task 0688: read while the load still hangs – ``core_lift`` takes every place back to rest itself (``_rest_world``,
    # ``_rest_cog``, the holds through the hang empty), as Check does. Taking it off first cost a scene update (~3 s on
    # 100,000 objects) and putting it back on a refusal another.
    lift = core_lift(scene, it, with_motions=False)
    from . import lifting_multi_gear as MG
    got = MG.before(scene, it, lift, _load(scene, it))     # task 0813: what each crane's legs hang in
    drop = MG.drops(got, lift)
    for c in lift.cranes:
        c.drop = drop[c.key]
    pr = MM.propose(lift, poses)
    for r in it.cranes:
        r.drop = drop.get(r.crane, 0.0)
    pr.notes += _small_hooks(scene, it, lift)
    t1 = time.perf_counter()
    write(scene, it, lift, pr, poses, got)
    TIMING.update(propose_s=t1 - t0, write_s=time.perf_counter() - t1)
    return pr


def _small_hooks(scene, it, lift) -> list:
    """Task 0833e: a loader crane whose share is more than the hook on its rope carries – here the user picks the hook."""
    from ..core import lifting as CL
    from ..core import units_text as ut
    from . import lifting_hook_choice as HC
    out = []
    for r in it.cranes:
        c = _crane(scene, r.crane)
        if c is None or HC.fixed_block(c) is None or HC.in_use(c):
            continue
        most = HC.wll_kg(c)
        got = max((lift.moment(float(p)).share.get(c.name, 0.0) for p in range(0, 101, 10)), default=0.0)
        if most is not None and got > most:
            out.append(f"{c.name} takes up to {ut.t(CL.tonnes(got), 1)}, the hook on its rope carries {ut.t(CL.tonnes(most))}: "
                       "pick Fixed under 8 Lifting plan > Equipment and Propose again.")
    return out


def saved_poses(it) -> list | None:
    """The poses of the last Propose (None: never proposed)."""
    return MM.plan_from_data(json.loads(it.poses)) if it.poses else None


def _forget(it) -> None:
    """The share bars keep nothing of the lift (it goes, or its motions are written again)."""
    from . import ui_lifting_multi
    ui_lifting_multi.forget(it.uid)


def _look(scene, it) -> None:
    """The share bars take the lift as the app just wrote it (their draws only read this)."""
    from . import ui_lifting_multi
    ui_lifting_multi.look(scene, it)


def _remove_generated(scene, it, keep_slider: bool = False) -> bool:
    """The lift's lead motions go, and its slider joint unless ``keep_slider`` (a Propose again keeps it: removing and
    making a joint cost two scene updates). True when a joint was removed (``joints.remove`` updated the scene)."""
    _forget(it)
    s = scene.fresing
    gone = {m.name for m in generated(scene, it)}
    for i in reversed(range(len(s.lead_motions))):
        if s.lead_motions[i].name in gone:
            lead_motions.remove(scene, i)
    s.lead_index = min(max(s.lead_index, 0), max(len(s.lead_motions) - 1, 0))
    j = None if keep_slider else slider_of(scene, it)
    updated = _drop_slider(scene, j) if j is not None else False
    it.master = it.made = ""
    if not keep_slider:
        it.slider_joint = ""
    return updated


def _drop_slider(scene, j) -> bool:
    """Remove the lift's slider joint. It moves nothing and nothing rides on it: its two empties and its row go
    without ``joints.remove``'s CAD pose and coupling rewrite (task 0688: at a slider of 50 % that took the whole-model
    way, 3 scene updates on a Delete). A joint someone made carry or follow something goes through ``joints.remove``
    (True: it updated the scene)."""
    from . import animation
    if (j.frame is None or j.motion is None or joints.members(j) or joints.riders(scene, j)
            or joints.followers(scene, j) or animation.has_keys(scene)):
        joints.remove(scene, j)
        return True
    s = scene.fresing
    for ob in (j.motion, j.frame):
        bpy.data.objects.remove(ob, do_unlink=True)
    idx = next(i for i, x in enumerate(s.joints) if x == j)
    s.joints.remove(idx)
    s.joints_index = min(s.joints_index, len(s.joints) - 1)
    return False


def _held_rows(scene, crane: str, lms: dict, name: str, pr: MM.Proposal) -> list:
    """The crane's joints none of its lead motions move, held at the lift's start values by its first lead motion:
    the master's 0 % puts them back where the lift was worked out (a slew moved by hand, another lift on the cranes)."""
    first = min(lms, key=lambda n: min((r.start for r in pr.seq.rows if r.child == (crane, n)), default=1e9))
    if name != first:
        return []
    moved = {r.joint for lm in lms.values() for r in lm.rows}
    out = []
    for joint, v in sorted(pr.start_values.get(crane, {}).items()):
        if joint in moved or joints.find(scene, crane + lifting.SEP + joint) is None:
            continue
        jn, va = _to_app(scene, crane, joint, v)
        out.append(LMC.Row(jn, va, va, 0.0, 100.0, "LINEAR", 1))
    return out


def write(scene, it, lift: MM.Lift, pr: MM.Proposal, poses, gear: dict | None = None) -> None:
    """Write a proposal into the project – ONE scene update at its end (task 0688; a first Propose's new slider joint
    adds its own). The parts stay on their hang empties: ``drive`` writes the new table into the same drivers and
    ``attach`` touches only a part not on its empty yet. ``gear``: ``lifting_multi_gear.before``."""
    _remove_generated(scene, it, keep_slider=True)
    for k, vals in pr.start_values.items():                      # the joints where the lift starts (slew stops)
        lifting.set_values(scene, _crane(scene, k), vals)
    names = {}
    sj = slider_of(scene, it)
    # task 0688: a first Propose makes its slider joint in a joint batch whose one scene update on the way out also
    # takes the drivers and the parts on their hang empties (one relations rebuild, not two)
    batch = joints._batch(scene, objs=[_anchor(scene, it)]) if sj is None else contextlib.nullcontext()
    with batch, lead_motions.quiet():
        for crane, lms in pr.machines.items():
            for name, lm in lms.items():
                rows = []
                for r in lm.rows:
                    jn, v0 = _to_app(scene, crane, r.joint, r.v0)
                    _jn, v1 = _to_app(scene, crane, r.joint, r.v1)
                    rows.append(LMC.Row(jn, v0, v1, r.start, r.end, r.easing, r.stage))
                rows += _held_rows(scene, crane, lms, name, pr)
                m = lead_motions.add(scene, f"{crane} · {name}", rows, seconds=float(lm.seconds))
                m.in_menu = False
                m.made_by = it.uid
                names[(crane, name)] = m.name
        sj = sj or _slider_joint(scene, it, batched=True)
        rows = [LMC.ChildRow(names[r.child], r.start, r.end, r.child_from, r.child_to, r.easing, r.stage)
                for r in pr.seq.rows]
        rows.append(LMC.Row(sj.name, 0.0, 1.0, 0.0, 100.0, "LINEAR", 1))
        master = lead_motions.add(scene, it.name, rows, seconds=float(pr.seq.seconds),
                                  description=f"The multi-crane lift {it.name}: every crane and the load together")
        master.made_by = it.uid
        lead_motions.set_stops(master, LMC.stops_at_events(pr.seq, ends=True))
        it.master = master.name
        it.poses = json.dumps(MM.plan_to_data(poses))
        it.lowered = json.dumps({k: float(v) for k, v in pr.lowered.items()})
        it.made = f"{_fingerprint(scene, it)}:{len(names)}"
        from . import lifting_multi_sets as S
        S.draw_spreaders(scene, it)             # a gear-window set's spreaders, drawn at rest (bodies 1, 2 …)
        T.drive(scene, it, lift, pr, update=False)
        from . import lifting_multi_gear as MG
        MG.draw(scene, it, lift, gear, pr.start_values)      # task 0813: what hangs in the hooks, legs, shackles
    master.position = 0.0
    lead_motions.apply(scene, master, 0.0)
    lifting._update()
    _look(scene, it)


def _anchor(scene, it):
    """The empty the slider joint sits on: tagged, never driven, at the origin (a joint needs something to sit on;
    not a crane's root, so taking a crane out leaves the slider)."""
    ob = next((o for o in T.tagged(it) if o.name.startswith(ANCHOR)), None)
    if ob is None:
        ob = bpy.data.objects.new(ANCHOR + it.name, None)
        ob.empty_display_size = 0.01
        ob.hide_render = True
        ob.hide_select = True
        ob.hide_viewport = True
        ob[TAG] = it.uid
        scene.collection.objects.link(ob)
    return ob


def _slider_joint(scene, it, batched: bool = False):
    """The slider's joint (``batched``: the caller holds a ``joints._batch`` open round it)."""
    base = _anchor(scene, it)
    with contextlib.nullcontext() if batched else joints._batch(scene, objs=[base]):
        j = joints.create(scene, "SLIDE", [], None, None, name=it.name + SLIDER, base=base, stack=False,
                          allow_empty=True, frame_world=Matrix.Identity(4))
    j.motion[TAG] = it.uid
    j.use_limits = False
    it.slider_joint = j.name
    return j


# ---------------------------------------------------------------------------------------------------------------------
# check, rename, delete

def check(scene, it) -> MM.Checked:
    """The lift's check (0609 ``Lift.check``): events (named by the user's names), bands, worst moments. The events
    become the master slider's stops."""
    import time
    t0 = time.perf_counter()
    lift = core_lift(scene, it)
    if lift.plan is None:
        raise MM.LiftError("Propose the lift first: there is nothing to check yet.")
    from . import lifting_multi_sea
    lift.sea = lifting_multi_sea.sea_of(scene, it)
    ck = lift.check()
    # Follow the same played joints as each hook's load check. A shared
    # beam does not hang rigidly from either block.
    from . import lifting_room
    for name, found in ck.worst.items():
        times = lift.keys() + [t for t, _ in found.moments]
        room = lifting_room.check(scene, _crane(scene, name), None,
                                  lambda t, key=name: lift.joint_values(t)[key], times, slider=True)
        if room is None:
            continue
        room.words = f"{name} – {room.words}"
        found.worst[room.id] = room
        ck.rows[name] = MM.ordered(found.worst)
        if room.t is not None:
            found.moments.append((room.t, room.status))
            found.moments.sort()
            ck.events.append(LMC.Event(float(room.t), f"{name} hook room", {"id": f"room:{name}"}))
        ck.problems.append(room.words)
    ck.events.sort(key=lambda e: e.at)
    have = {e.event: e.name for e in it.events}
    it.events.clear()
    for e in ck.events:
        x = it.events.add()
        x.event = e.data.get("id", e.name)
        x.name = have.get(x.event, e.name)
    lift.names = {e.event: e.name for e in it.events}
    master = master_of(scene, it)
    lead_motions.set_stops(master, LMC.stops_at_events(
        LMC.Sequence(it.name, [], [LMC.Event(e.at, have.get(e.data.get("id", ""), e.name), e.data) for e in ck.events]),
        ends=True))
    it.found = json.dumps({"events": [{"at": e.at, "id": e.data.get("id", ""), "name": e.name} for e in ck.events],
                           "bands": [[b.start, b.end, b.most_kg, b.words] for b in ck.bands],
                           "problems": list(ck.problems), "notes": list(ck.notes)}, default=float)
    TIMING.update(check_s=time.perf_counter() - t0)
    return ck


def rename_event(scene, it, event_id: str, name: str) -> None:
    """The user's words for an event (pick 6), kept by its id; the master's stop gets them too."""
    for e in it.events:
        if e.event == event_id:
            old = e.name
            e.name = name
            master = master_of(scene, it)
            try:                                 # task 0611: the stop at this event's place (two events may share
                at = next(float(x["at"]) for x in json.loads(it.found or "{}").get("events", [])   # a name)
                          if x.get("id") == event_id)
            except (StopIteration, TypeError, ValueError, KeyError, AttributeError):
                at = None
            stops = list(master.stops) if master is not None else []
            if at is not None and stops:
                st = min(stops, key=lambda s: abs(s.at - at))
                if abs(st.at - at) < 0.05:
                    st.name = name
                    return
            for st in stops:
                if st.name == old:
                    st.name = name
                    break
            return
    raise KeyError(event_id)


def remove(scene, it) -> None:
    """Delete the lift: its lead motions, the slider joint, the hang empties and the constraints go; the load is back
    where it stood (pick 1)."""
    _forget(it)
    T.detach(scene, it)
    # task 0688: the lift's own objects go first (all but the slider joint's own empties), so the one scene update the
    # joint's removal makes covers them too – no second update (~3 s each on 100,000 objects)
    j = slider_of(scene, it)
    T.remove_objects(scene, it, keep=(j.motion, j.frame) if j is not None else ())
    updated = _remove_generated(scene, it)      # (the slider goes with them: one update below)
    L = lifts(scene)
    L.remove(next(i for i, x in enumerate(L) if x.uid == it.uid))
    lifting.plan(scene).multi_index = max(0, min(lifting.plan(scene).multi_index, len(L) - 1))
    if not updated:
        lifting._update()


def load_matrix(scene, it, body: int = 0) -> np.ndarray:
    """A hang empty's world matrix now (tests)."""
    return T.load_matrix(scene, it, body)


hang_empty = T.hang_empty
readout = T.readout                     # the share bars at a slider %, from the table (fast: the drop-down, 0611)
remake = T.remake


def moment(scene, it, pct: float):
    """The exact numbers at ``pct`` (0609 ``lift.moment(p, exact=True)``): 0611 shows them when the slider stops."""
    return core_lift(scene, it).moment(float(pct), exact=True)


# ---------------------------------------------------------------------------------------------------------------------
# hooks: a crane taken out, a model update, a reopen, the master deleted in the editor

def crane_removed(scene, crane) -> None:
    """A crane of a lift was taken out of the plan (``lifting.remove``): the lift stays and says so, plays nothing (its
    load stands at rest); its generated motions stay until Propose / Delete."""
    for it in lifts(scene):
        if any(r.crane == crane.name for r in it.cranes):
            T.detach(scene, it)
            from . import lifting_multi_gear
            lifting_multi_gear.remove(it)       # task 0813: no slings left in the air


def load_removed(scene, load) -> None:
    """The load of a lift was taken out of the plan: its slings go, the lift says so."""
    from . import lifting_multi_gear
    for it in lifts(scene):
        if it.load == load.name:
            lifting_multi_gear.remove(it)


def before_model_update(scene) -> None:
    """A model update measures the loads at rest: every lift's load comes off its hang empty first."""
    for it in lifts(scene):
        T.detach(scene, it)


def after_model_update(scene) -> None:
    """The load's parts may be new objects: the Child Of goes on them, and the table is made again (the load or a
    crane may have moved)."""
    for it in lifts(scene):
        if it.made and master_of(scene, it) is not None and not any(
                _crane(scene, r.crane) is None for r in it.cranes):
            T.attach(scene, it)
            lifting._update()                   # the new parts' places on the hang before the table measures
            T.schedule(scene, it)


def after_load(scene) -> None:
    """After a reopen: the drivers came with the file (the load plays at once); the share bars' table is made again by
    a job. Not in a background Blender (the render queue, the PC check): nothing draws the bars there."""
    if bpy.app.background:
        return
    for it in lifts(scene):
        _forget(it)
        if it.made and master_of(scene, it) is not None:
            T.schedule(scene, it)


def master_question(scene, lm) -> str:
    """Delete in the lead-motion editor on a lift's master asks this first (lead's answer 4); '' for any other."""
    it = by_uid(scene, getattr(lm, "made_by", ""))
    if it is None or master_of(scene, it) is None or master_of(scene, it).name != lm.name:
        return ""
    return (f"This deletes the multi-crane lift “{it.name}”: its cranes' lead motions go too and {it.load} is put back "
            "where it stood.")


def remove_master(scene, lm) -> bool:
    """The editor's Delete on a lift's master: the lift goes (True); any other lead motion: False (deleted as usual)."""
    if not master_question(scene, lm):
        return False
    remove(scene, by_uid(scene, lm.made_by))
    return True


# ---------------------------------------------------------------------------------------------------------------------
# operators (0611's window calls them; undo steps)

def _it(context, name):
    return find(context.scene, name) or (lifts(context.scene)[lifting.plan(context.scene).multi_index]
                                         if len(lifts(context.scene)) else None)


class FRESING_OT_multi_propose(bpy.types.Operator):
    """Works out each crane's lead motions and the lift's slider from the load's poses: the cranes and the load move
    together on that one slider in the Lead motions menu. Asks first when a crane's motion was changed by hand"""

    bl_idname = "fresing.multi_propose"
    bl_label = "Propose"
    bl_options = {"REGISTER", "UNDO"}

    lift: bpy.props.StringProperty(options={"HIDDEN"})

    @classmethod
    def poll(cls, context):
        return bool(len(lifts(context.scene)))

    def invoke(self, context, event):
        it = _it(context, self.lift)
        if it is not None and touched(context.scene, it) and not bpy.app.background:
            return context.window_manager.invoke_confirm(
                self, event, title=f"Propose “{it.name}” again?", confirm_text="Propose", icon="WARNING",
                message="A crane's lead motion of this lift was changed by hand: Propose works them all out again.")
        return self.execute(context)

    def execute(self, context):
        it = _it(context, self.lift)
        if it is None:
            return {"CANCELLED"}
        try:
            poses = saved_poses(it)
            if poses is None:
                lift = core_lift(context.scene, it, with_motions=False)
                poses = MM.tandem_poses(lift, lift_by=1.0)
            pr = propose(context.scene, it, poses)
        except (MM.LiftError, ValueError) as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        for w in list(pr.problems) + list(pr.notes):
            self.report({"WARNING"}, w)
        return {"FINISHED"}


class FRESING_OT_multi_check(bpy.types.Operator):
    """Finds the lift's events (off the ground, each hand-over, set down) and puts them on its slider as stops, under
    the names you gave them"""

    bl_idname = "fresing.multi_check"
    bl_label = "Check"
    bl_options = {"REGISTER", "UNDO"}

    lift: bpy.props.StringProperty(options={"HIDDEN"})

    @classmethod
    def poll(cls, context):
        return bool(len(lifts(context.scene)))

    def execute(self, context):
        it = _it(context, self.lift)
        if it is None:
            return {"CANCELLED"}
        try:
            ck = check(context.scene, it)
        except (MM.LiftError, ValueError) as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        for w in list(ck.problems):
            self.report({"WARNING"}, w)
        return {"FINISHED"}


class FRESING_OT_multi_remove(bpy.types.Operator):
    """Deletes the multi-crane lift: its slider, its cranes' lead motions and the load's hang go; the load is put
    back where it stood. The cranes stay"""

    bl_idname = "fresing.multi_remove"
    bl_label = "Delete multi-crane lift"
    bl_options = {"REGISTER", "UNDO"}

    lift: bpy.props.StringProperty(options={"HIDDEN"})

    @classmethod
    def poll(cls, context):
        return bool(len(lifts(context.scene)))

    def invoke(self, context, event):
        it = _it(context, self.lift)
        if it is None or bpy.app.background:
            return self.execute(context)
        return context.window_manager.invoke_confirm(
            self, event, title=f"Delete “{it.name}”?", confirm_text="Delete", icon="WARNING",
            message=f"Its cranes' lead motions go too and {it.load} is put back where it stood.")

    def execute(self, context):
        it = _it(context, self.lift)
        if it is None:
            return {"CANCELLED"}
        remove(context.scene, it)
        return {"FINISHED"}


CLASSES = (FRESING_OT_multi_propose, FRESING_OT_multi_check, FRESING_OT_multi_remove)
