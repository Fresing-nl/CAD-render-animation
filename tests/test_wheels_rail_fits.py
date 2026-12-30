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


@pytest.mark.parametrize("kind,seed,name", [
    ("rope_crawler", None, "ROPE"),
    ("forklift", None, "FENDER"),
    ("wheel_loader", 10231, "HOSE"),
    ("spmt", 10232, "END HOSE"),
])
def test_fits(kind, seed, name):
    from fresing_render.core import build_check
    machine = kind in ("wheel_loader", "rope_crawler")
    limits, state = maker("machine" if machine else "vehicle", draw(kind, seed, kind == "semi_tank"))
    poses = [{}]
    if machine:
        for end in (0, 1):
            poses.append({k: bounds[end] for k, bounds in limits.items() if k in ("raise", "tip", "open", "slew")})
    for pose in poses:
        parts, _ = state(pose)
        assert any(p.name == name for p in parts)
        assert not [f for f in build_check.inspect(parts, detailed=True) if name in f.names]
