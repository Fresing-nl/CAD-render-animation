"""A cable into the sea (task 0081): the catenary from its last contact down to the seabed, the cable lying on the
seabed behind it, and things fitted on the cable (CPS sets, bend restrictors) riding along it.

**The sea end** (``item.b_kind == "SEA"``, settings ``sea_*`` on the cable item). The cable's last contact it
bends round (a horn, a chute, an overboarding sheave) is the hang-off. From there the cable hangs as a catenary
(``core/catenary.py``) down to where it touches the seabed and lies on the seabed behind it to its end, which lies
still. "Add sea end" (or any change of its settings) sets the touch-down at the pose shown: from the **layback**
(the flat distance from where the cable leaves the hang-off to the touch-down) or from the **bottom tension** and
the cable's weight in water; ``sea_laid`` metres lie on the seabed behind it. That fixes two numbers: where the
cable's end lies on the seabed (``sea_start``, in the seabed's coordinates) and its mark (``sea_mark``: metres
along the cable from its start, with nothing paid out – a point at s along the drawn path has the mark s − paid
out, the rule the cable looks follow). From then on the length from the hang-off down to the end is mark + paid
out − s(hang-off), at every moment: the catenary keeps its length exactly, the touch-down moves with the payout and
the vessel, and the stripes on the part lying on the seabed stand still by themselves.

**The seabed moves aft.** The scene keeps the vessel where it is; the seabed and the cable on it move aft under it.
That motion is the empty "FR seabed motion" (``BED``, one per scene, in flex's hidden collection): its place is
advance x the lay direction + the waterline's height, the advance a simple-expression driver – the metres paid out
("With the lay": the touch-down stays where it is behind the vessel) or the vessel speed of Weather & time x the
time (the speed the wake reads: one setting). The Sea surroundings' seabed follows it (a Copy Location constraint,
``surroundings.follow_seabed_motion``). The empty is a **slot** of the cable (``paths._inputs_of``), as the
cable joint's arrow and motion are (the payout, read as spool.py reads it): the live handler and Build's bake see
them move, so a catenary costs no Python per frame (Build writes every frame's shape into the cable's shapes mesh).

**Leaving the hang-off.** The path up to the hang-off wheel is the tight-string solver's (``core/paths.py``); from
where the cable arrives on that wheel ``core.catenary.hang_off`` finds where it leaves: where the catenary's tangent
is the wheel's (no kink). A chute or bend ends where the CAD cable leaves it (its wrap in the CAD pose); a sheave
after half a turn. Steeper than that, the cable leaves at the end and the app warns. Where the catenary's direction
is not the wheel's tangent (beyond the end, or out of the wheel's plane) the cable goes on in a free bend of the
wheel's radius to it (task 0125): no kink.

**Riders** (things on the cable): see the second half of this file.

Units: metres, radians. Nothing here runs unless a cable has a sea end or a rider.
"""

from __future__ import annotations

import json
import math

import bpy
import numpy as np

from ..core import catenary as C
from ..core import flex_kinds as K
from ..core import paths as P
from ..core import units, units_text as ut
from . import flex, joints

BED = "FR seabed motion"                # the empty that carries the seabed (one per scene)
TAG = "fr_sea"                          # on that empty
BOX = "fr_sea_box"                      # on a cable item: hang-off and touch-down (world, CAD place) when last set
SINK = 0.3                              # the cable lying on the seabed sinks this share of its Ø into the silt
SAG = 0.001                             # m: the drawn catenary lies at most this far inside the true curve
N_LAID, N_PILED = 2, 64                 # points of the part on the seabed (straight / with a bight, task 0248)
BIGHT_STEP = math.radians(3.0)          # a point of the bight per 3° it turns
BIGHT_MIN = 2.0                         # m: the points of the bight cover at least this much of the cable on the seabed
N_MIN, N_MAX = 16, 600                  # points of the hanging part
WRAP_SHEAVE = math.pi                   # a sheave lets the cable go at most half round it before it leaves
SHORT = 1e-4                            # m: an arc this short on the hang-off wheel: the cable just touches it
BAND = 0.02                             # m: dead band of "the wheel before has gone past the hang-off" (task 0082)
_STATE = {"sea": {}}                    # runtime: per cable the last solve's numbers (dropped at load / undo)


def forget() -> None:
    _STATE["sea"].clear()
    _STATE.get("moment", {}).clear()
    from . import lay_stations                  # (task 0532d: the stations' tables go with the sea's numbers)
    lay_stations.forget()


def _paths():
    from . import paths
    return paths


def sea_cables(scene) -> list:
    return [it for it in scene.fresing.cables if it.b_kind == "SEA"]


def decider(scene):
    """The cable whose lay moves the seabed (its pay-out, direction and speed): the first one into the sea that is on –
    but one whose second end comes off its carousel is the one being laid, wherever it is in the list (task 0532g)."""
    on = [it for it in sea_cables(scene) if it.enabled]
    return next((it for it in on if it.a_kind == "SPOOL" and it.a_off_at >= 0.0), on[0] if on else None)


def is_sea(item) -> bool:
    return item is not None and item.b_kind == "SEA"


# ---------------------------------------------------------------------------
# numbers: water, weight, payout
# ---------------------------------------------------------------------------

def waterline(scene) -> float:
    """World height of the water's surface: the Sea surroundings' water, else 0."""
    for ob in scene.objects:
        if ob.get("fr_env") == "sea":
            return float(ob.matrix_world.translation.z)
    return 0.0


def wants_flip(scene, item, line) -> bool:
    """paths.read_cad: should this cable's reading (``line``, world, CAD pose) be turned round so that it ends in
    the sea? (Its first point is under water and its last is not.)"""
    if line is None or len(line) < 2:
        return False
    w = waterline(scene)
    return float(line[0][2]) < w - 1e-6 and float(line[-1][2]) >= w - 1e-6


def depth(scene, item) -> float:
    d = float(item.sea_depth)
    return d if d > 0.0 else float(scene.fresing.sea_depth)


def weight(item) -> float:
    """kg/m in water: typed, else from the diameter."""
    w = float(item.sea_weight)
    return w if w > 0.0 else C.wet_weight(float(item.diameter))


def dry_weight(item) -> float:
    """kg/m in air (task 0693): the weight in water plus the water its diameter pushes aside."""
    return C.dry_weight(weight(item), float(item.diameter))


def air_height(scene, item, h):
    """m of the hang-off's height ``h`` (over the cable's middle on the seabed) that lies above the water: the cable
    between the waterline and the hang-off hangs in air there (task 0693, 0667 choice 2)."""
    return np.maximum(np.asarray(h, dtype=float) + bottom_z(scene, item), 0.0)


def bottom_z(scene, item) -> float:
    """Height of the middle of the cable lying on the seabed, in the seabed's coordinates (0 = the waterline)."""
    return -depth(scene, item) + (0.5 - SINK) * float(item.diameter)


def _pay_map(scene, item):
    """(top joint, k, c, sign): metres paid out = sign x (k x top's value + c) – ``paths.pay_map`` (task 0768: nothing
    from a speed joint that carries the cable's start)."""
    return _paths().pay_map(scene, item)


def payout(scene, item) -> float:
    top, k, c, sign = _pay_map(scene, item)
    if top is None:
        return 0.0
    return sign * (k * joints.get_value(top) + c)


def _wrap_max(item, c) -> float:
    """How far round the hang-off the cable may go before it leaves: a chute or bend ends where CAD drew the cable
    leave it, a sheave after half a turn."""
    if c.kind == "SHEAVE":
        return WRAP_SHEAVE
    w = float(c.wrap_cad)
    return w if w > 1e-6 else math.radians(90.0)


# ---------------------------------------------------------------------------
# the seabed's motion
# ---------------------------------------------------------------------------

def bed(scene, create: bool = False):
    ob = bpy.data.objects.get(BED)
    if ob is not None and ob.get(TAG) != "bed":
        ob = None
    if ob is None and create:
        ob = bpy.data.objects.new(BED, None)
        ob[TAG] = "bed"
        ob.empty_display_size = 0.01
        ob.hide_render = ob.hide_select = True
        flex._collection(scene).objects.link(ob)
    if ob is not None and create and ob.name not in scene.objects:
        flex._collection(scene).objects.link(ob)
    return ob


def moves_by_time(scene, item) -> bool:
    """The seabed moves with the clock (the vessel sails), not with the payout: "Vessel speed" is the vessel's own and
    the vessel sails at some moment – 5 Scene & Render > Vessel at work Ahead at Weather & time's vessel speed, or a
    Vessel at work step of a built animation (task 0192, bug hunt 6 row 8: Weather & time on or off)."""
    if item.sea_speed != "WEATHER":
        return False
    keyed = ahead_keys(scene)
    if keyed is not None:
        return bool(np.abs(keyed).max(initial=0.0) > 0.0)
    return _speed_ms(scene) > 0.0


def _speed_ms(scene) -> float:
    """m/s ahead the panel sets now: 5 Scene & Render > Vessel at work (Ahead: Weather & time's vessel speed; Still,
    sideways, turning: 0), whether or not Weather & time is on (task 0192)."""
    from . import vessel_work
    try:
        return max(float(vessel_work.speed_now(scene)), 0.0) * KNOT
    except Exception:                           # (an older scene without the panel)
        return 0.0


KNOT = 0.514444                         # m/s
KEYED_AT = "fr_bed_keyed_at"            # on the scene: the panel's speed and mode when the bed was keyed (0192)
SAILED = "fr_bed_sailed"                # on the bed: its keys hold the metres sailed since the first frame (task 0192)


def ahead_keys(scene):
    """(frames,) knots ahead at every frame of a built animation whose Vessel at work steps keyed the speed (the
    channel ``fr_vw_ahead``, task 0154), else None."""
    if not getattr(scene.fresing, "anim_baked", ""):
        return None
    from ..core import vessel_work as vw_core
    from . import vessel_work
    path = '["' + vw_core.prop("ahead") + '"]'
    try:
        fc = next((c for c in vessel_work._scene_curves(scene) if c.data_path == path), None)
    except Exception:
        fc = None
    if fc is None or fc.mute or not len(fc.keyframe_points):
        return None
    first, end = int(scene.frame_start), int(max(scene.frame_start, scene.frame_end))
    return np.array([fc.evaluate(f) for f in range(first, end + 1)], dtype=float)


def sailed(scene, knots) -> np.ndarray:
    """(frames,) metres sailed from the first frame at ``knots`` per frame (linear between frames: as the channel's
    keys)."""
    v = np.asarray(knots, dtype=float) * KNOT
    dt = float(scene.render.fps_base) / max(float(scene.render.fps), 1.0)
    out = np.zeros(len(v))
    if len(v) > 1:
        out[1:] = np.cumsum(0.5 * (v[1:] + v[:-1]) * dt)
    return out


def speed_key(scene) -> str:
    """The panel's vessel setting the seabed's speed comes from (Weather & time's speed, Vessel at work's mode)."""
    from . import vessel_work
    try:
        st = vessel_work.setting(scene)
        return json.dumps([st.mode, round(float(st.speed), 4), round(float(st.thrust), 4), st.side])
    except Exception:
        return ""


def bed_key(scene) -> list:
    """What the seabed's sailing depends on (vessel_motion.motion_key): the speed now, or the keyed speeds."""
    keyed = ahead_keys(scene)
    if keyed is not None:
        return [round(float(x), 4) for x in keyed[np.r_[0, np.nonzero(np.diff(keyed))[0] + 1]]] + [len(keyed)]
    return [round(_speed_ms(scene) / KNOT, 4)]


def _drive(ob, index: int, expr: str, variables: list) -> None:
    fc = ob.animation_data.drivers.find("location", index=index) if ob.animation_data else None
    if fc is None:
        fc = ob.driver_add("location", index)
    for m in list(fc.modifiers):
        fc.modifiers.remove(m)
    # Blender 5.2.3 writes 0 for a driver result between 0 and about 1e-4 (CLAUDE.md section 8): the seabed's first
    # 0.1 mm of payout is lost. Too small to see, so no joints.BIAS-style offset (bug hunt 0118 row 18d).
    d = fc.driver
    d.type = "SCRIPTED"
    while d.variables:
        d.variables.remove(d.variables[0])
    for name, id_type, idb, path in variables:
        v = d.variables.new()
        v.name, v.type = name, "SINGLE_PROP"
        v.targets[0].id_type = id_type
        v.targets[0].id = idb
        v.targets[0].data_path = path
    d.expression = expr


def _undrive(ob) -> None:
    ad = ob.animation_data
    if ad is None:
        return
    for fc in list(ad.drivers):
        if fc.data_path == "location":
            ad.drivers.remove(fc)


def _keys_off(ob, keep: bool) -> None:
    """The bed's keys of the metres sailed go when they are not wanted (no step keys the speed, Clear keys)."""
    if keep or not ob.get(SAILED):
        return
    del ob[SAILED]
    from . import animation
    ad = ob.animation_data
    if ad is not None and ad.action is not None and ad.action.get(animation.TAG):
        animation._drop_action(ob)


def sync_bed(scene) -> None:
    """The empty "FR seabed motion" for the scene's sea cables: at the waterline, moved aft by the payout or by the
    vessel speed x time (``decider``'s cable decides the lay direction and the speed); the seabed of the
    Sea surroundings follows it. Nothing without a sea end."""
    from . import second_end
    sea = [it for it in sea_cables(scene) if it.enabled]
    ob = bed(scene, create=bool(sea))
    if ob is None:
        return
    z = waterline(scene)
    if abs(ob.location.z - z) > 1e-7:
        ob.location.z = z
    if not any(second_end.carries(scene, it) for it in sea) and (ob.delta_location[0] or ob.delta_location[1]) and \
            not second_end._curves(ob):
        ob.delta_location = (0.0, 0.0, 0.0)     # (task 0532g: no held end carries the seabed any more)
    if not sea:
        _keys_off(ob, keep=False)
        _undrive(ob)
        ob.location.x = ob.location.y = 0.0
        return
    it = decider(scene)
    u = np.array(it.sea_dir, dtype=float)
    u[2] = 0.0
    u = u / max(np.linalg.norm(u), 1e-12)
    keyed = ahead_keys(scene) if it.sea_speed == "WEATHER" else None
    _keys_off(ob, keep=keyed is not None)
    if keyed is not None:                       # a Vessel at work step changes the speed (task 0192): keys of the
        _undrive(ob)                            # metres sailed, one per frame while the speed changes
        from . import animation
        s = sailed(scene, keyed)
        first = int(scene.frame_start)
        dv = np.diff(keyed)
        keep = [0] + [f for f in range(1, len(s) - 1) if dv[f - 1] != 0.0 or dv[f] != 0.0] + [len(s) - 1]
        keep = sorted(set(k for k in keep if 0 <= k < len(s)))
        cb = animation._channelbag(ob, "OBJECT")
        for i in (0, 1):
            animation._write(cb, "location", i, [(first + f, float(s[f] * u[i]), "LINEAR", "AUTO") for f in keep])
        ob[SAILED] = True
        scene[KEYED_AT] = speed_key(scene)      # (the panel the keys were built from: weather_changed compares)
    elif moves_by_time(scene, it):
        v = _speed_ms(scene)
        for i in (0, 1):
            k = v * float(u[i])
            _drive(ob, i, f"(frame - f0) * b / max(fps, 1) * {k!r}",
                   [("fps", "SCENE", scene, "render.fps"), ("b", "SCENE", scene, "render.fps_base"),
                    ("f0", "SCENE", scene, "frame_start")])
    else:
        top, k, c, sign = _pay_map(scene, it)
        if top is None or top.motion is None:
            _undrive(ob)
            ob.location.x = ob.location.y = 0.0
        else:
            for i in (0, 1):
                kk = k * sign * float(u[i])
                _drive(ob, i, joints.expression(kk, c * sign * float(u[i])),
                       [("a", "OBJECT", top.motion, joints.COUPLING_PATH)])
    try:
        from . import surroundings
        follow = getattr(surroundings, "follow_seabed_motion", None)
        if follow is not None:
            for o in scene.objects:
                if o.get("fr_env") in ("seabed", "stones"):
                    follow(o)
    except Exception:                           # (the seabed is the Sea's: never in the way of the cable)
        pass


def slot_objects(scene, item) -> list:
    """[(object, role)]: what a sea end reads every moment – the seabed's motion, the cable joint's arrow and
    motion (the payout is the motion's place along its arrow)."""
    ob = bed(scene, create=True)
    out = [(ob, "sea_bed")]
    top = _pay_map(scene, item)[0]
    if top is not None and top.frame is not None and top.motion is not None:
        out += [(top.frame, "sea_pay_frame"), (top.motion, "sea_pay_motion")]
    return out


def _roles(slots) -> dict:
    return {sl.role: k for k, sl in enumerate(slots) if sl.role}


def _pay_of(scene, item, rel, roles) -> np.ndarray:
    F = rel.shape[0]
    if "sea_pay_frame" not in roles or "sea_pay_motion" not in roles:
        return np.full(F, payout(scene, item))
    local = np.linalg.inv(rel[:, roles["sea_pay_frame"]]) @ rel[:, roles["sea_pay_motion"]]
    _top, k, c, sign = _pay_map(scene, item)
    return sign * (k * local[:, 2, 3] + c)


# ---------------------------------------------------------------------------
# solving
# ---------------------------------------------------------------------------

def _unit(v):
    v = np.asarray(v, dtype=float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-300)


def _apply(M, p):
    return np.einsum("fij,fj->fi", M[:, :3, :3], p) + M[:, :3, 3]


def _turn(M, v):
    return _unit(np.einsum("fij,fj->fi", M[:, :3, :3], v))


class _Arrive:
    """The path from the cable's start up to where it arrives on the hang-off wheel, and that wheel, for F moments:
    the solver's points (part coordinates) and the wheel in the seabed's coordinates (metres)."""

    def __init__(self, scene, item, rel, slots, starts, centres, axes, radii, sides, on0, wraps0, scale, counts=None,
                 last: int = -1, gone: int = 0, held: bool = False):
        paths = _paths()
        self.gone = gone                        # (task 0532g: the wheels before the one that holds the cable's end)
        roles = _roles(slots)
        F, W = rel.shape[0], len(radii)
        self.F, self.W, self.scale = F, W, scale
        self.bed = rel[:, roles["sea_bed"]]
        self.inv = np.linalg.inv(self.bed)
        self.pay = _pay_of(scene, item, rel, roles)
        if held:                                # (held by the quadrant – its length stays what it is)
            self.pay = np.full(F, float(item.a_off_at))
        wheels = paths._wheels(item)[gone:]
        c_last = wheels[last]                   # (the hang-off: the last wheel, or one before it, task 0082)
        self.wmax = _wrap_max(item, c_last)
        n = axes[:, -1]
        sd = float(sides[-1])
        down = _turn(self.bed, np.tile([0.0, 0.0, -1.0], (F, 1)))      # (part coordinates)
        lay = _turn(self.bed, np.tile(_flat(item.sea_dir), (F, 1)))
        e = _away(down, lay, n)
        td = centres[:, -1] + radii[-1] * sd * np.cross(e, n)          # where the wheel's tangent points down
        ends = td + e * max(float(radii[-1]), 1e-3)
        self.is_held = held
        s_dir, s_rad = (None, None) if held else \
            paths.start_ease(scene, item, rel, slots, scale)                  # (task 0409: eased into the grooves)
        grips = None if held else \
            paths.grips_of(scene, item, rel, slots, scale, W=W) or None       # (task 0532c: its tensioners)
        if counts is None:
            res = P.solve_frames(starts, centres, axes, radii, sides, ends, on0, False, held=True, wraps0=wraps0,
                                 ease=paths.EASE, start_dir=s_dir, start_radius=s_rad, grips=grips)
            ok = res["ok"]
            widest = res["wrap"][ok].max(axis=0) if ok.any() else np.zeros(W)
            widest[-1] = max(float(widest[-1]), self.wmax)
            # every wheel may come to hang the cable (task 0082): points enough for the wrap it may have then, so a
            # pose shown live is drawn as finely as along a built animation
            ws = paths._wheels(item)[gone:][:W]
            widest[:len(ws)] = np.maximum(widest[:len(ws)], [_wrap_max(item, c) for c in ws])
            counts = paths._counts(np.asarray(radii) * scale, widest)
        res = P.solve_frames(starts, centres, axes, radii, sides, ends, on0, False, counts=counts, held=True,
                             wraps0=wraps0, ease=paths.EASE, start_dir=s_dir, start_radius=s_rad, grips=grips)
        self.res, self.counts = res, counts
        i0 = int(res["first"][-1])
        self.i0, self.n_arc = i0, int(res["counts"][-1])
        self.arrive = _apply(self.inv, res["points"][:, i0])
        self.s_arrive = res["s"][:, i0] * scale
        self.centre = _apply(self.inv, centres[:, -1])
        self.axis = _turn(self.inv, axes[:, -1])
        self.radius = float(radii[-1]) * scale
        self.side = sd

    def take(self, idx):
        """The same for some of the moments only (``idx``: their indices)."""
        out = _Arrive.__new__(_Arrive)
        out.__dict__.update(self.__dict__)
        idx = np.asarray(idx, dtype=np.int64)
        out.F = len(idx)
        for key in ("bed", "inv", "pay", "arrive", "s_arrive", "centre", "axis"):
            setattr(out, key, getattr(self, key)[idx])
        res = dict(self.res)
        for key in ("points", "s", "wrap", "length", "ok", "bad", "held", "lifted"):
            res[key] = res[key][idx]
        if "grip_kink" in res:                  # (task 0532c)
            res["grip_kink"] = res["grip_kink"][idx]
        res["problems"] = {j: self.res["problems"][int(f)] for j, f in enumerate(idx) if int(f) in self.res["problems"]}
        out.res = res
        return out


def _flat(v) -> np.ndarray:
    v = np.array(v, dtype=float)
    v[2] = 0.0
    return v / max(float(np.linalg.norm(v)), 1e-12)


FLAT = 0.2                              # a wheel whose plane holds less of "down" than this lies (nearly) flat


def _away(down, lay, axis) -> np.ndarray:
    """(F, 3) unit, in the wheel's plane: the way a cable hanging from it goes – down; for a wheel lying (nearly)
    flat, where "down" says nothing, the lay direction (task 0125: the quadrant tipped flat at the seabed)."""
    d = down - (down * axis).sum(1, keepdims=True) * axis
    lv = lay - (lay * axis).sum(1, keepdims=True) * axis
    flat = np.linalg.norm(d, axis=1) < FLAT
    return _unit(np.where(flat[:, None], lv, d))


def _down_point(centre, axis, radius: float, side: float, down, lay=None) -> np.ndarray:
    """(F, 3): where a wheel's tangent points straight down – where a cable hanging from it leaves it (for a wheel
    lying flat: where it points along ``lay``)."""
    e = _away(down, down if lay is None else lay, axis)
    return centre + radius * side * np.cross(e, axis)


def _sub_arrive(scene, item, rel, slots, parts, idx, h: int, counts, gone: int = 0, held: bool = False) -> _Arrive:
    """The path up to wheel ``h`` (the wheels after it left out) for the moments ``idx``."""
    starts, centres, axes, radii, sides, on0, wraps0, scale = parts
    return _Arrive(scene, item, rel[idx], slots, starts[idx], centres[idx][:, :h + 1], axes[idx][:, :h + 1],
                   radii[:h + 1], sides[:h + 1], on0, None if wraps0 is None else list(wraps0)[:h + 1], scale,
                   counts=list(counts)[:h + 1], last=h, gone=gone, held=held)


def _landing(scene, item, h: int, idx, first, gone: int = 0):
    """(len(idx),) bool: the moments whose free bend may come onto the seabed in a bend (task 0408) – not once wheel h
    was let go (from its let-go frame on it settles onto the seabed and the cable lies down from it, task 0248)."""
    paths = _paths()
    wi = paths._wheel_indices(item)[gone:]
    out = np.ones(len(idx), dtype=bool)
    if not 0 <= int(h) < len(wi):
        return out
    f0 = int(item.contacts[wi[int(h)]].let_go_frame)
    if f0 < 0:
        return out
    frames = np.full(len(idx), int(scene.frame_current)) if first is None else int(first) + np.asarray(idx)
    return frames < f0


def _settled_bend(scene, item, h: int, idx, first, gone: int = 0) -> np.ndarray:
    """(len(idx),) m: how tightly the bottom of the hang may bend at each moment (``core.catenary.hang``'s ``a_min``,
    task 0491) – none until wheel h is let go, then the cable's smallest bend (``min_bend``) eased in as it settles
    (the same share as the settle: no jump). Before, the let-go cable's hang bent onto the seabed at a radius of a few
    cm (the catenary's own a) and, once the sheave lay on the seabed, folded into a hook."""
    paths = _paths()
    out = np.zeros(len(idx))
    wi = paths._wheel_indices(item)[gone:]
    if not 0 <= int(h) < len(wi):
        return out
    f0 = int(item.contacts[wi[int(h)]].let_go_frame)
    seconds = float(getattr(item, "sea_settle", 0.0))
    if f0 < 0 or seconds <= 0.0:
        return out
    frames = np.full(len(idx), int(scene.frame_current)) if first is None else int(first) + np.asarray(idx)
    fps = scene.render.fps / max(float(scene.render.fps_base), 1e-9)
    share = np.where(frames >= f0, paths.settle_share((frames - f0) / fps, seconds), 0.0)
    probe = paths._STATE.get("probe")           # (``_lay_down`` works out how it lies down at a share of its own)
    if probe is not None and probe[0] == f0:
        share = np.where(frames >= f0, float(probe[1]), 0.0)
    return share * min_bend(item)


CURRENT_MIN = 1e-6                      # m/s: a slower current is none
FLEET_NOTE = math.radians(10.0)         # the current pulls the cable out of its hang-off wheel's plane this far: a word


def current(scene):
    """(ux, uy) m/s: the sea's current in world x / y (task 0403) – the ocean type's Spec (already turned to the bow,
    task 0403 piece A); None for Custom (no Spec) or a current of nothing."""
    try:
        from . import surroundings
        spec = surroundings.sea_spec(scene.fresing)
    except Exception:                           # (an older project being read)
        return None
    if spec is None:
        return None
    from ..core import sea as _sea_core
    ux, uy = _sea_core.current_vector(spec)
    if math.hypot(ux, uy) < CURRENT_MIN:
        return None
    return float(ux), float(uy)


def _current_kw(scene, item) -> dict:
    """``hang_off``'s current arguments for the cable (task 0403): the current in the seabed's coordinates (the seabed
    empty only moves, but its turn is taken off all the same), the drag of its Ø (Cd 1.2 for every cable – owner,
    Q7) and its weight in water; {} without a current (still water: the numbers as before, bit for bit)."""
    cur = current(scene)
    if cur is None or float(getattr(item, "diameter", 0.0) or 0.0) <= 0.0:
        return {}
    u = np.array([cur[0], cur[1], 0.0])
    ob = bed(scene)
    if ob is not None:
        u = np.array(ob.matrix_world.to_3x3().inverted_safe(), dtype=float) @ u
    return {"current": u, "drag_k": C.drag_k(float(item.diameter)), "weight": weight(item) * C.G}


def _hang_of(scene, item, a, idx, h: int, prev, F: int, first=None):
    """``core.catenary.hang_off`` for the moments ``idx`` hanging from wheel ``h`` (``a``: their _Arrive)."""
    W = len(_paths()._wheels(item)) - a.gone
    L0 = float(item.sea_mark) + a.pay - a.s_arrive
    land = _landing(scene, item, h, idx, first, a.gone)
    r_min = _settled_bend(scene, item, h, idx, first, a.gone)
    ck = _current_kw(scene, item)               # (task 0403: in a current; {} = still water, as before)
    if F > 1:
        # along an animation each moment keeps to the answer of the one before, never to the last Build's (task 0160:
        # two Builds gave twitches on different frames)
        return C.hang_off_steady(a.centre, a.axis, a.radius, a.side, a.arrive, a.wmax,
                                 np.array(item.sea_start, dtype=float), np.array(item.sea_dir, dtype=float),
                                 bottom_z(scene, item), L0, frames=idx, r_min=r_min, land=land,
                                 turn_r=min_bend(item), **ck)
    psi0 = None
    if prev is not None and len(prev["psi"]) == F and \
            (np.asarray(prev.get("hang", np.full(F, W - 1)))[idx] == h).all():
        psi0 = prev["psi"][idx]
    return C.hang_off(a.centre, a.axis, a.radius, a.side, a.arrive, a.wmax, np.array(item.sea_start, dtype=float),
                      np.array(item.sea_dir, dtype=float), bottom_z(scene, item), L0, psi0=psi0, r_min=r_min,
                      land=land, turn_r=min_bend(item), **ck)


def _second_end():
    from . import second_end
    return second_end


SAG_ROUNDS = 6                          # the hanging piece before the last wheel and the hang after it: at most so many
SAG_TOL = 0.0005                        # m … or until the point where it arrives moves less than this


def _sagged(scene, item, a, idx, h: int, wheels, hr: dict, prev, F: int, first) -> tuple:
    """(_Arrive, its hang) with the piece between wheel h - 1 and the last wheel h hanging, not straight (task 0532g,
    ``core.second_end.span``): a quadrant coming up under the cable then lifts it from where it hangs – a straight would
    arrive on it steeper and take the cable up to 0.3 m too late, in one frame. Moments that have no such piece (wheel h
    stands aside, wheel h - 1 is not touched) stay as they are."""
    from ..core import second_end as E
    centres, axes, radii, sides, scale = wheels
    res = a.res
    apart = np.linalg.norm(centres[idx, h] - centres[idx, h - 1], axis=1) > 1e-9     # (else set aside: not there yet)
    sel = np.flatnonzero(res["ok"] & ~res["lifted"][:, h] & ~res["lifted"][:, h - 1] & apart)
    if not len(sel):
        return a, hr
    b = a.take(sel)
    at = np.asarray(idx)[sel]
    c1, k1 = _apply(b.inv, centres[at, h - 1]), _turn(b.inv, axes[at, h - 1]) * float(sides[h - 1])
    k2, r1 = b.axis * b.side, float(radii[h - 1]) * scale
    i1, n1 = int(res["first"][h - 1]), int(res["counts"][h - 1])
    came = _apply(b.inv, b.res["points"][:, i1])                       # where the cable arrives on wheel h - 1
    w_max = _wrap_max(item, _paths()._wheels(item)[a.gone:][h - 1])
    rho = came - c1
    t1 = _unit(np.cross(k1, rho))
    was = b.res["wrap"][:, h - 1]
    got = {"wrap": was}

    def leave(d):                               # where it leaves wheel h - 1 along d, at most at that wheel's end
        w = C._wrap_of(d, k1, t1)
        w = was + (w - was + math.pi) % (2.0 * math.pi) - math.pi        # (the turn next to the straight's)
        got.update(wrap=np.clip(w, 0.0, max(w_max, float(was.max()))))
        return C.wheel_point(c1, k1, r1, 1.0, came, got["wrap"])[0]

    bottom = bottom_z(scene, item)
    straight, s_straight = b.arrive.copy(), b.s_arrive.copy()
    h2 = _take_hung(hr, sel, len(idx))
    sp = None
    for _ in range(SAG_ROUNDS):
        touches = (h2["kind"] == C.NORMAL) | (h2["kind"] == C.PILED)
        z0 = np.where(touches, bottom - h2["a"],
                      np.asarray(h2["T"])[:, 2] - h2["a"] / np.maximum(np.cos(h2["angle"]), 1e-6))
        sp = E.span(c1, k1, r1, b.centre, k2, b.radius, z0, leave)
        good = sp["ok"] & np.isfinite(sp["P2"]).all(axis=1)
        arrive = np.where(good[:, None], sp["P2"], straight)
        s1 = b.res["s"][:, i1] * scale + r1 * got["wrap"]
        far = float(np.linalg.norm(arrive - b.arrive, axis=1).max())
        b.arrive, b.s_arrive = arrive, np.where(good, s1 + sp["length"], s_straight)
        h2 = _hang_of(scene, item, b, at, h, prev, F, first)
        if far < SAG_TOL:
            break
    # what is drawn: the arc on wheel h - 1 up to where the cable leaves it now, and the hanging piece
    out = a.take(np.arange(a.F))
    res = out.res = dict(out.res)
    for key in ("points", "s", "wrap"):
        res[key] = np.array(res[key])
    g = np.flatnonzero(good)
    if len(g):
        on, bed = sel[g], b.bed[g]
        t = np.linspace(0.0, 1.0, n1)
        wrap = got["wrap"][g]
        arc = np.stack([C.wheel_point(c1[g], k1[g], r1, 1.0, came[g], wrap * x)[0] for x in t], axis=1)
        s0 = res["s"][on, i1] * scale
        res["points"][on, i1:i1 + n1] = _apply_n(bed, arc)
        res["s"][on, i1:i1 + n1] = (s0[:, None] + r1 * wrap[:, None] * t) / scale
        res["wrap"][on, h - 1] = wrap
        n = int(out.i0) - (i1 + n1)
        if n > 0:
            t = np.arange(1, n + 1) / (n + 1.0)
            one = {k: v[g] for k, v in sp.items()}
            res["points"][on, i1 + n1:out.i0] = _apply_n(bed, E.span_points(one, t))
            res["s"][on, i1 + n1:out.i0] = ((s0 + r1 * wrap)[:, None] + one["length"][:, None] * t) / scale
    out.arrive[sel], out.s_arrive[sel] = b.arrive, b.s_arrive
    hr = {k: (np.array(v) if isinstance(v, np.ndarray) else v) for k, v in hr.items()}
    for k, v in h2.items():
        if isinstance(v, np.ndarray) and v.shape[:1] == (len(sel),) and isinstance(hr.get(k), np.ndarray) and \
                hr[k].shape[:1] == (len(idx),):
            if hr[k].dtype != v.dtype:
                hr[k] = hr[k].astype(np.result_type(hr[k], v))
            hr[k][sel] = v
    return out, hr


def _take_hung(hr: dict, sel, n: int) -> dict:
    return {k: (v[sel] if isinstance(v, np.ndarray) and v.shape[:1] == (n,) else v) for k, v in hr.items()}


def _hang_offs(scene, item, rel, slots, parts, ar, prev=None, first=None) -> tuple:
    """(hang (F,), {wheel index: (moments, _Arrive for them, hang_off for them)}) – task 0082. The cable hangs from
    its last wheel, unless that wheel is **released**: the solver lifts it (the cable runs past it), the cable would
    leave it where it arrives (it does not bend round it), or the wheel before it has gone past it in the lay
    direction (its hanging point lies further aft: a quadrant carried over the stern and down past the horn), so a
    cable hanging from that one never comes to it, or the wheel before has come down over it (their circles overlap:
    no path fits round both, task 0125). Then the wheel before hangs it, and so on (never the first).
    The pose decides, live and along an animation alike: a wheel the moving one comes back in front of, and the
    cable bends round again, catches it again. Against flicker, "gone past" has a dead band of ``BAND``: within it
    a wheel stays as it was a moment before (the frame before, or the pose solved a moment ago live)."""
    _starts, centres, axes, radii, sides, _on0, _wraps0, _scale = parts
    F, W = rel.shape[0], len(radii)
    hang = np.full(F, W - 1, dtype=np.int64)
    got = {W - 1: (np.arange(F), ar)}
    hung = {}
    down = _turn(ar.bed, np.tile([0.0, 0.0, -1.0], (F, 1)))
    lay = np.array(item.sea_dir, dtype=float)
    lay[2] = 0.0
    lay = _turn(ar.bed, np.tile(lay, (F, 1)))
    for h in range(W - 1, -1, -1):
        idx = np.flatnonzero(hang == h)
        if not len(idx):
            break
        if h not in got:
            got[h] = (idx, _sub_arrive(scene, item, rel, slots, parts, idx, h, ar.counts, ar.gone, ar.is_held))
        a = got[h][1]
        hung[h] = _hang_of(scene, item, a, idx, h, prev, F, first)
        if h == W - 1 and h > 0 and _second_end().sags(item):
            a, hung[h] = _sagged(scene, item, a, idx, h, (centres, axes, radii, sides, _scale), hung[h], prev, F, first)
            got[h] = (idx, a)
        if h == 0:
            break
        lifted = a.res["lifted"][:, h] & a.res["ok"]
        touch = hung[h]["psi"] * a.radius >= SHORT
        td_h = _down_point(centres[idx, h], axes[idx, h], radii[h], sides[h], down[idx], lay[idx])
        td_p = _down_point(centres[idx, h - 1], axes[idx, h - 1], radii[h - 1], sides[h - 1], down[idx], lay[idx])
        d = ((td_p - td_h) * lay[idx]).sum(1)            # > 0: the wheel before has gone past this one
        # the wheel before has come down over this one: their circles overlap and no straight fits between them on
        # their sides (task 0125: the D's gutter over horn A) – the cable lies on the one that came, not on both
        gap = np.linalg.norm(centres[idx, h] - centres[idx, h - 1], axis=1) - (radii[h] + radii[h - 1])
        over = ~a.res["ok"] & (np.asarray(a.res["bad"]) == h) & (gap < 0.0)
        sure = lifted | ~touch | (d > BAND) | over
        near = d > -BAND
        was = bool(F == 1 and prev is not None and len(prev.get("hang", ())) == 1 and int(prev["hang"][0]) < h)
        out_h = np.zeros(len(idx), dtype=bool)
        last = -2
        for j, f in enumerate(idx):
            if int(f) != last + 1:
                was = was if j == 0 else False
            out_h[j] = sure[j] or (was and near[j])
            was, last = bool(out_h[j]), int(f)
        free = np.zeros(F, dtype=bool)
        free[idx] = out_h
        if not free.any():
            break
        hang[free] = h - 1
    out = {}
    for h in np.unique(hang):
        h = int(h)
        want = np.flatnonzero(hang == h)
        if h not in got:
            a = _sub_arrive(scene, item, rel, slots, parts, want, h, ar.counts, ar.gone, ar.is_held)
            hr = _hang_of(scene, item, a, want, h, prev, F, first)
        else:
            idx, a = got[h]
            hr = hung[h]
            if len(idx) != len(want) or (idx != want).any():
                sel = np.searchsorted(idx, want)
                a, hr = a.take(sel), _take_hung(hr, sel, len(idx))
        out[h] = (want, a, hr)
    return hang, out


def _wheel_parts(scene, item, rel, slots, scale):
    """starts, centres, axes, radii, sides, on0 as paths._solve_item works them out (part coordinates)."""
    paths = _paths()
    return paths._solve_parts(scene, item, rel, slots)


STEEP_NOTE = math.radians(2.0)          # a cable leaving a chute beyond its end by more than this is reported
BEND_STEP = math.radians(0.5)           # the free bend between the hang-off wheel and the catenary: a point per 0.5°


def bend_points(turn: float) -> int:
    """Points of the free bend (task 0125) for the largest turn it makes at any moment (0: no bend, no points)."""
    if turn < C.BEND_MIN:
        return 0
    return int(np.clip(math.ceil(turn / BEND_STEP), 4, 400))


def laid_points(piled: float, turn: float = 0.0) -> int:
    """Points for a cable piled up on the seabed: it lies in one bight next to the touch-down (task 0248), ``turn``
    the most its four arcs turn in all (4 θ, rad) – a point per ``BIGHT_STEP``, at least ``N_PILED``. (``piled``, the
    length on the seabed, no longer counts: the rest of it lies straight.)"""
    if piled <= 0.0:
        return N_LAID
    return int(np.clip(math.ceil(max(turn, 0.0) / BIGHT_STEP) + 2, N_PILED, 400))


SPREAD = 0.26                           # x the cable's diameter: the points of the hanging part lie at least this far
SPREAD_MIN = 0.005                      # m (and at least this) apart where the hang is short (task 0491)


def spread_hang(s_h, L, n: int, gap: float) -> np.ndarray:
    """(F,): how far from the hang-off the ``n`` points of the hanging part reach (task 0491) – its own length, or
    where that is shorter than n x ``gap``, on over the cable on the seabed after it as far as that (at most half of
    what lies there). It changes with the hang's length without a jump."""
    s_h, L = np.asarray(s_h, dtype=float), np.asarray(L, dtype=float)
    laid = np.maximum(L - s_h, 0.0)
    return np.maximum(s_h, np.minimum(n * float(gap), s_h + 0.5 * laid))


def bight_lam(s_h, L, length, n: int, gap: float = 0.0) -> np.ndarray:
    """(F, n) arc lengths from the hang-off for the n points on the seabed (task 0248): all but the last over the bight
    next to the touch-down (at least ``BIGHT_MIN`` m of it, so they never fall on one place) and the last at the end S
    – the rest lies straight. ``length`` (F,): how far along the cable its bights reach (0: none, it lies straight –
    the same rule, so the points do not jump where a moment comes to pile up). Two points (no moment piles): one
    halfway, one at S, as before."""
    s_h, L, length = (np.asarray(x, dtype=float) for x in (s_h, L, length))
    laid = np.maximum(L - s_h, 0.0)
    if n < 3:
        return s_h[:, None] + laid[:, None] * (np.arange(1, n + 1) / n)
    reach = np.minimum(np.maximum(length, max(BIGHT_MIN, (n - 2) * float(gap))), laid)   # (task 0491: ≥ gap apart)
    j = np.arange(1, n) / (n - 1)
    return np.concatenate([s_h[:, None] + reach[:, None] * j, L[:, None]], axis=1)


_SEA_KEYS = ("kind", "psi", "a", "layback", "angle", "laid", "suspended", "excess", "steep", "short", "kink", "tdp",
             "T", "pay", "bottom", "top", "T_part", "tdp_part", "length", "h", "straight", "bight_span",
             "cur", "lean", "lean_side", "td_moved", "fleet", "share")    # (task 0403: in a current)


def solve(scene, item, rel, slots, starts, centres, axes, radii, sides, on0, wraps0, scale, first=None,
          gone: int = 0, held: bool = False) -> dict:
    """The cable's shape at F moments with its end in the sea: ``core.paths.solve_frames``' result (points in the
    cable part's coordinates) with the hang-off wheel's arc ending where the cable leaves it, the catenary and the
    part on the seabed after it; plus ``sea`` (the numbers per moment, "hang": the wheel it hangs from),
    ``released`` (F, W: the wheels it has left, task 0082) and ``sea_notes`` [(moment, words)].

    Every moment has the same points: a moment that hangs from an earlier wheel puts the points of the wheels it has
    left on its catenary. ``first``: the frame of moment 0 (None: the pose shown) – a moment after its hang-off wheel
    was let go keeps the cable that lay on the seabed then where it lay (task 0248, ``core.catenary.bight``).

    ``gone`` / ``held`` (task 0532g): the cable's first ``gone`` wheels are off it (``radii`` … hold the others only) and
    its second end is held by the first one left: its length is the one it had when that end came off its spool. The
    numbers of the wheels in the result count from the first one left."""
    F = rel.shape[0]
    W = len(radii)
    if not W:
        res = P.solve_frames(starts, centres, axes, radii, sides, starts, on0, False)
        res["ok"][:] = False
        res["problems"] = {f: "a cable into the sea needs a contact it hangs from (a horn, chute or sheave)"
                           for f in range(F)}
        return res
    parts = (starts, centres, axes, radii, sides, on0, wraps0, scale)
    ar = _Arrive(scene, item, rel, slots, starts, centres, axes, radii, sides, on0, wraps0, scale, gone=gone, held=held)
    prev = _STATE["sea"].get(_paths()._k(scene, item))
    if gone and prev is not None:
        prev = {**prev, "hang": np.asarray(prev["hang"]) - gone}
    hang, groups = _hang_offs(scene, item, rel, slots, parts, ar, prev, first)
    counts = np.asarray(ar.counts, dtype=np.int64)
    hung = {hh: g[2] for hh, g in groups.items()}
    r_min = min_bend(item)
    for hh, (idx, _a, hr) in groups.items():            # what the bight on the seabed must keep to (task 0248)
        hr.update(r_min=np.full(len(idx), r_min))
        hr.update(_paths().let_go_keep(scene, item, hh, idx, first, gone))
        hr["bight"] = C.bight(hr)
    # how many points the hanging part needs (one count for all moments)
    good = np.concatenate([hr["a"][(hr["kind"] == C.NORMAL) | (hr["kind"] == C.LIFTED)] for hr in hung.values()])
    a_min = float(good.min()) if len(good) else 10.0
    step = math.sqrt(8.0 * SAG * max(a_min, 0.05))
    s_max = max(float(hr["suspended"].max(initial=1.0)) for hr in hung.values())
    n_cat = int(np.clip(math.ceil(s_max / step), N_MIN, N_MAX))
    piles = np.concatenate([hr["laid"][hr["kind"] == C.PILED] for hr in hung.values()])
    turns = np.concatenate([4.0 * (hr["bight"]["theta"] + hr["bight"]["f_theta"]) for hr in hung.values()])
    # how far along the cable on the seabed its bights reach – the farthest of all moments, so the points on the
    # seabed spread the same way at every moment and do not slide to and fro along the straight as a bight grows
    reach = max(float(np.max(np.where(b["f_length"] > 0.0, b["length"] + np.maximum(b["f_at"] - b["span"], 0.0)
                                      + b["f_length"], b["length"]), initial=0.0))
                for b in (hr["bight"] for hr in hung.values()))
    # (task 0491: the bights lie after the arc onto the lay line)
    reach += max(float(np.max(hr.get("turn_len", np.zeros(1)), initial=0.0)) for hr in hung.values())
    gap = max(float(getattr(item, "diameter", 0.0) or 0.0) * SPREAD, SPREAD_MIN)
    n_laid = laid_points(float(piles.max()), float(turns.max(initial=0.0))) if len(piles) else N_LAID
    onto = max((float(np.max(hr["turn_len"] * (hr["turn_phi"] > ONTO_TURN), initial=0.0)) for hr in hung.values()
                if "turn_len" in hr), default=0.0)
    if onto > 0.0:          # (task 0532g: that arc needs points too where nothing piles up – drawn with 2, a quadrant let
        #                     go beside the lay line lay 2 cm short and 13 cm beside where its pose showed it)
        n_laid = max(n_laid, laid_points(onto, max(float(np.max(hr["turn_phi"], initial=0.0))
                                                   for hr in hung.values() if "turn_phi" in hr)))
    # (task 0408: the whole free bend – onto the seabed too: down, level, along it)
    n_bend = bend_points(max(float(hr["bend_turn"].max(initial=0.0)) for hr in hung.values()))
    if F == 1:              # a pose shown keeps the points it was drawn with (as many as a built animation had)
        paths = _paths()
        had = paths._layout_of(paths._shapes(scene, item))[1]
        n_cat += max(0, int(had) - (int(ar.i0) + int(counts[-1]) + n_cat + n_laid + n_bend))
    n_pts = int(ar.i0) + int(counts[-1]) + n_bend + n_cat + n_laid
    pts, s_all = np.zeros((F, n_pts, 3)), np.zeros((F, n_pts))
    ok = np.zeros(F, dtype=bool)
    wrap, lifted = np.zeros((F, W)), np.zeros((F, W), dtype=bool)
    released = np.zeros((F, W), dtype=bool)
    bad, held = ar.res["bad"].copy(), ar.res["held"].copy()
    problems = {}
    sea = {}
    for hh, (idx, a, hr) in groups.items():
        res = a.res
        psi, kind, s_h, L = hr["psi"], hr["kind"], hr["suspended"], hr["L"]
        n_arc = int(counts[hh])
        # (the left wheels' points – and their straights' eases, task 0409 – : more on the catenary)
        n_hang = n_pts - int(a.i0) - n_arc - n_bend - n_laid
        jc = np.arange(1, n_hang + 1) / n_hang
        b = hr["bight"]
        # (task 0491: a hang shorter than its points spaced ``gap`` apart lends them to the cable on the seabed after
        # it – before, a sheave let go that came down onto the seabed had 850 of them on its last 2 mm)
        s_x = spread_hang(s_h, L, n_hang, gap)
        lam = np.concatenate([s_x[:, None] * jc,
                              bight_lam(s_x, L, np.maximum(reach - (s_x - s_h), 0.0), n_laid, gap)], axis=1)
        flat = (L - s_h) < 1e-4                 # nothing on the seabed (lifted off, too short)
        if flat.any():
            lam[flat] = L[flat, None] * (np.arange(1, n_hang + n_laid + 1) / (n_hang + n_laid))
        # the arc on the hang-off wheel; a wrap of (almost) nothing: its points go onto the first few cm of the catenary
        jj = np.linspace(0.0, 1.0, n_arc)
        arc = np.stack([C.wheel_point(a.centre, a.axis, a.radius, a.side, a.arrive, psi * t)[0] for t in jj], axis=1)
        s_arc = a.s_arrive[:, None] + a.radius * psi[:, None] * jj
        short = psi * a.radius < SHORT
        # (task 0408: a cable that only just touches its wheel – or not at all – has a free bend too: its arc's points
        # go onto the bend's first few cm, and the bend is drawn on from there)
        sb = short & (hr["bend_turn"] >= 1e-9) & (n_arc > 1)
        lo_b = np.zeros(len(idx))
        if sb.any():
            lo_b[sb] = np.minimum(0.05 / np.maximum(hr["bend_r"][sb], 1e-9), 0.1 * hr["bend_turn"][sb])
            hb = _take_hung(hr, sb, len(idx))
            p_b, s_b = C.bend_points(hb, n_arc - 1, hi=lo_b[sb])
            arc[sb, 1:] = p_b
            s_arc[sb] = a.s_arrive[sb, None] + np.concatenate([np.zeros((int(sb.sum()), 1)), s_b], axis=1)
        short = short & ~sb
        if short.any() and n_arc > 1:
            eps = np.minimum(0.05, 0.1 * np.maximum(L[short], 1e-3))
            lam_s = lam[short]
            lam[short] = eps[:, None] + lam_s * ((L[short] - eps) / np.maximum(L[short], 1e-300))[:, None]
            hs = {k: (v[short] if isinstance(v, np.ndarray) and v.shape[:1] == (len(idx),) else v)
                  for k, v in hr.items()}
            arc[short, 1:] = C.points(hs, eps[:, None] * jj[1:])
            s_arc[short] = a.s_arrive[short, None] + eps[:, None] * jj
        # the free bend from the wheel to the catenary (task 0125); none at a moment: its points go onto the first
        # few cm of the catenary
        bend_len = hr["bend_len"]
        if n_bend:
            b_pts, b_s = C.bend_points(hr, n_bend, lo=lo_b)
            none = hr["bend_turn"] < 1e-9
            if none.any():
                # (a moment that only just touches the wheel has put its arc's points on the catenary's first cm
                # already: these go on after them)
                Ln = L[none]
                lam0 = np.where(short[none], np.minimum(0.05, 0.1 * np.maximum(Ln, 1e-3)), 0.0)
                eps = np.minimum(0.05, 0.1 * np.maximum(Ln - lam0, 1e-3))
                jb = np.arange(1, n_bend + 1) / (n_bend + 1)
                hn = _take_hung(hr, none, len(idx))
                b_pts[none] = C.points(hn, lam0[:, None] + eps[:, None] * jb)
                b_s[none] = lam0[:, None] + eps[:, None] * jb
                ln = lam[none]
                lam[none] = lam0[:, None] + eps[:, None] + (ln - lam0[:, None]) * (
                    (Ln - lam0 - eps) / np.maximum(Ln - lam0, 1e-300))[:, None]
        else:
            b_pts, b_s = np.zeros((len(idx), 0, 3)), np.zeros((len(idx), 0))
        sea_pts = C.points(hr, lam)
        s_T = s_arc[:, -1]
        s_leave = np.where(short | sb, a.s_arrive, s_T)        # (sb: the bend's lengths count from the leave point)
        s_sea = s_leave[:, None] + bend_len[:, None] + lam
        bed = a.bed
        i0 = a.i0
        g_pts = np.concatenate([res["points"][:, :i0], _apply_n(bed, arc), _apply_n(bed, b_pts), _apply_n(bed, sea_pts)],
                               axis=1)
        g_s = np.concatenate([res["s"][:, :i0], s_arc / a.scale, (s_leave[:, None] + b_s) / a.scale, s_sea / a.scale],
                             axis=1)
        if g_pts.shape[1] != n_pts:
            raise RuntimeError("the cable's points do not add up where it hangs from another wheel")   # (a bug)
        pts[idx], s_all[idx] = g_pts, g_s
        ok[idx] = res["ok"] & np.isfinite(g_pts).all(axis=(1, 2)) & np.isfinite(g_s).all(axis=1)
        wrap[np.ix_(idx, np.arange(hh + 1))] = res["wrap"]
        wrap[idx, hh] = psi
        lifted[np.ix_(idx, np.arange(hh + 1))] = res["lifted"]
        lifted[idx, hh] = short
        released[idx, hh + 1:] = True
        bad[idx], held[idx] = res["bad"], res["held"]
        for j, text in res["problems"].items():
            problems[int(idx[j])] = text
        bottom, top = C.tensions(hr["a"], hr["h"], weight(item), air=air_height(scene, item, hr["h"]),
                                 dry=dry_weight(item))
        part = {"kind": kind, "psi": psi, "a": hr["a"], "layback": hr["layback"], "angle": hr["angle"],
                "laid": hr["laid"], "suspended": s_h, "excess": hr["excess"], "steep": hr["steep"],
                "short": hr["short"], "kink": hr["kink"], "tdp": hr["tdp"], "T": hr["T"], "pay": a.pay,
                "bottom": bottom, "top": top, "T_part": _apply(bed, hr["T"]), "tdp_part": _apply(bed, hr["tdp"]),
                "length": L, "h": hr["h"], "straight": straight_laid(hr), "bight_span": hr["bight"]["span"]}
        part.update(_current_part(item, hr, a))
        for key in _SEA_KEYS:
            v = np.asarray(part[key])
            if key not in sea:
                sea[key] = np.zeros((F,) + v.shape[1:], dtype=v.dtype)
            sea[key][idx] = v
    sea["hang"] = hang
    out = dict(ar.res)
    out.update(points=pts, s=s_all, length=s_all[:, -1].copy(), wrap=wrap, lifted=lifted, ok=ok, bad=bad, held=held,
               problems=problems, released=released, sea=sea, sea_notes=_notes(item, sea, ok))
    _STATE["sea"][_paths()._k(scene, item)] = {k: np.array(v) + (gone if k == "hang" else 0) for k, v in sea.items()}
    probe = _paths()._STATE.get("probe") is not None     # (a moment worked out for a let-go: not the pose shown)
    if not probe and (F == 1 or not item.sea_info):     # what the panel shows before anything is solved after a load
        info = {"layback": float(sea["layback"][0]), "angle": math.degrees(float(sea["angle"][0])),
                "bottom": float(sea["bottom"][0]), "top": float(sea["top"][0]), "laid": float(sea["laid"][0]),
                "hanging": float(sea["suspended"][0]), "kind": int(sea["kind"][0]), "a": float(sea["a"][0]),
                "height": float(sea["h"][0]), "depth": depth(scene, item), "weight": weight(item),
                "excess": float(sea["excess"][0]), "hang": int(hang[0]) + gone}
        text = json.dumps({key: round(v, 4) if isinstance(v, float) else v for key, v in info.items()})
        if item.sea_info != text:
            try:
                with flex._quiet(item):
                    item.sea_info = text
            except AttributeError:              # (asked while drawing: not written then)
                pass
    if F > 1:
        _STATE.get("moment", {}).clear()
    return out


def _current_part(item, hr: dict, a) -> dict:
    """The sea numbers of a hang in a current (task 0403): ``cur`` (hung in it), ``lean`` (m) and ``lean_side`` (the flat
    unit it leans to, seabed coordinates), ``td_moved`` (m the touch-down lies nearer the vessel than in still water,
    along the lay line; − = further off) and ``fleet`` (rad: how far the cable's direction where it hangs free leans out
    of its hang-off wheel's plane – the current pulling it off the side of a chute), ``share`` (the share of the current
    it hangs in: 1, less where no cable of its length can touch down in the whole current). Zeros in still water."""
    n = len(hr["kind"])
    cur = np.asarray(hr.get("cur", np.zeros(n, dtype=bool)), dtype=bool)
    out = {"cur": cur, "lean": np.zeros(n), "lean_side": np.zeros((n, 3)), "td_moved": np.zeros(n),
           "fleet": np.zeros(n), "share": np.zeros(n)}
    if not cur.any():
        return out
    ahead = -_flat(item.sea_dir)
    still = np.asarray(hr["tdp_still"], dtype=float)
    moved = ((np.asarray(hr["tdp"]) - still) * ahead).sum(1)
    axis = _unit(np.asarray(a.axis, dtype=float).reshape(-1, 3))
    d = np.asarray(hr["direction"], dtype=float)
    out.update(td_moved=np.where(cur & np.isfinite(moved), moved, 0.0),       # (a plain dict, not an ID property)
               lean=np.where(cur, hr["lean"], 0.0),
               lean_side=np.where(cur[:, None], hr["lean_side"], 0.0),
               share=np.where(cur, np.asarray(hr.get("cur_scale", np.ones(n)), dtype=float), 0.0),
               fleet=np.where(cur, np.arcsin(np.clip(np.abs((d * axis).sum(1)), 0.0, 1.0)), 0.0))
    return out


def current_words(scene, item, got=None, k: int = 0) -> str:
    """One line on the current (task 0403), e.g. "Current 1.2 kn across the lay: the span leans 1.7 m to port"; ""
    without a current. ``got``: the sea numbers (``numbers``' source) and ``k`` the moment shown – none: the words of the
    current alone. Port = to the left looking along the lay line towards the vessel (the way it lays)."""
    cur = current(scene)
    if cur is None:
        return ""
    speed = math.hypot(*cur)
    ahead = -_flat(item.sea_dir)
    c = (cur[0] * ahead[0] + cur[1] * ahead[1]) / speed
    how = "with the lay" if c >= math.sqrt(0.5) else ("against the lay" if c <= -math.sqrt(0.5) else "across the lay")
    head = f"Current {units.show(speed, 'sea_speed')} {how}"      # task 0536f: knots (pick 7)
    if got is None or "cur" not in got or not len(got["cur"]):
        return head
    k = min(max(int(k), 0), len(got["cur"]) - 1)
    if not bool(got["cur"][k]):
        return head
    share = float(got["share"][k]) if "share" in got else 1.0
    if share < 0.99:
        return f"{head}: too strong for this cable to touch down – drawn in {share * 100:.0f} % of it"
    if how == "across the lay":
        lean = float(got["lean"][k])
        if lean < 0.05:
            return f"{head}: the span hardly leans"
        left = np.cross([0.0, 0.0, 1.0], ahead)
        side = "port" if float(np.dot(got["lean_side"][k], left)) >= 0.0 else "starboard"
        return f"{head}: the span leans {ut.m(lean, 1)} to {side}"
    moved = float(got["td_moved"][k])
    if abs(moved) < 0.05:
        return f"{head}: the touch-down hardly moves"
    return f"{head}: the touch-down lies {ut.m(abs(moved), 1)} {'nearer' if moved > 0.0 else 'further from'} the vessel"


def straight_laid(hr: dict) -> np.ndarray:
    """(F,): the metres from the cable's end S that lie straight on the seabed along the lay line (task 0248): all it
    has on the seabed when it touches down, up to its bight when it piles up, none when it lifts off or is short."""
    kind = hr["kind"]
    b = hr.get("bight") or C.bight(hr)
    near = np.where(b["f_length"] > 0.0, b["f_at"] + b["f_span"], b["span"])     # (up to a kept bight, if any)
    arc = np.asarray(hr.get("turn_len", np.zeros(len(kind))))          # (task 0491: the arc onto the line)
    return np.where(kind == C.NORMAL, hr["laid"] - arc,
                    np.where(kind == C.PILED, np.maximum(np.asarray(hr["xi"]) - near, 0.0), 0.0))


def wire_rope(item) -> bool:
    """A wire rope (the steel wire rope look, or a CAD rope set to the kind "Wire rope"): its bend is judged by D/d –
    the drum or sheave diameter over the rope's – not by a cable's MBR (task 0768)."""
    if str(getattr(item, "look", "")) == "ROPE":
        return True
    try:
        from . import kinds
        return kinds.kind_id(item) == "ROPE"
    except Exception:                           # noqa: BLE001 - (an item of another kind)
        return False


def min_bend(item, drum: bool = False) -> float:
    """m: the tightest a cable may bend – its smallest bend (MBR) when it has one, else 10 x its diameter (task 0248:
    the bight a let-go cable lies in on the seabed is never tighter; task 0531: what a cable into the sea is checked
    against; task 0693, 0667 choice 3: a cable on deck too – "Min. bend 0" has one meaning). A wire rope without a
    typed MBR (task 0768): its D/d rule – 20 on a sheave (the same 10 x Ø), 18 on the drum it comes off (``drum``)."""
    mbr = float(getattr(item, "mbr", 0.0) or 0.0)
    if mbr > 0.0:
        return mbr
    d = max(float(getattr(item, "diameter", 0.0) or 0.0), 0.0)
    if wire_rope(item):
        return K.rope_min_radius(d, drum=drum)
    return C.MBR_DIAMETERS * d


def mbr_default(item) -> bool:
    """True when the smallest bend is the default (no MBR typed from the data sheet): 10 x Ø, or a wire rope's D/d."""
    return not float(getattr(item, "mbr", 0.0) or 0.0) > 0.0


DEFAULT_MBR_MARK = "× Ø, from the diameter"   # in every note made against the 10 x Ø default (task 0531)
ROPE_MARK = "D/d rule for a wire rope"         # in every note made against a wire rope's D/d default (task 0768)


def default_mbr_note(text: str) -> bool:
    """True for a bend note made against the default smallest bend (none typed from the data sheet)."""
    return DEFAULT_MBR_MARK in str(text) or ROPE_MARK in str(text)


def without_default_mbr(texts) -> list:
    """The notes / warnings less those made against the default MBR (tests and checks on a test model whose
    cables have no data sheet)."""
    return [t for t in texts if not default_mbr_note(t)]


def mbr_source(item) -> str:
    """'(10 × Ø, from the diameter)', a wire rope's '(D/d rule for a wire rope: 20 on a sheave, 18 on its drum)' or ''
    (task 0531: a default is said as such)."""
    if not mbr_default(item):
        return ""
    if wire_rope(item):
        return f"({rope_rule_words()})"
    return f"({C.MBR_DIAMETERS:.0f} × Ø, from the diameter)"


def rope_rule_words() -> str:
    """'D/d rule for a wire rope: 20 on a sheave, 18 on its drum' (task 0768)."""
    return f"{ROPE_MARK}: {K.ROPE_SHEAVE_RATIO:.0f} on a sheave, {K.ROPE_DRUM_RATIO:.0f} on its drum"


def bends(scene, item, n: dict | None = None) -> dict:
    """The two bend radii of a cable into the sea (task 0531, owner's pick O1), m: ``wheel`` / ``wheel_r`` = the
    tightest chute, sheave or bend it goes round (1° or more; rollers it only runs over left out), else the wheel it
    hangs from; ``tdp_r`` = the catenary's radius where it touches the seabed (its ``a``; None when it lifts its end or
    does not hang); ``mbr`` = what both are checked against (:func:`min_bend`), ``default`` when it is 10 x Ø;
    ``wheel_low`` / ``tdp_low``: below it."""
    paths = _paths()
    if n is None:
        n = numbers(scene, item)
    limit = min_bend(item)
    wheel, wheel_r = None, None
    for c in item.contacts:
        if c.kind == "ROLLER" or float(c.wrap) < math.radians(1.0):
            continue
        r = paths.radius_of(item, c)
        if wheel_r is None or r < wheel_r:
            wheel, wheel_r = c.name, r
    if wheel is None and n.get("hang_off"):
        for c in item.contacts:
            if c.name == n["hang_off"]:
                wheel, wheel_r = c.name, paths.radius_of(item, c)
                break
    tdp_r = None
    if n and n.get("kind", 0) in (C.NORMAL, C.PILED) and n.get("a") is not None \
            and hangs(item, n.get("height", 0.0), n.get("hanging", 0.0)):
        tdp_r = float(n["a"])
    low = (lambda r: r is not None and limit > 0.0 and r < limit - 1e-6)
    return {"mbr": limit, "default": mbr_default(item), "rope": wire_rope(item), "wheel": wheel, "wheel_r": wheel_r, "tdp_r": tdp_r,
            "wheel_low": low(wheel_r), "tdp_low": low(tdp_r)}


def _apply_n(M, p):
    """(F, n, 3): points p (F, n, 3) through the matrices M (F, 4, 4)."""
    return np.einsum("fij,fnj->fni", M[:, :3, :3], p) + M[:, None, :3, 3]


STRETCH_LEAST = 0.01            # m: a cable short by less than this is not worth a warning (task 0866g)


def stretched(n) -> bool:
    """``numbers`` say the cable is too short, by enough to warn (numbers stored without the length: as before)."""
    return n.get("kind") == C.STRETCHED and abs(float(n.get("excess", STRETCH_LEAST))) >= STRETCH_LEAST


def _notes(item, sea, ok, laid_down=None) -> list:
    """[(moment, words)]: what is wrong with the hanging cable, the first moment each happens. ``laid_down`` (F,):
    moments where the wheel it hangs from has been let go – it settles onto the seabed and lies there: more cable than
    the water is deep, a cable that leaves the wheel steeply or not at all is no fault then (task 0125)."""
    wheels = _paths()._wheels(item)
    hangs = np.asarray(sea.get("hang", np.full(len(ok), len(wheels) - 1)))
    out = []
    kind = sea["kind"]

    def first(mask):
        idx = np.flatnonzero(mask & ok)
        return int(idx[0]) if len(idx) else -1

    def name(k):
        h = int(hangs[k]) if len(hangs) > k else -1
        return wheels[h].name if 0 <= h < len(wheels) else ""

    k = first((kind == C.STRETCHED) & (np.abs(np.asarray(sea["excess"])) >= STRETCH_LEAST))
    if k >= 0:
        short = abs(float(sea["excess"][k]))
        out.append((k, f"is {ut.m(short, 3 if short < 0.1 else 2)} too short to reach its end on the seabed: drawn "
                       "straight – set the touch-down again or pay out more"))
    calm = np.zeros(len(ok), dtype=bool) if laid_down is None else np.asarray(laid_down, dtype=bool)
    k = first((kind == C.PILED) & (np.asarray(sea["excess"]) >= 0.005) & ~calm)      # (not "0.00 m", task 0125)
    if k >= 0:
        out.append((k, f"has {ut.m(float(sea['excess'][k]), 2)} more cable than the water is deep: it piles up on "
                       f"the seabed under '{name(k)}'"))
    k = first((kind == C.LIFTED) & ~calm)
    if k >= 0:
        out.append((k, "is so tight that it lifts its end off the seabed"))
    # (a cable that leaves a chute a hair beyond its end goes on in a free bend of the chute's radius: no fault; more
    # than STEEP_NOTE beyond it is worth a word, task 0125)
    steep = np.asarray(sea["steep"], dtype=bool) & ~calm & (np.asarray(sea["kink"]) > STEEP_NOTE)
    if float(item.mbr) > 0.0 and steep.any():   # beyond the end it bends at the wheel's radius: a fault only when
        paths = _paths()                        # that is tighter than the cable may bend
        radius = np.array([paths.radius_of(item, wheels[int(h)]) if 0 <= int(h) < len(wheels) else 0.0
                           for h in (hangs if len(hangs) == len(ok) else np.full(len(ok), len(wheels) - 1))])
        steep &= radius < float(item.mbr) - 1e-6
    k = first(steep)
    if k >= 0:
        out.append((k, f"bends over the end of '{name(k)}' – more bottom tension or a longer chute"))
    k = first(np.asarray(sea["short"], dtype=bool) & ~calm)
    if k >= 0:
        out.append((k, f"hangs too flat to touch '{name(k)}': more cable or less bottom tension"))
    fleet = np.asarray(sea.get("fleet", np.zeros(len(ok))), dtype=float)
    k = first((fleet > FLEET_NOTE) & np.asarray(sea.get("cur", np.zeros(len(ok), dtype=bool)), dtype=bool) & ~calm)
    if k >= 0:                                  # (task 0403: drawn as a free bend off the wheel – a real chute has
        deg = math.degrees(float(fleet[k]))     # side rollers that take it)
        out.append((k, f"is pulled off the side of '{name(k)}' by the current: {ut.deg(deg, 0)}"))
    k = first(_tdp_tight(item, sea) & ~calm)    # task 0531: the touch-down bends tighter than the cable may
    if k >= 0:
        out.append((k, f"bends tighter than its smallest bend at the touch-down: {ut.m(float(sea['a'][k]), 2)}, MBR "
                       f"{ut.m(min_bend(item), 2)} {mbr_source(item)}".rstrip() + " – more bottom tension or a longer "
                       "layback"))
    return out


def _tdp_tight(item, sea) -> np.ndarray:
    """(F,) bool: the catenary's radius at the touch-down (its ``a``) is below the cable's smallest bend (task 0531)."""
    kind = np.asarray(sea["kind"])
    a = np.asarray(sea["a"], dtype=float)
    return ((kind == C.NORMAL) | (kind == C.PILED)) & hangs(item, sea["h"], sea["suspended"]) & (a < min_bend(item) - 1e-6)


# ---------------------------------------------------------------------------
# setting the touch-down
# ---------------------------------------------------------------------------

def lay_direction(scene, item) -> np.ndarray:
    """The flat direction (world = seabed coordinates) the cable goes away from its hang-off in: outward from the
    wheel where its tangent points straight down."""
    paths = _paths()
    wheels, slots, w_slots, _a, _b = paths._inputs_of(item)
    if not wheels:
        return np.array([-1.0, 0.0, 0.0])
    c = wheels[-1]
    memo: dict = {}
    m = paths._world(c.carrier)
    n = _unit(m[:3, :3] @ np.array(c.axis, dtype=float))
    rho = float(c.side) * np.cross(np.array([0.0, 0.0, -1.0]), n)
    rho[2] = 0.0
    if np.linalg.norm(rho) < 1e-6:
        return np.array([-1.0, 0.0, 0.0])
    del memo
    return _unit(rho)


def _first_rel(scene, item, slots, live: bool = False):
    """((1, K, 4, 4), frame): the slots at the animation's first frame – from the places read at Build when they hold
    it, else the pose shown with the timeline on that frame for a moment (the clock and let go follow the frame even
    without keys; task 0138, study 0141). ``live``: always the pose (a Build in progress: the places stored are the
    last Build's)."""
    paths = _paths()
    f0 = int(scene.frame_start)
    stored = paths._stored_places(scene, item, slots) if paths._baked(scene) and not live else None
    if stored is not None and stored[1] <= f0 < stored[1] + len(stored[0]):
        return stored[0][f0 - stored[1]][None], f0
    here, sub = int(scene.frame_current), float(scene.frame_subframe)
    if here == f0 and not sub:
        return paths._rel_now(item, slots)[None], f0
    scene.frame_set(f0)
    try:
        return paths._rel_now(item, slots)[None], f0
    finally:
        scene.frame_set(here, subframe=sub)


def anchor(scene, item, live: bool = False) -> list[str]:
    """Set the touch-down at the animation's first frame (the pose shown when nothing is built): from the layback or
    the bottom tension, ``sea_laid`` on the seabed behind it. Writes ``sea_start``, ``sea_mark`` (and ``sea_dir``
    when ``direction``). ``live``: read the pose, never the places of the last Build."""
    paths = _paths()
    wheels, slots, _w, _a, _b = paths._inputs_of(item)
    if not wheels:
        return ["A cable into the sea needs a contact it hangs from: add the horn, chute or sheave first"]
    sync_bed(scene)
    try:
        bpy.context.view_layer.update()
    except Exception:
        pass
    rel, f0 = _first_rel(scene, item, slots, live=live)
    parts = paths._solve_parts(scene, item, rel, slots, first=f0)
    ar = _Arrive(scene, item, rel, slots, *parts)
    if not ar.res["ok"].all():
        return [f"Cable '{paths.label(item)}': {ar.res['problems'].get(0, 'no path')}"]
    u = np.array(item.sea_dir, dtype=float)
    zb = bottom_z(scene, item)
    an = _anchor_kept(item, ar, u, zb)
    mark = float(ar.s_arrive[0] + an["length0"][0] - ar.pay[0])
    with flex._quiet(item):
        item.sea_start = tuple(float(v) for v in an["start"][0])
        item.sea_mark = mark
    # the cut-away box (Sea surroundings): from the hang-off and the touch-down, the vessel in its CAD place
    cad = np.array(paths._cad(item.part, {}), dtype=float)
    T_w, tdp_w = (cad[:3, :3] @ _apply(ar.bed, an[k])[0] + cad[:3, 3] for k in ("T", "tdp"))
    item[BOX] = [float(v) for v in tuple(T_w) + tuple(tdp_w)]
    out = []
    if float(an["T"][0, 2]) <= zb:
        out.append(f"Cable '{paths.label(item)}': its hang-off is under the seabed – a smaller water depth?")
    return out


ANCHOR_ROUNDS = 30                      # rounds of the typed layback / tension against the hang drawn (task 0693)
ANCHOR_TOL = 1e-6                       # m (layback) or m of a (tension): close enough


def _anchor_kept(item, ar, u, zb) -> dict:
    """``core.catenary.anchor`` for the typed layback (or bottom tension), checked against the hang the cable is drawn
    with (``hang_off``, still water). Task 0693 (0667 cable 0532c #1): where the catenary wants to leave beyond the
    hang-off's end (a chute's end – the tensioners' grips bring the cable in level, so it needs more wrap than the
    chute has), the drawn cable leaves at the end and bends freely into the catenary; the anchor knew nothing of that
    bend and the touch-down came 0.37 m short of a typed 30 m at 40 m of water, for good. The anchor's own catenary
    is moved until the drawn one has the typed number (a fixed point: the bend shifts it by about the same at nearby
    laybacks)."""
    tension = item.sea_mode == "TENSION"
    want = float(item.sea_tension) * 1000.0 / (weight(item) * C.G) if tension else float(item.sea_layback)
    laid = float(item.sea_laid)

    def put(v):
        kw = {"a": v} if tension else {"layback": v}
        return C.anchor(ar.centre, ar.axis, ar.radius, ar.side, ar.arrive, ar.wmax, u, zb, laid=laid, **kw)

    an = put(want)
    v = want
    for _ in range(ANCHOR_ROUNDS):
        try:
            hr = C.hang_off(ar.centre, ar.axis, ar.radius, ar.side, ar.arrive, ar.wmax, an["start"][0], u, zb,
                            an["length0"], turn_r=min_bend(item))
        except Exception:                       # (a hang that cannot be drawn: the plain anchor, as before)
            break
        if int(hr["kind"][0]) != C.NORMAL or not np.isfinite(hr["layback"][0]):
            break
        got = float(hr["a"][0] if tension else hr["layback"][0])
        err = want - got
        if abs(err) < ANCHOR_TOL:
            break
        v = v + err
        if v <= 0.0:
            break
        an = put(v)
    return an


def add_sea_end(scene, item) -> list[str]:
    """The cable's end goes into the sea from its last contact (4 Motion > Cables and paths > Into the sea)."""
    paths = _paths()
    if item.a_kind == "GROUND":
        raise paths.PathError("This cable goes into the ground; under water too: it follows the seabed the machine drives on")
    if not paths._wheels(item):
        raise paths.PathError("Add the horn, chute or sheave the cable hangs from first: a cable into the sea "
                              "hangs from its last contact")
    with flex._quiet(item):
        if item.b_kind != "SEA":
            item.sea_was = item.b_kind
        item.b_kind = "SEA"
        item.sea_dir = tuple(float(v) for v in lay_direction(scene, item))
        item.sea_info = ""
    notes = anchor(scene, item)
    if paths._later_last(item) is not None and paths._set_cad_wraps(scene, item):
        notes = anchor(scene, item)             # (task 0532g: read as a fixed end – a model update – the chute before a
        #                                         quadrant reached later had gone 305° round)
    if paths._alive(scene, item.part):
        from . import build
        item.part[build.BOUNDS_CAD] = True      # the model's size: its CAD shape, not the cable down to the seabed
    paths.changed(scene, item)
    return notes


def remove_sea_end(scene, item) -> None:
    paths = _paths()
    with flex._quiet(item):
        item.b_kind = item.sea_was if item.sea_was in ("FIXED", "WHEEL") else "FIXED"
        item.sea_was = ""
        item.sea_info = ""
    _STATE["sea"].pop(paths._k(scene, item), None)
    from . import build
    if paths._alive(scene, item.part) and build.BOUNDS_CAD in item.part:
        del item.part[build.BOUNDS_CAD]
    sync_bed(scene)
    paths.changed(scene, item)


STALE = ("The vessel's speed changed after Build, and Vessel at work steps keyed the speed at Build: the seabed under "
         "the cable would sail at the old one. The built animation was taken off: press Build again")


def weather_changed(scene) -> None:
    """Weather & time or Vessel at work changed (the vessel speed, on or off, the vessel's mode): the seabed of a cable
    sailing at that speed follows. Task 0192 (the independent tester): with Vessel at work steps the speed was keyed
    at Build and those keys are now old – the built animation comes off ("Build again")."""
    sailing = any(it.b_kind == "SEA" and it.sea_speed == "WEATHER" and it.enabled for it in scene.fresing.cables)
    if sailing and ahead_keys(scene) is not None and scene.get(KEYED_AT) != speed_key(scene):
        from . import animation
        animation.clear_keys(scene)
        scene.fresing.last_message = STALE
    if any(it.b_kind == "SEA" and it.sea_speed == "WEATHER" for it in scene.fresing.cables):
        sync_bed(scene)
        _paths().refresh(scene)
        from . import vessel_motion             # a built animation: worked out again for the new speed (task 0137)
        vessel_motion.follow(scene, force=False)


def water_changed(scene) -> None:
    """The sea's water depth or level changed: cables into the sea whose depth is the sea's are set again on the new
    seabed (their layback or tension kept); the seabed's motion goes to the new waterline."""
    try:
        bpy.context.view_layer.update()         # (a sea just made again has no world place before an update)
    except Exception:
        pass
    ob = bed(scene, create=False)
    was = None if ob is None else float(ob.location.z)
    sync_bed(scene)
    same_line = was is not None and abs(waterline(scene) - was) < 1e-6
    moved = False
    for i, it in enumerate(scene.fresing.cables):
        if it.b_kind == "SEA" and it.enabled:
            # the same water set again (a saved scene, Build's start scene): the touch-down stays (task 0138)
            if same_line and abs(float(it.sea_start[2]) - bottom_z(scene, it)) < 1e-5:
                continue
            changed(scene, scene.fresing.cables[i], live=not same_line)
            moved = True
    paths = _paths()
    if (moved or not same_line) and paths._baked(scene) and not paths._STATE["busy"]:
        # a built animation drew the cables on the old seabed at every frame (task 0160, bug hunt 0147 row 8): they
        # are worked out again for the new water, as after a change of vessel motion
        paths.motion_changed(scene, force=True)


def changed(scene, item, live: bool = False) -> None:
    """A sea-end setting changed: the touch-down is set again (at the animation's first frame, ``anchor``), the seabed
    follows, the cable is drawn again. ``live``: from the pose at that frame, never the places of the last Build (the
    water moved: they hold the old seabed, task 0160)."""
    paths = _paths()
    if paths._STATE["busy"] or paths.index_of(scene, item) < 0 or not is_sea(item):
        return
    sync_bed(scene)
    anchor(scene, item, live=live)
    paths.changed(scene, item)


# ---------------------------------------------------------------------------
# what the panel and the surroundings read
# ---------------------------------------------------------------------------

ONTO_TURN = math.radians(0.5)   # an arc onto the lay line that turns more than this gets points of its own (0532g)
NO_HANG = 5e-3                  # m: a cable hanging less than this (height or length) has no tension to show; clearly
                                # above catenary.BED_GAP (1 mm), the height a bend resting on the seabed keeps (task
                                # 0216, bug hunt 7 row 27: 21.5, 22.6, 17.0 … kN at frames 273–280 of the moving model)


def hangs(item, height, hanging):
    """Does the cable hang (bool, or one per moment) – or does it lie on the seabed, with no pull to show? It lies once
    what is left to hang from is lower than the cable is thick (task 0532g: a quadrant let go and nearly down gave
    6, 19, 172,660 kN – the pull a last few cm of a taut cable would need; below ``NO_HANG`` always)."""
    least = max(NO_HANG, 0.0 if item is None else float(getattr(item, "diameter", 0.0) or 0.0))
    return (np.asarray(hanging, dtype=float) >= NO_HANG) & (np.asarray(height, dtype=float) >= least)


def numbers(scene, item) -> dict:
    """The hanging cable's numbers at the frame shown (from the last solve): layback, angle (deg), tensions (kN),
    laid and hanging lengths, the problem kind. {} before the first solve."""
    paths = _paths()
    got = _STATE["sea"].get(paths._k(scene, item))
    if (got is None or len(got["kind"]) == 1) and paths._baked(scene) and paths._usable(scene, item):
        got = _moment(scene, item)             # (a reopened project: the frame shown, from the places read at Build)
    if got is None:
        try:
            info = json.loads(item.sea_info) if item.sea_info else {}
        except ValueError:
            return {}
        if "hang" in info:
            info.update(_hang_names(scene, item, {"hang": [info["hang"]], "kind": [0]}, 0))
        return info
    k = paths._moment_now(scene, item) if len(got["kind"]) > 1 else 0
    k = min(max(k, 0), len(got["kind"]) - 1)
    out = {"layback": float(got["layback"][k]), "angle": math.degrees(float(got["angle"][k])),
           "bottom": float(got["bottom"][k]), "top": float(got["top"][k]), "laid": float(got["laid"][k]),
           "hanging": float(got["suspended"][k]), "kind": int(got["kind"][k]), "a": float(got["a"][k]),
           "excess": float(got["excess"][k]),
           "height": float(got["h"][k]), "depth": depth(scene, item), "weight": weight(item)}
    out.update(_hang_names(scene, item, got, k))
    out["current"] = current_words(scene, item, got, k)        # (task 0403: "" in still water)
    if not hangs(item, out["height"], out["hanging"]):          # lying on the seabed: no tension to give (task 0187,
        out["top"] = out["bottom"] = None                       # bug hunt 6 row 14: 16,802 kN from a height of 0)
    try:                                        # task 0532d: the pull at each station and the tightest bend (labels)
        from . import lay_stations
        out.update(lay_stations.values(scene, item))
    except Exception as exc:                    # noqa: BLE001 - a number never stops a draw
        print("Fresing Render: the stations' numbers not read:", exc)
    return out                                  # (it is drawn by the panel: it must not write anything)


def _hang_names(scene, item, got, k: int) -> dict:
    """{"hang_off": the wheel it hangs from at moment k, and when it has left a later wheel: "left" (that wheel's
    name), "left_frame" (the first frame it hangs from an earlier one; None in the pose shown)} – task 0082."""
    paths = _paths()
    wheels = paths._wheels(item)
    if not wheels:
        return {}
    hang = np.asarray(got.get("hang", np.full(len(got["kind"]), len(wheels) - 1)))
    h = int(hang[min(k, len(hang) - 1)]) if len(hang) else len(wheels) - 1
    h = min(max(h, 0), len(wheels) - 1)
    out = {"hang_off": wheels[h].name}
    if h < len(wheels) - 1:
        out["left"] = wheels[h + 1].name
        out["left_frame"] = None
        if len(hang) > 1:
            first = paths._layout_of(paths._shapes(scene, item))[2]
            out["left_frame"] = int(first + int(np.argmax(hang < len(wheels) - 1)))
    return out


def _moment(scene, item):
    """The numbers of the frame shown of a built animation, solved for that one moment (kept per frame)."""
    paths = _paths()
    key = (paths._k(scene, item), int(scene.frame_current))
    hit = _STATE.setdefault("moment", {}).get(key)
    if hit is not None:
        return hit
    slots = paths._inputs_of(item)[1]
    stored = paths._stored_places(scene, item, slots)
    if stored is None:
        return None
    rel, first = stored
    k = min(max(int(scene.frame_current) - first, 0), len(rel) - 1)
    keep = _STATE["sea"].get(paths._k(scene, item))
    try:
        res = paths._solve_item(scene, item, rel[k:k + 1], first=first + k)
        hit = _STATE["sea"].get(paths._k(scene, item))
        from . import lay_stations              # task 0532d: the stations of this frame for the panel and labels
        lay_stations.remember_moment(scene, item, res, first + k)
    finally:
        if keep is not None:
            _STATE["sea"][paths._k(scene, item)] = keep
        else:
            _STATE["sea"].pop(paths._k(scene, item), None)
    if len(_STATE["moment"]) > 64:
        _STATE["moment"].clear()
    _STATE["moment"][key] = hit
    return hit


def tdp_world(scene, item, moment=None, cad: bool = False):
    """(hang-off point, touch-down point) in world coordinates, or None: of the frame shown (or ``moment`` of the
    last solve), the vessel where it is now – or in its CAD place (``cad``: what the cut-away box is placed by, so
    it does not move with the vessel's motion)."""
    paths = _paths()
    got = _STATE["sea"].get(paths._k(scene, item))
    if got is None and paths._usable(scene, item) and is_sea(item):         # (a project just opened)
        if paths._baked(scene):
            got, moment = _moment(scene, item), 0
        else:
            paths._rebuild(scene, item)
            got = _STATE["sea"].get(paths._k(scene, item))
    if got is None or not paths._alive(scene, item.part):
        return None
    if moment is None:
        moment = paths._moment_now(scene, item) if len(got["kind"]) > 1 else 0
    k = min(max(int(moment), 0), len(got["kind"]) - 1)
    m = np.array(paths._cad(item.part, {}) if cad else paths._world(item.part), dtype=float)
    return m[:3, :3] @ got["T_part"][k] + m[:3, 3], m[:3, :3] @ got["tdp_part"][k] + m[:3, 3]


def cut_box(scene):
    """The cut-away box the Sea surroundings draw when it is placed by the cable (world): {"origin": (x, y) the
    box's front middle (under the hang-off, 3 m towards the vessel), "dir": (ux, uy) aft, "length", "width"}; None
    without a cable into the sea."""
    for it in sea_cables(scene):
        if not it.enabled or BOX not in it:
            continue
        v = [float(x) for x in it[BOX]]
        T, tdp = np.array(v[:3]), np.array(v[3:6])
        u = np.array(it.sea_dir, dtype=float)
        u[2] = 0.0
        u = u / max(float(np.linalg.norm(u)), 1e-12)
        lay = float(np.dot((tdp - T)[:2], u[:2]))
        front = T[:2] - 3.0 * u[:2]
        length = max(12.0, 3.0 + 1.35 * max(lay, 0.0) + 6.0)
        width = max(14.0, 0.45 * length, 0.9 * depth(scene, it) + 6.0)     # (wide enough to see the seabed)
        return {"origin": (float(front[0]), float(front[1])), "dir": (float(u[0]), float(u[1])),
                "length": float(length), "width": float(width)}
    return None


# ---------------------------------------------------------------------------
# riders: things fitted on the cable (CPS sets, bend restrictors, a pull head)
# ---------------------------------------------------------------------------

def rider_changed(scene, rider) -> None:
    """A rider setting changed: it is placed again."""
    from . import paths_riders
    paths_riders.changed(scene, rider)


# ---------------------------------------------------------------------------
# the test model (tests, test tour, PC check)
# ---------------------------------------------------------------------------

TEST_ANIMATION = "Cable into the sea"
TEST_CABLE = "Sea cable"
TEST_RIDER = "CPS set"


def set_up_test_model(scene, speed: float = 60.0, seconds: float = 8.0) -> dict:
    """The set-up of the sea cable test model (test_sea.step, tools/make_test_sea.py), already imported: the cable
    read from its part CABLE (power cable look) and hung into the sea from its HORN (15 m of water, layback 20 m),
    the CPS SET on it passing the horn at 1 m paid out, and the animation "Cable into the sea": the cable pays out at
    ``speed`` m/min for ``seconds`` s. Not built. Returns the names of what was made."""
    from . import build, paths_riders
    paths = _paths()

    def named(name):
        for ob in scene.objects:
            if ob.get(build.PROP_NAME) == name:
                return ob
        raise paths.PathError(f"The model has no part '{name}'.")

    item = paths.add_cable(scene, TEST_CABLE)
    name = item.name
    notes = paths.read_cad(scene, item, named("CABLE"))
    item = paths.find(scene, name)
    item.pitch = 0.4
    with flex._quiet(item):
        item.sea_depth, item.sea_layback, item.sea_laid = 15.0, 20.0, 40.0
    notes += add_sea_end(scene, item)
    item = paths.find(scene, name)
    r = paths_riders.add(scene, item, [named("CPS SET")], where="MARK", at=1.0, name=TEST_RIDER)
    a = scene.fresing.animations.add()
    a.name, a.tail, a.fps = TEST_ANIMATION, 0.0, "25"
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.easing = "MOTOR", item.joint, 0.0, float(seconds), "LINEAR"
    b.speed_mmin = float(speed)
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    return {"cable": name, "joint": item.joint, "rider": r.name, "animation": TEST_ANIMATION, "notes": notes}


def view_matrix(scene, item, lens: float = 30.0):
    """A camera place (4 x 4 world matrix) that shows the cable hanging into the sea: aft of the touch-down, to
    the side and above the water, looking forward and down at the middle of the catenary (the test tour, the PC
    check and the guide picture use it)."""
    from mathutils import Matrix, Vector
    got = tdp_world(scene, item)
    if got is None:
        return None
    T, tdp = got
    u = np.array(item.sea_dir, dtype=float)
    u[2] = 0.0
    u /= max(float(np.linalg.norm(u)), 1e-12)
    side = np.cross(np.array([0.0, 0.0, 1.0]), u)
    span = float(np.linalg.norm(T - tdp))
    target = 0.5 * (T + tdp)
    target[2] = 0.5 * (T[2] + tdp[2]) * 0.6
    loc = target + u * 0.55 * span + side * 0.85 * span + np.array([0.0, 0.0, 1.0]) * (0.9 * span)
    look = Vector(tuple(target - loc)).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    return Matrix.Translation(Vector(tuple(loc))) @ look
