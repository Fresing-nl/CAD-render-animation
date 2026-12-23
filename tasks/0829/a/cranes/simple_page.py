"""The Simple page's own default workshop with the Overhead crane tick (and three other sizes): what of the crane's
runway stands in front of a roller door's opening, or in its roll? Real shapes; opening = its width x height, from the
wall's inner face to 1 m into the hall. The app's own words beside it."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 4))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]
import numpy as np
import bpy, fresing_render
fresing_render.register()
from fresing_render.blender import maker_simple as MS, maker_workshop as MW, maker_cranes as MC
from fresing_render.core import workshop as W, workshop_crane as C, workshop_doors as D, workshop_runway as R

for w, d, e, n in ((30, 20, 6, 2), (30, 20, 7, 2), (30, 20, 8, 2), (24, 12, 6, 2), (40, 20, 9, 3)):
    bpy.ops.wm.read_homefile(use_empty=True); MW.forget()
    sc = bpy.context.scene
    line = MS.make(sc, float(w), float(d), float(e), doors=n, crane=True)
    ws = MW.get(sc)
    p = R.plan(ws)[0]
    print(f"{w} x {d} m, eaves {e} m, {n} doors: {line}")
    if not p.made: continue
    m = np.array(p.matrix)
    for o in [o for o in ws.openings if o.kind == "roller"]:
        sp = W.opening_spec(ws, o.id); c = D.coil(sp); t = sp["thickness"] / 2
        al, inn, ce = (np.array(sp[k]) for k in ("along", "inner", "centre"))
        front, roll, lowest = {}, {}, 99.
        for piece in C.parts(p.crane)["runway"]:
            v = piece.mesh.v[piece.mesh.t] @ m[:3, :3].T + m[:3, 3]
            loc = np.stack([(v[..., :2] - ce) @ al, (v[..., :2] - ce) @ inn - t, v[..., 2]], -1)
            b = np.random.default_rng(1).dirichlet((.6, .6, .6), 300)
            q = np.einsum("kj,njd->nkd", b, loc).reshape(-1, 3)
            wide = np.abs(q[:, 0]) < o.width / 2
            a = q[wide & (q[:, 1] > 0) & (q[:, 1] < 1.0) & (q[:, 2] < o.height) & (q[:, 2] > .05)]
            if len(a):
                front[piece.name] = (round(float(a[:, 2].min()), 2), round(float(a[:, 0].min()), 2), round(float(a[:, 0].max()), 2))
            r = np.hypot(q[:, 1] - D.TRACK_GAP - c["axle_y"], q[:, 2] - c["axle_z"])
            if (r[wide] < c["full"] - .01).any():
                roll[piece.name] = round(float(c["full"] - r[wide].min()), 2)
        print(f"   door {o.width:.1f} x {o.height:.1f} m at {o.at:.2f}: in front of the opening (lowest point, from, to along the door) "
              f"{front or 'nothing'}; inside the roll by (m) {roll or 'nothing'}")
    print("   the app says:", [x.sentence() for x in W.check(ws) + D.problems(ws)] or "Fits.")
