"""Vessel motion at sea (task 0085): the model, the vessel deck and the props heave, pitch and roll with the sea.

How it works (the maths is in ``core/vessel_motion.py``):

* A small rig of empties in the collection "FR Vessel motion": **FR Vessel** sits on the pivot (default: at the
  waterline under the middle of the hull) and carries heave (its z), roll (its x turn) and pitch (its y turn); its
  child **FR Vessel pivot** takes the pivot off again, so its world matrix is the vessel's whole motion
  ``T(pivot + heave) · R(pitch) · R(roll) · T(-pivot)``.
* Every model root, every object of the Vessel deck (not the sea) and every prop gets a **Child Of** constraint
  "FR vessel motion" on FR Vessel pivot: it moves as if it stood on the deck. Joints, cylinders, mechanisms, decals,
  labels, way covers, fades and trails hang on the parts, so they keep working on top of it. The sea, the sky, the
  halls and the cameras get nothing: they stay in the world.
* Each moving channel is a **driver** whose simple expression gives the time in seconds (``frame * fps_base / fps``,
  as the sea's waves use) and **built-in sine modifiers** on it, one per wave (amplitude, frequency, phase from
  ``core``). No Python runs: it plays with "Auto Run Python Scripts" off, in the render queue and at any frame rate,
  and the vessel stays in step with the waves the sea shows. (A driver expression may hold 255 characters, too
  few for 30 sines; keys would have to be baked again whenever the animation's length or speed changes.)
* **Stays still**: picked subassemblies keep their place in the world: "Still" takes the whole motion out (a
  constraint on the inverse rig), "Level" only roll and pitch (heave stays). Their joints still work, as if the
  vessel lay still.

* **A lift** (task 0817): a load on a crane's hook gets the ship's motion from the hook, once. Its own model stands on
  the ship too, so its parts first get "FR vessel off" (a Child Of that takes the motion of what they stand on out
  again), then the hang's own constraint, whose empty rides on the hook. The empties that carry a multi-crane lift
  (load and spreaders) and one that holds a load set down ride on the ship themselves, as the crane does; a load set
  down on something that stays still (a quay picked as Still, the seabed) stays there. ``_layout`` says which object
  gets which constraint, in which order.

Nothing is made while vessel motion is off or the surroundings are not the Open sea or the Vessel deck: such a
project is exactly as before (no rig, no constraints, no swell in the sea).

**On an ocean type** (task 0403): the vessel moves by the type's own sea – the rows it draws (``surroundings
.own_waves``: its swells, the current's Doppler, "Height for the picture" in them) through ``core.spec_motion`` (one
set of hull gains, roll damping that grows with the roll, natural periods by the hull's size). No swell is added to
such a sea, no table scales it; the heading is the sea's own "Waves from" (one direction). Custom (Calm / Rough /
From the wind) moves exactly as before: the tables, the added swell, the rig key byte for byte.

**Several vessels, sailing** (task 0839b): with vessels in ``settings(scene).ships`` the module ``vessel_sail`` says what
moves with which vessel and keeps a rig for each; an empty list is the one vessel of this module, as before.
"""

from __future__ import annotations

import contextlib
import json
import math

import bpy
from bpy.app.handlers import persistent
from mathutils import Matrix, Vector

from ..core import surroundings as S
from ..core import units_text as ut
from ..core import vessel_motion as core

COLLECTION = "FR Vessel motion"
TAG = "fr_vessel"                 # on the rig's empties (value: their role)
CON = "FR vessel motion"          # Child Of on everything that moves with the vessel
CON_STILL = "FR vessel still"     # Child Of on the inverse rig: stays where it is in the world
CON_LEVEL = "FR vessel level"     # Child Of on the inverse rig without heave: stays level, heaves with the vessel
CON_OFF = "FR vessel off"         # Child Of on a load in a lift: the motion of what it stands on, taken out (0817)
CONSTRAINTS = (CON, CON_STILL, CON_LEVEL, CON_OFF)
CON_ROLE = {CON: "pivot", CON_STILL: "still_pivot", CON_LEVEL: "level_pivot"}
HANGS = ("FR hang", "FR multi hang")   # the lifts' own Child Of (``lifting_rig.CON``, ``lifting_multi_table.CON``)
ORDER = {CON: 0, CON_OFF: 1, HANGS[0]: 2, HANGS[1]: 2, CON_STILL: 3, CON_LEVEL: 3,
         "FR float": 9}                # task 0840b (``floaters.CON``): what floats goes its own way, whatever moved it before
ASHORE = "fr_ashore"              # on the empty of a load set down: "STILL" / "LEVEL" = what it stands on (none: rides)
KINDS = ("SEA", "DECK")           # surroundings a vessel can move in
NAMES = {"vessel": "FR Vessel", "pivot": "FR Vessel pivot", "still": "FR Vessel still",
         "still_pivot": "FR Vessel still pivot", "level": "FR Vessel level", "level_pivot": "FR Vessel level pivot",
         "unheave": "FR Vessel no heave", "still_trim": "FR Vessel still trim", "level_trim": "FR Vessel level trim"}
MODES = (("STILL", "Still", "Stays where it is in the world: no heave, pitch or roll (a motion-compensated gangway "
                            "or a hook that holds its place)"),
         ("LEVEL", "Level", "Stays level: roll and pitch are taken out, it still rises and falls with the vessel"))

_STATE = {"resting": 0, "busy": False, "sig": {}}


# =============================================================================
# settings and what they mean
# =============================================================================


def settings(scene):
    return scene.fresing.vessel


def effective(scene) -> bool:
    """Vessel motion is on and the surroundings are a sea a vessel moves in."""
    s = scene.fresing
    return bool(s.vessel.enabled) and s.background in KINDS


def moves(scene) -> bool:
    """There is a rig: vessel motion is on, or a fast boat lifts and trims with her speed (task 0838d) on a still ride."""
    if effective(scene):
        return True
    from . import wake_fast
    return scene.fresing.background in KINDS and wake_fast.boat(scene) is not None


def _surroundings():
    from . import surroundings
    return surroundings


def _sea_object():
    sur = _surroundings()
    for ob in bpy.data.objects:
        if ob.get(sur.TAG) == "sea":
            return ob
    return None


def _bft(s) -> float | None:
    """The wind's Beaufort force when the sea follows the wind (sea state WIND, task 0109), else None."""
    return _surroundings().sea_wind(s)[0] if s.sea_state == "WIND" else None


def spec(s):
    """The ocean type's ``core.sea.Spec`` of the scene's sea (``s`` = scene.fresing), or None: Custom (task 0403)."""
    return _surroundings().sea_spec(s)


def swell_rows(s) -> list:
    """The long swell the sea gets while vessel motion is on (``s`` = scene.fresing); [] otherwise – and always on an
    ocean type (task 0403: the type's own swells move the vessel)."""
    if not (s.vessel.enabled and s.background in KINDS) or spec(s) is not None:
        return []
    return [w.as_tuple() for w in core.swell(s.sea_state, s.vessel.heading, _bft(s), _bow(s))]


def swell_key(s) -> str:
    """Part of the surroundings' settings key: the sea is built again when the swell changes ('' = none)."""
    rows = swell_rows(s)
    if not rows:
        return ""
    bft = _bft(s)
    bow = _bow(s)
    return f"{s.vessel.heading}" + (f"|{bft:.2f}" if bft is not None else "") + (f"|bow{bow:.0f}" if bow != 180.0 else "")


def _bow(s) -> float:
    """Scene azimuth of the bow (task 0125: the swell's heading turns with it)."""
    return _surroundings().bow_az(s.id_data)


def _sea_rows(scene) -> tuple[list, float | None]:
    """(rows, crest push): an ocean type's rows as the sea draws them (amp, dx, dy, k, phase, omega) and its push, or
    today's waves of Calm / Rough / From the wind (5 numbers, deep water) and None."""
    s = scene.fresing
    if spec(s) is not None:
        rows, lam = _surroundings().own_waves(s)
        return [tuple(float(v) for v in r) for r in rows], float(lam)
    return [w.as_tuple() for w in _sea_waves(scene)], None


def _sea_waves(scene) -> list:
    """The sea's own waves (``core/sea.py`` through the surroundings), as the vessel feels them."""
    sur = _surroundings()
    s = scene.fresing
    return core.waves_from_tuples(sur._waves(s.sea_state, (), sur.sea_wind(s)))


def hull(scene) -> dict | None:
    """Where the vessel is (world, at rest): its middle, length, beam and the water's height. None: no sea."""
    sur = _surroundings()
    s = scene.fresing
    root = sur.root_object()
    sea = _sea_object()
    if root is None or sea is None or not root.get("fr_kind") or root.get("fr_kind") not in KINDS:
        return None
    mn = Vector(root.get("fr_min", (0.0, 0.0, 0.0)))
    mx = Vector(root.get("fr_max", (1.0, 1.0, 1.0)))
    # from the parent chain: a sea made a moment ago has no world matrix yet
    at = (root.matrix_basis @ sea.matrix_parent_inverse @ sea.matrix_basis).translation if sea.parent == root \
        else sea.matrix_basis.translation
    water = float(at.z)
    if root["fr_kind"] == "DECK":
        size = tuple(max(float(v), 0.05) for v in (mx - mn))
        lay = S.build("DECK", size, s.env_detail, s.water_level, look=s.env_look, ship=sur._ship().current(s))
        if lay.ship is not None:                        # task 0638: the real hull
            mid = lay.ship.middle
            middle = (root.location.x + mid[0], root.location.y + mid[1])
            length, beam = lay.ship.water_length, lay.ship.beam
        else:
            box = next(b for b in lay.parts.get("structure", []) if isinstance(b, S.Box) and b.mat == "hull")
            middle = (root.location.x + box.x, root.location.y + box.y)
            length, beam = box.sx, box.sy
    else:
        middle = ((mn.x + mx.x) / 2, (mn.y + mx.y) / 2)
        length, beam = float(mx.x - mn.x), float(mx.y - mn.y)
    low = core.SPEC_MIN if spec(s) is not None else (core.MIN_LENGTH, core.MIN_BEAM)     # task 0403: a small boat
    return {"middle": middle, "length": max(length, low[0]), "beam": max(beam, low[1]),
            "water": water, "sea_xy": (float(at.x), float(at.y)),
            "model_middle": ((mn.x + mx.x) / 2, (mn.y + mx.y) / 2)}


def _fleet():
    from . import vessel_sail
    return vessel_sail


def _own_hull(scene):
    """The scene's own vessel of a list of vessels (``vessel_sail.Hull``, task 0839b), or None."""
    if not len(settings(scene).ships):
        return None
    f = _fleet()
    sh = f.own(scene)
    return f.hull(scene, sh) if sh is not None else None


def size(scene) -> tuple[float, float]:
    """Length and beam the motion uses (read from the deck or the model, or the user's own)."""
    v = settings(scene)
    mine = _own_hull(scene)
    if mine is not None:
        return mine.length, mine.beam
    if not v.auto_size:
        low = core.SPEC_MIN if spec(scene.fresing) is not None else (core.MIN_LENGTH, core.MIN_BEAM)
        return max(v.length, low[0]), max(v.beam, low[1])
    h = hull(scene)
    return (h["length"], h["beam"]) if h else core.REFERENCE_SIZE


def pivot(scene) -> Vector | None:
    """The point the vessel turns about (world, at rest)."""
    v = settings(scene)
    if v.pivot_mode == "PICK":
        return Vector(v.pivot)
    h = hull(scene)
    if h is None:
        return None
    mine = _own_hull(scene)
    if mine is not None:
        return Vector(mine.pivot)
    x, y = h["middle"] if scene.fresing.background == "DECK" else h["model_middle"]
    return Vector((x, y, h["water"]))


def core_settings(scene) -> core.Settings | None:
    h = hull(scene)
    if h is None:
        return None
    s = scene.fresing
    v = s.vessel
    length, beam = size(scene)
    mine = _own_hull(scene)
    middle = h["middle"] if mine is None else mine.mid
    centre = (middle[0] - h["sea_xy"][0], middle[1] - h["sea_xy"][1])
    from ..core import sea as sea_core
    return core.Settings(state=s.sea_state, heading=v.heading, strength=v.strength / 100.0, length=length, beam=beam,
                         roll_period=v.roll_period, centre=centre, bft=_bft(s), bow_az=_bow(s),
                         sea=sea_core.motion_key(spec(s)))


def motion(scene) -> core.Motion | None:
    """The vessel's motion now: on an ocean type ``core.spec_motion`` of the type's own rows, else today's
    ``core.motion`` (tables + swell). The one function the rig and the 3D page ask (task 0403)."""
    st = core_settings(scene)
    if st is None:
        return None
    return _motion(scene, st)


def _motion(scene, st: core.Settings) -> core.Motion:
    if st.sea:
        rows, lam = _sea_rows(scene)
        mo, _zeta = core.spec_motion(rows, st.length, st.beam, st.centre, st.roll_period, st.strength,
                                     lam=lam or 0.0)
        return mo
    return core.motion(st, _sea_waves(scene))


# =============================================================================
# holding the vessel still while something measures the model
# =============================================================================


def _constraints(scene=None, floats: bool = False):
    """(object, its constraint) for the vessel's own; ``floats``: and what the water holds (task 0840b)."""
    for ob in (scene.objects if scene is not None else bpy.data.objects):
        for con in ob.constraints:
            if con.name in CONSTRAINTS and con.type == "CHILD_OF" or floats and con.name == "FR float":
                yield ob, con


@contextlib.contextmanager
def at_rest(scene, winches: bool = False):
    """Inside: the model, deck and props stand where they would on a still sea (the surroundings measure the model,
    a model update rebuilds joints from world places), a crane's winch at sea stands still (task 0858d; ``winches``:
    it goes on, for a reader that puts the ship's motion back itself). Nested uses are fine; sync() waits until the outermost
    ends."""
    from . import winch_sea
    with contextlib.nullcontext() if winches else winch_sea.slack(scene), _held(scene):
        yield


@contextlib.contextmanager
def _held(scene):
    _STATE["resting"] += 1
    muted = []
    try:
        if _STATE["resting"] == 1:
            for ob, con in _constraints(scene, floats=True):
                if not con.mute:
                    con.mute = True
                    muted.append((ob.name, con.name))     # names: an object may be deleted inside (model update)
            if muted:
                bpy.context.view_layer.update()
        yield
    finally:
        _STATE["resting"] -= 1
        for ob_name, con_name in muted:
            ob = bpy.data.objects.get(ob_name)
            con = ob.constraints.get(con_name) if ob is not None else None
            if con is not None:
                con.mute = False
        if muted:
            bpy.context.view_layer.update()


# =============================================================================
# the rig
# =============================================================================


def _collection(scene) -> bpy.types.Collection:
    col = bpy.data.collections.get(COLLECTION)
    if col is None:
        from . import live_made
        col = live_made.made("collections", bpy.data.collections.new(COLLECTION))
    if col.name not in scene.collection.children:
        scene.collection.children.link(col)
    return col


def rig(role: str = "pivot"):
    ob = bpy.data.objects.get(NAMES[role])
    return ob if ob is not None and ob.get(TAG) == role else None


def _empty(scene, role: str, parent=None) -> bpy.types.Object:
    ob = rig(role)
    if ob is None:
        from . import live_made
        ob = live_made.made("objects", bpy.data.objects.new(NAMES[role], None))
        ob[TAG] = role
    col = _collection(scene)
    if ob.name not in col.objects:
        col.objects.link(ob)
    ob.empty_display_type = "PLAIN_AXES"
    ob.empty_display_size = 0.5
    ob.hide_render = True
    ob.hide_select = True
    if ob.parent != parent:
        ob.parent = parent
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.rotation_mode = "XYZ"
    return ob


def _clear_drivers(ob) -> None:
    ad = ob.animation_data
    if ad is None:
        return
    for fc in list(ad.drivers):
        ad.drivers.remove(fc)


def _channel(scene, ob, path: str, index: int, base: float, terms) -> None:
    """``ob.path[index]`` = base + sum(amp * sin(phase - omega * t)), t = the scene's time in seconds."""
    fc = ob.driver_add(path, index)
    d = fc.driver
    d.type = "SCRIPTED"
    while d.variables:
        d.variables.remove(d.variables[0])
    for name, prop in (("f", "render.fps"), ("b", "render.fps_base")):
        var = d.variables.new()
        var.name = name
        var.type = "SINGLE_PROP"
        var.targets[0].id_type = "SCENE"
        var.targets[0].id = scene
        var.targets[0].data_path = prop
    # never a small number (CLAUDE.md section 8: Blender wrote 0 for small driver results): T0 seconds on top
    d.expression = f"frame * b / f + {core.T0:.1f}"
    for m in list(fc.modifiers):
        fc.modifiers.remove(m)
    g = fc.modifiers.new("GENERATOR")           # the constant: replaces the driver's own value (the time)
    g.mode = "POLYNOMIAL"
    g.poly_order = 1
    g.use_additive = False
    g.coefficients = (float(base), 0.0)
    for amp, omega, phase in terms:
        m = fc.modifiers.new("FNGENERATOR")
        m.function_type = "SIN"
        m.use_additive = True
        m.amplitude = float(amp)
        m.phase_multiplier = -float(omega)
        m.phase_offset = math.fmod(float(phase) + float(omega) * core.T0, 2 * math.pi)
        m.value_offset = 0.0


def _neg(ch: core.Channel) -> list:
    return [(-a, w, p) for a, w, p in ch.terms]


def _pose(scene, ob, pose: dict | None, lift: float = 0.0, turn: float = 0.0) -> None:
    """A fast boat's lift (its z) and trim (its y turn) on top of ``ob``'s own channels, times ``lift`` and ``turn``: driver
    curves over her live speed, on the delta values (task 0838d). None: nothing."""
    if any(ob.delta_location) or any(ob.delta_rotation_euler):
        ob.delta_location = ob.delta_rotation_euler = (0.0, 0.0, 0.0)
    if pose is None:
        return
    from . import wake_fast
    for path, i, share, vals in (("delta_location", 2, lift, pose["lift"]), ("delta_rotation_euler", 1, turn, pose["turn"])):
        if share:
            wake_fast.drive(ob, path, i, scene, pose["kn"], [share * v for v in vals], timed=pose.get("timed", False))


def _build_rig(scene, mo: core.Motion, p: Vector, need_still: bool, need_level: bool,
               need_unheave: bool = False, pose: dict | None = None) -> None:
    v = _empty(scene, "vessel")
    _clear_drivers(v)
    _pose(scene, v, pose, 1.0, 1.0)
    v.location = (p.x, p.y, p.z)
    v.rotation_euler = (0.0, 0.0, 0.0)
    _channel(scene, v, "location", 2, p.z, mo.heave.terms)
    _channel(scene, v, "rotation_euler", 0, 0.0, mo.roll.terms)
    _channel(scene, v, "rotation_euler", 1, 0.0, mo.pitch.terms)
    piv = _empty(scene, "pivot", v)
    _clear_drivers(piv)
    piv.location = (-p.x, -p.y, -p.z)
    piv.rotation_euler = (0.0, 0.0, 0.0)
    for role, wanted, heave in (("still", need_still, False), ("level", need_level, True)):
        top, low = rig(role), rig(role + "_pivot")
        if not wanted:
            for ob in (low, rig(role + "_trim"), top):
                if ob is not None:
                    bpy.data.objects.remove(ob)
            continue
        # still: T(p) R^-1 T(-p - heave) = the inverse of the vessel's motion; level: T(heave) on top of that
        top = _empty(scene, role)
        _clear_drivers(top)
        top.rotation_mode = "ZYX"                 # Rx(-roll) · Ry(-pitch): the inverse of Ry(pitch) · Rx(roll)
        top.location = (p.x, p.y, p.z)
        top.rotation_euler = (0.0, 0.0, 0.0)
        if heave:
            _channel(scene, top, "location", 2, p.z, mo.heave.terms)
        _channel(scene, top, "rotation_euler", 0, 0.0, _neg(mo.roll))
        _channel(scene, top, "rotation_euler", 1, 0.0, _neg(mo.pitch))
        _pose(scene, top, pose, 1.0 if heave else 0.0)
        mid = rig(role + "_trim")
        if pose is not None:                      # Rx(-roll) · Ry(-pitch) · Ry(-trim)
            mid = _empty(scene, role + "_trim", top)
            _clear_drivers(mid)
            _pose(scene, mid, pose, 0.0, -1.0)
        low = _empty(scene, role + "_pivot", mid if pose is not None else top)
        if pose is None and mid is not None:
            bpy.data.objects.remove(mid)
        _clear_drivers(low)
        _pose(scene, low, pose, -1.0)
        low.location = (-p.x, -p.y, -p.z)
        _channel(scene, low, "location", 2, -p.z, _neg(mo.heave))
    if need_unheave:                  # task 0817: takes the heave of a Level part out again (a load lifted off it)
        ob = _empty(scene, "unheave")
        _clear_drivers(ob)
        ob.location = (0.0, 0.0, 0.0)
        _channel(scene, ob, "location", 2, 0.0, _neg(mo.heave))
        _pose(scene, ob, pose, -1.0)
    elif rig("unheave") is not None:
        bpy.data.objects.remove(rig("unheave"))


def remove(scene=None) -> None:
    """Take vessel motion out of the project completely (constraints, rig, collection)."""
    for ob, con in list(_constraints(scene)):
        ob.constraints.remove(con)
    top = rig("vessel")
    if scene is not None and top is not None and top.get("fr_ship_keyed"):
        _fleet().line_changed(scene)               # (she sails in the built film no more)
    _fleet().remove_rigs(scene)
    for role in ("still_pivot", "level_pivot", "pivot", "still_trim", "level_trim", "still", "level", "unheave", "vessel"):
        ob = rig(role)
        if ob is not None:
            bpy.data.objects.remove(ob)
    col = bpy.data.collections.get(COLLECTION)
    if col is not None and not col.objects:
        bpy.data.collections.remove(col)


# =============================================================================
# what moves
# =============================================================================


def followers(scene) -> list:
    """Every model root, the Vessel deck's objects (not the sea and its spray), the hull foam and the props."""
    from . import build
    sur = _surroundings()
    out = [r for r in build.model_roots(scene) if build.held_on(r) is None]     # (one fixed to a part rides with it: 0859a)
    root = sur.root_object()
    if root is not None and root.get("fr_kind") == "DECK":
        out += [ob for ob in sur._objects(scene) if ob.get(sur.TAG) not in ("sea", "root", "spray")]
    elif root is not None and root.get("fr_kind") == "SEA":       # task 0109: the foam where the hull meets the water
        out += [ob for ob in sur._objects(scene) if ob.get(sur.TAG) == "hull_foam"]
    out += sur.props(scene)
    from . import lifting
    out += [ob for ob in scene.objects if ob.get("fr_load_box")       # box loads of a lifting plan (task 0214)
            or ob.get(lifting.MAT_TAG)]                               # and the mats under a crane (task 0817)
    return out


def marked(scene) -> dict:
    """Objects the user picked to stay still: {object name: "STILL" | "LEVEL"} (only those that still exist)."""
    from . import states
    by = states.by_uid(scene)
    out = {}
    for m in settings(scene).still:
        ob = by.get(m.uid)
        if ob is not None:
            out[ob.name] = m.mode
    from . import platforms
    for name in platforms.kept_still(scene):                # task 0857e: a platform on cylinders kept still at sea
        out.setdefault(name, "STILL")
    return out


def _still_owners(scene, marks: dict) -> dict:
    """Which objects get the still/level constraint: the top of each marked subassembly in Blender's own tree (a
    part a joint from outside moves hangs under that joint's empty: it gets its own)."""
    from . import build, logic
    if not marks:
        return {}
    tree = logic.Tree(scene)
    mode_of: dict[str, str] = {}
    objs = {ob.name: ob for ob in scene.objects}
    for name, mode in marks.items():
        ob = objs.get(name)
        if ob is None:
            continue
        # a mark inside another mark: the outer one wins
        p, inside = build.logical_parent(ob), False
        while p is not None:
            if p.name in marks:
                inside = True
                break
            p = build.logical_parent(p)
        if inside:
            continue
        mode_of[name] = mode
        for d in tree.descendants(ob):
            mode_of.setdefault(d.name, mode)
    owners = {}
    for name, mode in mode_of.items():
        ob = objs[name]
        p = ob.parent
        covered = False
        while p is not None:
            if p.name in mode_of:
                covered = True
                break
            p = p.parent
        if not covered:
            owners[name] = mode
    return owners


def _in_lifts(scene) -> tuple[dict, list]:
    """The lifts now (task 0817): ({object name: (object, the empty its hang's Child Of follows)}, [(empty, the roots of the
    cranes that hold it, none for a load set down)] of the empties that hang on nothing)."""
    from . import lifting, lifting_multi, lifting_rig
    pl = lifting.plan(scene)
    hung, free = {}, {}
    for ld in pl.loads:
        for ob in lifting_rig.top_objects(ld):
            c = ob.constraints.get(HANGS[0])
            if c is None or c.target is None:
                continue
            hung[ob.name] = (ob, c.target)
            if c.target.parent is None:                       # set down: the empty stands by itself
                free[c.target.name] = (c.target, [])
    roots = {c.name: c.root for c in pl.cranes if c.root is not None}
    for it in pl.multi_lifts:
        held = [roots[r.crane] for r in it.cranes if r.crane in roots]
        for objs in lifting_multi.body_objects(scene, it):
            for ob in objs:
                c = ob.constraints.get(HANGS[1])
                if c is not None and c.target is not None:
                    hung[ob.name] = (ob, c.target)
                    free[c.target.name] = (c.target, held)
    return hung, list(free.values())


def _mode(ob, moving: set, owners: dict) -> str:
    """How ``ob`` moves by what it hangs on in Blender's tree (itself too): "STILL" / "LEVEL" (a mark, or nothing of it
    rides: "STILL"), "" = with the vessel."""
    from . import build
    rides = False
    while ob is not None:
        if ob.name in owners:
            return owners[ob.name]
        rides = rides or ob.name in moving
        ob = build.above(ob)
    return "" if rides else "STILL"


def _nearest_crane(scene, ob):
    from . import lifting
    at = ob.matrix_basis.translation
    return min((c.root for c in lifting.plan(scene).cranes if c.root is not None),
               key=lambda r: (r.matrix_basis.translation - at).length, default=None)


def _layout(scene, owners: dict) -> tuple[dict, dict]:
    """({object name: (object, [(constraint name, rig role)] in their order)}, {object name: mode} of the marks and of
    everything a lift moves) – the one place that says what moves with the vessel, and how (with several vessels:
    ``vessel_sail.layout``)."""
    if len(settings(scene).ships):
        return _fleet().layout(scene, owners)
    from . import lifting
    base = {ob.name: ob for ob in followers(scene)}
    hung, free = _in_lifts(scene)
    moving = set(base) - set(hung)
    marks = {CON_STILL if m == "STILL" else CON_LEVEL: m for m in ("STILL", "LEVEL")}
    con_of = {m: c for c, m in marks.items()}
    want: dict[str, tuple] = {}

    def add(ob, name, role=None):
        want.setdefault(ob.name, (ob, []))[1].append((name, role or CON_ROLE[name]))

    modes = dict(owners)
    for name in base:
        if name in moving:
            add(base[name], CON)
    for ob in base.values():                         # a mat moves like the crane on it
        if ob.get(lifting.MAT_TAG) and ob.name in moving:
            root = _nearest_crane(scene, ob)
            mode = _mode(root, moving, owners) if root is not None else ""
            if mode:
                modes[ob.name] = mode
                add(ob, con_of[mode])
    for emp, held in free:
        got = [_mode(root, moving, owners) for root in held]
        if len(set(got)) > 1:                       # task 0858f: on a crane of the ship and on one that is not: the lift's own
            modes[emp.name] = "STILL"               # curves carry the load (``lifting_multi_sea``)
            continue
        mode = got[0] if got else str(emp.get(ASHORE, "") or "")
        moving.add(emp.name)
        add(emp, CON)
        if mode in con_of:
            modes[emp.name] = mode
            add(emp, con_of[mode])
    for name, (ob, emp) in hung.items():
        under = _mode(ob.parent, moving, owners) if ob.parent is not None else "STILL"
        if under != "STILL":
            add(ob, CON_OFF, "unheave" if under == "LEVEL" else "still_pivot")
        if name not in owners:
            modes[name] = _mode(emp, moving, modes)
    for name, mode in owners.items():
        ob = scene.objects.get(name)
        if ob is not None:
            add(ob, con_of[mode])
    return want, modes


def modes(scene) -> dict:
    """{object name: "STILL" | "LEVEL" | "" (with the vessel)}: how the marked parts and the loads of the lifts move; what
    hangs under one in Blender's tree moves the same way, everything else rides (the web 3D page asks)."""
    return _layout(scene, _still_owners(scene, marked(scene)))[1]


def moved(ob) -> Matrix:
    """What the vessel (and a lift the object is in) adds to its place now: world = moved(ob) @ its place on a still sea,
    not lifted. Every such constraint is a Child Of with an identity inverse: a matrix in front."""
    from . import build, floaters
    M = Matrix.Identity(4)
    while ob is not None:
        F = floaters.added(ob)
        if F is not None:                   # task 0840b: the water holds it, nothing above it moves it
            return M @ F
        for con in reversed(ob.constraints):
            if con.type == "CHILD_OF" and con.target is not None and not con.mute and con.name in ORDER:
                if con.influence < 1.0:     # task 0857e: a platform that is held only so well
                    from . import platforms
                    U = moved(build.above(ob))
                    return M @ platforms.partly(U, con.target.matrix_world @ U, con.influence, ob.matrix_world.translation)
                M = M @ con.target.matrix_world
        ob = build.above(ob)
    return M


def ride(ob) -> tuple:
    """(the object nearest above ``ob`` – or itself – that the vessel or a lift moves, the names of everything that
    moves it so) – (None, ()) for a thing that stands in the world, as a cable or hose drawn in the app does: it has no
    parent. Two things with the same names keep their places to each other however the ship moves; with others they do
    not, though no joint lies between them (task 0845a). Asked by structure: also inside ``at_rest``. A machine a built
    animation drives along its path carries its parts in the same way (task 0846c)."""
    from . import build, drive
    driven = drive.driven_names()
    near, names = None, []
    while ob is not None:
        if ob.name in driven:
            near = near or ob
            names.append("drive:" + ob.name)
        for con in reversed(ob.constraints):
            if con.name == "FR float" and con.target is not None:       # task 0840b (one let go rides on both)
                near = near or ob
                names.append(con.target.name)
            elif con.type == "CHILD_OF" and con.target is not None and con.name in ORDER:
                near = near or ob
                names.append(con.target.name)
        ob = build.above(ob)
    return near, tuple(names)


def rig_of(ob):
    """The empty whose place is the motion of the vessel ``ob`` goes along with (task 0839b: each vessel has its own),
    None for what stands still. Asked by structure: also inside ``at_rest``."""
    while ob is not None:
        con = ob.constraints.get(CON)
        if con is not None and con.type == "CHILD_OF" and con.target is not None:
            return con.target
        ob = ob.parent
    return None


def surface_mode(scene, ob) -> str:
    """How the thing a load is set down on moves: "" with the vessel (also bare ground: the level the crane stands on),
    "STILL" / "LEVEL" else (task 0817)."""
    if ob is None or not moves(scene):
        return ""
    own = _still_owners(scene, marked(scene))
    want, modes_ = _layout(scene, own)
    p = ob
    while p is not None:
        if p.name in modes_:
            return modes_[p.name]
        p = p.parent
    return _mode(ob, {n for n, (_o, cons) in want.items() if cons and cons[0][0] == CON}, own)


def lift_changed(scene=None) -> None:
    """A load went on or came off a hang (``lifting_rig._attach`` / ``_detach``, a multi-crane lift): its constraints
    follow at once. Nothing without vessel motion, nor while the vessel is held still (``at_rest``: the caller syncs)."""
    scene = scene or bpy.context.scene
    if _STATE["resting"] or not moves(scene) or rig("vessel") is None:
        return
    sync(scene)


def _put_in_order(ob) -> bool:
    """The vessel's and the lifts' constraints of ``ob`` in ``ORDER``; the user's own keep their places."""
    cons = ob.constraints
    slots = [i for i, c in enumerate(cons) if c.name in ORDER]
    names = [cons[i].name for i in slots]
    right = sorted(names, key=ORDER.get)
    if names == right:
        return False
    for i, name in zip(slots, right):
        cons.move(cons.find(name), i)
    return True


def _ensure_con(ob, name: str, target) -> bool:
    from . import platforms
    share = platforms.share_of(ob) if name == CON_STILL else 1.0            # task 0857e: how well it is kept still
    con = ob.constraints.get(name)
    changed = False
    if con is not None and con.type != "CHILD_OF":
        ob.constraints.remove(con)
        con = None
    if con is None:
        con = ob.constraints.new("CHILD_OF")
        con.name = name
        con.show_expanded = False
        changed = True
    if con.set_inverse_pending:           # a new Child Of takes the target's place at its first update as its
        con.set_inverse_pending = False   # inverse (the model would stay where it was then): never here
        changed = True
    if con.target != target:
        con.target = target
        changed = True
    if any(abs(con.inverse_matrix[i][j] - (1.0 if i == j else 0.0)) > 1e-12 for i in range(4) for j in range(4)):
        con.inverse_matrix = Matrix.Identity(4)
        changed = True
    if con.mute and not _STATE["resting"]:
        con.mute = False
        changed = True
    if abs(con.influence - share) > 1e-6:
        con.influence = share
        changed = True
    return changed


def _drop_con(ob, name: str) -> bool:
    con = ob.constraints.get(name)
    if con is not None and con.type == "CHILD_OF":
        ob.constraints.remove(con)
        return True
    return False


# =============================================================================
# keeping it in step
# =============================================================================


def _key(scene, st: core.Settings, p: Vector, owners: dict, pose: dict | None = None) -> str:
    out = {"m": core.key(st) if effective(scene) else "", "p": [round(c, 4) for c in p],
           "still": sorted(set(owners.values()))}
    if pose is not None:
        out["fast"] = pose
    return json.dumps(out, sort_keys=True)


def sync(scene) -> bool:
    """Make the rig and the constraints match the settings. Cheap when nothing changed. Returns True when
    something was changed."""
    if _STATE["resting"] or _STATE["busy"]:
        return False
    _STATE["busy"] = True
    try:
        return _sync(scene)
    finally:
        _STATE["busy"] = False


def _sync(scene) -> bool:
    if not moves(scene):
        had = rig("vessel") is not None or any(True for _ in _constraints(scene))
        if had:
            remove(scene)
        _STATE["sig"].pop(scene.name, None)
        return had
    if len(settings(scene).ships) and effective(scene):     # task 0839b: several vessels, each with its rig
        done = _fleet().sync(scene, _still_owners(scene, marked(scene)))
        _STATE["sig"][scene.name] = _signature(scene)
        if done and not _fleet().QUIET[0]:
            try:
                bpy.context.view_layer.update()
            except Exception:
                pass
        return done
    v = rig("vessel")
    if v is not None and ("fr_ships" in v or v.get("fr_ship_rig") is not None):    # the list is empty again
        remove(scene)
    st = core_settings(scene)
    p = pivot(scene)
    if st is None or p is None:
        return False
    owners = _still_owners(scene, marked(scene))
    from . import wake_fast
    pose = wake_fast.pose(scene, p)
    k = _key(scene, st, p, owners, pose)
    changed = False
    want, _modes = _layout(scene, owners)
    roles = {role for _ob, cons in want.values() for _name, role in cons} | {"pivot"}
    v = rig("vessel")
    if v is None or v.get("fr_key") != k or any(rig(role) is None for role in roles):
        none = core.Channel()                        # (vessel motion off: a fast boat only lifts and trims)
        mo = _motion(scene, st) if effective(scene) else core.Motion(none, none, none)
        _build_rig(scene, mo, p, "still_pivot" in roles, "level_pivot" in roles, "unheave" in roles, pose)
        v = rig("vessel")
        v["fr_key"] = k
        m = core.measure(mo, 120.0, 0.04)
        v["fr_peaks"] = json.dumps({c: round(m[c], 4) for c in m})
        changed = True
    for ob, con in list(_constraints(scene)):
        if con.name not in {name for name, _role in want.get(ob.name, (None, ()))[1]}:
            ob.constraints.remove(con)
            changed = True
    for ob, cons in want.values():
        for name, role in cons:
            changed |= _ensure_con(ob, name, rig(role))
        changed |= _put_in_order(ob)
    _STATE["sig"][scene.name] = _signature(scene)
    if changed:
        try:
            bpy.context.view_layer.update()
        except Exception:
            pass
    return changed


def changed(scene, sea: bool = False) -> None:
    """A setting changed. ``sea``: the swell changes too, so the sea is built again (the surroundings call sync).
    Hoses of a built animation are worked out again for the new motion (task 0121)."""
    if sea:
        from . import world
        world.apply(scene, scene.fresing)
    sync(scene)                          # (after world.apply too: the hoses below need the new rig)
    follow(scene)


def follow(scene, force: bool = True) -> None:
    """The one route for every change of how the vessel or the seabed moves (task 0137): a built animation's hoses
    and drag chains, and its cables into the sea, were worked out for the old motion and are worked out again.
    ``force`` False (the surroundings were made again, Weather & time changed): only when the motion really differs
    from the one they were built with (``motion_key``). Cables that do not reach the sea keep their shapes in their
    own coordinates and need nothing."""
    from . import flex, paths, rebake
    with rebake.gathered():                     # (the background: one pass for all of them, task 0192)
        flex.motion_changed(scene, force=force)
        paths.motion_changed(scene, force=force)
        cameras_changed(scene, force=force)
    from . import floaters, swing
    floaters.changed(scene)                     # task 0840b: what floats lies on the new sea, or asks for Build again
    swing.motion_changed(scene)                 # task 0803a: a load that swings on the ship: "changed – Build & play"


def cameras_changed(scene, force: bool = True) -> None:
    """Task 0192 (bug hunt 6 row 7): camera steps that ride on a part, fly a path or keep a part in the middle were
    worked out for the old motion: their keys are taken again (with the hoses and cables when they are too)."""
    from . import camera_path, rebake
    if not scene.fresing.anim_baked or not rebake.moving_cameras(scene):
        return
    if not force and not moved_since(scene, camera_path.MOTION_KEY, seabed=False):
        return
    if bpy.app.background:
        rebake.background(scene, "cameras", force)
    else:
        rebake.request(scene, "cameras", force)


hoses_follow = follow                    # (its name before task 0137)


def motion_key(scene, seabed: bool = True) -> str:
    """What decides how the deck and the seabed move (task 0137): the vessel rig's settings (sea state, heading,
    strength, bow, wind, the still/level picks; '' with vessel motion off) and, with ``seabed``, the speed the seabed
    sails at (``paths_sea.bed_key``: Vessel at work's, or its keyed steps; it moves only the seabed)."""
    try:
        v = rig("vessel") if moves(scene) else None
    except Exception:
        v = None
    speed = 0.0
    if seabed:                           # the seabed sails at Vessel at work's speed or its keyed steps (task 0192)
        from . import paths_sea
        try:
            speed = paths_sea.bed_key(scene)
        except Exception:
            speed = 0.0
    text = str(v.get("fr_key", "")) if v is not None else ""
    if v is not None and len(settings(scene).ships):
        text = _fleet().motion_text(v)
    if v is not None:
        from . import platforms
        text += platforms.still_key(scene)          # ('' without one: nothing is built again by an update)
    return json.dumps([text, speed])


def remember(scene, prop: str, seabed: bool = True) -> None:
    """A Build (or a re-bake) worked its shapes out for the motion there is now."""
    scene[prop] = motion_key(scene, seabed)


def moved_since(scene, prop: str, seabed: bool = True) -> bool:
    """The motion differs from the one remembered under ``prop`` (False when nothing was remembered: a project
    built before task 0137)."""
    was = scene.get(prop)
    return was is not None and str(was) != motion_key(scene, seabed)


def after_surroundings(scene) -> None:
    """The surroundings were made or checked (world.apply): the deck may be new."""
    try:
        sync(scene)
    except Exception as exc:                 # never stop a render over this
        print("Fresing Render: vessel motion not set up:", exc)
    try:
        follow(scene, force=False)           # sea state, bow, preset … (task 0137: one route for every change)
    except Exception as exc:
        print("Fresing Render: hoses and cables not worked out again:", exc)


def after_model_update(scene, mapping: dict) -> list[str]:
    """Model update (reimport): the picked subassemblies follow their new part IDs; the new root moves along."""
    notes = []
    still = settings(scene).still
    for i in reversed(range(len(still))):
        m = still[i]
        new = mapping.get(m.uid)
        if new is None:
            continue
        if new.startswith("gone:"):
            notes.append(f"Vessel motion: '{m.label}' is not in the new model, so it no longer stays still "
                         "(5 Scene & Render > Vessel motion)")
            still.remove(i)
        else:
            m.uid = new
    notes += _fleet().after_model_update(scene, mapping)
    from . import winch_sea
    notes += winch_sea.after_model_update(scene, mapping)
    sync(scene)
    from . import floaters
    floaters.after_model_update(scene, mapping, notes)
    return notes


def _signature(scene) -> tuple:
    """Cheap fingerprint of what decides the constraints: models, props, joints, picks."""
    s = scene.fresing
    from . import surroundings
    col = bpy.data.collections.get(surroundings.PROPS_COLLECTION)
    pl = s.lifting
    from . import platforms
    return (s.model_count, platforms.still_key(scene), len(col.objects) if col is not None else 0, len(s.vessel.still),
            tuple((ld.name, ld.rig_state, len(ld.parts)) for ld in pl.loads), len(pl.cranes),
            tuple((it.uid, it.made) for it in pl.multi_lifts),
            tuple((j.name, len(j.members)) for j in s.joints) if len(s.vessel.still) else (),
            _fleet().signature(scene))


def _resync():
    try:
        scene = bpy.context.scene
        if scene is not None and hasattr(scene, "fresing"):
            from . import live_made
            if live_made.undoing():
                return 0.05
            with live_made.updating():          # (task 0839b: it comes after the last undo step – what it makes is told)
                sync(scene)
    except Exception as exc:
        print("Fresing Render: vessel motion update failed:", exc)
    return None


def _after_undo(scene) -> None:
    """The empties a live update had made were taken out before the undo (``live_made``): made again where needed."""
    if moves(scene) and scene == bpy.context.scene:
        sync(scene)


@persistent
def _on_depsgraph(scene, _depsgraph=None):
    """A model came in, a prop was added, a joint changed: the constraints follow (a timer, after this update)."""
    if _STATE["busy"] or _STATE["resting"] or scene is None:
        return
    try:
        if scene.name not in _STATE["sig"] and not effective(scene) or rig("vessel") is None:   # the cheap test first: a name lookup costs ~1 ms on
            return                                             # 11,000 objects, at every update (task 0326)
        if _STATE["sig"].get(scene.name) == _signature(scene):
            return
    except (AttributeError, ReferenceError):
        return
    if bpy.app.background:
        _resync()
    elif len(settings(scene).ships):         # (a vessel or a prop is dragged: once it rests, not at every mouse move)
        if bpy.app.timers.is_registered(_resync):
            bpy.app.timers.unregister(_resync)
        bpy.app.timers.register(_resync, first_interval=0.3)
    elif not bpy.app.timers.is_registered(_resync):
        bpy.app.timers.register(_resync, first_interval=0.0)


@persistent
def _on_load(_dummy=None):
    _STATE["sig"].clear()
    _fleet().forget()
    try:                                     # a rig of an older version is built again once (task 0121)
        scene = bpy.context.scene
        if scene is not None and hasattr(scene, "fresing") and rig("vessel") is not None:
            sync(scene)
    except Exception as exc:
        print("Fresing Render: vessel motion not checked on load:", exc)


def register():
    for lst, fn in ((bpy.app.handlers.depsgraph_update_post, _on_depsgraph),
                    (bpy.app.handlers.load_post, _on_load)):
        if fn not in lst:
            lst.append(fn)
    from . import live_made
    live_made.draw_again_after_undo(_after_undo)


def unregister():
    for lst, fn in ((bpy.app.handlers.depsgraph_update_post, _on_depsgraph),
                    (bpy.app.handlers.load_post, _on_load)):
        while fn in lst:
            lst.remove(fn)
    if bpy.app.timers.is_registered(_resync):
        bpy.app.timers.unregister(_resync)


# =============================================================================
# for the panel
# =============================================================================


def peaks(scene) -> dict:
    v = rig("vessel")
    try:
        return json.loads(v.get("fr_peaks", "{}")) if v is not None else {}
    except ValueError:
        return {}


def header(scene) -> str:
    """'Off' / 'Calm · roll ±1.2°' / on an ocean type 'North Sea · roll ±2.1°'."""
    if not effective(scene):
        return "Off"
    pk = peaks(scene)
    if spec(scene.fresing) is not None:
        from . import sea_settings
        name = sea_settings.title(scene).replace(" (changed)", "*")
        return core.summary(name, settings(scene).strength / 100.0, pk.get("roll", 0.0))
    return core.summary(scene.fresing.sea_state, settings(scene).strength / 100.0, pk.get("roll", 0.0))


def waves_from(scene) -> tuple[str | None, float]:
    """On an ocean type (task 0403): (the Heading the sea's "Waves from" is – 'BEAM' … –, or None for an own angle;
    the angle in degrees). The heading of the vessel IS the sea's "Waves from" (owner, 11 Dec 2026, Q1)."""
    deg = float(scene.fresing.sea.from_deg)
    return core.heading_of_deg(deg), deg


def set_waves_from(scene, heading: str) -> None:
    """Sets the sea's "Waves from" to a Heading's angle, on the side it is on now (-45 stays from port)."""
    deg = core.HEADING_DEG[heading]
    now = float(scene.fresing.sea.from_deg)
    if now < 0.0 and 0.0 < deg < 180.0:
        deg = -deg
    scene.fresing.sea.from_deg = deg


def words(scene) -> str:
    """One line of what the vessel does now (the panel)."""
    pk = peaks(scene)
    if not pk:
        return ""
    return (f"Over 2 minutes: roll ±{ut.deg(pk['roll'], 1)} (every {pk['roll_s']:.0f} s), pitch ±{ut.deg(pk['pitch'], 1)} "
            f"(every {pk['pitch_s']:.0f} s), heave ±{ut.m(pk['heave'], 2)} (every {pk['heave_s']:.0f} s)")


def to_rest(scene, world_point: Vector) -> Vector:
    """A point clicked on the moving model/deck: where it is on a still sea."""
    piv = rig("pivot")
    if piv is None:
        return Vector(world_point)
    if len(settings(scene).ships):
        return _fleet().to_rest(scene, world_point)
    return piv.matrix_world.inverted() @ Vector(world_point)


def add_marks(scene, objs, mode: str) -> int:
    """Picked subassemblies stay still ("STILL") or level ("LEVEL"). Returns how many were added or changed."""
    from . import build
    still = settings(scene).still
    n = 0
    for ob in objs:
        uid = ob.get(build.PROP_UID)
        if not uid:
            continue
        m = next((m for m in still if m.uid == uid), None)
        if m is None:
            m = still.add()
            m.uid = uid
        if m.mode != mode or not m.label:
            n += 1
        m.mode = mode
        m.label = ob.get(build.PROP_NAME, ob.name)
    sync(scene)
    follow(scene)
    return n
