"""Study 0636: checks of ``weather_map.py`` (a weather service's numbers → the app's Weather & time and sea settings).

A handful of whole cases (a clear calm day, an overcast gale with a 4 m sea, fog, snow, night) and checks that every
setting named really exists in the app (read from the app's files as text – no Blender needed).
"""

from __future__ import annotations

import importlib.util
import os
import re
import sys
from datetime import datetime, timezone

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import weather_map as W  # noqa: E402

APP = os.path.join(HERE, "..", "..", "fresing_render")


def _props_of(class_name: str) -> dict:
    """{setting: its definition text} of a property group in the app's props.py, read as text."""
    path = os.path.join(APP, "blender", "props.py")
    if not os.path.exists(path):
        pytest.skip("the app's props.py is not beside this study")
    text = open(path, encoding="utf-8").read()
    start = text.index(f"class {class_name}(")
    block = text[start:text.index("\nclass ", start + 10)]
    names = list(re.finditer(r"^    (\w+): (\w+Property)\(", block, flags=re.M))
    return {m.group(1): block[m.start():(names[k + 1].start() if k + 1 < len(names) else len(block))]
            for k, m in enumerate(names)}


def _limits(definition: str):
    lo, hi = re.search(r"\bmin=(-?[\d.]+)", definition), re.search(r"\bmax=(-?[\d.]+)", definition)
    return (float(lo.group(1)) if lo else None), (float(hi.group(1)) if hi else None)


def _app_core(name: str):
    path = os.path.join(APP, "core", name + ".py")
    if not os.path.exists(path):
        pytest.skip("the app's core/ is not beside this study")
    spec = importlib.util.spec_from_file_location("fr_app_" + name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


CLEAR_DAY = dict(cloud_cover=8, cloud_cover_low=0, cloud_cover_mid=0, cloud_cover_high=8, wind_speed_10m=2.0,
                 wind_direction_10m=90, wind_gusts=3.0, temperature_2m=18.0, precipitation=0.0, rain=0.0, snowfall=0.0,
                 snow_depth=0.0, visibility=24140.0, relative_humidity=55, is_day=1)
GALE = dict(cloud_cover=100, cloud_cover_low=95, cloud_cover_mid=100, cloud_cover_high=100, wind_speed_10m=19.5,
            wind_direction_10m=240, wind_gusts=29.0, temperature_2m=9.0, precipitation=6.0, rain=6.0, snowfall=0.0,
            visibility=3500.0, relative_humidity=92, is_day=1,
            wave_height=4.0, wave_period=7.5, wave_direction=250, swell_wave_height=1.5, swell_wave_period=10.9,
            swell_wave_direction=300)
FOG = dict(cloud_cover=100, cloud_cover_low=100, cloud_cover_mid=0, cloud_cover_high=0, wind_speed_10m=1.0,
           wind_direction_10m=20, temperature_2m=6.0, precipitation=0.0, rain=0.0, snowfall=0.0, visibility=180.0,
           relative_humidity=100, is_day=1, weather_code=45)
SNOW = dict(cloud_cover=100, cloud_cover_low=80, cloud_cover_mid=90, cloud_cover_high=50, wind_speed_10m=4.0,
            wind_direction_10m=45, temperature_2m=-3.0, precipitation=1.5, rain=0.0, snowfall=1.05, snow_depth=0.18,
            visibility=2500.0, relative_humidity=90, is_day=1)
NIGHT = dict(cloud_cover=20, wind_speed_10m=3.0, wind_direction_10m=200, temperature_2m=12.0, precipitation=0.0,
             visibility=20000.0, relative_humidity=97, is_day=0)
CASES = {"clear day": CLEAR_DAY, "gale": GALE, "fog": FOG, "snow": SNOW, "night": NIGHT}


def test_a_clear_calm_day():
    r = W.to_app(CLEAR_DAY)
    w = r["weather"]
    assert w["enabled"] is True and w["preset"] == "CUSTOM"
    assert w["clouds"] < 0.1 and w["low_clouds"] == 0.0           # 8 % of thin high cloud: a blue sky
    assert w["visibility"] == 40000.0                             # the service's top value = the app's clear air
    assert w["rain"] == 0.0 and w["snow"] == 0.0 and w["snow_cover"] == 0.0 and w["wet"] == 0.0
    assert 1.5 < w["wind"] < 2.0 and w["wind_from"] == 90 and w["wind_ref"] == "NORTH"      # 2 m/s = Bft 1.7
    assert w["heat"] == 0.0 and w["mist"] == 0.0
    assert "hour" not in w                                        # no moment given: the clock is left alone
    assert r["like"] == "CLEAR_DAY"
    assert r["sea"] == {} and r["scene"] == {"sea_state": "WIND"}  # no waves given: the sea follows the wind
    assert "wind_gusts" not in r["no_setting"]                    # 3 m/s gusts in 2 m/s of wind: nothing to tell
    assert r["words"] == "clear, Bft 2 from 90°"


def test_an_overcast_gale_with_a_4_m_sea():
    r = W.to_app(GALE)
    w, sea = r["weather"], r["sea"]
    assert w["clouds"] == 1.0 and w["low_clouds"] > 0.9           # a full low deck in heavy rain
    assert 8.0 <= w["wind"] < 8.5 and w["wind_from"] == 240       # 19.5 m/s = Bft 8, a gale
    assert 0.55 < w["rain"] < 0.7 and 2.4 < w["drop_size"] < 3.0  # 6 mm/h: between steady rain and a downpour
    assert w["wet"] > 0.9 and w["visibility"] == 3500 and w["snow"] == 0.0
    assert r["like"] == "STORM"
    # the sea: 4 m in all = a 3.71 m wind sea on a 1.5 m swell; periods as peaks
    assert abs(sea["hs"] - 3.71) < 0.01 and sea["swell_hs"] == 1.5
    assert abs((sea["hs"] ** 2 + sea["swell_hs"] ** 2) ** 0.5 - 4.0) < 0.01
    assert sea["tp"] == 9.0 and sea["swell_tp"] == 12.0           # 7.5 s x 1.2 and 10.9 s x 1.1
    assert sea["beaufort"] == w["wind"]                           # the white caps by the measured wind
    # directions: the default scene has north at +y (90) and the bow at -x (180), so the bow points west (270):
    # waves from compass 250 come 20 degrees off the bow on the port side; the swell 50 degrees further round
    assert sea["from_deg"] == -20 and sea["swell_from"] == 50
    assert "wind_gusts" in r["no_setting"] and "Bft 11" in r["no_setting"]["wind_gusts"]
    assert r["scene"] == {}
    assert r["words"] == "overcast, rain, Bft 8 from 240°, Hs 4.0 m, Tp 9 s"       # (heavy rain from 7.6 mm/h)


def test_the_sea_turns_with_the_vessel():
    """The same waves, the vessel turned: bow at +x (east) with north at +y – waves from 250 come from astern."""
    sea = W.to_app(GALE, north=90.0, bow_az=0.0)["sea"]
    assert sea["from_deg"] == 160                                  # 250 - 90
    assert sea["swell_from"] == 50                                 # counted from the waves: does not turn
    sea = W.to_app(dict(wave_height=1.0, wave_direction=0.0), north=90.0, bow_az=90.0)["sea"]
    assert sea["from_deg"] == 0                                    # bow to the north, waves from the north: on the bow
    sea = W.to_app(dict(wave_height=1.0, wave_direction=90.0), north=90.0, bow_az=90.0)["sea"]
    assert sea["from_deg"] == 90                                   # from the east = from starboard


def test_the_sea_directions_agree_with_the_apps_own_wind_maths():
    """The app turns a wind 'from the bow' and a compass wind into one scene direction (``core/weather.wind_from_az``):
    a compass bearing run through this module's heading must land on the same scene azimuth."""
    aw = _app_core("weather")
    for north, bow, bearing in ((90.0, 180.0, 250.0), (90.0, 0.0, 10.0), (35.0, 120.0, 300.0), (-60.0, 180.0, 45.0)):
        rel = W.to_app(dict(wave_height=1.0, wave_direction=bearing), north=north, bow_az=bow)["sea"]["from_deg"]
        by_compass = aw.wind_from_az(aw.State(wind_from=bearing, wind_ref="NORTH", north=north, bow_az=bow))
        by_bow = aw.wind_from_az(aw.State(wind_from=rel, wind_ref="BOW", north=north, bow_az=bow))
        assert abs((by_compass - by_bow + 180.0) % 360.0 - 180.0) < 0.51, (north, bow, bearing)   # from_deg is whole


def test_fog():
    r = W.to_app(FOG)
    w = r["weather"]
    assert w["visibility"] == 180 and w["mist"] == 0.0            # fog = the app's Visibility below 1 km
    assert w["wet"] == 0.4 and w["rain"] == 0.0                   # damp, as the app's Sea mist preset
    assert w["clouds"] == 1.0 and w["low_clouds"] == 0.5          # a low grey deck, dry
    assert w["wind"] < 1.5 and w["lightning"] == 0.0 and w["hail"] == 0.0
    assert r["like"] == "SEA_MIST"
    assert any("Sea mist" in n for n in r["notes"])
    assert "fog" in r["words"]


def test_snow():
    r = W.to_app(SNOW)
    w = r["weather"]
    assert 0.45 < w["snow"] < 0.56                                # 1 cm of snow an hour: steady snowfall
    assert w["snow_cover"] == 1.0                                 # 18 cm lies: the layer is full at 10 cm …
    assert "snow_depth" in r["no_setting"]                        # … and that is said
    assert "temperature_2m" in r["no_setting"]                    # -3 °C: frost and ice have no look
    assert w["rain"] == 0.0 and w["wet"] == 0.2 and w["heat"] == 0.0
    assert w["visibility"] == 2500 and w["clouds"] > 0.95
    assert r["like"] == "SNOW_QUAY"
    # the same hour given as precipitation only (no 'rain' field): the snow's water is not taken for rain
    only = dict(SNOW)
    del only["rain"]
    assert W.to_app(only)["weather"]["rain"] == 0.0
    only["precipitation"] = 3.5                                   # sleet: 1.5 mm of it is the snow, 2 mm rain
    assert 0.35 < W.to_app(only)["weather"]["rain"] < 0.45


def test_night():
    r = W.to_app(NIGHT)
    w = r["weather"]
    assert w["hour"] == 23.0 and "use_date" not in w              # no moment given: the Night shift preset's hour
    assert w["wet"] == 0.15                                       # 97 % humidity at night: dew
    assert w["clouds"] == 0.2 and w["visibility"] == 20000 and w["heat"] == 0.0
    assert r["like"] == "NIGHT_SHIFT"
    assert any("23:00" in n for n in r["notes"])


def test_a_moment_and_a_place_set_the_apps_clock():
    """Rotterdam, 10 Dec 2026 11:42 UTC: the sun is highest (sun.py), so the app's clock reads 12:00, day 344."""
    import sun
    _rise, noon, _set = sun.rise_set(datetime(2026, 12, 10).date(), 51.92, 4.48)
    w = W.to_app(dict(CLEAR_DAY, when_utc=noon, latitude=51.92, longitude=4.48))["weather"]
    assert abs(w["hour"] - 12.0) < 0.001 and w["day"] == 344 and w["use_date"] is True and w["latitude"] == 51.92
    assert abs((noon - datetime(2026, 12, 10, 11, 35, tzinfo=timezone.utc)).total_seconds()) < 600
    # six hours later, far east: the clock follows the sun there, and the day is the place's own
    w = W.to_app(dict(when_utc=datetime(2026, 12, 31, 18, 0, tzinfo=timezone.utc), latitude=-36.85,
                      longitude=174.76))["weather"]
    assert 5.4 < w["hour"] < 5.8 and w["day"] == 1                # 05:36 sun time on 1 January in Auckland
    north = W.to_app(dict(when_utc=noon, latitude=78.2, longitude=15.6))
    assert north["weather"]["latitude"] == 70.0 and "latitude" in north["no_setting"]


def test_the_apps_own_sun_at_that_clock_is_near_the_real_sun():
    """The clock handed over puts the app's own sun (``core/weather.sun_position``, a simple formula) within 1.5° of
    sun.py's – so a real-place picture should take sun.py's direction, not the clock's."""
    import math
    import random
    from datetime import timedelta

    import sun
    aw = _app_core("weather")
    rng = random.Random(4)
    worst = 0.0
    for _ in range(1000):
        when = datetime(2020, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=rng.uniform(0, 10 * 365.25 * 86400))
        lat, lon = rng.uniform(-70, 70), rng.uniform(-180, 180)
        hour, day = W.solar_clock(when, lat, lon)
        el, az = aw.sun_position(hour, day, lat)
        az2, el2 = sun.position(when, lat, lon, refraction=False)
        a1, e1, a2, e2 = (math.radians(v) for v in (az, el, az2, el2))
        c = math.sin(e1) * math.sin(e2) + math.cos(e1) * math.cos(e2) * math.cos(a1 - a2)
        worst = max(worst, math.degrees(math.acos(max(-1.0, min(1.0, c)))))
    print(f"\nthe app's own sun at the clock handed over: up to {worst:.2f} deg from sun.py")
    assert worst < 1.5


def test_thunder_hail_and_heat():
    w = W.to_app(dict(weather_code=99, rain=12.0, wind_speed_10m=14.0))
    assert w["weather"]["lightning"] == 0.7 and w["weather"]["hail"] == 0.9 and w["like"] == "THUNDERSTORM"
    assert W.to_app(dict(weather_code=96, rain=2.0))["weather"]["hail"] == 0.5
    assert W.to_app(dict(weather_code=3))["weather"]["lightning"] == 0.0
    hot = W.to_app(dict(temperature_2m=33.0, cloud_cover=5, wind_speed_10m=1.0, is_day=1, visibility=12000))
    assert hot["weather"]["heat"] == 0.75 and hot["like"] == "HOT_CALM"
    assert W.to_app(dict(temperature_2m=33.0, cloud_cover=5, wind_speed_10m=1.0, is_day=0))["weather"]["heat"] == 0.0
    assert W.to_app(dict(temperature_2m=33.0, cloud_cover=5, wind_speed_10m=9.0, is_day=1))["weather"]["heat"] == 0.0


def test_wet_after_the_rain():
    dry_now = dict(rain=0.0, precipitation=0.0, cloud_cover=60)
    r = W.to_app(dry_now)
    assert r["weather"]["wet"] == 0.0 and any("hours before" in n for n in r["notes"])
    r = W.to_app(dict(dry_now, precipitation_recent=6.0))                     # 2 mm/h for three hours, now dry
    assert 0.45 < r["weather"]["wet"] <= 0.8 and r["weather"]["rain"] == 0.0


def test_missing_fields_set_nothing():
    r = W.to_app({})
    assert r["weather"] == {"enabled": True, "preset": "CUSTOM", "north": 90.0}
    assert r["sea"] == {} and r["scene"] == {} and r["no_setting"] == {} and r["words"] == ""
    r = W.to_app(dict(cloud_cover=None, wind_speed_10m=None, wave_height=None, visibility="n/a", banana=3))
    assert set(r["weather"]) == {"enabled", "preset", "north"} and r["sea"] == {}
    assert "banana" in r["no_setting"]["unknown fields"]
    assert W.to_app(dict(wind_speed_10m=5.0), north=92.5)["weather"]["north"] == 92.5


def test_the_scales():
    assert W.rain_amount(0.0) == 0.0 and W.rain_amount(20.0) == 1.0 and W.rain_amount(80.0) == 1.0
    assert 0.10 < W.rain_amount(0.1) < 0.14 and 0.28 < W.rain_amount(1.0) < 0.32 and 0.48 < W.rain_amount(3.5) < 0.52
    assert W.snow_amount(0.0) == 0.0 and W.snow_amount(4.0) == 1.0 and 0.2 < W.snow_amount(0.2) < 0.25
    assert W.cloud_amount(60, None, None, None) == 0.6
    assert W.cloud_amount(100, 0, 0, 100) == 0.5                   # a sky full of thin high cloud: half a cover
    assert W.cloud_amount(100, 100, 0, 0) == 1.0 and W.cloud_amount(40, 50, 50, 0) == 0.4      # never over the total
    assert W.ms_to_bft(0.0) == 0.0 and W.ms_to_bft(50.0) == 12.0 and abs(W.ms_to_bft(12.3) - 6.0) < 1e-9


def test_beaufort_is_the_apps_own():
    aw = _app_core("weather")
    assert W.BEAUFORT_MS == aw.BEAUFORT_MS
    for k in range(0, 400):
        assert abs(W.ms_to_bft(k / 10.0) - aw.ms_to_bft(k / 10.0)) < 1e-12
    for case in CASES.values():
        assert W.to_app(case)["like"] in aw.PRESETS
    assert aw.PRESETS["NIGHT_SHIFT"][2]["hour"] == W.NIGHT_HOUR


@pytest.mark.parametrize("name", list(CASES))
def test_every_setting_named_exists_in_the_app_and_fits_its_range(name):
    """Each key of "weather" is a setting of ``props.FRWeather``, each key of "sea" one of ``props.FRSea``, "scene"
    of the scene's own group – and every number lies inside the setting's min … max."""
    extra = dict(when_utc=datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc), latitude=52.0, longitude=4.5,
                 weather_code=96, ocean_current_velocity=0.6, ocean_current_direction=40.0, wave_height=2.0)
    r = W.to_app(dict(CASES[name], **extra))
    weather, sea = _props_of("FRWeather"), _props_of("FRSea")
    for group, defs in ((r["weather"], weather), (r["sea"], sea)):
        for key, value in group.items():
            assert key in defs, f"{key} is no setting of the app"
            lo, hi = _limits(defs[key])
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                assert lo is None or value >= lo, (key, value, lo)
                assert hi is None or value <= hi, (key, value, hi)
    assert "\n    sea_state: EnumProperty(" in open(os.path.join(APP, "blender", "props.py"), encoding="utf-8").read()
    assert r["weather"]["wind_ref"] in ("NORTH", "BOW") and '("NORTH", "Compass"' in weather["wind_ref"]
    assert set(r) == {"weather", "sea", "scene", "like", "words", "notes", "no_setting"}


def test_the_sea_scales_are_the_apps_own():
    """Hs and Tp limits and the 'usual period' are the app's (``core/sea.py``); a 4 m sea is WMO sea state 5/6."""
    pytest.importorskip("numpy")
    sea = _app_core("sea")
    assert W.HS_MAX == sea.HS_MAX and W.TP_RANGE == sea.TP_RANGE
    r = W.to_app(dict(wave_height=4.0))                           # no period given: the app's own usual one
    assert r["sea"]["tp"] == round(sea.tp_typical(4.0), 1) == 9.0
    assert sea.sea_state_code(4.0) == 5 and sea.WMO[5][0] == "Rough"
    assert W.to_app(dict(wave_height=30.0))["sea"]["hs"] == 20.0


def test_fields_table_is_whole():
    for key, row in W.FIELDS.items():
        assert len(row) == 4 and all(isinstance(v, str) and v for v in row), key
    for case in CASES.values():
        assert set(case) <= set(W.FIELDS)
    wanted = ("cloud_cover", "cloud_cover_low", "cloud_cover_mid", "cloud_cover_high", "wind_speed_10m",
              "wind_direction_10m", "wind_gusts_10m", "temperature_2m", "precipitation", "rain", "snowfall",
              "snow_depth", "visibility", "relative_humidity_2m", "is_day", "wave_height", "wave_period",
              "wave_direction", "swell_wave_height", "swell_wave_period", "swell_wave_direction")
    assert set(wanted) <= {row[0] for row in W.FIELDS.values()}


def test_pure_python():
    import ast
    tree = ast.parse(open(W.__file__, encoding="utf-8").read())
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            names.add((node.module or "").split(".")[0])
    assert names <= {"__future__", "math", "datetime", "sun"}, names
