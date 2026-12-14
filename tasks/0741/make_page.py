"""Task 0741 (branch only, never merged): study 0594's invented automated cell as ONE offline 3D page.

Builds the cell with the prototype (``tasks/0594/proto/cell_bpy.build``: import, joints, the mill as the app's CNC
machine, Build, the robot and the blocks keyed, both blocks cut), adds what the page needs and the prototype did not
have, and exports with the app's own ``web3d.export`` – the call the Export… button makes – as one ``.html``:

* **a Film**: three cameras (Whole cell, Robot at the mill, Outfeed) and ordinary Camera steps (Cut / Move to) in the
  prototype's animation "Cell", so Build keys the app's Animation camera and the page gets its Film;
* **the first block's cut**: the app's export writes the cut stock (``web3d_stock.add``, task 0575) for ONE workpiece
  – the app's own, block 2. Block 1 is cut by the prototype's own timeline (``SecondCut``); here the same recorder is
  run on that timeline and written on block 1's node, exactly as ``web3d_stock.add`` does for the workpiece. In the
  app this is study 0594's CL1 (a list of workpieces) – a row for the lead, not built here;
* the safety fence is left off the page (it stands between every good view and the cell, as in 0594's pictures).

usage: ~/venv/bin/python tasks/0741/make_page.py --out <dir>      (writes <dir>/cell.page.html + numbers.json)
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
PROTO = os.path.join(REPO, "tasks", "0594", "proto")
sys.path.insert(0, PROTO)
sys.path.insert(0, REPO)
import cell_bpy as CB  # noqa: E402
import make_cell as MC  # noqa: E402

# the Film's cameras: name -> (eye, look at, lens) in metres / mm, world z up (the cell: mill at y ~0, robot at
# (0, -1.35), belts along x at y -1.35, top 0.85 m)
CAMS = {
    "1 Whole cell": ((3.6, -6.2, 3.7), (-0.1, -0.75, 0.95), 26),
    "2 Robot at the mill": ((1.1, -2.5, 2.1), (-0.25, -0.3, 1.0), 30),
    "3 Outfeed": ((3.1, -2.7, 1.65), (2.2, -1.35, 0.9), 35),
}
# the Film's script: (cell time s, mode, camera, duration s) – the times from the prototype's timetable (0594):
# pick 4–10 s, load 10–16, cut 18–71, unload 74–83, outfeed 83–91; the second part 80 s later
SHOTS = [
    (7.0, "MOVE", "2 Robot at the mill", 3.0),       # the robot carries block 1 to the open mill
    (19.0, "MOVE", "1 Whole cell", 4.0),             # doors closed: the cut, block 2 waits on the infeed
    (68.0, "MOVE", "2 Robot at the mill", 3.0),      # doors open, the robot unloads
    (80.0, "MOVE", "3 Outfeed", 2.5),                # the finished part onto the outfeed
    (86.0, "MOVE", "2 Robot at the mill", 3.5),      # block 2 is loaded
    (99.0, "MOVE", "1 Whole cell", 4.0),             # the second cut
    (148.0, "MOVE", "2 Robot at the mill", 3.0),
    (160.0, "MOVE", "3 Outfeed", 2.5),               # both parts on the outfeed
]


def add_cameras(bpy, sc):
    from mathutils import Vector

    from fresing_render.blender import cameras, web3d
    for ob in cameras.fr_cameras(sc):                  # the import's own view: not on the page
        web3d.set_on_page(ob, False)
    made = {}
    for name, (eye, at, lens) in CAMS.items():
        data = bpy.data.cameras.new(name)
        data.lens = lens
        data.clip_start = 0.01
        data.display_size = cameras.display_size(sc)
        ob = bpy.data.objects.new(name, data)
        ob["fr_camera"] = True
        cameras.collection(sc).objects.link(ob)
        ob.location = eye
        ob.rotation_mode = "QUATERNION"
        ob.rotation_quaternion = (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y")
        web3d.set_on_page(ob, True)
        made[name] = ob
    sc.camera = made["1 Whole cell"]
    return made


def film_steps(anim, cams):
    for t, mode, name, dur in SHOTS:
        b = anim.blocks.add()
        b.kind, b.camera_mode, b.start, b.duration, b.easing = "CAMERA", mode, t, dur, "SMOOTH"
        b.camera = cams[name]


_mill_steps = CB.mill_steps


def mill_and_film_steps(sc, a, tt, ngc):
    """The prototype's mill steps, plus the Film's camera steps – both before its Build."""
    import bpy
    _mill_steps(sc, a, tt, ngc)
    film_steps(a, add_cameras(bpy, sc))


def stock_of(job, ob, tl, cut_mat):
    """``web3d_stock.add`` for a block the app does not know as its workpiece: the same recorder on its own
    timeline, written on its node's ``extras.fr_stock``."""
    from fresing_render.blender import web3d_stock as wst
    from fresing_render.core import web3d as core
    from fresing_render.core import web3d_stock as ws
    scene = job.scene
    node = next((n for o, n in job._nodes if o == ob), None)
    if node is None:
        return None
    t0 = time.perf_counter()
    f0, f1 = int(scene.frame_start), int(scene.frame_end)
    pad = np.full(3, 1e-4)
    grid = ws.grid_for(np.asarray(tl.wp.lo) + pad, np.asarray(tl.wp.hi) - pad)
    rec = ws.Recorder(grid)
    for f in range(f0, f1 + 1):
        v, t = tl.mesh_at(float(f))[:2]
        rec.add(v, t)
    a = rec.arrays()
    g = job.gltf
    spec = rec.spec(scene.render.fps / scene.render.fps_base)
    spec["h0"] = g.accessor(a["h0"], "SCALAR", core.USHORT)
    spec["ev"] = g.accessor(a["ev"], "SCALAR", core.UINT, pack=True)
    spec["fo"] = g.accessor(a["fo"], "SCALAR", core.UINT, pack=True)
    spec["cut"] = wst._mat_of(job, cut_mat)
    g.doc["nodes"][node].setdefault("extras", {})["fr_stock"] = spec
    return {"points": grid.points, "frames": rec.frames, "changes": rec.changes,
            "bytes": int(sum(x.nbytes for x in a.values())), "seconds": round(time.perf_counter() - t0, 1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    step = os.path.join(out, "test_cell.step")
    t0 = time.perf_counter()
    MC.write(MC.model(), step)
    CB.mill_steps = mill_and_film_steps
    bpy, sc, by, tt, n, res, second = CB.build(step)
    res["make_and_build_s"] = round(time.perf_counter() - t0, 1)

    from fresing_render.blender import logic, machining, web3d, web3d_film, web3d_stock
    fence = by.get("SAFETY FENCE")
    if fence is not None:
        logic.set_hidden(fence, True)
    res["film_camera"] = bool(web3d_film.camera(sc))

    first = by[CB.BLOCKS[0]]
    cut_mat = first.material_slots[second.slot].material
    _add = web3d_stock.add

    def add_both(job):
        yield from _add(job)                                   # block 2: the app's own workpiece
        job.result["stock_block_1"] = stock_of(job, first, second.tl, cut_mat)
    web3d_stock.add = add_both

    sc.frame_set(1)
    page = os.path.join(out, "cell.page.html")
    t0 = time.perf_counter()
    r = web3d.export(sc, os.path.join(out, "cell.glb"), animation=True, page_path=page,
                     size=int(web3d.settings(sc).texture_size), hide_names=True)
    res["export_s"] = round(time.perf_counter() - t0, 1)
    res["export"] = {k: v for k, v in r.items() if isinstance(v, (int, float, str, dict, list, bool))}
    res["page_mb"] = round(os.path.getsize(page) / 1e6, 2)
    res["film_s"] = round((sc.frame_end - sc.frame_start) / CB.FPS, 2)
    res["workpiece"] = machining.workpiece(sc).name
    json.dump(res, open(os.path.join(out, "numbers.json"), "w"), indent=1, default=str)
    print(json.dumps({k: res[k] for k in ("make_and_build_s", "export_s", "page_mb", "film_s", "film_camera")}))
    print(json.dumps(res["export"], default=str)[:3000])


if __name__ == "__main__":
    main()
