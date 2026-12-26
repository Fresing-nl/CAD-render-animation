"""Task 0858c in the app: the five cranes for ships in the Place list, put on the app's own vessel and hers, their load less in waves, the
A-frame's hook level while it tilts, the rope drawn on their drums, Condition, and on the 3D web page."""

from __future__ import annotations

import json
import os

import pytest

bpy = pytest.importorskip("bpy")
os.environ.setdefault("FRESING_LIFTING_UNDERSTOOD", "1")

import fresing_render  # noqa: E402

NAMES = ("SC-10", "SC-50", "SC-150", "SK-100", "AF-25")


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


@pytest.fixture
def scene(tmp_path):
    from fresing_render.blender import lifting, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    sc.fresing.out_folder = str(tmp_path)
    lifting.forget()
    return sc


def test_a_heading_of_their_own_in_the_list(scene):
    from fresing_render.blender import lifting
    from fresing_render.core import lifting_library as LL
    groups = lifting.by_kind(LL.list_items(None))
    groups = dict(groups.items() if hasattr(groups, "items") else groups)
    mine = [k for k in groups if "ships" in str(k).lower()]
    assert len(mine) == 1 and sorted(it.cls for it in groups[mine[0]]) == sorted(NAMES)
    assert not any(it.cls in NAMES for k, v in groups.items() if k != mine[0] for it in v)


@pytest.mark.parametrize("name", NAMES)
def test_on_the_vessel(scene, name):
    from fresing_render.blender import ship_crane_example as SX
    c = SX.on_own_vessel(scene, (name,))[0]
    words = SX.check(scene, c)                         # hers, reeved, less load in waves, the A-frame's hook level
    assert words.startswith(name)
    drums = [o for o in bpy.data.objects if o.type == "MESH" and "drum" in o.name.lower() and "rope" in o.name.lower()]
    assert drums and max(len(o.data.polygons) for o in drums) > 2000   # every turn, not a plain sleeve


def test_worn_and_on_the_page(scene, tmp_path):
    from fresing_render.blender import condition, ship_crane_example as SX, web3d
    a = SX.on_own_vessel(scene, ("AF-25",))[0]
    condition.set_machine(scene, a.root, "WORN")
    parts = condition.parts_of(scene, a.root)
    assert sum(condition.is_worn(o) for o in parts) > 50
    out = web3d.export(scene, str(tmp_path / "ship.glb"), size=256, animation=False, page=False, light="LIVE")
    assert out and os.path.getsize(tmp_path / "ship.glb") > 500_000
    raw = (tmp_path / "ship.glb").read_bytes()
    page = json.loads(raw[20:20 + int.from_bytes(raw[12:16], "little")])
    # (the page gives no part names away: the A-frame's 159 parts are counted)
    assert sum(n.get("name", "").strip().startswith("Part ") for n in page["nodes"]) >= 159
