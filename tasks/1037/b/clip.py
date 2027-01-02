"""Render both halves with the same saved public scene. See REF.md for the two revisions."""
import subprocess
import sys
from pathlib import Path

import bpy
import numpy as np
import measure
from measure import scenes

CLOSE = ((11.0, 34.0, -0.75), (5.0, 28.25, -2.80), 45.0)


def render(folder, side, begin, end, step):
    scenes.fresing_render.register()
    bpy.ops.wm.open_mainfile(filepath=str(folder / "before.blend"))
    scene = bpy.context.scene
    if side != "left":
        measure.E.sync(scene)
        sea = next(o for o in scene.objects if o.get(measure.SU.TAG) == "sea")
        hull = scenes._hull_box(scene)
        x, y = measure.probes(hull, sea.matrix_world.translation.z)
        readings = []
    r = scene.render
    r.use_persistent_data = True
    r.resolution_x, r.resolution_y = 480, 270
    scene.cycles.samples = 2
    scene.cycles.max_bounces = 3
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 2
    r.image_settings.quality = 96
    (folder / side).mkdir(exist_ok=True)
    for f in range(begin, end + 1, step):
        if f == begin or f - step <= 150 < f:
            scenes._camera(scene, *(measure.WIDE if f <= 150 else CLOSE))
        if side != "left":
            for k in range(1 if f == begin else f - step + 1, f + 1):
                scene.frame_set(k)
                h = measure.sample(sea, x, y)
                p = measure.readback(scene, hull, x, y)
                readings.append(np.column_stack([h, p]))
            np.save(folder / "contact.npy", readings)
        else:
            scene.frame_set(f)
        r.filepath = str(folder / side / f"{f:04d}.jpg")
        bpy.ops.render.render(write_still=True)


def join(folder):
    expected = [f"{i:04d}.jpg" for i in range(1, 300, 2)]
    cmd = ["ffmpeg", "-loglevel", "error", "-n"]
    for side in ("left", "right"):
        assert sorted(p.name for p in (folder / side).glob("*.jpg")) == expected
        cmd.extend(["-framerate", "25/2", "-pattern_type", "glob", "-i", str(folder / side / "*.jpg")])
    font = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    filters = ["[0:v][1:v]hstack=inputs=2", "scale=in_range=full:out_range=tv", "format=yuv420p",
               "pad=960:310:0:40:color=0x10212e",
               "drawbox=x=479:y=0:w=2:h=ih:color=0x10212e:t=fill"]
    for x, label in ((16, "Before"), (496, "Now")):
        filters.append(f"drawtext=fontfile={font}:text={label}:x={x}:y=10:fontsize=20:fontcolor=white")
    subprocess.run(cmd + ["-filter_complex", ",".join(filters + ["setsar=1"]), "-c:v", "libx264",
                          "-pix_fmt", "yuv420p", "-color_range", "tv", "-crf", "16", "-movflags", "+faststart",
                          str(folder / "clip.mp4")], check=True)


if __name__ == "__main__":
    folder = Path(sys.argv[1]).resolve()
    if sys.argv[2] == "join":
        join(folder)
    else:
        render(folder, sys.argv[2], *map(int, sys.argv[3:]))
