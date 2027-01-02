"""The crew catamaran with two axe bows, the crew boat on two torpedoes and the landing craft (task 0892c, ``core/boats/ship_parts/boat_axe_twin.py``,
``boat_small_waterplane.py``, ``boat_landing.py``): their sizes, their limits with the heaviest choices, how they float, what moves."""

SECS = 1408      # until a run has recorded it (task 1022)
import bpy  # noqa: F401
import manifold3d as m3
import numpy as np
import pytest

from fresing_render.core import boats as C
from fresing_render.core.boats import bake
from fresing_render.core.hull_read import Hull

MOST = {"close": 200_000, "near": 80_000, "light": 8_000, "far": 400}
CRANES = {"cranes": [["work_crane", {"rest": "work"}]]}
#: {type: (kind, its lengths, the heaviest choices, other set-ups, nobody aboard)}
TYPES = {
    "ctv_axe_bows_2": ("ctv", (24, 32, 34), dict(house_rafts="four", house_seats="24", house_mast="tall", hull_fender="nose", hull_people="lift", load="work_container", stands=["crate_row"], **CRANES),
                       (dict(hull_fender="blocks"), dict(hull_fender="tubes"), dict(house_mast="short"), dict(house_rafts="two"), dict(house_seats="0"), dict(house_seats="12"), dict(cranes=[], stands=[])), dict(hull_people="none", house_helm="no")),
    "crew_small_waterplane": ("ctv", (22, 28), dict(house_rafts="four", house_seats="24", house_mast="tall", hull_fender="rounds", hull_people="lift", load="work_container", stands=["crate_row"], **CRANES),
                              (dict(hull_fender="blocks"), dict(house_mast="short"), dict(house_rafts="four"), dict(house_seats="0"), dict(cranes=[])), dict(hull_people="none", house_helm="no")),
    "landing_craft_2": ("small", (14, 16, 30, 37), dict(length=37, hull_ramp="up", load="deck_vans", load_count=2, hull_people="crew", **CRANES),
                        (dict(hull_ramp="down"), dict(hull_sides="closed"), dict(house_mast="short"), dict(load="none"), dict(load="work_container"), dict(load="gear"), dict(cranes=[])), dict(hull_people="none", house_helm="no")),
}


def spec(name, **more):
    return C.change(C.new(TYPES[name][0], design=name), **more)


def points(m):
    return np.concatenate([p.V for p in m.parts if len(p.V)])


@pytest.fixture(scope="module", params=list(TYPES))
def made(request):
    """(her name, {level: model}, {level: model with the heaviest choices})"""
    n = request.param
    return n, {lv: bake.model(spec(n), lv) for lv in MOST}, {lv: bake.model(spec(n, **TYPES[n][2]), lv) for lv in MOST}


def test_every_level_stays_within_its_limit(made):
    for got in made[1:]:
        for level, m in got.items():
            assert 60 < bake.triangles(m) <= MOST[level], (made[0], level)
            for p in m.parts:
                assert np.isfinite(p.V).all() and np.isfinite(p.N).all() and p.N.shape == p.V.shape, p.name
                assert len(p.T) and p.T.min() >= 0 and p.T.max() < len(p.V), p.name


def test_she_is_the_same_size_at_every_level(made):
    n, m, _ = made
    lo, hi = points(m["close"]).min(0), points(m["close"]).max(0)
    for level, off in (("near", .02), ("light", .25), ("far", .60)):
        P = points(m[level])
        assert np.abs(P.min(0) - lo).max() < off, (n, level)
        assert np.abs((P.max(0) - hi)[:2]).max() < off, (n, level)


def test_what_moves_moves_at_every_level_it_is_drawn(made):
    n, m, _ = made
    for level in ("close", "near"):
        nodes = {p.node for p in m[level].parts}
        assert set(m[level].moves) <= nodes, (n, level)
        assert nodes - {"body"} <= set(m[level].moves), (n, level)


def test_nothing_goes_in_silence(made):
    """The usual set-up and the heaviest one: every crane, load and thing asked for is there."""
    n = made[0]
    lay = C.design(n).frame.layout(spec(n, **TYPES[n][2]))
    assert not lay.clashes, [c.text for c in lay.clashes]
    assert lay.home is not None and any(p.module.role == "crane" or p.module.id == "work_crane" for p in lay.pieces())


@pytest.mark.parametrize("name", list(TYPES))
def test_she_floats_at_every_length(name):
    for L in (None, *TYPES[name][1]):
        sp = spec(name) if L is None else spec(name, length=L)
        lay = C.design(name).frame.layout(sp)
        assert lay.home is not None and not lay.clashes, (name, L, [c.text for c in lay.clashes])
        m = bake.model(sp, "near")
        V, T = m.hull
        M = m3.Manifold(m3.Mesh(np.asarray(V, "f4"), np.asarray(T, "u4")))
        assert M.status() == m3.Error.NoError and M.volume() > 0, (name, L)
        got, said = Hull(V, T).at(0.0).weight, C.design(name).floats(sp).weight
        assert abs(got / said - 1) < .10, (name, L, got, said)


@pytest.mark.parametrize("name", list(TYPES))
def test_every_choice_is_drawn(name):
    usual = points(bake.model(spec(name), "near"))
    for own in TYPES[name][3]:
        m = bake.model(spec(name, **own), "near")
        assert bake.triangles(m) <= MOST["near"], (name, own)
        P = points(m)
        assert P.shape != usual.shape or not np.allclose(P, usual), (name, own)


@pytest.mark.parametrize("name", list(TYPES))
def test_nobody_aboard_when_asked(name):
    assert any("PERSON" in p.name for p in bake.model(spec(name), "near").parts)
    assert not [p.name for p in bake.model(spec(name, **TYPES[name][4]), "near").parts if "PERSON" in p.name]


# --------------------------------------------------------------------------------------------- what makes each of them what it is
def test_the_axe_bows_go_deepest_at_the_bow():
    m = bake.model(spec("ctv_axe_bows_2"), "near")
    V = np.asarray(m.hull[0])
    x0, x1 = V[:, 0].min(), V[:, 0].max()
    fore, aft = V[V[:, 0] > x1 - .18 * (x1 - x0)], V[V[:, 0] < x0 + .18 * (x1 - x0)]
    assert fore[:, 2].min() < aft[:, 2].min() - .5


def test_the_torpedoes_lie_wholly_under_water_and_the_struts_are_thin():
    from fresing_render.core.boats.ship_parts import boat_small_waterplane as W
    for L in (22, 25, 28):
        sp = spec("crew_small_waterplane", length=L)
        f = W.form(C.design("crew_small_waterplane").frame.layout(sp).hull_put.v)
        assert f.up(W.AXIS + W.THICK) < -.6
        cut = f.solid((60, 60)).slice(0.0).to_polygons()
        assert len(cut) == 2
        for q in cut:
            assert .5 < np.ptp(q[:, 1]) < 1.0 and np.ptp(q[:, 0]) > .7 * L                               # (2 x 0.4 m of steel in the water's surface)


@pytest.mark.parametrize("length", (14, 21.8, 37))
def test_the_ramp_comes_down_from_up(length):
    """The ramp drawn raised and turned by its own travel lies where the ramp drawn on the beach lies: her tip under the water."""
    up, down = (bake.model(spec("landing_craft_2", length=length, hull_ramp=r), "near") for r in ("up", "down"))

    def turned(P, mv, deg):
        a, at = np.radians(deg), np.array(mv.at)
        c, s = np.cos(a), np.sin(a)
        assert tuple(mv.axis) == (0, 1, 0)
        return (np.asarray(P) - at) @ np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]).T + at

    tip = {}
    for k, m in (("up", up), ("down", down)):
        P = {n: np.concatenate([p.V for p in m.parts if p.node == n]) for n in ("beach_ramp", "ramp_flap") if any(p.node == n for p in m.parts)}
        mv = m.moves["beach_ramp"]
        assert mv.lo < mv.hi and (mv.lo, mv.hi)[k == "down"] == 0.0
        if k == "up":
            if "ramp_flap" in P:
                f = m.moves["ramp_flap"]
                far = max((f.lo, f.hi), key=abs)
                P["ramp_flap"] = turned(P["ramp_flap"], f, far)
            P = {n: turned(q, mv, mv.hi) for n, q in P.items()}
        Q = np.concatenate(list(P.values()))
        tip[k] = (Q.min(0), Q.max(0))
    assert np.abs(tip["up"][0] - tip["down"][0]).max() < .02 and np.abs(tip["up"][1] - tip["down"][1]).max() < .02
    assert tip["down"][0][2] < -.3
    assert points(up).max(0)[0] < points(down).max(0)[0] - .8


def test_vans_stand_on_her_deck():
    m = bake.model(spec("landing_craft_2", length=30, load="deck_vans", load_count=2), "near")
    P = np.concatenate([p.V for p in m.parts if p.name.startswith("VEHICLE")])
    f = C.design("landing_craft_2").frame.layout(spec("landing_craft_2", length=30)).form
    assert abs(P[:, 2].min() - f.up(.93)) < .05 and np.ptp(P[:, 1]) > 4.5
    assert np.abs(P[:, 1]).max() < f.b.half - .1


@pytest.mark.parametrize("length", (14, 21.8, 37))
def test_the_cylinders_hold_the_ramp_raised_and_down(length):
    """Their rods end in the eyes on the ramp, raised and down, and their own travel takes them from the one to the other."""
    up, down = (bake.model(spec("landing_craft_2", length=length, hull_ramp=r), "near") for r in ("up", "down"))
    end = {}
    for k, m in (("up", up), ("down", down)):
        ram, rod = m.moves["ramp_ram"], m.moves["ramp_rod"]
        assert rod.on == "ramp_ram" and ram.lo <= 0 <= ram.hi and rod.lo <= 0 <= rod.hi
        P = np.concatenate([p.V for p in m.parts if p.node == "ramp_rod"])
        at, ax = np.array(ram.at), np.array(rod.axis)
        end[k] = at + ax * (((P - at) @ ax).max() - .062)
        eyes = np.concatenate([p.V for p in m.parts if p.name.startswith("RAMP EYE")])
        assert np.linalg.norm((eyes - end[k])[:, [0, 2]], axis=1).min() < .16
    ram, rod = up.moves["ramp_ram"], up.moves["ramp_rod"]
    a = np.radians(ram.lo if abs(ram.lo) > ram.hi else ram.hi) * -ram.axis[1]                            # (about +y a point ahead goes up here)
    d = end["up"] - np.array(ram.at) + np.array(rod.axis) * rod.hi
    got = [np.array(ram.at) + [d[0] * np.cos(q) - d[2] * np.sin(q), 0, d[0] * np.sin(q) + d[2] * np.cos(q)] for q in (a, -a)]
    assert min(np.linalg.norm(g - end["down"]) for g in got) < .03


def test_nothing_on_her_side_lies_under_a_slanting_fender():
    from fresing_render.core.boats.ship_parts import boat_landing as W
    for length, beam in ((14, 4.8), (16, 5.2), (21.8, 7.9), (30, 8.4), (37, 8.8)):
        b = W.Boat(length, beam)
        x = W.slants(b)
        for f, half, z0, z1 in ((6.0, .22, -.04, .81), (13.6, .22, -.04, .81), (10.2, .21, .15, .45), (2.0, .10, -.5, .75), (16.6, .10, -.5, .75)):
            q = b.X(W.gap(b, f))
            for z in (max(z0, -.09), z1):
                assert np.abs(x - W.LEAN * (.84 - z) / .93 - q).min() > half + .06, (length, f, z)


def test_the_landing_crafts_bow_is_shaded_smooth():
    """Where her side bends round to the bow neighbouring corners look nearly the same way: no pale and dark triangles."""
    m = bake.model(spec("landing_craft_2"), "close")
    worst = 0
    for p in m.parts:
        if p.name != "HULL HULL":
            continue
        c = p.V[p.T].mean(1)
        n = p.N[p.T]
        k = (c[:, 0] > 6.5) & (np.abs(c[:, 1]) > 2.0) & (c[:, 2] > .15) & (c[:, 2] < 1.7) & (np.abs(n[:, :, 2]).max(1) < .6) & (n[:, 0, 1] * c[:, 1] > 0)
        for i in np.flatnonzero(k):
            near = k & (np.linalg.norm((c - c[i]), axis=1) < .35)
            worst = max(worst, float(np.degrees(np.arccos(np.clip((n[near].mean(1) @ n[i].mean(0)).min(), -1, 1)))))
    assert 0 < worst < 24


def test_the_arch_between_the_axe_bows_is_round():
    """Seen from ahead no corner of the opening between the hulls turns more than a few degrees."""
    from fresing_render.core.boats.ship_parts import boat_axe_twin as W
    with W.kit.at_level("close"):
        M = W.body(W.Boat())
    V = np.asarray(M.to_mesh().vert_properties)[:, :3]
    P = V[(V[:, 0] > V[:, 0].max() - .001) & (V[:, 1] > .01) & (V[:, 1] < 3.55) & (V[:, 2] < 3.0) & (V[:, 2] > .2)]
    P = P[np.argsort(P[:, 2] * 1.0 - P[:, 1])][:, 1:]
    d = np.diff(P[np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > .01]], axis=0)
    a = np.degrees(np.unwrap(np.arctan2(d[:, 1], d[:, 0])))
    assert len(a) > 12 and np.abs(np.diff(a)).max() < 13
