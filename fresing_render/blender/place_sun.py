"""The real sun for a place and a date (task 0863e): 5 Scene & Render > Background & surroundings > Real sun for this place.

The place, the date, the clock and north are ``scene.fresing.weather.real_…``; the sums are ``core/place_sun.py`` (on
``core/geo.py`` and ``core/sun.py``), the panel's row is ``ui_place_sun.py``. **The sky is Weather & time's**: it already has the sun's colour and strength, dusk,
the night, the floodlights and the camera's exposure. While a real sun is on, ``weather.state()`` carries it
(``State.real``), so every reader of the weather's channels follows. Its clock and its north are settings of their own:
unticked, Weather & time is as it was. The tick switches Weather & time on when it was off, and off again
(``real_took_on``), unless the weather was used for itself meanwhile.

**Nothing here reaches the network**: a pasted link is only read, never opened.

For 0863c (a real place in the Outdoor tab): ``set_place(scene, lat, lon)``, then ``scene.fresing.weather.real_sun = True``;
that terrain's +y is true north, so ``real_north`` stays 90. For 0863h (real weather): ``core.place_sun.from_settings(w)``
-> the moment, ``.moment(hour)`` in UTC.
"""

from __future__ import annotations

import functools
import math
from datetime import date

import bpy
import numpy as np

from ..core import geo
from ..core import place_sun as core
from ..core import weather as weather_core
from . import drive_view as V

STATE: dict = {"said": ""}            # a clock time that could not be read (this session only)
SEA_BY_WIND = ("SEA", "DECK", "QUAY")


# --------------------------------------------------------------------------------------------------------- the settings

def settings(scene):
    return scene.fresing.weather


def active(scene):
    """The ``RealSun`` that lights the scene now; None: the tick is off, no place yet, or no sky is seen."""
    from . import weather
    return core.from_settings(settings(scene)) if weather.sky_on(scene) else None


class _quiet:
    """Settings written inside it do not run their updates."""

    def __init__(self, w):
        self.w = w

    def __enter__(self):
        self.had = bool(self.w.get("_busy"))
        self.w["_busy"] = True

    def __exit__(self, *_exc):
        if not self.had and "_busy" in self.w:
            del self.w["_busy"]


def changed(scene, *, month_changed=False) -> None:
    """The tick, the place, the date or the clock changed."""
    from . import weather
    w = settings(scene)
    STATE["said"] = ""
    if w.real_sun and not w.is_property_set("real_year"):      # the first time: today
        d = date.today()
        with _quiet(w):
            w.real_day, w.real_month, w.real_year = d.day, str(d.month), d.year
        month_changed = True
    if month_changed:
        from . import maker_extras
        maker_extras.follow_month(scene)
    if core.from_settings(w) is None:
        if not w.real_sun and w.real_took_on:
            w.real_took_on = False
            w.enabled = False                                   # (its own update takes the sky away)
        elif not w.real_sun:
            _follow(scene)
    elif not w.enabled:
        _weather_on(scene)
    else:
        _follow(scene)


def north_changed(scene) -> None:
    s = scene.fresing
    _follow(scene, whole=s.background in SEA_BY_WIND and s.sea_state == "WIND")    # the waves run with the wind's compass


def _weather_on(scene) -> None:
    """Weather & time switched on for its sky: clear or overcast as the project's sky is, nothing falls, and without what
    its own first tick does (that turns north so the old sun stays where it was)."""
    w = settings(scene)
    started = bool(w.get("fr_started"))
    if not started:
        with _quiet(w):
            w.clouds = 1.0 if scene.fresing.sky_weather == "OVERCAST" else 0.0
        w["fr_started"] = True
    w.enabled = True
    w.real_took_on = True
    if not started:
        del w["fr_started"]


def _follow(scene, whole: bool = False) -> None:
    """The sky follows. Only the sun moved: its channels and the lamps, not the world made anew (at 25,000 parts Blender
    needs over a second for that)."""
    from . import weather, weather_sky
    if not weather.enabled(scene):
        return
    st = weather.state(scene)
    weather.write_channels(scene, weather.channels(scene, st))
    tree = scene.world.node_tree if scene.world is not None else None
    if whole or not weather.sky_on(scene) or tree is None or tree.nodes.get("wx sky") is None:
        weather._rebuild_world(scene)
    elif scene.fresing.live_update:
        weather_sky.apply(scene, st, "sky")
        if scene.get("fr_lamps_here"):
            from . import lamps
            lamps.after_weather(scene)


def end(w) -> None:
    """The tick off without its update: Weather & time was switched off, or got a weather with an hour of its own."""
    with _quiet(w):
        w.real_sun = False
        w.real_took_on = False


def put(w, st) -> None:
    """``weather.put_state``: the real sun of a weather state ``st`` into the settings (its hour and north too)."""
    real = st.real
    if real is None:
        if core.from_settings(w) is not None:
            end(w)
        return
    old_month = w.real_month
    with _quiet(w):
        w.real_known, w.real_lat, w.real_lon = True, real.lat, real.lon
        w.real_year, w.real_month, w.real_day = real.year, str(real.month), real.day
        w.real_zone, w.real_offset = real.zone, real.offset if real.zone == "OTHER" else w.real_offset
        w.real_hour, w.real_north = st.hour, st.north
        w.real_sun = True
    if w.real_month != old_month:
        from . import maker_extras
        maker_extras.follow_month(w.id_data)


def set_place(scene, lat: float, lon: float) -> None:
    """The sun of this place. The clock is the one the place most likely has; one the user picked stays as long as the
    app would propose the same for both places."""
    w = settings(scene)
    lat, lon = round(float(lat), 5), round(float(lon), 5)
    was = core.zone_for(w.real_lat, w.real_lon) if w.real_known else None
    got = core.zone_for(lat, lon)
    with _quiet(w):
        w.real_lat, w.real_lon, w.real_known = lat, lon, True
        w.real_place = geo.in_words(lat, lon)
        if got != was:
            w.real_zone = got[0]
            if got[0] == "OTHER":
                w.real_offset = got[1]
    changed(scene)


@functools.lru_cache(maxsize=16)
def _read(text: str):
    return geo.read_place(text)


def typed(scene) -> None:
    """Something was typed or pasted under Place: read, or left there with the reason under it (``question``)."""
    w = settings(scene)
    text = w.real_place.strip()
    if text:
        got = _read(text)
        if got.status == "ok":
            set_place(scene, got.lat, got.lon)
    elif w.real_known:                                          # emptied: the place it has stays
        with _quiet(w):
            w.real_place = place_words(w)


def place_words(w) -> str:
    return geo.in_words(round(w.real_lat, 5), round(w.real_lon, 5))


def question(w):
    """The ``geo.Reading`` of a text under Place that is no place yet ("ask" or "no"); None = nothing to say."""
    text = w.real_place.strip()
    if not text or w.real_known and text == place_words(w):
        return None
    got = _read(text)
    return got if got.status != "ok" else None


def typed_clock(w, key: str, text: str) -> None:
    try:
        hour = core.read_clock(text)
    except ValueError as exc:
        STATE["said"] = str(exc)
        return
    STATE["said"] = ""
    setattr(w, key, hour)


def film_run(scene):
    """The clock of the whole film (``core.Run``) when its tick is on, else None."""
    w = settings(scene)
    real = core.from_settings(w)
    return real.run(w.real_hour, w.real_to_hour) if real is not None and w.real_film else None


# --------------------------------------------------------------------------------------------- buttons of ui_place_sun

class FRESING_OT_sun_place(bpy.types.Operator):
    """Takes this reading of the two numbers: which one is the latitude (north or south)"""
    bl_idname = "fresing.sun_place"
    bl_label = "This place"
    bl_options = {"UNDO", "INTERNAL"}

    choice: bpy.props.IntProperty(default=0, min=0, max=1, options={"HIDDEN"},
                                  description="Which of the two readings: 0 = latitude first")

    def execute(self, context):
        ask = question(settings(context.scene))
        if ask is None or self.choice >= len(ask.choices):
            return {"CANCELLED"}
        set_place(context.scene, *ask.choices[self.choice])
        return {"FINISHED"}


class FRESING_OT_sun_north(bpy.types.Operator):
    """Turns north to this side of the machine: the sun and the wind's compass turn along"""
    bl_idname = "fresing.sun_north"
    bl_label = "North to this side"
    bl_options = {"UNDO", "INTERNAL"}

    angle: bpy.props.FloatProperty(default=90.0, options={"HIDDEN"},
                                   description="Where north is: degrees around the machine, 90 = behind it")

    def execute(self, context):
        settings(context.scene).real_north = self.angle
        return {"FINISHED"}


# --------------------------------------------------------------------------------------- the north arrow in the 3D view

def arrow_line(scene, north: float) -> V.Line:
    """The arrow on the ground, from beside the machine outwards; its N is the dot to take hold of."""
    from . import logic
    mn, mx = (np.asarray(v, float) for v in logic.cached_bounds(scene))
    r = max(0.5 * float(np.hypot(*(mx - mn)[:2])), 0.25)
    a = math.radians(north)
    d, n = np.array((math.cos(a), math.sin(a), 0.0)), np.array((-math.sin(a), math.cos(a), 0.0))
    c = np.array((*(0.5 * (mn + mx))[:2], mn[2] + 0.01 * r))
    tail, tip = c + d * 1.15 * r, c + d * 1.75 * r
    back = tip - d * 0.16 * r
    way = np.array((tail, tip, back + n * 0.08 * r, tip, back - n * 0.08 * r))
    line = V.Line(key="north", way=way, breaks=(2,), title="North", heads=False)
    line.dots = [V.Dot(("north",), "point", tuple(float(x) for x in tip), 1.0, "N", "North")]
    line.north, line.middle = north, c
    return line


class _Turn(V.Work):
    name = "Turn north"

    def __init__(self, scene, line):
        self.scene, self.line, self.hide = scene, line, False

    def ground(self, origin, direction):
        z = float(self.line.middle[2])
        if abs(direction[2]) < 1e-6 or (z - origin[2]) / direction[2] <= 0.0:
            return None
        return tuple(float(x) for x in origin + direction * ((z - origin[2]) / direction[2]))

    def move(self, dot, at):
        x, y = at[0] - self.line.middle[0], at[1] - self.line.middle[1]
        if math.hypot(x, y) > 1e-6:
            self.line = arrow_line(self.scene, float(round(math.degrees(math.atan2(y, x)))))
        return self.line.dots[0]

    def add(self, row):                       # pressed on its shaft: the same as on its N
        return self.line.dots[0]

    def delete(self, dot):
        self.hide, self.name = True, "Hide the north arrow"

    def keep(self, context):
        w = settings(self.scene)
        if self.hide:
            w.real_arrow = False
        else:
            w.real_north = self.line.north


class North(V.Source):
    def shown(self, context):
        scene = context.scene
        w = settings(scene)
        if not w.real_sun or not w.real_arrow or active(scene) is None:
            return []
        return [arrow_line(scene, float(w.real_north))]

    def work(self, context, line):
        return _Turn(context.scene, line)

    def words(self, context, line, dot, row):
        from dataclasses import replace

        from . import weather
        st = replace(weather.state(context.scene), north=line.north)
        if st.real is None:
            return []
        el, bearing = weather_core.sun_of(st)
        side = weather_core.to_scene_az(bearing, st.north)
        where = ("right", "back right", "back", "back left", "left", "front left", "front", "front right")[
            int(math.floor(side / 45.0 + 0.5)) % 8]
        return [f"North: {line.north:.0f}°", f"The sun comes from the {where}" if el > 0.0 else "The sun is down",
                "Drag: turn north · X: hide the arrow"]

    def menu(self, layout, context, line, dot, row):
        for text, angle in (("North behind the machine", 90.0), ("North to the right", 0.0), ("North in front", -90.0),
                            ("North to the left", 180.0)):
            layout.operator("fresing.sun_north", text=text).angle = angle


SOURCE = North()
CLASSES = (FRESING_OT_sun_place, FRESING_OT_sun_north)


@bpy.app.handlers.persistent
def _forget(_d=None):
    STATE["said"] = ""


def register():
    if SOURCE not in V.SOURCES:
        V.SOURCES.append(SOURCE)
    if _forget not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_forget)


def unregister():
    if SOURCE in V.SOURCES:
        V.SOURCES.remove(SOURCE)
    if _forget in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_forget)


# ----------------------------------------------------------------------------------- the same check for tour and PC check

def set_up_example(scene) -> None:
    """Rotterdam's harbour on 21 June 2027, a film from 14:00 to 23:30 (test tour, PC check)."""
    w = settings(scene)
    w.real_sun = True
    w.real_place = "https://www.openstreetmap.org/#map=14/51.9500/4.1300"
    w.real_day, w.real_month, w.real_year = 21, "6", 2027
    w.real_clock = "14:00"
    w.real_film, w.real_to_clock = True, "23:30"
