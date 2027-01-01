"""Heavy and long trailers (task 0884g): low loaders, long flats, a dolly that steers itself, modules, girders, a jeep, cable drums."""
from __future__ import annotations

SECS = 37      # until a run has recorded it (task 1022)

import math

import bpy  # noqa: F401  (Blender first: the app reads mathutils)
import numpy as np
import pytest

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import modular
from fresing_render.core.vehicles import trailer_frame as F
from fresing_render.core.vehicles.trailer_chassis import _heavy

LOW = ("semi_low_wells", "semi_low_wheels", "semi_low_neck", "semi_low_jeep", "semi_low_digger", "semi_drum_three")
LONG = ("semi_long_three", "semi_long_dolly", "semi_long_beam", "semi_long_pipes")
HEAVY = ("semi_heavy_rows", "semi_heavy_line", "semi_heavy_vessel", "semi_heavy_spacer", "semi_heavy_girders", "semi_heavy_jeep", "semi_drum_beam")
DRUMS = ("trailer_drum_big", "trailer_drum_small")
ALL = LOW + LONG + HEAVY + DRUMS


def trailer(i, **choices):
    sp = V.new(V.design(i).kind, design=i)
    return V.change(sp, **choices) if choices else sp


def lay(sp):
    return F.FRAME.layout(sp)


def model(sp, role, level="near"):
    p = next(p for p in lay(sp).pieces() if p.module.role == role and p.module.make)
    return modular.model_of(p, level, False, F.BUDGET)


@pytest.mark.parametrize("i", ALL)
def test_a_start_is_what_it_says(i):
    """Nothing of a start had to give way, and it is no trailer to choose from before the owner has seen it."""
    sp, start = trailer(i), F.STARTS[i]
    assert V.problems(sp) == [] and not V.design(i).offered
    for name, want in start.items():
        got = sp.get(name)
        if got is not None and name not in ("pulled",):
            assert got == want or list(got) == list(want), (name, got, want)
    if "axles" in start:
        assert lay(sp).n == start["axles"]


# --------------------------------------------------------------------------------------------- numbers of the sheets (REF-trailers.md, part g)
@pytest.mark.parametrize("width, steering, wide", ((2.55, "led", .754), (2.75, "led", .954), (3.0, "led", 1.104), (2.55, "lines", .604), (2.75, "lines", .804), (3.0, "lines", .84)))
def test_the_well_for_the_arm_is_as_wide_as_the_wheels_leave_it(width, steering, wide):
    q = lay(trailer("semi_low_wells", width=width, steering=steering))
    assert q.at.laid[0] == wide
    s = model(trailer("semi_low_wells", width=width, steering=steering), "frame")
    walls = np.concatenate([p.V for p in s.parts if p.name == "WELL WALL"])
    assert abs(np.abs(walls[:, 1]).min() - wide / 2) < 2e-3
    y, inner = q.track()
    assert inner - q.tyre.w / 2 > wide / 2 + .02                      # the inner tyre beside the well


def test_the_beds_lie_as_low_as_the_makers():
    assert lay(trailer("semi_low_wheels")).floor == .71 and lay(trailer("semi_low_wells")).floor == .84
    assert lay(trailer("semi_low_neck", floor=.30)).floor == .30
    with pytest.raises(ValueError):
        trailer("semi_low_wells", floor=.72)                          # (over closed wheels: their tyres need the room)


@pytest.mark.parametrize("length, tubes, most, whole", ((13.5, "2", 20.4, 33.9), (13.5, "3", 30.6, 44.1), (16.5, "3", 39.0, 55.5)))
def test_the_long_flat_pulls_out_as_far_as_its_tubes_reach(length, tubes, most, whole):
    sp = trailer("semi_long_three", length=length, frame_tubes=tubes)
    out = V.change(sp, pull=math.floor(most * 2) / 2)
    assert abs(V.design_of(out).size(out).length - whole) < .55
    with pytest.raises(ValueError, match="slides out|Pull"):
        V.change(sp, pull=round(math.ceil(most * 2 + .1) / 2, 1), length=length, frame_tubes=tubes)


@pytest.mark.parametrize("n", (1, 2, 3))
@pytest.mark.parametrize("pull", (.5, 4.0, 9.0))
def test_every_tube_lies_in_the_one_before_it(n, pull):
    from fresing_render.core.vehicles.trailer_chassis._kit import Bench

    class V_:
        near, close, level, paint = True, False, "near", "body"

        def pick(self, *a):
            return a[1]
    s = Bench(V_())
    _heavy.tubes(s, 0.0, pull, n, .5, 1.0, .20)
    got = [p for p in s.m.parts if p.name == "TUBE"]
    assert len(got) == n
    for a, b in zip(got, got[1:]):
        assert (b.V[:, 1:].min(0) > a.V[:, 1:].min(0) + .02).all() and (b.V[:, 1:].max(0) < a.V[:, 1:].max(0) - .02).all()
        assert -a.V[:, 0].min() > -b.V[:, 0].max() + .1               # they overlap along the trailer
    assert max(-p.V[:, 0].min() for p in got) == pytest.approx(pull + .45, abs=.01)


@pytest.mark.parametrize("n", (2, 3, 4, 5))
def test_the_dolly_has_the_steps_of_the_real_one(n):
    ax = lay(trailer("semi_long_dolly", axles=n)).at.axles
    assert [round(b - a, 2) for a, b in zip(ax, ax[1:])] == {2: [1.31], 3: [1.31, 1.41], 4: [1.80, 2.10, 1.40], 5: [1.80, 1.90, 1.40, 1.40]}[n]


def test_modules_from_two_to_twenty_lines_and_two_rows():
    for n in (2, 7, 20):
        q = lay(trailer("semi_heavy_line", axles=n))
        assert q.n == n and q.at.rear - q.at.axles[-1] == pytest.approx(.75) and len(q.turned) == n
    two = trailer("semi_heavy_rows", load="none")
    q = lay(two)
    assert q.width == 6.0 and len(q.F.rows(q)) == 2
    wheels = [p for p in q.pieces() if p.kind in ("wheel", "wheels")]
    assert len(wheels) == 4 * q.n and {round(p.at[1], 3) for p in wheels} == {round(a + b, 3) for a in (-1.5, 1.5) for b in (-1.32, 1.32)} or len({round(p.at[1], 3) for p in wheels}) == 4
    one = V.change(two, frame_side="one", width=3.0)
    assert lay(two).most > 1.9 * lay(one).most


# --------------------------------------------------------------------------------------------- what holds a load fits it by itself
@pytest.mark.parametrize("thick", (.4, 1.0, 1.6, 2.0))
def test_the_saddles_fit_the_tube(thick):
    sp = trailer("semi_long_dolly", load_thick=thick)
    q, s = lay(sp), model(sp, "body", "close")
    r, z = thick / 2, .29 + thick / 2
    pads = [p for p in s.parts if p.name == "SADDLE PAD"]
    assert len(pads) == 2
    for p in pads:
        d = np.hypot(p.V[:, 1], p.V[:, 2] - z)
        assert d.min() == pytest.approx(r, abs=.02) and d.min() > r - .001        # it lies in the pad and not in its rubber
    assert q.load_at[1] == pytest.approx(q.floor + .29)


@pytest.mark.parametrize("high", (.6, 1.4, 2.0))
def test_the_posts_stand_close_beside_a_beam(high):
    sp = trailer("semi_long_beam", load_high=high)
    wide = lay(sp).carried()[1]
    s = model(sp, "body", "close")
    inside = min(np.abs(p.V[:, 1]).min() for p in s.parts if p.name == "SADDLE POST PAD")
    assert wide / 2 < inside < wide / 2 + .04


def test_the_dolly_stands_under_the_rear_of_what_it_carries():
    a, b = (lay(trailer("semi_long_dolly", load_length=n)) for n in (16.0, 45.0))
    assert a.at.seat[1] < 14 and b.at.seat[1] > 30
    for q, n in ((a, 16.0), (b, 45.0)):
        d0 = q.load_at[0]
        assert d0 < q.at.seat[0] and d0 + n > q.at.seat[1]


@pytest.mark.parametrize("wide", (2.8, 3.8, 4.9))
def test_the_girders_stand_close_beside_the_load(wide):
    sp = trailer("semi_heavy_girders", load_width=wide)
    s = model(sp, "frame")
    inside = min(np.abs(p.V[:, 1]).min() for p in s.parts if p.name == "GIRDER CHORD")
    assert wide / 2 + .02 < inside < wide / 2 + .30


@pytest.mark.parametrize("across, wide", ((2.5, 1.0), (3.6, 1.8), (5.0, 2.4)))
def test_the_drum_trailer_is_made_for_its_drum(across, wide):
    sp = trailer("trailer_drum_big", load_across=across, load_wide=wide)
    q = lay(sp)
    shaft = q.at.laid[0]
    assert shaft - across / 2 == pytest.approx(.30, abs=.01)          # lifted off the road
    inner = q.track()[1] or q.track()[0]
    assert inner - q.tyre.w / 2 > wide / 2 + .05                      # the wheels stand beside it
    arms = model(sp, "frame")
    down = arms.doors["drum_arms"]
    x, _y, z = down.pivot
    p, t = np.array([-q.at.laid[1] - x, shaft - z]), math.radians(down.far)
    assert p[0] * math.sin(t) + p[1] * math.cos(t) + z - across / 2 == pytest.approx(0.0, abs=.05)      # let down, the drum stands on the road


# --------------------------------------------------------------------------------------------- what moves
def test_every_drum_turns_by_itself():
    for n in (1, 2, 3):
        sp = trailer("semi_drum_three", load_count=str(n))
        got = [m for m in lay(sp).moves() if m["node"].startswith("drum_")]
        assert [m["node"] for m in got] == [f"drum_{k + 1}" for k in range(n)] and all(m["how"] == "y" and m["far"] == 360.0 for m in got)
        s = model(sp, "load")
        for m in got:                                                 # it turns about its own middle
            d = s.doors[m["node"]]
            flange = np.concatenate([p.V for p in s.parts if p.node == m["node"] and p.name == "DRUM FLANGE"])
            assert (flange.min(0) + flange.max(0))[[0, 2]] / 2 == pytest.approx([d.pivot[0], d.pivot[2]], abs=.02)
    beam = [m for m in lay(trailer("semi_drum_beam")).moves() if m["node"].startswith("drum_")]
    assert len(beam) == 2 and all(m["how"] == "x" for m in beam)


def test_what_moves_has_a_plain_name():
    names = {m["node"]: m["name"] for i in ALL for m in lay(trailer(i)).moves()}
    assert names["ramps"] == "Ramps" and names["ramp_ends"] == "The ends of the ramps" and names["bolster_f"] == "The turning beam at the front"
    assert names["drum_1"] in ("The drum", "The first drum") and names["fifth"] and all(len(n) > 2 and n[0].isupper() for n in names.values())


@pytest.mark.parametrize("i", ("semi_low_wells", "semi_low_wheels"))
def test_the_ramps_reach_the_road_and_fold(i):
    from fresing_render.core.vehicles.parts import opened
    up, down = trailer(i, ramps="up"), trailer(i, ramps="down")

    def ramp(sp, share=None):
        p = next(p for p in lay(sp).pieces() if p.module.id == "ramps_wide")
        s = modular.model_of(p, "near", False, F.BUDGET)
        parts = [q for q in s.parts if q.node in ("ramps", "ramp_ends")]
        parts = opened(parts, s.doors, share) if share else parts
        P = np.concatenate([q.V for q in parts]) + np.array(p.at)
        return P.min(0), P.max(0)
    (lo, _hi), (a, b) = ramp(down), ramp(up, {"ramps": 1.0, "ramp_ends": 1.0})
    assert -.03 < lo[2] < .06 and -.03 < a[2] < .06                   # shown lowered, and moved there by hand: the same place
    assert a == pytest.approx(lo, abs=.02) and b == pytest.approx(_hi, abs=.02)
    (_l, h1), (_m, h2) = ramp(up), ramp(down, {"ramps": 1.0, "ramp_ends": 1.0})
    assert h1 == pytest.approx(h2, abs=.02)                           # and folded up again


def test_the_rams_of_the_ramps_go_along():
    """Up and down their heads sit on the ramp: a ram that stays behind stands in the air."""
    from fresing_render.core.vehicles.parts import opened
    p = next(p for p in lay(trailer("semi_low_wells", ramps="up")).pieces() if p.module.id == "ramps_wide")
    s = modular.model_of(p, "near", False, F.BUDGET)
    for share in ({}, {"ramps": 1.0, "ramp_rams": 1.0, "ramp_ends": 1.0}):
        parts = opened(s.parts, s.doors, share)
        rod = min((q for q in parts if q.name == "RAMP RAM" and q.mat == "chrome" and q.V[:, 1].mean() > 0), key=lambda q: 0)
        pin = next(q for q in parts if q.name == "RAMP HINGE" and q.node == "ramps" and q.V[:, 1].mean() > 0)
        assert np.linalg.norm(rod.V - pin.V.mean(0), axis=1).min() < .05


# --------------------------------------------------------------------------------------------- a load's size
@pytest.mark.parametrize("load, start, sizes", (("cable_drums", "semi_drum_three", ({"load_across": 1.4, "load_wide": .8}, {"load_across": 3.0, "load_count": "2", "load_build": "steel"}, {"load_full": "empty"})),
                                                ("heavy_pipes", "semi_long_pipes", ({"load_thick": .2, "load_layers": "3"}, {"load_what": "piles", "load_thick": .4}, {"load_thick": 1.2, "load_layers": "1"})),
                                                ("heavy_tank", "semi_heavy_vessel", ({"load_across": 2.0}, {"load_length": 6.0})), ("heavy_transformer", "semi_low_jeep", ({"load_length": 4.0}, {"load_height": 2.0}))))
def test_a_load_is_as_large_as_it_says(load, start, sizes):
    for more in ({}, *sizes):
        sp = trailer(start, **more)
        assert sp["load"] == load, more
        q = lay(sp)
        n, w, h = q.L.size(q.load_v())
        for level in ("close", "near", "light"):
            P = np.concatenate([p.V for p in model(sp, "load", level).parts])
            lo, hi = P.min(0), P.max(0)
            assert lo[2] > -.02 and hi[2] <= h + .04 and hi[1] - lo[1] <= w + .15 and hi[0] - lo[0] <= n + .15, (more, level, lo, hi, (n, w, h))
            assert hi[2] > h * .85 and hi[0] - lo[0] > n * .9


@pytest.mark.parametrize("i", ALL)
def test_it_goes_to_text_and_back(i):
    sp = trailer(i)
    assert V.read(V.write(sp)) == sp
