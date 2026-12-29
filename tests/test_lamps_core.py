"""Task 0836a: lamps that work, without Blender (``core/lamps.py``): kinds, arcs, states, blinking, real light, shapes."""

from __future__ import annotations

import math
import re

import pytest

from fresing_render.core import lamps as L


def _dir(bearing, up=0.0):
    """The direction to a viewer ``bearing`` degrees to the right of straight ahead (+x)."""
    a = math.radians(bearing)
    return (math.cos(a), -math.sin(a), up)


@pytest.mark.parametrize("k", L._K, ids=lambda k: k.id)
def test_every_kind_is_complete(k):
    assert k.function in L.FUNCTIONS
    assert k.source and re.match(r"(R48 \d|COLREG \d|R65 \d|app)", k.source), k.source
    assert k.group in ("road", "sea", "work")
    assert k.retro or k.id in ("window", "inside", "train_sign", "sign") or k.beam or k.glow > 0.0
    if k.beam:
        assert k.beam.candela > 0 and 0 < k.beam.half_w < 90 and 0 < k.beam.half_h < 90
        assert 0.0 <= k.beam.edge <= 1.0 and k.rank in (1, 2, 3)
    if k.blink:
        assert k.blink in L.BLINK


def test_colours_are_the_rules_colours():
    def hue(k):
        r, g, b = L.KINDS[k].colour
        return "red" if r > 0.9 and g < 0.05 else "green" if g > 0.9 and r < 0.1 else \
            "amber" if r > 0.9 and 0.15 < g < 0.5 else "yellow" if r > 0.9 and 0.5 < g < 0.7 and b < 0.1 else \
            "white" if min(r, g, b) > 0.5 else "?"
    want = {"dipped": "white", "main": "white", "front_position": "white", "reversing": "white", "plate": "white",
            "daytime": "white", "indicator": "amber", "side_marker": "amber", "stop": "red", "tail": "red",
            "rear_fog": "red", "outline_front": "white", "outline_rear": "red", "beacon": "amber",
            "masthead": "white", "side_red": "red", "side_green": "green", "stern": "white", "towing": "amber",
            "round_red": "red", "round_white": "white", "round_green": "green"}
    assert {k: hue(k) for k in want} == want


def _hue(rgb):
    """Linear screen colour -> CIE (x, y)."""
    m = ((0.4124, 0.3576, 0.1805), (0.2126, 0.7152, 0.0722), (0.0193, 0.1192, 0.9505))
    v = [sum(a * c for a, c in zip(row, rgb)) for row in m]
    return v[0] / sum(v), v[1] / sum(v)


@pytest.mark.parametrize("kind, rule, colour", [
    ("dipped", L.R48_COLOURS, "white"), ("daytime", L.R48_COLOURS, "white"), ("reversing", L.R48_COLOURS, "white"),
    ("indicator", L.R48_COLOURS, "amber"), ("side_marker", L.R48_COLOURS, "amber"), ("stop", L.R48_COLOURS, "red"),
    ("tail", L.R48_COLOURS, "red"), ("masthead", L.COLREG_COLOURS, "white"), ("stern", L.COLREG_COLOURS, "white"),
    ("side_red", L.COLREG_COLOURS, "red"), ("side_green", L.COLREG_COLOURS, "green"),
    ("towing", L.COLREG_COLOURS, "yellow"), ("round_red", L.COLREG_COLOURS, "red")])
def test_each_colour_against_the_rules_own_numbers(kind, rule, colour):
    """White and green lie inside the rule's field; amber, red and yellow are stronger there than a screen can show:
    seen from neutral grey they lie in the field's direction (the same hue)."""
    x, y = _hue(L.KINDS[kind].colour)
    pts = rule[colour]
    if colour in ("white", "green"):
        inside = False
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
                inside = not inside
        assert inside, (x, y)
    else:
        turn = [math.degrees(math.atan2(b - 0.3290, a - 0.3127)) for a, b in pts]
        assert min(turn) <= math.degrees(math.atan2(y - 0.3290, x - 0.3127)) <= max(turn), (x, y)


def test_the_dipped_beams_edge():
    """R48 6.2.6.1.2: the edge falls 1.0 to 1.5 % (half as bright there, as the light's soft edge gives it)."""
    b = L.KINDS["dipped"].beam
    cos_edge = math.cos(math.radians(b.half_w))
    half = math.acos(1.0 - 0.5 * b.edge * (1.0 - cos_edge))         # the light's soft edge runs in the cosine
    up = math.tan(half) / math.tan(math.radians(b.half_w)) * math.tan(math.radians(b.half_h))
    slope = math.tan(math.radians(b.tilt) + math.atan(up))
    assert L.CUT_OFF[1] - 0.001 <= slope <= L.CUT_OFF[0] + 0.001, slope


def test_places_on_the_vehicle():
    ok = [L.Lamp("dipped.L", "dipped", (0, 0.92, 0.75), w=0.17, h=0.17), L.Lamp("fog", "rear_fog", (-6, 0.4, 0.8), (-1, 0, 0)),
          L.Lamp("side", "side_marker", (-2, 1.25, 0.85), (0, 1, 0)), L.Lamp("work", "work", (0, 0, 3.4))]
    assert L.places(ok, 1.25) == []
    bad = [L.Lamp("a", "dipped", (0, 0.2, 1.6)), L.Lamp("b", "tail", (-6, 1.0, 0.3), (-1, 0, 0))]
    text = "; ".join(L.places(bad, 1.25))
    for part in ("a: up to 1660 mm", "a: 990 mm from the vehicle's side", "a: 280 mm from the one", "b: 240 mm above"):
        assert part in text, text


@pytest.mark.parametrize("kind, seen, gone", [
    ("masthead", (0, 60, -60, 111, -111), (117, -117, 180)),
    ("side_red", (-1, -60, -111), (4, 60, -117, 180)),              # port: ahead to 112.5 degrees on its left
    ("side_green", (1, 60, 111), (-4, -60, 117, 180)),
])
def test_a_ships_light_is_seen_in_its_arc_only(kind, seen, gone):
    assert [L.seen(kind, (1, 0, 0), _dir(b)) for b in seen] == [1.0] * len(seen)
    assert [L.seen(kind, (1, 0, 0), _dir(b)) for b in gone] == [0.0] * len(gone)


def test_stern_and_all_round():
    for b in (180, 120, -120):
        assert L.seen("stern", (-1, 0, 0), _dir(b)) == 1.0
    for b in (0, 105, -105):
        assert L.seen("stern", (-1, 0, 0), _dir(b)) == 0.0
    assert {L.seen("round_red", (1, 0, 0), _dir(b)) for b in range(-180, 180, 15)} == {1.0}
    # masthead + stern together close the circle: 225 + 135 degrees
    assert L.KINDS["masthead"].arc[1] - L.KINDS["masthead"].arc[0] == 225.0
    assert L.KINDS["stern"].arc[1] - L.KINDS["stern"].arc[0] == 135.0


def test_the_other_side_is_mirrored():
    p = L.Lamp("turn.L", "indicator", (0, 0.9, 1.0), (1, 0.2, 0))
    q = L.mirrored(p)
    assert (q.name, q.fn, q.at, q.aim) == ("turn.R", "right", (0, -0.9, 1.0), (1, -0.2, 0))
    assert L.mirrored(L.Lamp("side.L", "side_red", (0, 3, 5))).kind == "side_green"


def test_states():
    for sea, table in ((False, L.STATES), (True, L.SEA_STATES)):
        for s, (label, tip, named) in table.items():
            got = L.state_levels(s, sea)
            assert set(got) == set(L.FUNCTIONS) and set(named) <= set(got) and label and tip
    d, b = L.state_levels("DRIVING"), L.state_levels("BRAKING")
    assert {k for k in d if d[k] != b[k]} == {"stop"}
    assert L.state_levels("TURN_LEFT")["left"] == 1.0 and L.state_levels("TURN_LEFT")["right"] == 0.0
    h = L.state_levels("HAZARD")
    assert h["left"] == h["right"] == 1.0
    with pytest.raises(ValueError, match="no lamp state"):
        L.state_levels("FLYING")


def test_auto_follows_the_floodlights():
    """Auto comes on exactly as the weather's floodlights do."""
    from fresing_render.core import weather as W
    for el in (-20.0, -2.0, 0.0, 2.0, 6.0, 40.0):
        assert L.dusk(el) == pytest.approx(1.0 - W.smoothstep(-2.0, 6.0, el), abs=1e-9)
    assert L.level_now(L.DUSK, None) == 0.0 and L.level_now(L.DAY, None) == 1.0
    assert L.level_now(L.DUSK, -10.0) == 1.0 and L.level_now(L.DAY, -10.0) == 0.0


def test_flashing_rate():
    """Indicators 60 to 120 times a minute; on for part of each period and off for part."""
    for seed in (0.0, 0.3, 1.0):
        r = L.rate("INDICATOR", seed)
        assert 1.0 <= r <= 2.0
        v = [L.blink("INDICATOR", i / 240.0, seed) for i in range(2400)]
        assert max(v) == 1.0 and min(v) == 0.0
        ups = sum(a < 0.5 <= b for a, b in zip(v, v[1:]))
        assert ups == pytest.approx(10.0 * r, abs=1.5)
        assert 0.4 < sum(x > 0.5 for x in v) / len(v) < 0.65
    assert L.blink("", 3.3, 0.2) == 1.0
    assert all(1.0 <= r <= 2.0 for r in L.BLINK["INDICATOR"][:2])                   # R48 6.5.9: 90 +- 30 a minute
    assert all(2.0 <= r <= 4.0 for r in L.BLINK["BEACON"][:2])                      # R65 annex 5: 2 to 4 a second


def test_check_says_what_is_wrong():
    ok = L.Lamp("a", "tail", (0, 0, 0))
    assert L.check([ok]) == []
    bad = [ok, ok, L.Lamp("b", "laser", (0, 0, 0)), L.Lamp("c", "stop", (0, 0, 0), aim=(0, 0, 0)),
           L.Lamp("d", "masthead", (0, 0, 0), aim=(0, 0, 1)), L.Lamp("e:f", "tail", (0, 0, 0)),
           L.Lamp("g", "tail", (0, 0, 0), w=0.0), L.Lamp("h", "tail", (0, 0, 0), function="x")]
    text = "; ".join(L.check(bad))
    for part in ("two lamps are called 'a'", "no kind 'laser'", "shines nowhere", "has an arc", "no ':'", "no size",
                 "no function 'x'"):
        assert part in text
    assert "at most" in L.check([L.Lamp(str(i), "tail", (0, 0, 0)) for i in range(L.MAX_LAMPS + 1)])[0]


def _truck():
    out = []
    for p in (L.Lamp("dipped.L", "dipped", (0, 0.9, 0.8)), L.Lamp("main.L", "main", (0, 0.7, 0.8)),
              L.Lamp("turn.L", "indicator", (0, 1.1, 0.8)), L.Lamp("tail.L", "tail", (-6, 0.9, 0.8), (-1, 0, 0)),
              L.Lamp("ref.L", "reflector_red", (-6, 0.7, 0.8), (-1, 0, 0))):
        out += [p, L.mirrored(p)]
    return out + [L.Lamp("beacon", "beacon", (-1, 0, 3)), L.Lamp("work", "work", (-2, 0, 3), (-1, 0, 0))]


def test_which_lamps_light_the_ground():
    ps = _truck()
    few, normal, all_ = (L.real_lights(ps, s) for s in L.REAL_ORDER)
    assert sorted(r.kind for r in few) == ["beacon", "dipped", "main", "work"]          # a pair of headlamps is one
    assert {r.kind for r in normal} == {"beacon", "dipped", "main", "work", "indicator"}
    assert "tail" in {r.kind for r in all_} and "reflector_red" not in {r.kind for r in all_}
    pair = next(r for r in few if r.kind == "dipped")
    assert pair.lamps == [0, 1] and pair.at == pytest.approx((0, 0, 0.8)) and pair.power == 2.0
    # left and right indicators never become one: they flash on their own
    assert {tuple(r.lamps) for r in normal if r.kind == "indicator"} == {(4,), (5,)}
    # the same light in all, however it is divided
    for s in ("NORMAL", "ALL"):
        rs = [r for r in L.real_lights(ps, s) if r.kind == "dipped"]
        near = L.KINDS["dipped"].beam.near[0]
        assert sum(r.beam.candela * r.power for r in rs) == pytest.approx(2 * L.KINDS["dipped"].beam.candela * (1 + near))


@pytest.mark.parametrize("kind", ["dipped", "tail", "masthead", "beacon", "reflector_red", "window"])
@pytest.mark.parametrize("level", L.LEVELS)
def test_shapes_are_whole(kind, level):
    p = L.Lamp("x", kind, (1, 2, 3), (1, 1, 0), 0.2, 0.1)
    pts, faces, keys = L.shape(p, level)
    assert len(faces) == len(keys) and max(i for f in faces for i in f) < len(pts)
    assert {k.split(":")[0] for k in keys} == {"x"} and {k.split(":")[1] for k in keys} <= set(L.ROLES)
    c = [sum(q[a] for q in pts) / len(pts) for a in range(3)]
    assert max(math.dist(c, q) for q in pts) < 0.35
    tris = [sum(len(f) - 2 for f in L.shape(p, lv)[1]) for lv in L.LEVELS]
    assert tris == sorted(tris, reverse=True) and tris[2] <= 40


def test_hand_masks():
    numbers = {0, 23, 24, 47, 71}
    v = L.masks(numbers)
    assert L.unmask(v) == numbers and all(x == int(x) and x < 2 ** 24 for x in v)
    with pytest.raises(ValueError):
        L.masks([72])


def test_no_two_kinds_share_a_name():
    ids = [k.id for k in core._K]
    assert len(ids) == len(set(ids))                                  # (task 0905d2: a train's lit letters took the place of a bus's)
