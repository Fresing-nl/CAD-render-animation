"""Vans in the scene (task 0887a): from shared shapes, whole and in parts, another drive or load makes no new cab, an older project's van stays."""
import json

import bpy
import numpy as np
import pytest

import fresing_render
from fresing_render.blender import lamps, vehicle_pieces as P, vehicles as B
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import van_frame as F


@pytest.fixture(scope="module")
def shapes(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    B.FOLDER[0] = str(tmp_path_factory.mktemp("vehicles"))
    yield B.FOLDER[0]
    B.FOLDER[0] = None
    fresing_render.unregister()


@pytest.fixture
def scene(shapes):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def van(i="large", **kw):
    return V.new("van", design="van_" + i, **kw)


def met(ob):
    """[(shared shape, its place in the world)] drawn for an object now."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    return [(i.object.original, np.array(i.matrix_world)) for i in dg.object_instances if i.is_instance and i.parent.original == ob and P.PIECE in i.object.original]


def points(got, at=(0, 0, 0)):
    return np.concatenate([np.array([c.co for c in o.data.vertices]) @ m[:3, :3].T + m[:3, 3] - np.array(at) for o, m in got])


def test_two_vans_share_the_cab(scene):
    a = B.add(scene, van("large", at_rear=["step"]), (0, 0, 0))
    b = B.add(scene, van("large", load=.4, on_roof=["rack"], left=["shelves"]), (0, 5, 0))
    cabs = [[o for o, _m in met(v) if "Large van" in o.name] for v in (a, b)]
    assert len(cabs[0]) == 1 and cabs[0] == cabs[1]
    for v in (a, b):
        size = V.design_of(B.spec(v)).size(B.spec(v))
        for level in ("NEAR", "LIGHT"):
            B.set_level(v, level)
            p = points(met(v), v.matrix_world.translation)
            assert abs(p[:, 0].min() - size.rear) < .08 and abs(p[:, 0].max() - size.front) < .06 and -.02 < p[:, 2].min() and p[:, 2].max() < size.height + .24      # (its aerial)
        B.set_level(v, "FAR")
        assert met(v) == [] and 0 < len(v.data.polygons) <= 300


@pytest.mark.parametrize("kw", ({"i": "large", "form": "chassis", "body": "box", "drive": "twin", "length": "l4"}, {"i": "old", "form": "crew"}), ids=("box", "crew"))
def test_a_van_in_parts_is_as_large_and_can_drive(scene, kw):
    sp = van(**kw)
    whole, parts = B.add(scene, sp, (0, 0, 0)), B.add(scene, sp, (0, 8, 0), parts=True)
    axles = F.FRAME.layout(sp).axle_list()
    assert {o[B.PART] for o in parts.children if B.PART in o} >= {"body", *(w for a in axles for w in a.wheels.values())}
    size = []
    for v in (whole, parts):
        B.set_level(v, "NEAR")
        p = points([x for ob in (v, *v.children) for x in met(ob)], v.matrix_world.translation)
        size.append((p.min(0), p.max(0)))
    assert np.allclose(size[0], size[1], atol=5e-3)
    rig = json.loads(json.dumps(B.rig(parts)))
    assert len(rig["axles"]) == 2
    carried = [q.name for ob in (parts, *parts.children) for q in lamps.lamps_of(ob) if lamps.GLOW not in ob]
    assert sorted(set(carried)) == sorted({q.name for q in lamps.lamps_of(whole)})


def test_an_older_project_s_van_becomes_a_new_one_and_opens_again(scene, tmp_path):
    v = B.add(scene, V.new("van", design="van_draft"), (1, 2, 0))
    assert not met(v) and B.spec(v)["design"] == "van_draft"
    B.change(scene, v, design="van_medium", length="l2")
    B.set_level(v, "NEAR")
    before, sp, name = sorted((o.name, m.round(4).tolist()) for o, m in met(v)), B.spec(v), v.name
    assert before and sp["length"] == "l2"
    path = str(tmp_path / "p.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    v = bpy.data.objects[name]
    assert B.spec(v) == sp and sorted((o.name, m.round(4).tolist()) for o, m in met(v)) == before
    B.change(bpy.context.scene, v, design="van_draft")
    assert B.spec(v)["design"] == "van_draft" and not met(v)
