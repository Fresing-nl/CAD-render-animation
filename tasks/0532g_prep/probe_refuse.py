"""Prep 0532g probe 2: WHY the quadrant is refused when it is clicked into the route."""
import os, sys, math, runpy, io, contextlib
import numpy as np
here = os.path.dirname(os.path.abspath(__file__))
with contextlib.redirect_stdout(io.StringIO()):
    G = runpy.run_path(os.path.join(here, "probe_today.py"))
P, paths = G["paths"].P, G["paths"]
sc, it, part, Vector, hover, bpy = G["sc"], G["it"], G["part"], G["Vector"], G["hover"], G["bpy"]
got = {}
o_seat, o_fit, o_on = P.seat, paths._fit_wheel, paths._points_on
def seat(*a, **k):
    r = o_seat(*a, **k); print("seat at", round(a[4], 4), "->", r); return r
def fit(scene, item, row, hd, memo):
    r = o_fit(scene, item, row, hd, memo)
    print("fit row", {k: (np.round(v, 3).tolist() if hasattr(v, "shape") else v) for k, v in row.items() if k not in ("part",)}, "hit_dir", hd)
    if r:
        arc = r[1]["arc"]; c = row["centre"]
        rel = arc - c
        ang = np.degrees(np.arctan2(-rel[:, 0], rel[:, 2]))
        print("fit index", r[0], "side", r[1]["side"], "wrap", math.degrees(r[1]["wrap"]), "arc angles from up to aft", ang[0], ang[-1])
    return r
def on(vw, tris, pts, reach):
    n = o_on(vw, tris, pts, reach)
    d = [next((r for r in (0.05, 0.061, 0.08, 0.1, 0.2, 0.5, 1, 5) if o_on(vw, tris, p[None], r)), None) for p in pts]
    print("on", n, "of", len(pts), "reach", reach, "dist<=", d); return n
P.seat, paths._fit_wheel, paths._points_on = seat, fit, on
for stow in (True, False):
    G["pose"](*((0, 0, 0) if stow else (2.0, 3.6, 0.0)))
    for deg in (10., 45., 80.):
        a = math.radians(deg); c = part("QUADRANT").matrix_world @ Vector((0, 0, 0))
        o = c + Vector((-2.6 * math.sin(a), 0, 2.6 * math.cos(a)))
        ob, _i, loc, _n = hover.cast(sc, bpy.context.evaluated_depsgraph_get(), o, Vector((math.sin(a), 0, -math.cos(a))))
        print("== stowed" if stow else "== posed", deg, ob and ob.name, loc)
        try: print("OK", paths.add_contact(sc, it(), ob, loc))
        except Exception as e: print("REFUSED", e)
