"""Task 0776 (review RV0): part ids on the small stress model (~1,750 parts, tools/…/pccheck/stress_scene.py --small) –
a part's late id goes with it through a model update to the next revision, links find their parts by it, and the save
that gives ids costs next to nothing. Blender as a module."""

import json
import os
import subprocess
import sys
import time

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build  # noqa: E402
from fresing_render.blender import review_things as R  # noqa: E402
from fresing_render.core import review_things as T  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCENE = os.path.join(ROOT, "fresing_render", "pccheck", "stress_scene.py")


@pytest.fixture(scope="module")
def models(tmp_path_factory):
    pytest.importorskip("OCP")
    out = tmp_path_factory.mktemp("stress0776")
    for rev in ("A", "B"):
        subprocess.run([sys.executable, SCENE, str(out / f"rev_{rev}.step"), "--small", "--revision", rev, "--json",
                        str(out / f"rev_{rev}.json")], check=True, stdout=subprocess.DEVNULL, timeout=300)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield out
    fresing_render.unregister()


def test_part_ids_go_through_a_model_update(models):
    assert bpy.ops.fresing.import_step(filepath=str(models / "rev_A.step"), quality="draft") == {"FINISHED"}
    sc = bpy.context.scene
    parts = [o for o in sc.objects if o.get(build.PROP_UID)]
    assert len(parts) > 1000
    picked = parts[::7]
    lks = [R.link_to(sc, "part" if o.type == "MESH" else "assembly", o) for o in picked]
    assert all(T.is_id(lk["pid"]) for lk in lks)
    t0 = time.process_time()
    bpy.ops.wm.save_as_mainfile(filepath=str(models / "p.blend"))
    sc = bpy.context.scene
    assert R.give_all(sc) == 0 and R.part_copies(sc) == 0           # the save gave everything its id already
    assert time.process_time() - t0 < 20
    root = build.model_roots(sc)[0]
    changed = json.loads((models / "rev_B.json").read_text(encoding="utf-8"))
    assert bpy.ops.fresing.import_step(filepath=str(models / "rev_B.step"), quality="draft",
                                       update_root=root.name) == {"FINISHED"}
    sc = bpy.context.scene
    look = R.Look(sc)
    rs = [R.resolve(sc, lk, look=look) for lk in lks]
    found = [r for r in rs if r["thing"] is not None]
    assert len(found) == len(lks), [r["says"] for r in rs if r["thing"] is None][:5]
    for lk, r in zip(lks, rs):
        assert r["how"] == "id" and r["thing"].ref.get(build.PROP_UID) == lk["id"]
    assert changed["revision"] == "B"
    # no two parts hold one id after the update
    ids = [o.get(R.FR_ID) for o in sc.objects if T.is_id(o.get(R.FR_ID)) and o.get(build.PROP_UID)]
    assert len(ids) == len(set(ids)) == len(lks)
