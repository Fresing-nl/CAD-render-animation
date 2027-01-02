"""Non-destructive edge for a made place. The source grids stay editable.

On a regular tile, only faces within one cell of the vertical cut need an
intersection. Pick the other faces by a vertical ray. Both queries use the
same prism so the view and render agree even at a re-entrant corner.
"""
from __future__ import annotations

import bpy
import numpy as np

from ..core import place_outline as outline

MOD = "FR place outline"
CUT = "FR place boundary"


def prism(shape, outside=False):
    """Both solids have the very same vertical quads along the join."""
    from manifold3d import triangulate
    rings = [outline.ring(shape)]
    if outside:
        rings = [np.array([(-20000,-20000),(20000,-20000),(20000,20000),(-20000,20000)]), rings[0][::-1]]
    points = np.vstack(rings)
    n = len(points)
    sides = []
    start = 0
    for ring in rings:
        for i in range(len(ring)):
            a, b = start+i, start+(i+1) % len(ring)
            sides.append((a,b,b+n,a+n))
        start += len(ring)
    lid = triangulate(rings) if outside else np.arange(n).reshape(1,-1)
    me = bpy.data.meshes.new(CUT)
    me.from_pydata([(x,y,z) for z in (-20000., 20000.) for x,y in points], [],
                   [*sides, *lid[:,::-1].tolist(), *(lid+n).tolist()])
    me.update()
    me.attributes.new("Boundary face", "BOOLEAN", "FACE").data.foreach_set("value", np.ones(len(me.polygons), bool))
    # Only the modifier owns it. Never appears in a scene, selection or export.
    return bpy.data.objects.new(CUT, me)


def group(cutter, cell, outside=None, refine=False, tight=False, planar=False):
    ng = bpy.data.node_groups.new(MOD, "GeometryNodeTree")
    ng.description = CUT
    new, link = ng.nodes.new, ng.links.new
    for direction in ("INPUT", "OUTPUT"):
        ng.interface.new_socket(name="Geometry", in_out=direction, socket_type="NodeSocketGeometry")
    source = new("NodeGroupInput").outputs[0]
    target = new("NodeGroupOutput").inputs[0]
    info = new("GeometryNodeObjectInfo")
    info.transform_space = "RELATIVE"
    info.inputs["Object"].default_value = cutter
    tool = info.outputs["Geometry"]
    if cell:
        near = new("GeometryNodeProximity")
        near.target_element = "EDGES"
        flat = new("GeometryNodeTransform")
        flat.inputs["Scale"].default_value = (1,1,0)
        link(tool, flat.inputs[0])
        link(flat.outputs[0], near.inputs[0])
        xy = new("ShaderNodeVectorMath")
        xy.operation = "MULTIPLY"
        xy.inputs[1].default_value = (1,1,0)
        link(new("GeometryNodeInputPosition").outputs[0], xy.inputs[0])
        link(xy.outputs[0], near.inputs["Sample Position"])
        border = new("ShaderNodeMath")
        border.operation = "LESS_THAN"
        link(near.outputs["Distance"], border.inputs[0])
        border.inputs[1].default_value = cell
        if tight:
            # Painted faces can already be split four ways on each axis.
            # One of those smaller squares still fits within its own
            # side length of the face centre, even on a slope.
            side = new("ShaderNodeMath")
            side.operation = "SQRT"
            link(new("GeometryNodeInputMeshFaceArea").outputs[0], side.inputs[0])
            limit = new("ShaderNodeMath")
            limit.operation = "MINIMUM"
            limit.inputs[1].default_value = cell
            link(side.outputs[0], limit.inputs[0])
            link(limit.outputs[0], border.inputs[1])
        split = new("GeometryNodeSeparateGeometry")
        split.domain = "FACE"
        link(source, split.inputs[0])
        link(border.outputs[0], split.inputs[1])
        source = split.outputs["Selection"]
        # The second grid is useful only at the join on warped cells.
        # With a clean cut, leave the original faces alone.
        if refine:
            sub = new("GeometryNodeSubdivideMesh")
            sub.inputs["Level"].default_value = 1
            link(source, sub.inputs[0])
            source = sub.outputs[0]
        if planar:
            # Intersect in plan. Differently warped quads can lose a nearly
            # straight corner on just one side of the join. Carry the height
            # with the other interpolated point data through the operation.
            z = new("ShaderNodeSeparateXYZ")
            link(new("GeometryNodeInputPosition").outputs[0], z.inputs[0])
            save = new("GeometryNodeCaptureAttribute")
            save.domain = "POINT"
            save.capture_items.new("FLOAT", "Height")
            link(source, save.inputs["Geometry"])
            link(z.outputs["Z"], save.inputs["Height"])
            sheet = new("GeometryNodeTransform")
            sheet.inputs["Scale"].default_value = (1,1,0)
            link(save.outputs["Geometry"], sheet.inputs[0])
            source = sheet.outputs[0]
        ray = new("GeometryNodeRaycast")
        link(tool, ray.inputs[0])
        ray.inputs["Ray Direction"].default_value = (0,0,1)
        ray.inputs["Ray Length"].default_value = 50000.
        inside = new("GeometryNodeSeparateGeometry")
        inside.domain = "FACE"
        link(split.outputs["Inverted"], inside.inputs[0])
        link(ray.outputs["Is Hit"], inside.inputs[1])
        join = new("GeometryNodeJoinGeometry")
        link(inside.outputs["Inverted" if outside else "Selection"], join.inputs[0])
        link(join.outputs[0], target)
        target = join.inputs[0]
    cut = new("GeometryNodeMeshBoolean")
    cut.operation = "INTERSECT"
    cut.solver = "EXACT"
    link(source, cut.inputs[1])
    if outside:
        inv = new("GeometryNodeObjectInfo")
        inv.transform_space = "RELATIVE"
        inv.inputs["Object"].default_value = outside
        tool = inv.outputs["Geometry"]
    link(tool, cut.inputs[1])
    # Open sheets don't enclose a volume. Never let a side or lid of
    # the cutting tool become part of the place.
    attr = new("GeometryNodeInputNamedAttribute")
    attr.data_type = "BOOLEAN"
    attr.inputs["Name"].default_value = "Boundary face"
    remove = new("GeometryNodeDeleteGeometry")
    remove.domain = "FACE"
    link(cut.outputs["Mesh"], remove.inputs[0])
    link(attr.outputs[0], remove.inputs["Selection"])
    if cell:
        tri = new("GeometryNodeTriangulate")
        link(remove.outputs[0], tri.inputs[0])
        keep = new("GeometryNodeSeparateGeometry")
        keep.domain = "FACE"
        link(tri.outputs[0], keep.inputs[0])
        link(ray.outputs["Is Hit"], keep.inputs[1])
        if not planar:
            link(keep.outputs["Inverted" if outside else "Selection"], target)
        else:
            back = new("ShaderNodeCombineXYZ")
            sample = new("GeometryNodeSampleNearestSurface")
            sample.data_type = "FLOAT"
            link(sheet.outputs[0], sample.inputs["Mesh"])
            link(save.outputs["Height"], sample.inputs["Value"])
            link(sample.outputs["Value"], back.inputs["Z"])
            restore = new("GeometryNodeSetPosition")
            link(keep.outputs["Inverted" if outside else "Selection"], restore.inputs["Geometry"])
            link(back.outputs[0], restore.inputs["Offset"])
            link(restore.outputs[0], target)
    else:
        link(remove.outputs[0], target)
    return ng


def _attach(ob, ng):
    m = ob.modifiers.new(MOD, "NODES")
    m.node_group = ng
    m.show_expanded = False


def _box(region, low, high):
    """-1 outside, 0 straddling, 1 wholly inside. Pad vertical faces too."""
    from manifold3d import CrossSection
    rect = CrossSection.square(tuple(high - low + .002)).translate(tuple(low - .001))
    if (rect ^ region).is_empty():
        return -1
    return 1 if (rect - region).is_empty() else 0


def install(tmp, t, details):
    """Cut after the road openings, leaving houses and point instancers intact."""
    from manifold3d import CrossSection
    from . import maker_extras, maker_roads, maker_terrain, maker_water, maker_world_parts
    region = CrossSection([outline.ring(t.outline)])
    groups = {}
    cutter = prism(t.outline)
    def give(ob, grid=False):
        if not len(ob.data.vertices):
            return
        if grid:
            a,b,c,d = t.win_rect(t.tile_window(*ob[maker_terrain.TAG]))
            side = _box(region, np.array([a,b]), np.array([c,d]))
        elif ob.parent or ob.rotation_euler[:] != (0.,0.,0.):
            side = 0
        else:
            co = np.empty((len(ob.data.vertices),3), np.float32)
            ob.data.vertices.foreach_get("co", co.ravel())
            xy = co[:,:2] * ob.scale[:2] + ob.location[:2]
            side = _box(region, xy.min(0), xy.max(0))
        if side > 0:
            return
        key = "outside" if side < 0 else "tile" if grid else "piece"
        if key not in groups:
            if side < 0:
                ng = bpy.data.node_groups.new(MOD + " empty", "GeometryNodeTree")
                ng.description = CUT
                ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
                ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
                ng.nodes.new("NodeGroupOutput")
                groups[key] = ng
            else:
                groups[key] = group(cutter, t.step if grid else None, tight=grid)
        _attach(ob, groups[key])

    for ob in maker_terrain.tiles(tmp):
        give(ob, True)
    for ob in [*maker_roads.ribbons(tmp), *maker_extras.objects(tmp), *maker_water.objects(tmp).values()]:
        give(ob)
    if details:
        for key, ob in maker_world_parts._objects(tmp).items():
            if ob.type == "MESH" and key not in details.houses and len(ob.data.polygons):
                give(ob)


def sea(scene, cutter=None):
    """The background sea can be rebuilt separately after Make."""
    from . import maker_terrain as mt, place_far, surroundings
    if not scene.fresing.background == "SEA" or not mt.collection(scene):
        return
    if cutter is None:
        cutter = tool(scene)
    if cutter is None:
        return
    far = place_far.stands(scene)
    for ob in surroundings._objects(scene):
        if ob.type != "MESH" or ob.get(surroundings.TAG) not in ("sea", "seabed", "soil"):
            continue
        mod = ob.modifiers.get(MOD)
        if far and mod:
            ob.modifiers.remove(mod)
        elif not far and not mod:
            _attach(ob, group(cutter, None))


def tool(scene):
    from . import maker_terrain
    for ob in maker_terrain.tiles(scene):
        if mod := ob.modifiers.get(MOD):
            for node in mod.node_group.nodes:
                if node.type == "OBJECT_INFO":
                    return node.inputs["Object"].default_value


def clean():
    """Only our unused groups and the tools they owned, also after Cancel."""
    for ng in list(bpy.data.node_groups):
        if not ng.users and ng.name.startswith(MOD) and not ng.library and ng.description == CUT:
            bpy.data.node_groups.remove(ng)
    for ob in list(bpy.data.objects):
        if not ob.users and ob.name.startswith(CUT) and not ob.library and ob.type == "MESH" and "Boundary face" in ob.data.attributes:
            me = ob.data
            bpy.data.objects.remove(ob)
            if me and not me.users:
                bpy.data.meshes.remove(me)


def detach_sea(scene):
    from . import surroundings
    for ob in surroundings._objects(scene):
        if mod := ob.modifiers.get(MOD):
            ob.modifiers.remove(mod)


def _background():
    """Ground pieces and grass read the whole terrain collection. Hide
    growth data on the distant copy without touching the shared mesh."""
    from . import ground_pieces
    ng = bpy.data.node_groups.new(MOD + " far", "GeometryNodeTree")
    ng.description = CUT
    for direction in ("INPUT", "OUTPUT"):
        ng.interface.new_socket(name="Geometry", in_out=direction, socket_type="NodeSocketGeometry")
    new, link = ng.nodes.new, ng.links.new
    remove = new("GeometryNodeRemoveAttribute")
    remove.inputs["Pattern Mode"].default_value = "Wildcard"
    remove.inputs["Name"].default_value = "fr_tc_*"
    link(new("NodeGroupInput").outputs[0], remove.inputs[0])
    fine = new("GeometryNodeStoreNamedAttribute")
    fine.data_type, fine.domain = "FLOAT", "FACE"
    fine.inputs["Name"].default_value = ground_pieces.FINE
    fine.inputs["Value"].default_value = 1.
    link(remove.outputs[0], fine.inputs[0])
    link(fine.outputs[0], new("NodeGroupOutput").inputs[0])
    return ng


def extend(scene, coll):
    """The far land starts at the cut. Use the other side of exactly the
    same surface up to the old square join. One set of heights, even after
    a brush stroke. Nothing here is a terrain tile for picks or physics."""
    from . import ground_view, maker_terrain, maker_water
    t = maker_terrain.current(scene)
    cutter = tool(scene)
    if cutter is None:
        return
    groups = {}
    outer = prism(t.outline, outside=True)
    # Keep one grid across the whole strip. Subdividing nearly collinear
    # bends can lose a sliver where two successive cuts meet in one face.
    p = outline.ring(t.outline)
    directions = p - np.roll(p, 1, axis=0)
    directions /= np.linalg.norm(directions, axis=1)[:,None]
    refine = np.min(np.linalg.norm(directions - np.roll(directions, 1, axis=0), axis=1)) >= .01
    for ob in [*maker_terrain.tiles(scene), *maker_water.objects(scene).values()]:
        mod = ob.modifiers.get(MOD)
        if not mod:
            continue
        copy = bpy.data.objects.new("FR far edge", ob.data)
        copy.matrix_basis = ob.matrix_basis.copy()
        copy.hide_select = True
        copy.visible_shadow = False
        coll.objects.link(copy)
        if view := ground_view.group_of([ob]):
            ground_view.give(copy, view)
        if any(node.type == "OBJECT_INFO" for node in mod.node_group.nodes):
            grid = maker_terrain.is_tile(ob)
            if grid not in groups:
                groups[grid] = group(cutter, t.step if grid else None, outside=outer, refine=refine, planar=not refine)
                if grid:
                    groups["near"] = group(cutter, t.step, refine=refine, planar=not refine)
            if grid:
                mod.node_group = groups["near"]
            _attach(copy, groups[grid])
        if maker_terrain.is_tile(ob):
            if "background" not in groups:
                groups["background"] = _background()
            _attach(copy, groups["background"])
    detach_sea(scene)
