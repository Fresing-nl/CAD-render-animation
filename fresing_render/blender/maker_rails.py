"""The Outdoor tab's **Railway tracks** step at work (task 0904c; note ``tasks/0904/DRAW-API.md``): the scene's net of tracks changed by
``core/rail_draw.py`` and drawn by ``rails.py``. The clicks and the page's fields are ``ops_maker_rails.py``, the page ``ui_maker_rails.py``,
taking hold of a track in the view ``maker_rails_view.py``.

- **One plain function per change** (``draw``, ``yard``, ``move`` …): the tool, the view, the page, the tour, tests and the PC check run the
  same code. Each ends in ``apply``: heights over the ground, crossings, names, the looks of tracks that went – then ``rails.put``. None
  pushes an undo step; a refusal is a ``RailError`` with a plain sentence and leaves everything as it was.
- **Works with and without a terrain.** Without one the ground is the floor at height 0. ``into_ground`` lays the tracks into a
  terrain made later; ``refit`` (after a brush stroke, new hills) lays those that follow the ground over it again.
- **On a floor:** a track that begins on the user's own model, a hall's floor or a quay lies on that surface and touches no ground.
- Saved are the net's text and the looks (``rails.py``), and which track is picked. Nothing here runs while a film plays or renders.
"""

from __future__ import annotations

import json

import numpy as np

from ..core import rail_draw as D
from ..core import rail_make as M
from ..core import rail_net as N
from ..core import rail_types as RT
from ..core import rail_works as RW
from ..core.rail_line import RailError
from . import maker_roads as MR
from . import maker_terrain as MT
from . import rails

FLOOR_UP = 0.012                 # m the rails' tops lie over a floor that is not cut for them: its paving and the dirt in the joints lie on it
OVER = 0.02                      # m a surface lies over the ground before it counts as a floor of its own
WET = ("pond", "lake", "river")  # what digs the ground deeper than a track goes: a track passes over it
_GROUND: dict = {}               # {"text": the net's, "z": the ground under the tracks that follow it when they were laid}


def kept(scene) -> N.Net:
    """The scene's tracks; an empty net of the page's country when there are none."""
    return rails.net(scene) or N.Net(country(scene))


def worked(scene) -> N.Worked:
    return rails.worked(scene) or N.work(N.Net(country(scene)))


def country(scene) -> str:
    """The country whose kinds, bends and turnouts the tracks have: their own; before there are any, the page's."""
    net = rails.net(scene)
    if net is not None:
        return net.country
    cid = scene.get(CHOSEN)
    cid = MR.country(scene) if cid is None else str(cid)
    return cid if cid in RT.COUNTRIES else "NL"


CHOSEN = "fr_rail_country"       # on the scene, only before there are tracks (as the roads')


# --------------------------------------------------------------------------------------------------------------------
# the ground

def ground(scene):
    """``ground(x, y)`` -> heights: everything of the terrain but the tracks' own bed and dug water; the floor without a terrain."""
    t = MT.current(scene)
    if t is None:
        return lambda x, y: np.zeros(np.shape(x))
    stamps = [s for s in sorted(t.stamps, key=lambda s: s.order) if s.KIND != "rails" and s.KIND not in WET]

    def under(x, y):
        X, Y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))
        H = t._bilinear(t.base, X, Y).astype(np.float64)
        for s in stamps:
            H = s.shape(X, Y, H)
        return H.reshape(np.shape(x))
    return under


def _samples(scene, w) -> bytes:
    """The ground under the tracks that follow it, every 4 m: whether a brush stroke met them."""
    ids = [i for i, t in w.tracks.items() if "/" not in i and t.track.follow]
    if not ids:
        return b""
    P = np.vstack([w.tracks[i].line.at(np.linspace(0.0, w.tracks[i].length, max(2, int(w.tracks[i].length / 4.0) + 1)))[0] for i in ids])
    return np.round(ground(scene)(P[:, 0], P[:, 1]), 3).tobytes()


def surface(scene, depsgraph, ray) -> tuple | None:
    """What a click's ray lands on: ((x, y, z), on a floor) – a flat top of the user's own model, of the hall or a building stands for a
    floor; else the ground (without a terrain the plane at height 0). None: the sky."""
    from . import build, hover, maker_workshop, surroundings
    o, d = np.asarray(ray[0], float), np.asarray(ray[1], float)
    d = d / max(float(np.linalg.norm(d)), 1e-12)
    t = MT.current(scene)
    hit = t.ray(tuple(o), tuple(d)) if t is not None else None
    if t is None and abs(d[2]) > 1e-9 and -o[2] / d[2] > 0:
        hit = o + d * (-o[2] / d[2])
    at = np.array([float(v) for v in hit[:3]]) if hit is not None else None
    far = float((at - o) @ d) if at is not None else np.inf
    p = o
    for _k in range(12):                                   # (rails, plants, water and what stands upright are looked through)
        ok, loc, normal, _i, ob, _m = hover.ray(scene, depsgraph, tuple(p), tuple(d))
        if not ok or ob is None or float((np.asarray(loc) - o) @ d) >= far - OVER:
            break
        ob = getattr(ob, "original", ob)
        mine = ob.get(build.PROP_KIND) == "part" or ob.get(maker_workshop.TAG) is not None or ob.get(surroundings.TAG) is not None
        if mine:
            if abs(normal[2]) < 0.95:
                if ob.get(build.PROP_KIND) == "part":
                    return None                            # the side of a machine: nothing lies there
            else:
                return tuple(float(v) for v in loc), at is None or float(loc[2]) - float(at[2]) > OVER or t is not None
        p = np.asarray(loc, float) + d * 1e-3
    return (tuple(float(v) for v in at), False) if at is not None else None


# --------------------------------------------------------------------------------------------------------------------
# one change

def snapshot(scene) -> tuple:
    """What ``put_back`` brings back: the net's text and the looks."""
    c = rails.collection(scene)
    return rails.text(scene), str(c.get(rails.LOOKS, "{}")) if c is not None else "{}"


def put_back(scene, snap: tuple) -> None:
    text, looks = snap
    if snapshot(scene) == snap:
        return
    c = rails.collection(scene)
    if c is not None:
        c[rails.LOOKS] = looks
    rails.put(scene, N.from_text(text) if text else None)
    c = rails.collection(scene)
    if c is not None and c.get(rails.LOOKS, "{}") != looks:      # (all tracks had gone: the looks come back with them)
        c[rails.LOOKS] = looks
        rails.update(scene)
    _GROUND.clear()


def apply(scene, net: N.Net, changed=(), like=None, cross: bool = True, old: N.Worked | None = None) -> N.Worked | None:
    """The scene's tracks are ``net`` from now on; ``changed`` = the tracks that were made or moved. ``like`` {new track: old one}: it looks
    like that one. ``old``: the tracks the bridges, tunnels … of ``net`` are measured along (task 0904g), the scene's when it is left out."""
    net = D.settle(net, changed, ground(scene), cross) if net.tracks else net
    net = RW.carry(old if old is not None else worked(scene), net)
    was = snapshot(scene)
    c = rails.collection(scene)
    if c is not None:
        looks = json.loads(was[1])
        looks.update({a: dict(looks[b]) for a, b in (like or {}).items() if b in looks})
        c[rails.LOOKS] = json.dumps({k: v for k, v in looks.items() if any(t.id == k for t in net.tracks)}, sort_keys=True)
    try:
        w = rails.put(scene, net)
    except Exception:
        if c is not None:
            c[rails.LOOKS] = was[1]
        raise
    _GROUND.clear()
    if w is not None and MT.current(scene) is not None:
        _GROUND.update(text=rails.text(scene), z=_samples(scene, w))
    return w


def refit(scene) -> bool:
    """The tracks that follow the ground laid over it again, when it changed under them (a stroke, new hills). True: they were."""
    if MT.current(scene) is None or rails.net(scene) is None:
        return False
    w = worked(scene)
    if _GROUND.get("text") == rails.text(scene) and _GROUND["z"] == _samples(scene, w):
        return False
    net = D.follow(w.net, [t.id for t in w.net.tracks], ground(scene))
    if net == w.net:
        _GROUND.update(text=rails.text(scene), z=_samples(scene, w))
        return False
    apply(scene, net)
    return True


def into_ground(scene) -> bool:
    """A terrain was made: the tracks that lay on the floor are laid into it."""
    net = rails.net(scene)
    t = MT.current(scene)
    if net is None or t is None or t.stamp("rails") is not None:
        return False
    apply(scene, net, [t.id for t in net.tracks])
    return True


# --------------------------------------------------------------------------------------------------------------------
# the changes (each: the scene, what; -> what a caller needs)

def draw(scene, clicks, want: D.Want, start=None, end=None, closed: bool = False, base=None) -> tuple:
    """A track through ``clicks`` ((x, y) or (x, y, z)); ``base``: the net it is drawn into (a tool that draws the same one again with every
    click). -> the ids made, the drawn one first."""
    if want.floor and not want.heights:
        want = D.replace(want, heights=tuple(float(c[2]) if len(c) > 2 else 0.0 for c in clicks))
    if want.floor:
        want = D.replace(want, heights=tuple(z + floor_lift(scene, want) for z in want.heights))
    net, ids = D.lay(base if base is not None else worked(scene), clicks, want, start, end, closed)
    apply(scene, net, ids, old=base)
    return ids


def floor_lift(scene, want: D.Want) -> float:
    """How far the rails' tops lie over a floor: a hair for rails let into it, by its own height for a track that stands on it."""
    kind = want.type or RT.COUNTRIES[country(scene)].type_of(want.use)
    w = N.work(N.Net(country(scene), (N.Track("t", ((0, 0), (50, 0)), use=want.use, type=kind),)))
    return max(M.lift(w.tracks["t"]), FLOOR_UP)


def yard(scene, on: str, m: float, tracks: int, reach: float, side: str, way: int, both: bool, want: D.Want, base=None) -> tuple:
    net, ids = D.yard_to(base if base is not None else worked(scene), on, m, tracks, reach, side, way, both, want)
    apply(scene, net, ids, old=base)
    return ids


def move(scene, tid: str, h: D.Handle, xy, on=None, base=None) -> None:
    apply(scene, D.move(base if base is not None else worked(scene), tid, h, xy, on), (tid,), old=base)


def insert(scene, tid: str, m: float, xy, base=None) -> int:
    net, i = D.insert(base if base is not None else worked(scene), tid, m, xy)
    apply(scene, net, (tid,), old=base)
    return i


def delete_point(scene, tid: str, h: D.Handle) -> None:
    apply(scene, D.delete(worked(scene), tid, h), (tid,))


def set_radius(scene, tid: str, i: int, r: float) -> None:
    apply(scene, D.set_radius(worked(scene), tid, i, r), (tid,))


def set_kind(scene, tid: str, use: str, type_: str) -> None:
    net = D.set_kind(worked(scene), tid, use, type_)
    apply(scene, net, (tid,))


def set_height(scene, tid: str, m: float, z: float) -> None:
    apply(scene, D.set_height(worked(scene), tid, m, z), (tid,))


def set_follow(scene, tid: str, on: bool) -> None:
    net = kept(scene)
    apply(scene, net.put(D.replace(net.track(tid), follow=bool(on), floor=False if on else net.track(tid).floor)), (tid,))


def set_apart(scene, tid: str, apart: float) -> None:
    """The distance of a track that lies beside another one (its side stays)."""
    net = kept(scene)
    b = net.track(tid).beside
    if not 0.5 <= abs(apart) <= 100.0:
        raise RailError("Tracks side by side lie 0.5 to 100 m apart")
    apply(scene, net.put(D.replace(net.track(tid), beside=(b[0], abs(apart) if b[1] > 0 else -abs(apart), *b[2:]))), (tid,))


def set_row(scene, pid: str, row: str) -> None:
    net = D.set_row(worked(scene), pid, row)
    apply(scene, net, [t.id for t in net.tracks if pid in (D._node_of(t.start), D._node_of(t.end))], cross=False)


def split(scene, tid: str, m: float) -> str:
    net, new = D.split(worked(scene), tid, m)
    apply(scene, net, (tid, new) if new else (tid,), {new: tid} if new else None)
    return new


def loose(scene, tid: str) -> None:
    apply(scene, D.loose(worked(scene), tid), (tid,))


def remove(scene, i: str) -> None:
    """A track, a turnout or crossing, or a bridge, tunnel … away."""
    w = worked(scene)
    if any(k.id == i for k in w.net.works):
        apply(scene, D.replace(w.net, works=tuple(k for k in w.net.works if k.id != i)))
        return
    if any(t.id == i for t in w.net.tracks):
        apply(scene, D.remove(w, i))
    else:
        apply(scene, D.remove_point(w, i), cross=False)


def set_country(scene, cid: str) -> None:
    """Other usual kinds from now on; the tracks that have a kind of their own keep it."""
    RT.need(RT.COUNTRIES, cid, "country")
    net = rails.net(scene)
    if net is None:
        scene[CHOSEN] = cid
        return
    apply(scene, D.replace(net, country=cid), [t.id for t in net.tracks])


def set_look(scene, tid: str, **settings) -> None:
    try:
        rails.set_look(scene, tid, **settings)
    except ValueError as exc:
        raise RailError(str(exc)) from None


# --------------------------------------------------------------------------------------------------------------------
# the tour's and the PC check's example

def example(scene) -> dict:
    """Beside the test crane, on its terrain made larger: two tracks of a main line, a yard of four that ends at buffer stops, a street across
    the main line. The page's own functions. {name: ids}"""
    from . import ops_maker_roads as OR
    MT.set_up_test(scene)
    cx, cy = MT._middle(MT.current(scene))
    MT.make_room(scene, (cx - 190.0, cy - 60.0, cx + 190.0, cy + 130.0))
    street = OR.draw(scene, "street", [(cx + 135.0, cy + 8.0), (cx + 140.0, cy + 60.0), (cx + 150.0, cy + 118.0)])
    line = draw(scene, [(cx - 185.0, cy + 48.0), (cx + 185.0, cy + 48.0)], D.Want("main", count=2))
    t = worked(scene).tracks["t1"]
    z = float(t.height(t.length / 2)[0])                           # (level: a yard may hardly slope; the second track goes along)
    net = kept(scene)
    apply(scene, net.put(D.replace(net.track("t1"), heights=((0.0, z), (t.length, z)), follow=False)), line)
    ladder = yard(scene, line[1] if worked(scene).tracks[line[1]].line.at(10.0)[0][1] > cy + 48.0 else line[0], 20.0, 4, 285.0, "left", 1, False, D.Want("yard"))
    return {"street": (street,), "line": line, "yard": ladder}


def example_view(scene) -> np.ndarray:
    """The points a camera frames to show the example's yard with the crossing."""
    w = worked(scene)
    p = w.tracks["t1"].line.at(300.0)[0]
    x, y = float(p[0]), float(p[1])
    z = float(w.tracks["t1"].height(300.0)[0])
    return np.array([(x + u, y + v, z + h) for u in (-75.0, 45.0) for v in (-10.0, 35.0) for h in (0.0, 4.0)])


def check_example(scene) -> str:
    """What the example must be, in words; raises in words when something is wrong."""
    from ..core.words import plural
    w = worked(scene)
    if len(w.net.tracks) != 6:
        raise RuntimeError(f"{len(w.net.tracks)} tracks lie there instead of 6")
    if w.problems:
        raise RuntimeError(w.problems[0].words)
    n = sum(1 for p in w.net.points if not p.other and RT.POINTS[p.row].shape != "buffer")
    faces = sum(len(o.data.polygons) for o in rails._objects(rails.collection(scene)).values() if o.type == "MESH")
    if n < 4 or not faces:
        raise RuntimeError(f"{plural(n, 'turnout')} and {plural(faces, 'face')} are too few")
    if len(rails.RP.objects(scene)) < n:
        raise RuntimeError(f"Only {len(rails.RP.objects(scene))} of {plural(n, 'turnout')} have blades that can move")
    return f"{plural(len(w.net.tracks), 'track')} of {sum(t.length for t in w.tracks.values()):.0f} m in all, {plural(n, 'turnout')}"


# --------------------------------------------------------------------------------------------------------------------
# hooks

def stroke_end(scene) -> None:
    """``ops_maker_terrain.STROKE_END``: inside the stroke's undo step, after the roads."""
    refit(scene)


def register() -> None:
    from . import ops_maker_terrain
    if stroke_end not in ops_maker_terrain.STROKE_END:
        at = ops_maker_terrain.STROKE_END.index(MR.stroke_end) + 1 if MR.stroke_end in ops_maker_terrain.STROKE_END else 0
        ops_maker_terrain.STROKE_END.insert(at, stroke_end)


def unregister() -> None:
    from . import ops_maker_terrain
    while stroke_end in ops_maker_terrain.STROKE_END:
        ops_maker_terrain.STROKE_END.remove(stroke_end)
    _GROUND.clear()
