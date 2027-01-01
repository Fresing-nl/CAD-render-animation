"""Task 0820c: what 0, 1, 20 or 200 halls on one site cost, beside the PC check's 3,000-part machine. Venv's bpy, no
graphics card:

    ~/venv/bin/python tasks/0820c/measure.py <machine.blend> <halls> <out.json> [--save x.blend] [--render] [--detail SHELL]

``machine.blend``: the Heavy machine (``pccheck/heavy_scene.py``'s STEP file imported and saved). Turning the view needs a
window: ``pccheck/orbit_child.py`` on the project ``--save`` wrote. Invented halls only (``pccheck/estate.py``).
"""

from __future__ import annotations

import argparse
import json
import os
import resource
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
os.environ.setdefault("FRESING_WORKSPACE_START", "All functions")

import bpy  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_site as S  # noqa: E402
from fresing_render.pccheck import estate  # noqa: E402


def rss() -> float:
    with open("/proc/self/statm", encoding="ascii") as fh:
        return int(fh.read().split()[1]) * resource.getpagesize() / 2 ** 20


def timed(fn, *a, **kw) -> float:
    t0 = time.perf_counter()
    fn(*a, **kw)
    bpy.context.view_layer.update()
    return time.perf_counter() - t0


def drawn(scene) -> tuple:
    """(objects, triangles, materials on faces) the workshop shows."""
    from fresing_render.blender import maker_workshop as MW
    coll = MW.collection(scene, make=False)
    obs = [o for o in coll.all_objects if o.type == "MESH"] if coll is not None else []
    tris, mats = 0, set()
    for o in obs:
        me = o.data
        tris += len(me.loops) - 2 * len(me.polygons)
        used = MW.used_slots(o)
        mats |= {me.materials[i] for i in used} if used is not None else set(me.materials)
    return len(obs), tris, len(mats)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("machine")
    ap.add_argument("halls", type=int)
    ap.add_argument("out")
    ap.add_argument("--save", default="")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--detail", default="FULL")
    ap.add_argument("--tries", type=int, default=3)
    a = ap.parse_args()
    fresing_render.register()
    bpy.ops.wm.open_mainfile(filepath=a.machine)
    from fresing_render.blender import maker_site as MS
    from fresing_render.blender import maker_terrain as MT
    from fresing_render.blender import maker_workshop as MW
    sc = bpy.context.scene
    bpy.context.view_layer.update()
    ans = {"halls": a.halls, "machine_objects": len(sc.objects), "detail": a.detail}
    m0 = rss()
    ans["terrain_s"] = timed(MT.make, sc, 1000.0, 1000.0, 2.0)
    t = MT.current(sc)
    t.hills(amp=4.0, scale=120.0, seed=4, keep_flat=40.0, centre=MT._middle(t))
    MT.update(sc)
    ans["terrain_mb"] = rss() - m0
    if a.halls:
        m0 = rss()
        MW.state(sc)["detail"] = list(MW.DETAIL).index(a.detail)
        t0 = time.perf_counter()
        ws = estate.workshop(a.halls, MT._middle(t), t)
        ans["worked_out_s"] = time.perf_counter() - t0
        ans["build_s"] = timed(MW.new_from, sc, ws)
        ans["build_parts"] = {k: round(v, 3) if isinstance(v, float) else v for k, v in MW.TIMES.items() if k != "problems"}
        ans["build_mb"] = rss() - m0
        ans["objects"], ans["triangles"], ans["materials"] = drawn(sc)
        b = MS.buildings(sc)[0]
        rid = b.rooms[0]
        eaves = [timed(MW.set_room, sc, rid, eaves=6.0 + 0.1 * k) for k in range(a.tries)]
        ans["change_parts"] = {k: round(v, 3) if isinstance(v, float) else v for k, v in MW.TIMES.items() if k != "problems"}
        oid = next(o.id for o in MW.get(sc).openings if o.kind == "door")
        door = [timed(MW.set_opening, sc, oid, width=1.0 + 0.05 * k) for k in range(a.tries)]
        move = [timed(MS.move, sc, b.id, 1.0 if k % 2 else -1.0, 0.0) for k in range(a.tries)]
        ans["change_s"] = {"eaves": eaves, "door": door, "move": move}
        ans["change_middle_s"] = {k: round(statistics.median(v), 3) for k, v in ans["change_s"].items()}
    if a.save:
        t0 = time.perf_counter()
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save), compress=False)
        ans["save_s"], ans["file_mb"] = time.perf_counter() - t0, os.path.getsize(a.save) / 2 ** 20
    if a.render:
        ans["render"] = render(sc, MT, a.out + ".png")
    ans["peak_mb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(ans, fh, indent=1)
    print(json.dumps(ans))


def render(sc, MT, path: str) -> dict:
    """One picture of the site from above the machine, Cycles, 960 x 540, 32 samples, no denoising."""
    from mathutils import Vector
    from fresing_render.blender import world
    from fresing_render.core import studio
    s = sc.fresing
    s.live_update = False
    for k, v in studio.look_settings("SUN", s.background).items():
        setattr(s, k, v)
    world.apply(sc, s)
    x, y = MT._middle(MT.current(sc))
    cam = bpy.data.objects.new("measure", bpy.data.cameras.new("measure"))
    cam.data.lens, cam.data.clip_end = 32.0, 5000.0
    sc.collection.objects.link(cam)
    at, to = Vector((x - 210.0, y - 260.0, 95.0)), Vector((x, y, 0.0))
    cam.matrix_world = (to - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.matrix_world.translation = at
    sc.camera = cam
    r = sc.render
    r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath = "CYCLES", 960, 540, 100, path
    r.image_settings.file_format = "PNG"
    sc.cycles.device, sc.cycles.samples, sc.cycles.use_adaptive_sampling, sc.cycles.use_denoising = "CPU", 32, False, False
    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    return {"s": time.perf_counter() - t0, "peak_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024}


main()
