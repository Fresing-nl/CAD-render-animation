"""A vessel that is driven (task 0843b): a drawn or driven line of 4 Motion > Drive along a path becomes her way over the sea, her
propellers and her wake. ``tasks/0843/SEA-API.md`` is the note for the ready manoeuvres (0843c).

**Which vessel.** A drive of the kind "vessel" moves a vessel of the list (``vessel_sail``, 5 Scene & Render > Vessel motion):
the one its thing belongs to. A model that is none yet becomes one when it is first driven (``make``). How she answers comes from
``core/drive_vessel.py``: the kind that was picked, at her own length.

**She keeps ``vessel_sail``'s rig.** Nothing of her own object is keyed: this module gives ``vessel_sail`` her way (``trip``: every
Drive step of the film, one after the other; before the first she lies at its start, after each at its end), and the waves,
what stands on her, swinging loads, the far camera and the 3D page follow as with a line of her own.

**Her propellers** (``commands``): what her engine did at every frame goes through ``vessel_work`` – the joints of Vessel at work's
thrusters turn, the streams of white water follow. Without a list of thrusters the streams come from those of her kind.
**Her wake**: ``wake.TRACKS`` gets her way. The sea has one wake and one set of streams: one vessel has them (``carrier``).

All of it is worked out from what the project stores (paths, steps, vessels), so an opened project finds the same again.
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import replace

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import drive as D
from ..core import drive_vessel as V
from ..core import manoeuvres as M
from ..core import vessel_kinds as VK
from ..core import vessel_track as VT
from ..core import vessel_work as VW
from . import drive as DR
from . import vessel_sail as VS

KIND = V.KIND
FADE = V.LOAD_S                       # s: her propellers run out after the last frame of a drive
WAY_ON = 0.3                          # m/s: a drive that ends faster than this stops her dead, and Build says so
NO_SEA = "Vessels sail on the Open sea or the Vessel deck: pick one under Background & surroundings first"
_MODELS: dict = {}                    # (kind's name, length, own numbers) -> core Vessel
_TRIPS: dict = {}                     # key -> Way
OWN: dict = {}                        # the user's own kinds, by name


# ---------------------------------------------------------------------------------------------------- the kinds

def at_sea(scene) -> bool:
    return scene.fresing.background in ("SEA", "DECK")


def know() -> None:
    """The vessels in "Drives as": the app's and the user's own (Locations > Vessels)."""
    from . import locations
    OWN.clear()
    try:
        for _key, _name, path, _loc in locations.items("vessels", (VK.EXT,)):
            try:
                k, _notes = VK.load(path)
                if V.drivable([k]):
                    OWN[k.name] = k
            except Exception as exc:  # noqa: BLE001 - one damaged file hides none of the others
                print(f"Fresing Render: the vessel {path} could not be read:", exc)
    except Exception as exc:  # noqa: BLE001 - the app's kinds are there without them
        print("Fresing Render: your own kinds of vessel could not be read:", exc)
    V.register(tuple(OWN.values()))


def kind_named(name: str) -> VK.Kind | None:
    return OWN.get(name) or next((k for k in V.drivable() if k.name == name), None)


def nearest(length: float, beam: float) -> VK.Kind:
    """The kind with an engine of her own that is nearest to a hull of this size."""
    can = {k.key: k for k in V.drivable()}
    return next(can[key] for key in VK.nearest(length, beam) if key in can)


def at_size(kind: VK.Kind, length: float) -> VK.Kind:
    lo, hi = VK.sizes(kind)
    return VK.scaled(kind, min(max(length, lo), hi)) if lo < hi else kind


# --------------------------------------------------------------------------------------------- which vessel it is

def vessel_of(scene, ob):
    """The vessel of the list that ``ob``'s model is part of (cheap: no look at what stands where), or None."""
    from . import build
    v = scene.fresing.vessel
    if ob is None or not len(v.ships):
        return None
    root = build.model_root_of(ob) if ob.get(build.PROP_KIND) else None
    if root is None:
        return None
    uid = str(root.get(build.PROP_UID, root.name))
    to = next((t.ship for t in v.belongs if t.uid == uid), "")
    return VS.ship(scene, to)


def ship_of(scene, item):
    """The vessel a drive moves, or None (it is no vessel's drive, or she is gone)."""
    try:
        if DR.read(item).kind != KIND:
            return None
    except ValueError:
        return None
    return vessel_of(scene, DR.thing_of(scene, item))


def _hull(scene, item):
    sh = vessel_of(scene, DR.thing_of(scene, item))
    h = VS.hull(scene, sh) if sh is not None else None
    if h is None:
        raise ValueError(f"'{DR.shown_name(item.thing) if item.thing is not None else item.name}' is no vessel yet: pick a vessel under "
                         "'Drives as' again" if sh is None else f"'{sh.name}' has no model on the water, so she cannot be driven")
    return h


def make(scene, ob, preset: str = "") -> bool:
    """``ob``'s model is a vessel from now on, of the kind ``preset`` ("": the nearest by size). True: she was none before.
    ValueError in words when she cannot be."""
    from . import build
    if not at_sea(scene):
        raise ValueError(NO_SEA)
    if vessel_of(scene, ob) is not None:
        return False
    if not ob.get(build.PROP_KIND) or build.model_root_of(ob) is None:
        raise ValueError(f"'{DR.shown_name(ob)}' cannot be driven as a vessel: select an imported model")
    DR.still(scene)
    sh = VS.add(scene, [ob])
    h = VS.hull(scene, sh)
    k = kind_named(preset) or (nearest(h.length, h.beam) if h is not None else None)
    if k is None:
        return True
    k = at_size(k, h.length) if h is not None else k
    can = VK.ship(k)
    sh.kind = k.key if k.key in VK.BY_KEY else k.base
    sh.roll_period = min(max(k.roll_setting, 5.0), 25.0)
    sh.turn_radius, sh.top_speed, sh.spin = can.turn_radius, k.top, can.spin
    return True


def preset_for(scene, ob, preset: str = "") -> str:
    if kind_named(preset) is not None:
        return preset
    sh = vessel_of(scene, ob)
    k = VK.BY_KEY.get(sh.kind) if sh is not None else None
    if k is None or not V.drivable([k]):
        h = VS.hull(scene, sh) if sh is not None else None
        k = nearest(h.length, h.beam) if h is not None else V.drivable()[0]
    return k.name


# ------------------------------------------------------------------------------------------------ what drive.py asks

def model(item, drive) -> V.Vessel:
    """For ``drive.MODELS``: her kind at her own length."""
    scene = item.id_data
    h = _hull(scene, item)
    name = preset_for(scene, item.thing, drive.preset)
    k = kind_named(name)
    key = (k, round(h.length, 3))
    got = _MODELS.get(key)
    if got is None:
        if len(_MODELS) > 60:
            _MODELS.clear()
        got = _MODELS[key] = V.Vessel(at_size(k, h.length))
    return got


class Water(D.Surface):
    """For ``drive.SURFACES``: the sea she sails on – level, with its current and wind."""

    def __init__(self, scene, _item=None):
        from . import vessel_motion as VM
        h = VM.hull(scene)
        if h is None:
            raise ValueError(NO_SEA)
        self.z = float(h["water"])
        self._flow, self._wind = VS.current(scene), wind(scene)

    def height(self, x, y):
        return np.full(np.shape(x), self.z)

    def flow(self, x, y, t):
        return self._flow

    def wind(self, x, y, t):
        return self._wind


class Flat:
    """The water as the ground that ``ops_drive.Tool`` draws on."""

    def __init__(self, z: float):
        self.z = self.floor = float(z)

    def ray(self, _origin, _direction):
        return self.z

    def under(self, P, _z):
        n = len(np.asarray(P))
        return np.full(n, self.z), np.zeros(n, int)


def drawn_on(scene, ob, item=None):
    """(``Flat``, where a new line starts) when what is drawn is a vessel's way, else None."""
    if (DR.read(item).kind if item is not None else DR.says_kind(scene, ob)) != KIND:
        return None
    z = Water(scene).z
    return Flat(z), (*VS.start_of(scene, vessel_of(scene, ob)), z)


def wind(scene) -> tuple:
    """(x, y) m/s: the wind of an ocean type or of Weather & time. Calm and Rough without a weather blow her nowhere."""
    from ..core import sea as sea_core
    from . import surroundings
    s = scene.fresing
    if surroundings.sea_spec(s) is None and not (s.sea_state == "WIND" and surroundings._weather_on(s)):
        return 0.0, 0.0
    bft, toward = surroundings.sea_wind(s)
    w, a = sea_core.bft_to_ms(bft), math.radians(toward)
    return w * math.cos(a), w * math.sin(a)


def measures(scene, item, ob):
    """For ``drive.MEASURES``: a vessel goes by her pivot at the water, her bow in front, and floats (no gap under her)."""
    sh = vessel_of(scene, ob)
    if sh is None:
        return None
    if item is None:
        from . import build                              # (a crane on her deck still drives over the ground when it is asked to)
        root = build.model_root_of(ob)
        if root is None or str(root.get(build.PROP_UID, root.name)) != sh.m_root:
            return None
    elif DR.read(item).kind != KIND:
        return None
    h = VS.hull(scene, sh)
    if h is None:
        return None
    ahead = model(item, DR.read(item)).x_ref if item is not None else (0.5 - VT.PIVOT) * h.length
    d = Vector((math.cos(h.psi), math.sin(h.psi), 0.0))
    W = ob.matrix_world.inverted_safe()
    R = Matrix(DR._axes(ob.matrix_world)[0].tolist()).transposed()
    return {"kind": KIND, "front": R @ d, "ref": W @ (h.mid + d * ahead), "foot": (h.length / 2.0, h.beam / 2.0), "gap": 0.0}


def made_from(item) -> tuple:
    """For ``drive.MADE_FROM``: what else her way hangs on."""
    try:
        if DR.read(item).kind != KIND:
            return ()
    except ValueError:
        return ()
    scene = item.id_data
    sh = vessel_of(scene, item.thing)
    h = VS.hull(scene, sh) if sh is not None else None
    if h is None:
        return ("no vessel",)
    r = [round(float(v), 4) for v in (h.length, h.beam, *VS.current(scene), *wind(scene))]
    return (sh.kind, *r)


def new(scene, ob, drive) -> None:
    """For ``drive.NEW``: a path drawn for a vessel. It starts at her pivot when it was begun on her."""
    make(scene, ob, drive.preset)
    drive.preset = preset_for(scene, ob, drive.preset)
    h = VS.hull(scene, vessel_of(scene, ob))
    p = next((q for q in drive.pieces if q.kind == "drive"), None)
    if h is None or p is None or p.closed:
        return
    at = np.array(VS.start_of(scene, vessel_of(scene, ob)))
    if h.inside(*p.points[0]) <= 1.0 and np.hypot(*(p.points[1] - at)) > 0.25 * h.length:
        P = np.array(p.points, float)
        P[0] = at
        p.points = P


def speed(scene, ob, drive) -> float:
    """For ``drive.SPEEDS``: her usual speed."""
    return kind_named(preset_for(scene, ob, drive.preset)).cruise * VT.KNOT


def problem(scene, item) -> str:
    """For ``drive.PROBLEMS``."""
    from . import vessel_motion as VM
    if scene.fresing.background not in VM.KINDS:
        return f"'{item.name}': {NO_SEA[0].lower()}{NO_SEA[1:]}"
    if not scene.fresing.vessel.enabled:
        return f"Vessel motion is off, so '{item.name}' cannot sail: switch it on in 5 Scene & Render > Vessel motion"
    if vessel_of(scene, item.thing) is None:
        return f"'{DR.shown_name(item.thing)}' is no vessel any more: pick a vessel under 'Drives as' again"
    return ""


# ------------------------------------------------------------------------------------------------- her way in the film

def film(scene):
    """The animation that is built now, else the built or the picked one."""
    from . import animation
    a = scene.fresing.animations.get(animation.BUILDS[-1]) if animation.BUILDS else None
    return a if a is not None else VS._film(scene)


def _drives(scene, anims) -> list:
    """[(animation, step, its drive, her vessel)] of the Drive steps that move a vessel, as time goes."""
    if not len(scene.fresing.drives) or not len(scene.fresing.vessel.ships):
        return []
    out, who = [], {}
    for a in anims:
        for b in sorted((b for b in a.blocks if b.enabled and b.kind == "DRIVE" and b.drive), key=lambda b: b.start):
            if b.drive not in who:
                item = DR.get(scene, b.drive)
                who[b.drive] = item, ship_of(scene, item) if item is not None else None
            item, sh = who[b.drive]
            if sh is not None:
                out.append((a, b, item, sh))
    return out


def steps(scene, sh=None) -> list:
    """[(step, its drive)] of the film's steps that move ``sh`` (None: any vessel)."""
    a = film(scene)
    return [(b, item) for _a, b, item, s in _drives(scene, [a] if a is not None else []) if sh is None or s.uid == sh.uid]


def driven(sh) -> bool:
    """The film drives ``sh``: its Drive steps count, not a line of her own."""
    from . import vessel_tow
    scene = sh.id_data
    return bool(len(scene.fresing.drives)) and bool(steps(scene, sh) or vessel_tow.steps(scene, sh))


class Part:
    """One Drive step of hers: ``f0`` its first frame, ``track`` the drive's, ``way`` her middle in the sea's coordinates."""

    def __init__(self, f0: int, item, model_, track, sea):
        self.f0, self.name, self.model, self.track = f0, item.name, model_, track
        w = V.sailed(model_, track)
        ox, oy = sea
        self.way = replace(w, x=w.x - ox, y=w.y - oy, px=w.px - ox, py=w.py - oy)
        push = M.pushing(DR.read(item), track)                       # task 0843c: her bow held by what she pushes on
        self.push = push if push.any() else None

    @property
    def f1(self) -> int:
        return self.f0 + len(self.track) - 1


class Way:
    """Her way through the film, as a ``core.vessel_track.Trip`` for those who ask ``vessel_sail.trip`` (times = the sea's
    seconds, frame / fps)."""
    tight: list = []
    curves: list = []

    def __init__(self, parts: list, fps: float, current: tuple):
        self.parts, self.fps, self.current = parts, float(fps), current
        self.t0 = 1.0 / self.fps
        self.notes = []
        for p, q in zip(parts, [*parts[1:], None]):
            u = math.hypot(float(p.way.ug[-1]), float(p.way.vg[-1]))
            if u > WAY_ON and (q is None or q.f0 > p.f1 + 1):
                self.notes.append(f"'{p.name}' ends while she still makes {VT._kn(u)}: she stops there at once")

    @property
    def seconds(self) -> float:
        return max(self.parts[-1].f1 / self.fps - self.t0, 0.0)

    @property
    def length(self) -> float:
        return float(sum(np.hypot(np.diff(p.way.px), np.diff(p.way.py)).sum() for p in self.parts))

    @property
    def fastest(self) -> float:
        """m/s through the water."""
        return max(float(np.hypot(p.way.u, p.way.v).max()) for p in self.parts)

    def line(self, middle: bool = False) -> np.ndarray:
        return np.concatenate([np.column_stack([p.way.x, p.way.y] if middle else [p.way.px, p.way.py]) for p in self.parts])

    def track(self, times) -> VT.Track:
        t = np.atleast_1d(np.asarray(times, float)).ravel()
        f = t * self.fps
        out = {k: np.zeros(len(t)) for k in ("x", "y", "psi", "ug", "vg", "u", "v", "r", "px", "py", "s", "off")}
        starts = np.array([p.f0 for p in self.parts], float)
        which = np.clip(np.searchsorted(starts, f + 1e-6, side="right") - 1, 0, None)
        gone = 0.0
        for i, p in enumerate(self.parts):
            m, w = which == i, p.way
            g, n = f[m] - p.f0, np.arange(len(w.x), dtype=float)
            for k in ("x", "y", "psi", "px", "py", "s", "off"):
                out[k][m] = np.interp(g, n, getattr(w, k))
            out["s"][m] += gone
            gone += float(w.s[-1])
            goes = (g > -1e-6) & (g < n[-1] - 1e-6)
            for k in ("u", "v", "r", "ug", "vg"):
                out[k][m] = np.where(goes, np.interp(g, n, getattr(w, k)), 0.0)
            c, q = np.cos(out["psi"][m]), np.sin(out["psi"][m])       # lying still, the current runs past her
            cx, cy = self.current
            out["u"][m] = np.where(goes, out["u"][m], -(cx * c + cy * q))
            out["v"][m] = np.where(goes, out["v"][m], -(cy * c - cx * q))
        out["psi"][:] = np.unwrap(out["psi"])
        return VT.Track(t, out["x"], out["y"], out["psi"], out["u"], out["v"], out["r"], out["ug"], out["vg"], out["px"], out["py"],
                        out["s"], np.full(len(t), math.nan), out["off"])

    def pushing(self, times) -> np.ndarray | None:
        """0 … 1 at every time: how much her bow is held by what she pushes on (None: she never pushes). Past a drive's end she
        still lies there."""
        if all(p.push is None for p in self.parts):
            return None
        f = np.atleast_1d(np.asarray(times, float)).ravel() * self.fps
        out = np.zeros(len(f))
        for p in self.parts:
            on = f >= p.f0 - 1e-6
            out[on] = np.interp(f[on] - p.f0, np.arange(len(p.way.x), dtype=float), p.push) if p.push is not None else 0.0
        return out

    def before(self, first: float, seconds: float, step: float = 0.2):
        k = int(math.ceil(max(min(float(seconds), 86400.0), 0.0) / step))
        return self.track(float(first) - step * np.arange(k, 0, -1)) if k else None


def key(scene, sh) -> str:
    """What her way in the film was made from, as text; "" when the film does not drive her."""
    got = steps(scene, sh)
    if not got:
        from . import vessel_tow
        return vessel_tow.key(scene, sh)
    from . import animation
    a = film(scene)
    fps = animation.fps_of(a)
    rows = [[animation.frame_of(a, b.start), [str(q) for q in DR._made_from(item, fps)]] for b, item in got]
    ox, oy = VS._sea_place(scene)
    return "drive:" + hashlib.md5(json.dumps([rows, round(ox, 4), round(oy, 4)]).encode()).hexdigest()


def trip(scene, sh) -> tuple | None:
    """For ``vessel_sail.trip``: (her ``Way``, "") | (None, why not), or None when the film does not drive her."""
    k = key(scene, sh)
    if not k:
        return None
    got = _TRIPS.get(k)
    if got is None and k.startswith("tow:"):
        from . import vessel_tow
        got = _TRIPS[k] = vessel_tow.way(scene, sh)
    if got is None:
        from . import animation
        a = film(scene)
        fps = animation.fps_of(a)
        parts, why = [], ""
        for b, item in steps(scene, sh):
            try:
                if DR.problem(scene, item, b.drive):
                    continue                                    # (Build names the step and says why)
                m = DR.model_of(item)
                parts.append(Part(animation.frame_of(a, b.start), item, m, DR.track_of(scene, item, fps), VS._sea_place(scene)))
            except (ValueError, RuntimeError) as exc:
                why = str(exc)
        got = (Way(parts, fps, VS.current(scene)), "") if parts else (None, why)
        if len(_TRIPS) > 60:
            _TRIPS.clear()
        _TRIPS[k] = got
    if got[0] is None:
        return None, f"'{sh.name}' stays where she lies: {got[1]}" if got[1] else ""
    return got


# ------------------------------------------------------------------------------------- her propellers and her wake

def _in_any(scene) -> list:
    """The driven vessels, those of the film first."""
    a = film(scene)
    anims = ([a] if a is not None else []) + [q for q in scene.fresing.animations if a is None or q.name != a.name]
    out = []
    for q in anims:
        for _a, _b, item, sh in _drives(scene, [q]):
            if all(sh.uid != x.uid for x, _i in out):
                out.append((sh, item))
        if out:
            break
    return out


def carrier(scene) -> tuple:
    """(vessel, one of her drives) that has the sea's one wake and streams: in the film's Drive steps, else in another
    animation's. Of several the one with Vessel at work's thrusters, then the scene's own, then the first. (None, None): none is
    driven."""
    got = _in_any(scene)
    if len(got) > 1:
        on = _with_thrusters(scene)
        got.sort(key=lambda q: (q[0].uid not in on, not q[0].own))
    return got[0] if got else (None, None)


def _with_thrusters(scene) -> set:
    from . import vessel_work
    out = set()
    for r in vessel_work.rows(scene):
        j = scene.fresing.joints.get(r.joint)
        sh = vessel_of(scene, j.frame if j is not None else None)
        if sh is not None:
            out.add(sh.uid)
    return out


def sea_key(scene) -> dict | None:
    """What of a driven vessel the sea is built with (``vessel_work.sea_key``), or None."""
    sh, item = carrier(scene)
    if sh is None:
        return None
    try:
        name = DR.model_of(item).vessel.name
    except ValueError:
        return None
    return {"of": sh.uid, "as": name}


def frame(scene):
    """For ``vessel_work.layout``: (her middle x, y in the scene, where her bow points, half her length, half her beam), or None."""
    sh, _item = carrier(scene)
    h = VS.hull(scene, sh) if sh is not None else None
    if h is None:
        return None
    long, wide = h.box if sh.auto_size else (h.length, h.beam)     # (``h.length``: never below the smallest hull the motion knows)
    return h.mid.x, h.mid.y, h.psi, long / 2.0, wide / 2.0


def own_thrusters(scene) -> list:
    """The propellers of her kind, as ``vessel_work.layout`` stores them ([kind, ahead, to port, diameter, depth]): for a vessel
    whose model has none in Vessel at work."""
    _sh, item = carrier(scene)
    try:
        k = DR.model_of(item).vessel if item is not None else None
    except ValueError:
        k = None
    if k is None:
        return []
    return [[t if t in VW.KINDS else "SHAFT", round(u, 3), round(v, 3), round(d, 2), round(k.draught, 2)]
            for t, u, v, d in V.places(k)][:VW.MAX_THRUSTERS]


def _with(m: V.Vessel, ths, hl: float, hb: float) -> V.Vessel:
    """The same vessel with the thrusters the model really has."""
    def kw(t):
        return VK.DISC_KW[t.kind] * math.pi / 4.0 * t.dia ** 2 if t.dia > 0.0 else 500.0
    return V.Vessel(replace(m.vessel, thrusters=tuple(
        VK.Thruster(t.kind, max(-1.0, min(1.0, t.u / hl)), max(-1.0, min(1.0, t.v / hb)), min(max(kw(t), 1.0), VK.STRONGEST)) for t in ths)))


def commands(scene, f_end: int, fps: float, lay: dict) -> list | None:
    """A ``vessel_work.Command`` for the frames 1 … ``f_end`` of the film that drives the vessel with the wake, or None."""
    sh, _item = carrier(scene)
    if sh is None or not driven(sh):
        return None
    way, _why = trip(scene, sh) or (None, "")
    if way is None:
        return None
    from . import vessel_work
    ths = [VW.Thruster(*t) for t in lay.get("thrusters", ())]
    hers = not vessel_work.rows(scene) or sh.uid in _with_thrusters(scene)
    n, k = max(int(f_end), 1), len(ths)
    ahead, loads = np.zeros(n + 1), np.zeros((n + 1, k))
    jets = np.tile([VW.rest_jet(t.kind) for t in ths], (n + 1, 1)) if k else np.zeros((n + 1, 0))
    down = 1.0 / (FADE * fps)
    at = 1                                                              # the next frame to fill
    for p, q in zip(way.parts, [*way.parts[1:], None]):
        a, b = max(p.f0, 1), min(p.f1, n, q.f0 - 1 if q is not None else n)
        for f in range(at, min(a, n + 1)):
            loads[f], jets[f] = np.maximum(loads[f - 1] - down, 0.0), jets[f - 1]
        if b < a:
            at = max(at, min(a, n + 1))
            continue
        ahead[a:b + 1] = np.maximum(p.track.u[a - p.f0:b - p.f0 + 1], 0.0) / VT.KNOT
        if k and hers:
            m = _with(p.model, ths, float(lay["hl"]), float(lay["hb"]))
            L, J = V.propellers(m, p.track, None if a <= 1 else (loads[a - 1], jets[a - 1]))
            loads[a:b + 1], jets[a:b + 1] = L[a - p.f0:b - p.f0 + 1], J[a - p.f0:b - p.f0 + 1]
        at = b + 1
    for f in range(at, n + 1):
        loads[f], jets[f] = np.maximum(loads[f - 1] - down, 0.0), jets[f - 1]
    return [VW.Command(float(u), x, y) for u, x, y in zip(ahead[1:], loads[1:].tolist(), jets[1:].tolist())]


def knots(scene) -> float:
    """The fastest the vessel with the wake goes (kn): how far the white water along a hull reaches."""
    _sh, item = carrier(scene)
    try:
        return DR.model_of(item).vessel.top if item is not None else 0.0
    except ValueError:
        return 0.0


def wake_track(scene, frames, seconds):
    """For ``wake.TRACKS``: her way in the sea's coordinates."""
    from ..core import wake
    sh, _item = carrier(scene)
    if sh is None or not driven(sh):
        return None
    way, _why = trip(scene, sh) or (None, "")
    if way is None:
        return None
    w = way.track(seconds)
    return wake.track(seconds, w.x, w.y, w.psi, current=way.current)


def before_build(scene) -> None:
    """The sea has what a driven vessel needs of it (her wake, her propellers' streams) before the film is keyed."""
    from . import surroundings
    s = scene.fresing
    from . import vessel_tow
    vessel_tow.refresh(scene)
    if surroundings.wanted(s) and carrier(scene)[0] is not None:
        surroundings.ensure(scene, s)


def said(scene) -> list[str]:
    """What Build says once about the driven vessels."""
    film_ = {sh.uid: sh for _a, _b, _i, sh in _drives(scene, [film(scene)] if film(scene) is not None else [])}
    if not film_:
        return []
    from . import vessel_work
    out = []
    mine, _item = carrier(scene)
    others = [f"'{sh.name}'" for uid, sh in film_.items() if uid != mine.uid]
    if others:
        out.append(f"The sea shows the wake of one vessel: '{mine.name}' has it, {' and '.join(others)} "
                   f"{'sail' if len(others) > 1 else 'sails'} without")
    lined = [sh for sh in film_.values() if sh.sails and len(sh.points) > 1]
    out += [f"'{sh.name}' has a line of her own and a Drive step: in this animation the Drive step counts" for sh in lined]
    a = film(scene)
    if any(b.kind == "VESSEL" and b.enabled and VW.effective_mode(vessel_work.block_setting(b)) != "STILL" for b in a.blocks):
        out.append(f"'{mine.name}' is driven, so her propellers follow the drive: the Vessel at work steps do nothing here")
    return out


# --------------------------------------------------------------------------------------------------- driving her live

def goes_along(scene, ob) -> dict:
    """{name: object} of everything that moves when she is driven: her models and what stands on her."""
    from . import ground_drag as GD
    sh = vessel_of(scene, ob)
    if sh is None:
        return GD.members(scene, [ob])
    who = VS.assign(scene)
    return GD.members(scene, [o for o in (scene.objects.get(n) for n, uid in who.items() if uid == sh.uid) if o is not None])


class Afloat:
    """What moves in the view while she is driven (``drive_live``): the empties of her rig, so all that stands on her comes along and
    she goes on rolling in the waves. ``live.rec.state`` is her pivot."""
    drawn = False

    def __init__(self, live):
        self.live, self.scene = live, live.scene
        self.sh = vessel_of(live.scene, live.ob).uid
        sh = VS.ship(self.scene, self.sh)
        h = self.h = VS.hull(self.scene, sh)
        self.off = h.pivot - h.mid
        self.rows = []                                         # (empty, which way of writing, which axis, a number, sign, value)
        for role in VS._roles(sh):
            for node, _order, ch in VS._nodes(role, h):
                ob = bpy.data.objects.get(VS._name(sh, node))
                if ob is not None:
                    self.rows += [(ob, *path, const, sign, src) for path, (const, sign, src) in zip(VS.PATHS, ch) if src in ("x", "y", "q")]
        self.was = [getattr(r[0], r[1])[r[2]] for r in self.rows]
        if not self.rows:
            raise RuntimeError(f"Vessel motion is off, so '{sh.name}' cannot sail: switch it on in 5 Scene & Render > Vessel motion")

    def put(self, x: float, y: float, q: float) -> None:
        v = {"x": x, "y": y, "q": q}
        for ob, path, i, const, sign, src in self.rows:
            getattr(ob, path)[i] = const + sign * v[src]
        for ob in {r[0] for r in self.rows}:
            ob.update_tag(refresh={"OBJECT"})

    def place(self) -> tuple:
        s = self.live.rec.state
        x, y = V.middle(self.live.model, s.x, s.y, s.heading)
        a = s.heading - self.h.psi
        c, q = math.cos(a), math.sin(a)
        return x + c * self.off.x - q * self.off.y, y + q * self.off.x + c * self.off.y, s.heading - math.pi

    def show(self, _world, _basis) -> None:
        self.put(*self.place())

    def posed(self) -> None:
        pass

    def home(self) -> None:
        for (ob, path, i, *_rest), v in zip(self.rows, self.was):
            getattr(ob, path)[i] = v
            ob.update_tag(refresh={"OBJECT"})

    def close(self) -> None:
        pass


def start(live) -> tuple:
    """Where a new drive of hers begins: (state, the water's height)."""
    sh = vessel_of(live.scene, live.ob)
    h = VS.hull(live.scene, sh)
    x, y = V.pivot(live.model, h.mid.x, h.mid.y, h.psi)
    return live.model.start(x, y, h.psi), float(h.mid.z)


# ------------------------------------------------------------------------------------------------------ hooked in

@bpy.app.handlers.persistent
def _on_load(_d=None):
    _TRIPS.clear()
    know()


def register() -> None:
    from . import drive_live, wake
    know()
    DR.MODELS[KIND], DR.SURFACES[KIND], DR.NEW[KIND], DR.SPEEDS[KIND], DR.PROBLEMS[KIND] = model, Water, new, speed, problem
    DR.CARRIED.add(KIND)
    DR.BEFORE[KIND] = make
    for lst, fn in ((DR.MEASURES, measures), (DR.MADE_FROM, made_from), (wake.TRACKS, wake_track)):
        if fn not in lst:
            lst.append(fn)
    drive_live.MOVERS[KIND] = (goes_along, Afloat, start, preset_for)
    if _on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load)


def unregister() -> None:
    from . import drive_live, wake
    for d in (DR.MODELS, DR.SURFACES, DR.NEW, DR.SPEEDS, DR.PROBLEMS, DR.BEFORE, drive_live.MOVERS):
        d.pop(KIND, None)
    DR.CARRIED.discard(KIND)
    for lst, fn in ((DR.MEASURES, measures), (DR.MADE_FROM, made_from), (wake.TRACKS, wake_track)):
        if fn in lst:
            lst.remove(fn)
    if _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)


# ------------------------------------------------------------------------------- the tour's and the PC check's scene

TEST_ANIM = "She sails round"
TEST_WAY = ((60.0, 0.0), (120.0, 30.0))         # m from where she lies
TEST_KN = 12.0


def set_up_test(scene, root) -> dict:
    """The thrusters test model, a workboat with two azimuths and a bow thruster, sails a line in a bend. -> her drive and the
    animation; nothing is built."""
    from . import animation, vessel_work
    vessel_work.set_up_test_model(scene)
    scene.fresing.vessel_work.mode = "STILL"
    sh = VS.add(scene, [root], "Workboat")
    x, y = VS.start_of(scene, sh)
    item = DR.add(scene, root, [(x, y), *((x + a, y + b) for a, b in TEST_WAY)], kind=KIND, preset=VK.BY_KEY["CTV"].name)
    item.speed = TEST_KN * VT.KNOT
    a = scene.fresing.animations.add()
    a.name, a.fps, a.tail = TEST_ANIM, "25", 1.0
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    a, b = DR.add_step(scene, item)
    animation.resolve_times(a)
    return {"drive": item, "animation": a, "step": b, "ship": sh}


def test_check(scene) -> dict:
    """The built film read from Blender's own frames: how far her pivot is from the plan at the worst of 9 frames (m), how far she went,
    how far her propellers turn from one frame to the next in the middle of it (degrees), her fastest (kn), how fast the wake's channel says (kn)."""
    from . import joints
    item = DR.active(scene)
    sh = ship_of(scene, item)
    root = DR.thing_of(scene, item)
    b, _item = steps(scene, sh)[0]
    from . import animation
    f0, tr = animation.frame_of(film(scene), b.start), DR.track_of(scene, item, animation.fps_of(film(scene)))
    from . import vessel_motion
    with vessel_motion.at_rest(scene):
        bpy.context.view_layer.update()
        own = root.matrix_world.inverted_safe() @ Vector((*VS.start_of(scene, sh), VS.hull(scene, sh).mid.z))
    keep, off, knots_, turned, mid = scene.frame_current, 0.0, 0.0, [], len(tr) // 2
    names = [r.joint for r in scene.fresing.vessel_work.thrusters if r.kind != "TUNNEL"]
    try:
        for i in np.linspace(0, len(tr) - 1, 9).astype(int).tolist():
            scene.frame_set(f0 + i)
            p = root.matrix_world @ own
            off = max(off, math.hypot(p.x - tr.x[i], p.y - tr.y[i]))
            knots_ = max(knots_, float(scene.get(VW.prop("ahead"), 0.0)))
        for f in (mid, mid + 1):
            scene.frame_set(f0 + f)
            turned.append([joints.get_value(scene.fresing.joints[n]) for n in names])
    finally:
        scene.frame_set(keep)
    return {"off": off, "metres": float(np.hypot(np.diff(tr.x), np.diff(tr.y)).sum()), "seconds": tr.seconds,
            "turned": math.degrees(np.abs(np.subtract(*turned)).min()) if names else 0.0,
            "knots": float(np.hypot(tr.u, tr.v).max()) / VT.KNOT, "wake": knots_}
