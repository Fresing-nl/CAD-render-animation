"""0667 anim – extra check: an exploded view (Realistic take-apart, unscrew on, trail lines on, one hand-moved piece)
and ready-made steps (Explode · hold · back on that view, Take apart · hold · back of the trolley, Turn around) on test
crane A; Build; a model update to crane B (one new lamp on the boom); Build again. Prints the warnings, the view's rows
and the places of the trolley's pieces at five frames before / after (the update does not touch the trolley).
Run: ~/venv/bin/python -m pytest -q -s tasks/0667/anim/proofs/test_update_then_build.py
"""
import os
import traceback

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, cameras, ops_import, xviews  # noqa: E402
from fresing_render.core import anim_presets as P  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
CRANE_A = os.path.join(ROOT, "tests", "data", "test_crane_a.step")
CRANE_B = os.path.join(ROOT, "tests", "data", "test_crane_b.step")


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    ops_import.use_cache_root(str(tmp_path_factory.mktemp("cache")))
    yield
    ops_import.use_cache_root(None)
    fresing_render.unregister()


def ob(sc, name):
    return next(o for o in sc.objects if o.get("fr_name") == name)


def trolley_places(sc, frames):
    out = {}
    tro = ob(sc, "TROLLEY.ASM")
    ids = {tro["fr_uid"]}
    for o in sc.objects:
        p = o.parent
        while p is not None:
            if p == tro:
                ids.add(o.get("fr_uid"))
                break
            p = p.parent
    for f in frames:
        sc.frame_set(f)
        bpy.context.view_layer.update()
        for o in sc.objects:
            if o.get("fr_uid") in ids and o.get("fr_kind") in ("part", "assembly"):
                out[(f, o.get("fr_name"))] = np.array(o.matrix_world)
    return out


def test_update_then_build(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    xviews._on_load()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    cameras.add_camera(sc, "FRONT", name="Front")
    cameras.add_camera(sc, "ISO", name="Iso")
    tro = ob(sc, "TROLLEY.ASM")
    v = sc.fresing.exploded_views.add()
    v.name, v.target, v.kind = "Trolley apart", tro["fr_uid"], "REALISTIC"
    v.unscrew_mode, v.trail = "ON", True
    plan = xviews.plan_of(sc, v)
    moved = [u for u, (off, _w) in plan.items() if off.length > 1e-6]
    print("\nplan pieces moved:", len(moved), "of", len(plan))
    r = v.parts.add()                                   # a hand move of one moved piece
    r.uid, r.offset = moved[0], Vector(plan[moved[0]][0]) + Vector((0.0, 0.0, 0.2))
    assert bpy.ops.fresing.anim_add() == {"FINISHED"}
    a = animation.active(sc)
    a.tail = 0.0
    for o in sc.objects:
        o.select_set(False)
    tro.select_set(True)
    bpy.context.view_layer.objects.active = tro
    for preset, kw in ((P.EXPLODE, {"view": v.name}), (P.APART, {}), (P.TURN, {})):
        assert bpy.ops.fresing.anim_ready("EXEC_DEFAULT", preset=preset, **kw) == {"FINISHED"}, preset
    print("steps:", [(b.kind, b.xview, b.target_name, round(b.start, 2), round(b.duration, 2), b.start_rule)
                     for b in a.blocks])
    res = animation.bake(sc, a)
    print("BUILD 1 warnings:", res["warnings"])
    frames = [sc.frame_start + int(k * (sc.frame_end - sc.frame_start) / 8) for k in range(1, 8)]
    p1 = trolley_places(sc, frames)
    animation.clear_keys(sc)
    root = build.model_roots(sc)[0]
    try:
        upd = bpy.ops.fresing.import_step(filepath=CRANE_B, quality="draft", update_root=root.name)
    except Exception:  # noqa: BLE001
        print("UPDATE traceback:", traceback.format_exc())
        raise
    print("UPDATE:", upd, "|", sc.fresing.last_message)
    v = sc.fresing.exploded_views["Trolley apart"]
    print("view after update: kind", v.kind, "rows", [(x.uid == moved[0], tuple(round(c, 3) for c in x.offset))
                                                     for x in v.parts], "unscrew", v.unscrew_mode, "trail", v.trail)
    a = sc.fresing.animations[a.name]
    print("steps after:", [(b.kind, b.xview, b.target_name) for b in a.blocks])
    res = animation.bake(sc, a)
    print("BUILD 2 warnings:", res["warnings"])
    p2 = trolley_places(sc, frames)
    same = set(p1) & set(p2)
    worst = max((float(np.abs(p1[k] - p2[k]).max()), k) for k in same)
    print("trolley pieces x frames compared:", len(same), "only before:", len(set(p1) - set(p2)),
          "only after:", len(set(p2) - set(p1)), "worst difference:", round(worst[0], 6), worst[1])
