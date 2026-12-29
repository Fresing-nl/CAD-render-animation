"""The detailed metro cars and trams (task 0905d2): real sizes, every choice drawn inside its limits, lamps that blink on the right side, room for what stands on the roof."""
from __future__ import annotations

import glob
import os

import numpy as np
import pytest

pytest.importorskip("bpy")

import city_measure as C                                                               # noqa: E402
from fresing_render.core import vehicles as V                                          # noqa: E402
from fresing_render.core.vehicles import looks, modular, train_frame as F              # noqa: E402

BODIES = {"rail_metro_mid": "metro_car", "rail_metro_tube": "metro_car", "rail_tram_mid": "tram_car", "rail_tram_short": "tram_car", "rail_tram_old": "tram_car"}
HEADS = {"rail_metro_end": "cab_metro", "rail_metro_tube": "cab_tube", "rail_tram_end": "cab_tram", "rail_tram_old": "cab_round"}


def new(design, **kw):
    sp = V.new(V.design(design).kind, design=design, seed=3)
    return V.change(sp, **kw) if kw else sp


def drawn(sp, *ids, level="near"):
    ps = [p for p in F.FRAME.layout(sp).pieces() if p.module.id in ids]
    assert ps, ids
    return [(p, modular.model_of(p, level, False, F.BUDGET)) for p in ps]


def right(m, role, level=1):
    assert sum(len(q.T) for q in m.parts) <= F.BUDGET[role][level]
    assert all(np.isfinite(q.V).all() and q.mat in looks.KEYS for q in m.parts), [q.mat for q in m.parts if q.mat not in looks.KEYS]


@pytest.mark.parametrize("design", list(C.CARS))
def test_a_car_has_the_real_one_s_sizes(design):
    assert not [r[:4] for r in C.table(design) if not r[5]]


@pytest.mark.parametrize("design", list(BODIES))
def test_every_choice_of_a_body_is_drawn_inside_its_limits(design):
    own = {f.id: f.ids() for f in V.fields(new(design)) if f.id in ("body_panes", "body_leaves", "body_skirt", "body_wheels", "body_inside", "body_people")}
    assert len(own) >= 4 and all(len(i) >= 2 for i in own.values())
    for name, ids in own.items():
        for k in ids:
            right(drawn(new(design, **{name: k}), BODIES[design])[0][1], "body")


@pytest.mark.parametrize("design", list(HEADS))
def test_every_choice_of_a_cab_is_drawn_inside_its_limits(design):
    own = {f.id: f.ids() for f in V.fields(new(design)) if f.id in ("head_lamps", "head_mask", "head_way_out", "head_eyes", "head_sign")}
    assert len(own) >= 2
    for name, ids in own.items():
        for k in ids:
            right(drawn(new(design, **{name: k}), HEADS[design])[0][1], "head")


@pytest.mark.parametrize("gear,motor", [(g, m) for g in ("metro", "metro_low", "tram", "old_tram") for m in ("no", "yes")])
def test_a_bogie_is_drawn_inside_its_limits(gear, motor):
    design = {"metro": "rail_metro_mid", "metro_low": "rail_metro_tube", "tram": "rail_tram_short", "old_tram": "rail_tram_old"}[gear]
    for level, k in (("close", 0), ("near", 1), ("light", 2)):
        right(drawn(new(design, gear_motor=motor), gear, level=level)[0][1], "bogie", k)


def test_the_shoe_for_the_third_rail_is_there_when_it_is_chosen():
    n = {k: sum(q.name == "SHOE" for q in drawn(new("rail_metro_mid", gear_shoes=k), "metro")[0][1].parts) for k in ("yes", "no")}
    assert n == {"yes": 2, "no": 0}


def test_an_indicator_blinks_on_the_side_it_is_on_at_both_ends():
    """The rear head is the front one turned round: its left is the car's right."""
    lay = F.FRAME.layout(new("rail_tram_old"))
    n = 0
    for p in lay.pieces():
        if p.module.id in ("cab_round", "tram_car"):
            for q in modular.placed(modular.model_of(p, "near", False, F.BUDGET), p).lamps:
                if q.kind == "indicator":
                    assert q.function == ("left" if q.at[1] > 0 else "right")
                    n += 1
    assert n == 6


def test_what_stands_on_a_tram_s_roof_stands_in_its_trough():
    from fresing_render.core.vehicles.trains import body_tram as B
    lay = F.FRAME.layout(new("rail_tram_mid"))
    unit = next(p for p in lay.pieces() if p.module.id == "air")
    m = modular.placed(modular.model_of(unit, "near", False, F.BUDGET), unit)
    P = B.Tram(next(p.v for p in lay.pieces() if p.module.role == "body"))
    V_ = np.concatenate([q.V for q in m.parts])
    assert np.abs(V_[:, 1]).max() < P.trough and V_[:, 2].max() < P.high + .05


def test_the_doors_of_a_round_tunnel_s_car_reach_round_into_the_roof_and_no_door_stands_over_an_old_tram_s_wheels():
    from fresing_render.core.vehicles.trains import body_metro as B, body_tram as R
    v = next(p.v for p in F.FRAME.layout(new("rail_metro_tube")).pieces() if p.module.role == "body")
    P = B.Metro(B.Say(v, toilet="no", decks="one", entry=None))
    assert P.door_z[1] < P.high - .2 and P.S.half(P.door_z[1]) < P.S.w - .25
    v = next(p.v for p in F.FRAME.layout(new("rail_tram_old")).pieces() if p.module.role == "body")
    P = R.Tram(R.Say(v, skirt="full"))
    assert len(P.doors) == 3 and all(abs(x - q) > h + v.gear_half for x, h in P.doors for q in P.wheels)


def test_every_side_carries_a_number_and_a_logo():
    for design in (*BODIES, "rail_tram_end"):
        for wheels in ("covered", "open") if "tram" in design else (None,):
            sp = new(design, **({"body_wheels": wheels} if wheels else {}))
            for p in F.FRAME.layout(sp).pieces():
                if p.module.role == "body":
                    m = modular.model_of(p, "near", False, F.BUDGET)
                    assert sum(q.name == "CAR NUMBER" for q in m.parts) == 2 and {q[0] for q in m.logo} == {1, -1}, design


@pytest.mark.parametrize("design", list(HEADS))
def test_nothing_of_a_front_stands_out_where_it_meets_the_car(design):
    """A tip of the cab's back wall stood out of a round tunnel's car, and the end of a tram's roof trough out of its corners."""
    from fresing_render.core.vehicles.trains import body_metro as B, body_tram as R
    lay = F.FRAME.layout(new(design))
    v = next(p.v for p in lay.pieces() if p.module.role == "body")
    S = R.shape(v.wide, v.floor, v.high) if "tram" in design else B.Metro(B.Say(v, toilet="no", decks="one", entry=None)).S
    m = drawn(new(design), HEADS[design], level="close")[0][1]
    for q in m.parts:
        P = q.V[(q.V[:, 0] > -.02) & (q.V[:, 0] < .08) & (q.V[:, 2] > v.high * .72) & (q.V[:, 2] < v.high)]
        if len(P) and not q.name.startswith(("SIDE CAMERA", "CAMERA", "MIRROR")):
            assert max(abs(y) - S.half(z) for y, z in P[:, 1:]) < .03, q.name


def test_no_maker_s_or_railway_s_name_stands_in_the_files():
    here = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fresing_render/core/vehicles/trains")
    files = [f for n in ("_city", "body_metro", "body_tram", "cab_metro", "cab_tram", "gear_city", "starts_cars") for f in glob.glob(os.path.join(here, n + ".py"))]
    assert len(files) == 7
    text = "".join(open(f, encoding="utf-8").read().lower() for f in files)
    assert not [w for w in ("siemens", "alstom", "stadler", "bombardier", "citadis", "urbos", "combino", "avenio", "flexity", "variobahn", "duewag", "tatra", "caf ", "gvb", "ret ", "london", "underground") if w in text]


def parts(design, role="body", level="close", **each):
    lay = F.FRAME.layout(new(design, **each))
    return lay, {q.name: q for p in lay.pieces() if p.module.role == role for q in modular.placed(modular.model_of(p, level, False, F.BUDGET), p).parts}


def test_a_rod_couples_two_old_trams_with_room_between_them():
    """Their bumpers stood 80 mm apart once; the rod gives the metre a real pair has."""
    lay, ends = parts("rail_tram_old", "end")
    assert "TRAM COUPLING" in ends and max(np.abs(q.V[:, 0]).max() for q in ends.values()) <= lay.length / 2 + .02
    _l, front = parts("rail_tram_old", "head")
    assert max(np.abs(q.V[:, 0]).max() for q in front.values()) < lay.length / 2 - .30                               # everything of the front stays behind the rod's face


def test_the_metro_s_dark_band_runs_from_door_to_door_and_leaves_the_doors_free():
    _l, ps = parts("rail_metro_mid")
    assert "WINDOW BAND" in ps and "WINDOW BAND" not in parts("rail_metro_mid", body_panes="single")[1]
    assert "WINDOW BAND" not in parts("rail_metro_tube", body_panes="band")[1]


def test_what_lies_on_a_metro_s_roof_stays_low_and_within_its_shoulders():
    lay = F.FRAME.layout(new("rail_metro_mid"))
    unit = next(p for p in lay.pieces() if p.module.id == "air_flat")
    for level in ("close", "near", "light"):
        V_ = np.concatenate([q.V for q in modular.model_of(unit, level, False, F.BUDGET).parts])
        assert V_[:, 2].max() < .24 and np.abs(V_[:, 1]).max() < 1.15


def test_a_raised_old_pantograph_has_four_arms_that_meet_and_a_cable_to_the_roof():
    sp = new("rail_tram_old", roof=[["pantograph", {"arms": "four", "up": "yes"}]])
    lay = F.FRAME.layout(sp)
    p = next(p for p in lay.pieces() if p.module.id == "pantograph")
    low = next(q for q in F.FRAME.layout(new("rail_tram_old")).pieces() if q.module.id == "pantograph")
    top = lambda q: max(m.V[:, 2].max() for m in modular.model_of(q, "close", False, F.BUDGET).parts)                     # noqa: E731
    assert top(p) > top(low) + 1.0
    assert sum(len(m.T) for m in modular.model_of(p, "light", False, F.BUDGET).parts) <= 120


def test_every_cab_has_a_desk_with_its_screens_and_a_stop_button():
    for design in HEADS:
        _l, ps = parts(design, "head")
        assert any("DESK" in n for n in ps) and any("STOP" in n for n in ps), (design, sorted(ps))


def test_a_tram_s_end_body_has_a_door_behind_the_cab():
    from fresing_render.core.vehicles.trains import body_tram as B
    v = next(p.v for p in F.FRAME.layout(new("rail_tram_end")).pieces() if p.module.role == "body")
    P = B.Tram(B.Say(v, skirt="full"))
    (x, h), = P.doors
    assert all(abs(x - q) > h + v.gear_half for q in P.wheels) and x > P.wheels[0]


def test_an_old_tram_s_number_stands_clear_of_its_doors_and_its_window_bars_end_at_the_panes():
    lay = F.FRAME.layout(new("rail_tram_old"))
    p = next(p for p in lay.pieces() if p.module.role == "body")
    from fresing_render.core.vehicles.trains import body_tram as B
    P, m = B.Tram(B.Say(p.v, skirt="full")), modular.model_of(p, "close", False, F.BUDGET)
    for q in m.parts:
        if q.name == "CAR NUMBER":
            assert all(q.V[:, 0].min() > x + h or q.V[:, 0].max() < x - h for x, h in P.doors)
    glass = [(q.V[:, 0].min(), q.V[:, 0].max()) for q in m.parts if q.name == "WINDOW RUBBER"]
    bars = [(q.V[:, 0].min(), q.V[:, 0].max()) for q in m.parts if q.name == "SLIDE BAR"]
    assert bars and all(any(a - .02 < c and d < b + .02 for a, b in glass) for c, d in bars)


# --------------------------------------------------------------------------------------------- what an independent look found (round 2, the third time over)
def boxes(m, *names):
    return [(p.V.min(0), p.V.max(0)) for p in m.parts if p.name in names]


def test_a_sign_s_letters_lean_with_the_front_and_none_sinks_into_its_box():
    for design, head, lamp in (("rail_metro_end", "cab_metro", "line_letters"), ("rail_metro_tube", "cab_tube", "sign_letters")):
        (_p, m), *_ = drawn(new(design), head, level="close")
        V = np.concatenate([p.V for p in m.parts if p.name == "DISPLAY TEXT" and p.lamp.startswith(lamp)])
        lo, hi = V[V[:, 2] < np.quantile(V[:, 2], .1), 0].mean(), V[V[:, 2] > np.quantile(V[:, 2], .9), 0].mean()
        assert lo > hi + .02, design


def test_small_round_things_look_forward():
    (_p, m), *_ = drawn(new("rail_metro_tube"), "cab_tube", level="close")
    for name in ("MARKER RING", "FRONT DOOR LOCK"):
        got = boxes(m, name)
        assert got and all((b - a)[0] < .8 * (b - a)[2] for a, b in got), name


@pytest.mark.parametrize("design", ["rail_metro_mid", "rail_metro_tube"])
def test_a_metro_s_number_and_labels_lie_free(design):
    (_p, m), *_ = drawn(new(design), "metro_car", level="close")
    left = lambda *n: [(a, b) for a, b in boxes(m, *n) if a[1] > 0]                      # noqa: E731
    numbers, sills = left("CAR NUMBER"), left("SIDE SILL")
    assert numbers and all(a[2] > max(b[2] for _a, b in sills) for a, _b in numbers)
    things, labels = left("SIDE HATCH", "VENT RIM", "CAR DOOR"), [*left("SIDE PLATE", "SIDE WARNING"), *numbers]
    for a, b in labels:
        assert not [1 for c, d in things if d[0] - c[0] < 3 and a[0] < d[0] and b[0] > c[0] and a[2] < d[2] and b[2] > c[2]], (design, a, b)


def test_nothing_of_a_low_tram_s_wheels_lies_in_the_aisle():
    sp = new("rail_tram_short")
    for ids in ("wheelset", "tram"):
        for _p, m in drawn(sp, ids, level="close"):
            assert not [p.name for p in m.parts if p.V[:, 1].min() < -.1 and p.V[:, 1].max() > .1 and p.V[:, 2].max() > (.31 if ids == "tram" else .0) and p.name not in ("BOGIE MIDDLE",)], ids


def test_the_old_tram_s_ceiling_meets_its_walls():
    (_p, m), *_ = drawn(new("rail_tram_old"), "tram_car", level="close")
    wall, ceiling = max(b[2] for _a, b in boxes(m, "INNER WALL")), min(a[2] for a, _b in boxes(m, "CEILING"))
    assert wall >= ceiling - .002 and len([1 for p in m.parts if p.name == "CEILING LIGHT"]) > 0


def test_one_looks_through_the_passage_between_two_tram_bodies():
    """Nothing across the way at breast and head height, close to the middle."""
    for level in ("close", "near"):
        for p in F.FRAME.layout(new("rail_tram_mid")).pieces():
            if p.module.id not in ("gangway", "tram_car"):
                continue
            for q in modular.model_of(p, level, False, F.BUDGET).parts:
                a, b, c = (q.V[q.T[:, i]] + p.at for i in range(3))
                ends = np.abs((a + b + c)[:, 0] / 3) > 3.0
                for y, z in ((.3, 1.2), (.3, 1.9), (-.4, 1.6)):
                    side = [(v[:, 1] - u[:, 1]) * (z - u[:, 2]) - (v[:, 2] - u[:, 2]) * (y - u[:, 1]) for u, v in ((a, b), (b, c), (c, a))]
                    hit = ((np.array(side) > 1e-9).all(0) | (np.array(side) < -1e-9).all(0)) & ends
                    assert not hit.any(), (level, p.module.id, q.name)


@pytest.mark.parametrize("design", ["rail_tram_end", "rail_tram_mid", "rail_tram_short", "rail_tram_old"])
def test_every_grab_post_reaches_the_ceiling_or_a_rail(design):
    from fresing_render.core.vehicles.trains import _city as C, body_tram as B
    p = next(p for p in F.FRAME.layout(new(design)).pieces() if p.module.role == "body")
    from fresing_render.core.vehicles.kit import tube
    made, real = [], C.tube
    try:
        C.tube = lambda name, mat, at, *a, **k: (made.append((name, np.asarray(at, float))), tube(name, mat, at, *a, **k))[1]
        p.module.make.__wrapped__(p.v) if hasattr(p.module.make, "__wrapped__") else p.module.make(p.v)
    finally:
        C.tube = real
    P = B.Tram(B.Say(p.v, skirt="full"))
    posts = [q for n, q in made if n == "GRAB POST"]
    assert posts and all(q[:, 2].max() > C.rail(P)[1] - .01 for q in posts)
    assert all(q[:, 2].min() < P.bed + .5 for q in posts)                  # and stands on something


def test_the_line_can_be_read_at_normal_too():
    for design, head in zip(("rail_metro_end", "rail_metro_tube", "rail_tram_end", "rail_tram_old"), ("cab_metro", "cab_tube", "cab_tram", "cab_round")):
        (_p, m), *_ = drawn(new(design), head, level="near")
        assert [p for p in m.parts if p.name in ("DISPLAY TEXT", "PLATE TEXT")], design
        assert sum(len(p.T) for p in m.parts) <= 9000
