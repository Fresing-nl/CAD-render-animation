"""Task 0860c round 2: every small thing outside from 1 m and from 3 m – Close-up at New, Used and Worn (also: today = Normal,
grey = one grey with a low sun from the side). Venv's bpy, no graphics card; generated, invented workshops only.

    ~/venv/bin/python tasks/0860/small_close_sheet.py --out <folder> --kinds meter,tap           # one process
    ~/venv/bin/python tasks/0860/small_close_sheet.py --out <folder> --join tasks/0860/img
"""

from __future__ import annotations

import argparse
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(os.path.dirname(HERE)), os.path.join(os.path.dirname(HERE), "0621"), HERE]

# kind: (hall, its name, near: metres off, near: what is looked at (share of its boxes: along, out, up), far: metres off, side)
KINDS = {
    "lamp": ("small", "Door lamp", 0.9, (0.5, 0.5, 0.45), 3.0, 0.75),
    "flood": ("big", "Flood lamp", 1.0, (0.5, 0.5, 0.45), 3.0, 0.75),
    "bollard": ("small", "Bollard", 1.1, (0.5, 0.5, 0.66), 2.8, 0.5),
    "sign": ("small", "Sign board", 1.3, (0.12, 0.9, 0.5), 4.2, 0.6),
    "louvre": ("small", "Wall vent", 1.1, (0.35, 0.8, 0.45), 3.0, 0.6),
    "ridge": ("small", "Ridge vent", 1.4, (0.25, 0.5, 0.55), 3.6, 0.7),
    "cowl": ("roof", "Roof cowl", 1.1, (0.5, 0.5, 0.62), 2.8, 0.6),
    "lid": ("small", "Roof hatch", 1.6, (0.4, 0.4, 0.6), 3.2, 0.9),
    "ladder": ("small", "Ladder with cage", 1.5, (0.45, 0.4, 0.62), 5.0, -0.45),
    "extract": ("small", "Extractor", 1.3, (0.5, 0.9, 0.07), 4.8, 0.7),
    "meter": ("small", "Meter cabinet", 1.0, (0.55, 1.0, 0.62), 3.0, 0.5),
    "tray": ("small", "Cable tray", 0.9, (0.18, 0.8, 0.97), 3.0, 0.6),
    "tap": ("small", "Tap", 0.6, (0.5, 0.5, 0.68), 2.2, 0.55),
    "unit": ("small", "Outdoor unit", 1.1, (0.7, 0.9, 0.5), 3.0, 0.7),
    "foot": ("small", "Downpipe's foot", 0.9, (0.5, 0.6, 0.22), 2.6, 0.55),
    "bin": ("shed", "Bin", 1.2, (0.5, 0.6, 0.75), 3.0, 0.65),
}
FLAT = {"roof": ("assembly", "L", 4, "many")}


def hall(name: str):
    """A workshop as the app makes it, with its looks and lamps. Returns (scene, look_sheet)."""
    import bpy
    import look_sheet as LS
    import small_sheet as SH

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
    kind, size, n, amount = (FLAT.get(name) or SH.HALLS[name][:4])
    ws = G.make(kind, size, n).ws
    S.put(ws, amount)
    sc[weather.prop("sun_el")] = 36.0
    MW.new_from(sc, ws)
    LS.PEOPLE = ()
    LS.ground(sc.collection, False)
    yard(bpy.data.objects["ground"])
    return sc, LS


def yard(ob) -> None:
    """Asphalt one can look at from 1 m: stones of 4 – 12 mm in dark binder, worn paler where one drives."""
    import bpy
    from fresing_render.blender import maker_looks as ML
    m = bpy.data.materials.new("yard close")
    t = ML.T(m)
    o = t.obj()
    v = t.n("ShaderNodeTexVoronoi", Vector=o, Scale=130.0)
    tone = t.n("ShaderNodeSeparateColor", Color=v.outputs["Color"]).outputs["Red"]
    stone = t.rng(v.outputs["Distance"], 0.55, 0.30)
    big = t.rng(t.noise(o, 0.35, 5.0, 0.6), 0.35, 0.65, 0.85, 1.18)
    col = t.mix(stone, ML.lin((0.17, 0.17, 0.172)), t.scale_col(ML.lin((0.36, 0.355, 0.345)), t.rng(tone, 0.0, 1.0, 0.65, 1.25)))
    t.out(t.bsdf(t.scale_col(col, big), 0.86, 0.0, t.bump(t.m("MULTIPLY", stone, 0.0016))))
    ob.data.materials[0] = m


def look(sc, LS, what: str, res: int, samples: int, out: str, shots) -> None:
    import bpy
    import numpy as np
    from fresing_render.blender import maker_looks_small_close as MC
    from fresing_render.blender import maker_workshop as MW
    from fresing_render.core import workshop as W
    from fresing_render.core import workshop_wall_fittings as S
    _hall, _name, near, at, far, side = KINDS[what]
    kind = "lamp" if what == "flood" else what
    T = W._Topo(MW.get(sc))
    key, rid = S._wanted(T)[0]
    S.build(T, key)
    B = S.layout(T, key)
    rows = [(i, it) for i, it in enumerate(B.items) if it.close[0] == kind and (it.kind == "floods") == (what == "flood")]
    if not rows:
        raise SystemExit(f"no {what} in this hall")
    it = rows[0][1]
    where = MC.items(sc)[f"small {rid}"]                     # Close-up: it and what stands within 3.5 m of it
    beside = [j for j, r in enumerate(where) if math.dist(r[1], where[rows[0][0]][1]) < 3.5 + r[2]]
    P = np.array([(*p, z) for ring, z0, z1 in it.solid for p in ring for z in (z0, z1)])
    F = next((F for F in B.faces if F.wid == it.where), None)
    if F is not None:
        u, n = np.array([*F.u, 0.0]), np.array([*F.n, 0.0])
    else:
        fr = it.close[1]["sh"].frame
        u, n = np.array([fr.ux, fr.uy, 0.0]), np.array([fr.vx, fr.vy, 0.0])
    lo, hi = np.array([(P @ d).min() for d in (u, n, (0, 0, 1))]), np.array([(P @ d).max() for d in (u, n, (0, 0, 1))])
    if what == "ladder":
        hi[2] = min(hi[2], lo[2] + 4.6)
    aim = lo + (hi - lo) * np.array(at)
    mid = lo + (hi - lo) * np.array((at[0] if hi[0] - lo[0] > 3 else 0.5, 0.5, 0.5))
    if what == "extract":
        mid[2] = lo[2] + 1.0
    sg = 1.0 if (what in ("unit", "tray", "ladder") or (F is not None and aim[0] < F.L / 2)) else -1.0
    M = np.stack([u, n, (0, 0, 1)])
    roof = F is None

    def cam(target, back, up):
        d = np.array([sg * side, 1.0, up])
        return tuple((target + d / np.linalg.norm(d) * back) @ M), tuple(target @ M)
    lift = 0.42 if roof else {"lamp": -0.25, "flood": -0.25, "extract": -0.2, "unit": -0.15, "tray": 0.45, "bin": 0.55, "foot": 0.75, "bollard": 0.35,
                              "sign": -0.25, "louvre": -0.2}.get(what, 0.12)
    ground = float(F.level) if F is not None else -1e9

    def safe(c):
        loc, tgt = c
        return (loc[0], loc[1], max(loc[2], ground + 0.35)), tgt
    # the sun comes from the side of the wall, over the camera's other shoulder
    away = (-sg * u * 0.80 + n * 0.62)
    az = math.degrees(math.atan2(away[1], away[0]))
    views = {"1": (safe(cam(aim, near, lift)), 33.0), "3": (safe(cam(mid, far, lift)), 33.0)}
    for form in ("today", "new", "used", "worn", "grey"):
        if not any(q.startswith(form) for q in shots):
            continue
        if form == "today":
            MC.hide(sc)
        else:
            MC.show(sc, {f"small {rid}": beside}, "new" if form == "grey" else form)
        for w in list(bpy.data.worlds):
            bpy.data.worlds.remove(w)
        old = bpy.data.objects.get("sun")
        if old is not None:
            bpy.data.objects.remove(old)
        LS.world(20.0 if form == "grey" else 38.0, az)
        lay = sc.view_layers[0]
        lay.material_override = None
        if form == "grey":
            g = bpy.data.materials.new("grey")
            g.use_nodes = True
            g.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.22, 0.22, 0.22, 1)
            g.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.6
            lay.material_override = g
            for o in sc.objects:                             # see-through things would turn solid: streaks, the lamps' haze
                if " runs" in o.name or o.name.startswith(("FR lamp glow", "FR lamp beam")):
                    o.hide_render = True
        for v, ((loc, tgt), lens) in views.items():
            if f"{form}{v}" not in shots:
                continue
            LS.CAMS["shot"] = (loc, tgt, lens, 0.0)
            t = time.time()
            LS.render(os.path.join(out, f"{what}_{form}{v}.png"), "shot", res, samples, True)
            print(what, form, v, f"{time.time() - t:.0f} s", flush=True)
    MC.hide(sc)


def scene(out, res, samples, threads):
    """One whole scene: the gable with its fittings, all in Close-up."""
    from fresing_render.blender import maker_looks_small_close as MC
    from fresing_render.blender import maker_workshop as MW
    from fresing_render.core import workshop as W
    from fresing_render.core import workshop_wall_fittings as S
    sc, LS = hall("small")
    sc.render.threads_mode, sc.render.threads = "FIXED", threads
    T = W._Topo(MW.get(sc))
    key, rid = S._wanted(T)[0]
    S.build(T, key)
    B = S.layout(T, key)
    wid = next(it.where for it in B.items if it.kind == "extract")
    F = next(F for F in B.faces if F.wid == wid)
    ks = [np_mid(F, it) for it in B.items if it.where == wid]
    mid = sum(ks) / len(ks)
    sg = 1.0 if mid < F.L / 2 else -1.0
    x, y = F.p(mid - sg * 2.6, 6.2)
    tx, ty = F.p(mid + sg * 0.3, 0.0)
    sun = [-sg * -F.u[i] * 0.55 + F.n[i] * 0.75 for i in (0, 1)]
    LS.world(34.0, math.degrees(math.atan2(sun[1], sun[0])))
    LS.CAMS["shot"] = ((x, y, 1.7), (tx, ty, 2.1), 28.0, 0.0)
    for wear in ("new", "used", "worn"):
        MC.show(sc, {f"small {rid}": range(len(B.items))}, wear)
        LS.render(os.path.join(out, f"scene_{wear}.png"), "shot", res, samples, True)


def np_mid(F, it):
    ks = [(p[0] - F.p(0, 0)[0]) * F.u[0] + (p[1] - F.p(0, 0)[1]) * F.u[1] for ring, _a, _b in it.solid for p in ring]
    return (min(ks) + max(ks)) / 2


def join(folder, out):
    import subprocess
    for what, (_h, name, near, _a, far, _s) in KINDS.items():
        rows = []
        for v, m in (("1", near), ("3", far)):
            for form, word in (("new", "New"), ("used", "Used"), ("worn", "Worn")):
                f = os.path.join(folder, f"{what}_{form}{v}.png")
                if os.path.exists(f):
                    rows += ["-label", f"{name}, from {m:g} m: {word}", f]
        if rows:
            subprocess.run(["montage", *rows, "-tile", "3x", "-geometry", "+6+6", "-pointsize", "20", "-quality", "86",
                            os.path.join(out, f"close_{what}.jpg")], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--kinds", default=",".join(KINDS))
    ap.add_argument("--shots", default="new1,used1,worn1,new3,used3,worn3")
    ap.add_argument("--res", type=int, default=1000)
    ap.add_argument("--samples", type=int, default=48)
    ap.add_argument("--threads", type=int, default=1)
    ap.add_argument("--join", default="")
    a = ap.parse_args()
    if a.join:
        os.makedirs(a.join, exist_ok=True)
        return join(a.out, a.join)
    os.makedirs(a.out, exist_ok=True)
    if a.kinds == "scene":
        return scene(a.out, a.res, a.samples, a.threads)
    was = None
    for what in sorted(a.kinds.split(","), key=lambda k: KINDS[k][0]):
        if KINDS[what][0] != was:
            was = KINDS[what][0]
            sc, LS = hall(was)
            sc.render.threads_mode, sc.render.threads = "FIXED", a.threads
        look(sc, LS, what, a.res, a.samples, a.out, a.shots.split(","))


if __name__ == "__main__":
    main()
