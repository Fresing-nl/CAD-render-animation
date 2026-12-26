"""The hall "Make the workshop" gives (core/workshop.rectangle, its own doors) with the crane by size: does the runway or the
crane go through the roller door's opening or its roll (drawn by the app: full detail, the door open)?"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 4)))
from fresing_render.core import workshop as W, workshop_crane as C, workshop_doors as D, workshop_runway as R

for wd, dp, eaves in ((20, 12, 5), (24, 15, 6), (30, 18, 6), (30, 18, 7), (30, 18, 8), (40, 20, 9)):
    ws = W.rectangle(float(wd), float(dp), eaves=float(eaves))
    for q, g in ((5, 1), (10, 2)):
        ws.cranes = [R.new_entry(ws, "r1", capacity_t=q, girders=g)]
        p = R.plan(ws)[0]
        if p.made and p.crane.span <= 12: break
    if p.lamp_drop: ws.rooms[0].lamp_drop = p.lamp_drop
    p = R.plan(ws)[0]
    if not p.made:
        print(wd, dp, eaves, "no crane", [x.sentence() for x in p.problems][:1]); continue
    o = next(x for x in ws.openings if x.kind == "roller")
    spec = W.opening_spec(ws, o.id); c = D.coil(spec); t = spec["thickness"] / 2
    x0, x1 = spec["centre"][0] - o.width / 2, spec["centre"][0] + o.width / 2
    ih = spec["inner"]
    ay = spec["centre"][1] + ih[1] * (t + D.TRACK_GAP + c["axle_y"])
    m = np.array(p.matrix); best = 9.0; low = 9.0
    for grp in ("runway", "bridge", "trolley"):
        for piece in C.parts(p.crane)[grp]:
            v = piece.mesh.v[piece.mesh.t] @ m[:3, :3].T + m[:3, 3]
            on = (v[:, :, 0].max(1) > x0) & (v[:, :, 0].min(1) < x1) if grp == "runway" else np.zeros(len(v), bool)
            near = v[on & (np.abs(v[:, :, 1].mean(1) - spec["centre"][1]) < 1.5)]
            if len(near):
                low = min(low, near[:, :, 2].min())
                # distance of the triangles (sampled) from the roll's axle, in the plane across it
                b = np.random.default_rng(0).dirichlet((1, 1, 1), 60)
                pts = np.einsum("kj,njd->nkd", b, near).reshape(-1, 3)
                pts = pts[(pts[:, 0] > x0) & (pts[:, 0] < x1)]
                best = min(best, np.hypot(pts[:, 1] - ay, pts[:, 2] - c["axle_z"]).min())
    print(f"{wd} x {dp} m, eaves {eaves}: roller door {o.width:.1f} x {o.height:.2f} m, its roll's middle {c['axle_z']:.2f} m up, radius {c['full']:.2f} m; "
          f"{p.crane.capacity_t:g} t, runway's lowest point before the door {low:.2f} m ({'%.2f m UNDER the door head' % (o.height-low) if low < o.height else 'clear'}), "
          f"nearest to the roll's axle {best:.2f} m ({'INSIDE the roll' if best < c['full'] else 'clear'}); says "
          f"{[x.sentence() for x in W.check(ws)] + [x.sentence() for x in D.problems(ws)] or 'Fits.'}")
