"""The example of a hydraulic track tensioner (task 0922c): the invented carrier on two tracks (``test_tensioner.step``,
tools/make_test_tensioner.py) drives over a stone under its left track. As the buttons do it; shared by the test tour, the PC
check, the tests and the guide's pictures."""

from __future__ import annotations

import bpy
import numpy as np

from . import build, track_stones

MODEL = "test_tensioner.step"
ANIMATION = "Track tensioner"
WAY, SPEED = 6.0, 0.5                       # m, m/s
STONE = (3.3, 0.24, 0.34, 0.26, 12.0)       # x from the machine's middle, length, width, height (m), turned (degrees)
STROKE, PUSH = 0.15, 0.0
SLIDES = ("IDLER FORK", "TENSIONER ROD")


def assemblies(scene) -> list:
    """[{part name: [parts]}] of the two tracks, the left one first."""
    from . import logic, track_ride as TR
    asm = [o for o in logic.descendants(next(o for o in scene.objects if o.get(build.PROP_NAME) == "TEST.TENSIONER"))
           if o.get(build.PROP_NAME) == "TRACK.ASM"]
    out = []
    for o in sorted(asm, key=lambda o: str(o.get(build.PROP_UID))):
        by: dict = {}
        for p in TR.parts_below(o, scene):
            by.setdefault(str(p.get(build.PROP_NAME)), []).append(p)
        out.append(by)
    return out


def set_up(scene, tens: bool = True) -> tuple:
    """The two tracks, the machine set up with its tensioners, the stone, a drive over it. -> (its machine, the drive, the
    animation, its step). Nothing is built."""
    from . import drive, track_ride as TR, tracks
    for name, p in zip(("Track left", "Track right"), assemblies(scene)):
        tracks.add(scene, [*p["SPROCKET"], *p["IDLER"], *p["TRACK ROLLER"], *p["CARRIER ROLLER"]], p["TRACK LINK"][0], name=name)
    rig = TR.pick_frame(scene, [track_stones.named(scene, "BODY")])
    rig.name = "Test carrier"
    if tens:
        for what, names in (("wheels", ("IDLER",)), ("rods", SLIDES), ("barrels", ("TENSIONER BARREL",))):
            TR.tension_parts(scene, rig, what, [o for p in assemblies(scene) for n in names for o in p[n]])
        for row in rig.sets:
            row.tens_stroke, row.tens_push = STROKE, PUSH
    rig = TR.set_up(scene, rig)
    ts = [t for s in TR.spec(rig)["sets"] for t in s["tracks"]]
    M, y = TR.place_now(scene, rig), max(t["y"] for t in ts)
    at = M @ np.array([STONE[0], y, min(z for t in ts for _x, z in t["shape"]), 1.0])
    track_stones._thing(scene, "Stone", *at[:3], *STONE[1:])
    bpy.context.view_layer.update()
    a, b = (M @ np.array([x, 0.0, 0.0, 1.0]) for x in (0.0, WAY))
    item = drive.add(scene, build.model_root_of(rig.top) or rig.top, [tuple(a[:2]), tuple(b[:2])])
    item.speed = SPEED
    an, step = drive.add_step(scene, item)
    return rig, item, an, step


def check(scene, rig, frames=None) -> dict:
    """Along the built animation, as it is drawn: how far the left idler, its fork and rod stand in at the most and at the end
    (m), how far they are ever apart and how far the barrel moves (m), the most the wheel goes in one picture (m), how far the
    machine rises (m)."""
    p = assemblies(scene)[0]
    obs = {n: p[n][0] for n in ("IDLER", *SLIDES, "TENSIONER BARREL", "SIDE FRAME")}
    if frames is None:
        frames = range(scene.frame_start, scene.frame_end + 1)
    first, rows, rise = {}, [], []
    for f in frames:
        scene.frame_set(int(f))
        W = {n: np.array(o.matrix_world, float) for n, o in obs.items()}
        base = np.linalg.inv(W.pop("SIDE FRAME"))
        P = {n: (base @ M)[:3, 3] for n, M in W.items()}
        first = first or P
        rows.append([float(np.linalg.norm(P[n] - first[n])) for n in P])
        rise.append(float(rig.top.matrix_world.translation.z))
    D = np.array(rows)
    return {"in": float(D[:, 0].max()), "end": float(D[-1, 0]), "apart": float(np.abs(D[:, 1:3] - D[:, :1]).max()),
            "barrel": float(D[:, 3].max()), "jump": float(np.abs(np.diff(D[:, 0])).max()) if len(D) > 1 else 0.0,
            "rises": max(rise) - rise[0], "slide": D[:, 0]}
