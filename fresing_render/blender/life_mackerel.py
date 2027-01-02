"""One reading of the drawn sea for all the underwater kinds. No playback handler."""
import bpy
import numpy as np

from ..core.life_marine import Habitat


def prepare(scene, world):
    from mathutils.bvhtree import BVHTree
    from . import floaters, surroundings as env
    from ..core.ocean_floor import LEFT

    s = scene.fresing
    if not world.sea or s.background != "SEA":
        return
    objects = {o.get(env.TAG): o for o in scene.objects if o.get(env.TAG) in ("seabed", "sea", "stones")}
    if "sea" not in objects or "seabed" not in objects or s.sea_depth < .65:
        return
    bed = objects["seabed"]
    if bed.constraints:
        slide = []
        for f in range(scene.frame_start, scene.frame_end+1):
            scene.frame_set(f)
            slide.append(tuple(bed.matrix_world.translation))
        slide = np.asarray(slide)-slide[0]
    else:
        slide = None
    scene.frame_set(scene.frame_start)
    x0, y0, level = objects["sea"].matrix_world.translation
    sea = Habitat(level, level-s.sea_depth, slide=slide, sand=not s.sea_floor or s.sea_floor_kind != "ROCK")
    drawn = floaters._drawn(scene)
    start = floaters.seconds(scene, scene.frame_start)
    sea.flow = lambda x, y, depth, t: drawn.velocity(x-x0, y-y0, t+start, -depth)
    dg = bpy.context.evaluated_depsgraph_get()
    tree = BVHTree.FromObject(bed, dg)
    inv = bed.matrix_world.inverted_safe()
    mat = bed.matrix_world.copy()

    def ground(x, y):
        from mathutils import Vector
        hit = tree.ray_cast(inv @ Vector((x, y, level)), inv.to_3x3() @ Vector((0, 0, -1)))[0]
        return (mat @ hit).z if hit is not None else sea.bed

    sea.ground = ground
    if "stones" in objects:
        rope = "left/" + str(list(LEFT).index("rope"))
        for ins in dg.object_instances:
            if not ins.is_instance or ins.parent is None or ins.parent.original != objects["stones"]:
                continue
            mesh = ins.object.data
            key = mesh.get("fr_floor_shape", "") if mesh else ""
            m = ins.matrix_world
            if key.startswith(("rock/", "view rock/")):
                sea.rocks.append((*m.translation, max(m.to_scale())*.6))
            if key == rope:
                for j in range(0, min(len(mesh.vertices), 1100), 192):
                    sea.ropes.append(tuple(m @ mesh.vertices[j].co))
    world.extra["mackerel"] = sea


def finish(mat, key):
    """The 0841 water volume itself tints the light. Leave silver flanks free to reflect it."""
    mat.name = "Life " + key
    b = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs["Sheen Weight"].default_value = 0.
    if key in ("sprat", "mackerel", "pouting", "cod", "wrasse"):
        b.inputs["Metallic"].default_value = .53 if key in ("sprat", "mackerel") else .23
        b.inputs["Roughness"].default_value = .285
    elif key in ("sand", "jellyfish", "plaice"):
        a = next(n for n in mat.node_tree.nodes if n.type == 'ATTRIBUTE')
        mat.node_tree.links.new(a.outputs["Alpha"], b.inputs["Alpha"])
        b.inputs["Roughness"].default_value = .36


def _plants():
    """Only the reusable source meshes made by 0805, including fine growth on old gear."""
    from . import ocean_floor
    from ..core.ocean_floor import PLANTS
    top = bpy.data.collections.get(ocean_floor.SHAPES)
    if top and not top.library:
        for col in top.children:
            for ob in col.objects:
                if ob.data and ob.data.get("fr_floor_shape", "").split("/")[0] in PLANTS:
                    yield ob


def unbend(scene):
    """Drop the modifiers before Life releases this scene's velocity table."""
    tables = {o for o in scene.collection.objects if o.get("fr_life_swell")}
    if not tables:
        return
    for ob in _plants():
        for mod in list(ob.modifiers):
            if mod.type != "NODES" or not mod.node_group:
                continue
            ng = mod.node_group
            if ng.get("fr_life_swell") in tables:
                ob.modifiers.remove(mod)
                if not ng.users:
                    bpy.data.node_groups.remove(ng)


def bend(scene, world):
    """Sample swell beside the subject once per frame. Share one deformation across the bed's instances."""
    from . import ocean_floor
    from ..core.life_marine import focus
    sea = world.extra.get("mackerel")
    if sea is None or sea.flow is None or not scene.fresing.sea_floor:
        return False
    plants = list(_plants())
    if not plants:
        return False
    (x, y, _), _, _ = focus(world)
    u, v, _ = sea.flow(x, y, sea.level-sea.bed, world.t)
    if not np.any(u) and not np.any(v):
        return False
    # Size and location of every instance stay with the floor. No need to realise the plants.
    speed = np.hypot(u, v)
    strength = .29*np.tanh(2.6*speed)/np.maximum(speed, 1.e-9)
    mesh = bpy.data.meshes.new("Life bed flow")
    mesh.from_pydata(np.c_[u*strength, v*strength, -.5*(speed*strength)**2].tolist(), [], [])
    table = bpy.data.objects.new(mesh.name, mesh)
    table["fr_life"] = "table"
    table["fr_life_swell"] = True
    table.hide_render = table.hide_viewport = True
    scene.collection.objects.link(table)
    ng = bpy.data.node_groups.new("Life bed flow", "GeometryNodeTree")
    ng["fr_life_swell"] = table
    for direction in ("INPUT", "OUTPUT"):
        ng.interface.new_socket("Geometry", in_out=direction, socket_type="NodeSocketGeometry")
    b = ocean_floor._nb(ng)
    source = b.new("GeometryNodeObjectInfo")
    source.inputs["Object"].default_value = table
    sample = b.new("GeometryNodeSampleIndex", data_type="FLOAT_VECTOR")
    sample.clamp = True
    time = b.new("GeometryNodeInputSceneTime").outputs["Frame"]
    position = b.new("GeometryNodeInputPosition").outputs[0]
    b.put(sample.inputs["Geometry"], source.outputs["Geometry"])
    b.put(sample.inputs["Value"], position)
    b.put(sample.inputs["Index"], b.math("SUBTRACT", time, scene.frame_start))
    # The source shapes are unit height. Pin the holdfast and bend the tips most.
    z = b.clamp(b.sep(position)["Z"])
    deform = b.new("GeometryNodeSetPosition")
    b.put(deform.inputs[0], b.new("NodeGroupInput").outputs[0])
    b.put(deform.inputs["Offset"], b.vec("SCALE", sample.outputs["Value"], scale=b.mul(z, z)))
    b.put(b.new("NodeGroupOutput").inputs[0], deform.outputs[0])
    for ob in plants:
        ob.modifiers.new("Life bed flow", "NODES").node_group = ng
    return True
