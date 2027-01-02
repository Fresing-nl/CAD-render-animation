"""Semi-trailers (task 0836d1): every design in every state – triangles, sizes, lamps, what moves. No Blender window."""
from __future__ import annotations

import bpy                                          # noqa: F401 – first: it brings mathutils
import numpy as np
import pytest

from fresing_render.core import lamps as L
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import bake, far, kit, looks, spec, trailer_frame as F
from fresing_render.core.vehicles.parts import opened

KINDS = [k for k in V.kinds("trailer") if k.id.startswith("semi_") and k.id != "semi_wind"]          # (0884n: tests/test_wind_transport.py)
DESIGNS = [d.id for k in KINDS for d in V.designs_of(k.id)]


STATES = {"semi_container_long": ("load", "none", "c20", "c45"), "semi_container_short": ("load", "none"), "semi_low_ramps": ("ramps", "down"), "semi_tipper_box": ("tip", "up"),
          "semi_tipper_round": ("tip", "up"), "semi_long_flat": ("pull", 4.0, 8.0), "semi_long_pole": ("pull", 6.0, 12.0)}


def states(d):
    """The design as it comes, with its legs up, and at work."""
    out = [V.new(d.kind, design=d.id), V.new(d.kind, design=d.id, legs="up")]
    name, *values = STATES.get(d.id, ("legs",))
    return out + [V.new(d.kind, design=d.id, **{name: v}) for v in values]


WAITING = ("semi_timber", "semi_upright", "semi_boat", "trailer_boat", "semi_cars", "trailer_cars", "semi_trucks", "trailer_machine")


def test_every_kind_has_two_designs_to_choose_from():
    assert len(KINDS) == 18 and all(len(V.designs_of(k.id, offered=False)) >= 2 for k in KINDS if k.id not in ("semi_race", "semi_trucks"))
    assert len(V.designs_of("semi_trucks", offered=False)) == 1 and not any(V.designs_of(i) for i in WAITING)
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


# -- the parts that move, each about its own hinge

MOVING = {"semi_reefer_town": {"door_rl", "door_rr", "door_side", "tail_lift"}, "semi_tipper_round": {"tip", "tailgate"}, "semi_tipper_box": {"tip", "door_rl", "door_rr"},
          "semi_low_ramps": {"ramps"}, "semi_long_pole": {"bolster_f", "bolster_r"},
          "semi_curtain_boards": {"door_rl", "door_rr", "boards_l", "boards_r"},
          **{i: {"door_rl", "door_rr"} for i in ("semi_curtain_long", "semi_box_long", "semi_box_ribbed", "semi_reefer_long")}}
RAMS = {"RAM", "RAM STAGE", "RAM PIN", "RAM FRAME", "RAMP RAM"}                                            # drawn for the state: no parts of their own yet


def follows(m) -> set:
    """The parts nobody moves by hand (task 0884j): a tipping body's ram and its stages, the arms under a tail lift. Each names what it goes along with."""
    got = {n: d for n, d in m.doors.items() if d.how in ("ram", "arm")}
    assert all(d.far["by"] in m.doors for d in got.values())
    return set(got)


@pytest.mark.parametrize("i", DESIGNS)
def test_in_parts_it_is_the_same_trailer(i):
    """Made in parts and each part put where the choices have it = the whole one; every part that moves has a hinge, every hinge a part."""
    d = V.design(i)
    for sp in states(d):
        m, whole = bake.model(sp, "light", split=True), bake.model(sp, "light")
        nodes = {p.node for p in m.parts}
        legs = {"legs"} if d.kind != "semi_heavy" else set()
        box = {"door_rl", "door_rr"} if str(sp.get("load")) in ("c20", "c30", "c40", "c45") else set()      # (a container's own doors: 0884f; test_trailer_bodies_f)
        assert set(m.doors) - follows(m) == MOVING.get(i, set()) | legs | box and set(m.doors) <= nodes, (V.title(sp), set(m.doors), nodes)
        assert {n for n in nodes if not n.startswith("wheel_")} - {"body"} == set(m.doors) | (nodes & {"legs"})
        assert all(e.on in ("", *m.doors) for e in m.doors.values())
        there = opened(m.parts, m.doors, V.get(d.kind).pose(sp))
        own = lambda ps: np.concatenate([p.V for p in ps if p.node in {*m.doors, "body"} and p.name not in RAMS and "MARKER BOARD" not in p.name])       # noqa: E731
        a, b = own(there), own(whole.parts)
        assert a.shape == b.shape and np.abs(a - b).max() < 1e-4, V.title(sp)


@pytest.mark.parametrize("i", [i for i in MOVING if "door_rl" in MOVING[i]])
def test_the_rear_doors_open_round_to_the_sides(i):
    m = bake.model(V.new(V.design(i).kind, design=i), "light", split=True)
    size = V.design(i).size(V.new(V.design(i).kind, design=i))
    pts = lambda ps, n: np.concatenate([p.V for p in ps if p.node == n])                                    # noqa: E731
    for n, s in (("door_rl", 1), ("door_rr", -1)):
        shut = pts(m.parts, n)
        assert (shut[:, 1] * s).max() > 0 and np.ptp(shut[:, 0]) < .15, n                                     # flat across the rear, its own half
        for share in (.3, .5, .75, 1.0):
            P = pts(opened(m.parts, m.doors, {n: share}), n)
            ahead = P[P[:, 0] > size.rear + .20]                                                              # what has come round beside the body
            assert len(ahead) == 0 or (ahead[:, 1] * s).min() > size.width / 2 - .02, (n, share)              # … is beside it, not in it
        assert P[:, 0].max() > size.rear + .8


def test_the_tailgate_hangs_upright_when_the_body_is_tipped():
    m = bake.model(V.new("semi_tipper", design="semi_tipper_round"), "light", split=True)
    P = np.concatenate([p.V for p in opened(m.parts, m.doors, {"tip": 1.0, "tailgate": 1.0}) if p.node == "tailgate"])
    Q = np.concatenate([p.V for p in m.parts if p.node == "tailgate"])
    assert np.allclose(np.ptp(P, 0), np.ptp(Q, 0), atol=2e-3) and P[:, 2].max() > Q[:, 2].min()


def test_the_tail_lift_and_the_side_door_open_outwards():
    m = bake.model(V.new("semi_reefer", design="semi_reefer_town"), "light", split=True)
    a = {n: np.concatenate([p.V for p in opened(m.parts, m.doors, {n: 1.0}) if p.node == n]) for n in ("tail_lift", "door_side")}
    rear = V.design("semi_reefer_town").size(V.new("semi_reefer", design="semi_reefer_town")).rear
    assert a["tail_lift"][:, 0].min() < rear - 1.5 and np.ptp(a["tail_lift"][:, 2]) < .15
    assert a["door_side"][:, 1].min() < -2.0 and a["door_side"][:, 1].max() < -1.2
