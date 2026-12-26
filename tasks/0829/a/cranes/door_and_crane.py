"""An open sectional door lies level under the roof, a few metres into the hall: does the crane run into it, and does the
app say so? The door: leaf 45 mm on a track that turns at height + 0.38 / 0.5 m (the app's own track sizes, core/workshop_doors.track).
The crane: the real shapes of bridge, trolley and hook block with the hook at its HIGHEST, bridge at its door end."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 4)))
from fresing_render.core import workshop as W, workshop_crane as C, workshop_doors as D, workshop_runway as R

for eaves, dh, q, g in ((7.0, 4.2, 10, 2), (6.0, 4.2, 10, 2), (6.0, 4.0, 5, 1), (7.0, 5.0, 10, 2), (8.0, 5.0, 10, 2), (8.0, 6.0, 10, 2)):
    ws = W.rectangle(30.0, 18.0, eaves=eaves, doors=False)
    o = ws.add_opening("wBC", 9.0, "sectional", width=5.0, height=dh)
    ws.cranes.append(R.new_entry(ws, "r1", capacity_t=q, girders=g))
    p = R.plan(ws)[0]
    ws.rooms[0].lamp_drop = p.lamp_drop                      # as Add crane does
    p = R.plan(ws)[0]
    if not p.made:
        print(eaves, dh, q, "no crane:", [x.sentence() for x in p.problems]); continue
    spec = W.opening_spec(ws, o if isinstance(o, str) else o.id)
    rise, rad, run = D.track(spec)
    z = rise + rad                                            # the level track's height
    y0 = spec["thickness"] / 2 + D.TRACK_GAP
    door = np.array([[30.0 - y0 - rad - run, 9.0 - 2.5, z - 0.03], [30.0 - y0 - rad, 9.0 + 2.5, z + 0.03]])
    s = C.sizes(p.crane)
    hit = []
    for grp in ("bridge", "trolley", "hook"):
        for piece in C.parts(p.crane)[grp]:
            v = piece.mesh.v[piece.mesh.t]                    # triangles, moved to the far end + the matrix
            v = v + (s.limits["bridge"][1], 0, 0)
            m = np.array(p.matrix); v = v @ m[:3, :3].T + m[:3, 3]
            lo, hi = v.min(1), v.max(1)
            on = np.all((lo < door[1]) & (hi > door[0]), axis=1)
            if on.any():
                hit.append(piece.name)
    said = [x.sentence() for x in W.check(ws)] + [x.sentence() for x in D.problems(ws)]
    print(f"30 x 18 m hall, eaves {eaves:g} m, sectional door 5 x {dh:g} m, {q} t: rail {p.crane.rail_z:.2f} m, open door level at {z:.2f} m, "
          f"{door[1][0]-door[0][0]:.1f} m long; hook seat at its highest {s.hook_high:.2f} m, girder's underside {s.z_gb:.2f} m; "
          f"crane parts in the door: {hit or 'none'}; the app says {said or 'Fits.'}")
