"""The machines that look after the track (task 0907b): their ready moves, and that the shapes move as the moves say."""
from __future__ import annotations

import functools

import bpy  # noqa: F401  (brings mathutils)
import numpy as np
import pytest

from fresing_render.core import track_work as W

BODIES = {"tamper": "tamper", "regulator": "regulator", "rail_crane": "crane", "ballast": "ballast", "grinder": "grinder", "wire_car": "wire_car"}
BY_POSE = {"tamper": ("DIVE ROD", "HOSE"), "regulator": ("PLOUGH RAM", "BRUSH RAM", "BRUSH LINK"), "rail_crane": ("BOOM RAM", "HOIST ROPE"), "ballast": ("STONES",), "grinder": ("SUCTION HOSE", "FRAME RAM", "SPARKS"), "wire_car": ()}      # drawn as long as the pose needs them


@functools.lru_cache(None)
def shape(body, level="light", **_):
    return made(body, level, ())


def made(body, level, own):
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import modular, train_frame as F
    design = "rail_" + BODIES[body]
    sp = V.new(V.design(design).kind, design=design, **dict(own))
    p = next(q for q in F.FRAME.layout(sp).pieces() if q.module.id == body)
    return modular.model_of(p, level, False, F.BUDGET), p.module


# ---------------------------------------------------------------------------------------------- the moves
@pytest.mark.parametrize("per, pitch", [(3, .60), (2, .60), (1, .60), (3, .65)])
def test_the_tines_dive_between_the_same_sleepers_while_the_machine_rolls_on(per, pitch):
    sleepers = np.arange(40) * pitch
    at = W.groups(sleepers, per)
    dives = {}
    for p in np.arange(at[1], at[6], .01):
        n = W.tamper(float(p), at)
        assert all(-1e-9 <= n[k] <= 1 + 1e-9 for k in n)
        if n["tines"] > .02:
            over = p + n["frame"] * W.TAMPER.step
            k = int(np.argmin([abs(over - g) for g in at]))
            assert abs(over - at[k]) < .004
            dives.setdefault(k, []).append((n["tines"], n["squeeze"]))
        if n["squeeze"] > .01:                                       # they press only when they are all the way down
            assert n["tines"] > .95
    assert sorted(dives) == list(range(2, 7)) and all(max(t for t, _s in d) > .999 and max(s for _t, s in d) > .999 for d in dives.values())


def test_the_tamper_only_knows_where_it_is():
    at = W.groups(np.arange(12) * .6)
    assert W.tamper(3.1, at) == W.tamper(3.1, at)
    assert W.tamper(-20, at)["tines"] == W.tamper(90, at)["tines"] == 0 and W.tamper(0, [])["frame"] == 0
    odd = W.groups([0, .6, 1.2, 1.9, 2.5, 3.0, 3.7], 3)                # sleepers that do not lie evenly: the block goes to where they are; the seventh is left
    assert np.allclose(odd, [.6, 7.4 / 3])


def test_the_track_lies_higher_behind_the_rollers():
    z = W.raised(np.array([0.0, 20, 25, 30, 40]), 20.0, .04)
    assert np.allclose(z[[0, 1, 3, 4]], [.04, .04, 0, 0]) and 0 < z[2] < .04


def test_what_must_come_first_comes_first():
    to = W.CRANE.pose("work")
    for u in np.linspace(0, 1, 60):
        n = W.crane(u, to)
        if abs(n["turn"]) > 0:
            assert n["foot"] == 1.0 and n["boom"] == to["boom"]           # it turns only on its feet, the boom clear of the rest
        if n["foot"] > 0:
            assert n["leg"] == 1.0
        q = W.wire(u, W.WIRE.pose("work"))
        if q["aside"] > 0:
            assert q["platform"] == 1.0
        assert abs(q["basket"] * 360 + q["arm"] * W.WIRE.arm + q["fore"] * W.WIRE.fore) < 1e-9
    for p in np.linspace(-3, 53, 200):
        g = W.grinder(p, 0, 50)
        assert g["stones"] == 0 or g["frames"] == 1.0 or p > 47
        assert not g["sparks"] or g["stones"] > .9
        assert (W.ballast(p, 0, 50, (1, 4))["flap_2"], W.regulator(p, 0, 50)["plough"] * (p < 2)) == (0, 0)
    assert W.crane(0, to) == W.CRANE.pose("travel") and W.crane(1, to) == pytest.approx(to)


# ---------------------------------------------------------------------------------------------- the shapes
@pytest.mark.parametrize("body", BODIES)
def test_the_parts_go_where_the_move_says(body):
    """Drawn at work = drawn for travelling, then every moving part put where its share says."""
    from fresing_render.core.vehicles.parts import opened
    table = {"tamper": W.TAMPER, "regulator": W.REGULATOR, "rail_crane": W.CRANE, "ballast": W.HOPPER, "grinder": W.GRINDER, "wire_car": W.WIRE}[body]
    now = table.pose("work")
    now = {f"flap_{i}": now["flap"] for i in (1, 2, 3, 4)} if body == "ballast" else {"brush": 0.0, **now} if body == "regulator" else now
    share = W.shares(body, now)
    a, module = made(body, "near", ())
    b, _m = made(body, "near", (("body_pose", "work"),))
    assert set(share) <= set(module.moving) == set(a.doors) == set(b.doors)
    keep = lambda ps: [p for p in ps if p.node != "body" and not p.name.startswith(BY_POSE[body])]                # noqa: E731
    got, want = opened(keep(a.parts), a.doors, share), keep(b.parts)
    assert [p.name for p in got] == [p.name for p in want] and len(got) > 3
    moved = 0
    for p, q, r in zip(got, want, keep(a.parts)):
        P, Q, R = (np.array([o.V.min(0), o.V.max(0)]) for o in (p, q, r))                                  # (thinned out, a shape may be cut otherwise: its box says where it is)
        assert np.abs(P - Q).max() < .03, (p.name, p.node)
        moved += np.abs(Q - R).max() > .03
    assert moved > .5 * len(got)


@pytest.mark.parametrize("per", ["3", "2", "1"])
def test_every_tine_stands_beside_sleeper_and_rail(per):
    m, _ = made("tamper", "near", (("body_pose", "work"), ("body_per", per)))
    feet = [p for p in m.parts if p.name == "TINE FOOT"]
    assert len(feet) == 16 * int(per)
    c = np.mean([p.V.mean(0) for p in feet], 0)
    middles = c[0] + (np.arange(int(per)) - (int(per) - 1) / 2) * W.SLEEPER
    for p in feet:
        x = np.abs(p.V[:, 0][:, None] - middles[None]).min(1)
        assert p.V[:, 2].min() < -.40 and x.min() > .135 and x.max() < .30
        assert (np.abs(np.abs(p.V[:, 1]) - .7535) > .080).all()          # the rail's foot is 150 mm wide


@pytest.mark.parametrize("body", BODIES)
def test_every_choice_is_drawn(body):
    """Every choice at the lightest level: whole shapes, inside the limit, nothing lower than the rail for travelling (the tamper's frame has wheels of its own on it)."""
    _m, module = made(body, "light", ())
    for f in module.fields:
        for o in getattr(f, "options", None) or ():
            m, _ = made(body, "light", ((f"body_{f.id}", o.id),))
            V = np.concatenate([p.V for p in m.parts])
            assert np.isfinite(V).all() and all(len(p.T) for p in m.parts)
            if (f.id, o.id) != ("pose", "work"):
                assert V[:, 2].min() > (-.03 if body == "tamper" else .06) and np.abs(V[:, 1]).max() < 1.60 and V[:, 2].max() < 4.30, (f.id, o.id)


# what the real one measures (tasks/0907/REF-looks.md): length over buffers, width, the roof's height, mm; how far ours may be from it
REAL = {"tamper": ((30400, 5), (2900, 40), (3900, 60)), "regulator": ((17230, 40), (3000, 60), (3800, 160)), "crane": ((15000, 5), (2950, 100), (3900, 90)), "ballast": ((15640, 5), (2950, 60), (3550, 60)), "grinder": ((26140, 45), (2900, 100), (3800, 60))}


@pytest.mark.parametrize("start", REAL)
def test_the_sizes_are_the_real_ones(start):
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import modular, train_frame as F
    sp = V.new(V.design("rail_" + start).kind, design="rail_" + start)
    lay = F.FRAME.layout(sp)
    assert lay.clashes == []
    P = [np.concatenate([q.V for q in m.parts]) * [*p.turn, 1] + p.at for p in lay.pieces() for m in [modular.model_of(p, "light", False, F.BUDGET)] if m.parts]
    span = (np.concatenate(P)[:, 0].max() - np.concatenate(P)[:, 0].min()) * 1000
    for got, (real, off) in zip((span, lay.wide * 1000, lay.high * 1000), REAL[start]):
        assert abs(got - real) <= off, (start, got, real)
    assert len(lay.axle_list()) == {"crane": 8, "regulator": 2}.get(start, 4)
