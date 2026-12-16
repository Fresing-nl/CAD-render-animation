"""Task 0555 (0552 F4): the after-clear hooks of Build and Stop find their few stamped objects through one kept map
(`blender/tagged.py`) – not by a walk over every object. 20,000 plain objects + 3 of each hook's own."""

import time

import pytest

import steady  # noqa: E402  (tests/steady.py, tasks 0745 / 0745b)

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import air, gcode, people, tagged, tc_person, vessel_work  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture(scope="module")
def big():
    sc = bpy.context.scene
    for i in range(20000):
        sc.collection.objects.link(bpy.data.objects.new(f"plain {i}", None))
    own = {}
    for i, kind in enumerate(("TOOLBOX", "TOOLBOX", "TOOLBOX")):
        ob = bpy.data.objects.new(f"item {i}", None)
        ob[people.ITEM_TAG] = kind
        sc.collection.objects.link(ob)
        own.setdefault("item", []).append(ob)
    for i in range(3):
        ob = bpy.data.objects.new(f"tool {i}", None)
        ob[gcode.TAG] = "tool"
        sc.collection.objects.link(ob)
        own.setdefault("tool", []).append(ob)
        ob = bpy.data.objects.new(f"FR air T{i}", None)
        ob[air.TAG] = "cone"
        sc.collection.objects.link(ob)
        own.setdefault("cone", []).append(ob)
    op = bpy.data.objects.new("op", None)
    op[tc_person.TAG] = "person"
    tr = bpy.data.objects.new("tr", None)
    tr[tc_person.TAG] = "trolley"
    cr = bpy.data.objects.new("cr", None)
    cr[tc_person.TAG] = "cradles"
    for o in (op, tr, cr):
        sc.collection.objects.link(o)
    own["tc"] = [op, tr, cr]
    sea = bpy.data.objects.new("sea", None)
    sea["fr_env"] = "sea"
    sea[vessel_work.LAYOUT_KEY] = '{"thrusters": []}'
    sc.collection.objects.link(sea)
    tagged.bump()
    return own


def test_the_map_has_exactly_the_stamped_objects(big):
    for kind, obs in big.items():
        assert {o.name for o in tagged.objects(kind)} == {o.name for o in obs}
    assert [o.name for o in tagged.objects("sea_layout")] == ["sea"]


def test_one_walk_serves_every_hook(big):
    sc = bpy.context.scene
    tagged.bump()
    before = tagged.STATS["passes"]
    for _ in range(3):
        assert len(people.items(sc)) == 3
        assert vessel_work.stored_layout(sc) == {"thrusters": []}
        assert tc_person.operator(sc).name == "op" and tc_person.trolley(sc).name == "tr"
        tc_person._hide_unused(sc)
        air._remove_cone_copies()
        gcode._remove_tool_copies(sc)
        air.remove_cone()
    assert tagged.STATS["passes"] - before <= 3          # the copies removed change the count: a walk now and then
    # the hooks read a few objects, not 20,000: a few lookups of "is it in this scene" each, never a pass over all
    tagged.objects("item")

    def fifty():
        for _ in range(50):
            people.items(sc)
            tc_person.operator(sc)
            vessel_work.stored_layout(sc)
    took, y = steady.best(fifty, tries=3, clock=time.thread_time)  # task 0745b: this thread's processor time, best
    assert steady.scaled(took, y) / 50 < 0.05, (took, y)           # of 3 rounds of 50, on the yardstick


def test_a_project_with_none_pays_nothing():
    sc = bpy.context.scene
    for kind in tagged.KINDS:
        for o in list(tagged.objects(kind)):
            bpy.data.objects.remove(o)
    tagged.bump()
    assert people.items(sc) == [] and vessel_work.stored_layout(sc) is None and tc_person.operator(sc) is None
    n = tagged.STATS["passes"]
    for _ in range(5):
        people.items(sc)
        tc_person.spot(sc, "stand")
    assert tagged.STATS["passes"] == n


def test_a_stamp_put_on_an_existing_object_is_found_after_bump():
    sc = bpy.context.scene
    ob = bpy.data.objects.new("later", None)
    sc.collection.objects.link(ob)
    assert people.items(sc) == []
    ob[people.ITEM_TAG] = "TOOLBOX"
    tagged.bump()
    assert people.items(sc) == [ob]
    del ob[people.ITEM_TAG]                               # a stamp taken off: never a wrong object
    assert people.items(sc) == []
