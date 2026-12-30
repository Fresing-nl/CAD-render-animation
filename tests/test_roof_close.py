"""1018k – close roof details, against the same house at full."""
import numpy as np
import pytest

from fresing_render.core import building_draw as D
from fresing_render.core import building_gen as G


def close(b):
    if "close" in D.LEVELS:
        return D.draw(b, "close")
    house = D._House(b, D.FULL)
    house.close = True
    return house.draw()


def points(d, word):
    w = d.mesh
    return w.V[np.repeat(w.tag % D.STEP == D.WHAT[word], w.N)]


@pytest.mark.parametrize("style", ["nl_thirties", "it_old_town", "gb_thirties", "plain"])
def test_pipe_reaches_ground_and_has_wall_fixings(style):
    b = G.make("detached", 6, style=style)
    d = close(b)
    pipe = points(d, "downpipe")
    assert len(pipe) > len(points(D.draw(b, "full"), "downpipe"))
    assert pipe[:, 2].min() == pytest.approx(0)
    # First wall is on y=0. A fixing goes back to it above the splash zone.
    assert np.any((abs(pipe[:, 1]) < .001) & (pipe[:, 2] > .25) & (pipe[:, 2] < 2))
