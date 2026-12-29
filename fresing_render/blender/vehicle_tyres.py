"""Tyres that squash (task 0847e, studies 0300 E and 0598 V9): a flat where the tyre stands, walls that bulge beside it.

The sums are ``core/vehicle_tyres.py``; how deep each tyre is pressed in at every picture comes from the ride (``core/vehicle_ride.py``:
every wheel is a spring there). This module puts them on the parts:

* **the pressure** – Round (as drawn), Hard, Normal, Soft – is one word in the vehicle's text (``ride.tyres``);
* at **Build** the tyres of a vehicle that drives get one modifier, ``FR tyre``: Geometry Nodes that shape the part's own mesh. Two things of
  it are keyed at every picture: how far the hub is from the ground and which way the ground looks, in the vehicle's own place. No Python
  while it plays or renders, and it works with scripts off;
* **Stop** (``cleared``) takes the modifiers and the clash check's stand-in shapes off again: nothing of it stays in the project.

Only parts that reach the tyre's radius are shaped (a tyre of several parts: all of them; the rim never). Twins are two tyres on one hub.
Wheels that run inside a track of 4 Motion > Tracks and belts stay round, and so does the whole vehicle.
"""

from __future__ import annotations

import time
import weakref

import bpy
import numpy as np

from ..core import vehicle_rig as V
from ..core import vehicle_tyres as T
from . import vehicle_rig as VR

MOD = "FR tyre"                     # the modifier on a tyre …
TREE = "FR tyre 1"                  # … and its node group (another shape = another number)
MESH = "FR tyre for the clash check"
KEYED = ("Reach", "Up")             # the inputs that get keys
PENDING: dict = {}                  # scene name -> the running Build (weak: one that failed half way leaves nothing for the next)
STATS: dict = {}                    # the last Build: tyres, seconds, the deepest (m)


# ------------------------------------------------------------------------------------------------ the setting

def get(rig) -> str:
    return T.pressure_of(VR.spec(rig))


def put(rig, pressure: str) -> None:
    """Into both texts, as the ride's settings: the joints stay as they are; a built animation is out of date."""
    from . import vehicle_ride
    for name in ("data", "made"):
        if getattr(rig, name):
            sp = VR._load(getattr(rig, name))
            r = dict(sp.get("ride") or {})
            r.pop("tyres", None)
            if pressure in T.STIFF:
                r["tyres"] = pressure
            sp["ride"] = r
            if not r:
                sp.pop("ride")
            setattr(rig, name, VR._text(sp))
    vehicle_ride._changed(rig)


# ------------------------------------------------------------------------------------------------ what its wheels look like

class _Tyre:
    """One part drawn as tyre: its wheel's look and where its hub is, in the part's own coordinates."""

    def __init__(self, ob, look, hub, axle, size: float):
        self.ob, self.look, self.hub, self.axle, self.size = ob, look, hub, axle, size


class Wheels:
    """The tyres of one vehicle, read from its parts in the CAD pose. ``why`` = why they stay round, or ""."""

    def __init__(self, scene, rig, sp: dict):
        from .auto_joints import _cad_world
        from .ground_drag import _points_of, _tris_of
        self.tyres: dict = {}                                          # wheel key -> [_Tyre]
        self.why = "its wheels run in a track" if on_track(scene, rig, sp) else ""
        if self.why:
            return
        ids = {u for _i, _s, d in V.stations(sp) for u in d["wheel"]["parts"]}
        parts: dict = {}
        for ob in VR.parts_below(rig.top, scene):
            if VR._uid(ob) in ids:
                parts.setdefault(VR._uid(ob), []).append(ob)
        memo: dict = {}
        F = np.linalg.inv(np.array(_cad_world(rig.top, memo) @ VR.frame(rig), float))
        for i, s, d in V.stations(sp):
            r, at, axle = V.radius(d), V.centre(d), V.unit(d["wheel"].get("axis", V.Y))
            obs = [ob for u in d["wheel"]["parts"] for ob in parts.get(u, ()) if ob.data is not None and len(ob.data.vertices)]
            Ws = [F @ np.array(_cad_world(ob, memo), float) for ob in obs]
            lk = T.look([(*T.round_of(_points_of(ob.data) @ W[:3, :3].T + W[:3, 3], at, axle), _tris_of(ob.data))
                         for ob, W in zip(obs, Ws)], r)
            if lk is None:
                self.why = f"no part of its wheel {V.key(i, s)} is as big as its tyre"
                return
            mine = []
            for n in lk.tyre:
                W = Ws[n]
                size = np.linalg.norm(W[:3, :3], axis=0)
                if np.ptp(size) > 1e-3 * size.max():
                    self.why = f"'{obs[n].name}' is not scaled the same all ways"
                    return
                B = np.linalg.inv(W)
                mine.append(_Tyre(obs[n], lk, B[:3, :3] @ at + B[:3, 3], V.unit(B[:3, :3] @ axle), float(size.mean())))
            self.tyres[V.key(i, s)] = mine

    def walls(self) -> dict | None:
        return None if self.why else {k: ts[0].look.wall for k, ts in self.tyres.items()}


def on_track(scene, rig, sp: dict) -> bool:
    """A chain runs round its wheels: they carry on rollers, not on air."""
    tracks = [w for t in scene.fresing.tracks for w in t.wheels]
    if not tracks:
        return False
    mine = {u for _i, _s, d in V.stations(sp) for u in d["wheel"]["parts"]}
    names = {j.name for k, j in VR.joints_of(scene, rig).items() if k.endswith(".roll")}
    return any(w.joint in names or w.part_uid in mine for w in tracks)


# ------------------------------------------------------------------------------------------------ the nodes

def _tree():
    ng = bpy.data.node_groups.get(TREE)
    if ng is not None and ng.library is None and len(ng.nodes) > 2:
        return ng
    return _Nodes().tree


class _Nodes:
    """``core/vehicle_tyres.shaped`` as nodes (the tests hold the two together)."""

    def __init__(self):
        t = self.tree = bpy.data.node_groups.new(TREE, "GeometryNodeTree")
        t.is_modifier = True
        for name, kind, default in (("Geometry", "Geometry", None), ("Vehicle", "Object", None), ("Reach", "Float", 1.0),
                                    ("Up", "Vector", (0.0, 0.0, 1.0)), ("Hub", "Vector", None), ("Axle", "Vector", (0.0, 1.0, 0.0)),
                                    ("Radius", "Float", 1.0), ("Rim", "Float", T.RIM), ("Middle", "Float", 0.0), ("Apart", "Float", 0.0),
                                    ("Half width", "Float", 0.1), ("Bulge", "Float", T.BULGE), ("Finer", "Int", 0)):
            s = t.interface.new_socket(name, in_out="INPUT", socket_type="NodeSocket" + kind)
            if default is not None:
                s.default_value = default
        t.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        self._make()
        for i, n in enumerate(t.nodes):
            n.location = (190.0 * (i % 12), -230.0 * (i // 12))

    def _node(self, kind: str, links=(), **props):
        n = self.tree.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        for k, v in dict(links).items():
            self._link(v, n.inputs[k])
        return n

    def _link(self, a, b) -> None:
        if isinstance(a, (int, float, tuple)):
            b.default_value = a
        else:
            self.tree.links.new(a, b)

    def m(self, op: str, *a, clamp=False):
        return self._node("ShaderNodeMath", dict(enumerate(a)), operation=op, use_clamp=clamp).outputs[0]

    def v(self, op: str, a, b=None, scale=None):
        n = self._node("ShaderNodeVectorMath", {0: a}, operation=op)
        if b is not None:
            self._link(b, n.inputs[1])
        if scale is not None:
            self._link(scale, n.inputs["Scale"])
        return n.outputs["Value" if op in ("DOT_PRODUCT", "LENGTH") else "Vector"]

    def pick(self, test, no, yes):
        return self._node("GeometryNodeSwitch", {0: test, 1: no, 2: yes}, input_type="FLOAT").outputs[0]

    def _make(self) -> None:
        m, v = self.m, self.v
        i = self._node("NodeGroupInput").outputs
        radius, rim = i["Radius"], i["Rim"]
        geo = self._node("GeometryNodeSubdivideMesh", {"Mesh": i["Geometry"], "Level": i["Finer"]}).outputs[0]
        # the ground's way up, from the vehicle's place to the part's own (it goes round with the wheel)
        car = self._node("GeometryNodeObjectInfo", {"Object": i["Vehicle"]}).outputs["Transform"]
        own = self._node("GeometryNodeObjectInfo", {"Object": self._node("GeometryNodeSelfObject").outputs[0]}).outputs["Transform"]
        inv = self._node("FunctionNodeInvertMatrix", {0: own}).outputs[0]
        up = self._node("FunctionNodeTransformDirection", {0: i["Up"], 1: car}).outputs[0]
        up = v("NORMALIZE", self._node("FunctionNodeTransformDirection", {0: up, 1: inv}).outputs[0])
        # a point's place round the hub
        d = v("SUBTRACT", self._node("GeometryNodeInputPosition").outputs[0], i["Hub"])
        a = v("DOT_PRODUCT", d, i["Axle"])
        out = v("SUBTRACT", d, v("SCALE", i["Axle"], scale=a))
        q, e = v("LENGTH", out), v("NORMALIZE", out)
        down = m("MULTIPLY", v("DOT_PRODUCT", e, up), -1.0)
        high = m("MULTIPLY_ADD", a, v("DOT_PRODUCT", i["Axle"], up), i["Reach"])
        wall = m("SUBTRACT", radius, rim)
        most = m("MULTIPLY", wall, T.DEEPEST)

        def shorter(cosine):
            by = m("SUBTRACT", radius, m("DIVIDE", high, m("MAXIMUM", cosine, 0.05)))
            return m("MINIMUM", m("MAXIMUM", self.pick(m("GREATER_THAN", cosine, 0.05), 0.0, by), 0.0), most)
        by = shorter(down)
        start = m("SUBTRACT", radius, m("MULTIPLY", by, 1.0 + T.SOFTLY))
        new = m("MULTIPLY_ADD", m("SUBTRACT", q, start), T.SOFTLY / (1.0 + T.SOFTLY), start)
        pressed = m("MULTIPLY", m("GREATER_THAN", q, start), m("GREATER_THAN", by, 0.0))
        new = self.pick(pressed, q, new)
        wide = shorter(m("COSINE", m("DIVIDE", m("ARCCOSINE", m("MINIMUM", m("MAXIMUM", down, -1.0), 1.0)), T.WIDE)))
        u = m("DIVIDE", m("SUBTRACT", q, rim), wall, clamp=True)
        between = m("MULTIPLY", m("GREATER_THAN", q, rim), m("LESS_THAN", q, radius))
        off = m("SUBTRACT", a, i["Middle"])
        one = self.pick(m("LESS_THAN", off, 0.0), i["Apart"], m("MULTIPLY", i["Apart"], -1.0))
        s = m("MINIMUM", m("MAXIMUM", m("DIVIDE", m("SUBTRACT", off, one), i["Half width"]), -1.0), 1.0)
        side = m("MULTIPLY", m("MULTIPLY", m("MULTIPLY", u, m("SUBTRACT", 1.0, u)), 4.0), m("MULTIPLY", s, m("MULTIPLY", wide, i["Bulge"])))
        place = v("ADD", i["Hub"], v("ADD", v("SCALE", i["Axle"], scale=m("ADD", a, side)), v("SCALE", e, scale=new)))
        # the CAD part's own normals go along with the shape (from the sums: a CAD wall's long thin triangles would show as streaks):
        # what looked outwards looks at the ground on the flat, a wall leans as steep as its bulge
        keep = self._node("GeometryNodeCaptureAttribute", {"Geometry": geo}, domain="POINT")
        keep.capture_items.new("VECTOR", "Drawn")
        keep.capture_items.new("VECTOR", "Turned by")
        n = self._node("GeometryNodeInputNormal").outputs["Normal"]
        flat = v("NORMALIZE", v("SUBTRACT", v("SCALE", i["Axle"], scale=v("DOT_PRODUCT", i["Axle"], up)), up))
        on = m("MULTIPLY", pressed, v("DOT_PRODUCT", n, e))
        lean = m("MULTIPLY", m("DIVIDE", m("MULTIPLY", m("SUBTRACT", 1.0, m("MULTIPLY", u, 2.0)), 4.0), wall),
                 m("MULTIPLY", s, m("MULTIPLY", wide, i["Bulge"])))
        lean = m("MULTIPLY", m("MULTIPLY", lean, between), v("DOT_PRODUCT", n, i["Axle"]))
        by_flat = v("SCALE", v("SUBTRACT", flat, e), scale=on)
        self._link(n, keep.inputs["Drawn"])
        self._link(v("SUBTRACT", by_flat, v("SCALE", e, scale=lean)), keep.inputs["Turned by"])
        put = self._node("GeometryNodeSetPosition", {"Geometry": keep.outputs["Geometry"], "Position": place}).outputs[0]
        new_n = v("NORMALIZE", v("ADD", keep.outputs["Drawn"], keep.outputs["Turned by"]))
        put = self._node("GeometryNodeSetMeshNormal", {"Mesh": put, "Custom Normal": new_n}, mode="FREE", domain="POINT").outputs[0]
        self._node("NodeGroupOutput", {0: put})


def _inputs(ng) -> dict:
    return {s.name: s.identifier for s in ng.interface.items_tree if s.item_type == "SOCKET" and s.in_out == "INPUT"}


# ------------------------------------------------------------------------------------------------ Build

class _Job:
    """What one vehicle's tyres get in this Build: every drive of it adds its pictures."""

    def __init__(self, rig, wheels: Wheels):
        self.uid, self.wheels = rig.uid, wheels
        self.rows: dict = {}                                           # wheel key -> [(first frame, reach (n,), up (n, 3))]
        self.still = 0.0


def before(k, scene, rig, sp: dict, label: str) -> dict | None:
    """Called by the ride before it is worked out: how high its tyres' walls are, or None = they stay round."""
    if T.pressure_of(sp) == T.ROUND:
        return None
    jobs = _jobs(k, scene)
    job = jobs.get(rig.uid)
    if job is None:
        job = jobs[rig.uid] = _Job(rig, Wheels(scene, rig, sp))
        if job.wheels.why:
            k.warnings.append(f"'{label}': the tyres of '{rig.name}' stay round: {job.wheels.why}")
    return job.wheels.walls()


def _jobs(k, scene) -> dict:
    if "tyres" not in k.__dict__:
        k.__dict__["tyres"] = {}
        PENDING[scene.name] = weakref.ref(k)
    return k.__dict__["tyres"]


def keep(k, scene, rig, ride, f0: int) -> None:
    """A ride was worked out (``vehicle_ride.AFTER``): where the ground is, as its vehicle sees it."""
    job = _jobs(k, scene).get(rig.uid)
    if job is None or not ride.contact:
        return
    n = len(k_frames(ride, k, scene, f0))
    job.still = ride.squash
    F = np.array(VR.frame(rig), float)[:3, :3] @ np.transpose(ride.place[:n, :3, :3], (0, 2, 1))
    for key, (reach, up) in ride.contact.items():
        rows = job.rows.setdefault(key, [])
        rows[:] = [(g0, r[:f0 - g0], u[:f0 - g0]) for g0, r, u in rows if g0 < f0]
        rows.append((f0, reach[:n], np.einsum("nij,nj->ni", F, up[:n])))


def k_frames(ride, k, scene, f0: int) -> range:
    """The pictures of a ride that are keyed: its drive's and those in which it comes to rest."""
    from . import vehicle_ride
    n = len(ride.place) - ride.tail
    return range(f0, f0 + n + max(min(ride.tail, vehicle_ride._film_end(k) - (f0 + n - 1)), 0))


def rolling(k, scene, rig, key: str, r: float) -> float:
    """The radius a wheel of this Build rolls with (``vehicle_drive.turn_wheels``): on the whole its flat does not slip."""
    job = _jobs(k, scene).get(rig.uid)
    return T.rolling(r, job.still) if job is not None and key in job.rows else r


def after(scene, warnings) -> None:
    """At the end of a Build (``drive.after``: the parts' own actions are settled): the modifiers and their keys."""
    k = PENDING.pop(scene.name, lambda: None)()
    jobs = k.__dict__["tyres"] if k is not None else {}
    STATS.clear()
    t0, count, deepest = time.perf_counter(), 0, 0.0
    shapes: dict = {}
    for job in jobs.values():
        rig = VR.by_uid(scene, job.uid)
        for key, rows in job.rows.items() if rig is not None else ():
            low = min(float(r.min()) for _f, r, _u in rows)
            for t in job.wheels.tyres[key]:
                _dress(t, rig, rows, low, shapes)
                count += 1
                deepest = max(deepest, t.look.r - low)
    STATS.update(tyres=count, seconds=time.perf_counter() - t0, deepest=deepest)


def _dress(t: _Tyre, rig, rows: list, low: float, shapes: dict) -> None:
    from . import animation, clash
    from .ground_drag import _points_of, _tris_of
    ob, lk, k = t.ob, t.look, 1.0 / t.size
    P, tri = _points_of(ob.data), _tris_of(ob.data)
    ng = _tree()
    ids = _inputs(ng)
    mod = ob.modifiers.get(MOD) or ob.modifiers.new(MOD, "NODES")
    mod.node_group = ng
    if len(ob.modifiers) > 1:
        ob.modifiers.move(list(ob.modifiers).index(mod), 0)            # first: a cut-away cuts the shape drawn
    mod.show_expanded = False
    local = T.Look(lk.r * k, lk.rim * k, lk.mid * k, lk.apart * k, lk.half * k, ())
    reach = np.concatenate([r for _f, r, _u in rows]) * k
    up = np.concatenate([u for _f, _r, u in rows])
    for name, value in {"Vehicle": rig.top, "Reach": float(reach[0]), "Up": up[0], "Hub": t.hub, "Axle": t.axle, "Radius": local.r,
                        "Rim": local.rim, "Middle": local.mid, "Apart": local.apart, "Half width": local.half,
                        "Bulge": T.bulge_of(lk, lk.r - low), "Finer": T.level(P, tri, t.hub, t.axle, local)}.items():
        getattr(mod.properties.inputs, ids[name]).value = tuple(map(float, value)) if isinstance(value, np.ndarray) else value
    # keys: a picture each while it drives, held between two drives
    frames = np.concatenate([f + np.arange(len(r)) for f, r, _u in rows])
    ends = np.cumsum([len(r) for _f, r, _u in rows]) - 1
    path = 'modifiers["{}"].properties.inputs.{}.value'.format(MOD, ids["Reach"])
    paths = [(path, 0, reach)] + [('modifiers["{}"].properties.inputs.{}.value'.format(MOD, ids["Up"]), n, up[:, n]) for n in range(3)]
    ad = ob.animation_data
    if ad is not None and ad.action is not None and ad.action.get(animation.TAG) and ad.action.users > 1:
        ad.action = ad.action.copy()                                   # (parts that show and hide together share one)
    cb = animation._channelbag(ob, "OBJECT")
    for path, n, values in paths:
        if float(np.ptp(values)) < 1e-5:                               # it stays the same: one key says it
            animation._write(cb, path, n, [(int(frames[0]), float(values[0]), "CONSTANT", "AUTO")])
            continue
        animation._write(cb, path, n, [(int(f), float(x), "CONSTANT" if i in ends else "LINEAR", "AUTO")
                                       for i, (f, x) in enumerate(zip(frames, values))])
    # the clash check looks at a tyre no bigger than it ever gets: it stands on the ground, it does not hit it
    tilt = np.abs(np.concatenate([u for _f, _r, u in rows]) @ V.unit(np.array(VR.frame(rig), float)[:3, :3] @ V.Y)).max()
    small = max(low - tilt * (abs(lk.mid) + lk.apart + lk.half) - 0.0005, lk.rim) * k
    what = (ob.data.name, *np.round([*t.hub, *t.axle], 5).tolist(), round(small, 4))
    me = shapes.get(what)
    if me is None:
        me = shapes[what] = ob.data.copy()
        me.name = MESH
        me.vertices.foreach_set("co", T.clipped(P, t.hub, t.axle, small).astype(np.float32).ravel())
        me.update()
    ob[clash.CLASH_MESH] = me


# ------------------------------------------------------------------------------------------------ Stop

def dressed(scene) -> list:
    """The parts of this scene that wear the modifier now."""
    ng = bpy.data.node_groups.get(TREE)
    if ng is None or not ng.users:
        return []
    obs = bpy.data.user_map(subset=[ng], value_types={"OBJECT"}).get(ng, ())
    return sorted((ob for ob in obs if isinstance(ob, bpy.types.Object) and scene.objects.get(ob.name) == ob), key=lambda o: o.name)


def cleared(scene) -> None:
    from . import clash
    gone = set()
    for ob in dressed(scene):
        mod = ob.modifiers.get(MOD)
        if mod is not None:
            ob.modifiers.remove(mod)
        me = ob.get(clash.CLASH_MESH)
        if isinstance(me, bpy.types.Mesh) and me.name.startswith(MESH):
            del ob[clash.CLASH_MESH]
            gone.add(me)
    for me in gone:
        if me.users == 0:
            bpy.data.meshes.remove(me)
    ng = bpy.data.node_groups.get(TREE)
    if ng is not None and ng.users == 0:
        bpy.data.node_groups.remove(ng)


def ours(mod) -> bool:
    """The web 3D page and its baked light take a tyre as it was drawn (``web3d_drawn``): this modifier does not count there."""
    return mod.type == "NODES" and mod.name == MOD


def web_left_out(scene) -> list:
    from ..core import words
    obs = dressed(scene)
    return [f"the flat of {words.plural(len(obs), 'tyre')} (round there, a little way into the ground)"] if obs else []


WEB_LEFT = web_left_out


def register() -> None:
    from . import vehicle_ride
    if keep not in vehicle_ride.AFTER:
        vehicle_ride.AFTER.append(keep)


def unregister() -> None:
    from . import vehicle_ride
    if keep in vehicle_ride.AFTER:
        vehicle_ride.AFTER.remove(keep)
    PENDING.clear()
