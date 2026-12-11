"""PROTOTYPE (prep 0628, branch ``prep/0628-scatter``, never merged): plants and rocks on the terrain in Blender.
Design: ``tasks/0628_prep/DESIGN.md``. The numbers live in ``core/scatter.py``; this file only draws them.

* **One point object per layer** ("FR plants <name>", tag ``TAG`` = the layer id) in the collection "FR plants"
  (tag ``COLL_TAG``): its mesh holds only vertices – one per plant – with the attributes ``fr_yaw``, ``fr_scale``,
  ``fr_var`` (INT) and ``fr_up`` (the up direction). A dab rewrites the changed layers' meshes in place (the point count
  may change: ``clear_geometry`` + ``vertices.add`` – no new object, no relations change, 0498).
* **One node group "FR scatter"** on every layer object: points → culled to the active camera's view (Camera Info's
  projection matrix: any lens, shift, aspect) with a margin of the thing's own reach, a ring round the camera kept for
  shadows and reflections, nothing beyond Far; the detailed version near the camera, the light one beyond LOD; turned
  to ``fr_up`` then by ``fr_yaw``. **Is Viewport**: the 3D view shows every point as the light version unless "Cull in
  view" is on – painting needs to see where it paints; renders are always culled.
* **Sources:** an app-made kind = two collections (detailed, light) of shape objects in the excluded collection
  "FR scatter sources"; a picker prop = its own "FR lib …" collection (0508's, stamped ``fr_lib`` – the scatter
  instances it as it is, so the travel check keeps finding it).
* The terrain's ``AFTER_UPDATE`` hook gives the tiles a stroke wrote: only those tiles' plants are worked out again.
"""

from __future__ import annotations

import time

import bpy
import numpy as np

from ..core import plant_shapes as P
from ..core import scatter as S
from . import maker_terrain

COLL = "FR plants"
COLL_TAG = "fr_scatter"            # on the collection: the layers' settings (``Scatter.to_data``) as JSON
TAG = "fr_scatter_layer"           # on a layer's point object: the layer id
SOURCES = "FR scatter sources"
GROUP = "FR scatter"
TIMES: dict = {}
_LIVE: dict = {}                   # collection pointer -> S.Scatter

MATS = {"bark": (0.16, 0.11, 0.07), "leaf": (0.10, 0.22, 0.05), "needles": (0.05, 0.14, 0.06),
        "leaf_crown": (0.09, 0.20, 0.05), "leaf_bush": (0.12, 0.24, 0.06), "rock": (0.35, 0.33, 0.30),
        "grass_blade": (0.12, 0.26, 0.05)}
MAKERS = {"broadleaf": lambda v, lod: P.tree(seed=v + 1, lod=lod),
          "conifer": lambda v, lod: P.conifer(seed=v + 1, lod=lod),
          "bush": lambda v, lod: P.bush(seed=v + 1, lod=lod),
          "boulder": lambda v, lod: P.rock(seed=v + 1, size=1.0, lod=lod),
          "stones": lambda v, lod: P.rock(seed=v + 7, size=1.0, lod=lod)}


# ---------------------------------------------------------------------------------------------- sources


def _material(name: str):
    m = bpy.data.materials.get("FR plant " + name)
    if m is None:
        m = bpy.data.materials.new("FR plant " + name)
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        c = MATS.get(name, (0.5, 0.5, 0.5))
        bsdf.inputs["Base Color"].default_value = (*c, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.8
        m.diffuse_color = (*c, 1.0)
    return m


def mesh_from(name: str, buf: P.MeshBuf):
    V = buf.verts().astype(np.float32)
    sizes = np.array([len(f) for f in buf.f], np.int32)
    loops = np.fromiter((i for f in buf.f for i in f), np.int32, int(sizes.sum()))
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.ravel())
    me.loops.add(len(loops))
    me.loops.foreach_set("vertex_index", loops)
    me.polygons.add(len(sizes))
    me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int32))
    names = sorted(set(buf.m))
    for n in names:
        me.materials.append(_material(n))
    idx = {n: i for i, n in enumerate(names)}
    me.polygons.foreach_set("material_index", np.array([idx[m] for m in buf.m], np.int32))
    me.update(calc_edges=True)
    return me


def _sources_root(scene):
    root = bpy.data.collections.get(SOURCES)
    if root is None:
        root = bpy.data.collections.new(SOURCES)
    if root.name not in scene.collection.children:
        scene.collection.children.link(root)
    for lc in scene.view_layers[0].layer_collection.children:
        if lc.collection == root:
            lc.exclude = True
    return root


def kind_sources(scene, kind: str) -> tuple:
    """(detailed, light) collections of an app-made kind – made once per file."""
    k = S.KINDS[kind]
    root = _sources_root(scene)
    out = []
    for lod in ("DETAILED", "LIGHT"):
        name = f"FR {kind} {lod.lower()}"
        col = bpy.data.collections.get(name)
        if col is None:
            col = bpy.data.collections.new(name)
            root.children.link(col)
            for v in range(k.variants):
                me = mesh_from(f"{kind} {lod.lower()} {v}", MAKERS[kind](v, lod))
                me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
                ob = bpy.data.objects.new(f"FR {kind} {lod.lower()} {v:02d}", me)
                col.objects.link(ob)
        out.append(col)
    return tuple(out)


# ---------------------------------------------------------------------------------------------- the node group


def _sock(ng, name, io, kind, default=None):
    s = ng.interface.new_socket(name, in_out=io, socket_type=kind)
    if default is not None:
        s.default_value = default
    return s


def node_group():
    ng = bpy.data.node_groups.get(GROUP)
    if ng is not None:
        return ng
    ng = bpy.data.node_groups.new(GROUP, "GeometryNodeTree")
    for name, kind, default in (("Geometry", "NodeSocketGeometry", None),
                                ("Detailed", "NodeSocketCollection", None), ("Light", "NodeSocketCollection", None),
                                ("Whole collection", "NodeSocketBool", False),
                                ("LOD", "NodeSocketFloat", 70.0), ("Reach", "NodeSocketFloat", 6.0),
                                ("Ring", "NodeSocketFloat", 30.0), ("Far", "NodeSocketFloat", 2000.0),
                                ("Cull in view", "NodeSocketBool", False), ("Cull", "NodeSocketBool", True)):
        _sock(ng, name, "INPUT", kind, default)
    _sock(ng, "Geometry", "OUTPUT", "NodeSocketGeometry")
    N, L = ng.nodes, ng.links

    def n(kind, inputs=None, **props):
        node = N.new(kind)
        for k, v in props.items():
            setattr(node, k, v)
        for k, v in (inputs or {}).items():
            if isinstance(v, bpy.types.NodeSocket):
                L.new(v, node.inputs[k])
            else:
                node.inputs[k].default_value = v
        return node

    def math(op, a, b=None):
        ins = {0: a} if b is None else {0: a, 1: b}
        return n("ShaderNodeMath", ins, operation=op).outputs[0]

    def boolean(op, a, b=None):
        ins = {0: a} if b is None else {0: a, 1: b}
        return n("FunctionNodeBooleanMath", ins, operation=op).outputs[0]

    G = n("NodeGroupInput").outputs
    out = n("NodeGroupOutput")
    pos = n("GeometryNodeInputPosition").outputs[0]
    cam = n("GeometryNodeInputActiveCamera").outputs[0]
    info = n("GeometryNodeObjectInfo", {"Object": cam}, transform_space="ORIGINAL")
    cinfo = n("GeometryNodeCameraInfo", {"Camera": cam})
    inv = n("FunctionNodeInvertMatrix", {0: info.outputs["Transform"]}).outputs[0]
    pc = n("FunctionNodeTransformPoint", {"Vector": pos, "Transform": inv}).outputs[0]
    depth = math("MULTIPLY", n("ShaderNodeSeparateXYZ", {0: pc}).outputs[2], -1.0)           # in front: > 0
    ndc = n("ShaderNodeSeparateXYZ", {0: n("FunctionNodeProjectPoint",
                                           {"Vector": pc, "Transform": cinfo.outputs["Projection Matrix"]}).outputs[0]})
    pm = n("FunctionNodeSeparateMatrix", {0: cinfo.outputs["Projection Matrix"]})
    scale = n("GeometryNodeInputNamedAttribute", {"Name": "fr_scale"}, data_type="FLOAT").outputs["Attribute"]
    reach = math("MULTIPLY", G["Reach"], scale)
    safe = math("MAXIMUM", depth, 0.01)

    def inside(coord, p):                    # |ndc| < 1 + reach in ndc units at that depth
        lim = math("ADD", math("DIVIDE", math("MULTIPLY", reach, math("ABSOLUTE", p)), safe), 1.0)
        return math("LESS_THAN", math("ABSOLUTE", coord), lim)
    in_x = inside(ndc.outputs[0], pm.outputs[0])        # column 1 row 1
    in_y = inside(ndc.outputs[1], pm.outputs[5])        # column 2 row 2
    front = math("GREATER_THAN", depth, math("MULTIPLY", reach, -1.0))
    seen = boolean("AND", boolean("AND", in_x, in_y), front)
    dist = n("ShaderNodeVectorMath", {0: pos, 1: info.outputs["Location"]}, operation="DISTANCE").outputs["Value"]
    near = math("LESS_THAN", dist, G["Ring"])
    within = math("LESS_THAN", dist, G["Far"])
    view = n("GeometryNodeIsViewport").outputs[0]
    cull_here = boolean("AND", G["Cull"], boolean("IMPLY", view, G["Cull in view"]))     # render: always; view: if asked
    keep = boolean("OR", boolean("NOT", cull_here), boolean("AND", boolean("OR", seen, near), within))
    pts = n("GeometryNodeDeleteGeometry", {"Geometry": G["Geometry"], "Selection": boolean("NOT", keep)},
            domain="POINT").outputs[0]
    # turn: up along fr_up, then the yaw about it
    up = n("GeometryNodeInputNamedAttribute", {"Name": "fr_up"}, data_type="FLOAT_VECTOR").outputs["Attribute"]
    yaw = n("GeometryNodeInputNamedAttribute", {"Name": "fr_yaw"}, data_type="FLOAT").outputs["Attribute"]
    var = n("GeometryNodeInputNamedAttribute", {"Name": "fr_var"}, data_type="INT").outputs["Attribute"]
    al = n("FunctionNodeAlignRotationToVector", {"Vector": up}, axis="Z").outputs[0]
    spin = n("FunctionNodeAxisAngleToRotation", {"Axis": (0.0, 0.0, 1.0), "Angle": yaw}).outputs[0]
    rot = n("FunctionNodeRotateRotation", {"Rotation": al, "Rotate By": spin}, rotation_space="LOCAL").outputs[0]
    lod_near = math("LESS_THAN", dist, G["LOD"])
    detailed = boolean("AND", lod_near, boolean("NOT", view))      # the view shows the light version
    pick = boolean("NOT", G["Whole collection"])
    join = n("GeometryNodeJoinGeometry")
    for coll, sel in ((G["Detailed"], detailed), (G["Light"], boolean("NOT", detailed))):
        ci = n("GeometryNodeCollectionInfo", {"Collection": coll, "Separate Children": pick, "Reset Children": True},
               transform_space="ORIGINAL")
        iop = n("GeometryNodeInstanceOnPoints", {"Points": pts, "Selection": sel, "Instance": ci.outputs[0],
                                                 "Pick Instance": pick, "Instance Index": var, "Rotation": rot,
                                                 "Scale": scale})
        L.new(iop.outputs[0], join.inputs[0])
    L.new(join.outputs[0], out.inputs[0])
    return ng


def set_input(mod, name, value):
    item = next(i for i in mod.node_group.interface.items_tree
                if getattr(i, "in_out", "") == "INPUT" and i.name == name)
    getattr(mod.properties.inputs, item.identifier).value = value


# ---------------------------------------------------------------------------------------------- layers


def collection(scene):
    for c in scene.collection.children:
        if c.get(COLL_TAG) is not None:
            return c
    return None


def live(scene) -> S.Scatter | None:
    coll = collection(scene)
    if coll is None:
        return None
    sc = _LIVE.get(coll.as_pointer())
    if sc is None:
        import json
        sc = S.Scatter.from_data(json.loads(coll[COLL_TAG]))
        t = maker_terrain.current(scene)
        if t is not None:
            sc.update(t)
        _LIVE[coll.as_pointer()] = sc
    return sc


def _ensure_collection(scene):
    coll = collection(scene)
    if coll is None:
        coll = bpy.data.collections.new(COLL)
        coll[COLL_TAG] = '{"format": 1, "layers": []}'
        scene.collection.children.link(coll)
        _LIVE[coll.as_pointer()] = S.Scatter()
    return coll


def _put_meta(scene) -> None:
    import json
    coll = collection(scene)
    coll[COLL_TAG] = json.dumps(live(scene).to_data())


def layer_object(scene, lid: str):
    coll = collection(scene)
    if coll is None:
        return None
    return next((ob for ob in coll.objects if ob.get(TAG) == lid), None)


def add_layer(scene, kind: str, source_collection=None, **settings) -> S.Layer:
    """A new layer (its channel empty): its point object, its node group modifier."""
    t = maker_terrain.current(scene)
    coll = _ensure_collection(scene)
    sc = live(scene)
    ly = sc.add(t, S.Layer(sc.new_id(), kind, **settings))
    k = S.KINDS[ly.kind]
    me = bpy.data.meshes.new(f"FR plants {ly.name}")
    ob = bpy.data.objects.new(f"FR plants {ly.name}", me)
    ob[TAG] = ly.id
    ob.hide_select = True
    coll.objects.link(ob)
    mod = ob.modifiers.new("FR scatter", "NODES")
    mod.node_group = node_group()
    if source_collection is None:
        det, lig = kind_sources(scene, ly.kind)
        whole = False
    else:
        det = lig = source_collection
        whole = True
    for name, v in (("Detailed", det), ("Light", lig), ("Whole collection", whole), ("LOD", k.lod),
                    ("Reach", max(k.reach, k.height * 0.5))):
        set_input(mod, name, v)
    _put_meta(scene)
    write(scene, ly.id)
    return ly


def write(scene, lid: str) -> int:
    """The layer's points into its object's mesh (in place)."""
    ob = layer_object(scene, lid)
    p = live(scene).layer_points(lid)
    me = ob.data
    n = len(p["x"])
    if len(me.vertices) != n:
        me.clear_geometry()
        me.vertices.add(n)
    if n:
        co = np.stack([p["x"], p["y"], p["z"]], 1).astype(np.float32)
        me.attributes["position"].data.foreach_set("vector", co.ravel())
        for name, kind, val, key in (("fr_yaw", "FLOAT", p["yaw"], "value"), ("fr_scale", "FLOAT", p["scale"], "value"),
                                     ("fr_var", "INT", p["var"], "value"),
                                     ("fr_up", "FLOAT_VECTOR", np.stack([p["nx"], p["ny"], p["nz"]], 1), "vector")):
            a = me.attributes.get(name)
            if a is None:
                a = me.attributes.new(name, kind, "POINT")
            a.data.foreach_set(key, np.ascontiguousarray(val, np.int32 if kind == "INT" else np.float32).ravel())
    me.update()
    return n


def on_tiles(scene, tiles) -> None:
    """``maker_terrain.AFTER_UPDATE``: a stroke wrote ``tiles`` – their plants again, the changed layers' meshes."""
    if collection(scene) is None:
        return
    t0 = time.perf_counter()
    t = maker_terrain.current(scene)
    sc = live(scene)
    changed = sc.update(t, tiles if tiles else None)
    t1 = time.perf_counter()
    for lid in changed:
        write(scene, lid)
    TIMES["core"] = t1 - t0
    TIMES["write"] = time.perf_counter() - t1


def paint(scene, lid: str, x: float, y: float, radius: float, value: float = 1.0, erase: bool = False) -> int:
    t = maker_terrain.current(scene)
    t.channel_dab(S.PREFIX + lid, x, y, radius, value, erase)
    return maker_terrain.update(scene)


def empty_all(scene) -> None:
    coll = collection(scene)
    for ob in coll.objects:
        if ob.get(TAG) is not None:
            ob.data.clear_geometry()


def register_hook() -> None:
    if on_tiles not in maker_terrain.AFTER_UPDATE:
        maker_terrain.AFTER_UPDATE.append(on_tiles)


# ---------------------------------------------------------------------------------------------- grass (dense kinds)

GRASS_GROUP = "FR grass"


def grass_group():
    """Grass made near the active camera from the terrain's tiles: the tiles (one instance of the terrain's collection,
    realized) → points on their faces with density = the layer's channel x what the ground allows (the slots' shares
    ``fr_tw0`` / ``fr_tw1`` x the weights W0 / W1) x a fall-off with distance, 0 outside the camera's view → clumps.
    No face is deleted before the points are made: a face keeps its own random points whatever the camera does (a
    moving camera must not make the grass shimmer)."""
    ng = bpy.data.node_groups.get(GRASS_GROUP)
    if ng is not None:
        return ng
    ng = bpy.data.node_groups.new(GRASS_GROUP, "GeometryNodeTree")
    for name, kind, default in (("Geometry", "NodeSocketGeometry", None), ("Terrain", "NodeSocketCollection", None),
                                ("Clumps", "NodeSocketCollection", None), ("Channel", "NodeSocketString", ""),
                                ("Density", "NodeSocketFloat", 40.0), ("W0", "NodeSocketColor", (1, 0, 0, 0)),
                                ("W1", "NodeSocketColor", (0, 0, 0, 0)), ("Thin from", "NodeSocketFloat", 15.0),
                                ("Thin to", "NodeSocketFloat", 45.0), ("Seed", "NodeSocketInt", 1)):
        _sock(ng, name, "INPUT", kind, default)
    _sock(ng, "Geometry", "OUTPUT", "NodeSocketGeometry")
    N, L = ng.nodes, ng.links

    def n(kind, inputs=None, **props):
        node = N.new(kind)
        for k, v in props.items():
            setattr(node, k, v)
        for k, v in (inputs or {}).items():
            if isinstance(v, bpy.types.NodeSocket):
                L.new(v, node.inputs[k])
            else:
                node.inputs[k].default_value = v
        return node

    def math(op, a, b=None):
        ins = {0: a} if b is None else {0: a, 1: b}
        return n("ShaderNodeMath", ins, operation=op).outputs[0]
    G = n("NodeGroupInput").outputs
    out = n("NodeGroupOutput")
    ci = n("GeometryNodeCollectionInfo", {"Collection": G["Terrain"], "Separate Children": False,
                                          "Reset Children": False}, transform_space="RELATIVE")
    mesh = n("GeometryNodeRealizeInstances", {"Geometry": ci.outputs[0]}).outputs[0]
    pos = n("GeometryNodeInputPosition").outputs[0]
    cam = n("GeometryNodeInputActiveCamera").outputs[0]
    info = n("GeometryNodeObjectInfo", {"Object": cam}, transform_space="ORIGINAL")
    cinfo = n("GeometryNodeCameraInfo", {"Camera": cam})
    inv = n("FunctionNodeInvertMatrix", {0: info.outputs["Transform"]}).outputs[0]
    pc = n("FunctionNodeTransformPoint", {"Vector": pos, "Transform": inv}).outputs[0]
    depth = math("MULTIPLY", n("ShaderNodeSeparateXYZ", {0: pc}).outputs[2], -1.0)
    ndc = n("ShaderNodeSeparateXYZ", {0: n("FunctionNodeProjectPoint",
                                           {"Vector": pc, "Transform": cinfo.outputs["Projection Matrix"]}).outputs[0]})
    seen = math("MULTIPLY", math("MULTIPLY", math("LESS_THAN", math("ABSOLUTE", ndc.outputs[0]), 1.15),
                                 math("LESS_THAN", math("ABSOLUTE", ndc.outputs[1]), 1.15)),
                math("GREATER_THAN", depth, -1.0))
    dist = n("ShaderNodeVectorMath", {0: pos, 1: info.outputs["Location"]}, operation="DISTANCE").outputs["Value"]
    near = math("MAXIMUM", seen, math("LESS_THAN", dist, 3.0))
    fall = n("ShaderNodeMapRange", {"Value": dist, "From Min": G["Thin from"], "From Max": G["Thin to"],
                                    "To Min": 1.0, "To Max": 0.0}).outputs[0]
    ch = n("GeometryNodeInputNamedAttribute", {"Name": G["Channel"]}, data_type="FLOAT").outputs["Attribute"]
    grows = None
    for attr, w in (("fr_tw0", G["W0"]), ("fr_tw1", G["W1"])):
        a = n("GeometryNodeInputNamedAttribute", {"Name": attr}, data_type="FLOAT_COLOR").outputs["Attribute"]
        sa = n("FunctionNodeSeparateColor", {0: a}).outputs
        sw = n("FunctionNodeSeparateColor", {0: w}).outputs
        for k in range(4):
            term = math("MULTIPLY", sa[k], sw[k])
            grows = term if grows is None else math("ADD", grows, term)
    dens = math("MULTIPLY", math("MULTIPLY", math("MULTIPLY", ch, grows), math("MULTIPLY", fall, near)), G["Density"])
    pts = n("GeometryNodeDistributePointsOnFaces", {"Mesh": mesh, "Density": dens, "Seed": G["Seed"]},
            distribute_method="RANDOM")
    az = n("FunctionNodeRandomValue", {"Min": 0.0, "Max": 6.2832, "Seed": 3}, data_type="FLOAT").outputs[0]
    rot = n("FunctionNodeAxisAngleToRotation", {"Axis": (0.0, 0.0, 1.0), "Angle": az}).outputs[0]
    sc_ = n("FunctionNodeRandomValue", {"Min": 0.7, "Max": 1.3, "Seed": 5}, data_type="FLOAT").outputs[0]
    var = n("FunctionNodeRandomValue", {"Min": 0, "Max": 2, "Seed": 11}, data_type="INT").outputs[0]
    cc = n("GeometryNodeCollectionInfo", {"Collection": G["Clumps"], "Separate Children": True,
                                          "Reset Children": True}, transform_space="ORIGINAL")
    iop = n("GeometryNodeInstanceOnPoints", {"Points": pts.outputs["Points"], "Instance": cc.outputs[0],
                                             "Pick Instance": True, "Instance Index": var, "Rotation": rot,
                                             "Scale": sc_})
    L.new(iop.outputs[0], out.inputs[0])
    return ng


def add_grass(scene, density: float = 40.0) -> S.Layer:
    """A grass layer: its channel on the terrain, one object "FR grass" whose node group makes the clumps."""
    t = maker_terrain.current(scene)
    coll = _ensure_collection(scene)
    sc = live(scene)
    ly = sc.add(t, S.Layer(sc.new_id(), "grass"))
    root = _sources_root(scene)
    clumps = bpy.data.collections.get("FR grass clumps")
    if clumps is None:
        clumps = bpy.data.collections.new("FR grass clumps")
        root.children.link(clumps)
        for v in range(3):
            me = mesh_from(f"grass clump {v}", P.grass_clump(seed=v + 1, blades=16))
            clumps.objects.link(bpy.data.objects.new(f"FR grass {v:02d}", me))
    ob = bpy.data.objects.new("FR grass", bpy.data.meshes.new("FR grass"))
    ob[TAG] = ly.id
    ob.hide_select = True
    coll.objects.link(ob)
    mod = ob.modifiers.new("FR grass", "NODES")
    mod.node_group = grass_group()
    k = S.KINDS["grass"]
    w = [k.grows.get(s.kind, 0.0) for s in t.slots]
    for name, v in (("Terrain", maker_terrain.collection(scene)), ("Clumps", clumps),
                    ("Channel", "fr_tc_" + ly.channel), ("Density", density), ("W0", tuple(w[:4])),
                    ("W1", tuple(w[4:]))):
        set_input(mod, name, v)
    _put_meta(scene)
    return ly
