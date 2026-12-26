"""Sales in one click (task 0517, user tests S4, S5, S7, V6, V7) – the parts without Blender.

* ``BROCHURES``: the brochure presets – a weather (or a studio light look) and a camera at a pleasing three-quarter
  view, fitted to the whole model; ``brochure_settings`` = the scene settings one sets.
* ``weather_world``: a saved scene's world (``states.settings_json`` of ``WORLD_KEYS``) with another weather – a
  picture in each weather goes into the queue without changing the open project.
* ``ral_looks``: a paint scheme's looks from typed RAL numbers; ``ral_words`` = what the field shows beside it.
* ``use_lines``: what Use on a saved scene sets, line by line.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, replace

from . import place_sun, ral, weather

SKY_BACKGROUNDS = weather.SKY_BACKGROUNDS


@dataclass(frozen=True)
class Brochure:
    id: str
    label: str
    tip: str
    number: int                       # the enum number (never change one; a new preset gets the next free)
    weather: str = ""                 # a weather preset of core/weather.py ("" = weather off, a studio look)
    look: str = ""                    # a light look of core/studio.py (studio presets)
    changes: dict = field(default_factory=dict)      # weather values that differ from the preset
    direction: tuple = (1.0, -1.6, 0.45)             # from the model towards the camera (cameras.VIEWS' sense)
    lens: float = 50.0


BROCHURES = {b.id: b for b in (
    Brochure("MORNING_MIST", "Morning mist", "Soft early light through a thin sea mist, the machine seen from the "
             "front left and a little low: calm and atmospheric", 1, weather="SEA_MIST",
             changes=dict(hour=8.0, mist=0.45, visibility=4000.0), direction=(-1.0, -1.7, 0.30)),
    Brochure("NIGHT_PARK", "Night in the park", "Late evening in the dark: the moon, floodlights on the deck or the "
             "quay, a damp sheen; seen from the front right", 2, weather="NIGHT_SHIFT", direction=(1.0, -1.6, 0.35)),
    Brochure("CLEAR_NOON", "Clear noon", "A clear sky at noon, sharp short shadows, the whole machine seen from a "
             "little above the front right", 3, weather="CLEAR_DAY", changes=dict(hour=12.0),
             direction=(1.0, -1.5, 0.70)),
    Brochure("OVERCAST_STUDIO", "Overcast studio", "The product studio: soft light on a light grey background with "
             "a soft shadow – the weather off; seen from the front left", 4, look="PRODUCT",
             direction=(-1.0, -1.6, 0.45), lens=70.0),
)}
BROCHURE_ORDER = ("MORNING_MIST", "NIGHT_PARK", "CLEAR_NOON", "OVERCAST_STUDIO")


def brochure_items() -> list:
    return [(k, BROCHURES[k].label, BROCHURES[k].tip, BROCHURES[k].number) for k in BROCHURE_ORDER]


VIEW_DEPTH = 0.4      # the haze between the camera and the model dims it by at most this much (e^-0.4 = 67 % seen)
MIST_DEPTH = 0.5      # the low mist the same, measured at the surface (it thins out upwards)
VIEW_DISTANCE = 2.5   # a fitted three-quarter camera stands about this many times the model's size away


def brochure_weather(bid: str, base: weather.State | None = None, size: float | None = None) -> weather.State | None:
    """The weather a brochure preset sets (None: weather off). ``size`` = the model's size in metres (its box's
    diagonal): mist and haze are thinned so a big model (a ship 150 m long, the camera ~400 m away) still shows –
    the preset's numbers suit a machine of a few metres and drowned a ship in white."""
    b = BROCHURES[bid]
    if not b.weather:
        return None
    from dataclasses import replace
    st = replace(weather.preset(b.weather, base), **b.changes)
    if size and size > 0:
        km = VIEW_DISTANCE * size / 1000.0
        st = replace(st, visibility=max(st.visibility, 3.912 * km * 1000.0 / VIEW_DEPTH),
                     mist=min(st.mist, MIST_DEPTH / (weather.MIST_KM * km)))
    return st


def brochure_preset_name(bid: str) -> str:
    """The weather panel's Preset after a brochure: the preset's own name, 'CUSTOM' when the brochure changed it."""
    b = BROCHURES[bid]
    if not b.weather:
        return ""
    return "CUSTOM" if b.changes else b.weather


def brochure_settings(bid: str, background: str) -> dict:
    """The scene settings (``scene.fresing`` names) a brochure sets besides the weather and the camera: a weather
    preset needs a background with a sky (a studio, a hall or a photo becomes the plain sky; sea, deck, quay stay)."""
    b = BROCHURES[bid]
    if b.look:
        return {}                      # the light look sets its own (studio.look_settings)
    out = {"light_strength": 1.0, "exposure": 0.0}
    if background not in SKY_BACKGROUNDS:
        out["background"] = "SKY"
    return out


def brochure_words(bid: str, fitted: float | None) -> str:
    b = BROCHURES[bid]
    text = f"Brochure picture: {b.label}"
    if fitted is not None:
        text += " – the whole model in the picture"
    return text + ". Now Make > Picture (or F12)"


# ---------------------------------------------------------------------------------------------------------------
# V6: a picture in each weather
# ---------------------------------------------------------------------------------------------------------------

def weather_world(world_json: str, preset: str) -> str:
    """The world of a saved scene (json of ``states.WORLD_KEYS``) with the weather ``preset`` on – what the
    project's own weather does not set (north, date, latitude, wind direction, spray, flag, vessel speed) is kept.
    A background without a sky (studio, hall, plain colour, photo) becomes the plain sky: the weather would not show."""
    try:
        data = json.loads(world_json or "{}")
    except ValueError:
        data = {}
    old = data.get("weather") if isinstance(data.get("weather"), dict) else {}
    base_kw = {k: old[k] for k in weather.State.__dataclass_fields__ if k in old and k not in ("bow_az", "real")}
    try:
        base = weather.State(**base_kw)
    except TypeError:
        base = weather.State()
    real = place_sun.from_settings(old)                      # task 0863e: a real place and date
    if real is not None:
        st = weather.preset(preset, replace(base, real=real, hour=float(old.get("real_hour", base.hour))))
        old = {**old, "real_hour": st.hour}
        st = replace(st, hour=base.hour)
    else:
        st = weather.preset(preset, base)
    new = dict(old)
    new.update({k: getattr(st, k) for k in weather.State.__dataclass_fields__ if k not in ("bow_az", "real")})
    new["enabled"] = True
    new["preset"] = preset
    data["weather"] = new
    if data.get("background") not in SKY_BACKGROUNDS:
        data["background"] = "SKY"
    return json.dumps(data)


def weather_shot_name(preset: str) -> str:
    return f"Queue weather {weather.PRESETS[preset][0]}"


# ---------------------------------------------------------------------------------------------------------------
# S5: a paint scheme from RAL numbers
# ---------------------------------------------------------------------------------------------------------------

def ral_words(text: str) -> str:
    """What the field shows beside a typed number: 'RAL 5015 Sky blue', 'not a RAL Classic number', '' (empty)."""
    t = (text or "").strip()
    if not t:
        return ""
    found = ral.lookup(t)
    if found is None:
        return "not a RAL Classic number"
    return f"RAL {found[0]} {found[1]}"


def ral_looks(groups, codes: dict) -> tuple[list, list]:
    """A scheme's looks from typed RAL numbers. ``groups``: (name, material, colour, key) of every group, in order;
    ``codes``: group name -> the typed text. Returns ([(group, material, colour, key)], [problems]): a group with no
    number keeps its colour, a number that is not RAL Classic is a problem (nothing is saved then)."""
    looks, bad = [], []
    for name, material, colour, key in groups:
        text = (codes.get(name) or "").strip()
        if text:
            found = ral.lookup(text)
            if found is None:
                bad.append(f"{name}: '{text}' is not a RAL Classic number")
            else:
                colour = f"RAL {found[0]}"
        looks.append((name, material, colour, key))
    return looks, bad


# ---------------------------------------------------------------------------------------------------------------
# V7: what Use sets
# ---------------------------------------------------------------------------------------------------------------

def _same(v: str) -> str:
    return "as saved" if v == "__current__" else (v or "left as it is")


def use_lines(scheme: str, pose: str, visibility: str, picture: str, weather_words: str, xview: str = "",
              cuts: int = 0) -> list[str]:
    """Every line of 'Use sets:' under the scene's camera (owner's pick V7: 'Picture: HD, Final · Weather: clear ·
    Colours / Pose / Visibility: as saved')."""
    out = []
    if picture:
        out.append(f"Picture: {picture}")
    if weather_words:
        out.append(f"Background, weather: {weather_words}")
    trio = (_same(scheme), _same(pose), _same(visibility))
    if len(set(trio)) == 1:
        out.append(f"Colours / Pose / Visibility: {trio[0]}")
    else:
        out += [f"Colours: {trio[0]}", f"Pose: {trio[1]}", f"Visibility: {trio[2]}"]
    if xview:
        out.append(f"Exploded view: {xview}")
    if cuts:
        out.append(f"Cuts: {cuts} on")
    return out
