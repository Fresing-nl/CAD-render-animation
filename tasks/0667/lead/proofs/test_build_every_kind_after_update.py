"""0667 lead – extra check: a Build of every step kind, then a model update (crane A -> B), then Build again.

Prints per kind: the warnings of each Build and whether the keys of the objects that step moves are the same.
Run: ~/venv/bin/python -m pytest -q -s tasks/0667/lead/proofs/test_build_every_kind_after_update.py
"""

import math
import os
import traceback

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, cameras, joints, lead_motions, states, tour  # noqa: E402
from fresing_render.blender.lessons import crane  # noqa: E402
from fresing_render.core import lead_motions as core  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
CRANE_A = os.path.join(ROOT, "tests", "data", "test_crane_a.step")
CRANE_B = os.path.join(ROOT, "tests", "data", "test_crane_b.step")
DEG = math.radians

KINDS = [k[0] for k in __import__("fresing_render.blender.props", fromlist=["x"]).BLOCK_KINDS]


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _uid(sc, name):
    ob = tour._ob(sc, name)
    return ob.get(build.PROP_UID, ob.name), ob


def _keys(sc):
    """{(object, data_path, index): [(frame, value)]} of every action in the file (rounded)."""
    out = {}
    for ob in bpy.data.objects:
        ad = ob.animation_data
        if ad is None or ad.action is None:
            continue
        cb = animation._bag(ob)
        for fc in (cb.fcurves if cb is not None else ()):
            out[(ob.get(build.PROP_NAME, ob.name), fc.data_path, fc.array_index)] = [
                (round(k.co[0], 3), round(k.co[1], 5)) for k in fc.keyframe_points]
    return out


def _setup(tmp):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp)
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    tour._boom_joint(sc)
    crane._trolley(sc)
    # a pose, a camera, an exploded view, a lead motion that runs others
    joints.set_value(joints.find(sc, "Boom"), DEG(20))
    states.save_pose(sc, "Up")
    joints.set_value(joints.find(sc, "Boom"), 0.0)
    cam = cameras.add_camera(sc, view="ISO", name="Cam A")
    xv = tour._xv_make(sc, "Boom apart", tour._ob(sc, "BOOM.ASM"))
    boom = lead_motions.add(sc, "Boom up", [core.Row("Boom", 0.0, DEG(30))])
    trol = lead_motions.add(sc, "Trolley out", [core.Row("Trolley", 0.0, 1.5, easing="LINEAR")])
    comp = lead_motions.add(sc, "Set up")
    lead_motions.add_child_row(sc, comp, "Boom up", 0.0, 60.0)
    lead_motions.add_child_row(sc, comp, "Trolley out", 40.0, 100.0)
    a = sc.fresing.animations.add()
    a.name, a.fps = "Every kind", "25"
    t = 0.0
    for kind in KINDS:
        b = a.blocks.add()
        b.kind, b.start, b.duration = kind, t, 1.0
        b.name = kind
        t += 1.0
        if kind == "JOINT":
            b.joint, b.use_from, b.to_angle = "Boom", True, DEG(10)
        elif kind == "POSE":
            b.pose = "Up"
        elif kind == "CAMERA":
            b.camera = cam
        elif kind in ("SHOW", "HIDE"):
            b.target_uid, ob = _uid(sc, "COVER")
            b.target_name = ob.name
        elif kind in ("FADE_OUT", "FADE_IN", "SEQUENCE", "CAD"):
            b.target_uid, ob = _uid(sc, "BOOM.ASM")
            b.target_name = ob.name
        elif kind == "MOTOR":
            b.joint, b.speed_mms = "Trolley", 100.0
        elif kind == "CYLINDER":
            b.cylinder = tour.LUFF
            c = __import__("fresing_render.blender.cylinders", fromlist=["x"]).find(sc, tour.LUFF)
            b.from_stroke, b.to_stroke = c.closed_length + 0.05, c.closed_length + 0.2
        elif kind == "LEAD":
            b.lead, b.lead_use_from, b.lead_from, b.lead_to = "Set up", False, 0.0, 100.0
        elif kind == "XVIEW":
            b.xview, b.xview_from, b.xview_to = xv.name, 0.0, 100.0
    return sc, a


def _bake(sc, a, tag):
    try:
        res = animation.bake(sc, a)
        return res, None
    except Exception:  # noqa: BLE001
        return None, traceback.format_exc()


def test_every_kind_builds_after_a_model_update(tmp_path):
    sc, a = _setup(tmp_path)
    res1, err1 = _bake(sc, a, "A")
    print("\nBUILD 1 error:", err1)
    print("BUILD 1 warnings:", (res1 or {}).get("warnings"))
    k1 = _keys(sc)
    animation.clear_keys(sc)
    root = build.model_roots(sc)[0]
    upd = bpy.ops.fresing.import_step(filepath=CRANE_B, quality="draft", update_root=root.name)
    print("UPDATE:", upd, "last message:", sc.fresing.last_message)
    a = sc.fresing.animations["Every kind"]
    print("BLOCKS after update:", [(b.kind, b.target_name, b.joint, b.lead, b.xview, b.cylinder) for b in a.blocks])
    res2, err2 = _bake(sc, a, "B")
    print("BUILD 2 error:", err2)
    print("BUILD 2 warnings:", (res2 or {}).get("warnings"))
    k2 = _keys(sc)
    only1 = sorted(set(k1) - set(k2))
    only2 = sorted(set(k2) - set(k1))
    diff = sorted(k for k in set(k1) & set(k2) if k1[k] != k2[k])
    print("keys only before:", len(only1), only1[:20])
    print("keys only after:", len(only2), only2[:20])
    print("keys changed:", len(diff), diff[:30])
    for k in diff[:8]:
        print("  ", k, k1[k][:4], "->", k2[k][:4])
    assert err1 is None and err2 is None
