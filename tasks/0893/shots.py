"""Pictures of truck bodies from any side (task 0893a; for the page, not part of the app). A shot = (name, {choices}, the angle in degrees round the truck: 0 = its
front, 90 = its right side, 180 = its rear, -90 = its left; options)."""
from __future__ import annotations

import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
BLUE, WHITE = "#1f4e79", "#e9e9e6"


def truck(design="truck_town", **choices):
    """A truck with these choices, one after the other in the order that lets each find its place."""
    from fresing_render.core import vehicles as V
    sp = V.new("truck", design=design, dirt=0.0, seed=3)
    order = ("body", "body_length", "body_height", "body_rear")
    sp = V.change(sp, **{n: choices[n] for n in order if n in choices})
    rest = {n: v for n, v in choices.items() if n not in order}
    return V.change(sp, **rest) if rest else sp


def shoot(shots, folder, width=960, samples=16, level="NEAR", shape=.625, say=print):
    """``options``: ``near`` = (x from the front of the body, height) looked at from close by, ``far`` = metres away, ``eye`` = the camera's height, ``colour``."""
    import bpy
    import vehicle_sheet as S
    from mathutils import Matrix, Vector
    from fresing_render.blender import vehicles as B
    from fresing_render.core import vehicles as V
    if any("lit" in q[3] for q in shots):                             # real lights need the app's scene settings
        import fresing_render
        if not hasattr(bpy.types.Scene, "fresing"):
            fresing_render.register()
    B.FOLDER[0] = ""
    scene = bpy.context.scene
    for o in list(scene.objects):
        bpy.data.objects.remove(o)
    os.makedirs(folder, exist_ok=True)
    cam, sun = S._stage(scene)
    r, c = scene.render, scene.cycles
    r.engine, c.samples, c.use_denoising = "CYCLES", samples, True
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, round(width * shape), 100
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 88
    half = S.SENSOR / S.LENS / 2
    for name, sp, turn, opt in shots:
        sp = V.change(sp, paint={"scheme": "one", "c1": opt.get("colour", WHITE)})
        size = V.design_of(sp).size(sp)
        mid = (size.front + size.rear) / 2
        ob = B.add(scene, sp, (-mid, 0, 0), lights="lit" in opt)
        if "lit" in opt:                                             # the function of a lamp that is on
            ob["fr_lamp_" + opt["lit"]] = 1.0
            ob.update_tag()
        B.set_level(ob, opt.get("level", level))
        a = math.radians(turn)
        if "near" in opt:
            from fresing_render.core.vehicles import truck_frame as F
            lay = F.FRAME.layout(sp)
            d, z, *side = opt["near"]
            aim = Vector((lay.body_front - d - mid, side[0] if side else -1.2 if math.sin(a) > 0.2 else 1.2 if math.sin(a) < -.2 else 0, z + lay.frame_z))
            away = opt.get("far", 4.0)
            at = aim + Vector((away * math.cos(a), -away * math.sin(a), opt.get("eye", 1.7) - aim.z))
        else:
            aim = Vector((0, 0, size.height * .46))
            across = size.length * abs(math.sin(a)) + size.width * abs(math.cos(a))
            deep = (size.length * abs(math.cos(a)) + size.width * abs(math.sin(a))) / 2
            away = max(across / 2, size.height / 2 / shape) * 1.06 / half + deep * .75
            at = Vector((away * math.cos(a), -away * math.sin(a), opt.get("eye", 1.65)))
        cam.matrix_world = Matrix.Translation(at) @ (at - aim).to_track_quat("Z", "Y").to_matrix().to_4x4()
        side = Vector((at.x, at.y, 0)).normalized()
        sun.matrix_world = (Matrix.Rotation(math.radians(38), 3, "Z") @ side + Vector((0, 0, .95))).to_track_quat("Z", "Y").to_matrix().to_4x4()
        r.filepath = os.path.join(folder, name + ".jpg")
        bpy.ops.render.render(write_still=True)
        B.remove(scene, ob)
        say(name)
