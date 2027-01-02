"""Render 1037m on the public test model, with the installed bpy module.
From the repository root: python tools/jets_clip.py OUTPUT wall 15 90 140
or omit frame numbers to render the shot. Use jet, bar, calm, wind, foot or lip for the other shots.
After rendering all seven shots in a fresh directory, run python tools/jets_clip.py OUTPUT encode jets.mp4.
"""
from pathlib import Path
import math
import subprocess
import sys
import time

import bpy
import addon_utils
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import fresing_render  # noqa: E402
from fresing_render.blender import animation, jets, jets_example as X, workspaces  # noqa: E402

# Eye, target, lens (mm), first and last frame, inclusive at 25 frames/s.
SHOTS = {
    "wall": ((-1.2, 20, 5.3), (5.4, 3.2, 1.84), 37, 9, 225),
    "foot": ((3.9, 3.4, 2.1), (9.04, 6.4, 1.03), 44, 70, 190),
    "lip": ((-.3, -1.65, 4.28), (-.18, .56, 3.42), 49, 96, 196),
    "jet": ((24, -48, 5.5), (24, 0, 2.5), 30, 86, 196),
    "bar": ((-9.7, -3.4, 2.0), (-5.74, 0, .53), 42, 36, 110),
    "calm": ((-.8, -14.1, 2.1), (8.5, -8.7, 1.56), 34, 1, 125),
    "wind": ((-.8, -14.1, 2.1), (8.5, -8.7, 1.56), 34, 1, 125),
}


def slab(location, scale, colour, rough=.72):
    bpy.ops.mesh.primitive_cube_add(size=2, location=location)
    ob = bpy.context.object
    ob.scale = scale
    mat = bpy.data.materials.new("Yard")
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*colour, 1)
    bsdf.inputs["Roughness"].default_value = rough
    ob.data.materials.append(mat)
    return mat


def stage(scene, shot):
    # Scenery goes in after Build so the floor is the app's normal ground at z=0.
    for o in scene.objects:
        if o.type == "LIGHT":
            o.hide_render = True
    from fresing_render.blender import world
    if world.FLOOR_NAME in scene.objects:
        scene.objects[world.FLOOR_NAME].hide_render = True
    sky = bpy.data.worlds.new("Day")
    scene.world = sky
    bg = sky.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (.58, .72, .94, 1)
    bg.inputs[1].default_value = .7
    bpy.ops.object.light_add(type="SUN", location=(0, 0, 15))
    sun = bpy.context.object
    sun.rotation_euler = Vector((.45, -.7, -1)).to_track_quat("-Z", "Y").to_euler()
    sun.data.energy, sun.data.angle = 4., math.radians(4)
    sun.data.color = (1, .91, .78)
    mat = slab((0, 0, -.09), (180, 180, .085), (.17, .18, .19))
    nt = mat.node_tree
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 22.
    nt.links.new(geo.outputs["Position"], noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (.055, .061, .07, 1)
    ramp.color_ramp.elements[1].color = (.24, .26, .28, 1)
    nt.links.new(noise.outputs["Fac"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])
    if shot in ("calm", "wind"):
        bpy.ops.object.light_add(type="AREA", location=(4, -11, 3.6))
        light = bpy.context.object
        light.rotation_euler = Vector((2, 2, -2.4)).to_track_quat("-Z", "Y").to_euler()
        light.data.energy, light.data.size = 180., 2.
        slab((19, -6, 6), (.1, 12, 6), (.018, .029, .042))
        slab((17, -2.35, 6), (30, .1, 6), (.018, .029, .042))
        for x in range(3, 24, 2):
            slab((x, -2.46, 5), (.022, .02, 5), (.052, .07, .08))
    else:
        slab((17, 40, 6), (120, 1, 6), (.062, .087, .108))
        for x in range(-32, 99, 6):
            slab((x, 38.94, 6), (.06, .06, 6), (.075, .10, .12))
    if shot == "wall":
        slab((17, -31, 6), (120, 1, 6), (.062, .087, .108))
    if shot == "jet":
        for x in range(0, 51, 5):
            slab((x - .66, 0, .008), (.07, 2, .008), (.9, .76, .35))
    r, c = scene.render, scene.cycles
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 768, 432, 100
    r.use_persistent_data, r.use_compositing = True, False
    r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGB"
    r.film_transparent = False
    c.samples, c.use_denoising, c.max_bounces = 2, True, 1
    c.transparent_max_bounces, c.diffuse_bounces, c.glossy_bounces = 18, 0, 1
    c.denoising_prefilter = "FAST"
    c.denoising_quality = "FAST"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -.35


def render(folder, shot, frames):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    scene = bpy.context.scene
    workspaces.switch(scene, "All functions")
    assert bpy.ops.fresing.import_step(filepath=str(ROOT / "tests/data/test_jets.step"), quality="draft") == {"FINISHED"}
    workspaces.switch(scene, "All functions")
    a, key = X.review(scene, shot)
    result = animation.bake(scene, a)
    assert not result["warnings"], result["warnings"]
    run = jets.runs(scene)[key]
    print(shot, run.spec, run.way.wind, run.way.p[90], run.way.R[90, :, 2], run.hits.at[30, 0], flush=True)
    eye, at, lens, first, last = SHOTS[shot]
    if shot in ("calm", "wind"):
        assert run.spec.kind == "MIST" and abs(run.way.wind[1] - (2.4 if shot == "wind" else 0)) < .01
        # Use the same lighting for both takes. The wind has already been
        # read into the film and is independent of the lights.
        scene.fresing.weather.enabled = False
        scene.fresing.background = "COLOR"
    stage(scene, shot)
    cam = X.camera(scene, shot, eye, at, lens)
    folder.mkdir(parents=True, exist_ok=True)
    for f in frames or range(first, last + 1):
        output = folder / f"{shot}{f:03}.png"
        if output.exists():
            continue
        start = time.perf_counter()
        scene.frame_set(f)
        scene.camera = cam
        if shot == "bar":
            cam.location.x = eye[0] + run.way.p[f - 1, 0] - run.way.p[0, 0]
        scene.render.filepath = str(output)
        bpy.ops.render.render(write_still=True)
        print("Frame", f, round(time.perf_counter() - start, 3), flush=True)
    fresing_render.unregister()



# Shot name, measurements and the changes of state in the original frame numbers.
LABELS = {
    "wall": ("Fire monitor", "3 000 L/min   ·   8 bar",
             [(9, "Dry"), (16, "Starting"), (60, "Sweep"), (88, "Hold"), (126, "Shut off"), (176, "Draining")]),
    "foot": ("Wall and puddle", "Same hit   /   close view", [(70, "Sweep"), (88, "Hold"), (126, "Shut off")]),
    "lip": ("Last water at the nozzle", "Same hit   /   close view", [(96, "Hold"), (126, "Shut off")]),
    "jet": ("Side view", "6° lift   ·   3 000 L/min   ·   8 bar   ·   40.5 mm effective opening",
            [(86, "Steady"), (126, "Turning")]),
    "bar": ("Rear bar", "2.4 m   ·   12 outlets   ·   900 L/min   ·   2 bar", [(36, "Moving")]),
    "calm": ("Mist    /    still air", "120 L/min   ·   8 bar", [(1, "Start"), (61, "Shut off")]),
    "wind": ("Mist    /    ← 2.4 m/s", "120 L/min   ·   8 bar", [(1, "Start"), (61, "Shut off")]),
}


def encode(folder, target, shots=SHOTS):
    """Add a caption above the picture. FFmpeg with drawtext, DejaVu Sans and libx264."""
    filters = ["pad=768:492:0:60:color=0x102032"]
    paths = []

    def caption(text, x, y, size, start, end, colour="white", bold=False):
        font = "DejaVu Sans" + (r"\:style=Bold" if bold else "")
        filters.append(f"drawtext=font='{font}':text='{text}':fontsize={size}:fontcolor={colour}:"
                       f"x={x}:y={y}:enable='between(n,{start},{end})'")

    for number, name in enumerate(shots, 1):
        first, last = SHOTS[name][-2:]
        start = len(paths)
        paths.extend(folder / f"{name}{i:03}.png" for i in range(first, last + 1))
        title, spec, states = LABELS[name]
        end = len(paths) - 1
        caption(f"{number:02}", 15, 17, 26, start, end, "0x67dfd1", True)
        caption(title, 66, 7, 20, start, end, bold=True)
        caption(spec, 66, 34, 15, start, end, "0xc0cddb")
        if name == "jet":
            caption("Marks every 5 m", "w-tw-17", 34, 15, start, end, "0xc0cddb")
        for (frame, state), (next_frame, _) in zip(states, states[1:] + [(last + 1, "")]):
            caption(state, "w-tw-17", 8, 19, start + frame - first, start + next_frame - first - 1, "0x67dfd1", True)
    for path in paths:
        if not path.is_file():
            raise FileNotFoundError(path)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-vcodec", "png", "-framerate", "25", "-i", "-",
           "-vf", ",".join(filters), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "fast", "-crf", "16",
           "-movflags", "+faststart", str(target)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for path in paths:
            proc.stdin.write(path.read_bytes())
    if proc.returncode:
        raise subprocess.CalledProcessError(proc.returncode, cmd)


if __name__ == "__main__":
    folder = Path(sys.argv[1]).resolve()
    if sys.argv[2] == "encode":
        encode(folder, Path(sys.argv[3]))
    else:
        render(folder, sys.argv[2], list(map(int, sys.argv[3:])))
