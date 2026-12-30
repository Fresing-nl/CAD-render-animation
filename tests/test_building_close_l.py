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
        counts.append(len(vertices(pack, "plants")))
        assert len(vertices(pack, "plinth"))
    assert counts[0] == 0 < counts[1] < counts[2]
