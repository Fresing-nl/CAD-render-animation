"""The lift starts on the ground and ends on the ground (task 0852m): 8 Lifting plan > Lift path, in the scene.

* ``work_out`` (asked by ``lifting_path.propose``): where the load stands before the lift – where it stands in the project,
  else on what is under it – and where it stands at the set-down point (level, or as the ground there is); how the slings
  go tight and slack (``core/lifting_landing``). ``Ends`` has the hook's heights for the two short steps "Take the load" and
  "Set down". What Build needs goes as text into the lift's first step (``FRAnimBlock.lift_ground``): a lift proposed before
  this has none and keeps its film.
* ``prepare`` / ``bake`` (Build): keys on the hang's empty – the load stands while the hook is low, rides up onto the
  slings, hangs as ever in between – and four shape keys per leg on the slings, which then hang through. ``after_clear``
  (Stop, the next Build) takes both away again. Nothing else in the project knows of it: ``still`` gives the load as it hangs.
* The crane's checks count the full load from the first frame. Where the hook is lower than where the load comes free,
  ``values`` / ``clipped`` give the joints as they are at that moment, so no clearance looks at a load in the ground.
"""

from __future__ import annotations

import json
import math

import bpy
import numpy as np
from bpy.props import FloatProperty, StringProperty
from mathutils import Matrix, Quaternion, Vector

from ..core import lifting_landing as LD
from ..core import lifting_path as P
from ..core import units_text as ut
from . import build, lifting, logic

BASIS = "fr_landing"                 # on the hang's empty while built: its own place (location, quaternion, rotation mode)
SPAN = "fr_lift_ground"              # on the scene while built: {crane, load, take, put}: the frames it comes free / touches
KEY = "FR leg "                      # the slings' shape keys
OFF = 0.05                           # m: the load is taken this far off the ground before the crane really lifts
NEAR = 1.0                           # m: the hook this near over the place it was worked out for
SLACK, SLACK_LEAST, SLACK_MOST = 0.02, 0.03, 0.15      # of the shortest leg; m; m
STANDS = 0.02                        # m: this near a surface the load stands on it (or touches the part beside it)
DROP = 0.3                           # m: all of what is under the set-down point this far below it: the point counts
SAID = 1.0                           # degrees off level that are said
EYE = 0.10                           # m: a sling's end this long keeps its shape
PLACES = 500                         # places of the load's underside looked at, and of what is under it, about

LAST: dict = {}                      # what the last bake did (tests); "seen": what ``look_again`` found in it
_SEEN: dict = {}                     # what the live row found last at an end of the built lift
_JOB: dict = {}                      # between ``prepare`` and ``bake`` of one Build

STEP_PROPS = {                       # on the first step of a proposed lift, plain data
    "lift_ground": StringProperty(name="Where the load stands"),
    "lift_base": FloatProperty(name="Proposed seconds", default=0.0, min=0.0),        # (each step: its own length and …
    "lift_least": FloatProperty(name="Shortest seconds", default=0.0, min=0.0),       # … its shortest, for Film length)
}


# ---------------------------------------------------------------------------------------------------------------------
# what the load stands on

class _Under:
    """The surfaces under the load: rays down past the load, its rigging, the cranes."""

    def __init__(self, scene, load):
        from . import lifting_rig, surroundings, swing
        self.scene = scene
        self.water = surroundings.waterline(scene)
        self.ignore = lifting_rig.ignored(scene, load) | swing._water(scene)
        self.place = swing.Still(scene, ground=False)          # task 0928: another crane's load, where it hangs still
        self.hanging = lifting_rig.Hanging(scene, lifting_rig.on_other_hooks(scene, self.ignore))
        self.ground = lifting_rig.ground_z(scene) if self.water is None else -math.inf
        self._boxes, self._at = None, {}
        self._copies = []
        self._edges: dict = {}

    def one(self, x, y, z_from: float, *, fallback=True):
        """(height, object or None) of the first thing below."""
        from . import lifting_rig
        got = lifting_rig.hit_below(self.scene, (x, y), z_from, self.ignore, self.hanging)
        if got is not None:
            return got
        return (self.ground if fallback and self.ground <= z_from else -math.inf), None

    def what(self, at, z: float):
        """The object whose surface lies at the height ``z`` under or over the place ``at``; None: the ground, nothing drawn."""
        for ob in self.near(np.r_[at[:2] - 0.01, z - 0.01], np.r_[at[:2] + 0.01, z + 0.01]):
            got = self._parts(np.array([at[:2]]), z + 0.005, [ob])
            if abs(float(got[0]) - z) < 0.005 and self.ground != z:
                return ob
        got, ob = self.one(at[0], at[1], z + 0.005)
        return ob if abs(got - z) < 0.01 else None

    def heights(self, z_from: float, there: bool = False):
        """(n x 2) -> n heights: rays at the parts under the places only (a ray through the whole scene costs 0.1 ms and more, on a big
        model far more) – unless that and the scene's own rays differ at some of the first places: something drawn there is
        no part of its own (a copy a node tree or a collection makes). ``there``: the load may stand on the places now (task
        0962): a scene ray that goes on under it starts under what it stands on, so the higher of both answers counts."""
        way: list = []

        def surface(xy):
            xy = np.asarray(xy, float)
            if not way:
                k = np.unique(np.linspace(0, len(xy) - 1, min(len(xy), 40)).astype(int))
                a, b = self._parts(xy[k], z_from), self._scene(xy[k], z_from)
                off = None if a is None else np.maximum(b, -1e5) - np.maximum(a, -1e5)
                far = 1.0 if off is None else (np.abs(off) > 1e-3).mean()
                both = there and a is not None
                way.append(self._parts if far <= 0.1 else (lambda p, z: np.maximum(self._higher(p, z), self._scene(p, z)))
                           if both else self._scene)                       # (one right on an edge may go either way)
            z = way[0](xy, z_from)
            if z is None:
                z = self._scene(xy, z_from)
            # The crane's level fills empty space only. A real hit can be below it.
            fallback = self.ground if -math.inf < self.ground <= z_from else z_from - 1e4
            return np.where(np.isfinite(z), z, fallback)
        return surface

    def _scene(self, xy, z_from: float) -> np.ndarray:
        return np.array([self.one(x, y, z_from, fallback=False)[0] for x, y in xy])

    def _higher(self, xy, z_from: float) -> np.ndarray:
        z = self._parts(xy, z_from)
        return np.full(len(xy), -math.inf) if z is None else z

    def _parts(self, xy, z_from: float, found: list | None = None):
        """The same from the parts whose boxes lie under the places; None: too many of them."""
        z = np.full(len(xy), -math.inf)
        if found is None:
            low, high = np.r_[xy.min(axis=0), -math.inf], np.r_[xy.max(axis=0), z_from]
            found = self.near(low, high, 201)
            copies = [(ob, W, box) for ob, W, box in self._copies
                      if (box[0] <= high).all() and (box[1] >= low).all()]
        else:
            copies = []
        if len(found) + len(copies) > 200:
            return None
        dg = bpy.context.evaluated_depsgraph_get()
        for ob, W, (lo, hi) in [(ob, self.place(ob), self.box(ob)) for ob in found] + copies:
            if abs(np.linalg.det(W[:3, :3])) < 1e-12:
                continue
            Wi = np.linalg.inv(W)
            down, top = Vector(-Wi[:3, 2]), min(z_from, hi[2] + 0.01)
            for i in np.flatnonzero((xy >= lo[:2]).all(axis=1) & (xy <= hi[:2]).all(axis=1) & (z < hi[2])):
                o = Vector((Wi @ (xy[i, 0], xy[i, 1], top, 1.0))[:3])
                try:
                    hit, at, _n, _f = ob.ray_cast(o, down, depsgraph=dg)
                except RuntimeError:                       # a mesh without faces
                    break
                if hit:
                    z[i] = max(z[i], top - (at - o).length / down.length)
        return z


    def box(self, ob) -> np.ndarray:
        obs, B = self._boxes
        return B[self._at[ob.name]]

    def near(self, lo, hi, most: int = 200) -> list:
        """The objects a load can stand on whose box meets the box ``lo`` .. ``hi`` (world); at most ``most``."""
        if self._boxes is None:                               # one pass over the scene per proposal
            obs, B, placed = [], [], set()
            for ob in self.scene.objects:
                if ob.instance_type == "COLLECTION" and ob.instance_collection and ob.name not in self.ignore:
                    placed.add(ob.name)
                if ob.type == "MESH" and ob.name not in self.ignore and ob.data is not None and len(ob.data.vertices):
                    b = LD.on(self.place(ob), np.array(ob.bound_box))
                    obs.append(ob)
                    B.append((b.min(axis=0), b.max(axis=0)))
            if placed:
                # A ray through the scene can skip the deck when the load touches it. Ask the
                # copied meshes directly at their own placements, just like ordinary parts.
                for part in bpy.context.evaluated_depsgraph_get().object_instances:
                    if not part.is_instance or not part.parent or part.parent.name not in placed:
                        continue
                    ob = part.object
                    if ob.type != "MESH" or not part.show_self or not len(ob.data.polygons):
                        continue
                    W = np.array(part.matrix_world)
                    box = LD.on(W, np.array(ob.bound_box))
                    self._copies.append((ob.original, W, (box.min(axis=0), box.max(axis=0))))
            self._boxes = obs, np.array(B, float).reshape(-1, 2, 3)
            self._at = {ob.name: i for i, ob in enumerate(obs)}
        obs, B = self._boxes
        k = np.flatnonzero((B[:, 0] <= hi).all(axis=1) & (B[:, 1] >= lo).all(axis=1)) if len(obs) else []
        return [ob for ob in (obs[i] for i in k) if ob.visible_get()][:most]

    def tops(self, lo, hi) -> np.ndarray:
        """Places (n x 3) where what is under a load can touch its underside away from the load's own corners: the corners
        and the edges of the parts in the box ``lo`` .. ``hi``."""
        out = [np.zeros((0, 3))]
        step = max(0.04, float((hi - lo)[:2].max()) / 80.0)
        for ob in self.near(lo, hi):
            if ob.name not in self._edges:
                me = ob.data
                co, ed = np.empty(len(me.vertices) * 3, np.float32), np.empty(len(me.edges) * 2, np.int32)
                me.vertices.foreach_get("co", co)
                me.edges.foreach_get("vertices", ed)
                self._edges[ob.name] = LD.on(self.place(ob), co.reshape(-1, 3)), ed.reshape(-1, 2)
            V, E = self._edges[ob.name]
            out.append(V[((V >= lo) & (V <= hi)).all(axis=1)])
            A, B = V[E[:, 0]], V[E[:, 1]]
            k = (np.minimum(A, B) <= hi).all(axis=1) & (np.maximum(A, B) >= lo).all(axis=1)
            Q = LD.along(A[k], B[k], lo, hi, step)
            out.append(Q[(Q[:, 2] >= lo[2]) & (Q[:, 2] <= hi[2])])
        P = np.concatenate(out)
        cell = 0.02
        while True:                                           # of those close together the highest
            Q = P[np.argsort(-P[:, 2], kind="stable")]
            _u, first = np.unique(np.floor(Q[:, :2] / cell).astype(np.int64), axis=0, return_index=True)
            if len(first) <= PLACES:
                return Q[first]
            cell *= 1.5


def _names(ob) -> dict:
    return {} if ob is None else {"name": ob.name, "uid": str(ob.get(build.PROP_UID) or "")}


def _support(scene, d: dict):
    if not d:
        return None
    ob = scene.objects.get(d["name"])
    if (ob is None or (d["uid"] and ob.get(build.PROP_UID) != d["uid"])) and d["uid"]:
        ob = next((o for o in scene.objects if o.get(build.PROP_UID) == d["uid"]), None)
    return ob


def _held_among(it, under) -> bool:
    """Does the load touch another part where it rests in the project? Then that is its place, also with nothing under it."""
    Q = it.P
    lo, hi = Q.min(axis=0) - STANDS, Q.max(axis=0) + STANDS
    pts = Q[np.linspace(0, len(Q) - 1, min(len(Q), 300)).astype(int)]
    pts = np.concatenate([pts, Q[np.argmin(Q, axis=0)], Q[np.argmax(Q, axis=0)]])
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in under.near(lo, hi):
        if ob.get(build.PROP_KIND) not in ("part", None):
            continue
        W = under.place(ob)
        B = LD.on(W, np.array(ob.bound_box))
        ev = ob.evaluated_get(dg)
        size = max(1e-9, float(np.linalg.norm(W[:3, 0])))
        inv = Matrix(W.tolist()).inverted_safe()
        near = pts[((pts > B.min(axis=0) - STANDS) & (pts < B.max(axis=0) + STANDS)).all(axis=1)]
        for p in near:
            try:
                if ev.closest_point_on_mesh(inv @ Vector(p), distance=STANDS / size)[0]:
                    return True
            except RuntimeError:                       # a mesh without faces
                break
    return False


# ---------------------------------------------------------------------------------------------------------------------
# the load and its slings, in the coordinates it rests in

def _bodies(load) -> list:
    """The load's own parts: without the slings drawn round them."""
    from . import lifting_rig as RG
    return [ob for ob in lifting.load_parts(load) if RG.TAG not in ob]


class _Load:
    def __init__(self, scene, crane, load, legs: bool = True):
        from . import lifting_rig as RG
        Ei = np.linalg.inv(RG.rest_matrix(load))
        self.bodies, rows = [], []                         # [(object, rest -> its own coordinates, its box at rest)]
        for ob in _bodies(load):
            if ob.data is None or not len(ob.data.vertices):
                continue
            co = np.empty(len(ob.data.vertices) * 3, np.float32)
            ob.data.vertices.foreach_get("co", co)
            A = Ei @ np.array(logic.world(ob))
            co = LD.on(A, co.reshape(-1, 3))
            rows.append(co)
            if abs(np.linalg.det(A[:3, :3])) > 1e-12:
                self.bodies.append((ob, np.linalg.inv(A), co.min(axis=0), co.max(axis=0)))
        self.P = np.concatenate(rows) if rows else np.zeros((0, 3))
        self.cog = np.asarray(RG.rest_cog(load), float)
        self.E = RG.still_matrix(load)
        self.legs = _legs(scene, crane, load) if legs else []      # [(name, top, bottom)]
        low = LD.under(self.P)
        hung = LD.under(self.P @ self.E[:3, :3].T)
        self.low = self.P[np.unique(np.r_[low, hung])]     # its corners that can touch the ground, level or as it hangs
        lo, hi = self.P.min(axis=0) + 1e-4, self.P.max(axis=0) - 1e-4
        size = np.maximum(hi - lo, 1e-3)
        cell = max(0.05, math.sqrt(float(size[0] * size[1]) / PLACES))
        x, y = (np.linspace(lo[k], hi[k], int(min(PLACES, math.ceil(size[k] / cell))) + 1) for k in (0, 1))
        self.faces = np.concatenate([self.low, self.underside(np.column_stack([v.ravel() for v in np.meshgrid(x, y)]))])

    def underside(self, xy) -> np.ndarray:
        """The load's lowest face over places in plan (n x 2, at rest) -> m x 3; places beside it are left out."""
        xy, z = np.asarray(xy, float), np.full(len(xy), np.inf)
        z0 = float(self.P[:, 2].min())
        most = z0 + 0.3 + math.tan(math.radians(LD.TIP)) * float(np.ptp(self.P[:, :2], axis=0).max())
        for ob, Ai, lo, hi in self.bodies:
            if lo[2] > most:
                continue
            up = Vector(Ai[:3, 2])
            for i in np.flatnonzero((xy >= lo[:2]).all(axis=1) & (xy <= hi[:2]).all(axis=1) & (z > lo[2])):
                o = Ai @ (xy[i, 0], xy[i, 1], lo[2] - 0.01, 1.0)
                try:
                    hit, at, _n, _f = ob.ray_cast(Vector(o[:3]), up)
                except RuntimeError:                       # a mesh without faces
                    break
                if hit:
                    z[i] = min(z[i], lo[2] - 0.01 + float((at - Vector(o[:3])).length / up.length))
        ok = z <= most
        return np.column_stack([xy[ok], z[ok]])

    def touching(self, under, surface, poses) -> np.ndarray:
        """The points (at rest) the load can touch ``surface`` with on its way through ``poses`` (rest -> there): its corners, its faces
        between them, and its faces over the corners and edges of what is there."""
        Q = np.concatenate([LD.on(M, self.faces) for M in poses])
        first = LD.on(poses[0], self.faces)
        lo, hi = Q.min(axis=0) - 0.05, Q.max(axis=0) + 0.05
        lo[2], hi[2] = first[:, 2].min() - (hi - lo)[:2].max() * math.tan(math.radians(LD.TIP)), first[:, 2].min() + 0.5
        K = under.tops(lo, hi)
        out = [self.low]
        for M in poses:                                       # (a turned load has another face over the same place)
            P = np.concatenate([self.faces, self.underside(LD.on(np.linalg.inv(M), K)[:, :2])])
            Q = LD.on(M, P)
            out.append(P[LD.touching(Q[:, :2], surface(Q[:, :2]) - Q[:, 2])])
        return np.unique(np.round(np.concatenate(out), 6), axis=0)

    def pairs(self) -> list:
        return [(t, b) for _n, t, b in self.legs]


def _legs(scene, crane, load) -> list:
    """The legs that hold the load itself (not those from the hook to a spreader), as the last Hang drew them: [(name, top,
    bottom)], where the load rests."""
    from . import lifting_rig as RG
    r = RG.result(load) or {}
    rows = [lg for lg in r.get("legs", []) if lg.get("rest")]
    if not rows:                                           # hung by an older version: worked out again
        h, _used = RG.solve(scene, crane, load)
        Ei = np.linalg.inv(np.asarray(h.poses[0], float))
        low = [lg for lg in h.legs if not lg.at_hook] or h.legs
        return [(lg.name, LD.on(Ei, lg.top), LD.on(Ei, lg.bottom)) for lg in low]
    rows = [lg for lg in rows if not lg["at_hook"]] or rows
    return [(lg["name"], np.array(lg["rest"][0], float), np.array(lg["rest"][1], float)) for lg in rows]


def leg_rests(h) -> dict:
    """{leg's name: [top, bottom]} of a hang where the load rests: kept with the hang's results."""
    Ei = np.linalg.inv(np.asarray(h.poses[0], float))
    return {lg.name: [np.round(LD.on(Ei, lg.top), 6).tolist(), np.round(LD.on(Ei, lg.bottom), 6).tolist()] for lg in h.legs}


# ---------------------------------------------------------------------------------------------------------------------
# the slack slings go through nothing

class _Solid:
    """The load's faces near its slings, for rays."""

    def __init__(self, load, legs, room: float):
        from mathutils.bvhtree import BVHTree
        from . import lifting_rig as RG
        pts = np.array([p for _n, t, b in legs for p in (t, b)])
        lo, hi = pts.min(axis=0) - room, pts.max(axis=0) + room
        Ei = np.linalg.inv(RG.rest_matrix(load))
        V, F, n = [], [], 0
        for ob in _bodies(load):
            me = ob.data
            if me is None or not len(me.polygons):
                continue
            me.calc_loop_triangles()
            co, tri = np.empty(len(me.vertices) * 3, np.float32), np.empty(len(me.loop_triangles) * 3, np.int32)
            me.vertices.foreach_get("co", co)
            me.loop_triangles.foreach_get("vertices", tri)
            co, tri = LD.on(Ei @ np.array(logic.world(ob)), co.reshape(-1, 3)), tri.reshape(-1, 3)
            A = co[tri]
            keep = (A.max(axis=1) >= lo).all(axis=1) & (A.min(axis=1) <= hi).all(axis=1)
            used, back = np.unique(tri[keep], return_inverse=True)
            V.append(co[used])
            F.append(back.reshape(-1, 3) + n)
            n += len(used)
        self.tree = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(F).tolist()) if n else None

    def crossed(self, Q, thick: float, wrap: bool = False) -> int:
        """How many pieces of the curve ``Q`` go through a face or lie nearer than ``thick`` to one; its ends do not count."""
        if self.tree is None:
            return 0
        out = 0
        way = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
        end = 0.05 if wrap else max(0.0, min(0.25, 0.12 * way[-1]) - EYE)
        for a, b, s0, s1 in zip(Q[:-1], Q[1:], way[:-1], way[1:]):
            if s0 < end or s1 > way[-1] - 0.02 * way[-1]:
                continue
            d = Vector(b - a)
            if self.tree.ray_cast(Vector(a), d.normalized(), d.length)[0] is not None or \
                    self.tree.find_nearest(Vector(b), thick)[0] is not None:
                out += 1
        return out


def _apart(Q, others) -> int:
    """Pieces of the curve ``Q`` that come nearer than 4 cm to another sling, away from the ends."""
    inner = Q[3:-5]
    return sum(int((np.linalg.norm(inner[:, None] - R[None, 3:-5], axis=2).min(axis=1) < 0.04).sum()) for R in others)


def _eye(long: float) -> float:
    """The share of a leg at each end that keeps its shape."""
    return min(EYE / long, 0.12)


def _hang_through(solid, legs, D, wrap: bool = False) -> tuple:
    """({leg: its way (rest coordinates, a unit vector)}, pieces that go through something) for slack slings: the load at
    ``D`` (from where it would hang under this hook)."""
    ways, curves, bad = {}, [], 0
    middle = np.mean([t for _n, t, _b in legs], axis=0)
    Di = np.linalg.inv(D)
    for name, t, b in legs:
        long = float(np.linalg.norm(t - b))
        e = _eye(long)
        top, b, long = LD.on(Di, t - e * (t - b)), b + e * (t - b), long * (1.0 - 2.0 * e)      # its free piece
        got = LD.bows(top, b, middle)
        best = None
        for k in LD.order(top, b):
            for sign in ((1.0, -1.0) if k == "side" else (1.0,)):
                Q = LD.curve(top, b, long, sign * got[k])
                n = solid.crossed(Q, 0.02, wrap) + _apart(Q, curves)
                if best is None or n < best[0]:
                    best = (n, sign * got[k], Q)
            if best[0] == 0:
                break
        bad += best[0]
        curves.append(best[2])
        ways[name] = (D[:3, :3] @ best[1]).tolist()             # as seen from the hook
    return ways, bad


def _slack(load, legs, ride, E, z_free_shift: float, room: float) -> tuple:
    """(how much lower than tight the hook goes, the slings' ways)."""
    long = min(float(np.linalg.norm(t - b)) for _n, t, b in legs)
    most = min(max(SLACK * long, SLACK_LEAST), SLACK_MOST, 0.25 * max(room, 0.04))
    from . import lifting_rig as RG
    wrap = RG.has_wraps(load)
    solid = _Solid(load, legs, 0.12 * max(float(np.linalg.norm(t - b)) for _n, t, b in legs) + 0.1)
    best = None
    for share in (1.0, 0.5, 0.25):
        H = E.copy()
        H[2, 3] += z_free_shift + ride.drop[0] - share * most
        ways, bad = _hang_through(solid, legs, np.linalg.inv(H) @ ride.poses[0], wrap)
        if best is None or bad < best[2]:
            best = (share * most, ways, bad)
        if bad == 0:
            break
    return best


# ---------------------------------------------------------------------------------------------------------------------
# one end of the lift

class End:
    """The load at one end: ``stand`` on ``support``, the ``ride``, and the hook's height (world z) at which it comes free."""

    def __init__(self, scene, load, it, E, hook, stand: LD.Stand, surface, support, P):
        self.hook = np.asarray(hook, float)
        self.stand, self.support = stand, support
        self.ride = LD.ride(E, stand.pose, P, it.cog, it.pairs(), surface)
        self.free = float(hook[2]) + self.ride.touch
        top = float((LD.on(E, it.P))[:, 2].max())
        self.slack, self.ways, self.through = _slack(load, it.legs, self.ride, E, self.ride.touch, float(hook[2]) - top)
        self.tight = self.free + float(self.ride.drop[0])
        self.look: dict = {}

    def data(self) -> dict:
        rows = []
        for M in self.ride.poses:
            q = Matrix(M[:3, :3].tolist()).to_quaternion()
            rows.append(np.round([*q, *M[:3, 3]], 6).tolist())
        return {"free": round(self.free, 5), "xy": np.round(self.hook[:2], 4).tolist(),
                "drop": np.round(self.ride.drop, 6).tolist(), "poses": rows, "slack": round(self.slack, 4),
                "ways": {n: np.round(w, 5).tolist() for n, w in self.ways.items()}, "on": _names(self.support),
                "look": {k: round(v, 5) if isinstance(v, float) else v for k, v in self.look.items() if k != "what"}}


class Ends:
    def __init__(self):
        self.start: End | None = None
        self.end: End | None = None
        self.notes: list = []
        self.it = None
        self.under = None
        self.local = None

    def text(self, crane, load) -> str:
        if self.start is None and self.end is None:
            return ""
        return json.dumps({"v": 1, "crane": crane.name, "load": load.name, "hang": _hang_print(load),
                           "hook": np.round(self.local, 6).tolist(),
                           **{k: e.data() for k, e in (("take", self.start), ("put", self.end)) if e is not None}},
                          separators=(",", ":"))


def _hang_print(load) -> list:
    """How the load hangs on its hook: another one after Hang on the hook again."""
    return np.round(np.array(load.hang.matrix_parent_inverse @ _basis(load.hang)), 4).ravel().tolist()


def _contact(under, pose, P, z_from: float):
    """The object the standing load (points ``P``) rests on most (None: the ground where nothing is drawn)."""
    Q = LD.on(pose, P)
    best = {}
    for p in Q:
        z, ob = under.one(p[0], p[1], z_from)
        if abs(p[2] - z) < 2 * STANDS:
            k = ob.name if ob is not None else ""
            best[k] = (best.get(k, (0, None))[0] + 1, ob)
    return max(best.values(), key=lambda x: x[0])[1] if best else None


def _words(ob) -> str:
    from . import lifting_rig as RG
    w = RG._what(ob) if ob is not None else "the ground"
    return w if w == "the ground" else f"the part {w}"


def _settled(it, under, surf, start) -> tuple:
    """(how the load stands from ``start``, the points it was looked at with): once more with the points it touches with as it
    stands – a load that leans touches with others than a level one."""
    P = it.touching(under, surf, [start])
    st = LD.settle(P, it.cog, surf, start)
    for _ in range(3):
        if st.tilt < 0.5:
            break
        was = st.pose
        P = np.concatenate([P, it.touching(under, surf, [st.pose])])
        st = LD.settle(P, it.cog, surf, start)
        if np.abs(st.pose - was).max() < 0.002:
            break
    return st, P


def _way(stand, E) -> list:
    """Poses between standing and hanging, the hanging one let down to the height of the other."""
    A, B = np.asarray(stand, float), np.array(E, float)
    B[2, 3] += A[2, 3] - B[2, 3]
    return [LD.between([A, B], u) for u in (0.0, 0.33, 0.67, 1.0)]


def _start(scene, load, it, under, hook, ends: Ends) -> End | None:
    """Where the load stands before the lift."""
    E, size = it.E, float(np.ptp(it.P[:, :2], axis=0).max())
    room = max(0.05, math.tan(math.radians(LD.TIP)) * size / 2.0)
    now, rest = LD.on(E, it.cog), it.cog
    here = np.linalg.norm((now - rest)[:2]) < 0.3 and abs(LD.turned_by(LD.heading(E[:3, :3]))[2]) < math.radians(5.0)
    if here:
        low = float(it.P[:, 2].min())
        surf = under.heights(low + max(0.05, min(room, 0.3)))
        P = it.touching(under, surf, [np.eye(4)])
        over = surf(P[:, :2]) - P[:, 2]
        g = float(over.max())                                          # > 0: something is higher than the load's underside
        flat = LD.Stand(np.eye(4))
        if g > STANDS or (g < -STANDS and _held_among(it, under)):
            k = P[int(np.argmax(over))]
            on = None if g < 0 else under.one(k[0], k[1], low + max(0.05, min(room, 0.3)))[1]
            if g > STANDS:
                ends.notes.append(f"{load.name} is up to {ut.m(g, 2)} inside {_words(on)} in the project: the film starts with it "
                                  "as it is there.")
            return End(scene, load, it, E, hook, flat, lambda xy: np.full(len(xy), low), on, it.low)
        if g >= -STANDS:
            st, P = _settled(it, under, surf, np.eye(4))
            if st.tips or float(np.abs(LD.on(st.pose, it.low) - it.low).max()) < 0.005:
                st, k = flat, g
                own = lambda xy: surf(xy) - k                                                   # noqa: E731
                return End(scene, load, it, E, hook, st, own, _contact(under, st.pose, P, low + 0.05),
                           it.touching(under, surf, _way(st.pose, E)))
            _say(load, st, "stands", ends)
            return End(scene, load, it, E, hook, st, surf, _contact(under, st.pose, P, low + room),
                       it.touching(under, surf, _way(st.pose, E)))
    # it hangs somewhere else, or it hung in the air in the project: on what is under it
    level = LD.pose(LD.heading(E[:3, :3]), it.cog, now)
    z = float(min(LD.on(level, it.low)[:, 2].min(), LD.on(E, it.low)[:, 2].min()))
    surf = under.heights(z + 0.02)
    Q = LD.on(level, it.faces)
    top = float(np.max(surf(Q[:, :2])))
    if not math.isfinite(top) or top < z - 1e3 or (under.water is not None and top < under.water - 0.02):
        ends.notes.append(f"{load.name} hangs over {'the water' if under.water is not None else 'nothing'}: the film starts "
                          "with it on the hook.")
        return None
    surf = under.heights(min(z + 0.02, top + room))
    level[2, 3] += top - z
    st, P = _settled(it, under, surf, level)
    _say(load, st, "stands", ends)
    on = _contact(under, st.pose, P, min(z + 0.02, top + room))
    ends.notes.append(f"{load.name} hangs {ut.m(max(0.0, z - top), 1)} above {_words(on)}: the film starts with it standing there.")
    return End(scene, load, it, E, hook, st, surf, on, it.touching(under, surf, _way(st.pose, E)))


def _put(scene, load, it, under, E, hook, point, ends: Ends) -> End:
    """Where the load stands at the set-down ``point`` (E, hook: as it hangs over it)."""
    size = float(np.ptp(it.P[:, :2], axis=0).max())
    room = max(0.5, math.tan(math.radians(LD.TIP)) * size / 2.0)
    z_from = float(point[2]) + room
    c = LD.on(E, it.cog)
    level = LD.pose(LD.heading(E[:3, :3]), it.cog, (c[0], c[1], float(point[2])))
    level[2, 3] += float(point[2]) - LD.on(level, it.low)[:, 2].min()
    surf, on = under.heights(z_from), None
    if float(np.max(surf(LD.on(level, it.faces)[:, :2]))) < float(point[2]) - DROP:     # nothing there: the point as clicked
        surf, P = (lambda xy: np.full(len(xy), float(point[2]))), it.low                # noqa: E731
        st = LD.settle(P, it.cog, surf, level)
    else:
        st, P = _settled(it, under, surf, level)
        on = _contact(under, st.pose, P, z_from)
        P = it.touching(under, surf, _way(st.pose, E))
    if st.tips:
        ends.notes.append(f"{load.name} does not stand by itself at the set-down point: what is there does not carry it "
                          "under its centre of gravity. It is shown level.")
    _say(load, st, "ends", ends)
    return End(scene, load, it, E, hook, st, surf, on, P)


def _say(load, st: LD.Stand, verb: str, ends: Ends) -> None:
    if not st.tips and min(st.tilt, st.ground) > SAID:
        ends.notes.append(f"{load.name} {verb} {ut.deg(st.tilt, 1)} off level: the ground there is not flat.")


# ---------------------------------------------------------------------------------------------------------------------
# what it stands on is looked at again (task 0962)

def _top(ob) -> float | None:
    """How high the part ``ob`` reaches (world z, m)."""
    return None if ob is None else float(LD.on(np.array(logic.world(ob)), np.array(ob.bound_box))[:, 2].max())


def _carried(xy, c) -> bool:
    """Does ``c`` lie between the places ``xy`` it touches at (to 1 cm)? Said without ``settle``: that goes by a tenth of a
    micrometre, and a place kept in the project is rounded coarser than that."""
    way = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
    return bool((np.column_stack([np.cos(way), np.sin(way)]) @ (np.asarray(xy) - c).T).max(axis=1).min() > -0.01)


def _look(it, under, stand, rose: float = 0.0) -> dict:
    """How the load stands at ``stand`` (rest -> there) with what is under it now: ``gap`` (m; below 0: inside it), ``what``
    is there (an object or None), whether it ``tips`` there and how far it would move to stand (``off``, m). ``rose``: how
    much higher what carries it reaches since the lift was proposed (then it is looked for from that much higher)."""
    Q = LD.on(stand, it.P)
    low = float(Q[:, 2].min())
    z = max(float(Q[:, 2].max()), low + 0.5) + max(rose, 0.0)
    surf = under.heights(z, there=True)
    P = np.concatenate([it.faces, it.touching(under, surf, [stand])])
    Q = LD.on(stand, P)
    over = surf(Q[:, :2]) - Q[:, 2]
    i = int(np.argmax(over))
    out = {"gap": -float(over[i]), "what": under.what(Q[i], Q[i, 2] + float(over[i])), "tips": False, "off": 0.0}
    if abs(out["gap"]) <= 2 * STANDS and not _carried(Q[over > over[i] - STANDS / 2, :2], LD.on(stand, it.cog)[:2]):
        st, _P = _settled(it, under, surf, stand)
        out.update(tips=bool(st.tips), off=0.0 if st.tips else
                   float(np.abs(LD.on(st.pose, it.low) - LD.on(stand, it.low)).max()))
    return out


def _keep_look(ends: Ends, load) -> None:
    """How the load stands at both ends as proposed: what a later look is held against."""
    for e in (ends.start, ends.end):
        if e is not None:
            e.look = _look(ends.it, ends.under, e.stand.pose)
            e.look["top"] = _top(e.support)
    e = ends.end
    if e is not None and e.look["gap"] > STANDS and not _on_water(ends.under, e.look):
        ends.notes.append(f"{load.name} ends {_above(e.look)}: nothing carries it at the set-down point.")


def _on_water(under, seen: dict) -> bool:
    """Over the sea with nothing under it: let down into the water, not onto something."""
    return under.water is not None and seen["gap"] > 1e3


def _above(seen: dict) -> str:
    if seen["gap"] > 1e3:
        return "in the air, over nothing"
    return f"{ut.m(abs(seen['gap']), 2)} {'above' if seen['gap'] > 0 else 'inside'} {_words(seen['what'])}"


def _wrong(load, k: str, seen: dict, was: dict | None, it, under) -> tuple | None:
    """(value, sentence) when the load does not stand where the film shows it standing; None: it does, or it stands there
    as it did when the lift was proposed (``was``; None: proposed before this was kept)."""
    gap = seen["gap"]
    old = (was or {}).get("gap", 0.0)
    if k == "take" and gap > STANDS and (was is None or old > STANDS):
        if _held_among(it, under):                             # (it hangs in its machine in the project)
            return None
        if was is not None:
            return _above(seen), (f"{load.name} starts {_above(seen)}: what held it there in the project is gone or moved – "
                                  "Propose again")
    moved = abs(gap - old) > STANDS
    again = "Propose again" if k == "take" else "click the Set-down point on it once more, then Propose again"
    verb = "starts" if k == "take" else "ends"
    if k == "put" and not moved and gap > STANDS:
        if _on_water(under, seen):
            return None
        return _above(seen), (f"{load.name} {verb} {_above(seen)}: nothing carries it there – click the Set-down point on what "
                              "it goes onto, then Propose again")
    if moved and abs(gap) > STANDS:
        return _above(seen), (f"{load.name} {verb} {_above(seen)}: what it stands on moved since the lift was proposed – {again}")
    if (seen["tips"] and (moved or not (was or {}).get("tips"))) or seen["off"] - (was or {}).get("off", 0.0) > 2 * STANDS:
        how = "nothing carries it under its centre of gravity" if seen["tips"] else "it would stand otherwise"
        return "does not stand as shown", (f"{load.name} does not stay where it {verb}: {how} – what it stands on moved since "
                                           f"the lift was proposed – {again}")
    return None


def _others_move(anim) -> bool:
    """Has the animation steps of its own beside the lift's? Then what carries the load may be somewhere else at its end."""
    from .lifting_path import PREFIX
    return any(b.enabled and not b.name.startswith(PREFIX) for b in anim.blocks)


def _column(scene, load, e: dict) -> dict:
    """What lies under and beside the place the load stands at (not the crane's rope over it), as the scene is shown now: {name: its box}."""
    stand = np.array(Matrix.LocRotScale(Vector(e["poses"][0][4:]), Quaternion(e["poses"][0][:4]), None))
    it, under = _Load(scene, None, load, legs=False), _Under(scene, load)
    if not len(it.P):
        return {}
    Q = LD.on(stand, it.P)
    lo, hi = np.r_[Q[:, :2].min(axis=0) - 0.05, -math.inf], Q.max(axis=0) + 0.05
    return {ob.name: np.concatenate(under.box(ob)) for ob in under.near(lo, hi, 2000)}


def _same_place(a: dict, b: dict) -> bool:
    return a.keys() == b.keys() and all(np.abs(a[n] - b[n]).max() < STANDS / 4 for n in a)


def look_again(scene, crane, load, anim, frames: int | None = None, ends=None) -> list:
    """[{"end", "value", "words", "t"}] – the ends of the built lift at which the load does not stand as its film shows it:
    its ground went down, up or aside since it was proposed. ``ends``: those that stand in the film (None: as built)."""
    from . import lifting_sea, swing
    d = ground_of(anim)
    if d is None or crane is None or d["crane"] != crane.name or load is None or d["load"] != load.name:
        return []
    if ends is None:
        ends = [k for k, f in zip(("take", "put"), span(scene, crane)) if f is not None]
    last = int(scene.frame_end if frames is None else frames)
    out, here, sub = [], scene.frame_current, scene.frame_subframe
    a, b = span(scene, crane)
    up = max(1, int(((a or 1.0) + (b or last)) / 2.0))       # the load is in the air, not in the way (also before it is built)
    go = _others_move(anim)
    with swing._quiet():
        try:
            for k in ends:
                f = 1 if k == "take" else last
                if scene.frame_current != f:
                    scene.frame_set(f)
                if not go and up != f:      # what is there moves by keys or drivers of its own: as it is then
                    with lifting_sea.level(scene):
                        then = _column(scene, load, d[k])
                    scene.frame_set(up)
                    with lifting_sea.level(scene):
                        same = _same_place(then, _column(scene, load, d[k]))
                    if not same:
                        scene.frame_set(f)
                with lifting_sea.level(scene):
                    out += _look_at(scene, crane, load, d, k, 1.0 if k == "take" else float(last))
        finally:
            if scene.frame_current != here or scene.frame_subframe != sub:
                scene.frame_set(here, subframe=sub)
    return out


def _look_at(scene, crane, load, d: dict, k: str, t: float) -> list:
    e = d[k]
    it, under = _Load(scene, crane, load, legs=False), _Under(scene, load)
    if not len(it.P):
        return []
    r, was = e["poses"][0], e.get("look")
    stand = np.array(Matrix.LocRotScale(Vector(r[4:]), Quaternion(r[:4]), None))
    top, then = _top(_support(scene, e.get("on"))), (was or {}).get("top")
    seen = _look(it, under, stand, 0.0 if top is None or then is None else top - then)
    got = _wrong(load, k, seen, was, it, under)
    rows = [] if got is None else [{"end": k, "value": got[0], "words": got[1], "t": t}]
    from . import lifting_zones
    _SEEN[k] = {"key": _seen_key(scene, load, d), "around": lifting_zones.fingerprint(scene, crane, load), "rows": rows}
    return rows


def _seen_key(scene, load, d: dict) -> tuple:
    return scene.name, load.name, json.dumps(d, sort_keys=True)


def look_live(scene, load, around=None) -> list:
    """``look_again`` for the end the built film shows now, kept until what stands round the lift changes (``around``: its
    key; None: the caller has none, the last answer stands). At sea what Build or Check found: a drawing cannot lay the
    ship level."""
    from . import lifting_path, lifting_sea
    d = ground_of(lifting_path.path_anim(scene))
    if d is None or d["load"] != load.name:
        return []
    crane = next((c for c in lifting.plan(scene).cranes if c.name == d["crane"]), None)
    a, b = span(scene, crane) if crane is not None else (None, None)
    k = "take" if a is not None and scene.frame_current + scene.frame_subframe <= a + 1.0 else "put"
    if crane is None or (a if k == "take" else b) is None or k not in d:
        return []
    got = _SEEN.get(k)
    if got is not None and got["key"] != _seen_key(scene, load, d):
        got = None
    if lifting_sea.on(scene):
        return got["rows"] if got is not None else []
    if got is not None and (around is None or got["around"] == around):
        return got["rows"]
    rows = _look_at(scene, crane, load, d, k, 1.0 if k == "take" else float(scene.frame_end))
    if around is not None:
        _SEEN[k]["around"] = around
    return rows


def work_out(scene, crane, load, rig, point, plan) -> tuple:
    """(proposal, ``Ends``). ``plan(values, target, least)`` -> ``core.lifting_path.Proposal`` with this crane; ``point``: where
    the load goes (world, m)."""
    from . import lifting_rig as RG
    from . import lifting_zones as LZ
    ends = Ends()
    now = lifting.values(scene, crane)
    speeds = plan.speeds
    hook = lifting.hook_world(scene, crane)
    ends.it = it = _Load(scene, crane, load)
    ends.under = under = _Under(scene, load)
    M0 = np.array(RG._hook_motion(scene, crane).matrix_world)
    ends.local = LD.on(np.linalg.inv(M0), hook)
    kw = {"charts": lifting.charts_of(crane), "setup": lifting.setup(scene, crane), "load_kg": plan.load_kg,
          "hook_block_kg": lifting.hook_block_kg(crane), "boom_m": lifting.boom_kept(crane)}
    height = lambda x, y, z: float(lifting.to_model(crane, (x, y, z)) @ rig.up)                      # noqa: E731
    # the pick
    before = free = now
    st = _start(scene, load, it, under, hook, ends)
    if st is not None:
        a = P.at_height(rig, now, height(hook[0], hook[1], st.tight - st.slack), **kw)
        b = P.at_height(rig, now, height(hook[0], hook[1], st.free + OFF), **kw)
        if a is None or b is None:
            ends.notes.append(f"The hook cannot go down far enough for {load.name} to stand at the start: the film starts with it "
                              "on the hook.")
        else:
            ends.start, before, free = st, a, b
    # the set-down: the way the load looks there comes from the crane's own motion, so once to find out …
    point = np.asarray(point, float)
    guess = np.array([point[0], point[1], max(point[2] + float(hook[2]) - float(LD.on(it.E, it.low)[:, 2].min()), point[2])])
    least = height(hook[0], hook[1], hook[2])
    pr = plan(free, guess, least)
    if not pr.ok:
        return pr, ends
    motion = LZ.motion_of(crane, rig)
    hoist = rig.role["hoist"]
    M = np.asarray(motion(hoist, {**now, **pr.end}), float) @ np.linalg.inv(np.asarray(motion(hoist, now), float))
    over = LD.on(M, hook)
    M[:2, 3] += point[:2] - over[:2]
    over = LD.on(M, hook)
    en = _put(scene, load, it, under, M @ it.E, over, point, ends)
    # … and once more to the height at which it just hangs free there
    pr = plan(free, np.array([point[0], point[1], en.free + OFF]), least)
    if not pr.ok:
        return pr, ends
    last = {**now, **pr.end}
    after = P.at_height(rig, last, height(point[0], point[1], en.tight - en.slack), **kw)
    if after is None:
        ends.notes.append(f"The hook cannot go down far enough to put {load.name} down: the film ends with it just above the ground.")
        after = last
    else:
        ends.end = en
    _keep_look(ends, load)
    pr.end = last
    out = P.with_ground(rig, pr, before, free, after, speeds)
    least_s = P.least_seconds(rig, out.steps, {**now, **before}, speeds)
    out.least = least_s
    return out, ends


# ---------------------------------------------------------------------------------------------------------------------
# Build and Stop

def _basis(emp) -> Matrix:
    """The empty's own place: how the load hangs."""
    if BASIS in emp:
        v = list(emp[BASIS])
        return Matrix.LocRotScale(Vector(v[:3]), Quaternion(v[3:7]), None)
    return emp.matrix_basis.copy()


def ground_of(anim) -> dict | None:
    """What ``Ends.text`` stored in the lift's steps."""
    text = next((b.lift_ground for b in anim.blocks if b.lift_ground), "") if anim is not None else ""
    try:
        return json.loads(text) if text else None
    except ValueError:
        return None


def _place(rows, u: float) -> np.ndarray:
    return LD.between(rows, u)


def prepare(scene, anim, frames: int) -> list[str]:
    """Build, before the loads swing: which frames the load stands or rides up; ``swing`` holds it still there."""
    _JOB.clear()
    LAST.clear()
    d = ground_of(anim)
    if d is None:
        return []
    from . import joints, lifting_sea, swing
    pl = lifting.plan(scene)
    crane = next((c for c in pl.cranes if c.name == d["crane"]), None)
    load = next((ld for ld in pl.loads if ld.name == d["load"]), None)
    if crane is None or crane.root is None or load is None or load.rig_state != "HUNG" or load.hung_on != crane.name \
            or load.hang is None or load.hang.parent is None:
        return [f"The lift does not start standing: {d['load']} does not hang on {d['crane']} – Hang on the hook, then Propose again"]
    if np.abs(np.subtract(_hang_print(load), d["hang"])).max() > 2e-3:
        return [f"The lift does not start or end standing: {load.name} was hung on the hook again since it was proposed – "
                "Propose again"]
    mo = load.hang.parent
    j = next((x for x in scene.fresing.joints if x.motion == mo), None)
    if j is None:
        return []
    joint_name = j.name
    here = scene.frame_current
    with swing._quiet():
        try:
            at, _read = swing._places(scene, [j], frames)
        finally:
            scene.frame_set(here)
    M = np.asarray(at[mo.name], float)
    hook = np.einsum("nij,j->ni", M[:, :3, :3], np.asarray(d["hook"], float)) + M[:, :3, 3]
    sea = lifting_sea.on(scene)
    rate = scene.render.fps_base / scene.render.fps
    out, notes = {}, []
    for k in ("take", "put"):
        e = d.get(k)
        if e is None:
            continue
        S = None
        if sea:
            ob = _support(scene, e["on"])
            if ob is not None:
                way = lifting_sea.Way(ob)
                if way.key:
                    S = np.array([np.array(way.at(f, f * rate)) for f in range(1, frames + 1)])
        h = hook if S is None else np.einsum("nij,nj->ni", np.linalg.inv(S)[:, :3, :3], hook) + np.linalg.inv(S)[:, :3, 3]
        low = (h[:, 2] < e["free"]) & (np.linalg.norm(h[:, :2] - e["xy"], axis=1) < NEAR)
        mid = int(np.argmax(hook[:, 2]))
        if k == "take":
            f = np.flatnonzero(low[: mid + 1])
            span = (0, int(f[-1])) if len(f) and low[0] else None
        else:
            f = np.flatnonzero(low[mid:]) + mid
            span = (int(f[0]), frames - 1) if len(f) and low[-1] else None
        if span is None:
            if sea and S is None:
                notes.append(f"{load.name} does not {'start' if k == 'take' else 'end'} standing: nothing that goes with the ship "
                             "is under it there")
                continue
            notes.append(f"{load.name} does not {'start' if k == 'take' else 'end'} standing: the crane is not over where it stands "
                         "– Propose again")
            continue
        rows = np.array([np.array(Matrix.LocRotScale(Vector(r[4:]), Quaternion(r[:4]), None)) for r in e["poses"]])
        out[k] = {**e, "span": span, "S": S, "dh": h[:, 2] - e["free"], "rows": rows, "drop": np.array(e["drop"])}
    if out:
        j = joints.find(scene, joint_name)
        if j is None or j.motion != mo:
            return [*notes, f"{joint_name} changed during Build – Propose again"]
        _JOB.update(scene=scene.name, crane=crane.name, load=load.name, joint=j.name, M=M, frames=frames, ends=out)
        LAST["seen"] = look_again(scene, crane, load, anim, frames, list(out))       # task 0962
        notes += [x["words"] for x in LAST["seen"]]
    return notes


def held(j) -> list:
    """The frames (from 0) at which what hangs on this hoist joint stands on the ground or comes off it."""
    if _JOB.get("joint") != j.name:
        return []
    return [f for e in _JOB["ends"].values() for f in range(e["span"][0], e["span"][1] + 1)]


def bake(scene) -> list[str]:
    """Build, after the loads' swing: the load's own keys and the slings'."""
    if not _JOB or _JOB["scene"] != scene.name:
        return []
    from . import animation
    load = next(ld for ld in lifting.plan(scene).loads if ld.name == _JOB["load"])
    emp, M, n = load.hang, _JOB["M"], _JOB["frames"]
    B0 = np.array(_basis(emp))
    mpi = np.array(emp.matrix_parent_inverse)
    H = M @ (mpi @ B0)                                       # as it would hang, every frame
    basis = np.tile(B0, (n, 1, 1))
    D = np.tile(np.eye(4), (n, 1, 1))                         # what the ground does to it, seen from where it hangs
    for k, e in _JOB["ends"].items():
        for f in range(e["span"][0], e["span"][1] + 1):
            dh = float(e["dh"][f])
            u = 1.0 if dh >= 0.0 else 0.0 if dh <= e["drop"][0] else \
                float(np.interp(dh, e["drop"], np.linspace(0.0, 1.0, len(e["drop"]))))
            if u >= 1.0:
                continue
            S = np.eye(4) if e["S"] is None else e["S"][f]
            up = H[f].copy()                                  # as it hangs, just free
            up[2, 3] -= dh
            last = S @ e["rows"][-1]
            fix = LD.between([np.eye(4), up @ np.linalg.inv(last)], u)     # (the hook a little beside where it was thought)
            E = fix @ S @ _place(e["rows"], u)
            D[f] = np.linalg.inv(H[f]) @ E
            basis[f] = np.linalg.inv(M[f] @ mpi) @ E
    mode = emp.rotation_mode
    q0 = Matrix(B0.tolist()).to_quaternion()
    emp[BASIS] = [*B0[:3, 3].tolist(), *q0, float(_modes().index(mode))]
    emp.rotation_mode = "QUATERNION"
    quats, prev = np.empty((n, 4)), q0
    for i in range(n):
        q = Matrix(basis[i][:3, :3].tolist()).to_quaternion()
        if q.dot(prev) < 0.0:
            q.negate()
        quats[i], prev = q, q
    from .swing import _thin
    cb = animation._channelbag(emp, "OBJECT")
    for path, rows in (("location", basis[:, :3, 3]), ("rotation_quaternion", quats)):
        for i in range(rows.shape[1]):
            animation._write(cb, path, i, _thin(rows[:, i], 1e-7))
    drawn = _slings(scene, load, D, mpi @ B0)
    span = {"crane": _JOB["crane"], "load": load.name}
    for k, e in _JOB["ends"].items():
        a, b = e["span"]
        span[k] = float(min(b + 2, n) if k == "take" else max(a, 1))     # the frame (from 1) it is free / still free
    scene[SPAN] = json.dumps(span)
    LAST.update(D=D, spans={k: e["span"] for k, e in _JOB["ends"].items()}, slings=drawn, H=H)
    _JOB.clear()
    return []


def _modes() -> tuple:
    from .swing import MODES
    return MODES


def _rides_with_load(ob, load) -> bool:
    return ob.parent is not None and ob.parent != load.hang.parent and ob.parent != load.hang


def _slings(scene, load, D, own) -> list:
    """The legs' shape keys: per leg how far its loose end is from where it hangs, and how far it hangs through."""
    from . import lifting_rig as RG
    from . import lifting_wrap as LW
    from . import animation
    crane = next(c for c in lifting.plan(scene).cranes if c.name == load.hung_on)
    legs = _legs(scene, crane, load)
    cand = []
    for r in load.rig_objects:
        ob = r.obj
        if ob is None or ob.type != "MESH" or not len(ob.data.vertices):
            continue
        wrap = LW.KEY in ob
        if not wrap and not ob.name.startswith(RG.SLING):
            continue
        V = np.empty(len(ob.data.vertices) * 3, np.float32)
        ob.data.vertices.foreach_get("co", V)
        if wrap:                                             # a child of its part, which rides with the load
            A = np.asarray(LW.rest_world(load, ob.parent), float) @ np.array(ob.matrix_parent_inverse @ ob.matrix_basis)
        else:                                                # a child of the hook
            A = np.linalg.inv(own) @ np.array(ob.matrix_parent_inverse @ ob.matrix_basis)
        cand.append([ob, wrap, A, LD.on(A, V.reshape(-1, 3)), []])
    if not cand:
        return []
    for leg in legs:                                         # the sling whose ends are nearest to the leg's
        near = [float(np.linalg.norm(V - leg[1], axis=1).min() + np.linalg.norm(V - leg[2], axis=1).min())
                for _o, _w, _A, V, _l in cand]
        cand[int(np.argmin(near))][4].append(leg)
    out = []
    n = len(D)
    spans = _JOB["ends"]
    for ob, wrap, A, V, mine in cand:
        if not mine:
            continue
        if wrap:
            mine = [(name, *LD.drawn(V, t, b)) for name, t, b in mine]
        which, x = LD.shares(V, [(t, b) for _n, t, b in mine], np.reshape(json.loads(ob[LW.KEY]).get("line") or [], (-1, 3)) if wrap else None)
        me = ob.data
        if me.users > 1:
            ob.data = me = me.copy()
        turn = np.linalg.inv(A[:3, :3])                      # rest -> the mesh's own directions
        if me.shape_keys is None:
            ob.shape_key_add(name="Basis", from_mix=False)
        base = np.empty(len(V) * 3, np.float32)
        me.shape_keys.key_blocks[0].data.foreach_get("co", base)
        base = base.reshape(-1, 3)
        rows = {}
        for i, (name, t, b) in enumerate(mine):
            on = which == i
            long = float(np.linalg.norm(t - b))
            lo = 0.0 if wrap else float(x[on].min()) if on.any() else 0.0
            hi = float(x[on].max()) if on.any() else 1.0
            eye = _eye(long)
            lo, hi = lo + eye, max(hi - eye, lo + 0.1)
            w = np.where(on, np.clip((x - lo) / max(hi - lo, 1e-6), 0.0, 1.0), 0.0)
            piece = (hi - lo) * long
            p, q = b + lo * (t - b), b + hi * (t - b)        # the free part of the leg: load's end, hook's end
            # seen from the hook the load's end moves; seen from the load the hook's end does
            if wrap:
                ends = _moved_by(np.linalg.inv(D), q)
                gap, share = ends - q, w
                chord = np.linalg.norm(ends - p, axis=1)
            else:
                ends = _moved_by(D, p)
                gap, share = ends - p, np.where(on, 1.0 - w, 0.0)
                chord = np.linalg.norm(q - ends, axis=1)
            sag = LD.bow(chord, piece)
            still = np.abs(D - np.eye(4)).max(axis=(1, 2)) < 1e-9
            sag[still] = 0.0
            gap[still] = 0.0
            for a in range(3):
                ax = np.zeros(3)
                ax[a] = 1.0
                rows[f"{KEY}{name} {'xyz'[a]}"] = (share[:, None] * (turn @ ax), gap[:, a])
            for k, e in spans.items():
                way = np.asarray(e["ways"].get(name, (0.0, 0.0, -1.0)), float)
                s = np.zeros(n)
                a, z = e["span"]
                s[a:z + 1] = sag[a:z + 1]
                if wrap:                                     # (kept as seen from the hook, which looks the same way)
                    way = D[a if k == "take" else z][:3, :3].T @ way
                rows[f"{KEY}{name} {k}"] = ((4.0 * w * (1.0 - w))[:, None] * (turn @ way), s)
        keys = me.shape_keys
        cb = None
        for name, (shift, values) in rows.items():
            if np.abs(values).max() < 1e-6:
                continue
            kb = ob.shape_key_add(name=name, from_mix=False)
            kb.slider_min, kb.slider_max = -10.0, 10.0
            kb.data.foreach_set("co", (base + shift.astype(np.float32)).ravel())
            cb = cb or animation._channelbag(keys, "KEY")
            from .swing import _thin
            animation._write(cb, f'key_blocks["{kb.name}"].value', 0, _thin(values, 1e-6))
        out.append(ob.name)
    return out


def _moved_by(D, p) -> np.ndarray:
    """(n, 3): the point ``p`` moved by each of ``D`` (n, 4, 4)."""
    return np.einsum("nij,j->ni", D[:, :3, :3], np.asarray(p, float)) + D[:, :3, 3]


def after_clear(scene) -> None:
    """Stop, or the next Build: the load hangs, its slings are straight."""
    for ld in lifting.plan(scene).loads:
        emp = ld.hang
        if emp is not None and BASIS in emp:
            drop(scene, ld)
    if SPAN in scene:
        del scene[SPAN]
    _JOB.clear()


def drop(scene, load) -> None:
    """The load hangs on its hook again: its own keys go (Stop; Hang on the hook or Set down at a frame of a built film)."""
    emp = load.hang
    if emp is None or BASIS not in emp:
        return
    from . import animation, swing
    v = list(emp[BASIS])
    ad = emp.animation_data
    if ad is not None and ad.action is not None and ad.action.get(animation.TAG):
        act = ad.action
        ad.action = None
        if act.users == 0:
            bpy.data.actions.remove(act)
    emp.location, emp.rotation_quaternion = v[:3], v[3:7]
    emp.rotation_mode = swing.MODES[int(v[7])]
    if emp.rotation_mode != "QUATERNION":
        emp.matrix_basis = Matrix.LocRotScale(Vector(v[:3]), Quaternion(v[3:7]), None)
    del emp[BASIS]
    for r in load.rig_objects:
        ob = r.obj
        keys = getattr(ob.data, "shape_keys", None) if ob is not None and ob.type == "MESH" else None
        if keys is None or not any(k.name.startswith(KEY) for k in keys.key_blocks):
            continue
        act = keys.animation_data.action if keys.animation_data is not None else None
        ob.shape_key_clear()
        if act is not None and act.users == 0:
            bpy.data.actions.remove(act)


def web_begin(scene) -> list:
    """For a web 3D export: a sling goes into the page as one stiff thing, so it goes there straight, not as slack as it is at the
    frame shown. The shape keys it stilled; ``web_end`` gives them back."""
    out = []
    for ld in lifting.plan(scene).loads:
        for r in ld.rig_objects:
            keys = getattr(r.obj.data, "shape_keys", None) if r.obj is not None and r.obj.type == "MESH" else None
            for kb in keys.key_blocks if keys is not None else ():
                if kb.name.startswith(KEY) and not kb.mute:
                    kb.mute = True
                    out.append((keys, kb.name))
    if out:
        lifting._update()
    return out


def web_end(stilled: list) -> None:
    for keys, name in stilled:
        kb = keys.key_blocks.get(name)
        if kb is not None:
            kb.mute = False


def again(scene, anim, frames: int, swing_again) -> list[str]:
    """Both once more in the same Build: the ship moves otherwise now (task 0839b)."""
    for ld in lifting.plan(scene).loads:
        drop(scene, ld)
    notes = prepare(scene, anim, frames)
    swing_again()
    return notes + bake(scene)


# ---------------------------------------------------------------------------------------------------------------------
# what the plan reads while a film is built

def off(emp) -> np.ndarray:
    """What takes the ground's part off a place in the world (4 x 4): the load as it hangs."""
    up = np.array(logic.world(emp.parent), dtype=float) @ np.array(emp.matrix_parent_inverse)
    return up @ np.array(_basis(emp)) @ np.linalg.inv(up @ np.array(emp.matrix_basis))


def standing(load) -> bool:
    """Does the built film show the load on the ground, or coming off it, now?"""
    emp = getattr(load, "hang", None)
    if emp is None or BASIS not in emp:
        return False
    return float(np.abs(np.array(_basis(emp)) - np.array(emp.matrix_basis)).max()) > 1e-5


def stands_at(scene, load) -> np.ndarray | None:
    """The load's place (4 x 4) where the built film shows it standing now; None: it hangs, or is coming off."""
    from . import lifting_path
    from . import lifting_rig as RG
    d = ground_of(lifting_path.path_anim(scene)) if standing(load) else None
    if d is None or d["load"] != load.name:
        return None
    now = RG.rest_matrix(load)
    for k in ("take", "put"):
        if k in d:
            r = d[k]["poses"][0]
            if np.abs(np.array(Matrix.LocRotScale(Vector(r[4:]), Quaternion(r[:4]), None)) - now).max() < 2e-3:
                return now
    return None


def span(scene, crane) -> tuple:
    """(the first frame at which the load hangs free, the last one) of the built lift of ``crane``; None each: no such."""
    try:
        d = json.loads(scene.get(SPAN) or "null")
    except ValueError:
        d = None
    if not d or d["crane"] != crane.name:
        return None, None
    return d.get("take"), d.get("put")


def clipped(scene, crane):
    """frame -> the frame whose joint values count for the checks: while the load stands, those at which it comes free."""
    a, b = span(scene, crane)
    if a is None and b is None:
        return lambda f: f

    def at(f: float) -> float:
        if a is not None and f < a:
            f = a
        return b if b is not None and f > b else f
    return at


def values(scene, crane) -> dict:
    """The joints now, for the checks (``clipped``)."""
    now = float(scene.frame_current) + float(scene.frame_subframe)
    if SPAN not in scene or clipped(scene, crane)(now) == now:
        return lifting.values(scene, crane)
    ld = next((x for x in lifting.plan(scene).loads if x.hung_on == crane.name), None)
    if not standing(ld):
        return lifting.values(scene, crane)
    from . import lifting_path
    return lifting_path.reader(scene, crane)[0](now)
