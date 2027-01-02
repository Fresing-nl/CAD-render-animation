"""1021c · Photograph an invented place, accept a list through Review and repeat.

Run in a fresh Python process with bpy. See tasks/1021/BENCH.md for the trials.
"""
from __future__ import annotations

import argparse
import base64
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import bpy
import fresing_render
import make_test_places as maps
from fresing_render.blender import ai_level, helper, make_place, review_proposals, review_things, workspaces, world_ai
from fresing_render.core import helper_tools, mapdata, place_store, real_place, world_edits

# Centres select regional defaults and distinguish the five .frworld files.
PLACES = {"village": ("GB", 52.3, -1.6), "town": ("IT", 43.6, 11.4), "harbour": ("DK", 55.5, 9.5),
          "canal": ("NL", 52.1, 5.2), "farm": ("FR", 48.5, 1.4)}
SIDE = 160


def plan(name):
    m = maps.Map(1021)
    # x, y, width, depth, kind. The two sides of the through road face each other.
    homes = "house detached house semidetached_house retail house"
    if name == "village":
        rows = [([-51, -34, -18, 14, 33, 54], 16, homes),
                ([-54, -36, -16, 15, 36, 55], -15, "house house house pub detached house")]
        m.street([(0, -85), (0, 0), (0, 85)], "residential")
        m.area(m.box(0, 0, 140, 80), landuse="residential")
    elif name == "town":
        rows = [([-39, -28, -17, 15, 26, 37], 11, "apartments hotel retail retail apartments house"),
                ([-40, -29, -18, 16, 27, 38], -12, "house apartments retail apartments hotel house")]
        m.street([(-4, -85), (0, 0), (3, 85)], "living_street")
        m.area(m.box(0, 0, 26, 45), amenity="parking")
        for y in (-34, 34):
            for x in (-29, 28):
                m.area(m.box(x, y, 22, 12), building="apartments")
    elif name == "harbour":
        rows = [([-57, -38, -18, 2, 22, 48], 16, "house retail house commercial office warehouse"),
                ([-56, -30, -5, 14, 33, 54], -18, "warehouse industrial shed shed boathouse warehouse")]
        m.area(m.box(0, -17, 148, 32), landuse="port")
        m.area(m.box(0, -61, 190, 48), natural="water", water="basin")
        m.way([(-78, -37), (78, -37)], man_made="quay")
        m.street([(-16, 0), (-16, -35)], "service")
    elif name == "canal":
        rows = [([-57, -31, -5, 16, 34, 55], 19, "warehouse industrial office commercial office industrial"),
                ([-55, -29, -5, 14, 35, 57], -20, "industrial warehouse shed office warehouse industrial")]
        m.area(m.box(0, 0, 148, 78), landuse="industrial")
        m.way([(-90, -51), (90, -51)], waterway="canal", width=19)
        m.street([(3, 0), (3, 72)], "service")
    else:
        rows = [([-56, -37, -16, 3, 26, 50], 19, "barn barn shed farmhouse barn barn"),
                ([-34, -15, 8, 26, 43, 58], -19, "farm_auxiliary shed house garage shed shed")]
        for x in (-40, 40):
            for y in (-57, 57):
                m.area(m.box(x, y, 77, 41), landuse="farmland")
        m.area(m.box(0, 0, 130, 68), landuse="farmyard")
        m.street([(-2, -82), (-2, 0)], "track")

    m.street([(-85, 0), (0, 0), (85, 0)], {"farm": "unclassified", "canal": "service",
                                           "town": "living_street"}.get(name, "residential"))
    for xs, y, kinds in rows:
        for i, (x, kind) in enumerate(zip(xs, kinds.split())):
            w, d = {"warehouse": (19, 16), "industrial": (18, 18), "barn": (15, 19),
                    "shed": (8, 7), "garage": (7, 6)}.get(kind, (10, 9))
            if name == "town":
                w, d = 10.1, 10
            m.area(m.box(x, y + (i % 3 - 1) * (0.4 if name == "town" else 1.4), w, d), building=kind)
    for x, y in [(-46, 7), (43, 7), (-45, -7), (48, -7)]:
        m.node((x, y), natural="tree")
    m.way([(-65, 33), (-42, 33)], barrier="fence")
    m.way([(22, -32), (58, -32)], barrier="fence")
    return m


def cameras(name):
    # Fixed before edits. Compass degrees clockwise from north.
    spread = 30 if name == "town" else 44
    for x, y, height, direction, angle, view in [
        (0, 0, 120, 0, 65, "above"), (0, -16, 76, 0, 74, "above"),
        (-spread, 0, 1.7, 73, 82, "street"), (spread, 0, 1.7, 250, 82, "street"),
        (0, 0, 1.7, 45, 86, "street"), (0, 0, 1.7, 223, 86, "street"),
        (-spread*.72, 0, 5, 0, 100, "fronts"), (spread*.72, 0, 5, 0, 100, "fronts"),
        (-spread*.72, 0, 5, 180, 100, "fronts"), (spread*.72, 0, 5, 180, 100, "fronts"),
    ]:
        yield dict(x=x, y=y, height=height, direction=direction, angle=angle, width=512, view=view)


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def photograph(scene, session, name, folder):
    folder.mkdir()
    d = make_place.made(scene)["world"]
    book = world_edits.Book.from_text(d["book"])
    save(folder / "pieces.json", [dict(name=p.name, at=p.at, words=p.words, values=p.values, walls=p.walls,
                                       sources=p.sources, size=p.size) for p in book])
    print(f"{len(d['waits'])} waiting, {len(d['aside'])} set aside", flush=True)
    save(folder / "result.json", {k: d[k] for k in ("layer", "waits", "aside")})
    lines = []
    for p in book:
        facts = " ".join(f"{key}={value}" for key, value in p.values.items())
        lines.append(f"{p.name} {p.words} ({p.at[0]:g},{p.at[1]:g}) {facts}")
    views = []
    for i, camera in enumerate(cameras(name)):
        shot = helper.call(session, "world_look", camera)
        if not shot.get("model_hidden"):
            raise RuntimeError(shot.get("refused", "The model must stay hidden"))
        (folder / f"{i}.png").write_bytes(base64.b64decode(shot.pop("picture")))
        views.append(dict(camera=camera, seen=shot["seen"]))
        seen = " ".join(item["name"] + ":" + ",".join(item["walls_seen"]) for item in shot["seen"])
        lines.append(f"{i} {camera['view']} {seen}")
    save(folder / "views.json", views)
    (folder / "list.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    check = helper.call(session, "world_check", {})
    if "refused" in check:
        raise RuntimeError(check["refused"])
    save(folder / "check.json", check)


def bench(name, output, lists):
    start = time.monotonic()
    output.mkdir(parents=True, exist_ok=False)
    country, lat, lon = PLACES[name]
    data = mapdata.read(json.dumps(plan(name).data(lat, lon)).encode())
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    try:
        scene = bpy.context.scene
        workspaces.use_all(scene)
        review_things._WHO.update(id="w-1021abcd", name="Workbench")
        ai_level.write(helper_tools.PICTURES, False, "")
        scene.fresing.world_hide_model = True
        maker = scene.fresing.maker
        maker.place_gardens, maker.place_land, maker.place_street = True, True, "USUAL"

        def build():
            return real_place.make(data, lat, lon, SIDE, step=1., country=country)

        info = make_place.make_now(scene, build, place_store.Square.of(lat, lon, SIDE), country)
        print(info["words"], flush=True)
        session = helper.session(scene, helper_tools.Run("Five places"), ai_level=helper_tools.PICTURES)
        times = {"make": time.monotonic() - start}
        for i, path in enumerate([None, *lists]):
            tick = time.monotonic()
            if path:
                cards, aside = world_ai.open_file(scene, str(path))
                if aside or len(cards) > 40 or not cards:
                    raise ValueError(f"{path}: {len(cards)} cards (need 1–40), aside {aside}")
                for cid in cards:
                    review_proposals.accept(scene, cid)
                times[f"accept{i}"] = time.monotonic() - tick
                tick = time.monotonic()
            photograph(scene, session, name, output / str(i))
            times[f"pictures{i}"] = time.monotonic() - tick
            save(output / "times.json", times)
            print(name, i, times, flush=True)
    finally:
        fresing_render.unregister()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("place", choices=PLACES)
    parser.add_argument("output", type=Path, help="New folder")
    parser.add_argument("lists", type=Path, nargs="*", help="Up to three .frworld files, in order")
    args = parser.parse_args()
    if len(args.lists) > 3:
        parser.error("At most three rounds")
    bench(args.place, args.output, args.lists)
