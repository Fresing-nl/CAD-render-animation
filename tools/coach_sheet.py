"""Pictures of whole passenger trains (task 0905d1): the cars of a row on the track, drawn as the app draws them.

    ~/venv/bin/python tools/coach_sheet.py rail_regional_end rail_regional_mid -rail_regional_end --cam "30,9,3 20,0,2 50 .5" --out /tmp/look --tag t

A name with a minus in front stands the other way round. ``--each`` = the choices for every car, ``--set 1:{…}`` for one (both JSON). x = 0 is the front of the first car, the row reaches to
minus its length. Cameras, dusk, paint, dirt, level as in ``train_sheet.py``."""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]


def main():
    argv = [("=" + a[1:]) if a.startswith("-rail_") else a for a in sys.argv[1:]]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cars", nargs="+")
    p.add_argument("--cam", action="append", default=[])
    p.add_argument("--out", required=True)
    p.add_argument("--tag", default="row")
    p.add_argument("--width", type=int, default=900)
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--level", default="close")
    p.add_argument("--each", default="{}")
    p.add_argument("--set", action="append", default=[])
    p.add_argument("--paint", default="{}")
    p.add_argument("--colour", default="")
    p.add_argument("--dirt", type=float, default=0.0)
    p.add_argument("--turn", type=float, default=42.0)
    p.add_argument("--dusk", action="store_true")
    p.add_argument("--grey", action="store_true")
    a = p.parse_args(argv)
    import bpy  # noqa: F401  (first: the package needs its mathutils)
    import machine_sheet as S
    import train_sheet as T
    from fresing_render.core.vehicles import train_frame as F
    T.DIRT[0] = a.dirt
    T.PAINT.update(json.loads(a.paint))
    own = {int(k): json.loads(v) for k, v in (q.split(":", 1) for q in a.set)}
    t, scene = time.time(), S.ready(a.samples)
    cam, sun = S.stage(scene, a.dusk, a.grey)
    scene.objects["floor"].location.z = -.75
    T.track(scene, 100.0)
    x, L = 0.0, F.LAMPS
    for i, n in enumerate(a.cars):
        turned, n = n[0] == "=", n.lstrip("=")
        choices = {**json.loads(a.each), **own.get(i, {})}
        sp, _m = T.model(n, a.level, "body", **choices)
        long = F.FRAME.layout(sp).length
        ob = T.put(scene, n, a.level, a.colour, "DRIVING" if a.dusk else "OFF", a.grey, "", **choices)
        for e, c in L:                                             # white only at the very front, red only at the very end
            here = (e == "front") != turned
            ob["fr_lamp_" + L[e, c]] = float(a.dusk and (i == 0 and here and c == "white" or i == len(a.cars) - 1 and not here and c == "red"))
        ob.location.x = x - long / 2
        ob.rotation_euler.z = math.pi if turned else 0
        for q in scene.objects:                                    # what stands on its sides goes with it
            if q.name.startswith(("mark", "texts")) and q.parent is None:
                q.parent = ob
        x -= long
    os.makedirs(a.out, exist_ok=True)
    for i, c in enumerate(a.cam):
        S.shoot(scene, cam, sun, os.path.join(a.out, f"{a.tag}{i + 1}{'_grey' if a.grey else ''}{'_dusk' if a.dusk else ''}.jpg"), *S.cam_text(c), a.width, turn=a.turn)
    print(f"{x:.1f} m, {time.time() - t:.0f} s")


if __name__ == "__main__":
    main()
