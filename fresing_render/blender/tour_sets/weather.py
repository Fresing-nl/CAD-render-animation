"""Test tour set "weather": Weather and time of day – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

from ..tour import (  # noqa: F401
    Build, LOOK, _animation, _camera, _channel, _check, _look, _points_of, _shot, _update, find, frame_for, stop,
    tour_set)


def _roots(scene):
    from .. import build
    return build.model_roots(scene)


WEATHER_ANIM = "Weather changes"
SUN_ANIM = "Afternoon to night, Rotterdam"          # task 0863e: the real sun, its clock along the film

# task 0299: the new presets, each a saved scene of the quay (stop id, preset)
WEATHER_PRESET_STOPS = (("wx_sunrise", "SUNRISE"), ("wx_sunset", "SUNSET"), ("wx_mist", "SEA_MIST"),
                        ("wx_hail", "HAIL"), ("wx_heat", "HOT_CALM"))

STORM_SHOT = "Storm coming"

# task 0837b: the ship of the stop "Another ship" (what differs from the green scheme)
SHIP = {"house_at": "AFT", "length": 90.0, "helideck": True, "crane_n": "ONE", "edge": "BULWARK", "funnels": "RAKED",
        "name": "OLVANDRIS"}

# where Go shows the thunderstorm: its set flash (Change to puts it at 80 % of the 4 s change: 3.2 s) in 4 s + 1 s tail
STORM_AT = 3.2 / 5.0


@tour_set("weather", "Weather and time of day", "test_crane_a.step", added="0.2.88", changed="0.2.756", order=520)
def build_weather(b: Build):
    """The weather lesson's steps first (``lessons/weather.py``, task 0299: Weather & time on, a preset, Change to
    Thunderstorm at the playhead), then the tour's own scenes."""
    from .. import lesson, weather
    from ..lessons import weather as wx_lesson
    sc, s = b.scene, b.s
    lesson.run(sc, "weather")
    s.weather.real_sun = False
    _look("PRODUCT")
    s.env_detail = "SIMPLE"
    s.background = "QUAY"
    _update()
    _camera(b, "ISO", "Tour quay", lens=28.0)
    s.weather.enabled = True
    weather.use_preset(sc, "GREY_NORTH_SEA")
    _update()
    _shot(b, "@weather")
    weather.use_preset(sc, "NIGHT_SHIFT")
    s.weather.flood_strength = 4.0               # task 0233: at 400 px the picture was almost black
    _update()
    # task 0434: the picture holds a mast and its light, not only the crane
    import numpy as np
    from mathutils import Vector
    day = sc.camera
    masts = [o for o in sc.objects if o.get("fr_weather") == "mast"]
    if masts:
        pts = [tuple(masts[0].matrix_world @ Vector(c)) for c in masts[0].bound_box]
        _camera(b, "ISO", "Tour night", lens=28.0, points=np.vstack([_points_of(r) for r in _roots(sc)] + [np.array(pts)]))
    _shot(b, "@night")
    sc.camera = day
    for stop_id, preset in WEATHER_PRESET_STOPS:            # task 0299
        weather.use_preset(sc, preset)
        _update()
        _shot(b, "@" + stop_id)
    _ship_scene(b)                                          # task 0837b
    # the lesson's thunderstorm: from a clear day (the weather the project is left in, so Go puts back nothing), seen
    # low so the sky (and the bolts) show
    quay = sc.camera
    _camera(b, "LOW", "Tour storm", lens=22.0)
    weather.use_preset(sc, "CLEAR_DAY")
    _update()
    storm = s.animations[wx_lesson.ANIM]
    storm.tail, storm.quality, storm.out_resolution, storm.out_format = 1.0, "draft", "preview", "presentation"
    storm.start_shot = _shot(b, STORM_SHOT).name
    sc.camera = quay
    weather.use_preset(sc, "CLEAR_DAY")
    _update()
    a = _animation(b, WEATHER_ANIM)
    blk = a.blocks.add()
    blk.kind, blk.start, blk.duration, blk.easing = "WEATHER", 0.5, 4.0, "LINEAR"
    weather.step_init(sc, a, blk)
    blk.wx_hour, blk.wx_clouds, blk.wx_low_clouds, blk.wx_rain, blk.wx_wet = 18.5, 0.9, 0.4, 0.6, 0.8
    blk.wx_visibility, blk.wx_wind = 6000.0, 6.0
    blk.name = "Day to dusk, rain starting"
    a.start_shot = _shot(b, "Clear day").name
    # task 0863e: the real sun of a place and a date in a film of its own; unticked again, the project is as it was
    from .. import place_sun
    place_sun.set_up_example(sc)
    _update()
    film = _animation(b, SUN_ANIM)
    film.tail = 6.0
    film.start_shot = _shot(b, "Real sun, Rotterdam").name
    wx_lesson._report(sc)
    _update()
    _shot(b, "@day_weather")
    s.weather.real_sun = False
    weather.use_preset(sc, "CLEAR_DAY")
    _update()


def _ship_scene(b: Build) -> None:
    """Task 0837b: the crane at sea on another ship – another paint, the house aft, a crane of her own –, then the quay
    with today's ship again."""
    from .. import ship, weather
    from ...core import ship_setup as SS
    sc, s = b.scene, b.s
    quay = sc.camera
    weather.use_preset(sc, "CLEAR_DAY")
    s.background = "DECK"
    ship.apply(sc, SS.from_data({**SS.to_data(SS.with_scheme(SS.Setup(), "GREEN")), **SHIP}))
    _update()
    ship.aim(sc, _camera(b, "ISO", "Tour ship"), 58.0, 17.0, 1.05)
    _update()
    _shot(b, "@ship_setup")
    ship.apply(sc, SS.Setup(), build=False)
    s.background = "QUAY"
    sc.camera = quay
    _update()


def _check_ship_setup(scene):
    """Task 0837b: she is painted and built as set; a new colour builds nothing again."""
    from .. import ship, surroundings
    s = scene.fresing
    _check(s.background == "DECK" and s.ship.scheme == "GREEN" and s.ship.house_at == "AFT", "not the green ship with the house aft")
    obs = [ob for ob in surroundings._objects(scene) if "fr_ship_hull" in ob]
    _check(obs, "the ship has no paint")
    names = {m.name[len(surroundings.MAT_PREFIX):] for ob in obs for m in ob.data.materials if m is not None}
    _check({"ship_crane", "ship_heli"} <= names, "the deck crane or the helideck is missing")
    _check(abs(ship.length_now(scene) - SHIP["length"]) < 0.5, f"she is {ship.length_now(scene):.0f} m long")
    meshes = {ob.name: ob.data.as_pointer() for ob in obs}
    s.ship.scheme = "RED"
    try:
        _check(obs[0]["fr_ship_hull"][0] > 3 * obs[0]["fr_ship_hull"][1], "the red scheme does not paint her red")
        _check({ob.name: ob.data.as_pointer() for ob in obs} == meshes, "a new paint built the ship again")
    finally:
        s.ship.scheme = "GREEN"
    return f"green, house aft, {ship.length_now(scene):.0f} m, helideck and a deck crane"


def _check_outdoor_look(scene):
    """Task 0638: the quay as a real place; Plain gives the one of before."""
    from .. import surroundings
    s = scene.fresing

    def names():
        return {m.name[len(surroundings.MAT_PREFIX):] for ob in surroundings._objects(scene)
                for m in ob.data.materials if m is not None}

    _check(s.background == "QUAY" and s.env_look == "REAL", "the set does not stand on the real quay")
    missing = {"quay_used", "quay_land", "hull_sea", "rope", "riprap"} - names()
    _check(not missing, f"the quay misses {sorted(missing)}")
    _check(s.env_things > 0 and "fence_wire" in names(), "nothing stands on the quay: no fence")       # task 0815
    s.env_look = "PLAIN"
    try:
        _check("quay_used" not in names() and "hull_sea" not in names(), "Look: Plain does not give the bare quay")
    finally:
        s.env_look = "REAL"
    _check("hull_sea" in names(), "back on Real the vessel is gone")
    return "Look Real: a vessel alongside, land behind the quay"


def _check_weather(scene):
    from .. import weather
    _check(weather.enabled(scene), "Weather & time is off")
    _check(scene.fresing.background == "QUAY", "the background is not the quayside")
    if scene.fresing.anim_baked:
        scene.frame_set(1)
        rain0, day0 = _channel(scene, "rain"), _channel(scene, "day")
        scene.frame_set(scene.frame_end)
        rain1, day1 = _channel(scene, "rain"), _channel(scene, "day")
        _check(rain0 < 0.01 < rain1, f"the rain does not start (rain {rain0:.2f} -> {rain1:.2f})")
        _check(day1 < day0, f"it does not get darker (daylight {day0:.2f} -> {day1:.2f})")
        return f"rain {rain0:.2f} -> {rain1:.2f}, daylight {day0:.2f} -> {day1:.2f}"
    _check(_channel(scene, "wet") > 0.3, "the machine is not wet")
    _check(_channel(scene, "rain") > 0.05, "no rain falls")
    _check(any(o.get("fr_weather") == "rain" for o in scene.objects), "the rain object is missing")
    return weather.header(scene)


def _check_start_scene(scene):
    """Task 0160: the weather shown is not the start scene's: Build would put it back, and the panel says so."""
    from .. import states
    a = scene.fresing.animations.get(WEATHER_ANIM)
    _check(a is not None and a.start_shot, "the weather video has no start scene")
    scene.fresing.animations_index = list(scene.fresing.animations).index(a)
    changes = states.start_scene_changes(scene, a.start_shot, ["weather"])
    _check(changes, f"the weather shown is the start scene's '{a.start_shot}': nothing to save into it")
    return f"Build puts back '{a.start_shot}': {states.start_scene_words(changes)}"


def _check_real_sun(scene):
    """Task 0863e: the clock runs along the film; every frame has the sun of its own moment."""
    from ...core import weather as wx
    from .. import place_sun
    real = place_sun.active(scene)
    _check(real is not None, "Real sun for this place is off")
    run = place_sun.film_run(scene)
    _check(run is not None and scene.fresing.anim_baked, "the clock does not run along the film")
    f1, now, seen = scene.frame_end, scene.frame_current, []
    try:
        for f in (1, (1 + f1) // 2, f1):
            scene.frame_set(f)
            there, hour = run.at((f - 1) / (f1 - 1))
            el, az = there.sun(hour)
            _check(abs(_channel(scene, "sun_el") - el) < 0.05, f"frame {f}: the sun stands at "
                                                              f"{_channel(scene, 'sun_el'):.2f}°, not {el:.2f}°")
            seen.append(el)
        _check(abs(_channel(scene, "sun_az") - wx.to_scene_az(az, scene.fresing.weather.real_north)) < 0.05,
               "the sun stands on another side")
    finally:
        scene.frame_set(now)
    _check(seen[0] > 55.0 and seen[-1] < -5.0, f"no afternoon and dusk: {seen[0]:.0f}° -> {seen[-1]:.0f}°")
    return f"the sun goes from {seen[0]:.1f}° to {seen[-1]:.1f}°"


def _check_night(scene):
    from .. import weather
    _check(weather.enabled(scene), "Weather & time is off")
    _check(_channel(scene, "night") > 0.9, f"it is not dark (night {_channel(scene, 'night'):.2f})")
    _check(_channel(scene, "flood") > 0.5, "the floodlights are off")
    lamps = [o for o in scene.objects if o.type == "LIGHT" and o.get("fr_weather")]
    _check(len(lamps) >= 2, f"only {len(lamps)} night lamps")
    return weather.header(scene)


def _check_preset(name: str, extra=None):
    """A stop's check for a weather preset (task 0299): Weather & time on with the preset's values, its channels as
    the preset says, and ``extra(scene)`` -> a few words."""
    def check(scene):
        from ...core import weather as core
        from .. import weather
        _check(weather.enabled(scene), "Weather & time is off")
        w = scene.fresing.weather
        _check(w.preset == name, f"the preset is {w.preset}, not {name}")
        want = core.derive(core.preset(name, weather.state(scene)), weather.place(scene))
        for ch in ("sun_el", "rain", "hail", "mist", "heat", "lightning"):
            _check(abs(_channel(scene, ch) - want[ch]) < 1e-3, f"{ch} is {_channel(scene, ch):.3f}, not "
                                                             f"{want[ch]:.3f}")
        words = extra(scene) if extra is not None else ""
        return weather.header(scene) + (f" · {words}" if words else "")
    return check


def _sun_low(morning: bool):
    def extra(scene):
        el = _channel(scene, "sun_el")
        _check(0.0 < el < 8.0, f"the sun stands at {el:.1f}°, not low over the horizon")
        hour = scene.fresing.weather.hour
        _check((hour < 12.0) == morning, f"{hour:.2f} h is not in the {'morning' if morning else 'evening'}")
        _check(_channel(scene, "flood") < 0.01, "the floodlights are on")
        return f"sun {el:.1f}° up"
    return extra


def _mist_on(scene):
    from .. import weather_sky
    ng = scene.compositing_node_group
    _check(ng is not None and ng.name == weather_sky.FOG_GROUP, "the mist is not laid over the picture")
    _check(scene.view_layers[0].use_pass_position, "the mist has no Position pass")
    return f"mist {_channel(scene, 'mist'):.0f} per km at the water"


def _hail_on(scene):
    roles = {o.get("fr_weather") for o in scene.objects}
    _check("hail" in roles and "bounce" in roles, "the falling or bouncing hail is missing")
    return "hail falls and bounces"


def _heat_on(scene):
    from .. import weather_sky
    ng = scene.compositing_node_group
    _check(ng is not None and ng.name == weather_sky.FOG_GROUP, "no heat shimmer over the picture")
    return "heat shimmer on"


def _check_storm(scene):
    """The lesson's thunderstorm video: the storm comes, lightning flashes only once it is there (task 0299)."""
    from .. import weather
    from ..lessons import weather as wx_lesson
    _check(weather.enabled(scene), "Weather & time is off")
    a = scene.fresing.animations.get(wx_lesson.ANIM)
    _check(a is not None and any(b.kind == "WEATHER" for b in a.blocks), "the thunderstorm video has no weather step")
    _check(scene.fresing.anim_baked == wx_lesson.ANIM, "the thunderstorm video is not built")
    frames = range(scene.frame_start, scene.frame_end + 1)
    rows = []
    shown = scene.frame_current
    for f in frames:
        scene.frame_set(f)
        rows.append((_channel(scene, "lightning"), _channel(scene, "flash"), _channel(scene, "rain")))
    scene.frame_set(shown)                       # (the stop's picture is the flash)
    flashes = [f for f, r in zip(frames, rows) if r[1] > 0.3]
    _check(frame_for(scene, find("wx_thunder")) in flashes, "Go does not show the flash")
    _check(rows[0][0] < 0.01 and rows[-1][0] > 0.5, f"lightning {rows[0][0]:.2f} -> {rows[-1][0]:.2f}")
    _check(flashes, "no lightning flash")
    _check(all(rows[f - scene.frame_start][0] > 0.0 for f in flashes), "a flash before the storm came")
    roles = [o.get("fr_weather") for o in scene.objects]
    _check(roles.count("bolt") == 4 and "lightning" in roles, "the bolts or the lightning lamp are missing")
    return f"{len(flashes)} frames with a flash; rain {rows[0][2]:.2f} -> {rows[-1][2]:.2f}"


stop("weather", LOOK, "weather", "Weather: grey North Sea",
     "The crane on the quay in grey North Sea weather: overcast, a strong breeze, drizzle slanting in the wind and "
     "haze in the distance; the crane and the quay look wet (darker, glossy, puddles on flat parts).",
     where="5 Scene & Render > Weather & time", since="0.2.88", check=_check_weather, order=190)

stop("outdoor_look", LOOK, "weather", "A quay in use, a vessel moored",
     "The crane on the Quayside with Look on Real, on a clear day: slabs of different age, worn lines, a drain, bollards "
     "and crane rails; a small offshore vessel, the Velderin, moored with its lines – name, draught marks, rust under the "
     "scuppers, a house with windows, stairs and a lifeboat; a van, a forklift and pallets, containers to the side; "
     "behind it broken concrete, a fence with a gate, a ditch and a road into the fields. More > Things around says how "
     "much stands there. Set Look to Plain to see the bare quay of before; Background on Sky shows the ground to "
     "the horizon, Vessel deck the ship with its bow.",
     where="5 Scene & Render > Background & surroundings > Look", shot="Clear day", check=_check_outdoor_look,
     since="0.2.625", changed="0.2.641", order=195)

stop("ship_setup", LOOK, "weather", "The ship: her paint and set-up",
     "The crane at sea on a green ship with a cream house: the Olvandris, 90 m, the house aft, a closed bulwark, a folding deck "
     "crane, raked funnels and a helideck over the bow; wear, rust and draught marks as on any colour. In Background & "
     "surroundings the row Ship shows her paint scheme; the button beside it (Random) gives another ship, and the fold "
     "Ship: paint and set-up has every colour and part. Pick Red, white: she is painted at once.",
     where="5 Scene & Render > Background & surroundings > Ship", check=_check_ship_setup, since="0.2.661", order=197)

stop("weather_step", LOOK, "weather", "Weather changes in a video",
     "A Weather & time step: a clear late morning turns into a wet dusk over four seconds – the sun sinks and "
     "turns orange, clouds come in, the rain starts and the crane gets wet. Go shows it about halfway: the light is "
     "already lower and the rain is just starting. Press Play (Space) to watch the whole change.",
     where="6 Animation > Weather & time step", since="0.2.88", animation=WEATHER_ANIM, at=0.6, play=False,
     check=_check_weather, auto="clip", changed="0.2.370", order=200)

stop("start_scene", LOOK, "weather", "Save into start scene",
     "Weather & time shows a box under its tick: \"Build puts back the start scene 'Clear day': Weather Grey sea "
     "→ Clear day …\" with the button Save into start scene. Clicking it would keep the grey weather at Build (leave it "
     "here: the Learning hub's weather video starts from a clear day).", where="5 Scene & Render > Weather & time",
     since="0.2.125", changed="0.2.330", shot="Weather: grey North Sea", check=_check_start_scene, order=210)

stop("night", LOOK, "weather", "Night shift",
     "The quay at night: a dark sky with stars and the moon, floodlights on masts light the crane, a damp sheen "
     "on the quay (turned up to 4 for the picture).", where="5 Scene & Render > Weather & time (Night shift)", since="0.2.88", check=_check_night, changed="0.2.199",
     order=220)

stop("wx_thunder", LOOK, "weather", "Thunderstorm in a video",
     "Change to Thunderstorm at the playhead (the weather lesson's last step): a clear day over the sea turns into a "
     "thunderstorm over four seconds – dark clouds, a downpour – and a lightning flash lights the whole quay while a "
     "bolt strikes in the distance. Go stands at the moment of the flash; press Play (Space) to watch the storm come.",
     where="5 Scene & Render > Weather & time > Change to … Add at playhead", since="0.2.228",
     animation="Weather", at=STORM_AT, play=False, check=_check_storm, auto="clip", changed="0.2.370", order=230)

stop("wx_sunrise", LOOK, "weather", "Sunrise",
     "The quay just after sunrise: a low golden sun from the east, long shadows across the quay, a few clouds lit "
     "from below, dew on the crane.", where="5 Scene & Render > Weather & time > Presets (Sunrise)",
     since="0.2.228", check=_check_preset("SUNRISE", _sun_low(True)), order=240)

stop("wx_sunset", LOOK, "weather", "Sunset",
     "The quay at sunset: the sun low in the west, orange light on the crane's boom, long shadows.",
     where="5 Scene & Render > Weather & time > Presets (Sunset)", since="0.2.228",
     check=_check_preset("SUNSET", _sun_low(False)), order=250)

stop("wx_mist", LOOK, "weather", "Sea mist",
     "Thick mist lying on the quay and the water: the far quay and the sea are gone, the crane's far end is paler "
     "than its foot. In a video banks of it drift by and the crane fades in and out.",
     where="5 Scene & Render > Weather & time > Presets (Sea mist); Sea mist", since="0.2.228",
     changed="0.2.330", check=_check_preset("SEA_MIST", _mist_on), order=260)

stop("wx_hail", LOOK, "weather", "Hail / sleet",
     "A cold shower: white hail stones and sleet falling, small stones bouncing on the quay and the crane's top "
     "faces, grey light, everything wet, a little slush.", where="5 Scene & Render > Weather & time > Presets "
     "(Hail / sleet); Hail", since="0.2.228", check=_check_preset("HAIL", _hail_on), order=270)

stop("wx_heat", LOOK, "weather", "Hot and calm",
     "A hot afternoon without wind: bright sun, a pale warm haze over the far sea; in a render the horizon wavers "
     "with heat shimmer.", where="5 Scene & Render > Weather & time > Presets (Hot and calm); Heat",
     since="0.2.228", changed="0.2.330", check=_check_preset("HOT_CALM", _heat_on), order=280)

stop("real_sun", LOOK, "weather", "Real sun for a place and date",
     "The quay in Rotterdam's harbour on 21 June 2027, the clock running from 14:00 to 23:30 in seven seconds: the sun "
     "sinks into the north-west, the light turns orange, dusk comes and the floodlights go on. In the side panel, under the "
     "ticked Real sun for this place, you read where the sun stands, sunrise and sunset, and the clock there (summer time by "
     "itself). On the ground beside the crane lies an arrow with an N: press on the N and drag – the sun turns along; "
     "Ctrl+Z puts it back.", where="5 Scene & Render > Background & surroundings > Real sun for this place",
     since="0.2.666", animation=SUN_ANIM, at=0.8, play=False, check=_check_real_sun, auto="clip", order=282)


def _check_day_weather(scene):
    w = scene.fresing.weather
    _check(w.real_sun and w.visibility == 300 and w.wind_from == 135 and w.wind_ref == "NORTH",
           "The fog or the wind from the report is missing")
    return "300 m sight, south-east wind"


stop("day_weather", LOOK, "weather", "Weather of that day",
     "Fog on the quay in Rotterdam. The report gives 300 m of sight and a south-east wind. Under Weather & time "
     "you can change the values again. No internet connection is needed.",
     where="5 Scene & Render > Background & surroundings > Real sun for this place",
     since="0.2.756", check=_check_day_weather, order=283)
