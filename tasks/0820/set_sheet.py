"""Task 0820b: a picture of every set of looks (core/workshop_sets.py), outside and inside, on a hall of its own shape –
and what a look costs beside the plain colours. It builds the hall as the app does (core/workshop.py's parts, each face the
look of its place) with the light, the person and the yard of tasks/0621/look_sheet.py. Venv's bpy, no graphics card:

    ~/venv/bin/python tasks/0820/set_sheet.py --out /tmp/sets --sets brickworks,farm --cams out,in --res 960
    ~/venv/bin/python tasks/0820/set_sheet.py --out /tmp/sets --sets logistics --numbers 0,1,2,3 --cams out
    ~/venv/bin/python tasks/0820/set_sheet.py --out /tmp/sets --time --sets brickworks        # plain and looks in turn

Writes <out>/<set>_<number>_<cam>.png and results.jsonl (seconds, triangles, materials). Invented halls only.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "0621"))

import bpy  # noqa: E402
import look_sheet as LS  # noqa: E402

from fresing_render.blender import maker_looks as ML  # noqa: E402
from fresing_render.blender import maker_looks_floors as MF  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_looks as WL  # noqa: E402
from fresing_render.core import workshop_sets as WS  # noqa: E402

# each set on a hall it could be: length, width, room settings, the openings of the front (kind, at, width, height, sill)
HALLS = {
    "brickworks": (30.0, 20.0, dict(eaves=6.0, roof="pitched", pitch=32.0, steel="trusses", columns="walls"),
                   [("gate", 8.1, 3.2, 4.0, 0.0), ("door", 13.4, 1.0, 2.2, 0.0), ("window", 16.0, 2.4, 2.6, 1.4),
                    ("window", 20.8, 2.4, 2.6, 1.4), ("window", 26.8, 2.4, 2.6, 1.4)]),
    "concrete70": (36.0, 20.0, dict(eaves=7.5, roof="flat", steel="rafters", columns="walls"),
                   [("sectional", 9.0, 4.0, 4.5, 0.0), ("door", 14.0, 1.0, 2.2, 0.0), ("window", 20.9, 4.6, 1.4, 4.5),
                    ("window", 26.8, 4.6, 1.4, 4.5), ("window", 32.7, 4.6, 1.4, 4.5)]),
    "logistics": (48.0, 30.0, dict(eaves=11.0, roof="flat", steel="trusses", columns="walls"),
                  [("sectional", 3.0, 3.2, 3.6, 0.0), ("sectional", 9.0, 3.2, 3.6, 0.0), ("sectional", 15.0, 3.2, 3.6, 0.0),
                   ("sectional", 21.0, 3.2, 3.6, 0.0), ("door", 27.0, 1.0, 2.2, 0.0), ("window", 38.0, 12.0, 2.4, 5.5)]),
    "shipyard": (48.0, 24.0, dict(eaves=13.0, roof="pitched", pitch=8.0, steel="rafters", columns="walls", roof_lights=1),
                 [("gate", 20.05, 7.2, 8.5, 0.0), ("door", 10.2, 1.0, 2.2, 0.0), ("roller", 28.0, 4.5, 5.0, 0.0),
                  ("window", 36.0, 14.0, 1.8, 7.0)]),
    "farm": (24.0, 12.0, dict(eaves=4.2, roof="pitched", pitch=22.0, steel="rafters", columns="walls"),
             [("gate", 7.3, 3.6, 3.4, 0.0), ("gate", 16.7, 3.6, 3.4, 0.0), ("door", 10.9, 1.0, 2.1, 0.0),
              ("window", 21.4, 1.6, 1.0, 1.3)]),
    "assembly": (40.0, 24.0, dict(eaves=8.5, roof="flat", steel="trusses", columns="walls"),
                 [("sectional", 8.6, 4.5, 5.0, 0.0), ("door", 14.0, 1.0, 2.2, 0.0), ("window", 20.0, 4.6, 2.2, 1.0),
                  ("window", 25.6, 4.6, 2.2, 1.0), ("window", 31.2, 4.6, 2.2, 1.0)]),
    "timber": (30.0, 18.0, dict(eaves=6.5, roof="pitched", pitch=18.0, steel="rafters", columns="walls"),
               [("gate", 8.1, 3.2, 4.2, 0.0), ("door", 13.5, 1.0, 2.2, 0.0), ("window", 15.9, 3.0, 2.4, 1.0),
                ("window", 20.8, 3.0, 2.4, 1.0), ("window", 26.8, 3.0, 2.4, 1.0)]),
}


NEW = {"wall": ("", "cassette", "cassette_mix", "perforated", "standing_seam", "larch", "plaster", "brick_painted",
                "cast_concrete"),
       "lining": ("", "steel_rails", "half_paint", "brick_white", "larch", "plaster", "cast_concrete"),
       "roof": ("", "standing_seam", "roof_tiles", "roof_green", "roof_solar"),
       "floor": ("", "concrete_worn", "concrete_stained", "concrete_patched", "floor_tiles", "wood_blocks"),
       "leaf": ("door_timber",)}                       # "" = the standard look, to compare with
ONE = {"wall": "eye", "lining": "in", "roof": "roof", "floor": "in", "leaf": "eye"}       # --looks: the camera per field


def hall(set_id: str, number: int) -> W.Workshop:
    if ":" in set_id:                                  # "wall:larch": the timber hall with one new look, the rest standard
        fld, look = set_id.split(":")
        ws = hall("timber", 0)
        WS.forget(ws)
        ws.weather = "used"
        for w in ws.walls:
            w.material, w.lining = look if fld == "wall" else "", look if fld == "lining" else ""
        for o in ws.openings:
            o.material = look if fld == "leaf" and o.kind in WS.HINGED else ""
        r = ws.rooms[0]
        r.floor, r.roof_material = look if fld == "floor" else "", look if fld == "roof" else ""
        return ws
    L, B, room, ops = HALLS[set_id]
    ws = W.rectangle(L, B, doors=False, **{k: room[k] for k in ("eaves", "roof")})
    r = ws.rooms[0]
    for k, v in room.items():
        setattr(r, k, v)
    for kind, at, w, h, sill in ops:
        ws.add_opening("wAB", at, kind, width=w, height=h, sill=sill)
    for i in range(1, int(B // 6)):
        ws.add_opening("wDA", B - i * B / int(B // 6), "window", width=min(2.4, B / 8), height=min(1.8, room["eaves"] / 4),
                       sill=room["eaves"] * 0.45)
    WS.apply(ws, set_id, number)
    return ws


def cams(set_id: str) -> dict:
    if ":" in set_id:
        set_id = "timber"
    L, B, room, _ops = HALLS[set_id]
    e = room["eaves"]
    size = math.hypot(L, B)
    return {
        "out": ((-0.34 * L - 5.0, -0.62 * size - 4.0, e * 0.85 + 4.5), (0.44 * L, 0.18 * B, e * 0.42), 30.0, 0.0),
        "eye": ((-6.0, -11.0, 1.7), (0.24 * L, 0.0, e * 0.42), 24.0, 0.0),
        "in": ((L - 1.6, B - 1.6, 1.75), (0.18 * L, 0.0, e * 0.40), 21.0, 1.5),
        "roof": ((-0.3 * L, -0.5 * size, e * 2.6 + 8.0), (0.5 * L, 0.5 * B, e), 32.0, 0.0),
    }


def build(set_id: str, number: int, plain: bool = False) -> dict:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.context.scene.collection
    ws = hall(set_id, number)
    t0 = time.perf_counter()
    parts = W.parts(ws, "full")
    geometry = time.perf_counter() - t0
    ctx = WL.Context(ws)
    tris = 0
    for name, part in parts.items():
        res = {km: ctx.face(name, *km) for km in dict.fromkeys(zip(part.K, part.M))}
        mats = {km: ML.material(r, r.age or ws.weather, plain) for km, r in res.items()}
        LS.mesh_object(name, part, [mats[km] for km in zip(part.K, part.M)], col)
        tris += part.tris()
    build_s = time.perf_counter() - t0
    if not plain:
        MF.make_map(ws, [o for o in col.objects if o.name.startswith("floor ")])
    LS.ground(col, plain)
    LS.world()
    LS.lamps(ws, col, power=450.0 * (ws.rooms[0].eaves / 9.0) ** 2 + 60.0)
    LS.people(col)
    LS.yard(col)
    LS.CAMS.update(cams(set_id))
    mats = [m for m in bpy.data.materials if m.name.startswith(ML.PREFIX)]
    return dict(geometry_ms=round(geometry * 1000, 1), build_s=round(build_s, 2), triangles=tris, materials=len(mats))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--sets", default=",".join(HALLS))
    ap.add_argument("--numbers", default="0")
    ap.add_argument("--cams", default="out,in")
    ap.add_argument("--res", type=int, default=960)
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--threads", type=int, default=0)
    ap.add_argument("--looks", default="", help="time single looks instead: \"wall:larch,floor:wood_blocks\", \"all\"")
    ap.add_argument("--time", action="store_true", help="plain and looks in turn (--pairs), a warm-up first")
    ap.add_argument("--pairs", type=int, default=4)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    LS.PEOPLE = ((-1.2, -2.2, 200.0), (7.0, 7.0, 30.0))

    def threads():
        if a.threads:
            bpy.context.scene.render.threads_mode, bpy.context.scene.render.threads = "FIXED", a.threads
    if a.looks:
        a.time = True
        new = [f"{f}:{k}" for f, ks in NEW.items() for k in ks]
        a.sets = ",".join(new) if a.looks == "all" else a.looks
    for set_id in a.sets.split(","):
        for number in (int(n) for n in a.numbers.split(",")):
            for cam in [ONE[set_id.split(":")[0]]] if a.looks else a.cams.split(","):
                if a.time:
                    secs = {True: [], False: []}
                    for i in range(a.pairs + 1):
                        for plain in (True, False):
                            info = build(set_id, number, plain)
                            threads()
                            s = LS.render(os.path.join(a.out, "t.png"), cam, a.res, a.samples, False)
                            if i:
                                secs[plain].append(s)
                    p, q = (statistics.median(secs[k]) for k in (True, False))
                    row = dict(set=set_id, cam=cam, plain_s=p, looks_s=q, x=round(q / p, 2), all=secs[False] + secs[True],
                               **info)
                else:
                    info = build(set_id, number)
                    threads()
                    path = os.path.join(a.out, f"{set_id}_{number}_{cam}.png")
                    row = dict(set=set_id, number=number, cam=cam, res=a.res, samples=a.samples,
                               render_s=LS.render(path, cam, a.res, a.samples, True), **info)
                print(json.dumps(row), flush=True)
                with open(os.path.join(a.out, "results.jsonl"), "a") as f:
                    f.write(json.dumps(row) + "\n")


if __name__ == "__main__":
    main()
