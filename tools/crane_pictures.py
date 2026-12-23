"""Task 0807: the pictures of the built-in cranes for the owner's OK, the same camera places before and after, and the
numbers of the report (triangles, file size, seconds to place and to draw).

    ~/venv/bin/python tools/crane_pictures.py <out folder> --crane AT-40 [--shots hook,whole,head,cab] [--tag before]
        [--px 1920] [--samples 64] [--data <folder with the classes>] [--load test_loads.step part] [--measure]

    ~/venv/bin/python tools/crane_pictures.py <out folder> --kit          the detail kit's sheets for tasks/0807/KIT-API.md

A crane stands on the quay (the app's own surroundings, Soft light), its rope reeved, a load on its hook; the cameras
stand at eye height (1.7 m) or, for the hook and the boom head, beside them. Blender as a Python module, no graphics card.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import tempfile
import time

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
SHOTS = ("hook", "whole", "head", "cab")               # (and foot, bed, gear, side: the places a worn crane shows, 0807d)
DATA = os.path.join(ROOT, "fresing_render", "data")


def start():
    import bpy

    import fresing_render
    os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"
    if not hasattr(bpy.types.Scene, "fresing"):
        fresing_render.register()
    import addon_utils
    bpy.ops.wm.read_homefile(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    from fresing_render.blender import workspaces
    sc = bpy.context.scene
    workspaces.use_all(sc)
    sc.fresing.out_folder = tempfile.gettempdir()
    sc.fresing.use_gpu = False
    return sc


def set_up(sc, name: str, folder: str, step: str = "test_loads.step", part: str = "PUMP SKID.ASM", mass: float = 6.0,
           hoist: float = 3.0):
    """The load beside the crane, the crane set up, the load hung and hoisted ``hoist`` m."""
    import bpy
    from fresing_render.blender import build, lifting as BL, lifting_rig as RG, logic
    from fresing_render.lifting_model import classes as C
    bpy.ops.fresing.import_step(filepath=os.path.join(DATA, step), quality="fine")
    BL.forget()
    root = build.model_roots(sc)[0]
    ob = next(o for o in logic.descendants(root) if o.get(build.PROP_NAME) == part)
    keep = {ob, *logic.descendants(ob)}
    for o in logic.descendants(root):
        if o.type == "MESH" and o not in keep:
            o.hide_render = True
            o.hide_viewport = True
    t0 = time.perf_counter()
    kind = C.CLASSES[name].kind if name in C.CLASSES else "AT"
    p0 = np.array(ob.matrix_world.translation)
    reach = {"AT": 9.0, "CC": 10.0, "KB": 5.0}[kind]
    if kind == "CC" and C.CLASSES[name].jib_cad > 0:
        reach = 24.0                                       # a luffing jib does not come closer
    at = (float(p0[0]) + 1.0, float(p0[1]) + reach, 0.0)
    if kind == "CC":                                       # along the quay: its tracks do not stand on the ship's side
        at = (float(p0[0]) + reach + 2.0, float(p0[1]) - 2.0, 0.0)
    c = BL.place(bpy.context, os.path.join(folder, name), at, math.pi)
    t_place = time.perf_counter() - t0
    BL.apply_pose(sc, c, "Set up")
    ld = BL.new_load(sc, [ob], "Pump skid")
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", mass, "ESTIMATE"
    RG.find_named(sc, ld)
    ld.leg_length = 4.0
    p = BL.above_load(sc, ld, rigging=True, crane=c)
    a = BL.hook_to(sc, c, p, ld)
    if not a.ok:
        raise SystemExit(f"{name}: {a.reason}")
    RG.hang(sc, c, ld)
    a = BL.hook_to(sc, c, np.asarray(p) + [0.0, 0.0, hoist], ld)
    if not a.ok:
        print("the load stays low:", a.reason)
    bpy.context.view_layer.update()
    return c, ld, t_place


def camera(sc, pos, target, lens):
    import bpy
    from mathutils import Vector
    d = bpy.data.cameras.new("Picture")
    ob = bpy.data.objects.new("Picture", d)
    sc.collection.objects.link(ob)
    d.lens, d.clip_start, d.clip_end = lens, 0.02, 5000.0
    pos, target = Vector(pos), Vector(target)
    ob.location = pos
    ob.rotation_euler = (target - pos).to_track_quat("-Z", "Y").to_euler()
    sc.camera = ob
    bpy.context.view_layer.update()
    return ob


def _bounds(obs):
    from mathutils import Vector
    P = np.array([o.matrix_world @ Vector(q) for o in obs for q in o.bound_box])
    return P.min(0), P.max(0)


def frame(sc, c, shot: str, turn: float = 0.0):
    """The camera of a shot, from the crane's own places (the same before and after)."""
    from fresing_render.blender import build, lifting as BL, logic
    hook = BL.hook_world(sc, c)
    bh = c_layout(c).block_h / 1000.0
    parts = [o for o in logic.descendants(c.root) if o.type == "MESH" and not o.hide_render]
    head = BL.heading_of(c)
    fwd = np.array([math.cos(head), math.sin(head), 0.0])
    named = lambda w: [o for o in parts if w in str(o.get(build.PROP_NAME, ""))]          # noqa: E731
    if shot == "hook":
        t = hook + [0.0, 0.0, 0.42 * bh]
        a = math.radians(-58.0 + turn)
        d = np.array([math.cos(a), math.sin(a), 0.0])
        return camera(sc, t + d * 3.1 * bh + [0.0, 0.0, -0.35 * bh], t, 50.0)
    if shot == "head":
        obs = named("HEAD SHEAVE") or named("TIP SHEAVE")
        lo, hi = _bounds(obs[:1])
        t = (lo + hi) / 2.0
        a = math.radians(-50.0 + turn)
        r = max(3.0, 7.0 * float(hi[2] - lo[2])) if c_layout(c).kind != "CC" else 8.0 * bh      # (a lattice boom's head, all of it)
        return camera(sc, t + np.array([math.cos(a), math.sin(a), -0.25]) * r, t, 50.0)
    if shot == "cab":
        obs = [o for o in parts if o.get(build.PROP_NAME) == "TRUCK CAB"] or named("CAB")      # (a truck's cab, not its windows)
        lo, hi = _bounds(obs[-1:])
        t = (lo + hi) / 2.0
        a = math.radians(-40.0 + turn) if c_layout(c).kind != "CC" else head + math.radians(40.0 + turn)
        r = 3.0 * float(np.linalg.norm(hi - lo))
        pos = t + np.array([math.cos(a), math.sin(a), 0.0]) * r
        return camera(sc, [pos[0], pos[1], 1.7], t, 50.0)
    if shot == "rack":                                    # the storage platform and its gear, from a man's height on it
        lo, hi = _bounds(named("SLING RACK"))
        t = (lo + hi) / 2.0
        a = head - math.radians(48.0 - turn)
        return camera(sc, t + np.array([math.cos(a) * 3.2, math.sin(a) * 3.2, 0.9]), t - [0.0, 0.0, 0.1], 24.0)
    if shot in ("works", "rear", "store"):                # tracks and upper works: from the front, from behind, the storage side
        lo, hi = _bounds(named("TRACK FRAME") + named("COUNTERWEIGHT") + named("MACHINERY HOUSE") + named("CAB"))
        t = (lo + hi) / 2.0
        a = head + math.radians({"works": 42.0, "rear": 140.0, "store": -48.0}[shot] + turn)
        r = 1.25 * float(np.linalg.norm(hi - lo))
        pos = t + np.array([math.cos(a), math.sin(a), 0.0]) * r
        return camera(sc, [pos[0], pos[1], 2.4], [t[0], t[1], 0.55 * float(hi[2])], 32.0)
    if shot == "gear":                                     # the slings on the headboard, from the bed
        lo, hi = _bounds(named("HANGING PLATE")[:1])
        t = (lo + hi) / 2.0
        s = 1.0 if _bounds(named("STORAGE CHEST")[:1])[0][0] > t[0] else -1.0
        return camera(sc, t + [s * 1.9, s * 0.75, 0.55], t + [0.0, s * 0.12, -0.02], 32.0)
    if shot in ("foot", "bed", "side"):
        obs = {"foot": named("LEG PAD RR") or named("JACK PAD RR"), "bed": named("LOAD BED") or named("CARRIER DECK"),
               "side": named("CHASSIS")}[shot]
        lo, hi = _bounds(obs[:1])
        t = (lo + hi) / 2.0
        size = float(np.linalg.norm(hi - lo))
        a = math.radians({"foot": -35.0, "bed": -120.0, "side": -90.0}[shot] + turn)
        d = np.array([math.cos(a), math.sin(a), 0.0])
        if shot == "foot":
            return camera(sc, t + d * 3.6 + [0.0, 0.0, 1.2], t + [0.0, 0.0, 0.35], 40.0)
        if shot == "bed":                                  # the front end of the bed from above its rear side
            q = named("STORAGE CHEST")
            f = _bounds(q[:1])[0] if q else hi
            s = 1.0 if f[0] > t[0] else -1.0
            x0 = float(hi[0] if s > 0 else lo[0])
            return camera(sc, [x0 - s * 3.3, t[1] - 1.6, t[2] + 2.0], [x0 - s * 0.45, t[1], t[2] - 0.05], 32.0)
        pos = t + d * 0.62 * size
        return camera(sc, [pos[0], pos[1], 1.5], [t[0], t[1], 1.1], 28.0)
    lo, hi = _bounds(parts)
    lo[2] = 0.0
    t = (lo + hi) / 2.0
    size = float(np.linalg.norm(hi - lo))
    a = math.radians(-60.0 + turn)
    pos = t + np.array([math.cos(a), math.sin(a), 0.0]) * (0.85 if c_layout(c).kind == "CC" else 1.35) * size
    return camera(sc, [pos[0], pos[1], 1.7], [t[0], t[1], 0.46 * float(hi[2])], 32.0)


def c_layout(c):
    from fresing_render.lifting_model import classes as C
    from fresing_render.blender import lifting as BL
    if c.item_name in C.CLASSES:
        return C.CLASSES[c.item_name]
    return C.CLASSES[os.path.basename(BL.path_of(c))]


def still(sc, path: str, px: int, samples: int, tall: bool = False) -> float:
    import bpy
    from fresing_render.blender import render
    s = sc.fresing
    size = (round(px * 9 / 16), px) if tall else (px, round(px * 9 / 16))
    sc.render.resolution_x, sc.render.resolution_y = size
    render.prepare_still(sc, s, "final")
    sc.cycles.samples = samples
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.resolution_percentage = 100
    target = path + ".tmp.png" if render.needs_composite(s) else path
    sc.render.filepath = target
    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True, scene=sc.name)
    dt = time.perf_counter() - t0
    if target != path:
        render.finish_still(sc, s, target, path, False)
        if os.path.exists(target):
            os.remove(target)
    return dt


def triangles(sc, c) -> dict:
    """Triangles of the crane as drawn (every copy counted) and of its different meshes, by the hook and the rest."""
    from fresing_render.blender import build, logic
    drawn = hook = 0
    seen = {}
    n = 0
    for o in logic.descendants(c.root):
        if o.type != "MESH" or not o.get(build.PROP_UID):
            continue
        k = len(o.data.polygons)                                     # (an imported part's faces are triangles)
        n += 1
        drawn += k
        seen[o.data.name] = k
        q = o
        while q is not None and q.get(build.PROP_NAME) != "HOOK BLOCK.ASM":
            q = q.parent
        if q is not None:
            hook += k
    return {"parts": n, "triangles": drawn, "unique": sum(seen.values()), "hook": hook}


def measure(names, folder: str) -> dict:
    """Per class: parts, triangles, file size, seconds to place it (first time; from the cache) and to draw it."""
    import bpy
    from fresing_render.blender import lifting as BL, logic
    from fresing_render.blender import ops_import
    from fresing_render.importer import packed
    out = {}
    for name in names:
        row = {"step_kb": round(os.path.getsize(packed.on_disk(os.path.join(folder, name, f"{name}.step"))) / 1000)}
        ops_import._ROOT_OVERRIDE[:] = [tempfile.mkdtemp()]          # an empty import cache: a first import
        for k in ("place_first_s", "place_again_s"):
            sc = start()
            BL.forget()
            t0 = time.perf_counter()
            c = BL.place(bpy.context, os.path.join(folder, name))
            row[k] = round(time.perf_counter() - t0, 2)
        row.update(triangles(sc, c))
        obs = [o for o in logic.descendants(c.root) if o.type == "MESH" and not o.hide_render]
        lo, hi = _bounds(obs)
        t = (lo + hi) / 2
        camera(sc, t + np.array([0.7, -1.1, 0.3]) * float(np.linalg.norm(hi - lo)), t, 50.0)
        row["draw_s"] = round(min(still(sc, os.path.join(tempfile.gettempdir(), "m.png"), 960, 16) for _ in range(2)), 2)
        out[name] = row
        print(name, json.dumps(row), flush=True)
    return out


def kit_rows(light: bool) -> dict:
    """The kit laid out for its sheets: sheet -> [(parts, place)]; small things are made large enough to see."""
    from fresing_render.demo_model import geom as g
    from fresing_render.lifting_model import classes as C, details as D, hooks as H
    half = g.Rot((0, 0, 1), 180.0)
    blocks, x = [], 0.0
    for n in ("AT-100", "CC-300", "KB-200"):
        s = H.spec_of(C.CLASSES[n])
        k = 0.45 * s.height
        x += k if x else 0.0
        blocks += [([p], g.T(x, 0, 0.4 * s.height) @ g.Rot((0, 0, 1), -52.0) @ m) for p, m in H.block(s, light)]
        x += k + 500.0
    big = [(D.cab(1700, 1000, 1750, light=light), g.T(0, 0, 0) @ g.Rot((0, 0, 1), -25.0)),
           (D.ladder(1900, light=light), g.T(2350, 0, 0) @ g.Rot((0, 0, 1), -60.0)),
           (D.steps(3, 600, light=light), g.T(3500, 0, 0) @ g.Rot((0, 0, 1), -50.0)),
           (D.handrail([(0, 0, 0), (1900, 0, 0), (1900, 900, 0)], light=light), g.T(-2300, 0, 0)),
           (D.winch(250, 700, 20, layers=3, light=light), g.T(4800, 0, D.winch_foot(250, 20, 3)) @ g.Rot((0, 0, 1), 205.0)),
           (D.tyre(675, 450, light=light), g.T(6200, 0, 675) @ g.Rot((0, 0, 1), 205.0)),
           (D.wheel_rim(0.58 * 675, 450, light=light), g.T(6200, 0, 675) @ g.Rot((0, 0, 1), 205.0))]
    k = [D.Part("ROD EYE", g.fuse(D.cylinder_eye(100, 120, 140, 260, light), g.cyl(70, 300, (250, 0, 0), (1, 0, 0))), D.K.STEEL),
         D.Part("CYLINDER HEAD", g.fuse(g.cyl(105, 300, (0, 0, 0), (1, 0, 0)), g.xform(D.cylinder_gland(210, 140, light=light), g.T(300, 0, 0))),
                D.K.BOOM_YELLOW)]
    sign = lambda x: g.Frame((x, 0, 170), (1, 0, 0), (0, -1, 0.0))                                      # noqa: E731
    small = [(D.work_lamp(260, light=light), g.Rot((0, 0, 1), -60.0)),
             (D.beacon(230, light=light), g.T(420, 0, 0)),
             (D.mirror(220, 400, 420, light=light), g.T(700, 200, 120) @ g.Rot((0, 0, 1), 60.0) @ g.T(0, -200, 0)),
             (D.hydraulic_hose([(0, 0, 40), (200, 60, 260), (420, 0, 300), (620, 0, 40)], 42, light=light), g.T(1000, 0, 0)),
             ([k[0]], g.T(1850, 0, 100) @ g.Rot((0, 0, 1), 20.0)), ([k[1]], g.T(2520, 60, 130) @ g.Rot((0, 0, 1), -30.0)),
             (D.pin(110, 420, light=light), g.T(3150, 0, 56) @ g.Rot((0, 0, 1), 150.0)),
             ([D.Part("STRIPE BACK", g.box(0, 0, -6, 620, 130, 6), D.YELLOW),
               D.Part("WARNING LABEL", D.stripe_box(620, 130, 2), D.BLACK)], sign(3500) @ g.T(0, -60, 0)),
             (D.load_plate("SWL 16 t", 520, 130, light=light), sign(4450)), (D.warning_sign(300), sign(4950))]
    return {"hooks": blocks, "kit_large": big, "kit_small": small}


def kit(out: str, px: int, samples: int) -> None:
    """The sheets ``<sheet>_near.png`` / ``<sheet>_light.png`` and ``kit.json``: triangles as the app draws them and
    the size of a STEP file with only that sheet."""
    import bpy
    from fresing_render.blender import build, logic
    from fresing_render.demo_model import geom as g
    from fresing_render.lifting_model import common as K
    rows = {}
    for light in (False, True):
        for sheet, items in kit_rows(light).items():
            root = g.Asm("SHEET")
            for parts, m in items:
                for p in parts:
                    root.add(p, m)
            sc = start()
            step = os.path.join(tempfile.mkdtemp(), "sheet.step")
            K.write_step(root, step)
            bpy.ops.fresing.import_step(filepath=step, quality="normal")
            obs = [o for o in logic.descendants(build.model_roots(sc)[0]) if o.type == "MESH"]
            tag = "light" if light else "near"
            rows[f"{sheet}_{tag}"] = {"triangles": sum(len(o.data.polygons) for o in obs), "step_kb": os.path.getsize(step) // 1024}
            bpy.ops.fresing.light_look(look="PRODUCT")
            sc.fresing.background, sc.fresing.background_color = "COLOR", (0.55, 0.60, 0.66)
            lo, hi = _bounds(obs)
            t = (lo + hi) / 2.0
            w = max(float(hi[0] - lo[0]), 1.95 * float(hi[2] - lo[2]))
            camera(sc, t + np.array([0.12, -1.0, 0.24]) * 1.6 * w, t, 50.0)
            still(sc, os.path.join(out, f"{sheet}_{tag}.png"), px, samples)
            print(sheet, tag, rows[f"{sheet}_{tag}"], flush=True)
    with open(os.path.join(out, "kit.json"), "w", encoding="utf-8") as fh:
        json.dump(rows, fh, indent=1)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("out")
    ap.add_argument("--crane", default="AT-40", help="comma-separated classes")
    ap.add_argument("--shots", default=",".join(SHOTS))
    ap.add_argument("--tag", default="after")
    ap.add_argument("--px", type=int, default=1920)
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--turn", type=float, default=0.0, help="degrees the camera goes round")
    ap.add_argument("--data", default=os.path.join(DATA, "lifting"))
    ap.add_argument("--background", default="QUAY")
    ap.add_argument("--condition", default="", help="NEW, SLIGHT, WORN (comma-separated): one picture each, named after it")
    ap.add_argument("--measure", action="store_true")
    ap.add_argument("--kit", action="store_true", help="the detail kit's sheets")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    if a.kit:
        kit(a.out, a.px, a.samples)
        return 0
    names = [n for n in a.crane.split(",") if n]
    if a.measure:
        rows = measure(names, a.data)
        with open(os.path.join(a.out, f"measure_{a.tag}.json"), "w", encoding="utf-8") as fh:
            json.dump(rows, fh, indent=1)
        return 0
    import bpy
    from fresing_render.blender import condition
    for name in names:
        sc = start()
        c, _ld, _t = set_up(sc, name, a.data)
        bpy.ops.fresing.light_look(look="PRODUCT")
        sc.fresing.background = a.background
        bpy.context.view_layer.update()
        for cond in [q for q in a.condition.split(",") if q] or [""]:
            if cond:
                t0 = time.perf_counter()
                condition.set_machine(sc, c.root, cond)
                print(cond, round(time.perf_counter() - t0, 2), "s to change", flush=True)
            for shot in a.shots.split(","):
                frame(sc, c, shot, a.turn)
                path = os.path.join(a.out, f"{name}_{shot}_{cond.lower() or a.tag}.png")
                tall = shot == "whole" and c_layout(c).kind == "CC"
                print(path, round(still(sc, path, a.px, a.samples, tall=tall), 1), "s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
