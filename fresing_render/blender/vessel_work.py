"""Vessel at work (task 0154): what the vessel does – still, ahead, sideways (DP), turning – and what follows from it:
the propellers and the azimuths' steer joints, a wake with the Kelvin wave pattern, a bow wave and hull wash, the
propellers' streams of white water.

The setting lives in ``scene.fresing.vessel_work`` (5 Scene & Render > Vessel at work; the speed ahead is the vessel
speed of Weather & time); a **Vessel at work** step in 6 Animation changes it during a video. ``core/vessel_work.py``
turns it into a command per thruster; that command is written as **channels** – the scene's custom properties
``fr_vw_ahead``, ``fr_vw_t<i>`` (load), ``fr_vw_a<i>`` (jet angle) – which a step keys at Build. The sea's materials
read them with View Layer attributes (``water_nodes``, ``hull_nodes``): no drivers, no Python while playing or
rendering, scripts off is fine.

The thrusters' places, sizes and kinds are read when the sea is built (``layout``); the sea is built again when the
thruster list changes, or when the vessel first sails or pushes at all (``sea_key``).

**The propellers' streams** (task 0838c, ``core/wash.py``): per stream the water's material reads ``wash.POINTS`` parcels from
the channels ``fr_vw_s<stream>_<parcel>`` (x, y in the sea object's coordinates, half width, strength) and draws a chain
through them; the panel writes them at once (``sync``), a film with steps keys them at Build (``key_streams``), from the
channels above – so they are made again by themselves when an ocean type brings another current.

At Build (``bake``) the propellers' joints get keys: the angle is the integral of each propeller's turning rate, one key
per frame while the rate changes and none in between where it is even; an azimuth's steer joint follows its command.
A joint another step moves already is left to that step (a warning says so).

**In a current** (task 0403): an ocean type's current (``current_uv``, the vessel frame) goes into the layout as
``cur`` (and ``trail`` when a still vessel shows a trail: the current is at least "Trail from current",
``trail_from``) – constants of the sea's build. The wake (``blender/wake.py``, task 0838b) lies along her way through the
water, the propellers' streams are carried downstream.

**The wake** – white, turquoise, the calm lane, her waves – is ``blender/wake.py``: at one speed live from the speed
channel, in a film whose speed changes from a map made at Build (``bake`` here calls it).
"""

from __future__ import annotations

import json
import math

import bpy
import numpy as np

from ..core import units_text as ut
from ..core import thin_keys
from ..core import vessel_work as core
from ..core import wash

STEP_TAG = "fr_vw_step"                 # on the scene: a Vessel at work step was built
LAYOUT_KEY = "fr_vw_layout"             # on the sea object: the layout the water material was built with
BUILT_KEY = "fr_vw_built"               # on the scene: what of the panel the last Build's keys were made from (0375)
STALE = ("Vessel at work changed after Build: the built animation still showed the vessel as before (its propellers, "
         "wake and jets were keyed at Build). It was taken off: press Build again")
WORDS = ("propel", "screw", "schroef", "schraube", "helice", "hélice")


def settings(scene):
    return scene.fresing.vessel_work


def rows(scene) -> list:
    """The thruster rows the effects use (at most ``core.MAX_THRUSTERS``, with a joint)."""
    return [r for r in settings(scene).thrusters if r.joint][:core.MAX_THRUSTERS]


def _speed(scene) -> float:
    w = getattr(scene.fresing, "weather", None)
    return float(w.vessel_speed) if w is not None else 0.0


def setting(scene) -> core.Setting:
    """The panel's setting (the speed ahead: Weather & time's vessel speed)."""
    v = settings(scene)
    return core.Setting(mode=v.mode, speed=_speed(scene), side=v.side, thrust=float(v.thrust))


def block_setting(b) -> core.Setting:
    return core.Setting(mode=b.vw_mode, speed=float(b.vw_speed), side=b.vw_side, thrust=float(b.vw_thrust))


def speed_now(scene) -> float:
    """Knots ahead the panel sets (0 unless Ahead)."""
    st = setting(scene)
    return st.speed if core.effective_mode(st) == "AHEAD" else 0.0


# ---------------------------------------------------------------------------
# the vessel frame and the thrusters' places
# ---------------------------------------------------------------------------

def _bow_sign(scene) -> float:
    from . import surroundings
    return 1.0 if abs(surroundings.bow_az(scene)) < 90.0 else -1.0


def _joint(scene, name):
    return scene.fresing.joints.get(name) if name else None


def _root_xy(scene):
    from . import surroundings
    root = surroundings.root_object()
    if root is None:
        return np.zeros(2)
    return np.array(root.location)[:2]


def _across(scene, j, p, d) -> float:
    """The diameter (m) of what joint ``j`` turns: twice the farthest its parts reach from the axis (0 = no parts)."""
    from . import joints
    p, d = np.array(p, float), np.array(d, float)
    far = 0.0
    for ob in joints.members(j):
        for o in [ob] + ([] if ob.type == "MESH" else list(ob.children_recursive)):
            if o.type != "MESH" or o.data is None or not len(o.data.vertices):
                continue
            co = np.empty(len(o.data.vertices) * 3, np.float32)
            o.data.vertices.foreach_get("co", co)
            m = np.array(o.matrix_world)
            q = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3] - p
            q -= np.outer(q @ d, d)
            far = max(far, float(np.sqrt((q * q).sum(axis=1).max())))
    return 2.0 * far


def _driven(scene) -> bool:
    """A Drive step moves a vessel (task 0843b, ``drive_sea``)."""
    from . import drive_sea
    return drive_sea.carrier(scene)[0] is not None


def _both_ways(scene, ths) -> list:
    """The tunnels (their numbers) that push to port and to starboard somewhere: in the panel or a step of an animation.
    Each has two streams, one per opening."""
    way: dict = {}
    for st in [setting(scene)] + [block_setting(b) for b in _steps(scene)]:
        c = core.command(st, ths)
        for i, t in enumerate(ths):
            if t.kind == "TUNNEL" and c.loads[i] > 0.0:
                way.setdefault(i, set()).add(math.sin(c.jets[i]) > 0.0)
    if _driven(scene):                                          # task 0843b: whoever drives her pushes both ways
        way.update((i, {True, False}) for i, t in enumerate(ths) if t.kind == "TUNNEL")
    return sorted(i for i, w in way.items() if len(w) == 2)


def layout(scene, outline=None, bow_sign: float | None = None, level: float | None = None) -> dict:
    """The vessel frame and the thrusters, in the surroundings' frame (the sea object's x, y): ``mid`` the hull's
    middle, ``sign`` +1 when the bow points to +x, ``hl`` / ``hb`` half its length / beam at the waterline, and per
    thruster [kind, u, v, diameter, depth] (u to the bow, v to port, m from the middle; 0 = not known). ``outline``: the
    waterline, ``level``: the water's height (the sea's build); without them the model's box and no depth. ``both``: the
    tunnels that push both ways (``_both_ways``)."""
    from . import joints, surroundings
    sign = _bow_sign(scene) if bow_sign is None else float(bow_sign)
    if outline is not None and len(outline) >= 3:
        mn, mx = outline.min(axis=0), outline.max(axis=0)
    else:
        root = surroundings.root_object()
        if root is None or root.get("fr_min") is None:
            mn, mx = np.zeros(2), np.ones(2)
        else:
            mn = np.array(root["fr_min"])[:2] - np.array(root.location)[:2]
            mx = np.array(root["fr_max"])[:2] - np.array(root.location)[:2]
    mid = (np.asarray(mn, float) + np.asarray(mx, float)) / 2
    half = np.maximum((np.asarray(mx, float) - np.asarray(mn, float)) / 2, 0.5)
    origin = _root_xy(scene)
    from . import drive_sea
    hers = drive_sea.frame(scene)                 # task 0843b: a vessel that is driven lies where and how she was put
    psi = 0.0 if sign > 0 else math.pi
    if hers is not None:
        mid, psi, half = np.array(hers[:2], float) - origin, hers[2], np.array(hers[3:], float)
        sign = 1.0 if math.cos(psi) >= 0.0 else -1.0
    ca, sa = math.cos(psi), math.sin(psi)
    th = []
    for r in rows(scene):
        j = _joint(scene, r.joint)
        if j is None or j.frame is None:
            continue
        p, d = joints.axis_world(j)
        x, y = float(p[0] - origin[0] - mid[0]), float(p[1] - origin[1] - mid[1])
        dia = min(_across(scene, j, p, d), 0.7 * float(half[1]))          # (a joint that turns more than a propeller)
        root = surroundings.root_object()
        deep = 0.0 if level is None or root is None else max(float(root.location.z) + level - float(p[2]), 0.0)
        th.append([r.kind, round(ca * x + sa * y, 3) + 0.0, round(ca * y - sa * x, 3) + 0.0, round(dia, 2), round(deep, 2)])
    if not th and hers is not None:
        th = drive_sea.own_thrusters(scene)
    out = {"mid": [round(float(mid[0]), 3), round(float(mid[1]), 3)], "sign": sign,
           "hl": round(float(half[0]), 3), "hb": round(float(half[1]), 3), "thrusters": th}
    both = _both_ways(scene, [core.Thruster(*t) for t in th])
    if both:
        out["both"] = both
    out.update(_current_layout(scene, sign))      # task 0403: the current (none: the layout as before)
    return out


def current_uv(scene, bow_sign: float | None = None) -> tuple[float, float]:
    """The sea's current in the vessel frame (m/s: u to the bow, v to port) – an ocean type's (``sea_spec``, already
    turned to the bow); (0, 0) for Custom (Calm / Rough / From the wind) or no current."""
    from . import surroundings
    from ..core import sea as sea_core
    try:
        spec = surroundings.sea_spec(scene.fresing)
    except Exception:
        spec = None
    if spec is None or not float(spec.current[0]):
        return 0.0, 0.0
    cx, cy = sea_core.current_vector(spec)
    sign = _bow_sign(scene) if bow_sign is None else float(bow_sign)
    return sign * cx + 0.0, sign * cy + 0.0


def trail_from(scene) -> float:
    """Vessel at work's "Trail from current" (m/s): a still vessel shows a trail from this current on."""
    try:
        return float(getattr(settings(scene), "trail_from", core.TRAIL_FROM))
    except Exception:
        return core.TRAIL_FROM


def _current_layout(scene, sign: float) -> dict:
    """``cur`` (rounded to mm/s) and ``trail`` for the layout; {} with no current."""
    cu, cv = current_uv(scene, sign)
    cu, cv = round(cu, 3) + 0.0, round(cv, 3) + 0.0
    if cu == 0.0 and cv == 0.0:
        return {}
    out = {"cur": [cu, cv]}
    if math.hypot(cu, cv) >= trail_from(scene):
        out["trail"] = 1
    return out


def thrusters(scene, lay: dict | None = None) -> list[core.Thruster]:
    lay = lay or stored_layout(scene) or layout(scene)
    return [core.Thruster(*t) for t in lay["thrusters"]]


def stored_layout(scene) -> dict | None:
    from . import tagged                                     # task 0555: the stamped few, no walk over every object
    for ob in tagged.objects("sea_layout"):
        if ob.get("fr_env") == "sea" and ob.get(LAYOUT_KEY):
            try:
                return json.loads(ob[LAYOUT_KEY])
            except ValueError:
                return None
    return None


def _steps(scene):
    for a in scene.fresing.animations:
        for b in a.blocks:
            if b.kind == "VESSEL" and b.enabled:
                yield b


def may_sail(scene) -> bool:
    """The vessel sails ahead somewhere: in the panel or in a step of any animation."""
    if speed_now(scene) > 0.0 or _driven(scene):
        return True
    return any(core.effective_mode(block_setting(b)) == "AHEAD" for b in _steps(scene))


def may_push(scene) -> bool:
    """A thruster runs somewhere (ahead, sideways or turning)."""
    if core.effective_mode(setting(scene)) != "STILL" or _driven(scene):
        return True
    return any(core.effective_mode(block_setting(b)) != "STILL" for b in _steps(scene))


def sea_key(scene) -> dict:
    """What of this the sea's build depends on (part of the surroundings' settings key)."""
    out = {}
    if may_sail(scene):
        out["ahead"] = 1
    rs = rows(scene)
    if rs and may_push(scene):
        out["thr"] = [[r.kind, r.joint] for r in rs]
        out["ws"] = wash.VERSION                     # task 0838c: the streams' nodes
        both = _both_ways(scene, [core.Thruster(r.kind) for r in rs])      # (tunnels: their places do not matter)
        if both:
            out["both"] = both
    from . import drive_sea
    hers = drive_sea.sea_key(scene)                  # task 0843b
    if hers is not None:
        out.update(drive=hers, ws=wash.VERSION)
        out.setdefault("thr", [["OWN", hers["as"]]])
    cur = _current_layout(scene, _bow_sign(scene))   # task 0403: the current turns the wake (a still vessel's trail)
    if out or cur.get("trail"):
        out.update(cur)
    return out


# ---------------------------------------------------------------------------
# channels
# ---------------------------------------------------------------------------

def _scene_curves(scene) -> list:
    from . import weather
    return weather._scene_curves(scene)


def keyed(scene) -> set:
    out = set()
    for fc in _scene_curves(scene):
        p = fc.data_path
        if p.startswith('["' + core.PREFIX) and p.endswith('"]'):
            out.add(p[2 + len(core.PREFIX):-2])
    return out


def write_channels(scene, ch: dict) -> None:
    """The channels as the scene's custom properties (the keyed ones are left to their keys)."""
    skip = keyed(scene)
    for name, v in ch.items():
        if name in skip:
            continue
        key = core.prop(name)
        if scene.get(key) != float(v):
            scene[key] = float(v)
            try:                     # wide limits: Blender clamps keyed values to a property's min/max
                scene.id_properties_ui(key).update(min=-1.0e6, max=1.0e6)
            except (TypeError, KeyError):
                pass


def command_now(scene, lay: dict | None = None) -> core.Command:
    return core.command(setting(scene), thrusters(scene, lay))


def sync(scene) -> None:
    """The channels follow the panel (the sea's build and every surroundings update call it; cheap)."""
    write_channels(scene, core.channels(command_now(scene)))
    sync_streams(scene)
    from . import wake
    wake.sync(scene)


# ---- the propellers' streams (task 0838c)

FILM = "fr_wash_film"                   # on the scene: a film whose streams are keyed: its end, fps, what they stand on (JSON)
FLOW = ("wx", "wy", "rx", "ry")         # channels: a place + (wx, wy) + (rx, ry) x seconds = that place in the water
TOL = (0.02, 0.02, 0.02, 0.002)         # m, m, m, strength: a film's keys are thinned to this


def stream_name(n: int, k: int) -> str:
    return f"s{n}_{k}"


def _frame_of(lay: dict) -> dict:
    """How ``core.wash`` is told where the vessel lies: her middle, her heading, the current in the sea's x and y."""
    sign, cur = float(lay["sign"]), lay.get("cur") or (0.0, 0.0)
    return {"mid": tuple(lay["mid"]), "heading": 0.0 if sign > 0 else math.pi,
            "current": (sign * float(cur[0]), sign * float(cur[1]))}


def streams(lay: dict) -> list:
    return wash.streams([core.Thruster(*t) for t in lay.get("thrusters", [])[:core.MAX_THRUSTERS]],
                        2.0 * float(lay.get("hb", 1.0)), lay.get("both") or ())


def _write_stream(scene, name: str, vals) -> None:
    key, vals = core.prop(name), [float(v) for v in vals]
    was = scene.get(key)
    if was is None or list(was) != vals:
        scene[key] = vals
        try:
            scene.id_properties_ui(key).update(min=-1.0e7, max=1.0e7)
        except (TypeError, KeyError):
            pass


def film(scene) -> dict | None:
    try:
        return json.loads(scene[FILM]) if scene.get(FILM) else None
    except (TypeError, ValueError):
        return None


def _streams_seen(lay: dict, commands):
    """How much of her propellers' streams is drawn: a planing boat's are the band behind her (task 0838d)."""
    from ..core import wake as W
    hull = W.Hull(length=2.0 * float(lay.get("hl", 1.0)), hb=float(lay.get("hb", 1.0)))
    return 1.0 - W.narrow(np.array([max(c.ahead, 0.0) for c in commands], float) * core.KNOT, hull)


def sync_streams(scene) -> None:
    """The streams as the panel sets them; in a built film whose steps key them: made again when what they stand on
    changed (the current of another ocean type)."""
    lay = stored_layout(scene)
    if lay is None:
        return
    f = film(scene)
    if f is not None:
        if f.get("on") != layout_json(lay):
            key_streams(scene, int(f["end"]), float(f["fps"]))
        return
    c = core.command(setting(scene), [core.Thruster(*t) for t in lay["thrusters"]])
    at = _frame_of(lay)
    m = wash.steady(c, **at)
    m.seen = _streams_seen(lay, [c, c])
    for n, st in enumerate(streams(lay)):
        for k, vals in enumerate(wash.points(m, st, [1.0])[0]):
            _write_stream(scene, stream_name(n, k), np.round(vals, 5))
    write_channels(scene, dict(zip(FLOW, (0.0, 0.0) + wash.flow(c, at["heading"], at["current"]))))


def _commands(scene, frames) -> list:
    """What the built film's channels say at ``frames``: a command per frame."""
    curves = {fc.data_path: fc for fc in _scene_curves(scene)}
    vals = {}
    for name in core.CHANNEL_NAMES:
        fc = curves.get(f'["{core.prop(name)}"]')
        now = float(scene.get(core.prop(name), 0.0))
        vals[name] = [fc.evaluate(float(f)) for f in frames] if fc is not None else [now] * len(frames)
    n = range(core.MAX_THRUSTERS)
    return [core.Command(max(vals["ahead"][i], 0.0), [vals[f"t{k}"][i] for k in n], [vals[f"a{k}"][i] for k in n])
            for i in range(len(frames))]


def key_streams(scene, end: int, fps: float) -> bool:
    """The film's streams, keyed from its channels (a vessel that sails through the scene, ``wake.TRACKS``, takes them
    along). False: nothing changes in the film, the panel's streams hold. A sea that has no streams yet (Build under a
    vessel that lies still in the panel): they are keyed when it is built (``sync_streams``, before a render at the
    latest)."""
    from . import animation, wake
    if FILM in scene:
        del scene[FILM]
    frames = np.arange(1, max(int(end), 1) + 1)
    seconds = frames / float(fps)
    commands, tr = _commands(scene, frames), wake.sailed(scene, frames, seconds)
    if tr is None and all(c == commands[0] for c in commands):
        return False
    lay = stored_layout(scene)
    scene[STEP_TAG] = True
    scene[FILM] = json.dumps({"end": int(end), "fps": float(fps), "on": layout_json(lay) if lay else ""})
    if lay is None or not lay.get("thrusters"):
        return True
    at = _frame_of(lay)                             # (the track lies in the water, the streams start over the ground)
    pose = None if tr is None else (np.interp(seconds, tr.t, tr.x - tr.ox), np.interp(seconds, tr.t, tr.y - tr.oy),
                                    np.interp(seconds, tr.t, np.unwrap(tr.psi)))
    m = wash.moves(seconds, commands, pose=pose, **at)
    m.seen = _streams_seen(lay, commands)
    cb = animation._channelbag(scene, "SCENE")

    def key(name, index, vals, tol):
        rows = thin_keys.thin(frames, vals, tol)
        keys = [(int(frames[i]), float(vals[i]), "LINEAR", "AUTO") for i in rows]
        animation._write(cb, f'["{core.prop(name)}"]', index, keys)
    for n, st in enumerate(streams(lay)):
        pts = wash.points(m, st, seconds)
        for k in range(wash.POINTS):
            _write_stream(scene, stream_name(n, k), pts[0, k])
            for i, tol in enumerate(TOL):
                if float(np.ptp(pts[:, k, i])) > 1e-6:
                    key(stream_name(n, k), i, pts[:, k, i], tol)
    write_channels(scene, {"wx": float(m.sx[0]), "wy": float(m.sy[0]), "rx": 0.0, "ry": 0.0})
    for name, vals in (("wx", m.sx), ("wy", m.sy)):
        if float(np.ptp(vals)) > 1e-6:
            key(name, 0, vals, 1e-3)
    return True


def _axis_sign(j) -> float:
    from . import joints
    _p, d = joints.axis_world(j)
    return -1.0 if d[2] < 0.0 else 1.0


def pose(scene) -> int:
    """The azimuths' steer joints turned to the panel's command (the propellers' turn is only seen in a video).
    Returns how many joints moved."""
    from . import joints, loops
    c = command_now(scene)
    moved = 0
    for r, kind, jet in zip(rows(scene), [t.kind for t in thrusters(scene)], c.jets):
        if r.kind != "AZIMUTH" or kind != "AZIMUTH":
            continue
        j = _joint(scene, r.steer)
        if j is None or j.follows or loops.is_worked(j):
            continue
        v = core.steer(jet) * _axis_sign(j)
        if abs(joints.get_value(j) - v) > 1e-6:
            joints.set_value(j, v)
            moved += 1
    return moved


def build_key(scene) -> str:
    """What of the panel a Build's keys depend on (task 0375): the setting (only "still" when the vessel lies still)
    and, when anything turns or a step changes it, the thrusters' rows. Two keys that differ = the keys are old."""
    st = setting(scene)
    mode = core.effective_mode(st)
    steps = any(True for _b in _steps(scene))
    out: list = [mode] if mode == "STILL" else [mode, round(float(st.speed), 4), st.side, round(float(st.thrust), 4)]
    if mode != "STILL" or steps:
        out.append([[r.joint, r.kind, r.steer, round(float(r.rpm), 4), bool(r.reverse)] for r in rows(scene)])
    return json.dumps(out)


def stale(scene) -> bool:
    """The animation is built and its Vessel at work keys were made from another setting of the panel (task 0375)."""
    was = scene.get(BUILT_KEY)
    return bool(scene.fresing.anim_baked) and was is not None and was != build_key(scene)


def changed(scene, layout: bool = False) -> None:
    """A setting of the panel changed: channels, steer joints, and the sea when what it needs changed. After Build
    (task 0375, 0192's open point): keys made from another setting would show the old vessel – the built animation
    comes off ("Build again"), as for any other change of what Build keyed."""
    if stale(scene):
        from . import animation
        animation.clear_keys(scene)                 # (its after_clear syncs the channels and poses the steer joints)
        scene.fresing.last_message = STALE
    sync(scene)
    if pose(scene):
        try:
            bpy.context.view_layer.update()
        except Exception:
            pass
    from . import surroundings
    s = scene.fresing
    if s.live_update and surroundings.wanted(s):
        surroundings.ensure(scene, s)


# ---------------------------------------------------------------------------
# finding the thrusters
# ---------------------------------------------------------------------------

def _is_propeller(name: str) -> bool:
    n = name.lower()
    return any(w in n for w in WORDS)


def carrier(scene, j):
    """The joint that carries ``j``: the one it rides on in a stack, or the one that moves a part ``j`` sits on."""
    from . import joints
    below = joints.rides_on(scene, j)
    if below is not None:
        return below
    movers = {}
    for o in scene.fresing.joints:
        if o != j:
            for ob in joints.members(o):
                movers.setdefault(ob.name, o)
    ob = j.frame.parent if j.frame is not None else None
    while ob is not None:
        if ob.name in movers:
            return movers[ob.name]
        ob = ob.parent
    return None


def classify(scene, j) -> tuple[str, str]:
    """(kind, steer joint name) of a propeller's joint: riding on a joint that turns about an upright axis = an
    azimuth (that joint steers it); its axis across the vessel = a tunnel; else a shaft."""
    from . import joints
    below = carrier(scene, j)
    if below is not None and below.kind == "ROTATE":
        _p, d = joints.axis_world(below)
        if abs(d[2]) > 0.9:
            return "AZIMUTH", below.name
    _p, d = joints.axis_world(j)
    across = abs(d[1]) if abs(_bow_sign(scene)) > 0 else 0.0     # (the bow is along x: across = y)
    if across > 0.8:
        return "TUNNEL", ""
    return "SHAFT", ""


def find(scene) -> int:
    """Fill the thruster list from the joints whose names say propeller (screw, schroef, Schraube …): kind and steer
    joint read from the joints. Rows already there are kept. Returns how many were added."""
    v = settings(scene)
    have = {r.joint for r in v.thrusters}
    added = 0
    for j in scene.fresing.joints:
        if j.kind != "ROTATE" or j.name in have or not _is_propeller(j.name):
            continue
        if len(v.thrusters) >= core.MAX_THRUSTERS:
            break
        add(scene, j)
        added += 1
    return added


def label_of(name: str) -> str:
    """A short name for a thruster from its joint's name: the part of the path that says thruster or propeller."""
    parts = [p.strip() for p in name.split(":") if p.strip()]
    for p in parts:
        low = p.lower()
        if "thruster" in low or ("propeller" in low and low != "propeller turn"):
            return p
    return parts[-2] if len(parts) > 1 else name


def add(scene, j):
    from . import joints
    v = settings(scene)
    kind, steer = classify(scene, j)
    r = v.thrusters.add()
    r["joint"] = j.name                     # (set without the update: one rebuild after the whole list)
    r["kind"] = core.KINDS.index(kind)
    r["steer"] = steer
    r.name = label_of(j.name)
    if not joints.is_motor(j):
        j.is_motor = True                   # a propeller turns without end
    v.thrusters_index = len(v.thrusters) - 1
    return r


# ---------------------------------------------------------------------------
# animation steps
# ---------------------------------------------------------------------------

def step_label(b) -> str:
    return "Vessel: " + core.words(block_setting(b)).lower()


def step_init(scene, anim, b) -> None:
    """A new step starts from the panel: Still becomes Ahead, anything else Still (a change worth a step)."""
    st = setting(scene)
    if core.effective_mode(st) == "STILL":
        b.vw_mode, b.vw_speed = "AHEAD", st.speed if st.speed > 0 else 8.0
    else:
        b.vw_mode = "STILL"
    b.vw_side, b.vw_thrust = st.side, st.thrust


def state_before(scene, anim, b) -> core.Setting:
    """What the vessel does right before step ``b``: the panel's setting, or the last step that ended before it."""
    st = setting(scene)
    for o in sorted((x for x in anim.blocks if x.enabled and x.kind == "VESSEL"), key=lambda x: x.start):
        if o == b or o.start >= b.start:
            break
        st = block_setting(o)
    return st


def busy_joints(scene) -> set:
    """Joints the vessel's setting moves (propellers, steer joints)."""
    out = set()
    for r in rows(scene):
        out.add(r.joint)
        if r.kind == "AZIMUTH" and r.steer:
            out.add(r.steer)
    return out


def bake(scene, anim, blocks, frame_of, jkeys: dict, jstate: dict, f_end: int, fps: float) -> list[str]:
    """``_bake``, then the propellers' streams and the wake of the film as it was keyed (tasks 0838c, 0838b). Returns
    warnings."""
    from . import wake
    warnings = _bake(scene, anim, blocks, frame_of, jkeys, jstate, f_end, fps)
    key_streams(scene, f_end, fps)
    return warnings + wake.bake(scene, f_end, fps)


def _bake(scene, anim, blocks, frame_of, jkeys: dict, jstate: dict, f_end: int, fps: float) -> list[str]:
    """Keys of what the vessel does over the animation: the channels (while a step changes them) and the propellers' and
    steer joints' values (the whole animation, whenever a propeller turns at all). Returns warnings."""
    from . import animation
    warnings: list[str] = []
    scene[BUILT_KEY] = build_key(scene)     # (task 0375: a later change of the panel takes these keys off)
    rs = rows(scene)
    lay = stored_layout(scene) or layout(scene)
    ths = thrusters(scene, lay)
    kinds = [t.kind for t in ths]
    if len(ths) != len(rs):              # (a row whose joint is gone: the layout as it is now, paired row by row)
        lay = layout(scene)
        ths = thrusters(scene, lay)
        kinds = [t.kind for t in ths]
        rs = [r for r in rs if _joint(scene, r.joint) is not None and _joint(scene, r.joint).frame is not None]
    base = setting(scene)
    steps = []
    for b in sorted(blocks, key=lambda x: x.start):
        f0, f1 = frame_of(b.start), frame_of(b.start + b.duration)
        steps.append((b, f0, f1, animation.ease_of(b, (f1 - f0) / fps)))
    from . import drive_sea
    driven = drive_sea.commands(scene, f_end, fps, lay)      # task 0843b: a vessel that is driven: her engine decides
    if driven is None and not steps and core.effective_mode(base) == "STILL":
        return warnings
    c_base = core.command(base, ths)

    def at(f):
        c = c_base
        for b, f0, f1, go in steps:
            if f1 <= f0:                     # a step of no length: the new setting from its own frame on
                if f >= f0:
                    c = core.command(block_setting(b), ths)
                continue
            if f <= f0:
                continue
            c = core.mix(c, core.command(block_setting(b), ths), go((f - f0) / (f1 - f0)), kinds)
        return c

    frames = list(range(1, max(f_end, 1) + 1))
    cmds = [at(f) for f in frames] if driven is None else driven
    # ---- channels: keyed while they change
    if steps or driven is not None:
        ch_rows = {n: [core.channels(c)[n] for c in cmds] for n in core.CHANNEL_NAMES}
        write_channels(scene, core.channels(c_base if driven is None else cmds[0]))
        cb = None
        for n, vals in ch_rows.items():
            if max(vals) - min(vals) < 1e-9:
                continue
            if n[0] == "a" and n[1:].isdigit():
                vals = list(np.unwrap(vals))     # (a jet's angle that goes round keys the short way; not "ahead")
            cb = cb or animation._channelbag(scene, "SCENE")
            keys = [(frames[i], vals[i], "LINEAR", "AUTO") for i in core.thin(vals)]
            keys[-1] = (keys[-1][0], keys[-1][1], "CONSTANT", "AUTO")
            animation._write(cb, f'["{core.prop(n)}"]', 0, keys)
        scene[STEP_TAG] = True
    # ---- joints
    if not rs:
        if driven is None and any(core.effective_mode(block_setting(b)) != "STILL" for b, _f0, _f1, _ease in steps):  # (lying still turns none)
            warnings.append("Vessel at work: no thrusters in 5 Scene & Render > Vessel at work, so no propeller turns "
                            "(Find thrusters)")
        return warnings
    dt = 1.0 / float(fps)
    for i, (r, t) in enumerate(zip(rs, ths)):
        j = _joint(scene, r.joint)
        rates = [core.rate(t.kind, c.loads[i], c.jets[i], r.rpm, r.reverse) for c in cmds]
        if j is not None and not j.follows and max(abs(x) for x in rates) > 0.0:
            if j.name in jkeys:
                warnings.append(f"Vessel at work: '{j.name}' is moved by another step, so the vessel's setting "
                                "leaves it alone")
            else:
                vals = core.turns(rates, dt, jstate.get(j.name, 0.0))
                keys = [(frames[k], float(vals[k]), "LINEAR", "AUTO") for k in core.thin(vals)]
                keys[-1] = (keys[-1][0], keys[-1][1], "CONSTANT", "AUTO")
                jkeys[j.name] = keys
        if t.kind != "AZIMUTH" or not r.steer:
            continue
        sj = _joint(scene, r.steer)
        if sj is None or sj.follows:
            continue
        sign = _axis_sign(sj)
        vals = np.unwrap([core.steer(c.jets[i]) for c in cmds]) * sign
        if max(vals) - min(vals) < 1e-9 and abs(vals[0] - jstate.get(sj.name, 0.0)) < 1e-9:
            continue
        if sj.name in jkeys:
            warnings.append(f"Vessel at work: '{sj.name}' is moved by another step, so the vessel's setting "
                            "leaves it alone")
            continue
        keys = [(frames[k], float(vals[k]), "LINEAR", "AUTO") for k in core.thin(vals)]
        keys[-1] = (keys[-1][0], keys[-1][1], "CONSTANT", "AUTO")
        jkeys[sj.name] = keys
    return warnings


def after_clear(scene) -> None:
    """'Clear keys': the channels and the steer joints go back to the panel's setting."""
    from . import wake
    wake.after_clear(scene)                      # (before ``sync`` below shows the live wake again)
    for key in (BUILT_KEY, FILM):
        if key in scene:
            del scene[key]
    if scene.get(STEP_TAG):
        del scene[STEP_TAG]
        from . import animation
        ad = scene.animation_data
        act = ad.action if ad is not None else None
        if act is not None and act.get(animation.TAG):
            animation._drop_action(scene)    # (as the weather's: a scene action of the user's own comes back)
            if act.users == 0:
                bpy.data.actions.remove(act)
        if scene.get(animation.TAG):
            del scene[animation.TAG]
    sync(scene)
    pose(scene)


# ---------------------------------------------------------------------------
# the header, words
# ---------------------------------------------------------------------------

def header(scene) -> str:
    """The panel header's state, short: "Ahead 8 kn", "Sideways 60%", "Turning 60%", "Still"."""
    st = setting(scene)
    mode = core.effective_mode(st)
    if mode in ("DP", "TURN"):
        return f"{'Sideways' if mode == 'DP' else 'Turning'} {st.thrust * 100:.0f}%"
    return core.words(st)


def words(scene) -> str:
    """One line under the panel's setting: what the water shows."""
    st = setting(scene)
    mode = core.effective_mode(st)
    n = len(rows(scene))
    cu, cv = current_uv(scene)
    drift = core.drift_words(speed_now(scene), cu, cv, trail_from(scene))     # task 0403: '' with no current
    if mode == "AHEAD":
        lam = core.wavelength(st.speed)
        return (f"A wake behind the stern, waves {ut.deg(19.5, 1)} each side, {ut.m(lam, 1)} apart; a bow wave"
                + (f"; {n} propeller{'s' if n != 1 else ''} turn" if n else "") + (f"; {drift}" if drift else ""))
    if mode in ("DP", "TURN"):
        if not n:
            return "No thrusters yet: Find thrusters below (the jets need them)"
        return (f"White water where the thrusters' jets leave the hull; {n} thruster{'s' if n != 1 else ''} run"
                + (f"; {drift}" if drift else ""))
    if drift:
        return f"Calm water round the hull: {drift}"
    return "Calm water round the hull: no wake, no jets"


# ---------------------------------------------------------------------------
# the sea's nodes (``blender/surroundings.py`` calls these while it writes its materials)
# ---------------------------------------------------------------------------

def _channel(b, name):
    return b.new("ShaderNodeAttribute", attribute_type="VIEW_LAYER",
                 attribute_name=core.prop(name)).outputs["Fac"]


def _smooth(b, x, a, c):
    """smoothstep(a, c, x) (a, c: numbers or sockets)."""
    return b.ramp(x, a, c, 0.0, 1.0, smooth=True)


def speed_socket(b):
    return _channel(b, "ahead")


def _swell(b, x, lo, hi):
    return b.ramp(x, lo, hi, 0.0, 1.0)


def chain_nodes(b, x, y, points, wob):
    """``wash.chain`` in nodes: (strength, age). ``points``: per parcel (its x, y, half width as a vector, its strength)."""
    here = b.comb(x, y, 0.0)
    flat = [b.vec("MULTIPLY", p, (1.0, 1.0, 0.0)) for p, _s in points]
    wide = [b.sep(p)["Z"] for p, _s in points]
    best, age = None, None
    for k in range(len(points) - 1):
        along, off = b.vec("SUBTRACT", flat[k + 1], flat[k]), b.vec("SUBTRACT", here, flat[k])
        f = b.math("DIVIDE", b.vec("DOT_PRODUCT", off, along), b.math("MAXIMUM", b.vec("DOT_PRODUCT", along, along), 1e-6))
        f = b.math("MINIMUM", b.math("MAXIMUM", f, 0.0), 1.0)
        d = b.vec("LENGTH", b.vec("SUBTRACT", off, b.vec("SCALE", along, scale=f)))
        w = b.math("MULTIPLY_ADD", b.math("SUBTRACT", wide[k + 1], wide[k]), f, wide[k])
        n = b.math("ADD", b.math("DIVIDE", d, w), wob)
        s0, s1 = points[k][1], points[k + 1][1]
        s = b.math("MULTIPLY", b.math("MULTIPLY_ADD", b.math("SUBTRACT", s1, s0), f, s0),
                   b.ramp(n, *wash.CORE_SHARE, 1.0, 0.0, smooth=True))
        a = b.math("MULTIPLY_ADD", f, wash.AGES[k + 1] - wash.AGES[k], wash.AGES[k])
        best, age = (s, a) if best is None else _stronger(b, s, a, best, age)
    return best, age


def _stronger(b, s, a, best, age):
    more = b.math("GREATER_THAN", s, best)
    return b.math("MAXIMUM", s, best), b.math("MULTIPLY_ADD", b.math("SUBTRACT", a, age), more, age)


# the look (task 0838c; by eye)
EDGE_CELL = (0.16, 2.0, 0.6)            # the streams' edges wander: noise scale 1/m, detail, roughness
PUFF = (0.40, 0.11, 2.0, 0.55)          # the water comes in puffs that run out with it: cells a second, a metre, detail, roughness
PUFF_SHARE = 0.75                       # … how much a gap between two of them takes away
LACE = (0.55, 5.0, 0.65, 0.35)          # the foam's lace: noise scale 1/m, detail, roughness, how fast it changes
LACE_FROM = (0.72, 0.30, 0.13)          # its threshold where the stream is weak, where it is strong; half its soft edge
WHITE_FROM = 0.16                       # strength at which the white is whole (before the lace)
PATCH_LEFT = 0.35                       # the milky water between two puffs


def _noise(b, vec, scale, detail, rough, w):
    n = b.new("ShaderNodeTexNoise", noise_dimensions="4D")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough
    b.put(n.inputs["Vector"], vec)
    b.put(n.inputs["W"], w)
    return n.outputs["Fac"]


def stream_points(b, n: int) -> list:
    """Stream ``n``'s parcels from the scene's channels: (vector x, y, half width; strength) each."""
    out = []
    for k in range(wash.POINTS):
        at = b.new("ShaderNodeAttribute", attribute_type="VIEW_LAYER", attribute_name=core.prop(stream_name(n, k)))
        out.append((at.outputs["Vector"], at.outputs["Alpha"]))
    return out


def water_nodes(b, x, y, time, lay: dict, foam_fade: float = 4.0):
    """The propellers' streams in the sea's shader: (white foam, the boil's height for a bump and that bump's strength,
    milky water), None each when no propeller ever runs. (The streams are in the bump's strength, not in its height: a
    bump works its height out three times, and all streams with it – 7 % of a render.) ``x``, ``y``: the sea object's coordinates; ``lay``: ``layout`` as built. (Her wake and
    waves: ``blender/wake.py``, task 0838b.)"""
    if not lay.get("thrusters"):                        # task 0702: no nodes at all (a still vessel)
        return None, None, None, None
    # the texture lies still in the water, not in the sea's coordinates: it runs past a vessel that sails "Ahead"
    wx, wy, rx, ry = (_channel(b, k) for k in FLOW)
    here = b.comb(b.math("ADD", x, b.math("MULTIPLY_ADD", rx, time, wx)),
                  b.math("ADD", y, b.math("MULTIPLY_ADD", ry, time, wy)), 0.0)
    wob = b.math("MULTIPLY", b.ramp(_noise(b, here, *EDGE_CELL, b.math("MULTIPLY", time, 0.12)), 0.3, 0.7, -1.0, 1.0),
                 wash.WOBBLE)
    best, age = None, None
    for n in range(len(streams(lay))):
        s, a = chain_nodes(b, x, y, stream_points(b, n), wob)
        a = b.math("ADD", a, 100.0 * n)                  # (each its own puffs)
        best, age = (s, a) if best is None else _stronger(b, s, a, best, age)
    p = 4.0 / max(float(foam_fade), 0.1)
    puff = b.ramp(_noise(b, b.vec("SCALE", here, scale=PUFF[1]), 1.0, PUFF[2], PUFF[3],
                         b.math("MULTIPLY", b.math("SUBTRACT", time, age), PUFF[0])), 0.32, 0.62, 1.0 - PUFF_SHARE, 1.0,
                  smooth=True)
    strong = b.math("MULTIPLY", b.math("POWER", b.math("MAXIMUM", best, 0.0), p), puff)
    lace = _noise(b, here, *LACE[:3], b.math("MULTIPLY", time, LACE[3]))
    th = b.ramp(strong, 0.0, 0.6, LACE_FROM[0], LACE_FROM[1])
    white = b.math("MULTIPLY", _swell(b, strong, 0.0, WHITE_FROM),
                   b.ramp(lace, b.math("SUBTRACT", th, LACE_FROM[2]), b.math("ADD", th, LACE_FROM[2]), 0.0, 1.0))
    milky = b.math("MULTIPLY", b.math("POWER", b.math("MAXIMUM", best, 0.0), wash.MILKY * p),
                   b.math("MULTIPLY", b.ramp(best, 0.0, wash.MILKY_END, 0.0, 1.0),
                          b.math("MULTIPLY_ADD", puff, 1.0 - PATCH_LEFT, PATCH_LEFT)))
    boil = _noise(b, here, 0.6, 2.0, 0.5, b.math("MULTIPLY", time, 0.8))
    heave = b.math("MULTIPLY", b.math("SUBTRACT", boil, 0.5), 2.0 * core.JET_BOIL)
    return white, heave, best, milky


def hull_nodes(b, u_attr, k_static):
    """The hull foam's strength and reach with the vessel's speed (``core.bow_wave``): (strength, reach factor)."""
    V = speed_socket(b)
    s = _smooth(b, V, 0.5, 8.0)
    bow = _smooth(b, u_attr, 0.75, 1.0)
    strength = b.math("MAXIMUM", k_static, b.math("MULTIPLY", s, b.math("MULTIPLY_ADD", bow, 0.45, 0.55)))
    reach = b.math("MULTIPLY_ADD", b.math("MULTIPLY", bow, s), core.BOW_REACH, 1.0)
    reach = b.math("MULTIPLY", reach, b.math("MULTIPLY_ADD", b.math("MULTIPLY", _smooth(b, u_attr, *core.BOW_BACK[:2]), s),
                                             -core.BOW_BACK[2], 1.0))
    return strength, reach


def layout_json(lay: dict) -> str:
    return json.dumps(lay, sort_keys=True)


# ---------------------------------------------------------------------------
# the test model (test_thrusters.step, tools/make_test_thrusters.py)
# ---------------------------------------------------------------------------

TEST_JOINTS = ("Azimuth PS: Steer", "Azimuth PS: Propeller turn", "Azimuth SB: Steer", "Azimuth SB: Propeller turn",
               "Bow thruster: Propeller turn")


def set_up_test_model(scene) -> dict:
    """The set-up of the thrusters test model, already imported: the open sea (Simple, Calm, waterline at the model's
    z = 0), the joints (two azimuths: Steer + Propeller turn riding on it; the bow thruster's Propeller turn), the
    thrusters found, the setting Ahead 8 kn. Returns {"joints": names}."""
    from mathutils import Vector

    from . import build, joints

    def uid(u):
        for ob in scene.objects:
            if ob.get(build.PROP_UID) == u:
                return ob
        raise RuntimeError(f"The model has no part '{u}'.")

    t = core.TEST
    root = uid("TEST.THRUSTERS#1")
    m = root.matrix_world
    mm = 0.001

    def at(x, y, z):
        return m @ Vector((x * mm, y * mm, z * mm))

    def d(x, y, z):
        return (m.to_3x3() @ Vector((x, y, z))).normalized()
    with joints._batch(scene):
        for label, side, y in (("Azimuth PS", "PS", t["az_y"]), ("Azimuth SB", "SB", -t["az_y"])):
            base = f"TEST.THRUSTERS#1/AZIMUTH {side}#1/"
            joints.create(scene, "ROTATE", [uid(base + "STEERING UNIT#1")], at(t["az_x"], y, t["bottom"]),
                          d(0, 0, 1), name=f"{label}: Steer")
            joints.create(scene, "ROTATE", [uid(base + "STEERING UNIT#1/PROPELLER#1")],
                          at(t["az_x"] + t["az_prop_x"], y, t["bottom"] + t["az_drop"]), d(-1, 0, 0),
                          name=f"{label}: Propeller turn")
        joints.create(scene, "ROTATE", [uid("TEST.THRUSTERS#1/BOW THRUSTER#1/PROPELLER#1")],
                      at(t["bow_x"], 0.0, t["bow_z"]), d(0, 1, 0), name="Bow thruster: Propeller turn")
    for name in TEST_JOINTS:
        j = joints.find(scene, name)
        j.is_motor = True
    s = scene.fresing
    s.background, s.env_detail, s.sea_state = "SEA", "SIMPLE", "CALM"
    bpy.context.view_layer.update()
    low = min((ob.matrix_world @ Vector(c)).z for ob in build.iter_parts(scene) for c in ob.bound_box)
    s.water_level = float(m.translation.z - low)        # the model's z = 0 is its waterline
    s.weather.vessel_speed = 8.0
    v = settings(scene)
    v.mode = "AHEAD"
    find(scene)
    changed(scene, layout=True)
    return {"joints": list(TEST_JOINTS)}
