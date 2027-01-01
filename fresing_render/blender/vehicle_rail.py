"""A train of the vehicle page in the scene (task 0905g): put down as one, read back as one, changed as one, taken out as one.

Every vehicle of it is an object of its own, as every other vehicle of the app; ``TRAIN`` on it says which train it is of, its place in it, whether it is turned round and which
ones belong together: that is all that is stored. ``those`` = the vehicles still coupled to one: next in the train **and** standing at its end, so a wagon that was moved away, or a
copy of the train, is a train by itself. Near a track of the scene's net it stands on the rails (``core/vehicles/rail_stand.py``), else straight behind one another on the ground.
Driving, coupling and uncoupling are tasks 0905e2 and 0905f: they ask ``read`` and ``those``."""
from __future__ import annotations

import json
import math

import bpy
import numpy as np
from mathutils import Matrix

from ..core.vehicles import combination as C, rail_stand as RS, spec as SP, train_frame as F, train_row as R
from . import lamps, rails, vehicle_ahead, vehicle_sets as S, vehicles as B

TRAIN = "fr_train"                  # on a vehicle of a train: JSON [train, place in it, turned, set]
TOUCH = 1.2                         # m between the faces of two that are coupled, at most


# --------------------------------------------------------------------------------------------- reading
def is_rail(root) -> bool:
    sp = B.spec(root)
    return bool(sp) and R.is_rail(sp)


def mark(root) -> tuple | None:
    """(train, place, turned, set), None = it is of no train."""
    try:
        t, i, turned, unit = json.loads(root.get(TRAIN) or "")
        return str(t), int(i), bool(turned), int(unit)
    except (TypeError, ValueError):
        return None


def _faces(root) -> tuple:
    """(where its front end is, its rear end) – those of the train, not its own."""
    sp, m = B.spec(root), mark(root)
    long = SP.design_of(sp).size(sp).length / 2 * (-1 if m is not None and m[2] else 1)
    M = root.matrix_world
    return tuple((M @ Matrix.Translation((x, 0.0, 0.0))).translation for x in (long, -long))


def those(scene, root, *, available=None) -> list:
    """The train this vehicle stands in, front to rear. Motion excludes vehicles already driving."""
    m = mark(root)
    if m is None or SP.design_of(B.spec(root)) is None:
        return [root]
    by: dict = {}
    for o in B.vehicles(scene) if available is None else available:
        q = mark(o)
        if q is not None and q[0] == m[0] and SP.design_of(B.spec(o)) is not None:
            by.setdefault(q[1], []).append(o)

    def on(o, i, step):
        out = []
        while True:
            i += step
            face = _faces(o)[1 if step > 0 else 0]
            near = min(((_faces(q)[0 if step > 0 else 1] - face).length, k) for k, q in enumerate(by.get(i, ()))) if by.get(i) else None
            if near is None or near[0] > TOUCH:
                return out
            o = by[i][near[1]]
            out.append(o)
    return [*reversed(on(root, m[1], -1)), root, *on(root, m[1], 1)]


def read(scene, root) -> tuple:
    """(the whole as the page has it, which of them ``root`` is, the names of all)."""
    row = those(scene, root)
    marks = [mark(o) or ("", 0, False, 0) for o in row]
    return R.made([{"v": R.bare(B.spec(o)), "turned": m[2], "set": m[3]} for o, m in zip(row, marks)]), row.index(root), [o.name for o in row]


# --------------------------------------------------------------------------------------------- where it stands
def way(scene, whole: dict, x: float, y: float, heading: float) -> tuple | None:
    """(places, metres beyond the track's end) on the track under this place; None: there is none."""
    w = rails.worked(scene)
    got = RS.front(w, whole, x, y, heading) if w is not None else None
    return None if got is None else RS.on_track(w, whole, *got)


def on_ground(ground, whole: dict, x: float, y: float, heading: float, z: float | None = None) -> list:
    """All of it in one line on the ground, as level or slanting as that is from its front to its rear."""
    places = RS.on_ground(whole)
    row = R.row_of(whole).cars
    a, b = row[0].lay.length / 2, places[-1][0, 3] - row[-1].lay.length / 2
    pts = np.array([(u, v) for u in np.linspace(b + 1.0, a - 1.0, min(12, 2 + int((a - b) / 25.0))) for v in (-.75, .75)])
    frame = np.array(S.stand(ground, pts, x, y, heading, S.start_at(ground, x, y, z)))
    return [frame @ m for m in places]


def places_for(scene, ground, whole: dict, x: float, y: float, heading: float, z: float | None = None) -> list:
    got = way(scene, whole, x, y, heading)
    return got[0] if got is not None and got[1] < .05 else on_ground(ground, whole, x, y, heading, z)


# --------------------------------------------------------------------------------------------- putting down
def put(scene, whole: dict, x: float, y: float, heading: float = 0.0, z: float | None = None) -> list:
    """The train with the first vehicle's middle at (x, y) -> its objects, front to rear."""
    those_ = R.cars(whole)
    vehicle_ahead.ensure([c["v"] for c in those_])
    places = places_for(scene, S.ground_of(scene), whole, x, y, heading, z)
    name = _free_name(scene)
    with B.apart(scene, name):
        tops = [_one(scene, c, m) for c, m in zip(those_, places)]
    _coupled(scene, tops, those_, name)
    S._lights(scene, tops)
    return tops


def _one(scene, car: dict, place):
    root = B.add(scene, car["v"], lights=False)
    root.matrix_world = Matrix(place.tolist())
    return root


def _free_name(scene) -> str:
    have = {m[0] for o in B.vehicles(scene) for m in (mark(o),) if m is not None}
    return next(f"t{i}" for i in range(1, 100000) if f"t{i}" not in have)


def _coupled(scene, tops: list, those_: list, name: str) -> None:
    """They are one train from now on, with its lamps: white in front, red at the rear, dark between."""
    for i, (o, c) in enumerate(zip(tops, those_)):
        if len(tops) > 1:
            o[TRAIN] = json.dumps([name, i, int(bool(c["turned"])), int(c["set"])])
        elif TRAIN in o:
            del o[TRAIN]
    light(tops, those_)


def light(tops: list, those_: list) -> None:
    """The lamps of a train by its ends: lit by day too, as trains are; Off and Parked stay as they are."""
    lit = R.row_of(R.made(those_)).lamps(True)
    for o, on in zip(tops, lit):
        if (B.spec(o) or {}).get("state", "AUTO") in ("OFF", "PARKED"):
            continue
        for fn in sorted(set(F.LAMPS.values())):
            lamps.set_function(o, fn, on.get(fn, 0.0))


def light_again(scene, roots) -> None:
    """After another state of the lamps, or another look: the trains these vehicles are in."""
    done = set()
    for r in roots:
        if r.name in done or not is_rail(r):
            continue
        whole, _at, names = read(scene, r)
        done.update(names)
        light([scene.objects[n] for n in names], R.cars(whole))


# --------------------------------------------------------------------------------------------- changing
def why_not(scene, names: list, whole: dict) -> str:
    from . import drive
    old = [B.spec(scene.objects[n]) for n in names]
    if len(old) == len(C.row(whole)) and all(SP.shape_key(a) == SP.shape_key(b) for a, b in zip(old, C.row(whole))):
        return ""
    got = next((it for it in drive.items(scene) if it.thing is not None and it.thing.name in names), None)
    return f"'{got.thing.name}' drives along a path: only paint, dirt and lamps can be changed. Take its path away first, or put a new one down" if got is not None else ""


def _pairs(scene, names: list, whole: dict) -> list:
    """[(vehicle of the new train, the object that becomes it or None)]: each keeps its number (``seed``) all along, so a wagon taken out in the middle leaves the others alone."""
    roots = [scene.objects[n] for n in names]
    by: dict = {}
    for r in roots:
        by.setdefault((B.spec(r).get("seed"), B.spec(r)["design"]), []).append(r)
    new = R.cars(whole) if R.is_rail(whole) else []
    out = []
    for c in new:
        got = by.get((c["v"].get("seed"), c["v"]["design"]))
        out.append((c, got.pop(0) if got else None))
    left = [r for r in roots if any(r in v for v in by.values())]
    if len(new) == len(roots):                                            # (the same number of vehicles, each another one: they stay the same objects)
        out = [(c, r if r is not None else left.pop(0)) for c, r in out]
    return out


def lost(scene, names: list, whole: dict) -> list:
    pairs = _pairs(scene, names, whole)
    kept = {r.name for _c, r in pairs if r is not None}
    from . import vehicle_loads
    gone = [scene.objects[n] for n in names if n not in kept]
    return [*B.lost([(r, c["v"]) for c, r in pairs if r is not None]), *(f"'{o.name}' goes, and something of yours is on it" for o in gone if o in vehicle_loads.carrying(gone))]


def change(scene, names: list, whole: dict) -> tuple:
    """The placed ones (``read``'s names) become the whole; its front stays where it is -> (how many vehicles it has, words)."""
    why = why_not(scene, names, whole)
    if why:
        return 0, [why]
    roots = [scene.objects[n] for n in names]
    lead = roots[0]
    turned = bool((mark(lead) or (0, 0, False, 0))[2]) and is_rail(lead)
    M = lead.matrix_world @ Matrix.Rotation(math.pi, 4, "Z") if turned else lead.matrix_world.copy()
    size = SP.design_of(B.spec(lead)).size(B.spec(lead))
    nose = size.length / 2 if is_rail(lead) else size.front
    head = math.atan2(M[1][0], M[0][0])
    if not R.is_rail(whole):                                              # a truck now
        at = M @ Matrix.Translation((nose - SP.design_of(whole).size(whole).front, 0.0, 0.0))
        B.remove(scene, *roots)
        top = _put_other(scene, whole, at.translation, head)
        return len(C.row(whole)), [] if top is not None else ["Nothing stands there now"]
    those_ = R.cars(whole)
    vehicle_ahead.ensure([c["v"] for c in those_])
    first = SP.design_of(those_[0]["v"]).size(those_[0]["v"]).length / 2
    p = (M @ Matrix.Translation((nose - first, 0.0, 0.0))).translation
    same = is_rail(lead) and len(those_) == len(roots) and all(SP.shape_key(B.spec(r)) == SP.shape_key(c["v"]) for r, c in zip(roots, those_)) \
        and [(mark(r) or (0, 0, False, 0))[2] for r in roots] == [bool(c["turned"]) for c in those_]
    pairs = _pairs(scene, names, whole) if is_rail(lead) else [(c, None) for c in those_]
    words, old = [], [(r, c["v"]) for c, r in pairs if r is not None]
    where = {r: r.matrix_world.copy() for r, _v in old}
    if old:
        _n, words = S.change_all(scene, [(r, v) for r, v in old if SP.write(B.spec(r)) != SP.write(v)])
    kept = {r for r, _v in old}
    B.remove(scene, *[r for r in roots if r not in kept])
    if same:
        for r, m in where.items():
            r.matrix_world = m
        tops = [r for _c, r in pairs]
    else:
        places = places_for(scene, S.ground_of(scene), whole, p.x, p.y, head, p.z)
        tops = []
        for (c, r), m in zip(pairs, places):
            if r is None:
                r = _one(scene, c, m)
            r.matrix_world = Matrix(m.tolist())
            tops.append(r)
    m = mark(tops[0])
    _coupled(scene, tops, those_, m[0] if m is not None else _free_name(scene))
    S._lights(scene, tops)
    return len(tops), words


def _put_other(scene, whole: dict, p, heading: float):
    if len(C.row(whole)) == 1:
        return S.put(scene, whole, p.x, p.y, heading, p.z)
    from . import vehicle_trains
    return vehicle_trains.put(scene, whole, p.x, p.y, heading, p.z)


# --------------------------------------------------------------------------------------------- the PC check, the tour
def trial(scene, folder: str, at=(0.0, 0.0), metric=lambda name, s: None) -> str:
    """Put together, saved, put down twice, changed, read back. ``RuntimeError`` in words when something is wrong."""
    import time

    from ..core.vehicles import own as OW, page as PG, train_uses as U

    def must(ok, words):
        if not ok:
            raise RuntimeError(words)
    p = PG.Page(PG.first("rail"))
    p.put(R.made(R.item("rail_electric")))
    must(p.couple("rail_container_60", 5) and p.couple("unit:container_90"), "; ".join(p.said))
    got = OW.load(OW.save(p.whole, folder, "Check train", replace=True))
    must(len(C.row(got)) == 8, "the file does not hold the whole train")
    for i, name in enumerate(("train_first", "train_again")):
        t0 = time.perf_counter()
        tops = put(scene, got, at[0], at[1] - 6 * i)
        metric(name, time.perf_counter() - t0)
    must(len(those(scene, tops[3])) == 8, "it stands there, but is not one train")
    whole, _k, names = read(scene, tops[3])
    p = PG.Page(whole)
    p.count(1, 3)
    n, said = change(scene, names, p.whole)
    must(n == 6 and len(those(scene, scene.objects[names[0]])) == 6, f"two wagons less: {'; '.join(said) or n}")
    must(not S.on_axles(tops[0]), "it became a machine by itself")
    kinds = [u.label for u in U.uses()]
    for k, u in enumerate(U.uses()):
        must(not SP.problems(U.random_train(100 + k, u.id)), f"{u.label} at random does not hold together")
    return f"{R.said(p.whole)}; {len(kinds)} sorts of trains at random, {len(U.ready())} ready ones"
