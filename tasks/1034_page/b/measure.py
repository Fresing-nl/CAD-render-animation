"""Evaluate the actual generated mesh, including modifiers, curves and lettering."""

import json
import time

import bpy
import numpy as np

from make import parts
from studio import HERE, build, views


def evaluate():
    dg = bpy.context.evaluated_depsgraph_get()
    for obj in parts:
        if obj.hide_render:
            continue
        o = obj.evaluated_get(dg)
        d = o.to_mesh()
        d.calc_loop_triangles()
        v = np.empty((len(d.vertices), 3), dtype=np.float32)
        d.vertices.foreach_get("co", v.ravel())
        f = np.empty((len(d.loop_triangles), 3), dtype=np.int32)
        d.loop_triangles.foreach_get("vertices", f.ravel())
        t = np.array(o.matrix_world, dtype=np.float32)
        yield obj.name.split(".")[0], v @ t[:3, :3].T + t[:3, 3], f
        o.to_mesh_clear()


def dimensions(name, geo):
    def cloud(key=None):
        return np.vstack([v for k, v, _ in geo if key is None or k == key])

    def spans(k=None):
        return np.ptp(cloud(k), axis=0).tolist()

    if name == "radio":
        return dict(zip(("width", "depth", "height"), zip(spans("Case"), (124, 190, 38))))
    if name == "chair":
        v = cloud("Board")
        return dict(
            width=(spans()[0], 390),
            height=(spans()[2], 790),
            depth=(spans()[1], 400),
            seat=(float(v[:, 2].max()), 450),
            boards=(spans("Board")[1], 280),
        )
    if name == "bike":
        axles = [v.mean(axis=0) for k, v, _ in geo if k == "Barrel"]
        return dict(
            wheelbase=(float(np.linalg.norm(axles[0] - axles[1])), 1131), tyre=(spans("Tyre")[2], 700)
        )
    if name == "grill":
        return dict(width=(spans()[0], 635), diameter=(spans("Lid")[0], 570), height=(spans()[2], 1000))
    if name == "gloves":
        v, f = next((v, f) for k, v, f in geo if k == "Gauntlet")
        # Undo the display angle to measure along the pattern grain.
        c, s = np.cos(0.087), np.sin(0.087)
        a = v.copy()
        a[:, 0] += 96
        a[:, :2] = a[:, :2] @ np.array([[c, s], [-s, c]])
        # Flat width is half of the section perimeter at the broad palm station.
        # Pair crossings of each triangle in its own row, independent of winding.
        y = 14
        points = a[f]
        count = (points[:, :, 1] > y).sum(axis=1)
        tri = points[(count > 0) & (count < 3)]
        nxt = np.roll(tri, -1, axis=1)
        crossed = (tri[:, :, 1] > y) != (nxt[:, :, 1] > y)
        edges = tri[crossed]
        delta = nxt[crossed] - edges
        sections = edges + delta * ((y - edges[:, 1]) / delta[:, 1])[:, None]
        flat = np.linalg.norm(sections[::2] - sections[1::2], axis=1).sum() / 2
        return dict(length=(float(np.ptp(a[:, 1])), 260), palm=(float(flat), 132.5))
    if name == "bag":
        return dict(zip(("length", "width", "height"), zip(spans("Barrel"), (470, 230, 216))))
    raise KeyError(name)


def benchmark():
    stats = {}
    for name in views:
        rows = stats[name] = []
        for lod in range(3):
            before = time.perf_counter()
            build(name, lod)
            geo = list(evaluate())
            elapsed = time.perf_counter() - before
            triangles = sum(len(f) for _, v, f in geo)
            # float32 position + vertex normal, int32 indices, uint16 material per triangle
            size = sum(v.nbytes * 2 + f.nbytes + len(f) * 2 for _, v, f in geo)
            assert all(np.isfinite(v).all() for _, v, f in geo)
            rows.append(
                dict(
                    triangles=triangles,
                    bytes=size,
                    seconds=round(elapsed, 3),
                    sizes=dimensions(name, geo),
                )
            )
            print(
                name,
                lod,
                triangles,
                size,
                round(elapsed, 2),
                rows[-1]["sizes"] if not lod else "",
                flush=True,
            )
    (HERE / "cost.json").write_text(json.dumps(stats, indent=2) + "\n")


if __name__ == "__main__":
    benchmark()
