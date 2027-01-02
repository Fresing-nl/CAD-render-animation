"""Task 0892c: boats with rubber all round and the boats a ship carries – triangles per level, weight, set-ups, people, doors – and the davits they hang in."""

SECS = 462      # until a run has recorded it (task 1022)
import re

import numpy as np
import pytest

import bpy  # noqa: F401   (first: the vehicles' kit takes mathutils from it)

from fresing_render.core import boats as C
from fresing_render.core.boats import bake, looks
from fresing_render.core.boats import ship_frame as S
from fresing_render.core.hull_read import Hull
from fresing_render.core.vehicles import kit

MOST = {"close": 120_000, "near": 45_000, "light": 5_000, "far": 400}
LARGE = {"close": 200_000, "near": 80_000, "light": 8_000, "far": 400}                                  # from 13 m
LENGTHS = {"rib_console_2": (7.0, 9.1, 12.0), "fast_rescue_boat": (6.0, 7.2, 8.5), "rib_cabin": (9.0, 10.6, 12.0), "daughter_craft": (9.5, 11.0, 12.5), "lifeboat_closed": (5.0, 8.6, 15.0), "lifeboat_free_fall": (6.5, 8.0, 12.0)}
SETS = {
    "rib_console_2": [{"hull_tube": "grey"}, {"house_seats": 1}, {"house_cover": "open"}, {"drive": "rib_jets"}, {"drive_count": 1}, {"ends": ["rib_arch"]}],
    "fast_rescue_boat": [{"hull_collar": "orange"}, {"house_seats": 1}, {"ends": []}],
    "rib_cabin": [{"hull_tube": "orange"}, {"house_seats": 1}, {"house_raft": "no"}, {"drive": "rib_jets"}, {"drive_count": 3}],
    "daughter_craft": [{"house_raft": "no"}, {"house_long": 4.2}],
    "lifeboat_closed": [{"hull_tower": "dome"}, {"hull_lower": "white"}, {"hull_spray": "yes"}, {"hull_hatch": "open"}],
    "lifeboat_free_fall": [],
}
KEPT = {}


def spec(name, **more):
    sp = C.new(C.design(name).kind, design=name)
    return C.change(sp, **more) if more else sp


def made(name, level, **more):
    k = (name, level, repr(sorted(more.items())))
    if k not in KEPT:
        KEPT[k] = bake.model(spec(name, **more), level)
    return KEPT[k]


@pytest.mark.parametrize("name", LENGTHS)
def test_triangles_at_every_length(name):
    for L in LENGTHS[name]:
        for lv, most in (LARGE if L >= 13 else MOST).items():
            assert bake.triangles(made(name, lv, length=L)) <= most, (L, lv)


@pytest.mark.parametrize("name", LENGTHS)
def test_nothing_is_left_away_and_nothing_clashes(name):
    """A house that does not fit is left away without a word: every length has what the type usually has."""
    for L in np.linspace(LENGTHS[name][0], LENGTHS[name][-1], 7).round(1):
        sp = spec(name, length=float(L))
        lay = S.FRAME.layout(sp)
        assert not lay.clashes, (L, [c.text for c in lay.clashes])
        t = lay.type
        roles = {p.module.role for p in lay.puts}
        assert ("house" in roles) == (S.said(t, "house", L) != "none") and "drive" in roles, L
        assert len(lay.lists.get("ends", ())) == len(S.said(t, "ends", L) or ()), L


@pytest.mark.parametrize("name", LENGTHS)
def test_every_point_is_a_number_and_the_levels_are_one_size(name):
    size = {}
    for lv in MOST:
        m = made(name, lv, length=LENGTHS[name][1])
        for p in m.parts:
            assert np.isfinite(p.V).all() and np.isfinite(p.N).all(), p.name
            assert p.mat in looks.KEYS, (p.name, p.mat)
            assert np.asarray(p.T).min() >= 0 and np.asarray(p.T).max() < len(p.V), p.name
        V = np.concatenate([p.V for p in m.parts if p.name.startswith(("HULL", "TUBE", "COLLAR", "CANOPY")) and p.name not in ("TUBE SEAM",)])
        size[lv] = np.array([V.min(0), V.max(0)])
    assert np.abs(size["near"] - size["close"]).max() < .06
    assert np.abs(size["light"] - size["close"]).max() < .13
    assert np.abs(size["far"] - size["close"]).max() < .35


@pytest.mark.parametrize("name", LENGTHS)
def test_she_floats_at_her_weight_and_is_one_closed_body(name):
    import manifold3d as m3
    for L in LENGTHS[name]:
        V, T = made(name, "light", length=L).hull
        water = Hull(np.asarray(V), np.asarray(T)).at(0.0)
        said = C.design(name).floats(spec(name, length=L))
        a, b = (q.weight if hasattr(q, "weight") else q["weight"] for q in (water, said))
        a, b = (q / 1000 if q > 1000 else q for q in (a, b))
        assert a == pytest.approx(b, rel=.10), L
        m = m3.Manifold(m3.Mesh64(np.ascontiguousarray(V, float), np.ascontiguousarray(T, np.uint64)))
        assert m.status() == m3.Error.NoError and m.volume() > 0


@pytest.mark.parametrize("name, more", [(n, q) for n, w in SETS.items() for q in w])
def test_every_set_up_can_be_made(name, more):
    m, base = made(name, "near", **more), made(name, "near")
    a, b = (np.concatenate([p.V for p in q.parts]) for q in (m, base))
    same = len(a) == len(b) and np.abs(a - b).max() < .01 and [p.mat for p in m.parts] == [p.mat for p in base.parts]
    assert not same and bake.triangles(m) <= MOST["near"]


@pytest.mark.parametrize("name", ["rib_console_2", "fast_rescue_boat", "rib_cabin", "daughter_craft"])
def test_nobody_is_there_when_nobody_is_asked(name):
    assert any(p.name == "PERSON" for p in made(name, "near").parts)
    assert not any(p.name == "PERSON" for p in made(name, "near", hull_people="none", house_people="none").parts)


@pytest.mark.parametrize("name", LENGTHS)
def test_what_moves_has_a_part_of_its_own(name):
    for lv in ("close", "near"):
        m = made(name, lv, length=LENGTHS[name][1])
        nodes = {p.node for p in m.parts}
        assert set(m.moves) <= nodes and nodes <= set(m.moves) | {"body"}, lv
    assert m.moves


def test_a_short_boat_is_not_folded():
    """Taken out of her middle, 7 m of a boat drawn 8.5 m long had her bow inside her own stern."""
    for name in ("rib_console_2", "fast_rescue_boat", "rib_cabin", "daughter_craft"):
        f = S.FRAME.layout(spec(name, length=LENGTHS[name][0])).form
        x = [f.X(q) for q in np.linspace(-3.5, 4.0, 60)]
        assert np.diff(x).min() > .05, name


# --------------------------------------------------------------------------------------------- the davits
DAVITS = {"rescue_davit": ("service_ship", 85.0, "stands", ("home", "out", "down", "water")), "daughter_davit": ("service_ship", 95.0, "stands", ("home", "out", "down", "water")),
          "lifeboat_davits": ("service_ship", 85.0, "stands", ("home", "out", "down", "water")), "lifeboat_ramp": ("general_cargo", 100.0, "ends", ("home", "slip", "fall"))}


def ship(i, **own):
    name, L, where, _s = DAVITS[i]
    sp = spec(name, length=L, **{where: [[i, own]], **({"cranes": []} if where == "stands" else {})})
    lay = S.FRAME.layout(sp)
    p = next(q for q in lay.puts if q.module.id == i)
    return lay, p


def davit(i, level="near", **own):
    lay, p = ship(i, **own)
    with kit.at_level(level):
        m = p.module.make(p.v.at(level, False))
    return lay, p, S.placed(m, p, set(), set())


def boat_of(m):
    return np.concatenate([p.V for p in m.parts if p.node.endswith("_boat")])


@pytest.mark.parametrize("i", DAVITS)
def test_a_davit_stands_on_a_ship_within_its_triangles(i):
    for state in DAVITS[i][3][:2]:
        lay, p = ship(i, state=state)
        assert not lay.clashes, [c.text for c in lay.clashes]
        for k, lv in enumerate(("close", "near", "light")):
            m = davit(i, lv, state=state)[2]
            assert kit.triangles(m.parts) <= p.module.limits[k], (state, lv)
            assert all(np.isfinite(q.V).all() and q.mat in looks.KEYS for q in m.parts)
            nodes = {q.node for q in m.parts}
            assert {n for n in m.moves if not re.search("turn|level", n)} <= nodes and nodes <= set(m.moves) | {"body"}


@pytest.mark.parametrize("i", ["rescue_davit", "daughter_davit", "lifeboat_davits"])
@pytest.mark.parametrize("side", ["port", "starboard"])
def test_the_boat_comes_down_beside_the_ship(i, side):
    s = 1 if side == "port" else -1
    at = {}
    for state in DAVITS[i][3]:
        lay, p, m = davit(i, "light", state=state, side=side)
        at[state] = boat_of(m)
    edge = lay.form.edge(p.at[0])
    deck = p.at[2]
    assert at["home"][:, 2].min() > deck - .02                                                        # on her cradle she stands over the deck
    assert abs(np.median(at["home"][:, 1])) < edge
    for state in ("out", "down", "water"):
        assert (at[state][:, 1] * s).min() > edge - .02, state                                        # clear of the side
    assert at["out"][:, 2].min() > at["down"][:, 2].min() > at["water"][:, 2].min()
    keel = -at["water"][:, 2].min()
    assert .3 < keel < 1.8                                                                            # her water line lies at the sea


@pytest.mark.parametrize("i, slider", [("rescue_davit", "rescue_davit_arm"), ("daughter_davit", "daughter_davit_beams"), ("lifeboat_davits", "lifeboat_davit_arms")])
def test_the_slider_brings_the_boat_where_the_picture_has_it(i, slider):
    """The arm moved by hand to where "Swung out" stands puts the boat's hook over the same place."""
    home, out = (davit(i, "light", state=q)[2] for q in ("home", "out"))
    q = home.moves[slider]
    go = q.lo - out.moves[slider].lo if out.moves[slider].lo < 0 else 0.0
    boat = next(n for n in home.moves if n.endswith("_boat"))
    a, b = (np.array(m.moves[boat].at) for m in (home, out))
    ax, c = np.array(q.axis, float), np.array(q.at, float)
    if q.how == "slide":
        got = a + ax * go
    else:
        t, r = np.radians(go), a - c
        got = c + r * np.cos(t) + np.cross(ax, r) * np.sin(t) + ax * (ax @ r) * (1 - np.cos(t))
    assert np.abs(got - b).max() < .02


def test_the_ramp_lets_her_go_over_the_stern():
    lay, _p, home = davit("lifeboat_ramp", "light", state="home")
    fall = davit("lifeboat_ramp", "light", state="fall")[2]
    d = np.array(home.moves["ramp_boat"].axis)
    assert np.degrees(np.arcsin(-d[2])) == pytest.approx(35, abs=.1) and d[0] < 0
    a, b = boat_of(home), boat_of(fall)
    x = lay.form.stern
    assert a[:, 0].max() > x and b[:, 0].max() < x + .1 and b[:, 2].min() < .5


def test_no_word_reads_backwards_at_the_starboard_side():
    for i in ("rescue_davit", "daughter_davit"):
        assert not {p.name for p in davit(i, "close", side="starboard")[2].parts} & {"NAME", "LETTERS"}


# --------------------------------------------------------------------------------------------- what the review of 26 Dec found
def _tree(p):
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    return BVHTree.FromPolygons([Vector(v) for v in p.V], [tuple(map(int, t)) for t in p.T])


def _deep(part, points):
    """How far the deepest of the points lies in a closed part (m)."""
    from mathutils import Vector
    tree, worst = _tree(part), 0.0
    lo, hi = part.V.min(0), part.V.max(0)
    for q in points[((points > lo) & (points < hi)).all(1)]:
        n, at = 0, Vector(q)
        while n < 50:
            hit = tree.ray_cast(at, Vector((.013, .021, 1.0)))
            if hit[0] is None:
                break
            n, at = n + 1, hit[0] + Vector((0, 0, 1e-5))
        if n % 2:
            worst = max(worst, tree.find_nearest(Vector(q))[3])
    return worst


@pytest.mark.parametrize("name, role", [("rib_console_2", "house"), ("fast_rescue_boat", "house")])
def test_nobody_is_sunk_in_a_seat(name, role):
    lay = S.FRAME.layout(spec(name))
    p = next(q for q in lay.puts if q.module.role == role)
    with kit.at_level("close"):
        parts = p.module.make(p.v.at("close", False)).parts
    people = np.concatenate([q.V for q in parts if q.name == "PERSON" and q.mat == "coverall"])
    for seat in (q for q in parts if q.name in ("JOCKEY SEAT", "JOCKEY POD", "JOCKEY BACK")):
        assert _deep(seat, people) < .045, seat.name                       # (a cushion gives a little)


@pytest.mark.parametrize("name", ["rib_console_2", "fast_rescue_boat", "rib_cabin", "daughter_craft"])
def test_the_helmsman_holds_the_wheel(name):
    lay = S.FRAME.layout(spec(name))
    p = next(q for q in lay.puts if q.module.role == "house")
    with kit.at_level("close"):
        parts = p.module.make(p.v.at("close", False)).parts
    wheel = next(q for q in parts if q.name == "STEERING WHEEL").V
    hands = np.concatenate([q.V for q in parts if q.name == "PERSON" and q.mat in ("dark", "skin")])
    near = np.linalg.norm(hands[:, None] - wheel[None, ::3], axis=2).min(1) < .03
    side = wheel[:, 1].mean()
    assert (near & (hands[:, 1] > side)).sum() > 5 and (near & (hands[:, 1] < side)).sum() > 5


@pytest.mark.parametrize("name", ["rib_console_2", "rib_cabin", "fast_rescue_boat", "daughter_craft"])
def test_a_name_lies_whole_on_the_skin(name):
    from mathutils import Vector
    lay = S.FRAME.layout(spec(name))
    p = next(q for q in lay.pieces() if q.module.role == "hull")
    for level in ("close", "near"):
        with kit.at_level(level):
            parts = p.module.make(p.v.at(level, False)).parts
        trees = [_tree(q) for q in parts if q.name.startswith(("TUBE", "HULL")) and q.name != "TUBE PATCH"]
        for q in (q for q in parts if q.name == "NAME"):
            c = q.V[q.T].mean(1)
            for a, n in zip(c, q.N[q.T[:, 0]]):
                gaps = [.05 - h[3] for h in (t.ray_cast(Vector(a + n * .05), Vector(-n), .12) for t in trees) if h[0] is not None]
                assert gaps and -.012 < max(gaps) < 0, (level, max(gaps, default=None))
