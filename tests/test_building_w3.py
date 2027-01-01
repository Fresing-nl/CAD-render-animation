"""1018w3 – a construction choice must survive the round trip, including Again."""

SECS = 39      # until a run has recorded it (task 1022)
import json

import numpy as np
import pytest

from fresing_render.core import building as B, building_draw as D, building_gen as G
from fresing_render.core.building_pieces import shell, STEP, WHAT


def test_front_is_a_choice_not_a_change_on_read():
    b = G.make("row", 49, "it_old_town")
    data = json.dumps(B.to_data(b))
    old = D.draw(b, "close")
    fresh = shell.new_front(b)
    new = D.draw(fresh, "close")
    assert json.dumps(B.to_data(b)) == data
    assert not np.array_equal(old.mesh.V, new.mesh.V)
    for house, ref in ((b, old), (fresh, new)):
        loaded = B.from_data(json.loads(json.dumps(B.to_data(house))))
        np.testing.assert_array_equal(D.draw(loaded, "close").whole().V, ref.whole().V)
    assert G.again(fresh).plot["construction"] == 1


def vertices(pack, word):
    return pack.V[np.repeat(pack.tag % STEP == WHAT[word], pack.N)]


@pytest.mark.parametrize("kind", ["slab", "grate", "wrap"])
def test_wearing_course_is_seated_and_drains(kind):
    from fresing_render.core.building_pieces import Op, doors
    op = Op("door", 1., 2.2, D.CLOSE, {"_step": kind}, room=(.6, .6), floor=.16)
    doors.door(op)
    v = vertices(op.shared.pack(), "step")
    front = v[np.isclose(v[:, 1], v[:, 1].min())]
    assert front[:, 2].max() == pytest.approx(-.014 if kind == "wrap" else -.012)
    if kind == "wrap":
        assert np.ptp(front[:, 0]) == pytest.approx(1.88)
    else:
        assert front[0, 1] == pytest.approx(-.9)
        assert np.any(np.isclose(v[:, 2], -.017))
        if kind == "grate":
            # Two open 60 mm weeps, each with a bridge over the water.
            x = front[np.isclose(front[:, 2], -.026), 0]
            np.testing.assert_allclose(np.unique(x), [.255, .315, .685, .745])


@pytest.mark.parametrize("style", ["paired", "kick", "neck", "flats"])
def test_guard_sections_keep_their_posts_and_deck(style):
    from fresing_render.core.building_pieces import Op, balconies
    op = Op("balcony", 1.5, 2.25, D.CLOSE, {"_guard": style, "_support": "corbels"})
    balconies.slab(op)
    p = op.shared.pack()
    rail, deck = vertices(p, "rail"), vertices(p, "balcony")
    assert rail[:, 2].max() >= 1.01
    assert rail[:, 1].min() > deck[:, 1].min()
    assert np.isclose(deck[:, 2], -.16).any()  # underside drip
    assert deck[:, 2].min() < -.5
    # The rail turns on the slab and the two 300 mm cuts go right through.
    for v in (deck, rail):
        assert np.all(v[:, 0] + v[:, 1] >= deck[:, 0].min() + deck[:, 1].min() + .30 - 1e-6)
    assert p.triangles() < 18000


@pytest.mark.parametrize(("number", "form"), [(27, "bridge"), (67, "drained")])
def test_one_supported_run_for_two_empty_adjacent_bays(number, form):
    b = G.make("row", number, "nl_thirties")
    for bay in (0, 1):
        b = G.change(b, f"main/0/1/{bay}", "B")
    d = D.draw(shell.new_front(b), D.CLOSE)
    spans = [put for put in d.puts if put.key[0] == "gallery"]
    assert len(spans) == 1 and spans[0].key[4] == form and not d.said
    p = spans[0].pack
    assert p.triangles() < 18000
    deck = vertices(p, "balcony")
    if form == "bridge":
        assert len(np.unique(deck[deck[:, 2] < -.46, 0])) == 6
    else:
        assert np.isclose(deck[:, 1], -1.28).any()
    occupied = G.change(b, "things/main/0/1/0", "chairs")
    assert not any(q.key[0] == "gallery" for q in D.draw(shell.new_front(occupied), D.CLOSE).puts)


def test_lone_guard_and_explicit_replacement():
    b = shell.new_front(G.make("row", 27, "nl_thirties"))
    for level in (D.FULL, D.CLOSE):
        p = next(q.pack for q in D.draw(b, level).puts if q.key[0] == "balcony")
        assert vertices(p, "balcony")[:, 1].min() == pytest.approx(-.14)
    b = G.change(b, "openings/B/balcony", {"form": "slab", "d": .9, "rail": "glass"})
    p = next(q.pack for q in D.draw(b, D.CLOSE).puts if q.key[0] == "balcony")
    assert vertices(p, "balcony")[:, 1].min() < -.9


@pytest.mark.parametrize("number", [9, 53, 74, 51, 10, 14, 2])
def test_boundary_stays_on_the_plot_at_each_distance(number):
    b = shell.new_front(G.make("row", number, "nl_thirties"))
    for level in (D.LIGHT, D.FULL, D.CLOSE):
        d = D.draw(b, level)
        assert d.level == level and not d.said
        v = vertices(d.mesh, "fence")
        assert v[:, 1].min() >= -b.plot["front"] - .001
        assert v[:, 2].max() > .85
        if level != D.CLOSE:
            assert d.triangles() <= D.MOST[level]


def test_gate_latch_slides_back_while_the_hinge_stays_put():
    from fresing_render.core.building_pieces.fences import _hinges
    from fresing_render.core.building_pieces.mesh import Mesh
    ends = []
    for angle in (0., np.deg2rad(12), np.deg2rad(38)):
        m = Mesh()
        _hinges(m, 0, 0, angle, 1, 0, True, retract=True)
        p = m.pack()
        v = vertices(p, "gate")
        along = v[:, 0] * np.cos(angle) + v[:, 1] * np.sin(angle)
        ends.append(along.max())
        assert vertices(p, "hinge")[:, 0].min() == pytest.approx(-.087)
    np.testing.assert_allclose(ends, [1.037, .987, .987])


def test_apron_turns_at_the_bay_and_ends_under_the_sill():
    b = shell.new_front(G.make("row", 3, "nl_thirties"))
    d = D.draw(b, D.CLOSE)
    ledge = [tag for tag in np.unique(d.mesh.tag) if d.place(int(tag)) == ("main/0/0/1", "ledge")]
    v = d.mesh.V[np.repeat(d.mesh.tag == ledge[0], d.mesh.N)]
    assert np.isclose(v[:, 1], -.758).any()
    assert np.isclose(v[:, 1], 0).any()
    assert np.isclose(v[:, 2], .98 - .080).any()


@pytest.mark.parametrize("word", ["skew", "soldiers", "pads", "toe", "relief"])
def test_heads_keep_an_unbroken_bearing_inside_the_free_space(word):
    from fresing_render.core.building_pieces import Op, around
    op = Op("window", 1.5, 1.6, D.CLOSE, {"_head": word}, room=(.3, .3), up=.55)
    around.soldier(op)
    v = vertices(op.body.pack(), "lintel")
    assert -.3 <= v[:, 0].min() < 0 and op.w < v[:, 0].max() <= op.w + .3
    assert v[:, 2].min() >= op.h and v[:, 2].max() <= op.h + .55
    assert v[:, 1].min() < -.01


def test_new_beds_align_across_different_window_heights():
    from fresing_render.core.building_pieces.stone import _beds
    for style in ("alternating", "levelling"):
        complete = list(_beds(style, True, 0., 3.))
        assert set(_beds(style, True, .55, 2.5)).intersection(complete)
        assert len({height for _, _, _, height in complete}) == 2
        for (_, _, top, _), (_, base, _, _) in zip(complete, complete[1:]):
            assert top == pytest.approx(base)


def test_channel_is_omitted_above_the_bay_roof():
    for number, present in [(28, False), (142, True)]:
        b = shell.new_front(G.make("row", number, "nl_thirties"))
        d = D.draw(b, D.CLOSE)
        p = next(q.pack for q in d.puts if q.key[0] == "balcony")
        assert bool(vertices(p, "balcony")[:, 2].min() < -.32) == present


def test_repeated_fittings_leave_room_for_the_rest_of_a_block():
    # The most expensive wall group in the mixed 200-house walk.
    b = shell.new_front(G.make("flats", 1046, "nl_thirties"))
    d = D.draw(b, D.CLOSE)
    assert d.level == D.CLOSE and not d.said
    assert d.mesh.triangles() <= D.MOST[D.CLOSE]
    assert max(q.pack.triangles() for q in d.puts) <= D.SHARED_MOST
    names = "wall gable plinth reveal step ledge lintel surround balcony rail band corner vent fence gate hinge path"

    def cost(p):
        return (p.N[np.isin(p.tag % STEP, [WHAT[k] for k in names.split()])] - 2).sum()

    assert cost(d.mesh) <= 160_000
    assert max(cost(q.pack) for q in d.puts) <= 18_000
