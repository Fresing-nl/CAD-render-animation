"""1037g · Check the street choices against the actual meshes."""

SECS = 25      # until a run has recorded it (task 1022)
import numpy as np
import pytest

from fresing_render.core import barrier_kinds as BK, extra_pieces as X, terrain


def test_january_has_no_leaf_or_solid_shell_on_bare_hedges():
    t = terrain.Terrain.new(20, 20, 1)
    for kind in ("hawthorn", "flowering", "hedge"):
        st = X.Barrier(points=((0, 0), (5, 0)), style=kind, season="winter")
        shape = X.shape(t, st)
        assert "bw_twig" in shape.looks
        assert not any(k.startswith(("bw_fill", "bw_leaf")) for k in shape.looks)


def test_six_house_numbers_replay_across_months():
    from fresing_render.core import fence_rules as rules
    for country in "NL BE DE UK FR ES IT DK NO PL US JP".split():
        for district in rules.DISTRICTS:
            for side in rules.SIDES:
                result = [rules.choose(country, district, side, 1936, n, "Oak") for n in range(6)]
                assert all(r["style"] in BK.kinds() and .4 <= r["height"] <= 2.4 for r in result)
                assert result[1] == rules.choose(country, district, side, 1936, 1, "Oak")
                if district in ("port", "railway"):
                    assert {r["style"] for r in result} <= {"pales", "weld_mesh", "chain_link"}
    samples = [rules.choose("NL", "1930s rows", "street", 1934, n, "Oak") for n in range(100)]
    assert max(r["height"] for r in samples) <= 1
    assert 5 < sum(r["age"] > .7 for r in samples) < 30
    assert 2 < len({r["style"] for r in samples}) < 12
    assert sum(r["style"] == samples[1]["style"] for r in samples) >= 50
    for change in (("JP", "1930s rows", "street", 1934), ("NL", "farm", "street", 1934),
                   ("NL", "1930s rows", "water", 1934), ("NL", "1930s rows", "street", 2018)):
        assert any(rules.choose(*change, n, "Oak")["style"] != r["style"] for n, r in enumerate(samples))


@pytest.mark.parametrize("kind", ["beech", "hornbeam", "mixed", "laurel", "conifer", "box", "hawthorn", "hedge"])
def test_cut_stems_and_internal_wire_follow_the_month(kind):
    t = terrain.Terrain.new(20, 20, 1)
    st = X.Barrier(points=((-3, 0), (3, 0)), style=kind, season="scene", height=3.5,
                   details={"cut": "broken", "wire": True}, number=18)
    winter = X.shape(t, st, month=1)
    assert {"bw_oak", "bw_zinc", "bw_twig"} <= set(winter.looks)
    assert ("bw_leaf_brown" in winter.looks) == (kind in ("beech", "hornbeam", "mixed"))
    assert st.season == "scene"
    summer = X.shape(t, st, month=7)
    assert "bw_leaf_brown" not in summer.looks
    assert np.array_equal(winter.co, X.shape(t, st, month=12).co)
    st.height = .4
    st.details = {"cut": "trimmed"}
    short = X.shape(t, st)
    st.details["cut"] = "grown"
    long = X.shape(t, st)
    assert np.isfinite(long.co).all() and short.co[:, 2].max() < long.co[:, 2].max()


@pytest.mark.parametrize("kind", ["wood", "boards_lying"])
@pytest.mark.parametrize("layout", ["single", "both", "overlap"])
def test_planks_are_cut_to_stock_and_fit_the_gate(kind, layout):
    t = terrain.Terrain.new(20, 20, 1)
    for width, thick, gap, high in ((.07, .012, .060, .4), (.2, .028, 0., 2.4)):
        settings = dict(board=width, thickness=thick, gap=gap, post="steel", layout=layout)
        st = X.Barrier(points=((0, 0), (6, 0)), gates=((3., 1., "swing", 0.),), style=kind, age=0.,
                       details=settings, height=high)
        saved = terrain.stamp_from_data(st.to_data())
        assert saved.details == settings
        shape = X.shape(t, saved, BK.CLOSE)
        assert {"bw_grey", "bw_zinc", "bw_larch"} <= set(shape.looks)
        assert np.isfinite(shape.co).all()
        # First full board and gate board. Points behind the front face belong to the rails.
        x, y, z = shape.co.T
        across = z if kind == "boards_lying" else x
        for start, depth in ((0., .03), (2.52, .025)):
            low = .04 if start == 0 else .07
            a = low if kind == "boards_lying" else start
            on = (x >= start - .001) & (x < start + .9) & np.isclose(y, -depth - thick)
            assert np.isclose(across[on], a + width, atol=.0002).any()
            if layout == "single" and gap:
                assert np.isclose(across[on], a + width + gap, atol=.0002).any()
        if layout == "both":
            assert (y > .03 + thick - .0001).any()


@pytest.mark.parametrize("key,bad", [("gap", -.001), ("thickness", .03), ("board", .21), ("post", "paper"),
                                      ("layout", "other"), ("cut", "lost"), ("gap", float("nan"))])
def test_bad_panel_inputs_refused(key, bad):
    with pytest.raises(terrain.TerrainError):
        terrain.stamp_from_data(X.Barrier(points=((0, 0), (5, 0)), details={key: bad}).to_data())


def test_real_map_lines_leave_room_on_both_faces():
    from fresing_render.core import place_extras as fit

    class Map:
        def on(self, key, x, y):
            if key == "wet":
                return (x < 4.) & (y > .4)
            if key == "house":
                return (x > 14.) & (y < -.4)
            return np.zeros_like(x, bool)

        def at(self, key, x, y):
            return abs(x - 9.) - 1. if key == "street" else np.full_like(x, 100.)

    parts = list(fit._open_at(Map(), np.array([(0., 0.), (18., 0.)]), .72, fit.Extras()))
    assert parts
    for part, gates in parts:
        assert part[:, 0].min() >= 4 and part[:, 0].max() <= 14
        assert gates or part[:, 0].max() < 8 or part[:, 0].min() > 10


def test_garden_exclusions_and_gates_are_checked_before_drawing():
    from fresing_render.core import garden_life as life
    ring = [(0, 0), (12, 0), (12, 16), (0, 16)]
    water = [(11.8, 8), (14, 8), (14, 10), (11.8, 10)]
    building = [(2, 15), (4, 15), (4, 17), (2, 17)]
    plan = life.garden(ring, fences=[dict(points=e, style="beech") for e in life._edges(ring)[1:]],
                       house=building, blocked=[water], month=1)
    edge, = plan["fences"]
    assert edge["season"] == "winter"
    assert all(x == 0 for x, y in edge["points"])
    terrain._checked(life.barrier(edge))


def test_map_species_and_construction_take_priority():
    from fresing_render.core.place_extras import style_of
    assert style_of("hedge", {"species": "Prunus spinosa", "genus": "Prunus"}, False)[0] == "blackthorn"
    assert style_of("hedge", {"genus": "Carpinus"}, False)[0] == "hornbeam"
    assert style_of("wall", {"material": "gabion"}, False)[0] == "gabion"
    assert style_of("fence", {"fence_type": "bars"}, False)[0] == "bars"
    assert style_of("fence", {"fence_type": "wrought_iron"}, False)[0] == "iron_low_wall"


def test_low_fences_and_walls_keep_their_height_on_reload():
    from fresing_render.core import area_pieces as A
    points = ((0., 0.), (4., 0.))
    for st in [*(A.Fence(points=points, style=k, height=.4) for k in A.FENCES),
               *(X.Barrier(points=points, style=k, height=.4) for k in ("wood", "bars", "brick", "rendered"))]:
        saved = terrain.stamp_from_data(st.to_data())
        assert saved.height == .4
        st.height = .39
        with pytest.raises(terrain.TerrainError):
            terrain.stamp_from_data(st.to_data())


def test_repeated_local_plots_vary_by_number_but_surveyed_lines_match():
    from fresing_render.core import garden_life as life
    ring = [(0., 0.), (7., 0.), (7., 13.), (0., 13.)]

    def fences(number, origin=None):
        garden = life.garden(ring, country="IT", street="Via Roma", number=number, amount=0, map_origin=origin)
        return [(f["number"], f["style"]) for f in garden["fences"]]

    assert fences(4) == fences(4)
    assert fences(4) != fences(7)
    assert fences(4, (200, 300)) == fences(7, (200, 300))


def test_cut_list_is_shared_by_the_panel_and_swing_gate():
    from fresing_render.core import fence_rules as rules
    assert sum(k.family == "fence" for k in BK.kinds().values()) >= 30
    t = terrain.Terrain.new(20, 20, 1)
    panels, gates = set(), set()
    for top in rules.TOPS:
        st = X.Barrier(points=((-3, 0), (3, 0)), style="wood", height=1.5,
                       gates=((3., 1.2, "swing", 0.),), details={"top": top})
        q = X.shape(t, st, BK.CLOSE).co
        for group, mask in ((panels, q[:, 0] < -1), (gates, abs(q[:, 0]) < .5)):
            group.add(q[mask].tobytes())
    assert len(panels) == len(gates) == 6


def test_flowering_months_and_cut_profiles():
    from fresing_render.core import fence_rules as rules
    t = terrain.Terrain.new(20, 20, 1)
    assert len(rules.PLANTS) >= 15
    for kind, (winter, months, density) in rules.PLANTS.items():
        st = X.Barrier(points=((-2, 0), (2, 0)), style=kind, season="scene")
        looks = X.shape(t, st, month=1).looks
        assert ("bw_leaf_brown" in looks) == (winter == "brown")
        if density:
            assert "bw_bloom" in X.shape(t, st, month=months[0]).looks
            assert "bw_bloom" not in X.shape(t, st, month=8).looks
        assert not st.details
    for cut in ("square", "round", "high", "wild"):
        st = X.Barrier(points=((0, 0), (4, 0)), style="holly", details={"cut": cut})
        assert np.isfinite(X.shape(t, st).co).all()


@pytest.mark.parametrize("kind, filling", [("woven", "bw_green"), ("reed", "bw_reed"), ("bamboo", "bw_bamboo")])
def test_natural_gate_filling(kind, filling):
    # The entire length is the gate, so none of the material can come from its neighbours.
    t = terrain.Terrain.new(12, 12, 1)
    st = X.Barrier(points=((-1, 0), (1, 0)), style=kind, gates=((1., 2., "swing", .4),))
    for level in (BK.NORMAL, BK.CLOSE):
        shape = X.shape(t, st, level)
        assert filling in shape.looks and "bw_iron" in shape.looks
        assert "bw_larch" not in shape.looks and np.isfinite(shape.co).all()
