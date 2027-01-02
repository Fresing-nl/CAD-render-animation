"""The fast boat in the scene (task 0838d): ``core/wake_fast.py`` on the model and in the sea's own shape.

Only when the vessel's speed – in the panel, in a Vessel at work step – makes her a fast one for her length
(``core.is_fast``: a 9 m boat from 7 knots, a 100 m ship from 22); anything else is as it was.

* **How she lies**: her bottom is sounded once (``read``: rays from below on the model at rest – length, beam, draught, V,
  weight, where it lies), kept on the sea object (``KEY``). ``vessel_motion`` asks ``pose`` and adds her lift and trim to
  its rig: driver curves over the live speed (``fr_vw_ahead``), so the Speed slider and a film's keys both move her.
* **The hollow and the rooster tail**: the Geometry Nodes modifier ``MOD`` on the sea, after "Waves": it cuts the faces
  behind the transom finer and moves them (``shape_nodes`` = ``core.shape``). Four driven numbers say how much. It writes the
  attribute ``ATTR`` (slope along the sea's x and y, white), which the wake's node group in the water reads
  (``blender/wake.py``): the water works its normals out by itself, never from the mesh.
* **Spray**: ``FR Sea: fast spray`` (``spray_nodes``), drops in closed form.

Nothing runs in Python while playing or rendering, scripts may be off, any frame can be drawn first.
"""

from __future__ import annotations

import contextlib
import json
import math

import bpy
import numpy as np
from mathutils import Vector

from ..core import sea_order
from ..core import vessel_work as VW
from ..core import wake_fast as core

KEY = "fr_vw_fast"                   # on the sea object: {"on": what it was read from, "boat": core.to_dict, "top": kn} (JSON)
MOD = "Fast boat"
GROUP = "FR fast boat"
SHAPE = "FR fast boat shape"
VERSION = 4                          # of the node groups
ATTR = "fr_fast"                    # a colour: slope along x, along y, white, smooth
CUT = 0.0275                         # the cut finer: cells of beam x this (twice as big: the shadow's edge has saw teeth) …
LEVELS = 7                           # … at most cut so often
VIEW_LESS = 3                        # … and that many levels fewer in the 3D view (each one: a quarter of the cells)
GRID = (72, 31)                      # soundings along and across
DRIVEN = ("Depth", "Long", "Tail", "Wet")
BIAS = 2.0                           # (``joints.BIAS``: Blender 5.2.3 writes 0 for a small driver result)
_HELD = [0]
BELT = "fr_foam_off"                 # on the hull foam: 0 … 1, how much of it a planing boat has no more
SHEET = {"n": (110, 26), "layers": 3, "level": (0.34, 0.60), "white": 0.9}      # the sheet of water off the chines
SPRAY = "fast_spray"                 # ``fr_env`` of the drops' object
FIXED = ("Beam", "Vee", "Middle X", "Middle Y", "Bow X", "Bow Y", "Transom", "Side")


# ---------------------------------------------------------------------------
# is there one, and which
# ---------------------------------------------------------------------------

def _sea():
    from . import tagged
    return next((ob for ob in tagged.objects("sea_layout") if ob.get("fr_env") == "sea"), None)


def top_speed(scene) -> float:
    """kn: the fastest she goes ahead, in the panel, in a step of any animation, or as the film drives her (task 0843b)."""
    from . import vessel_work
    v = [vessel_work.speed_now(scene)]
    v += [float(b.vw_speed) for b in vessel_work._steps(scene) if b.vw_mode == "AHEAD"]
    sh = _driven(scene)
    if sh is not None:
        from . import drive_sea
        way = (drive_sea.trip(scene, sh) or (None, ""))[0]
        v += [float(p.track.u.max()) / core.KNOT for p in way.parts if len(p.track.u)] if way is not None else []
    return max(v)


def _driven(scene):
    """The vessel the film drives whose wake the sea shows, or None."""
    from . import drive_sea
    if not len(scene.fresing.drives):
        return None
    sh, _item = drive_sea.carrier(scene)
    return sh if sh is not None and drive_sea.driven(sh) else None


def hers(scene, sh) -> bool:
    """Is ``sh`` the vessel that has the sea's one wake: the one that is driven, else the scene's own?"""
    from . import drive_sea
    who = drive_sea.carrier(scene)[0] if len(scene.fresing.drives) else None
    return sh.uid == who.uid if who is not None else bool(sh.own)


def bow(scene, lay: dict) -> tuple:
    """Which way her bow points where she was put (x, y in the scene): along x, or as a driven vessel lies."""
    from . import drive_sea
    at = drive_sea.frame(scene) if len(scene.fresing.drives) else None
    return (math.cos(at[2]), math.sin(at[2])) if at is not None else (float(lay["sign"]), 0.0)


def _stored(scene) -> dict | None:
    ob = _sea()
    try:
        return json.loads(ob[KEY]) if ob is not None and ob.get(KEY) else None
    except (TypeError, ValueError):
        return None


def boat(scene) -> core.Boat | None:
    """The fast boat of the scene, or None: she is slow, there is no sea."""
    d = _stored(scene)
    return core.from_dict(d["boat"]) if d else None


def source(scene) -> str:
    """The scene's channel with her speed now (knots)."""
    return f'["{VW.prop("ahead")}"]'


# ---------------------------------------------------------------------------
# reading the hull
# ---------------------------------------------------------------------------

def sound(scene, mid, ahead: tuple, hl: float, hb: float, water: float):
    """Metres of hull under the still water on a grid over her waterline: (xs ahead of the middle, ys to port, depth
    [i, j]). ``mid``: world x, y. The model must be at rest."""
    from . import build, surroundings
    nx, ny = GRID
    xs = (np.arange(nx) + 0.5) / nx * 2.0 * hl * 1.04 - hl * 1.04
    ys = (np.arange(ny) + 0.5) / ny * 2.0 * hb - hb
    out = np.zeros((nx, ny))
    still, memo = surroundings._still_names(scene), {}
    (c, s), (U, V) = ahead, np.meshgrid(xs, ys, indexing="ij")
    X, Y = mid[0] + c * U - s * V, mid[1] + s * U + c * V
    for ob in build.iter_parts(scene):
        if ob.get(build.PROP_EXCLUDED) or ob.hide_render or ob.data is None or ob.type != "MESH" \
                or ob.get(build.PROP_SCENERY):
            continue
        mw = ob.matrix_world
        bb = np.array([mw @ Vector(c) for c in ob.bound_box])
        lo, hi = bb.min(axis=0), bb.max(axis=0)
        if lo[2] > water - 0.02 or hi[2] < lo[2] + 1e-6:
            continue
        under = np.argwhere((X >= lo[0]) & (X <= hi[0]) & (Y >= lo[1]) & (Y <= hi[1]))
        if not len(under) or still and surroundings._is_still(ob, still, memo):
            continue
        if not len(ob.data.polygons):
            continue
        inv = mw.inverted_safe()
        up = (inv.to_3x3() @ Vector((0.0, 0.0, 1.0)))
        z0 = float(lo[2]) - 1.0
        for i, j in under:
            hit, at, _n, _f = ob.ray_cast(inv @ Vector((X[i, j], Y[i, j], z0)), up)
            if hit:
                out[i, j] = max(out[i, j], water - (mw @ at).z)
    return xs, ys, out


def read(scene, sea_ob, lay: dict) -> core.Boat:
    """Her bottom as the model has it; a boat of a usual shape where there is nothing to sound (the Vessel deck)."""
    from . import vessel_motion
    hl, hb = float(lay["hl"]), float(lay["hb"])
    got = None
    if scene.fresing.background == "SEA":
        with vessel_motion.at_rest(scene):
            at = _origin(sea_ob)
            mid = (at.x + float(lay["mid"][0]), at.y + float(lay["mid"][1]))
            got = core.from_grid(*sound(scene, mid, bow(scene, lay), hl, hb, at.z), hl)
    return got if got is not None else core.guess(hl, hb, 0.3 * hb)


def _read_from(scene, lay: dict) -> str:
    from . import surroundings
    root = surroundings.root_object()
    return json.dumps([core.VERSION, str(root.get(surroundings.WL_KEY, "")) if root is not None else "",
                       [lay.get(k) for k in ("mid", "sign", "hl", "hb")], [round(v, 4) for v in bow(scene, lay)]])


# ---------------------------------------------------------------------------
# keeping it in step
# ---------------------------------------------------------------------------

@contextlib.contextmanager
def held():
    """Inside: ``sync`` does nothing (the sea is being made)."""
    _HELD[0] += 1
    try:
        yield
    finally:
        _HELD[0] -= 1


def sync(scene, moves: bool = True) -> bool:
    """After a change of the sea, the model or her speed (``wake.sync``, the sea's build): the boat read, the modifier, the
    rig. Cheap when nothing changed. True when something did."""
    from . import vessel_work
    ob = None if _HELD[0] else _sea()
    if ob is None:
        return False
    lay = vessel_work.stored_layout(scene)
    top = top_speed(scene) if lay and lay.get("ahead") else 0.0
    was = ob.get(KEY)
    if not lay or not core.is_fast(top, 2.0 * float(lay["hl"])):
        if was is None and ob.modifiers.get(MOD) is None:
            return False
        take_off(ob)
    else:
        have, on = _stored(scene), _read_from(scene, lay)
        if have is None or have.get("on") != on:
            have = {"on": on, "boat": core.to_dict(read(scene, ob, lay))}
        have["top"] = max(core.TOP, round(top, 3))
        text = json.dumps(have, sort_keys=True)
        if was != text:
            ob[KEY] = text
        put_on(scene, ob, core.from_dict(have["boat"]), lay)
    done = ob.get(KEY) != was
    from . import vessel_motion
    if moves and (done or ob.get(KEY) and len(vessel_motion.settings(scene).ships)):     # (theirs have no drivers for it)
        vessel_motion.sync(scene)
    if ob.modifiers.get(MOD) is not None:
        _rig_in(scene, ob)
    return done


def take_off(ob) -> None:
    for o in _sprays():
        bpy.data.objects.remove(o)
    for o in _others("hull_foam"):
        if BELT in o:
            _undrive(o, f'["{BELT}"]')
            del o[BELT]
    mod = ob.modifiers.get(MOD)
    if mod is not None:
        for p in _paths(mod).values():
            _undrive(ob, p)
        ob.modifiers.remove(mod)
    if KEY in ob:
        del ob[KEY]


def _undrive(ob, path: str) -> None:
    ad = ob.animation_data
    fc = ad.drivers.find(path) if ad is not None else None
    if fc is not None:
        ad.drivers.remove(fc)


def _ids(ng) -> dict:
    return {i.name: i.identifier for i in ng.interface.items_tree if i.item_type == "SOCKET" and i.in_out == "INPUT"}


def _paths(mod) -> dict:
    ids = _ids(mod.node_group) if mod.node_group is not None else {}
    return {n: f'modifiers["{mod.name}"].properties.inputs.{ids[n]}.value' for n in DRIVEN if n in ids}


def _put(mod, ident: str, v) -> bool:
    it = getattr(mod.properties.inputs, ident)
    if isinstance(v, float) and abs(float(it.value) - v) < 1e-6 or it.value == v:
        return False
    it.value = v
    return True


def put_on(scene, ob, b: core.Boat, lay: dict) -> None:
    """The modifier ``MOD`` after the wake waves, its numbers, its drivers."""
    ng = group()
    mod = ob.modifiers.get(MOD)
    if mod is None:
        mod = ob.modifiers.new(MOD, "NODES")
        mod.show_expanded = False
    if mod.node_group != ng:
        mod.node_group = ng
    sea_order.ensure(ob.modifiers)
    ids = _ids(ng)
    fixed = (b.beam, math.tan(math.radians(b.deadrise)), float(lay["mid"][0]), float(lay["mid"][1]),
             *bow(scene, lay), b.stern, b.side)
    new = [_put(mod, ids[n], float(v)) for n, v in zip(FIXED, fixed)]
    kn = core.speeds(core.TOP, b.length)
    hs = [core.hollow(b, k) for k in kn]
    for n, vals in (("Depth", [h.depth for h in hs]), ("Long", [h.long for h in hs]), ("Tail", [h.tail for h in hs]),
                    ("Wet", [h.wet for h in hs])):
        new.append(drive(ob, f'modifiers["{MOD}"].properties.inputs.{ids[n]}.value', -1, scene, kn, vals))
    if any(new):
        ob.update_tag()
    put_spray(scene, ob, b, lay, kn)
    for o in _others("hull_foam"):
        if BELT not in o:
            o[BELT] = 0.0
        drive(o, f'["{BELT}"]', -1, scene, kn, [core.running(b, k).planes for k in kn])


def _others(role: str) -> list:
    from . import surroundings
    col = bpy.data.collections.get(surroundings.COLLECTION)
    return [o for o in col.objects if o.get("fr_env") == role] if col is not None else []


def _sprays() -> list:
    return _others(SPRAY)


def put_spray(scene, sea_ob, b: core.Boat, lay: dict, kn) -> None:
    """The drops beside her: an object of its own beside the sea."""
    from . import surroundings as S
    have = _sprays()
    ob = have[0] if have else None
    if ob is None:
        me = bpy.data.meshes.new("FR Sea: fast spray")
        me.materials.append(spray_material())
        ob = S._new_object("FR Sea: fast spray", me, SPRAY, S._collection(scene), sea_ob.parent)
        ob.visible_shadow = ob.visible_glossy = False
    if tuple(ob.location) != tuple(sea_ob.location):
        ob.location = sea_ob.location
    mod = ob.modifiers.get(MOD) or ob.modifiers.new(MOD, "NODES")
    ng = spray_group()
    if mod.node_group != ng:
        mod.node_group = ng
    ids = _ids(ng)
    fixed = {"Beam": b.beam, "Vee": math.tan(math.radians(b.deadrise)), "Middle X": lay["mid"][0],
             "Middle Y": lay["mid"][1], **dict(zip(("Bow X", "Bow Y"), bow(scene, lay))), "Transom": b.stern, "Side": b.side}
    new = [_put(mod, ids[n], float(v)) for n, v in fixed.items()]
    sp = [core.spray(b, k) for k in kn]
    runs = [core.running(b, k) for k in kn]
    for n, vals in (("Much", [s[0] for s in sp]), ("Aft", [s[1] for s in sp]), ("Out", [s[2] for s in sp]),
                    ("Wet", [p.wet for p in runs])):
        new.append(drive(ob, f'modifiers["{MOD}"].properties.inputs.{ids[n]}.value', -1, scene, kn, vals))
    if any(new):
        ob.update_tag()


def drive(ob, path: str, index: int, scene, kn, vals, timed=False) -> bool:
    """``ob.path`` = ``vals`` over the live speed ``kn`` (a line between them), plus nothing: BIAS goes on the curve and a
    generator takes it off again. True when it was written."""
    want = np.column_stack([np.asarray(kn, float), np.asarray(vals, float) + BIAS]).astype(np.float32)
    ad = ob.animation_data
    fc = None
    if ad is not None:
        fc = ad.drivers.find(path, index=index) if index >= 0 else ad.drivers.find(path)
    from . import wake
    src = f'["{wake.PREFIX}t"]' if timed else source(scene)
    if fc is not None and fc.driver.type == "AVERAGE" and len(fc.driver.variables) == 1 \
            and len(fc.keyframe_points) == len(want):
        t = fc.driver.variables[0].targets[0]
        co = np.empty(2 * len(want), np.float32)
        fc.keyframe_points.foreach_get("co", co)
        if t.id == scene and t.data_path == src and np.allclose(co.reshape(-1, 2), want, atol=1e-5):
            return False
    from . import joints
    if fc is None:
        fc = ob.driver_add(path, index) if index >= 0 else ob.driver_add(path)
    for m in list(fc.modifiers):
        fc.modifiers.remove(m)
    d = fc.driver
    d.type = "AVERAGE"
    for v in list(d.variables):
        d.variables.remove(v)
    var = d.variables.new()
    var.name = "kn"
    var.type = "SINGLE_PROP"
    var.targets[0].id_type = "SCENE"
    var.targets[0].id = scene
    var.targets[0].data_path = src
    joints._linear_keys(fc, want[:, 0], want[:, 1])
    fc.extrapolation = "CONSTANT"
    joints._take_off(fc, BIAS)
    return True


def _rig_in(scene, ob) -> None:
    """The hollow and the spray go where she goes: the rig of the vessel with the sea's wake (none: she lies where she was
    built)."""
    from . import vessel_motion
    from . import vessel_sail as VS
    sh = next((q for q in VS.ships(scene) if hers(scene, q)), None)
    rig = VS._target(scene, sh, "pivot") if sh is not None else None
    rig = rig or vessel_motion.rig("pivot")
    for o in [ob] + _sprays():
        mod = o.modifiers.get(MOD)
        if mod is not None and _put(mod, _ids(mod.node_group)["Vessel"], rig):
            o.update_tag()


# ---------------------------------------------------------------------------
# how she lies: for ``vessel_motion``
# ---------------------------------------------------------------------------

def pose(scene, p) -> dict | None:
    """Her lift (m, at the point ``p`` the rig turns her about) and her turn about the scene's y (rad) over the speed:
    {"kn", "lift", "turn"}; None: she is no fast boat."""
    from . import vessel_work
    b, lay, ob = boat(scene), vessel_work.stored_layout(scene), _sea()
    if b is None or not lay or ob is None:
        return None
    sign = float(lay["sign"])
    u = (float(p[0]) - _origin(ob).x - float(lay["mid"][0])) * sign
    from . import wake
    film = wake.film(scene) or {}
    if film.get("ride") and not film.get("drive"):
        frames = np.arange(1, film["end"]+1)
        lift, trim = lies(scene, u, frames)
        return {"kn": (frames/film["fps"]).tolist(), "lift": lift.tolist(), "turn": (-sign*trim).tolist(), "timed": True}
    kn = core.speeds(core.TOP, b.length)
    ps = [core.running(b, k) for k in kn]
    return {"kn": [round(float(k), 4) for k in kn], "lift": [round(core.rise_at(b, q, u), 5) for q in ps],
            "turn": [round(-sign * q.trim, 6) for q in ps]}


def lies(scene, ahead: float, frames=None) -> tuple:
    """(lift in m of a point ``ahead`` of her middle, trim in rad) now, or at ``frames`` of the built film; (0, 0): no fast
    boat."""
    from . import vessel_work, wake
    b = boat(scene)
    if b is None:
        return 0.0, 0.0
    if frames is None:
        p = core.running(b, vessel_work.speed_now(scene))
        return core.rise_at(b, p, ahead), p.trim
    fc = wake._ahead_curve(scene)
    kn = float(scene.get(VW.prop("ahead"), 0.0)) if _driven(scene) is not None else vessel_work.speed_now(scene)
    at = [fc.evaluate(float(f)) for f in frames] if fc is not None else [kn] * len(frames)
    kn = core.speeds(core.TOP, b.length)
    ps = [core.running(b, k) for k in kn]
    lift = np.interp(at, kn, [core.rise_at(b, p, ahead) for p in ps])
    trim = np.interp(at, kn, [p.trim for p in ps])
    film = wake.film(scene) or {}
    if film.get("ride"):
        from ..core import wake_release
        tr, _ = wake.track_of(scene, film["end"], film["fps"])
        lay = vessel_work.stored_layout(scene)
        if tr is not None and lay:
            hull = wake._hull(scene, lay, 1.)
            z, pitch = wake_release.ride(tr, wake_release.table(tr, hull), hull, np.asarray(frames)/film["fps"])
            lift += z + ahead * np.sin(pitch)
            trim += pitch
    return lift, trim


def _origin(ob) -> Vector:
    """The sea object's place in the world (its own numbers: ``matrix_world`` is stale just after it was made)."""
    return ob.location + (ob.parent.location if ob.parent is not None else Vector())


def now(scene) -> core.Pose:
    """How she lies at the panel's speed."""
    from . import vessel_work
    b = boat(scene)
    return core.running(b, vessel_work.speed_now(scene)) if b is not None else core.Pose()


def work_words(scene, said: str) -> str:
    """``vessel_work.words`` with the angle her waves really spread at: narrower the faster she goes for her length."""
    from . import vessel_work
    from ..core import units_text as ut
    from ..core import wake as W
    lay = vessel_work.stored_layout(scene)
    if not lay or vessel_work.setting(scene).mode != "AHEAD":
        return said
    fr = core.froude(vessel_work.speed_now(scene), 2.0 * float(lay["hl"]))
    return said.replace(ut.deg(19.5, 1), ut.deg(math.degrees(float(W.wake_angle(fr))), 1))


def words(scene) -> list[str]:
    from . import vessel_work
    if vessel_work.setting(scene).mode != "AHEAD":
        return []
    lay = vessel_work.stored_layout(scene)
    b = boat(scene)
    if b is None and lay:
        b = core.guess(float(lay["hl"]), float(lay["hb"]), 0.3 * float(lay["hb"]))
    return core.words(b, vessel_work.speed_now(scene)) if b is not None else []


# ---------------------------------------------------------------------------
# the shape in nodes
# ---------------------------------------------------------------------------

def _exp2(b, x):
    """exp(-x²)."""
    return b.math("EXPONENT", b.math("MULTIPLY", b.math("MULTIPLY", x, x), -1.0))


def shape_nodes(b, x, y, h: dict) -> tuple:
    """(height, white, smooth): ``core.shape`` in nodes. ``h``: sockets or numbers ``depth``, ``long``, ``tail``, ``wet``,
    ``beam``, ``vee``."""
    C, m = core, b.math
    ay, bm = m("ABSOLUTE", y), h["beam"]
    s = m("DIVIDE", m("MAXIMUM", x, 0.0), h["long"])
    s1 = m("MINIMUM", s, 1.0)
    begin = b.ramp(m("DIVIDE", x, bm), -C.UNDER[0], -C.UNDER[1], 0.0, 1.0, smooth=True)
    beside = b.ramp(m("DIVIDE", x, h["wet"]), -1.0, -0.35, 0.0, 1.0, smooth=True)
    end = b.ramp(s, 0.7 * C.END, C.END, 1.0, 0.0, smooth=True)
    fill = m("COSINE", m("MULTIPLY", m("POWER", s1, 1.5), 0.5 * math.pi))
    half = m("MULTIPLY", m("MULTIPLY", bm, 0.5), b.ramp(s1, 0.0, 1.0, 1.0, 1.0 - C.NARROW, smooth=True))
    wall = b.ramp(ay, m("MULTIPLY", half, 1.0 - C.WALL), m("MULTIPLY", half, 1.0 + C.WALL), 1.0, 0.0, smooth=True)
    vee = m("MINIMUM", m("MULTIPLY", m("MULTIPLY", ay, h["vee"]), m("SUBTRACT", 1.0, s1)), h["depth"])
    down = m("MULTIPLY", m("MULTIPLY", m("SUBTRACT", vee, h["depth"]), fill), wall)
    ds = m("SUBTRACT", s, C.TAIL["at"])
    ahead = m("LESS_THAN", ds, 0.0)
    along = _exp2(b, m("DIVIDE", ds, m("MULTIPLY_ADD", ahead, C.TAIL["front"] - C.TAIL["back"], C.TAIL["back"])))
    wider = m("MULTIPLY", bm, m("MULTIPLY_ADD", s, 0.5, 1.0))
    r = m("DIVIDE", ay, wider)
    up = m("MULTIPLY", m("MULTIPLY", h["tail"], along), _exp2(b, m("DIVIDE", r, C.TAIL["wide"])))
    line = m("MULTIPLY_ADD", m("MAXIMUM", x, 0.0), C.RIDGE["out"], m("MULTIPLY", bm, 0.5 * C.RIDGE["at"]))
    away = _exp2(b, m("DIVIDE", m("SUBTRACT", ay, line), m("MULTIPLY", bm, C.RIDGE["wide"])))
    ridge = m("MULTIPLY", m("MULTIPLY", m("MULTIPLY", h["depth"], C.RIDGE["high"]), away),
              m("EXPONENT", m("DIVIDE", s, -C.RIDGE["back"])))
    z = m("MULTIPLY", m("MULTIPLY_ADD", m("ADD", down, up), begin, m("MULTIPLY", ridge, beside)), end)
    edge = m("MULTIPLY", m("MULTIPLY", _exp2(b, m("DIVIDE", m("SUBTRACT", ay, half), m("MULTIPLY", bm, 0.10))),
                           m("MULTIPLY_ADD", s1, 0.65, 0.35)), m("LESS_THAN", s, 1.0))
    wash = m("MULTIPLY", m("MULTIPLY", b.ramp(s, 0.15, 0.8, 0.0, 1.0, smooth=True), _exp2(b, m("DIVIDE", r, 0.30))),
             m("EXPONENT", m("MULTIPLY", s, -0.45)))
    white = m("MULTIPLY", m("MULTIPLY_ADD", edge, 0.9, m("MULTIPLY", wash, 1.25)), begin)
    white = m("MINIMUM", white, 1.0)
    on = m("MINIMUM", m("DIVIDE", h["depth"], 0.15), 1.0)
    return z, m("MULTIPLY", m("MULTIPLY", white, end), on), m("MULTIPLY", m("MULTIPLY", m("MULTIPLY", fill, wall), begin), on)


def _group(name: str, sockets_in, sockets_out, write) -> bpy.types.NodeTree:
    from . import surroundings as S
    ng = next((g for g in bpy.data.node_groups if g.library is None and g.get("fr_fast_tree") == name), None)
    if ng is not None and ng.get("fr_fast_v") == VERSION:
        return ng
    if ng is None:
        ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
        ng["fr_fast_tree"] = name
    ng.interface.clear()
    for n, kind in sockets_in:
        ng.interface.new_socket(n, in_out="INPUT", socket_type="NodeSocket" + kind)
    for n, kind in sockets_out:
        ng.interface.new_socket(n, in_out="OUTPUT", socket_type="NodeSocket" + kind)
    ng.nodes.clear()
    write(S._NB(ng))
    ng["fr_fast_v"] = VERSION
    return ng


def _in_her_frame(b, i: dict, x, y) -> tuple:
    """(ahead of her middle, to port of it) of a place, with her where she was put."""
    m = b.math
    dx, dy = m("SUBTRACT", x, i["Middle X"]), m("SUBTRACT", y, i["Middle Y"])
    return (m("MULTIPLY_ADD", dx, i["Bow X"], m("MULTIPLY", dy, i["Bow Y"])),
            m("SUBTRACT", m("MULTIPLY", dy, i["Bow X"]), m("MULTIPLY", dx, i["Bow Y"])))


def shape_group() -> bpy.types.NodeTree:
    """``shape_nodes`` as a group: X, Y (the sea's own x and y with the vessel where she was built) and her numbers."""
    names = ("X", "Y") + DRIVEN + FIXED

    def write(b):
        g, o = b.new("NodeGroupInput").outputs, b.new("NodeGroupOutput")
        i = {n: g[k] for k, n in enumerate(names)}
        u, v = _in_her_frame(b, i, i["X"], i["Y"])
        got = shape_nodes(b, b.math("SUBTRACT", i["Transom"], u), b.math("SUBTRACT", v, i["Side"]),
                               {"depth": i["Depth"], "long": b.math("MAXIMUM", i["Long"], 0.01), "tail": i["Tail"],
                                "wet": b.math("MAXIMUM", i["Wet"], 0.01), "beam": b.math("MAXIMUM", i["Beam"], 0.01), "vee": i["Vee"]})
        for k, v in enumerate(got):
            b.put(o.inputs[k], v)
    return _group(SHAPE, [(n, "Float") for n in names], [(n, "Float") for n in ("Height", "White", "Smooth")], write)


def to_rest(b, vessel):
    """The matrix from the sea's own coordinates now to those with the vessel where she was built (sea⁻¹ · rig⁻¹ · sea):
    her motion, her way through the scene and her trim taken off again."""
    def of(ob):
        n = b.new("GeometryNodeObjectInfo", transform_space="ORIGINAL")
        b.put(n.inputs["Object"], ob)
        return n.outputs["Transform"]

    def inv(m):
        n = b.new("FunctionNodeInvertMatrix")
        b.put(n.inputs[0], m)
        return n.outputs[0]

    def times(p, q):
        n = b.new("FunctionNodeMatrixMultiply")
        b.put(n.inputs[0], p)
        b.put(n.inputs[1], q)
        return n.outputs[0]
    sea = of(b.new("GeometryNodeSelfObject").outputs[0])
    return times(inv(sea), times(inv(of(vessel)), sea))


def group() -> bpy.types.NodeTree:
    """The modifier's tree: the faces round the hollow cut finer, moved, ``ATTR`` written. The waves came first: the hollow
    rides on them. Its edge does not move, so the cut leaves no crack."""
    shape = shape_group()
    names = DRIVEN + FIXED

    def write(b):
        g, o = b.new("NodeGroupInput").outputs, b.new("NodeGroupOutput")
        geo, vessel = g[0], g[1]
        i = {n: g[k + 2] for k, n in enumerate(names)}
        M = to_rest(b, vessel)
        pos = b.sep(b.new("GeometryNodeInputPosition").outputs[0])

        def rest(dx, dy):
            n = b.new("FunctionNodeTransformPoint")
            b.put(n.inputs["Vector"], b.comb(b.math("ADD", pos["X"], dx), b.math("ADD", pos["Y"], dy), 0.0))
            b.put(n.inputs["Transform"], M)
            return b.sep(n.outputs[0])

        def at(dx, dy):
            q = rest(dx, dy)
            n = b.new("GeometryNodeGroup")
            n.node_tree = shape
            b.put(n.inputs[0], q["X"])
            b.put(n.inputs[1], q["Y"])
            for k, name in enumerate(names):
                b.put(n.inputs[k + 2], i[name])
            return n.outputs[0], n.outputs[1], n.outputs[2]
        # the faces near it: the box the shape lives in, wider by their own size
        q = rest(0.0, 0.0)
        u, v = _in_her_frame(b, i, q["X"], q["Y"])
        aft, off = b.math("SUBTRACT", i["Transom"], u), b.math("ABSOLUTE", b.math("SUBTRACT", v, i["Side"]))
        size = b.math("SQRT", b.new("GeometryNodeInputMeshFaceArea").outputs[0])
        more = b.math("MULTIPLY", size, 1.6)
        back = b.math("MULTIPLY", i["Long"], core.END)
        wide = b.math("MULTIPLY_ADD", back, core.WIDE[1], b.math("MULTIPLY", i["Beam"], core.WIDE[0]))
        there = b.math("MULTIPLY", b.math("MULTIPLY", b.math("LESS_THAN", off, b.math("ADD", wide, more)),
                                          b.math("LESS_THAN", aft, b.math("ADD", back, more))),
                       b.math("MULTIPLY", b.math("GREATER_THAN", b.math("ADD", i["Wet"], aft),
                                                 b.math("MULTIPLY", more, -1.0)),
                              b.math("GREATER_THAN", i["Depth"], 0.01)))
        part = b.new("GeometryNodeSeparateGeometry", domain="FACE")
        b.put(part.inputs["Geometry"], geo)
        b.put(part.inputs["Selection"], there)
        # one level for all of them (levels that meet would tear): from the size of those in the hollow, at every frame. The
        # sea's faces are long and narrow away from the camera: their longest edge counts
        ends = b.new("GeometryNodeInputMeshEdgeVertices")
        edge = b.vec("LENGTH", b.vec("SUBTRACT", ends.outputs["Position 1"], ends.outputs["Position 2"]))
        mid = b.math("MULTIPLY", b.math("LESS_THAN", off, b.math("MULTIPLY", i["Beam"], 0.8)),
                     b.math("MULTIPLY", b.math("LESS_THAN", aft, i["Long"]), b.math("GREATER_THAN", aft, 0.0)))
        stat = b.new("GeometryNodeAttributeStatistic", data_type="FLOAT", domain="EDGE")
        b.put(stat.inputs["Geometry"], part.outputs["Selection"])
        b.put(stat.inputs["Selection"], mid)
        b.put(next(s for s in stat.inputs if s.name == "Attribute" and s.enabled), edge)
        mean, spread = (next(s for s in stat.outputs if s.name == k and s.enabled) for k in ("Mean", "Standard Deviation"))
        # (no edge in it at all: the sea's faces are larger than the hollow there, those round it count)
        alls = b.new("GeometryNodeAttributeStatistic", data_type="FLOAT", domain="EDGE")
        b.put(alls.inputs["Geometry"], part.outputs["Selection"])
        b.put(next(s for s in alls.inputs if s.name == "Attribute" and s.enabled), edge)
        round_ = next(s for s in alls.outputs if s.name == "Mean" and s.enabled)
        none = b.math("LESS_THAN", mean, 1e-6)
        mean = b.math("MULTIPLY_ADD", none, round_, b.math("ADD", mean, spread))
        often = b.math("LOGARITHM", b.math("MAXIMUM", b.math("DIVIDE", mean, b.math("MULTIPLY", i["Beam"], CUT)), 1.0), 2.0)
        # (while playing coarser: ~30 ms a frame at the render's fineness, measured in tasks/0838)
        often = b.math("SUBTRACT", often, b.math("MULTIPLY", b.new("GeometryNodeIsViewport").outputs[0], float(VIEW_LESS)))
        level = b.math("MINIMUM", b.math("MAXIMUM", b.math("ROUND", often), 0.0), float(LEVELS))
        whole = b.new("FunctionNodeFloatToInt")
        b.put(whole.inputs[0], level)
        cut = b.new("GeometryNodeSubdivideMesh")
        b.put(cut.inputs["Mesh"], part.outputs["Selection"])
        b.put(cut.inputs["Level"], whole.outputs[0])
        z, white, glass = at(0.0, 0.0)
        e = b.math("MULTIPLY", i["Beam"], 0.03)
        slope = [b.math("DIVIDE", b.math("SUBTRACT", at(*d)[0], z), e) for d in ((e, 0.0), (0.0, e))]
        rgba = b.new("FunctionNodeCombineColor")
        for k, v in enumerate((*slope, white, glass)):
            b.put(rgba.inputs[k], v)
        colour = rgba.outputs[0]
        keep = b.new("GeometryNodeStoreNamedAttribute", data_type="FLOAT_COLOR", domain="POINT")
        b.put(keep.inputs["Geometry"], cut.outputs[0])
        keep.inputs["Name"].default_value = ATTR
        b.put(next(s for s in keep.inputs if s.name == "Value" and s.enabled), colour)
        move = b.new("GeometryNodeSetPosition")
        b.put(move.inputs["Geometry"], keep.outputs[0])
        b.put(move.inputs["Offset"], b.comb(0.0, 0.0, z))
        join = b.new("GeometryNodeJoinGeometry")
        b.put(join.inputs[0], move.outputs[0])
        b.put(join.inputs[0], part.outputs["Inverted"])
        b.put(o.inputs[0], join.outputs[0])
    return _group(GROUP, [("Geometry", "Geometry"), ("Vessel", "Object")] + [(n, "Float") for n in names],
                  [("Geometry", "Geometry")], write)


# ---------------------------------------------------------------------------
# spray
# ---------------------------------------------------------------------------

def spray_material() -> bpy.types.Material:
    """Torn white water: streaks that fly out with it, opener the longer it flies (``fr_q``: along the chine, m; age; s)."""
    from . import surroundings as S
    mat = next((m for m in bpy.data.materials if m.get("fr_env") == SPRAY and m.library is None), None)
    if mat is not None and mat.get("fr_fast_v") == VERSION:
        return mat
    if mat is None:
        mat = bpy.data.materials.new(S.MAT_PREFIX + "fast spray")
        mat["fr_env"] = SPRAY
    mat.use_nodes = True
    t = S._NT(mat)
    b = S._NB(t.nt)
    q = b.sep(b.new("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="fr_q").outputs["Vector"])
    # one place on the water that flies: when it left (Z = now - age) and where (X, in beams)
    at = b.comb(b.math("MULTIPLY", q["X"], 7.0), b.math("MULTIPLY", q["Z"], 24.0), b.math("MULTIPLY", q["Y"], 2.2))
    n = b.new("ShaderNodeTexNoise", noise_dimensions="3D")
    b.put(n.inputs["Vector"], at)
    n.inputs["Scale"].default_value = 1.0
    n.inputs["Detail"].default_value = 8.0
    n.inputs["Roughness"].default_value = 0.78
    level = b.ramp(q["Y"], 0.0, 1.0, *SHEET["level"])
    alpha = b.math("MULTIPLY", b.ramp(n.outputs[0], b.math("SUBTRACT", level, 0.05), b.math("ADD", level, 0.13), 0.0, 1.0),
                   b.ramp(q["Y"], 0.36, 0.80, SHEET["white"], 0.0, smooth=True))
    # (where the sheet bends over and is seen along itself it thins out: a hard, straight line otherwise)
    geo = b.new("ShaderNodeNewGeometry").outputs
    along = b.math("ABSOLUTE", b.vec("DOT_PRODUCT", geo["Normal"], geo["Incoming"]))
    alpha = b.math("MULTIPLY", alpha, b.ramp(along, 0.04, 0.45, 0.0, 1.0, smooth=True))
    alpha = b.math("MULTIPLY", alpha, b.ramp(q["Y"], 0.04, 0.26, 0.0, 1.0))
    # (gone before it falls back and thin where it leaves her: the water stands higher there, and a sheet that cuts into it ends
    # in a straight line)
    foam = S._principled(t, S.sea_core.FOAM, 0.6)
    clear, mix = t.node("ShaderNodeBsdfTransparent"), t.node("ShaderNodeMixShader", Fac=alpha)
    t.link(clear.outputs[0], mix.inputs[1])
    t.link(foam, mix.inputs[2])
    t.link(mix.outputs[0], t.node("ShaderNodeOutputMaterial").inputs["Surface"])
    mat["fr_fast_v"] = VERSION
    return mat


def spray_group() -> bpy.types.NodeTree:
    """The water her chines throw aside: a few thin sheets on each side, every point of them on the path a drop takes that left
    the chine there (closed form: no simulation, any frame first), torn open by the material. They start at the still water
    beside her, wherever she sails (her way and heading; not her trim)."""
    names = ("Much", "Aft", "Out", "Wet") + FIXED

    def write(b):
        g, o = b.new("NodeGroupInput").outputs, b.new("NodeGroupOutput")
        i = {n: g[k + 2] for k, n in enumerate(names)}
        m = b.math
        t = b.new("GeometryNodeInputSceneTime").outputs["Seconds"]
        # where she is now: the place of her middle and which way her bow points, level
        rig = b.new("GeometryNodeObjectInfo", transform_space="ORIGINAL")
        b.put(rig.inputs["Object"], g[1])
        me = b.new("GeometryNodeObjectInfo", transform_space="ORIGINAL")
        b.put(me.inputs["Object"], b.new("GeometryNodeSelfObject").outputs[0])

        def through(mat, v, back=False):
            if back:
                n = b.new("FunctionNodeInvertMatrix")
                b.put(n.inputs[0], mat)
                mat = n.outputs[0]
            n = b.new("FunctionNodeTransformPoint")
            b.put(n.inputs["Vector"], v)
            b.put(n.inputs["Transform"], mat)
            return n.outputs[0]

        def now(v):
            return through(me.outputs["Transform"], through(rig.outputs["Transform"], through(me.outputs["Transform"], v)),
                           True)
        mid = now(b.comb(i["Middle X"], i["Middle Y"], 0.0))
        bow = b.vec("SUBTRACT", now(b.comb(m("ADD", i["Middle X"], i["Bow X"]), m("ADD", i["Middle Y"], i["Bow Y"]), 0.0)), mid)
        bow = b.sep(b.vec("NORMALIZE", b.vec("MULTIPLY", bow, (1.0, 1.0, 0.0))))
        at = b.sep(mid)

        def noise(x, y, seed, detail=1.5):
            n = b.new("ShaderNodeTexNoise", noise_dimensions="3D")
            b.put(n.inputs["Vector"], b.comb(x, y, seed))
            n.inputs["Scale"].default_value = 1.0
            n.inputs["Detail"].default_value = detail
            return n.outputs[0]
        join = b.new("GeometryNodeJoinGeometry")
        nx, ny = SHEET["n"]
        for side in (1.0, -1.0):
            for layer in range(SHEET["layers"]):
                share = (layer + 1.0) / SHEET["layers"]
                net = b.new("GeometryNodeMeshGrid")
                net.inputs["Size X"].default_value = net.inputs["Size Y"].default_value = 1.0
                net.inputs["Vertices X"].default_value, net.inputs["Vertices Y"].default_value = nx, ny
                uv = b.sep(net.outputs["UV Map"])
                q, a = uv["X"], uv["Y"]                               # along the chine, how long it has flown (0 … 1)
                x0 = m("MULTIPLY", i["Wet"], m("SUBTRACT", m("MULTIPLY", q, 0.95), 0.95))
                vy0 = m("MULTIPLY", i["Out"], 0.25 + 0.75 * share)
                rise = m("MULTIPLY", vy0, m("ADD", i["Vee"], 0.05 + 0.18 * share))
                fly = m("DIVIDE", m("MULTIPLY", m("MAXIMUM", rise, 0.2), 2.0), 9.81)
                age = m("MULTIPLY", m("MULTIPLY", a, fly), 1.15)
                left = m("SUBTRACT", t, age)                          # when it left the chine
                xb = m("DIVIDE", x0, i["Beam"])
                push = b.ramp(noise(m("MULTIPLY", xb, 2.2), m("MULTIPLY", left, 5.0), 3.0 * side + layer), 0.3, 0.7, 0.45, 1.05)
                push = m("MULTIPLY", push, b.ramp(q, 0.0, 0.12, 0.2, 1.0, smooth=True))
                x = m("MULTIPLY_ADD", m("MULTIPLY", i["Aft"], 0.9), age, x0)
                y = m("MULTIPLY_ADD", m("MULTIPLY", vy0, push), age, m("MULTIPLY", i["Beam"], 0.47))
                z = m("SUBTRACT", m("MULTIPLY", m("MULTIPLY", rise, push), age), m("MULTIPLY", m("MULTIPLY", age, age), 4.905))
                u = m("SUBTRACT", i["Transom"], x)
                v = m("MULTIPLY_ADD", y, side, i["Side"])
                px = m("ADD", m("SUBTRACT", m("MULTIPLY", bow["X"], u), m("MULTIPLY", bow["Y"], v)), at["X"])
                py = m("ADD", m("MULTIPLY_ADD", bow["Y"], u, m("MULTIPLY", bow["X"], v)), at["Y"])
                keep = b.new("GeometryNodeStoreNamedAttribute", data_type="FLOAT_VECTOR", domain="POINT")
                b.put(keep.inputs["Geometry"], net.outputs["Mesh"])
                keep.inputs["Name"].default_value = "fr_q"
                # how open it is torn: by the way it has flown until it falls back, and at the sheet's two ends (no edge is cut)
                torn = m("DIVIDE", age, m("MAXIMUM", m("MULTIPLY", m("MULTIPLY", rise, push), 2.0 / 9.81), 1e-3))
                ends = m("MAXIMUM", b.ramp(q, 0.0, 0.22, 1.0, 0.0), b.ramp(q, 0.72, 1.0, 0.0, 1.0))
                b.put(next(s for s in keep.inputs if s.name == "Value" and s.enabled),
                      b.comb(m("ADD", xb, 11.0 * layer + 5.0 * side), m("MINIMUM", m("MAXIMUM", torn, ends), 1.0), left))
                put = b.new("GeometryNodeSetPosition")
                b.put(put.inputs["Geometry"], keep.outputs[0])
                b.put(put.inputs["Position"], b.comb(px, py, z))
                b.put(join.inputs[0], put.outputs[0])
        drop = b.new("GeometryNodeDeleteGeometry", domain="POINT")
        b.put(drop.inputs["Geometry"], join.outputs[0])
        fell = m("LESS_THAN", b.sep(b.new("GeometryNodeInputPosition").outputs[0])["Z"], -0.3)      # (it is gone by then)
        gone = b.new("GeometryNodeInputNamedAttribute", data_type="FLOAT_VECTOR")       # (nothing left of it there: a ray
        gone.inputs["Name"].default_value = "fr_q"                                       # that goes through many ends black)
        gone = m("GREATER_THAN", b.sep(next(s for s in gone.outputs if s.name == "Attribute" and s.enabled))["Y"], 0.86)
        b.put(drop.inputs["Selection"], m("MAXIMUM", m("LESS_THAN", i["Much"], 0.05), m("MAXIMUM", fell, gone)))
        look = b.new("GeometryNodeSetMaterial")
        smooth = b.new("GeometryNodeSetShadeSmooth")
        b.put(smooth.inputs["Mesh"], drop.outputs[0])
        b.put(look.inputs["Geometry"], smooth.outputs[0])
        look.inputs["Material"].default_value = spray_material()
        b.put(o.inputs[0], look.outputs[0])
    return _group(f"{GROUP} spray", [("Geometry", "Geometry"), ("Vessel", "Object")] + [(n, "Float") for n in names],
                  [("Geometry", "Geometry")], write)
