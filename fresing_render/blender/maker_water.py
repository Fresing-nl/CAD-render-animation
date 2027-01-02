"""Water on the terrain in the scene (task 0631b; designed in prep 0631, ``tasks/0631_prep/DESIGN.md`` §3.3, 4–6). The
numbers live in ``core/water.py`` (``tasks/0631/WATER-API.md``); this file draws them.

**Objects.** One object per water body ("FR water pond 1", tag ``TAG`` = the body's id) in the collection "FR terrain
water" (tag ``COLL_TAG``), a child of the terrain's collection – so the terrain's visibility is the water's too. No
``fr_kind`` and no ``fr_env``: the part walks (clash check, Structure, Place the machine, the sorting, the web 3D page)
never meet them, and another background never removes them. Unselectable. The mesh is ``water.surface_mesh`` in world
coordinates (the object stands at the origin: the sea's shader reads the waves at its Object coordinates), with the
point attributes ``fr_depth`` (m of water) and, on a river, ``fr_flow`` – written **in place** (``clear_geometry`` +
``foreach_set``: no new datablock after an undo step, CLAUDE.md 8 / task 0682).

**The material** is the sea's own (``surroundings._water_material`` – one sea, 0646) fed with the body's own small waves
(``water.spec_of``: the wind sea over its fetch, a river's current; ``ROWS`` rows), taken over as the body's own (renamed
"FR water · <id>", its ``fr_env`` taken off so the sea never reuses it) plus a small **depth layer** of 0631's own
(``DEPTH``: lighter and browner where shallow) until the Sea lane's see-through by depth (0646 W3) reads the same
``fr_depth``. Made again only when what it was made from changes (``MAT_KEY``: the rows rounded) – a lake grown by a
stroke keeps its material while its waves stay the same.

**The wet band.** The terrain tiles get a point attribute ``WET`` = ``fr_wet`` (0 dry … 1 wet) from
``water.bank_height``: wet from under the water up to ``water.STILL_BAND`` above still water, up to the sea's set-up + R2
(``water.shore``) at the sea's shore, fading out over ``FADE`` above it. A tile without it is dry (an Attribute node reads
0 where there is none) – so the attribute holds the wetness, not the height. The terrain's material reads it before
its one shader (``ground_looks.material``: darker, smoother) – no extra closure.

**When it is drawn.** ``refresh`` = ``water.sync`` (cached by the terrain's version: 0 ms when nothing changed), then only
the bodies that changed are written, and only the tiles whose wetness changed. It runs:

- from ``maker_terrain.AFTER_UPDATE`` (``on_tiles``) – the pad, Grow, hills, a stamp change; **during a brush stroke**
  only a note is taken when the dab's tiles meet a body (most dabs: nothing), and the water follows at the stroke's end
  (``stroke_end`` in ``ops_maker_terrain.STROKE_END``, inside the stroke's undo step);
- from the changes 0631c's Water step makes (``add`` / ``move`` / ``remove``, ``refresh`` after a level typed …), before
  their undo step.

**Saving – the project stays small.** ``save_pre`` empties every water mesh (derived), ``save_post`` writes them again;
``load_post`` writes them from the terrain read back (in place: no new datablock). ``undo_post`` / ``redo_post`` only drop
what was kept: the meshes and the tiles' wetness come back with the undo step (each change wrote them before its step).
Nothing here is a Python driver: the waves' time is the sea's simple-expression driver (scripts off).
"""

from __future__ import annotations

import dataclasses
import hashlib
import math
import time

import bpy
import numpy as np
from bpy.app.handlers import persistent

from ..core import falls
from ..core import sea as S
from ..core import terrain as T
from ..core import water as W
from . import maker_terrain as MT

COLL = "FR terrain water"
COLL_TAG = "fr_terrain_waters"   # on the water collection (a child of the terrain's collection)
TAG = "fr_terrain_water"         # on each water object: its body's id
MAT_TAG = "fr_water_body"        # on a body's material: its body's id
MAT_KEY = "fr_water_key"         # on a body's material: what it was made from (``_mat_key``)
PREFIX = "FR water "
WET = "fr_wet"                   # on the terrain tiles: 0 dry … 1 wet (the ground's look groups read it)
DEPTH = "FR water depth"         # the depth layer's first node in a body's material
ROWS = 16                        # the body's own waves: 16 rows (64 cost 3.8 s to build, prep 0631 §4)
FADE = 0.10                      # m: the wet band fades out over this much above its top
SEA_REACH = 30.0                 # m: at most this far up a beach the sea's run-up wets (1:50 and a 0.6 m band)
CALM_WIND = 2.0                  # Beaufort of the small waters' waves when the weather is off (a light breeze)
SHALLOW = 0.6                    # m: water shallower than this shows the bed's brown-green (the depth layer)
BED = (0.11, 0.10, 0.06)         # the shallow water's colour over its bed (linear)

HOLES: list = []                 # task 0862b: fn(scene, body) -> rects its mesh leaves out (moving water lies there)
CHANGED: list = []               # task 0862b: fn(scene, ids): these bodies were written again, changed or gone

TIMES: dict = {}                 # the last operations' times (s) – tests and the measurements read them
STATS = {"bodies": 0, "tiles": 0, "materials": 0}     # what the last ``refresh`` wrote (tests)

_SYNC: dict = {}                 # terrain collection pointer -> ``water.sync``'s cache
_DRAWN: dict = {}                # terrain collection pointer -> {body id: (the ``Body`` last written, its cuts)}
_WETS: dict = {}                 # terrain collection pointer -> {tile id: the wetness last written (float32, flat)}
_SHORE: dict = {}                # terrain collection pointer -> (key, Shore | None)
_PENDING: set = set()            # terrain collection pointers: a stroke's dab met water – drawn at the stroke's end
WET_ALSO: list = []              # task 0873a: hooks fn(scene, t) -> None or 0 … 1 per point: wet for another reason (a beach
#                                  the tide has just left)
_EMPTIED: list = []              # scene names whose water save_pre emptied
_WAITING: set = set()            # scene names whose water could not be written (a read while the page draws)
CUTS: list = []                  # fn(scene, terrain, water, new) -> {body id: (hole …)}: pieces of a body's mesh that
#                                  something else draws (task 0850a: a waterfall, ``core/falls.cut_mesh``)
CLEARED: list = []               # fn(): a terrain was taken away (its children's orphans go too)
DRIFTS: list = []                # fn(scene, terrain, water) -> {river id: m/s}: the calm water between its falls runs so
LOOKS: list = []                 # fn(material): what else the water of a river with falls (``DRIFTS``) gets
AFTER_REFRESH: list = []         # fn(scene, terrain, water, new): draws it, once the bodies are written


# ---------------------------------------------------------------------------------------------------- finding things

def _key(coll) -> int:
    return coll.as_pointer()


def collection(scene, make: bool = False):
    """The scene's water collection (a child of the terrain's), or None; ``make`` makes it when there is a terrain."""
    tc = MT.collection(scene)
    if tc is None:
        return None
    for c in tc.children:
        if c.get(COLL_TAG):
            return c
    if not make:
        return None
    c = bpy.data.collections.new(COLL)
    c[COLL_TAG] = True
    tc.children.link(c)
    return c


def objects(scene) -> dict:
    """{body id: its water object} of the scene."""
    c = collection(scene)
    if c is None:
        return {}
    return {str(ob[TAG]): ob for ob in c.objects if ob.get(TAG) is not None}


def is_water(ob) -> bool:
    return ob is not None and ob.get(TAG) is not None


def forget() -> None:
    """Drop what was kept (a load, an undo): the next ``refresh`` works the water out and writes every body."""
    _SYNC.clear()
    _DRAWN.clear()
    _WETS.clear()
    _SHORE.clear()
    _PENDING.clear()


def water(scene) -> W.Water | None:
    """The scene's water as the terrain is now (``water.sync``, cached: 0 ms when nothing changed), or None."""
    t = MT.current(scene)
    if t is None:
        return None
    return W.sync(t, _SYNC.setdefault(_key(MT.collection(scene)), {}))


def warnings(scene) -> list:
    """Every body's warnings and those between bodies, in plain words ([] without a terrain)."""
    w = water(scene)
    return list(w.warnings) if w is not None else []


# ---------------------------------------------------------------------------------------------------- the wind

def wind(scene) -> tuple[float, float]:
    """(Beaufort, degrees from +x the wind blows towards) the small waters' waves follow: the weather's wind when
    Weather & time is on, else a light breeze (``CALM_WIND``) along the sea's own default direction."""
    wx = getattr(getattr(scene, "fresing", None), "weather", None)
    if wx is not None and getattr(wx, "enabled", False):
        try:
            from . import weather
            from ..core import weather as CW
            st = weather.state(scene)
            vx, vy = CW.wind_vector(st)
            return float(st.wind), math.degrees(math.atan2(vy, vx)) % 360.0
        except Exception:  # noqa: BLE001 – the waves never stop the water being drawn
            pass
    return CALM_WIND, float(S.DEFAULT_TOWARD)


# ---------------------------------------------------------------------------------------------------- the meshes

def _write_mesh(me, V: np.ndarray, F: np.ndarray, attrs: dict) -> None:
    """The body's mesh rewritten in place (CLAUDE.md 8, task 0682: never a new mesh after an undo step)."""
    me.clear_geometry()
    if not len(V) or not len(F):
        me.update()
        return
    me.vertices.add(len(V))
    me.attributes["position"].data.foreach_set("vector", np.ascontiguousarray(V, np.float32).reshape(-1))
    f = np.ascontiguousarray(F, np.int32).reshape(-1)
    me.loops.add(len(f))
    me.attributes[".corner_vert"].data.foreach_set("value", f)
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(0, len(f), 3, dtype=np.int32))
    me.update(calc_edges=True)
    for name, a in attrs.items():
        a = np.ascontiguousarray(a, np.float32)
        kind = "FLOAT" if a.ndim == 1 else "FLOAT2"
        at = me.attributes.get(name)
        if at is None or at.data_type != kind or at.domain != "POINT":
            if at is not None:
                me.attributes.remove(at)
            at = me.attributes.new(name, kind, "POINT")
        at.data.foreach_set("value" if kind == "FLOAT" else "vector", a.reshape(-1))
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))


def _cuts(scene, t, w, new: bool) -> dict:
    """{body id: the pieces of its mesh that something else draws (``CUTS``: the falls)}."""
    out: dict = {}
    for fn in CUTS:
        for bid, pieces in fn(scene, t, w, new).items():
            out[bid] = out.get(bid, ()) + tuple(pieces)
    return out


def cut_out(scene, bid: str) -> tuple:
    """The pieces (four corners each) a waterfall, weir or rapid draws in this water now: nobody else draws there."""
    t, w = MT.current(scene), water(scene)
    return _cuts(scene, t, w, False).get(bid, ()) if CUTS and t is not None and w is not None else ()


def _write_body(scene, t, b, ob, pieces=()) -> None:
    """The body's mesh, without what moving water covers (asked every time it is written: a river changed later has its
    hole again) and without the ``pieces`` its falls draw."""
    V, F, A = W.surface_mesh(t, b)
    rects = [r for fn in HOLES for r in fn(scene, b)]
    if rects:
        from ..core import moving_water
        F = moving_water.without(V, F, rects)
    for piece in pieces:
        V, F, A = falls.cut_mesh(V, F, A, piece)
    _write_mesh(ob.data, V, F, A)


def cut(scene, bid: str) -> bool:
    """One body's mesh written again as it is, because its holes changed (task 0862b). False: it is not drawn now."""
    w, ob = water(scene), objects(scene).get(bid)
    b = w.body(bid) if w is not None else None
    if b is None or ob is None:
        return False
    out = cut_out(scene, bid)
    _write_body(scene, MT.current(scene), b, ob, out)
    drawn = _DRAWN.setdefault(_key(MT.collection(scene)), {})
    drawn[bid] = (b, out, *drawn.get(bid, ())[2:])
    return True


def _new_object(coll, bid: str):
    me = bpy.data.meshes.new(PREFIX + bid)
    ob = bpy.data.objects.new(PREFIX + bid, me)
    ob[TAG] = bid
    ob.hide_select = True
    coll.objects.link(ob)
    return ob


# ---------------------------------------------------------------------------------------------------- the material

def _rows(body, stamp, scene, step, drift: float | None = None) -> tuple:
    bft, toward = wind(scene)
    spec = W.spec_of(body, stamp, bft, toward, step)
    if drift is not None:
        spec = dataclasses.replace(spec, current=(drift, spec.current[1]))
    return spec, S.sines(spec, ROWS), bft, toward


def _mat_key(rows, bft: float, toward: float, falls_too: bool = False, wear=None) -> str:
    """What a body's material is made from: its rows to 3 significant digits, the wind (a lake a little larger keeps
    its material while its waves are the same); ``wear`` = the water picked for it (task 1035i, ``water_look.wear``)."""
    vals = [f"{v:.3g}" for r in rows for v in r] + [f"{bft:.1f}", f"{toward:.0f}", str(ROWS), "d1", *(["f1"] if falls_too else [])]
    if wear is not None:
        from . import water_look
        vals.append(water_look.key(*wear))
    return hashlib.sha1(" ".join(vals).encode()).hexdigest()[:16]


def _depth_layer(mat) -> None:
    """Lighter and browner where shallow (``fr_depth`` < ``SHALLOW``): the sea's water mixed with a plain wet bed by
    depth – 0631's own until the Sea lane's see-through by depth (0646 W3) reads the same attribute."""
    nt = mat.node_tree
    if nt.nodes.get(DEPTH) is not None:
        return
    out = next((n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputMaterial" and n.is_active_output), None) \
        or next((n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputMaterial"), None)
    if out is None or not out.inputs["Surface"].links:
        return
    sea = out.inputs["Surface"].links[0].from_socket
    at = nt.nodes.new("ShaderNodeAttribute")
    at.name = DEPTH
    at.attribute_type = "GEOMETRY"
    at.attribute_name = "fr_depth"
    at.location = (out.location.x - 700, out.location.y - 300)
    rng = nt.nodes.new("ShaderNodeMapRange")
    rng.inputs["From Min"].default_value = 0.0
    rng.inputs["From Max"].default_value = SHALLOW
    rng.inputs["To Min"].default_value = 0.85
    rng.inputs["To Max"].default_value = 0.0
    rng.location = (out.location.x - 500, out.location.y - 300)
    nt.links.new(at.outputs["Fac"], rng.inputs["Value"])
    bed = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bed.inputs["Base Color"].default_value = (*BED, 1.0)
    bed.inputs["Roughness"].default_value = 0.06
    bed.inputs["IOR"].default_value = 1.333
    bed.location = (out.location.x - 500, out.location.y - 550)
    src = sea.node
    if "Normal" in src.inputs and src.inputs["Normal"].links:
        nt.links.new(src.inputs["Normal"].links[0].from_socket, bed.inputs["Normal"])
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.location = (out.location.x - 200, out.location.y - 200)
    nt.links.new(rng.outputs["Result"], mix.inputs[0])
    nt.links.new(sea, mix.inputs[1])
    nt.links.new(bed.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])


def _sea_tags_off(mat) -> None:
    """A body's material is its own: the sea's tags taken off, so the sea never takes it as a spare or by its name."""
    from . import surroundings as SU
    for k in [k for k in mat.keys() if k.startswith("fr_env") or k == SU.ORDER_KEY]:
        del mat[k]


def _material(scene, body, spec, rows, bft: float, toward: float, falls_too: bool = False, wear=None):
    """A new material for the body: the sea's water with its own rows, taken over, + the depth layer, or the water picked
    for it (``wear``, task 1035i)."""
    from . import surroundings as SU
    key = _mat_key(rows, bft, toward, falls_too, wear)
    t0 = time.perf_counter()
    sea = SU._water_material(scene, "WIND", False, True, (bft, toward), own=rows, spec_key="fresh " + key, spec=spec)
    mat = sea if not sea.users else sea.copy()
    _sea_tags_off(mat)
    mat.name = f"FR water · {body.id}"
    mat[MAT_TAG] = body.id
    mat[MAT_KEY] = key
    if wear is None:
        _depth_layer(mat)
    else:
        from . import water_look
        water_look.dress(mat, *wear, name=body.id)
    for fn in LOOKS if falls_too else ():
        fn(mat)
    mat.diffuse_color = (*(spec.colours or W.FRESH)[0], 1.0)
    TIMES["material"] = time.perf_counter() - t0
    STATS["materials"] += 1
    return mat


def _give_material(ob, mat) -> None:
    me = ob.data
    if len(me.materials) == 1 and me.materials[0] == mat:
        return
    old = [m for m in me.materials if m is not None]
    me.materials.clear()
    me.materials.append(mat)
    for m in old:
        if m != mat and m.users == 0 and m.get(MAT_TAG) is not None:
            bpy.data.materials.remove(m)
    want = f"FR water · {mat.get(MAT_TAG)}"
    if mat.name != want:                             # the old one held the name while the new one was made
        mat.name = want


# ---------------------------------------------------------------------------------------------------- the wet band

SEA_KINDS = ("SEA", "DECK", "QUAY")   # the backgrounds with a sea (core/surroundings.build: ``water_level``)


def sea_level(scene) -> float | None:
    """The sea's one still z when the background has a sea (``surroundings.waterline``), else None. Other backgrounds
    answer at once (``waterline`` looks through every object)."""
    if getattr(getattr(scene, "fresing", None), "background", None) not in SEA_KINDS:
        return None
    try:
        from . import surroundings as SU
        return _level(SU)
    except Exception:  # noqa: BLE001
        return None


def _level(SU) -> float | None:
    """The sea's z from its own numbers and its parents': right after a load, while the tiles are filled, Blender has not
    worked out where anything stands (every ``matrix_world`` is still at 0), and the ground beside a sea 6 m lower was
    written wet all over (task 0863c)."""
    for ob in bpy.data.objects:
        if ob.get(SU.TAG) == "sea":
            m, up = ob.matrix_basis.copy(), ob
            while up is not None:
                if len(up.constraints):
                    return float(ob.matrix_world.translation.z)
                if up.parent is not None:
                    m = up.parent.matrix_basis @ up.matrix_parent_inverse @ m
                up = up.parent
            return float(m.translation.z)
    return None


def _sea_spec(scene):
    from . import surroundings as SU
    spec = SU.sea_spec(scene.fresing)
    if spec is not None:
        return spec
    state = getattr(scene.fresing, "sea_state", "CALM")
    bft = float(S.STATES.get(state, 3.0))
    if state == "WIND":
        bft = float(getattr(getattr(scene.fresing, "sea", None), "beaufort", 3.0))
    hs, tp, gamma = S.wind_sea(bft)
    return S.Spec(hs=hs, tp=tp, gamma=gamma, wind_bft=bft)


def shore(scene, t: T.Terrain | None = None):
    """The sea's shore on the terrain (``water.shore``), or None without a sea – cached by the terrain's version, the
    sea's level and its waves."""
    t = t if t is not None else MT.current(scene)
    level = sea_level(scene)
    if t is None or level is None:
        return None
    try:
        spec = _sea_spec(scene)
    except Exception:  # noqa: BLE001 – an older project being read
        return None
    key = (id(t), t.version, round(float(level), 4), repr(spec))
    coll = MT.collection(scene)
    got = _SHORE.get(_key(coll))
    if got is not None and got[0] == key:
        return got[1]
    sh = W.shore(t, float(level), spec)
    _SHORE[_key(coll)] = (key, sh)
    return sh


def wetness(t: T.Terrain, w: W.Water, sh=None) -> np.ndarray:
    """Per grid point 0 (dry) … 1 (wet): under ``water.STILL_BAND`` above still water, under the sea's set-up + R2
    at its shore, fading out over ``FADE``. A water that was picked (task 1035i) has no band: the ground draws one half wet
    as a rough white mirror – a rim like salt –, and where a picked water is shallow its bed shows by itself."""
    if any(getattr(t.stamp(b.id), "look", "") for b in w.bodies):
        w = W.Water([b for b in w.bodies if not getattr(t.stamp(b.id), "look", "")], w.version, w.step)

    def wet(hb, band):
        return np.clip((band + FADE - hb) / FADE, 0.0, 1.0).astype(np.float32)

    out = wet(W.bank_height(t, w), W.STILL_BAND)
    if sh is not None and sh.sea.any():
        none = W.Water([], w.version, w.step)
        band = float(sh.setup + sh.r2)
        # the run-up climbs the beach band / slope sideways: on a flat beach further than the still band's reach
        reach = min(SEA_REACH, max(W.WET_REACH, (band + FADE) / max(float(sh.beta), 0.02) + t.step))
        out = np.maximum(out, wet(W.bank_height(t, none, sh, reach=reach), band))
    return out


def _write_wet(scene, t: T.Terrain, wet: np.ndarray):
    """The tiles' ``fr_wet`` where it changed (a tile with no wet point and no attribute is left without one: dry); a
    generator (``refresh_steps``), its result = how many tiles were written."""
    tc = MT.collection(scene)
    have = MT._tile_map(tc)
    kept = _WETS.setdefault(_key(tc), {})
    n = 0
    for tid in t.tile_ids():
        ob = have.get(tid)
        if ob is None or not MT._full(ob):
            kept.pop(tid, None)
            continue
        a = np.ascontiguousarray(wet[t.tile_window(*tid)], np.float32).ravel()
        me = ob.data
        at = me.attributes.get(WET)
        if at is None and not a.any():
            kept[tid] = None
            continue
        if at is not None and tid in kept and (np.array_equal(kept[tid], a) if kept[tid] is not None
                                               else not a.any()):
            continue
        if at is None or at.data_type != "FLOAT" or at.domain != "POINT":
            if at is not None:
                me.attributes.remove(at)
            at = me.attributes.new(WET, "FLOAT", "POINT")
        at.data.foreach_set("value", a)
        me.update()
        kept[tid] = a if a.any() else None
        n += 1
        yield
    return n


# ---------------------------------------------------------------------------------------------------- drawing

def refresh(scene, new: bool = True) -> int:
    """``refresh_steps`` in one go. Returns how many bodies were written."""
    it = refresh_steps(scene, new)
    while True:
        try:
            next(it)
        except StopIteration as end:
            return end.value


def refresh_steps(scene, new: bool = True, sea=()):
    """The water as the terrain is now: every body that changed written, the others kept; the tiles' wetness where it
    changed. ``new`` False (a read after a load or an undo): no new datablock is made – a body that has no object yet
    waits for the next change. A generator, a body or a tile a step (task 0863c: a real place puts its water down while
    the window goes on; ``sea`` = (level, ``core.sea.Spec``) that place will have, or None = no sea, where the scene does
    not say it yet); its result = how many bodies were written."""
    from . import shore_sand
    t0 = time.perf_counter()
    STATS.update(bodies=0, tiles=0, materials=0)
    t = MT.current(scene)
    if t is None:
        clear(scene)
        for fn in CHANGED:
            fn(scene, [])
        return 0
    tc = MT.collection(scene)
    key = _key(tc)
    _PENDING.discard(key)
    w = W.sync(t, _SYNC.setdefault(key, {}))
    drawn = _DRAWN.setdefault(key, {})
    n, wrote = 0, []
    try:
        drifts = {}
        for fn in DRIFTS:
            drifts.update(fn(scene, t, w))
        cuts = _cuts(scene, t, w, new)
        coll = collection(scene, make=new and bool(w.bodies))
        obs = objects(scene)
        if coll is not None:
            for b in w.bodies:
                ob = obs.pop(b.id, None)
                if ob is None:
                    if not new:
                        continue
                    ob = _new_object(coll, b.id)
                    drawn.pop(b.id, None)
                out = cuts.get(b.id, ())
                last = drawn.get(b.id)
                st = t.stamp(b.id)
                about = ""                                       # task 1035i: the water picked for it, and what runs into it
                if getattr(st, "look", ""):
                    from ..core import water_field
                    about = water_field.about(t, st)
                if last is not None and last[0] is b and last[1] == out and last[2:] in ((), (about,)) and len(ob.data.vertices):
                    continue
                _write_body(scene, t, b, ob, out)
                wrote.append(b.id)
                mat = ob.data.materials[0] if len(ob.data.materials) else None
                if new and st is not None:
                    spec, rows, bft, toward = _rows(b, st, scene, t.step, drifts.get(b.id))
                    wear = None
                    if getattr(st, "look", ""):
                        wear = water_field.layout(t, b, st, toward)
                    if mat is None or mat.get(MAT_KEY) != _mat_key(rows, bft, toward, b.id in drifts, wear):
                        _give_material(ob, _material(scene, b, spec, rows, bft, toward, b.id in drifts, wear))
                drawn[b.id] = (b, out, about)
                n += 1
                yield
            if new and obs:                                  # bodies gone: their objects, meshes and materials too
                _remove(list(obs.values()))
                for bid in list(obs):
                    drawn.pop(bid, None)
                    wrote.append(bid)
        for fn in AFTER_REFRESH:
            fn(scene, t, w, new)
        yield
        if sea == ():
            sh = shore(scene, t)
        else:
            sh = W.shore(t, float(sea[0]), sea[1]) if sea is not None else None
        yield
        wet = wetness(t, w, sh)
        for fn in list(WET_ALSO):
            more = fn(scene, t)
            if more is not None:
                wet = np.maximum(wet, more).astype(np.float32)
        yield
        STATS["tiles"] = yield from _write_wet(scene, t, wet)
        shore_sand.write(scene, t)                               # task 0842c: the sea's own beach
    except (AttributeError, RuntimeError):         # "Writing to ID classes in this context is not allowed" (a read
        _WAITING.add(scene.name)                    # while the page draws): a timer writes it
        _later()
        return n
    if wrote:
        for fn in CHANGED:
            fn(scene, wrote)
    STATS["bodies"] = n
    TIMES["refresh"] = time.perf_counter() - t0
    return n


def _remove(obs) -> None:
    meshes = [ob.data for ob in obs if ob.type == "MESH" and ob.data is not None]
    mats = {m for me in meshes for m in me.materials if m is not None and m.get(MAT_TAG) is not None}
    bpy.data.batch_remove(obs)
    gone = [m for m in meshes if m.users == 0]
    if gone:
        bpy.data.batch_remove(gone)                  # the meshes first: they are the materials' users
    gone = [m for m in mats if m.users == 0]
    if gone:
        bpy.data.batch_remove(gone)


def clear(scene=None) -> int:
    """Water objects whose terrain is gone taken away (with their meshes, materials and collection); returns how many
    objects. ``scene`` None: every orphaned water collection of the file."""
    n = 0
    for c in list(bpy.data.collections):
        if not c.get(COLL_TAG) or c.library is not None:
            continue
        if c.users and any(c.name in tc.children for tc in bpy.data.collections if tc.get(MT.COLL_TAG) is not None):
            continue
        obs = [ob for ob in c.objects if ob.get(TAG) is not None]
        n += len(obs)
        if obs:
            _remove(obs)
        rest = list(c.objects)                          # (what else was drawn over this water: moving_water's, task 0862b)
        if rest:
            from . import moving_water
            moving_water.take_away(rest)
        bpy.data.collections.remove(c)
    for fn in CLEARED:
        fn()
    return n


def _write_waiting():
    for name in list(_WAITING):
        _WAITING.discard(name)
        sc = bpy.data.scenes.get(name)
        if sc is not None:
            refresh(sc, new=False)
    return None


def _later() -> None:
    try:
        if not bpy.app.timers.is_registered(_write_waiting):
            bpy.app.timers.register(_write_waiting, first_interval=0.05)
    except Exception:  # noqa: BLE001
        pass


# ---------------------------------------------------------------------------------------------------- hooks

def _stroking() -> bool:
    try:
        from . import ops_maker_terrain
        return bool(ops_maker_terrain._TOOL.get("stroking"))
    except (ImportError, AttributeError):
        return False


def _meets(t: T.Terrain, w: W.Water | None, ids) -> bool:
    """Do the tiles ``ids`` meet a body's window (grown by the wet band's reach) – or is there no water drawn yet?"""
    if w is None:
        return True
    k = int(math.ceil(W.WET_REACH / t.step)) + 2
    wins = [W._grow_win(t, b.win, k) for b in w.bodies]
    for tid in ids:
        tr, tcl = t.tile_window(*tid)
        for r, c in wins:
            if tr.start < r.stop and r.start < tr.stop and tcl.start < c.stop and c.start < tcl.stop:
                return True
    return False


def on_tiles(scene, ids) -> None:
    """``maker_terrain.AFTER_UPDATE``: the terrain wrote ``ids``. While a brush stroke runs only a note is taken when
    the tiles meet water (drawn at the stroke's end); otherwise the water is drawn now (a pad, Grow, hills, a stamp)."""
    tc = MT.collection(scene)
    if tc is None:
        clear()
        return
    t = MT.current(scene)
    if t is None:
        return
    key = _key(tc)
    cache = _SYNC.get(key)
    last = cache.get("water") if cache else None
    if not any(isinstance(st, W._Body) for st in t.stamps) and last is None and collection(scene) is None \
            and not _WETS.get(key) and sea_level(scene) is None:
        return                                       # no water on this terrain and no sea: nothing to do (0 ms)
    if _stroking():
        if _meets(t, last, ids):
            _PENDING.add(key)
        return
    read = cache is None or cache.get("t") is None or cache["t"]() is not t
    refresh(scene, new=not read)          # a terrain read back (an open, an undo): written in place, nothing made


def stroke_end(scene) -> None:
    """``ops_maker_terrain.STROKE_END``: a stroke that met water ends – the water drawn before its undo step."""
    tc = MT.collection(scene)
    if tc is not None and _key(tc) in _PENDING:
        refresh(scene)


# ---------------------------------------------------------------------------------------------------- changes (0631c)

def _changed(scene, t) -> None:
    MT._put_meta(MT.collection(scene), t)
    MT.update(scene)
    refresh(scene)


def add(scene, st):
    """A pond / lake / river onto the terrain (``water.add_body``: its rules, refusals in words) and drawn; returns it.
    The caller pushes the undo step after it."""
    t = MT.current(scene)
    if t is None:
        raise W.WaterError("Make the ground first (Outdoor > 1 Ground)")
    st = W.add_body(t, st, water(scene))
    _changed(scene, t)
    return st


def move(scene, sid: str, **settings) -> None:
    """A body's settings changed (``water.move_body``: all or nothing, refusals in words) and drawn."""
    t = MT.current(scene)
    if t is None:
        raise W.WaterError("There is no ground")
    W.move_body(t, sid, **settings)
    _changed(scene, t)


def remove(scene, sid: str) -> None:
    """A body taken away (``water.remove_body``) – its object, mesh and material too."""
    t = MT.current(scene)
    if t is None:
        return
    W.remove_body(t, sid)
    _changed(scene, t)


def bodies(scene) -> list:
    """The scene's water stamps (``core/water`` Pond / Lake / River) in the terrain's order ([] without a terrain)."""
    t = MT.current(scene)
    return [st for st in t.stamps if isinstance(st, W._Body)] if t is not None else []


# ---------------------------------------------------------------------------------------------------- the test site

def set_up_test(scene) -> T.Terrain:
    """The test site's water on ``maker_terrain.set_up_test``'s terrain: a lake in a hollow dug for it, a pond and a
    river down its slope – the same numbers every time (tests, measurements, the PC check and the tour of 0631d)."""
    t = MT.current(scene) or MT.set_up_test(scene)
    cx, cy = MT._middle(t)
    lx, ly = cx + 32.0, cy - 30.0
    for _ in range(4):
        t.dab("lower", lx, ly, 14.0, 0.6)
    MT.update(scene)
    lo, hi = W.spill_level(t, lx, ly)
    W.add_body(t, W.Lake(id="lake 1", seed=(lx, ly), level=round(lo + 0.6 * (hi - lo), 3)))
    px, py = cx - 30.0, cy - 30.0
    outline = ((px - 8, py - 4), (px + 6, py - 6), (px + 9, py + 4), (px, py + 9), (px - 9, py + 5))
    W.add_body(t, W.Pond(id="pond 1", outline=outline, level=round(W.pond_level(t, outline), 3), depth=1.2))
    pts = ((cx - 55.0, cy + 20.0), (cx - 30.0, cy + 26.0), (cx, cy + 22.0), (cx + 30.0, cy + 26.0),
           (cx + 55.0, cy + 20.0))
    W.add_body(t, W.fit_river(t, pts, width=5.0, depth=0.8, rid="river 1"))
    _changed(scene, t)
    return t


def check_test(scene) -> tuple:
    """Plain numbers of the test site's water: per body (id, wet points, mesh points) and the wet tiles' count."""
    w = water(scene)
    if w is None:
        return ()
    obs = objects(scene)
    rows = tuple((b.id, int(b.wet.sum()), len(obs[b.id].data.vertices) if b.id in obs else 0) for b in w.bodies)
    wet_tiles = sum(1 for ob in MT.tiles(scene) if ob.data.attributes.get(WET) is not None)
    return rows + (wet_tiles,)


def check_text(scene) -> str:
    """The test site's water in plain words; raises when a body, its object or the wet edge is missing (the tour's stops
    and the PC check's scene.water)."""
    w = water(scene)
    obs = objects(scene)
    kinds = sorted(b.kind for b in w.bodies) if w is not None else []
    if kinds != ["lake", "pond", "river"]:
        raise RuntimeError(f"the test water should be a lake, a pond and a river, found: {', '.join(kinds) or 'none'}")
    for b in w.bodies:
        ob = obs.get(b.id)
        if ob is None or not len(ob.data.polygons) or not len(ob.data.materials):
            raise RuntimeError(f"{b.id} is not drawn")
    wet = check_test(scene)[-1]
    if not wet:
        raise RuntimeError("no wet band on the ground beside the water")
    return f"a lake, a pond and a river drawn, a wet edge on {wet} ground tiles"


# ---------------------------------------------------------------------------------------------------- saving

@persistent
def save_pre(*_args) -> None:
    """Every water mesh emptied (derived: written again after the save and after an open)."""
    found = MT._terrains()
    if MT._keep_full():
        return
    if not found or MT._blocked():                 # no terrain: ask nothing (as maker_terrain.save_pre – blocked()
        return                                     # takes a newer stamp in memory as look-only)
    for sc, _tc in found:
        c = collection(sc)
        if c is None:
            continue
        for ob in c.objects:
            if ob.get(TAG) is not None and ob.data is not None and len(ob.data.vertices):
                ob.data.clear_geometry()
                _EMPTIED.append(sc.name)
    for k in _DRAWN.values():
        k.clear()


def _refill() -> None:
    names = set(_EMPTIED) | {sc.name for sc, _tc in MT._terrains() if any(
        not len(ob.data.vertices) for ob in objects(sc).values())}
    _EMPTIED.clear()
    for name in names:
        sc = bpy.data.scenes.get(name)
        if sc is not None and MT.current(sc) is not None:
            refresh(sc, new=False)


@persistent
def save_post(*_args) -> None:
    _refill()


@persistent
def load_post(*_args) -> None:
    """The water of every terrain written from the terrain read back (in place: the objects are in the file)."""
    forget()
    _EMPTIED.clear()
    _WAITING.clear()
    t0 = time.perf_counter()
    for sc, _tc in MT._terrains():
        if collection(sc) is not None and MT.current(sc) is not None:
            refresh(sc, new=False)
    TIMES["load_post"] = time.perf_counter() - t0


@persistent
def undo_post(*_args) -> None:
    """Undo brought the meshes and the tiles back as they were at that step: only what was kept is dropped."""
    forget()


redo_post = undo_post

_HANDLERS = (("save_pre", save_pre), ("save_post", save_post), ("load_post", load_post), ("undo_post", undo_post),
             ("redo_post", redo_post))


def register():
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            lst.append(fn)
    if on_tiles not in MT.AFTER_UPDATE:
        MT.AFTER_UPDATE.append(on_tiles)
    from . import ops_maker_terrain
    if stroke_end not in ops_maker_terrain.STROKE_END:
        ops_maker_terrain.STROKE_END.append(stroke_end)


def unregister():
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        while fn in lst:
            lst.remove(fn)
    while on_tiles in MT.AFTER_UPDATE:
        MT.AFTER_UPDATE.remove(on_tiles)
    try:
        from . import ops_maker_terrain
        while stroke_end in ops_maker_terrain.STROKE_END:
            ops_maker_terrain.STROKE_END.remove(stroke_end)
    except (ImportError, AttributeError):
        pass
    try:
        if bpy.app.timers.is_registered(_write_waiting):
            bpy.app.timers.unregister(_write_waiting)
    except Exception:  # noqa: BLE001
        pass
    forget()
