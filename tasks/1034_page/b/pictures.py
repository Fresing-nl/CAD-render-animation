"""Companion views. Use exactly the camera coordinates of the outline checks."""

import json
import sys

from PIL import Image

from make import V, Z, block, bpy
from studio import HERE, OUT, build, studio, views


def matches():
    for name, rows in json.loads((HERE / "traces.json").read_text()).items():
        if sys.argv[1:] and name not in sys.argv[1:]:
            continue
        build(name)
        span = views[name][0][2]
        sc = studio(span)
        block("Ground", (0, 0, -10), (span * 20, span * 20, 20), "floor")
        cam = sc.camera
        cam.data.type = "ORTHO"
        cam.data.sensor_fit = "HORIZONTAL"
        sc.cycles.samples = 3
        for i, (eye, target, centre, scale, points) in enumerate(rows, 1):
            w, h = Image.open(HERE / f"{name}{i}.jpg").size
            sc.render.resolution_x = w
            sc.render.resolution_y = h
            d = V(eye).normalized()
            right = Z.cross(d).normalized()
            up = d.cross(right)
            cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
            cam.data.ortho_scale = w / scale
            cam.location = (
                V(target)
                + d * span * 2
                + (w / 2 - centre[0]) / scale * right
                + (centre[1] - h / 2) / scale * up
            )
            sc.render.filepath = str(OUT / f"{name}-match{i}.jpg")
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    matches()
