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
                sea.ropes.extend(tuple(m @ v.co) for v in mesh.vertices[:1100:192])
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
