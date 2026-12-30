"""A large van, including the swept corners of its front wheels."""
import bpy  # noqa: F401 – mathutils
from mathutils.bvhtree import BVHTree

from fresing_render.core import build_check
from fresing_render.core.vehicles import spec
from tools.build_check import maker


def test_van_wheel_houses_and_brake():
    limits, state = maker("vehicle", spec.new("van"))
    parts, _ = state({})
    assert any(p.name == "HANDBRAKE HOSE" for p in parts)
    assert not [f for f in build_check.inspect(parts, detailed=True) if "HANDBRAKE HOSE" in f.names]
    floor, = [p for p in parts if p.name == "FLOOR"]
    sheet = BVHTree.FromPolygons(floor.V, floor.T, all_triangles=True)
    lo, hi = limits["steering"]
    for angle in range(lo, hi + 1):
        placed, _ = state({"steering": angle})
        tyres = [p for p in placed if p.name == "TYRE" and p.node in ("wheel_fl", "wheel_fr")]
        assert len(tyres) == 2
        for p in tyres:
            assert not sheet.overlap(BVHTree.FromPolygons(p.V, p.T, all_triangles=True))
