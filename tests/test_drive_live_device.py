"""Driving with a controller in the app (task 0846e), a made-up one: ``drive_live.Live.device``, what the screen says, Fresing
Settings > Controllers. The sums: tests/test_drive_devices.py; in a window: tools/ui_test_drive_live.py."""

import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import devices as DV, drive as DR, drive_live as L, lock, ops_drive_live as OPS, surroundings, ui_settings  # noqa: E402
from fresing_render.core import drive_devices as DD, gamepad  # noqa: E402
from fresing_render.core.drive_controls import pad_binding  # noqa: E402

DT = 1.0 / 60.0
REST = {p.name: 0.0 for p in gamepad.PARTS}


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    had = os.environ.get(DV.ENV)
    os.environ[DV.ENV] = str(tmp_path_factory.mktemp("cfg") / DD.FILE_NAME)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()
    os.environ.pop(DV.ENV)
    if had is not None:
        os.environ[DV.ENV] = had


@pytest.fixture()
def pad(monkeypatch):
    monkeypatch.setattr(DV.PADS, "look", lambda: [])                     # a real one on this machine stays out of it
    monkeypatch.setattr(DV, "SOURCES", [])
    monkeypatch.setattr(DV, "DEVICES", DD.Devices(DV.SOURCES, DV.binding_of))
    DV.forget()
    dev = DV.made_up(REST)
    yield dev
    L.stop()
    if os.path.exists(DV.path()):
        os.remove(DV.path())
    DV.forget()


def scene_with_trolley():
    L.stop()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    scene = bpy.context.scene
    ob = surroundings.add_prop(scene, "TOOL_TROLLEY")
    bpy.context.view_layer.update()
    return scene, ob


def go(live, seconds, *held):
    for i in range(int(round(seconds / DT))):
        live.tick(held, held if i == 0 else (), DT)


def test_a_drive_with_the_controller_alone(pad):
    scene, ob = scene_with_trolley()
    live = L.Live(scene, ob, kind="car", preset="Van")
    live.device = DV.for_drive()
    go(live, 0.5)
    assert live.waiting and live.seconds == 0.0 and "Made-up controller" in live.said()
    pad.raw = {"right_trigger": 1.0}
    go(live, 3.0)
    assert not live.waiting and live.speed > 1.0
    pad.raw = {"right_trigger": 1.0, "left_x": -0.7}
    h = live.rec.state.heading
    go(live, 2.0)
    assert live.rec.state.heading > h + 0.1                             # to the left
    pad.raw = {"a": 1.0}
    go(live, 6.0)
    assert abs(live.speed) < 0.01
    way = np.array([r[:3] for r in live.trail])
    item, words = live.keep()
    d = DR.read(item)
    assert d.as_driven and "Take 1" in words
    tr = DR.track_of(scene, item, 25.0)
    for i in range(0, len(tr), 7):
        assert math.hypot(*(np.interp(tr.t[i], way[:, 0], way[:, k + 1]) - (tr.x, tr.y)[k][i] for k in (0, 1))) < 0.005


def test_pulled_out_while_driving_the_keys_go_on(pad):
    scene, ob = scene_with_trolley()
    live = L.Live(scene, ob, kind="car", preset="Van")
    live.device = DV.for_drive()
    live.tick((), (), DT)
    pad.raw = {"right_trigger": 1.0, "left_x": -1.0}
    go(live, 2.0)
    pad.raw = None
    live.tick((), (), DT)
    assert live.keys.lost and live.controls.axes() == (0.0,) * 4 and live.device.name == ""
    t, way = live.seconds, live.metres
    go(live, 2.0, "UP")
    assert live.seconds == pytest.approx(t + 2.0, abs=0.05) and live.metres > way + 2.0
    pad.raw = dict(REST)
    go(live, 0.1)
    pad.raw = {"left_trigger": 1.0}
    u = live.speed
    go(live, 0.5)
    assert live.speed < u and live.device.name == "Made-up controller"
    live.close()


def test_a_stretch_again_waits_for_a_touch(pad):
    scene, ob = scene_with_trolley()
    live = L.Live(scene, ob, kind="car", preset="Van")
    go(live, 4.0, "UP")
    item, _w = live.keep()
    live = L.Live(scene, item=item, again=(0, 0.5))                     # it goes at speed there, its throttle down
    live.device = DV.for_drive()
    go(live, 1.0)
    assert live.waiting and live.speed > 0.5
    pad.raw = {"left_x": 0.8}
    go(live, 1.0)
    assert not live.waiting and live.seconds > 0.9
    live.close()


def test_one_press_of_a_lever_is_one_notch(pad):
    scene, ob = scene_with_trolley()
    live = L.Live(scene, ob, kind="tracked")
    assert live.keys.axes["go"].behaviour == "lever"
    live.device = DV.for_drive()
    live.tick(("UP",), ("UP",), 0.001)
    assert live.controls.go == pytest.approx(0.1)
    live.close()


def test_the_screen_shows_what_the_controller_does(pad):
    scene, ob = scene_with_trolley()
    live = L.Live(scene, ob, kind="car", preset="Van")
    try:
        OPS.HUD.update(live=live, held=set())
        assert len(OPS.rows()) == 2
        live.device = DV.for_drive()
        live.tick((), (), DT)
        pad.raw = {"right_trigger": 1.0}
        live.tick((), (), DT)
        row = OPS.rows()[1]
        assert row[0] == ("Right trigger", "go", True) and ("Left stick", "steer", False) in row
        assert not any("ideways" in w for _c, w, _on in row)            # a car has no such axis
    finally:
        OPS.HUD.update(live=None)
        live.close()


def test_everything_set_to_nothing_leaves_the_keys_on_the_screen(pad):
    scene, ob = scene_with_trolley()
    b = DV.binding_of(pad)
    for f in DD.TITLES:
        b = DD.put(b, f, "", pad.parts)
    DV.change(pad, b)
    live = L.Live(scene, ob, kind="car", preset="Van")
    try:
        OPS.HUD.update(live=live, held=set())
        live.device = DV.for_drive()
        live.tick((), (), DT)
        assert live.device.name and len(OPS.rows()) == 2 and OPS.lay_out(900.0, 1.0, lambda size, t: len(t) * size * 0.5)
    finally:
        OPS.HUD.update(live=None)
        live.close()


class Rec:
    """A layout that writes down what is drawn."""

    def __init__(self, log):
        self.__dict__["log"] = log

    def __setattr__(self, k, v):
        pass

    def label(self, text="", **kw):
        self.log.append(text)

    def progress(self, text="", factor=0.0, **kw):
        self.log.append(round(factor, 2))

    def operator(self, name, text="", **kw):
        self.log.append(text or name)
        return type("P", (), {})()

    def __getattr__(self, name):
        return lambda *a, **k: self


def drawn():
    log = []
    DV.draw_page(Rec(log), bpy.context, None)
    return log


def test_the_page_lists_what_is_there_and_moves(pad):
    pad.raw = {"right_trigger": 1.0, "left_x": -1.0, "y": 1.0}
    log = drawn()
    assert "Made-up controller" in log and log[log.index("Go") + 1:log.index("Go") + 3] == ["Right trigger", 1.0]
    assert log[log.index("Steer right") + 2] == 0.0 and log[log.index("Steer left") + 2] == 1.0
    assert "You move: Left stick left, Right trigger, Y" in log
    assert not any("xbox" in str(t).lower() for t in log)
    pad.raw = None
    assert "No controller is plugged in" in drawn()
    assert DV.PAGE in ui_settings.draw_all(bpy.context) and DV.PAGE in ui_settings.KEYS


def test_a_choice_counts_at_once_and_is_kept(pad):
    use = bpy.ops.fresing.settings_device_use
    assert use(key="pad", function="go+", half="left_y+") == {"FINISHED"}
    assert DD.used(DV.binding_of(pad), "go+") == "left_y+" and os.path.exists(DV.path())
    DV.forget()                                                         # another start of the app
    assert DD.used(DV.binding_of(pad), "go+") == "left_y+"
    dev = DV.for_drive()
    dev.read()
    pad.raw = {"left_y": 1.0}
    dev.read()
    assert dev.binding.value("go", dev.raw) == 1.0
    assert use(key="pad", function="fine", half="-") == {"FINISHED"} and DD.used(DV.binding_of(pad), "fine") == ""
    assert bpy.ops.fresing.settings_device_dead(key="pad", by=0.05) == {"FINISHED"}
    assert DD.dead_zone(DV.binding_of(pad), pad.parts) == pytest.approx(0.3)
    assert bpy.ops.fresing.settings_device_reset(key="pad") == {"FINISHED"}
    assert DV.binding_of(pad) == pad_binding() and not os.path.exists(DV.path())
    assert use(key="pad", function="stop", half="left_x+") == {"CANCELLED"}
    pad.raw = None
    assert use(key="pad", function="go+", half="a+") == {"CANCELLED"}


def test_a_folder_that_cannot_be_written_is_said(pad, monkeypatch, tmp_path):
    (tmp_path / "file").write_text("x")
    monkeypatch.setenv(DV.ENV, str(tmp_path / "file" / "sub" / "x.json"))
    DV.forget()
    with pytest.raises(RuntimeError, match="could not be kept"):
        bpy.ops.fresing.settings_device_use(key="pad", function="go+", half="a+")
    assert DV.binding_of(pad) == pad_binding()


def test_a_name_that_cannot_be_written_is_said(pad):
    DV._OWN.update(read=True, own={"x": DD.Binding(stop="\ud800")})
    with pytest.raises(RuntimeError, match="could not be kept"):
        bpy.ops.fresing.settings_device_use(key="pad", function="go+", half="a+")


def test_the_client_view_may_look():
    assert all(lock.allowed(c.bl_idname) for c in DV.CLASSES)


def test_what_the_pc_check_says(pad):
    assert DV.found() == "controller found: Made-up controller"
    DV.pull_out(pad)
    assert DV.found().startswith("controller: none – skipped")
