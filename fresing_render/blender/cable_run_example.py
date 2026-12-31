"""The example of a whole cable run (task 0879b): the plain box on two tracks of test_run_box.step (tools/make_test_run_box.py) lays two cables over
300 m, from the sea over the beach and through a gap in the dunes to an open pit inland, in one wide bend with the tool in the ground all the way (the
owner, 29 Dec 2026: a real one cannot turn sharply); ``spot``: with a turn on the spot instead – set up as a user would. Shared by the test tour, the PC check, the tests, the guide's pictures and the clip."""

from __future__ import annotations

import math

import bpy
import numpy as np

from . import build

MODEL = "test_run_box.step"
ANIMATION = "Cable run"
THICK, LANES = (0.09, 0.05), (0.14, -0.14)
KIND = ("LAND", "DATA")
SHAFT, SEAT = (2.2, 4.3), 1.7
TOP, FOOT = (-2.05, 5.7), (-5.2, 0.56)
WIDE = 0.36
DEPTH = {"WATER": 2.4, "BEACH": 2.4, "GAP": 2.4, "INLAND": 2.2}
COAST = {"along": 200.0, "sea": 110.0, "bars": 0, "slope": 25.0, "width": 70.0, "tide": "HIGH", "land": 140.0, "gap": True, "entrance": False}


def named(scene, name: str):
    for ob in scene.objects:
        if ob.get(build.PROP_NAME) == name:
            return ob
    raise RuntimeError(f"The model has no part '{name}'.")


def machine(scene) -> dict:
    """The machine on its two tracks, the arm on its slide, the two cables by their clicks."""
    from mathutils import Vector

    from . import joints, ops_track_ride, paths, paths_ground
    from . import track_ride as TR
    root = build.model_roots(scene)[0]
    ops_track_ride.add_test_tracks(scene, root)
    rig = TR.pick_frame(scene, [named(scene, "BODY")])
    rig.name = "Box on tracks"
    rig = TR.set_up(scene, rig)
    m = root.matrix_world
    j = joints.create(scene, "SLIDE", [named(scene, "TOOL.ASM")], m @ Vector((-1.2, 0.0, 3.0)), (m.to_3x3() @ Vector((0, 0, -1))).normalized(),
                      name="Tool depth")
    j.use_limits, slide = True, j.name
    joints.set_limits(j, 0.0, 4.85)
    bpy.context.view_layer.update()
    out = []
    for k, (y, thick, kind) in enumerate(zip(LANES, THICK, KIND)):
        pick = [(named(scene, f"DISC {int(round(1000 * thick))}"), tuple(m @ Vector((SHAFT[0], y, SHAFT[1] + SEAT))))]
        if not k:
            side = 0.5 * WIDE + 0.01
            item, _n = paths_ground.add(scene, pick, named(scene, "BENT GUIDE"), tuple(m @ Vector((TOP[0], side, TOP[1]))),
                                        tuple(m @ Vector((FOOT[0], side, FOOT[1]))), thick, kind, "Cable 1")
        else:
            item, _n = paths_ground.add_next(scene, paths_ground.lays(scene)[-1], pick, thick, kind, f"Cable {k + 1}")
        out.append(paths._cable(scene, paths.index_of(scene, item)).name)
    paths_ground.lays(scene)[-1].behind = 25.0
    return {"rig": rig, "joint": slide, "cables": out}


def _bend(x: float, y: float, turn: float = math.radians(42.0), radius: float = 95.0, ramp: float = 25.0) -> list:
    """Points about 16 m apart of a bend to the left that begins at (x, y) heading for -y, comes in and goes out gently, and the straight after it."""
    long, ds = turn * radius + ramp, 0.05
    s = np.arange(0.0, long, ds)
    h = np.cumsum(np.clip(np.minimum(np.minimum(s, long - s) / ramp, 1.0), 0.0, None) / radius) * ds
    X, Y = x + np.cumsum(np.sin(h)) * ds, y - np.cumsum(np.cos(h)) * ds
    at = np.linspace(0, len(s) - 1, max(int(round(long / 16.0)), 1) + 1).astype(int)
    out = [(float(X[i]), float(Y[i])) for i in at]
    return out + [(out[-1][0] + d * math.sin(h[-1]), out[-1][1] - d * math.cos(h[-1])) for d in (16.0, 32.0, 46.0)]


def line(scene, short: bool = False, spot: bool = False) -> tuple:
    """(points, marks): out of the sea in a bend, up the beach, through the gap, in one wide bend inland: about 290 m. ``spot``: with a turn on the
    spot behind the dunes in place of it, about 300 m. ``short``: only the last of that, about 132 m, from the gap in the dunes to the pit."""
    from . import maker_coast
    c = maker_coast.current(scene)
    x, water = c.place("WATER_LINE")
    foot = float(c.at[1]) - c.stand
    back = foot - c.belt
    if short:
        P = [(x, back + 60.0), (x, back + 23.0), (x, back - 14.0)]              # (its tool has room to go in as it drives)
        return [*P, (x + 11.0, back - 27.0), (x + 26.0, back - 41.0), (x + 43.0, back - 52.0)], (2,)
    P = [(x - 20.0, water + 60.0), (x - 13.0, water + 40.0), (x - 6.0, water + 18.0), (x - 1.0, water - 5.0), (x, water - 30.0), (x, foot - 10.0), (x, back + 20.0), (x, back - 24.0)]
    if not spot:
        y = back + 18.0
        return [*P[:5], *[(x, y + d) for d in (64.0, 48.0, 32.0, 16.0) if y + d < foot - 8.0], *_bend(x, y)], ()
    P += [(x + 20.0, back - 48.0), (x + 43.0, back - 67.0), (x + 71.0, back - 80.0), (x + 94.0, back - 86.0)]
    return P, (7,)


def coast(scene, **more):
    from ..core import coast as C
    from . import maker_coast
    s = scene.fresing
    s.env_detail = "DETAILED"
    maker_coast.make(scene, C.Coast(**{**COAST, **more}))
    s.sea.type = "NORTH_SEA"
    s.sea.beaufort = 2.0
    s.sea.swell_hs = 0.0
    return maker_coast.current(scene)


def set_up(scene, points=None, marks=None, depth=None, short: bool = False, spot: bool = False, **more) -> dict:
    """Beach, sea, machine, cables, the run and its film. Nothing is built. ``short``, ``spot``: ``line``'s."""
    from . import cable_run as R
    root = build.model_roots(scene)[0]
    got = machine(scene)
    coast(scene, **more)
    P, M = line(scene, short, spot) if points is None else (points, marks or ())
    top = got["rig"].top
    item = R.start(scene, top, P)
    s = scene.fresing
    s.soil.kind = "WET"
    R.digs(scene, named(scene, "DIGGING ARM"))
    if M:
        q = R.read(scene)
        R.put(scene, q["points"], q["own"], M, q["back"], q["z"])
    R._BUSY[0] = True
    for r in s.cable_run.sections:
        r.depth = (depth or DEPTH)[r.kind] if not isinstance(depth, float) else depth
    R._BUSY[0] = False
    R.apply(scene)
    a, b = R.set_up_film(scene)
    a.name, a.fps = ANIMATION, "25"
    return {**got, "animation": a, "step": b, "drive": item, "machine": top, "root": root}


def cables_of(scene) -> list:
    from . import cable_run as R
    from . import paths_ground
    return paths_ground.cables_of(scene, R.lay_of(scene, R.machine_of(scene)))


def result(scene) -> dict:
    """What the built film gives (tour, PC check, tests): ``slot`` m deep where it digs last, ``lie`` = m the cables lie over the slot's bottom there at
    most, ``pit`` = its depth at the last picture, ``ends`` = how many cable ends lie in it, ``marks`` = the highest ridge the tracks left
    where it turned, ``air`` / ``sunk`` = m the cables' ends stand over the pit's floor / lie in it at most, ``turf`` = pieces of torn grass, ``jump`` = the longest way between two pictures of one piece,
    ``goes_in`` = the share of its depth that is open at the guide's foot as the tool goes in again, ``between`` = m the ground stands over the slot's
    bottom between the pit and the tool as the pit opens, ``foot`` = m the guide's foot is behind the pit's upright end then."""
    from . import cable_run as R
    from . import maker_terrain, paths_ground, run_turf, soil
    q, rows = R.kept(scene)
    w, t = R.worked(scene), maker_terrain.current(scene)
    last = scene.frame_end
    out = {"pieces": len(q["pieces"]), "jump": max(float(np.hypot(*np.diff(rows[a - 1:b, :2], axis=0).T).max()) for a, b in q["pieces"])}
    scene.frame_set(last)
    soil.sync_for_render(scene)
    x, y, along, long, wide, deep = q["pit"][:6]
    spot = np.array([[x, y], [x + 0.3 * long * math.cos(along), y + 0.3 * long * math.sin(along)]])
    out["pit"] = -float(np.max(soil.dug(scene, spot[:, 0], spot[:, 1], last)))
    turn = next((g for g in w.run.gaps if abs(g.turn) > 0.1), None)
    if turn is not None:
        c, _h = w.run.place(turn.s0)
        a = np.linspace(0.0, 2 * math.pi, 240)
        ring = np.concatenate([np.c_[c[0] + d * np.cos(a), c[1] + d * np.sin(a)] for d in (4.0, 5.0, 6.0)])
        out["marks"] = float(np.max(soil.dug(scene, ring[:, 0], ring[:, 1], last)))
    ob = run_turf.find(scene)
    out["turf"] = 0 if ob is None else int(ob.get(run_turf.COUNT, 0))
    # where the last piece in which it digs ends: the slot behind the machine and the cables in it
    a, b = q["pieces"][[r.view for r in R.takes(scene)].index("ENDS") - 1]
    f = q["f0"] - 1 + b
    scene.frame_set(f)
    soil.sync_for_render(scene)
    row = rows[b - 1]
    depth = w.machine.tool.mouth_at(float(row[5]))
    m = np.array([row[0] + (depth[0] + 0.4) * math.cos(row[2]), row[1] + (depth[0] + 0.4) * math.sin(row[2])])
    out["slot"], out["wants"] = -float(np.min(soil.dug(scene, m[:1], m[1:], f))), float(row[5])
    # as the tool goes in again after the turn: how much of its depth the guide's foot has open under it
    out["goes_in"] = 1.0
    if turn is not None:
        k = next((k for k in range(1, len(rows)) if rows[k, 4] > turn.s0 + 1.0 and rows[k, 5] > 0.3 and rows[k, 6] >= 0), None)
        if k is not None:
            scene.frame_set(q["f0"] + k)
            soil.sync_for_render(scene)
            u = float(w.machine.tool.mouth_at(float(rows[k, 5]))[0]) + 0.1
            at = np.array([[rows[k, 0] + u * math.cos(rows[k, 2])], [rows[k, 1] + u * math.sin(rows[k, 2])]])
            out["goes_in"] = -float(soil.dug(scene, at[0], at[1], q["f0"] + k)[0]) / float(rows[k, 5])
    # the picture that opens the pit: what stands over the slot's bottom from the pit up to the part that digs (nothing may), how far the guide's
    # foot is from the pit's end
    f = q["f0"] - 1 + q["pieces"][[r.view for r in R.takes(scene)].index("ENDS")][0]
    scene.frame_set(f)
    soil.sync_for_render(scene)
    row, wall = rows[f - q["f0"]], 0.5 * long
    c, s = math.cos(along), math.sin(along)
    dig = (row[0] - x) * c + (row[1] - y) * s + max(float(b.outline[:, 0].max()) for b in w.machine.tool.at(float(row[5]))[0] if b.cuts is not None)
    u = np.arange(wall - 1.0, dig - 0.3, 0.1)
    out["between"] = float(np.max(soil.dug(scene, x + u * c, y + u * s, f))) + deep
    out["foot"] = (row[0] - x) * c + (row[1] - y) * s + float(w.machine.tool.mouth_at(float(row[5]))[0]) - wall
    ends, over = 0, 0.0
    for it in cables_of(scene):
        p = np.asarray(paths_ground.shape_now(scene, it)[0], float)
        k = np.argmin(np.hypot(p[:, 0] - m[0], p[:, 1] - m[1]) + 0.2 * np.abs(p[:, 2] + depth[1] - float(t.height(*m))))
        over = max(over, float(p[k, 2]) - float(t.height(*m)) + float(row[5]))
    scene.frame_set(last)
    air = []
    for it in cables_of(scene):
        p = np.asarray(paths_ground.shape_now(scene, it)[0], float)
        u = (p[:, 0] - x) * math.cos(along) + (p[:, 1] - y) * math.sin(along)
        floor = p[np.abs(u) < 0.5 * long - 0.2]                 # what lies over the pit's floor: how high is its underside there?
        if len(floor):
            air.append(floor[:, 2] - 0.5 * float(it.diameter) - np.asarray(t.height(floor[:, 0], floor[:, 1])) - soil.dug(scene, floor[:, 0], floor[:, 1], last))
        for e in (p[0], p[-1]):
            d = (e[0] - x) * math.cos(along) + (e[1] - y) * math.sin(along)
            ends += abs(d) < 0.5 * long and abs(-(e[0] - x) * math.sin(along) + (e[1] - y) * math.cos(along)) < 0.5 * wide
    out["ends"], out["lie"] = int(ends), over
    out["air"], out["sunk"] = (float(max(a.max() for a in air)), -float(min(a.min() for a in air))) if air else (math.inf, 0.0)
    return out


def camera(scene, got, cam) -> None:
    """The pit with the cables' ends and the machine beyond it, for a still at the last picture."""
    from mathutils import Vector

    from ..core import run_film
    from . import cable_run as R
    from . import maker_terrain
    pit = R.worked(scene).pit
    eye, look = run_film.over_pit((pit.x, pit.y, float(maker_terrain.current(scene).height(pit.x, pit.y)), pit.along, pit.long))
    cam.matrix_world = Vector(look - eye[0]).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.location = eye[0]
