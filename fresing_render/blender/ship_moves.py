"""Big ships that do something in the film (task 0890f): she goes deeper and comes up, takes a load that floats in, moves her ramp, cranes and hatches,
stands on her legs, holds her gangway still. The sums: ``core/ship_moves.py``; the ready moves: ``ship_ways.py``; water, tugs' lines and timber:
``ship_water.py``. Notes for whoever builds on it: ``tasks/0890/MOVES-API.md``.

A **Ship step** only records what is asked (``step``); ``bake`` works every ship out once all steps have said their part, after the transporters
(``transporter.bake``), so what drives on her deck goes up and down with her. Keys only: nothing here runs while the film plays.
"""
from __future__ import annotations

import json
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import boats as B, ship_flood as FL, ship_moves as M
from ..core.boats import bake as shapes, ship_frame as F
from . import boats as BB, build, drive as DR, transporter as T, tree_maps

HELPS = "fr_ship_helps"             # on a tug, a line, the timber, the water: the ship's empty it belongs to
HELP = "fr_ship_help"               # … and what it is: "TUG", "LINE", "CRIB", "FILM", "FALLS", "FLOOD", "SWELL" (ship_flood)
_STEPS: dict = {}                   # ship's name -> what its steps asked, in time
_PARTS: dict = {}                   # (her choices, level) -> {part: (its hinge on her, its move, what it rides on)}
_LIMITS: dict = {}                  # her choices -> ``core.ship_moves.Limits``
_COULD: dict = {}                   # what the ship shown in the panel can do
STATS: dict = {}                    # what the last Build found, per ship (tests, the panel)
GENTLE = 12.0                       # s before a float-off in which the tugs come
SLACK = 1.6                             # s a towline hangs loose before it is let go
AWAY = 80.0                         # m a tug goes off when its work is done
TUGS = ("harbour_tug_pods", "tug_pods", "sea_tug", "tractor_tug", "old_harbour_tug", "work_boat")     # the first one the app has


# ------------------------------------------------------------------------------------------------- the list

def items(scene):
    return scene.fresing.big_ships


def get(scene, name: str):
    return items(scene).get(name) if name else None


def top_of(scene, item):
    """Her empty, None when she is no longer in the scene."""
    ob = item.top if item is not None else None
    return ob if ob is not None and BB.TEXT in ob and scene.objects.get(ob.name) == ob else None


def active(scene):
    i = scene.fresing.big_ships_index
    return items(scene)[i] if 0 <= i < len(items(scene)) else None


def of(scene, root):
    return next((it for it in items(scene) if it.top == root), None)


def renamed(item) -> None:
    """A typed name: free, and passed on to her steps."""
    scene = item.id_data
    want = item.name.strip() or "Ship"
    others = {it.name for it in items(scene) if it != item}
    name, i = want, 2
    while name in others:
        name, i = f"{want} {i}", i + 1
    if item.name != name:
        item.name = name                                               # (this function again, with the free name)
        return
    was, item.name_was = item.name_was, name
    if was and was != name:
        for a in scene.fresing.animations:
            for b in a.blocks:
                if b.kind == "SHIP" and b.ship_of == was:
                    b.ship_of = name


def ship_root(ob):
    """The big ship or boat an object belongs to, None = none."""
    while ob is not None:
        if BB.TEXT in ob:
            return ob
        ob = ob.parent
    return None


def take(scene, root):
    """The ship into the list (once). -> her item"""
    it = of(scene, root)
    if it is None:
        it = items(scene).add()
        it.top = root
        it.name = B.title(BB.spec(root))
    scene.fresing.big_ships_index = next(i for i, q in enumerate(items(scene)) if q.top == root)
    return it


def layout(root):
    """Her ``ship_frame`` layout; ValueError for a small boat that is drawn whole."""
    sp = BB.spec(root)
    from ..core.boats import spec as SP
    if SP.design_of(sp).frame is None:
        raise ValueError(f"{B.title(sp)} is a small boat: only ships do these moves")
    return F.FRAME.layout(sp)


def is_ship(root) -> bool:
    try:
        return root is not None and bool(layout(root).free_deck())
    except (ValueError, KeyError):
        return False


def limits(root) -> M.Limits:
    text = root[BB.TEXT]
    if text not in _LIMITS:
        if len(_LIMITS) > 20:
            _LIMITS.clear()
        _LIMITS[text] = M.limits(layout(root))
    return _LIMITS[text]


def could(root) -> list:
    """Her works by what she is, without looking for her parts in the scene: for a panel."""
    mv = moves(root)
    key = id(mv)
    if _COULD.get("key") != key:
        _COULD.update(key=key, works=M.works({n: q for n, (_at, q, _on) in mv.items()}))
    return _COULD["works"]


def help_of(scene, root, what: str = "") -> list:
    """Her tugs, lines, timber, water, in order."""
    got = [o for o in scene.objects if HELP in o and o.get(HELPS) == root and (not what or o[HELP] == what)]
    return sorted(got, key=lambda o: (o[HELP], int(o.get("fr_ship_nr", 0))))


def mark(ob, root, what: str, nr: int = 0):
    ob[HELPS], ob[HELP], ob["fr_ship_nr"] = root, what, nr
    return ob


# ------------------------------------------------------------------------------------------------- her parts

def moves(root) -> dict:
    """{part: (its hinge on her, its move, the part it rides on)} of everything that moves on her."""
    level = root.get(BB.LEVEL, "near")
    key = (root[BB.TEXT], "light" if level == "far" else level)
    got = _PARTS.get(key)
    if got is None:
        sp = BB.spec(root)
        lay = F.FRAME.layout(sp)
        from ..core.boats import ship_frame as SF
        names, got, first = {"body"}, {}, True
        pieces = lay.pieces()
        for p in sorted(pieces, key=lambda q: q.module.role != "hull"):     # (the same names in the same order as ``boat_pieces.wanted``)
            meta = shapes.piece(p, key[1], 1.0, BB._folder())["meta"]
            if not first:
                SF.new_names([p.module.id], names)
            first = False
            node = SF.new_names(sorted(meta["moves"]), names)
            for n, q in meta["moves"].items():
                got[node[n]] = (tuple(float(a + b) for a, b in zip(p.at, q["at"])), q, node.get(q["on"], "body"))
        if len(_PARTS) > 20:
            _PARTS.clear()
        _PARTS[key] = got
    return got


def parts(root) -> dict:
    return {o[BB.PART]: o for o in BB._own(root)[0]}


def works(root) -> list:
    """What her parts can do (``core.ship_moves.Work``), only what is there as an object."""
    have = parts(root)
    return M.works({n: q for n, (_at, q, _on) in moves(root).items() if n in have})


def work(root, title: str):
    """The work called so – by its title or its id."""
    got = works(root)
    return next((w for w in got if w.title == title), None) or next((w for w in got if w.id == title), None)


def value_of(ob, move) -> float:
    """How far a part stands from where it is drawn: degrees or metres along its axis."""
    D = Matrix.Translation(-Vector(ob[BB.REST])) @ ob.matrix_basis
    a = Vector(move["axis"]).normalized()
    if move["how"] == "slide":
        return float(D.translation.dot(a))
    q = D.to_quaternion()
    return math.degrees(math.remainder(2 * math.atan2(Vector((q.x, q.y, q.z)).dot(a), q.w), 2 * math.pi))


def part_basis(ob, move, value: float) -> Matrix:
    a = Vector(move["axis"]).normalized()
    D = Matrix.Translation(a * value) if move["how"] == "slide" else Matrix.Rotation(math.radians(value), 4, a)
    return Matrix.Translation(Vector(ob[BB.REST])) @ D


def pose(root, w: M.Work, share: float) -> None:
    """A work of hers to ``share`` 0 … 1 in the project itself (not in the film)."""
    have, mv = parts(root), moves(root)
    for n in w.values:
        have[n].matrix_basis = part_basis(have[n], mv[n][1], float(w.at(share, n)))


def down_to_quay(scene, root, w: M.Work) -> M.Work:
    """A ramp's work with its end on the ground there: as it is drawn when nothing lies under it."""
    from . import ground_drag as GD
    if w.kind != "ramp":
        return w
    have, mv = parts(root), moves(root)
    chain = [n for n in ("ramp_1", "ramp_2", "ramp_3") if n in w.values] or list(w.values)
    first, last = chain[0], chain[-2] if len(chain) == 3 else chain[-1]
    me = have[last].data
    if me is None or not len(me.vertices):
        return w
    P = np.empty(3 * len(me.vertices), "f4")
    me.vertices.foreach_get("co", P)
    P = P.reshape(-1, 3).astype(float) + mv[last][0]
    lo, hi = float(mv[first][1]["lo"]), float(mv[first][1]["hi"])
    drawn = w.values[first][1]
    way = 1.0 if drawn > w.values[first][0] else -1.0
    tries = np.arange(max(lo, min(drawn - 14 * way, drawn + 14 * way)), min(hi, max(drawn - 14 * way, drawn + 14 * way)) + 1e-6, .25)
    tries = tries if way > 0 else tries[::-1]
    A = np.tile(np.eye(4), (len(tries), 1, 1))
    for n in chain[:chain.index(last) + 1]:
        A = A @ M.moved(mv[n][1], mv[n][0], tries if n == first else np.full(len(tries), w.values[n][1]))
    mid = P[np.argsort(P @ np.ones(3))[::max(1, len(P) // 400)]]
    W = np.array(root.matrix_world, float)
    ground = GD.Ground(scene, set(GD.members(scene, [root, *help_of(scene, root)])))
    best = None
    for i, a in enumerate(tries):
        Q = np.c_[mid, np.ones(len(mid))] @ (W @ A[i]).T
        tip = Q[np.argsort(Q[:, 2])[:12]]
        z, who = ground.under(tip[:, :2], tip[:, 2].max() + 3.0)
        ok = np.isfinite(z) & (who >= 0)
        if ok.any() and (tip[ok, 2] - z[ok]).min() <= .02:
            best = float(a)
            break
    if best is None:
        return w
    values = dict(w.values)
    values[first] = (values[first][0], best)
    if len(chain) == 3:                                                 # the foot lies flat again
        off = (best - drawn) * (1 if Vector(mv[first][1]["axis"]).dot(Vector(mv["ramp_3"][1]["axis"])) > 0 else -1)
        values["ramp_3"] = (values["ramp_3"][0], float(np.clip(-off, mv["ramp_3"][1]["lo"], mv["ramp_3"][1]["hi"])))
    return M.Work(w.id, w.title, w.kind, values, w.when)


def down_to_bed(scene, item, root, w: M.Work) -> M.Work:
    """A dredge pipe's work with its head on the seabed; without one it goes as deep as it is drawn."""
    depth = _seabed(scene, item)
    if depth is None:
        return w
    have, mv, P = parts(root), moves(root), {}
    for n in w.values:
        me = have[n].data
        if me is not None and len(me.vertices):
            q = np.empty(3 * len(me.vertices), "f4")
            me.vertices.foreach_get("co", q)
            q = q.reshape(-1, 3).astype(float) + mv[n][0]
            P[n] = q[::max(1, len(q) // 3000)] if len(q) > 6000 else q
    return M.Work(w.id, w.title, w.kind, M.to_bed(w.values, {n: mv[n] for n in w.values}, P, depth), w.when)


def ramp_ends(root, w: M.Work) -> tuple:
    """((3,) the hinge, (3,) the middle of its far end) of a ramp at work, on her."""
    have, mv = parts(root), moves(root)
    chain = [n for n in ("ramp_1", "ramp_2", "ramp_3") if n in w.values] or list(w.values)
    A, got = np.eye(4), []
    for n in chain:
        A = A @ M.moved(mv[n][1], mv[n][0], w.values[n][1])[0]
        me = have[n].data
        if me is not None and len(me.vertices):
            P = np.empty(3 * len(me.vertices), "f4")
            me.vertices.foreach_get("co", P)
            got.append((P.reshape(-1, 3).astype(float) + mv[n][0]) @ A[:3, :3].T + A[:3, 3])
    hinge, P = np.array(mv[chain[0]][0], float), got[-1]
    d = P[:, :2].mean(0) - hinge[:2]
    d /= max(np.hypot(*d), 1e-6)
    far = P[:, :2] @ d
    return hinge, P[far > far.max() - .5].mean(0)


# ------------------------------------------------------------------------------------------------- the load

def load_of(scene, item):
    """Her load, always the whole model: a part that was picked stands for what it belongs to."""
    from . import transporter_ways as TW
    ob = item.load
    if ob is None or scene.objects.get(ob.name) != ob:
        return None
    ob = TW._whole(ob)
    return ob if ob != item.top and scene.objects.get(ob.name) == ob else None


def to_ship(root) -> np.ndarray:
    return np.linalg.inv(np.array(root.matrix_world, float))


def seen(scene, ob, root) -> tuple:
    """(lowest corner, highest corner) of all a thing shows, on the ship as she lies now; ValueError when it shows nothing."""
    from . import ground_drag as GD
    S = to_ship(root)
    lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
    exact = GD._shapes(scene, GD.members(scene, [ob]).values())
    for o, W, a, b, ev in exact:
        if o.type == "MESH" and not ev and len(exact) < 400 and len(o.data.vertices) < 200000:
            P = np.empty(3 * len(o.data.vertices), "f4")
            o.data.vertices.foreach_get("co", P)
            P = P.reshape(-1, 3).astype(float)
        else:
            P = np.array([[x, y, z] for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])], float)
        Q = np.c_[P, np.ones(len(P))] @ (S @ np.array(W, float)).T
        lo, hi = np.minimum(lo, Q[:, :3].min(0)), np.maximum(hi, Q[:, :3].max(0))
    if not np.isfinite(lo).all():
        raise ValueError(f"'{DR.shown_name(ob)}' shows nothing: switch it on first")
    return lo, hi


def draught_of(item, ob, high: float) -> tuple:
    """(how deep it lies afloat, how that is known)."""
    if item.load_draught > 0:
        return float(item.load_draught), "as typed"
    if BB.TEXT in ob:
        sp = BB.spec(ob)
        from ..core.boats import spec as SP
        frame = SP.design_of(sp).frame
        own = B.floats(sp)
        return float(frame.layout(sp).size().deep if frame is not None else own.draught + own.below), "her own draught"
    return float(np.clip(high / 3, .4, 8.0)), "a third of its height, a guess"


def aboard_now(item, scene, lim: M.Limits) -> tuple:
    """(``core.Load``, does it stand on her deck in the project?, its corners)."""
    ob = load_of(scene, item)
    if ob is None:
        raise ValueError("Pick a load first: select it and press Make it her load")
    lo, hi = seen(scene, ob, item.top)
    mid = (lo + hi) / 2
    x0, x1, y0, y1 = lim.free
    on = x0 - 2 <= mid[0] <= x1 + 2 and y0 - 2 <= mid[1] <= y1 + 2 and lo[2] > lim.deck - .4
    deep, _how = draught_of(item, ob, float(hi[2] - lo[2]))
    bed = float(lo[2]) if on else lim.deck + float(item.crib)
    return M.Load((float(mid[0]), float(mid[1])), (float(hi[0] - lo[0]), float(hi[1] - lo[1])), float(lo[2]), deep, bed), on, (lo, hi)


def berth(load: M.Load, on: bool, lim: M.Limits) -> tuple:
    """(where its middle comes to on her (x, y), turned by, its size there): its own place aboard, else the middle of her free deck, long side along her."""
    if on:
        return load.at, 0.0, load.size
    x0, x1, y0, y1 = lim.free
    long, wide = load.size
    turn = 0.0 if long >= wide else math.pi / 2
    size = (max(long, wide), min(long, wide))
    if size[0] > x1 - x0:
        raise ValueError(f"The load is {size[0]:.0f} m long, her free deck {x1 - x0:.0f} m: it does not fit. Make her longer, or take a shorter load")
    return ((x0 + x1) / 2, (y0 + y1) / 2), turn, size


# ------------------------------------------------------------------------------------------------- the steps

def step_name(b, short: bool = False) -> str:
    part = b.ship_part or "part"
    say = {"SINK": f"{b.ship_down:.1f} m deeper" if b.ship_down > .005 else "floats again" if abs(b.ship_down) <= .005 else f"{-b.ship_down:.1f} m higher",
           "IN": "the load comes in", "OUT": "the load goes away", "PART": f"{part} {'to work' if b.ship_share > 50 else 'stowed'}" if b.ship_share in (0, 100) else f"{part} to {b.ship_share:.0f} %",
           "JACK": f"on her legs, {b.ship_air:.0f} m up" if b.ship_air > 0 else "down from her legs", "REACH": "the gangway reaches out", "LET_GO": "the gangway lets go"}[b.ship_does]
    if short:
        return say[0].upper() + say[1:]
    return f"{b.ship_of}: {say}" if b.ship_of else f"Big ship: {say}"


def step(k, b, f0: int, f1: int) -> None:
    """A Ship step (``steps/ship.py``): kept for ``bake``."""
    from . import animation
    item = get(k.scene, b.ship_of)
    name = animation.block_label(b)
    if top_of(k.scene, item) is None:
        k.warnings.append(f"'{name}': pick a ship for it (4 Motion > Big ships)")
        return
    q = {n: getattr(b, "ship_" + n) for n in ("does", "down", "trim", "heel", "part", "share", "shut", "turn", "air")}
    _STEPS.setdefault(item.name, []).append({**q, "f0": f0, "f1": max(f1, f0 + 1), "label": name})
    k.last_key = max(k.last_key, f1)


# ------------------------------------------------------------------------------------------------- the waves

def water_warning(scene) -> str:
    """Compare the fitted sea with the datum used for Build, including after Undo and reopen."""
    from . import ship_water, wading
    if not scene.fresing.anim_baked or not items(scene):
        return ""
    sea = wading.sea_object(scene)
    if sea is None:
        return ""
    level = float(sea.matrix_world.translation.z)
    for it in items(scene):
        root = top_of(scene, it)
        if root is None:
            continue
        if ship_water.SEA not in root:
            if it.water and any(o.get(HELP) == "FLOOD" for o in tree_maps.children(root)):
                return f"'{it.name}' has water from an earlier version. Press Build & play again."
            continue
        if abs(root[ship_water.SEA] - level) > .001:
            return f"The sea level changed for '{it.name}'. Undo the change or press Build & play again."
    return ""


def check_water(scene) -> None:
    problem = water_warning(scene)
    if problem:
        raise RuntimeError(problem)


def sea_moves(scene) -> bool:
    """Is there an open sea whose waves move ships?"""
    from . import surroundings
    root = surroundings.root_object()
    return root is not None and root.get("fr_kind") == "SEA" and surroundings.waterline(scene) is not None


def waves(scene, at, heading: float, length: float, beam: float, period: float, n: int, much: float = 1.0) -> dict:
    """{"heave", "pitch", "roll"} (n,) of a hull that lies at ``at`` (x, y), on the sea of this project; nothing without one. Bow up and port side up are above 0."""
    none = {q: np.zeros(n) for q in ("heave", "pitch", "roll")}
    if much <= 0 or not sea_moves(scene):
        return none
    from . import vessel_sail as VS
    from ..core import vessel_motion as VM
    rows, make, _key = VS._sea(scene)
    if not len(rows):
        return none
    ox, oy = VS._sea_place(scene)
    mo = VM.steady(rows, make(length, beam, period), at[0] - ox, at[1] - oy, heading)[0]
    t = np.arange(1, n + 1) * float(scene.render.fps_base) / float(scene.render.fps)
    got = mo.sample(t)
    return {"heave": much * np.broadcast_to(got["heave"], (n,)), "pitch": much * np.broadcast_to(got["pitch"], (n,)), "roll": -much * np.broadcast_to(got["roll"], (n,))}


# ------------------------------------------------------------------------------------------------- Build

def bake(k, f_end: int) -> None:
    """After the transporters, before any key is written: every ship at every picture, with all that goes along with her."""
    scene = k.scene
    asked = dict(_STEPS)
    _STEPS.clear()
    STATS.clear()
    later, taken = [], {}
    for item in items(scene):
        root = top_of(scene, item)
        if root is None:
            continue
        steps = sorted(asked.get(item.name, []), key=lambda q: q["f0"])
        if not steps and not (item.waves > 0 and sea_moves(scene)):
            continue
        try:
            _one(k, item, root, steps, int(f_end), later, taken)
        except ValueError as exc:
            k.warnings.append(f"'{item.name}': {exc}")
    for fn in later:                                                   # gangways last: what they reach for may be on another ship
        fn()


def _own_rows(k, root, n: int, home) -> tuple:
    """(n, 4, 4) how other steps or a transporter move her already, on herself; and whether they do."""
    if root.name not in k.okeys:
        return np.tile(np.eye(4), (n, 1, 1)), False
    return np.linalg.inv(home) @ T._world_rows(k, root, n), True


def _one(k, item, root, steps, n: int, later: list, taken: dict) -> None:
    from . import ship_water as SW, surroundings, vessel_motion
    scene, fps = k.scene, float(k.scene.render.fps) / float(k.scene.render.fps_base)
    lay = layout(root)
    lim = M.limits(lay)
    said = []
    with vessel_motion.at_rest(scene):
        bpy.context.view_layer.update()
        home = np.array(root.matrix_world, float)
        sea = surroundings.waterline(scene)
        if sea is not None and steps and abs(sea - home[2, 3]) > .3:
            said.append(f"she does not lie on the sea of this project: the water is at {sea:.1f} m, she at {home[2, 3]:.1f} m. Move her {'up' if sea > home[2, 3] else 'down'} by {abs(sea - home[2, 3]):.1f} m")
        sinks = [q for q in steps if q["does"] == "SINK"]
        for q in sinks:
            if q["down"] > lim.most + .01:
                said.append(f"'{q['label']}': {q['down']:.1f} m is deeper than she may go. She stops at {lim.most:.1f} m: {lim.why}")
        dry = _seabed(scene, item)
        if dry is not None and sinks and lim.draught + min(max(q["down"] for q in sinks), lim.most) > dry - .5:
            said.append(f"her keel would touch the seabed: the water is {dry:.0f} m deep there and she lies {lim.draught + min(max(q['down'] for q in sinks), lim.most):.0f} m deep. "
                        "Make the sea deeper (5 Scene & Render > Background & surroundings)")
        down = M.track(n, 0.0, [(q["f0"], q["f1"], min(q["down"], lim.most)) for q in sinks])
        trim = np.radians(M.track(n, 0.0, [(q["f0"], q["f1"], q["trim"]) for q in sinks]))
        heel = np.radians(M.track(n, 0.0, [(q["f0"], q["f1"], q["heel"]) for q in sinks]))
        if item.dip > 0 and lim.sinks:                                  # her deck goes through the water stern first
            out = (lim.deck - down) / 2.6
            going = np.abs(np.gradient(down)) > 1e-6 if n > 1 else np.zeros(1, bool)
            trim = trim + math.radians(item.dip) * np.where(np.abs(out) < 1, .5 + .5 * np.cos(np.pi * np.clip(out, -1, 1)), 0.0) * _soft(going)
        w_own = _works(k, item, root, steps, n, said)
        legs, up, ramps = w_own.pop("legs"), w_own.pop("up"), w_own.pop("ramps")
        if np.abs(legs).max() > 0:                                     # on her legs the water does not carry her: she is level, as high as they hold her
            stands = np.clip(np.abs(legs + up) / max(float(np.abs(legs + up).max()), 1e-6), 0, 1)
            firm = np.maximum(M.ease(stands), up > .01)
            if (firm * (np.abs(down) + np.abs(np.degrees(trim)) + np.abs(np.degrees(heel))) > .05).any() and any(q["does"] == "SINK" for q in steps):
                said.append("she stands on her legs for a part of the film: going deeper and leaning do nothing until she floats again")
            down, trim, heel = down * (1 - firm), trim * (1 - firm), heel * (1 - firm)
        f = lay.floats()
        rig = vessel_motion.rig_of(root)
        much = 0.0 if rig is not None else item.waves / 100.0
        share = M.wave_share(down, np.maximum(up, 1.0 * (np.abs(legs) > .98 * np.abs(legs).max()) if np.abs(legs).max() > 0 else up), max(lim.most, 1.0))
        mid = home[:2, 3]
        head = math.atan2(home[1, 0], home[0, 0])
        wv = waves(scene, mid, head, f.length, f.beam, f.roll_period, n, much)
        S = M.poses(down - up, trim + share * wv["pitch"], heel + share * wv["roll"], share * wv["heave"])
        base, moved = _own_rows(k, root, n, home)
        S = base @ S
        world = home @ S @ np.linalg.inv(home)                         # what she does to whatever stands on her, in the world
        still = np.abs(S - np.eye(4)).max() < 1e-7
        ramps = [(*ramp_ends(root, w), w, much) for w, much in ramps]
        for hinge, foot, w, much_ in ramps:                              # its end stays on the quay while she goes up and down
            first = next(iter(w.values))
            a, r = np.array(moves(root)[first][1]["axis"], float), foot - hinge
            lift = float(np.cross(a / np.linalg.norm(a), r)[2])
            dz = (S @ np.array([*foot, 1.0]))[:, 2] - foot[2]
            if abs(lift) > 1.0:
                w_own[first] = w_own[first] - np.degrees(np.clip(dz / lift, -.2, .2)) * much_ ** 4
        load_info = _load(k, scene, item, root, lay, lim, steps, S, home, down, n, said, much, taken)
        with tree_maps.operation(reads=True):
            gone = _aboard(k, scene, item, root, lay, n, ramps, {*load_info.pop("on_load", ()), *taken}) if not still else []
        if not still:
            _set(k, root, home @ S)
            for ob, W, w in gone:
                A = world if w is None else _partly(world, w)
                _set(k, ob, A @ W)
        _part_keys(k, root, w_own, n)
        water = None
        level = float(home[2, 3]) if sea is None else sea
        relative = S
        if item.water and (sinks or (lim.sinks and not still)):
            # Water uses the real sea as zero, even when Fit moved it since the ship was placed.
            relative = home @ S
            relative[:, 2, 3] -= level
            a = lay.areas["main"]
            rim = FL.rim(lay.form.edge, float(a.x0), float(a.x1), FL.spacing(lay.beam))
            water = M.water(lim.deck, relative, lim.free, fps, rim)
            if not sinks and water.out.min() >= -FL.LEAST:
                water = None
        foot = load_info.pop("foot", None)
        def on_it(g, i):                                                # her deck as the sea finds it: timber lets it through slowly, a load that stands on the plates does not
            if foot is None:
                return g
            box = [(foot["at"][0] - foot["size"][0] / 2, foot["at"][0] + foot["size"][0] / 2, foot["at"][1] - foot["size"][1] / 2, foot["at"][1] + foot["size"][1] / 2)]
            return FL.stood(g, slow=box) if foot["gap"] > .1 else FL.stood(g, solid=box) if load_info["rides"][i] else g
        # Without a sea the ship's home height is only a working level for the front.
        if water is not None and sea is not None:
            root[SW.SEA] = sea
        SW.keys(k, scene, item, root, lay, lim, water, relative, n, fps, on_it, level)
    STATS[item.name] = {"down": float(down.max()), "up": float(up.max()), "aboard": [ob.name for ob, _W, _w in gone], "gangway_off": None, "said": list(said), "deck_under": float(-(lim.deck - down).min()), **load_info}
    k.warnings += [f"'{item.name}': {t}" for t in dict.fromkeys(said)]
    if any(q["does"] in ("REACH", "LET_GO") for q in steps):
        name, W = item.name, home @ S

        def reach_out():
            own, words = {}, []
            with vessel_motion.at_rest(scene):
                bpy.context.view_layer.update()
                STATS[name]["gangway_off"] = _gangway(k, scene, item, root, steps, n, W, rig, own, words)
                _part_keys(k, root, own, n)
            k.warnings += [f"'{name}': {t}" for t in dict.fromkeys(words)]
        later.append(reach_out)


def _soft(on) -> np.ndarray:
    """1 where she moves, fading over some pictures to 0 where she does not."""
    v = on.astype(float)
    m = min(25, max(len(v) // 8, 1))
    return np.convolve(np.r_[np.full(m, v[0]), v, np.full(m, v[-1])], np.ones(2 * m + 1) / (2 * m + 1), "valid")


def _seabed(scene, item) -> float | None:
    """How deep the water is there: typed, else the sea's own; None = not known."""
    if item.bed > 0:
        return float(item.bed)
    from . import surroundings
    a, b = surroundings.seabed_z(scene), surroundings.waterline(scene)
    return float(b - a) if a is not None and b is not None else None


def _set(k, ob, W) -> None:
    """Keys that put ``ob`` at the world places ``W``; what stood in ``k.okeys`` is in ``W`` already."""
    k.okeys.pop(ob.name, None)
    T._set_rows(k, ob, W)


def _partly(world, w) -> np.ndarray:
    out = np.eye(4) + w[:, None, None] * (world - np.eye(4))
    mix = np.nonzero((w > 1e-6) & (w < 1 - 1e-6))[0]
    for i in mix.tolist():
        out[i] = M._upright(out[i])
    return out


# ---- her parts

def _works(k, item, root, steps, n: int, said) -> dict:
    """{part: (n,) its value}, with "legs" and "up": the legs' slide and how far they lift her."""
    mv, have = moves(root), parts(root)
    known = {w.id: w for w in works(root)}
    out, now, share, ramps = {}, {}, {}, {}

    def value(node):
        if node not in out:
            now[node] = value_of(have[node], mv[node][1])
            out[node] = np.full(n, now[node])
        return now[node]
    frames = np.arange(1, n + 1, dtype=float)
    first = set()
    for q in steps:
        if q["does"] != "PART":
            continue
        w = next((w for w in known.values() if w.title == q["part"]), None) or known.get(q["part"])
        if w is None or w.kind in ("legs", "gangway"):
            said.append(f"'{q['label']}': she has no part '{q['part']}' that moves so: pick another one" if w is None else
                        f"'{q['label']}': pick {'Goes up on her legs' if w.kind == 'legs' else 'The gangway reaches out'} for that")
            continue
        if w.id not in first and w.kind in ("ramp", "pipe"):
            w = known[w.id] = down_to_quay(k.scene, root, w) if w.kind == "ramp" else down_to_bed(k.scene, item, root, w)
        for node in w.values:
            value(node)
        if w.id not in share:
            if q["shut"]:
                for node in w.values:
                    now[node] = w.values[node][0]
                    out[node][:] = now[node]
                share[w.id] = 0.0
            else:
                big = max(w.values, key=lambda c: abs(w.values[c][1] - w.values[c][0]))
                a, b = w.values[big]
                share[w.id] = float(np.clip((now[big] - a) / (b - a), 0, 1)) if abs(b - a) > 1e-6 else 0.0
                share[w.id] = round(share[w.id], 2)
        first.add(w.id)
        i = min(max(q["f0"], 1), n) - 1
        u = np.clip((frames[i:] - q["f0"]) / (q["f1"] - q["f0"]), 0, 1)
        s0, s1 = share[w.id], q["share"] / 100.0
        if w.kind == "ramp":
            ramps.setdefault(w.id, (w, np.full(n, s0)))[1][i:] = s0 + (s1 - s0) * u
        for node in w.values:
            lo, hi = float(mv[node][1]["lo"]), float(mv[node][1]["hi"])
            if w.kind == "crane" and node.partition("_slew")[1]:
                a, b = w.when.get(node, (0, 1)) if s1 >= s0 else (0.0, .65)
                v = now[node] + (q["turn"] - now[node]) * M.ease((u - a) / (b - a))
            else:
                v = w.at(s0 + (s1 - s0) * u, node) + (now[node] - float(w.at(s0, node))) * (1 - M.ease(u))
            v = np.clip(v, min(lo, now[node]), max(hi, now[node]))
            out[node][i:] = v
            now[node] = float(v[-1]) if len(v) else now[node]
        share[w.id] = s1
    legs, up = np.zeros(n), np.zeros(n)
    jacks = [q for q in steps if q["does"] == "JACK"]
    w = next((w for w in known.values() if w.kind == "legs"), None)
    if jacks and w is None:
        said.append(f"'{jacks[0]['label']}': she has no legs")
    elif jacks:
        node = next(iter(w.values))
        me = have[node].data
        foot = mv[node][0][2] + (min(v[2] for v in have[node].bound_box) if me is not None else 0.0)
        depth = _seabed(k.scene, item) or 35.0
        lo = max(float(mv[c][1]["lo"]) for c in w.values)
        if depth + foot < -.05:
            said.append(f"the water is {depth:.0f} m deep there and her feet hang {-foot:.0f} m deep already: make the water deeper (Water depth, in 4 Motion > Big ships)")
        legs, up, words = M.jack(n, [(q["f0"], q["f1"], q["air"]) for q in jacks], max(depth + foot, 0.0), lo)
        said += words
        for c in w.values:
            out[c] = legs.copy()
    for w in known.values():                                           # one that is down all along, without a step of its own
        if w.kind == "ramp" and w.id not in ramps:
            first = next(iter(w.values))
            if abs(value_of(have[first], mv[first][1]) - w.values[first][1]) < 15:
                value(first)
                ramps[w.id] = (w, np.ones(n))
    return {**out, "legs": legs, "up": up, "ramps": list(ramps.values())}


def _part_keys(k, root, values: dict, n: int) -> None:
    mv, have = moves(root), parts(root)
    for node, v in values.items():
        ob, m = have[node], mv[node][1]
        if np.ptp(v) < 1e-9 and abs(v[0] - value_of(ob, m)) < 1e-5:
            continue
        if T.HOME not in ob:
            ob[T.HOME] = json.dumps([a for row in ob.matrix_basis for a in row] + [ob.rotation_mode])
        rest = np.linalg.inv(np.array(build.rest_basis(ob), float))
        at = np.array(ob[BB.REST], float)
        D = M.moved(m, (0, 0, 0), v)
        D[:, :3, 3] += at
        k.okeys[ob.name] = T._thin(np.einsum("ij,njk->nik", rest, D))


def _gangway(k, scene, item, root, steps, n: int, W, rig, values: dict, said) -> float | None:
    """Her gangway's tip on its spot while she moves. -> the most it is off (m)."""
    mine = [q for q in steps if q["does"] in ("REACH", "LET_GO")]
    if not mine:
        return None
    w = next((w for w in works(root) if w.kind == "gangway"), None)
    if w is None:
        said.append(f"'{mine[0]['label']}': she has no gangway")
        return None
    to = item.gangway_to
    if to is None or scene.objects.get(to.name) != to:
        said.append(f"'{mine[0]['label']}': pick where the gangway goes (Gangway to, in 4 Motion > Big ships)")
        return None
    mv, have = moves(root), parts(root)
    nodes = list(w.values)
    hinges, three = [mv[c][0] for c in nodes], [mv[c][1] for c in nodes]
    tip = gangway_tip(root, nodes)
    goal = np.concatenate([_moves_of(k, scene, to, n)[:, :3, 3], np.ones((n, 1))], 1)
    if rig is not None:                                                # vessel motion moves her: its movement comes in front of her own
        from . import lifting_sea
        way = lifting_sea.Way(root)
        spf = float(scene.render.fps_base) / float(scene.render.fps)
        W = np.stack([np.array(way.at(f, f * spf), float) for f in range(1, n + 1)]) @ W
    g = np.einsum("nij,nj->ni", np.linalg.inv(W), goal)[:, :3]
    rest = np.array([value_of(have[c], mv[c][1]) for c in nodes])
    v, off = M.reach(three, hinges, tip, g, first=rest)
    frames = np.arange(1, n + 1, dtype=float)
    much = np.zeros((n, 3))
    windows = ((0.0, .6), (.3, .85), (.45, 1.0))
    for q in mine:
        i = min(max(q["f0"], 1), n) - 1
        u = np.clip((frames[i:] - q["f0"]) / (q["f1"] - q["f0"]), 0, 1)
        for j, (a, b) in enumerate(windows):
            much[i:, j] = M.ease((u - a) / (b - a)) if q["does"] == "REACH" else 1 - M.ease((u - (1 - b)) / (b - a))
    v[:, 0] = rest[0] + np.degrees(np.unwrap(np.radians(v[:, 0] - rest[0])))
    for j, c in enumerate(nodes):
        values[c] = rest[j] + (v[:, j] - rest[j]) * much[:, j]
    held = much.min(1) > .999
    worst = float(off[held].max()) if held.any() else 0.0
    if worst > .10:
        said.append(f"her gangway does not reach: its tip is {worst:.1f} m from '{DR.shown_name(to)}' at the most. Put the ship nearer or straighter to it, or let her move less on the waves")
    return worst


def _moves_of(k, scene, ob, n: int) -> np.ndarray:
    """(n, 4, 4) where a thing is at every picture: by the steps of this film, by keys of its own, and by what it hangs on."""
    from . import animation
    here = np.array(ob.matrix_world, float)
    if ob.name in k.okeys:
        own = T._world_rows(k, ob, n)
    else:
        own = np.tile(here, (n, 1, 1))
        bag = animation._bag(ob) if ob.animation_data is not None else None
        curves = {c.array_index: c for c in bag.fcurves if c.data_path == "location"} if bag is not None else {}
        if curves:
            P = np.linalg.inv(np.array(ob.matrix_world, float) @ np.linalg.inv(np.array(ob.matrix_basis, float)))
            now = here[:3, 3] @ P[:3, :3].T + P[:3, 3]                    # where it is, beside what it hangs on
            L = np.array([[curves[i].evaluate(f) if i in curves else now[i] for i in range(3)] for f in range(1, n + 1)])
            own[:, :3, 3] = L @ np.linalg.inv(P)[:3, :3].T + np.linalg.inv(P)[:3, 3]
    up = ob.parent
    if up is None:
        return own
    return _moves_of(k, scene, up, n) @ np.linalg.inv(np.array(up.matrix_world, float)) @ own


def gangway_tip(root, nodes) -> tuple:
    """The end of the walkway on her, as drawn."""
    ob, (at, m, _on) = parts(root)[nodes[2]], moves(root)[nodes[2]]
    if ob.data is None or not len(ob.data.vertices):
        return at
    P = np.empty(3 * len(ob.data.vertices), "f4")
    ob.data.vertices.foreach_get("co", P)
    P = P.reshape(-1, 3).astype(float)
    a = np.array(m["axis"], float)
    a /= np.linalg.norm(a)
    s = P @ a
    end = P[s > s.max() - .6]
    p = (end.min(0) + end.max(0)) / 2
    p[2] = end[:, 2].min()
    return tuple(float(q) for q in p + at)


# ---- what stands on her

_NOT = {"CAMERA", "LIGHT", "SPEAKER", "LIGHT_PROBE"}


def _aboard(k, scene, item, root, lay, n: int, ramps=(), others=()) -> list:
    """[(thing, (n, 4, 4) its places by its own keys, None = aboard all along or (n,) how much it goes along)] of what stands on her without hanging on
    her: things on the deck, and what drives onto it, but for ``others`` (names). On a ramp (``ramps``) it goes along more and more from the quay to
    the hinge, as the ramp does. A group with things aboard and things ashore is taken apart."""
    from . import ground_drag as GD, surroundings
    maps = tree_maps.reading()
    inv = to_ship(root)
    s = lay.size()
    half = lay.beam / 2
    skip = {root, load_of(scene, item), *help_of(scene, root), *(top_of(scene, it) for it in items(scene) if it != item)}
    out = []
    todo = [ob for ob in scene.objects if ob.parent is None]
    while todo:
        ob = todo.pop()
        if ob in skip or ob.name in others or ob.type in _NOT or HELP in ob or ob.get(surroundings.TAG) or BB.TEXT in ob and of(scene, ob) is not None:
            continue
        keyed = ob.name in k.okeys
        kids = maps.children(ob) if ob.type == "EMPTY" and ob.instance_type == "NONE" and build.PROP_KIND not in ob else []
        if not keyed and ob.type == "EMPTY" and not kids and ob.instance_type == "NONE" and build.PROP_KIND not in ob:
            continue
        lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
        far = False
        for _o, W, a, b, _ev in GD._shapes(scene, GD.members(scene, [ob]).values()):
            C = np.array([[x, y, z, 1.0] for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])]) @ (inv @ np.array(W, float)).T
            lo, hi = np.minimum(lo, C[:, :3].min(0)), np.maximum(hi, C[:, :3].max(0))
            if (hi - lo)[0] > 1.2 * (s.bow - s.stern) + 20:            # the quay, the sea, a hall
                far = True
                break
        if not np.isfinite(lo).all():
            continue
        if not keyed and kids and (far or lo[0] < s.stern - 10 or hi[0] > s.bow + 10 or lo[1] < -half - 10 or hi[1] > half + 10):
            if far or lo[0] < s.bow and hi[0] > s.stern and lo[1] < half and hi[1] > -half:
                todo += kids
                continue
        if far:
            continue
        mid = (lo + hi) / 2
        if not keyed:
            if s.stern < mid[0] < s.bow and abs(mid[1]) < half and lo[2] > .3:
                out.append((ob, np.tile(np.array(ob.matrix_world, float), (n, 1, 1)), None))
            continue
        W = T._world_rows(k, ob, n)
        own = np.linalg.inv(np.array(ob.matrix_world, float)) @ np.linalg.inv(inv) @ np.array([mid[0], mid[1], lo[2], 1.0])
        P = np.einsum("ij,njk,k->ni", inv, W, own)
        inside = np.minimum(np.minimum(P[:, 0] - s.stern, s.bow - P[:, 0]), half - np.abs(P[:, 1]))
        w = M.ease((inside + 3.0) / 6.0)
        for hinge, foot, *_ in ramps:
            r = foot[:2] - hinge[:2]
            q = P[:, :2] - hinge[:2]
            t, side = q @ r / (r @ r), np.abs(q @ np.array([-r[1], r[0]])) / np.hypot(*r)
            w = np.where((t > 0) & (side < 9.0), np.clip(1 - t, 0, 1), np.where((side < 9.0) & (t > -.6), 1.0, w))
        w = w * (P[:, 2] > .2)
        if w.max() > 0:
            out.append((ob, W, w))
    return out


def on_load(scene, item) -> list:
    """The loose things that stand on her load: they go where it goes."""
    from . import ground_drag as GD, surroundings
    ob, root = load_of(scene, item), item.top
    inv = to_ship(root)
    out = []
    with tree_maps.operation(reads=True):
        lo, hi = seen(scene, ob, root)
        mid, half = (lo + hi) / 2, (hi - lo) / 2
        for q in scene.objects:
            if q.parent is not None or q in (ob, root) or q.type in _NOT or HELP in q or q.get(surroundings.TAG):
                continue
            p = inv @ np.array([*q.matrix_world.translation, 1.0])
            if (np.abs(p[:2] - mid[:2]) > half[:2] * 2 + 20).any():      # (its origin far off: only a look at what is near)
                continue
            try:
                a, b = seen(scene, q, root)
            except ValueError:
                continue
            c = (a + b) / 2
            if (np.abs(c - mid)[:2] < half[:2]).all() and lo[2] + .05 < a[2] < hi[2] + .3 and ((b - a)[:2] < 2 * half[:2] + 2).all():
                out.append(q)
    return out


# ---- the load, the tugs

def _load(k, scene, item, root, lay, lim, steps, S, home, down, n: int, said, much: float, taken: dict) -> dict:
    """The load with what stands on it, the tugs and their lines at every picture. ``taken`` = {load: the ship that has it in this film}."""
    from . import ship_ways as SY
    ob = load_of(scene, item)
    tows = [q for q in steps if q["does"] in ("IN", "OUT")]
    if ob is None:
        if tows:
            said.append(f"'{tows[0]['label']}': pick a load first (4 Motion > Big ships)")
        return {}
    if (tows or np.abs(S - np.eye(4)).max() > 1e-7) and taken.setdefault(ob.name, item.name) != item.name:
        said.append(f"'{DR.shown_name(ob)}' is the load of {taken[ob.name]} in this film: only one ship can take it. Give the second ship an animation of its own")
        return {}
    if tows:
        try:
            SY.dress_again(scene, item, tows[0]["does"] == "IN")
        except ValueError as exc:
            said.append(str(exc))
            return {}
    load, on, (lo, hi) = aboard_now(item, scene, lim)
    if not on and not tows:
        return {}
    spot, turn, size = berth(load, on, lim)
    plan = SY.plan(item, lay, lim, load, on, spot, turn, size, max((float(down[min(q["f0"], n) - 1]) for q in tows), default=0.0)) if tows else None
    if plan and plan["tight"]:
        said.append("her house and towers leave the tugs no free way there: take fewer tugs or none, or let the load come in over another side")
    if ob.name in k.okeys:
        said.append(f"another step moves '{DR.shown_name(ob)}' too: she takes it along, and that step does nothing. Put it in an animation of its own")
    ways = []
    for q in tows:
        way = plan["way"] if q["does"] == "IN" else plan["way"][::-1]
        ways.append((q["f0"], M.timed(way, q["f1"] - q["f0"])))
    start = tuple(ways[0][1][0]) if tows and tows[0]["does"] == "IN" else None if on else (*load.at, 0.0)
    head = math.atan2(home[1, 0], home[0, 0])
    at = (home @ np.array([*spot, 0, 1.0]))[:2]
    long, wide = max(size), min(size)
    wv = waves(scene, at, head, long, wide, max(3.0, 2 * wide ** .5), n, .7 * much)
    got = M.carry(S, load, ways, start, lim.free, wv["heave"])
    if got["stuck"]:
        q = next((q for q in tows if q["f0"] <= got["stuck"][0] <= q["f1"] + 1), tows[0])
        need = lim.deck + (load.bed - lim.deck) + load.draught + M.CLEAR
        said.append(f"'{q['label']}': the load stands on her there, the water does not carry it. It lies {load.draught:.1f} m deep: let her go {need:.1f} m down before" +
                    (f" – more than she may ({lim.most:.1f} m): a lighter load lies less deep (Lies deep)" if need > lim.most else ""))
    inv = np.linalg.inv(home)
    Move, along = home @ got["M"] @ inv, on_load(scene, item)
    along = [q for q in along if q.name not in k.okeys]
    for q in along:
        _set(k, q, Move @ np.array(q.matrix_world, float))
    W = Move @ np.array(ob.matrix_world, float)
    if np.abs(W - W[0]).max() > 1e-6 or np.abs(W[0] - np.array(ob.matrix_world, float)).max() > 1e-5:
        _set(k, ob, W)
    _tugs(k, scene, item, root, lay, steps, tows, plan, got, load, size, home, n, much, said)
    return {"on_load": [q.name for q in along], "rides_from": M.rides_from(got["rides"]), "rides": got["rides"], "scrapes": got["scrapes"], "side": plan["side"] if plan else None, "draught": load.draught,
            "foot": {"at": tuple(spot), "size": tuple(size), "gap": float(load.bed - lim.deck)}}


def _tugs(k, scene, item, root, lay, steps, tows, plan, got, load, size, home, n: int, much: float, said: list) -> None:
    from . import ship_water as SW
    tugs, lines = help_of(scene, root, "TUG"), help_of(scene, root, "LINE")
    if not tugs:
        return
    if not tows:
        for o in lines:
            k.vkeys[o.name] = [(1, True, "CONSTANT", "AUTO")]
        return
    tugs = [t for t in tugs if BB.TEXT in t]
    if not tugs:
        return
    frames = np.arange(1, n + 1, dtype=float)
    at0 = np.array([*load.at, 0, 1.0])
    P = np.einsum("nij,j->ni", got["M"], at0)[:, :2]                      # the load's middle on her at rest
    yaw = np.arctan2(got["M"][:, 1, 0], got["M"][:, 0, 0]) - plan["turn"]
    fps = float(scene.render.fps)
    own = B.floats(BB.spec(tugs[0]))
    long_t = float(own.length)
    spots = (plan["tugs"] + [(0.0, 0.0, 0.0, 0.0)] * len(tugs))[:len(tugs)]
    show, trips, span = np.zeros(n, bool), [], 14 * fps
    for q in tows:
        if q["does"] == "IN":                                            # they let go when she starts to come up
            f = next((r["f0"] for r in steps if r["does"] == "SINK" and r["f0"] >= q["f1"] - 1), q["f1"])
            trips.append((f + .4 * fps, f + .4 * fps + span, 1.0))
            show |= (frames >= q["f0"]) & (frames <= f)
        else:                                                            # they come before the load floats, and stay with it
            f = max(q["f0"] - GENTLE * fps, 1)
            trips.append((f, max(q["f0"] - .5 * fps, f + 1), 0.0))
            show |= frames >= q["f0"]
    off = AWAY * M.track(n, 0.0 if tows[0]["does"] == "IN" else 1.0, trips)
    lies, ship = plan["way"][0], lay.size()                             # a load close beside her: they wait near it, and run ahead only while her deck is under
    half = (size[0] if plan["side"] == "ASTERN" else size[1]) / 2
    back, room = M.held_back(spots, (*lies[:2], float(lies[2]) - plan["turn"]), long_t, float(own.beam), half, (ship.stern, ship.stern + lay.length, -lay.beam / 2, lay.beam / 2))
    if not room:
        said.append(f"'{tows[0]['label']}': the load lies so close to her that the tugs have no room between them: put it further away from her")
    run = 6.0 * fps
    ahead = M.track(n, 0.0 if tows[0]["does"] == "IN" else 1.0, [(q["f0"], q["f0"] + run, 1.0) if q["does"] == "IN" else (max(q["f1"] - run, q["f0"]), q["f1"], 0.0) for q in tows])
    fore, side, by = zip(*(M.leave(off, q[3]) for q in spots))
    c, s = np.cos(yaw), np.sin(yaw)
    for i, (tug, (x, y, h, _bend), b) in enumerate(zip(tugs, spots, back)):
        x, y = x - b * (1 - ahead) * math.cos(h), y - b * (1 - ahead) * math.sin(h)
        e = h + yaw                                                      # all of them look away from the load
        px, py = P[:, 0] + c * x - s * y + fore[i] * np.cos(e) - side[i] * np.sin(e), P[:, 1] + s * x + c * y + fore[i] * np.sin(e) + side[i] * np.cos(e)
        e = e + by[i]
        wv = waves(scene, (home @ np.array([px[0], py[0], 0, 1.0]))[:2], h, long_t, float(own.beam), 4.0, n, much)
        Z = np.tile(np.eye(4), (n, 1, 1))
        Z[:, 0, 0], Z[:, 0, 1], Z[:, 1, 0], Z[:, 1, 1], Z[:, 0, 3], Z[:, 1, 3] = np.cos(e), -np.sin(e), np.sin(e), np.cos(e), px, py
        _set(k, tug, home @ Z @ M.poses(np.zeros(n), wv["pitch"], wv["roll"], wv["heave"]))
    slack = np.ones(n) * SW.SAG                                         # they let go: the lines hang down in the water before they are gone (and are picked up so)
    for f in np.nonzero(np.diff(show.astype(int)))[0] + 1:
        away = f - 1 - np.arange(n) if show[f - 1] else np.arange(n) - f
        slack = np.maximum(slack, np.where((away >= 0) & (away < SLACK * fps), SW.SAG + (SW.LOOSE - SW.SAG) * M.ease(1 - away / (SLACK * fps)), 0))
    for o in lines:
        SW.sag(o, slack)
        k.vkeys[o.name] = [(1, not bool(show[0]), "CONSTANT", "AUTO")] + [(int(f) + 1, not bool(show[f]), "CONSTANT", "AUTO") for f in np.nonzero(np.diff(show))[0] + 1]


# ------------------------------------------------------------------------------------------------- Stop, and joined to the rest

def after_clear(scene) -> None:
    """Stop, or Build's own clear. Where everything stood is put back by ``transporter.after_clear`` (``transporter.HOME``); the wet goes here."""
    from . import ship_water
    _STEPS.clear()
    if len(items(scene)):
        ship_water.dry(scene)


def carried_names() -> set:
    """What a built film has off its own place (``drive.DRIVEN``)."""
    out = set()
    for sc in bpy.data.scenes:
        for it in getattr(getattr(sc, "fresing", None), "big_ships", ()):
            for ob in (it.top, it.load, *(help_of(sc, it.top, "TUG") if it.top is not None else ())):
                if ob is not None and T.HOME in ob:
                    out.add(ob.name)
    return out


def not_ground(scene) -> list:
    """Tugs, lines and the water on a deck are never ground to drive on."""
    return [o for o in scene.objects if o.get(HELP) in ("TUG", "LINE", "FILM", "FALLS", "FLOOD", "SWELL")]


def register() -> None:
    for hooks, fn in ((DR.NOT_GROUND, not_ground), (DR.DRIVEN, carried_names)):
        if fn not in hooks:
            hooks.append(fn)


def unregister() -> None:
    for hooks, fn in ((DR.NOT_GROUND, not_ground), (DR.DRIVEN, carried_names)):
        if fn in hooks:
            hooks.remove(fn)
