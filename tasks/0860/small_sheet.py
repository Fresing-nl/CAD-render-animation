"""Task 0860c: pictures of the small things outside, made the way the app makes a workshop (``maker_workshop.new_from`` with
its looks and lamps), by day and at dusk. Venv's bpy, no graphics card; generated, invented workshops only.

    ~/venv/bin/python tasks/0860/small_sheet.py --out <folder> --shots shed:day,shed:dusk     # one process
    ~/venv/bin/python tasks/0860/small_sheet.py --out <folder> --join tasks/0860/img/small_fittings.jpg
"""

from __future__ import annotations

import argparse
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(os.path.dirname(HERE)), os.path.join(os.path.dirname(HERE), "0621")]

# name: (kind, size, number, amount, camera (share of the building's length / breadth / eaves + metres), lens)
HALLS = {
    "shed": ("shed", "L", 3, "some", "shed", (3.9, 1.8), 24.0),
    "small": ("small", "M", 3, "many", "trade unit", (9.0, 2.6), 25.0),
    "big": ("fabrication", "M", 3, "many", "large hall", (19.0, 4.5), 22.0),
    "roof": ("machine", "M", 3, "many", "large hall, the ladder and the roof", (13.0, 12.0), 24.0),
}


def corner(ws, back: float, high: float, side: int):
    """A camera off the corner with the most doors on the two walls it sees: (place, target)."""
    from fresing_render.core import workshop as W
    from fresing_render.core import workshop_wall_fittings as S
    T = W._Topo(ws)
    B = S.layout(T, list(T.buildings)[0])
    faces = [F for F in B.faces if F.sh is S._biggest(B.members)]
    best = None
    for F in faces:
        for G in faces:
            if F is G or math.hypot(F.p(F.L, 0)[0] - G.p(0, 0)[0], F.p(F.L, 0)[1] - G.p(0, 0)[1]) > 0.6:
                continue
            n = sum(it.where in (F.wid, G.wid) for it in B.items) + 6 * len(S._doors(F)) + 6 * len(S._doors(G))
            if side:                                      # the ladder's corner
                n = sum(100 for it in B.items if it.kind == "hatch" and it.where in (F.wid, G.wid)) - F.L
            if best is None or n > best[0]:
                best = (n, F, G)
    _n, F, G = best
    x, y = F.p(F.L, 0.0)
    d = [F.n[i] * 0.95 + G.n[i] * 0.55 for i in (0, 1)]
    p, q = F.p(F.L * 0.42, 0), G.p(G.L * 0.30, 0)
    return (x + d[0] * back, y + d[1] * back, high), ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, F.H * (0.75 if side else 0.42))


def picture(name, light, path, res, samples, threads):
    import bpy
    import look_sheet as LS

    import fresing_render
    from fresing_render.blender import maker_workshop as MW
    from fresing_render.blender import workspaces
    from fresing_render.core import weather
    from fresing_render.core import workshop_gen as G
    from fresing_render.core import workshop_wall_fittings as S
    if not hasattr(bpy.types.Scene, "fresing"):
        fresing_render.register()
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    MW.forget()
    kind, size, n, amount, _words, (back, high), lens = HALLS[name]
    ws = G.make(kind, size, n).ws
    S.put(ws, amount)
    dusk = light.startswith("dusk")
    sc[weather.prop("sun_el")] = -3.0 if dusk else 36.0
    MW.new_from(sc, ws)
    col = sc.collection
    LS.PEOPLE = ()
    LS.ground(col, False)
    LS.world(sun_az=250.0)
    if dusk:
        nt = sc.world.node_tree
        bg = next(x for x in nt.nodes if x.type == "BACKGROUND")
        for link in list(bg.inputs["Color"].links):
            nt.links.remove(link)
        bg.inputs["Color"].default_value = (0.10, 0.17, 0.36, 1.0)
        bg.inputs["Strength"].default_value = 0.22
        bpy.data.objects["sun"].hide_render = True
    place, target = corner(ws, back, high, name == "roof")
    LS.CAMS["shot"] = (place, target, lens, 1.7 if dusk else 0.0)
    sc.render.threads_mode, sc.render.threads = "FIXED", threads
    return LS.render(path, "shot", res, samples, True)


def join(folder, out):
    import subprocess
    rows = []
    for name, (_k, _s, _n, amount, words, *_r) in HALLS.items():
        for light in ("day", "dusk"):
            rows += ["-label", f"{words}, {light} ({amount})", os.path.join(folder, f"{name}_{light}.png")]
    subprocess.run(["montage", *rows, "-tile", "2x", "-geometry", "900x+8+8", "-pointsize", "20", "-quality", "85", out], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--shots", default=",".join(f"{h}:{q}" for h in HALLS for q in ("day", "dusk")))
    ap.add_argument("--res", type=int, default=900)
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--threads", type=int, default=1)
    ap.add_argument("--join", default="")
    a = ap.parse_args()
    if a.join:
        return join(a.out, a.join)
    os.makedirs(a.out, exist_ok=True)
    for shot in a.shots.split(","):
        name, light = shot.split(":")
        t = time.time()
        s = picture(name, light, os.path.join(a.out, f"{name}_{light}.png"), a.res, a.samples, a.threads)
        print(shot, f"render {s} s, {time.time() - t:.0f} s in all", flush=True)


if __name__ == "__main__":
    main()
