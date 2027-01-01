"""Heavy and long trailers (task 0884g) tried by an agent that did not write them: rules from the brief and tasks/0884/REF-trailers.md, not from the code."""

SECS = 133      # until a run has recorded it (task 1022)
import math
import re

import bpy  # noqa: F401
import numpy as np
import pytest
from mathutils.bvhtree import BVHTree

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import modular, spec
from fresing_render.core.vehicles import trailer_frame as F
from fresing_render.core.vehicles.kit import Door
from fresing_render.core.vehicles.parts import opened
from test_trailer_tester import depth

FRAMES = ("low_well", "low_wheels", "deep_pull", "long_flat", "pole_dolly", "module_rows", "between", "girders", "jeep", "drum_frame")
IDS = sorted(i for i, s in F.STARTS.items() if s.get("frame") in FRAMES)


def make(i, **c):
    sp = V.new(V.design(i).kind, design=i)
    return V.change(sp, **c) if c else sp


def made(i, **c):
    """The trailer, or None when these choices are refused in a plain sentence."""
    try:
        return make(i, **c)
    except ValueError as e:
        assert plain(str(e)), str(e)


def lay(sp):
    return F.FRAME.layout(sp)


def pieces(sp, level="light"):
    return [(p, q) for p in lay(sp).pieces() for q in modular.placed(modular.model_of(p, level, False, F.BUDGET), p).parts if len(q.T)]


def shapes(sp, *names, kind=None, level="light"):
    return [(np.asarray(q.V, float), q.T) for p, q in pieces(sp, level) if (not names or q.name in names) and (kind is None or p.kind == kind)]


def points(S):
    return np.concatenate([v for v, _t in S])


def plain(text):
    return len(text) > 12 and text[0].isupper() and "None" not in text and "{" not in text and not re.search(r"\d\.\d{4,}|\bnan\b|\binf\b|(?<![\w.])-\d", text)


def test_there_are_starts():
    assert len(IDS) == 19


# ------------------------------------------------------------------------------------- choices
@pytest.mark.parametrize("i", IDS)
def test_every_number_is_taken_or_refused_in_a_plain_sentence(i):
    sp, bad = make(i), []
    for f in V.fields(sp):
        if f.sort != "number":
            continue
        for v in (f.lo, round(f.lo + f.step * round((f.hi - f.lo) / f.step / 2), 4), f.hi):
            try:
                q, said = V.change_said(sp, **{f.id: v})
                if V.problems(q) or V.value(q, f.id) != v or V.read(V.write(q)) != q:
                    bad.append((f.id, v, "not what was asked for", V.problems(q)))
                bad += [(f.id, v, t) for t in said if not plain(t)]
            except ValueError as e:
                if not plain(str(e)):
                    bad.append((f.id, v, str(e)))
            except Exception as e:                                    # noqa: BLE001 - a crash is what this looks for
                bad.append((f.id, v, type(e).__name__, str(e)))
    assert not bad


@pytest.mark.parametrize("i", ("semi_low_wells", "semi_low_wheels", "semi_drum_three"))
def test_too_many_axles_are_not_answered_with_a_length_below_nothing(i):
    with pytest.raises(ValueError) as e:
        make(i, axles=15)
    assert plain(str(e.value)), str(e.value)


@pytest.mark.parametrize("i", IDS)
def test_as_large_as_it_says(i):
    sp = make(i)
    s, P = lay(sp).size(), points(shapes(sp))
    lo, hi = P.min(0), P.max(0)
    assert lo[2] > -.03 and hi[2] < s.height + .05 and lo[0] > s.rear - .06 and hi[0] < s.front + .12 and max(-lo[1], hi[1]) < s.width / 2 + .05


# ------------------------------------------------------------------------------------- the load
@pytest.mark.parametrize("i, load", (("semi_long_dolly", "LONG TUBE"), ("semi_long_beam", "CONCRETE BEAM")))
def test_the_dollys_exhaust_does_not_stand_in_the_load(i, load):
    sp = make(i)
    assert depth(shapes(sp, "ENGINE PIPE", level="near"), shapes(sp, load, level="near")) < .02


@pytest.mark.parametrize("i, more", (("trailer_drum_big", {}), ("trailer_drum_small", {}), ("trailer_drum_small", {"load_wide": 1.0}), ("trailer_drum_big", {"width": 4.2}), ("trailer_drum_big", {"width": 4.2, "load_wide": 1.0})))
def test_the_drums_shaft_lies_on_both_arms(i, more):
    sp = make(i, **more)
    shaft, arms = points(shapes(sp, "DRUM SHAFT", "SHAFT SLEEVE")), points(shapes(sp, "DRUM ARM"))
    assert shaft[:, 1].max() > np.abs(arms[:, 1]).min() + .03         # it reaches over the arm, not only up to it


@pytest.mark.parametrize("more", ({}, {"load_thick": 1.5}, {"load_thick": 1.5, "load_layers": "3"}, {"load_width": 1.05, "load_layers": "3"}))
def test_pipes_lie_on_each_other(more):
    sp = make("semi_long_pipes", **more)
    pipes = sorted({(round(v[:, 2].min(), 2), round(v[:, 2].max(), 2)) for V_, T in shapes(sp, "PIPE") for v in _apart(V_, T)})
    top = pipes[0][1]
    for lo, hi in pipes:
        assert lo < top + .12, (lo, top)                              # (a batten between two layers)
        top = max(top, hi)
    assert top > lay(sp).size().height - .15                          # and it is as high as it says


def _apart(P, T):
    """The bodies of one part."""
    _u, at = np.unique(np.round(P, 4), axis=0, return_inverse=True)
    at = at.ravel()
    boss = np.arange(at.max() + 1)
    while True:
        low = boss[at[np.asarray(T)]].min(1)
        new = boss.copy()
        for k in range(3):
            np.minimum.at(new, at[np.asarray(T)[:, k]], low)
        if (new == boss).all():
            return [P[boss[at] == b] for b in np.unique(boss)]
        boss = new


@pytest.mark.parametrize("i, load, name", (("semi_heavy_vessel", "heavy_tank", "VESSEL FOOT"), ("semi_heavy_line", "heavy_transformer", "TRANSFORMER SKID"), ("semi_heavy_girders", "heavy_transformer", "TRANSFORMER SKID"),
                                           ("semi_heavy_girders", "heavy_tank", "VESSEL FOOT"), ("semi_heavy_girders", "block", "CRATE SKID"), ("semi_heavy_vessel", "block", "CRATE SKID"),
                                           ("semi_heavy_vessel", "cable_drums", "CRADLE TIE"), ("semi_drum_beam", "heavy_transformer", "TRANSFORMER SKID")))
def test_every_foot_of_a_load_stands_on_something(i, load, name):
    sp = make(i, load=load)
    assert sp["load"] == load
    under = shapes(sp, kind="frame") + shapes(sp, kind="body")
    trees = [BVHTree.FromPolygons(v.tolist(), np.asarray(t).tolist()) for v, t in under]
    bodies = [b for v, t in shapes(sp, name) for b in _apart(v, t)]
    assert bodies
    for b in bodies:
        lo, hi = b.min(0), b.max(0)
        grid = [(x, y, lo[2] + .05) for x in np.linspace(lo[0] + .02, hi[0] - .02, 15) for y in np.linspace(lo[1] + .02, hi[1] - .02, 15)]
        assert any(t.ray_cast(p, (0, 0, -1), .10)[0] for p in grid for t in trees), (name, "in the air at x", round((lo[0] + hi[0]) / 2, 2))


@pytest.mark.parametrize("more", ({"load_wide": 1.8}, {"load": "heavy_transformer"}))
def test_the_load_between_open_wheels_does_not_stand_in_the_tyres(more):
    sp = make("semi_drum_three", **more)
    load = [(v, t) for v, t in shapes(sp, kind="load", level="near") if v[:, 2].min() < 1.0]
    assert depth(load, shapes(sp, "TYRE", level="near")) < .02


# ------------------------------------------------------------------------------------- the frame
@pytest.mark.parametrize("i, more", (("semi_drum_three", {}), ("semi_drum_three", {"length": 8.0}), ("semi_low_wheels", {"overhang": 6.0}), ("semi_low_wells", {"overhang": 6.0})))
def test_the_wheels_stand_clear_of_the_beds_front(i, more):
    """The first wheels stand in the wells of the low bed, not under the neck before it or in the step up to it."""
    sp = made(i, **more)
    if sp is None:
        return
    step = points(shapes(sp, "SLOPE"))[:, 0].min()
    assert max(v[:, 0].max() for v, _t in shapes(sp, "TYRE")) < step + .02


@pytest.mark.parametrize("more", ({"pull": 29.0}, {"length": 16.5, "pull": 39.0}, {"length": 11.0, "axles": 6, "pull": 5.0}, {"length": 11.0, "axles": 3, "pull": 8.0}))
def test_pulled_out_every_axle_hangs_on_the_rear_frame_and_the_tubes_overlap(more):
    sp = made("semi_long_three", **more)
    if sp is None:
        return
    ends = [(v[:, 0].min(), v[:, 0].max()) for v, _t in shapes(sp, "SPINE", kind="frame")]
    rear, front = min(ends), max(ends)
    chain = [rear] + sorted((v[:, 0].min(), v[:, 0].max()) for v, _t in shapes(sp, "TUBE")) + [front]
    assert len(chain) > 3 and all(a[1] > b[0] + .1 for a, b in zip(chain, chain[1:]))
    d = lay(sp).at.axles
    assert d[0] - d[0] < rear[1] + .05, "the first axle hangs on a tube that slides"


@pytest.mark.parametrize("steering", ("lines", "led", "hand"))
@pytest.mark.parametrize("i", ("semi_low_jeep", "semi_heavy_girders", "semi_heavy_vessel"))
def test_lines_before_the_bed_steer_too(i, steering):
    q = lay(make(i, steering=steering))
    turn = [a["steer"] for a in q.drive()["axles"]]
    assert q.nf and all(turn[:q.nf]) and turn[-1]


@pytest.mark.parametrize("i", ("semi_low_neck", "semi_low_jeep", "semi_low_digger", "semi_heavy_girders", "semi_heavy_vessel"))
def test_the_bed_stays_clear_of_the_road(i):
    f = {q.id: q for q in V.fields(make(i))}["floor"]
    assert points(shapes(make(i, floor=f.lo), kind="frame"))[:, 2].min() > .09


# ------------------------------------------------------------------------------------- what moves
def moved(sp, share):
    doors = {m["node"]: Door(m["pivot"], m["how"], m["far"], m["on"]) for m in lay(sp).moves()}
    return opened([q for _p, q in pieces(sp, "near")], doors, share)


@pytest.mark.parametrize("i", ("trailer_drum_big", "trailer_drum_small"))
def test_the_drum_comes_down_to_the_road_past_the_bumper(i):
    parts = moved(make(i), {"drum_arms": 1.0})
    drum = [(np.asarray(q.V, float), q.T) for q in parts if q.name in ("DRUM CABLE", "DRUM FLANGE")]
    assert -.03 < points(drum)[:, 2].min() < .06
    assert depth(drum, [(np.asarray(q.V, float), q.T) for q in parts if q.name in ("UNDERRUN ARM", "UNDERRUN BAR", "TYRE", "FRONT BEAM")]) < .03


@pytest.mark.parametrize("axles", (2, 4))
def test_the_rear_turning_beam_passes_the_dollys_engine(axles):
    parts = moved(make("semi_long_dolly", axles=axles), {"bolster_r": 1.0})
    some = lambda *n: [(np.asarray(q.V, float), q.T) for q in parts if q.name in n]
    assert depth(some("TURNING BEAM", "BEAM END"), some("ENGINE BOX")) < .03


# ------------------------------------------------------------------------------------- coupled
def test_the_long_tube_does_not_go_through_the_cab():
    """Refused, or free of the cab: the tube reaches 3.9 m before the king pin."""
    from fresing_render.core.vehicles import truck_frame
    t = make("semi_long_dolly")
    try:
        sp = V.change(make("truck_long_round"), trailer=t)
    except ValueError as e:
        assert plain(str(e))
        return
    x = spec.train(sp)[1][1]
    cab = [(np.asarray(q.V, float), q.T) for p in V.design_of(sp).frame.layout(sp).pieces() for q in modular.placed(modular.model_of(p, "light", False, truck_frame.BUDGET), p).parts if q.name == "CAB"]
    assert depth([(v + (x, 0, 0), f) for v, f in shapes(spec.train(sp)[1][0], "LONG TUBE")], cab) < .03


@pytest.mark.parametrize("i", ("semi_low_jeep", "semi_low_neck", "semi_heavy_line", "semi_heavy_vessel"))
def test_a_jeep_goes_before_a_heavy_trailer(i):
    """It is made for them: at least one of them couples as it is delivered (REF: 2 + 5 low loader with a jeep)."""
    assert V.change(make("semi_heavy_jeep", axles=3 if i == "semi_low_jeep" else 2), trailer=make(i))["trailer"]                    # (24.5 t on its king pin: more than two axles carry)


def test_a_trailer_rests_on_the_jeeps_fifth_wheel_not_in_it():
    sp = V.change(make("semi_heavy_jeep"), trailer=make("semi_long_three"))
    t, x = spec.train(sp)[1]
    bed = [(v + (x, 0, 0), f) for v, f in shapes(t, "FLOOR", "CROSS BEARER", "CONNECTION PLATE", "BED END")]
    assert depth(bed, shapes(sp, "JEEP BEAM")) < .03


def test_titles_do_not_say_nothing_is_on_a_trailer_with_a_drum():
    assert "Nothing on it" not in lay(make("trailer_drum_big")).drive()["title"]


# ------------------------------------------------------------------------------------- the reference
def test_numbers_of_the_reference():
    gaps = lambda i, **c: np.round(np.diff(lay(make(i, **c)).at.axles), 2)
    assert set(gaps("semi_heavy_line")) == {1.5} and lay(make("semi_heavy_line")).width == 3.0 and lay(make("semi_heavy_rows")).width == 6.0
    assert lay(make("semi_heavy_line")).floor == pytest.approx(1.175) and lay(make("semi_drum_three")).floor == pytest.approx(.71)
    assert lay(make("semi_low_wheels")).drive()["steering"]["turn"] <= 60 and max(a["steer"] for a in lay(make("semi_heavy_line")).drive()["axles"]) == 55
    assert set(gaps("semi_long_three")) == {1.81} and set(gaps("semi_heavy_jeep")) <= {1.31, 1.36, 1.41, 1.51}
    assert sorted(gaps("semi_long_dolly", axles=4)) == [1.4, 1.8, 2.1] and sorted(gaps("semi_long_dolly", axles=5)) == [1.4, 1.4, 1.8, 1.9]
    assert lay(make("semi_long_three", pull=29.0)).size().length == pytest.approx(42.6, abs=.05)
    assert math.isclose(max(m["far"] for m in lay(make("semi_long_dolly")).moves() if m["node"].startswith("bolster")), 100.0)


@pytest.mark.parametrize("i", ("semi_low_wells", "semi_heavy_vessel", "semi_long_three", "trailer_drum_big"))
def test_one_choice_and_back_is_the_same_trailer(i):
    sp = make(i)
    for name in ("width", "axles", "floor", "pull", "spacing"):
        f = {q.id: q for q in V.fields(sp)}.get(name)
        for v in () if f is None else (f.lo, f.hi):
            try:
                q, said = V.change_said(sp, **{name: v})
            except ValueError:
                continue
            if not said:
                assert V.change(q, **{name: sp.get(name)}) == sp
