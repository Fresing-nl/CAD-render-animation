"""What one chooses on a bus and what opens (task 0888b): typed words, mirrors, covers with something behind them."""
from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("bpy")
from fresing_render.core import vehicles as V  # noqa: E402
from fresing_render.core.vehicles import bus_frame as F, bus_letters as L, bus_open as O, kit, modular, parts as PT, spec as SP  # noqa: E402

LAY = F.FRAME.layout
ALL = [t.id for t in F.modules("bus")]
MADE: dict = {}


def bus(t="city", **choices):
    sp = V.new("bus", design="bus_" + t, seed=3)
    return V.change(sp, **choices) if choices else sp


def wide(t="city", **more):
    """Everything open that opens on this one."""
    return bus(t, **more, **{f.id: 100 for f in F.fields(bus(t, **more)) if f.id in O.FACTS})


def model(p, level="near", split=False):
    k = p.key, level, split
    if k not in MADE:
        MADE[k] = modular.model_of(p, level, split, F.BUDGET)
    return MADE[k]


def points(p, m=None, keep=lambda q: True):
    return np.concatenate([q.V for q in modular.placed(m or model(p), p).parts if keep(q)])


# ---- typed words
def test_every_letter_one_can_type_is_there():
    assert [c for c in F.LETTERS if c != " " and not len(L.dots(c, .01))] == []
    assert [c for c in F.PAINTED if c != " " and c not in L.GLYPHS] == []


@pytest.mark.parametrize("name,good,bad", (("sign", "Zoo – ".replace("–", "-") + "Straße 7", ("x" * 25, "日本", "a\nb", 7)), ("number", "ab 12", ("123456789", "ß", "1/2"))))
def test_words_are_taken_or_refused_with_a_sentence(name, good, bad):
    assert LAY(bus(**{name: good})).written(name) == good.strip()
    for w in bad:
        with pytest.raises(ValueError) as e:
            bus(**{name: w})
        assert len(str(e.value)) > 15
        sp = {**bus(), name: w}                                        # out of a saved text: said, and still a bus
        lay = LAY(sp)
        assert lay.clashes and lay.pieces()


def test_another_destination_draws_only_the_sign_again():
    a, b = ({p.key: p for p in LAY(bus(sign=w, number=n)).pieces()} for w, n in (("12 Centrum", "4711"), ("7 Hafen", "0815")))
    assert {a[k].kind for k in set(a) - set(b)} == {"sign"} == {b[k].kind for k in set(b) - set(a)}
    assert not [p for p in LAY(bus(sign="", number="")).pieces() if p.kind == "sign"]


def test_the_rear_shows_the_line_only():
    def rear(w):
        return [p.v.words for p in LAY(bus(sign=w)).pieces() if p.kind == "sign" and p.v.lamp == "sign_rear"]
    assert (rear("12 Centrum"), rear("N7"), rear("Centrum"), rear("Am Zoo")) == (["12"], ["N7"], [], ["Am"])


# ---- mirrors
@pytest.mark.parametrize("t", ("city", "coach", "regional", "double_city"))
@pytest.mark.parametrize("kind", [m.id for m in F.modules("mirror") if m.id != "cameras"])
def test_no_mirror_reaches_into_the_glass_or_an_open_door(t, kind):
    for way in next(f for f in F.fields(bus(t)) if f.id == "door").ids():
        lay = LAY(bus(t, mirror=kind, door=way, open="all"))
        ps = lay.pieces()
        m = next(p for p in ps if p.module.role == "mirror")
        q = points(m)
        for d in ps:
            if d.kind == "door":
                w = points(d, keep=lambda q: q.name.startswith(("DOOR GLASS", "DOOR EDGE", "GRAB")))
                lo, hi = w.min(0) - .005, w.max(0) + .005
                assert not ((q > lo) & (q < hi)).all(1).any(), (t, kind, way)
        front = next(p for p in ps if p.kind == "front")
        glass = points(front, keep=lambda q: "SCREEN" in q.name)
        lo, hi = glass.min(0), glass.max(0)
        near = q[(np.abs(q[:, 1]) < hi[1] - .05) & (q[:, 2] > lo[2]) & (q[:, 2] < hi[2])]
        for x, y, z in near:                                           # ahead of the pane, not in it
            g = glass[np.argmin(np.hypot(glass[:, 1] - y, glass[:, 2] - z))]
            assert x > g[0] - .002, (t, kind, x, y, z)


# ---- what opens
@pytest.mark.parametrize("t", ALL)
def test_a_shut_bus_has_no_rooms_and_every_choice_opens_something(t):
    sp = bus(t)
    lay = LAY(sp)
    assert not [p for p in lay.pieces() if p.kind == "room"] and lay.shares() == {}
    names = [f.id for f in F.fields(sp) if f.id in O.FACTS]
    split = {p.prefix + n + p.tag for p in lay.pieces(True) for n in model(p, "near", True).doors}
    for n in names:
        got = LAY(bus(t, **{n: 50}))
        share = got.shares()
        assert not share or set(share.values()) == {.5}
        assert t != "city" or share, n
        moving = [m for p in got.pieces() for o in getattr(p.module, "opens", ()) if O.fact(o.id) == n for m in o.nodes]
        if n == "open_roof" and not moving:                             # nothing with a lid is up there now
            continue
        assert moving and (not share or set(share) & split), (n, sorted(share)[:4], sorted(split)[:9])


def test_a_part_that_opens_has_its_plain_name():
    for role in ("front", "rear", "panel", "shape", "thing"):
        for m in F.modules(role):
            assert {k: w for o in m.opens for k, w in o.nodes.items()} == dict(m.moving), m.id


@pytest.mark.parametrize("power", ("battery", "diesel", "hybrid", "gas", "hydrogen"))
def test_what_is_behind_stays_in_its_room(power):
    lay = LAY(wide(power=power))
    rooms = [p for p in lay.pieces() if p.kind == "room"]
    assert {"motor_room", "sill_room", "filler_room", "front_room"} <= {p.module.id for p in rooms}
    for p in rooms:
        for level in ("close", "near"):
            q = np.concatenate([w.V for w in model(p, level).parts])
            x0, x1, y0, y1, z0, z1 = p.v.room
            lo, hi = np.array([x0, y0, z0]) - .016, np.array([x1, y1, z1]) + .016
            out = np.maximum(lo - q.min(0), q.max(0) - hi).max()
            assert out <= 0, (p.module.id, level, q.min(0).round(3), q.max(0).round(3), p.v.room)


def test_the_covers_swing_out_and_not_through_the_bus():
    """Open, every cover lies outside the bus (behind it, ahead, beside, above), and its hinge stays where it was."""
    shut, far = LAY(bus()), LAY(wide())
    a = {(p.module.id, p.at): p for p in shut.pieces(True)}
    seen = set()
    for p in far.pieces(True):
        for o in getattr(p.module, "opens", ()):
            m = model(p, "near", True)
            for n in o.nodes:
                if n not in m.doors:
                    continue
                q = [w for w in m.parts if w.node == n]
                assert q, n
                at = PT.opened(q, m.doors, {n: 1.0})
                before, after = (np.concatenate([w.V for w in modular.placed(kit.Model(list(z)), p).parts]) for z in (q, at))
                c, d = before.mean(0), after.mean(0)
                go = {"motor": c[0] - d[0], "front": d[0] - c[0], "flaps": abs(d[1]) - abs(c[1]), "filler": abs(d[1]) - abs(c[1]), "roof": d[2] - c[2], "window": abs(d[0] - c[0])}[o.id]
                assert go > .10, (o.id, n, c, d)
                if o.id in ("flaps", "filler"):
                    assert np.abs(after[:, 1]).min() > 1.275 - .06, (n, np.abs(after[:, 1]).min())
                seen.add(o.id)
    assert seen >= {"motor", "front", "flaps", "filler", "roof", "window"} and a


def test_without_covers_one_sees_what_is_on_the_roof():
    lay = LAY(bus(on_roof=[["batteries", {"cover": "without"}], ["aircon", {"cover": "without"}]]))
    assert {p.module.id for p in lay.pieces() if p.kind == "room"} == {"pack_room", "cooler_room"}
    n = {p.module.id: p.v.nth for p in lay.pieces() if p.kind == "room"}
    assert n["pack_room"] >= 2


def test_a_whole_open_bus_keeps_its_triangles():
    for sp, most in ((bus(), 60000), (wide(), 72000)):
        assert sum(len(q.T) for p in LAY(sp).pieces() for q in model(p).parts) <= most


def test_the_trait_opens_a_bus_in_parts():
    sp = bus(open_motor=40)
    assert SP.trait(sp, "pose") == {"motor_cover": .4}
    lay = F.FRAME.drawn(sp, True)
    rear = next(p for p in lay.pieces() if p.kind == "rear")
    assert rear.v.open_motor == 0 and any(p.module.id == "motor_room" for p in lay.pieces())
