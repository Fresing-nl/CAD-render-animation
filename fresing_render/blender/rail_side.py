"""Signals, boards, beacons, cabinets, cable troughs, platforms, fences and noise walls beside the scene's tracks (task 0904f2): the user's
choices and the calls for the page (0904c). How others use it: ``tasks/0904/BESIDE-API.md``. Where things stand: ``core/rail_side.py``;
``rail_beside.py`` draws them with the overhead line, here are only the platforms' own objects (one each, ``"platform|" + id``).

Saved is one row, ``"side"``, in the text ``rail_beside.CHOICES``. A click on a thing: ``thing_near`` gives its number, ``move_thing`` /
``remove_thing`` take it. Nothing runs in Python while a film plays: a signal's frames lie with its lamps."""

import hashlib
import json
from dataclasses import replace

import bpy
import numpy as np

from ..core import rail_bed as RD
from ..core import rail_side as SD
from ..core import rail_side_parts as SP
from ..core import rail_side_types as ST
from ..core import roads as RO
from . import maker_terrain as MT
from . import rail_side_looks as SL
from . import rail_works as RWK
from . import rails as R

AGE_ALONE = "SLIGHT"                    # how old things are without an overhead line to go by


def _B():
    from . import rail_beside
    return rail_beside


# ---------------------------------------------------------------------------------------------------- choices

def choices(scene) -> SD.Side | None:
    """The choices, None = the user has put nothing beside the tracks."""
    d = _B()._saved(scene).get("side")
    if not isinstance(d, dict):
        return None
    try:
        return SD.from_dict(d)
    except (SD.RailError, TypeError, ValueError, KeyError):                 # damaged: what the app puts there by itself
        return SD.Side()


def km0(s) -> float:
    return s.side.km0 if s is not None else 0.0


def ground_key(scene) -> str:
    """Changes with the roads and the water: things do not stand on them."""
    t = MT.current(scene)
    if t is None:
        return ""
    rows = [repr(st) for st in t.stamps if isinstance(st, RO.Road) or st.KIND in RWK.WET]
    return hashlib.blake2b("".join(rows).encode(), digest_size=8).hexdigest() if rows else ""


def busy(scene):
    """``busy(X, Y)`` -> where a road or water is; None without either."""
    t = MT.current(scene)
    if t is None:
        return None
    roads, wet = RO.roads(t), any(st.KIND in RWK.WET for st in t.stamps)
    if not roads and not wet:
        return None

    def at(X, Y):
        X, Y = np.asarray(X, float), np.asarray(Y, float)
        out = np.zeros(X.shape, bool)
        for r in roads:
            x0, y0, x1, y1 = r.bounds()
            if X.max() < x0 or X.min() > x1 or Y.max() < y0 or Y.min() > y1:
                continue
            _s, o, a, near = r.locate(X, Y, far=r.edge + 2.0)
            out |= near & (np.abs(o) <= r.edge + 0.6) & (a <= 0.0)
        return out | RWK.water(t, X, Y)[0] if wet else out
    return at


def level_ground(scene) -> bool:
    """The tracks' level ground reaches under their platforms (``rail_bed.Rails.wide``); plants keep off them with it."""
    t = MT.current(scene)
    st = t.stamp("rails") if t is not None else None
    if st is None:
        return False
    b = _B().beside(scene)
    want = tuple(sorted((k.id, round(a - 1.0, 2), round(c + 1.0, 2), float(sg), round(back + 1.0, 2)) for k, a, c, sg, _near, back in (b.flats if b is not None else ())))
    if tuple(st.wide) == want:
        return False
    RD.put(t, st.worked(), wide=want)
    MT._put_meta(MT.collection(scene), t)
    R._PUTTING.append(1)
    try:
        MT.update(scene)
    finally:
        R._PUTTING.pop()
    return True


# ---------------------------------------------------------------------------------------------------- platforms

def draw(scene, coll, s: SD.Beside, ground, have: dict, keep: set, new: bool, age: float) -> tuple:
    """The platforms drawn again where they changed: (how many were written, are all there)."""
    B, n, whole = _B(), 0, True
    for q in s.strips:
        if q.type is None:
            continue
        tag = f"platform|{q.long.id}"
        keep.add(tag)
        ob = have.get(tag)
        if ob is None:
            if not new:
                whole = False
                continue
            ob = bpy.data.objects.new(f"FR platform {q.number}", bpy.data.meshes.new("FR platform"))
            ob[B.TAG] = tag
            ob.hide_select = True
            coll.objects.link(ob)
        h = hashlib.blake2b(digest_size=12)
        P = q.at(q.m, q.lo)[0]
        Q = q.at(q.m, q.hi)[0]
        for a in (P, Q, SP.Under(ground).at(q.track, q.hi, Q)):
            h.update(np.round(a, 3).tobytes())
        h.update(repr((SP.VERSION, q.type, q.high, q.long.ends, q.long.without, bool(q.other))).encode())
        key = h.hexdigest()
        if ob.get(B.KEY) != key or not len(ob.data.vertices):
            d = SP.platform(q, ground).data()
            at = np.round(P[len(P) // 2])
            d["co"] = d["co"] - at
            ob.location = at
            want = SL.slots()
            if list(ob.data.materials) != want:
                ob.data.materials.clear()
                for m in want:
                    ob.data.materials.append(m)
            RWK.fill(ob.data, d)
            ob[B.KEY] = key
            n += 1
        for k, v in SL.values(age).items():
            if ob.get(k) is None or not np.allclose(ob[k], v, atol=1e-6):
                ob[k] = v
    return n, whole


# ---------------------------------------------------------------------------------------------------- the page's calls

def put(scene, side: SD.Side = SD.Side()) -> SD.Beside | None:
    """Things beside the scene's tracks with these choices; returns them worked out."""
    B = _B()
    coll = B._make_coll(scene)
    d = B._saved(scene)
    d["side"] = SD.to_dict(side)
    coll[B.CHOICES] = json.dumps(d, sort_keys=True)
    B.update(scene)
    return B.beside(scene)


def change(scene, **settings) -> SD.Beside | None:
    """Some choices changed (``core/rail_side.Side``'s fields)."""
    return put(scene, replace(choices(scene) or SD.Side(), **settings))


def take_out(scene) -> None:
    """Everything of this kind away; the overhead line stays."""
    B = _B()
    coll = B.collection(scene)
    if coll is not None:
        d = B._saved(scene)
        d.pop("side", None)
        coll[B.CHOICES] = json.dumps(d, sort_keys=True)
        B.update(scene)


def thing_near(scene, x: float, y: float, within: float = 4.0) -> int | None:
    """The number of the thing (``beside(scene).things``) nearest to a place."""
    b = _B().beside(scene)
    q = SD.near(b.things, x, y, within) if b is not None else None
    return None if q is None else next(i for i, v in enumerate(b.things) if v is q)


def move_thing(scene, i: int, to: float) -> SD.Beside | None:
    """Thing ``i`` to the metre ``to`` of its track."""
    return put(scene, SD.moved(choices(scene), _B().beside(scene).things[i], to))


def remove_thing(scene, i: int) -> SD.Beside | None:
    return put(scene, SD.removed(choices(scene), _B().beside(scene).things[i]))


def add_thing(scene, kind: str, track: str, m: float, side: int = 1, way: int = 1) -> SD.Beside | None:
    """One more (``rail_side_types.THINGS``) at a metre of a track; ``side`` +1 left | -1 right of it; ``way`` the trains it is for."""
    return put(scene, SD.added(choices(scene) or SD.Side(by_itself=False), kind, track, m, side, way))


def add_along(scene, kind: str, track: str, a: float, b: float, side: int = 1, **settings) -> str:
    """A platform, fence or noise wall from metre ``a`` to ``b``; returns its id."""
    v = choices(scene) or SD.Side(by_itself=False)
    i = SD.new_id(v, ST.KINDS[kind].group)
    put(scene, replace(v, longs=(*v.longs, SD.Long(i, kind, track, a, b, side, **settings))))
    return i


def change_along(scene, id: str, **settings) -> SD.Beside | None:
    """A platform, fence or noise wall changed (``core/rail_side.Long``'s fields)."""
    v = choices(scene)
    return put(scene, replace(v, longs=tuple(replace(q, **settings) if q.id == id else q for q in v.longs)))


def remove_along(scene, id: str) -> SD.Beside | None:
    """Away: one of the user's, or a fence the app put there by itself."""
    v = choices(scene)
    gone = v.gone if any(q.id == id for q in v.longs) else (*v.gone, id)
    return put(scene, replace(v, longs=tuple(q for q in v.longs if q.id != id), gone=gone))


def along_near(scene, x: float, y: float, within: float = 1.5) -> str | None:
    """The id of the platform, fence or wall at a place."""
    b = _B().beside(scene)
    X, Y = np.array([float(x)]), np.array([float(y)])
    return next((s.long.id for more in (0.0, within) for s in (b.strips if b is not None else ()) if s.covers(X, Y, more)[0]), None)


def set_signal(scene, i: int, rows) -> SD.Beside | None:
    """What signal ``i`` shows from which frame on: ((frame, "stop" | "caution" | "go" | "off"), …); empty = as usual."""
    q = _B().beside(scene).things[i]
    if q.kind not in ("signal", "low_signal"):
        raise SD.RailError("Only a signal changes its lamps")
    v = choices(scene)
    lit = {**dict(v.lit), q.key: tuple(rows)}
    return put(scene, replace(v, lit=tuple((k, r) for k, r in lit.items() if r)))


def signals_by_trains(scene, rides) -> SD.Beside | None:
    """The main signals change as trains pass (``core/rail_side.by_trains``). ``rides``: [(``rail_drive.Ride``, second -> frame), …]."""
    b = _B().beside(scene)
    if b is None:
        return None
    v = choices(scene)
    return put(scene, replace(v, lit=tuple({**dict(v.lit), **SD.by_trains(b, rides)}.items())))


GROUPS, KINDS = ST.GROUPS, ST.KINDS
