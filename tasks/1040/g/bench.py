"""PYTHONPATH=.:tests ~/venv/bin/python tasks/1040/g/bench.py OUTPUT [seed]
Use a disposable folder. Open the sheets and the JSON before looking at truth.json.
"""
import json
import math
from pathlib import Path
import random
import secrets
import sys
import time

import bpy
import addon_utils
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw

import fresing_render
from fresing_render.blender import ai_level, animation, cameras, review_ai
from fresing_render.core import helper_tools as H
from test_review_things import _make


def build(sc, n, rng):
    animation.clear_keys(sc)
    s = sc.fresing
    a = s.animations.add()
    s.animations_index = len(s.animations)-1
    a.name, a.fps, a.quality, a.tail = f"Lift {n}", "25", "final", 1
    a.fin_captions = True
    faults = rng.sample(["roll", "tiny", "crop", "empty", "wrong direction", "brief caption",
                         "cut early", "rush", "frozen", "upside down", "wrong number"], 8)
    faults.extend(["wall flash", "post through boom"] + [""]*4)
    rng.shuffle(faults)
    centre = Vector((4.5, 1.5, 3.3))
    truth = {}
    last = 0
    for i, fault in enumerate(faults):
        t = i*3
        if fault:
            truth[i+1] = fault
        c = cameras.add_camera(sc, name=f"View {n}.{i+1}", lens=45)
        d = 230 if fault == "tiny" else 7 if fault == "crop" else 19
        c.location = centre + Vector((rng.uniform(.15, .55), -.9, rng.uniform(.25, .48))).normalized()*d
        c.rotation_mode = "XYZ"
        c.rotation_euler = (centre-c.location).to_track_quat("-Z", "Y").to_euler()
        if fault in ("roll", "upside down"):
            c.matrix_world = (Matrix.Translation(c.location) @ c.rotation_euler.to_matrix().to_4x4()
                              @ Matrix.Rotation(math.radians(35 if fault == "roll" else 180), 4, "Z"))
        if fault == "empty":
            c.rotation_euler.rotate_axis("Y", 1.2)
        cut = a.blocks.add()
        cut.kind, cut.camera_mode, cut.camera = "CAMERA", "CUT", c
        cut.start_rule, cut.length_rule = "AT", "OWN"
        cut.name, cut.start = "", t - (1.5 if fault == "cut early" and i else 0)
        if not i and fault == "cut early":
            cut.start = 1.5
            truth[1] = "late cut"
        b = a.blocks.add()
        up = last < 10
        b.kind, b.joint, b.start_rule, b.length_rule = "JOINT", "Boom", "AT", "OWN"
        b.start, b.duration = t+.25, .16 if fault == "rush" else 2.4
        b.name = f"{i+1+(3 if fault == 'wrong number' else 0)}. " + ("Raise" if up != (fault == "wrong direction") else "Lower")
        if fault == "brief caption":
            b.name += " the boom with care and wait for the operator to give the signal before continuing"
        last = last if fault == "frozen" else 18 if up else 0
        b.to_angle = math.radians(last)
        if fault in ("wall flash", "post through boom"):
            bpy.ops.mesh.primitive_cube_add(size=1)
            wall = bpy.context.object
            wall.location = centre.lerp(c.location, .85) if fault == "wall flash" else Vector((4, 1.5, 4))
            wall.scale = (9, 9, 9) if fault == "wall flash" else (1, 2, 9)
            for k, hidden in ((0, True), (33, False), (35, True)):
                wall.hide_render = wall.hide_viewport = hidden
                for prop in ("hide_render", "hide_viewport"):
                    wall.keyframe_insert(data_path=prop, frame=1+t*25+k)
    bpy.context.view_layer.update()
    animation.bake(sc, a)
    return truth


def render(sc, a, frames):
    # Headless bpy has no Solid viewport. Render the same frame list through the built camera on CPU.
    sc.render.engine = "CYCLES"
    sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "CPU", 2, False
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 384, 216, 100
    sc.render.image_settings.file_format = "PNG"
    result = {}
    path = root/"sample.png"
    sc.render.filepath = str(path)
    for f in frames:
        sc.frame_set(f)
        bpy.ops.render.render(write_still=True)
        result[f] = path.read_bytes()
    return result


def sheet(folder, n, frames):
    im = Image.new("RGB", (4*270, ((len(frames)+3)//4)*176), "#162535")
    pen = ImageDraw.Draw(im)
    for i, f in enumerate(frames):
        x, y = i%4*270+5, i//4*176+3
        with Image.open(folder/f"frame_{f:04d}.png") as pic:
            im.paste(pic.resize((260, 146)), (x,y))
        pen.text((x+4, y+149), f"Lift {n}     {(f-1)/25:.2f} s      frame {f}", fill="white")
    im.save(root/f"lift{n}.jpg", quality=81)


if __name__ == "__main__":
    root = Path(sys.argv[1]).absolute()
    root.mkdir(exist_ok=True)
    seed = int(sys.argv[2]) if len(sys.argv)>2 else secrets.randbits(32)
    rng = random.Random(seed)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    review_ai.stills = render
    truth = {}
    for n in range(1, 6):
        sc = _make("crane", root)
        truth[n] = build(sc, n, rng)
        ai_level.write(H.PICTURES, False, "")
        bpy.ops.wm.save_as_mainfile(filepath=str(root/f"lift{n}.blend"))
        start = time.perf_counter()
        q = review_ai.prepare(sc, True)
        folder = review_ai.folder(sc, root)
        print("PACK", n, folder, len(q["pictures"]), sum(f.stat().st_size for f in folder.iterdir()),
              time.perf_counter()-start, flush=True)
        sheet(folder, n, q["data"]["frames"])
        (root/"truth.json").write_text(json.dumps(dict(seed=seed, truth=truth)))
    fresing_render.unregister()
