"""Car parks in the scene (task 0895c): what ``core/car_parks.py`` works out, drawn, on the ground or on a part of the user's model.

* The settings are ONE text, ``scene.fresing.maker.car_parks`` (a list of specs); everything else is made from it and made again.
* Per car park, in the collection "FR car parks" (tag ``fr_car_park`` = its id): its mesh, its standing vehicles (points with "FR car
  park things": near the camera detailed, further simple), its trees and bushes (the same, with the terrain's own shapes), its lamps.
* **Where it stands:** on a terrain a level piece of ground is made for it (``ground_pad``), without one it lies on the floor. A car park
  on the user's own surface (``kind`` "own") holds on to the part (a Child Of constraint): it goes where the part goes.
* One plain function per change (``add``, ``change``, ``remove``, ``on_surface`` …): the page, the view's tools, tour, PC check and tests
  run the same code. None pushes an undo step; what cannot be made is a ``ParkError`` with a sentence, and nothing has changed then.
* For the filling (0895b): ``site(scene, id)`` = the places in the world, ``take(scene, id, places)`` keeps them free of standing vehicles.
  Hand-over note: ``tasks/0895/CARPARK-API.md``.
"""

from __future__ import annotations

import json
import math

import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, StringProperty

from ..core import car_park_cars as V
from ..core import car_park_shapes as S
from ..core import car_parks as C
from . import build, idprops
from .units_fields import shown_in

COLL = "FR car parks"
TAG, ROLE, KEY, WORLD = "fr_car_park", "fr_cp_role", "fr_cp_key", "fr_cp_world"
GROUP, LIGHTS = "FR car park things", "FR car park lamps"
VERSION = 1                       # raise it when a shape or material changes: older files get today's at the next change
NEAR = 25.0                       # m from the camera: detailed
TREES = 45.0
LIFT = 0.03                       # m the slab stands over the ground
_PLANS: dict = {}
SAID = {"text": "", "bad": False, "of": None}

# what a look is made of: sRGB, roughness, metallic, coat
PLAIN = {
    "kerb": ("#a7a49c", 0.85, 0, 0), "soil": ("#54452f", 0.95, 0, 0), "white": ("#dcdcd6", 0.6, 0, 0), "blue": ("#1f55a5", 0.5, 0, 0),
    "green": ("#2f8f57", 0.5, 0, 0), "steel": ("#a6abad", 0.42, 1, 0), "dark": ("#1c1d1f", 0.6, 0, 0), "red": ("#b3201c", 0.45, 0, 0),
    "concrete": ("#b3afa6", 0.8, 0, 0), "fin": ("#b9b2a4", 0.45, 0.3, 0), "panel": ("#dcdedd", 0.35, 0, 0.3), "glass": ("#0d1114", 0.05, 0, 0.6), "tyre": ("#141414", 0.85, 0, 0),
    "rim": ("#b4b7ba", 0.3, 1, 0), "lamp": ("#e6e9ea", 0.12, 0.2, 0.8), "plate": ("#d9b53a", 0.5, 0, 0),
}


# =====================================================================================================================
# settings
# =====================================================================================================================

def parks(scene) -> list:
    return C.read(scene.fresing.maker.car_parks)


def park(scene, pid: str):
    return next((s for s in parks(scene) if s["id"] == pid), None)


def picked(scene):
    s = parks(scene)
    return next((q for q in s if q["id"] == scene.fresing.maker.car_park_pick), s[-1] if s else None)


def plan(spec: dict) -> C.Plan:
    """Its plan, kept: only what the layout hangs on makes a new one."""
    k = C.write([{q: v for q, v in spec.items() if q not in ("fill", "seed", "x", "y", "z", "turn", "name", "taken", "part", "plane")}])
    if k not in _PLANS:
        while len(_PLANS) > 12:
            _PLANS.pop(next(iter(_PLANS)))
        _PLANS[k] = C.plan(spec)
    p = _PLANS[k]
    return C.Plan(**{**p.__dict__, "spec": C.clean(spec)})


def say(scene, text: str, bad: bool = False) -> None:
    SAID.update(text=" ".join(str(text).split()), bad=bad, of=scene.fresing.maker.car_parks if text else None)


def said(scene) -> tuple:
    return (SAID["text"], SAID["bad"]) if SAID["text"] and SAID["of"] == scene.fresing.maker.car_parks else ("", False)


# =====================================================================================================================
# the places in the world
# =====================================================================================================================

def _part(spec):
    uid = spec.get("part")
    return next((o for o in bpy.data.objects if o.get(build.PROP_UID) == uid and o.library is None and o.type == "MESH"), None) if uid else None


def _local(spec, z: float) -> np.ndarray:
    c, s = math.cos(spec["turn"]), math.sin(spec["turn"])
    m = np.array([[c, -s, 0, spec["x"]], [s, c, 0, spec["y"]], [0, 0, 1, z], [0, 0, 0, 1.0]])
    return np.array(spec["plane"], float).reshape(4, 4) @ m if spec["kind"] == "own" and spec.get("plane") else m


def matrix(scene, spec) -> np.ndarray:
    """Its own frame -> the world, now."""
    if spec["kind"] != "own":
        return _local(spec, _height(scene, spec))
    p = _part(spec)
    if p is None and spec.get("part"):
        return _last(scene, spec["id"])
    from . import logic
    return (np.array(logic.world(p)) if p is not None else np.eye(4)) @ _local(spec, 0.0)


def _last(scene, pid) -> np.ndarray:
    """Where bays lay when they were last drawn: they stay there when their part is gone."""
    ob = objects(scene, pid).get((pid, "park"))
    return np.array(ob[WORLD], float).reshape(4, 4) if ob is not None and WORLD in ob else np.eye(4)


def site(scene, pid: str):
    """The bays, lanes and what is in the way in the world, for ``core/park_plan.load``."""
    s = park(scene, pid)
    if s is None:
        return None
    p = plan(s)
    if s["kind"] == "own":
        return C.on_plane(p.site, matrix(scene, s))
    return p.site_at(z=_height(scene, s))


def take(scene, pid: str, places) -> None:
    """These bays stay free of standing vehicles: something of the user's drives into them."""
    change(scene, pid, taken=sorted({str(q) for q in places}))


def terrain(scene):
    from . import maker_site
    return maker_site.terrain(scene)


def _pad(pid) -> str:
    return f"car park {pid}"


def _height(scene, spec) -> float:
    t = terrain(scene)
    st = t.stamp(_pad(spec["id"])) if t is not None else None
    return (float(st.plane[0]) if st is not None else 0.0) + LIFT


def _ground(scene, pid: str, spec) -> None:
    """The level ground under it, on a terrain: made, moved, or taken away (``spec`` None)."""
    t = terrain(scene)
    if t is None:
        return
    from ..core import area_pieces as A
    from . import maker_terrain
    old = t.stamp(_pad(pid))
    new = None
    if spec is not None and spec["kind"] != "own":
        m = _local(spec, 0.0)
        ol = [tuple(float(v) for v in (m @ np.array([*q, 0, 1]))[:2]) for q in C.footprint(plan(spec))]
        try:
            new = A.pad(t, ol, pid=_pad(pid), margin=1.0)
        except A.T.TerrainError as e:
            raise C.ParkError(str(e)) from None
    if old is None and new is None:
        return
    if old is not None and new is not None and old.to_data().get("outline") == new.to_data().get("outline"):
        return
    if old is not None:
        A.remove(t, old.id)
    if new is not None:
        try:
            A.add(t, A.pad(t, ol, pid=_pad(pid), margin=1.0))
        except A.T.TerrainError as e:
            if old is not None:
                A.add(t, old)
            raise C.ParkError(str(e)) from None
    maker_terrain._put_meta(maker_terrain.collection(scene), t)
    maker_terrain.update(scene)


# =====================================================================================================================
# looks
# =====================================================================================================================

def _lin(c) -> tuple:
    if isinstance(c, str):
        c = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c) + (1.0,)


def _material(kind: str):
    name = f"FR car park {kind}"
    mat = bpy.data.materials.get(name)
    if mat is not None and mat.library is None and mat.get("fr_cp_version") == VERSION:
        return mat
    if mat is None or mat.library is not None:
        mat = bpy.data.materials.new(name)
    mat["fr_cp_version"] = VERSION
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out, b = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(b.outputs[0], out.inputs[0])
    if kind == "glow":
        b.inputs["Base Color"].default_value = (0.8, 0.8, 0.8, 1)
        b.inputs["Emission Color"].default_value = (1.0, 0.93, 0.82, 1)
        b.inputs["Emission Strength"].default_value = 6.0
        return mat
    if kind == "paint":
        a = nt.nodes.new("ShaderNodeAttribute")
        a.attribute_name, a.attribute_type = "fr_cp_paint", "INSTANCER"
        nt.links.new(a.outputs["Color"], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value, b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = 0.42, 1.0, 0.04
        b.inputs["Metallic"].default_value = 0.15
        return mat
    colour, rough, metal, coat = PLAIN[kind]
    col = _lin(colour)
    mat.diffuse_color = col
    b.inputs["Base Color"].default_value = col
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value, b.inputs["Coat Weight"].default_value = rough, metal, coat
    if kind in ("kerb", "soil", "white", "blue", "green", "concrete"):       # weathered: patches and fine grain, by the place itself
        tc, n1, n2 = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise")
        n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value = 0.7 if kind == "concrete" else 1.6, 6.0
        n2.inputs["Scale"].default_value, n2.inputs["Detail"].default_value = 38.0, 4.0
        mix, ramp = nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMapRange")
        mix.operation = "MULTIPLY_ADD"
        mix.inputs[1].default_value = 0.5 if kind != "soil" else 1.4
        for n in (n1, n2):
            nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        nt.links.new(n2.outputs[0], mix.inputs[0]), nt.links.new(n1.outputs[0], mix.inputs[2])
        lo = {"white": 0.62, "blue": 0.7, "green": 0.7, "soil": 0.35}.get(kind, 0.78)
        for k, v in (("From Min", 0.45), ("From Max", 1.0), ("To Min", lo), ("To Max", 1.12)):
            ramp.inputs[k].default_value = v
        nt.links.new(mix.outputs[0], ramp.inputs["Value"])
        m = nt.nodes.new("ShaderNodeVectorMath")
        m.operation = "SCALE"
        m.inputs[0].default_value = col[:3]
        nt.links.new(ramp.outputs[0], m.inputs["Scale"]), nt.links.new(m.outputs[0], b.inputs["Base Color"])
    return mat


def _surface(choice: str):
    from ..core import workshop_looks as WL
    from . import maker_looks
    return maker_looks.material(WL.outside("yard", "concrete" if choice == "gravel" else choice), "used")


def _materials(choice: str) -> list:
    return [_surface(choice) if k == "surface" else _surface("concrete") if k == "deck" else _material(k) for k in S.KINDS]


def _fill(me, a: dict, mats) -> None:
    """A mesh written anew in place; only the materials it uses."""
    co, back = np.unique(np.round(a["co"], 5), axis=0, return_inverse=True)
    loops, sizes = back.reshape(-1)[a["loops"]], a["sizes"]
    me.clear_geometry()
    me.vertices.add(len(co))
    me.vertices.foreach_set("co", co.astype(np.float32).ravel())
    me.loops.add(len(loops))
    me.loops.foreach_set("vertex_index", loops.astype(np.int32))
    me.polygons.add(len(sizes))
    me.polygons.foreach_set("loop_start", np.r_[0, np.cumsum(sizes)[:-1]].astype(np.int32))
    used = np.unique(a["mat"])
    me.polygons.foreach_set("use_smooth", a["smooth"])
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", a["uv"].astype(np.float32).ravel())
    me.materials.clear()
    for k in used:
        me.materials.append(mats[k])
    me.polygons.foreach_set("material_index", np.searchsorted(used, a["mat"]).astype(np.int32))
    me.update(calc_edges=True)
    me.validate()
    if a["smooth"].any():
        me.set_sharp_from_angle(angle=math.radians(34.0))


# =====================================================================================================================
# things: vehicles, trees, lamps
# =====================================================================================================================

ORDER = tuple(sorted(V.SIZES))


def _sources() -> tuple:
    """(near, far) collections of the simple vehicles, one object per kind, in ``ORDER``."""
    out = []
    for near in (True, False):
        name = f"FR car park vehicles {'near' if near else 'far'}"
        col = bpy.data.collections.get(name)
        if col is None or col.library is not None or col.get("fr_cp_version") != VERSION:
            if col is None or col.library is not None:
                col = bpy.data.collections.new(name)
            for ob in list(col.objects):
                me = ob.data
                bpy.data.objects.remove(ob)
                if not me.users:
                    bpy.data.meshes.remove(me)
            mats = _materials("asphalt")
            for k, kind in enumerate(ORDER):
                me = bpy.data.meshes.new(f"FR cp {kind}")
                _fill(me, V.shape(kind, near).arrays(), mats)
                col.objects.link(bpy.data.objects.new(f"FR cp {k:02d} {kind}{'' if near else ' far'}", me))
            col["fr_cp_version"] = VERSION
        out.append(col)
    return tuple(out)


def _group():
    g = bpy.data.node_groups.get(GROUP)
    if g is not None and g.library is None and g.get("fr_cp_version") == VERSION:
        return g
    from .maker_scatter import _sock, _Tree
    if g is None or g.library is not None:
        g = bpy.data.node_groups.new(GROUP, "GeometryNodeTree")
    g["fr_cp_version"] = VERSION
    g.nodes.clear()
    _sock(g, "Geometry", "INPUT", "NodeSocketGeometry"), _sock(g, "Geometry", "OUTPUT", "NodeSocketGeometry")
    for n in ("Near", "Far", "View"):
        _sock(g, n, "INPUT", "NodeSocketCollection")
    _sock(g, "Distance", "INPUT", "NodeSocketFloat", NEAR)
    T = _Tree(g)
    G, out = T.n("NodeGroupInput").outputs, T.n("NodeGroupOutput")
    cam = T.out(T.n("GeometryNodeInputActiveCamera"))
    at = T.out(T.n("GeometryNodeObjectInfo", {"Object": cam}, transform_space="RELATIVE"), "Location")
    d = T.out(T.n("ShaderNodeVectorMath", {0: T.out(T.n("GeometryNodeInputPosition")), 1: at}, operation="DISTANCE"), "Value")
    near = T.math("LESS_THAN", d, G["Distance"])
    view = T.out(T.n("GeometryNodeIsViewport"))
    rot = T.out(T.n("ShaderNodeCombineXYZ", {"Z": T.attr("fr_cp_turn", "FLOAT")}))
    size, kind = T.attr("fr_cp_size", "FLOAT"), T.attr("fr_cp_kind", "INT")
    join = T.n("GeometryNodeJoinGeometry")
    for coll, sel in (("Far", T.boolean("AND", T.boolean("NOT", near), T.boolean("NOT", view))),
                      ("Near", T.boolean("AND", near, T.boolean("NOT", view))), ("View", view)):
        ci = T.n("GeometryNodeCollectionInfo", {"Collection": G[coll], "Separate Children": True, "Reset Children": True})
        i = T.n("GeometryNodeInstanceOnPoints", {"Points": G["Geometry"], "Selection": sel, "Instance": ci.outputs[0], "Pick Instance": True,
                                                 "Instance Index": kind, "Rotation": rot, "Scale": size})
        g.links.new(i.outputs[0], join.inputs[0])
    g.links.new(join.outputs[0], out.inputs[0])
    return g


def _light_group():
    g = bpy.data.node_groups.get(LIGHTS)
    if g is not None and g.library is None:
        return g
    from .maker_scatter import _sock, _Tree
    g = bpy.data.node_groups.new(LIGHTS, "GeometryNodeTree")
    _sock(g, "Geometry", "INPUT", "NodeSocketGeometry"), _sock(g, "Geometry", "OUTPUT", "NodeSocketGeometry"), _sock(g, "Lamp", "INPUT", "NodeSocketCollection")
    T = _Tree(g)
    G, out = T.n("NodeGroupInput").outputs, T.n("NodeGroupOutput")
    ci = T.n("GeometryNodeCollectionInfo", {"Collection": G["Lamp"]})
    i = T.n("GeometryNodeInstanceOnPoints", {"Points": G["Geometry"], "Instance": ci.outputs[0]})
    g.links.new(i.outputs[0], out.inputs[0])
    return g


def _lamp(watts: float):
    name = f"FR car park lamp {watts:.0f} W"
    col = bpy.data.collections.get(name)
    if col is None or col.library is not None:
        col = bpy.data.collections.new(name)
        d = bpy.data.lights.new(name, "AREA")
        d.energy, d.color = watts, (1.0, 0.93, 0.82)
        d.shape, d.size, d.size_y = "RECTANGLE", 1.1 if watts < 200 else 0.6, 0.12 if watts < 200 else 0.3
        col.objects.link(bpy.data.objects.new(name, d))
    return col


def _socket(mod, name, value) -> None:
    ident = next(i.identifier for i in mod.node_group.interface.items_tree if getattr(i, "in_out", "") == "INPUT" and i.name == name)
    p = getattr(mod.properties.inputs, ident)
    if p.value != value:
        p.value = value


def _points(ob, group, rows, inputs, attrs) -> None:
    me = ob.data
    me.clear_geometry()
    n = len(rows)
    if n:
        me.vertices.add(n)
        me.vertices.foreach_set("co", np.array([r[0] for r in rows], np.float32).ravel())
        for k, (name, kind) in enumerate(attrs):
            a = me.attributes.get(name) or me.attributes.new(name, kind, "POINT")
            v = np.array([r[k + 1] for r in rows], np.int32 if kind == "INT" else np.float32)
            a.data.foreach_set({"FLOAT_COLOR": "color"}.get(kind, "value"), v.ravel())
    me.update()
    mod = ob.modifiers.get("FR things") or ob.modifiers.new("FR things", "NODES")
    if mod.node_group is not group:
        mod.node_group = group
    for k, v in inputs.items():
        _socket(mod, k, v)


SET = (("fr_cp_kind", "INT"), ("fr_cp_turn", "FLOAT"), ("fr_cp_size", "FLOAT"), ("fr_cp_paint", "FLOAT_COLOR"))


def _vehicles(p: C.Plan) -> list:
    rows = []
    for b, r, back in C.standing(p):
        use = "low" if p.spec["kind"] == "storeys" else p.spec["use"]
        kind, colour = V.pick(use, r)
        f = (r * 104729.0) % 1.0, (r * 15485863.0) % 1.0        # nobody stands dead in the middle
        L, W = b.slot.length, b.slot.width
        size = V.SIZES[kind]
        h = b.slot.heading + (math.pi if back else 0.0) + (f[0] - 0.5) * 0.035
        a = (f[1] - 0.5) * max(min(L - size[0], 0.7), 0.0)
        s = (f[0] - 0.5) * max(min(W - size[1] - 0.7, 0.3), 0.0)
        c, d = math.cos(b.slot.heading), math.sin(b.slot.heading)
        x, y, z = b.slot.at
        rows.append(((x + c * a - d * s, y + d * a + c * s, z), ORDER.index(kind), h, 1.0, _lin(colour)))
    return rows


# =====================================================================================================================
# drawing it
# =====================================================================================================================

def collection(scene, new: bool = True):
    col = next((c for c in scene.collection.children_recursive if c.get(TAG) is not None and c.library is None), None)
    if col is None and new:
        col = bpy.data.collections.new(COLL)
        col[TAG] = ""
        scene.collection.children.link(col)
    return col


def objects(scene, pid: str | None = None) -> dict:
    """{(id, role): object} – role "park", "vehicles", "trees", "bushes", "lamps 260" …"""
    col = collection(scene, False)
    return {(o[TAG], o.get(ROLE, "")): o for o in (col.objects if col is not None else ()) if o.get(TAG) and pid in (None, o[TAG])}


def _object(scene, pid, role):
    ob = objects(scene, pid).get((pid, role))
    if ob is None:
        name = f"FR car park {pid} {role}"
        ob = bpy.data.objects.new(name, bpy.data.meshes.new(name))
        ob[TAG], ob[ROLE] = pid, role
        ob.hide_select = True                               # its place is a setting
        collection(scene).objects.link(ob)
    return ob


def _drop(scene, pid, keep=()) -> None:
    for (q, role), ob in objects(scene, pid).items():
        if role not in keep:
            me = ob.data
            bpy.data.objects.remove(ob)
            if me is not None and not me.users:
                bpy.data.meshes.remove(me)


def _place(scene, spec, ob) -> None:
    from mathutils import Matrix
    world = matrix(scene, spec)
    m = _local(spec, 0.0) if spec["kind"] == "own" and _part(spec) is not None else world
    ob.matrix_basis = Matrix([list(map(float, r)) for r in m])
    idprops.store_array(ob, WORLD, np.asarray(world, np.float64).ravel())
    con = ob.constraints.get("FR car park")
    part = _part(spec) if spec["kind"] == "own" else None
    if part is None:
        if con is not None:
            ob.constraints.remove(con)
        return
    if con is None:
        con = ob.constraints.new("CHILD_OF")
        con.name = "FR car park"
    con.set_inverse_pending = False
    con.inverse_matrix = Matrix.Identity(4)
    if con.target is not part:
        con.target = part


def draw(scene, spec) -> None:
    """One car park's objects as its settings say; only what changed is written."""
    p, pid = plan(spec), spec["id"]
    roles = ["park"]
    ob = _object(scene, pid, "park")
    key = f"{VERSION} " + C.write([{k: v for k, v in spec.items() if k not in ("fill", "seed", "x", "y", "z", "turn", "name", "taken", "part", "plane")}])
    if ob.data.get(KEY) != key:
        _fill(ob.data, S.mesh(p).arrays(), _materials(spec["surface"]))
        ob.data[KEY] = key
    rows = _vehicles(p)
    if rows:
        near, far = _sources()
        _points(_object(scene, pid, "vehicles"), _group(), rows, {"Near": near, "Far": far, "View": far if len(rows) > 150 else near, "Distance": NEAR}, SET)
        roles.append("vehicles")
    for role, kind, src in (("trees", "tree", "broadleaf"), ("bushes", "bush", "bush")):
        got = [q for q in p.plants if q[0] == kind]
        if got:
            from ..core.scatter import KINDS
            from . import maker_scatter
            shapes = maker_scatter.kind_sources(scene, src)
            n = KINDS[src].variants
            _points(_object(scene, pid, role), _group(), [((x, y, z), int(t * 1e4) % n, t, size, (1, 1, 1, 1)) for _k, x, y, z, t, size in got],
                    {"Near": shapes[0], "Far": shapes[1], "View": shapes[2], "Distance": TREES}, SET)
            roles.append(role)
    lamps = S.lights(p) if spec["lamps"] and spec["kind"] != "own" else []
    for w in sorted({q[3] for q in lamps}):
        role = f"lamps {w:.0f}"
        _points(_object(scene, pid, role), _light_group(), [(q[:3],) for q in lamps if q[3] == w], {"Lamp": _lamp(w)}, ())
        roles.append(role)
    _drop(scene, pid, roles)
    for q in objects(scene, pid).values():
        _place(scene, spec, q)


def _store(scene, specs) -> None:
    scene.fresing.maker.car_parks = C.write(specs) if specs else ""


def _put(scene, spec) -> dict:
    """A car park's settings taken over, whole or not at all."""
    spec = C.clean(spec)
    plan(spec)                                              # what cannot be made is said here, before anything changes
    _ground(scene, spec["id"], spec)
    specs = parks(scene)
    if any(s["id"] == spec["id"] for s in specs):
        specs = [spec if s["id"] == spec["id"] else s for s in specs]
    else:
        specs.append(spec)
    _store(scene, specs)
    draw(scene, spec)
    return spec


def add(scene, spec: dict | None = None, **more) -> str:
    """A new car park; its id. Without a place it stands beside what is there."""
    s = {**(spec or {}), **more}
    n = max((int(q["id"]) for q in parks(scene) if q["id"].isdigit()), default=0) + 1
    s["id"] = str(n)
    if s.get("kind") != "own" and "x" not in s:
        s["x"], s["y"] = _free_place(scene, plan(C.clean(s)))
    _put(scene, s)
    scene.fresing.maker.car_park_pick = s["id"]
    return s["id"]


def _free_place(scene, p) -> tuple:
    """Next to the machines, buildings and car parks: to the right of them all."""
    from . import maker_site, maker_workshop
    hi, mid = 0.0, 0.0
    parts = [o for o in scene.objects if o.get(build.PROP_KIND) == "part" and o.type == "MESH"] if maker_workshop.machine_roots(scene) else []
    if parts:
        lo, up = build.world_bounds(parts)
        hi, mid = float(up[0]), float(lo[1] + up[1]) / 2
    hi = max([hi] + [float(q[0]) for b in maker_site.buildings(scene) for poly in b.polys for q in poly])
    for s in parks(scene):
        if s["kind"] != "own":
            q = _local(s, 0.0) @ np.array([[*c, 0, 1] for c in C.footprint(plan(s))]).T
            hi = max(hi, float(q[0].max()))
    left = min(q[0] for q in C.footprint(p))
    return round(hi + 8.0 - left, 2), round(mid, 2)


def change(scene, pid: str, **settings) -> None:
    s = park(scene, pid)
    if s is None:
        raise C.ParkError("This car park is not there any more.")
    if s["outline"] is not None and {"length", "width"} & set(settings):
        settings["outline"] = None                          # by size again
    _put(scene, {**s, **settings})


def way_in(scene, pid: str, at) -> str:
    """Where one comes in: the place on its edge nearest to a place in the world."""
    s = park(scene, pid)
    p = np.linalg.inv(matrix(scene, s)) @ np.array([*map(float, at), 1.0])
    change(scene, pid, gate=[float(p[0]), float(p[1])])
    return pid


def remove(scene, pid: str) -> None:
    _ground(scene, pid, None)
    _drop(scene, pid)
    _store(scene, [s for s in parks(scene) if s["id"] != pid])


def refresh(scene) -> None:
    """All drawn again: after a model update (another object is the part now), an older file."""
    for s in parks(scene):
        try:
            draw(scene, s)
        except C.ParkError as e:
            print(f"Fresing Render: car park {s['id']} was not drawn ({e})")


_BEFORE: dict = {}


def after_model_update(scene, by_uid, mapping) -> list:
    """The bays on a part go to the matching part of the new model; without one they stay where they were."""
    _BEFORE[scene.name] = scene.fresing.maker.car_parks
    specs, notes = parks(scene), []
    if not any(s.get("part") for s in specs):
        return notes
    for s in specs:
        if s.get("part"):
            new = str(mapping.get(s["part"], s["part"]))
            if new.startswith("gone:") or _part({"part": new}) is None:
                notes.append(f"{name_of(s)}: the part they lie on is not in the new model; they stay where they were")
            s["part"] = new
    _store(scene, specs)
    refresh(scene)
    return notes


def put_back(scene) -> None:
    """The update failed: the settings and the drawing as before it."""
    text = _BEFORE.pop(scene.name, None)
    if text is not None:
        scene.fresing.maker.car_parks = text
    refresh(scene)


def words(scene, spec) -> str:
    p = plan(spec)
    return f"{p.words()}, {len(C.standing(p))} taken"


def name_of(spec) -> str:
    return spec["name"] or {"yard": "Car park", "storeys": "Multi-storey", "own": "Bays"}[spec["kind"]] + f" {spec['id']}"


def problems(scene) -> list:
    out = []
    for s in parks(scene):
        if s["kind"] == "own" and _part(s) is None:
            out.append(f"{name_of(s)}: the part they lay on is no longer there.")
        try:
            out += [f"{name_of(s)}: {n}" for n in plan(s).notes]
        except C.ParkError as e:
            out.append(f"{name_of(s)}: {e}")
    return out


# =====================================================================================================================
# "Slots here…": a surface of the user's own model
# =====================================================================================================================

def _triangles(ob) -> tuple:
    me = ob.data
    me.calc_loop_triangles()
    P = np.empty(len(me.vertices) * 3, np.float64)
    me.vertices.foreach_get("co", P)
    F = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", F)
    L = np.empty(len(me.loop_triangles), np.int32)
    me.loop_triangles.foreach_get("polygon_index", L)
    return P.reshape(-1, 3), F.reshape(-1, 3), L


def surface(scene, ob, polygon: int) -> tuple:
    """The flat piece of a part under a click: (frame in the world, outline, holes)."""
    from . import logic
    P, F, L = _triangles(ob)
    M = np.array(logic.world(ob))
    k = np.flatnonzero(L == polygon)
    if not len(k):
        raise C.ParkError("No surface was found there.")
    return C.surface(P @ M[:3, :3].T + M[:3, 3], F, int(k[0]))


def on_surface(scene, ob, polygon: int, way_in, use: str = "car", **more) -> str:
    """Bays and lanes on a flat piece of a part: ``way_in`` = the place in the world where one comes onto it."""
    from . import logic
    M, outline, holes = surface(scene, ob, polygon)
    I = np.linalg.inv(M)
    gate = (I @ np.array([*map(float, way_in), 1.0]))[:2]
    a = np.array(outline)
    e = max(range(len(a)), key=lambda k: round(math.dist(a[k - 1], a[k]), 6))
    turn = math.atan2(*(a[e] - a[e - 1])[::-1])
    corners = np.column_stack([a, np.zeros(len(a)), np.ones(len(a))]) @ M.T
    lo, hi = corners[:, :3].min(0) - 0.1, corners[:, :3].max(0) + [0.1, 0.1, 2.3]
    things = []
    for o in scene.objects:
        if o.type != "MESH" or o.hide_get() or o.hide_viewport or o.get(TAG) is not None or o.get(build.PROP_KIND) != "part":
            continue
        W = np.array(logic.world(o))
        box = np.array(o.bound_box) @ W[:3, :3].T + W[:3, 3]
        if (box.max(0) < lo).any() or (box.min(0) > hi).any():
            continue
        P, F, _l = _triangles(o)
        things.append((P @ W[:3, :3].T + W[:3, 3], F))
    holes = holes + C.standing_on(M, outline, things, turn=turn)
    s = C.from_outline(outline, gate=gate, holes=holes, kind="own", use=use, accessible=0, charging=0, **more)
    s["part"] = ob.get(build.PROP_UID, "")
    s["plane"] = [round(float(v), 7) for v in (np.linalg.inv(np.array(logic.world(ob))) @ M).ravel()] if s["part"] else [float(v) for v in M.ravel()]
    return add(scene, s)


# =====================================================================================================================
# the page's fields
# =====================================================================================================================

def _get(key, default, items=None, scale=None):
    def get(self):
        s = picked(self.id_data)
        v = s[key] if s is not None else default
        if s is not None and s["outline"] and key in ("length", "width"):       # drawn: how large it is
            v = float(np.ptp([q[key == "width"] for q in s["outline"]]))
        return [i[0] for i in items].index(str(v).upper()) if items else v * scale if scale and s is not None else v
    return get


def _set(key, items=None, scale=None):
    def put(self, v):
        scene = self.id_data
        s = picked(scene)
        if s is None:
            return
        if items:
            v = items[int(v)][0].lower()
            v = int(v) if v.isdigit() else v
        if scale:
            v = round(v / scale, 6)
        if s[key] == v and not (s["outline"] and key in ("length", "width")):
            return
        try:
            change(scene, s["id"], **{key: v})
            say(scene, words(scene, park(scene, s["id"])))
        except C.ParkError as e:
            say(scene, str(e), True)
        from . import maker_window
        maker_window.redraw()
    return put


def _f(kind, key, name, text, default, items=None, scale=None, **kw):
    if items:
        return kind(name=name, description=text, items=[(*i, k) for k, i in enumerate(items)], get=_get(key, default, items), set=_set(key, items), **kw)
    return kind(name=name, description=text, get=_get(key, default, None, scale), set=_set(key, None, scale), **kw)


_USE = [("CAR", "Cars", "Bays of 2.5 x 5 m"), ("VAN", "Vans", "Bays of 3 x 7 m"), ("TRUCK", "Lorries", "Bays of 3.7 x 19.5 m, for a lorry with its trailer"),
        ("BUS", "Buses", "Bays of 4 x 15.8 m")]
_ANGLE = [("90", "90°", "Square to the lane: the most bays, lanes for both ways"), ("60", "60°", "Slanted: easier to turn into, lanes one way"),
          ("45", "45°", "Slanted more: the narrowest lanes, one way"), ("0", "Along", "Along the lane, as at a kerb")]
_GROUND = [("ASPHALT", "Asphalt", "Dark asphalt"), ("CONCRETE", "Concrete", "Concrete slabs"),
           ("GRAVEL", "Gravel", "Gravel with a low edging, no painted bays: the cars stand as in marked ones")]
_RAMP = [("STRAIGHT", "Straight", "Straight ramps beside the bays, up and down next to each other"),
         ("ROUND", "Round", "Round ramps outside the building: up at one end, down at the other. It needs two lanes side by side")]
_LEN = {"unit": "LENGTH", "subtype": "DISTANCE", "precision": 2}

MAKER_PROPS = {
    "car_parks": StringProperty(name="Car parks", description="The settings of the car parks, as text", options={"HIDDEN"}),
    "car_park_pick": StringProperty(name="Picked car park", description="The car park picked in the list: its settings show below it", options={"HIDDEN"}),
    "car_park_use": _f(EnumProperty, "use", "For", "What parks here. The bays and the lanes between them get the size it needs", "car", _USE),
    "car_park_angle": _f(EnumProperty, "angle", "Bays", "How the bays stand to the lane", 90, _ANGLE),
    "car_park_length": shown_in(_f(FloatProperty, "length", "Length", "How long the car park is, along its lanes. A drawn outline becomes a rectangle again",
                                   60.0, min=6.0, max=1000.0, **_LEN), "distance"),
    "car_park_width": shown_in(_f(FloatProperty, "width", "Width", "How wide the car park is. It gets as many lanes and rows as fit", 35.0, min=4.0, max=1000.0, **_LEN),
                               "distance"),
    "car_park_accessible": _f(IntProperty, "accessible", "Wheelchair", "How many wide bays with the wheelchair sign, closest to the way in", 2, min=0, max=50),
    "car_park_charging": _f(IntProperty, "charging", "Charging", "How many bays with a charging post, next to the wheelchair bays", 4, min=0, max=200),
    "car_park_trees": _f(BoolProperty, "trees", "Trees", "Islands with trees and bushes between the bays and at the ends of the rows", True),
    "car_park_lamps": _f(BoolProperty, "lamps", "Lamps", "Lamp posts, and lamps under the floors of a multi-storey. They give light", True),
    "car_park_barriers": _f(BoolProperty, "barriers", "Barriers", "A barrier for the way in and one for the way out, both open", True),
    "car_park_arrows": _f(BoolProperty, "arrows", "Arrows", "Arrows on the lanes that show which way to drive", True),
    "car_park_surface": _f(EnumProperty, "surface", "Ground", "What the car park is made of", "asphalt", _GROUND),
    "car_park_floors": _f(IntProperty, "floors", "Floors", "How many floors one parks on, the ground and the roof counted too", 3, min=2, max=6),
    "car_park_modules": _f(IntProperty, "modules", "Lanes", "How many lanes with bays on both sides lie side by side on every floor", 2, min=1, max=4),
    "car_park_ramp": _f(EnumProperty, "ramp", "Ramps", "How one drives from floor to floor", "straight", _RAMP),
    "car_park_fill": _f(FloatProperty, "fill", "Filled", "How many of the bays have a vehicle standing in them. More adds vehicles, those that stand there stay", 50.0,
                        scale=100.0, min=0.0, max=100.0, precision=0, subtype="PERCENTAGE"),
    "car_park_x": shown_in(_f(FloatProperty, "x", "Place X", "Where its middle lies along X", 0.0, min=-1e5, max=1e5, **_LEN), "distance"),
    "car_park_y": shown_in(_f(FloatProperty, "y", "Place Y", "Where its middle lies along Y", 0.0, min=-1e5, max=1e5, **_LEN), "distance"),
    "car_park_turn": _f(FloatProperty, "turn", "Turn", "How far it is turned round, seen from above", 0.0, min=-math.pi, max=math.pi, subtype="ANGLE", unit="ROTATION",
                        precision=1),
}


# ---- the web 3D page -----------------------------------------------------------------------------------------------------

def web_objects(scene) -> list:
    return [o for (_p, role), o in objects(scene).items() if role == "park"]


WEB_PARTS = web_objects


def web_left_out(scene) -> list:
    return ["the vehicles and trees in the car parks"] if any(r != "park" and not o.hide_render for (_p, r), o in objects(scene).items()) else []


WEB_LEFT = web_left_out


# =====================================================================================================================
# the example the tour, the PC check, the tests and the guide's pictures share (test_deck.step)
# =====================================================================================================================

def example(scene) -> dict:
    """Bays on the pontoon's deck, a car park and a multi-storey beside it. {name: id}"""
    deck = next((o for o in scene.objects if o.get(build.PROP_NAME) == "PONTOON"), None)
    if deck is None:
        raise RuntimeError("the test model test_deck.step is not imported (PONTOON)")
    ids = {"deck": on_surface(scene, deck, deck_face(scene, deck), deck_place(scene, deck, -30.0, 0.0), fill=0.5)}
    lo, up = build.world_bounds([o for o in scene.objects if o.get(build.PROP_KIND) == "part" and o.type == "MESH"])
    y = float(up[1])
    ids["yard"] = add(scene, fill=0.5, x=-12.0, y=y + 34.0)
    ids["storeys"] = add(scene, {"kind": "storeys"}, fill=0.6, x=-4.0, y=y + 82.0)
    return ids


def example_camera(scene, name: str = "Car parks"):
    from mathutils import Vector
    from . import cameras
    cam = cameras.add_camera(scene, "HIGH", 28.0, name)
    at, to = Vector((-74.0, -34.0, 40.0)), Vector((-2.0, 42.0, 0.0))
    cam.matrix_world = (to - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.matrix_world.translation = at
    return cam


def deck_face(scene, deck) -> int:
    """A face of the pontoon's deck: the largest that looks up, 3 m over its bottom."""
    P, F, L = _triangles(deck)
    from . import logic
    M = np.array(logic.world(deck))
    P = P @ M[:3, :3].T + M[:3, 3]
    n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    z = P[F][:, :, 2]
    ok = (np.ptp(z, axis=1) < 1e-3) & (abs(z.mean(1) - P[:, 2].min() - 3.0) < 0.01)
    return int(L[int(np.argmax(np.where(ok, np.linalg.norm(n, axis=1), 0.0)))])


def deck_place(scene, deck, x: float, y: float) -> tuple:
    from . import logic
    from mathutils import Vector
    return tuple(logic.world(deck) @ Vector((x, y, 3.0)))


def check_example(scene) -> str:
    """What the example must be: every place stands, and a car finds its way into each of the three."""
    from ..core import park_plan as K, park_slots as P
    got, out = {s["kind"]: s for s in parks(scene)}, []
    for kind, bay in (("own", "A4"), ("yard", "B12"), ("storeys", "1B5")):
        s = got.get(kind)
        if s is None:
            raise RuntimeError(f"the example's {kind} car park is missing")
        w = site(scene, s["id"])
        bad = w.check()
        if bad:
            raise RuntimeError(f"{name_of(s)}: {bad[0]}")
        lane = next(q for q in w.lanes if q.id == "way in")
        a, b = np.array(lane.points[0]), np.array(lane.points[1])
        u = (b - a)[:2] / np.hypot(*(b - a)[:2])
        start = (*(a[:2] - 4.0 * u), math.atan2(u[1], u[0])) if kind != "own" else None
        words_ = words(scene, s)
        if start is not None:
            q = K.load(w, [P.vehicle("Car", "car", "Car", at=tuple(map(float, start)))], {"Car": K.Wish(bay)})
            if q.refused:
                raise RuntimeError(f"{name_of(s)}: a car does not get into {bay}: {q.refused['Car']}")
        n, there = len(C.standing(plan(s))), objects(scene, s["id"]).get((s["id"], "vehicles"))
        if there is None or len(there.data.vertices) != n:
            raise RuntimeError(f"{name_of(s)}: {n} vehicles should stand there")
        out.append(f"{name_of(s)}: {words_}")
    return "; ".join(out)
