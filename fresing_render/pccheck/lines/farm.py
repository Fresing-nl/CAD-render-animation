"""Exercise the same fenced field as the farm tour."""
from ..checks import CRANE_A, _check, line


@line("scene.pasture", "Farm animals in a meadow", "next", order=1124,
      what="Add animals behind the crane and check that removing them leaves its parts alone")
def scene_pasture(ctx):
    import bpy
    from ...blender import build
    from ...blender.tour_sets.farm import meadow
    scene = ctx.fresh(CRANE_A)
    parts = len(list(build.iter_parts(scene)))
    meadow(scene)
    bpy.ops.fresing.life()
    _check("cow" in scene.fresing.life_kinds.split(), "The meadow has no cows")
    scene.frame_set(38)
    _check(len(list(build.iter_parts(scene))) == parts, "An animal became a part")
    bpy.ops.fresing.life(remove=True)
    _check(not any(o.get("fr_life") for o in scene.objects), "The herd stayed in the scene")
    return "Cows added and removed"
