"""The one place that knows the height a machine stands on (task 0834c, findings B1 – B3 and B16 of 0829).

**A machine's height** is its own lowest point: its shown parts as they stand (a leg let down by a joint counts); with an
animation built, the last height measured before Build, else the parts in their CAD pose – never a frame of the film. It
was "0" everywhere before: a machine dragged up a hill, or one whose file has its feet below 0, hung over its floor or
stood in it. Who asks:

* ``maker_workshop._change`` / ``new_from`` / ``apply_chain`` call ``settle``: a building that holds a machine it did not
  hold before (or whose floor went to another height) gets the machine's height as its floor. A building that held it
  already keeps its floor – an older project opens and is worked on as it was; ``maker_site.problems`` says when a machine
  is not on its floor, and *Fit to the ground* on that building puts the floor under it;
* ``maker_terrain`` for the pad and for a new terrain, ``maker_presets.use`` for a ready-made or saved hall (the whole of
  it goes up or down), ``maker_site.machine_placed`` after an import and Place the machine;
* ``under`` = the floor or ground under a place (Put on the floor in 2 Structure > Place, a second machine), and
  ``level_at`` / ``on_ray`` = the building floor at a place or under the mouse, for the click tools and what they draw.

**A machine is moved in one way** (``carry``): Place's (``place.move``) – a built animation is taken off, the joints,
hoses, cables, drums and mechanisms follow –, with a ship's motion at rest. ``film`` notices that a change took the
animation off, whoever did it, and has the words for the page (``FILM_OFF``).

Nothing here is saved. A height is measured when something changes and kept per machine while it stays where it is (0.1 –
0.3 s at 25,000 parts); a page only reads what is kept, and measures once when it knows nothing.
"""

from __future__ import annotations

import contextlib
import math

import bpy
import numpy as np
from mathutils import Matrix

from ..core import workshop as W
from ..core import workshop_site as S
from . import build

TOL = 2e-3                          # m: a machine this close to a floor stands on it (a floor is drawn 1 mm over its level)
FILM_OFF = "The animation was taken off: Build & play again"
NEAR = 1.0                          # m outside a building's walls that still count as its floor for a click
_LAST_BUILD: dict = {}             # only plain numbers and bytes, never Blender objects
_KEPT: dict = {}                    # {root's name: (its own matrix – a ship's motion is not in it –, its lowest point)}
MEASURED = [0]                      # how often a machine was measured (tests)
STAYS: set = set()                  # ids of buildings whose floor stays in the change under way (``maker_site.move``)


def forget(*names) -> None:
    """The machines changed (a part moved, a model update, undo, another project): measured again when asked."""
    _LAST_BUILD.clear()
    if names:
        for n in names:
            _KEPT.pop(n, None)
    else:
        _KEPT.clear()


# ------------------------------------------------------------------------------------------------------ the machines

def roots(scene) -> list:
    """The machines that stand by themselves (a library part fixed to a machine rides with it, task 0859a)."""
    from . import maker_workshop as MW
    return [r for r in MW.machine_roots(scene) if build.held_on(r) is None]


def _same(a, b) -> bool:
    return bool(np.abs(np.array(a, float) - np.array(b, float)).max() < 1e-6 * max(1.0, abs(a[0][3]), abs(a[1][3])))


def _cad_place(ob, memo: dict) -> Matrix:
    """Where ``ob`` stands in the CAD pose, worked out from the file's own places (nothing in the scene is changed)."""
    chain, x = [], ob
    while x is not None and x.name not in memo:
        chain.append(x)
        x = build.logical_parent(x)
    for x in reversed(chain):
        up = build.logical_parent(x)
        if up is None:
            memo[x.name] = x.matrix_world.copy()
        else:
            memo[x.name] = memo[up.name] @ (build.cad_basis(x) if build.PROP_CAD_PARENT in x else build.rest_basis(x))
    return memo[ob.name]


def _low(ob, M: np.ndarray) -> float:
    """The lowest of ``ob``'s real points at ``M``."""
    from . import ground_drag
    p = ground_drag._mesh_arrays(ob, True)[0] if len(ob.modifiers) else ground_drag._points_of(ob.data)
    return float((p @ M[2, :3] + M[2, 3]).min()) if len(p) else math.inf


def _signature(scene, parts):
    """Exact inputs of the minimum. Check even edits Blender does not report (e.g. exclusion).
    Keep shared meshes once. Never guess about a modifier, a disabled parent's place or a
    mesh too large to keep.
    """
    from . import surroundings
    root = surroundings.root_object()
    ground = scene.fresing.floor_offset, (root.session_uid, root.location.z) if root else None
    left = 1_000_000                           # at most 12 MB of coordinates
    shapes, places = {}, []
    for name in sorted(parts):
        rows = []
        for ob in parts[name]:
            if ob.hide_viewport or ob.modifiers:
                return None
            mesh = ob.data
            uid = mesh.session_uid
            if uid not in shapes:
                left -= len(mesh.vertices)
                if left < 0:
                    return None
                xyz = np.empty(3 * len(mesh.vertices), np.float32)
                mesh.vertices.foreach_get("co", xyz)
                shapes[uid] = xyz.tobytes()
            rows.append((uid, ob.matrix_world[2][:]))
        places.append((name, rows))
    return scene.session_uid, ground, places, shapes


def _measure(scene, wanted: list, *, repeat=False) -> dict:
    """{root's name: its lowest point} – boxes first, then the real points of the parts whose box can be the lowest."""
    from . import animation, ground_drag, logic
    film = animation.has_keys(scene)
    names = {r.name for r in wanted}
    shown: dict = {n: [] for n in names}
    hidden: dict = {n: [] for n in names}
    memo: dict = {}
    for ob in build.iter_parts(scene):
        if ob.type != "MESH" or ob.data is None or not len(ob.data.vertices) or ob.get(build.PROP_EXCLUDED) \
                or ground_drag._only_drawn(ob) or (len(ob.modifiers) and ground_drag._soft(ob)):
            continue
        r = build.model_root_of(ob, memo)
        if r is not None and r.name in names:
            (shown if ob.visible_get() else hidden)[r.name].append(ob)
    parts = {n: shown[n] or hidden[n] for n in names}
    signature = _signature(scene, parts) if repeat and not film else None
    if signature is not None and _LAST_BUILD.get("key") == signature:
        return _LAST_BUILD["zs"]
    MEASURED[0] += 1
    out, places, boxes = {}, {}, {}
    for name, obs in parts.items():
        if not obs:
            continue
        M = np.array([_cad_place(o, places) if film else logic.world(o) for o in obs], float)
        lo, hi = np.empty((len(obs), 3)), np.empty((len(obs), 3))
        for i, o in enumerate(obs):
            key = None if len(o.modifiers) else o.data.name_full
            b = boxes.get(key) if key else None
            if b is None:
                c = np.array(o.bound_box, float)
                b = (c.min(axis=0), c.max(axis=0))
                if key:
                    boxes[key] = b
            lo[i], hi[i] = b
        mid, half = (lo + hi) / 2.0, (hi - lo) / 2.0
        low = np.einsum("nj,nj->n", M[:, 2, :3], mid) + M[:, 2, 3] - np.einsum("nj,nj->n", np.abs(M[:, 2, :3]), half)
        best = math.inf
        for i in np.argsort(low):
            if low[i] >= best - 1e-7:
                break
            best = min(best, _low(obs[i], M[i]))
        if math.isfinite(best):
            out[name] = best
    if repeat:
        _LAST_BUILD.clear()
        if signature is not None:
            _LAST_BUILD.update(key=signature, zs=out)
    return out


def heights(scene, wanted=None, fresh: bool = True) -> dict:
    """{root's name: the height it stands on (its lowest point)}. ``fresh`` False (a page's redraw, which may write
    nothing): what is kept while the machine stays where it is, measured only when nothing is kept – and not while a
    ship's motion carries the machine."""
    from . import animation, vessel_motion
    wanted = roots(scene) if wanted is None else list(wanted)
    if not wanted:
        return {}
    keep = not fresh or animation.has_keys(scene)       # (a film: the height from before Build, not a frame's)
    if not fresh and any(True for _ in vessel_motion._constraints(scene)):
        return {r.name: _KEPT[r.name][1] for r in wanted
                if r.name in _KEPT and _same(r.matrix_basis, _KEPT[r.name][0])}
    out = {}
    with vessel_motion.at_rest(scene) if fresh else contextlib.nullcontext():
        if fresh:
            bpy.context.view_layer.update()
        ask = []
        for r in wanted:
            got = _KEPT.get(r.name) if keep else None
            if keep and (got is None or not _same(r.matrix_basis, got[0])):
                got = _built_with(scene, r)
            if got is not None and _same(r.matrix_basis, got[0]):
                out[r.name] = got[1]
            else:
                ask.append(r)
        if ask:
            for n, z in _measure(scene, ask).items():
                out[n] = z
            for r in ask:
                if r.name in out:
                    _KEPT[r.name] = (r.matrix_basis.copy(), out[r.name])
    return out


def before_build(scene) -> dict:
    """The machines' heights as they stand now, just before a Build keys them, for its record (``animation.
    stand_before``): asked while the film is built, also after the project was opened again. Not on a moving ship."""
    from . import vessel_motion
    try:
        mine = roots(scene)
        if not mine or any(True for _ in vessel_motion._constraints(scene)):
            return {}
        zs = _measure(scene, mine, repeat=True)
    except Exception as e:  # noqa: BLE001 – a Build never stops for it
        print(f"Fresing Render: the machine's height was not found ({e})")
        return {}
    out = {}
    for r in mine:
        if r.name in zs:
            _KEPT[r.name] = (r.matrix_basis.copy(), zs[r.name])
            out[r.name] = [[float(v) for row in r.matrix_basis for v in row], float(zs[r.name])]
    return out


def _built_with(scene, root) -> tuple | None:
    """What the Build's record knows of the machine's height: (its matrix then, its lowest point), or None."""
    from . import animation
    got = animation.stand_before(scene).get(root.name)
    if not got or len(got[0]) != 16:
        return None
    m = got[0]
    return Matrix([m[0:4], m[4:8], m[8:12], m[12:16]]), float(got[1])


def level_for(zs, now: float | None = None) -> float | None:
    """The floor for machines at the heights ``zs``: ``now`` when one of them stands on it already, else the lowest."""
    zs = list(zs)
    if not zs:
        return now
    if now is not None and any(abs(z - now) <= TOL for z in zs):
        return float(now)
    return round(min(zs), 6)


# -------------------------------------------------------------------------------------------------- the floor round it

GROUND_PARTS = ("floor ", "apron", "yard", "markings")      # workshop parts a machine stands on as on the ground


def on_a_thing(root) -> bool:
    """Is the machine still where a drag stood it on something – a lorry, a roof, another machine? No floor goes up to
    that height. (The ground and a building's own floor are no such thing.)"""
    from . import ground_drag, maker_terrain, maker_workshop as MW
    d = ground_drag.stored(root)
    if not d.get("on") or not ground_drag.stands_there(root, d):
        return False
    for n in d["on"]:
        ob = bpy.data.objects.get(n) if n else None
        if ob is not None and not maker_terrain.is_tile(ob) \
                and not str(ob.get(MW.TAG) or "").startswith(GROUND_PARTS):
            return True
    return False


def _holds(b, points) -> list:
    """The machines (roots) of ``points`` that stand in the building."""
    return [r for r, (x, y) in points if any(W._point_in(p, x, y) for p in b.polys)]


def settle(scene, was, ws) -> list:
    """Before a workshop is stored: the floor of each building that holds a machine it did not hold in ``was`` (the
    workshop before the change, None = none), or that came to another height, goes to the machine's height – in ``ws``
    itself. Returns a room id per building changed. A corner being dragged: at its release (``maker_site.release``); the
    crane hall's background lays its own floor (task 0639a)."""
    from . import maker_cranes, maker_site
    if ws is None or not ws.rooms or maker_cranes.HOLD[0] or maker_site._follows_the_machine(ws):
        return []
    mine = {r.name for r in roots(scene)}
    points = [(r, p) for r, p in maker_site._machine_points(scene) if r.name in mine]
    if not points:
        return []
    out = []
    try:
        now = S.buildings(ws)
        kept = maker_site.buildings(scene) if was is not None and was is maker_site.MW.get(scene) else []
        before = kept or (S.buildings(was) if was is not None else [])
    except (W.WorkshopError, ValueError, KeyError, ZeroDivisionError):
        return []                                        # (what cannot be read is said by the workshop's own check)
    for b in now:
        inside = _holds(b, points)
        if not inside or b.id in STAYS:
            continue
        had = [o for o in before if any(r in inside for r in _holds(o, points))]
        levels = [ws.room(r).level for r in b.rooms if any(q.id == r for q in ws.rooms)]
        level = [z for z in levels if any(abs(z - o.level) <= 1e-6 for o in had)]
        if level:                                        # it stood in it before: that floor stays, a new room joins it
            to = level[0]
        else:
            to = level_for(heights(scene, [r for r in inside if not on_a_thing(r)]).values(), b.level)
        if to is None or all(abs(z - to) <= 1e-6 for z in levels):
            continue
        S.set_level(ws, b, max(-S.LEVEL_MOST, min(S.LEVEL_MOST, to)))
        out.append(b.rooms[0])
    if not out:
        maker_site._NEXT[:] = [ws, now]                  # (task 0820c: the ground asks for them next)
    return out


def level_at(scene, x: float, y: float, margin: float = 0.0) -> float | None:
    """The floor of the building at (x, y) (or within ``margin`` m of its walls), None outside every building."""
    from . import maker_site
    best = None
    for b in maker_site.buildings(scene):
        if any(W._point_in(p, x, y) for p in b.polys):
            return b.level
        if margin > 0.0 and b.polys:
            d = float(S.poly_dist(np.array([float(x)]), np.array([float(y)]), b.polys)[0])
            if d <= margin and (best is None or d < best[0]):
                best = (d, b.level)
    return best[1] if best is not None else None


def on_ray(scene, o, d, level: float | None = None, lift: float = 0.0) -> tuple | None:
    """(x, y, z) where the mouse's ray meets the floor: the first building floor on its way, else z = 0; ``level`` = this
    floor and no other (a drag that began on it). ``lift`` = so much above it (the plan's sheet)."""
    from . import maker_site
    if abs(d[2]) < 1e-9:
        return None

    def hit(z):
        t = (z + lift - o[2]) / d[2]
        return t, (o[0] + t * d[0], o[1] + t * d[1], z)
    if level is not None:
        return hit(level)[1]
    best = None
    for z in {b.level for b in maker_site.buildings(scene)}:
        t, p = hit(z)
        if t <= 0.0 or (best is not None and t >= best[0]):
            continue
        got = level_at(scene, p[0], p[1], NEAR)
        if got is not None and abs(got - z) <= 1e-9:
            best = (t, p)
    return best[1] if best is not None else hit(0.0)[1]


def plan_level(scene) -> float:
    """The floor the plan lies on: the building's a machine stands in, else the workshop's only one, else 0."""
    from . import maker_site
    bs = maker_site.buildings(scene)
    if not bs:
        return 0.0
    held = [b for b in bs if maker_site.machines_in(scene, b)] or (bs if len({b.level for b in bs}) == 1 else [])
    return float(held[0].level) if held else 0.0


def under(scene, lo, hi) -> float | None:
    """The floor or ground under a thing with this box: the floor of the building its middle is in, else the highest
    ground of the terrain under it. None: neither – the caller's own floor."""
    from . import maker_site
    x, y = (lo[0] + hi[0]) / 2.0, (lo[1] + hi[1]) / 2.0
    z = level_at(scene, x, y)
    if z is not None:
        return z
    t = maker_site.terrain(scene)
    if t is None:
        return None
    X, Y = np.meshgrid(np.linspace(lo[0], hi[0], 9), np.linspace(lo[1], hi[1], 9))
    try:
        zs = np.asarray(t.height(X.ravel(), Y.ravel()), float)
    except Exception:  # noqa: BLE001 – off the terrain
        return None
    zs = zs[np.isfinite(zs)]
    return float(zs.max()) if len(zs) else None


def off_floor(scene, b, inside=None) -> float:
    """How far the machine in the building stands off its floor (m, + above; 0 = on it, or none in it). One put on
    something else by a drag stands on that. From what is kept: a page may ask."""
    from . import maker_site
    inside = maker_site.machines_in(scene, b) if inside is None else inside
    mine = [r for r in inside if build.held_on(r) is None and not on_a_thing(r)]
    if not mine or maker_site._follows_the_machine(maker_site.MW.get(scene)):
        return 0.0
    zs = heights(scene, mine, fresh=False)
    if not zs:
        return 0.0
    off = min((z - b.level for z in zs.values()), key=abs)
    return 0.0 if abs(off) <= TOL else off


def others_off(scene, b) -> list:
    """[(root, how far off)] of the machines in a building that are not on its floor while another one is: each has to be
    put down by itself. One that hangs over another machine (a load on a hook, a thing on a lorry) is meant so."""
    from . import maker_looks_floors as LF, maker_site
    inside = [r for r in maker_site.machines_in(scene, b) if build.held_on(r) is None]
    if len(inside) < 2 or maker_site._follows_the_machine(maker_site.MW.get(scene)):
        return []
    zs = heights(scene, inside, fresh=False)
    points = {r.name: p for r, p in maker_site._machine_points(scene)}
    out = []
    for r in inside:
        z = zs.get(r.name)
        if z is None or abs(z - b.level) <= TOL or on_a_thing(r):
            continue
        boxes = [(o, LF.kept_box(o)) for o in inside if o != r]
        if z > b.level and any(box and W._point_in(LF.outline(o, box), *points[r.name]) for o, box in boxes):
            continue
        out.append((r, z - b.level))
    return out


# ----------------------------------------------------------------------------------------------------- moving a machine

def carry(scene, objs, D: Matrix) -> str:
    """Move machines (or parts, sub-assemblies) by the world matrix ``D`` and everything that follows them – the one
    way, Place's own. Returns ``FILM_OFF`` when a built animation was taken off, else ""."""
    from . import animation, place, vessel_motion
    objs = [o for o in objs if o is not None]
    if not objs:
        return ""
    film = animation.has_keys(scene)
    known = {o.name: _KEPT.get(o.name) for o in objs}
    with vessel_motion.at_rest(scene):
        place.move(scene, objs, D)
        # what is known of its height goes along when it stays upright (measured again by the next change anyway)
        level = abs(D[2][0]) + abs(D[2][1]) < 1e-9 and abs(D[2][2] - 1.0) < 1e-9
        for o in objs:
            got = None if film else known.get(o.name)
            if got is not None and level and _same(D @ got[0], o.matrix_basis):
                _KEPT[o.name] = (o.matrix_basis.copy(), got[1] + D[2][3])
    return FILM_OFF if film else ""


class _Film:
    """What ``film`` hands out: ``words`` = ``FILM_OFF`` when the animation went, else ""."""
    words = ""

    def add(self, text: str) -> str:
        """The words, then ``text`` (either may be empty; the page's row cuts a long line's end, never them)."""
        text = (text or "").strip()
        return f"{self.words}. {text}" if self.words and text else self.words or text


@contextlib.contextmanager
def film(scene):
    """Round a change of the place: did it take a built animation off? (A building's doors and cranes are joints: making
    or removing one ends the film, as any joint does.)"""
    from . import animation
    out = _Film()
    had = animation.has_keys(scene)
    try:
        yield out
    finally:
        if had and not animation.has_keys(scene):
            out.words = FILM_OFF
