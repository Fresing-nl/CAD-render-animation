"""1035d. Invented map ways. No network, Blender or saved place."""
import numpy as np
import pytest

from fresing_render.core import tunnel_ways as T


def make(**kw):
    tags = {"tunnel": "yes", **kw.pop("tags", {})}
    return T.build("42", kw.pop("line", [(0, 0, 0), (80, 0, 0)]), tags,
                   kw.pop("ground", lambda x, y: 12.), **kw)


def test_open_instead_of_a_dark_cap():
    t = make()
    assert not t.reason and t.parts and len(t.ends) == 2
    assert t.ends[0].direction == (-1., 0.) and t.ends[1].level == 0
