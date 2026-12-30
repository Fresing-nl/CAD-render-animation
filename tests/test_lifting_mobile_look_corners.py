"""Cut from test_lifting_mobile_look.py by task 0877a (pieces of at most 5 minutes): the corners of what the user
can make – every part there, none inside another. Helpers: test_lifting_mobile_look.py."""

from __future__ import annotations

import collections
import os
import random
import sys
import numpy as np
import pytest
pytest.importorskip("OCP")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
import model_overlaps as MO  # noqa: E402
from fresing_render.demo_model import geom as g  # noqa: E402
from fresing_render.lifting_model import classes as C  # noqa: E402
from fresing_render.lifting_model import common as K  # noqa: E402
from fresing_render.lifting_model import hooks as H  # noqa: E402
from fresing_render.lifting_model import mobile, mobile_carrier, mobile_upper  # noqa: E402
from fresing_render.lifting_model import params as P  # noqa: E402
from fresing_render.lifting_model import step_small as SS  # noqa: E402

from test_lifting_mobile_look import (ALWAYS, CORNERS, names, size, whole)  # noqa: E402,F401
SPLIT_FROM = "test_lifting_mobile_look"  # task 0877a: a lane run that picks that file picks this one too


@pytest.mark.parametrize("key", CORNERS)
def test_every_crane_the_user_can_make_is_complete(key):
    v = CORNERS[key]()
    root, _L = mobile.build(P.to_class("AT", v, "MADE"))
    whole(root, (key, v))
    have = names(root)
    assert [n for n in ALWAYS if not have[n]] == [], (key, v)
    lo, _hi = size(root)
    assert lo[2] == pytest.approx(0.0, abs=5.0), (key, lo)                          # it stands on the ground


@pytest.mark.parametrize("key", CORNERS)
def test_no_part_inside_another_in_a_made_crane(key):
    root, _L = mobile.build(P.to_class("AT", CORNERS[key](), "MADE"))
    assert MO.overlaps(root, skip_pair=MO.moving_pair) == [], key
