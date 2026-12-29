"""Ready moves of big ships (task 0890f): each makes ordinary Ship and Drive steps that the user changes like any other – float on, float off, roll on,
legs down and hull up, gangway out, cranes up, hatches open, dredge pipe over the side. A ValueError in plain words when one cannot be."""

from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import boats as B, ship_moves as M
from ..core.boats import ship_frame as F
from . import boats as BB, drive as DR, ship_moves as S, ship_water as SW, transporter_ways as TW

TOW = 4.0                           # m/s a load comes in at in the film (really a walk)
# (design, words, what it does): the ships the owner can put down; the look of the first three has his OK (28 Dec 2026)
SHIPS = [("heavy_transport", "Heavy transport ship", "217 m, side towers at her stern: her deck goes under water and lifts what floats over it", True),
         ("heavy_transport_open", "Heavy transport ship, open stern and bow", "275 m, for the largest loads", True),
         ("car_carrier", "Car carrier", "Her ramp folds down onto the quay", True),
         ("wind_installer", "Wind farm installation ship", "Four legs that lift her out of the water, and a crane. Her look is still plain", False),
         ("service_ship", "Service ship", "Put a gangway on her deck for turbines and platforms. Her look is still plain", False),
         ("heavy_lift", "Heavy lift ship", "Two cranes that lift together. Her look is still plain", False),
         ("bulk_carrier", "Bulk carrier", "Hatches and deck cranes. Her look is still plain", False)]
MORE = {"service_ship": {"stands": ["gangway"]}}         # what such a ship is put down with


# ------------------------------------------------------------------------------------------------- steps

def step_at(scene, i: int):
    """The step with this number: a step that was held on to is gone as soon as the list grows, so the ready moves speak of numbers."""
    return TW._anim(scene).blocks[i]


def ends(scene, i: int) -> float:
    from . import animation
    return float(animation.block_end(step_at(scene, i)))


def _starts(b, at: float) -> None:
    b.start_rule = "AT"                                                # (first: a time typed for a step that follows another is put right again)
    b.start = round(float(at), 2)


def add_step(scene, item, does: str, seconds: float, start: float | None = None, **own) -> int:
    """A Ship step after the steps that are there, or at ``start`` (s). -> its number"""
    from . import animation
    a = TW._anim(scene)
    end = max((animation.block_end(b) for b in a.blocks), default=0.0)
    b = a.blocks.add()
    b.kind, b.ship_of, b.ship_does = "SHIP", item.name, does
    for k, v in own.items():
        setattr(b, "ship_" + k, v)
    b.duration, b.easing = round(float(seconds), 1), "SMOOTH"
    if start is None:
        b.start, b.start_rule = round(end, 2), "AFTER"
    else:
        _starts(b, start)
    a.blocks_index = len(a.blocks) - 1
    animation.resolve_times(a)
    return a.blocks_index


def lies(scene, item) -> float:
    """How many metres deeper than afloat she lies after the last step."""
    down = 0.0
    for b in sorted((b for b in TW._anim(scene).blocks if b.enabled and b.kind == "SHIP" and b.ship_of == item.name and b.ship_does == "SINK"), key=lambda b: b.start):
        down = float(b.ship_down)
    return down


def _slow(metres: float) -> float:
    """Seconds of the film for going so much deeper or higher."""
    return float(np.clip(1.6 * abs(metres), 8.0, 30.0))


# ------------------------------------------------------------------------------------------------- a load that floats on

def plan(item, lay, lim: M.Limits, load: M.Load, on: bool, spot, turn: float, size, down: float) -> dict:
    """How the load comes in: {"side", "way" (m, 3), "turn", "tugs": fn(how many, their length)}."""
    keel = down - load.draught                                          # its keel over her, as she lies at rest
    s = lay.size()
    near = None if on else load.at
    side = M.choose_side(item.side, spot, size, keel, M.boxes(lay), near)
    way = M.way_in(side, spot, size, float(lay.beam), float(s.stern), None if on else (*load.at, 0.0), turn=turn)
    return {"side": side, "way": way, "turn": turn, "tugs": lambda n, long: M.tug_spots(n, side, size, float(lay.beam), long, spot)}


def _ready(scene, item) -> tuple:
    """(layout, limits, load, aboard?, spot, turn, size, how much deeper she has to go) or a ValueError that says why not."""
    root = S.top_of(scene, item)
    if root is None:
        raise ValueError("The ship is no longer in the scene")
    bpy.context.view_layer.update()
    lay = S.layout(root)
    lim = M.limits(lay)
    if not lim.sinks:
        raise ValueError(f"{B.title(BB.spec(root))}: her deck does not go under water. Take a heavy transport ship for that")
    load, on, corners = S.aboard_now(item, scene, lim)
    spot, turn, size = S.berth(load, on, lim)
    need = load.bed + load.draught + M.CLEAR
    if need > lim.most + .01:
        most = lim.most - load.bed - M.CLEAR
        ob = S.load_of(scene, item)
        how = S.draught_of(item, ob, float(corners[1][2] - corners[0][2]))[1]
        raise ValueError(f"The load lies {load.draught:.1f} m deep ({how}); over her deck and its timber there is water for {max(most, 0):.1f} m at the most. Type a smaller Lies deep, or make her a larger ship")
    return lay, lim, load, on, spot, turn, size, math.ceil(need * 10) / 10


def _stand_on_timber(scene, item, lim, load, on) -> bool:
    """A load put straight on the deck goes up by the height of its cribbing. True = it did."""
    if not on or item.crib <= 0 or load.bottom - lim.deck > .1:
        return False
    ob = S.load_of(scene, item)
    W = ob.matrix_world.copy()
    W.translation.z += lim.deck + item.crib - load.bottom
    ob.matrix_world = W
    bpy.context.view_layer.update()
    return True


def _dress(scene, item, got, side_steps: str) -> None:
    """Timber under the load, tugs and their lines, for how it comes in."""
    lay, lim, load, on, spot, turn, size, down = got
    root = item.top
    SW.crib(scene, item, root, lim, load, on, spot, turn, size)
    way = plan(item, lay, lim, load, on, spot, turn, size, down)
    put_tugs(scene, item, root, load, way, first=side_steps == "IN")


def float_on(scene, item) -> list:
    """She sinks, tugs bring the load in over her deck, she rises, the water runs off, the load stands on its timber."""
    DR.still(scene)
    got = _ready(scene, item)
    if _stand_on_timber(scene, item, *got[1:4]):
        got = _ready(scene, item)
    lay, lim, load, on, spot, turn, size, down = got
    way = plan(item, lay, lim, load, on, spot, turn, size, down)["way"]
    _dress(scene, item, got, "IN")
    long = float(np.hypot(*np.diff(way[:, :2], axis=0).T).sum())
    return [add_step(scene, item, "SINK", _slow(down - lies(scene, item)), down=down), add_step(scene, item, "IN", float(np.clip(long / TOW, 16.0, 40.0))),
            add_step(scene, item, "SINK", _slow(down) + 2.0, down=0.0)]


def float_off(scene, item) -> list:
    """She sinks until the load floats, tugs take it away, she rises."""
    DR.still(scene)
    got = _ready(scene, item)
    if _stand_on_timber(scene, item, *got[1:4]):
        got = _ready(scene, item)
    lay, lim, load, on, spot, turn, size, down = got
    way = plan(item, lay, lim, load, on, spot, turn, size, down)["way"]
    there = any(b.kind == "SHIP" and b.enabled and b.ship_of == item.name and b.ship_does == "IN" for b in TW._anim(scene).blocks)
    if not on and not there:
        raise ValueError("The load floats beside her: put it on her deck first, or press Float on before this")
    _dress(scene, item, got, "IN" if there else "OUT")
    long = float(np.hypot(*np.diff(way[:, :2], axis=0).T).sum())
    return [add_step(scene, item, "SINK", _slow(down - lies(scene, item)) + 2.0, down=down), add_step(scene, item, "OUT", float(np.clip(long / TOW, 16.0, 40.0))),
            add_step(scene, item, "SINK", _slow(down), down=0.0)]


def tug_spec() -> dict:
    d = next(d for d in S.TUGS if d in F._TYPES)
    return B.new(F._TYPES[d].kind, design=d)


def put_tugs(scene, item, root, load: M.Load, way: dict, first: bool) -> list:
    """The tugs and their lines, as many as asked; those that are there stay the user's own (their paint, their names)."""
    have = S.help_of(scene, root, "TUG")
    for o in S.help_of(scene, root, "LINE"):
        SW.drop(o)
    for t in have[item.tugs:]:
        BB.remove(scene, t)
    have = have[:item.tugs]
    if not item.tugs:
        return []
    sp = tug_spec()
    long = float(B.floats(BB.spec(have[0]) if have else sp).length)
    W = root.matrix_world.copy()
    spots = way["tugs"](item.tugs, long)
    at = way["way"][0] if first else way["way"][-1]
    for i, (x, y, h, _tow) in enumerate(spots):
        yaw = float(at[2]) - way["turn"]
        c, s = math.cos(yaw), math.sin(yaw)
        far = 0.0 if first else S.AWAY
        P = (at[0] + c * x - s * y + far * math.cos(h + yaw), at[1] + s * x + c * y + far * math.sin(h + yaw), 0.0)
        M_ = W @ Matrix.Translation(P) @ Matrix.Rotation(h + yaw, 4, "Z")
        if i < len(have):
            have[i].matrix_world = M_
        else:
            t = BB.add(scene, sp, at=tuple(M_.translation), heading=M_.to_euler().z)
            t.name = f"Tug {i + 1}"
            have.append(S.mark(t, root, "TUG", i))
    bpy.context.view_layer.update()
    SW.lines(scene, item, root, load, have, spots, way["turn"], way["way"][-1])
    return have


# ------------------------------------------------------------------------------------------------- roll on

def ramp_of(root) -> M.Work:
    w = next((w for w in S.works(root) if w.kind == "ramp"), None)
    if w is None:
        raise ValueError(f"{B.title(BB.spec(root))} has no ramp: take a car carrier")
    return w


def _ramp_line(root, w: M.Work) -> tuple:
    """((3,) the middle of its foot, (3,) of its hinge, unit way aboard (2,)), in the world as the ramp stands now."""
    have, mv = S.parts(root), S.moves(root)
    chain = [n for n in ("ramp_1", "ramp_2", "ramp_3") if n in w.values] or list(w.values)
    bpy.context.view_layer.update()
    hinge = root.matrix_world @ Vector(mv[chain[0]][0])
    ob = have[chain[-1]] if have[chain[-1]].data is not None and len(have[chain[-1]].data.vertices) else have[chain[-2]]
    P = np.array([tuple(ob.matrix_world @ v.co) for v in ob.data.vertices])
    all_ = np.concatenate([np.array([tuple(have[n].matrix_world @ v.co) for v in have[n].data.vertices]) for n in chain if have[n].data is not None and len(have[n].data.vertices)])
    d = P[:, :2].mean(0) - np.array(hinge)[:2]
    d /= max(np.hypot(*d), 1e-6)
    far = P @ np.array([*d, 0])
    tip = P[far > far.max() - 1.0]
    side = np.array([-d[1], d[0]])
    mid = (all_[:, :2] @ side).min() * .5 + (all_[:, :2] @ side).max() * .5
    f = d * float(tip[:, :2].mean(0) @ d) + side * mid
    h = d * float(np.array(hinge)[:2] @ d) + side * mid
    return np.array([*f, tip[:, 2].min()]), np.array([*h, hinge.z]), -d


def _inside(scene, root, hinge, axis) -> tuple:
    """(way in along her (2,), metres free there): straight on from the ramp's hinge, lengthwise."""
    u = np.array(root.matrix_world.to_3x3().col[0][:2], float)
    u = u / np.hypot(*u) * (1 if u @ axis >= 0 else -1)
    dg = bpy.context.evaluated_depsgraph_get()
    start = Vector((*(hinge[:2] + axis * 3 + u * 2), hinge[2] + 2.0))
    hit, loc, *_ = scene.ray_cast(dg, start, Vector((*u, 0)), distance=150)
    return u, float((loc - start).length) if hit else 60.0


def roll_on(context, item) -> list:
    """The ramp goes down, what is selected drives aboard one behind the other, she takes the weight and is trimmed level with ballast."""
    scene = context.scene
    root = S.top_of(scene, item)
    if root is None:
        raise ValueError("The ship is no longer in the scene")
    DR.still(scene)
    w = ramp_of(root)
    from . import transporter as T
    wheels = [r for r in dict.fromkeys(T.V.of(o) for o in context.selected_objects) if r is not None]
    heavy = [it for it in T.items(scene) if T.top_of(scene, it) in wheels and not it.with_]
    alone = [o for o in [*wheels, *TW.selected_loads(context)] if not T.is_transporter(o) and S.ship_root(o) is None and S.HELP not in o]
    aboard = {q.thing for it in T.items(scene) for q in it.loads}
    rest = [o for o in alone if o not in aboard]
    for o in rest:
        why = DR.check_thing(scene, o)
        if why:
            raise ValueError(f"'{DR.shown_name(o)}' cannot drive aboard: {why}")
    if not heavy and not rest:
        raise ValueError("Select what drives aboard first: a transporter, a truck, or a row of cars that stands on the quay")
    w = _open_ship(scene, root, w, bool(heavy))
    down = S.down_to_quay(scene, root, w)
    S.pose(root, down, 1.0)
    bpy.context.view_layer.update()
    foot, hinge, axis = _ramp_line(root, down)
    u, free = _inside(scene, root, hinge, axis)
    if rest and free < 8.0:
        raise ValueError(f"{B.title(BB.spec(root))} has no room to drive into behind her ramp: take a car carrier")
    out = [add_step(scene, item, "PART", 12.0, part=w.title, share=100.0, shut=True)]
    from . import animation
    begin = ends(scene, out[0])
    for it in heavy:
        it.ship, it.ramp = root, S.parts(root)[next(iter(w.values))]
        TW.aboard(scene, it)
    long = {}
    for o in rest:
        lo, hi = S.seen(scene, o, root)
        long[o] = float(max((hi - lo)[:2]))
    rest.sort(key=lambda o: float((np.array(o.matrix_world.translation)[:2] - foot[:2]) @ -axis))
    gap, at = 0.0, begin
    for o in rest:
        p0 = np.array(o.matrix_world.translation)[:2]
        stop = hinge[:2] + axis * 6 + u * max(free - 4.0 - gap - long[o] / 2, 2.0)
        pts = [p0, foot[:2] - axis * max(long[o], 8.0), foot[:2] + axis * 1.0, hinge[:2] + axis * 3.0, hinge[:2] + axis * 6 + u * 9.0, stop]
        if (pts[1] - p0) @ axis < 1.0:                                   # it stands right before the ramp
            pts.pop(1)
        if (stop - pts[-2]) @ u < 2.0:
            pts.pop(-2)
        d = DR.add(scene, o, np.array(pts), z=float(o.matrix_world.translation.z))
        d.speed = 3.0 if long[o] < 9.0 else 2.0
        a, _b = DR.add_step(scene, d)
        out.append(len(a.blocks) - 1)
        _starts(a.blocks[-1], at)
        animation.resolve_times(a)
        at += (long[o] + 9.0) / max(float(d.speed), .5)
        gap += long[o] + 1.2
    a = TW._anim(scene)
    lim = S.limits(root)
    end = max(float(animation.block_end(b)) for b in a.blocks)
    sag = min(.35, lim.most)
    bow = 1 if axis @ np.array(root.matrix_world.to_3x3().col[0][:2]) > 0 else -1
    out += [add_step(scene, item, "SINK", max(end - begin, 6.0), start=begin, down=round(.6 * sag, 2), trim=.25 * bow),
            add_step(scene, item, "SINK", 10.0, start=end, down=round(sag, 2), trim=0.0)]
    return out


def _open_ship(scene, root, w: M.Work, empty: bool) -> M.Work:
    """A car carrier whose car deck and ramp are drawn for a ramp that lies on the quay: chosen so, at the height the quay has there. -> her ramp"""
    from . import ground_drag as GD
    sp = BB.spec(root)
    if "hull_ramp" not in sp:
        return w
    if sp["hull_ramp"] != "down":
        BB.change(scene, root, hull_ramp="down")
        bpy.context.view_layer.update()
        w = ramp_of(root)
    S.pose(root, w, 1.0)
    foot, _hinge, axis = _ramp_line(root, w)
    ground = GD.Ground(scene, set(GD.members(scene, [root])))
    P = foot[:2] - np.outer((.5, 3.0, 6.0), axis)
    z, who = ground.under(P, np.full(3, foot[2] + 6.0))
    ok = np.isfinite(z) & (who >= 0)
    own = {"hull_wires": "no", "hull_cars": "none" if empty else "half"}
    if ok.any():
        own["hull_quay"] = round(float(np.clip(z[ok].max() - root.matrix_world.translation.z, 1.0, 8.0)), 1)
    try:
        BB.change(scene, root, **own)
    except ValueError:                                                 # her car deck lies too low or too high for that quay: the ramp's joints take it up
        own.pop("hull_quay", None)
        BB.change(scene, root, **own)
    bpy.context.view_layer.update()
    return ramp_of(root)


# ------------------------------------------------------------------------------------------------- her parts

def _has(root, kind: str, why: str) -> list:
    got = [w for w in S.works(root) if w.kind == kind]
    if not got:
        raise ValueError(f"{B.title(BB.spec(root))} has {why}")
    return got


def legs_down(scene, item, air: float = 8.0) -> list:
    """Her legs go down to the seabed and lift her hull out of the water."""
    _has(S.top_of(scene, item), "legs", "no legs: take a wind farm installation ship")
    return [add_step(scene, item, "JACK", 24.0, air=air)]


def cranes_up(scene, item) -> list:
    """Every crane of hers raises its boom, one after the other, and turns a little."""
    root = S.top_of(scene, item)
    out, start = [], None
    for i, w in enumerate(_has(root, "crane", "no crane")):
        out.append(add_step(scene, item, "PART", 10.0, start=None if start is None else start + 2.0 * i, part=w.title, share=100.0, turn=35.0 if i % 2 == 0 else -35.0))
        start = float(step_at(scene, out[0]).start)
    return out


def hatches_open(scene, item) -> list:
    _has(S.top_of(scene, item), "hatches", "no hatches that open")
    return [add_step(scene, item, "PART", 12.0, part="Hatches", share=100.0)]


def pipe_out(scene, item) -> list:
    """Her dredge pipe goes over the side and down to the seabed."""
    _has(S.top_of(scene, item), "pipe", "no dredge pipe that moves")
    return [add_step(scene, item, "PART", 16.0, part="Dredge pipe", share=100.0)]


def gangway_out(scene, item, hold: float = 12.0) -> list:
    """Her gangway reaches a spot beside her, holds its tip there while she moves, and comes back."""
    root = S.top_of(scene, item)
    w = _has(root, "gangway", "no gangway: put one on her deck")[0]
    DR.still(scene)
    to = item.gangway_to
    if to is None or scene.objects.get(to.name) != to:
        item.gangway_to = gangway_spot(scene, root, w)
    one = add_step(scene, item, "REACH", 10.0)
    return [one, add_step(scene, item, "LET_GO", 8.0, start=ends(scene, one) + hold)]


def gangway_spot(scene, root, w):
    """An empty where the gangway's tip can go: abeam of its tower, half slid out. The user moves it to the platform."""
    mv = S.moves(root)
    nodes = list(w.values)
    tip = S.gangway_tip(root, nodes)
    side = 1.0 if mv[nodes[0]][0][1] >= -.01 else -1.0
    three = [mv[c][1] for c in nodes]
    rest = np.array([*tip, 1.0])
    base = np.array(mv[nodes[0]][0])
    slew = math.degrees(math.remainder(side * math.pi / 2 - math.atan2(rest[1] - base[1], rest[0] - base[0]), 2 * math.pi))
    A = M.moved(three[0], mv[nodes[0]][0], slew)[0] @ M.moved(three[2], mv[nodes[2]][0], .5 * (three[2]["lo"] + three[2]["hi"]))[0]
    ob = bpy.data.objects.new("Gangway end", None)
    ob.empty_display_type, ob.empty_display_size = "PLAIN_AXES", 1.5
    ob.location = root.matrix_world @ Vector((A @ rest)[:3])
    BB._collection(scene).objects.link(ob)
    bpy.context.view_layer.update()
    return ob


# ------------------------------------------------------------------------------------------------- a ship into the scene

def put(context, design: str, at=None, heading: float = 0.0):
    """A ship on the water at the 3D cursor, ready for the moves. -> her item"""
    from . import surroundings
    scene = context.scene
    t = F._TYPES[design]
    sp = B.new(t.kind, design=design)
    if design in MORE:
        sp, _said = B.change_said(sp, **MORE[design])
    if at is None:
        c, z = scene.cursor.location, surroundings.waterline(scene)
        at = (c.x, c.y, z if z is not None else 0.0)
    root = BB.add(scene, sp, at=at, heading=heading)
    bpy.context.view_layer.update()
    return S.take(scene, root)


def set_load(context, item):
    """The selected thing (its whole) as her load. -> it"""
    scene, root = context.scene, S.top_of(context.scene, item)
    got = [o for o in TW.selected_loads(context) if S.ship_root(o) != root and S.HELP not in o]
    if not got:
        raise ValueError("Select the thing she should carry first (not the ship herself)")
    if len(got) > 1:
        raise ValueError(f"{len(got)} things are selected: select one. Several that go together: put them in one group in the model first")
    DR.still(scene)
    S.seen(scene, got[0], root)
    item.load = got[0]
    return got[0]


def remove(scene, item) -> None:
    """The ship out of the scene with all that is hers; her load stays, her steps stay and say that she is gone."""
    root = S.top_of(scene, item)
    if root is not None:
        for o in S.help_of(scene, root):
            BB.remove(scene, o) if o[S.HELP] == "TUG" else SW.drop(o)
        BB.remove(scene, root)
    i = next(i for i, q in enumerate(S.items(scene)) if q == item)
    S.items(scene).remove(i)
    scene.fresing.big_ships_index = max(0, min(i, len(S.items(scene)) - 1))
