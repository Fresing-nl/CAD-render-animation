"""The sea's ocean type and controls in a project (task 0402): ``scene.fresing.sea`` (``props.FRSea``) and the four
settings it shares with the older sea (``sea_moving``, ``sea_foam``, ``sea_clarity``, ``sea_depth`` on scene.fresing).

Type Custom = the older project's sea (``sea_state``: Calm / Rough / From the wind), drawn exactly as before:
:func:`spec` gives None. Any other type: :func:`spec` = ``core.sea_types.spec_of`` of the saved values, the one thing
``surroundings.sea_spec`` asks. Picking a type writes all its values at once (no update per value) and builds the sea
once; only the sea's own objects are built again (``surroundings.ensure``'s sea-only path, point 6).
"""

from __future__ import annotations

import contextlib
import functools
import os

import bpy

from ..core import sea as sea_core
from ..core import sea_types as T
from ..core import units_text as ut

_QUIET = [0]


@contextlib.contextmanager
def quiet():
    """Inside it the sea's update callbacks do nothing (values are written as a set)."""
    _QUIET[0] += 1
    try:
        yield
    finally:
        _QUIET[0] -= 1


def values(scene) -> dict:
    """Every control's value of the scene (``core.sea_types.DEFAULTS``' keys)."""
    s = scene.fresing
    sea = s.sea
    out = {}
    for k in T.DEFAULTS:
        out[k] = getattr(s, k) if k in T.SHARED else getattr(sea, k)
    out["seed"] = int(out["seed"])
    return out


def set_values(scene, vals: dict) -> None:
    """Writes values without their update callbacks (the caller builds the sea once afterwards)."""
    s = scene.fresing
    with quiet():
        for k, v in vals.items():
            if k not in T.DEFAULTS:
                continue
            if k in T.SHARED:           # (today's settings: their own update would build the sea each time)
                s[k] = bool(v) if isinstance(T.DEFAULTS[k], bool) else float(v)
            else:
                setattr(s.sea, k, v)


NEW_TYPE = "NORTH_SEA"          # task 0702 (0663): the ocean type a new project's sea starts on


def _in_background() -> bool:      # (a test sets the app's window case with monkeypatch)
    return bool(bpy.app.background)


@bpy.app.handlers.persistent
def new_project(_filepath=None, *_args) -> int:
    """Task 0702 (study 0663): a new project's sea is an ocean type (North Sea), not Custom – "the sea of older
    projects". Only an unsaved file in the app's window whose scenes were never saved by the app (no ``fr_format``) and
    still have the plain Custom sea; the app's own projects made in the background (test tour, PC check, demo) and
    every opened project keep theirs. Nothing is built: the sea is drawn once Background is set to a sea. Returns how
    many scenes it set (load_post, and once after the app's start)."""
    if bpy.data.filepath or _in_background():
        return 0
    n = 0
    for sc in bpy.data.scenes:
        s = getattr(sc, "fresing", None)
        if s is None or sc.library is not None or sc.get("fr_format") is not None:
            continue
        if s.sea.type != T.CUSTOM or s.background in ("SEA", "DECK", "QUAY"):
            continue
        with quiet():
            s.sea.type = NEW_TYPE
            live, s.live_update = s.live_update, False      # (its update would work out the sky at every new project)
            try:
                s.sea_floor = True               # task 0805: a new project has the detailed ocean floor
            finally:
                s.live_update = live
        set_values(sc, T.type_values(NEW_TYPE))
        n += 1
    return n


def spec(scene_or_settings):
    """The ``core.sea.Spec`` the scene's sea is drawn from, or None for type Custom (today's sea)."""
    s = getattr(scene_or_settings, "fresing", scene_or_settings)
    sea = getattr(s, "sea", None)
    if sea is None or sea.type == T.CUSTOM:
        return None
    v = values(s.id_data)
    return _spec(sea.type, tuple(sorted(v.items())), _bow(s.id_data))


def _bow(scene) -> float:
    """The bow's scene azimuth (``surroundings.bow_az``; 180 = -x, the types' own frame)."""
    from . import surroundings
    try:
        return float(surroundings.bow_az(scene))
    except Exception:              # (an older project being read)
        return 180.0


@functools.lru_cache(maxsize=32)
def _spec(type_id: str, items: tuple, bow_az: float = 180.0):
    """The type's Spec, turned so its "Waves from" is seen from the bow wherever the bow points (task 0403: the types'
    directions are written for a bow at -x, azimuth 180)."""
    return sea_core.turned(T.spec_of(dict(items), T.colours_of(type_id)), float(bow_az) - 180.0)


def title(scene) -> str:
    """"North Sea", "North Sea (changed)", or Custom's "Calm" / "Rough" / "From the wind"."""
    sea = scene.fresing.sea
    if sea.type == T.CUSTOM:
        return _custom_title(scene)
    return T.title(sea.type, values(scene))


def _custom_title(scene) -> str:
    st = scene.fresing.sea_state
    return {"CALM": "Calm", "ROUGH": "Rough", "WIND": "From the wind"}.get(st, st.title())


def short(scene) -> str:
    """A short line for other panels (Vessel motion): "North Sea (changed) · Hs 2.0 m" or "Calm"."""
    if scene.fresing.sea.type == T.CUSTOM:
        return _custom_title(scene)
    sp = spec(scene)
    return f"{title(scene)} · Hs {ut.m(sea_core.hs_total(sp), 1)}"


def state_line(scene) -> str:
    """The sea state's name with its Hs and period (task 0531, owner's pick O1): an ocean type's WMO sea state
    ("Rough – Hs 2.5–4 m, Tp 8 s", ``core.sea.sea_state_words``); the older sea's Calm / Rough / From the wind with the
    Hs and Tp of the wind sea it draws ("Calm – Hs 0.4 m, Tp 3 s")."""
    s = scene.fresing
    if s.sea.type != T.CUSTOM:
        return sea_core.sea_state_words(state_code(s.sea))
    from . import surroundings
    hs, tp, _gamma = sea_core.wind_sea(surroundings.sea_wind(s)[0])
    return f"{_custom_title(scene)} – {sea_core.hs_tp_words(hs, tp)}"


# ---- update callbacks (props.FRSea) -----------------------------------------------------------------------------

def _refresh(scene, context, depth_was=None) -> None:
    """The sea built again for its new numbers (task 0554: ``world.apply_sea`` – the world's own nodes stay, and the
    sea's objects get the new numbers in place, ``surroundings._sea_values``); the re-bakes it causes as one pass."""
    from . import rebake, world
    s = scene.fresing
    from . import maker_coast
    coast = maker_coast.current(scene)                  # task 0874: a beach goes on into the sea bed, whatever ocean is picked
    if coast is not None and depth_was is not None:
        with quiet():
            s.sea_depth = max(1.0, coast.edge_depth + coast.sea_level)
    if not s.live_update:
        return
    with rebake.gathered():
        try:
            world.apply_sea(scene, s)
        except Exception as exc:  # never break the UI over a preview update
            print("Fresing Render: background update failed:", exc)
        if depth_was is not None and abs(depth_was - s.sea_depth) > 1e-6 and len(s.cables):
            from . import paths_sea
            paths_sea.water_changed(scene)          # the seabed moves: a cable into the sea lies on it again


def apply_type(scene, type_id: str, context=None) -> None:
    """Picks an ocean type: its values, then the sea built once. Custom: only the sea built again (today's)."""
    sea = scene.fresing.sea
    depth_was = float(scene.fresing.sea_depth)
    with quiet():
        sea.type = type_id
        if type_id != T.CUSTOM:
            set_values(scene, T.type_values(type_id))
    _refresh(scene, context or bpy.context, depth_was)


def reset(scene, context=None) -> None:
    """The type's own values again (no more "changed")."""
    if scene.fresing.sea.type != T.CUSTOM:
        apply_type(scene, scene.fresing.sea.type, context)


def type_changed(self, context) -> None:
    if _QUIET[0]:
        return
    apply_type(self.id_data, self.type, context)


def value_changed(self, context) -> None:
    if _QUIET[0] or self.type == T.CUSTOM:
        return
    _refresh(self.id_data, context)


def typed(self, key: str, value: float) -> None:
    """Hs or Tp typed (task 0554; get / set settings, ``props._sea_typed``): kept, and typing Hs sets "How rough" to
    the wind that gives such a sea over the fetch (the sea state follows by itself); then the sea's numbers in place."""
    if abs(float(self.get(key, T.DEFAULTS[key])) - value) <= 0.0 and key in self:
        return
    self[key] = value
    if _QUIET[0] or self.type == T.CUSTOM:
        return
    if key == "hs":
        self["beaufort"] = T.beaufort_for(value, self.fetch)      # (stored directly: no update of its own)
    _refresh(self.id_data, bpy.context)


def wind_changed(self, context) -> None:
    """How rough / fetch: the wind sea's Hs, Tp and groups from the wind (the app's own spectrum)."""
    if _QUIET[0] or self.type == T.CUSTOM:
        return
    set_values(self.id_data, T.from_wind(self.beaufort, self.fetch))
    _refresh(self.id_data, context)


def state_code(self) -> int:
    if self.type == T.CUSTOM:
        return 0
    return sea_core.sea_state_code(sea_core.hs_total(spec(self.id_data)))


def set_state_code(self, code) -> None:
    """A WMO sea state typed: the whole sea's Hs to the middle of its range (the swells kept), a usual Tp, the wind
    that gives such a sea."""
    if self.type == T.CUSTOM:
        return
    scene = self.id_data
    want = T.from_sea_state(int(code), self.fetch)
    swells2 = float(self.swell_hs) ** 2 + float(self.swell2_hs) ** 2
    hs = max(want["hs"] ** 2 - swells2, 0.0) ** 0.5
    if hs <= 0.0 and want["hs"] > 0.0:
        hs = 0.05
    set_values(scene, {"hs": round(hs, 4), "tp": want["tp"] if hs >= 0.5 else sea_core.tp_typical(hs),
                       "beaufort": want["beaufort"]})
    _refresh(scene, bpy.context)


# ---- presets (the Locations kind "Sea presets") -----------------------------------------------------------------

KIND = "sea_presets"


def presets() -> list:
    """[(key, name, path, Loc)] of every Sea presets folder."""
    from . import locations
    return locations.items(KIND, (T.EXT,))


def save_preset(scene, name: str, where: str = "") -> str:
    """Writes the scene's sea as ``<name>.frsea`` into the first Sea presets folder you can write to (or ``where``);
    the path. Raises OSError / ValueError with a plain message."""
    from . import locations
    from ..core import locations as L
    name = (name or "").strip()
    if not name:
        raise ValueError("Give the preset a name")
    bad = L._bad_name(name)
    if bad:
        raise ValueError(bad)
    folder = where or locations.save_folder(KIND)
    if not folder:
        raise ValueError(locations.no_folder_text(KIND))
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name + T.EXT)
    text = T.preset_text(scene.fresing.sea.type, values(scene), name)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)
    locations.made(folder)
    return path


def load_preset(scene, path: str, context=None) -> list:
    """Puts a preset file's sea into the scene (its type, then its values); the notes about what was left out."""
    with open(path, encoding="utf-8") as f:
        tid, vals, notes = T.read_preset(f.read())
    depth_was = float(scene.fresing.sea_depth)
    with quiet():
        scene.fresing.sea.type = tid
        if tid != T.CUSTOM:
            base = T.type_values(tid)
            base.update(vals)
            vals = base
        set_values(scene, vals)
    _refresh(scene, context or bpy.context, depth_was)
    return notes
