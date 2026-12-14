"""Prep 0629: the road core's costs and checks on the 260 m site (no Blender). Run from the repository's root on the
prep branch ``prep/0629-roads``:

    ~/venv/bin/python tasks/0629_prep/measure_core.py

Writes tasks/0629_prep/data/core.json. Measured: adding a road (fit + stamp), dragging a point (fit + move), a brush
dab beside it, the stroke-end refit, how many tiles a change marks (the stamp's one bounds box against the corridor's
own tiles), height_fine on 1 M points, the ground mesh against the road's exact surface under the ribbon (how much
LIFT the ribbon needs), the same calls bit for bit, the store's size.
"""
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.getcwd())
from fresing_render.core import roads as R      # noqa: E402
from fresing_render.core import terrain as T    # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PTS = [(-125, -52), (-80, -42), (-40, -26), (-14, -18), (14, -16), (40, -24), (70, -40), (125, -48)]
DIAG = [(-120, -120), (-60, -50), (0, 0), (60, 70), (120, 120)]


def site():
    t = T.Terrain.new(260, 260)
    t.hills(amp=10, scale=70, seed=3, keep_flat=25)
    t.add_stamp(T.Pad(rect=(-10, -8, 10, 8), z=0.0, id="pad"))
    t.take_dirty()
    return t


def timed(fn, n=5):
    best = 1e9
    for _ in range(n):
        t0 = time.perf_counter()
        out = fn()
        best = min(best, time.perf_counter() - t0)
    return best, out


def corridor_tiles(t, road):
    ln = road.line()
    r = road.outer + road.reach + 1.0
    tiles = set()
    for x, y in ln.xy[::8]:
        win = t.window(x - r, y - r, x + r, y + r)
        if win is not None:
            tiles |= t._tiles_of(win)
    return tiles


def main():
    out = {}
    t = site()
    out["site_points"] = t.points

    def add():
        u = site()
        R.add(u, R.new("road", PTS, id="r"))
        return u
    out["add_road_s"], u = timed(add, 3)
    out["add_road_s"] -= timed(site, 3)[0]
    road = u.stamp("r")
    out["road_length_m"] = round(road.line().length, 1)
    out["levels"] = len(road.levels)
    out["reach_m"] = road.reach
    u.take_dirty()
    pts2 = list(PTS)
    pts2[3] = (-14, -10)
    tm0 = time.perf_counter()
    R.move(u, "r", points=tuple(pts2))
    out["drag_point_s"] = time.perf_counter() - tm0
    out["drag_dirty_tiles"] = len(u.take_dirty())
    out["tiles_total"] = len(u.tile_ids())
    tm0 = time.perf_counter()
    R.move(u, "r", refit=False, width=7.5)
    out["width_change_no_refit_s"] = time.perf_counter() - tm0
    u.take_dirty()

    # a dab beside the road (banks follow), then the stroke-end refit
    ln = road.line()
    i = len(ln.s) // 3
    nx, ny = -ln.t[i, 1], ln.t[i, 0]
    px, py = ln.xy[i] + np.array([nx, ny]) * (road.outer + 4.0)
    out["dab_beside_s"], _ = timed(lambda: u.dab("raise", px, py, 5.0, 0.2), 5)
    out["dab_far_s"], _ = timed(lambda: u.dab("raise", 100, 100, 5.0, 0.2), 5)
    tm0 = time.perf_counter()
    out["stroke_end_refit"] = R.fit_stale(u)
    out["stroke_end_refit_s"] = time.perf_counter() - tm0

    # one bounds box against the corridor's own tiles: a diagonal road
    d = site()
    R.add(d, R.new("road", DIAG, id="d"))
    d.take_dirty()
    rd = d.stamp("d")
    tm0 = time.perf_counter()
    R.move(d, "d", refit=False, width=7.5)
    out["diag_move_s"] = time.perf_counter() - tm0
    out["diag_dirty_tiles"] = len(d.take_dirty())
    out["diag_corridor_tiles"] = len(corridor_tiles(d, rd))

    # height_fine 1 M points near the road
    rng = np.random.default_rng(1)
    s = rng.uniform(0, ln.length, 1_000_000)
    o = rng.uniform(-15, 15, 1_000_000)
    cx, cy = np.interp(s, ln.s, ln.xy[:, 0]), np.interp(s, ln.s, ln.xy[:, 1])
    tx, ty = np.interp(s, ln.s, ln.t[:, 0]), np.interp(s, ln.s, ln.t[:, 1])
    X, Y = cx - ty * o, cy + tx * o
    out["height_fine_1M_s"], _ = timed(lambda: u.height_fine(X, Y), 1)
    out["locate_1M_s"], _ = timed(lambda: u.stamp("r").locate(X, Y), 1)

    # the ground's quads against the road's exact surface under the ribbon (both diagonals of every quad)
    road = u.stamp("r")
    s = rng.uniform(5, ln.length - 5, 200_000)
    o = rng.uniform(-road.half, road.half, 200_000)
    ln = road.line()
    cx, cy = np.interp(s, ln.s, ln.xy[:, 0]), np.interp(s, ln.s, ln.xy[:, 1])
    tx, ty = np.interp(s, ln.s, ln.t[:, 0]), np.interp(s, ln.s, ln.t[:, 1])
    X, Y = cx - ty * o, cy + tx * o
    ss, oo, aa, nn = road.locate(X, Y)
    exact = road.section(ss, oo)
    i, j, fu, fv = u._fidx(X, Y)
    h = u.h
    z00, z10, z01, z11 = h[j, i], h[j, i + 1], h[j + 1, i], h[j + 1, i + 1]
    tri_a = np.where(fu >= fv, z00 + (z10 - z00) * fu + (z11 - z10) * fv, z00 + (z11 - z01) * fu + (z01 - z00) * fv)
    tri_b = np.where(fu + fv <= 1, z00 + (z10 - z00) * fu + (z01 - z00) * fv,
                     z11 + (z01 - z11) * (1 - fu) + (z10 - z11) * (1 - fv))
    ground = np.maximum(tri_a, tri_b)
    out["ground_over_road_max_mm"] = round(float((ground - exact).max()) * 1000, 2)
    out["ground_over_road_p999_mm"] = round(float(np.quantile(ground - exact, 0.999)) * 1000, 2)
    out["lift_mm"] = R.LIFT * 1000
    m = R.mesh(road, R.roads(u))
    out["ribbon_vertices"] = int(len(m["co"]))
    out["ribbon_faces"] = int(len(m["faces"]))
    out["mesh_s"], _ = timed(lambda: R.mesh(road, R.roads(u)), 3)

    # the same calls, the same ground
    a, b = site(), site()
    R.add(a, R.new("road", PTS, id="r"))
    R.add(b, R.new("road", PTS, id="r"))
    out["same_bit_for_bit"] = bool(np.array_equal(a.h, b.h) and np.array_equal(a.shares, b.shares))
    txt = T.store_text(a)
    plain = site()
    out["store_with_road_bytes"] = len(txt)
    out["store_without_bytes"] = len(T.store_text(plain))
    out["road_settings_json_bytes"] = len(json.dumps(a.stamp("r").to_data()))
    out["problems"] = R.problems(a, a.stamp("r"))
    with open(os.path.join(HERE, "data", "core.json"), "w") as f:
        json.dump({k: (round(v, 4) if isinstance(v, float) else v) for k, v in out.items()}, f, indent=1)
    for k, v in out.items():
        print(f"{k}: {round(v, 4) if isinstance(v, float) else v}")


if __name__ == "__main__" and len(sys.argv) == 1:
    main()


def ground_vs_ribbon(kind="street", out=None):
    """The ground faces left visible beside a draped ribbon: how far above the ribbon they come (mm)."""
    t = site()
    road = R.add(t, R.new(kind, PTS, id="r"))
    ln = road.line()
    rng = np.random.default_rng(2)
    n = 300_000
    s = rng.uniform(5, ln.length - 5, n)
    o = rng.uniform(-road.edge, road.edge, n)                    # under the ribbon
    cx, cy = np.interp(s, ln.s, ln.xy[:, 0]), np.interp(s, ln.s, ln.xy[:, 1])
    tx, ty = np.interp(s, ln.s, ln.t[:, 0]), np.interp(s, ln.s, ln.t[:, 1])
    X, Y = cx - ty * o, cy + tx * o
    ribbon = t.height_fine(X, Y) + R.LIFT
    i, j, fu, fv = t._fidx(X, Y)
    h = t.h
    z00, z10, z01, z11 = h[j, i], h[j, i + 1], h[j + 1, i], h[j + 1, i + 1]
    tri_a = np.where(fu >= fv, z00 + (z10 - z00) * fu + (z11 - z10) * fv, z00 + (z11 - z01) * fu + (z01 - z00) * fv)
    tri_b = np.where(fu + fv <= 1, z00 + (z10 - z00) * fu + (z01 - z00) * fv,
                     z11 + (z01 - z11) * (1 - fu) + (z10 - z11) * (1 - fv))
    ground = np.maximum(tri_a, tri_b)
    hid = {}
    for tid in t.tile_ids():
        hid[tid] = R.hidden_faces(t, [road], *tid)
    ox, oy = t.origin
    tx0, ty0 = t.tiles[0], t.tiles[1]
    gi, gj = i, j
    tid_x, tid_y = tx0 + gi // T.TILE, ty0 + gj // T.TILE
    hidden = np.array([hid[(a, b)][jj % T.TILE, ii % T.TILE] for a, b, ii, jj in zip(tid_x, tid_y, gi, gj)])
    over = ground - ribbon
    vis = ~hidden
    res = {"kind": kind, "visible_share_under_ribbon": round(float(vis.mean()), 4),
           "over_all_max_mm": round(float(over.max()) * 1000, 1),
           "over_visible_max_mm": round(float(over[vis].max()) * 1000, 1),
           "over_visible_p999_mm": round(float(np.quantile(over[vis], 0.999)) * 1000, 1),
           "hidden_faces": int(sum(int(v.sum()) for v in hid.values()))}
    print(res)
    return res


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "ribbon":
    res = [ground_vs_ribbon("road"), ground_vs_ribbon("street")]
    with open(os.path.join(HERE, "data", "ribbon.json"), "w") as f:
        json.dump(res, f, indent=1)
