"""The example of tracks that give with the ground (task 0922a): the invented machine whose two tracks stand fast in its frame
(``test_chains.step``, tools/make_test_chains.py) drives over a stone under one track, a plank and a kerb. As the buttons do it;
shared by the test tour, the PC check, the tests and the guide's pictures."""

from __future__ import annotations

import math

import bpy
import numpy as np

from . import build

MODEL = "test_chains.step"
ANIMATION = "Over stones"
WAY = 9.0                                   # m
SPEED = 0.8                                 # m/s
# name, x and y from the machine's middle (y in the left track's: 1 = its line), length, width, height, turned (degrees)
THINGS = (("Stone", 3.6, 1.0, 0.45, 0.45, 0.26, 20.0), ("Plank", 5.6, 0.0, 0.25, 4.0, 0.06, 4.0),
          ("Small stone", 6.9, -1.0, 0.20, 0.18, 0.09, 35.0), ("Small stone", 7.4, 1.05, 0.16, 0.20, 0.07, 10.0))


def _thing(scene, name: str, x: float, y: float, z: float, a: float, b: float, c: float, turn: float):
    """A block with sloping sides – a stone – or a plain plank."""
    t = 1.0 if name == "Plank" else 0.65
    v = [(p * a / 2 * (t if k else 1.0), q * b / 2 * (t if k else 1.0), c if k else -0.05) for k in (0, 1)
         for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    ob = bpy.data.objects.new(name, me)
    ob.location, ob.rotation_euler = (x, y, z), (0.0, 0.0, math.radians(turn))
    scene.collection.objects.link(ob)
    return ob


def named(scene, name: str):
    ob = next((o for o in scene.objects if o.get(build.PROP_NAME) == name), None)
    if ob is None:
        raise RuntimeError(f"the test model has no part '{name}'")
    return ob


def set_up(scene) -> tuple:
    """Tracks in place of the two blocks, the machine set up, things on the ground, a drive over them. -> (its machine, the
    drive, the animation, its step). Nothing is built."""
    from . import chain_make, drive, logic, track_ride as TR
    from ..core import chain_make as C
    for side, name in (("L", "Track left"), ("R", "Track right")):
        chain_make.make(scene, C.TRACK, block=named(scene, f"TRACK BLOCK {side}"), name=name)
    logic.set_hidden_many([o for o in scene.objects if str(o.get(build.PROP_NAME, "")).startswith("SPARE")], True)
    rig = TR.pick_frame(scene, [named(scene, "DECK")])
    rig.name = "Test machine"
    rig = TR.set_up(scene, rig)
    sp = TR.spec(rig)
    M = TR.place_now(scene, rig)
    ts = [t for s in sp["sets"] for t in s["tracks"]]
    side = max(t["y"] for t in ts)
    low = min(z for t in ts for _x, z in t["shape"])
    for name, x, y, *size in THINGS:
        at = M @ np.array([x, y * side, low, 1.0])
        _thing(scene, name, *at[:3], *size)
    bpy.context.view_layer.update()
    a, b = (M @ np.array([x, 0.0, 0.0, 1.0]) for x in (0.0, WAY))
    item = drive.add(scene, build.model_root_of(rig.top) or rig.top, [tuple(a[:2]), tuple(b[:2])])
    item.speed = SPEED
    an, step = drive.add_step(scene, item)
    return rig, item, an, step


def check(scene, rig, frames=None) -> dict:
    """Along the built animation, as it is drawn: how far the machine leans (degrees) and rises (m), the most it turns between
    two pictures (degrees), the most a shoe stands from its place on even ground (m), the way it went (m)."""
    from . import track_chain, tracks
    top = rig.top
    if frames is None:
        frames = range(scene.frame_start, scene.frame_end + 1, 3)
    out = {"leans": 0.0, "rises": 0.0, "turns": 0.0, "gives": 0.0}
    first = last = None
    for f in frames:
        scene.frame_set(int(f))
        M = np.array(top.matrix_world, float)
        if first is None:
            first, last = M, M
        R = first[:3, :3].T @ M[:3, :3]
        out["leans"] = max(out["leans"], math.degrees(math.acos(max(-1.0, min(1.0, R[2, 2])))))
        D = last[:3, :3].T @ M[:3, :3]
        out["turns"] = max(out["turns"], math.degrees(math.acos(max(-1.0, min(1.0, 0.5 * (np.trace(D) - 1.0))))))
        out["rises"] = max(out["rises"], float(M[2, 3] - first[2, 3]))
        for it in tracks.items(scene):
            off = track_chain.offsets_now(scene, it)
            if off is not None:
                out["gives"] = max(out["gives"], float(np.linalg.norm(off, axis=1).max()))
        last = M
    out["went"] = float(np.linalg.norm(last[:2, 3] - first[:2, 3]))
    return out
