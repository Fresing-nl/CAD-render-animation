"""Study 0597 W: the numbers of the wake prototype, each into results/<name>.json. Run pinned to one or two cores:

    taskset -c 2 ~/venv/bin/python tasks/0597/wake/measure.py <work folder> [map] [frames] [mesh]

* map     – time to make the passage map (tracks x texel sizes), its size in memory and on disk (EXR float32 /
            float16, ZIP / DWAA), what a coarser picture costs (errors against the exact answer; the 512-wide one of
            the 3D web page), what half floats cost
* frames  – ``scene.frame_set`` (median of 30) of the ship's scene: today's water against round 2 with every channel
            keyed (the map is a still picture: nothing is worked out per frame), and the node counts
* mesh    – how fine the sea's own mesh is beside a boat 25 m from the camera (what a trough can be shaped from)
"""
import json
import os
import statistics
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scenarios  # noqa: E402
import wake2 as W  # noqa: E402

HL = 59.92


def _save(name, data):
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    with open(os.path.join(HERE, "results", name + ".json"), "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1)
    print(name, "->", json.dumps(data)[:400], flush=True)


def _errors(m, rng, n=4000):
    """Errors of the picture read bilinear against the exact answer at random points within 100 m of the track."""
    k = rng.integers(0, len(m.s) - 1, n)
    f = rng.random(n)
    x = m.px[k] + (m.px[k + 1] - m.px[k]) * f + rng.uniform(-100, 100, n) * 0.7
    y = m.py[k] + (m.py[k + 1] - m.py[k]) * f + rng.uniform(-100, 100, n) * 0.7
    _first, last = W.exact(m.px, m.py, m.s, m.t_in, m.t_out, m.pu, x, y, reach=m.reach, pa=m.pa)
    d, T, s, U = m.read(x, y)
    ok = np.isfinite(last[:, 0]) & (np.abs(last[:, 0]) < 100.0)
    ed, es = np.abs(d - last[:, 0])[ok], np.abs(s - last[:, 2])[ok]
    return {"points": int(ok.sum()), "d_m_median": round(float(np.median(ed)), 4), "d_m_p99": round(float(np.percentile(ed, 99)), 3),
            "s_m_median": round(float(np.median(es)), 4), "s_m_p99": round(float(np.percentile(es, 99)), 3)}


def map_numbers(work):
    import scene2 as S2
    import shader2
    S2.start()
    out = {"threads": "pinned by taskset", "tracks": {}}
    tracks = {"straight 10 min at 10 kn (3.1 km)": scenarios.straight(HL, 10.0, 600.0),
              "turn (1.3 km, a stop)": scenarios.turn(HL), "circle (2.2 km, crosses itself)": scenarios.circle(HL)}
    rng = np.random.default_rng(1)
    for name, tr in tracks.items():
        sx, sy = tr.stern(HL)
        rows = {}
        for texel in (1.0, 2.0, 4.0):
            times = []
            for _ in range(3):
                m = W.passage_map(tr.t, sx, sy, tr.u, texel=texel)
                times.append(m.seconds)
            row = dict(m.info, seconds=round(statistics.median(times), 3), errors=_errors(m, rng))
            if texel in (1.0, 2.0):
                files = {}
                for depth, codec in (("32", "ZIP"), ("16", "ZIP"), ("16", "DWAA")):
                    t0 = time.perf_counter()
                    paths = shader2.write_map(m, os.path.join(work, "maps", "measure"), f"m{int(texel)}", depth, codec)
                    files[f"float{depth} {codec}"] = {"MB": round(sum(os.path.getsize(p) for p in paths) / 1e6, 2),
                                                      "write_s": round(time.perf_counter() - t0, 2)}
                row["exr"] = files
            rows[f"texel {texel:g} m"] = row
        if name.startswith("straight"):                       # the web page's small one: 512 texels along 3.4 km
            texel = (sx.max() - sx.min() + 2 * (W.REACH + 4)) / 500.0
            m = W.passage_map(tr.t, sx, sy, tr.u, texel=texel, step=2.0)
            rows["512 wide (texel %.1f m)" % texel] = dict(m.info, errors=_errors(m, rng))
        out["tracks"][name] = rows
    # half floats: the arc length and the time at 3 km / 600 s
    s = np.linspace(0.0, 3086.0, 200001)
    out["half_float_step_m_at_3km"] = round(float(np.abs(s.astype(np.float16).astype(float) - s).max()), 2)
    out["float32_step_m_at_3km"] = float(np.spacing(np.float32(3086.0)))
    out["kelvin_wavelength_m_at_10kn"] = round(2 * np.pi * (10 * W.KNOT) ** 2 / W.G, 1)
    _save("map", out)


def frame_numbers(work):
    import bpy
    import scene2 as S2
    import shader2
    out = {}
    for mode in ("today", "round2"):
        sc = S2.prepared_ship(work)
        hl = S2.layout(sc)["hl"]
        tr = scenarios.turn(hl)
        row = {}
        m = None
        if mode == "round2":
            sx, sy = tr.stern(hl)
            m = W.passage_map(tr.t, sx, sy, tr.u, texel=1.0, extend=2 * hl)
            cfg = S2.round2_cfg(sc, m, os.path.join(work, "maps"), "turn", moving=True)
            t0 = time.perf_counter()
            mat = shader2.install(sc, cfg)
            row["install_s"] = round(time.perf_counter() - t0, 1)
        else:
            mat = shader2.sea_object(sc).data.materials[0]
        row["nodes"] = shader2.node_counts(mat)
        ship = S2.Ship(sc)
        sc.render.fps, sc.render.fps_base = 24, 1.0
        frames = list(range(1, 24 * 60, 12))
        ship.key(tr, m, frames, lambda f: 100.0 + f / 24.0)
        sc.frame_start, sc.frame_end = frames[0], frames[-1]
        times = []
        for f in range(200, 260):
            t0 = time.perf_counter()
            sc.frame_set(f)
            bpy.context.view_layer.update()
            times.append(time.perf_counter() - t0)
        times = times[30:]
        row["frame_set_ms_median_of_30"] = round(1000 * statistics.median(times), 2)
        row["frame_set_ms_min_max"] = [round(1000 * min(times), 2), round(1000 * max(times), 2)]
        out[mode] = row
    out["note"] = "the demo ship's scene (North Sea type, Low sea detail), the ship on one keyed empty in both"
    _save("frames", out)


def mesh_numbers(work):
    import bpy
    import fast
    import scene2 as S2
    import shader2
    sc, _notes = fast.open_boat(work, "rib")
    fast.view(sc, "quarter")
    bpy.context.view_layer.update()
    sea = shader2.sea_object(sc)
    dg = bpy.context.evaluated_depsgraph_get()
    me = sea.evaluated_get(dg).to_mesh()
    v = np.zeros(len(me.vertices) * 3)
    me.vertices.foreach_get("co", v)
    mw = np.array(sea.matrix_world)
    v = v.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
    e = np.zeros(len(me.edges) * 2, int)
    me.edges.foreach_get("vertices", e)
    e = e.reshape(-1, 2)
    mid, ln = (v[e[:, 0]] + v[e[:, 1]]) / 2, np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1)
    cam = np.array(sc.camera.matrix_world.translation)
    out = {"vertices": int(len(v)), "camera_m_from_transom": round(float(np.hypot(cam[0], cam[1])), 1), "edges_m": {}}
    for x0, x1 in ((-4, 0), (-12, -4), (-30, -12), (-60, -30)):
        sel = (mid[:, 0] > x0) & (mid[:, 0] < x1) & (np.abs(mid[:, 1]) < 3)
        out["edges_m"][f"{-x1}-{-x0} m behind the transom"] = {"median": round(float(np.median(ln[sel])), 2),
                                                             "max": round(float(ln[sel].max()), 2)}
    hull = fast.boat_hull(sc, "rib")
    U = fast.KNOTS * W.KNOT
    fr = float(hull.froude(U))
    out["trough"] = {"length_m": round((W.TROUGH_LEN[0] + W.TROUGH_LEN[1] * fr) * hull.hb, 1), "width_m": round(2 * hull.hb, 2),
                     "depth_m": round(W.TROUGH_DEPTH * hull.hb, 2), "rooster_height_m": round(W.ROOSTER[0] * hull.hb, 2),
                     "rooster_width_sigma_m": round(W.ROOSTER[3] * hull.hb, 2), "froude": round(fr, 2)}
    _save("fast_mesh", out)


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.endswith(".py")]
    work = os.path.abspath(a[0])
    what = a[1:] or ["map", "frames", "mesh"]
    if "map" in what:
        map_numbers(work)
    if "frames" in what:
        frame_numbers(work)
    if "mesh" in what:
        mesh_numbers(work)
