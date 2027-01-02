"""Measure the default catalogue against Near, using the same arrays as Blender.

    ~/venv/bin/python tools/vehicle_levels.py /path/to/scratch [design ...]
Writes one JSON result per design. Repeat with the same folder to reuse bakes.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

import bpy  # noqa: F401 - provides mathutils
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fresing_render.core.boats import bake as ships, ship_frame, spec as water
from fresing_render.core.vehicles import assembly, bake, spec as road, thin


def _contact(points, axles):
    """Lowest used vertex below each road wheel, excluding lifted axles."""
    V = np.concatenate(points)
    heights = []
    for a in axles:
        if a["up"] > a["r"] + .001:
            continue
        for side in a["wheels"]:
            y = a["y"] if side == "L" else -a["y"]
            under = (abs(V[:, 0] - a["x"]) <= .45 * a["r"]) & (abs(V[:, 1] - y) <= .6 * a["w"])
            heights.append(round(float(V[under, 2].min()) * 1000, 2) if under.any() else None)
    return heights


def modules(sp, d, folder, contact):
    if not d.frame:
        data = bake.cached(sp, folder)
        for key in ("near", "distant"):
            a = data[key]
            contact[key] = _contact([a["V"][np.unique(a["T"])]], data["meta"]["axles"])
        yield data["near"], data["distant"], 1
        return
    layout = d.frame.layout(sp)
    w = assembly.put_together(d.frame.drawn(sp, False).pieces(), layout.axle_list(), layout.size(), *d.frame.limits, folder)
    if road.get(d.kind).group != "rail" and w.meta["axles"]:
        for key in ("near", "distant"):
            points = []
            for r in w.rows["body"]:
                a = w.shapes[r.shape].data.get(key)
                if a is None:
                    continue
                V = a["V"][np.unique(a["T"])] * [*r.turn, 1.]
                if r.rot:
                    V = V @ np.asarray(r.rot).reshape(3, 3).T
                points.append(V + r.at)
            contact[key] = _contact(points, w.meta["axles"])
    for shape in w.shapes.values():
        data = shape.data
        if "near" in data:
            assert data["meta"]["names"]["near"] == data["meta"]["names"]["distant"]
            yield data["near"], data["distant"], sum(r.shape == shape.key for r in w.rows["body"])


def afloat(sp, d, folder):
    layout = d.frame.layout(sp)
    pieces = layout.pieces()

    def count(p, q):
        data = ships.piece(p, "near", q, folder)
        return sum(len(a["T"]) for k, a in data.items() if k != "meta")

    more = ship_frame.share(pieces, "near", count, layout.type.whole)
    units = {}
    for p in pieces:
        a, b = [ships.piece(p, level, more, folder) for level in ("near", "distant")]
        assert a["meta"]["names"] == b["meta"]["names"]
        for key in a.keys() - {"meta"}:
            yield a[key], b[key], 1
        for i, own, points in a["meta"]["many"]:
            key = i, json.dumps(own, sort_keys=True)
            units[key] = units.get(key, 0) + len(points) // 4
    for (i, own), n in units.items():
        p = ship_frame.unit(i, json.loads(own))
        a, b = [ships.piece(p, level, 1., folder) for level in ("near", "distant")]
        if "body" in a:
            yield a["body"], b["body"], n


def check(s, d, folder):
    sp = s.new(d.kind, design=d.id)
    near = distant = lamps = 0
    off, bottom = [], 0.
    contact = {}
    parts = afloat(sp, d, folder) if s == water else modules(sp, d, folder, contact)
    for a, b, copies in parts:
        expected = thin.fewer(a, measure=off)
        assert all(np.array_equal(v, b[k]) for k, v in expected.items())
        assert np.isfinite(b["V"]).all()
        for key in ("mat", "zone", "lamp"):
            if key in a:
                assert set(a[key]) == set(b[key]), key
        for key in ("V", "N"):
            x, y = [m[key][m["T"][m["lamp"] != 0]] for m in (a, b)]
            assert np.array_equal(x, y), "lamp geometry"
        low = [float(m["V"][m["T"], 2].min()) for m in (a, b)]
        bottom = max(bottom, abs(low[0] - low[1]))
        near += copies * len(a["T"])
        distant += copies * len(b["T"])
        lamps += copies * int(np.count_nonzero(a["lamp"]))
    assert near and 0 < distant <= near
    return dict(near=near, distant=distant, lamps=lamps, mm=1000 * max(off), bottom=1000 * bottom, wheels=contact)


def validate(result):
    """Report a failure even when two matching meshes both miss the road."""
    assert result["mm"] <= 50, "outline more than 5 cm from Near"
    assert result["bottom"] < .01, "bottom moved"
    wheels = result["wheels"]
    if wheels:
        assert wheels["near"] == wheels["distant"], "wheel contact changed"
        assert all(h is not None and h <= 0 for h in wheels["near"]), "wheel off the road"


def main():
    root = Path(sys.argv[1])
    root.mkdir(exist_ok=True, parents=True)
    for s in (road, water):
        for d in s._DESIGNS.values():
            if sys.argv[2:] and d.id not in sys.argv[2:]:
                continue
            path = root / (d.id + ".json")
            print(d.id, flush=True)
            result = check(s, d, str(root / "cache"))
            path.write_text(json.dumps(result), encoding="utf-8")
            validate(result)


if __name__ == "__main__":
    main()
