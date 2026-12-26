"""The milled block on the web page (task 0575): what the export adds for a workpiece the app mills.

Without it the page showed the block "as at the frame shown" (the web 3D window said so). With "Animation in the file"
the export now reads the app's own cut (``machining``'s timeline, the same mesh the view and the renders show) at every
frame of the animation and hands it to ``core/web3d_stock.py``: the heights of the block's top on a grid, the first
frame whole and then only what each frame changed. The workpiece's node gets ``extras.fr_stock`` (the grid, the
frames, three accessors and the cut look's material); the page (``web/fr_stock.js`` + ``fr_page.js``) draws the block
from them and cuts it as the program plays.

Only a cut made from above – every tool's axis along the block's z, as a 3-axis program is – becomes a height; a block
turned by rotary axes (4th / 5th axis) stays as at the frame shown, and the result says so.
"""

from __future__ import annotations

import time

import numpy as np

from ..core import web3d as core
from ..core import web3d_stock as ws

LEFT_OUT = "the milled block is turned by a rotary axis: it shows as at the frame shown"


def _mat_of(job, mat) -> int:
    """The file's material index of a Blender material (-1: not in the file)."""
    if mat is None:
        return -1
    return int(getattr(job, "_mat_index", {}).get(mat.name, -1))


def add(job):
    """Yields the export's progress (0.985 …) while it reads the cut; writes ``extras.fr_stock`` on the workpiece's
    node. Nothing when the export has no animation or nothing is milled."""
    if not job.animation:
        return
    from . import animation, machining
    from ..core import machining as mcore
    scene = job.scene
    if not mcore.available() or not machining.is_set_up(scene) or not machining.settings(scene).enabled:
        return
    if not animation.has_keys(scene):
        return
    wp = machining.workpiece(scene)
    node = next((n for ob, n in job._nodes if ob == wp), None)
    if node is None:
        return
    t0 = time.perf_counter()
    machining.update_if_needed(scene)
    tl = machining._timeline(scene)
    if tl is None:
        return
    if not all(ws.vertical(p.d) for p in tl.paths):
        job.result["stock_left_out"] = LEFT_OUT
        return
    f0, f1 = int(scene.frame_start), int(scene.frame_end)
    if f1 <= f0:
        return
    pad = np.full(3, 1e-4)
    grid = ws.grid_for(np.asarray(tl.wp.lo) + pad, np.asarray(tl.wp.hi) - pad)
    rec = ws.Recorder(grid)
    for f in range(f0, f1 + 1):
        v, t = tl.mesh_at(float(f))[:2]
        rec.add(v, t)
        if (f - f0) % 25 == 0:
            job.text = f"Reading the milled block: frame {f} of {f1}"
            yield 0.98 + 0.004 * (f - f0) / (f1 - f0)
    a = rec.arrays()
    g = job.gltf
    fps = scene.render.fps / scene.render.fps_base
    spec = rec.spec(fps)
    spec["h0"] = g.accessor(a["h0"], "SCALAR", core.USHORT)
    spec["ev"] = g.accessor(a["ev"], "SCALAR", core.UINT, pack=True)
    spec["fo"] = g.accessor(a["fo"], "SCALAR", core.UINT, pack=True)
    s = machining.settings(scene)
    cut_mat = None
    slot = int(s.cut_mesh.get(machining.CUT_SLOT, -1)) if s.cut_mesh is not None else -1
    if 0 <= slot < len(wp.material_slots):
        cut_mat = wp.material_slots[slot].material
    spec["cut"] = _mat_of(job, cut_mat)
    nd = g.doc["nodes"][node]
    nd.setdefault("extras", {})["fr_stock"] = spec
    job.result["stock"] = {"points": grid.points, "frames": rec.frames, "changes": rec.changes,
                           "bytes": int(sum(x.nbytes for x in a.values())),
                           "seconds": round(time.perf_counter() - t0, 1)}
