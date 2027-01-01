"""Review stage. Run with bpy 5.2 from the project root, followed by any recipe keys."""

import math
import os
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, os.getcwd())
from fresing_render.blender import maker_world_parts as parts
from fresing_render.blender import world
from fresing_render.core import landmarks as lm

out = Path(os.getenv("OUT", Path(__file__).parent))
# Focal target at 200 m and surface detail, all on invented sites.
views = {
    "eiffel": ((0, 0, 96), (-53, -61, 8), 330),
    "khufu": ((0, 0, 53), (10, -112, 4), 265),
    "arc": ((0, 0, 24), (-8, -11, 7), 60),
    "brandenburg": ((0, 0, 11), (-8.7, -5, 6), 68),
    "pisa": ((1, 0, 27), (0, -7, 11), 58),
    "atomium": ((0, 0, 47), (0, -6, 9), 112),
    "colosseum": ((0, 0, 21), (-5, -63, 6), 206),
    "golden": ((-640, 0, 117), (-650, -12, 78), 2737),
    "tower": ((0, 0, 29), (-41, -13, 15), 300),
    "sydney": ((-215, 0, 67), (-205, -22, 56), 1149),
    "forth": ((0, 0, 57), (22, -12, 49), 2528),
    "erasmus": ((95, 0, 61), (45, -15, 17), 802),
}


def render(key, detail):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.world = bpy.data.worlds.new("Sky")
    s.world.use_nodes = True
    nt = s.world.node_tree
    target, close, size = views[key]
    bridge = bool(lm.CATALOGUE[key].deck)
    grey = detail == "grey"
    high = detail in ("thirty", "above")
    sign = -1 if key == "colosseum" and detail != "near" else 1
    sky = world._env_branch(
        nt, "OVERCAST" if grey else "SKY", "", 145 if sign > 0 else 35, 1, 18 if detail == "far" else 48, 0, scene=s
    )
    nt.links.new(sky, nt.nodes.get("World Output").inputs[0])
    s.view_settings.exposure = -1
    s.render.engine = "CYCLES"
    s.cycles.samples = int(os.getenv("SAMPLES", "4"))
    s.cycles.max_bounces = 3
    s.cycles.use_denoising = True
    s.render.resolution_x = int(os.getenv("WIDTH", "800"))
    s.render.resolution_y = int(s.render.resolution_x * 0.72)
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = "JPEG"
    s.render.image_settings.quality = 87
    bpy.ops.object.camera_add()
    s.camera = c = bpy.context.object
    c.data.clip_end = 20000
    dist = {"far": 2000, "normal": 200, "near": 10, "grey": 200, "thirty": 200, "above": 200}[detail]
    if detail == "near":
        target = close
    if detail == "far" and bridge:
        target = (0, 0, target[2])
    if detail == "far" and key == "eiffel":
        target = (0, 0, 159)
    side = 0.27 if detail != "near" else 0.45
    if key == "golden" and detail == "normal":
        side = -0.91
    if key == "colosseum" and detail != "near":
        side = -0.96
    if key == "khufu" and detail != "near":
        side = 0.58
    if detail == "far" and bridge:
        side = 0.08
    eye = 1.65 + (lm.CATALOGUE[key].deck[2] if bridge and detail == "near" else 0)
    if high:
        eye = 30 if detail == "thirty" else 175
    c.location = (target[0] + side * dist, target[1] - sign * dist * math.sqrt(1 - side**2), eye)
    c.rotation_euler = (Vector(target) - c.location).to_track_quat("-Z", "Y").to_euler()
    field = 17 if detail == "near" else size * 1.28
    if detail == "normal" or grey:
        field = min(field, 344) if key != "khufu" else 545
    if key in ("eiffel", "pisa", "atomium", "arc") and detail != "near":
        field *= 1.42
    if high:
        field = size * 1.35
    c.data.lens = 36 * dist / field
    bpy.ops.mesh.primitive_plane_add(size=28000)
    stage = bpy.context.object
    mat = parts.landmark_material("glass" if bridge else "ochre" if key == "khufu" else "ashlar").copy()
    if bridge:
        bs = mat.node_tree.nodes["Principled BSDF"]
        noise = mat.node_tree.nodes.new("ShaderNodeTexNoise")
        tex = mat.node_tree.nodes.new("ShaderNodeTexCoord")
        mat.node_tree.links.new(tex.outputs["Object"], noise.inputs[0])
        noise.inputs["Scale"].default_value = 0.88
        bump = mat.node_tree.nodes.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value = 0.18
        mat.node_tree.links.new(noise.outputs[0], bump.inputs["Height"])
        mat.node_tree.links.new(bump.outputs[0], bs.inputs["Normal"])
    stage.data.materials.append(mat)
    model = lm.build(key, "normal" if grey or high else detail, opening=55 if grey else 0)
    list(parts.draw_landmark(s.collection, key, model))
    s.render.filepath = str(out / f"{key}-{detail}.jpg")
    start = time.monotonic()
    bpy.ops.render.render(write_still=True)
    print(key, detail, round(time.monotonic() - start, 2), flush=True)


if __name__ == "__main__":
    for d in os.getenv("DETAILS", "normal far near grey").split():
        for name in sys.argv[1:] or views:
            render(name, d)
