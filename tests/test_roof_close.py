"""1018k – close roof details, against the same house at full."""
import numpy as np
import pytest

from fresing_render.core import building_draw as D
from fresing_render.core import building_gen as G


def points(d, word):
    w = d.mesh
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
    for x in [None, .18, 8.82]:
        hooks = list(supports(.035, 8.965, x))
        assert np.diff([0, *hooks, 9]).max() <= .60001
        assert x is None or min(abs(h - x) for h in hooks) >= .09
