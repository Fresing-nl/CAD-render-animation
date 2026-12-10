"""Multi-crane lifts in the project – PREP 0610 PROTOTYPE (branch prep/0610-multi-crane-app, never merged).

Study 0573 picks 1 (a lift item), 4 (played live), 6 (events found, renamed), 13 (the master slider in the drop-down
and the Client view) on 0609's core (``core/lifting_multi.py``, ``MM`` below).

What this prototype proves (``tests/test_lifting_multi_app.py``):

* **The item** ``scene.fresing.lifting.multi_lifts`` (``props.FRMultiLift``) holds only choices: the cranes with their
  tandem limit + who, which crane holds which lift point, the limits + who, the load's poses (``MM.plan_to_data``), the
  users' event names. Everything else is worked out again from them, or is a lead motion the user may edit.
* **The core lift from the project** (``core_lift``): each placed crane as ``MM.Crane`` (its file, charts, the root's
  place, 0348's ``Plan`` numbers), the load at rest (mass x contingency, CoG, supports = the bottom corners of its
  box), one ``MM.Hold`` per held lift point. After a reopen the lead motions are read back from the project (app
  units -> the file's degrees / mm) and the plan from the saved poses – no Propose.
* **Propose** writes each crane's lead motions (one per phase, in_menu off, ``made_by`` = the lift's id) and ONE
  master lead motion = the lift's slider: a LEAD row per crane phase + one JOINT row on a joint that moves nothing
  ("<lift> · slider", 0 -> 1 m over 0 -> 100 %). The crane joints go to ``pr.start_values``.
* **The load follows the slider without Python per frame**: an empty "FR multi hang <lift>" carries the load's parts
  (Child Of, identity inverse – 0232's way); its location and rotation are **table drivers** on the slider joint's
  value (``joints._table_driver``, as a spool follows its cable), the table = the PLAYED hang (``lift.moment``) at the
  proposal's keys and every 1 %. So the drop-down's slider, ▶, a Lead motion step, Build, the render queue and the
  Client view all move the load by Blender's own drivers (files work with scripts off).
* **Check** finds the events; their stops go on the master slider under the user's names (kept by event id).
* **Delete** takes the lift's lead motions, the slider joint, the empty and the constraints away: the load is back
  where it stood.
"""

from __future__ import annotations

import hashlib
import json
import math
import uuid

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

from ..core import lead_motions as LMC
from ..core import lifting_multi as MM
from . import joints, lead_motions, lifting

HANG = "FR multi hang "
CON = "FR multi hang"
TAG = "fr_multi_lift"                  # on the hang empty and the slider joint's motion: the lift's uid
SLIDER = " · slider"
STEP = 1.0                             # % between the table's samples (plus the proposal's keys)
TIMING: dict = {}                      # the last call's times (tests, the report)


# ---------------------------------------------------------------------------------------------------------------------
# the item

def lifts(scene):
    return lifting.plan(scene).multi_lifts


def find(scene, name: str):
    return lifts(scene).get(name) if name else None


def add(scene, load, cranes, name: str = ""):
    """A new multi-crane lift of ``load`` (an FRLiftLoad) on ``cranes`` (FRLiftCrane, 1–3; 4+ refused in words)."""
    if len(cranes) >= 4:
        raise ValueError(MM.refused_words(len(cranes)))
    it = lifts(scene).add()
    base = name or f"Lift {load.name}"
    names = {x.name for x in lifts(scene)} | {m.name for m in scene.fresing.lead_motions}
    it.name = base if base not in names else f"{base} 2"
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


# ---------------------------------------------------------------------------------------------------------------------
# the core lift from the project

def core_crane(scene, row, load) -> MM.Crane:
    from . import lifting_path
    c = _crane(scene, row.crane)
    if c is None or c.root is None:
        raise MM.LiftError(f"“{row.crane}” is no longer in the lifting plan: put it back, or take it out of the lift.")
    data = lifting.item_at(lifting.path_of(c)).data
    plan = lifting_path.numbers(scene, c, load, clearance=False)
    plan.hung = False                                # the lift's own legs, not a single-crane hang
    return MM.Crane(c.name, data, lifting.charts_of(c), world=np.array(lifting._rest_matrix(c.root)), plan=plan,
                    start=lifting.values(scene, c), limit=(row.limit / 100.0) if row.limit > 0 else None,
                    limit_by=row.limit_by)


def _rest_box(load):
    """The load's box at rest: 8 corners (world, m) – of its box object, or of its parts' meshes."""
    from . import lifting_rig as RG
    objs = RG.top_objects(load)
    P = []
    for ob in objs:
        for o in [ob] + [x for x in ob.children_recursive if x.type == "MESH"]:
            if o.type != "MESH":
                continue
            M = _rest_world(o)
            for v in o.bound_box:
                P.append(np.array(M @ Vector(v)))
    return np.array(P) if P else np.zeros((0, 3))


def _rest_world(ob):
    """The object's place without the lift's constraint (the constraint's empty is the identity at rest)."""
    c = ob.constraints.get(CON)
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
    emp = _hang_empty_of_load(load)
    if emp is not None:                                  # the marker rides on the load: take the lift's move off
        c = np.array(emp.matrix_world.inverted() @ Vector(tuple(c)))
    return np.asarray(c, float)


def _hang_empty_of_load(load):
    from . import lifting_rig as RG
    for ob in RG.top_objects(load):
        c = ob.constraints.get(CON)
        if c is not None and c.target is not None:
            return c.target
    return None


def core_holds(scene, it, load) -> list:
    from . import lifting_rig as RG
    sling = RG.sling_of(load)
    L = RG.lengths(load, sling)
    emp = _hang_empty_of_load(load)
    inv = np.array(emp.matrix_world.inverted()) if emp is not None else np.eye(4)
    out = []
    by_name = {p.name: (p, L[i]) for i, p in enumerate(load.points)}
    for h in it.holds:
        if h.point not in by_name:
            raise MM.LiftError(f"The lift point “{h.point}” is no longer on {load.name}: pick it again in Rigging.")
        p, length = by_name[h.point]
        w = RG.point_world(p)
        w = (inv @ np.r_[w, 1.0])[:3]
        out.append(MM.Hold(h.crane, tuple(w), float(length), p.name))
    return out


def core_lift(scene, it, with_motions: bool = True) -> MM.Lift:
    load = _load(scene, it)
    ld = core_load(scene, it)
    cranes = [core_crane(scene, r, load) for r in it.cranes]
    lift = MM.Lift(it.name, ld, cranes, core_holds(scene, it, load),
                   plumb_limit=it.plumb_limit if it.plumb_limit > 0 else None, plumb_by=it.plumb_by,
                   apart_m=it.apart_m if it.apart_m > 0 else None, apart_by=it.apart_by)
    if with_motions and it.master and lead_motions.find(scene, it.master) is not None:
        machines, seq, start = from_app(scene, it)
        lift.set_motions(machines, seq, start)
        if it.poses:
            # NOTE for the brief: 0609 has no public "set the plan without proposing" – ``MM._Plan`` is private.
            lower = json.loads(it.lowered) if it.lowered else None
            lift.plan = MM._Plan(lift, MM.plan_from_data(json.loads(it.poses)), lower)
            lift._sup = None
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


def generated(scene, it) -> list:
    return [m for m in scene.fresing.lead_motions if m.made_by == it.uid]


def _fingerprint(scene, it) -> str:
    d = [LMC.to_data(lead_motions.to_core(m)) for m in generated(scene, it)]
    return hashlib.sha1(json.dumps(d, sort_keys=True, default=float).encode()).hexdigest()[:16]


def touched(scene, it) -> bool:
    """A lead motion of the lift was changed by hand since the lift wrote it (Propose again asks first)."""
    return bool(it.made) and _fingerprint(scene, it) != it.made


def from_app(scene, it) -> tuple[dict, object, dict]:
    """(machines, Sequence, start values) as the core plays them, read from the project's lead motions."""
    master = lead_motions.find(scene, it.master)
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
    import time
    t0 = time.perf_counter()
    lift = core_lift(scene, it, with_motions=False)
    pr = MM.propose(lift, poses)
    t1 = time.perf_counter()
    write(scene, it, lift, pr, poses)
    TIMING.update(propose_s=t1 - t0, write_s=time.perf_counter() - t1)
    return pr


def _remove_generated(scene, it) -> None:
    s = scene.fresing
    names = {m.name for m in generated(scene, it)}
    for i in reversed(range(len(s.lead_motions))):
        if s.lead_motions[i].name in names:
            s.lead_motions.remove(i)
    s.lead_index = min(max(s.lead_index, 0), max(len(s.lead_motions) - 1, 0))
    j = joints.find(scene, it.slider_joint) if it.slider_joint else None
    if j is not None:
        joints.remove(scene, j)
    it.master = it.slider_joint = it.made = ""


def write(scene, it, lift: MM.Lift, pr: MM.Proposal, poses) -> None:
    load = _load(scene, it)
    _detach(load)
    _remove_generated(scene, it)
    for k, vals in pr.start_values.items():                      # the joints where the lift starts (slew stops)
        c = _crane(scene, k)
        lifting.set_values(scene, c, vals)
    names = {}
    with lead_motions.quiet():
        for crane, lms in pr.machines.items():
            for name, lm in lms.items():
                rows = []
                for r in lm.rows:
                    jn, v0 = _to_app(scene, crane, r.joint, r.v0)
                    _jn, v1 = _to_app(scene, crane, r.joint, r.v1)
                    rows.append(LMC.Row(jn, v0, v1, r.start, r.end, r.easing, r.stage))
                m = lead_motions.add(scene, f"{crane} · {name}", rows, seconds=float(lm.seconds))
                m.in_menu = False
                m.made_by = it.uid
                names[(crane, name)] = m.name
        sj = _slider_joint(scene, it, lift)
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
    it.made = _fingerprint(scene, it)
    drive_load(scene, it, lift, pr)
    master.position = 0.0
    lead_motions.apply(scene, master, 0.0)


def _slider_joint(scene, it, lift):
    c = _crane(scene, it.cranes[0].crane)
    with joints._batch(scene, objs=[c.root]):
        j = joints.create(scene, "SLIDE", [], None, None, name=it.name + SLIDER, base=c.root, stack=False,
                          allow_empty=True, frame_world=Matrix.Identity(4))
    j.motion[TAG] = it.uid
    j.use_limits = False
    it.slider_joint = j.name
    return j


# ---------------------------------------------------------------------------------------------------------------------
# the load follows the slider: the played hang as a table on the slider joint

def samples(lift: MM.Lift, pr: MM.Proposal | None, step: float = STEP) -> list:
    xs = set(np.round(np.arange(0.0, 100.0 + 1e-9, step), 6).tolist())
    if pr is not None:
        for ks in pr.keys.values():
            xs.update(round(float(k), 6) for k in ks)
    for e in lift.events or ():
        xs.add(round(float(e.at), 6))
    return sorted(x for x in xs if 0.0 <= x <= 100.0)


def table(lift: MM.Lift, pr: MM.Proposal | None) -> tuple[np.ndarray, np.ndarray]:
    """(xs %, poses n x 4 x 4): the load's PLAYED pose (pick 4) at the samples."""
    import time
    t0 = time.perf_counter()
    xs = samples(lift, pr)
    Ms, bars = [], []
    for x in xs:
        m = lift.moment(x)                       # live: planar 4 ms, else the 3-D hang 25–160 ms
        Ms.append(np.asarray(m.poses[0], float))
        bars.append({c.key: (float(m.share[c.key]), _use(m, c.key), float(m.angle[c.key]),
                             _status(m, c.key)) for c in lift.cranes})
    TIMING.update(table_s=time.perf_counter() - t0, table_n=len(xs))
    return np.asarray(xs, float), np.asarray(Ms, float), bars


def _use(m, crane) -> float:
    r = m.row(crane, "TANDEM") or m.row(crane, "C1")
    return float(r.use) if r is not None and r.use is not None else float("nan")


def _status(m, crane) -> str:
    from ..core import lifting as core
    return core.worst_status([r.status for r in m.rows[crane]])


_BARS: dict = {}                     # {lift uid: (xs, bars)} – the drop-down's share bars, worked out with the table


def readout(scene, it, pct: float) -> list:
    """[(crane, share kg, use of its tandem limit (or chart), rope degrees, worst status)] at ``pct`` from the table
    (no hang worked out while the drop-down draws). [] when the table is not there yet (after a reopen: a timer makes
    it)."""
    got = _BARS.get(it.uid)
    if got is None:
        return []
    xs, bars = got
    i = int(np.clip(np.searchsorted(xs, pct), 1, len(xs) - 1))
    a, b = xs[i - 1], xs[i]
    u = 0.0 if b - a < 1e-12 else (pct - a) / (b - a)
    out = []
    for k in bars[0]:
        sa, ua, ga, st_a = bars[i - 1][k]
        sb, ub, gb, st_b = bars[i][k]
        out.append((k, sa + (sb - sa) * u, ua + (ub - ua) * u, ga + (gb - ga) * u, st_a if u < 0.5 else st_b))
    return out


def _channels(Ms: np.ndarray) -> np.ndarray:
    """n x 7: location (3) + rotation quaternion (4, w x y z, kept on one side so the table never flips)."""
    out = np.zeros((len(Ms), 7))
    prev = None
    for i, M in enumerate(Ms):
        q = Matrix(M.tolist()).to_quaternion()
        if prev is not None and prev.dot(q) < 0.0:
            q.negate()
        prev = q
        out[i, :3] = M[:3, 3]
        out[i, 3:] = (q.w, q.x, q.y, q.z)
    return out


def hang_empty(scene, it):
    name = HANG + it.name
    emp = next((o for o in bpy.data.objects if o.get(TAG) == it.uid and o.type == "EMPTY"
                and o.name.startswith(HANG)), None)
    if emp is None:
        emp = bpy.data.objects.new(name, None)
        emp.empty_display_type = "PLAIN_AXES"
        emp.empty_display_size = 0.01
        emp.hide_render = True
        emp.hide_select = True
        emp[TAG] = it.uid
        scene.collection.objects.link(emp)
    emp.rotation_mode = "QUATERNION"
    return emp


def drive_load(scene, it, lift: MM.Lift, pr: MM.Proposal | None) -> None:
    xs, Ms, bars = table(lift, pr)
    _BARS[it.uid] = (xs, bars)
    ch = _channels(Ms)
    emp = hang_empty(scene, it)
    j = joints.find(scene, it.slider_joint)
    src = j.motion
    ad = emp.animation_data or emp.animation_data_create()
    for fc in list(ad.drivers):
        ad.drivers.remove(fc)
    for k, (path, index) in enumerate([("location", 0), ("location", 1), ("location", 2),
                                       ("rotation_quaternion", 0), ("rotation_quaternion", 1),
                                       ("rotation_quaternion", 2), ("rotation_quaternion", 3)]):
        fc = emp.driver_add(path, index)
        joints._table_driver(fc, src, joints.Map(xs=xs / 100.0, ys=ch[:, k]), joints.BIAS)
    _attach(scene, _load(scene, it), emp)
    lifting._update()


def _attach(scene, load, emp) -> None:
    from . import lifting_rig as RG
    for ob in RG.top_objects(load):
        c = ob.constraints.get(CON) or ob.constraints.new("CHILD_OF")
        c.name = CON
        c.target = emp
        c.set_inverse_pending = False
        c.inverse_matrix = Matrix.Identity(4)


def _detach(load) -> None:
    from . import lifting_rig as RG
    if load is None:
        return
    for ob in RG.top_objects(load):
        c = ob.constraints.get(CON)
        if c is not None:
            ob.constraints.remove(c)


# ---------------------------------------------------------------------------------------------------------------------
# check, rename, delete

def check(scene, it) -> MM.Checked:
    """The lift's check (0609 ``Lift.check``): events (named by the user's names), bands, worst moments. The events
    become the master slider's stops."""
    import time
    t0 = time.perf_counter()
    lift = core_lift(scene, it)
    ck = lift.check()
    have = {e.event: e.name for e in it.events}
    it.events.clear()
    for e in ck.events:
        x = it.events.add()
        x.event = e.data.get("id", e.name)
        x.name = have.get(x.event, e.name)
    lift.names = {e.event: e.name for e in it.events}
    master = lead_motions.find(scene, it.master)
    lead_motions.set_stops(master, LMC.stops_at_events(
        LMC.Sequence(it.name, [], [LMC.Event(e.at, have.get(e.data.get("id", ""), e.name), e.data) for e in ck.events]),
        ends=True))
    it.found = json.dumps({"events": [{"at": e.at, "id": e.data.get("id", ""), "name": e.name} for e in ck.events],
                           "bands": [[b.start, b.end, b.most_kg, b.words] for b in ck.bands],
                           "problems": list(ck.problems), "notes": list(ck.notes)}, default=float)
    TIMING.update(check_s=time.perf_counter() - t0)
    return ck


def rename_event(scene, it, event_id: str, name: str) -> None:
    for e in it.events:
        if e.event == event_id:
            old = e.name
            e.name = name
            master = lead_motions.find(scene, it.master)
            for st in master.stops if master is not None else ():
                if st.name == old:
                    st.name = name
            return
    raise KeyError(event_id)


def remove(scene, it) -> None:
    """Delete the lift: its lead motions, the slider joint, the hang empty and the constraints go; the load is back
    where it stood (pick 1)."""
    load = _load(scene, it)
    _detach(load)
    _remove_generated(scene, it)
    for o in [o for o in bpy.data.objects if o.get(TAG) == it.uid and o.name.startswith(HANG)]:
        bpy.data.objects.remove(o, do_unlink=True)
    L = lifts(scene)
    L.remove(list(L).index(it))
    lifting._update()


def load_matrix(scene, it) -> np.ndarray:
    """The hang empty's world matrix now (tests)."""
    emp = hang_empty(scene, it)
    return np.array(emp.matrix_world)
