"""Close-up fits from the wheels and rail scan (1023f)."""
import bpy  # noqa: F401 – mathutils
import numpy as np
import pytest

from fresing_render.core.vehicles import spec
from tools.build_check import maker


def draw(kind, seed=None, held=False):
    if seed is None:
        return spec.new(kind)
    hold = dict(kind=kind, design=[d.id for d in spec.designs_of(kind, False)])
    first = spec.random_spec(seed, hold)
    if not held:
        return first
    hold["body"] = spec.new(kind, design=first["design"])["body"]
    return spec.random_spec(seed, hold)


@pytest.mark.parametrize("seed", [None, 10231, 10232, 10233])
def test_legacy_close_tyres(seed):
    _, state = maker("vehicle", draw("telehandler", seed))
    parts, _ = state({})
    assert sum(p.name == "TYRE LUG" for p in parts) == 4
