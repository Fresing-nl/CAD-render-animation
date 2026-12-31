"""Multi-crane lifts (task 0610, piece B): the load follows the lift's master slider by a TABLE.

The played hang (0609's ``Lift.moment``, pick 4: the load hangs where the cranes put it) is worked out at the
proposal's keys, the bars' ends, the events and every 1 % of the slider, and written as **table drivers** on the
lift's slider joint (``joints._table_driver``, as a drum follows its cable): an empty "FR multi hang <lift>" per load
body carries that body's parts (Child Of, identity inverse – 0232's way), its 3 location + 4 rotation channels follow
the slider joint's value. So the drop-down's slider, ▶, a Lead motion step, Build, the render queue and the Client view
all move the load by Blender's own drivers, with scripts off (simple expressions only) – never Python per frame.

**Refinement:** where the straight line between two samples would put the load's points (its CoG, its supports, its
lift points – per body) more than ``REFINE_M`` off the hang, a sample half way is added (a few rounds, at most
``REFINE_MAX`` extra samples). Where to look is told by the samples themselves (how far each one is off the line
between its neighbours), so a smooth lift costs no extra sample.

**The job:** the table costs 0.3–4.2 s (study 0573, ``tasks/0610_prep/measure_table.txt``), so outside Propose it is
worked out a few samples at a time from a ``bpy.app.timers`` timer (``step`` – a plain function the tests call):
after a reopen, a touch-up (``refresh_if_stale``) and a model update. A timer, not a modal operator: it needs no
window (a reopen's ``load_post``) and it is no button (the Client view's lock and the usage tracker never see it). The
job looks its lift up again by scene name and uid at every step: a lift deleted, or another project opened, stops it.
The drivers of the last table stay meanwhile – the load still moves, a little off. In a background Blender (tests,
the queue) everything is worked out at once.

The share bars of the drop-down (``readout``) come from the same table (a module cache, made again after a reopen):
nothing works out a hang while drawing.
"""

from __future__ import annotations

import hashlib
import json
import math
import time

import bpy
import numpy as np
from mathutils import Matrix, Quaternion

from ..core import lifting_multi as MM
from . import joints, lifting

HANG = "FR multi hang "
CON = "FR multi hang"
TAG = "fr_multi_lift"                  # on the hang empties, the anchor and the slider joint's motion: the lift's uid
STEP = 1.0                             # % between the table's samples (plus the bars' ends, the keys and the events)
COARSE = 5.0                           # % between the samples of the quick table Propose writes for a slow lift
INLINE_S = 1.0                         # s: a table expected to take longer is made by the job after Propose
REFINE_M = 0.0005                      # m: a sample half way where the straight line is further off than this
REFINE_ROUNDS = 4                      # halvings at most
REFINE_MAX = 300                       # extra samples at most
PER_STEP = 10                          # samples per job step …
STEP_BUDGET_S = 0.05                   # … or fewer when they take longer than this (the 3-D hang: 25–160 ms each)
TICK_S = 0.01                          # s between two job steps
TIMING: dict = {}                      # the last table's times (tests, the report)
_BARS: dict = {}                       # {lift uid: (xs, bars, key)} – the share bars, worked out with the table
_PLAN: dict = {}                       # task 0611: {lift uid: {crane: the plan's share kg per sample}} (the dashed line)
_S: dict = {"job": None, "queue": [], "timer": False, "errors": {}}

CHANNELS = (("location", 0), ("location", 1), ("location", 2),
            ("rotation_quaternion", 0), ("rotation_quaternion", 1), ("rotation_quaternion", 2),
            ("rotation_quaternion", 3))


def forget(uid: str | None = None) -> None:
    """Drop the cached share bars (all, or one lift's)."""
    if uid is None:
        _BARS.clear()
        _PLAN.clear()
    else:
        _BARS.pop(uid, None)
        _PLAN.pop(uid, None)


# ---------------------------------------------------------------------------------------------------------------------
# the table (no Blender data: the core lift only)

def samples(lift: MM.Lift, pr: MM.Proposal | None, step: float = STEP) -> list:
    """The slider positions (%) of the table: every ``step``, the bars' ends and events (``Lift.keys``) and the
    proposal's keys."""
    xs = set(np.round(np.arange(0.0, 100.0 + 1e-9, step), 6).tolist())
    if pr is not None:
        for ks in pr.keys.values():
            xs.update(round(float(k), 6) for k in ks)
    try:
        xs.update(round(float(k), 6) for k in lift.keys())
    except (AttributeError, TypeError, ValueError):
        pass
    for e in lift.events or ():
        xs.add(round(float(e.at), 6))
    return sorted(x for x in xs if 0.0 <= x <= 100.0)


def _use(m, crane) -> float:
    """The bar's use: of the crane's tandem limit, or of its chart when no limit was entered (task 0688: the TANDEM row
    is always there, with no use without a limit – the chart's C1 must then be read)."""
    for cid in ("TANDEM", "C1"):
        r = m.row(crane, cid)
        if r is not None and r.use is not None and math.isfinite(float(r.use)):
            return float(r.use)
    return float("nan")


def _status(m, crane) -> str:
    from ..core import lifting as core
    return core.worst_status([r.status for r in m.rows[crane]])


def sample(lift: MM.Lift, x: float):
    """One sample: (the bodies' poses 4 x 4, {crane: (share kg, use, rope °, status)})."""
    m = lift.moment(x)                       # live: planar ~4 ms, else the 3-D hang 25–160 ms
    poses = [np.asarray(P, float) for P in m.poses]
    plan = getattr(m, "plan_share", None) or {}
    # task 0611: the plan's share as a 5th number (the window's dashed line); ``_write`` keeps it apart in ``_PLAN``, so
    # ``_BARS`` keeps its four numbers for its readers (the drop-down, the 3D page)
    bars = {c.key: (float(m.share[c.key]), _use(m, c.key), float(m.angle[c.key]), _status(m, c.key),
                    float(plan.get(c.key, float("nan"))))
            for c in lift.cranes}
    return poses, bars


def core_points(lift: MM.Lift) -> list:
    """Per body: the points (k x 3, world at rest) the refinement watches – the hang empty's origin (the translation
    the drivers carry), its CoG, its lift points and leg ends, and for the load its supports (its far corners: a turn
    shows at the ends of a long load)."""
    n = len(getattr(lift, "bodies", None) or [None])
    pts = [[(0.0, 0.0, 0.0)] for _ in range(n)]
    for b, body in enumerate(getattr(lift, "bodies", None) or []):
        pts[b].append(body.cog)
    if len(pts[0]) == 1:
        pts[0].append(lift.load.cog)
    pts[0] += [s.point for s in lift.load.supports]
    for h in lift.holds:
        if 0 <= int(h.body) < n:
            pts[int(h.body)].append(h.point)
    for lk in getattr(lift, "links", None) or ():
        for b, p in (lk.top, lk.bottom):
            if 0 <= int(b) < n:
                pts[int(b)].append(p)
    return [np.asarray(p, float).reshape(-1, 3) for p in pts]


def _channels(Ms: np.ndarray) -> np.ndarray:
    """n x 7: location (3) + rotation quaternion (4, w x y z, kept on one side so the table never flips)."""
    out = np.zeros((len(Ms), 7))
    prev = None
    for i, M in enumerate(Ms):
        q = Matrix(np.asarray(M).tolist()).to_quaternion()
        if prev is not None and prev.dot(q) < 0.0:
            q.negate()
        prev = q
        out[i, :3] = np.asarray(M)[:3, 3]
        out[i, 3:] = (q.w, q.x, q.y, q.z)
    return out


def _quat_side(q: np.ndarray, ref: np.ndarray) -> np.ndarray:
    return -q if float(np.dot(q, ref)) < 0.0 else q


def _pose_of(ch: np.ndarray) -> np.ndarray:
    """A 4 x 4 from one row of 7 channels, as Blender draws it (the quaternion normalised)."""
    M = np.eye(4)
    M[:3, :3] = np.array(Quaternion(tuple(ch[3:])).normalized().to_matrix())
    M[:3, 3] = ch[:3]
    return M


def _off(Ma, Mb, Mm, u: float, pts) -> float:
    """How far (m) the table's straight line at ``u`` between the samples ``Ma`` / ``Mb`` (bodies x 4 x 4) puts the
    watched points from where the hang ``Mm`` has them."""
    worst = 0.0
    for b in range(len(Mm)):
        ca, cb = _channels([Ma[b], Mb[b]])
        T = _pose_of(ca + (cb - ca) * u)
        P = np.c_[pts[b] if b < len(pts) else np.zeros((1, 3)), np.ones(len(pts[b]) if b < len(pts) else 1)]
        d = (P @ (np.asarray(Mm[b]) - T).T)[:, :3]
        worst = max(worst, float(np.sqrt((d * d).sum(axis=1)).max()))
    return worst


class Table:
    """The table worked out a few samples at a time (``step``) – the job and the inline path share it, so both give
    the same drivers. ``xs`` %, ``Ms`` n x bodies x 4 x 4, ``bars`` per sample."""

    def __init__(self, lift: MM.Lift, pr: MM.Proposal | None = None, step: float = STEP, refine: bool = True):
        self.lift = lift
        self.todo = samples(lift, pr, step)
        self.total = len(self.todo)
        self.got: dict = {}                    # {x: (poses, bars)}
        self.refine = refine
        self.round = 0
        self.extra = 0
        self.pts = core_points(lift)
        self.done = False
        self.t = 0.0
        self._last: list = []
        self.off_before = None                 # the largest error (m) a refinement sample found half way: the table's
                                               # straight line there before the sample was added

    @property
    def fraction(self) -> float:
        """How far it has come (0–1), never back: the refinement's rounds fill the last tenth."""
        if self.done:
            return 1.0
        n = len(self.got)
        if self.round == 0:
            f = 0.9 * n / max(1, n + len(self.todo))
        else:
            f = 0.9 + 0.09 * (self.round - 1 + (1.0 - len(self.todo) / max(1, len(self._last)))) / REFINE_ROUNDS
        self._shown = max(getattr(self, "_shown", 0.0), min(f, 0.99))
        return self._shown

    def step(self, n: int = PER_STEP, budget: float | None = STEP_BUDGET_S) -> bool:
        """Work out up to ``n`` samples (fewer when ``budget`` seconds are used up; always one). True when done."""
        t0 = time.perf_counter()
        k = 0
        while self.todo and k < n:
            x = self.todo.pop(0)
            if x not in self.got:
                self.got[x] = sample(self.lift, x)
            k += 1
            if budget is not None and time.perf_counter() - t0 > budget:
                break
        if not self.todo:
            self._next_round()
        self.t += time.perf_counter() - t0
        return self.done

    def run(self) -> "Table":
        while not self.done:
            self.step(n=10 ** 9, budget=None)
        return self

    # ---- refinement: half way where the straight line is too far off ----
    def _next_round(self) -> None:
        if not self.refine or self.round >= REFINE_ROUNDS or self.extra >= REFINE_MAX:
            self.done = True
            return
        xs = sorted(self.got)
        Ms = [self.got[x][0] for x in xs]
        want = []
        if self.round == 0:
            # how far each sample is off the line between its neighbours tells how the hang bends there (a parabola
            # through three samples: c = 2 dev / (h1 h2)); half way along a step h it is then c h² / 8 off
            c = np.zeros(len(xs))
            for i in range(1, len(xs) - 1):
                h1, h2 = xs[i] - xs[i - 1], xs[i + 1] - xs[i]
                if h1 > 0.0 and h2 > 0.0:
                    c[i] = 2.0 * _off(Ms[i - 1], Ms[i + 1], Ms[i], h1 / (h1 + h2), self.pts) / (h1 * h2)
            for i in range(len(xs) - 1):
                h = xs[i + 1] - xs[i]
                guess = max(c[i], c[i + 1]) * h * h / 8.0
                if guess > 0.5 * REFINE_M:
                    want.append((guess, 0.5 * (xs[i] + xs[i + 1])))
        else:
            for x in self._last:
                i = xs.index(x)
                a, b = xs[i - 1], xs[i + 1]
                e = _off(Ms[i - 1], Ms[i + 1], Ms[i], (x - a) / (b - a), self.pts)
                self.off_before = e if self.off_before is None else max(self.off_before, e)
                if e > REFINE_M:            # each half is about e / 4 off where the hang bends, e / 2 at a kink
                    want += [(e, 0.5 * (a + x)), (e, 0.5 * (x + b))]
        want.sort(key=lambda w: -w[0])                   # the worst first: they go in before the cap
        want = list(dict.fromkeys(round(x, 6) for _e, x in want if round(x, 6) not in self.got))
        want = sorted(want[:max(0, REFINE_MAX - self.extra)])
        if not want:
            self.done = True
            return
        self.round += 1
        self.extra += len(want)
        self._last = want
        self.todo = list(want)

    def result(self):
        """(xs %, poses n x bodies x 4 x 4, bars)."""
        xs = sorted(self.got)
        return (np.asarray(xs, float), np.asarray([self.got[x][0] for x in xs], float),
                [self.got[x][1] for x in xs])


def table(lift: MM.Lift, pr: MM.Proposal | None, refine: bool = True, step: float = STEP):
    """(xs %, poses n x bodies x 4 x 4, bars): the load's PLAYED pose (pick 4) at the samples."""
    t0 = time.perf_counter()
    tb = Table(lift, pr, step=step, refine=refine).run()
    xs, Ms, bars = tb.result()
    TIMING.update(table_s=time.perf_counter() - t0, table_n=len(xs), table_extra=tb.extra)
    return xs, Ms, bars


def played(xs, Ms, x: float) -> list:
    """The poses (per body) the drivers give at ``x`` % – channel by channel on the straight line, the quaternion
    normalised as Blender draws it (tests, the report)."""
    xs = np.asarray(xs, float)
    i = int(np.clip(np.searchsorted(xs, x), 1, len(xs) - 1))
    u = (x - xs[i - 1]) / max(1e-12, xs[i] - xs[i - 1])
    out = []
    for b in range(np.asarray(Ms).shape[1]):
        ch = _channels(np.asarray(Ms)[:, b])
        out.append(_pose_of(ch[i - 1] + (ch[i] - ch[i - 1]) * u))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# the share bars

def readout(scene, it, pct: float) -> list:
    """[(crane, share kg, use of its tandem limit (or chart), rope degrees, worst status)] at ``pct`` from the table
    (no hang worked out while the drop-down draws). [] when the table is not there yet (after a reopen: a job makes
    it)."""
    from ..core import lifting as core
    got = _BARS.get(it.uid)
    if got is None:
        return []
    xs, bars = got[0], got[1]
    if not bars:
        return []
    i = min(int(np.searchsorted(xs, pct)), len(xs) - 1)
    if i == 0 or pct >= xs[i]:
        return [(k, *v) for k, v in bars[i].items()]
    u = (pct - xs[i - 1]) / (xs[i] - xs[i - 1])
    out = []
    for k in bars[0]:
        sa, ua, ga, st_a = bars[i - 1][k]
        sb, ub, gb, st_b = bars[i][k]
        # Other checks (e.g. rope angle) can also turn a bar red. Keep the worse
        # neighbour between samples, even if the nearer one was not checked.
        use = ua + (ub - ua) * u
        status = core.RED if use > 1.0 else core.worst_status((st_a, st_b))
        out.append((k, sa + (sb - sa) * u, use, ga + (gb - ga) * u, status))
    return out


STATUS_CODE = {"ok": 0, "not_checked": 0, "amber": 1, "red": 2}


def curves(it):
    """Task 0611: the whole lift for the Multi-crane lift window's strip – (xs %, {crane: n x 5 [share kg, use, rope °,
    status 0 ok / 1 amber / 2 red, the plan's share kg (NaN where none)]}) from the table's cache; None before the
    table is there. Reads only: no hang is worked out."""
    got = _BARS.get(it.uid)
    if got is None or not got[1]:
        return None
    xs, bars = got[0], got[1]
    plan = _PLAN.get(it.uid) or {}
    out = {}
    for k in bars[0]:
        a = np.array([[b[k][0], b[k][1], b[k][2], STATUS_CODE.get(b[k][3], 0), np.nan] for b in bars], float)
        p = plan.get(k)
        if p is not None and len(p) == len(a):
            a[:, 4] = p
        out[k] = a
    return np.asarray(xs, float), out


def ready(it) -> bool:
    """The share bars are there (False after a reopen until the table was made again)."""
    return it.uid in _BARS


def key(scene, it, fp: str | None = None) -> str:
    """What the table is made from: the lift's generated lead motions (``lifting_multi._fingerprint``), its saved
    poses, holds and limits, the cranes' places and the load's parts at rest – and (task 0936) all that decides a crane's use:
    its set-up, waves and hook, the joints the lift leaves alone, the load's mass and its gear. A different key = a stale table."""
    from . import lifting_multi as ML, lifting_multi_gear, lifting_rig
    d = [fp if fp is not None else ML._fingerprint(scene, it), it.poses, it.lowered, it.load, it.stands_on, float(it.give),
         float(it.plumb_limit), float(it.apart_m), sorted((h.point, h.crane) for h in it.holds)]
    for r in it.cranes:
        c = ML._crane(scene, r.crane)
        root = getattr(c, "root", None) if c is not None else None
        if root is not None:
            d.append(_crane_key(scene, it, c, float(r.drop)))
        d.append((r.crane, r.start, float(r.limit), np.round(np.array(lifting._rest_matrix(root)), 4).tolist()
                  if root is not None else None))
    try:
        bodies = ML.body_objects(scene, it)
        load = ML._load(scene, it)
        mk = load.marker
        d.append([round(lifting.load_mass(scene, load)[0], 4), round(float(load.contingency), 6), load.spreader,
                  round(lifting_rig.rigging_mass(load), 4), lifting_multi_gear.made_for(it, load),
                  np.round(np.array(mk.matrix_basis if mk is not None else load.cog_local), 4).tolist()])
    except Exception:  # noqa: BLE001 - a lift whose load is gone: its problem says so
        bodies = []
    pl = lifting.plan(scene)
    d.append([round(float(pl.allowable_kpa), 4), [round(float(x), 4) for x in pl.mat_size]])
    for objs in bodies:
        d.append(sorted((o.name, np.round(np.array(o.matrix_basis), 4).tolist()) for o in objs))
    return hashlib.sha1(json.dumps(d, sort_keys=True, default=str).encode()).hexdigest()[:16]


def _crane_key(scene, it, c, drop: float) -> list:
    """What of a crane decides its bar besides where it stands and what the lift moves."""
    from . import lifting_deck
    path = lifting.path_of(c)
    out = [round(drop, 4), path, lifting._mtime(path), round(float(c.counterweight), 4), bool(c.spread_from_pose),
           round(float(c.outriggers), 4), bool(c.hook_fixed), lifting_deck.key(c)]
    try:
        out += [lifting.item_at(path).path and lifting._mtime(lifting.item_at(path).path), round(lifting.hook_block_kg(c), 4)]
    except Exception:  # noqa: BLE001 - its file is gone: the lift's problem says so
        pass
    out.append(sorted((k, round(v, 4)) for k, v in _left_alone(scene, it, c).items()))
    return out


def _left_alone(scene, it, c) -> dict:
    """{the file's joint: value (degrees, mm)} of the crane's joints no lead motion of the lift moves: they stand there all along
    the slider. In a built film, where they may be anywhere at the frame shown: where the film's Build started from."""
    from . import lifting_multi as ML
    pre = lifting.prefix(c)
    moved = {r.joint for m in ML.generated(scene, it) if not ML._is_master(m) for r in m.rows}
    s = scene.fresing
    was = {v.joint: float(v.value) for v in s.anim_restore_pose.joints} if s.anim_baked and s.anim_restore_saved else {}
    out = {}
    for j in s.joints:
        if j.name.startswith(pre) and not j.follows and j.name not in moved:
            v = was.get(j.name, joints.get_value(j))
            out[j.name[len(pre):]] = math.degrees(v) if j.kind == "ROTATE" else v * 1000.0
    return out


def stale(scene, it, fp: str | None = None) -> bool:
    """The share bars / drivers were made from other rows (or places) than the project has now – or are not there
    (after a reopen). Costs a fingerprint of the lift's lead motions: call it from a light place, not every draw."""
    got = _BARS.get(it.uid)
    return got is None or got[2] != key(scene, it, fp)


def refresh_if_stale(scene, it, fp: str | None = None) -> bool:
    """Schedule a new table when ``stale`` (and none is being made for what the project has now). True when one was
    asked for (a job; in a background Blender it is made at once)."""
    if not it.made:
        return False
    k = key(scene, it, fp)
    got = _BARS.get(it.uid)
    if got is not None and got[2] == k:
        return False
    job = _S["job"]
    if job is not None and job.uid == it.uid and job.key == k:
        return False
    if any(q[1] == it.uid for q in _S["queue"]):
        return False
    schedule(scene, it)
    return True


# ---------------------------------------------------------------------------------------------------------------------
# the empties and the drivers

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


def _drop_extra(scene, it, bodies: int) -> None:
    """Hang empties of bodies the table no longer has (a spreader taken out): their parts come off, the empty goes."""
    extra = [o for o in hang_empties(scene, it) if int(o.get("fr_multi_body", 0)) >= bodies]
    if not extra:
        return
    names = {o.name for o in extra}
    for ob in bpy.data.objects:
        c = ob.constraints.get(CON)
        if c is not None and c.target is not None and c.target.name in names:
            ob.constraints.remove(c)
    for o in extra:
        bpy.data.objects.remove(o, do_unlink=True)


def write_drivers(scene, it, xs, Ms) -> None:
    """The table as 7 drivers per body on the slider joint's value (``Ms``: n x bodies x 4 x 4)."""
    from . import lifting_multi as ML
    j = ML.slider_of(scene, it)
    if j is None:
        raise MM.LiftError(f"The slider of {it.name} is gone: Propose again.")
    src = j.motion
    xs = np.asarray(xs, float)
    Ms = np.asarray(Ms, float)
    for b in range(Ms.shape[1]):
        ch = _channels(Ms[:, b])
        emp = hang_empty(scene, it, b)
        ad = emp.animation_data or emp.animation_data_create()
        maps = [joints.Map(xs=xs / 100.0, ys=ch[:, k]) for k in range(len(CHANNELS))]
        if _keys_in_place(ad, src, maps):                # task 0688: the same drivers, new keys – no relations rebuild
            emp.update_tag(refresh={"OBJECT"})
            continue
        for fc in list(ad.drivers):
            ad.drivers.remove(fc)
        for k, (path, index) in enumerate(CHANNELS):
            fc = emp.driver_add(path, index)
            joints._table_driver(fc, src, maps[k], joints.BIAS)
    _drop_extra(scene, it, Ms.shape[1])


def _keys_in_place(ad, src, maps) -> bool:
    """Task 0688: when the hang empty already has exactly the table's drivers, reading ``src`` with the expression the
    new table needs, write only their keys (and the generator's bias) – changing a driver's variables, adding or
    removing a driver makes Blender rebuild the relations of the whole scene (~6 s on 100,000 objects; new keys ~0).
    False (nothing changed) when anything else differs: the caller writes them anew."""
    fcs = []
    for path, index in CHANNELS:
        fc = ad.drivers.find(path, index=index)
        if fc is None:
            return False
        fcs.append(fc)
    if len(ad.drivers) != len(CHANNELS):
        return False
    plan = []
    for fc, m in zip(fcs, maps):
        drv = fc.driver
        xs, ys, k = joints.table_keys(m.xs, m.ys)
        if (drv.type != "SCRIPTED" or len(drv.variables) != 1 or drv.variables[0].targets[0].id != src
                or drv.variables[0].targets[0].data_path != joints.COUPLING_PATH
                or drv.expression != joints.expression(k, joints.BIAS)):
            return False
        gens = [g for g in fc.modifiers if g.type == "GENERATOR"]
        if len(fc.modifiers) != 1 or len(gens) != 1:
            return False
        plan.append((fc, xs, ys))
    lin = bpy.types.Keyframe.bl_rna.properties["interpolation"].enum_items["LINEAR"].value
    bias = joints.BIAS
    for fc, xs, ys in plan:
        kp = fc.keyframe_points
        n = len(xs)
        if len(kp) != n:
            kp.clear()
            kp.add(n)
        co = np.empty(2 * n, dtype=np.float32)
        co[0::2] = xs + joints.BIAS
        co[1::2] = ys + bias
        kp.foreach_set("co", co)
        kp.foreach_set("interpolation", np.full(n, lin, dtype=np.int32))
        kp.foreach_set("handle_left", co)
        kp.foreach_set("handle_right", co)
        g = fc.modifiers[0]
        if tuple(g.coefficients) != (-bias, 0.0):
            g.coefficients = (-bias, 0.0)
        fc.update()
    return True


def _write(scene, it, xs, Ms, bars, k: str | None = None) -> None:
    _PLAN[it.uid] = {c: np.array([b[c][4] if len(b[c]) > 4 else np.nan for b in bars], float)
                     for c in (bars[0] if bars else {})}
    bars = [{c: v[:4] for c, v in b.items()} for b in bars]
    _BARS[it.uid] = (np.asarray(xs, float), bars, k if k is not None else key(scene, it))
    write_drivers(scene, it, xs, Ms)
    attach(scene, it)
    _S["errors"].pop(it.uid, None)


def drive(scene, it, lift: MM.Lift, pr: MM.Proposal | None = None, inline: bool | None = None,
          update: bool = True) -> None:
    """Work the table out now and write it: drivers, the parts on their empties, the share bars. A lift whose table
    would take longer than ``INLINE_S`` gets a quick table (every ``COARSE`` %) now and the full one from the job
    (``inline`` True: always the full one now; in a background Blender always)."""
    t0 = time.perf_counter()
    if inline is None:
        inline = bpy.app.background
    full = Table(lift, pr)
    if not inline:
        full.step(n=1, budget=None)                      # one sample: how long the whole table would take
        if full.t * full.total > INLINE_S:
            quick = Table(lift, pr, step=COARSE, refine=False).run()
            _write(scene, it, *quick.result(), k="")     # stale on purpose: the job makes the full table
            TIMING.update(table_s=time.perf_counter() - t0, table_n=len(quick.got), table_extra=0, table_quick=True)
            if update:
                lifting._update()
            schedule(scene, it)
            return
    full.run()
    xs, Ms, bars = full.result()
    _write(scene, it, xs, Ms, bars)
    TIMING.update(table_s=time.perf_counter() - t0, table_n=len(xs), table_extra=full.extra, table_quick=False,
                  off_before=full.off_before)
    if update:                                           # (``update=False``: the caller updates once at its end)
        lifting._update()


def attach(scene, it) -> None:
    """Every body's parts Child Of its hang empty (identity inverse: the empty is the identity at rest)."""
    from . import lifting_multi as ML
    for b, objs in enumerate(ML.body_objects(scene, it)):
        emp = hang_empty(scene, it, b)
        for ob in objs:
            c = ob.constraints.get(CON)
            if (c is not None and c.target == emp and not c.set_inverse_pending      # task 0688: already on it –
                    and c.inverse_matrix == Matrix.Identity(4)):                     # a set would rebuild relations
                continue
            c = c or ob.constraints.new("CHILD_OF")
            c.name = CON
            c.target = emp
            c.set_inverse_pending = False
            c.inverse_matrix = Matrix.Identity(4)
    from . import vessel_motion
    vessel_motion.lift_changed(scene)                    # task 0817: the empties ride on the ship, the parts on them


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
    from . import vessel_motion
    vessel_motion.lift_changed(scene)


def remove_objects(scene, it, keep=()) -> None:
    """Remove the lift's own objects, but those in ``keep`` (the slider joint's empties: ``joints.remove`` takes them)."""
    cancel(it.uid)
    keep = {o.name for o in keep if o is not None}
    from . import lifting_multi_gear
    lifting_multi_gear.remove(it)
    for o in tagged(it):
        if o.name not in keep:
            bpy.data.objects.remove(o, do_unlink=True)
    forget(it.uid)


def load_matrix(scene, it, body: int = 0) -> np.ndarray:
    """A hang empty's world matrix now (tests)."""
    return np.array(hang_empty(scene, it, body).matrix_world)


# ---------------------------------------------------------------------------------------------------------------------
# remake now, or as a job

def _lift_of(scene, it):
    from . import lifting_multi as ML
    try:
        lift = ML.core_lift(scene, it)
    except MM.LiftError as exc:
        # An incomplete reassignment cannot produce a replacement table.
        # Keep the drivers, but never show the previous hooks' checks.
        forget(it.uid)
        _S["errors"][it.uid] = str(exc)
        return None
    if lift.plan is None:
        return None
    if scene.fresing.anim_baked:                         # task 0936: never the places of the frame shown (``key``)
        for r in it.cranes:
            c = ML._crane(scene, r.crane)
            if c is not None and r.crane in lift.start_values:
                lift.start_values[r.crane].update(_left_alone(scene, it, c))
    return lift


def remake(scene, it) -> bool:
    """The table and the drivers again from the project, now (after a reopen, a touch-up, a model update). False (and
    nothing changed) when the lift cannot be played (its problem says why)."""
    cancel(it.uid)
    lift = _lift_of(scene, it)
    if lift is None:
        return False
    k = key(scene, it)
    tb = Table(lift).run()
    try:
        _write(scene, it, *tb.result(), k=k)
    except MM.LiftError:
        return False
    TIMING.update(table_s=tb.t, table_n=len(tb.got), table_extra=tb.extra, off_before=tb.off_before)
    lifting._update()
    return True


class _Job:
    """One lift's table being made: looked up again by its uid at every step (collection items go stale)."""

    def __init__(self, scene_name: str, uid: str):
        self.scene_name, self.uid = scene_name, uid
        self.table: Table | None = None
        self.key = ""

    def item(self):
        from . import lifting_multi as ML
        sc = bpy.data.scenes.get(self.scene_name)
        return (sc, ML.by_uid(sc, self.uid)) if sc is not None else (None, None)

    def step(self, n: int = PER_STEP, budget: float | None = STEP_BUDGET_S) -> bool:
        """One step; True when the job is over (written, or stopped because the lift is gone or cannot play)."""
        sc, it = self.item()
        if it is None:
            return True
        if self.table is None:
            lift = _lift_of(sc, it)
            if lift is None:
                return True
            self.key = key(sc, it)
            self.table = Table(lift)
            return False                                 # reading the lift was this step's work
        if not self.table.step(n, budget):
            return False
        now = key(sc, it)
        if now != self.key:                              # changed while it was being worked out: again
            self.table = None
            return False
        try:
            _write(sc, it, *self.table.result(), k=self.key)
        except MM.LiftError as exc:
            _S["errors"][self.uid] = str(exc)
            return True
        TIMING.update(table_s=self.table.t, table_n=len(self.table.got), table_extra=self.table.extra,
                      off_before=self.table.off_before, table_quick=False)
        _update_quietly(sc)
        return True

    @property
    def fraction(self) -> float:
        return 0.0 if self.table is None else self.table.fraction


def _update_quietly(scene) -> None:
    try:
        lifting._update()
    except (AttributeError, RuntimeError):
        for vl in scene.view_layers:
            vl.update()


def _alive() -> bool:
    """False when the timer is gone though the job thinks it runs (it never should be: it is persistent)."""
    if not _S["timer"]:
        return True
    try:
        return bpy.app.timers.is_registered(_tick)
    except (AttributeError, ValueError):
        return False


def _reset_if_dropped() -> None:
    if not _alive():
        _S["job"], _S["queue"], _S["timer"] = None, [], False


def schedule(scene, it, now: bool | None = None) -> None:
    """Make the table again soon: a job (``step`` from a timer, ~10 samples a step) – or at once in a background
    Blender (``now`` None) / with ``now`` True. ``now`` False queues the job without a timer when there is no event
    loop (the tests step it by hand). Scheduling a lift whose job runs starts that job again (something changed)."""
    if now is None:
        now = bpy.app.background
    if now:
        remake(scene, it)
        return
    _reset_if_dropped()
    entry = (scene.name, it.uid)
    job = _S["job"]
    if job is not None and job.uid == it.uid:
        _S["job"] = None                                 # started again from the project as it is now
    if entry in _S["queue"]:
        _S["queue"].remove(entry)
    if _S["job"] is None:
        _S["queue"].insert(0, entry)
    else:
        _S["queue"].append(entry)
    _S["errors"].pop(it.uid, None)
    if not bpy.app.background and not _S["timer"]:
        bpy.app.timers.register(_tick, first_interval=TICK_S, persistent=True)    # (a reopen's load_post)
        _S["timer"] = True


def cancel(uid: str) -> None:
    """Stop the job of one lift (deleted) – the drivers of its last table stay."""
    job = _S["job"]
    if job is not None and job.uid == uid:
        _S["job"] = None
    _S["queue"] = [q for q in _S["queue"] if q[1] != uid]


def step(n: int = PER_STEP, budget: float | None = STEP_BUDGET_S) -> bool:
    """One step of the job (the timer calls it; tests call it by hand): the next samples of the lift being worked
    out; a finished one is written and the next queued lift starts. True while there is work left."""
    if _S["job"] is None:
        if not _S["queue"]:
            return False
        _S["job"] = _Job(*_S["queue"].pop(0))
    job = _S["job"]
    try:
        over = job.step(n, budget)
    except Exception as exc:  # noqa: BLE001 - never break the app over the share bars: say it in the console
        print(f"Fresing Render (multi-crane lift): the table could not be made: {exc}")
        _S["errors"][job.uid] = str(exc)
        over = True
    if over and _S["job"] is job:
        _S["job"] = None
    return _S["job"] is not None or bool(_S["queue"])


def _tick():
    try:
        more = step()
    except Exception as exc:  # noqa: BLE001
        print(f"Fresing Render (multi-crane lift): {exc}")
        more = False
    _redraw()
    if not more:
        _S["timer"] = False
        return None
    return TICK_S


def _redraw() -> None:
    try:
        for win in bpy.context.window_manager.windows:
            for area in win.screen.areas:
                area.tag_redraw()
    except (AttributeError, ReferenceError):
        pass


def working(scene, it):
    """None, or how far (0–1) the job making this lift's table has come – the drop-down says "Working out the
    lift…" meanwhile (0.0 = waiting for its turn)."""
    _reset_if_dropped()
    job = _S["job"]
    if job is not None and job.uid == it.uid and job.scene_name == scene.name:
        return job.fraction
    if (scene.name, it.uid) in _S["queue"]:
        return 0.0
    return None


def error(it) -> str:
    """Why the last job of this lift stopped without a table ('' = it did not)."""
    return _S["errors"].get(it.uid, "")
