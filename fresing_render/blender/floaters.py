"""Let it float (task 0840b): parts, sub-assemblies and props that lie in the project's sea and ride on its waves.

The numbers are ``core/floaters.py`` (how a body moves), ``core/float_body.py`` (what it weighs, its keys). Here:

* ``scene.fresing.floating.items`` (``props.FRFloater``) = what floats: the thing itself, its weight (from its material and
  size, or typed), how it starts (lying in the water, or let go at a moment of the film) and its line.
* Per thing an empty at its centre of gravity ("FR float NAME") and under it one per object that carries it, with the
  fixed place of that object. The object itself gets a **Copy Transforms** constraint ``CON`` on that, last of the app's
  own: what moved it before (the ship, a crane's hook, a joint) stays as it is underneath and shows again at once when
  the constraint goes. Nothing of the thing is written: its place, its joints and its CAD place stay its own.
* Before Build the empty stands where the thing lies on the water of the frame shown (``_live``: two handlers that write
  the empties' places and nothing else, quick: how deep it lies is worked out once).
* Build (``bake``) works all things out together over the whole film and keys the empties, as few keys as 1 mm and
  0.1 degrees allow; what hangs in a crane first takes over at its moment by a driver on the constraint's influence
  (``frame >= N``). Playing and rendering run no Python. ``after_clear`` takes it off again.
* **Hits** (task 0840c, ``float_hits.py``): at Build they bump into ships, quays, piles and each other, and the waves of a
  ship that sails past rock them; two ticks at the list's foot switch that off.
* The ring of foam and the wet band (``float_wet.py``) hang on the empty, for at most ``WET_MAX`` things.

The sea changed after Build (``changed``): 6 Animation asks for Build again."""

from __future__ import annotations

import json
import math
import time

import bpy
import numpy as np
from bpy.app.handlers import persistent
from mathutils import Matrix, Quaternion

from ..core import float_body as body_core
from ..core import floater_hits as hits_core
from ..core import floaters as core
from ..core import sea as sea_core

CON = "FR float"                   # the constraint on what floats
COLLECTION = "FR Floating"
TAG = "fr_float"                   # on the empties: "body" (at the centre of gravity) / "place"
OF = "fr_float_of"                 # on the "body" empty: the item's key
KEY = "fr_float_key"               # on the scene: the sea and the settings the film was worked out for
COST = "fr_float_cost"             # on the scene: what the keys cost (json)
WET_MAX = 20                       # more things than this: no foam and no wet band
KEY_BYTES = 72                     # one key in the file (Blender's BezTriple)
PERSON_NO = "A person does not float here: pick a thing"
DEEP = 60.0                        # m under the water where there is no ground (a quay's water)

_STATE = {"busy": 0, "sig": {}, "members": {}}
_BODY: dict = {}                   # fingerprint -> Body or its fault (str)
_LIE: dict = {}                    # (spec, way up) -> (Sim-less) how it lies
_SEA: dict = {}                    # key -> floaters.Sea


# =============================================================================
# what floats
# =============================================================================

def settings(scene):
    return scene.fresing.floating


def items(scene) -> list:
    """The rows whose thing is there."""
    here = scene.objects
    return [it for it in settings(scene).items if it.obj is not None and here.get(it.obj.name) == it.obj]


def _up(ob):
    """What carries ``ob`` in the structure; for a library part fixed to a machine the part it is fixed to (0859a)."""
    from . import build
    p = build.logical_parent(ob) if ob.get(build.PROP_KIND) in build.MODEL_KINDS else ob.parent
    return p if p is not None else build.held_on(ob)


def item_of(scene, ob):
    """The row of ``ob`` or of the thing it belongs to, or None."""
    its = {it.obj: it for it in items(scene)}
    if not its:
        return None
    p = ob
    while p is not None:
        if p in its:
            return its[p]
        p = _up(p)
    return None


def name_of(ob) -> str:
    from . import build
    return str(ob.get(build.PROP_NAME, ob.name))


def body_empty(it):
    """The empty at the thing's centre of gravity, or None."""
    con = it.obj.constraints.get(CON) if it.obj is not None else None
    t = con.target if con is not None else None
    return t.parent if t is not None and t.parent is not None and t.parent.get(TAG) == "body" else None


def floating(ob) -> bool:
    """``ob`` itself is held by the water now (not what hangs under it)."""
    con = ob.constraints.get(CON)
    return con is not None and not con.mute and con.influence > 0.5


def names(scene) -> set:
    """The things' names (the hull foam leaves them out, ``surroundings._still_names``)."""
    return {it.obj.name for it in items(scene)}


def targets(context) -> tuple:
    """(what Let it float would take: the selected things; why nothing)."""
    from . import build, ground_drag, place
    scene = context.scene
    out, person = [], False
    for ob in context.selected_objects:
        p = ground_drag._top_prop(ob)
        if p is not None and p not in out:
            if p.get("fr_prop") == "PERSON":
                person = True
            else:
                out.append(p)
    for ob in place.movers(context):
        if ob not in out and ob.name in scene.objects:
            out.append(ob)
    chosen = {o.name for o in out}

    def inside(ob):
        p = _up(ob)
        while p is not None:
            if p.name in chosen:
                return True
            p = _up(p)
        return False
    out = [o for o in out if not inside(o)]
    if out:
        return out, ""
    return [], PERSON_NO if person else "Select a part, a sub-assembly or a prop first: click it in the view"


# =============================================================================
# places
# =============================================================================

def own_world(ob, ship: bool = True) -> Matrix:
    """Where ``ob`` is when the water does not hold it: its own place with its joints, a crane's hook and the ship.
    ``ship`` False: where it would be with the ship lying still."""
    from . import build, vessel_motion
    if ship and ob.constraints.get(CON) is None:
        return ob.matrix_world.copy()
    W = ob.matrix_basis.copy()
    if ob.parent is not None:
        P = ob.parent.matrix_world
        W = (P if ship else vessel_motion.moved(ob.parent).inverted() @ P) @ ob.matrix_parent_inverse @ W
    for con in ob.constraints:
        if con.type == "CHILD_OF" and con.target is not None and not con.mute and con.influence > 0.0 and (
                ship or con.name not in vessel_motion.CONSTRAINTS):
            T = con.target.matrix_world
            if con.name == build.HOLD and not ship:         # (fixed to a machine's part, which rides on the ship: 0859a)
                T = vessel_motion.moved(con.target).inverted() @ T
            W = T @ con.inverse_matrix @ W
    return W


def start_world(it) -> Matrix:
    """Where the thing is put in: lying in the water it does not follow the ship; in a crane it does."""
    return own_world(it.obj, ship=it.start == "RELEASE")


def added(ob) -> Matrix | None:
    """What the water adds to the place ``ob`` has on a still sea, not lifted (``vessel_motion.moved``): None when the
    water does not hold it."""
    if not floating(ob):
        return None
    from . import build, vessel_motion
    rest = ob.matrix_basis.copy()
    P, on = ob.parent, build.held_on(ob)
    if P is not None:
        rest = vessel_motion.moved(P).inverted() @ P.matrix_world @ ob.matrix_parent_inverse @ rest
    elif on is not None:
        rest = vessel_motion.moved(on).inverted() @ on.matrix_world @ ob.constraints[build.HOLD].inverse_matrix @ rest
    return ob.constraints[CON].target.matrix_world @ rest.inverted()


def _rigid(M) -> np.ndarray:
    """(4, 4) without scale: the turn and the place."""
    M = Matrix(M)
    out = np.eye(4)
    out[:3, :3] = np.array(M.to_quaternion().to_matrix(), float)
    out[:3, 3] = M.translation
    return out


def _owners(scene, ob) -> list:
    """The objects that carry the thing: itself, and what a joint from outside holds of it."""
    from . import build, vessel_motion
    if ob.get(build.PROP_KIND) not in build.MODEL_KINDS:
        return [ob]
    got = vessel_motion._still_owners(scene, {ob.name: "STILL"})
    rest = [bpy.data.objects[n] for n in got if n != ob.name]
    return [ob, *[o for o in rest if o.constraints.get("FR multi hang") is None]]


# =============================================================================
# the water
# =============================================================================

def sea_object():
    from . import vessel_motion
    return vessel_motion._sea_object()


def seconds(scene, frame: float | None = None) -> float:
    """The sea's clock at a frame (its Scene Time)."""
    f = scene.frame_current_final if frame is None else frame
    return float(f) * scene.render.fps_base / scene.render.fps


def _drawn(scene):
    from . import surroundings, vessel_motion
    s = scene.fresing
    if s.env_detail != "DETAILED":
        return sea_core.as_drawn(())
    spec = surroundings.sea_spec(s)
    if spec is not None:
        d = sea_core.drawn(spec)
        rows, lam, depth, current = d.rows, d.lam, d.depth, d.current
    else:
        rows, lam = surroundings.own_waves(s)
        rows, depth, current = list(rows) + list(vessel_motion.swell_rows(s)), 0.0, (0.0, 0.0)
    if not s.sea_moving:                             # (the waves stand still: so does the water)
        rows, current = [(*r[:5], 0.0) for r in rows], (0.0, 0.0)
    return sea_core.as_drawn(rows, lam, depth, current)


def _wind(scene) -> tuple:
    from . import surroundings
    bft, toward = surroundings.sea_wind(scene.fresing)
    v = sea_core.bft_to_ms(bft)
    return v * math.cos(math.radians(toward)), v * math.sin(math.radians(toward))


def _floor(scene, sea_ob):
    """The ground under the water in the sea's coordinates: the terrain where there is one, else the seabed."""
    from . import surroundings
    o = sea_ob.matrix_world.translation
    bed = surroundings.seabed_z(scene)
    flat = (bed - o.z) if bed is not None else -DEEP
    t = surroundings._terrain(scene)
    if t is None:
        return flat, f"{flat:.3f}"
    x0, y0, x1, y1 = t.rect

    def height(x, y):
        x, y = np.asarray(x, float) + o.x, np.asarray(y, float) + o.y
        z = np.full(np.broadcast(x, y).shape, flat)
        inside = (x > x0) & (x < x1) & (y > y0) & (y < y1)
        if t.outline is not None:
            inside &= t.inside(x, y)
        if inside.any():
            z[inside] = np.maximum(t.height(x[inside], y[inside]) - o.z, flat)
        return z
    return height, f"terrain {t.version} {flat:.3f}"


def _ahead(scene) -> np.ndarray:
    """(x, y) m/s: how the water runs past a vessel that sails (the film stands still with her)."""
    from . import vessel_work
    kn = vessel_work.speed_now(scene)
    return np.array([-vessel_work._bow_sign(scene) * kn * 0.514444, 0.0])


def sea_key(scene) -> str:
    """All that decides how the water moves."""
    ob = sea_object()
    if ob is None:
        return ""
    d = _drawn(scene)
    import hashlib
    return hashlib.md5(repr((d.rows, d.lam, d.depth, d.current, [round(v, 4) for v in _wind(scene)],
                             _floor(scene, ob)[1], [round(float(v), 4) for v in ob.matrix_world.translation],
                             [round(float(v), 4) for v in _ahead(scene)])).encode()).hexdigest()[:12]


def _water(scene):
    """(``floaters.Sea``, the sea's place) or None without a sea."""
    ob = sea_object()
    if ob is None:
        return None
    k = sea_key(scene)
    if k not in _SEA:
        _SEA.clear()
        _SEA[k] = core.Sea(_drawn(scene), wind=_wind(scene), floor=_floor(scene, ob)[0])
    return _SEA[k], np.array(ob.matrix_world.translation, float)


# =============================================================================
# the thing
# =============================================================================

def _parts(scene, ob) -> list:
    from . import build, logic
    if ob.get(build.PROP_KIND) == "part":
        return [ob]
    return [o for o in logic.descendants(ob, logic.cached_tree(scene))
            if o.get(build.PROP_KIND) == "part" and not o.get(build.PROP_EXCLUDED) and o.type == "MESH"]


def _arrays(me) -> tuple:
    me.calc_loop_triangles()
    t = np.zeros(len(me.loop_triangles) * 3, np.int64)
    me.loop_triangles.foreach_get("vertices", t)
    p = np.zeros(len(me.vertices) * 3)
    me.vertices.foreach_get("co", p)
    return p.reshape(-1, 3), t.reshape(-1, 3)


def shapes(scene, ob) -> list:
    """[(points in the thing's own axes, triangles, material key)]"""
    from . import lifting, logic
    A = np.linalg.inv(_rigid(own_world(ob)))
    out = []
    if ob.get("fr_prop"):
        P, T = _arrays(ob.data)
        W = A @ np.array(own_world(ob), float)
        lod = ob.data.attributes.get("fr_lod")
        if lod is not None and lod.domain == "FACE":                # both levels of detail: the near one
            v = np.zeros(len(ob.data.polygons), np.int32)
            lod.data.foreach_get("value", v)
            tri = np.zeros(len(T), np.int32)
            ob.data.loop_triangles.foreach_get("polygon_index", tri)
            T = T[v[tri] != 2]
        return [(P @ W[:3, :3].T + W[:3, 3], T, "")]
    own, here = own_world(ob), logic.world(ob).inverted()
    for o in _parts(scene, ob):
        # (as it stands to the thing now: what floats keeps its shape)
        W = A @ np.array(own if o == ob else own @ here @ logic.world(o), float)
        P, T = _arrays(o.data)
        if len(T):
            out.append((P @ W[:3, :3].T + W[:3, 3], T, lifting._group_material(scene, o)[1]))
    return out


def _print(scene, ob) -> str:
    """What the thing's shape and material depend on – read in a moment."""
    from . import build, lifting
    if ob.get("fr_prop"):
        return f"{ob['fr_prop']} {ob.data.session_uid} {len(ob.data.vertices)} {[round(v, 5) for v in ob.scale]}"
    rows = []
    for o in _parts(scene, ob):
        rows.append((o.data.session_uid, len(o.data.vertices), lifting._group_material(scene, o)[1],
                     str(o.get(build.PROP_UID, ""))))
    import hashlib
    return hashlib.md5(repr((rows, [round(v, 5) for v in ob.matrix_basis.to_scale()])).encode()).hexdigest()


def body(scene, it):
    """The thing as a ``float_body.Body`` in its own axes, or a str: why it cannot float."""
    from ..core import lifting_load
    ob = it.obj
    typed = float(it.weight) if it.weight_mode == "TYPED" else None
    key = (_print(scene, ob), bool(it.watertight), typed)
    if key not in _BODY:
        if len(_BODY) > 400:
            _BODY.clear()
        try:
            got = shapes(scene, ob)
            kind = ob.get("fr_prop")
            if kind:
                P, T = got[0][0], got[0][1]
                used = P[T].reshape(-1, 3)
                _BODY[key] = body_core.of_prop(name_of(ob), kind, used.min(axis=0), used.max(axis=0), typed)
            else:
                parts = [body_core.Part(p, t, lifting_load.density_of(m)) for p, t, m in got]
                _BODY[key] = body_core.of_parts(name_of(ob), parts, typed, bool(it.watertight))
            core.Bodies([_BODY[key].spec()])                        # (its own refusals, in words)
        except ValueError as exc:
            _BODY[key] = str(exc)
    return _BODY[key]


def lies(scene, it):
    """How the thing lies: ``floaters.Lying`` of one body, or None."""
    b = body(scene, it)
    if isinstance(b, str):
        return None
    b_spec = b.spec()
    R = _rigid(start_world(it))[:3, :3] @ b.turn
    # (the way up is what counts: turned about the upright it lies the same)
    up = R[2]
    key = (repr({k: v for k, v in b_spec.items() if k != "name"}), tuple(np.round(up, 5)))    # (100 same pallets: once)
    if key not in _LIE:
        if len(_LIE) > 400:
            _LIE.clear()
        _LIE[key] = (R, core.lying(core.Bodies([b_spec]), R[None]))
    R0, lie = _LIE[key]
    turn = R @ R0.T                                                 # (about the upright)
    return core.Lying(np.einsum("ij,njk->nik", turn, lie.R), lie.z, lie.sinks, lie.wet, lie.draught, lie.freeboard,
                      lie.tilt)


def reach(b, lie) -> tuple:
    """(how deep its lowest point is under the still water, how high its highest is over it), of what is drawn."""
    c = np.array([(x, y, z) for x in (b.lo[0], b.hi[0]) for y in (b.lo[1], b.hi[1]) for z in (b.lo[2], b.hi[2])])
    h = (c - b.cog) @ (lie.R[0] @ b.turn.T)[2] + lie.z[0]
    return -float(h.min()), float(h.max())


def words(scene, it) -> tuple:
    """(how it lies, in words; a problem or not) for the panel."""
    from ..core import units_text as ut
    b = body(scene, it)
    if isinstance(b, str):
        return b, True
    lie = lies(scene, it)
    deep, high = reach(b, lie)
    text = body_core.words(bool(lie.sinks[0]), deep, high, float(lie.tilt[0]), lambda v: ut.m(v, 2))
    return text, bool(lie.sinks[0])


def cog_place(scene, it, t: float, water=None):
    """(place (3,), turn (3, 3) of the thing's own axes) of the centre of gravity in the world: lying on the water at
    time ``t`` where the thing stands. None without a sea or a body."""
    w, b = water or _water(scene), body(scene, it)
    if w is None or isinstance(b, str):
        return None
    sea, at = w
    lie = lies(scene, it)
    A = _rigid(start_world(it))
    xy = (A[:3, :3] @ b.cog + A[:3, 3])[:2] - at[:2]
    h = float(sea.surface(xy[:1], xy[1:], t, sea.soften(np.sort(b.size)[None, 1:]))[0][0])
    R = lie.R[0]
    P = np.array([xy[0], xy[1], lie.z[0] + h])
    if lie.sinks[0]:
        P[2] = lie.z[0] + min(h, 0.0)
    if sea.floor is not None:                                       # aground: on the ground, not in it
        c = np.array([(x, y, z) for x in (-0.5, 0.5) for y in (-0.5, 0.5) for z in (-0.5, 0.5)]) * b.size
        q = (c - b.turn.T @ (b.cog - b.mid)) @ R.T + P
        up = np.nan_to_num(np.broadcast_to(sea.floor_at(q[:, 0], q[:, 1]), (8,)) - q[:, 2], nan=0.0).max()
        P[2] += max(float(up), 0.0)
    return P + at, R @ b.turn.T


# =============================================================================
# the rig
# =============================================================================

def _collection(scene):
    col = bpy.data.collections.get(COLLECTION)
    if col is None:
        col = bpy.data.collections.new(COLLECTION)
    if col.name not in scene.collection.children:
        scene.collection.children.link(col)
    return col


def _empty(scene, name: str, role: str, parent=None):
    ob = bpy.data.objects.new(name, None)
    ob[TAG] = role
    _collection(scene).objects.link(ob)
    ob.empty_display_size = 0.3
    ob.hide_render = ob.hide_select = True
    ob.rotation_mode = "QUATERNION"
    ob.parent = parent
    ob.matrix_parent_inverse = Matrix.Identity(4)
    return ob


def _constrain(ob, target) -> None:
    from . import vessel_motion
    con = ob.constraints.get(CON)
    if con is None:
        con = ob.constraints.new("COPY_TRANSFORMS")
        con.name = CON
        con.show_expanded = False
    if con.target != target:
        con.target = target
    vessel_motion._put_in_order(ob)


def _new_key(scene) -> str:
    used = {it.key for it in settings(scene).items}
    n = 1
    while str(n) in used:
        n += 1
    return str(n)


def _rig(scene, it) -> None:
    """The empties and constraints of one thing, made or put right."""
    ob = it.obj
    cog = body_empty(it)
    if cog is not None and cog.get(OF) != it.key:                    # (a copy of a floating thing)
        cog = None
    if cog is None:
        cog = _empty(scene, f"FR float {name_of(ob)}", "body")
        cog[OF] = it.key
    b = body(scene, it)
    A = _rigid(own_world(ob))
    to_cog = np.eye(4)
    if not isinstance(b, str):
        to_cog[:3, 3] = -b.cog
    owners = _owners(scene, ob)
    from . import logic
    own, here = own_world(ob), logic.world(ob).inverted()
    have = {p.get("fr_float_ob"): p for p in cog.children if p.get(TAG) == "place"}
    for o in owners:
        p = have.pop(o.name, None) or _empty(scene, f"FR float place {name_of(o)}", "place", cog)
        p["fr_float_ob"] = o.name
        W = own if o == ob else own @ here @ logic.world(o)
        M = Matrix((to_cog @ np.linalg.inv(A) @ np.array(W, float)).tolist())
        if any(abs(M[i][j] - p.matrix_basis[i][j]) > 1e-5 for i in range(3) for j in range(4)):
            p.matrix_basis = M
        _constrain(o, p)
        con = o.constraints[CON]
        want = 1.0 if it.start == "WATER" and not isinstance(b, str) and sea_object() is not None else 0.0
        if con.driver_remove("influence") or con.influence != want:
            con.influence = want
    for p in have.values():
        _drop_place(p)


def _drop_place(p) -> None:
    ob = bpy.data.objects.get(p.get("fr_float_ob", ""))
    if ob is not None and ob.constraints.get(CON) is not None and ob.constraints[CON].target == p:
        _drop_con(ob)
    bpy.data.objects.remove(p)


def _drop_con(ob) -> None:
    con = ob.constraints.get(CON)
    if con is not None:
        con.driver_remove("influence")
        ob.constraints.remove(con)


def sync(scene) -> None:
    """The things, their rigs and their wet parts put right (a button, a setting, a new sea, a model update)."""
    fl = settings(scene)
    if not len(fl.items) and bpy.data.collections.get(COLLECTION) is None:
        return
    from . import animation, float_wet
    _STATE["busy"] += 1
    try:
        here = {o.name for o in scene.objects}
        for i in reversed(range(len(fl.items))):
            it = fl.items[i]
            if it.obj is None or it.obj.name not in here:
                fl.items.remove(i)
        built = bool(scene.fresing.anim_baked)
        keys = {it.key for it in fl.items}
        mine = {it.obj.name: it.key for it in fl.items}
        for ob in scene.objects:                                     # a copy, or a thing that floats no more
            con = ob.constraints.get(CON)
            if con is not None:
                t = con.target
                k = t.parent.get(OF) if t is not None and t.parent is not None else None
                if k not in keys or t.get("fr_float_ob") != ob.name and mine.get(ob.name) != k:
                    _drop_con(ob)
        if not built:
            for it in fl.items:
                _rig(scene, it)
        col = bpy.data.collections.get(COLLECTION)
        for ob in [o for o in col.objects if o.get(TAG) == "body"] if col is not None else []:
            if ob.get(OF) not in keys:
                for c in list(ob.children):
                    if c.get(TAG) == "place":
                        _drop_place(c)
                    else:
                        float_wet.remove(c)
                bpy.data.objects.remove(ob)
        bpy.context.view_layer.update()
        if not built:
            _live(scene, force=True)
            bpy.context.view_layer.update()
        float_wet.sync(scene)
        if col is not None and not len(col.objects):
            bpy.data.collections.remove(col)
        _STATE["sig"][scene.name] = _signature(scene)
        _STATE["members"][scene.name] = _members(scene)
        if built and not animation._BAKING[0]:
            _ask_build(scene)
    finally:
        _STATE["busy"] -= 1


def add(scene, objs, **values) -> list:
    """These things float from now on; returns their rows' numbers."""
    from . import build
    fl = settings(scene)
    out = []
    _STATE["busy"] += 1                                             # (the settings' own updates wait for ``sync``)
    for ob in objs:
        i = next((i for i, it in enumerate(fl.items) if it.obj == ob), -1)
        if i < 0:
            key = _new_key(scene)
            it = fl.items.add()
            it.key = key
            it.obj = ob
            it.name = name_of(ob)
            if ob.get(build.PROP_KIND) in build.MODEL_KINDS:
                it.uid = str(ob.get(build.PROP_UID, ob.name))
            i = len(fl.items) - 1
            b = body(scene, it)
            it.weight = b.mass if not isinstance(b, str) else 100.0
        for k, v in values.items():
            setattr(fl.items[i], k, v)
        out.append(i)
    if out:
        fl.index = out[-1]
    _STATE["busy"] -= 1
    if any(fl.items[i].uid for i in out):
        _hull_foam(scene)
    sync(scene)
    return out


def _hull_foam(scene) -> None:
    """The sea's own foam round the hull is measured again: a part that floats by itself is no longer the hull's."""
    from . import surroundings
    try:
        surroundings.outline_again(scene)
    except Exception as exc:  # noqa: BLE001 - the foam round the hull never stops a thing from floating
        print("Fresing Render: the foam round the hull was not measured again:", exc)


def remove(scene, objs) -> int:
    fl = settings(scene)
    n, parts = 0, False
    for i in reversed(range(len(fl.items))):
        if fl.items[i].obj in objs:
            parts = parts or bool(fl.items[i].uid)
            fl.items.remove(i)
            n += 1
    fl.index = max(0, min(fl.index, len(fl.items) - 1))
    sync(scene)
    if parts:
        _hull_foam(scene)
    return n


# =============================================================================
# before Build: it lies on the water of the frame shown
# =============================================================================

def _put(ob, P, R) -> bool:
    q = Matrix(np.asarray(R).tolist()).to_quaternion()
    if (ob.location - Matrix.Translation(P).translation).length > 1e-6 or ob.rotation_quaternion.rotation_difference(q).angle > 1e-6:
        ob.location = P
        ob.rotation_quaternion = q
        return True
    return False


def _live(scene, t: float | None = None, force: bool = False) -> bool:
    if scene.fresing.anim_baked:
        return False
    t = seconds(scene) if t is None else t
    done, water = False, _water(scene)
    for it in items(scene):
        cog = body_empty(it)
        if cog is None:
            continue
        if it.start != "WATER":
            b = body(scene, it)
            A = _rigid(own_world(it.obj))
            got = (A[:3, :3] @ (b.cog if not isinstance(b, str) else np.zeros(3)) + A[:3, 3], A[:3, :3])
        else:
            got = cog_place(scene, it, t, water) if water is not None else None
        if got is not None:
            done |= _put(cog, *got)
    return done


def _members(scene) -> tuple:
    # The count catches copies. A deletion and an addition in the same update
    # can leave it unchanged, so also track which floating rigs still have owners.
    return len(scene.objects), tuple(it.key for it in items(scene))


def _signature(scene) -> tuple:
    """What moves the things before Build: their own places."""
    out = []
    for it in settings(scene).items:
        ob = it.obj
        if ob is None:
            out.append(None)
            continue
        out.append(tuple(round(v, 5) for row in start_world(it) for v in row))
    return tuple(out)


def _idle(scene) -> bool:
    if scene is None or getattr(scene, "fresing", None) is None or _STATE["busy"]:
        return True
    try:
        if not len(scene.fresing.floating.items):
            return True
    except AttributeError:
        return True
    from . import flex, live_made, vessel_motion
    return flex.undoing() or live_made.undoing() or vessel_motion._STATE["resting"] > 0


@persistent
def _on_depsgraph(scene, _depsgraph=None):
    """A thing was moved or turned: it lies in the water at its new place."""
    if _idle(scene):
        return
    try:
        members = _members(scene)
        if members != _STATE["members"].get(scene.name):
            _STATE["members"][scene.name] = members
            _later()
        if scene.fresing.anim_baked:
            return
        sig = _signature(scene)
        if sig == _STATE["sig"].get(scene.name):
            return
        _STATE["sig"][scene.name] = sig
        if _live(scene):
            _redraw_soon()
    except (AttributeError, ReferenceError):
        return


@persistent
def _on_frame(scene, _depsgraph=None):
    """The time line before Build: the things rise and fall with the water that is drawn."""
    if _idle(scene) or scene.fresing.anim_baked:
        return
    try:
        _live(scene)
    except ReferenceError:
        return


def _redraw_soon() -> None:
    if not bpy.app.background and not bpy.app.timers.is_registered(_redraw):
        bpy.app.timers.register(_redraw, first_interval=0.0)


def _redraw():
    try:
        bpy.context.view_layer.update()
        for w in bpy.context.window_manager.windows:
            for a in w.screen.areas:
                if a.type == "VIEW_3D":
                    a.tag_redraw()
    except (AttributeError, ReferenceError):
        pass
    return None


def _later() -> None:
    """Objects came or went: copies and gone things are looked after once this update is over."""
    if bpy.app.background:
        return
    if not bpy.app.timers.is_registered(_resync):
        bpy.app.timers.register(_resync, first_interval=0.05)


def _resync():
    """After an undo step was made (a thing deleted, a copy put down): only settings are written here, nothing is made or
    taken out – an undo would keep a pointer to it (task 0810). The next button, Build or save clears up (``sync``)."""
    for scene in bpy.data.scenes:
        _resync_scene(scene)
    return None


def _resync_scene(scene):
    if _idle(scene):
        return
    from . import decals, float_wet
    # Delete can unlink the object or clear the row's pointer altogether. The rig still
    # carries the row key in both cases. Keep it intact for Undo and hide only its wet parts.
    mine = {it.obj.name: it.key for it in items(scene)}
    alive = set(mine.values())
    for ob in scene.objects:
        if ob.get(TAG) == "body":
            gone = ob.get(OF) not in alive
            for c in float_wet.of(ob).values():
                if bool(c.get("fr_float_gone")) != gone:
                    c["fr_float_gone"] = gone
                    # An unlinked owner can still feed the visibility drivers.
                    # If Blender removed it altogether, set the flags directly too.
                    c[decals.PROP_OFF] = int(gone)
                    c.hide_viewport = c.hide_render = gone
        con = ob.constraints.get(CON)
        if con is not None and ob.name not in mine and (con.target is None or con.target.get("fr_float_ob") != ob.name):
            _drop_con(ob)


# =============================================================================
# Build
# =============================================================================

def release_frame(scene, it) -> int:
    return 1 + int(round(max(0.0, it.release) * scene.render.fps / scene.render.fps_base))


def _build_key(scene) -> str:
    rows = [(it.key, it.start, round(it.release, 4), round(it.line, 4), it.weight_mode, bool(it.watertight),
             round(it.weight, 3) if it.weight_mode == "TYPED" else 0.0,
             [round(v, 5) for r in it.obj.matrix_basis for v in r] if it.obj.animation_data is None or
             it.obj.animation_data.action is None else 0) for it in items(scene)]
    from . import float_hits
    return json.dumps([sea_key(scene), rows, float_hits.settings_key(scene)])


def _tie(it, b, xy, wind) -> dict | None:
    """The line that keeps it near its place: from the end that looks into the wind to a point on the water there."""
    if it.line <= 0.0:
        return None
    n = np.array(wind, float)
    n = -n / np.linalg.norm(n) if np.linalg.norm(n) > 0.1 else np.array([1.0, 0.0])
    return {"point": (xy[0] + n[0] * it.line, xy[1] + n[1] * it.line, 0.0), "length": float(it.line + b.size.max() / 2.0),
            "at": (0.0, 0.0, 0.0)}


class _Held:
    """The things that hang in a crane first: where they are at every moment until they are let go."""

    def __init__(self, rows, fps: float, ahead):
        self.rows, self.fps, self.ahead = rows, fps, ahead          # rows: (index, last frame, P (f, 3), R (f, 3, 3))
        self.end = max((r[1] for r in rows), default=0)

    def __call__(self, t):
        f = t * self.fps
        if f > self.end + 1e-6:
            return None
        out = []
        for i, last, P, R in self.rows:
            if f > last + 1e-6:
                continue
            x = min(max(f - 1.0, 0.0), len(P) - 1.0)
            a = min(int(x), len(P) - 2) if len(P) > 1 else 0
            c, s = min(a + 1, len(P) - 1), x - a
            q0, q1 = Matrix(R[a].tolist()).to_quaternion(), Matrix(R[c].tolist()).to_quaternion()
            v = (P[c] - P[a]) * self.fps
            d = R[a].T @ R[c]
            w = np.array([d[2, 1] - d[1, 2], d[0, 2] - d[2, 0], d[1, 0] - d[0, 1]]) / 2.0 * self.fps
            v[:2] -= self.ahead                                     # (measured in the water that runs past)
            out.append((i, P[a] * (1 - s) + P[c] * s, np.array(q0.slerp(q1, s).to_matrix(), float), v, w))
        if not out:
            return None
        idx, pos, R, vel, turn = zip(*out)
        return np.array(idx), np.array(pos), np.array(R), np.array(vel), np.array(turn)


def _work_out(scene, its, bodies, frames: int):
    """(P (frames, N, 3) world, R (frames, N, 3, 3) of the things' own axes, the hits ``floater_hits.Hits`` or None)."""
    from . import flex, float_hits
    s = scene.fresing
    sea, at = _water(scene)
    fps = scene.render.fps / scene.render.fps_base
    t0, ahead = seconds(scene, 1), _ahead(scene)
    xy, R0, specs = [], [], []
    for it, b in zip(its, bodies):
        A = _rigid(start_world(it))
        p = (A[:3, :3] @ b.cog + A[:3, 3] - at)[:2]
        xy.append(p)
        R0.append(A[:3, :3] @ b.turn)
        spec = b.spec()
        tie = _tie(it, b, p, _wind(scene)) if it.start == "WATER" else None
        if tie:
            spec["tie"] = tie
        specs.append(spec)
    hang = [(i, it) for i, it in enumerate(its) if it.start == "RELEASE"]
    rows = []
    around = float_hits.Around(scene, its) if s.float_bump else None
    follow = around.followed() if around is not None else []
    got = {}
    if hang or follow:                                              # (one pass through the film for both)
        last = min(max((release_frame(scene, it) for _i, it in hang), default=0) + 1, frames)
        last = max(frames if follow else last, 2)
        got = flex.read_places(scene, [*(it.obj for _i, it in hang), *follow], 1, last)
        for i, it in hang:
            M = got[it.obj.name]
            A = np.array([_rigid(Matrix(m.tolist())) for m in M])
            b = bodies[i]
            P = np.einsum("fij,j->fi", A[:, :3, :3], b.cog) + A[:, :3, 3] - at
            rows.append((i, min(release_frame(scene, it), frames), P, A[:, :3, :3] @ b.turn))
        scene.frame_set(1)
    ships = float_hits.waves(scene, frames, fps) if s.float_ship_waves else []
    if ships:
        sea = core.Sea(_drawn(scene), wind=_wind(scene), floor=_floor(scene, sea_object())[0], more=ships)
    sim = core.Sim(core.Bodies(specs), sea)
    s = sim.start(np.array(xy), R=np.array(R0), t=t0)
    held = _Held(rows, fps, ahead) if rows else None

    def hanging(t):
        out = np.zeros(len(its), bool)
        for i, last, _P, _R in rows:
            out[i] = t * fps <= last + 1e-6
        return out
    hits, runs = None, np.abs(ahead).max() > 0.0
    if around is not None:
        low, high = _heights(sea, sim.b, rows, t0)
        hits = hits_core.Hits(sim, around.obstacles(got, frames, fps, t0, at, xy, low, high, ahead,
                                                        [it.start != "RELEASE" for it in its]),
                              [float_hits.shape_of(scene, it, b) for it, b in zip(its, bodies)], flow=ahead,
                              held=hanging if rows else None)
    clock = [t0]

    def after(state, t):
        dt, clock[0] = t - clock[0], t
        if runs:
            state.pos[~hanging(t), :2] += ahead * dt
        if hits is not None:
            hits(state, t)
    if hits is None and not runs:
        after = None
    P, R = np.empty((frames, len(its), 3)), np.empty((frames, len(its), 3, 3))
    for f, st in enumerate(sim.frames(s, frames - 1, fps, t=t0, held=held, after=after)):
        P[f], R[f] = st.pos, st.R
    turn = np.array([b.turn for b in bodies])
    return P + at, np.einsum("fnij,nkj->fnik", R, turn), hits


def _heights(sea, b, rows, t0) -> tuple:
    """The heights over the still water (m) the things can reach: rising on the waves, let go from high up, sinking."""
    far = np.sqrt((b.size ** 2).sum(-1)) / 2.0 + np.sqrt((b.cg ** 2).sum(-1))
    wave = float(np.sqrt((sea.amp ** 2).sum() / 2.0)) * 3.0 + 0.5
    low, high = -2.0 * float(far.max()) - wave, 2.0 * float(far.max()) + wave
    if (b.mass > sea.rho * b.volume).any():
        low = min(low, -40.0)
    for i, _last, P, _R in rows:
        high = max(high, float(P[:, 2].max()) + float(far[i]) + 0.5)
    return low, high


def hit_notes(hits, rows_from: dict) -> list[str]:
    """What the user should know of a film's hits. ``rows_from``: body -> its name in the list."""
    out = []
    for a, b in sorted(hits.overlapping):
        out.append(f"'{a}' and '{b}' lie in each other at the start, so they pass through each other until they are "
                   "clear: move one of them")
    for i, (t, deep, names) in sorted(hits.squeezed.items()):
        between = " and ".join(f"'{n}'" for n in names)
        out.append(f"'{rows_from.get(i, hits.names[i])}' is squeezed at {t:.1f} s ({between}): there is {deep * 100.0:.0f} cm "
                   "too little room for it. Give the ship another line, or move it")
    return out


def _write(cog, P, R, first: int, jumps=()) -> int:
    """The keys of one thing from frame ``first`` on, one at each of ``jumps`` (frames of a hit); returns how many moments
    got one."""
    from . import animation
    q = body_core.quaternions(R)
    v = np.concatenate([P, q], axis=1)[first - 1:]
    frames = body_core.thin(v[:, :3], v[:, 3:], [j - first for j in jumps])
    m = body_core.slopes(v)
    third = np.diff(frames) / 3.0
    left, right = np.r_[1.0, third], np.r_[third, 1.0]
    cb = animation._channelbag(cog, "OBJECT")
    for c, (path, i) in enumerate([("location", 0), ("location", 1), ("location", 2),
                                   *(("rotation_quaternion", i) for i in range(4))]):
        rows = []
        for k, f in enumerate(frames):
            x, y, d = float(f + first), float(v[f, c]), float(m[f, c])
            rows.append((x, y, "BEZIER", "AUTO", ((x - left[k], y - d * left[k]), (x + right[k], y + d * right[k]))))
        animation._write(cb, path, i, rows)
    return len(frames)


def bake(scene, frames: int) -> list[str]:
    """Build: every thing's film as keys on its empty. Returns what the user should know."""
    if COST in scene:
        del scene[COST]
    its = items(scene)
    if not its:
        return []
    if sea_object() is None:
        return ["Nothing floats: there is no sea (5 Scene & Render > Background & surroundings)"]
    t0 = time.perf_counter()
    notes, here = [], scene.frame_current
    _STATE["busy"] += 1
    try:
        scene.frame_set(1)
        good, bodies = [], []
        for it in its:
            b = body(scene, it)
            if isinstance(b, str):
                notes.append(f"{b}: it does not float")
            else:
                good.append(it)
                bodies.append(b)
        if not good:
            return notes
        from . import swing
        with swing._quiet():
            try:
                P, R, hits = _work_out(scene, good, bodies, frames)
            except (ValueError, FloatingPointError) as exc:
                return [*notes, f"Nothing floats in this film: {exc}"]
        moments = 0
        for i, it in enumerate(good):
            first = release_frame(scene, it) if it.start == "RELEASE" else 1
            if first > frames:
                notes.append(f"'{it.name}' is let go after the end of the film: it does not float in it")
                continue
            moments += _write(body_empty(it), P[:, i], R[:, i], first, _hit_frames(scene, hits, i))
            if it.start == "RELEASE":
                _take_over(scene, it, first)
        _STATE["meets"] = hits is not None and any(o.path is not None for o in hits.obstacles)
        if hits is not None:
            notes += hit_notes(hits, {i: it.name for i, it in enumerate(good)})
        from . import float_wet
        float_wet.build(scene)
        scene[COST] = json.dumps({"things": len(good), "keys": moments, "bytes": moments * 7 * KEY_BYTES,
                                  "seconds": round(time.perf_counter() - t0, 1), "frames": frames})
        scene[KEY] = _build_key(scene)
    finally:
        scene.frame_set(here)
        _STATE["busy"] -= 1
    return notes


def _hit_frames(scene, hits, i: int) -> list:
    if hits is None:
        return []
    fps = scene.render.fps / scene.render.fps_base
    return sorted({int(round(t * fps)) for t, a, other, _v in hits.log if a == i or other == hits.names[i]})


def again(scene, frames: int) -> None:
    """The film worked out once more in the same Build: a vessel moves otherwise now (``vessel_sail.refine``, task 0839b),
    so what is let go from her leaves her at another height, and what she can hit meets her there."""
    if not any(it.start == "RELEASE" for it in items(scene)) and not _STATE.get("meets"):
        return
    after_clear(scene)
    bake(scene, frames)


def _take_over(scene, it, frame: int) -> None:
    """From ``frame`` on the water holds it: a driver on the constraint (it works with scripts off)."""
    cog = body_empty(it)
    for p in cog.children:
        ob = bpy.data.objects.get(p.get("fr_float_ob", "")) if p.get(TAG) == "place" else None
        con = ob.constraints.get(CON) if ob is not None else None
        if con is not None:
            step_driver(con, "influence", frame)


def step_driver(owner, path: str, frame: int) -> None:
    owner.driver_remove(path)
    d = owner.driver_add(path).driver
    d.type = "SCRIPTED"
    d.expression = f"frame >= {int(frame)}"


def after_clear(scene) -> None:
    """Stop, or the next Build: the things lie on the water of the frame shown again."""
    fl = getattr(scene.fresing, "floating", None)
    if fl is None or not len(fl.items):
        return
    for k in (COST, KEY):
        if k in scene:
            del scene[k]
    sync(scene)


def cost(scene) -> dict:
    try:
        return json.loads(scene.get(COST, "{}"))
    except ValueError:
        return {}


def weight_says(it) -> str:
    """Where a worked-out weight comes from, in a few words."""
    from ..core import float_body
    known = float_body.PROPS.get(it.obj.get("fr_prop", "")) if it.obj is not None else None
    return known.says if known is not None and known.says else "from its size and material"


def cost_words(scene) -> str:
    """"3 things: 420 keys, 60 kB in the project (worked out in 1.2 s)"."""
    from ..core.words import plural
    c = cost(scene)
    if not c:
        return ""
    kb = c["bytes"] / 1000.0
    size = f"{kb / 1000.0:.1f} MB" if kb >= 1000.0 else f"{max(kb, 1.0):.0f} kB"
    return f"{plural(c['things'], 'thing')}: {c['keys'] * 7:,} keys, {size} in the project (worked out in {c['seconds']:.1f} s)"


def _ask_build(scene) -> None:
    from . import animation
    if not scene.get(animation.STALE):
        scene[animation.STALE] = True


def stale(scene) -> bool:
    """A built film whose sea or things changed since."""
    if not scene.fresing.anim_baked or not items(scene):
        return False
    return scene.get(KEY, "") != _build_key(scene)


def changed(scene) -> None:
    """The sea was made again or a setting changed (``vessel_motion.follow`` / ``after_surroundings``)."""
    if _STATE["busy"] or not len(settings(scene).items):
        return
    from . import animation
    if animation._BAKING[0]:
        return
    if scene.fresing.anim_baked:
        from . import float_wet
        float_wet.sync(scene)
        if stale(scene):
            _ask_build(scene)
    else:
        sync(scene)


def after_model_update(scene, mapping: dict, notes: list) -> None:
    """Model update (reimport): the rows follow their new parts."""
    from . import states
    fl = settings(scene)
    if not len(fl.items):
        return
    by = None
    for i in reversed(range(len(fl.items))):
        it = fl.items[i]
        if not it.uid:
            continue
        new = mapping.get(it.uid, it.uid)
        if new.startswith("gone:"):
            notes.append(f"Let it float: '{it.name}' is not in the new model, so it is off the list "
                         "(5 Scene & Render > Let it float)")
            fl.items.remove(i)
            continue
        by = states.by_uid(scene) if by is None else by
        it.uid = new
        if by.get(new) is not None:
            it.obj = by[new]
    _BODY.clear()
    sync(scene)


@persistent
def _on_load(_dummy=None):
    from . import float_hits
    for d in (_BODY, _LIE, _SEA, _STATE["sig"], _STATE["members"]):
        d.clear()
    float_hits.forget()


def register() -> None:
    from . import live_made
    live_made.draw_again_after_undo(_resync_scene)
    h = bpy.app.handlers
    for lst, fn in ((h.depsgraph_update_post, _on_depsgraph), (h.frame_change_pre, _on_frame), (h.load_post, _on_load)):
        if fn not in lst:
            lst.append(fn)


def unregister() -> None:
    h = bpy.app.handlers
    for lst, fn in ((h.depsgraph_update_post, _on_depsgraph), (h.frame_change_pre, _on_frame), (h.load_post, _on_load)):
        while fn in lst:
            lst.remove(fn)
    for fn in (_redraw, _resync):
        if bpy.app.timers.is_registered(fn):
            bpy.app.timers.unregister(fn)
