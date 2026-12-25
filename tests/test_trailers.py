"""Semi-trailers (task 0836d1): every design in every state – triangles, sizes, lamps, what moves. No Blender window."""
from __future__ import annotations

import bpy                                          # noqa: F401 – first: it brings mathutils
import numpy as np
import pytest

from fresing_render.core import lamps as L
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import bake, far, kit, looks, spec, trailer_frame as F

KINDS = [k for k in V.kinds("trailer") if k.id.startswith("semi_")]
DESIGNS = [d.id for k in KINDS for d in V.designs_of(k.id)]


STATES = {"semi_container_long": ("load", "none", "c20", "c45"), "semi_container_short": ("load", "none"), "semi_low_ramps": ("ramps", "down"), "semi_tipper_box": ("tip", "up"),
          "semi_tipper_round": ("tip", "up"), "semi_long_flat": ("pull", 4.0, 8.0), "semi_long_pole": ("pull", 6.0, 12.0)}


def states(d):
    """The design as it comes, with its legs up, and at work."""
    out = [V.new(d.kind, design=d.id), V.new(d.kind, design=d.id, legs="up")]
    name, *values = STATES.get(d.id, ("legs",))
    return out + [V.new(d.kind, design=d.id, **{name: v}) for v in values]


def test_every_kind_has_two_designs_to_choose_from():
    assert len(KINDS) == 10 and all(len(V.designs_of(k.id)) == 2 for k in KINDS)
    assert all(d.about and d.about.endswith(".") for k in KINDS for d in V.designs_of(k.id))


@pytest.mark.parametrize("i", DESIGNS)
def test_a_trailer(i):
    d = V.design(i)
    for sp in states(d):
        what = V.title(sp)
        assert V.problems(sp) == [], what
        size = d.size(sp)
        for level in ("near", "light"):
            m = bake.model(sp, level)
            assert kit.triangles(m.parts) <= (bake.NEAR if level == "near" else bake.LIGHT), (what, level)
            assert {p.mat for p in m.parts} <= set(looks.KEYS)
            P = np.concatenate([p.V for p in m.parts])
            assert np.isfinite(P).all()
            lo, hi = P.min(0), P.max(0)
            assert abs(lo[0] - size.rear) < .10 and abs(hi[0] - size.front) < .12, (what, level, lo, hi, size)        # (rubber blocks and hose heads)
            assert hi[2] < size.height + .05 and -.03 < lo[2] < .02, (what, level, lo[2], hi[2])
            body = np.concatenate([p.V[np.unique(p.T)] for p in m.parts if p.mat in ("body", "tarp")])
            assert np.abs(body[:, 1]).max() < size.width / 2 + .015, (what, level)
        assert L.check(m.lamps) == [] and L.places([p for p in m.lamps if "reflex_front" not in p.name], size.width / 2) == [], what
        assert all(p.at[2] < 1.5 for p in m.lamps if "reflex_front" in p.name)                              # R48 6.16.4.2: no lower place there
        names = {p.lamp.rpartition(":")[0] for p in m.parts if p.lamp}
        assert {p.name for p in m.lamps} <= names, what                                                    # a lamp without a face stays dark
        sides = sorted(p.at[0] for p in m.lamps if p.kind == "side_marker" and p.at[1] > 0)
        assert max(np.diff(sides)) <= 3.0 + 1e-6, (what, np.diff(sides))                                     # R48 6.18.4.3
        if sp.get("tip") != "up" and sp.get("ramps") != "down":
            assert sides[0] - size.rear <= 1.0, what
        wheels = {w for a in m.axles for w in a.wheels.values()}
        assert wheels <= {p.node for p in m.parts}
        with kit.at_level("light"):
            tri = sum(len(P) for P in far.shell(m, far.LIMIT - 24)[:1])
        assert tri <= far.LIMIT - 24, (what, tri)


@pytest.mark.parametrize("i", DESIGNS)
def test_it_stands_on_its_wheels_and_legs_behind_the_king_pin(i):
    d = V.design(i)
    sp = V.new(d.kind, design=i)
    how, at = spec.trait(sp, "hitch")
    m = bake.model(sp, "light")
    assert how == "fifth_wheel" and 1.0 < at[2] < 1.3 and at[1] == 0
    assert all(a.x < at[0] for a in m.axles) and max(a.x for a in m.axles) == 0.0                 # the first axle is where it counts from
    low = lambda q, node: min(p.V[:, 2].min() for p in q.parts if p.node == node)                   # noqa: E731
    assert abs(low(m, "wheel_1l")) < .03 and abs(low(m, "legs")) < .03
    up = bake.model(V.change(sp, legs="up"), "light")
    if d.kind != "semi_heavy":
        assert low(up, "legs") > .30
    else:
        assert not [p for p in up.parts if p.node == "legs"]                                          # loose props: taken away


def test_what_moves_moves():
    box = lambda sp, node: np.concatenate([p.V for p in bake.model(sp, "light").parts if p.node == node])        # noqa: E731
    for i in [d.id for d in V.designs_of("semi_tipper")]:
        flat, up = (box(V.new("semi_tipper", design=i, tip=t), "tip") for t in ("down", "up"))
        assert up[:, 2].max() > flat[:, 2].max() + 4 and up[:, 2].min() > .7
    for d in V.designs_of("semi_low"):
        if d.id == "semi_low_ramps":
            up, down = (box(V.new("semi_low", design=d.id, ramps=r), "ramps") for r in ("up", "down"))
            assert up[:, 2].max() > 3 and down[:, 2].max() < 1.1 and abs(down[:, 2].min()) < .03 and down[:, 0].min() < up[:, 0].min() - 2
    for d in V.designs_of("semi_long"):
        a, b = (d.size(V.new("semi_long", design=d.id, pull=n)).length for n in (0.0, 8.0))
        assert b == pytest.approx(a + 8, abs=.001)


def test_the_containers_have_their_own_sizes():
    """ISO 668: 20 ft 6.058, 40 ft 12.192, 45 ft 13.716 m; 2.438 wide; 2.591 high, a high one 2.896 – and that one still passes under 4.00 m."""
    for load, long, high in (("c20", 6.058, 2.591), ("c40", 12.192, 2.591), ("c45", 13.716, 2.896)):
        sp = V.new("semi_container", design="semi_container_long", load=load)
        P = np.concatenate([p.V for p in bake.model(sp, "light").parts if p.zone >= 1 and "LOCK" not in p.name])
        assert np.ptp(P, 0) == pytest.approx([long, 2.438, high], abs=.012), load
        assert spec.legal(sp) == [] and V.design_of(sp).size(sp).height <= 4.0


def test_a_special_load_may_be_larger_than_the_directive():
    wide = V.new("semi_heavy")
    assert V.design_of(wide).size(wide).width == 3.0 and spec.legal(wide) == []
