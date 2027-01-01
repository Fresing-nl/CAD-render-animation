"""Loads and lashing (task 0884k): every load on every bed, how it is tied down, which trailer a machine needs. No Blender window."""

SECS = 206      # until a run has recorded it (task 1022)
import math

import bpy  # noqa: F401
import numpy as np
import pytest

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import kit, loads as L, trailer_frame as F
from test_trailer_frame import inside, layout, trailer

BEDS = ("semi_flat_long", "semi_low_ramps", "semi_low_deep", "semi_heavy_flat", "trailer_turning_flat", "trailer_car_flat")
GOODS = [m.id for m in F.modules("load") if m.blocks]


def loaded(bed, load, **more):
    base = trailer(bed)
    try:
        return V.change(base, load=load, **more)
    except ValueError:
        return None


@pytest.mark.parametrize("load", GOODS)
def test_a_load_fits_itself_to_the_bed(load):
    seen = 0
    for bed in BEDS:
        for more in ({}, {"load_fill": "half"}, {"load_fill": "few"}):
            if more and not any(f.id == "fill" for f in F.module("load", load).fields):
                continue
            sp = loaded(bed, load, **more)
            if sp is None:
                assert load in ("block", "steel_coils") and bed == "trailer_car_flat", (bed, load)
                continue
            seen += 1
            assert not V.problems(sp)
            lay = layout(sp)
            n, w, h = lay.L.size(lay.load_v())
            assert w <= lay.width + 1e-6 and n <= lay.lies_on().length + 1e-6 and lay.weight <= lay.most + .05
            p = next(p for p in lay.pieces() if p.kind == "load")
            for level in ("close", "near", "light"):
                with kit.at_level(level):
                    P = np.concatenate([q.V for q in p.module.make(p.v.at(level, False)).parts])
                lo, hi = P.min(0), P.max(0)
                assert hi[0] < .03 and lo[0] > -n - .03 and abs(P[:, 1]).max() < w / 2 + .03 and -.002 < lo[2] and hi[2] < h + .03, (bed, load, level, lo, hi, (n, w, h))
                assert level == "light" or hi[2] > h - .16 and hi[0] - lo[0] > n - .16
    assert seen >= 3


def test_full_half_and_a_few():
    for load in GOODS:
        if not any(f.id == "fill" for f in F.module("load", load).fields):
            continue
        t = [layout(loaded("semi_flat_long", load, load_fill=f)).weight for f in ("full", "half", "few")]
        assert t[0] >= t[1] >= t[2] and (t[0] > t[2] or load == "steel_coils"), (load, t)


@pytest.mark.parametrize("how", ["straps", "chains", "net", "cover"])
def test_what_ties_it_down_goes_round_the_load(how):
    for bed in ("semi_flat_long", "semi_low_ramps"):
        for load in GOODS:
            sp = loaded(bed, load, lashing=how)
            lay = layout(sp)
            plan = lay.tied()
            assert plan and not inside(sp), (bed, load, how, inside(sp))
            n, _w, _h = lay.L.size(lay.load_v())
            y = lay.width / 2 + L.OUT
            for what, pts in plan:
                if what not in ("strap", "chain"):
                    continue
                assert all(-1.9 < p[0] < n + 1.9 for p in pts)
                assert abs(abs(pts[-1][1]) - y) < 1e-3 and pts[-1][2] == L.HOOK_Z      # it ends in a ring at the bed's edge
                if len(pts) > 3:
                    assert abs(pts[0][1] + pts[-1][1]) < 1e-3
            # stakes stand free
            for p in lay.puts:
                if p.field == "edge" and p.thing.id == "stakes":
                    for d in p.many:
                        assert all(abs(d - lay.load_at[0] - q[1][0][0]) > .06 for q in plan if q[0] in ("strap", "chain") and len(q[1]) > 3), (load, d)
    assert not layout(loaded("semi_flat_long", "crates", lashing="none")).tied()


def test_a_strap_is_a_taut_string():
    P = L.over(((-.5, 0), (.5, 0), (.5, 1), (0, 1.2), (-.5, 1), (0, .4)), 2.5)
    assert np.allclose(P[0], (1.25 + L.OUT, L.HOOK_Z)) and np.allclose(P[-1], (-1.25 - L.OUT, L.HOOK_Z))
    a = np.diff(P, axis=0)
    turn = a[:-1, 0] * a[1:, 1] - a[:-1, 1] * a[1:, 0]
    assert (turn > -1e-9).all()                                       # never hollow
    assert P[:, 1].max() == pytest.approx(1.2 + L.AIR, abs=.004)
    wide = L.over(((-1.6, .1), (1.6, .1), (1.6, 2), (-1.6, 2)), 2.5)  # wider than the bed: down its side and back in to the ring
    assert abs(wide[:, 0]).max() > 1.6 and np.allclose(wide[0], (1.25 + L.OUT, L.HOOK_Z))


def test_a_machine_gets_a_chain_at_each_corner():
    lay = layout(loaded("semi_low_ramps", "pump_set"))
    got = [p for w, p in lay.tied() if w == "chain"]
    assert len(got) == 4 and {(p[-1][0] > p[0][0], p[-1][1] > 0) for p in got} == {(a, b) for a in (True, False) for b in (True, False)}
    rings = [round(m - lay.load_at[0], 4) for q in lay.puts if q.thing.id == "rings" for m in q.many]
    assert all(p[-1][0] in rings for p in got)


def test_which_trailer():
    small, middle, tall, long = L.which(3, 1.8, 1.5, .8), L.which(6, 2.4, 2.4, 12), L.which(9.5, 3.0, 3.6, 25), L.which(18, 2.4, 2.5, 15)
    assert small[0].spec["design"] == "trailer_car_flat" and not small[0].permit and len(small) == 3
    assert not middle[0].permit and middle[0].truck and middle[0].size[0] <= 18.75 and middle[0].size[2] <= 4.0
    assert tall[0].spec["kind"] == "semi_low" and any("wide" in t for t in tall[0].over)
    assert long[0].spec["design"] == "semi_long_flat" and long[0].spec["pull"] >= 4 and any("long" in t for t in long[0].over)
    for offers, tonnes in ((small, .8), (middle, 12), (tall, 25), (long, 15)):
        assert len({o.spec["design"] for o in offers}) == len(offers)
        for o in offers:
            assert not V.problems(o.spec) and o.spec["load"] == "own" and o.why and o.gross > tonnes
            assert o.truck is None or (not V.problems(o.truck) and o.truck["trailer"] == o.spec)
            law = max(o.size[1] - 2.55, o.size[2] - 4.0)
            assert (law > .001) == any("wide" in t or "high" in t for t in o.over)
    assert L.which(60, 9, 9, 800) == []                               # nothing carries that
    assert L.which(80, 9, 9, 8000) == []
    assert "not a transport plan" in L.NOTE


def test_a_long_load_over_a_bed_that_is_pulled_apart():
    sp = V.change(trailer("semi_long_flat"), pull=6.0, permit="yes", load="pipes", load_length=16)
    lay = layout(sp)
    assert lay.L.size(lay.load_v())[0] == 16 and len(lay.at.decks) > 1
    gap = lay.edge_for()["gaps"]
    assert gap and all(not any(a < p[0][0] < b for a, b in gap) for w, p in lay.tied() if len(p) > 3)


def test_a_load_that_stands_out_behind_gets_a_board_and_a_wide_one_four():
    b = (L.box(0, 5, 1.6, 2.0),)
    plan = dict(L.lash(b, "straps", 2.55, (-1, 3.5), behind=1.5, wider=True))
    assert "behind" in plan and len(plan["wide"]) == 2 and plan["wide"][0][1] == pytest.approx(1.6)
    from fresing_render.core.vehicles.trailer_chassis._kit import Bench
    from fresing_render.core.vehicles.modular import Values
    for level in ("close", "near", "light"):
        s = Bench(Values(F.module("shape", "lashing"), {"ties": ()}, level))
        L.draw(s, tuple(L.lash(b, "chains", 2.55, (-1, 3.5), behind=1.5, wider=True, tonnes=20)))
        assert s.m.parts and all(np.isfinite(p.V).all() for p in s.m.parts)
    assert math.isclose(L.own(1.01, 1, 1, .01)["load_length"], 1.05)


def test_tie_down_anchors_both_ends_and_follows_the_load():
    """The two loaded legs follow the tangents to the protected top edges."""
    from fresing_render.core.vehicles import modular
    for bed in ("semi_flat_long", "semi_low_deep"):
        lay = layout(loaded(bed, "crates", lashing="straps"))
        paths = [np.asarray(p) for name, p in lay.tied() if name == "strap"]
        assert paths
        lash = next(p for p in lay.pieces() if p.kind == "lashing")
        model = modular.model_of(lash, "close", False, F.BUDGET)
        anchors = [q.V for q in model.parts if q.name == "ANCHOR PIN"]
        assert len(anchors) == 2 * len(paths)
        for path in paths:
            for leg in (path, path[::-1]):
                d, y, z = leg[0]
                assert np.isclose(abs(y), lay.width / 2 + L.OUT)
                assert np.isclose(z, L.HOOK_Z)
                assert min(np.linalg.norm(a.mean(0) - [-d, y, z]) for a in anchors) < .015
                # From the rail up to the nearest protected corner. The most
                # outboard point sets the steepest angle, including a vertical wall.
                rail = leg[1]
                dy = np.abs(leg[2:, 1] - rail[1])
                angles = np.arctan2(leg[2:, 2] - rail[2], dy)
                assert 0 < angles[0] <= math.pi / 2
                assert angles[0] >= max(angles) - .002
