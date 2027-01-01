"""The buildings and yards of the workshop on the terrain (task 0630b; brief ``tasks/0630-buildings-outdoors.md``).

The numbers are ``core/workshop_site.py``'s (levels, aprons, yards, the terrain's stamps), the moving rules
``core/site_move.py``'s; the walls and slabs are the workshop's parts (``maker_workshop``). This file joins them:

* ``sync(scene)`` puts the workshop's stamps on the terrain and writes only the tiles that changed. It runs after every
  build and rebuild of the workshop (``maker_workshop.AFTER``), when a terrain is made and when its pad is fitted
  (``maker_terrain``) – the walls and the ground change inside ONE undo step (the settings are a scene property, the
  ground the tiles' meshes and the collection's settings).
* **The machine, its building and the ground keep one height** (task 0834c): the floor of the building a machine stands
  in is the machine's own lowest point (``machine_floor`` knows it), and the ground is fitted to that floor – the machine
  is never lifted for a building (0468). ``set_level`` and ``fit`` refuse in words; ``machine_placed`` brings the floor of
  the building a machine came into under it; ``move`` takes the machine along the way 2 Structure > Place does.
* one plain function per change (``add``, ``set_level``, ``fit``, ``move``, ``remove``, ``draw_yard``, ``set_surface``,
  ``fit_yard``, ``remove_yard``): the page, the view's tools, tests, the tour and the PC check run the very same code.
  None pushes an undo step (the caller's); a refusal is a ``core.workshop.WorkshopError`` with a plain sentence.

Nothing new is saved but ``maker.site_pick`` (which row of the list is picked): the buildings are the workshop's.
"""

from __future__ import annotations

import math
import time

import bpy
from bpy.app.handlers import persistent

from ..core import site_move as M
from ..core import terrain as T
from ..core import units
from ..core import workshop as W
from ..core import workshop_site as S
from ..core.words import plural
from . import build, maker_cleanup
from . import machine_floor as MF
from . import maker_workshop as MW

TIMES: dict = {}                    # the last sync's / change's times (s) – tests and the PC check read them
PENDING = [False]                   # a sync was skipped while a corner was dragged (``maker_cranes.HOLD``)
_BEFORE: list = []                  # task 0834c: [the buildings a machine stood in when that drag began]
ROAD_LINES = 4                  # the page names this many places where a road and a building meet, then how many more
_ROADS: dict = {}               # ``road_words`` as last worked out
_KEPT: dict = {"ws": None, "buildings": [], "forms": {}}      # the buildings of the workshop read last (every redraw asks)
_NEXT: list = [None, []]            # task 0820c: (a workshop about to be stored, its buildings) – ``machine_floor.settle``
FIT_WORDS: dict = {}                # {building's stamp id: the last Fit's words} – the page's line under the level


class SiteRefused(MW.WorkshopError):
    """A change of a building or yard that cannot be made, in a plain sentence."""


ERRORS = (W.WorkshopError, S.SiteError, T.TerrainError)      # what a refused change raises (a sentence each)


# --------------------------------------------------------------------------------------------------- what is there

def terrain(scene):
    try:
        from . import maker_terrain
        return maker_terrain.current(scene)
    except Exception:  # noqa: BLE001 – a terrain that cannot be read: none
        return None


def buildings(scene) -> list:
    """The workshop's buildings (``core.workshop_site.Building``), worked out once per change of the workshop."""
    ws = MW.get(scene)
    if ws is None:
        return []
    if _KEPT["ws"] is not ws:
        try:
            bs = _NEXT[1] if _NEXT[0] is ws else S.buildings(ws)
        except (W.WorkshopError, ValueError, KeyError, ZeroDivisionError):
            bs = []
        _KEPT.update(ws=ws, buildings=bs, forms={}, problems_key=None)
        _NEXT[:] = [None, []]
    return _KEPT["buildings"]


def yards(scene) -> list:
    ws = MW.get(scene)
    return S.yards(ws) if ws is not None else []


def form(scene, b) -> M.Form:
    """The building's light form (kept while the workshop stays the same)."""
    buildings(scene)
    f = _KEPT["forms"].get(b.id)
    if f is None:
        f = _KEPT["forms"][b.id] = M.form(MW.get(scene), b)
    return f


def building(scene, bid: str):
    return next((b for b in buildings(scene) if b.id == bid), None)


def _machine_points(scene) -> list:
    """Where each machine stands (x, y): the middle of its footprint as the floor's wear map keeps it on the root
    (never measured here – a redraw asks), else its root."""
    from . import maker_looks_floors as LF
    out = []
    for r in MW.machine_roots(scene):
        box = LF.kept_box(r)
        if box is not None:
            q = LF.outline(r, box)
            p = ((q[0][0] + q[2][0]) / 2.0, (q[0][1] + q[2][1]) / 2.0)
        else:
            p = r.matrix_world.translation
        out.append((r, (float(p[0]), float(p[1]))))
    return out


def machines_in(scene, b) -> list:
    """The machines' roots that stand in the building."""
    return [r for r, (x, y) in _machine_points(scene) if any(W._point_in(p, x, y) for p in b.polys)]


def machine_buildings(scene) -> set:
    """The ids of the buildings a machine stands in."""
    pts = [p for _r, p in _machine_points(scene)]
    return {b.id for b in buildings(scene) if any(W._point_in(q, x, y) for q in b.polys for x, y in pts)}


# ---------------------------------------------------------------------------------------------------- the ground

def sync(scene, ws=None) -> dict:
    """The workshop's stamps on the terrain made to agree with its settings (added, moved, taken away), the changed
    tiles written. ``{}`` without a terrain, or when the workshop's text cannot be read (what stands is left alone)."""
    t = terrain(scene)
    if t is None:
        return {}
    if ws is None:
        ws = MW.get(scene)
        if ws is None:
            if MW.has_workshop(scene):
                return {}
            ws = W.Workshop()
    t0 = time.perf_counter()
    machine, points = set(), _machine_points(scene)
    held = set()
    kept = (buildings(scene) if ws is MW.get(scene) else None) or S.buildings(ws)     # (task 0820c: worked out once)
    for b in kept:
        inside = [r.name for r, (x, y) in points if any(W._point_in(q, x, y) for q in b.polys)]
        if inside:
            machine.add(b.id)
            held.update(inside)
    from . import maker_terrain
    before = {st.id: st.slot for st in t.stamps if st.KIND in ("yard", "building")}
    aprons = {st.id for st in t.stamps if st.KIND == "building" and st.aprons}
    done = S.sync(t, ws, machine, maker_terrain.on_pad(scene, held), kept)
    t1 = time.perf_counter()
    if any(done.values()):
        maker_terrain._put_meta(maker_terrain.collection(scene), t)
        maker_terrain.update(scene)
        lost = {before[sid] for sid in done["removed"]}
        lost.update(before[sid] for sid in done["moved"] if t.stamp(sid).slot != before[sid])
        if aprons.intersection(done["removed"] + done["moved"]):
            lost.add(S.SURFACES["concrete"])
        if lost:
            from . import ground_looks
            ground_looks.trim_site(t, maker_terrain.tiles(scene), lost)
    TIMES.update(sync_core=t1 - t0, sync_tiles=time.perf_counter() - t1)
    return done


def after(scene, ws, names) -> None:
    """``maker_workshop.AFTER``'s hook (``ws`` None: the workshop was removed)."""
    from . import maker_cranes
    if maker_cranes.HOLD[0]:                    # a corner follows the mouse: the ground once, at the release
        PENDING[0] = True
        return
    PENDING[0] = False
    try:
        sync(scene, ws if ws is not None else W.Workshop())
    except Exception as e:  # noqa: BLE001 – the walls stand; the ground stays as it was
        print(f"Fresing Render: the ground under the buildings was not fitted ({e})")


def machine_left(scene) -> None:
    """A machine was dragged into or out of a building (task 0834c): the ground is worked out for who stands where now,
    not at the next change of the workshop – there it jumped."""
    if terrain(scene) is None or not MW.has_workshop(scene) or MW.locked(scene):
        return
    try:
        from . import maker_far
        if not maker_far.follow(scene):                  # task 0820c: a building that was one object goes apart (its ground
            sync(scene)                                  # is worked out with it)
    except Exception as e:  # noqa: BLE001 – the machine stands where it was let go
        print(f"Fresing Render: the ground under the buildings was not fitted ({e})")


def release(scene) -> None:
    """The corner was put down (``ops_maker_workshop._Drag``): the ground follows now, inside its undo step – and the
    floor of a building that grew round a machine goes under it (task 0834c)."""
    if PENDING[0]:
        was, now = (_BEFORE[0] if _BEFORE else None), machine_buildings(scene)
        if was is not None and now - was and not MW.locked(scene):
            for bid in sorted(now - was):
                _to_the_machine(scene, bid)
        after(scene, MW.get(scene), set())
    _BEFORE.clear()


def hold(scene) -> None:
    """A corner is taken hold of: which buildings hold a machine now (``release`` compares)."""
    _BEFORE[:] = [machine_buildings(scene)]


def _follows_the_machine(ws) -> bool:
    """Task 0639a: the crane hall's background laid this workshop's floor at the machine's lowest point (the test mill
    stands 0.90 m under 0): it is not taken to 0."""
    from ..core import bg_workshop
    return bg_workshop.record(ws) is not None


def _to_the_machine(scene, bid: str, wanted=None) -> float | None:
    """The building's floor under the machine that stands in it (``wanted``: only these machines count). Returns the
    level it went to, None when it lay there already."""
    b = building(scene, bid)
    inside = [r for r in machines_in(scene, b) if wanted is None or r in wanted] if b is not None else []
    inside = [r for r in inside if not MF.on_a_thing(r)]
    to = MF.level_for(MF.heights(scene, inside).values(), b.level) if inside else None
    if to is None or abs(to - b.level) <= 1e-6:
        return None
    _site_change(scene, lambda ws: (None, _set_level(ws, bid, to)))
    FIT_WORDS.pop(b.stamp_id, None)
    return to


def machine_placed(scene, moved=None) -> str:
    """The machine was put down somewhere else (Place the machine, an import; ``moved`` = its roots, None: all): the
    floor of the building it stands in now goes to the machine's height, the ground with it (task 0834c; it was 0) –
    unless another machine stands on that floor already: then the one that came is put down on it. Returns the words
    ("" = nothing to say)."""
    said = []
    if not _follows_the_machine(MW.get(scene)) and not MW.locked(scene):
        bpy.context.view_layer.update()
        from . import maker_far
        maker_far.follow(scene)                       # task 0820c: the building it came into goes apart
        for bid in [b.id for b in buildings(scene)]:
            b = building(scene, bid)
            inside = [r for r in machines_in(scene, b) if r in MF.roots(scene)] if b is not None else []
            came = [r for r in inside if moved is None or r in moved]
            if not came:
                continue
            zs = MF.heights(scene, inside)
            others = [r for r in inside if r not in came and abs(zs.get(r.name, math.inf) - b.level) <= MF.TOL]
            if others:
                low = min((zs[r.name] for r in came if r.name in zs), default=b.level)
                if abs(low - b.level) > MF.TOL:
                    from mathutils import Matrix
                    MF.carry(scene, came, Matrix.Translation((0.0, 0.0, b.level - low)))
                    said.append(f"It was put down on the {b.name}'s floor, at {_show(b.level)}.")
                continue
            to = _to_the_machine(scene, bid, came)
            if to is not None and abs(to - b.level) > MF.TOL:
                said.append(f"The {b.name}'s floor went to {_show(to)}: the machine stands in it.")
    sync(scene)
    return " ".join(said)


# ------------------------------------------------------------------------------------------------------- changes

def _show(v: float, kind: str = "distance") -> str:
    try:
        return units.show(v, kind)
    except Exception:  # noqa: BLE001
        return f"{v:.2f} m"


def _find(ws, bid: str):
    b = next((x for x in S.buildings(ws) if x.id == bid), None)
    if b is None:
        raise SiteRefused("That building is no longer there.")
    return b


def _ground_ids(t) -> tuple:
    return tuple(s.id for s in t.stamps if s.KIND == "building")


def _plane(t, ws, y) -> tuple:
    """A yard's plane: fitted to the ground as it is without the buildings' own flat ground, meeting the apron or wall
    it runs up to."""
    return S.fit_yard(t, y["points"], own=(f"yard {y['id']}",) + _ground_ids(t), ws=ws)


def _follow_yards(scene, before: dict, ws) -> set:
    """A yard that met a building before and meets it somewhere else now is fitted again. Returns the yards' parts to
    make again: those, and every slab (a building may stand in it now, or no longer)."""
    t = terrain(scene)
    names = set()
    for y in S.yards(ws):
        if y.get("surface") in S.SLAB_SURFACES:
            names.add(f"yard {y['id']}")
        if t is None or y["id"] not in before:
            continue
        now = S.meets(ws, y["points"])
        if now != before[y["id"]]:
            y["plane"] = list(_plane(t, ws, y))
    return names


def _site_change(scene, edit, **which):
    """One change of the site through ``maker_workshop._change``: ``edit(ws)`` returns (result, changes' keywords);
    the yards follow."""
    t0 = time.perf_counter()
    ws0 = MW.get(scene)
    before = {y["id"]: S.meets(ws0, y["points"]) for y in S.yards(ws0)} if ws0 is not None and S.yards(ws0) else {}
    extra: set = set()

    def whole(ws):
        out, kw = edit(ws)
        extra.update(_follow_yards(scene, before, ws))
        return out, kw
    if MW.locked(scene):
        return None
    out = MW._change(scene, whole, extra=extra, **which)
    TIMES["change"] = time.perf_counter() - t0
    return out


def _set_level(ws, bid: str, level: float) -> dict:
    b = _find(ws, bid)
    S.set_level(ws, b, level)
    return {"level": b.rooms[0]}


def _stays(scene, b) -> None:
    if machines_in(scene, b):
        raise SiteRefused(f"The machine stands in the {b.name}: its floor stays at {_show(b.level)}, and the ground is "
                          "fitted to it.")


def held_words(scene, b) -> str:
    """The page's line under a building that holds a machine: its floor's real level, and – task 0834c, a project from
    before it – that the machine does not stand on it."""
    off = MF.off_floor(scene, b)
    if off:
        return f"The machine {_off_words(off)}: Fit to the ground puts the floor under it"
    return f"The machine stands in it: its floor stays at {_show(b.level) if abs(b.level) > 1e-6 else '0'}"


def _off_words(off: float) -> str:
    far = _show(abs(off), "size" if abs(off) < 0.1 else "distance")
    return f"hangs {far} over this floor" if off > 0 else f"stands {far} deep in this floor"


def _inside_words(ws, name: str, x: float, y: float) -> str:
    """Why a building cannot stand at (x, y): what is there (task 0834c, B19 – it said "no longer there")."""
    host = next((b for b in S.buildings(ws) if any(W._point_in(p, x, y) for p in b.polys)), None)
    if host is None:
        return f"The {name} cannot stand there: another building's walls run through it. Put it beside the other one."
    return (f"The {name} cannot stand inside the {host.name}. Put it beside it – or draw a room in the {host.name} with "
            "Draw walls in the Workshop tab.")


def _need_terrain(scene):
    t = terrain(scene)
    if t is None:
        raise SiteRefused("Make the terrain first (Outdoor > 1 Ground area).")
    return t


def _need_building(scene, bid: str):
    b = building(scene, bid)
    if b is None:
        raise SiteRefused("Pick a building first.")
    return b


def _name(scene, kind: str) -> str:
    """"Store", "Store 2" … – a name no building has yet."""
    base = S.RECIPE_WORDS[kind]
    have = {b.name for b in buildings(scene)}
    n, name = 2, base
    while name in have:
        name, n = f"{base} {n}", n + 1
    return name


def new_building(scene, kind: str, x: float, y: float, turn: float = 0.0):
    """(workshop, its building) of a ready-made building there – not stored yet: what the light form shows."""
    ws = W.Workshop(name="Workshop")
    S.add_building(ws, kind, (x, y), turn, 0.0, S.RECIPE_WORDS.get(kind, ""))
    return ws, S.buildings(ws)[0]


def add(scene, kind: str, x: float, y: float, turn: float = 0.0, fit: bool = True) -> str:
    """A ready-made building (``core.workshop_site.RECIPES``) with its middle at (x, y), its floor fitted to the ground
    (owner's Q2). Picked; returns its id."""
    if kind not in S.RECIPES:
        raise SiteRefused(f"A building is one of {', '.join(S.RECIPE_WORDS.values())}.")
    if MW.locked(scene):
        return ""
    if MW.error(scene):
        raise SiteRefused(MW.error(scene))
    name = _name(scene, kind)
    t = terrain(scene)
    said: dict = {}

    def edit(ws):
        rooms = S.add_building(ws, kind, (x, y), turn, 0.0, name)
        b = S.building_of(ws, rooms[0]) if len(rooms) == 1 else None
        if b is None or set(b.rooms) != set(rooms):
            raise SiteRefused(_inside_words(MW.get(scene) or ws, S.RECIPE_WORDS[kind], x, y))
        if fit and t is not None:
            f = S.fit_level(t, b, own=b.stamp_id)
            S.set_level(ws, b, f.level)
            said[b.stamp_id] = f
        return b.id, {"level": b.rooms[0]}
    if MW.get(scene) is None:
        ws = W.Workshop(name="Workshop")
        bid, _kw = edit(ws)
        MW.new_from(scene, ws)
        maker_cleanup.made(MW.collection(scene), "site")
    else:
        bid = _site_change(scene, edit)
    for k, f in said.items():
        FIT_WORDS[k] = fit_words(f)
    pick(scene, f"bld {bid}")
    return bid


def set_level(scene, bid: str, level: float) -> None:
    """The building's floor level (its top, metres over the machine's floor)."""
    b = _need_building(scene, bid)
    if abs(float(level)) > 1e-6 or abs(b.level) > 1e-6:
        _stays(scene, b)
    _site_change(scene, lambda ws: (None, _set_level(ws, bid, float(level))))
    FIT_WORDS.pop(b.stamp_id, None)


def fit(scene, bid: str) -> str:
    """The level that needs about as much ground dug away as filled in. Returns the words."""
    b = _need_building(scene, bid)
    if MF.off_floor(scene, b):                        # task 0834c: a project from before it – the floor under the machine
        to = _to_the_machine(scene, bid)
        return f"The floor went to {_show(to if to is not None else b.level)}, under the machine"
    t = _need_terrain(scene)
    _stays(scene, b)
    f = S.fit_level(t, b, own=b.stamp_id)
    _site_change(scene, lambda ws: (None, _set_level(ws, bid, f.level)))
    FIT_WORDS[b.stamp_id] = fit_words(f)
    return FIT_WORDS[b.stamp_id]


def fit_words(f: S.Fit) -> str:
    text = f"{f.cut:.0f} m³ dug away, {f.fill:.0f} m³ filled in"
    if f.deepest > S.DEEP:
        text += f" – up to {_show(f.deepest)} deep: a retaining wall would be needed"
    return text


def _turned_move(middle, dx, dy, turn):
    """The world move of what stands in a building moved by (dx, dy) and turned about its middle."""
    from mathutils import Matrix
    mx, my = middle
    return (Matrix.Translation((mx + dx, my + dy, 0.0)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
            @ Matrix.Translation((-mx, -my, 0.0)))


def move(scene, bid: str, dx: float, dy: float, turn: float = 0.0, fit_it: bool = True) -> str:
    """Move a building by (dx, dy), turned ``turn`` degrees about its middle, and make its walls, aprons and ground
    once. Its floor is fitted to the ground there; the machine that stands in it goes along (task 0834c: the way
    2 Structure > Place moves it – joints, hoses, cables and drums follow, a built animation is taken off) and its floor
    stays under it. Returns what it stands on that is no ground for a building ("" = nothing)."""
    b = _need_building(scene, bid)
    if MW.locked(scene):
        return ""
    t = terrain(scene)
    inside = machines_in(scene, b)
    said: dict = {}
    D = _turned_move(b.middle, dx, dy, turn)
    carried = []

    def edit(ws):
        S.move_building(ws, b, dx, dy, turn)          # (``ws`` is a copy: ``b`` is what stands in it)
        there = {q.id: q for q in S.buildings(ws)}
        x = there.get(bid)
        lost = [q for q in buildings(scene) if q.id not in there]
        if x is None or (lost and max(q.area for q in lost) > b.area):       # (two in one keep the first one's id)
            raise SiteRefused(_inside_words(_without(scene, bid), b.name, b.middle[0] + dx, b.middle[1] + dy))
        if lost:
            raise SiteRefused(f"The {b.name} cannot stand over the {lost[0].name}: put it beside it, or remove the "
                              f"{lost[0].name} first.")
        if not inside and fit_it and t is not None:
            f = S.fit_level(t, x, own=x.stamp_id)
            S.set_level(ws, x, f.level)
            said[x.stamp_id] = f
        if inside:                                    # (last: nothing is refused after it)
            MF.STAYS.add(bid)                         # its floor goes along as it is, whatever a machine stands on
            carried.append(inside)
            MF.carry(scene, inside, D)
        return None, {"level": x.rooms[0]}
    try:
        _site_change(scene, edit)
    except Exception:
        if carried:
            MF.carry(scene, inside, D.inverted())
        raise
    finally:
        MF.STAYS.clear()
    for k, f in said.items():
        FIT_WORDS[k] = fit_words(f)
    if inside:
        from . import maker_terrain
        maker_terrain.pad_follows(scene)
    now = building(scene, bid)
    return M.stands_on(t, MW.get(scene), now) if t is not None and now is not None else ""


def _without(scene, bid: str):
    """The workshop without that building (a copy): who stands where it would go."""
    ws = MW.copy(scene)
    try:
        S.remove_building(ws, _find(ws, bid))
    except Exception:  # noqa: BLE001 – only for the words
        pass
    return ws


def place(scene, bid: str, x: float | None = None, y: float | None = None, turn: float | None = None) -> str:
    """The building's middle to (x, y), its direction to ``turn`` degrees (what is None stays)."""
    b = _need_building(scene, bid)
    mx, my = b.middle
    return move(scene, bid, 0.0 if x is None else float(x) - mx, 0.0 if y is None else float(y) - my,
                0.0 if turn is None else M._norm(float(turn) - direction(b)))


def direction(b) -> float:
    """Which way a building lies: its longest side's direction, degrees in (-90, 90]."""
    a = M._angle_of(b.polys[0]) % 180.0 if b.polys else 0.0
    a = a - 180.0 if a > 90.0 + 1e-6 else a
    return 0.0 if abs(a) < 1e-6 else a


def remove(scene, bid: str) -> str:
    """The building taken away, the ground under it the user's again. Returns its name."""
    b = _need_building(scene, bid)

    def edit(ws):
        from ..core import workshop_halls
        workshop_halls.remove(ws, _find(ws, bid))     # with its cranes, a generated one's record and things (0860b)
        return None, {}
    left = MW.copy(scene)                               # task 0626b: a gantry crane that stands outside it stays
    S.remove_building(left, _find(left, bid))
    outside = any(isinstance(e, dict) and e.get("kind") and not e.get("room") for e in left.cranes or ())
    if len(buildings(scene)) == 1 and not yards(scene) and not outside and \
            not (MW.get(scene).columns or MW.get(scene).markings):
        if MW.locked(scene):
            return ""
        MW.remove(scene)
    else:
        _site_change(scene, edit)
    FIT_WORDS.pop(b.stamp_id, None)
    if scene.fresing.maker.site_pick == b.stamp_id:
        scene.fresing.maker.site_pick = ""
    return b.name


def draw_yard(scene, points, surface: str = "asphalt") -> str:
    """A yard with the drawn corners, its plane fitted to the ground and to the apron or wall it runs up to. Picked;
    returns its id."""
    t = _need_terrain(scene)
    if MW.locked(scene):
        return ""

    def edit(ws):
        yid = S.add_yard(ws, points, surface)
        y = S.yard(ws, yid)
        y["plane"] = list(_plane(t, ws, y))
        return yid, {"yard": yid}
    if MW.get(scene) is None:
        if MW.error(scene):
            raise SiteRefused(MW.error(scene))
        ws = W.Workshop(name="Workshop")
        yid, _kw = edit(ws)
        MW.new_from(scene, ws)
        maker_cleanup.made(MW.collection(scene), "site")
    else:
        yid = MW._change(scene, edit)
    pick(scene, f"yard {yid}")
    return yid


def set_surface(scene, yid: str, surface: str) -> None:
    MW._change(scene, lambda ws: (S.set_yard(ws, yid, surface=surface), {"yard": yid}))


def fit_yard(scene, yid: str) -> str:
    """The yard's plane fitted to the ground again. Returns its slope in words."""
    t = _need_terrain(scene)

    def edit(ws):
        y = S.yard(ws, yid)
        S.set_yard(ws, yid, plane=_plane(t, ws, y))
        return None, {"yard": yid}
    MW._change(scene, edit)
    return yard_words(next(y for y in yards(scene) if y["id"] == yid))


def remove_yard(scene, yid: str) -> None:
    if MW.locked(scene):
        return
    ws = MW.get(scene)
    if (ws is not None and len(ws.yards) == 1 and S.yards(ws) and ws.yards[0]["id"] == yid
            and ws == W.Workshop(name="Workshop", yards=ws.yards)
            and maker_cleanup.unchanged(MW.collection(scene, make=False), "site")):
        # The otherwise empty workshop draw_yard made. Keep even a lone wall, plan or crane.
        MW.remove(scene)
    else:
        MW._change(scene, lambda ws: (S.remove_yard(ws, yid), {"yard": yid}))
        maker_cleanup.release("workshop")
    if scene.fresing.maker.site_pick == f"yard {yid}":
        scene.fresing.maker.site_pick = ""


# --------------------------------------------------------------------------------------------------- the picked one

def pick(scene, sid: str) -> None:
    mk = scene.fresing.maker
    if mk.site_pick != sid:
        mk.site_pick = sid


def picked(scene) -> tuple:
    """("bld", Building) | ("yard", the yard's dict) | ("", None)."""
    kind, _, ident = scene.fresing.maker.site_pick.partition(" ")
    if kind == "bld":
        b = building(scene, ident)
        return ("bld", b) if b is not None else ("", None)
    if kind == "yard":
        y = next((q for q in yards(scene) if q["id"] == ident), None)
        return ("yard", y) if y is not None else ("", None)
    return "", None


def yard_name(y) -> str:
    n = y["id"][1:] if y["id"][:1] == "y" and y["id"][1:].isdigit() else y["id"]
    return f"Yard {n}"


def yard_words(y) -> str:
    c, gx, gy = y.get("plane", (0.0, 0.0, 0.0))
    g = math.hypot(gx, gy) * 100.0
    return f"slopes {g:.1f} %" if g >= 0.05 else "level"


def road_words(scene) -> list:
    """Task 0834i: where a road and a building or yard are in each other's way (``core/workshop_site.road_words``), worked
    out once per change of the ground – this page and the road's ask it at every redraw."""
    t = terrain(scene)
    if t is None:
        return []
    names = {b.stamp_id: f"the {b.name}" for b in buildings(scene)}
    names.update((f"yard {y['id']}", yard_name(y)) for y in yards(scene))
    key = (id(t), t.version, tuple(sorted(names.items())))
    if _ROADS.get("key") != key:
        _ROADS.update(key=key, words=S.road_words(t, names))
    return _ROADS["words"]


def _near_pairs(rings: list) -> list:
    """For each building the earlier ones whose box lies on its own."""
    import numpy as np
    B = np.array([(min(x for p in r for x, _ in p), min(y for p in r for _, y in p),
                   max(x for p in r for x, _ in p), max(y for p in r for _, y in p)) if any(r) else (np.inf,) * 2 + (-np.inf,) * 2
                  for r in rings], float).reshape(-1, 4)
    return [np.flatnonzero((B[:i, 0] < b[2]) & (B[:i, 2] > b[0]) & (B[:i, 1] < b[3]) & (B[:i, 3] > b[1])).tolist()
            for i, b in enumerate(B)]


def problems(scene) -> list:
    """What is wrong or odd on the site, in plain sentences: the workshop's own problems about its buildings' levels
    and yards, what a building stands on, buildings that stand in each other."""
    ws = MW.get(scene)
    if ws is None:
        return [MW.error(scene)] if MW.error(scene) else []
    t = terrain(scene)
    bs = buildings(scene)                             # (a changed workshop empties what is kept)
    key = (t.version if t is not None and hasattr(t, "version") else 0,
           tuple(s.id for s in t.stamps) if t is not None else (),
           tuple(round(v, 6) for r in MW.machine_roots(scene) for row in r.matrix_world for v in row))
    if _KEPT.get("problems_key") == key:
        return _KEPT["problems"]
    out = []
    try:
        for p in MW.checked(scene):
            if p.code in ("levels", "yard"):
                out.append(p.sentence(MW._show))
    except Exception:  # noqa: BLE001
        pass
    rings = [[M.outline(p, b.wall_half) for p in b.polys] for b in bs]
    near = _near_pairs(rings)                         # task 0820c: 200 halls are 20,000 pairs, nearly all far apart
    for i, b in enumerate(bs):
        for j in near[i]:
            o = bs[j]
            if any(M.meet(p, q) for p in rings[i] for q in rings[j]):
                out.append(f"The {b.name} stands on the {o.name}.")
        off = MF.off_floor(scene, b)                  # task 0834c: said, never put right by itself (an older project)
        if off:
            out.append(f"The machine {_off_words(off)[:-len('this floor')]}the {b.name}'s floor: pick the {b.name} and "
                       "press Fit to the ground.")
        else:
            for r, z in MF.others_off(scene, b):      # one stands on the floor, this one does not
                out.append(f"{r.get(build.PROP_NAME) or r.name} {_off_words(z)[:-len('this floor')]}the {b.name}'s floor: select it "
                           "and press Put on the floor (2 Structure > Place).")
        if t is not None:
            w = M.stands_on(t, ws, b)
            if w:
                out.append(w)
    if t is not None:
        lines = list(dict.fromkeys(w for _s, _r, w in road_words(scene)))
        out += lines[:ROAD_LINES]                       # (a real village has a house at the kerb every few metres)
        if len(lines) > ROAD_LINES:
            n = len(lines) - ROAD_LINES
            out.append(f"{plural(n, 'more place')} where a road and a building or yard are in each other's way: pick a road, "
                       "step 6 Roads says its own.")
    _KEPT.update(problems_key=key, problems=out)
    return out


# ------------------------------------------------------------------------- the test site (tour, PC check, pictures)

def set_up_test(scene) -> dict:
    """The tour's / PC check's site: hills round the machine, the hall it stands in (floor at 0), a store and an office
    fitted to the hill, an asphalt yard in front of the hall. {name: building id, "yard": id}."""
    from . import maker_terrain as MT
    if MT.current(scene) is None:
        t = MT.make(scene, 160.0, 160.0, 0.5)
        MT.take_the_floor(scene)
        cx, cy = MT._middle(t)
        t.hills(amp=4.0, scale=45.0, seed=4, keep_flat=18.0, centre=(cx, cy))
        MT.update(scene)
    from . import view_colours, world
    from ..core import studio
    s = scene.fresing
    live, s.live_update = s.live_update, False
    try:
        for k, v in studio.look_settings("SUN", s.background).items():      # the app's "Outdoor sun"
            setattr(s, k, v)
        view_colours.by_the_app(s)
    finally:
        s.live_update = live
    world.apply(scene, s)
    cx, cy = MT._middle(MT.current(scene))
    ws = W.rectangle(26.0, 20.0, eaves=7.0, name="Hall", roof="pitched")
    b = S.buildings(ws)[0]
    S.move_building(ws, b, cx - b.middle[0], cy - b.middle[1])
    MW.new_from(scene, ws)
    out = {"Hall": buildings(scene)[0].id}
    out["Office"] = add(scene, "office", cx + 35.0, cy - 2.0, 0.0)
    out["Store"] = add(scene, "store", cx - 29.0, cy + 22.0, 25.0)
    out["yard"] = draw_yard(scene, [(cx - 17.0, cy - 26.0), (cx + 21.0, cy - 26.0), (cx + 21.0, cy - 11.2),
                                    (cx - 17.0, cy - 11.2)])
    return out


def test_camera(scene, name: str, near: bool = False):
    """A camera high in front of the test site; ``near``: low in the yard, looking along the hall."""
    from mathutils import Vector
    from . import cameras
    from . import maker_terrain as MT
    cx, cy = MT._middle(MT.current(scene))
    cam = cameras.add_camera(scene, "HIGH", 28.0, name)
    at, to = ((-24.0, -36.0, 3.6), (8.0, 0.0, 3.4)) if near else ((-50.0, -58.0, 15.0), (3.0, 4.0, 2.0))
    at, to = Vector((cx + at[0], cy + at[1], at[2])), Vector((cx + to[0], cy + to[1], to[2]))
    cam.matrix_world = (to - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.matrix_world.translation = at
    return cam


def check_test(scene) -> str:
    """The test site in numbers – each building's level and the drawn ground beside it, its aprons, the terrain's
    stamps; raises when one is wrong."""
    t = terrain(scene)
    bs = buildings(scene)
    if t is None or not bs:
        raise RuntimeError("there is no terrain with buildings on it")
    held = machine_buildings(scene)
    out = []
    for b in bs:
        x, y = b.middle
        under = float(t.height(x, y))
        if abs(under - (b.level - S.STEP_DOWN)) > 0.02:
            raise RuntimeError(f"the ground under the {b.name} lies at {under * 1000:.0f} mm, its floor at "
                               f"{b.level * 1000:.0f} mm")
        if b.id in held and MF.off_floor(scene, b):
            raise RuntimeError(f"the machine {_off_words(MF.off_floor(scene, b))} ({b.name})")
        out.append(f"{b.name} {b.level * 1000:.0f} mm, {len(S.aprons(b))} aprons")
    stamps = [s.id for s in t.stamps if s.KIND in ("building", "yard")]
    want = {b.stamp_id for b in bs} | {f"yard {y['id']}" for y in yards(scene)}
    if set(stamps) != want:
        raise RuntimeError(f"the terrain holds {sorted(stamps)}, the workshop {sorted(want)}")
    ys = "; ".join(f"{yard_name(y)} {y['surface']}, {yard_words(y)}" for y in yards(scene))
    return "; ".join(out) + (f"; {ys}" if ys else "") + f"; {len(stamps)} places on the ground"


@persistent
def forget(*_args) -> None:
    PENDING[0] = False
    _BEFORE.clear()
    MF.forget()
    _ROADS.clear()
    _KEPT.clear()
    _KEPT.update(ws=None, buildings=[], forms={})
    FIT_WORDS.clear()


def _terrain_removed(scene, ids):
    from . import maker_terrain
    if not ids and maker_terrain.collection(scene) is None:
        maker_cleanup.release("ground")


def register():
    from . import maker_terrain
    if _terrain_removed not in maker_terrain.AFTER_UPDATE:
        maker_terrain.AFTER_UPDATE.append(_terrain_removed)
    if after not in MW.AFTER:
        MW.AFTER.append(after)
    for name in ("load_post", "undo_post", "redo_post"):
        lst = getattr(bpy.app.handlers, name)
        if forget not in lst:
            lst.append(forget)


def unregister():
    from . import maker_terrain
    if _terrain_removed in maker_terrain.AFTER_UPDATE:
        maker_terrain.AFTER_UPDATE.remove(_terrain_removed)
    if after in MW.AFTER:
        MW.AFTER.remove(after)
    for name in ("load_post", "undo_post", "redo_post"):
        lst = getattr(bpy.app.handlers, name)
        if forget in lst:
            lst.remove(forget)
