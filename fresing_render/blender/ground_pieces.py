"""The small real things of the ground near the camera (task 0800, round 3): grass tufts, single stones, clods and the sand
that lies against them, as light copies (Geometry Nodes instances) of a few shapes (``core/ground_pieces.py``).

ONE object, "FR ground pieces", with no geometry of its own: its modifier reads the terrain's tiles near the camera, takes
the squares in the picture and puts pieces on each. What stands where follows **the same formula as the picture**
(``ground_looks.stand`` with the looks' own order pictures): tufts only where the picture shows grass, sand only against
clods that stand in sand. A piece's place comes from its square's place in the world, so nothing jumps while the camera
moves; with the distance squares hold fewer and fewer of the same pieces. Its nodes are made when a render starts
(``ready``) and taken out before an undo or a save (``plain``): a project keeps an empty object, painting never waits for
them, and the view shows the plain ground."""

from __future__ import annotations

import json

import bpy
import numpy as np

from ..core import ground_looks as G
from ..core import ground_pieces as GP
from ..core import terrain as T
from . import ground_looks as GL
from . import maker_scatter as MS

OBJ = "FR ground pieces"
TAG = "fr_ground_pieces"
KEY = "fr_ground_pieces_key"
VERSION = 7
FINE = "fr_fine"                 # face attribute of ground cut fine (task 0847d): 0.25 = its square's middle face, else 1
SHAPES = "FR ground piece shapes"
UP = "fr_up_"                                    # on a tuft's points: how far up the blade
ROOT = "fr_root"                                 # on grass: the colour of the ground picture it stands on, and a chance number
STONE = ((0.120, 0.110, 0.097), (0.390, 0.365, 0.325))


def _tuft_material():
    m = bpy.data.materials.get("FR ground tuft") or bpy.data.materials.new("FR ground tuft")
    if m.get(KEY) == VERSION:
        return m
    m.use_nodes = True
    m.node_tree.nodes.clear()
    b = GL.Nodes(m.node_tree)
    up = b.attribute(UP).outputs["Fac"]
    root = b.attribute(ROOT)
    rnd = root.outputs["Alpha"]
    # the ground's own colour there (so no tuft stands apart from the picture), darker at the foot, lighter at the tips; one
    # in six a dry one
    tone = b.math("MULTIPLY_ADD", b.math("FRACT", b.math("MULTIPLY", rnd, 7.0)), 0.6, 0.95)
    tone = b.math("MULTIPLY", tone, b.math("MULTIPLY_ADD", up, 1.45, 0.45))
    col = b.vec("SCALE", root.outputs["Color"], scale=tone)
    dry = b.math("MULTIPLY", up, b.math("MULTIPLY_ADD", rnd, 6.0, -5.0, clamp=True))
    col = b.mix("VECTOR", dry, col, (0.40, 0.33, 0.17))
    sh = b.new("ShaderNodeBsdfDiffuse")
    b.links.new(col, sh.inputs[0])
    # lit as the turf it is part of: blades standing up would be dark on one side (as games draw grass)
    b.put(sh.inputs["Normal"], b.vec("NORMALIZE", b.vec("ADD", b.new("ShaderNodeNewGeometry").outputs["Normal"], (0, 0, 1.6))))
    through = b.new("ShaderNodeBsdfTranslucent")                 # (the sun shines through a blade from behind)
    b.links.new(col, through.inputs[0])
    both = b.new("ShaderNodeMixShader")
    b.put(both.inputs[0], b.math("GREATER_THAN", GL.toss(b, b.new("ShaderNodeNewGeometry").outputs["Position"]), 0.55))
    b.links.new(sh.outputs[0], both.inputs[1])
    b.links.new(through.outputs[0], both.inputs[2])
    b.links.new(both.outputs[0], b.new("ShaderNodeOutputMaterial").inputs[0])
    m[KEY] = VERSION
    return m


def _stone_material():
    m = bpy.data.materials.get("FR ground stone") or bpy.data.materials.new("FR ground stone")
    if m.get(KEY) == VERSION:
        return m
    m.use_nodes = True
    m.node_tree.nodes.clear()
    b = GL.Nodes(m.node_tree)
    sh = b.new("ShaderNodeBsdfDiffuse")
    b.links.new(b.mix("VECTOR", b.new("ShaderNodeObjectInfo").outputs["Random"], *STONE), sh.inputs[0])
    b.links.new(sh.outputs[0], b.new("ShaderNodeOutputMaterial").inputs[0])
    m[KEY] = VERSION
    return m


def _shapes(sort: str, mat) -> bpy.types.Collection:
    """The shapes of one sort in a collection no scene shows."""
    name = f"{SHAPES} {sort}" + ("" if sort in ("tuft", "turf", "stone") else f" {mat.name}")
    col = bpy.data.collections.get(name[:63])
    if col is not None and col.get(KEY) == GP.VERSION and len(col.objects) == GP.VARIANTS:
        for ob in col.objects:
            if ob.data.materials[0] != mat:
                ob.data.materials[0] = mat
        return col
    col = col or bpy.data.collections.new(name[:63])
    for ob in list(col.objects):
        bpy.data.meshes.remove(ob.data)
    for k in range(GP.VARIANTS):
        V, F, up = GP.shape(sort, k)
        me = bpy.data.meshes.new(f"FR ground {sort} {k}")
        me.vertices.add(len(V))
        me.vertices.foreach_set("co", V.ravel())
        me.loops.add(F.size)
        me.loops.foreach_set("vertex_index", F.ravel())
        me.polygons.add(len(F))
        me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3, dtype=np.int32))
        me.attributes.new(UP, "FLOAT", "POINT").data.foreach_set("value", up)
        me.materials.append(mat)
        me.update(calc_edges=True)
        me.polygons.foreach_set("use_smooth", np.full(len(F), sort != "stone"))
        col.objects.link(bpy.data.objects.new(me.name, me))
    col[KEY] = GP.VERSION
    return col


def _sockets(ng) -> None:
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")


def _bare(ng) -> None:
    """Nothing but an output: no pieces."""
    ng.nodes.clear()
    ng.nodes.new("NodeGroupOutput")
    ng[KEY] = ""


def _far_colour(N, b, lk: dict, at):
    """The colour of the ground's coarse picture at the points ``at``."""
    tex = N.n("GeometryNodeImageTexture", {"Vector": GL._place(b, at, lk, 0.0, True)})
    tex.inputs["Image"].default_value = GL._picture(G.picture(lk["id"], "far"), True)
    return tex.outputs["Color"]


def _build(ng, slots: list, mats: list, tiles) -> None:
    """``slots`` = [(slot, kind, look settings or None)] of the grounds the terrain has."""
    ng.nodes.clear()
    N = MS._Tree(ng)                                             # (two small helpers on the same tree)
    b = GL.Nodes(ng)
    join = N.n("GeometryNodeJoinGeometry")
    view = N.out(N.n("GeometryNodeIsViewport"))
    far = max(GP.SORTS[s][1] for s in GP.SORTS)
    # the tiles near the camera, then their squares in the picture
    ci = N.n("GeometryNodeCollectionInfo", {"Collection": tiles, "Separate Children": True, "Reset Children": False},
             transform_space="ORIGINAL")
    half = T.TILE * 0.25
    cam = N.camera(b.vec("ADD", N.out(N.n("GeometryNodeInputPosition")), (half, half, 0.0)))
    keep = N.boolean("AND", N.math("LESS_THAN", cam[5], far + half * 1.6), cam[6])
    some = N.out(N.n("GeometryNodeDeleteGeometry", {"Geometry": ci.outputs[0], "Selection": N.boolean("NOT", keep)},
                     domain="INSTANCE"))
    ground = N.out(N.n("GeometryNodeRealizeInstances", {"Geometry": some}))
    # (task 0847d: ground cut fine for ruts and wheels has 100 faces a square: its middle one stands for it)
    one = N.math("LESS_THAN", N.attr(FINE, "FLOAT"), 0.5)
    cells = N.out(N.n("GeometryNodeMeshToPoints", {"Mesh": ground, "Selection": one}, mode="FACES"))
    cam = N.camera(N.out(N.n("GeometryNodeInputPosition")))
    keep = N.boolean("AND", N.math("LESS_THAN", cam[5], far), N.seen(cam, 0.4))
    keep = N.boolean("AND", keep, N.boolean("OR", N.math("GREATER_THAN", cam[0], 0.15), N.math("LESS_THAN", cam[5], 0.8)))
    cells = N.out(N.n("GeometryNodeDeleteGeometry", {"Geometry": cells, "Selection": N.boolean("NOT", keep)},
                      domain="POINT"))

    def rand(lo, hi, seed, kind="FLOAT", ident=None):
        n = N.n("FunctionNodeRandomValue", data_type=kind)
        for k, v in (("Min", lo), ("Max", hi), ("Seed", seed)):
            N._socket(n.inputs, k).default_value = v
        ng.links.new(ident, N._socket(n.inputs, "ID"))
        return N.out(n, "Value")

    def looks_at(at, stony) -> tuple:
        """Per slot its order, its height and its order smoothed (sockets; 0.5 for a photo ground) at the points ``at``."""
        pick = b.math("GREATER_THAN", b.math("MULTIPLY_ADD", stony, 3.0, -1.0), 0.5)
        order, height, soft_order = [], [], []
        for _k, _kind, lk in slots:
            if lk is None:                                       # (a photo ground: no pictures of the app)
                order.append(0.5)
                height.append(0.5)
                soft_order.append(0.5)
                continue
            place = GL._place(b, at, lk, pick)
            tex = N.n("GeometryNodeImageTexture", {"Vector": place})
            tex.inputs["Image"].default_value = GL._picture(G.picture(lk["id"]), True)
            order.append(tex.outputs["Alpha"])
            tex = N.n("GeometryNodeImageTexture", {"Vector": place})
            tex.inputs["Image"].default_value = GL._picture(G.picture(lk["id"], "relief"), False)
            height.append(N.n("FunctionNodeSeparateColor", {0: tex.outputs["Color"]}).outputs[2])
            soft_order.append(tex.outputs["Alpha"])
        return order, height, soft_order

    def scattered(sort: str, seed: int):
        """The sort's points on the ground, and for each its number, its levels, its look at the places' numbers."""
        most, reach, _sizes = GP.SORTS[sort]
        thin = 3.0 if sort == "tuft" else 1.5 if sort == "turf" else 2.0                   # (how quickly there are fewer of them further off)
        pos = N.out(N.n("GeometryNodeInputPosition"))
        cam = N.camera(pos)
        near = b.math("MULTIPLY_ADD", cam[5], -1.0 / reach, 1.0, clamp=True)
        many = N.n("FunctionNodeFloatToInt", {0: b.math("MULTIPLY", b.math("POWER", near, thin), float(most))},
                   rounding_mode="CEILING").outputs[0]
        cell = N.out(N.n("FunctionNodeHashValue", {"Value": pos}, data_type="VECTOR"))
        held = N.n("GeometryNodeCaptureAttribute", domain="POINT")
        held.capture_items.new("INT", "cell")
        ng.links.new(cells, held.inputs["Geometry"])
        ng.links.new(cell, held.inputs["cell"])
        dup = N.n("GeometryNodeDuplicateElements", {"Geometry": held.outputs["Geometry"], "Amount": many}, domain="POINT")
        ident = N.n("FunctionNodeIntegerMath", {0: held.outputs["cell"], 1: N.n(
            "FunctionNodeIntegerMath", {0: dup.outputs["Duplicate Index"], 1: 7919}, operation="MULTIPLY").outputs[0]},
            operation="ADD").outputs[0]
        kept = N.n("GeometryNodeCaptureAttribute", domain="POINT")
        kept.capture_items.new("INT", "id")
        ng.links.new(dup.outputs["Geometry"], kept.inputs["Geometry"])
        ng.links.new(ident, kept.inputs["id"])
        ident = kept.outputs["id"]
        moved = N.n("GeometryNodeSetPosition", {"Geometry": kept.outputs["Geometry"], "Offset": rand(
            (-0.25, -0.25, 3.0), (0.25, 0.25, 3.0), seed, "FLOAT_VECTOR", ident)})
        hits, first = [], None
        for name in (*GL.LEVELS, GL.VARY, GL.TINT):
            ray = N.n("GeometryNodeRaycast", {"Target Geometry": ground, "Attribute": N.attr(name, "FLOAT_COLOR"),
                                              "Ray Direction": (0, 0, -1), "Ray Length": 8.0}, data_type="FLOAT_COLOR")
            s = N.n("FunctionNodeSeparateColor", {0: N.out(ray, "Attribute")}).outputs
            hits.append(list(s)[:4])
            first = first or ray
        at = N.out(first, "Hit Position")
        base = [(hits[0] + hits[1])[k] for k, _kind, _lk in slots]
        level = [GL.level(b, z, kind) for z, (_k, kind, _lk) in zip(base, slots)]
        order, _height, _soft = looks_at(at, hits[2][2])
        high = GL.stand(b, base, order, [kind for _k, kind, _lk in slots])
        return dict(points=N.out(moved), at=at, up=N.out(first, "Hit Normal"), hit=N.out(first, "Is Hit"), id=ident,
                    level=level, order=order, high=high, vary=hits[2], colour=N.out(ray, "Attribute"))

    def put(p: dict, sort: str, wanted, mat, seed: int, turn: bool = True, size=None, real: bool = False, root=None):
        lo, hi = GP.SORTS[sort][2]
        if root is not None:
            c = N.n("FunctionNodeSeparateColor", {0: root}).outputs
            root = N.n("FunctionNodeCombineColor", {0: c[0], 1: c[1], 2: c[2], 3: rand(
                0.0, 1.0, seed + 5, ident=p["id"])}).outputs[0]
        if size is None:                                         # many small, few big
            r = rand(0.0, 1.0, seed + 1, ident=p["id"])
            size = b.math("MULTIPLY_ADD", b.math("POWER", r, 2.2), hi - lo, lo)
        rot = N.out(N.n("FunctionNodeAlignRotationToVector", {"Vector": p["up"]}, axis="Z"))
        if turn:
            spin = N.out(N.n("FunctionNodeAxisAngleToRotation", {"Axis": (0.0, 0.0, 1.0), "Angle": rand(
                0.0, 6.2832, seed + 2, ident=p["id"])}))
            rot = N.out(N.n("FunctionNodeRotateRotation", {"Rotation": rot, "Rotate By": spin}, rotation_space="LOCAL"))
        keep = N.boolean("AND", p["hit"], wanted)
        moved = N.n("GeometryNodeSetPosition", {"Geometry": p["points"], "Position": p["at"]})
        # (the rays start from where the points were before: everything read there is kept on them first)
        held = N.n("GeometryNodeCaptureAttribute", domain="POINT")
        for name, kind, v in (("keep", "BOOLEAN", keep), ("rot", "ROTATION", rot), ("size", "FLOAT", size),
                              ("var", "INT", rand(0, GP.VARIANTS - 1, seed + 3, "INT", p["id"])),
                              ("tint", "RGBA", p["colour"] if root is None else root)):
            held.capture_items.new(kind, name)
            b.put(held.inputs[name], v if isinstance(v, bpy.types.NodeSocket) or kind != "RGBA" else (*v, 1.0))
        ng.links.new(p["points"], held.inputs["Geometry"])
        ng.links.new(held.outputs["Geometry"], moved.inputs["Geometry"])
        shapes = N.n("GeometryNodeCollectionInfo", {"Collection": _shapes(sort, mat), "Separate Children": True,
                                                    "Reset Children": True}, transform_space="ORIGINAL")
        iop = N.n("GeometryNodeInstanceOnPoints", {
            "Points": N.out(moved), "Selection": held.outputs["keep"], "Instance": shapes.outputs[0], "Pick Instance": True,
            "Instance Index": held.outputs["var"], "Rotation": held.outputs["rot"], "Scale": held.outputs["size"]})
        geo = iop.outputs[0]
        if root is not None:                                     # (one mesh: copies this close over each other are slow to
            geo = N.out(N.n("GeometryNodeRealizeInstances", {"Geometry": N.out(N.n(         # find a way through)
                "GeometryNodeStoreNamedAttribute", {"Geometry": geo, "Name": ROOT, "Value": held.outputs["tint"]},
                data_type="FLOAT_COLOR", domain="INSTANCE"))}))
        if real:                                                 # (it wears its ground's look: that reads the place's tint)
            geo = N.out(N.n("GeometryNodeRealizeInstances", {"Geometry": geo}))
            geo = N.out(N.n("GeometryNodeStoreNamedAttribute", {"Geometry": geo, "Name": GL.TINT, "Value":
                                                                held.outputs["tint"]}, data_type="FLOAT_COLOR"))
        ng.links.new(geo, join.inputs[0])

    def chance(p, seed, share):
        return b.math("LESS_THAN", rand(0.0, 1.0, seed, ident=p["id"]), share)
    many = range(len(slots))
    for i, (k, kind, lk) in enumerate(slots):
        others = [j for j in many if j != i]
        what = G.group_of(kind)

        def wins(p, i=i, others=others):
            return b.math("GREATER_THAN", p["high"][i], GL._highest(b, [p["high"][j] for j in others])) if others else 1.0
        if what == "grown":
            p = scattered("tuft", 10 * k + 1)
            grows = b.math("GREATER_THAN", p["order"][i], b.math("MAXIMUM", p["vary"][3], 0.22)) if lk else 1.0
            lo, hi = GP.SORTS["tuft"][2]
            lush = b.math("MULTIPLY_ADD", p["vary"][1], 0.5, b.math("MULTIPLY_ADD", p["vary"][0], -0.25, 0.85))
            # they grow in clumps of a hand or two, the tall ones in the middle; far off only low ones are left
            clump = N.n("ShaderNodeTexNoise", {"Vector": p["at"], "Scale": 3.2, "Detail": 1.0}).outputs[0]
            clump = b.math("MULTIPLY_ADD", clump, 4.0, -1.45, clamp=True)
            far_off = b.math("MULTIPLY_ADD", N.camera(p["at"])[5], -0.55 / GP.SORTS["tuft"][1], 1.0)
            r = b.math("POWER", rand(0.0, 1.0, 10 * k + 2, ident=p["id"]), 1.8)
            size = b.math("MULTIPLY_ADD", b.math("MULTIPLY", r, b.math("MULTIPLY_ADD", clump, 0.75, 0.25)), hi - lo, lo)
            size = b.math("MULTIPLY", b.math("MULTIPLY", size, lush), far_off)
            there = chance(p, 10 * k + 5, b.math("MULTIPLY_ADD", clump, 0.8, 0.2))
            root = (0.12, 0.165, 0.04, 1.0)
            if lk is not None:
                root = b.vec("MULTIPLY", _far_colour(N, b, lk, p["at"]), p["colour"])
            put(p, "tuft", b.math("MULTIPLY", b.math("MULTIPLY", wins(p), grows), there), _tuft_material(), 10 * k + 3,
                size=size, root=root)
            p = scattered("turf", 10 * k + 6)                    # … and the short grass between them
            grows = b.math("GREATER_THAN", p["order"][i], b.math("MULTIPLY_ADD", p["vary"][3], 0.9, 0.05)) if lk else 1.0
            if lk is not None:
                root = b.vec("MULTIPLY", _far_colour(N, b, lk, p["at"]), p["colour"])
            put(p, "turf", b.math("MULTIPLY", wins(p), grows), _tuft_material(), 10 * k + 7,
                root=b.vec("SCALE", root, scale=GP.TURF_LIGHT))
        elif kind == "gravel":
            p = scattered("stone", 10 * k + 1)                   # its bigger stones, and single ones further out
            lv = p["level"][i]
            share = b.math("ADD", b.math("MULTIPLY", wins(p), 0.7), b.math("MULTIPLY", lv, 0.5))
            put(p, "stone", chance(p, 10 * k + 2, share), _stone_material(), 10 * k + 3)
        elif what == "firm":
            loose = [j for j in others if G.group_of(slots[j][1]) == "loose" and slots[j][1] != "gravel"]
            p = scattered("clod", 10 * k + 1)
            lv = p["level"][i]
            there = chance(p, 10 * k + 2, b.math("MULTIPLY", b.math("GREATER_THAN", lv, 0.06),
                                                 b.math("MULTIPLY_ADD", lv, 0.65, 0.1)))
            if kind == "rock":                                   # broken stones, as big as clods
                lo, hi = GP.SORTS["clod"][2]
                r = b.math("POWER", rand(0.0, 1.0, 10 * k + 4, ident=p["id"]), 2.2)
                put(p, "stone", there, _stone_material(), 10 * k + 3, size=b.math("MULTIPLY_ADD", r, hi - lo, lo))
            else:
                put(p, "clod", there, mats[k], 10 * k + 3, real=True)
            for j in loose:                                      # the same places: the sand behind each of the bigger ones
                top = b.math("GREATER_THAN", p["high"][j], p["high"][i])
                there = b.math("MULTIPLY", top, b.math("GREATER_THAN", rand(0.0, 1.0, 10 * k + 4, ident=p["id"]), 0.45))
                put(p, "drift", b.math("MULTIPLY", there, chance(p, 10 * k + 2, b.math(
                    "MULTIPLY", b.math("GREATER_THAN", lv, 0.06), b.math("MULTIPLY_ADD", lv, 0.65, 0.1)))),
                    mats[slots[j][0]], 10 * k + 3, turn=False, real=True)
    soft = [i for i in many if slots[i][1] in GP.RELIEF_KINDS and slots[i][2] is not None]
    kinds = {kind for _, kind, _ in slots}
    if soft or ("grass" in kinds and kinds & {"asphalt", "concrete"}):
        ng.links.new(_relief(b, N, ng, ground, slots, soft, looks_at), join.inputs[0])
    sw = N.n("GeometryNodeSwitch", {"Switch": view, "False": N.out(join)}, input_type="GEOMETRY")
    ng.links.new(sw.outputs[0], N.n("NodeGroupOutput").inputs[0])


def _relief(b, N, ng, ground, slots: list, soft: list, looks_at):
    """The squares right at the camera cut fine and raised: lumps as high as their pictures say, loose ground as thick as
    it lies. It only rises, so the terrain stays as it is under it. ``GL.REAL`` tells the shader that the slopes are real
    there: the picture adds only the fine part."""
    pos = N.out(N.n("GeometryNodeInputPosition"))
    cam = N.camera(pos)
    lv = []
    for name in GL.LEVELS:
        lv += list(N.n("FunctionNodeSeparateColor", {0: N.attr(name, "FLOAT_COLOR")}).outputs)[:4]
    base = [lv[k] for k, _kind, _lk in slots]
    level = [GL.level(b, z, kind) for z, (_k, kind, _lk) in zip(base, slots)]
    # The loose soil held by roots stands a little proud of the paving.
    edge = N.n("FunctionNodeSeparateColor", {0: N.attr(GL.GW.EDGE, "FLOAT_COLOR")}).outputs
    lip = b.math("MULTIPLY", edge[0], edge[3])
    some = b.math("ADD", level[soft[0]] if soft else 0., lip)
    for i in soft[1:]:
        some = b.math("ADD", some, level[i])
    keep = N.boolean("AND", N.math("LESS_THAN", cam[5], GP.RELIEF_REACH), N.seen(cam, 0.5))
    keep = N.boolean("AND", keep, N.math("GREATER_THAN", some, 0.02))
    keep = N.boolean("AND", keep, N.math("LESS_THAN", N.attr(FINE, "FLOAT"), 0.1))      # (a wheel stands on that ground)
    part = N.n("GeometryNodeSeparateGeometry", {"Geometry": ground, "Selection": keep}, domain="FACE")
    fine = N.out(N.n("GeometryNodeSubdivideMesh", {"Mesh": part.outputs[0], "Level": GP.RELIEF_CUTS}))
    stony = N.n("FunctionNodeSeparateColor", {0: N.attr(GL.VARY, "FLOAT_COLOR")}).outputs[2]
    _order, height, order = looks_at(pos, stony)
    high = GL.stand(b, base, order, [kind for _k, kind, _lk in slots])
    loose = [i for i in soft if G.group_of(slots[i][1]) == "loose"]
    rest = [i for i in range(len(slots)) if i not in loose]

    def tall(i):
        lk = slots[i][2]
        if lk is None or i not in soft:
            return 0.0
        return b.math("MULTIPLY", b.math("MAXIMUM", b.math("SUBTRACT", height[i], GP.RELIEF_FROM), 0.0), lk["relief"])
    z = None
    for i in rest:                                               # the ground under it: the one that stands highest there
        t = tall(i)
        z = t if z is None else b.mix("FLOAT", b.math("GREATER_THAN", high[i], GL._highest(b, [high[j] for j in rest if j < i])),
                                      z, t)
    for i in loose:
        t = b.math("MULTIPLY", height[i], GP.LOOSE_RISE * slots[i][2]["relief"])
        if rest:
            d = b.math("SUBTRACT", high[i], GL._highest(b, [high[j] for j in rest]))
            deep = b.math("MULTIPLY", d, 1.0 / GP.THICK_IN, clamp=True)
            deep = b.math("MULTIPLY", b.math("MULTIPLY", deep, deep), b.math("MULTIPLY_ADD", deep, -2.0, 3.0))
            t = b.math("MULTIPLY", deep, b.math("ADD", t, GP.THICK))
            z = b.math("ADD", z, t)
        else:
            z = t if z is None else b.math("MAXIMUM", z, t)
    ridge = b.math("MULTIPLY_ADD", lip, 7., -.45, clamp=True)
    z = b.math("MULTIPLY_ADD", ridge, .023, z)
    fade = b.math("MULTIPLY_ADD", cam[5], -1.0 / 1.5, GP.RELIEF_REACH / 1.5, clamp=True)
    up = N.n("ShaderNodeCombineXYZ", {2: b.math("MULTIPLY_ADD", z, fade, 0.0003)})
    raised = N.out(N.n("GeometryNodeSetPosition", {"Geometry": fine, "Offset": up.outputs[0]}))
    smooth = N.out(N.n("GeometryNodeSetShadeSmooth", {0: raised, "Shade Smooth": True}))
    return N.out(N.n("GeometryNodeStoreNamedAttribute", {"Geometry": smooth, "Name": GL.REAL, "Value": fade},
                     data_type="FLOAT", domain="POINT"))


def _home(scene):
    return next((c for c in scene.collection.children if c.get(TAG)), None)


def find(scene):
    """The scene's pieces' object (None: no terrain)."""
    home = _home(scene)
    return next((o for o in home.objects if o.get(TAG)), None) if home is not None else None


def remove(scene) -> None:
    """The pieces gone with their terrain (their shapes stay while another scene's use them)."""
    home = _home(scene)
    if home is None:
        return
    for ob in list(home.objects):
        me, trees = ob.data, [m.node_group for m in ob.modifiers if m.type == "NODES" and m.node_group is not None]
        bpy.data.objects.remove(ob)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
        for ng in trees:
            if ng.users == 0:
                bpy.data.node_groups.remove(ng)
    bpy.data.collections.remove(home)
    for col in [c for c in bpy.data.collections if c.name.startswith(SHAPES) and c.users == 0]:
        for me in [o.data for o in col.objects]:
            bpy.data.meshes.remove(me)                           # (its objects go with it)
        bpy.data.collections.remove(col)


def give(scene, t: T.Terrain, coll):
    """The pieces' object of the terrain ``t`` – empty: its nodes are made when a render starts (``ready``)."""
    ob = find(scene)
    if ob is None:
        home = bpy.data.collections.new(OBJ)                     # (not the terrain's own: the pieces read that one)
        home[TAG] = True
        scene.collection.children.link(home)
        ob = bpy.data.objects.new(OBJ, bpy.data.meshes.new(OBJ))
        ob[TAG], ob.hide_select = True, True
        home.objects.link(ob)
        m = ob.modifiers.new(OBJ, "NODES")
        m.node_group = bpy.data.node_groups.new(OBJ, "GeometryNodeTree")
        m.node_group[TAG] = True
        _sockets(m.node_group)
        _bare(m.node_group)
    return ob


def ready(scene) -> bool:
    """Before a picture or a video, on the main thread: the pieces' nodes made for the grounds the terrain has now (about
    a second when they are new, else nothing). They stay until an undo or a save (``plain``)."""
    ob = find(scene) if scene is not None else None
    if ob is None or not ob.modifiers or ob.modifiers[0].node_group is None:
        return False
    from . import maker_terrain as MT
    coll, t = MT.collection(scene), MT.current(scene)
    tile = next((o for o in coll.objects if MT.is_tile(o) and len(o.data.materials) >= MT.MATS), None) if coll else None
    if t is None or tile is None:
        return False
    MT.swept_ways(scene, t)
    drawn = GL._slot_groups(t, T.SLOTS)
    slots = [(k, t.slots[k].kind, None if drawn[k][1] is not None else G.look(drawn[k][0])) for k in GL.used(t)]
    key = json.dumps([VERSION, GL.VERSION, G.VERSION, GP.VERSION, [(k, kind, drawn[k][0]) for k, kind, _l in slots]])
    m = ob.modifiers[0]
    ng = m.node_group
    _weather(scene, [k for _k, k, _l in slots])
    if ng.get(KEY) != key:
        m.node_group = None                                      # (a tree in use: the scene looked at again at every node)
        try:
            _build(ng, slots, list(tile.data.materials)[T.SLOTS:], coll)
            ng[KEY] = key
        finally:
            m.node_group = ng
    return True


def _weather(scene, kinds: list) -> None:
    """The grass and the stones get wet and snowy with the ground they stand on (``weather_look``)."""
    from . import weather_look as WL
    on = WL._active(scene)
    for mat in ([_tuft_material()] if any(G.group_of(k) == "grown" for k in kinds) else []) + (
            [_stone_material()] if {"gravel", "rock"} & set(kinds) else []):
        if on and not WL.is_wrapped(mat):
            WL.node_group(*WL.needed(scene))
            WL.wrap(mat)
        elif not on and WL.is_wrapped(mat):
            WL.unwrap(mat)


def sync_for_render(scene) -> None:
    """``ready`` that never stops a render. Whoever starts a render of a scene calls it first (as ``section``'s): the app's
    render buttons, the queue, the instructions."""
    try:
        ready(scene)
    except Exception as exc:  # noqa: BLE001
        print("Fresing Render: the ground's small pieces are left out of this render:", exc)


@bpy.app.handlers.persistent
def plain(*_args) -> None:
    """The nodes taken out again: before a save (they would be 1.5 MB of it), and before an undo – they name shapes made
    at the render, after the last undo step: undo would free those and keep the nodes (CLAUDE.md 8, task 0682)."""
    if bpy.app.is_job_running("RENDER"):
        return
    for ng in bpy.data.node_groups:
        if ng.get(TAG) and ng.library is None and ng.get(KEY):
            _bare(ng)


# Never in ``render_init``: objects made inside a render's own start are not known to it yet and stopped Blender 5.2.3
# (segfault). A render Blender starts itself shows the plain ground, as it did in the window all along (another thread).
_HANDLERS = (("save_pre", plain), ("undo_pre", plain), ("redo_pre", plain))


def register() -> None:
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            lst.append(fn)


def unregister() -> None:
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        while fn in lst:
            lst.remove(fn)
