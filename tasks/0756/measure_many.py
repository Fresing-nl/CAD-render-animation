"""Study 0756 "Many": 100 / 1,000 / 10,000 map buildings on one terrain – time and memory. Pure Python + NumPy, no
Blender. Web machine. Each (path, N) runs in a fresh process (its peak memory is its own).

    PYTHONPATH=. ~/venv/bin/python tasks/0756/measure_many.py all <scratch dir>     # every run, then many_numbers.json
    PYTHONPATH=. ~/venv/bin/python tasks/0756/measure_many.py all <scratch dir> --only mass   # the others' results
                                                                     # read back from <scratch dir>/r_<path>_<N>.json
    PYTHONPATH=. ~/venv/bin/python tasks/0756/measure_many.py run <path> <N> <scratch dir>

Paths:
  stamps   – today's: one ``workshop_site.BuildingStamp`` per building (built directly, no workshop)
  mass     – the prototype ``core/site_mass.MassStamp``: every footprint in ONE stamp
  workshop – every map building as a workshop building: ``add_building`` + ``buildings(ws)`` + ``site_stamps(ws)``

The terrain: 2,048 m x 2,048 m at 1 m (``Terrain.new(2000, 2000, step=1.0)``: 2049 x 2049 = 4.2 M points, 1,024
tiles – above POINT_BUDGET, so it warns), ``hills(amp=8, scale=200, keep_flat=0)``. Buildings: invented rectangles,
sides 6–20 m, any turn, on a jittered grid over 1,960 m (spacing 196 / 62 / 19.6 m for 100 / 1,000 / 10,000 – the
densest overlaps now and then), level = the mean ground at its corners, its stamp's z = level − 0.15.
"""
import json
import math
import os
import platform
import resource
import subprocess
import sys
import time
import tracemalloc

import numpy as np

from fresing_render.core import terrain as T
from fresing_render.core import workshop_site as S
from fresing_render.core import site_mass as M

SIZE = 1960.0
CAP_ONE_BY_ONE = 150.0      # s: one-by-one adds stop here; the rest is put on as a load would (tile by tile)
CAP_WORKSHOP = 180.0        # s: add_building stops here
HERE = os.path.dirname(os.path.abspath(__file__))


def rss_mb() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0


def footprints(n: int, seed: int = 7):
    """n rectangles: (corners, middle, turn in degrees, sides)."""
    rng = np.random.default_rng(seed)
    g = int(math.ceil(math.sqrt(n)))
    sp = SIZE / g
    out = []
    for k in range(n):
        i, j = k % g, k // g
        cx = -SIZE / 2 + (i + 0.5) * sp + rng.uniform(-0.25, 0.25) * sp
        cy = -SIZE / 2 + (j + 0.5) * sp + rng.uniform(-0.25, 0.25) * sp
        w, d = rng.uniform(6.0, 20.0, 2)
        a = rng.uniform(0.0, math.pi)
        c, s = math.cos(a), math.sin(a)
        pts = tuple((float(cx + c * x - s * y), float(cy + s * x + c * y))
                    for x, y in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)))
        out.append((pts, (float(cx), float(cy)), math.degrees(a), (float(w), float(d))))
    return out, sp


def terrain():
    t0 = time.perf_counter()
    t = T.Terrain.new(2000.0, 2000.0, step=1.0)
    t.hills(amp=8.0, scale=200.0, keep_flat=0.0)
    return t, time.perf_counter() - t0


def levels(t, fps):
    xs = np.array([[p[0] for p in f[0]] for f in fps])
    ys = np.array([[p[1] for p in f[0]] for f in fps])
    return [float(v) - S.STEP_DOWN for v in t.height(xs, ys).mean(axis=1)]


def best(f, n=3):
    ts = []
    for _ in range(n):
        t0 = time.perf_counter()
        f()
        ts.append(time.perf_counter() - t0)
    return min(ts)


def run(path: str, n: int, scratch: str) -> dict:
    r = {"path": path, "n": n}
    fps, sp = footprints(n)
    r["spacing_m"] = round(sp, 1)
    if path == "workshop":
        return run_workshop(fps, r)
    t, r["terrain_s"] = terrain()
    r["points"] = t.points
    r["tiles"] = len(t.tile_ids())
    r["warning"] = bool(t.warning())
    t.take_dirty()
    r["rss_terrain_mb"] = round(rss_mb())
    zs = levels(t, fps)

    # the stamps' own data (Python objects + the mass's index), tracemalloc
    tracemalloc.start()
    t0 = time.perf_counter()
    if path == "stamps":
        sts = [S.BuildingStamp(polys=(f[0],), z=z, reach=0.15 + S.MARGIN, id=f"b{k}") for k, (f, z) in
               enumerate(zip(fps, zs))]
        for st in sts:
            T._checked(st)
    else:
        mass = M.MassStamp(polys=tuple(f[0] for f in fps), levels=tuple(zs))
        T._checked(mass)
    r["build_data_s"] = round(time.perf_counter() - t0, 3)
    r["data_mb"] = round(tracemalloc.get_traced_memory()[0] / 1e6, 2)
    tracemalloc.stop()

    # A. putting them on the terrain
    if path == "stamps":
        t0 = time.perf_counter()
        done = 0
        last = []
        for st in sts:
            a = time.perf_counter()
            t.add_stamp(st)
            last.append(time.perf_counter() - a)
            done += 1
            if time.perf_counter() - t0 > CAP_ONE_BY_ONE:
                break
        r["add_one_by_one_s"] = round(time.perf_counter() - t0, 2)
        r["add_one_by_one_done"] = done
        r["add_last_100_ms_each"] = round(1000 * float(np.mean(last[-100:])), 2)
        if done < n:                                     # the rest without working anything out
            t.stamps.extend(sts[done:])
        # add_stamp's own id search: one call at N stamps
        probe = S.BuildingStamp(polys=(((5000.0, 5000.0), (5001.0, 5000.0), (5001.0, 5001.0)),), id="probe")
        r["add_stamp_id_search_ms"] = round(1000 * best(lambda: any(s.id == probe.id for s in t.stamps)), 3)
    else:
        t0 = time.perf_counter()
        t.add_stamp(mass)
        r["add_all_s"] = round(time.perf_counter() - t0, 2)
    t.take_dirty()

    # B. the heights worked out the first time – tile by tile, every tile once
    t0 = time.perf_counter()
    t.refresh_areas([t.rect])
    r["first_h_tiles_s"] = round(time.perf_counter() - t0, 2)
    t.take_dirty()
    np.save(os.path.join(scratch, f"h_{path}_{n}.npy"), t.h)
    np.save(os.path.join(scratch, f"s1_{path}_{n}.npy"), t.shares[1])
    r["rss_after_first_h_mb"] = round(rss_mb())

    # C. as a load does it today: from_store -> Terrain.__post_init__ -> _refresh of the WHOLE area in one window
    t0 = time.perf_counter()
    text = T.store_text(t)
    r["store_s"] = round(time.perf_counter() - t0, 2)
    r["store_mb"] = round(len(text) / 1e6, 2)
    if path == "mass" or n <= 100:
        t0 = time.perf_counter()
        t2 = T.from_store(text)
        r["load_s"] = round(time.perf_counter() - t0, 2)
        r["load_same_h"] = bool(np.array_equal(t2.h, t.h))
        del t2
    else:                                                # every stamp over all 4.2 M points: N x one stamp's cost
        X, Y = t.grid(t.whole())
        H = t.base.astype(np.float64)
        Wb = t.paint.astype(np.float64)
        one = []
        for st in t.stamps[:2]:
            a = time.perf_counter()
            st.shape(X, Y, H)
            st.paint(X, Y, Wb)
            one.append(time.perf_counter() - a)
        del X, Y, H, Wb
        r["load_one_stamp_whole_area_s"] = round(float(np.mean(one)), 2)
        r["load_projected_s"] = round(float(np.mean(one)) * n)
    del text
    r["rss_after_load_mb"] = round(rss_mb())

    # D. one building moved 3 m / 2 m afterwards (5 different ones, the time of each)
    moves = []
    tiles = []
    for k in np.linspace(0, n - 1, 5).astype(int):
        P = tuple((x + 3.0, y + 2.0) for x, y in fps[k][0])
        a = time.perf_counter()
        if path == "stamps":
            t.move_stamp(f"b{k}", polys=(P,))
        else:
            M.move_one(t, mass.id, int(k), poly=P)
        moves.append(time.perf_counter() - a)
        tiles.append(len(t.take_dirty()))
    r["move_one_ms"] = [round(1000 * v, 1) for v in moves]
    r["move_one_tiles"] = tiles

    # E. reading: height_fine on a vehicle's 4 m x 4 m at 5 cm (6,561 points) beside a building; keep (plants, reach
    #    2 m) on 10,000 points spread over the map
    cx, cy = fps[n // 2][1]
    gx, gy = np.meshgrid(np.linspace(cx - 2, cx + 2, 81), np.linspace(cy + 4, cy + 8, 81))
    r["height_fine_vehicle_ms"] = round(1000 * best(lambda: t.height_fine(gx, gy), 2), 1)
    rng = np.random.default_rng(3)
    kx, ky = rng.uniform(-SIZE / 2, SIZE / 2, 10_000), rng.uniform(-SIZE / 2, SIZE / 2, 10_000)
    r["keep_10k_points_ms"] = round(1000 * best(lambda: t.keep(kx, ky, 2.0), 1), 1)
    r["rss_peak_mb"] = round(rss_mb())
    return r


def run_workshop(fps, r) -> dict:
    from fresing_render.core import workshop as W
    ws = W.Workshop()
    kinds = ("shed", "store", "office")
    t0 = time.perf_counter()
    done = 0
    last = []
    for k, f in enumerate(fps):
        a = time.perf_counter()
        S.add_building(ws, kinds[k % 3], at=f[1], turn=f[2])
        last.append(time.perf_counter() - a)
        done += 1
        if time.perf_counter() - t0 > CAP_WORKSHOP:
            break
    r["add_building_s"] = round(time.perf_counter() - t0, 2)
    r["add_building_done"] = done
    r["add_building_last_100_ms_each"] = round(1000 * float(np.mean(last[-100:])), 1)
    t0 = time.perf_counter()
    bs = S.buildings(ws)
    r["buildings_s"] = round(time.perf_counter() - t0, 2)
    r["buildings_found"] = len(bs)
    t0 = time.perf_counter()
    st = S.site_stamps(ws, 1.0)
    r["site_stamps_s"] = round(time.perf_counter() - t0, 2)
    r["site_stamps"] = len(st)
    t0 = time.perf_counter()
    text = json.dumps(W.to_data(ws))
    r["to_data_s"] = round(time.perf_counter() - t0, 2)
    r["workshop_json_mb"] = round(len(text) / 1e6, 2)
    r["rss_peak_mb"] = round(rss_mb())
    return r


def machine() -> dict:
    model = ""
    try:
        for line in open("/proc/cpuinfo"):
            if line.startswith("model name"):
                model = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    return {"cpu": model, "cores": os.cpu_count(), "python": platform.python_version(), "numpy": np.__version__,
            "ram_gb": round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2 ** 30, 1)}


def compare(scratch: str, n: int) -> dict | None:
    a, b = os.path.join(scratch, f"h_stamps_{n}.npy"), os.path.join(scratch, f"h_mass_{n}.npy")
    if not (os.path.exists(a) and os.path.exists(b)):
        return None
    ha, hb = np.load(a), np.load(b)
    sa, sb = np.load(os.path.join(scratch, f"s1_stamps_{n}.npy")), np.load(os.path.join(scratch, f"s1_mass_{n}.npy"))
    fps, _ = footprints(n)
    t = T.Terrain.new(2000.0, 2000.0, step=1.0)
    cover = np.zeros(t.shape, np.int32)                  # how many buildings' grown boxes reach each point
    g = max(S.SLOPE + 0.15 + S.MARGIN, 0.15 + S.GRAVEL + 0.6, 0.15 + S.MARGIN + 1.0)
    for f in fps:
        xs, ys = [p[0] for p in f[0]], [p[1] for p in f[0]]
        win = t.window(min(xs) - g, min(ys) - g, max(xs) + g, max(ys) + g)
        if win is not None:
            cover[win] += 1
    d = np.abs(ha.astype(np.float64) - hb)
    one = cover == 1
    return {"h_max_diff_m": float(d.max()), "h_mean_diff_m": float(d.mean()),
            "h_max_diff_one_building_m": float(d[one].max()) if one.any() else 0.0,
            "points_reached_by_two_or_more": int((cover >= 2).sum()),
            "gravel_share_max_diff": float(np.abs(sa.astype(np.float64) - sb).max())}


def main():
    if sys.argv[1] == "run":
        path, n, scratch = sys.argv[2], int(sys.argv[3]), sys.argv[4]
        r = run(path, n, scratch)
        with open(os.path.join(scratch, f"r_{path}_{n}.json"), "w") as fh:
            json.dump(r, fh, indent=1)
        print(json.dumps(r))
        return
    scratch = sys.argv[2]
    os.makedirs(scratch, exist_ok=True)
    results = {"machine": machine(), "runs": [], "agree": {}}
    env = dict(os.environ, PYTHONPATH=os.path.dirname(os.path.dirname(HERE)))
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
    for n in (100, 1000, 10000):
        for path in ("mass", "stamps", "workshop"):
            kept = os.path.join(scratch, f"r_{path}_{n}.json")
            if only is not None and path not in only and os.path.exists(kept):
                with open(kept) as fh:
                    results["runs"].append(json.load(fh))
                continue
            t0 = time.perf_counter()
            p = subprocess.run([sys.executable, __file__, "run", path, str(n), scratch], env=env, capture_output=True,
                               text=True, timeout=600)
            wall = time.perf_counter() - t0
            if p.returncode != 0:
                results["runs"].append({"path": path, "n": n, "error": p.stderr[-2000:]})
                print(path, n, "FAILED", p.stderr[-800:], flush=True)
                continue
            r = json.loads(p.stdout.strip().splitlines()[-1])
            r["process_wall_s"] = round(wall, 1)
            with open(os.path.join(scratch, f"r_{path}_{n}.json"), "w") as fh:
                json.dump(r, fh, indent=1)
            results["runs"].append(r)
            print(json.dumps(r), flush=True)
        c = compare(scratch, n)
        if c:
            results["agree"][str(n)] = c
            print(n, c, flush=True)
    with open(os.path.join(HERE, "many_numbers.json"), "w") as fh:
        json.dump(results, fh, indent=1)


if __name__ == "__main__":
    main()
