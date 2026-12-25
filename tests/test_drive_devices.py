"""Controllers to drive with (task 0846e), without Windows and without Blender: ``core/gamepad.py`` against a stand-in of Windows'
own call, ``core/drive_devices.py`` with made-up controllers. In the app: tests/test_drive_live_device.py."""

import ctypes
import json
import math
import sys

import pytest

from fresing_render.core import drive_devices as DD
from fresing_render.core import drive_models
from fresing_render.core import gamepad as GP
from fresing_render.core.drive_controls import BINDINGS, Axis, ControlsMap, pad_binding, wheel_binding

PARTS = GP.PARTS


# ------------------------------------------------------------------------------------------------ Windows' call

class Dll:
    """XInputGetState as Windows has it: fills the state it is handed and says 0, or 1167 for an empty place."""

    def __init__(self, **pads):
        self.pads = {int(k[1:]): v for k, v in pads.items()}
        self.calls = []

    def XInputGetState(self, slot, ref):  # noqa: N802
        self.calls.append(slot)
        got = self.pads.get(slot)
        if isinstance(got, Exception):
            raise got
        if got is None:
            return GP.NOT_THERE
        g = ref._obj.Gamepad
        for name, v in got.items():
            setattr(g, name, v)
        return GP.OK


class Clock:
    t = 100.0

    def __call__(self):
        return self.t


def test_the_two_structures_are_as_long_as_windows_wants_them():
    assert ctypes.sizeof(GP.GAMEPAD) == 12 and ctypes.sizeof(GP.STATE) == 16
    assert GP.STATE.Gamepad.offset == 4
    assert [getattr(GP.GAMEPAD, n).offset for n, _t in GP.GAMEPAD._fields_] == [0, 2, 3, 4, 6, 8, 10]


def test_the_raw_numbers_by_name():
    raw = GP.Pads(Dll(p0={"sThumbLX": 32767, "sThumbLY": -32768, "sThumbRX": -16384, "bRightTrigger": 255, "bLeftTrigger": 51,
                          "wButtons": 0x1000 | 0x0100 | 0x0001}), Clock()).look()[0][1]
    assert raw["left_x"] == 1.0 and raw["left_y"] == -1.0 and raw["right_x"] == pytest.approx(-0.5, abs=1e-3)
    assert raw["right_trigger"] == 1.0 and raw["left_trigger"] == pytest.approx(0.2)
    assert {n for n in GP.BUTTONS if raw[n]} == {"a", "left_bumper", "up"}
    assert set(raw) == {p.name for p in PARTS}                          # every number has its words, and no other
    assert sum(GP.BUTTONS.values()) == 0xF3FF and len(set(GP.BUTTONS.values())) == 14


def test_an_empty_place_is_asked_only_now_and_then():
    clock = Clock()
    dll = Dll(p1={})
    pads = GP.Pads(dll, clock)
    assert [d.name for d, _r in pads.look()] == ["Controller 2"] and sorted(dll.calls) == [0, 1, 2, 3]
    dll.calls.clear()
    for _ in range(120):                                                # two seconds of a drive
        clock.t += 1 / 60
        pads.look()
    assert dll.calls.count(1) == 120 and 3 <= len(dll.calls) - 120 <= 4
    dll.pads[3] = {}                                                    # plugged in: seen within two seconds
    t = clock.t
    while len(pads.look()) < 2:
        clock.t += 1 / 60
    assert clock.t - t < 2.1
    dll.pads.pop(1)                                                     # pulled out: gone at once
    assert [d.id for d, _r in pads.look()] == ["pad 4"]
    clock.t += 60.0                                                     # after a pause all of them at once
    dll.calls.clear()
    pads.look()
    assert sorted(dll.calls) == [0, 1, 2, 3]


def test_a_call_that_fails_is_no_controller():
    dll = Dll(p0=OSError("access violation"), p1={})
    pads = GP.Pads(dll, Clock())
    assert [d.id for d, _r in pads.look()] == ["pad 2"] and pads.codes[0] == -1 and pads.why == ""


@pytest.mark.skipif(sys.platform == "win32", reason="a controller may be plugged in")
def test_no_windows_no_controller():
    pads = GP.Pads()
    assert pads.look() == [] and "Windows" in pads.why


def test_a_windows_without_the_dll(monkeypatch):
    def no(name, **kw):
        asked.append((name, kw))
        raise OSError(name)
    asked = []
    monkeypatch.setattr(GP.sys, "platform", "win32")
    monkeypatch.setattr(GP.ctypes, "WinDLL", no, raising=False)
    pads = GP.Pads()
    assert pads.look() == [] and "xinput1_4.dll" in pads.why
    assert [n for n, _k in asked] == list(GP.DLLS) and all(k == {"winmode": 0x800} for _n, k in asked)      # System32 only
    pads.look()
    assert len(asked) == 2                                              # not looked for again at every tick


def test_the_dll_is_opened_with_its_types(monkeypatch):
    class Fn:
        argtypes = restype = None

        def __call__(self, slot, ref):
            return GP.NOT_THERE

    class Win:
        XInputGetState = Fn()
    monkeypatch.setattr(GP.sys, "platform", "win32")
    monkeypatch.setattr(GP.ctypes, "WinDLL", lambda name, winmode: Win(), raising=False)
    pads = GP.Pads(clock=Clock())
    assert pads.look() == [] and pads.why == "" and pads.said == "xinput1_4.dll"
    assert Win.XInputGetState.argtypes == [ctypes.c_uint32, ctypes.POINTER(GP.STATE)] and Win.XInputGetState.restype is ctypes.c_uint32


# ------------------------------------------------------------------------------------------------ which one counts

def two(**kw):
    a, b = (DD.MadeUp(PARTS, {}, n, id=n) for n in ("A", "B"))
    return a, b, DD.Devices([a.look, b.look], **kw)


def test_the_one_that_is_touched():
    a, b, dev = two()
    a.raw, b.raw = {"left_x": 0.0, "a": 0.0}, {"right_trigger": 0.0, "left_x": 0.0}
    assert dev.read() == a.raw and dev.name == "A"
    b.raw = {"right_trigger": 0.5}
    assert dev.read() == {"right_trigger": 0.5} and dev.name == "B" and dev.kind == "pad"
    a.raw = {"left_x": 0.3}                                             # a worn stick beside its middle: nobody touched it
    assert dev.read() == {"right_trigger": 0.5} and dev.name == "B"
    a.raw = {"a": 1.0}                                                  # the newest touch counts, though B is still held
    dev.read()
    assert dev.name == "A"
    dev.read()
    assert dev.name == "A"
    b.raw = {"right_trigger": 0.0, "left_x": 0.0}
    dev.read()
    b.raw = {"left_x": -1.0}
    dev.read()
    assert dev.name == "B"


def test_a_controller_that_lies_on_its_trigger_never_drives_off():
    a, b, dev = two()
    a.raw = {"right_trigger": 1.0}
    for _ in range(5):
        assert dev.read() == {"right_trigger": 0.0}
    b.raw = {"right_trigger": 0.6}                                      # B too was held before the drive began
    dev.begin()
    assert dev.read() == {"right_trigger": 0.0}
    b.raw = {"right_trigger": 0.0}
    dev.read()
    b.raw = {"right_trigger": 0.6}
    assert dev.read() == b.raw and dev.name == "B"
    a.raw = {"right_trigger": 0.0}
    dev.read()
    a.raw = {"right_trigger": 1.0}                                      # seen at rest: now it counts
    assert dev.read() == a.raw and dev.name == "A"


def test_pulled_out_and_back():
    a, b, dev = two()
    b.raw, a.raw = None, {"right_trigger": 0.0}
    dev.read()
    a.raw = {"right_trigger": 1.0}
    keys = ControlsMap({"go": Axis("pedal"), "steer": Axis("return")})
    assert keys.tick((), (), dev, 0.1).go == 1.0
    a.raw = None
    c = keys.tick({"LEFT"}, ["LEFT"], dev, 1.0)
    assert c.go == 0.0 and c.steer == 1.0 and keys.lost and not c.analog and dev.name == ""
    b.raw = {}                                                          # another one that nobody touches does not take over
    assert dev.read() is None and dev.name == ""
    a.raw = {"right_trigger": 1.0}                                      # back with its trigger down: first let go
    assert dev.read() == {"right_trigger": 0.0} and dev.name == "A"
    a.raw = {"right_trigger": 0.0}
    dev.read()
    a.raw = {"right_trigger": 1.0}
    assert keys.tick((), (), dev, 0.1).go == 1.0 and not keys.lost
    a.raw = None
    b.raw = {"b": 0.0}
    dev.read()
    b.raw = {"b": 1.0}
    assert dev.read() == {"b": 1.0} and dev.name == "B"


def test_another_program_in_front():
    front = [True]
    a, b, dev = two(in_front=lambda: front[0])
    a.raw = {"right_trigger": 0.0}
    dev.read()
    a.raw = {"right_trigger": 1.0}
    assert dev.read() == a.raw
    front[0] = False
    assert dev.read() == {} and dev.name == "A"
    b.raw = {"right_trigger": 1.0}                                      # a game that is played with B meanwhile
    assert dev.read() == {}
    front[0] = True
    for _ in range(3):                                                  # still held when the app is back: first let go
        assert dev.read() == {"right_trigger": 0.0} and dev.name == "A"
    a.raw = {"right_trigger": 0.0}
    dev.read()
    a.raw = {"right_trigger": 1.0}
    assert dev.read() == a.raw


REST_AT = [{"right_trigger": 0.12}, {"left_x": -0.3}, {"right_x": -0.26, "left_x": 0.2}, {"left_trigger": 0.34}, {"right_trigger": 1.0},
           {"right_x": 0.5}, {"left_bumper": 1.0}]


@pytest.mark.parametrize("rest", REST_AT)
@pytest.mark.parametrize("kind", drive_models.kinds())
def test_a_worn_controller_never_drives_by_itself_and_still_works(kind, rest):
    """The independent reader's faults 1 and 3: a part that rests beside its middle, or is stuck, moves nothing – and does not
    make the rest of the controller dead."""
    a = DD.MadeUp(PARTS, {p.name: rest.get(p.name, 0.0) for p in PARTS})
    dev = DD.Devices([a.look])
    keys = ControlsMap(drive_models.make(kind).axes)
    for _ in range(60):
        assert not keys.touched(dev)
        assert keys.tick((), (), dev, 1 / 60).axes() == (0.0,) * 4
    stuck = "right_trigger" in rest
    go = "left_trigger" if stuck else "right_trigger"
    a.raw = {**a.raw, go: 1.0}
    assert keys.touched(dev)
    for _ in range(20):
        c = keys.tick((), (), dev, 1 / 60)
    assert abs(c.go) > 0.1 and c.steer == c.side == c.spin == 0.0
    v = {}
    a.raw = {**a.raw, go: 0.0}                                          # let go: a lever stays, nothing creeps on
    keys.tick((), (), dev, 1 / 60)
    v = keys.value["go"]
    for _ in range(600):
        keys.tick((), (), dev, 1 / 60)
    assert keys.value["go"] == v


def test_a_trigger_that_was_held_a_little_at_the_start():
    a = DD.MadeUp(PARTS, {"right_trigger": 0.3, "left_y": 0.3})
    dev = DD.Devices([a.look])
    assert dev.read() == {"right_trigger": 0.0, "left_y": 0.0}
    a.raw = {"right_trigger": 0.0, "left_y": 0.0}                       # let go: no pull the other way
    assert dev.read() == {"right_trigger": 0.0, "left_y": 0.0}
    a.raw = {"right_trigger": 0.4, "left_y": -1.0}
    assert dev.read() == {"right_trigger": 0.4, "left_y": -1.0}


def test_a_source_that_fails_leaves_the_others():
    a = DD.MadeUp(PARTS, {"a": 0.0})

    def bad():
        raise RuntimeError("x")
    dev = DD.Devices([bad, a.look])
    assert [d for d, _r in dev.look()] == [a] and dev.read() == {"a": 0.0}


# ------------------------------------------------------------------------------------------------ what starts a drive

def test_asking_whether_it_is_touched_changes_nothing():
    a = DD.MadeUp(PARTS, {p.name: 0.0 for p in PARTS})
    dev = DD.Devices([a.look])
    keys = ControlsMap({"go": Axis("lever"), "steer": Axis("return")})
    keys.set({"go": 0.6})
    assert not keys.touched(dev) and not keys.touched(None)
    a.raw = {"a": 1.0}
    assert not keys.touched(dev) and keys.touched(dev, stop=True)
    a.raw = {"right_x": 1.0}                                            # sideways: this one has no such axis
    assert not keys.touched(dev)
    a.raw = {"right_trigger": 0.3}
    assert keys.touched(dev) and keys.value["go"] == 0.6
    wheel = DD.MadeUp(PARTS, {"wheel": 0.4}, kind="wheel", key="wheel")
    keys.binding = None
    assert not keys.touched(DD.Devices([wheel.look]))                   # a wheel that stands turned is no wish to go
    wheel.raw = {"wheel": 0.4, "throttle": 0.5}
    d = DD.Devices([wheel.look])
    wheel.raw = {"wheel": 0.4}
    d.read()
    wheel.raw = {"wheel": 0.4, "throttle": 0.5}
    assert keys.touched(d) and keys.tick((), (), d, 0.01).wheel == pytest.approx(-0.4 * math.radians(450))


@pytest.mark.parametrize("kind", drive_models.kinds())
def test_every_kind_starts_and_steers_with_a_controller(kind):
    keys = ControlsMap(drive_models.make(kind).axes)
    a = DD.MadeUp(PARTS, {p.name: 0.0 for p in PARTS})
    dev = DD.Devices([a.look])
    dev.read()
    a.raw = {"right_trigger": 1.0, "left_x": -1.0}
    assert keys.touched(dev)
    for _ in range(30):
        c = keys.tick((), (), dev, 1 / 60)
    assert c.go > 0.15 and c.steer == 1.0
    a.raw = {"left_trigger": 1.0}
    for _ in range(90):
        c = keys.tick((), (), dev, 1 / 60)
    assert c.go < -0.3


# ------------------------------------------------------------------------------------------------ what does what

def test_the_standard_in_words():
    b = pad_binding()
    words = {f: dict(DD.halves(PARTS)).get(DD.used(b, f)) for f in DD.TITLES}
    assert words == {"go+": "Right trigger", "go-": "Left trigger", "steer+": "Left stick left", "steer-": "Left stick right",
                     "side+": "Right stick left", "side-": "Right stick right", "spin+": "Left bumper", "spin-": "Right bumper",
                     "stop": "A", "fine": "B"}


@pytest.mark.parametrize("function", list(DD.TITLES))
def test_every_function_takes_every_half_and_keeps_the_others(function):
    for start in (pad_binding(), wheel_binding()):
        others = {f: DD.used(start, f) for f in DD.TITLES if f != function}
        for half, _t in DD.halves(PARTS, function):
            b = DD.put(start, function, half, PARTS)
            assert DD.used(b, function) == half and {f: DD.used(b, f) for f in others} == others
            raw = {half[:-1]: 1.0 if half.endswith("+") else -1.0}
            assert DD.level(b, function, raw) == 1.0
            assert DD.level(b, function, {half[:-1]: -raw[half[:-1]]}) == 0.0
            if function not in ("stop", "fine"):
                v = b.value(function[:-1], raw)
                assert v == pytest.approx(1.0 if function.endswith("+") else -1.0) or DD.used(b, function[:-1] + ("-" if function.endswith("+") else "+")) == half
            assert type(b).from_dict(json.loads(json.dumps(b.to_dict()))) == b
        none = DD.put(start, function, "", PARTS)
        assert DD.used(none, function) == "" and {f: DD.used(none, f) for f in others} == others
        assert start == (pad_binding() if start.turn == 0 else wheel_binding())           # never changed in place


def test_a_stick_taken_apart_steers_as_before():
    b = pad_binding()
    c = DD.put(DD.put(b, "steer+", "left_x-", PARTS), "steer-", "left_x+", PARTS)
    for x in (-1.0, -0.6, -0.26, -0.1, 0.0, 0.1, 0.4, 1.0):
        assert c.value("steer", {"left_x": x}) == pytest.approx(b.value("steer", {"left_x": x}))
        assert DD.level(b, "steer+", {"left_x": x}) == pytest.approx(max(0.0, b.value("steer", {"left_x": x})))
    assert c != b and DD.same(c, b) and DD.same(b, c)                   # said in two ways: Reset has nothing to do
    turned = DD.put(DD.put(b, "steer+", "left_x+", PARTS), "steer-", "left_x-", PARTS)
    assert turned.value("steer", {"left_x": 1.0}) == 1.0 and not DD.same(turned, b)
    assert not DD.same(DD.put(b, "stop", "x+", PARTS), b) and not DD.same(DD.with_dead_zone(b, PARTS, 0.3), b)


def test_what_cannot_be_is_refused_in_words():
    with pytest.raises(ValueError, match="Stop cannot"):
        DD.put(pad_binding(), "stop", "left_x+", PARTS)
    with pytest.raises(ValueError, match="cannot"):
        DD.put(pad_binding(), "go+", "nose+", PARTS)
    with pytest.raises(ValueError):
        DD.put(pad_binding(), "fly+", "a+", PARTS)


def test_the_dead_zone_is_the_sticks_only():
    b = DD.with_dead_zone(pad_binding(), PARTS, 0.3)
    assert b.value("steer", {"left_x": 0.29}) == 0.0 and b.value("side", {"right_x": 0.29}) == 0.0
    assert b.value("go", {"right_trigger": 0.1}) > 0.0 and DD.dead_zone(b, PARTS) == 0.3
    assert DD.dead_zone(DD.with_dead_zone(b, PARTS, 9.0), PARTS) == DD.DEAD_MAX
    assert DD.dead_zone(DD.with_dead_zone(b, PARTS, -1.0), PARTS) == 0.0
    assert DD.dead_zone(DD.put(b, "go+", "left_y+", PARTS), PARTS) == 0.3


def test_the_screen_names_the_parts():
    a = DD.MadeUp(PARTS, {})
    got = DD.caps(a, pad_binding(), {"right_trigger": 0.5, "left_x": 0.8}, ("go", "steer"))
    assert got == [("Right trigger", "go", True), ("Left trigger", "brake, back", False), ("Left stick", "steer", True),
                   ("A", "stop", False), ("B", "slow", False)]
    b = DD.put(pad_binding(), "steer-", "x+", PARTS)
    assert [c for c, _w, _on in DD.caps(a, b, {}, ("steer",))] == ["Left stick left", "X", "A", "B"]
    assert DD.moved(PARTS, {"left_y": -0.9, "x": 1.0, "left_x": 0.2}) == ["Left stick down", "X"]


# ------------------------------------------------------------------------------------------------ what the user set

def test_the_users_choices_are_kept(tmp_path):
    path = str(tmp_path / "sub" / DD.FILE_NAME)
    assert DD.load(path) == ({}, "")
    b = DD.put(pad_binding(), "go+", "left_y+", PARTS)
    DD.save(path, {"pad": b})
    assert DD.load(path) == ({"pad": b}, "") and [p.name for p in (tmp_path / "sub").iterdir()] == [DD.FILE_NAME]
    DD.save(path, {})
    assert not list((tmp_path / "sub").iterdir())
    DD.save(path, {})


@pytest.mark.parametrize("text", ["", "{", "[]", '{"format": "x"}', '{"format": "fresing-devices", "devices": 3}', "[" * 100000])
def test_a_broken_file_is_put_aside(tmp_path, text):
    path = tmp_path / DD.FILE_NAME
    path.write_text(text)
    own, said = DD.load(str(path))
    assert own == {} and "standard" in said and len(list(tmp_path.glob("*.broken-*"))) == 1


def test_a_file_with_nonsense_in_it_never_stops_the_app(tmp_path):
    path = tmp_path / DD.FILE_NAME
    path.write_text(json.dumps({"format": DD.FORMAT, "version": 7, "devices": {
        "pad": {"axes": {"go": [{"name": "right_trigger", "dead": "x", "end": None, "rest": 10 ** 400}, 5], "nose": 1}, "stop": 4,
                "turn": 10 ** 400},
        "other": 5, "third": {"axes": []}}}))
    own, said = DD.load(str(path))
    assert set(own) == {"pad"} and said == "" and own["pad"].value("go", {"right_trigger": 1.0}) == 1.0
    assert BINDINGS["pad"]() == pad_binding()
