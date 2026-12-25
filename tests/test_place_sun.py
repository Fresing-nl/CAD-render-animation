"""The real sun for a place and a date (task 0863e): the clock and the words without Blender, the settings, the sky, the
film and the north arrow inside it."""

from __future__ import annotations

import ast
import json
import math
import os
from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from fresing_render.core import place_sun as core
from fresing_render.core import sales, sun
from fresing_render.core import weather as wx

HERE = os.path.dirname(__file__)
CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")
AMSTERDAM = core.RealSun(52.3731, 4.8926, 2026, 6, 21)
UTC = timezone.utc


# ---------------------------------------------------------------------------------------------------- without Blender

def test_the_sun_is_core_suns_with_summer_time():
    el, az = AMSTERDAM.sun(15.5)                                   # 15:30 summer time = 13:30 UTC
    want = sun.position(datetime(2026, 6, 21, 13, 30, tzinfo=UTC), 52.3731, 4.8926)
    assert (az, el) == pytest.approx(want, abs=0.01)
    winter = replace(AMSTERDAM, month=12)
    assert winter.moment(15.5) == datetime(2026, 12, 21, 14, 30, tzinfo=UTC)
    assert core.clock_words(AMSTERDAM, 12.0) == "The clock there: UTC+2, summer time"
    assert core.clock_words(winter, 12.0) == "The clock there: UTC+1, winter time"
    india = core.RealSun(19.0, 72.8, 2026, 6, 21, "OTHER", 5.5)
    assert core.clock_words(india, 12.0) == "The clock there: UTC+5:30"
    assert india.moment(12.0) == datetime(2026, 6, 21, 6, 30, tzinfo=UTC)


def test_odd_dates_and_clocks():
    assert replace(AMSTERDAM, day=31).date.day == 30               # 31 June
    assert replace(AMSTERDAM, month=2, day=31, year=2028).date.day == 29
    spring = core.RealSun(52.0, 5.0, 2026, 3, 29)
    assert spring.moment(2.5) == datetime(2026, 3, 29, 1, 30, tzinfo=UTC)       # the skipped hour: as 03:30
    assert spring.hour_of(spring.moment(2.5)) == pytest.approx(3.5)
    assert AMSTERDAM.moment(24.0) == AMSTERDAM.moment(0.0) + timedelta(days=1)
    assert replace(AMSTERDAM, year=1950).clock_rule() == (1.0, "")              # before the rule: no summer time
    for year in core.YEARS:
        replace(AMSTERDAM, year=year, month=12, day=31).run(23.0, 22.0)


@pytest.mark.parametrize("text,hour", [("14:30", 14.5), ("14.30", 14.5), ("14h30", 14.5), ("1430", 14.5), ("9", 9.0),
                                       (" 09:05 ", 9 + 5 / 60), ("2:30 pm", 14.5), ("12 am", 0.0), ("12 pm", 12.0),
                                       ("24:00", 24.0), ("0:00", 0.0)])
def test_clock_times_read(text, hour):
    assert core.read_clock(text) == pytest.approx(hour)


@pytest.mark.parametrize("text", ["", "noon", "25:00", "24:01", "14:60", "14:5", "13 pm", "-3", "14:30:20", "99999"])
def test_clock_times_refused(text):
    with pytest.raises(ValueError, match="is no clock time"):
        core.read_clock(text)


@pytest.mark.parametrize("lat,lon,zone,offset,sure", [
    (52.37, 4.89, "CET", 0, True), (51.5, -0.1, "WET", 0, True), (38.7, -9.1, "WET", 0, True), (48.4, -4.5, "CET", 0, True),
    (60.2, 24.9, "EET", 0, True), (58.97, 5.7, "CET", 0, True), (40.7, -74.0, "US_EAST", 0, True),
    (29.8, -95.4, "US_CENTRAL", 0, True), (33.4, -112.0, "OTHER", -7, True), (-33.9, 151.2, "AU_EAST", 0, True),
    (19.0, 72.8, "OTHER", 5.5, True), (1.3, 103.8, "OTHER", 7, False), (0.0, -180.0, "OTHER", -12, False),
    (0.0, 180.0, "OTHER", 12, False)])
def test_the_clock_a_place_has(lat, lon, zone, offset, sure):
    assert core.zone_for(lat, lon) == (zone, offset, sure)


def test_every_zone_has_its_own_number_and_a_rule():
    assert len({z[0] for z in core.ZONES.values()}) == len(core.ZONES)
    assert all(z[3] in sun.SUMMER_TIME for k, z in core.ZONES.items() if k != "OTHER")


def test_words_day_dusk_night():
    assert core.words(AMSTERDAM, 15.5) == "The sun stands 55° high in the south-west: day"
    assert core.words(AMSTERDAM, 22.0) == "The sun is on the horizon in the north-west: sunset"
    assert core.words(AMSTERDAM, 22.75).endswith("below the horizon in the north-west: dusk")
    assert core.words(AMSTERDAM, 4.6).endswith("below the horizon in the north-east: dawn")
    assert core.words(replace(AMSTERDAM, month=12), 23.0).endswith(": night")
    assert core.day_words(AMSTERDAM) == "21 June 2026: sunrise 05:18, sunset 22:06"
    north = core.RealSun(70.6, 29.7, 2026, 6, 21)
    assert core.day_words(north) == "21 June 2026: the sun does not set"
    assert core.day_words(replace(north, month=12)) == "21 December 2026: the sun does not rise"


def test_the_light_does_not_jump_at_the_horizon():
    """refraction_deg stops at once below the horizon: half a degree in one frame of a film."""
    els = [AMSTERDAM.sun(21.9 + i / 600.0)[0] for i in range(600)]
    assert max(abs(a - b) for a, b in zip(els, els[1:])) < 0.03
    assert els == sorted(els, reverse=True)


def test_a_film_runs_evenly_across_midnight_and_the_change_of_the_clocks():
    run = AMSTERDAM.run(22.0, 4.0)
    assert run.hours == pytest.approx(6.0)
    real, hour = run.at(0.5)
    assert hour == pytest.approx(1.0) and real.sun(hour) == replace(AMSTERDAM, day=22).sun(1.0)
    assert "22:00 to 04:00 the next day (6 h)" in core.run_words(run)
    assert AMSTERDAM.run(14.0, 14.0).hours == pytest.approx(24.0)
    assert core.RealSun(52.0, 5.0, 2026, 3, 28).run(23.0, 5.0).hours == pytest.approx(5.0)       # an hour skipped
    assert replace(AMSTERDAM, month=12, day=31).run(23.0, 1.0).hours == pytest.approx(2.0)


def test_a_weather_of_a_real_place():
    st = wx.State(hour=14.0, real=AMSTERDAM, north=90.0)
    ch = wx.derive(st)
    el, az = AMSTERDAM.sun(14.0)
    assert ch["sun_el"] == pytest.approx(el) and ch["sun_az"] == pytest.approx(wx.to_scene_az(az, 90.0))
    # presets: the sunrise and sunset of that day, the storm at the time that is set
    assert wx.preset("STORM", st).hour == 14.0 and wx.preset("STORM", st).real == AMSTERDAM
    low = wx.sun_position(wx.PRESETS["SUNSET"][2]["hour"])[0]
    assert wx.sun_of(wx.preset("SUNSET", st))[0] == pytest.approx(low, abs=0.02)
    assert 5.0 < wx.preset("SUNRISE", st).hour < 6.5 and 21.0 < wx.preset("SUNSET", st).hour < 22.1
    polar = replace(st, real=core.RealSun(70.6, 29.7, 2026, 12, 21))
    assert wx.preset("SUNSET", polar).hour == 14.0                 # it does not rise: the time stays
    # a step's clock follows the real sun
    half = wx.mix(st, replace(st, hour=22.5), 0.5)
    assert half.real == AMSTERDAM and 14.0 < half.hour < 22.5


def test_a_weather_without_a_place_is_as_before():
    assert wx.State().real is None and core.from_settings({"real_sun": True}) is None
    assert core.from_settings({"real_sun": False, "real_known": True, "real_lat": 52.0}) is None


def test_a_picture_in_each_weather_keeps_the_place():
    old = dict(real_sun=True, real_known=True, real_lat=52.3731, real_lon=4.8926, real_year=2026, real_month="6",
               real_day=21, real_zone="CET", real_hour=14.0, hour=11.0, enabled=True)
    for name, lo, hi in (("STORM", 14.0, 14.0), ("SUNSET", 21.0, 22.1)):
        got = json.loads(sales.weather_world(json.dumps({"background": "QUAY", "weather": old}), name))["weather"]
        assert lo <= got["real_hour"] <= hi and got["hour"] == 11.0 and "real" not in got and got["preset"] == name


@pytest.mark.parametrize("path", ["core/place_sun.py", "blender/place_sun.py", "core/sun.py", "core/geo.py"])
def test_nothing_reaches_the_network(path):
    with open(os.path.join(HERE, "..", "fresing_render", path), encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    names = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    names |= {(n.module or "").split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and not n.level}
    assert not names & {"urllib", "http", "socket", "ssl", "requests", "ftplib", "webbrowser", "subprocess"}


# ---------------------------------------------------------------------------------------------------- inside Blender

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
import numpy as np  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, place_sun, states, weather  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def scene():
    bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=True)
    sc = bpy.context.scene
    res = bpy.ops.fresing.import_step(filepath=CRANE_A)
    assert res == {"FINISHED"}
    sc.fresing.background = "SKY"
    return sc


def put(sc, place="52.3731 N 4.8926 E", hour=15.5, month="6"):
    w = sc.fresing.weather
    w.real_sun = True
    w.real_day, w.real_month, w.real_year, w.real_hour = 21, month, 2026, hour
    w.real_place = place
    return w


def ch(sc, name):
    return float(sc[wx.prop(name)])


def lit(sc):
    """What the sky's own sun is set to (degrees): height, and its side as a scene azimuth."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    sky = sc.world.evaluated_get(dg).node_tree.nodes["wx sky"]
    return math.degrees(sky.sun_elevation), (90.0 - math.degrees(sky.sun_rotation) + 180.0) % 360.0 - 180.0


def world_state(sc):
    s = sc.fresing
    nodes = sorted((n.bl_idname, n.name) for n in sc.world.node_tree.nodes)
    return nodes, sc.view_settings.exposure, sorted(k for k in sc.keys() if k.startswith("fr_wx")), s.weather.enabled, \
        sorted(o.name for o in sc.objects)


def test_tick_place_and_off_again(scene):
    before = world_state(scene)
    w = scene.fresing.weather
    w.real_sun = True
    assert not w.enabled and world_state(scene) == before          # no place yet: the sun stays as it is
    assert w.is_property_set("real_year")                            # … and the date is today
    put(scene)
    assert w.enabled and w.real_took_on
    el, az = AMSTERDAM.sun(15.5)
    assert lit(scene) == pytest.approx((el, wx.to_scene_az(az, 90.0)), abs=0.02)
    day_ev = scene.view_settings.exposure
    w.real_hour = 23.9
    assert ch(scene, "sun_el") < -10 and ch(scene, "sun") == 0.0 and ch(scene, "night") > 0.9
    bpy.context.view_layer.update()
    assert scene.view_settings.exposure > day_ev + 2.0
    w.real_sun = False
    assert not w.enabled and world_state(scene) == before
    w.real_sun = True                                                # its settings were kept
    assert w.enabled and ch(scene, "sun_el") < -10


def test_the_world_is_not_made_again_when_only_the_clock_moves(scene, monkeypatch):
    from fresing_render.blender import world
    w = put(scene)
    monkeypatch.setattr(world, "apply", lambda *a: pytest.fail("the world was made again"))
    for hour in (6.0, 12.0, 22.5):
        w.real_hour = hour
        assert ch(scene, "sun_el") == pytest.approx(AMSTERDAM.sun(hour)[0], abs=0.02)
    w.real_north = 0.0
    assert ch(scene, "sun_az") == pytest.approx(wx.to_scene_az(AMSTERDAM.sun(22.5)[1], 0.0), abs=0.02)


def test_floodlights_come_on_at_dusk(scene):
    scene.fresing.env_detail = "SIMPLE"
    scene.fresing.background = "QUAY"
    w = put(scene)
    assert not [o for o in scene.objects if o.get("fr_weather") == "flood"]
    w.real_hour = 23.0
    assert [o for o in scene.objects if o.get("fr_weather") == "flood"]


def test_a_weather_in_use_is_kept_and_given_back(scene):
    w = scene.fresing.weather
    w.enabled = True
    w.hour, w.north, w.rain = 9.0, 20.0, 0.4
    mine = weather.state(scene)
    put(scene)
    assert not w.real_took_on and weather.state(scene).real is not None and weather.state(scene).rain == pytest.approx(0.4)
    weather.use_preset(scene, "STORM")
    assert w.real_sun and w.real_hour == pytest.approx(15.5) and w.hour == pytest.approx(9.0)
    w.real_sun = False
    st = weather.state(scene)
    assert w.enabled and (st.hour, st.north) == (mine.hour, mine.north)
    # weather used for itself while the real sun had switched it on: it stays on
    w.enabled = False
    put(scene)
    assert w.real_took_on
    w.rain = 0.7
    w.real_sun = False
    assert w.enabled
    # Weather & time off takes the real sun off with it
    put(scene)
    w.enabled = False
    assert not w.real_sun and not w.real_took_on


def test_places_typed_and_pasted(scene):
    w = put(scene, "https://www.google.com/maps/@40.7,-74.0,12z")
    assert (round(w.real_lat, 3), round(w.real_lon, 3), w.real_zone) == (40.7, -74.0, "US_EAST")
    assert "google" not in w.real_place and place_sun.question(w) is None
    w.real_place = "53.5373, 9.9180"
    ask = place_sun.question(w)
    assert ask.status == "ask" and w.real_zone == "US_EAST" and round(w.real_lat, 1) == 40.7       # nothing guessed
    assert bpy.ops.fresing.sun_place(choice=0) == {"FINISHED"}
    assert (round(w.real_lat, 4), w.real_zone) == (53.5373, "CET") and place_sun.question(w) is None
    assert bpy.ops.fresing.sun_place(choice=0) == {"CANCELLED"}
    w.real_place = "Hamburg"
    assert place_sun.question(w).status == "no" and round(w.real_lat, 4) == 53.5373
    w.real_place = ""
    assert w.real_place == "53.5373 N 9.918 E"
    w.real_zone = "WET"                                              # picked by hand: stays for a place next door
    w.real_place = "53.6 N 9.9 E"
    assert w.real_zone == "WET"
    w.real_clock = "18:45"
    assert w.real_hour == pytest.approx(18.75) and w.real_clock == "18:45"
    w.real_clock = "late"
    assert w.real_clock == "18:45" and "no clock time" in place_sun.STATE["said"]


def test_saved_scene_and_project_file(scene, tmp_path):
    w = put(scene)
    states.save_shot(scene, "Afternoon")
    w.real_hour = 21.0
    changes = states.start_scene_changes(scene, "Afternoon", ["weather"])
    assert [c[1] for c in changes] == ["Clock time"]
    assert "15:30" in states.shot_weather_words(scene.fresing.shots["Afternoon"])
    w.real_sun = False
    states.apply_shot(scene, "Afternoon")
    assert w.real_sun and ch(scene, "sun_el") == pytest.approx(AMSTERDAM.sun(15.5)[0], abs=0.02)
    path = str(tmp_path / "p.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    st = weather.state(sc)
    assert st.real.date == AMSTERDAM.date and st.hour == pytest.approx(15.5) and st.real.lat == pytest.approx(52.3731, abs=1e-5)


def test_a_state_goes_in_and_out(scene):
    """What the house bake does: read the weather, put another one, put the first back."""
    w = put(scene)
    st = weather.state(scene)
    weather.put_state(scene, wx.State(hour=8.0))
    assert not w.real_sun and weather.state(scene).hour == 8.0
    weather.put_state(scene, st)
    assert weather.state(scene) == replace(st, real=weather.state(scene).real) and w.real_sun
    assert weather.state(scene).real.lat == pytest.approx(st.real.lat)


def test_the_clock_runs_along_the_film(scene):
    w = put(scene, hour=14.0)
    w.real_film, w.real_to_clock = True, "23:30"
    s = scene.fresing
    a = s.animations.add()
    a.name = "Evening"
    s.animations_index = len(s.animations) - 1
    b = a.blocks.add()
    b.kind, b.start, b.duration = "WEATHER", 0.5, 1.0                 # a step changes the weather, never this clock
    weather.step_init(scene, a, b)
    b.wx_rain, b.wx_hour = 0.8, 3.0
    animation.bake(scene, a)
    f1 = scene.frame_end
    assert f1 > 20
    run = place_sun.film_run(scene)
    for f in (1, (1 + f1) // 2, f1):
        scene.frame_set(f)
        real, hour = run.at((f - 1) / (f1 - 1))
        assert ch(scene, "sun_el") == pytest.approx(real.sun(hour)[0], abs=0.01)
    assert ch(scene, "sun_el") < -5 and ch(scene, "rain") == pytest.approx(0.8, abs=1e-3)
    animation.clear_keys(scene)
    assert ch(scene, "sun_el") == pytest.approx(AMSTERDAM.sun(14.0)[0], abs=0.02) and ch(scene, "rain") == 0.0


def test_a_film_without_the_tick_keeps_its_sun(scene):
    put(scene, hour=14.0)
    assert place_sun.film_run(scene) is None
    assert weather.bake(scene, scene.fresing.animations.add(), [], lambda t: 1, None, 50) == []
    assert not weather.keyed(scene)


def test_the_north_arrow_turns_the_sun(scene):
    from fresing_render.blender import drive_view as V
    from fresing_render.blender import logic
    w = put(scene)
    assert place_sun.SOURCE in V.SOURCES
    (line,) = place_sun.SOURCE.shown(bpy.context)
    mn, mx = (np.array(v) for v in logic.cached_bounds(scene))
    c = 0.5 * (mn + mx)
    assert line.way[1][1] > mx[1] and abs(line.way[1][0] - c[0]) < 1e-6              # north = +y, clear of the machine
    work = place_sun.SOURCE.work(bpy.context, line)
    dot = work.move(line.dots[0], (c[0] + 5.0, c[1], 0.0))
    assert dot.at[0] > mx[0] and w.real_north == 90.0                                     # nothing written in the drag
    hit = work.ground(np.array((0.0, -20.0, 10.0)), np.array((0.0, 0.5, -0.5)))
    assert hit is not None and hit[2] == pytest.approx(line.middle[2])
    assert work.ground(np.array((0.0, 0.0, 10.0)), np.array((0.0, 0.0, 1.0))) is None
    work.keep(bpy.context)
    assert w.real_north == 0.0
    assert ch(scene, "sun_az") == pytest.approx(wx.to_scene_az(AMSTERDAM.sun(15.5)[1], 0.0), abs=0.02)
    words = place_sun.SOURCE.words(bpy.context, line, line.dots[0], 1.0)
    assert words[0] == "North: 90°" and words[1] == "The sun comes from the front left"
    assert V.edit(bpy.context, place_sun.SOURCE, line, lambda q: q.delete(line.dots[0])) or not w.real_arrow
    assert not w.real_arrow and place_sun.SOURCE.shown(bpy.context) == []
    w.real_arrow, scene.fresing.background = True, "COLOR"
    assert place_sun.SOURCE.shown(bpy.context) == []                                       # no sky, no arrow
    bpy.ops.fresing.sun_north(angle=-90.0)
    assert w.real_north == -90.0


def test_a_brochure_has_its_own_light(scene):
    from fresing_render.blender import sales as bsales
    w = put(scene, hour=2.0)
    bid = next(b for b in sales.BROCHURE_ORDER if sales.BROCHURES[b].weather)
    bsales.apply_brochure(scene, bid)
    assert not w.real_sun and ch(scene, "sun_el") > 0.0
