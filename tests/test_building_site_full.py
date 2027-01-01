"""Access, articulation and loads of the 1042e pair."""
import numpy as np
import pytest

pytest.importorskip("bpy")
from fresing_render.core.vehicles import kit, machine_frame as F, modular as M, spec


def machine(kind, **changes):
    name = "loader_20t" if kind == "wheel_loader" else "dozer_19t"
    return {**F.starts(kind)[name][1], "quality": "full", **changes}


@pytest.mark.parametrize("kind", ["wheel_loader", "bulldozer"])
def test_service_access(kind):
    sp = machine(kind)
    assert spec.is_full(sp)
    lay = F.FRAME.layout(sp)
    assert not lay.clashes
    pc = next(p for p in lay.pieces() if p.kind == "body")
    assert not any(p.name == "OIL FILTER" for p in M.model_of(pc, "close", False, F.BUDGET).parts)
    m = M.joined(lay.pieces(), lay.axle_list(), "full", False, F.BUDGET)
    assert kit.triangles(m.parts) < 1_500_000
    assert {"ENGINE BLOCK", "OIL FILTER", "FUEL FILTER", "FAN BLADE", "COOLER CORE", "AIR CLEANER",
            "COVER SEAL", "GAS SPRING", "COVER LATCH", "LOUVRE", "SEAT BELT"} <= {p.name for p in m.parts}
    assert all(np.isfinite(p.V).all() for p in m.parts)
    for node in ("service_l", "service_r", "fan_guard"):
        assert node in m.doors
        assert any(p.node == node for p in m.parts)
