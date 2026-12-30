"""1018k – close roof details, against the same house at full."""
import numpy as np
import pytest

from fresing_render.core import building_draw as D
from fresing_render.core import building_gen as G


def points(d, word):
    w = d.whole()
    return w.V[np.repeat(w.tag % D.STEP == D.WHAT[word], w.N)]


@pytest.mark.parametrize("style", ["nl_thirties", "it_old_town", "gb_thirties", "plain"])
def test_pipe_reaches_ground_and_has_wall_fixings(style):
    b = G.make("detached", 6, style=style)
    d = D.draw(b, "close")
    pipe = points(d, "downpipe")
    assert len(pipe) > len(points(D.draw(b, "full"), "downpipe"))
    assert pipe[:, 2].min() == pytest.approx(0)
    # First wall is on y=0. A fixing goes back to it above the splash zone.
    assert np.any((abs(pipe[:, 1]) < .001) & (pipe[:, 2] > .25) & (pipe[:, 2] < 2))


def test_close_tiles_reach_ridge_and_respond_to_care():
    b = G.make("detached", 6, style="it_old_town")
    b.care = "new"
    full = points(D.draw(b, "full"), "tiles")
    d = D.draw(b, "close")
    tiles = points(d, "tiles")
    assert len(tiles) > 10 * len(full)
    assert tiles[:, 2].max() > points(d, "ridge")[:, 2].max() - .22
    assert np.array_equal(tiles, points(D.draw(b, "close"), "tiles"))
    b.care = "old"
    assert not np.array_equal(tiles, points(D.draw(b, "close"), "tiles"))


def test_hook_spacing_either_side_of_drop():
    from fresing_render.core.building_pieces.roof_parts import supports
    for x in [None, .18, 4.5, 8.82]:
        hooks = list(supports(.035, 8.965, x))
        assert np.diff([0, *hooks, 9]).max() <= .60001
        assert x is None or min(abs(h - x) for h in hooks) >= .09


def test_shared_course_and_lapped_web():
    from fresing_render.core.building_pieces import single
    args = ("tiles_flat", "tiles_flat red", "new", .6, .1, 0, 4)
    _, piece = single("roof/course", *args, level=D.CLOSE)
    assert 0 < piece.shared.triangles() < D.SHARED_MOST
    p = piece.shared.V
    # In the slope frame a tile extends 24 mm beyond one 100 mm course.
    assert p[:, 1].max() / .8 == pytest.approx(.124)
    toe = p[p[:, 1] == 0, 2]
    assert np.ptp(toe) * .8 == pytest.approx(.011)
    assert (p[:, 2] - p[:, 1] * .75).min() == pytest.approx(0, abs=1e-6)


def test_lights_and_aerial_stay_with_their_places():
    b = G.make("detached", 6, style="gb_thirties")
    d = D.draw(b, "close")
    before = D.draw(b, "full")
    for word in ("roof window", "antenna", "pot", "flashing"):
        assert len(points(d, word)) > len(points(before, word)), word
    assert "main/roof window" in d.slots and "main/antenna" in d.slots
    assert d.level == D.CLOSE and not d.said
    runs = [p for p in d.puts if p.key[0] == "roof/course"]
    assert len({p.key for p in runs}) < len(runs)
    assert max(p.pack.triangles() for p in runs) < D.SHARED_MOST
    assert d.mesh.triangles() <= D.MOST[D.CLOSE]


def test_ridge_stops_before_stack_and_flashing_steps():
    b = G.make("detached", 6, style="gb_thirties")
    d = D.draw(b, "close")
    x, y, w, depth, _ = b.parts[0].roof.chimneys[0]
    ridge = points(d, "ridge")
    assert not np.any((abs(ridge[:, 0] - x) < w / 2) & (abs(ridge[:, 1] - y) < depth / 2))
    folded = points(d, "flashing")
    assert np.any(abs(folded[:, 0] - x) < w / 2 - .01)
    assert len(np.unique(np.round(folded[:, 2], 3))) > 10


def test_valley_has_a_clear_channel_between_the_cut_tiles():
    from fresing_render.core import building as B
    b = G.make("detached", 6, style="plain")
    p = b.parts[0]
    b.parts = [p]
    p.outline = [(0, 0), (10, 0), (10, 5), (5, 5), (5, 10), (0, 10)]
    p.walls = [B.Wall() for _ in p.outline]
    p.roof = B.Roof("hip", pitch=40, overhang=.3)
    b.looks["roof"] = "tiles_pan red"
    d = D.draw(b, "close")
    assert len(points(d, "valley")) > 16
    tiles = points(d, "tiles")
    band = tiles[(tiles[:, 0] > 3) & (tiles[:, 0] < 4.8) & (tiles[:, 1] > 3) & (tiles[:, 1] < 4.8)]
    assert len(band) > 0
    assert np.min(np.abs(band[:, 0] - band[:, 1])) > .07
