"""Task 0777: the try's rules without Blender (fresing_render/core/review_try.py) – the stamp read back with its checks,
the words, numbers that differ never printed the same, "is a try open on this value / this thing?"."""

import json
import math

from fresing_render.core import review_try as C

rad = math.radians


def _t(field="rot_max", value=rad(80), before=rad(75), kind="joint", id="j-1", name="Boom", also=()):
    at = C.address(kind, id, name, field)
    return C.make(at, field, f"{name} highest angle 80°", "highest angle", "deg", "setting", before, value, value,
                  list(also), "2026-12-21T10:00:00Z", [])


def test_the_stamp_reads_back_and_broken_ones_are_said_broken():
    t = _t()
    assert C.read(C.dumps(t)) == t
    assert C.read(None) is None and C.read("") is None
    for raw in ("{half", 5, json.dumps({"v": 99}), json.dumps(dict(t, at={"kind": "joint"})),
                json.dumps(dict(t, sort="other")), json.dumps(dict(t, also="x")),
                C.dumps(t).replace('"before":1.3089969389957472', '"before":"x"').replace('"v":1', '"v":2')):
        assert C.read(raw) == {"broken": True}, raw


def test_a_stamp_never_holds_nan():
    assert not C.finite(float("nan")) and not C.finite([0.0, float("inf")]) and not C.finite({"a": float("nan")})
    assert C.finite(1.0) and C.finite(True) and C.finite("LINEAR") and C.finite({"origin": [0, 0, 1]})
    try:
        C.dumps(_t(value=float("nan")))
    except ValueError:
        pass
    else:
        raise AssertionError("a NaN went into the stamp")


def test_the_words():
    t = _t()
    assert C.line(t) == "Boom highest angle 80°"
    assert C.blocked_line(t) == "A try is open: Boom highest angle 80° – Apply or Reset"
    assert C.waits("Build & play", t) == "Build & play waits. A try is open: Boom highest angle 80° – Apply or Reset"
    assert C.line(t, "Jib", rad(75)) == "Jib highest angle 75°"
    assert C.gone_line(t) == "The joint is gone – there is nothing to put back"
    assert C.hand_words(t, rad(80)) == ""
    assert C.hand_words(t, rad(60)) == "the value was changed by hand to 60° while the try was open"
    assert "put back" in C.saved_with_try_line(t) and "Boom highest angle 75°" in C.saved_with_try_line(t)


def test_two_numbers_that_differ_are_never_printed_the_same():
    a, b = C.pair("deg", rad(34.96), rad(35))
    assert a != b
    a, b = C.pair("mm", 0.12345, 0.12346)
    assert a != b
    assert C.show("mm", 0.12) == "120 mm" and C.show("s", 2) == "2 s" and C.show("", True) == "on"


def test_a_far_value_is_remarked():
    assert C.remarks("deg", "highest angle", rad(720), rad(720)) == ["720° is more than a full turn – check the number"]
    assert C.remarks("mm", "furthest position", 200.0, 200.0) == ["200000 mm is more than 100 m – check the number"]
    assert C.remarks("deg", "highest angle", rad(80), rad(80)) == []
    assert C.remarks("deg", "highest angle", rad(80), rad(70)) == ["The app holds 'highest angle' at 70° (asked: 80°)"]


def test_is_a_try_open_here():
    side = {"at": C.address("joint", "j-2", "Trolley", "value"), "before": 0.0, "sort": "pose", "preview": False}
    lim = {"at": C.address("joint", "j-1", "Boom", "value"), "before": 0.1, "sort": "setting", "preview": False}
    t = _t(also=[side, lim])
    assert C.on(t, "joint", "j-1", "", "rot_max") == "Boom highest angle is being tried (80°)"
    assert C.on(t, "joint", "j-1")                                  # the thing is locked, not only its value
    assert C.on(t, "joint", "j-1", "", "rot_min") == ""
    assert C.on(t, "joint", "j-9", "Boom", "rot_max") == ""          # another id: never by the name alone
    assert C.on(t, "joint", "", "Boom", "rot_max")                   # no id asked: by the name
    assert C.on(t, "joint", "", "Jib", "rot_max", name_now="Jib")    # renamed under the try
    assert C.on(t, "joint", "j-2", "", "value") == ""                # a pose that moved with it is nobody's work
    assert C.on(t, "joint", "j-1", "", "value").endswith("this value changed with it")
    assert C.on(t, "coupling", "j-1", "", "rot_max")                 # a coupling is its joint
    assert C.on(None, "joint", "j-1") == "" and C.on({"broken": True}, "joint", "j-1") == ""


def test_a_step_is_locked_with_its_animation():
    at = C.address("step", "s-1", "Boom goes up", "to_angle", {"kind": "animation", "id": "a-1", "name": "Boom up"})
    t = C.make(at, "to", "'Boom goes up' target 30°", "target", "deg", "setting", 0.0, rad(30), rad(30), [],
               "2026-12-21T10:00:00Z", [])
    assert C.on(t, "step", "s-1", "", "to")
    assert C.on(t, "animation", "a-1")                                # Duplicate / Remove the animation waits
    assert C.on(t, "animation", "a-1", "", "fps") == ""


def test_every_field_has_words_and_a_known_sort():
    for kind, fields in C.FIELDS.items():
        assert kind in C.KINDS
        for name, f in fields.items():
            assert f.words and f.sort in C.SORTS, (kind, name)
            assert name not in C.NOT_HERE.get(kind, {}), (kind, name)
