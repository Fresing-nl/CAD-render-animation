"""1054h. Measure public catalogue defaults with the project's bpy Python.

    python tools/model_weights.py --output weights.csv
    python tools/model_weights.py --only truck_long_square --cache ./scratch
"""
from __future__ import annotations

import argparse
import csv
import sys
import tempfile
import time
from pathlib import Path

import bpy  # noqa: F401 – mathutils
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def size(buffers):
    """Bytes retained by the numeric buffers, counting shared and constant arrays once."""
    roots = {}
    for a in buffers:
        if isinstance(a, np.ndarray):
            while isinstance(a.base, np.ndarray):
                a = a.base
            roots[id(a)] = a
    return sum(a.nbytes for a in roots.values())


def measured(arrays):
    """(stored triangles, stored bytes) for one baked mesh, including separate lamp triangles."""
    n = len(arrays["T"]) if "T" in arrays else len(arrays["V"]) // 3
    return n + len(arrays.get("lamp_T", ())), size(arrays.values())


def count(parts):
    """Each placed mesh is (identity, triangles, bytes). Count storage once per identity."""
    unique, drawn, placed = {}, 0, 0
    for key, triangles, memory in parts:
        if triangles:
            unique[key] = triangles, memory
            drawn += triangles
            placed += 1
    if not unique:
        raise ValueError("No triangles")
    return (drawn, sum(t for t, _ in unique.values()), sum(b for _, b in unique.values()),
            len(unique), placed)


def vehicle(name, level, folder):
    from fresing_render.core import vehicles as v
    from fresing_render.core.vehicles import assembly, bake, modular
    d = v.design(name)
    sp = v.new(d.kind, design=name)
    if d.frame is None:
        yield name, *measured(bake.cached(sp, folder)[level])
        return
    if level == "full":
        sp = v.change(sp, quality="full")
    lay = d.frame.layout(sp)
    top = level if level in ("full", "close") else "near"
    pieces = modular.pieces_at(d.frame.drawn(sp, False), top)
    w = assembly.put_together(pieces, lay.axle_list(), lay.size(), *d.frame.limits, folder, False, top)
    if level == "far":
        yield name, *measured(w.far)
        return
    tag = "light" if level == "light" else "near"
    for rows in w.rows.values():
        for row in rows:
            data = w.shapes[row.shape].data
            if tag in data:
                yield row.shape, *measured(data[tag])


def lifting(name, level, folder):
    import contextlib
    from fresing_render.core import model_view
    from fresing_render.importer import step_reader
    from fresing_render.lifting_model.make import BUILTIN_DIR
    with tempfile.TemporaryDirectory() as out, contextlib.redirect_stdout(sys.stderr):
        path = Path(BUILTIN_DIR) / name / (name + ".step")
        info = step_reader.read_step(str(path), out, "fine" if level == "view" else level, workers=0)
        costs = {}
        with np.load(Path(out) / "meshes.npz") as arrays:
            if level == "view":
                for i, mesh in enumerate(info["meshes"]):
                    if mesh["tris"]:
                        v, t = model_view.part(arrays[f"p{i}"], arrays[f"t{i}"])
                        costs[i] = len(t), size((v, t))
            else:
                memory = [0] * len(info["meshes"])
                for k in arrays:
                    memory[int(k[1:])] += arrays[k].nbytes
                costs = {i: (m["tris"], memory[i]) for i, m in enumerate(info["meshes"])}
        for node in info["nodes"]:
            if node["kind"] == "part" and node["mesh"] in costs:
                yield node["mesh"], *costs[node["mesh"]]


def workshop(name, level, folder):
    from fresing_render.core import model_view, workshop_crane as w
    for group in w.parts(w.fitted(w.Crane(kind=name))).values():
        for p in group:
            if level == "view":
                v, t = model_view.workshop(p)
                yield p, len(t), size((v, t, p.moves))
                continue
            m = p.mesh
            yield p, p.triangles, size((m.v, m.t, m.s, m.uv, p.slots, p.moves))


def house(name, level, folder):
    from fresing_render.core import building_draw as draw, building_gen
    d = draw.draw(building_gen.make(name), draw.LEVELS[level])
    for key, pack in [(None, d.mesh), *((p.key, p.pack) for p in d.puts)]:
        yield key, pack.triangles(), size(getattr(pack, k) for k in pack.KEYS)


def plant(name, level, folder):
    from fresing_render.core import plant_sets, plant_close
    b = plant_close.shape(name) if level == "close" else plant_sets.shape(name, 0, level.upper())
    extra = size((*b.points(), b.corners())) if level == "close" else 0
    yield name, b.tris, size(b.arrays()) + extra


def parked(name, level, folder):
    from fresing_render.core import car_park_cars
    m = car_park_cars.shape(name.removeprefix("parked_"), level == "near")
    yield name, m.n - 2 * len(m.sizes), size(m.arrays().values())


def prop(name, level, folder):
    from fresing_render.blender.surroundings import _Mesh
    from fresing_render.core import props_detail as p
    if level == "close":
        m = p.CLOSE[name].shape()
        yield name, m.triangles, size((m.verts, m.tris, m.look, *m.attrs.values()))
        return
    m = _Mesh()
    settings = {}
    if name.startswith("PERSON/"):
        name, pose, outfit = name.split("/")
        settings = dict(pose=pose, outfit=outfit)
    for s in p.model(name, level.upper(), **settings):
        m.shape(s, 0)
    mesh = m.to_mesh("Weights")
    try:
        yield name, len(mesh.loop_triangles), 12 * len(mesh.vertices) + 4 * len(mesh.loops) + 8 * len(mesh.polygons)
    finally:
        bpy.data.meshes.remove(mesh)


def boat(name, level, folder):
    from fresing_render.core import boats as b
    from fresing_render.core.boats import bake, ship_frame as f
    d = b.design(name)
    sp = b.new(d.kind, design=name)
    if d.frame is None:
        m = bake.model(sp, level)
        for node in sorted({p.node for p in m.parts}):
            yield node, *measured(bake.arrays([p for p in m.parts if p.node == node])[0])
        return
    lay = d.frame.layout(sp)
    if level == "far":
        yield name, *measured(bake.far_piece(lay)["body"])
        return
    pieces = lay.pieces()

    def cost(p, q):
        return sum(len(a["T"]) for n, a in bake.piece(p, level, q, folder).items() if n != "meta")

    more = f.share(pieces, level, cost, lay.type.whole)
    for p in pieces:
        data = bake.piece(p, level, more, folder)
        for node, a in data.items():
            if node != "meta":
                yield (p.key, p.turn, node), *measured(a)
        for i, own, points in data["meta"]["many"]:
            unit = f.unit(i, own)
            a = bake.piece(unit, level, 1.0, folder)
            if "body" in a:
                for _ in points:
                    yield unit.key, *measured(a["body"])


def catalogue():
    from fresing_render.core import boats, building_draw, building_kinds, plant_sets, plant_shapes, plant_close
    from fresing_render.core import props_detail, scatter, surroundings, workshop_crane
    from fresing_render.lifting_model.classes import CLASSES
    from fresing_render.importer.step_reader import QUALITY

    from fresing_render.core import car_park_cars
    for name in car_park_cars.SIZES:
        yield "parked", "parked_" + name, ("near", "far"), parked
    for name in CLASSES:
        yield "crane", name, (*QUALITY, "view"), lifting
    for name in workshop_crane.KINDS:
        yield "workshop", name, ("normal", "view"), workshop
    for name in surroundings.PROPS:
        levels = [k.lower() for k in props_detail.LODS]
        if name in props_detail.CLOSE:
            levels.append("close")
        if name == "PERSON":
            for pose in props_detail.POSES_IDS:
                for outfit in props_detail.OUTFITS:
                    yield "person", f"PERSON/{pose}/{outfit}", levels, prop
        else:
            yield "prop", name, levels, prop
    for name in (*scatter.KINDS, *plant_sets.plants()):
        levels = [k.lower() for k in plant_shapes.LODS]
        if name in plant_close.READY:
            levels.append("close")
        yield "plant", name, levels, plant
    for name in building_kinds.kinds():
        yield "house", name, building_draw.LEVELS, house
    for d in boats.designs_of(offered=False):
        yield "boat", d.id, ("near", "light", "far", "close") if d.frame else ("near", "light", "far"), boat

    from fresing_render.core import vehicles as v
    for d in v.designs_of(offered=False):
        levels = ["near", "light", "far"]
        if d.frame is not None:
            levels.append("close")
            if v.spec.can_be_full(v.new(d.kind, design=d.id)):
                levels.append("full")
        yield v.get(d.kind).group, d.id, levels, vehicle


COLUMNS = ("kind", "model", "level", "triangles", "stored", "bytes", "MB", "shapes", "parts", "seconds")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", nargs="+", help="kind or design ids")
    parser.add_argument("--level", help="limit to one detail level")
    parser.add_argument("--cache", help="reuse a scratch cache, otherwise start empty")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        args.cache = args.cache or tmp
        measure(parser, args)


def measure(parser, args):
    if args.cache:
        Path(args.cache).mkdir(exist_ok=True, parents=True)
    rows = []
    for kind, name, levels, make in catalogue():
        if args.only and not {kind, name}.intersection(args.only):
            continue
        for level in levels:
            if args.level and args.level != level:
                continue
            print(kind, name, level, file=sys.stderr, flush=True)
            start = time.perf_counter()
            drawn, stored, memory, shapes, parts = count(make(name, level, args.cache))
            result = drawn, stored, memory, memory / 1e6, shapes, parts
            rows.append((kind, name, level, *result, round(time.perf_counter() - start, 4)))
            if args.output:
                with args.output.open("w", newline="") as out:
                    write(rows, out)
    if not rows:
        parser.error("No such models")
    if not args.output:
        write(rows, sys.stdout)


def write(rows, out):
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(COLUMNS)
    writer.writerows(sorted(rows, key=lambda row: -row[3]))


if __name__ == "__main__":
    main()
