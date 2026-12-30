"""The winch of a crane on a ship that moves in the sea (task 0858d): 8 Lifting plan > Equipment > Winch at sea. The sums:
``core/lifting_ship.py`` (the winch) and ``core/lifting_sea.py`` (one crane in a film). For the next parts:
``tasks/0858/RIDE-API.md``.

* **The setting** (``FRLiftCrane.sea_mode``): Off · Passive · Active · Constant tension, and what the hook **holds still against**
  (``sea_on``): the seabed, or the deck of another vessel or a quay. Off = nothing of this module is in the project.
* **What it writes**: one curve on the *delta* place of the hoist joint's motion empty – a channel of its own beside the user's
  hoist, whose value, keys and hand edits stay as they are. It is a driver that reads the time, with the sums as its keys: it
  plays with scripts off, in the queue and in a copy of the project. Everything on the hook follows by Blender's own parenting.
* **While posing** (``sync``) the curve is worked out for the pose, the sea and the winch as they are now, a moment after the
  last change, for the length of the time line.
* **Build** (``bake``) works it out for the film: the crane's own moves, the ship's real motion with ten minutes before the film
  (never the motion cut down for the camera: ``vessel_sail.refine``; the drawn ship then only decides how much rope the picture
  needs for that hook). After the vessels that sail, before the loads that swing.
* **What stores a place** reads the crane without it (``slack``: inside ``vessel_motion.at_rest``, ``swing.straight`` and the
  joints' CAD pose).
"""

from __future__ import annotations

import contextlib
import dataclasses
import json
import math

import bpy
import numpy as np
from bpy.app.handlers import persistent
from bpy.props import EnumProperty, FloatProperty, StringProperty

from ..core import lifting_sea as core
from ..core import lifting_ship as K
from ..core import thin_keys
from ..core import units_text as ut
from . import build, idprops, joints, lifting

KEY = "fr_sea_winch"              # on the hoist's motion empty: what its curve was worked out for
BUILT = "fr_sea_built"            # on it while built: the settings the film was made with
SAID = "fr_sea_numbers"           # on it while built: the numbers of the panel's line
STILL = "fr_sea_still"            # on it while built, when its load swings: the channel of a load that hangs still, frame 0 … (0928)
PATH, AXIS = "delta_location", 2
SHIP, THING = "SHIP:", "THING:"   # ``sea_on``: + a vessel's uid / + a part id or an object's name
SEABED = "the seabed"
STRETCH = K.STRETCH
MODES = (("OFF", "Off", "The winch stands still: the hook goes up and down with the ship", 0),
         ("PASSIVE", "Passive", "A gas spring in the rope's line gives and takes rope: slow swells still come through", 1),
         ("ACTIVE", "Active", "The winch pays out and in against the ship's motion, as fast as its numbers let it", 2),
         ("TENSION", "Constant tension", "The load stands on another deck and goes along with it: the winch keeps the rope "
                                         "tight", 3))
WORD = {k: w for k, w, _t, _n in MODES}
FLAG = {"PASSIVE": "passive", "ACTIVE": "active", "TENSION": "tension"}

_STATE = {"slack": 0, "busy": False}
_NUMBERS: dict = {}               # (scene, crane) -> (key, core.Numbers | None, words why not)
_WANTED: set = set()              # cranes a panel shows whose numbers are not worked out yet
_FILM: dict = {}                  # (scene, crane) -> the places read at Build (``again`` uses them once more)
LAST: list = []                   # what the last Build did, for tests and the PC check
STATS = {"worked": 0}


# =====================================================================================================================
# the settings
# =====================================================================================================================

def _changed(self, context) -> None:
    scene = self.id_data
    if isinstance(scene, bpy.types.Scene):
        setting_changed(scene)


def _winch_changed(self, context) -> None:
    from . import props
    props._crane_winch_changed(self, context)
    _changed(self, context)


CRANE_PROPS = {
    "sea_mode": EnumProperty(
        name="Winch at sea", items=MODES, default="OFF", update=_changed,
        description="What the crane's winch does against the ship's motion. The view and the next Build show the hook with it"),
    "sea_on": StringProperty(description="What the hook holds still against: empty = the seabed, a vessel or a thing",
                             update=_changed),
    "sea_on_name": StringProperty(description="Its name, for the panel when it is gone"),
}

WINCH_PROPS = {
    "unit_stroke": FloatProperty(
        name="Passive stroke", default=0.0, min=0.0, soft_max=20.0, precision=2, unit="LENGTH", update=_winch_changed,
        description="How far the passive unit can let the hook move in all, from one end stop to the other, at the hook, from "
                    "the maker's data. 0 = not known: Passive cannot be picked"),
    "unit_period": FloatProperty(
        name="Passive own period", default=0.0, min=0.0, soft_max=120.0, precision=1, unit="TIME_ABSOLUTE", update=_winch_changed,
        description="Seconds the load takes to go up and down once on the passive unit's gas, by itself. The longer, the less of "
                    "the waves comes through. From the maker's data. 0 = not known: Passive cannot be picked"),
    "unit_min": FloatProperty(
        name="Passive load from", default=0.0, min=0.0, soft_max=1000.0, precision=1,
        description="The smallest load the passive unit is made for, in t. Build names a load outside it. 0 = not known",
        update=_winch_changed),
    "unit_max": FloatProperty(
        name="Passive load to", default=0.0, min=0.0, soft_max=1000.0, precision=1,
        description="The largest load the passive unit is made for, in t. Build names a load outside it. 0 = not known",
        update=_winch_changed),
}


def setting_changed(scene) -> None:
    """A setting of a winch was changed: the view follows, a built film asks for Build again."""
    from . import animation
    if animation._BAKING[0] or _STATE["busy"]:
        return
    if scene.fresing.anim_baked:
        _ask_again(scene)
    else:
        sync(scene)


def set_mode(scene, crane, mode: str) -> None:
    """The row Winch at sea. ValueError in words when this winch cannot do it."""
    why = refusal(scene, crane, mode)
    if why:
        raise ValueError(why)
    from . import lifting_multi_sea as MS
    mates = MS.mates(scene, crane)
    for c, _j in mates:                                # task 0858f: cranes of one vessel that hold one load work together
        why = refusal(scene, c, mode, crane.sea_on)
        if why:
            raise ValueError(f"{c.name} holds the same load: {why}")
    crane.sea_mode = mode
    for c, _j in mates:
        if crane.sea_on != c.sea_on:
            c.sea_on_name, c.sea_on = crane.sea_on_name, crane.sea_on
        c.sea_mode = mode


def refusal(scene, crane, mode: str, on: str | None = None) -> str:
    """'' or why the mode cannot be picked for this crane. ``on``: what it is going to hold against (None: what it has)."""
    if mode == "OFF":
        return ""
    if FLAG[mode] not in crane.winch.modes:
        return f"{WORD[mode]} is not ticked as a mode of {crane.name}'s winch (Winch and leads below)"
    gone = core.missing(core.MODE_KEYS[mode], *numbers_of(crane))
    if gone:
        return f"{WORD[mode]} needs {_and(gone)}: type {'it' if len(gone) == 1 else 'them'} under Winch and leads below"
    if mode == "TENSION" and not (crane.sea_on if on is None else on):
        return "Constant tension needs the deck the load stands on: pick it at Holds still against first"
    return ""


def _and(names) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def unit_of(w) -> K.Unit:
    """The passive unit of a ``FRCraneWinch``; numbers not entered are None."""
    def r(v, d=4):
        return round(float(v), d) or None
    lo, hi = r(w.unit_min), r(w.unit_max)
    return K.Unit(r(w.unit_stroke), r(w.unit_period), lo * 1000.0 if lo else None, hi * 1000.0 if hi else None)


def numbers_of(crane) -> tuple[K.Winch, K.Unit]:
    from . import lifting_deck
    return lifting_deck.winch_of(crane), unit_of(crane.winch)


# =====================================================================================================================
# the crane, the ship it stands on and what it holds against
# =====================================================================================================================

def hoist(scene, crane):
    """The hoist joint of a placed crane, or None (its file or the joint is gone)."""
    if crane.root is None:
        return None
    try:
        rig = lifting.rig_of(crane)
    except Exception:  # noqa: BLE001 - its file is gone or changed: said elsewhere
        return None
    j = joints.find(scene, lifting.prefix(crane) + str(rig.role.get("hoist")))
    return j if j is not None and j.motion is not None and j.frame is not None else None


def _chain(ob) -> list:
    """``ob`` and all it rides on, itself first."""
    out = []
    while ob is not None:
        out.append(ob)
        ob = ob.parent
    return out


def _stands(j) -> tuple:
    """(the empty that moves the crane with her vessel | None, "" / "STILL" / "LEVEL" / why the winch has nothing to hold)."""
    from . import vessel_motion as VM
    rig, how = None, ""
    for ob in _chain(j.motion):
        for con in ob.constraints:
            if con.type != "CHILD_OF" or con.target is None:
                continue
            if con.name == VM.CON:
                rig = rig or con.target
            elif con.name in (VM.CON_STILL, VM.CON_LEVEL):
                if con.influence < 1.0:
                    return rig, "stands on a platform that takes the ship's motion out"
                how = how or ("STILL" if con.name == VM.CON_STILL else "LEVEL")
            elif con.name == "FR float":
                return None, "floats by itself"
    return rig, how


def _ship_of_rig(scene, rig):
    """The vessel of the list a rig's empty belongs to; None: the scene's one vessel."""
    from . import vessel_sail as VS
    return VS.ship(scene, str(rig.get(VS.RIG, ""))) if rig is not None and len(VS.ships(scene)) else None


def _thing(scene, key: str):
    """The object ``THING:…`` names, or None."""
    from . import vessel_sail as VS
    k = key[len(THING):]
    ob = VS._roots(scene).get(k) or scene.objects.get(k)
    return ob if ob is not None else next((o for o in scene.objects if o.get(build.PROP_UID) == k), None)


def _floats(ob) -> bool:
    """Does it go up and down in the water by itself (Let it float), or stand on something that does?"""
    from . import floaters
    while ob is not None:
        if any(con.name == floaters.CON for con in ob.constraints):
            return True
        ob = ob.parent
    return False


def key_of(ob) -> str:
    """How ``sea_on`` names an object: by its part id, which a model update keeps, else by its name."""
    return THING + str(ob.get(build.PROP_UID) or ob.name)


def against(scene, crane, j=None) -> tuple:
    """What the hook holds still against: (a vessel of the list | None, its name in words, why it does not work)."""
    from . import vessel_motion as VM
    from . import vessel_sail as VS
    if not crane.sea_on:
        why = "Constant tension needs the deck the load stands on: pick it at Holds still against" \
            if crane.sea_mode == "TENSION" else ""
        return None, SEABED, why
    name = crane.sea_on_name or "the deck"
    j = j or hoist(scene, crane)
    rig = _stands(j)[0] if j is not None else None
    mine = _ship_of_rig(scene, rig)
    if crane.sea_on.startswith(SHIP):
        other = VS.ship(scene, crane.sea_on[len(SHIP):])
        if other is None or VS.hull(scene, other) is None:
            return None, name, f"{name}, which the hook held still against, is gone: pick what it holds against again"
        name = other.name
    else:
        ob = _thing(scene, crane.sea_on)
        if ob is None:
            return None, name, f"{name}, which the hook held still against, is gone: pick what it holds against again"
        name = str(ob.get(build.PROP_NAME, ob.name))
        if _floats(ob):
            return None, name, f"{name} floats by itself: the winch cannot follow it. Pick a vessel, or a part that stands still"
        if len(VS.ships(scene)):
            other = VS.ship_of(scene, ob)
        else:
            other = None
            if rig is not None and VM.rig_of(ob) == rig and VM.surface_mode(scene, ob) != "STILL":
                return None, name, f"{name} is on the same vessel as the crane: the hook keeps its height over it by itself"
    if other is not None and mine is not None and other.uid == mine.uid:
        return None, name, f"{name} is on the same vessel as the crane: the hook keeps its height over it by itself"
    return other, name, ""


def state(scene, crane, j=None) -> str:
    """'' or why the winch of this crane does nothing at sea although a mode is picked (a sentence without its end)."""
    why = own_state(scene, crane, j)
    if not why and crane.sea_mode != "OFF":
        from . import lifting_multi_sea as MS              # task 0858f: with the other cranes of its lift
        why = MS.why(scene, crane)
    return why


def own_state(scene, crane, j=None) -> str:
    """``state`` of the crane by itself."""
    from . import lifting_hook_choice as HC
    from . import vessel_motion as VM
    if not VM.effective(scene):
        return "The ship does not move: switch Vessel motion on (5 Scene & Render) and the winch has something to do"
    j = j or hoist(scene, crane)
    if j is None:
        return f"{crane.name}'s hoist joint is gone: place the crane again"
    rig, how = _stands(j)
    if rig is None:
        return f"{crane.name} {how}" if how else f"{crane.name} does not go along with a vessel"
    if how == "STILL":
        return f"{crane.name} is kept still (Vessel motion): its winch has nothing to do"
    if how and how != "LEVEL":
        return f"{crane.name} {how}: its winch has nothing to do"
    if HC.in_use(crane):
        return "The hook fixed to the boom's end is in use: no winch holds it"
    if crane.sea_mode == "OFF":
        return ""
    if FLAG[crane.sea_mode] not in crane.winch.modes:
        return f"{WORD[crane.sea_mode]} is no longer ticked as a mode of its winch: the hook goes with the ship"
    gone = core.missing(core.MODE_KEYS[crane.sea_mode], *numbers_of(crane))
    if gone:
        return f"{WORD[crane.sea_mode]} needs {_and(gone)}: the hook goes with the ship"
    why = against(scene, crane, j)[2]
    return why


# =====================================================================================================================
# how she moves
# =====================================================================================================================

def _ride(scene, sh, t, sails: bool) -> core.Ride:
    """The real motion of a vessel (None: the scene's one) at the scene's seconds ``t`` (evenly apart, also before the film).
    ``sails``: on her line, as Build shows her; else where she lies."""
    from . import vessel_motion as VM
    from . import vessel_sail as VS
    if sh is None:
        return core.lying(VM.motion(scene), t, VM.pivot(scene))
    h = VS.hull(scene, sh)
    if sails and VS.has_line(sh) and VS.trip(scene, sh)[0] is not None:
        v = VS._values(scene, sh, h, np.asarray(t, float) * (scene.render.fps / scene.render.fps_base))
        return core.ride_at(t, v["x"], v["y"], v["z"], v["r"], v["p"], v["q"], h.psi - math.pi, h.pivot)
    return core.lying(VS.live_motion(scene, sh, h), t, h.pivot, h.psi - math.pi)


def _drawn(scene, sh, frames, real: core.Ride) -> core.Ride:
    """The motion the film draws at ``frames``: her keys, else what ``real`` says there."""
    from . import animation
    from . import vessel_sail as VS
    if sh is None or not VS.is_keyed(sh):
        return real
    top, h = VS._top(sh), VS.hull(scene, sh)
    cb = animation._bag(top)
    v = []
    for path, i in VS.PATHS:
        fc = next((c for c in cb.fcurves if c.data_path == path and c.array_index == i), None) if cb is not None else None
        v.append(np.array([fc.evaluate(float(f)) for f in frames]) if fc is not None else
                 np.full(len(frames), float(getattr(top, path)[i])))
    dt = scene.render.fps_base / scene.render.fps
    return core.ride_at(np.asarray(frames, float) * dt, *v, h.psi - math.pi, h.pivot)


# =====================================================================================================================
# where the crane holds its hook, as the ship lies still
# =====================================================================================================================

def _along(F, swing_top: float) -> tuple:
    """(the rope's top, the way down along the rope, the slide's axis) of the hoist's frame ``F`` (…, 4, 4)."""
    c = F[..., :3, 2]
    d = c / np.linalg.norm(c, axis=-1, keepdims=True)
    d = np.where(d[..., 2:3] > 0.0, -d, d)
    return F[..., :3, 3] - d * swing_top, d, c


def _basis(ob) -> np.ndarray:
    """The object in its parent's space without its deltas."""
    from mathutils import Euler, Matrix
    if ob.rotation_mode == "QUATERNION":
        R = ob.rotation_quaternion.to_matrix()
    elif ob.rotation_mode == "AXIS_ANGLE":
        a = ob.rotation_axis_angle
        R = Matrix.Rotation(a[0], 3, a[1:])
    else:
        R = Euler(ob.rotation_euler, ob.rotation_mode).to_matrix()
    B = np.eye(4)
    B[:3, :3] = np.array(R, float) * np.array(ob.scale, float)[None, :]
    B[:3, 3] = np.array(ob.location, float)
    return np.array(ob.matrix_parent_inverse, float) @ B


def _still_place(ob) -> np.ndarray:
    """Where ``ob`` stands as the ship lies still, its loads hang straight and its winch stands still: from the chain it hangs
    in. A chain something else moves too is read from the scene, the ship's motion taken off."""
    from . import vessel_motion as VM
    M = np.eye(4)
    for o in _chain(ob):
        if any(not c.mute and c.name not in VM.CONSTRAINTS for c in o.constraints) or \
                o.parent is not None and o.parent_type != "OBJECT":
            return np.linalg.inv(np.array(VM.moved(ob), float)) @ np.array(ob.matrix_world, float)
        M = _basis(o) @ M
    return M


def _pose(scene, j) -> tuple:
    """(rope's top, hook, the slide's axis) now, as the ship lies still."""
    F = _still_place(j.frame)
    M = F @ _basis(j.motion)
    tip, _d, c = _along(F, j.swing_top)
    return tip, M[:3, 3], c


def _film_places(scene, js: list, frames: int) -> dict:
    """{joint name: (tops, hooks, axes)} at frames 1 … ``frames``, from the joints' keys – or read in one pass."""
    from . import flex, swing
    from . import vessel_motion as VM
    by = {x.motion.name: x for x in scene.fresing.joints if x.motion is not None}
    out, read = {}, []
    for j in js:
        got = None if swing.FORCE_PASS[0] else swing._from_keys(scene, j, by, frames, sea=True)
        if got is None:
            read.append(j)
            continue
        tip, _d, c = _along(got[j.frame.name], j.swing_top)
        out[j.name] = tip, got[j.motion.name][:, :3, 3], c
    if read:
        cons, want = {}, {}
        for j in read:
            cons[j.name] = [con.target for ob in _chain(j.frame) for con in reversed(ob.constraints)
                            if con.type == "CHILD_OF" and con.target is not None and not con.mute and con.name in VM.CONSTRAINTS]
            want.update({o.name: o for o in (j.frame, j.motion, *cons[j.name])})
        with swing._quiet():
            at = flex.read_places(scene, list(want.values()), 1, frames)
        for j in read:
            A = np.eye(4)[None]
            for t in cons[j.name]:
                A = A @ at[t.name]
            A = np.linalg.inv(A)
            tip, _d, c = _along(A @ at[j.frame.name], j.swing_top)
            out[j.name] = tip, (A @ at[j.motion.name])[:, :3, 3], c
    return out


# =====================================================================================================================
# the sums
# =====================================================================================================================

def _times(scene, last_frame: int, stretch: float) -> tuple:
    """(times, the number of the moment 0 s, moments per frame): from ten minutes before the film to its end, at least
    ``stretch`` s."""
    dtf = scene.render.fps_base / max(scene.render.fps, 1)
    dt, k = core.step_for(dtf)
    before = math.ceil(core.LEAD / dt)
    after = max(math.ceil(stretch / dt), (last_frame + 1) * k, 8)
    return dt * np.arange(-before, after + 1), before, k


def _own_level(ride, how: str):
    return ride.level() if how == "LEVEL" else ride


def _work(scene, crane, j, tip, hook, last: int, film: bool, mode: str | None = None, gear=None, mine=None,
          given=1.0) -> dict:
    """The winch of one crane (``gear``: (winch, unit) in place of its own – of several cranes that hold one load, task 0858f). ``tip``, ``hook``: (3,) held, or one per frame 1 … n of a film. ``last``: the film's last frame.
    ``mine``: (rope's top, hook) of this crane itself where ``tip`` and ``hook`` are the middle of several; ``given``: how much of
    its rope the winch gives (``lifting_multi_sea.engaged``) – the numbers say what this crane's own hook does with that (task 0936).
    {"frames", "paid" (m, down +; all of it), "numbers", "left", "rise", "works" (at the frames)}."""
    from . import vessel_sail as VS
    mode = mode or crane.sea_mode
    if mode == "OFF" and mine is not None:
        tip, hook, mine, gear = *mine, None, None
    rig, how = _stands(j)
    sh = _ship_of_rig(scene, rig)
    other = against(scene, crane, j)[0] if mode != "OFF" else None
    if len(VS.ships(scene)) and sh is None:
        raise ValueError(f"{crane.name} goes with no vessel of the list")
    tip, hook = np.asarray(tip, float), np.asarray(hook, float)
    sails = film and any(v is not None and VS.has_line(v) and VS.trip(scene, v)[0] is not None for v in (sh, other))
    t, at0, k = _times(scene, last, 0.0 if film else STRETCH)
    frames = np.arange(0, last + 2)
    rows = at0 + frames * k

    def along(p):
        """One place per moment: the first frame's before the film, straight from frame to frame in it."""
        if p.ndim == 1:
            return p
        f = np.clip(t / (t[at0 + k] - t[at0]), 1.0, len(p))
        return np.column_stack([np.interp(f, np.arange(1, len(p) + 1), p[:, i]) for i in range(3)])

    def few(p):
        return p if p.ndim == 1 else p[np.clip(frames, 1, len(p)) - 1]
    real = _own_level(_ride(scene, sh, t, film), how)
    under = _ride(scene, other, t, film) if other is not None else None
    P = along(tip)
    u = core.rise(real, under, P)
    own = core.rise(real, None, P) if under is not None else None
    winch, unit = gear or numbers_of(crane)
    dt = float(t[1] - t[0])
    key = core.MODE_KEYS[mode]
    left, limit = core.hold(key, u, dt, winch, unit, at0, own)
    n = core.numbers(own if own is not None else u, left, limit, at0, film)
    n.bare = K.swing_through(u[at0:])
    STATS["worked"] += 1
    e = np.broadcast_to(np.asarray(given, float), (len(frames),))
    out = {"frames": frames, "numbers": n, "left": left[rows], "rise": u[rows], "dt": dt, "sails": sails, "works": e > 0.0}
    if key == K.OFF:
        return out
    drawn, below = real.part(rows), under.part(rows) if under is not None else None
    if film:
        drawn = _own_level(_drawn(scene, sh, frames, drawn), how)
        below = _drawn(scene, other, frames, below) if other is not None else None
    if key == K.PASSIVE and under is not None:           # (a unit hangs from the boom, whatever is below: only the line counts
        below, left = None, left + own - u               # it over the deck)
    plumb = film and swings(scene, j)
    out["paid"] = core.pay_out(drawn, below, few(tip), few(hook), left[rows], plumb)
    if plumb:                                            # (task 0928: what the plan reads – the film of a load that hangs still)
        out["still"] = core.pay_out(drawn, below, few(tip), few(hook), left[rows], False)
    if film or mine is not None or (e < 1.0).any():
        H = along(hook)
        lowered = (core.rise(real, under if below is not None else None, *((P, H) if plumb else (H,))) - left)
        Pm, Hm = (along(np.asarray(p, float)) for p in (mine or (tip, hook)))
        up = core.rise(real, under, *((Pm, Hm) if plumb else (Hm,)))
        part = np.interp(t, t[rows], e)
        now = t >= -1e-9
        if film:                                           # (what the film shows: frame 1 to its last)
            now &= (t >= t[rows[1]] - 1e-9) & (t <= t[rows[-2]] + 1e-9)
        works = now & (part > 0.0)
        if works.any():
            now = works
        world = core.rise(real, None, Pm)
        n.steady = n.hook
        n.tip, n.bare = K.swing_through(world[now]), K.swing_through(up[now])
        n.hook, n.taken = K.swing_through((up - part * lowered)[now]), K.taken_out(world[now], (up - part * lowered)[now])
        n.works = float(np.mean(e[1:-1] > 0.0)) if film else float(e.max() > 0.0)
    return out


def swings(scene, j) -> bool:
    """Does Build let the load on this hoist swing (``swing.bake`` then hangs it plumb under the boom's tip)?"""
    from . import swing
    return j.swing != "NONE" and not swing._shared(scene, j) and not swing._fixed(scene, j)


def _load_on(scene, j) -> float | None:
    """The mass (kg) of the load on this hook, or None."""
    from . import swing
    ld = swing._load(scene, j)
    if ld is None:
        return None
    try:
        return float(lifting.load_mass(scene, ld)[0])
    except (ValueError, TypeError, RuntimeError):
        return None


# =====================================================================================================================
# the curve on the hoist
# =====================================================================================================================

def _curve(motion):
    ad = motion.animation_data if motion is not None else None
    return ad.drivers.find(PATH, index=AXIS) if ad is not None else None


def is_on(motion) -> bool:
    return motion is not None and KEY in motion and _curve(motion) is not None


def rope(scene, crane):
    """seconds of the scene (None: as it stands now) -> what the winch has paid out then, in the hoist joint's own value (mm,
    + along its slide) – or None when this crane's winch does nothing. For the checks (task 0858e): the joint's value leaves
    it out."""
    from ..core.vessel_motion import T0
    j = hoist(scene, crane)
    if j is None or not is_on(j.motion):
        return None
    m, fc = j.motion, _curve(j.motion)
    k = 1000.0 * float(np.linalg.norm(np.array(j.frame.matrix_world, float)[:3, 2])) \
        * max(abs(float(m.matrix_parent_inverse.to_scale().z)), 1e-9)

    def at(seconds=None) -> float:
        return k * float(m.delta_location[AXIS] if seconds is None else fc.evaluate(seconds + T0))
    return at


def with_rope(scene, crane, values: dict, seconds=None) -> dict:
    """The joints' ``values`` with the rope the winch has paid out against the waves (now, or at a second of the scene)."""
    at = rope(scene, crane)
    if at is None:
        return values
    n = hoist(scene, crane).name[len(lifting.prefix(crane)):]
    return {**values, n: values.get(n, 0.0) + at(seconds)}


def turned_by(ob) -> bool:
    """``ob`` is the motion of a drum that turns with the rope a winch pays out against the waves now."""
    if joints.TABLE not in ob or ob.animation_data is None:
        return False
    return any(v.targets[0].data_path.startswith(PATH) for fc in ob.animation_data.drivers if fc.driver is not None
               for v in fc.driver.variables)


def _channel(j, frames, paid, axis) -> tuple:
    """(the hoist's second channel for the rope ``paid`` out, how far its thinned keys may lie from it)."""
    size = np.linalg.norm(axis, axis=-1)
    down = np.where(np.asarray(axis)[..., 2] > 0.0, -1.0, 1.0)
    if np.ndim(size):                                     # one per frame 1 … n of a film
        i = np.clip(frames, 1, len(size)) - 1
        size, down = size[i], down[i]
    v = np.asarray(paid, float) * down / size / max(abs(float(j.motion.matrix_parent_inverse.to_scale().z)), 1e-9)
    return v, core.TOL / float(np.max(size))


def _write(scene, j, frames, paid, axis, key: str) -> int:
    """The rope paid out as the hoist's own second channel. Returns how many keys it took."""
    m = j.motion
    n = time_curve(scene, m, PATH, AXIS, frames, *_channel(j, frames, paid, axis))
    m[KEY] = key
    m.update_tag()
    return n


def time_curve(scene, m, path: str, axis: int, frames, v, tol: float) -> int:
    """Channel ``path``[``axis``] of ``m`` plays ``v`` over the scene's time: a driver that reads the time (scripts off), the values
    as its keys, thinned within ``tol``. Returns how many keys it took."""
    from ..core import vessel_motion as MV
    t = np.asarray(frames, float) * (scene.render.fps_base / max(scene.render.fps, 1))
    keep = thin_keys.thin(t, v, tol)
    fc = m.animation_data.drivers.find(path, index=axis) if m.animation_data is not None else None
    if fc is None:
        fc = m.driver_add(path, axis)
        d = fc.driver
        d.type = "SCRIPTED"
        while d.variables:
            d.variables.remove(d.variables[0])
        for name, prop in (("f", "render.fps"), ("b", "render.fps_base")):
            var = d.variables.new()
            var.name, var.type = name, "SINGLE_PROP"
            var.targets[0].id_type = "SCENE"
            var.targets[0].id = scene
            var.targets[0].data_path = prop
        d.expression = f"frame * b / f + {MV.T0:.1f}"
    for mod in list(fc.modifiers):
        fc.modifiers.remove(mod)
    joints._linear_keys(fc, t[keep] + MV.T0, v[keep] + joints.BIAS)
    joints._take_off(fc, joints.BIAS)
    fc.extrapolation = "CONSTANT"
    return len(keep)


def _keep_still(scene, j, frames, paid, axis) -> None:
    """Task 0928: the film shows a load that swings, for which the winch gives another rope than for one that hangs still:
    that one's channel is kept, thinned as Build would write it, for the plan's numbers (``still_off``)."""
    v, tol = _channel(j, frames, paid, axis)
    t = np.asarray(frames, float) * (scene.render.fps_base / max(scene.render.fps, 1))
    keep = thin_keys.thin(t, v, tol)
    idprops.store_array(j.motion, STILL, np.interp(t, t[keep], v[keep]))


def still_off(scene, motion) -> np.ndarray | None:
    """What takes a place in the world on this hoist from the rope the film shows to the rope of a load that hangs still
    (4 x 4; task 0928); None: the same rope, or the winches stand still for a moment (``slack``)."""
    if STILL not in motion or _STATE["slack"]:
        return None
    v = np.array(motion[STILL], dtype=float)
    more = float(np.interp(scene.frame_current + scene.frame_subframe, np.arange(len(v)), v)) - float(motion.delta_location[AXIS])
    up = np.array(motion.matrix_parent_inverse, dtype=float)
    if motion.parent is not None:
        from . import logic
        up = np.array(logic.world(motion.parent), dtype=float) @ up
    out = np.eye(4)
    out[:3, 3] = up[:3, AXIS] * more
    return out


def _take_out(scene, motion) -> bool:
    """The hoist without a winch at sea: as before this module."""
    if motion is None:
        return False
    if KEY not in motion:                                  # (a mode that was on in the film but could not work)
        for k in (BUILT, SAID, STILL):
            if k in motion:
                del motion[k]
        return False
    if _curve(motion) is not None:
        motion.driver_remove(PATH, AXIS)
    motion.delta_location[AXIS] = 0.0
    for k in (KEY, BUILT, SAID, STILL):
        if k in motion:
            del motion[k]
    if motion.animation_data is not None and not len(motion.animation_data.drivers) and motion.animation_data.action is None \
            and not len(motion.animation_data.nla_tracks):
        motion.animation_data_clear()
    motion.update_tag()
    return True


def _hoists(scene) -> list:
    """[(crane, its hoist joint)] of the cranes that stand in the scene."""
    return [(c, j) for c in lifting.plan(scene).cranes if c.root is not None for j in (hoist(scene, c),) if j is not None]


def _on(scene) -> list:
    """The names of the motion empties that carry a winch's curve now (also of a crane the plan forgot)."""
    s = getattr(scene, "fresing", None)
    if s is None:
        return []
    return [j.motion.name for j in s.joints if j.motion is not None and KEY in j.motion and is_on(j.motion)]


@contextlib.contextmanager
def slack(scene):
    """The winches stand still for a moment: what stores a place of the crane must not store the rope paid out against the waves
    of the frame shown. Nested uses are fine."""
    from . import lifting_multi_sea as MS
    names = [] if _STATE["slack"] else [n for n in _on(scene) if not _curve(bpy.data.objects[n]).mute]
    lifts = [] if _STATE["slack"] else MS.rest(scene)      # (task 0858f: and the loads between cranes on different things)
    _STATE["slack"] += 1
    was = {}
    try:
        for n in names:
            m = bpy.data.objects[n]
            was[n] = float(m.delta_location[AXIS])
            _curve(m).mute = True
            m.delta_location[AXIS] = 0.0
        if names or lifts:
            bpy.context.view_layer.update()
        yield bool(names or lifts)
    finally:
        _STATE["slack"] -= 1
        for n in names:
            m = bpy.data.objects.get(n)                    # (a model update or Clear keys may have taken it out)
            fc = _curve(m)
            if fc is not None and KEY in m:
                fc.mute = False
                m.delta_location[AXIS] = was[n]
        MS.go_on(scene, lifts)
        if names or lifts:
            bpy.context.view_layer.update()


# =====================================================================================================================
# while posing
# =====================================================================================================================

def _r(v, d: int = 5):
    return [round(float(x), d) for x in np.ravel(np.array(v, float))]


def _settings_key(scene, crane, j) -> str:
    """What decides the film besides the crane's moves: the mode, the winch's numbers, what it holds against, the sea."""
    from . import vessel_motion as VM
    w = crane.winch
    rig, how = _stands(j)
    other, _name, why = against(scene, crane, j) if crane.sea_mode != "OFF" else (None, "", "")
    return json.dumps([crane.sea_mode, crane.sea_on, other.uid if other is not None else "", bool(why), sorted(w.modes),
                       _r([w.speed, w.accel, w.delay, w.unit_stroke, w.unit_period, w.unit_min, w.unit_max]), bool(w.delay_known),
                       crane.item_path, rig.name if rig is not None else "", how, bool(crane.hook_fixed), VM.effective(scene),
                       VM.motion_key(scene, seabed=False)])


def _pose_key(scene, crane, j) -> str:
    from . import lifting_multi_sea as MS
    return _own_pose_key(scene, crane, j) + "".join(_own_pose_key(scene, c, x) for c, x in MS.mates(scene, crane)) + \
        MS.lift_key(scene, crane)


def _own_pose_key(scene, crane, j) -> str:
    chain = [_r(o.location) + _r(o.rotation_euler) + _r(o.scale) + _r(o.matrix_parent_inverse) for o in _chain(j.motion)]
    r = scene.render
    return json.dumps([_settings_key(scene, crane, j), chain, round(float(j.swing_top), 5), r.fps, round(r.fps_base, 6),
                       int(scene.frame_end)])


def _names(scene, crane) -> tuple:
    return scene.name, crane.name


def sync(scene) -> bool:
    """The winches follow the pose, the sea and their settings as they are now. Cheap when nothing changed; nothing while a film
    is built, the ship is held still or an undo loads. True: something was changed."""
    from . import animation, compat, live_made
    from . import vessel_motion as VM
    s = getattr(scene, "fresing", None)
    if s is None or _STATE["busy"] or _STATE["slack"] or VM._STATE["resting"] or animation._BAKING[0] or live_made.undoing():
        return False
    if not len(s.lifting.cranes) and not _on(scene) or compat.blocked():
        return False
    from . import lifting_multi_sea as MS
    _STATE["busy"] = True
    done = False
    try:
        mine = set()
        built = bool(s.anim_baked)
        for c, j in _hoists(scene):
            mine.add(j.motion.name)
            on = KEY in j.motion
            shown = _names(scene, c) in _WANTED
            if c.sea_mode == "OFF" and not on and not shown:
                continue
            if built:
                if shown:
                    _count(scene, c, j, None)
                continue
            why = state(scene, c, j)
            if c.sea_mode == "OFF" or why:
                done |= _take_out(scene, j.motion)
                if shown:
                    _count(scene, c, j, why)
                continue
            key = _pose_key(scene, c, j)
            if j.motion.get(KEY) == key and is_on(j.motion):
                if shown:
                    _count(scene, c, j, "")
                continue
            tip, hook, axis = _pose(scene, j)
            if not _runs_down(axis) or not all(_runs_down(_pose(scene, x)[2]) for _c, x in MS.mates(scene, c)):
                done |= _take_out(scene, j.motion)
                _NUMBERS[_names(scene, c)] = (key, None, f"{c.name}'s hoist does not run up and down: its winch holds nothing")
                continue
            many = MS.mates(scene, c)
            own = (tip, hook) if many else None
            tip, hook, gear = _together(scene, c, tip, hook, many, lambda x: _pose(scene, x))
            given = MS.engaged(scene, c)
            r = _work(scene, c, j, tip, hook, int(scene.frame_end), False, gear=gear, mine=own, given=given)
            _write(scene, j, r["frames"], r["paid"] * given, axis, key)
            _NUMBERS[_names(scene, c)] = (key, r["numbers"], "")
            _WANTED.discard(_names(scene, c))
            done = True
        if not built:
            for n in _on(scene):                           # (a crane taken out of the plan: its joint may still be there)
                if n not in mine:
                    done |= _take_out(scene, bpy.data.objects[n])
        moved = MS.sync(scene)                             # task 0858f: the loads several cranes hold, from the hooks as they are
        if done:
            _drums(scene)
        if done or moved:
            done = True
            bpy.context.view_layer.update()
    finally:
        _STATE["busy"] = False
    return done


def _runs_down(axis) -> bool:
    return abs(float(axis[2])) >= core.FLAT * float(np.linalg.norm(axis))


def _count(scene, crane, j, why: str | None) -> None:
    """The numbers of the panel's line for a crane a panel shows (the winch's curve stays as it is)."""
    names = _names(scene, crane)
    _WANTED.discard(names)
    key = _line_key(scene, crane, j)
    if names in _NUMBERS and _NUMBERS[names][0] == key:
        return
    why = state(scene, crane, j) if why is None else why
    if why:
        _NUMBERS[names] = (key, None, why)
        return
    tip, hook, axis = _pose(scene, j)
    if not _runs_down(axis):
        _NUMBERS[names] = (key, None, f"{crane.name}'s hoist does not run up and down: its winch holds nothing")
        return
    from . import lifting_multi_sea as MS
    many = MS.mates(scene, crane)
    mine = (tip, hook) if many else None
    tip, hook, gear = _together(scene, crane, tip, hook, many, lambda x: _pose(scene, x))
    r = _work(scene, crane, j, tip, hook, 1, False, gear=gear, mine=mine, given=MS.engaged(scene, crane))
    _NUMBERS[names] = (key, r["numbers"], "")


def _line_key(scene, crane, j) -> str:
    """What the panel's line hangs on: the pose – in a built film, where every frame has another one, the settings alone."""
    return _settings_key(scene, crane, j) if scene.fresing.anim_baked else _pose_key(scene, crane, j)


def line(scene, crane) -> tuple[str, bool]:
    """(the panel's one line, is it a problem). Works nothing out: numbers that are not there yet are asked for (``_tick``)."""
    from . import vessel_motion as VM
    j = hoist(scene, crane)
    if j is None:
        return state(scene, crane), True
    names = _names(scene, crane)
    why = state(scene, crane, j)
    if why:
        return why, crane.sea_mode != "OFF" and VM.effective(scene)
    got = _NUMBERS.get(names) or _said(j)
    if got is None or got[0] != _line_key(scene, crane, j):
        if names not in _WANTED:
            _WANTED.add(names)
            _ask()
        if got is None:
            return "Working out how far the hook moves …", False
    if got[1] is None:
        return got[2], crane.sea_mode != "OFF"
    return core.words(got[1], core.MODE_KEYS[crane.sea_mode]), False


def _said(j):
    """The numbers of the built film, kept with it: after opening the project or an undo nothing is worked out again."""
    m = j.motion
    if SAID not in m or BUILT not in m:
        return None
    try:
        return m[BUILT], core.Numbers(**json.loads(m[SAID])), ""
    except (TypeError, ValueError):
        return None


def _ask(wait: float = 0.05) -> None:
    if bpy.app.background:
        return
    if bpy.app.timers.is_registered(_tick):
        bpy.app.timers.unregister(_tick)
    bpy.app.timers.register(_tick, first_interval=wait)


def _tick():
    from . import live_made
    try:
        scene = bpy.context.scene
        if scene is None or not hasattr(scene, "fresing"):
            return None
        if live_made.undoing():
            return 0.05
        asked = bool(_WANTED)
        with live_made.updating():
            changed = sync(scene)
        if asked or changed:
            for w in bpy.context.window_manager.windows:
                for a in w.screen.areas:
                    if a.type in ("VIEW_3D", "PROPERTIES"):
                        a.tag_redraw()
    except Exception as exc:  # noqa: BLE001 - never break the app over a preview
        _WANTED.clear()
        print("Fresing Render: the winch at sea could not be worked out:", exc)
    return None


@persistent
def _on_depsgraph(scene, _depsgraph=None):
    """The crane, the sea or a number changed: the winch follows once it rests (a timer; at once without a screen)."""
    if scene is None or _STATE["busy"] or _STATE["slack"]:
        return
    try:
        from . import animation, live_made
        pl = scene.fresing.lifting
        if not len(pl.cranes) or animation._BAKING[0] or live_made.undoing():
            return
        from . import lifting_multi_sea as MS
        if not any(c.sea_mode != "OFF" for c in pl.cranes) and not _on(scene) and not MS.wanted(scene):
            return
        if scene.fresing.anim_baked:
            _ask_again(scene)
        elif bpy.app.background:
            sync(scene)
        elif not _same(scene):
            _ask(0.25)
    except (AttributeError, ReferenceError):
        return


def _same(scene) -> bool:
    """Is every winch's curve the one for what the scene shows now?"""
    for c, j in _hoists(scene):
        on = is_on(j.motion)
        if c.sea_mode == "OFF":
            if on:
                return False
        elif state(scene, c, j):
            if on:
                return False
        elif not on or j.motion.get(KEY) != _pose_key(scene, c, j):
            return False
    from . import lifting_multi_sea as MS
    return MS.same(scene)


def _ask_again(scene) -> None:
    """The built film was made with other settings of a winch: 6 Animation asks for Build & play."""
    from . import animation
    if animation._BAKING[0] or not scene.fresing.anim_baked or scene.get(animation.STALE):
        return
    for c, j in _hoists(scene):
        was = j.motion.get(BUILT)
        if was is None and c.sea_mode == "OFF":
            continue
        if was != _settings_key(scene, c, j):
            scene[animation.STALE] = True
            return
    from . import lifting_multi_sea as MS
    if not MS.up_to_date(scene):
        scene[animation.STALE] = True


# =====================================================================================================================
# Build and Stop
# =====================================================================================================================

def bake(scene, frames: int) -> list[str]:
    """Build: the winches work against the ship's motion in the film. Returns what the user should know."""
    LAST.clear()
    _FILM.clear()
    changed = False
    notes, todo = [], []
    for c in lifting.plan(scene).cranes:
        if c.sea_mode != "OFF" and (c.root is None or hoist(scene, c) is None):
            notes.append(f"Winch at sea: {c.name}'s hoist joint is gone: place the crane again")
    for c, j in _hoists(scene):
        changed |= _take_out(scene, j.motion)
        if c.sea_mode == "OFF":
            continue
        why = state(scene, c, j)
        if why:
            notes.append(f"Winch at sea: {why}")
            j.motion[BUILT] = _settings_key(scene, c, j)   # (the film is up to date with that: ``_ask_again``)
        else:
            todo.append((c.name, j.name))
    if todo:
        if changed:
            bpy.context.view_layer.update()
        _FILM.update(_film_places(scene, [joints.find(scene, n) for _c, n in todo], frames))
        notes += _bake(scene, todo, frames)
        changed = True
    from . import lifting_multi_sea as MS
    notes += MS.bake(scene, frames)                        # task 0858f: the loads that several cranes hold
    if changed:
        _drums(scene)
    return notes


def _together(scene, crane, tip, hook, many, places) -> tuple:
    """(rope's top, hook, gear | None) the winch of ``crane`` works with: its own, or – with other cranes of its vessel on the same
    load (task 0858f) – the middle of all of them and the weakest numbers of all, so that all give the same rope."""
    if not many:
        return tip, hook, None
    from ..core import lifting_multi_sea as CMS
    got = [(tip, hook)] + [places(x)[:2] for _c, x in many]
    gear = [numbers_of(crane)] + [numbers_of(c) for c, _x in many]
    # (always added in the same order: every crane of the lift gets the same numbers to the last digit)
    order = np.argsort([crane.name] + [c.name for c, _x in many])
    mean = lambda i: sum(np.asarray(got[k][i], float) for k in order) / len(got)      # noqa: E731
    return mean(0), mean(1), (CMS.one_winch([w for w, _u in gear]), CMS.one_unit([u for _w, u in gear]))


def _bake(scene, todo: list, frames: int) -> list[str]:
    from . import lifting_multi_sea as MS
    notes = []
    for cname, jname in todo:
        c, j = lifting.crane_named(scene, cname), joints.find(scene, jname)
        tip, hook, axis = _FILM[jname]
        if not all(_runs_down(a) for x in (jname, *(m.name for _c, m in MS.mates(scene, c)))
                   for a in _FILM[x][2][[0, len(axis) // 2, -1]]):
            notes.append(f"Winch at sea: {cname}'s hoist does not run up and down: its winch holds nothing")
            j.motion[BUILT] = _settings_key(scene, c, j)
            continue
        top, at, gear = _together(scene, c, tip, hook, MS.mates(scene, c), lambda x: _FILM[x.name])
        given = MS.engaged(scene, c, frames)
        r = _work(scene, c, j, top, at, frames, True, gear=gear, mine=(tip, hook) if gear is not None else None, given=given)
        r["paid"] = r["paid"] * given
        key = _settings_key(scene, c, j)
        n = _write(scene, j, r["frames"], r["paid"], axis, "film")
        if "still" in r:
            _keep_still(scene, j, r["frames"], r["still"] * given, axis)
        elif STILL in j.motion:
            del j.motion[STILL]
        j.motion[BUILT] = key
        j.motion[SAID] = json.dumps(dataclasses.asdict(r["numbers"]))
        _NUMBERS[_names(scene, c)] = (key, r["numbers"], "")
        LAST.append({"crane": cname, "joint": jname, "keys": n, **r})
        why = core.outside(numbers_of(c)[1], MS.share_of(scene, c) or _load_on(scene, j)) if c.sea_mode == "PASSIVE" else ""
        if why:
            notes.append(f"Winch at sea, {cname}: {why}")
        why = _too_high(scene, c, j, tip, hook, r)
        if why:
            notes.append(f"Winch at sea, {cname}: {why}")
    return notes


def _too_high(scene, crane, j, tip, hook, r) -> str:
    """'' or that the winch would have to pull the hook block higher than its hoist goes."""
    if not j.use_limits:
        return ""
    from . import swing
    v = swing._values(scene, j, int(r["frames"][-2]))
    if v is None:
        return ""
    down = 1.0 if _FILM[j.name][2][0, 2] < 0.0 else -1.0
    lo, hi = joints.limits(j)
    f = r["frames"]
    x = v[np.clip(f, 1, len(v)) - 1] * down
    top = lo if down > 0 else -hi
    room = float((x + r["paid"]).min()) - top
    if room >= -0.005:
        return ""
    return f"the winch would pull the hook block {ut.dist(-room, 2)} past the hoist's upper end. Lower the hook first"


def again(scene, frames: int) -> None:
    """The same Build once more: a vessel far from the camera is drawn on fewer waves now. The winch works as before (on the
    ship's real motion); only the rope the picture needs is another."""
    from . import lifting_multi_sea as MS
    if LAST:
        todo = [(r["crane"], r["joint"]) for r in LAST]
        LAST.clear()
        _bake(scene, todo, frames)
    MS.again(scene, frames)


def extra(scene, j, frames: int) -> np.ndarray | None:
    """(frames,): what the winch adds to the hoist's value at frames 1 … ``frames`` of the film being built, or None."""
    if not is_on(j.motion):
        return None
    fc = _curve(j.motion)
    from ..core import vessel_motion as MV
    t = np.arange(1, frames + 1) * (scene.render.fps_base / max(scene.render.fps, 1)) + MV.T0
    x, y = np.empty(2 * len(fc.keyframe_points)), None
    fc.keyframe_points.foreach_get("co", x)
    x, y = x[0::2], x[1::2]
    return np.interp(t, x, y) - joints.BIAS


def after_clear(scene) -> None:
    """Stop, or the next Build: the winches stand still. While posing they follow the sea again (``sync``)."""
    from . import lifting_multi_sea as MS
    done = MS.after_clear(scene)
    for m in {j.motion.name: j.motion for j in scene.fresing.joints if j.motion is not None and BUILT in j.motion}.values():
        done |= _take_out(scene, m)
    if done:
        _NUMBERS.clear()
        _drums(scene)


# =====================================================================================================================
# the drum
# =====================================================================================================================

def _drums(scene) -> None:
    """The winch drums and the rope on them turn with all the rope paid out."""
    from . import lifting_rope
    for c in lifting.plan(scene).cranes:
        lifting_rope.follow_winch(scene, c)


# =====================================================================================================================
# the rest of the app
# =====================================================================================================================

def let_go(scene, crane) -> None:
    """A crane is taken out of the plan and its joints stay (a ship's own crane)."""
    j = hoist(scene, crane)
    if j is not None and _take_out(scene, j.motion):
        _drums(scene)
        bpy.context.view_layer.update()


def forget() -> None:
    from . import lifting_multi_sea as MS
    MS.forget()
    _NUMBERS.clear()
    _WANTED.clear()


def after_model_update(scene, mapping: dict) -> list[str]:
    """Model update: what a hook holds against follows its new part id; one that is gone is said."""
    notes = []
    for c in lifting.plan(scene).cranes:
        if not c.sea_on.startswith(THING):
            continue
        new = mapping.get(c.sea_on[len(THING):])
        if new is None:
            continue
        if str(new).startswith("gone:"):
            notes.append(f"Winch at sea: '{c.sea_on_name}', which {c.name}'s hook holds still against, is not in the new model: "
                         "pick it again (8 Lifting plan > Equipment)")
        else:
            c["sea_on"] = THING + str(new)
    return notes


@persistent
def _on_load(_dummy=None):
    forget()
    _FILM.clear()
    _STATE.update(slack=0, busy=False)


def _after_undo(scene) -> None:
    forget()
    if not bpy.app.background:
        _ask(0.1)


def register():
    for lst, fn in ((bpy.app.handlers.depsgraph_update_post, _on_depsgraph), (bpy.app.handlers.load_post, _on_load)):
        if fn not in lst:
            lst.append(fn)
    from . import live_made
    live_made.draw_again_after_undo(_after_undo)


def unregister():
    for lst, fn in ((bpy.app.handlers.depsgraph_update_post, _on_depsgraph), (bpy.app.handlers.load_post, _on_load)):
        while fn in lst:
            lst.remove(fn)
    if bpy.app.timers.is_registered(_tick):
        bpy.app.timers.unregister(_tick)
