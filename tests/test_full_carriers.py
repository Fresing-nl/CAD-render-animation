"""1042f – measured on the production drawings, in metres."""
import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core import build_check, vehicles as V
from fresing_render.core.vehicles import assembly, kit, modular, parts

PORT, POT = "straddle_container", "pot_carrier"


def spec(kind, loaded=True, **kw):
    choices = (dict(over="two", load="box20" if loaded else "none", lift=1.6, spreader=20)
               if kind == PORT else dict(tonnes="80", load="pot" if loaded else "none"))
    return V.new(kind, **{**choices, **kw})


@pytest.mark.parametrize("kind,dimensions", [(PORT, (10.3, 4.87, 12.5)), (POT, (11., 7.2, 3.85))])
def test_envelope_and_detail(kind, dimensions):
    sp = spec(kind, False)
    design = V.design_of(sp)
    model = design.make(sp, "full", False)
    bounds = np.ptp(np.concatenate([p.V for p in model.parts]), axis=0)
    assert bounds == pytest.approx(dimensions, rel=.02)
    assert {"access", "service"} <= model.doors.keys()
    assert kit.triangles(model.parts) < 1_500_000
    assert any(p.name == "SEAT BELT" for p in model.parts)
    assert not V.spec.is_full(sp)
    assert V.spec.is_full(V.change(sp, quality="full"))
    # Far is a single atlas made by assembly, not another per-piece drawing.
    lay = design.frame.layout(sp)
    whole = assembly.put_together(lay.pieces(), lay.axle_list(), lay.size(), *design.frame.limits)
    assert 0 < len(whole.far["V"])//3 + len(whole.far["lamp_T"]) <= design.frame.limits[1]["most"]
    for level in ("close", "near", "light"):
        light = design.make(sp, level, False)
        assert not {"access", "service"}.intersection(light.doors)
        assert not any(p.name == "SEAT BELT" for p in light.parts)
