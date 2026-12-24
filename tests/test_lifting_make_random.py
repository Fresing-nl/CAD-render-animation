"""Cut from test_lifting_make.py by task 0877a (pieces of at most 5 minutes): the OpenCascade makers on random
valid numbers. Helpers: test_lifting_make.py."""

from __future__ import annotations

import json
import os
import random
import time
import numpy as np
import pytest
from fresing_render.core import lifting_library as LL
from fresing_render.importer import packed
from fresing_render.lifting_model import classes as C
from fresing_render.lifting_model import equipment as E
from fresing_render.lifting_model import params as P

from test_lifting_make import (_ocp)  # noqa: E402,F401
SPLIT_FROM = "test_lifting_make"  # task 0877a: a lane run that picks that file picks this one too


@pytest.mark.parametrize("kind", [k for k in P.KINDS if k != "KB"])
def test_random_sets_are_made(kind, tmp_path):
    """The OpenCascade makers on random valid numbers: every set made, one solid per part, a readable item."""
    M = _ocp()
    rng = random.Random({"AT": 21, "CC": 22, "KB": 23}[kind])
    for i in range(8):
        v = P.random_values(kind, rng)
        out = tmp_path / f"r{i}"
        info = M.make_crane({"kind": kind, "name": f"Random {i}", "start": P.nearest_class(kind, v), "values": v},
                            str(out), picture=(i == 0))
        it = LL.read_item(str(out))
        assert it.ok, it.problems
        assert it.sample and it.model and info["parts"] > 40
        assert LL.charts_of(it)
