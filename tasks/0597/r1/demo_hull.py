"""Study 0597, piece R, item 8: is the public demo ship (``fresing_render/demo_model/vessel.py``, the bare ship with
her own deck crane – no equipment) a good hull to test the presets' hydrostatics with?

Builds the ship with the demo's own maker (OpenCascade, no Blender), meshes its parts (BRepMesh, 30 mm), and runs
0312's ray hydrostatics (``vessels_proto/presets.py``) on: (a) the lofted hull alone (``vessel.hull_solid``), (b) the
hull as the app imports it – the painted bands HULL BOTTOM / BOOT TOP / HULL / MAIN DECK + skeg and bilge keels as
separate solids that touch, (c) (b) + the deck crane, (d) (b) + everything above the deck. Timed on core 0
(``taskset -c 0``), median of 5 for the hydrostatics of (a). Writes results/demo_hull.json."""
from __future__ import annotations

import json
import math
import os
import statistics
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
from vessels_proto import hulls, presets as P  # noqa: E402
from fresing_render.demo_model import geom as g, vessel as vs  # noqa: E402
from fresing_render.demo_model.params import ShipParams  # noqa: E402

from OCP.BRep import BRep_Tool  # noqa: E402
from OCP.BRepMesh import BRepMesh_IncrementalMesh  # noqa: E402
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED  # noqa: E402
from OCP.TopExp import TopExp_Explorer  # noqa: E402
from OCP.TopLoc import TopLoc_Location  # noqa: E402
from OCP.TopoDS import TopoDS  # noqa: E402

HULL_NAMES = ("HULL BOTTOM", "BOOT TOP", "HULL", "MAIN DECK", "SKEG", "BILGE KEEL")


def mesh(shape, defl=30.0):
    BRepMesh_IncrementalMesh(shape, defl, False, 0.5, True)
    V, F, off = [], [], 0
    ex = TopExp_Explorer(shape, TopAbs_FACE)
    while ex.More():
        f = (getattr(TopoDS, "Face", None) or TopoDS.Face_s)(ex.Current())
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(f, loc)
        if tri is not None:
            tr = loc.Transformation()
            pts = [tri.Node(i).Transformed(tr) for i in range(1, tri.NbNodes() + 1)]
            V.extend((p.X(), p.Y(), p.Z()) for p in pts)
            rev = f.Orientation() == TopAbs_REVERSED
            for i in range(1, tri.NbTriangles() + 1):
                a, b, c = tri.Triangle(i).Get()
                F.append((off + a - 1, off + c - 1, off + b - 1) if rev else (off + a - 1, off + b - 1, off + c - 1))
            off += tri.NbNodes()
        ex.Next()
    return np.array(V) / 1000.0, np.array(F, int)


def closed_edges(F):
    """Share of edges used by exactly two triangles (1.0 = watertight by topology; meshes per face are not joined, so
    a CAD mesh shows its face seams as open edges)."""
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1)
    _, cnt = np.unique(e, axis=0, return_counts=True)
    return float((cnt == 2).mean())


def ray_hits_signed(verts, faces, step=None):
    """0312's vertical rays, but every hit keeps the sign of its face's normal (-1 = the ray goes in going up, +1 =
    out): touching or overlapping solids then still count right (inside = the running sum of -sign > 0)."""
    a, b, c = verts[faces[:, 0]], verts[faces[:, 1]], verts[faces[:, 2]]
    nz = np.cross(b - a, c - a)[:, 2]
    if step is None:
        span = verts[:, :2].max(axis=0) - verts[:, :2].min(axis=0)
        step = max(0.05, float(span.max()) / 250.0)
    lo, hi = verts[:, :2].min(axis=0), verts[:, :2].max(axis=0)
    xs = np.arange(lo[0] + step / 2, hi[0], step)
    ys = np.arange(lo[1] + step / 2, hi[1], step)
    hits = [[[] for _ in ys] for _ in xs]
    tmin = np.minimum(np.minimum(a, b), c)[:, :2]
    tmax = np.maximum(np.maximum(a, b), c)[:, :2]
    for t in range(len(faces)):
        if abs(nz[t]) < 1e-12:
            continue
        i0, i1 = int(np.searchsorted(xs, tmin[t, 0])), int(np.searchsorted(xs, tmax[t, 0], side="right"))
        j0, j1 = int(np.searchsorted(ys, tmin[t, 1])), int(np.searchsorted(ys, tmax[t, 1], side="right"))
        if i0 >= i1 or j0 >= j1:
            continue
        px, py = np.meshgrid(xs[i0:i1], ys[j0:j1], indexing="ij")
        A, B, C = a[t], b[t], c[t]
        d = (B[1] - C[1]) * (A[0] - C[0]) + (C[0] - B[0]) * (A[1] - C[1])
        l1 = ((B[1] - C[1]) * (px - C[0]) + (C[0] - B[0]) * (py - C[1])) / d
        l2 = ((C[1] - A[1]) * (px - C[0]) + (A[0] - C[0]) * (py - C[1])) / d
        l3 = 1 - l1 - l2
        inside = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
        z = l1 * A[2] + l2 * B[2] + l3 * C[2]
        sg = 1.0 if nz[t] > 0 else -1.0
        for ii, jj in zip(*np.nonzero(inside)):
            hits[i0 + ii][j0 + jj].append((z[ii, jj], sg))
    out = []
    for row in hits:
        r2 = []
        for h in row:
            # one hit per (z, sign) – a ray through a shared mesh edge hits both triangles
            r2.append(sorted({(round(z, 6), sg) for z, sg in h}))
        out.append(r2)
    return xs, ys, out


def intervals(h):
    """Inside intervals of one ray from its signed hits (winding > 0)."""
    w, start, out = 0, None, []
    for z, sg in h:
        w2 = w - int(sg)
        if w <= 0 < w2:
            start = z
        elif w > 0 >= w2 and start is not None:
            out.append((start, z))
        w = w2
    return out


def as_pairs(rays_signed):
    """The signed rays as 0312's sorted hit lists (each inside interval = a pair), so ``presets.hydro`` works on them."""
    xs, ys, hits = rays_signed
    return xs, ys, [[np.array([z for iv in intervals(h) for z in iv]) for h in row] for row in hits]


def waterline_fixed(rays, disp_t):
    """0312's ``waterline_for`` bisects on ``hydro(...).displacement``, which is 0 whenever no ray crosses the waterline
    at that height (a gap between deck and crane, a slender boom between grid rays): the bisection then climbs past
    the right answer (case c). This bisects on the volume itself."""
    xs, ys, hits = rays
    cell = (xs[1] - xs[0]) * (ys[1] - ys[0])

    def vol(z):
        v = 0.0
        for row in hits:
            for h in row:
                for k in range(0, len(h) - 1, 2):
                    v += max(0.0, min(h[k + 1], z) - h[k])
        return v * cell * P.RHO
    zs = [z for row in hits for hh in row for z in hh]
    lo, hi = min(zs), max(zs)
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if vol(mid) < disp_t else (lo, mid)
    return P.hydro(rays, (lo + hi) / 2)


def run(name, V, F, disp_t, out, timed=False):
    t = time.perf_counter()
    rays = P.ray_hits(V, F)
    t_rays = time.perf_counter() - t
    odd = sum(1 for row in rays[2] for h in row if len(h) % 2)
    rays_n = sum(1 for row in rays[2] for h in row if len(h))
    t = time.perf_counter()
    h = P.waterline_for(rays, disp_t)
    t_wl = time.perf_counter() - t
    times = None
    if timed:
        times = []
        for _ in range(5):
            t = time.perf_counter()
            P.waterline_for(P.ray_hits(V, F), disp_t)
            times.append(time.perf_counter() - t)
    T = h.waterline - h.keel
    gm = P.gm_for(h.bwl, T, h.lwl, 11.0)
    r = {"triangles": int(len(F)), "volume_m3_signed": hulls.volume(V, F), "edges_shared_by_two": closed_edges(F),
         "rays": rays_n, "rays_with_odd_hits": odd, "share_odd": odd / max(rays_n, 1),
         "waterline_z_m": h.waterline, "draught_m": T, "displacement_t": h.displacement, "lwl_m": h.lwl,
         "bwl_m": h.bwl, "cb": h.cb, "kb_m": h.kb, "bmt_m": h.bmt, "gm_for_11s_roll_m": gm,
         "s_rays": t_rays, "s_waterline": t_wl, "s_total_median5": statistics.median(times) if times else None}
    t = time.perf_counter()
    rs = as_pairs(ray_hits_signed(V, F))
    hs = waterline_fixed(rs, disp_t)
    r["signed"] = {"waterline_z_m": hs.waterline, "draught_m": hs.waterline - hs.keel, "cb": hs.cb, "kb_m": hs.kb,
                   "bmt_m": hs.bmt, "lwl_m": hs.lwl, "bwl_m": hs.bwl, "s": time.perf_counter() - t}
    out[name] = r
    print(name, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})


if __name__ == "__main__":
    p = ShipParams()
    out = {"ship": {"length_m": p.length / 1000, "beam_m": p.beam / 1000, "keel_z_m": p.keel_z / 1000,
                    "deck_z_m": p.deck_z / 1000}}
    t = time.perf_counter()
    loft = vs.hull_solid(p, p.length)
    out["s_make_loft"] = time.perf_counter() - t
    t = time.perf_counter()
    a = vs.vessel(p)
    out["s_make_vessel"] = time.perf_counter() - t
    parts = [(n, W) for n, _u, W, _l, _p in g.walk(a) if isinstance(n, g.Part)]
    out["parts"] = len(parts)
    out["solids_per_part_not_1"] = sum(1 for n, _W in parts if g.solids(n.shape) != 1)
    Vl, Fl = mesh(loft)
    # a displacement from her size: the loft's own volume under z = 0 (the design waterline of the demo, z 0)
    rays = P.ray_hits(Vl, Fl)
    design = P.hydro(rays, 0.0)
    disp = round(design.displacement, -2)
    out["displacement_from_design_waterline_t"] = disp
    out["design_waterline"] = {"cb": design.cb, "lwl": design.lwl, "bwl": design.bwl, "draught": 0.0 - design.keel}
    run("a_loft_alone", Vl, Fl, disp, out, timed=True)
    hull_parts = [(n, W) for n, W in parts if n.name.startswith(HULL_NAMES)]
    out["hull_part_names"] = sorted({n.name for n, _ in hull_parts})

    def gather(sel):
        Vs, Fs, o = [], [], 0
        for n, W in sel:
            V, F = mesh(g.xform(n.shape, W))
            Vs.append(V)
            Fs.append(F + o)
            o += len(V)
        return np.concatenate(Vs), np.concatenate(Fs)
    Vh, Fh = gather(hull_parts)
    run("b_hull_as_imported_parts", Vh, Fh, disp, out)
    crane = [(n, W) for n, W in parts if "CRANE" in n.name.upper() or n.name.upper().startswith(("SLEW", "BOOM",
                                                                                                   "PEDESTAL", "JIB"))]
    out["crane_part_names"] = sorted({n.name for n, _ in crane})
    if crane:
        Vc, Fc = gather(crane)
        run("c_hull_and_crane", np.concatenate([Vh, Vc]), np.concatenate([Fh, Fc + len(Vh)]), disp, out)
    above = [(n, W) for n, W in parts if not n.name.startswith(HULL_NAMES)]
    Va, Fa = gather(above)
    run("d_whole_ship", np.concatenate([Vh, Va]), np.concatenate([Fh, Fa + len(Vh)]), disp, out)
    out["notes"] = [
        "0312's rays pair the sorted hits (in, out, in, out): the app imports the hull as painted bands that touch "
        "(HULL BOTTOM / BOOT TOP / HULL / MAIN DECK) and a pedestal standing on the deck – equal heights are merged "
        "by np.unique, the pairs slip and the waterline comes out wrong (b, c, d: 92-98 % of rays odd).",
        "'signed': every hit keeps its face normal's sign and inside = winding > 0 – right for touching and "
        "overlapping solids (b within 2 cm of the loft alone; d's keel is the thrusters' pods, so its draught is "
        "deeper).",
        "'signed' bisects with waterline_fixed: 0312's waterline_for bisects on hydro().displacement, which is 0 at a "
        "height where no ray crosses the waterline (case c: it climbed to 13 m)."]
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    json.dump(out, open(os.path.join(HERE, "results", "demo_hull.json"), "w"), indent=1, default=float)
    print("written results/demo_hull.json")
