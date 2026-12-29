"""A load that several cranes hold, at sea (task 0858f). The sums: ``core/lifting_multi_sea.py``; the lift: ``lifting_multi.py``;
each crane's winch: ``winch_sea.py``, which calls this module (its handler, its timer, its Build).

* **The side** of a crane is what moves her: a vessel, or nothing (a quay). Cranes of one side with the same load are **mates**:
  their winches share the sums and give the same rope, and the load goes up and down with their hooks.
* **Cranes on different sides**: the load goes with no vessel (``vessel_motion._layout``). It is hung, picture by picture, from
  the hooks where they really are.
* **What is written**: the load's own curves, on the *delta* channels of the lift's hang empties, beside the drivers that follow
  the lift's slider. They read the time as the winch's do: scripts off, in the queue, in a copy of the project.
* **While posing** they are worked out for the slider's place now (``sync``), at Build for the film (``bake``).
* ``slack`` of the winches rests them too (``rest`` / ``go_on``): what stores a place reads the load as on a still sea.
"""

from __future__ import annotations

import json
import math
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import lifting_multi_sea as core
from ..core import lifting_sea as LS
from ..core import lifting_ship as K
from . import joints, lifting

KEY = "fr_multi_sea"               # on a lift's hang empties: what their curves were worked out for ("film" when built)
BUILT = "fr_multi_sea_built"       # on the first one while built: the settings the film was made with
TOL_M, TOL_Q = 0.0003, 2e-5        # how far the thinned keys may lie from the sums (m; a part of a quaternion)
TAKE_UP = 4.0                      # s: over which waiting winches take up the motion once the load hangs, and let go before it stands
SLOW = 0.2                         # s: the 3-D hang (cables of three cranes, spreaders) is worked out this often in a film
SLOW_POSED = 0.5                   # s: … and this often while posing
RESTS = 1e-6
CHANNELS = tuple(("delta_location", i) for i in range(3)) + tuple(("delta_rotation_quaternion", i) for i in range(4))

_KEPT: dict = {}                   # {lift uid: (its table's key, [(% , share that stands on something)])}
_DATA: dict = {}                   # {(scene, lift uid): what ``bake`` read, for ``again``}
_LINE: dict = {}                   # {(scene, lift uid): (key, words, red?, short words)}
LAST: list = []                    # what the last Build did, for tests and the PC check


# =====================================================================================================================
# who stands on what
# =====================================================================================================================

def _winches():
    from . import winch_sea
    return winch_sea


def _lifts(scene) -> list:
    from . import vessel_motion as VM
    pl = lifting.plan(scene)
    return list(pl.multi_lifts) if len(pl.multi_lifts) and VM.effective(scene) else []


class _Stand:
    """What moves a crane: ``key`` ("" = nothing), its ``name`` in words, the vessel ``sh`` (None: the scene's one), whether she is
    kept ``level``, or ``why`` it cannot be said."""

    def __init__(self, scene, crane, j):
        W = _winches()
        rig, how = W._stands(j)
        self.sh, self.level, self.why = None, how == "LEVEL", ""
        if how == "STILL" or rig is None and not how:
            self.key, self.name = core.STILL, _ground(scene, crane)
            return
        if rig is None or how and how != "LEVEL":
            self.key, self.name = f"?{crane.name}", crane.name
            self.why = f"{crane.name} {how}: how its hook moves against the other crane's is not worked out"
            return
        self.sh = W._ship_of_rig(scene, rig)
        self.key = _side_of(self.sh) + (":LEVEL" if self.level else "")
        self.name = (self.sh.name if self.sh is not None else "the vessel") + (" (kept level)" if self.level else "")

    def ride(self, scene, t, sails: bool):
        if self.key == core.STILL:
            return None
        W = _winches()
        return W._own_level(W._ride(scene, self.sh, t, sails), "LEVEL" if self.level else "")

    def drawn(self, scene, frames, real):
        if self.key == core.STILL:
            return None
        W = _winches()
        return W._own_level(W._drawn(scene, self.sh, frames, real), "LEVEL" if self.level else "")


def _side_of(sh) -> str:
    return f"SHIP:{sh.uid}" if sh is not None else "SHIP"


def _ground(scene, crane) -> str:
    """What a crane that does not move stands on, in words."""
    from . import build
    return str(crane.deck.get(build.PROP_NAME, crane.deck.name)) if crane.deck is not None else "land"


def _cranes(scene, it) -> list:
    """[(crane, its hoist joint, ``_Stand``)] of a lift; [] when one of them is gone."""
    out = []
    for r in it.cranes:
        c = lifting.crane_named(scene, r.crane)
        j = _winches().hoist(scene, c) if c is not None and c.root is not None else None
        if j is None:
            return []
        out.append((c, j, _Stand(scene, c, j)))
    return out


def _who(scene, c, j, st) -> core.Who:
    from . import vessel_sail as VS
    W = _winches()
    mode = LS.MODE_KEYS[c.sea_mode]
    other, name, _why = W.against(scene, c, j) if mode in core.HOLDS else (None, "", "")
    on = _side_of(other) if other is not None else core.STILL
    if mode in core.HOLDS and other is None and c.sea_on and not len(VS.ships(scene)):
        ob = W._thing(scene, c.sea_on)                       # (the scene's one vessel: a deck part she carries)
        from . import vessel_motion as VM
        if ob is not None and VM.rig_of(ob) is not None and VM.surface_mode(scene, ob) != "STILL":
            on = "SHIP"
    return core.Who(c.name, st.key, st.name, mode, on, name or "the seabed")


def sides(scene, it) -> list:
    """The lift's cranes as ``core.Who``; [] when one of them is gone."""
    return [_who(scene, c, j, st) for c, j, st in _cranes(scene, it)]


def is_apart(scene, it) -> bool:
    return len({st.key for _c, _j, st in _cranes(scene, it)}) > 1


def _of_crane(scene, crane) -> list:
    """The lifts this crane holds a load in."""
    return [it for it in _lifts(scene) if it.made and any(r.crane == crane.name for r in it.cranes)]


def mates(scene, crane) -> list:
    """[(crane, hoist joint)]: the other cranes that stand on the same vessel and hold the same load – and theirs in turn, when a
    crane is in more than one lift: all of them give one rope."""
    out, ask = {crane.name: None}, [crane]
    while ask:
        for c, j in _mates(scene, ask.pop()):
            if c.name not in out:
                out[c.name] = (c, j)
                ask.append(c)
    return [x for x in out.values() if x is not None]


def _mates(scene, crane) -> list:
    out = []
    for it in _of_crane(scene, crane):
        got = _cranes(scene, it)
        mine = next((st for c, _j, st in got if c.name == crane.name), None)
        if mine is None or mine.key == core.STILL or mine.why:
            continue
        out += [(c, j) for c, j, st in got if c.name != crane.name and st.key == mine.key]
    return out


def why(scene, crane) -> str:
    """'' or why this crane's winch cannot work with the others of its lift (a sentence without its end)."""
    for it in _of_crane(scene, crane):
        got = core.agree(sides(scene, it))
        if got:
            return got
    W = _winches()
    for c, j in mates(scene, crane):
        got = W.own_state(scene, c, j)
        if got:
            return f"{c.name} holds the same load, and its winch cannot work along ({got})"
    return ""


def refused(scene, it) -> str:
    """'' or why the lift cannot be: a vessel sails while two cranes on different things hold the load, or one floats by itself."""
    got = _cranes(scene, it) if _lifts(scene) else []
    if len({st.key for _c, _j, st in got}) < 2:
        return ""
    bad = next((st.why for _c, _j, st in got if st.why), "")
    if bad:
        return bad
    going = next((st.sh for _c, _j, st in got if _sails(scene, st.sh)), None)
    if going is None:
        return ""
    other = next(c.name for c, _j, st in got if st.sh is None or st.sh.uid != going.uid)
    return (f"'{going.name}' sails along her line while {other}, which does not go along, holds the same load: that cannot be. "
            f"Let '{going.name}' lie still (take her line away) for this lift, or lift with cranes that stand on her alone")


def _sails(scene, sh) -> bool:
    from . import vessel_sail as VS
    return sh is not None and VS.has_line(sh) and VS.trip(scene, sh)[0] is not None


# =====================================================================================================================
# the load on what it stands on
# =====================================================================================================================

def _under(scene, p, stands) -> "_Stand | None":
    """The vessel among ``stands`` that lies under the place ``p`` (at rest); None: what is there stands still."""
    from . import vessel_motion as VM
    from . import vessel_sail as VS
    ships = [st for st in stands if st.key != core.STILL and not st.why]
    if len(VS.ships(scene)):
        uid = VS._under([(sh, VS.hull(scene, sh)) for sh in VS.ships(scene)], Vector([float(x) for x in p[:3]]))
        return next((st for st in ships if st.sh is not None and st.sh.uid == uid), None)
    h = VM.hull(scene)
    if h is None or not ships:
        return None
    a = math.radians(VM._bow(scene.fresing))
    x, y = float(p[0]) - h["middle"][0], float(p[1]) - h["middle"][1]
    along, across = abs(x * math.cos(a) + y * math.sin(a)), abs(y * math.cos(a) - x * math.sin(a))
    return ships[0] if along <= h["length"] / 2.0 and across <= h["beam"] / 2.0 else None


def _standing(it, lift) -> tuple:
    """(slider %, the share of the load that stands on something there) – worked out once for the lift's table."""
    from . import lifting_multi_table as T
    got = _KEPT.get(it.uid)
    k = (T._BARS.get(it.uid) or (None, None, ""))[2] + it.poses[:400] + str(it.lowered)
    if got is not None and got[0] == k:
        return got[1]
    xs = np.unique(np.r_[np.arange(0.0, 100.5, 1.0), [e.at for e in lift.events or ()]])
    if T._BARS.get(it.uid) is not None:
        xs = np.unique(np.r_[xs, T._BARS[it.uid][0]])
    w = np.zeros(len(xs))
    for order in (range(len(xs)), range(len(xs) - 1, -1, -1)):         # (from each end till the load hangs)
        for i in order:
            w[i] = min(1.0, float(lift.moment(float(xs[i])).resting) / max(lift.mass, 1e-9))
            if w[i] <= RESTS:
                w[i] = 0.0
                break
    _KEPT[it.uid] = (k, (xs, w))
    return xs, w


def _where(scene, it, lift, stands) -> dict:
    """{"start", "end": the ``_Stand`` under the load there | None}."""
    cog = np.r_[lift.load.cog, 1.0]
    end = (np.asarray(lift.plan.pose(100.0), float) @ cog)[:3] if lift.plan is not None else cog[:3]
    return {"start": _under(scene, cog[:3], stands), "end": _under(scene, end, stands)}


def _share(scene, it, lift, frames: int | None):
    """(slider %, share that stands, the time of each) at frames 1 … ``frames`` of the film, or now (one value)."""
    from . import lifting_multi as ML
    from . import swing
    j = ML.slider_of(scene, it)
    v = swing._values(scene, j, frames) if frames else np.array([joints.get_value(j)])
    if v is None:
        v = np.full(frames, joints.get_value(j))
    p = np.clip(np.asarray(v, float) * 100.0, 0.0, 100.0)
    xs, w = _standing(it, lift)
    return p, np.interp(p, xs, w)


def engaged(scene, crane, frames: int | None = None):
    """How much of its rope the winch of ``crane`` gives: 1, or – while the load it holds still stands on something that moves
    otherwise than what the winch holds against – 0, taken up over ``TAKE_UP`` s once the load hangs. Of a film (``frames``): one
    value for each of the moments 0 … ``frames`` + 1, as ``winch_sea._work`` gives them. A crane in several lifts works as soon
    as one of its loads hangs."""
    got = [x for x in (_engaged(scene, it, crane, frames) for it in _of_crane(scene, crane)) if x is not None]
    most = got[0] if got else 1.0
    for x in got[1:]:
        most = np.maximum(most, x)
    return most


def _engaged(scene, it, crane, frames: int | None):
    """``engaged`` for the load of one lift; None: that lift does not count."""
    from . import lifting_multi as ML
    got = _cranes(scene, it)
    me = next(((c, j, st) for c, j, st in got if c.name == crane.name), None)
    if me is None or not it.made or ML.slider_of(scene, it) is None:
        return None
    who = _who(scene, *me)
    if who.mode not in core.HOLDS:
        return 1.0
    lift = _core(scene, it)
    if lift is None or lift.plan is None:
        return 1.0
    on = _where(scene, it, lift, [st for _c, _j, st in got])
    p, w = _share(scene, it, lift, frames)
    early = p < 50.0
    waits = np.where(early, (on["start"].key if on["start"] else core.STILL) != who.on,
                     (on["end"].key if on["end"] else core.STILL) != who.on) & (w > RESTS)
    if frames is None:
        return 0.0 if waits[0] else 1.0
    if not waits.any():
        return 1.0
    return _ramp(waits, scene.render.fps_base / max(scene.render.fps, 1))


def _ramp(waits, dt: float) -> np.ndarray:
    """For the moments 0 … n + 1 of a film of ``len(waits)`` frames: 0 where the winch waits, 1 where it is ``TAKE_UP`` s away from
    that, smooth between."""
    i = np.flatnonzero(waits)
    x = np.arange(len(waits))
    k = np.clip(np.searchsorted(i, x), 0, len(i) - 1)
    d = np.minimum(np.abs(x - i[k]), np.abs(x - i[np.maximum(k - 1, 0)])) * dt
    u = np.clip(d / TAKE_UP, 0.0, 1.0)
    e = u * u * (3.0 - 2.0 * u)
    return np.r_[e[0], e, e[-1]]


# =====================================================================================================================
# the lift for the sums
# =====================================================================================================================

def _core(scene, it):
    from . import lifting_multi as ML
    from ..core import lifting_multi as MM
    try:
        return ML.core_lift(scene, it)
    except (MM.LiftError, ValueError, KeyError):
        return None


def sea_of(scene, it, seconds: float = LS.K.STRETCH):
    """``core.Sea`` of a lift for its Check and its sheet; None when nothing moves it."""
    if not _lifts(scene):
        return None
    why_ = refused(scene, it)
    if why_:
        return core.Sea({}, 0.1, 6, refused=why_)
    got = _cranes(scene, it)
    if not got or all(st.key == core.STILL or st.why for _c, _j, st in got):
        return None
    W = _winches()
    t, at0, _k = W._times(scene, 0, seconds)
    parts = _parts(scene, got, t)
    return core.Sea(parts, float(t[1] - t[0]), len(t), at0, {c.name: float(c.hs) for c, _j, _s in got})


def _parts(scene, got, t) -> dict:
    """{crane: ``core.Part``} at the times ``t``, every vessel lying where she was put."""
    W = _winches()
    parts, rides = {}, {}
    for c, j, st in got:
        who = _who(scene, c, j, st)
        if who.mode != K.OFF and W.state(scene, c, j):
            who.mode = K.OFF                                # (its winch does nothing: said in the crane's own line)
        if st.key not in rides:
            rides[st.key] = st.ride(scene, t, False)
        other = W.against(scene, c, j)[0] if who.mode in core.HOLDS else None
        winch, unit = W.numbers_of(c)
        parts[c.name] = core.Part(who, rides[st.key], W._ride(scene, other, t, False) if other is not None else None, winch, unit)
    return parts


def share_of(scene, crane) -> float | None:
    """The largest share (kg) of a load the crane holds with others, from the lift's table; None: it holds none, or none is made."""
    from . import lifting_multi_table as T
    for it in _of_crane(scene, crane):
        got = T._BARS.get(it.uid)
        if got is not None and got[1] and crane.name in got[1][0]:
            return max(float(b[crane.name][0]) for b in got[1])
    return None


# =====================================================================================================================
# the curves on the hang empties
# =====================================================================================================================

def _empties(scene, it) -> list:
    from . import lifting_multi_table as T
    return T.hang_empties(scene, it)


def _on(emp) -> bool:
    return KEY in emp


def _table(emp, values) -> np.ndarray:
    """(n, 4, 4): where the lift's table puts the empty for the slider joint's ``values``, from the drivers' own keys."""
    from . import lifting_multi_table as T
    ad = emp.animation_data
    ch = np.zeros((len(values), 7))
    for k, (path, index) in enumerate(T.CHANNELS):
        fc = ad.drivers.find(path, index=index) if ad is not None else None
        if fc is None:
            ch[:, k] = getattr(emp, path)[index]
            continue
        co = np.empty(2 * len(fc.keyframe_points))
        fc.keyframe_points.foreach_get("co", co)
        x, y = co[0::2] - joints.BIAS, co[1::2] - joints.BIAS
        if len(x) > 1 and x[-1] > 10.0:                     # (``joints.table_keys``: read x 1000)
            x = x / 1000.0
        ch[:, k] = np.interp(values, x, y)
    q = ch[:, 3:] / np.linalg.norm(ch[:, 3:], axis=1)[:, None]
    M = np.tile(np.eye(4), (len(values), 1, 1))
    M[:, :3, :3] = _turns(q)
    M[:, :3, 3] = ch[:, :3]
    return M


def _turns(q) -> np.ndarray:
    w, x, y, z = q.T
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], -1),
                     np.stack([2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], -1),
                     np.stack([2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1)], -2)


def _quats(R) -> np.ndarray:
    """(n, 4) of turns (n, 3, 3), each on the side of the one before."""
    out, last = np.empty((len(R), 4)), None
    for i, r in enumerate(R):
        q = Matrix(r.tolist()).to_quaternion()
        if last is not None and last.dot(q) < 0.0:
            q.negate()
        last = q
        out[i] = tuple(q)
    return out


def _write(scene, emp, frames, shift, turn, key: str) -> int:
    """The load's way off the table: ``shift`` (n, 3) m and ``turn`` (n, 3, 3) | None. Channels that stay at rest get no curve."""
    W = _winches()
    v = {(p, i): shift[:, i] for p, i in CHANNELS[:3]}
    if turn is not None:
        q = _quats(turn)
        v.update({(p, i): q[:, i] for p, i in CHANNELS[3:]})
    n = 0
    for path, i in CHANNELS:
        rest = 1.0 if (path, i) == CHANNELS[3] else 0.0
        x = v.get((path, i))
        if x is None or float(np.abs(x - rest).max()) < 1e-7:
            _channel_off(emp, path, i, rest)
            continue
        n += W.time_curve(scene, emp, path, i, frames, x, TOL_M if path == CHANNELS[0][0] else TOL_Q)
    emp[KEY] = key
    emp.update_tag()
    return n


def _channel_off(emp, path: str, i: int, rest: float) -> None:
    ad = emp.animation_data
    if ad is not None and ad.drivers.find(path, index=i) is not None:
        emp.driver_remove(path, i)
    v = getattr(emp, path)
    if v[i] != rest:
        v[i] = rest


def _take_out(emp) -> bool:
    if KEY not in emp and BUILT not in emp:
        return False
    for path, i in CHANNELS:
        _channel_off(emp, path, i, 1.0 if (path, i) == CHANNELS[3] else 0.0)
    for k in (KEY, BUILT):
        if k in emp:
            del emp[k]
    emp.update_tag()
    return True


def _curves(emp) -> list:
    ad = emp.animation_data
    return [fc for path, i in CHANNELS for fc in (ad.drivers.find(path, index=i),) if fc is not None] if ad is not None else []


def rest(scene) -> list:
    """The loads stand as on a still sea (``winch_sea.slack``); returns what ``go_on`` needs."""
    s = getattr(scene, "fresing", None)
    if s is None or not len(s.lifting.multi_lifts):
        return []
    out = []
    for it in s.lifting.multi_lifts:
        for emp in _empties(scene, it):
            if not _on(emp) or not (cs := [fc for fc in _curves(emp) if not fc.mute]):
                continue
            out.append((emp.name, tuple(emp.delta_location), tuple(emp.delta_rotation_quaternion)))
            for fc in cs:
                fc.mute = True
            emp.delta_location, emp.delta_rotation_quaternion = (0.0, 0.0, 0.0), (1.0, 0.0, 0.0, 0.0)
    return out


def go_on(scene, rested: list) -> None:
    for name, loc, rot in rested:
        emp = bpy.data.objects.get(name)
        if emp is None or not _on(emp):
            continue
        for fc in _curves(emp):
            fc.mute = False
        emp.delta_location, emp.delta_rotation_quaternion = loc, rot


# =====================================================================================================================
# the sums of one lift
# =====================================================================================================================

def _wants(got) -> str:
    """What the load of these cranes needs of its own: "" nothing (it rides with the vessel, no winch at work), "SHIFT" (it goes
    up and down with the hooks), "HANG" (its cranes stand on different things)."""
    if not got or any(st.why for _c, _j, st in got):
        return ""
    keys = {st.key for _c, _j, st in got}
    if len(keys) > 1:
        return "HANG"
    if keys == {core.STILL}:
        return ""
    return "SHIFT" if all(_winches().is_on(j.motion) for _c, j, _s in got) else ""


def wanted(scene) -> bool:
    """Is there a lift whose load must follow its hooks at sea, or one that still does? (Cheap: every update asks.)"""
    if any(KEY in e or BUILT in e for it in lifting.plan(scene).multi_lifts for e in _empties(scene, it)):
        return True
    return any(it.made and is_apart(scene, it) for it in _lifts(scene))


def _hooks(scene, got, frames: int | None) -> dict:
    """{joint name: (hooks at rest (n, 3), the way one metre of the hoist's second channel moves them (n, 3))}."""
    W = _winches()
    out = {}
    if frames is None:
        for _c, j, _s in got:
            _tip, hook, axis = W._pose(scene, j)
            out[j.name] = np.atleast_2d(hook), np.atleast_2d(axis)
    else:
        for n, (_tip, hook, axis) in W._film_places(scene, [j for _c, j, _s in got], frames).items():
            out[n] = hook, np.broadcast_to(np.atleast_2d(axis), hook.shape)
    for _c, j, _s in got:
        h, a = out[j.name]
        out[j.name] = h, a * float(j.motion.matrix_parent_inverse.to_scale().z)
    return out


def _work(scene, it, got, how: str, film: int | None) -> dict:
    """The way each body of the load is off its table. ``film``: its frames; None: now, for the length of the time line."""
    from . import lifting_multi as ML
    W = _winches()
    n = film or max(int(scene.frame_end), 2)
    frames = np.arange(1, n + 1)
    key = (scene.name, it.uid)
    data = _DATA.get(key) if film else None
    if data is None:
        data = {"hooks": _hooks(scene, got, film)}
        lift = _core(scene, it)
        j = ML.slider_of(scene, it)
        if lift is None or lift.plan is None or j is None:
            raise ValueError("propose the lift again")
        from . import swing
        v = swing._values(scene, j, n) if film else None
        slider = np.full(n, joints.get_value(j)) if v is None else np.asarray(v, float)
        data.update(slider=slider, lift=lift, w=_share(scene, it, lift, film)[1])
        data["on"] = _where(scene, it, lift, [st for _c, _j, st in got])
        data["offs"] = {c.name: _off(scene, lift, c, j) for c, j, _s in got}
        if film:
            _DATA[key] = data
    paid = {c.name: W.extra(scene, j, n) for c, j, _s in got}
    rows = {}
    for c, j, _s in got:
        h, a = data["hooks"][j.name]
        d = np.zeros((n, 3)) if paid[c.name] is None else np.broadcast_to(a, (n, 3)) * paid[c.name][:, None]
        rows[c.name] = np.broadcast_to(h, (n, 3)), d
    if how == "SHIFT":
        shift = np.mean([d for _h, d in rows.values()], axis=0)
        c = got[0][0]
        if len(_of_crane(scene, c)) > 1:                       # (its rope may be paid out for another load: this one stands meanwhile)
            mine, most = (np.broadcast_to(np.asarray(x, float), (n + 2,)) if np.ndim(x) else np.full(n + 2, float(x)) for x in
                          (_engaged(scene, it, c, film), engaged(scene, c, film)))
            shift = shift * np.divide(mine, most, out=np.zeros(n + 2), where=most > 1e-9)[1:n + 1, None]
        return {"frames": frames, "shift": shift, "turn": None}
    lift = data["lift"]
    t = frames * (scene.render.fps_base / max(scene.render.fps, 1))
    places = {}
    for c, _j, st in got:
        if st.key not in places:
            real = st.ride(scene, t, bool(film)) if st.key != core.STILL else None
            places[st.key] = st.drawn(scene, frames, real) if film else real
    still = {k: h + data["offs"][k] for k, (h, _d) in rows.items()}
    sea = {c.name: core.place(places[st.key], still[c.name] + rows[c.name][1], n) for c, _j, st in got}
    base = np.stack([_table(e, data["slider"]) for e in _empties(scene, it)], axis=1)
    w = np.broadcast_to(data["w"], (n,))
    under = np.tile(np.eye(4), (n, 1, 1))
    for part, side in ((data["slider"] < 0.5, data["on"]["start"]), (data["slider"] >= 0.5, data["on"]["end"])):
        if side is not None and part.any():
            under[part] = _moved(places[side.key], n)[part]
    dt = float(t[1] - t[0])
    every = 1 if lift._pf is not None else max(1, int(round((SLOW if film else SLOW_POSED) / dt)))
    P = core.carried(lift, still, sea, base, w, under, every)
    R = P[..., :3, :3] @ np.swapaxes(base[..., :3, :3], -1, -2)
    return {"frames": frames, "shift": P[..., :3, 3] - base[..., :3, 3], "turn": R, "poses": P, "hooks": sea, "w": w}


def _moved(ride, n: int) -> np.ndarray:
    """(n, 4, 4): place at rest -> place now, of what ``ride`` moves."""
    M = np.tile(np.eye(4), (n, 1, 1))
    M[:, :3, :3] = np.stack([ride.turned(e) for e in np.eye(3)], axis=-1)
    M[:, :3, 3] = ride.place((0.0, 0.0, 0.0))
    return M


def _off(scene, lift, crane, j) -> np.ndarray:
    """From the hoist's motion empty to the hook the lift counts with (m)."""
    c = lift.by[crane.name]
    return np.asarray(c.hook({**c.start, **lifting.values(scene, crane)}), float) - _winches()._pose(scene, j)[1]


def _put(scene, it, r: dict, key: str) -> int:
    n = 0
    for b, emp in enumerate(_empties(scene, it)):
        shift = r["shift"] if r["shift"].ndim == 2 else r["shift"][:, b]
        n += _write(scene, emp, r["frames"], shift, None if r["turn"] is None else r["turn"][:, b], key)
    return n


# =====================================================================================================================
# while posing
# =====================================================================================================================

def _pose_key(scene, it, got) -> str:
    from . import lifting_multi as ML
    W = _winches()
    j = ML.slider_of(scene, it)
    emps = _empties(scene, it)
    first = [k for e in emps for path, i in (("location", 0), ("location", 2)) for fc in
             ((e.animation_data.drivers.find(path, index=i) if e.animation_data is not None else None),) if fc is not None
             for k in (len(fc.keyframe_points), round(float(fc.keyframe_points[-1].co[1]), 5))]
    return json.dumps([[W._own_pose_key(scene, c, x) for c, x, _s in got], round(joints.get_value(j), 7) if j is not None else None,
                       it.poses, it.lowered, first, [st.key for _c, _j, st in got]])


def lift_key(scene, crane) -> str:
    """What a winch's curve hangs on besides the crane: whether it waits for the load of its lift."""
    if crane.sea_mode not in ("ACTIVE", "TENSION") or not _of_crane(scene, crane):
        return ""
    from . import lifting_multi as ML
    out = []
    for it in _of_crane(scene, crane):
        j = ML.slider_of(scene, it)
        out.append(round(joints.get_value(j), 7) if j is not None else None)
    return json.dumps(out)


def sync(scene) -> bool:
    """The loads follow the hooks as they are now (``winch_sea.sync`` has worked the winches out). True: something was changed."""
    done = False
    built = bool(scene.fresing.anim_baked)
    on = bool(_lifts(scene))
    for it in lifting.plan(scene).multi_lifts:
        if not it.made or built:
            continue
        emps = _empties(scene, it)
        got = _cranes(scene, it) if on else []
        how = _wants(got) if got and not refused(scene, it) else ""
        if not how or not emps:
            for e in emps:
                done |= _take_out(e)
            continue
        key = _pose_key(scene, it, got)
        if emps[0].get(KEY) == key:
            continue
        try:
            _put(scene, it, _work(scene, it, got, how, None), key)
        except ValueError as exc:
            print(f"Fresing Render: the load of {it.name} at sea: {exc}")
            for e in emps:
                _take_out(e)
                e[KEY] = key                                   # (not again before something changed)
        done = True
    return done


def same(scene) -> bool:
    """Do the loads' curves fit what the scene shows now?"""
    on = bool(_lifts(scene))
    for it in lifting.plan(scene).multi_lifts:
        if not it.made:
            continue
        emps = _empties(scene, it)
        got = _cranes(scene, it) if on else []
        how = _wants(got) if got and not refused(scene, it) else ""
        if not how:
            if any(_on(e) for e in emps):
                return False
        elif not emps or emps[0].get(KEY) != _pose_key(scene, it, got):
            return False
    return True


# =====================================================================================================================
# Build and Stop
# =====================================================================================================================

def _settings(scene, it, got) -> str:
    W = _winches()
    return json.dumps([[W._settings_key(scene, c, j) for c, j, _s in got], it.poses, it.lowered])


def bake(scene, frames: int) -> list[str]:
    """Build: the loads that several cranes hold follow the real hooks. The winches are worked out (``winch_sea.bake``)."""
    _DATA.clear()
    return _bake(scene, frames)


def again(scene, frames: int) -> None:
    """The ships are drawn on fewer waves now (``vessel_sail.refine``)."""
    if LAST:
        _bake(scene, frames)


def _bake(scene, frames: int) -> list[str]:
    LAST.clear()
    notes, changed = [], False
    for it in _lifts(scene):
        if not it.made:
            continue
        got = _cranes(scene, it)
        emps = _empties(scene, it)
        for e in emps:
            changed |= _take_out(e)
        if not got or not emps:
            continue
        no = refused(scene, it)
        how = "" if no else _wants(got)
        if no and "sails along her line" not in no:            # (``vessel_sail.cannot`` says that one)
            notes.append(f"The lift '{it.name}': {no}")
        if how:
            try:
                r = _work(scene, it, got, how, frames)
                n = _put(scene, it, r, "film")
                LAST.append({"lift": it.name, "how": how, "keys": n, **r})
                changed = True
            except ValueError as exc:
                notes.append(f"The lift '{it.name}' at sea: {exc}")
        if how == "HANG" or no:
            who = sides(scene, it)
            if not no and not core.held(who):
                notes.append(f"The lift '{it.name}' has cranes on {who[0].side_name} and "
                             f"{next(w.side_name for w in who if w.side != who[0].side)}, and no winch holds against the other side")
            emps[0][BUILT] = _settings(scene, it, got)
    if changed:
        bpy.context.view_layer.update()
    return notes


def up_to_date(scene) -> bool:
    """Was the built film made with the winches and the sea there are now?"""
    for it in lifting.plan(scene).multi_lifts:
        for e in _empties(scene, it)[:1]:
            if BUILT in e:
                if e[BUILT] != _settings(scene, it, _cranes(scene, it)):
                    return False
            elif it.made and _lifts(scene) and (is_apart(scene, it) or refused(scene, it)):
                return False                                   # task 0936: built on a still sea – the load needs its own way now
    return True


def after_clear(scene) -> bool:
    done = False
    _DATA.clear()
    for it in lifting.plan(scene).multi_lifts:
        for e in _empties(scene, it):
            done |= _take_out(e)
    return done


# =====================================================================================================================
# the panel's line
# =====================================================================================================================

def _line_key(scene, it) -> str:
    got = _cranes(scene, it)
    if it.made:                                                # task 0936: with the load half way, wherever the slider stands now
        from . import lifting_multi_table as T
        return _settings(scene, it, got) + T.key(scene, it)
    if scene.fresing.anim_baked:
        return _settings(scene, it, got)
    return _settings(scene, it, got) + json.dumps([np.round(_winches()._pose(scene, j)[1], 2).tolist() for _c, j, _s in got])


def _work_line(scene, it) -> tuple:
    """(words, red?, short words) – ("", False, "") for a lift whose cranes stand on one thing."""
    no = refused(scene, it)
    if no:
        return no, True, "These cranes cannot lift together here"
    got = _cranes(scene, it)
    if len({st.key for _c, _j, st in got}) < 2:
        bad = core.agree(sides(scene, it)) if got else ""
        return bad, bool(bad), "The winches do not go together" if bad else ""
    lift = _core(scene, it) if it.made else None
    sea = sea_of(scene, it)
    if sea is None or sea.refused or not sea.parts:
        return "", False, ""
    if lift is not None and lift.plan is not None:             # (the numbers of the Check and the sheets, never others)
        b = sea.between(lift)
    else:
        b = core.between(sea.parts, {c.name: _winches()._pose(scene, j)[1] for c, j, _s in got}, sea.dt, sea.n, sea.start)
    bad = core.agree(sides(scene, it))
    row = core.between_row(b)
    text = b.words() if b.held else row.words.rsplit(" – ", 1)[0]
    if bad:
        text += f". {bad}"
    short = f"Hooks at sea: ± {b.up:.2f} m up and down, ± {b.side:.2f} m sideways" + ("" if b.held else " – no winch holds")
    return text, not b.held or bool(bad), short


def line(scene, it, short: bool = False) -> tuple[str, bool]:
    """(the panel's line of a lift at sea, is it a problem); ("", False) where there is nothing to say. Works nothing out while a
    panel draws: a timer does; whether the line still fits is asked twice a second at most."""
    if it is None or not _lifts(scene) or not len(it.cranes):
        return "", False
    k = scene.name, it.uid
    got = _LINE.get(k)
    now = time.monotonic()
    if got is not None and not bpy.app.background and now - _LOOKED.get(k, 0.0) < 0.5:
        return got[3] if short else got[1], got[2]
    _LOOKED[k] = now
    if got is None or got[0] != _line_key(scene, it):
        if bpy.app.background:
            work_lines(scene)
            got = _LINE.get(k)
        else:
            _ASKED.add(k)
            if not bpy.app.timers.is_registered(_tick):
                bpy.app.timers.register(_tick, first_interval=0.1)
    return (got[3] if short else got[1], got[2]) if got is not None else ("Working out how the hooks move …", False)


_ASKED: set = set()
_LOOKED: dict = {}


def work_lines(scene) -> None:
    for it in _lifts(scene):
        k = _line_key(scene, it)
        if _LINE.get((scene.name, it.uid), ("",))[0] != k:
            _LINE[scene.name, it.uid] = (k, *_work_line(scene, it))


def _tick():
    try:
        for name in {n for n, _u in _ASKED}:
            if name in bpy.data.scenes:
                work_lines(bpy.data.scenes[name])
        for w in bpy.context.window_manager.windows:
            for a in w.screen.areas:
                if a.type == "VIEW_3D":
                    a.tag_redraw()
    except Exception as exc:  # noqa: BLE001 - never break the app over a line
        print("Fresing Render: the lift at sea could not be worked out:", exc)
    _ASKED.clear()
    return None


def forget() -> None:
    for d in (_KEPT, _DATA, _LINE, _LOOKED):
        d.clear()
    _ASKED.clear()
