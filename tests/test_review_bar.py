"""Task 0779: the review's card bar without Blender – where its pieces lie, what is under a click, on which side of the
model it stands, typed values and marks in words."""
import datetime
import math

import pytest

from fresing_render.core import review_bar as B

W = lambda text, size: len(text) * size * 0.55                                                        # noqa: E731


def card(**more):
    c = {"i": 3, "n": 12, "title": "Boom", "sub": "Joint · turns about Y · on 'Slew' · moves 14 parts",
         "state": "not checked yet", "state_level": "", "locked": False, "small": False,
         "slider": {"at": 0.4, "lo": "0°", "hi": "60°", "now": "24°"}, "playing": False, "no_move": "",
         "fields": [{"id": f"-1:{k}", "words": w, "now": n, "on": k == "rot_max"} for k, w, n in
                    (("value", "test value", "24°"), ("use_limits", "limits on / off", "on"),
                     ("rot_min", "lowest angle", "0°"), ("rot_max", "highest angle", "60°"),
                     ("flip", "Try the other way round", ""))],
         "box": "60°", "typing": False, "try": "", "no_try": "",
         "checks": [{"level": "problem", "says": "Limit too small: the step 'Boom up' takes 'Boom' to 75°, its limit "
                                                 "stops it at 60°"}, {"level": "fine", "says": "Way round is right"}],
         "said": "", "checked": False, "deep": False, "busy": False}
    c.update(more)
    return c


def ids(lay, off=False):
    return {i["id"] for i in lay["items"] if i["id"] and i["off"] == off}


@pytest.mark.parametrize("width", [330, 480, 700, 920])
@pytest.mark.parametrize("s", [1.0, 1.5])
@pytest.mark.parametrize("more", [{}, {"small": True}, {"locked": True}, {"try": "Boom highest angle 80°"},
                                  {"slider": None, "no_move": "Nothing drives this motion yet"},
                                  {"title": "A very long name of a motion " * 5, "said": "so " * 200},
                                  {"checks": [{"level": "look", "says": "word " * 120}] * 6}, {"fields": []}])
def test_everything_lies_on_the_card_and_nothing_overlaps(width, s, more):
    lay = B.layout(card(**more), width * s, s, W)
    items = lay["items"]
    for it in items:
        assert it["x"] >= 0 and it["x"] + it["w"] <= lay["w"] + 0.5, it
        assert it["y"] >= -0.5 and it["y"] + it["h"] <= lay["h"] + 0.5, it
    for i, a in enumerate(items):
        for b in items[i + 1:]:
            assert (a["x"] + a["w"] <= b["x"] + 0.5 or b["x"] + b["w"] <= a["x"] + 0.5
                    or a["y"] + a["h"] <= b["y"] + 0.5 or b["y"] + b["h"] <= a["y"] + 0.5), (a, b)


def test_the_card_keeps_its_height_from_motion_to_motion():
    """The panel-stays-still rule: a check, a try or a message never moves the buttons."""
    hs = {round(B.layout(card(**m), 920, 1.0, W)["h"], 3) for m in
          ({}, {"checks": []}, {"try": "x"}, {"said": "x"}, {"fields": []}, {"slider": None}, {"busy": True})}
    assert len(hs) == 1


def test_what_can_be_pressed():
    assert {"back", "next", "close", "small", "play", "slider", "box", "mark", "check"} <= ids(B.layout(card(), 920, 1, W))
    assert {"apply", "reset", "try"} <= ids(B.layout(card(), 920, 1, W), off=True)
    t = B.layout(card(**{"try": "Boom highest angle 80°"}), 920, 1, W)
    assert {"apply", "reset"} <= ids(t) and {"mark", "check"} <= ids(t, off=True)       # no mark on a tried value
    locked = B.layout(card(locked=True), 920, 1, W)
    assert ids(locked) | ids(locked, True) == {"back", "next", "close", "small", "play", "slider"}
    assert "back" in ids(B.layout(card(i=1), 920, 1, W), off=True)


def test_a_press_on_the_card_never_reaches_the_model():
    lay = B.layout(card(), 920, 1, W)
    for it in lay["items"]:
        got = B.hit(lay, it["x"] + it["w"] / 2, it["y"] + it["h"] / 2)
        assert got["id"] == (it["id"] if it["kind"] in ("button", "box", "slider") and not it["off"] else "card")
    assert B.hit(lay, -1, 5) is None and B.hit(lay, 5, lay["h"] + 1) is None
    sl = next(i for i in lay["items"] if i["id"] == "slider")
    assert B.slider_at(sl, sl["x"] - 50) == 0 and B.slider_at(sl, sl["x"] + sl["w"] * 0.25) == pytest.approx(0.25)


def test_the_side_with_fewer_moving_parts():
    low, high = (100, 10, 900, 200), (100, 700, 900, 890)
    assert B.side(None, low, high) == "low"
    assert B.side((300, 50, 500, 400), low, high) == "high"
    assert B.side((300, 400, 500, 860), low, high) == "low"
    assert B.side((300, 0, 500, 900), low, high) == "low" and B.side((300, 0, 500, 900), low, high, "high") == "high"
    assert B.side((300, 500, 500, 860), low, high, "high") == "low"


def test_typed_values():
    assert B.parse("80", "deg") == pytest.approx(math.radians(80))
    assert B.parse("-12,5°", "deg") == pytest.approx(math.radians(-12.5))
    assert B.parse("120", "mm") == pytest.approx(0.12) and B.parse("0.5 m", "mm") == pytest.approx(0.5)
    assert B.parse("4 in", "mm") == pytest.approx(0.1016)
    assert B.parse("2,5 s", "s") == 2.5 and B.parse("40 %", "%") == 40 and B.parse("-0.5", "") == -0.5
    for bad in ("", "x", "nan", "inf", "1..2"):
        for unit in ("deg", "mm", "s", ""):
            with pytest.raises(ValueError) as e:
                B.parse(bad, unit)
            assert len(str(e.value)) > 8


def test_a_mark_in_words():
    now = datetime.date(2026, 12, 22)
    assert B.day("2026-12-12T12:00:00.000Z", now) == "12 Dec" and B.day("2025-12-12T12:00:00Z", now) == "12 Dec 2025"
    assert B.day("rubbish") == ""
    assert B.fallen('The joint "Boom" is no longer checked: its limits changed', "12 Dec") == \
        "Its limits changed since it was checked on 12 Dec"


def test_every_piece_says_what_it_does():
    lay = B.layout(card(**{"try": "x"}), 920, 1, W)
    for it in lay["items"]:
        if it["kind"] in ("button", "box", "slider"):
            assert len(B.hint_of(it["id"])) > 10, it["id"]
