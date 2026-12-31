"""Offline geometry contracts for the foot and cycle network."""
import json
import math
import random

import pytest

from fresing_render.core import ways_small as ways


def row(name="x", highway="footway", line=((0, 0, 0), (12, 0, 0)), events=(), **tags):
    return dict(id=name, tags=dict(highway=highway, **tags), line=line, events=events)


def one(*args, detail="near", **kw):
    result = ways.build([row(*args, **kw)], detail=detail)
    assert not result["left_out"]
    return result["pieces"][0]


def test_built_surface():
    p = one(surface="clinker", width="2.4 m")
    assert p["width"] == 2.4
    m = p["mesh"]
    assert "clinker" in m["materials"]
    assert min(z for x, y, z in m["verts"]) < -.05
