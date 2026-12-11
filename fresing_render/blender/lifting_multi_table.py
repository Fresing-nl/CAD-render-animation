"""Multi-crane lifts (task 0610, piece B): the load follows the lift's master slider by a TABLE.

The played hang (0609's ``Lift.moment``, pick 4: the load hangs where the cranes put it) is worked out at the
proposal's keys, the events and every 1 % of the slider, and written as **table drivers** on the lift's slider joint
(``joints._table_driver``, as a drum follows its cable): an empty "FR multi hang <lift>" per load body carries that
body's parts (Child Of, identity inverse – 0232's way), its 3 location + 4 rotation channels follow the slider joint's
value. So the drop-down's slider, ▶, a Lead motion step, Build, the render queue and the Client view all move the load
by Blender's own drivers, with scripts off (simple expressions only) – never Python per frame.

The share bars of the drop-down (``readout``) come from the same table (a module cache, made again after a reopen):
nothing works out a hang while drawing.
"""

from __future__ import annotations

import time

import bpy
import numpy as np
from mathutils import Matrix

from ..core import lifting_multi as MM
from . import joints, lifting

HANG = "FR multi hang "
CON = "FR multi hang"
TAG = "fr_multi_lift"                  # on the hang empties, the anchor and the slider joint's motion: the lift's uid
STEP = 1.0                             # % between the table's samples (plus the proposal's keys and the events)
TIMING: dict = {}                      # the last table's times (tests, the report)
_BARS: dict = {}                       # {lift uid: (xs, bars)} – the share bars, worked out with the table

CHANNELS = (("location", 0), ("location", 1), ("location", 2),
            ("rotation_quaternion", 0), ("rotation_quaternion", 1), ("rotation_quaternion", 2),
            ("rotation_quaternion", 3))


def forget(uid: str | None = None) -> None:
    """Drop the cached share bars (all, or one lift's)."""
    if uid is None:
        _BARS.clear()
    else:
        _BARS.pop(uid, None)


def samples(lift: MM.Lift, pr: MM.Proposal | None, step: float = STEP) -> list:
    xs = set(np.round(np.arange(0.0, 100.0 + 1e-9, step), 6).tolist())
    if pr is not None:
        for ks in pr.keys.values():
            xs.update(round(float(k), 6) for k in ks)
    for e in lift.events or ():
        xs.add(round(float(e.at), 6))
    return sorted(x for x in xs if 0.0 <= x <= 100.0)


def _use(m, crane) -> float:
    r = m.row(crane, "TANDEM") or m.row(crane, "C1")
    return float(r.use) if r is not None and r.use is not None else float("nan")


def _status(m, crane) -> str:
    from ..core import lifting as core
    return core.worst_status([r.status for r in m.rows[crane]])


def sample(lift: MM.Lift, x: float):
    """One sample: (the bodies' poses 4 x 4, {crane: (share kg, use, rope °, status)})."""
    m = lift.moment(x)                       # live: planar ~4 ms, else the 3-D hang 25–160 ms
    poses = [np.asarray(P, float) for P in m.poses]
    bars = {c.key: (float(m.share[c.key]), _use(m, c.key), float(m.angle[c.key]), _status(m, c.key))
            for c in lift.cranes}
    return poses, bars


def table(lift: MM.Lift, pr: MM.Proposal | None):
    """(xs %, poses n x bodies x 4 x 4, bars): the load's PLAYED pose (pick 4) at the samples."""
    t0 = time.perf_counter()
    xs = samples(lift, pr)
    Ms, bars = [], []
    for x in xs:
        poses, b = sample(lift, x)
        Ms.append(poses)
        bars.append(b)
    TIMING.update(table_s=time.perf_counter() - t0, table_n=len(xs))
    return np.asarray(xs, float), np.asarray(Ms, float), bars


def readout(scene, it, pct: float) -> list:
    """[(crane, share kg, use of its tandem limit (or chart), rope degrees, worst status)] at ``pct`` from the table
    (no hang worked out while the drop-down draws). [] when the table is not there yet (after a reopen: a job makes
    it)."""
    got = _BARS.get(it.uid)
    if got is None:
        return []
    xs, bars = got
    if len(xs) < 2:
        return [(k, *v) for k, v in bars[0].items()] if bars else []
    i = int(np.clip(np.searchsorted(xs, pct), 1, len(xs) - 1))
    a, b = xs[i - 1], xs[i]
    u = 0.0 if b - a < 1e-12 else min(max((pct - a) / (b - a), 0.0), 1.0)
    out = []
    for k in bars[0]:
        sa, ua, ga, st_a = bars[i - 1][k]
        sb, ub, gb, st_b = bars[i][k]
        out.append((k, sa + (sb - sa) * u, ua + (ub - ua) * u, ga + (gb - ga) * u, st_a if u < 0.5 else st_b))
    return out


def ready(it) -> bool:
    """The share bars are there (False after a reopen until the table was made again)."""
    return it.uid in _BARS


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


def tagged(it) -> list:
    """Every object the lift made (hang empties, the slider's anchor)."""
    return [o for o in bpy.data.objects if o.get(TAG) == it.uid]


def hang_empties(scene, it) -> list:
    """The hang empties of the lift, body 0 first (the load), then its spreaders."""
    out = [o for o in tagged(it) if o.type == "EMPTY" and o.name.startswith(HANG)]
    return sorted(out, key=lambda o: int(o.get("fr_multi_body", 0)))


def hang_empty(scene, it, body: int = 0):
    for o in hang_empties(scene, it):
        if int(o.get("fr_multi_body", 0)) == body:
            o.rotation_mode = "QUATERNION"
            return o
    name = HANG + it.name + (f" {body}" if body else "")
    emp = bpy.data.objects.new(name, None)
    emp.empty_display_type = "PLAIN_AXES"
    emp.empty_display_size = 0.01
    emp.hide_render = True
    emp.hide_select = True
    emp[TAG] = it.uid
    emp["fr_multi_body"] = int(body)
    scene.collection.objects.link(emp)
    emp.rotation_mode = "QUATERNION"
    return emp


def write_drivers(scene, it, xs, Ms) -> None:
    """The table as 7 drivers per body on the slider joint's value (``Ms``: n x bodies x 4 x 4)."""
    from . import lifting_multi as ML
    j = ML.slider_of(scene, it)
    if j is None:
        raise MM.LiftError(f"The slider of {it.name} is gone: Propose again.")
    src = j.motion
    for b in range(Ms.shape[1]):
        ch = _channels(Ms[:, b])
        emp = hang_empty(scene, it, b)
        ad = emp.animation_data or emp.animation_data_create()
        for fc in list(ad.drivers):
            ad.drivers.remove(fc)
        for k, (path, index) in enumerate(CHANNELS):
            fc = emp.driver_add(path, index)
            joints._table_driver(fc, src, joints.Map(xs=xs / 100.0, ys=ch[:, k]), joints.BIAS)


def drive(scene, it, lift: MM.Lift, pr: MM.Proposal | None = None) -> None:
    """Work the table out now and write it: drivers, the parts on their empties, the share bars."""
    xs, Ms, bars = table(lift, pr)
    _BARS[it.uid] = (xs, bars)
    write_drivers(scene, it, xs, Ms)
    attach(scene, it)
    lifting._update()


def attach(scene, it) -> None:
    """Every body's parts Child Of its hang empty (identity inverse: the empty is the identity at rest)."""
    from . import lifting_multi as ML
    for b, objs in enumerate(ML.body_objects(scene, it)):
        emp = hang_empty(scene, it, b)
        for ob in objs:
            c = ob.constraints.get(CON) or ob.constraints.new("CHILD_OF")
            c.name = CON
            c.target = emp
            c.set_inverse_pending = False
            c.inverse_matrix = Matrix.Identity(4)


def detach_objects(objs) -> None:
    for ob in objs:
        c = ob.constraints.get(CON)
        if c is not None:
            ob.constraints.remove(c)


def detach(scene, it) -> None:
    """Take every body's parts off the lift: they stand where they stood at rest."""
    from . import lifting_multi as ML
    for objs in ML.body_objects(scene, it):
        detach_objects(objs)


def remove_objects(scene, it) -> None:
    for o in tagged(it):
        bpy.data.objects.remove(o, do_unlink=True)
    forget(it.uid)


def remake(scene, it) -> bool:
    """The table and the drivers again from the project (after a reopen, a touch-up, a model update). False (and
    nothing changed) when the lift cannot be played (its problem says why)."""
    from . import lifting_multi as ML
    try:
        lift = ML.core_lift(scene, it)
    except MM.LiftError:
        return False
    if lift.plan is None:
        return False
    drive(scene, it, lift, None)
    return True


def schedule(scene, it) -> None:
    """Make the table again soon (a job; in a background Blender at once)."""
    remake(scene, it)


def load_matrix(scene, it, body: int = 0) -> np.ndarray:
    """A hang empty's world matrix now (tests)."""
    return np.array(hang_empty(scene, it, body).matrix_world)
