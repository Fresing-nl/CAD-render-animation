"""1018l – inspect the actual faces and cuts, including both sides of corners."""
import numpy as np
import pytest

from fresing_render.core import building_draw as D
from fresing_render.core import building_gen as G
from fresing_render.core import building_pieces as P


def vertices(pack, name):
    return pack.V[np.repeat(pack.tag % P.STEP == P.WHAT[name], pack.N)]


@pytest.mark.parametrize("kind", ["stone_ashlar", "stone_rubble", "brick"])
def test_jointed_wall_and_return(kind):
    b = G.make("detached", 3, "plain")
    b.looks["wall"] = kind + " cream"
    b.care = "old"
    d = D.draw(b, "close")
    v = vertices(d.mesh, "wall")
    front = v[(v[:, 1] < -.002) & (v[:, 2] > .8)]
    assert len(front) > 100
    assert (front[:, 0] < -.002).any()  # a return, not two skins with daylight between
    assert not ((front[:, 0] > 1.15) & (front[:, 0] < 2) & (front[:, 2] < 2.2)).any()
    assert d.level == D.CLOSE and not d.said
    if kind == "brick":
        assert len(vertices(d.mesh, "vent")) > 50
    else:
        assert len(set(front[:, 1].round(4))) > 3


def test_age_and_joint_at_grade():
    b = G.make("detached", 3, "plain")
    b.looks["wall"] = "render_rough white"
    b.plot["fence"] = "none"
    counts = []
    for care in ("new", "lived in", "old"):
        b.care = care
        pack = D.draw(b, "close").mesh
        # Window pots share the plants tag with the weeds at the foot of the wall.
        counts.append(np.count_nonzero(vertices(pack, "plants")[:, 2] < .2))
        assert len(vertices(pack, "plinth"))
    assert counts[0] == 0 < counts[1] < counts[2]


def test_tread_is_dished_at_the_toe_and_sill_has_a_throat():
    from fresing_render.core.building_pieces import around, doors

    for age in (0, 2):
        op = P.Op("door", 1., 2.2, D.CLOSE, {"_masonry": (age, 3)}, floor=.36)
        doors.door(op)
        v = vertices(op.shared.pack(), "step")
        toe = v[(v[:, 1] < -.32) & (v[:, 1] > -.37)]
        centre = toe[np.abs(toe[:, 0] - .5) < .02, 2]
        assert len(centre)
        assert (toe[:, 2].max() - centre.max() > .004) == bool(age)
    op = P.Op("window", 1., 1., D.CLOSE, {})
    around.l_stone(op)
    v = vertices(op.body.pack(), "ledge")
    assert len(set(v[v[:, 2] < -.05, 1].round(4))) >= 5


@pytest.mark.parametrize("rail", ["bars", "ornate", "glass", "parapet"])
def test_balcony_drain_and_rail(rail):
    from fresing_render.core.building_pieces import balconies
    op = P.Op("balcony", 1.6, 2.2, D.CLOSE, {"balcony": {"rail": rail}, "_masonry": (2, 1)})
    balconies.slab(op)
    pack = op.shared.pack()
    plate = vertices(pack, "balcony")
    assert plate[:, 1].min() < -1.26  # outlet over the front edge
    assert np.any(np.isclose(plate[:, 2], -.162))  # groove bottom in the soffit
    assert len(vertices(pack, "rail")) > 100
    assert pack.triangles() < P.SHARED_MOST
    assert np.isfinite(pack.V).all()


@pytest.mark.parametrize("fence", ["timber", "iron", "low wall", "mesh"])
def test_gate_has_a_pivot_and_closes_only_the_footpath(fence):
    b = G.make("detached", 3, "plain")
    b.plot.update(front=4.25, fence=fence)
    pack = D.draw(b, "close").mesh
    leaf = vertices(pack, "gate")
    assert len(leaf) and np.ptp(leaf[:, 0]) > .70
    assert leaf[:, 2].min() > .035
    assert leaf[:, 1].min() > -4.25
    assert len(vertices(pack, "hinge")) >= 48
    b.plot["fence"] = "none"
    assert not len(vertices(D.draw(b, "close").mesh, "gate"))


def test_balcony_takes_the_existing_washing_brackets():
    b = G.make("row", 2, "it_old_town")
    pack = D.draw(b, "close").whole()
    line = vertices(pack, "washing")
    rail = vertices(pack, "rail")
    assert len(line) and len(rail)
    # Ends of the cantilever arms in life.washing must reach the railing.
    for x in (line[:, 0].min(), line[:, 0].max()):
        near = rail[np.abs(rail[:, 0] - x) < .035]
        assert len(near) and near[:, 1].min() <= line[:, 1].max() + .001


def test_close_preserves_input_and_does_not_wrap_the_party_wall():
    from fresing_render.core import building as B
    b = G.make("detached", 3, "plain")
    b.parts[0].walls[1].role = "party"
    b.looks["wall"] = "stone_ashlar grey"
    original = B.to_data(b)
    d = D.draw(b, "close")
    other = D.draw(B.from_data(original), "close")
    assert B.to_data(b) == original
    assert np.array_equal(d.mesh.V, other.mesh.V)
    assert np.array_equal(d.mesh.look, other.mesh.look)
    assert vertices(d.mesh, "wall")[:, 0].max() <= b.parts[0].outline[1][0] + 1e-6


def test_british_garden_gate_has_both_pairs_of_pins():
    b = G.make("detached", 3, "gb_thirties")
    b.plot.update(front=4.25, fence="garden wall")
    pins = vertices(D.draw(b, "close").mesh, "hinge")
    for height in (.16, .92):
        near = pins[np.abs(pins[:, 2] - height) < .06]
        assert len(near) and np.ptp(near[:, 0]) > .9


def test_rubble_fractures_slope_and_stay_inside_the_cell():
    import random
    from fresing_render.core.building_pieces.stone import _fieldstones

    pieces = list(_fieldstones(.6, 1, .225, .45, .225, .45, 1, 3, random.Random(1)))
    assert len(pieces) == 2
    assert all(.6 <= x <= 1 and .225 < z < .45 for piece in pieces for x, z in piece)
    assert abs(pieces[0][4][1] - pieces[0][5][1]) > .005


def test_mitre_is_one_stone_on_both_walls():
    b = G.make("detached", 3, "plain")
    b.looks["wall"] = "stone_rubble cream"
    mesh = D.draw(b, "close").mesh
    corner = np.all(np.isclose(mesh.V[:, :2], -.019), axis=1)
    heights = mesh.V[corner, 2].round(5)
    looks = np.repeat(mesh.look, mesh.N)[corner]
    assert len(set(heights)) > 8
    for z in set(heights):
        assert len(set(looks[heights == z])) == 1


def test_bad_colour_word_still_draws_the_facing():
    from fresing_render.core.building_pieces.stone import _tones
    assert _tones("stone_rubble #zzzzzz", False) == _tones("stone_rubble cream", False)


def test_soldier_bearing_support_and_mortar_depth():
    from fresing_render.core.building_pieces import around
    op = P.Op("window", 1.2, 1.6, D.CLOSE, {})
    around.soldier(op)
    v = vertices(op.body.pack(), "lintel")
    assert v[:, 0].min() <= -.10 and v[:, 0].max() >= 1.30
    assert np.isclose(v[:, 1], -.006).any()
    assert np.isclose(v[:, 1], -.017).any()
    assert np.isclose(v[:, 2], op.h + .004).any()
