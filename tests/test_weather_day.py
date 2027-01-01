"""0863h – MET-shaped saved examples only. No test asks a public server."""

SECS = 38      # until a run has recorded it (task 1022)
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from fresing_render.core import place_store, weather_map as M

WHEN = datetime(2027, 6, 21, 12, 30, tzinfo=timezone.utc)
DAYS = Path(__file__).parents[1] / "tasks/0863/h/days.json"


def test_weather_needs_a_yes_of_its_own():
    assert "weather" not in place_store.EVERY
    assert place_store.table(want=("weather",))[0]["host"] == "api.met.no"


def test_five_saved_days():
    days = json.loads(DAYS.read_text())
    for name, pair in days.items():
        report, note = M.forecast(WHEN, *pair)
        sky, sea = M.to_app(report, 90, 180)
        assert "estimate" in note and sea["from_deg"] == 90
        assert {"clear": sky["clouds"] == 0, "grey": sky["clouds"] == 1, "fog": sky["visibility"] < 1000,
                "rain": sky["rain"] == 1 and sky["snow"] == 0, "snow": sky["snow"] == 1 and sky["rain"] == 0}[name]
    assert len(days) == 5


def test_periods_sleet_units_limits_and_bow():
    air, _ = json.loads(DAYS.read_text())["rain"]
    data = air["properties"]["timeseries"][0]["data"]
    block = data["next_6_hours"] = data.pop("next_1_hours")
    block["details"]["precipitation_amount"] = 12
    block["summary"]["symbol_code"] = "sleet"
    report, text = M.forecast(WHEN.replace(hour=17), air)
    assert report.rain == 1 and report.snow == pytest.approx(0.7) and "6 h" in text
    assert M.to_app(report, 0, 0)[1] == {}
    with pytest.raises(M.Invalid, match="cover"):
        M.forecast(WHEN.replace(hour=18), air)
    sky, waves = M.to_app(M.Report(waves=True, wave_from=20, speed=18.9, height=2.1, period=9.4), 35, 55)
    assert waves == dict(hs=2.1, tp=9.4, from_deg=40, beaufort=8, swell_hs=0, swell2_hs=0)
    assert sky["wind"] == 8 and sky["wind_ref"] == "NORTH"
    assert M.coordinates(-52.12349, 4.12) == ("-52.1234", "4.1200")


@pytest.mark.parametrize("bad", [None, -1, 101, float("nan"), True, "20"])
def test_broken_value_never_means_clear(bad):
    air, _ = json.loads(DAYS.read_text())["rain"]
    air["properties"]["timeseries"][0]["data"]["instant"]["details"]["cloud_area_fraction"] = bad
    with pytest.raises(M.Invalid, match="could not be read"):
        M.forecast(WHEN, air)


@pytest.fixture(scope="module")
def app():
    import bpy
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield bpy
    fresing_render.unregister()


@pytest.fixture
def setup(app, tmp_path, monkeypatch):
    from fresing_render.blender import day_weather as day, place_fetch as fetch, place_sun
    monkeypatch.setenv(fetch.ENV, str(tmp_path / "settings" / "yes.json"))
    monkeypatch.setattr(fetch, "_online", lambda: True)
    monkeypatch.setattr(fetch, "policy", lambda: place_store.Policy("on"))
    monkeypatch.setattr(day, "folder", lambda: tmp_path / "Café_weather")
    monkeypatch.setattr(fetch, "_JOB", [None])
    monkeypatch.setattr(fetch, "_LATER", {})
    monkeypatch.setattr(fetch, "_connection", lambda *a: pytest.fail("No network in these tests"))
    monkeypatch.setattr(M, "can_fetch", lambda when, now: when == WHEN.replace(minute=0))
    app.ops.wm.read_factory_settings(use_empty=True)
    scene = app.context.scene
    scene.fresing.live_update = False
    scene.fresing.background = "QUAY"
    place_sun.set_up_example(scene)
    assert day.target(scene)[1] == WHEN.replace(minute=0)
    return day, fetch, scene, app.context.window_manager.fresing_day


def test_separate_yes_preview_apply_read_offline_and_no_automatic_refresh(app, setup, monkeypatch):
    import gzip
    day, fetch, scene, form = setup
    op = app.ops.fresing.day_forecast
    calls = []
    air, water = json.loads(DAYS.read_text())["rain"]

    def reply(job, key, url, **kw):
        calls.append(url)
        assert job.may_ask and key == "weather"
        data = air if "locationforecast" in url else water
        return 200, {"content-encoding": "gzip"}, gzip.compress(json.dumps(data).encode())

    monkeypatch.setattr(fetch, "_request", reply)
    assert not form.shown
    form.shown, form.waves = True, True
    fetch.agree()
    sq = place_store.Square.of(51.95, 4.13, 400)
    assert fetch.question(sq, ("weather",))["ask"]
    assert op() == {"CANCELLED"} and not calls
    assert op(consent="old server") == {"CANCELLED"} and not calls
    base = place_store.row("weather").base
    assert op(consent=base) == {"FINISHED"}
    assert fetch.job().wait() == "done", fetch.job().error
    assert not fetch.question(sq, ("weather",))["ask"]
    assert calls == [base + p + "/2.0/complete?lat=51.9500&lon=4.1300" for p in ("locationforecast", "oceanforecast")]
    assert "FresingRender/" in fetch.user_agent() and "github.com/" in fetch.user_agent()
    w = scene.fresing.weather
    assert not scene.get(fetch.PROP) and w.rain == 0 and form.rain == 20
    assert op() == {"FINISHED"} and fetch.job().wait() == "done" and len(calls) == 2
    w.real_hour = 15
    assert app.ops.fresing.day_weather() == {"CANCELLED"} and w.rain == 0
    assert op() == {"CANCELLED"}
    w.real_hour = 14
    fetch.take_back()
    monkeypatch.setattr(fetch, "_online", lambda: False)
    assert op() == {"CANCELLED"}
    assert op(action="manual") == {"FINISHED"} and form.rain == 0
    assert op(action="saved") == {"FINISHED"} and form.rain == 20
    scene.fresing.sea.swell_hs, scene.fresing.sea.swell2_hs = 0.6, 1.2
    assert app.ops.fresing.day_weather() == {"FINISHED"}
    assert w.real_sun and w.real_film and w.real_hour == 14 and w.rain == 1 and w.wind == 8
    sea = scene.fresing.sea
    assert sea.type == "NORTH_SEA" and sea.hs == 4 and sea.tp == 9 and sea.from_deg == 90
    assert sea.beaufort == 8 and sea.swell_hs == sea.swell2_hs == 0
    w.rain, sea.tp = 0.25, 10
    assert w.rain == 0.25 and sea.tp == 10 and len(calls) == 2


@pytest.mark.parametrize("status,words", [(403, "refused"), (429, "busy"), (200, "read"), (0, "too long")])
def test_one_sentence_and_no_retry(app, setup, monkeypatch, status, words):
    day, fetch, scene, form = setup
    calls = []

    def reply(job, *args, **kw):
        calls.append(1)
        if not status:
            job.asked.append(args[1])
            job._late = True
            raise fetch.Refused("timeout")
        return status, {}, b"{"

    monkeypatch.setattr(fetch, "_request", reply)
    fetch.agree(("weather",))
    assert app.ops.fresing.day_forecast() == {"FINISHED"}
    job = fetch.job()
    assert job.wait() == "failed"
    assert words in job.error and job.error.count(".") == 1 and calls == [1]
    assert not form.source and not day.folder().exists()
    assert app.ops.fresing.day_forecast() == {"FINISHED"}
    assert fetch.job().wait() == "failed" and words in fetch.job().error and calls == [1]


def test_expiry_and_conditional_request(app, setup, monkeypatch):
    import time
    from email.utils import formatdate
    day, fetch, scene, form = setup
    air, _ = json.loads(DAYS.read_text())["clear"]
    clock = time.time()
    modified = formatdate(clock - 1200, usegmt=True)
    calls = []

    def reply(job, *args, headers, **kw):
        calls.append(headers)
        if len(calls) == 1:
            return 200, {"last-modified": modified, "expires": formatdate(clock + 15000, usegmt=True)}, json.dumps(air).encode()
        return 304, {}, b""

    monkeypatch.setattr(fetch, "_request", reply)
    fetch.agree(("weather",))
    for delta, count in ((0, 1), (14400, 1), (15100, 2), (15200, 2)):
        monkeypatch.setattr(fetch.time, "time", lambda: clock + delta)
        assert app.ops.fresing.day_forecast() == {"FINISHED"}
        assert fetch.job().wait() == "done" and len(calls) == count
    assert calls[-1]["If-Modified-Since"] == modified and form.cloud == 0


def test_typed_past_day_keeps_the_sea_unless_requested(app, setup, monkeypatch):
    day, fetch, scene, form = setup
    w = scene.fresing.weather
    w.real_year = 2010
    form.cloud, form.speed, form.sight, form.snow = 90, 12.3, 0.35, 1
    assert app.ops.fresing.day_forecast() == {"CANCELLED"}
    assert app.ops.fresing.day_weather() == {"FINISHED"}
    assert w.snow == 0.5 and w.visibility == 350 and w.real_year == 2010
    assert scene.fresing.sea.type == "CUSTOM" and not fetch.job()
    for pol in (place_store.Policy("off"), place_store.Policy("on", {"map": "https://example.org/"})):
        with pytest.raises(fetch.Refused):
            day.may_ask(pol)


def test_date_range():
    from datetime import timedelta
    assert M.can_fetch(WHEN.replace(minute=0), WHEN)
    assert M.can_fetch(WHEN + timedelta(days=8), WHEN)
    assert not M.can_fetch(WHEN - timedelta(days=1), WHEN)
    assert not M.can_fetch(WHEN + timedelta(days=10), WHEN)


def test_the_two_requests_on_the_wire_and_reopening_offline(app, tmp_path, monkeypatch):
    """Use a loopback MET stand-in. Every header and address comes through the real fetch path."""
    import gzip
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    from fresing_render.blender import day_weather as day, place_fetch as fetch, place_sun
    calls = []
    pair = json.loads(DAYS.read_text())["snow"]

    class Server(BaseHTTPRequestHandler):
        def do_GET(self):
            calls.append((self.path, self.headers))
            self.send_response(200)
            self.send_header("Content-Encoding", "gzip")
            self.end_headers()
            self.wfile.write(gzip.compress(json.dumps(pair["oceanforecast" in self.path]).encode()))

    app.ops.wm.read_factory_settings(use_empty=True)
    scene = app.context.scene
    scene.fresing.live_update = False
    scene.fresing.background = "QUAY"
    place_sun.set_up_example(scene)
    project = str(tmp_path / "Météo.blend")
    app.ops.wm.save_as_mainfile(filepath=project)
    monkeypatch.setenv(fetch.ENV, str(tmp_path / "settings" / "yes.json"))
    monkeypatch.setattr(fetch, "_online", lambda: True)
    monkeypatch.setattr(fetch, "_proxy_for", lambda p: "")
    monkeypatch.setattr(M, "can_fetch", lambda *_: True)
    monkeypatch.setattr(fetch, "_JOB", [None])
    with HTTPServer(("127.0.0.1", 0), Server) as server:
        base = f"http://127.0.0.1:{server.server_port}/"
        monkeypatch.setattr(fetch, "policy", lambda: place_store.Policy("ask", {"weather": base}))
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            form = app.context.window_manager.fresing_day
            form.waves = True
            assert app.ops.fresing.day_forecast(consent=base) == {"FINISHED"}
            assert fetch.job().wait(10) == "done", fetch.job().error
            assert form.snow > 4 and form.waves and scene.fresing.weather.snow == 0
            assert app.ops.fresing.day_forecast(action="withdraw") == {"FINISHED"}
            assert ("weather", base) not in fetch.agreed()
        finally:
            server.shutdown()
            worker.join()
    assert len(calls) == 2
    for i, (path, headers) in enumerate(calls):
        product = ("locationforecast", "oceanforecast")[i]
        assert path == f"/{product}/2.0/complete?lat=51.9500&lon=4.1300"
        assert headers["User-Agent"] == fetch.user_agent() and headers["Accept-Encoding"] == "gzip"
    monkeypatch.setattr(fetch, "_online", lambda: False)
    app.ops.wm.open_mainfile(filepath=project)
    assert app.ops.fresing.day_forecast(action="saved") == {"FINISHED"}
    assert app.ops.fresing.day_weather() == {"FINISHED"}
    assert app.context.scene.fresing.weather.snow == 1


def test_report_draws_all_controls_before_use(app, setup):
    from types import SimpleNamespace
    day, fetch, scene, form = setup
    steps = []

    class Layout:
        def box(self):
            return self

        def row(self, **kw):
            return self

        def column(self, **kw):
            return self

        def prop(self, group, name):
            assert name in group.bl_rna.properties
            steps.append(name)

        def label(self, text, **kw):
            steps.append(text)

        def operator(self, name, **kw):
            steps.append(kw.get("text", name))
            return SimpleNamespace()

    day.draw(Layout(), app.context)
    assert steps == ["shown"]
    form.shown = form.waves = True
    day.draw(Layout(), app.context)
    assert "I agree, get forecast" in steps and not fetch.job()
    assert steps[-1] == "fresing.day_weather"
    assert all(key in steps for key in vars(M.Report()))
    assert scene.fresing.weather.clouds != form.cloud / 100


@pytest.mark.parametrize("details", [{}, {"sea_surface_wave_height": 1}, {"sea_surface_wave_height": -2}])
def test_broken_and_missing_waves_do_not_replace_the_sea(details):
    air, waves = json.loads(DAYS.read_text())["grey"]
    waves["properties"]["timeseries"][0]["data"]["instant"]["details"] = details
    report, note = M.forecast(WHEN, air, waves)
    assert M.NO_WAVES in note and not report.waves
    assert M.to_app(report, 90, 180)[1] == {}
