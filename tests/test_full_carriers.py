"""1042f – measured on the production drawings, in metres."""
import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core import build_check, vehicles as V
from fresing_render.core.vehicles import assembly, kit, modular, parts

PORT, POT = "straddle_container", "pot_carrier"


def spec(kind, loaded=True, **kw):
    choices = (dict(over="two", load="box20" if loaded else "none", lift=1.6, **({} if loaded else {"spreader": 20}))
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


def surface(group):
    from mathutils.bvhtree import BVHTree
    v, t, offset = [], [], 0
    for p in group:
        v.append(p.V)
        t.append(p.T + offset)
        offset += len(p.V)
    return BVHTree.FromPolygons(np.concatenate(v), np.concatenate(t), all_triangles=True)


@pytest.mark.parametrize("kind", [PORT, POT])
def test_openings(kind):
    """Sweep every leaf against fixed steel and every position of the other leaves."""
    sp = spec(kind)
    m = V.design_of(sp).make(sp, "full", False)
    assert not build_check.check(m.parts, "full")
    keys = [k for k in m.doors if k in ("access", "service") or k.startswith("switch")]
    # The bearing and its shaft share a surface. Brackets, seals and strikes must clear.
    bearings = {"HINGE PIN", "STAY PIN", "SWITCH PIN"}
    fixed = surface(p for p in m.parts if p.node not in keys and p.name not in bearings)
    swept = []
    for key in keys:
        leaf = [p for p in m.parts if p.node == key]
        poses = []
        for f in np.linspace(0, 1, 25):
            tree = surface(parts.opened(leaf, m.doors, {key: f}))
            assert not tree.overlap(fixed), (key, f)
            assert not any(tree.overlap(other) for other in swept), (key, f)
            poses.append(tree)
        swept.extend(poses)
