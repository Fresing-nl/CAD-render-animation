"""Vehicle presets in Blender (task 0847b): save a vehicle's set-up, use one on another model; and the all-terrain cranes of the
Lifting plan on their own wheels ("Ready for the road").

* **A preset** is ``core/vehicle_presets.py``'s file (``.frvehicle``) in a Vehicles folder (Fresing Settings > Locations: Mine,
  Department, Company, set-ups), or one the app brings (``data/vehicles``; made by ``tools/make_vehicle_presets.py``). A new file there is in
  the list by itself.
* **Use**: ``look`` reads the model and matches it, ``use`` makes the text for it and sets it up (``vehicle_rig.set_up``). What the
  match is not sure about is asked in a window (``ops_vehicle_presets``); ``use`` alone takes nothing for granted: a question without
  an answer = that part is not there.
* **Speeds** (``speeds`` in the text, m/s): the fields of "On a drive"; read by ``core.drive_car.from_rig``.
* **Steering modes** (``steering`` in the text: ``{"mode", "road", "crab"}``): "ROAD" = only the first axles steer, "SITE" = all of them,
  and it can crab. Another mode makes the joints again.
"""

from __future__ import annotations

import math
import os

import numpy as np

from ..core import vehicle_find as F
from ..core import vehicle_presets as P
from ..core import vehicle_rig as V
from . import vehicle_rig as VR

KIND = "vehicles"
BROUGHT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "vehicles")
MOVED = 5e-4                    # m: a part this far off the preset's place or size has its points read anew
TRAVEL = 0.10                   # m a crane's axle goes up and down (its struts; not published, chosen here)
ROAD, SITE = "ROAD", "SITE"
MODES = {ROAD: "On the road", SITE: "On site"}


# ------------------------------------------------------------------------------------------------ the list

def presets() -> list:
    """[(name, path, where it is from)]: the app's own first, then every Vehicles folder's."""
    out = []
    if os.path.isdir(BROUGHT):
        for f in sorted(os.listdir(BROUGHT)):
            if f.endswith(P.EXT):
                out.append((f[:-len(P.EXT)], os.path.join(BROUGHT, f), "Fresing Render"))
    from . import locations
    return out + [(name, path, loc.badge) for _key, name, path, loc in locations.items(KIND, (P.EXT,))]


def load(path: str) -> P.Preset:
    """RuntimeError in words."""
    try:
        with open(path, encoding="utf-8") as f:
            return P.read(f.read())
    except P.PresetError as exc:
        raise RuntimeError(str(exc)) from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise RuntimeError(f"The vehicle preset '{os.path.basename(path)}' cannot be opened") from exc


def preset_of(rig, name: str) -> P.Preset:
    if not VR.is_made(rig):
        raise RuntimeError("Set the vehicle up first: press Set it up")
    if VR.is_stale(rig):
        raise RuntimeError("Something was changed: press Set it up again, then save it")
    names = {VR._uid(o): VR._name(o) for o in VR.parts_below(rig.top)} if rig.top is not None else {}
    try:
        return P.make(VR.spec(rig), names, name)
    except P.PresetError as exc:
        raise RuntimeError(str(exc)) from exc


def save(rig, name: str, where: str = "") -> str:
    """Writes the vehicle as ``<name>.frvehicle`` into the first Vehicles folder you can write to (or ``where``); the path."""
    from ..core import locations as L
    from . import locations
    name = (name or "").strip()
    if not name:
        raise RuntimeError("Give the preset a name")
    bad = L._bad_name(name)
    if bad:
        raise RuntimeError(bad)
    text = P.text(preset_of(rig, name))
    folder = where or locations.save_folder(KIND)
    if not folder:
        raise RuntimeError(locations.no_folder_text(KIND))
    path = os.path.join(folder, name + P.EXT)
    try:
        os.makedirs(folder, exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, path)
    except OSError as exc:
        raise RuntimeError(f"The preset could not be saved in {folder}: {exc.strerror or exc}") from exc
    locations.made(folder)
    return path


# ------------------------------------------------------------------------------------------------ on this model

class Look:
    """A preset held against a model: what ``use`` needs, and the questions."""

    def __init__(self, preset, top, parts, T, match, frame):
        self.preset, self.top, self.parts, self.T, self.match, self.frame = preset, top, parts, T, match, frame
        self.names = {p.key: p.name for p in parts}


def target(scene, objs: list):
    """The vehicle a preset goes on: the clicked parts' own, else the one picked in the list, else the only model."""
    from . import build
    obs = [o for o in objs if o is not None and o.get(build.PROP_KIND) in build.MODEL_KINDS]
    if obs:
        p = obs[0]
        while p is not None:
            if VR.of_top(scene, p) is not None:
                return p
            p = build.logical_parent(p)
        return VR.best_top(obs[0])
    rig = VR.active(scene)
    if rig is not None and rig.top is not None:
        return rig.top
    roots = build.model_roots(scene)
    if len(roots) == 1:
        return roots[0]
    raise RuntimeError("Click a part of the vehicle first: there is more than one model" if roots else "Import the vehicle first")


def look(top, preset: P.Preset) -> Look:
    parts, trees, T = VR.read(top)
    found = F.look(parts, trees)
    m = P.match(preset, [(p.key, p.name, p.lo, p.hi) for p in found.ps])
    if len(m.gone) + len(m.asks) >= len(preset.parts) or len(m.ids) < 2 and not m.asks:
        raise RuntimeError(f"'{preset.name}' does not fit this model: none of its parts look alike. Use Set up a vehicle…: it finds the "
                           "wheels by itself")
    return Look(preset, top, parts, T, m, found.frame @ m.turn)


def use(scene, lk: Look, answers: dict | None = None):
    """Set the preset up on the model: (the rig, [what is worth knowing, in words]). ``answers``: the preset's part -> the
    model's ("" = not there). RuntimeError in words: then nothing was changed."""
    ids = dict(lk.match.ids)
    taken = set(ids.values())
    for k, v in (answers or {}).items():
        if v and k in lk.preset.parts and v not in taken:
            ids[k] = v
            taken.add(v)
    try:
        sp, notes = P.apply(lk.preset, ids)
    except P.PresetError as exc:
        raise RuntimeError(str(exc)) from exc
    found = F.again(lk.parts, lk.frame, [])
    by = {p.key: p for p in found.ps}
    moved = {n for k, n in ids.items() if np.abs(np.array([*by[n].lo, *by[n].hi]) - lk.preset.parts[k]["box"]).max() > MOVED}
    lost = [set(V._all_parts(a["sides"][s])) != {ids.get(k) for k in V._all_parts(b["sides"][s])}
            for a, b in zip(sp["axles"], lk.preset.spec["axles"]) for s in V.sides_of(a)]
    k = 0
    for i, a in enumerate(sp["axles"]):
        beam = {q for lst in (a.get("beam") or {}).values() for q in lst}
        for s in V.sides_of(a):
            d = a["sides"][s]
            if set(d["wheel"]["parts"]) & moved or lost[k]:
                F.measure_wheel(found, d["wheel"])
            if (V._all_parts(d) | beam) & moved or lost[k]:
                F.read_points(found, sp, i, s)
            k += 1
        if set((a.get("beam") or {}).get("track_rod") or []) & moved:
            F.use_parts(found, sp, i, "", "track_rod", list(a["beam"]["track_rod"]))
    sw = sp.get("steering_wheel")
    if sw and set(sw["parts"]) & moved:
        F.use_parts(found, sp, 0, "", "steering_wheel", list(sw["parts"]))
    sp["frame"] = [float(x) for x in (np.linalg.inv(lk.T) @ lk.frame).ravel()]
    notes += V.soften(sp)
    rig = VR.of_top(scene, lk.top)
    sp["name"] = rig.name if rig is not None else VR._name(lk.top)
    return VR.set_up(scene, lk.top, sp, rig=rig), notes


# ------------------------------------------------------------------------------------------------ speeds, crab

def _keep(rig, what: str, value) -> None:
    """Into both texts: it changes no joint, so no "Set it up again"."""
    for name in ("data", "made"):
        if getattr(rig, name):
            sp = VR._load(getattr(rig, name))
            sp[what] = value
            setattr(rig, name, VR._text(sp))


def _speed(what: str, scale: float):
    def get(rig) -> float:
        sp = VR.spec(rig)
        return P.speeds_of(sp)[what] * scale if sp["axles"] else 0.0

    def set_(rig, value: float) -> None:
        old = VR.spec(rig).get("speeds") or {}
        _keep(rig, "speeds", P._speeds(dict(old, **{what: float(value) / scale})))
        from . import vehicle_ride
        vehicle_ride._changed(rig)
    return get, set_


get_top, set_top = _speed("top", 3.6)
get_back, set_back = _speed("back", 3.6)
get_acc, set_acc = _speed("acc", 1.0)
get_dec, set_dec = _speed("dec", 1.0)


def get_crab(rig) -> float:
    return abs(float(VR.draft(rig).get("crab") or 0.0))


def set_crab(rig, value: float) -> None:
    sp = VR.draft(rig)
    if value > 1e-4:
        sp["crab"] = float(value)
    else:
        sp.pop("crab", None)
    if isinstance(sp.get("steering"), dict) and value > 1e-4:
        sp["steering"]["crab"] = float(value)
    VR.write(rig, sp)


def all_steer(spec: dict) -> bool:
    on = [i for i, a in enumerate(spec["axles"]) if V.sides_of(a)]
    return len(on) > 1 and V.steered(spec) == on


# ------------------------------------------------------------------------------------------------ steering modes, the cranes

def mode_of(spec: dict) -> str:
    """"ROAD" / "SITE", or "" for a vehicle that has no such modes."""
    m = spec.get("steering")
    return str(m.get("mode") or "") if isinstance(m, dict) and m.get("mode") in MODES else ""


def with_mode(spec: dict, mode: str) -> dict:
    """The text (a changed copy) steering as ``mode`` says; its speeds with it."""
    from ..lifting_model import classes as C
    sp = VR._load(VR._text(spec))
    st = dict(sp["steering"], mode=mode)
    sp["steering"] = st
    for i, a in enumerate(sp["axles"]):
        a["steered"] = mode == SITE or i < int(st["road"])
    sp.pop("crab", None)
    if mode == SITE:
        sp["crab"] = float(st["crab"])
    top = C.ROAD_TOP if mode == ROAD else C.SITE_TOP
    sp["speeds"] = dict(P.speeds_of(sp), top=top / 3.6, back=C.BACKWARDS / 3.6)
    return sp


def set_mode(scene, rig, mode: str) -> None:
    sp = VR.spec(rig)
    if not mode_of(sp):
        raise RuntimeError(f"'{rig.name}' has one way to steer: tick the axles that steer in its set-up")
    if mode == mode_of(sp):
        return
    if VR.is_stale(rig):
        raise RuntimeError("Something was changed: press Set it up again first")
    VR.set_up(scene, rig.top, with_mode(sp, mode), rig=rig)


def crane_of(scene, top):
    """The Lifting plan's crane this object is the root of, or None."""
    from . import lifting
    return lifting.crane_of_root(scene, top) if top is not None else None


def road_layout(crane):
    """The layout of an all-terrain crane (built in, or made from numbers); None for any other kind."""
    from . import lifting
    lay = lifting._layout(crane)
    from ..lifting_model import classes as C
    return lay if lay is not None and isinstance(lay.c, C.Mobile) else None


def crane_now(scene):
    """The all-terrain crane picked in the Lifting plan; none there: the one that is the vehicle picked in the list."""
    from . import lifting
    c = lifting.active_crane(scene)
    if c is not None and road_layout(c) is not None:
        return c
    rig = VR.active(scene)
    c = crane_of(scene, rig.top) if rig is not None else None
    return c if c is not None and road_layout(c) is not None else None


def crane_spec(crane, lay=None) -> dict:
    """An all-terrain crane's text, from its class: nothing has to be found or clicked."""
    from ..lifting_model import classes as C
    lay = lay or road_layout(crane)
    if lay is None:
        raise RuntimeError(f"{crane.name} is no all-terrain crane")
    st = C.steering(lay)
    parts, _trees, T = VR.read(crane.root)
    R = T[:3, :3] / np.linalg.norm(T[:3, :3], axis=0)
    frame = np.eye(4)
    frame[:3, :3], frame[:3, 3] = R, (T @ np.array([st["axles"][0] / 1000.0, 0.0, 0.0, 1.0]))[:3]
    found = F.again(parts, frame, [])
    named = {n: [p for p in found.ps if P.plain(p.name).startswith(n.lower())] for n in ("TYRE", "WHEEL RIM", "STEERED AXLE")}
    r = float(lay.c.wheel_r) / 1000.0
    sp = {"format": V.FORMAT, "name": crane.name, "frame": [float(x) for x in (np.linalg.inv(T) @ frame).ravel()],
          "max_steer": math.radians(st["most"]), "ride": {"class": "CRANE"}, "axles": [],
          "steering": {"mode": ROAD, "road": st["road"], "crab": math.radians(st["crab"])}}
    for i, x in enumerate(st["axles"]):
        x = (x - st["axles"][0]) / 1000.0
        beam = [p.key for p in named["STEERED AXLE"] if abs(p.c[0] - x) < 0.5 * r]
        a = {"name": f"Axle {i + 1}", "steered": True, "suspension": V.RIGID if beam else V.SIMPLE, "travel": [-TRAVEL, TRAVEL],
             "sides": {}}
        if beam:
            a["beam"] = {"parts": beam}
        for s in ("L", "R"):
            on = [p for n in ("TYRE", "WHEEL RIM") for p in named[n] if abs(p.c[0] - x) < 0.5 * r and p.c[1] * V.SIDES[s] > 0]
            if not on:
                raise RuntimeError(f"{crane.name}: a wheel of axle {i + 1} is not in the model")
            d = {"parts": [p.key for p in on], "at": [x, float(on[0].c[1]), r], "r": r, "w": float(on[0].size[1]), "axis": [0.0, 1.0, 0.0]}
            F.measure_wheel(found, d)
            a["sides"][s] = {"wheel": d, "points": {}}
        sp["axles"].append(a)
    return with_mode(sp, ROAD)


def why_not_ready(scene, crane) -> str:
    """Why Ready for the road cannot be pressed now ('' = it can)."""
    from . import animation
    if crane.root is None:
        return f"The model of {crane.name} is no longer in the project"
    if animation.has_keys(scene):
        return "An animation is built: stop it first"
    if any(ld.rig_state == "HUNG" and ld.hung_on == crane.name for ld in scene.fresing.lifting.loads):
        return f"A load hangs on {crane.name}: set it down first"
    return ""


def ready(scene, crane, mode: str = ROAD):
    """Legs in, boom down on its rest, hook tied to its bumper, on its wheels and steering as on the road (``mode`` "": as it steers now; on
    its wheels for the first time: as on site). Returns the rig."""
    from . import lifting
    lay = road_layout(crane)
    if lay is None:
        raise RuntimeError(f"{crane.name} is no all-terrain crane")
    why = why_not_ready(scene, crane)
    if why:
        raise RuntimeError(why)
    name = crane.name
    rig = VR.of_top(scene, crane.root)
    if rig is None or not VR.is_made(rig):
        rig = VR.set_up(scene, crane.root, with_mode(crane_spec(crane, lay), mode or SITE), name=name, rig=rig)
    elif mode and mode_of(VR.spec(rig)) not in ("", mode):
        rig = VR.set_up(scene, crane.root, with_mode(VR.spec(rig), mode), rig=rig)
    uid = rig.uid
    crane = lifting.crane_named(scene, name)
    if not lifting.apply_pose(scene, crane, "Travel"):
        lifting.set_values(scene, crane, {j: 0.0 for j in lifting.values(scene, crane)})
    from . import hook_tie                       # task 0847f: its hook never swings loose in front of the cab
    hook_tie.tie(scene, lifting.crane_named(scene, name))
    rig = VR.by_uid(scene, uid)
    for key, j in VR.joints_of(scene, rig).items():
        if not j.follows and not key.endswith(".roll"):
            VR.joints.set_value(j, 0.0)
    VR.joints._update(scene)
    return rig
