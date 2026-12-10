import json, sys, time
import numpy as np
from scene import Scene
from xpbd import XPBD
from measure import judge

cases = {
    "driven_sharp_2t": dict(edge_r=0.002, load=2000.0, driven=True),
    "driven_round_2t": dict(edge_r=0.015, load=2000.0, driven=True),
    "driven_sharp_2t_cell2.5": dict(edge_r=0.002, load=2000.0, driven=True, cell=0.0025),
    "driven_sharp_2t_slant30": dict(edge_r=0.002, load=2000.0, driven=True, slant_deg=30.0),
    "xpbd_sharp_50kg": dict(edge_r=0.002, load=50.0),
    "xpbd_round_50kg": dict(edge_r=0.015, load=50.0),
    "xpbd_sharp_2kg": dict(edge_r=0.002, load=2.0),
    "xpbd_sharp_50kg_slant30": dict(edge_r=0.002, load=50.0, slant_deg=30.0),
}
opts = {}
args = []
for a in sys.argv[1:]:
    if "=" in a:
        k, v = a.split("="); opts[k] = float(v) if "." in v else int(v)
    else:
        args.append(a)
only = args or list(cases)
tag = opts.pop("tag", "") if "tag" in opts else ""
res = {}
for name in only:
    sc = Scene(**cases[name])
    sim = XPBD(sc, **opts)
    hist = []
    def cb(f, x):
        if f % 15 == 14:
            hist.append(round(float(x[-1, 2]), 4))
    wall, frames = sim.run(on_frame=cb)
    r = judge(sc, sim.x, sim.tris, sim.shape)
    r.update(options=opts, points=len(sim.x), triangles=len(sim.tris), frames=frames, substeps=sim.substeps,
             wall_s=round(wall, 2), frames_per_s=round(frames / wall, 2),
             max_strain_pct=round(sim.max_strain() * 100, 3), pulled_mm=round(sim.drive.pulled * 1000, 1) if sim.drive else None, expected_strain_pct=round(sc.load * 9.81 / sc.ea * 100, 3) if sc.driven else None, load_end_z_every_half_s=hist)
    res[name] = r
    np.savez_compressed(f"out_{name}.npz", x=sim.x, tris=sim.tris, shape=sim.shape)
    print(name, json.dumps(r), flush=True)
import os
old = json.load(open("xpbd_results.json")) if os.path.exists("xpbd_results.json") else {}
key = "_".join(f"{k}{v}" for k, v in sorted(opts.items()))
old.update({f"{n}|{key}": r for n, r in res.items()})
json.dump(old, open("xpbd_results.json", "w"), indent=1)
