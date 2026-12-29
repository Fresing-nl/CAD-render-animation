"""Ready ways of a modular transporter (task 0889c): each makes ordinary Drive and Bed steps that the user changes like any other –
drive under a load, lift it and drive away; set it down and drive out; round a corner; over a ramp onto a ship.

``go`` = a path from where the last step leaves it; ``bed`` = a Bed step; ``under`` / ``down`` / ``corner`` / ``aboard`` = the ready ones. A ValueError in
plain words when one cannot be."""

from __future__ import annotations

import math

import numpy as np

from ..core import drive as D
from ..core import heavy_drive as H
from . import drive as DR, transporter as T, transporter_load as L

ROOM = 0.10                         # m kept between the bed and the load while it drives under
CLEAR = 0.15                        # m a load is lifted when it can


def _anim(scene):
    from . import animation
    a = animation.active(scene)
    if a is None:
        a = scene.fresing.animations.add()
        a.name = animation.unique_name(scene)
        scene.fresing.animations_index = len(scene.fresing.animations) - 1
    return a


def last(scene, item) -> tuple:
    """(x, y, ground height, heading) of the middle of its lines and its bed height after the last step that moves it."""
    root, a = T.top_of(scene, item), _anim(scene)
    m = T.machine(root)[1]
    W = DR.home_world(scene, root)
    x, y, z = (W @ np.array([*m.middle, 0.0, 1.0]))[:3]
    h, high = math.atan2(W[1, 0], W[0, 0]), float(item.height)
    for b in sorted((b for b in a.blocks if b.enabled), key=lambda b: b.start):
        if b.kind == "BED" and b.bed_of == item.name:
            high = float(b.bed_height)
        elif b.kind == "DRIVE":
            it = DR.get(scene, b.drive)
            if it is not None and it.thing == root:
                t = DR.track_of(scene, it)
                x, y, h = float(t.x[-1]), float(t.y[-1]), float(t.heading[-1])
                G, _said = DR.places(it, t, DR.surface_of(scene, it))
                z = float(G[-1, 2, 3])
    return x, y, z, h, high


def fits_on(scene, root, drive) -> None:
    """A path that was drawn: it leaves the way the transporter looks when that is about where it goes (``drive.NEW``)."""
    it = T.of(scene, root)
    p = next((p for p in drive.pieces if p.kind == "drive" and len(p.points) > 1), None)
    if it is None or p is None or p.start_dir is not None:
        return
    h = last(scene, it)[3]
    d = p.points[1] - p.points[0]
    if math.cos(math.atan2(d[1], d[0]) - h) > .3:
        p.start_dir = (math.cos(h), math.sin(h))


def go(scene, item, pieces, z=None):
    """A Drive step along ``pieces`` (``core.drive.Piece``), after the steps that are there. Returns the drive's item."""
    root = T.top_of(scene, item)
    drive = D.Drive(H.KIND, "", list(pieces))
    first = next(p for p in drive.pieces if len(p.points))
    it = DR.add(scene, root, first.points if len(first.points) > 1 else [first.points[0], first.points[0] + 1.0], z=z, kind=H.KIND)
    if z is not None:
        drive.extra["z"] = round(float(z), 4)
    DR.write(scene, it, drive)
    DR.add_step(scene, it)
    return it


def bed(scene, item, height: float, load: str = "KEEP", long: float = 0.0, side: float = 0.0, seconds: float | None = None):
    """A Bed step after the steps that are there."""
    from . import animation
    a = _anim(scene)
    was = last(scene, item)[4]
    end = max((animation.block_end(b) for b in a.blocks), default=0.0)
    b = a.blocks.add()
    b.kind, b.bed_of, b.bed_height, b.bed_load, b.bed_long, b.bed_side = "BED", item.name, height, load, long, side
    b.duration = seconds or min(max(1.5 * abs(height - was) / T.LIFT, 4.0), 60.0)
    b.start, b.start_rule, b.easing = round(end, 2), "AFTER", "SMOOTH"
    a.blocks_index = len(a.blocks) - 1
    animation.resolve_times(a)
    return b


def line(a, b, **k) -> D.Piece:
    """A straight piece from ``a`` to ``b``."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    return D.Piece(points=np.stack([a, b]), start_dir=tuple(d), end_dir=tuple(d), **k)


def _spin(degrees: float) -> D.Piece:
    seconds = max(abs(degrees) / 3.0, 4.0)
    return D.Piece(kind="spin", heading_keys=np.array([(0.0, 0.0), (seconds, math.radians(degrees))]), seconds=seconds)


def _to(m, x, y, h, spot, axis, run: float) -> list:
    """Pieces from (x, y) looking to ``h`` onto a straight line that ends at ``spot`` along ``axis`` (2,), ``run`` metres of it straight. Where the bend
    onto that line would be too tight for the machine ``m`` it turns on the spot instead."""
    here, spot = np.array([x, y]), np.asarray(spot, float)
    side = abs(float((spot - here) @ np.array([-axis[1], axis[0]])))
    ahead = float((spot - here) @ axis)
    turned = abs(math.degrees(math.remainder(math.atan2(axis[1], axis[0]) - h, 2 * math.pi)))
    if side < .02 and turned < 1.0 and ahead > .2:
        return [line(here, spot)]
    before = spot - axis * max(run, .5)
    if (before - here) @ axis < 2.0:
        raise ValueError(f"It stands too near: put it {run + 5:.0f} m or more before the place, looking that way")
    way = {"start_dir": (math.cos(h), math.sin(h))} if math.cos(math.atan2(*(before - here)[::-1]) - h) > .3 else {}
    got = [D.Piece(points=np.stack([here, before]), end_dir=tuple(axis), **way), line(before, spot)]
    model = m.model()
    model.prepared(D.Drive(H.KIND, "", got, heading=h))
    if way and not any("so tight" in q for q in model.said):
        return got
    # (a drive begins with a path: a step of half a metre the way it looks, then it turns)
    start = here + .5 * np.array([math.cos(h), math.sin(h)])
    first = math.atan2(*(before - start)[::-1])
    turns = [math.degrees(math.remainder(a - b, 2 * math.pi)) for a, b in ((first, h), (math.atan2(axis[1], axis[0]), first))]
    return [line(here, start), *([_spin(turns[0])] if abs(turns[0]) > .5 else []), line(start, before), *([_spin(turns[1])] if abs(turns[1]) > .5 else []), line(before, spot)]


def _load_box(scene, item) -> tuple:
    """(its shapes for rays, points round it) of what it carries: the first thing of the list with what stands on it or under it, and the others as far as
    they lie over the same bed(s)."""
    objs = T.loads(scene, item)
    if not objs:
        raise ValueError("It has no load yet: select the thing and press Add selected")
    if not T._solids(scene, objs):
        raise ValueError(f"'{DR.shown_name(objs[0])}' shows nothing to carry: show it first")
    L.weigh(scene, item)
    if len(objs) > 1:
        things = [t for t in (L.Thing(scene, ob) for ob in objs) if t.solids]
        first, *more = L.piles(things)
        lay, m = T.machine(T.top_of(scene, item))
        ends = [DR.home_world(scene, o.top) @ np.array([*T.machine(o.top)[1].middle, 0, 1.0]) for o in (item, *_others(scene, item))]
        long = lay.x1 - lay.x0 + max(math.hypot(*(p - ends[0])[:2]) for p in ends)
        size = lambda who: max(np.ptp([v for i in who for v in (things[i].lo[:2], things[i].hi[:2])], axis=0))                      # noqa: E731
        room = max(long, size(first))
        for who in more:
            if size([*first, *who]) <= room + .01:
                first = [*first, *who]
        objs = [things[i].ob for i in first]
    return T._solids(scene, objs), T.outline(scene, objs)


def _carries(scene, item) -> bool:
    """Has a Bed step of the film lifted its load already?"""
    return any(b.kind == "BED" and b.enabled and b.bed_of == item.name and b.bed_load == "TAKE" for b in _anim(scene).blocks)


def _others(scene, item) -> list:
    return [it for it in T.items(scene) if it.with_ == item.name and T.top_of(scene, it) is not None]


def under(scene, item, away: float = 20.0) -> list:
    """Drive under the load, lift it off what it stands on, drive ``away`` metres with it. Returns the steps."""
    root = T.top_of(scene, item)
    lay, m = T.machine(root)
    if _carries(scene, item):
        raise ValueError("It has lifted its load in this film already. To lift it once more where it was set down, drive under it with a path of your own and add a Bed step "
                         "that takes the load")
    solids, P = _load_box(scene, item)
    x, y, z, h, high = last(scene, item)
    mid, way, size, wide = T.lies(P, (h, 0.0))
    if size < 1.1 * wide and abs(math.cos(way - h)) < .7:           # about as wide as it is long: the way it looks already
        way, size = way + math.pi / 2, wide
    axis = np.array([math.cos(way), math.sin(way)])
    if (mid - (x, y)) @ axis < 0:
        axis = -axis
    long = lay.x1 - lay.x0
    two = _others(scene, item)
    spot = mid.copy()
    if two:                                                         # the first one stands ahead, the second one behind it
        far = [np.array(DR.home_world(scene, o.top) @ np.array([*T.machine(o.top)[1].middle, 0, 1.0]))[:2] for o in two]
        spot = mid + axis * max(math.hypot(*(q - (x, y))) for q in far) / 2
    R_ = np.eye(4)
    R_[:2, :2] = [[axis[0], -axis[1]], [axis[1], axis[0]]]
    R_[:3, 3] = np.array([*spot, z]) - R_[:3, :3] @ np.array([*m.middle, 0.0])
    gap = T.touch(solids, np.eye(4), R_ @ T.bed_matrix(m, high, 0.0, 0.0), m, lay)
    if not math.isfinite(gap):
        raise ValueError("Nothing of the load lies over the bed there: is it wide enough, and long enough?")
    keel = high + gap                                               # the load's underside above the ground there
    low = min(high, round(keel - ROOM, 3))
    if low < m.t.low:
        raise ValueError(f"There are {keel:.2f} m under the load; the bed needs {m.t.low + ROOM:.2f} m or more: put it on higher stands")
    if keel + .02 > m.t.high:
        raise ValueError(f"The load stands {keel:.2f} m high; the bed comes up to {m.t.high:.2f} m: put it on lower stands, or beams on the bed")
    up = min(keel + CLEAR, m.t.high - .02)
    got = [bed(scene, item, low)] if high - low > .005 else []
    go(scene, item, _to(m, x, y, h, spot, axis, size / 2 + long / 2 + 1.0), z)
    got.append(bed(scene, item, up, "TAKE"))
    if away > 0:
        go(scene, item, [line(spot, spot + axis * away)], z)
    return got


def down(scene, item, out: float | None = None) -> None:
    """Set the load down on what stands under it, drive out ahead."""
    lay, m = T.machine(T.top_of(scene, item))
    _solids, P = _load_box(scene, item)
    bed(scene, item, m.t.low + .03, "LEAVE")
    x, y, z, h, _high = last(scene, item)
    far = out or (T.lies(P)[2] + lay.x1 - lay.x0) / 2 + 6.0
    go(scene, item, [line((x, y), (x + far * math.cos(h), y + far * math.sin(h)))], z)


def corner(scene, item, degrees: float = 90.0, radius: float | None = None, before: float = 6.0, after: float = 6.0):
    """Ahead, round a corner (+ = to the left), ahead."""
    lay, _m = T.machine(T.top_of(scene, item))
    x, y, z, h, _high = last(scene, item)
    two = _others(scene, item)
    r = radius or max(18.0 if two else 12.0, .8 * (lay.x1 - lay.x0))
    s = 1.0 if degrees > 0 else -1.0
    pts, e = bend(x, y, h, s * abs(math.radians(degrees)), r, before, after)
    return go(scene, item, [D.Piece(points=pts, start_dir=(math.cos(h), math.sin(h)), end_dir=(math.cos(e), math.sin(e)))], z)


def bend(x: float, y: float, h: float, angle: float, r: float, before: float, after: float) -> tuple:
    """((n, 2) points, the heading at its end) of a way ahead, round ``angle`` with ``r`` metres at its tightest, ahead: the bend comes on and
    goes off over half its radius, so no wheel has to swing round at once."""
    on = min(.5 * r, abs(angle) * r)
    long = abs(angle) * r - on                                      # of the arc itself
    q = np.arange(0.0, before + 2 * on + long + after + .025, .05)
    k = np.interp(q, [before, before + on, before + on + long, before + 2 * on + long], [0.0, 1.0, 1.0, 0.0])
    k = k * k * (3 - 2 * k) * math.copysign(1.0 / r, angle)
    a = h + np.r_[0.0, np.cumsum(.5 * (k[1:] + k[:-1]) * .05)]
    c, s = np.cos(a), np.sin(a)
    P = np.stack([x + np.r_[0.0, np.cumsum(.5 * (c[1:] + c[:-1]) * .05)], y + np.r_[0.0, np.cumsum(.5 * (s[1:] + s[:-1]) * .05)]], -1)
    n = max(3, int(round(q[-1] / max(r / 5, 1.5))))
    return P[np.round(np.linspace(0, len(P) - 1, n + 1)).astype(int)], float(a[-1])


def aboard(scene, item):
    """Over the ramp onto the ship's middle; the load stays level as far as the wheels' stroke goes."""
    if item.ship is None or scene.objects.get(item.ship.name) != item.ship:
        raise ValueError("Pick the ship or barge first (Ship, below)")
    ground = T._ground(scene)
    s = T._ship(scene, item, ground)
    if s is None:
        raise ValueError(f"'{DR.shown_name(item.ship)}' shows no deck to drive onto")
    lay, m = T.machine(T.top_of(scene, item))
    x, y, z, h, _high = last(scene, item)
    half = (lay.x1 - lay.x0) / 2
    mid = np.array(s.at[:2])
    if s.ramp is not None:
        _who, land, deck = s.ramp
        axis = (deck - land) / np.linalg.norm(deck - land)
        first = land
    else:
        axis = mid - (x, y)
        u = np.array([math.cos(s.at[2]), math.sin(s.at[2])])
        u = u if abs(u @ axis) >= abs(u[0] * axis[1] - u[1] * axis[0]) else np.array([-u[1], u[0]])
        axis = u * np.sign(u @ axis)
        first = mid - axis * (s.barge.long if abs(math.cos(s.at[2]) * axis[0] + math.sin(s.at[2]) * axis[1]) > .7 else s.barge.wide) / 2
    spot = first + axis * float((mid - first) @ axis)
    run = float((spot - first) @ axis) + half + 3.0
    return go(scene, item, _to(m, x, y, h, spot, axis, run), z)


def set_program(scene, drive_item, i: int, program: str) -> None:
    """How piece ``i`` of a path is driven (``core.heavy_drive.PROGRAMS``)."""
    from dataclasses import replace
    d = DR.read(drive_item)
    if program not in H.PROGRAMS or not 0 <= i < len(d.pieces) or d.pieces[i].kind != "drive":
        raise ValueError("Pick a dot of the path first")
    p = d.pieces[i]
    new = replace(d, pieces=[replace(q, extra={**p.extra, "program": program}, samples=None) if k == i else q for k, q in enumerate(d.pieces)])
    DR.write(scene, drive_item, new)


def spot(scene, drive_item, degrees: float) -> None:
    """At the end of the path it turns on the spot."""
    from dataclasses import replace
    d = DR.read(drive_item)
    DR.write(scene, drive_item, replace(d, pieces=[*d.pieces, _spin(degrees)]))


def put(context, lines: int = 12, trains: str = "one", gap: float = 1.9, at=None):
    """A new transporter in the scene: at ``at``, else at the 3D cursor on the ground. ``gap`` = metres between trains side by side."""
    scene = context.scene
    more = {"trains": trains, **({"beside": "apart", "gap": gap} if trains != "one" else {})}
    if at is None:
        c = scene.cursor.location
        z, _who = T._ground(scene).under([[c.x, c.y]], c.z + .5)
        at = (c.x, c.y, float(z[0]))
    return T.add(scene, at=at, lines=lines, **more)


def selected_loads(context) -> list:
    """What is selected, whole things only, no transporter."""
    return list(dict.fromkeys(_whole(ob) for ob in context.selected_objects if T.V.of(ob) is None))


def _whole(ob):
    """The model an object belongs to, else the top of what it hangs on."""
    from . import build
    root = build.model_root_of(ob)
    if root is not None:
        return root
    while ob.parent is not None:
        ob = ob.parent
    return ob


def add_loads(scene, item, objs) -> int:
    have = T.loads(scene, item)
    new = [o for o in objs if o not in have and o != item.top]
    for o in new:
        item.loads.add().thing = o
    L.weigh(scene, item)
    return len(new)
