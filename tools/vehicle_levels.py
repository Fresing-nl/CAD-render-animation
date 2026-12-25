"""How a vehicle's levels look from where they are meant to be seen (task 0885a): the same vehicle at film-picture size (1920 pixels wide, 40° lens)
from 25 to 400 m, drawn at the level the table gives there, cut out round it. ``--root`` = another copy of the repository, to compare with.

    ~/venv/bin/python tools/vehicle_levels.py --out /tmp/new --kinds truck,semi_curtain,van
    ~/venv/bin/python tools/vehicle_levels.py --out /tmp/old --kinds truck --root /tmp/main --light-to 120 --distant-to 0
"""
from __future__ import annotations

import argparse
import math
import os
import sys

LENS = 18 / math.tan(math.radians(20))                                   # a picture 40° wide
WIDE, HIGH = 1920, 1080
DISTANCES = (25, 60, 70, 150, 250, 400)
TURN, EYE = 38, 1.65                                                      # degrees round from the front; metres up


def level_at(d: float, light_to: float, distant_to: float) -> str:
    return "NEAR" if d < 25 else "LIGHT" if d < light_to else "DISTANT" if d <= distant_to else "FAR"


def stage(scene, samples: int):
    """An open sky, the sun over one's shoulder, a grey road."""
    from vehicle_sheet import _stage
    cam, sun = _stage(scene)
    cam.data.lens, cam.data.sensor_width = LENS, 36.0
    r, c = scene.render, scene.cycles
    r.engine, c.samples, c.use_denoising = "CYCLES", samples, False
    r.resolution_x, r.resolution_y, r.resolution_percentage = WIDE, HIGH, 100
    r.image_settings.file_format = "PNG"
    r.use_border = r.use_crop_to_border = True
    return cam, sun


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--kinds", default="truck,semi_curtain,van")
    ap.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument("--cache", default="", help="a folder for the shapes; none = made anew")
    ap.add_argument("--light-to", type=float, default=70)
    ap.add_argument("--distant-to", type=float, default=250)
    ap.add_argument("--always", default="", help="one level for all, as NEAR")
    ap.add_argument("--from", dest="turns", default=str(TURN), help="degrees round from the front, as 38,90")
    ap.add_argument("--distances", default=",".join(map(str, DISTANCES)))
    ap.add_argument("--samples", type=int, default=96)
    a = ap.parse_args(argv)
    sys.path[:0] = [a.root, os.path.dirname(os.path.abspath(__file__))]
    import bpy
    from mathutils import Matrix, Vector
    from fresing_render.blender import vehicles as B
    from fresing_render.core import vehicles as V
    B.FOLDER[0] = a.cache
    os.makedirs(a.out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)                      # (else Blender's own cube stands under every vehicle)
    scene = bpy.context.scene
    cam, sun = stage(scene, a.samples)
    for kind in a.kinds.split(","):
        sp = V.new(kind, dirt=0.0, seed=1)
        d = V.design_of(sp)
        if not d.frame:
            sp = V.change(sp, paint={"scheme": "one", "c1": d.colour})
        size = d.size(sp)
        ob = B.add(scene, sp, (-(size.front + size.rear) / 2, 0, 0), lights=False)
        for turn in map(float, a.turns.split(",")):
            t = math.radians(turn)
            half = (size.length * abs(math.sin(t)) + size.width * abs(math.cos(t))) / 2
            side = Vector((math.cos(t), -math.sin(t), 0))
            sun.matrix_world = (Matrix.Rotation(math.radians(38), 3, "Z") @ side + Vector((0, 0, .95))).to_track_quat("Z", "Y").to_matrix().to_4x4()
            for away in map(float, a.distances.split(",")):
                level = a.always or level_at(away, a.light_to, a.distant_to)
                B.set_level(ob, level)
                at, aim = side * away + Vector((0, 0, EYE)), Vector((0, 0, size.height * .5))
                cam.matrix_world = Matrix.Translation(at) @ (at - aim).to_track_quat("Z", "Y").to_matrix().to_4x4()
                px = WIDE / (2 * away * math.tan(math.radians(20)))                         # pixels a metre
                w, h = 1.12 * 2 * half * px * away / max(away - half, 1), 1.35 * size.height * px * away / max(away - half, 1)
                r = scene.render
                r.border_min_x, r.border_max_x = max(0, .5 - w / WIDE / 2), min(1, .5 + w / WIDE / 2)
                r.border_min_y, r.border_max_y = max(0, .5 - h / HIGH / 2), min(1, .5 + h / HIGH / 2)
                r.filepath = os.path.join(a.out, f"{kind}_{turn:.0f}_{away:03.0f}_{level.lower()}.png")
                bpy.ops.render.render(write_still=True)
        B.remove(scene, ob)
        print(kind, d.id, flush=True)


if __name__ == "__main__":
    main()
