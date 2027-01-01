"""Task 0860d, round 2: a generated workshop from a place inside it, as a render shows it – task 0918's switch
(``blender/close_up.still``) picks what comes close. ``--today``: without it.

    ~/venv/bin/python tasks/0860/close_scene.py <out.png> <kind> <size> <number> <camera x,y,z> <target x,y,z> [--today] [--ev 1.0] [--lens 24]
"""

from __future__ import annotations

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import things_sheet as TS  # noqa: E402

from fresing_render.core import workshop_gen as G  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    for k in ("out", "kind", "size"):
        ap.add_argument(k)
    ap.add_argument("number", type=int)
    ap.add_argument("cam")
    ap.add_argument("to")
    ap.add_argument("--today", action="store_true")
    ap.add_argument("--ev", type=float, default=0.3)
    ap.add_argument("--lens", type=float, default=24)
    ap.add_argument("--res", type=int, default=1920)
    ap.add_argument("--samples", type=int, default=48)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--wear", default="", help="NEW,USED,WORN: a picture of each, <out>_new.png …")
    a = ap.parse_args()
    import bpy
    from mathutils import Vector

    from fresing_render.blender import close_up as CU
    from fresing_render.blender import maker_workshop as MW
    sc = TS.start()
    MW.new_from(sc, G.make(a.kind, a.size, a.number).ws)
    TS.light(sc)
    import look_sheet as LS
    LS.ground(sc.collection, True)
    cam, to = (tuple(map(float, x.split(","))) for x in (a.cam, a.to))
    if not a.today:
        cd = bpy.data.cameras.new("look")
        cd.lens = a.lens
        c = bpy.data.objects.new("look", cd)
        sc.collection.objects.link(c)
        c.location, c.rotation_euler = cam, (Vector(to) - Vector(cam)).to_track_quat("-Z", "Y").to_euler()
        sc.camera = c
        bpy.context.view_layer.update()
        print("close-up:", CU.still(sc, (1920, 1080)), flush=True)
    from fresing_render.blender import condition
    from fresing_render.core import condition as CO
    for w in a.wear.split(","):
        out = a.out
        if w:
            choice = CO.of("SLIGHT" if w == "USED" else w)
            condition.dress(sc, list(sc.objects), chosen=(choice, "thing", None))
            out = out.replace(".png", f"_{w.lower()}.png")
        print(TS.shoot(sc, os.path.abspath(out), cam, to, a.lens, a.ev, a.res, a.samples, a.threads), "s")


if __name__ == "__main__":
    main()
