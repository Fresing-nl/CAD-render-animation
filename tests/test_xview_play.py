"""Playing an exploded view (task 0480f): the parts without Blender (``core/xview_play.py``)."""

import math

import numpy as np

from fresing_render.core import xview_play as P


def test_shares_are_clamped():
    assert P.share(0) == 0.0 and P.share(100) == 1.0 and P.share(60) == 0.6
    assert P.share(-5) == 0.0 and P.share(140) == 1.0
    assert P.shares(100, 0) == (1.0, 0.0)


def test_a_piece_kept_in_place_does_not_move():
    assert not P.moves((0.0, 0.0, 0.0))
    assert not P.moves((1e-12, 0.0, 0.0))
    assert P.moves((0.0, 0.001, 0.0))


def test_world_offset_adds_the_sub_assemblies_above_turned_by_their_parents():
    eye = np.eye(3)
    c, s = math.cos(math.pi / 2), math.sin(math.pi / 2)
    quarter = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])          # the sub-assembly's parent turned 90° about Z
    chain = [(eye, (0.1, 0.0, 0.0)),                                # the part's own offset
             (quarter, (0.2, 0.0, 0.0)),                            # its sub-assembly, along its parent's X = world Y
             (eye, None)]                                           # the top: not moved by the view
    out = P.world_offset(chain)
    assert np.allclose(out, (0.1, 0.2, 0.0))
    assert np.allclose(P.world_offset([]), 0.0)


def test_words():
    assert P.shown_words("Crane taken apart", 60.4) == "Crane taken apart at 60 %"
    assert P.step_label("", 0, 100) == "Explode to view"
    assert P.step_label("Spindle", 0, 100) == "Explode to Spindle"
    assert P.step_label("Spindle", 100, 0) == "Together from Spindle"
    assert P.step_label("Spindle", 20, 80) == "Spindle 20 % → 80 %"
    assert "gone" in P.gone_words("Spindle") and "Spindle" in P.gone_words("Spindle")
