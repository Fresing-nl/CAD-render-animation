"""How crossings and roundabouts look per country (task 0629d, ``core/road_look.py``). No Blender."""

import numpy as np
import pytest

from fresing_render.core import road_junctions as J
from fresing_render.core import road_look as L
from fresing_render.core import roads as R
from fresing_render.core import terrain as T

IDS = tuple(L.COUNTRIES)


def made(cid, kind="crossing", a="street", b="street"):
    t = T.Terrain.new(192, 192)
    R.add(t, R.new(a, ((-78, -3), (-25, 2), (0, 0), (30, -3), (78, 2)), id="a"), cross=True)
    R.add(t, R.new(b, ((2, -78), (-1, -30), (0, 0), (4, 35), (-2, 78)), id="b"), cross=True)
    if kind == "roundabout":
        J.move(t, J.junctions(t)[0].id, kind="roundabout")
    short = J.dress(t, cid)
    return t, J.junctions(t)[0], short


def step(t, j):
    worst = 0.0
    for a in j.geo().arms:
        o = np.linspace(-a.half - 3.0, a.half + 3.0, 300)
        z = [t.height_fine(*a.place(np.full(o.shape, a.m + e), o).T) for e in (-1e-6, 1e-6)]
        worst = max(worst, float(np.abs(z[0] - z[1]).max()))
    return worst


def area(ps):
    return sum(L._area(p) for p in ps)


@pytest.mark.parametrize("kind", J.KINDS)
@pytest.mark.parametrize("cid", IDS)
def test_every_country_draws_both_without_a_step(cid, kind):
    t, j, short = made(cid, kind)
    assert short == [] and j.country == cid
    assert step(t, j) < 1e-3
    m = J.mesh(t, j)
    n = len(m["co"])
    assert np.isfinite(m["co"]).all() and len(m["colour"]) == len(m["uv"]) == len(m["mark"]) == n
    assert m["faces"].max() < n and m["tris"].max() < n and len(m["tris"]) == len(m["tri_mat"])
    assert (m["tri_mat"] == J.MAT_WHITE).any() and (m["tri_mat"] == L.MAT_PAINT).any()


def test_the_dutch_one_has_red_paths_right_round_and_green_islands():
    for kind in J.KINDS:
        _t, j, _s = made("NL", kind)
        g = j.geo()
        assert g.paths
        red = [ps for ps, mat, _l in g.look.flats if mat == L.MAT_CYCLE]
        assert len(red) == 1 and area(red[0]) > 100.0
        green = [d for d in g.look.decks if d[2] == L.MAT_GRASS]
        assert len(green) >= 4
        # every mark and every island inside the junction's kerbs, and no island on a cycle path or a zebra
        for P, _h, _top in g.look.decks:
            d, _e, _l = g.field(P[:, 0], P[:, 1])
            assert (d < 0.0).all()
            for ps, _mat, _lift in g.look.flats:
                q = P.mean(axis=0)[None]
                assert sum(int(L.inside(p, q[:, 0], q[:, 1])[0]) for p in ps) % 2 == 0
        for ps, _mat, _lift in g.look.flats:
            P = np.vstack(ps)
            d, _e, _l = g.field(P[:, 0], P[:, 1])
            assert (d <= 1e-6).all()


def test_the_cycle_path_lies_a_car_away_from_the_ring():
    _t, j, _s = made("NL", "roundabout")
    g = j.geo()
    assert (g.Rc, g.Ro) == (j.radius, j.radius + L.CYCLE_GAP + L.CYCLE_W)


def test_cycle_paths_need_kerbs_on_every_road():
    _t, j, _s = made("NL", "roundabout", b="road")
    assert not j.cycle and not j.geo().paths
    _t, j, _s = made("NL", b="road")
    assert not j.geo().paths


def test_the_side_driven_on():
    """Give-way marks lie on the way in: left of the arm looking out where traffic keeps right, the other side in the UK."""
    for cid, way in (("DE", 1.0), ("GB", -1.0)):
        t, j, _s = made(cid, "roundabout")
        g = j.geo()
        assert all(r.drive == L.COUNTRIES[cid].drive for r in R.roads(t))
        white = [p for ps, mat, _l in g.look.flats if mat == J.MAT_WHITE for p in ps]
        near = [(p.mean(axis=0) - g.C, float(np.hypot(*np.ptp(p, axis=0)))) for p in white]
        near = [(q, wide > 0.9) for q, wide in near if np.hypot(*q) < g.Rc + 1.0]
        assert len([q for q, out in near if not out]) >= 12
        assert any(out for _q, out in near) == L.COUNTRIES[cid].ring_line     # the ring's own line, 1 m dashes …
        for q, out in near:
            a = min(g.arms, key=lambda a: abs((np.arctan2(q[1], q[0]) - a.ang + np.pi) % (2 * np.pi) - np.pi))
            off = (np.arctan2(q[1], q[0]) - a.ang + np.pi) % (2 * np.pi) - np.pi
            assert off * way * (-1.0 if out else 1.0) > 0            # … across the way out


def test_raised_islands_are_part_of_the_ground():
    t, j, _s = made("NL", "roundabout")
    g = j.geo()
    P, h, _top = max(g.look.decks, key=lambda d: L._area(d[0]))
    q = P.mean(axis=0)[None]
    assert L.inside(P, q[:, 0], q[:, 1])[0]
    assert t.height_fine(q[:, 0], q[:, 1])[0] == pytest.approx(float(g.plane(q[0, 0], q[0, 1])) + h, abs=1e-6)


def test_plain_again_is_what_it_was():
    for kind in J.KINDS:
        t, j, _s = made("", kind)
        was = (R.roads(t)[0].to_data(), j.to_data(), J.mesh(t, j)["co"])
        for cid in ("NL", "GB", ""):
            J.dress(t, cid)
        j = J.junctions(t)[0]
        assert (R.roads(t)[0].to_data(), j.to_data()) == was[:2]
        assert np.array_equal(J.mesh(t, j)["co"], was[2])


def test_no_room_for_cycle_paths_gives_what_fits():
    t = T.Terrain.new(192, 192)
    R.add(t, R.new("street", ((-78, 0), (0, 0), (24, 0)), id="a"), cross=True)
    R.add(t, R.new("street", ((0, -78), (0, 0), (0, 78)), id="b"), cross=True)
    j = J.junctions(t)[0]
    J.move(t, j.id, kind="roundabout")
    short = J.dress(t, "NL")
    j = J.junctions(t)[0]
    assert short == [j.id] and j.country == "NL" and not j.cycle
    with pytest.raises(T.TerrainError):              # asked for by hand: refused in words, nothing changed
        J.move(t, j.id, cycle=True)
    assert not j.cycle and step(t, j) < 1e-3


def test_a_yard_gets_no_signs_and_no_marks():
    _t, j, _s = made("NL", a="yard", b="yard")
    g = j.geo()
    assert not j.signs and g.look.things.arrays() is None and not g.look.flats


def test_a_roads_kerbs_taken_off_and_put_back():
    t, j, _s = made("NL", "roundabout")
    a = R.roads(t)[0]
    assert a.cycle and a.markings == "none"
    R.move(t, "a", kerb_h=0.0, walk=0.0)
    J.redress(t, "a")
    a = R.roads(t)[0]
    assert not a.cycle and a.markings == "centre" and not J.junctions(t)[0].geo().paths
    R.move(t, "a", kerb_h=0.12, walk=1.8)
    J.redress(t, "a")
    assert R.roads(t)[0].cycle and J.junctions(t)[0].geo().paths


def test_nonsense_is_refused_in_words():
    t, j, _s = made("NL")
    for bad in ({"country": "XX"}, {"cycle": 1}, {"planting": "palms"}, {"apron": 9.0}, {"apron": float("nan")}):
        with pytest.raises(T.TerrainError):
            J.move(t, j.id, **bad)
    with pytest.raises(T.TerrainError):
        J.dress(t, "XX")
    assert j.country == "NL"


def test_signs_face_who_comes_in():
    """Every sign's coloured face looks away from the junction's middle (its triangles' normals)."""
    _t, j, _s = made("US")
    V, F, C, _foot = j.geo().look.things.arrays()
    red = (C[F[:, 0]] == np.asarray(L.RED)).all(axis=1)
    assert red.any()
    n = np.cross(V[F[red, 1]] - V[F[red, 0]], V[F[red, 2]] - V[F[red, 0]])
    out = V[F[red, 0]][:, :2] - np.asarray(j.at)
    assert ((n[:, :2] * out).sum(axis=1) > 0).all()


def test_the_same_every_time():
    a, b = (J.mesh(*made("NL", "roundabout")[:2])["co"] for _ in range(2))
    assert np.array_equal(a, b)


@pytest.mark.parametrize("kind", J.KINDS)
def test_a_junction_dragged_where_a_road_is_short_takes_tighter_corners(kind):
    """Dragged 20 m along: its road's end is near, so the corners get tighter – and wide again on the way back; a radius
    typed by hand stays, and the move is then refused with its paths still there."""
    t = T.Terrain.new(192, 192)
    R.add(t, R.new("street", ((-31.5 if kind == "roundabout" else -25.5, 0), (0, 0), (78, 2)), id="a"), cross=True)
    R.add(t, R.new("street", ((0, -78), (0, 0), (0, 78)), id="b"), cross=True)
    if kind == "roundabout":
        J.move(t, J.junctions(t)[0].id, kind="roundabout")
    assert J.dress(t, "NL") == []
    j, = J.junctions(t)
    was = j.corner
    J.move(t, j.id, at=(-3.0, 0.5))
    j, = J.junctions(t)
    assert j.cycle and j.corner in (0.0, L.TIGHT) and j.geo().paths and step(t, j) < 1e-3 and len(j.geo().look.decks)
    J.move(t, j.id, at=(3.0, 0.0))
    j, = J.junctions(t)
    assert j.corner == was and j.cycle
    J.move(t, j.id, corner=9.0)
    with pytest.raises(T.TerrainError, match="too short"):
        J.move(t, j.id, at=(-14.0, 0.5))
    j, = J.junctions(t)
    assert j.corner == 9.0 and j.at == (3.0, 0.0)


def test_a_new_street_near_a_dutch_crossing_makes_it_smaller_instead_of_being_refused():
    t = T.Terrain.new(224, 224)
    R.add(t, R.new("street", ((-90, 0), (-20, 0), (90, 0)), id="a"))
    R.add(t, R.new("street", ((-20, -80), (-20, 0), (-20, 80)), id="b"), cross=True)
    J.dress(t, "NL")
    new = R.new("street", ((16, -80), (16, 0), (16, 80)), id="c")
    was = J.junctions(t)[0].geo().arms[0].m
    with pytest.raises(T.TerrainError, match="too close together"):
        R.add(t, new, cross=True)
    out, short = J.make_room(t, lambda: R.add(t, R.new("street", new.points, id="c"), cross=True))
    assert len(J.junctions(t)) == 2 and all(j.country == "NL" or j.id != short for j in J.junctions(t))
    one = next(j for j in J.junctions(t) if j.at[0] < 0)
    assert one.geo().arms[0].m < was and short == [one.id] and step(t, one) < 1e-3
    J.dress(t, "NL", {j.id for j in J.junctions(t)})
    assert {j.country for j in J.junctions(t)} == {"NL"}
    def now():
        return {st.id: {k: v for k, v in vars(st).items() if not k.startswith("_")} for st in R.roads(t) + J.junctions(t)}

    state = now()                                                              # nothing helps: as it was
    with pytest.raises(T.TerrainError):
        J.make_room(t, lambda: R.add(t, R.new("street", ((22, -80), (22, 0), (22, 80)), id="d"), cross=True))
    assert now() == state


def test_a_narrow_road_with_a_wide_pavement_has_no_step_at_a_small_roundabout():
    """The ring's 3.8 m pavement reached 14 cm past the junction's end, onto the road's lane."""
    t = T.Terrain.new(192, 192)
    J.add(t, "roundabout", (0, 0), radius=10.5)
    R.add(t, R.new("farm", ((-60, -5), (0, 0), (60, 3)), id="a", width=3.0, kerb_h=0.15, walk=3.8))
    j = J.junctions(t)[0]
    assert step(t, j) < 1e-3


def test_the_ground_itself_shows_inside_the_green_islands():
    """The owner, 22 Dec 2026, second round: grass and plants grow on the islands beside a Dutch roundabout – the ground's
    own faces show there, painted as grass, with room for plants; never on the asphalt or the cycle path."""
    t, j, _s = made("NL", "roundabout")
    g = j.geo()
    assert len(g.look.open) >= 4
    for loop in g.look.open:
        c = np.array([[*loop.mean(axis=0)]])
        x, y = c[:, 0], c[:, 1]
        if not L.inside(loop, x, y)[0]:
            continue
        assert not g.cover(x, y, 0.05)[0] and j.keep(x, y)[0] == 1.0
        assert g.weights(x, y)[2][0] == 1.0 and g.weights(x, y)[0][0] == 0.0
        assert any(top == L.MAT_GRASS and L.inside(P, *loop.T).all() for P, _h, top in g.look.decks)
        d = L.nudge(loop, 0.5)                       # half a metre further out its ribbon covers the ground again
        assert g.cover(d[:, 0], d[:, 1], 0.0).all()
    k = np.linspace(0.0, 2 * np.pi, 90)
    for r in (g.Rc - 2.0, g.Ro - 0.5 * L.CYCLE_W):
        x, y = g.C[0] + r * np.cos(k), g.C[1] + r * np.sin(k)
        assert g.cover(x, y, 0.05).all() and (j.keep(x, y) == 0.0).all()


def test_no_country_no_open_ground():
    t, j, _s = made("GB", "roundabout")
    assert j.geo().look.open == []


def test_the_ground_is_asked_once_per_thing():
    """A shrub's leaves all stand on its one spot: the ground's height is worked out per thing, not per leaf (a drag of a
    roundabout took a third longer)."""
    th = L.Things()
    tri = [(0, 1, 2)]
    for k in range(3):
        V = np.array([(k, 0.0, 0.0), (k + 1.0, 0.0, 0.0), (k, 1.0, 0.0)])
        th.add(V, tri, (0.1, 0.2, 0.3), (10.0 * k, 5.0))
    asked = []

    def ground(x, y):
        asked.append(len(x))
        return x + y
    z = th.on(ground)
    assert asked == [3] and z.tolist() == [5.0] * 3 + [15.0] * 3 + [25.0] * 3
    assert th.arrays()[3].tolist() == [[10.0 * k, 5.0] for k in range(3) for _ in range(3)]
