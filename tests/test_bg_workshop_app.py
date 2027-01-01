"""Task 0639a: the background "Workshop with overhead crane" in the scene (blender/bg_workshop.py) – DESIGN §5's rules
of living with the Surroundings maker, one test each. Undo: tools/ui_test_bg_workshop.py (the real app)."""

from __future__ import annotations

import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import bg_workshop as core  # noqa: E402
from fresing_render.core import surroundings as S  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402

DATA = os.path.join(os.path.dirname(__file__), "..", "fresing_render", "data")
KIND = S.CRANE_HALL


@pytest.fixture(scope="module", autouse=True)
def app():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


@pytest.fixture()
def sc(tmp_path):
    from fresing_render.blender import maker_workshop, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    workspaces.use_all(scene)
    maker_workshop.forget()
    scene.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_mill.step"), quality="draft") == {"FINISHED"}
    bpy.context.view_layer.update()
    return scene


def _m():
    from fresing_render.blender import bg_workshop, joints, lead_motions, maker_cranes, maker_doors, maker_workshop
    from fresing_render.blender import surroundings
    return bg_workshop, joints, lead_motions, maker_cranes, maker_doors, maker_workshop, surroundings


def _counts(sc):
    return len(sc.fresing.joints), len(sc.fresing.lead_motions), len(bpy.data.objects)


def test_one_click_makes_the_hall_with_its_crane(sc):
    """Row 1, with F2, F3, F5 and Q7 – Q9."""
    BG, joints, _lm, MC, MD, MW, SB = _m()
    s = sc.fresing
    lo, hi = SB._model_box(sc)
    assert lo[2] == pytest.approx(-0.9, abs=1e-4)                             # the test mill's feet are under 0
    at = [np.array(r.matrix_world) for r in MW.machine_roots(sc)]
    s.background = KIND
    ws = MW.get(sc)
    assert core.touched(ws) is False and BG.ours(sc) and W.room_level(ws, "r1") == pytest.approx(lo[2])
    assert BG.line(sc).startswith("A ") and "10 t crane" in BG.line(sc) and MW.checked(sc) == []
    # the machine never moves, and the workshop's own crane and doors are no machine (F3)
    assert all(np.allclose(a, np.array(r.matrix_world)) for a, r in zip(at, MW.machine_roots(sc)))
    assert np.allclose(SB._model_box(sc), (lo, hi))
    # the floor, the walls, the crane and the doors stand at that level
    bpy.context.view_layer.update()
    obs = MW.objects(sc)

    def zs(ob):
        co = np.array([ob.matrix_world @ v.co for v in ob.data.vertices])
        return co[:, 2].min(), co[:, 2].max()
    assert zs(obs["floor r1"])[1] == pytest.approx(lo[2], abs=2e-3)             # (its paint lies 1 mm up)
    for name in ("columns r1", "wall wAB", "opening o1 frame"):
        assert lo[2] - 0.4 < zs(obs[name])[0] < lo[2] + 0.06, name
    croot = MC.roots(sc)["k1"]
    assert croot.matrix_world.translation.z == pytest.approx(lo[2], abs=1e-4)
    lamps = [ob for n, ob in obs.items() if n.startswith("lamps")]
    assert lamps and all(zs(ob)[0] > hi[2] for ob in lamps if ob.type == "MESH" and len(ob.data.vertices))
    # the end door is open, the others shut
    for o in ws.openings:
        if o.kind != "window":
            j = MD.joint(sc, o.id)
            assert joints.get_value(j) == pytest.approx(joints.limits(j)[1] if o.wall == core.END_WALL else 0.0, abs=1e-5)
    # Lift and move stands at 0 % and ends over the machine
    lm, = s.lead_motions
    assert lm.position == 0.0
    lm.position = 100.0
    bpy.context.view_layer.update()
    from fresing_render.blender import workshop_crane as WC
    hook = WC.hook_point(sc, croot)
    assert hook.z == pytest.approx(hi[2] + MC.PLACE_ABOVE, abs=0.02)
    assert (hook.x, hook.y) == pytest.approx(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2), abs=0.02)
    lm.position = 0.0
    # the doll's house (tests/test_bg_workshop_view.py): walls and roof, never a floor or the yard (F5), never the crane
    from fresing_render.blender import bg_workshop_view as VIEW
    cut = {ob.name for ob in bpy.data.objects if any(ob.get(VIEW.V, ()))}
    assert obs["wall wAB"].name in cut and obs["roof r1"].name in cut and "FR Workshop: contents back" in cut
    assert not any(obs[n].name in cut for n in obs if n.startswith(VIEW.NEVER))
    assert not cut & {"FR Workshop: yard", "FR Workshop: land", "FR Workshop: contents"}
    assert not any(ob.name in cut for c in croot.users_collection for ob in c.objects)
    # nothing is made again when nothing changed
    from fresing_render.blender import world
    before = [ob.as_pointer() for ob in SB._objects(sc)]
    world.apply(sc, s)
    assert [ob.as_pointer() for ob in SB._objects(sc)] == before


def test_it_goes_with_the_background_when_nobody_changed_it(sc):
    """Row 2; twice, and nothing is left behind."""
    _bg, _j, _l, MC, _d, MW, SB = _m()
    was = _counts(sc)
    for _ in range(2):
        sc.fresing.background = KIND
        sc.fresing.env_floor = "CLEAN" if sc.fresing.env_floor == "USED" else "USED"     # the app writes the weather
        assert core.touched(MW.get(sc)) is False
        sc.fresing.background = "FACTORY"
        assert not MW.has_workshop(sc) and not MC.roots(sc) and SB.root_object()["fr_kind"] == "FACTORY"
    sc.fresing.background = "COLOR"
    now = _counts(sc)
    assert now[:2] == was[:2] and now[2] <= was[2] + 2                       # (the background's and the doors' empties)


def test_a_hall_changed_in_the_maker_stays(sc):
    """Row 3, and its Fit (row 5): what the user made is never thrown away; the contents follow the walls."""
    BG, _j, _l, MC, _d, MW, SB = _m()
    s = sc.fresing
    s.background = KIND
    was = next(ob for ob in SB._objects(sc) if ob[SB.TAG] == "contents")
    ptr, made = was.as_pointer(), was[BG.SHAPES]
    door = next(o for o in MW.get(sc).openings if o.kind == "roller" and o.wall == "wAB")
    ws = MW.copy(sc)
    ws.opening(door.id).at = 17.0                                            # the front door in front of the benches
    MW.rebuild(sc, ws, W.changes(ws, opening=door.id, detail="full"))
    now = next(ob for ob in SB._objects(sc) if ob[SB.TAG] == "contents")
    assert now.as_pointer() == ptr and now[BG.SHAPES] != made and BG.line(sc) == BG.CHANGED
    MW.set_room(sc, "r1", eaves=8.0)
    text = MW.state(sc).workshop
    assert bpy.ops.fresing.env_place() == {"FINISHED"}
    assert MW.state(sc).workshop == text and BG.line(sc) == BG.CHANGED
    s.background = "SKY"
    assert MW.state(sc).workshop == text and list(MC.roots(sc)) == ["k1"] and len(s.lead_motions) == 1
    assert not any(ob.name.startswith("FR Workshop:") for ob in SB._objects(sc))      # (the open ground has trees)
    assert not any(k in ob for ob in MW.objects(sc).values() for k in ("fr_hall_c", "fr_hall_v"))
    s.background = KIND                                                      # and it is still his when it comes back
    assert MW.state(sc).workshop == text and BG.line(sc) == BG.CHANGED


@pytest.mark.parametrize("crane", [False, True])
def test_the_users_own_workshop_stays_and_gets_a_crane(sc, crane):
    """Row 4 (Q1)."""
    BG, _j, _l, MC, _d, MW, SB = _m()
    ws = W.rectangle(26, 16, eaves=9.0)
    for k, (x, y) in list(ws.nodes.items()):
        ws.nodes[k] = (x - 13, y - 8)
    MW.new_from(sc, ws)
    if crane:
        MC.add(sc, "r1", capacity_t=3.2)
    text = MW.state(sc).workshop
    sc.fresing.background = KIND
    now = MW.get(sc)
    assert core.record(now) is None and not BG.ours(sc) and BG.line(sc) == BG.OWN and len(MC.roots(sc)) == 1
    assert now.cranes[0]["cranes"][0]["capacity_t"] == (3.2 if crane else 10.0)
    assert (MW.state(sc).workshop == text) == crane and len(sc.fresing.lead_motions) == (0 if crane else 1)
    kinds = {ob[SB.TAG]: len(ob.data.vertices) for ob in SB._objects(sc)}
    assert kinds["contents"] > 0 and kinds["yard"] == 0
    assert not any(k in ob for ob in MW.objects(sc).values() for k in ("fr_hall_c", "fr_hall_v"))
    sc.fresing.background = "COLOR"
    assert MW.has_workshop(sc) and len(MC.roots(sc)) == 1                    # it is his: it stays


def test_a_workshop_too_small_for_a_crane_stays_as_it_is(sc):
    _bg, _j, _l, MC, _d, MW, _s = _m()
    MW.new_from(sc, W.rectangle(5, 4, eaves=2.6))
    ws = MW.copy(sc)
    for k, (x, y) in list(ws.nodes.items()):
        ws.nodes[k] = (x - 2.5, y - 1.5)
    MW.new_from(sc, ws)
    text = MW.state(sc).workshop
    sc.fresing.background = KIND
    assert MW.state(sc).workshop == text and not MC.roots(sc)


def test_fit_makes_an_untouched_hall_again_round_the_new_box(sc):
    """Row 5 (Q6): the crane, its joints and an unchanged Lift and move go along; the floor gap too."""
    BG, _j, _l, MC, _d, MW, SB = _m()
    s = sc.fresing
    s.background = KIND
    croot, names = MC.roots(sc)["k1"], {j.name for j in s.joints}
    r = MW.machine_roots(sc)[0]
    r.scale = (4.0, 4.0, 2.0)
    bpy.context.view_layer.update()
    assert bpy.ops.fresing.env_place() == {"FINISHED"}
    lo, hi = SB._model_box(sc)
    ws = MW.get(sc)
    assert core.touched(ws) is False and W.room_level(ws, "r1") == pytest.approx(lo[2], abs=1e-5)
    assert max(p[0] for p in ws.nodes.values()) - min(p[0] for p in ws.nodes.values()) == pytest.approx(36.0)
    assert MC.roots(sc)["k1"] == croot and names <= {j.name for j in s.joints} and len(s.lead_motions) == 1
    root = SB.root_object()
    bpy.context.view_layer.update()
    want = MC.lift_points(sc, "k1")
    from fresing_render.blender import workshop_crane as WC
    rows = WC.lift_rows(sc, croot, want[0], want[1], clear=0.0)
    assert [x.v1 for x in s.lead_motions[0].rows] == pytest.approx([x.v1 for x in rows], abs=1e-4)
    s.floor_offset = 0.2
    assert W.room_level(MW.get(sc), "r1") == pytest.approx(lo[2] - 0.2, abs=1e-5) == pytest.approx(root.location.z, abs=1e-5)
    # a Lift and move the user changed is kept, and no second one is made
    s.lead_motions[0].seconds = 20.0
    s.floor_offset = 0.0
    assert [lm.seconds for lm in s.lead_motions] == [20.0]


def test_making_a_workshop_on_the_simple_page_replaces_it(sc):
    """Row 6."""
    BG, _j, _l, MC, _d, MW, _s = _m()
    from fresing_render.blender import maker_simple
    sc.fresing.background = KIND
    maker_simple.make(sc, 18.0, 12.0, 6.0)
    ws = MW.get(sc)
    assert sc.fresing.background == "COLOR" and core.record(ws) is None and not MC.roots(sc) and not BG.on(sc)


def test_removing_the_workshop_in_the_maker_takes_the_background_off(sc):
    _bg, _j, _l, MC, _d, MW, SB = _m()
    sc.fresing.background = KIND
    assert bpy.ops.fresing.ws_remove() == {"FINISHED"}
    assert sc.fresing.background == "COLOR" and not MW.has_workshop(sc) and not MC.roots(sc) and not SB._objects(sc)


def test_a_hall_whose_crane_an_animation_uses_stays(sc):
    BG, _j, _l, MC, _d, MW, _s = _m()
    s = sc.fresing
    s.background = KIND
    a = s.animations[0] if len(s.animations) else s.animations.add()
    a.name = a.name or "Crane at work"
    b = a.blocks.add()
    b.kind, b.lead = "LEAD", s.lead_motions[0].name
    assert BG.in_use(sc) == a.name
    s.background = "COLOR"
    assert MW.has_workshop(sc) and len(MC.roots(sc)) == 1
    s.background = KIND                                                      # untouched: it goes with the background again
    assert BG.ours(sc) and len(s.lead_motions) == 1
    a.blocks.remove(0)
    s.background = "COLOR"
    assert not MW.has_workshop(sc)


def test_show_in_the_view(sc):
    BG, _j, _l, MC, _d, MW, _s = _m()
    s = sc.fresing
    s.background = KIND
    s.env_show_in_view = False
    cols = BG._collections(sc)
    assert len(cols) == 3 and all(c.hide_viewport and not c.hide_render for c in cols)
    s.floor_offset = 0.1                                                     # made again while it is off
    assert all(c.hide_viewport for c in BG._collections(sc)) and core.touched(MW.get(sc)) is False
    assert MC.roots(sc)["k1"].matrix_basis.translation.z == pytest.approx(-1.0, abs=1e-4)
    s.env_show_in_view = True
    assert not any(c.hide_viewport for c in BG._collections(sc))


def test_the_machine_placed_in_it_keeps_the_floor_under_it(sc):
    """0630b takes a building with the machine to level 0; this hall's floor lies at the machine's lowest point."""
    _bg, _j, _l, _c, _d, MW, _s = _m()
    from fresing_render.blender import maker_site
    sc.fresing.background = KIND
    assert maker_site.machine_placed(sc) == "" and W.room_level(MW.get(sc), "r1") == pytest.approx(-0.9, abs=1e-4)


def test_a_factory_hall_round_the_crane_example_is_the_machines(sc, tmp_path):
    """F3: today's halls measured the workshop's crane and doors as the machine."""
    _bg, _j, _l, MC, _d, MW, SB = _m()
    MC.set_up_test(sc, str(tmp_path))
    assert len(MC.roots(sc)) == 1
    bpy.context.view_layer.update()
    co = np.concatenate([np.array([ob.matrix_world @ v.co for v in ob.data.vertices]) for r in MW.machine_roots(sc)
                         for ob in r.children_recursive if ob.type == "MESH" and len(ob.data.vertices)])
    box = (co.min(axis=0), co.max(axis=0))                                   # the machine's own parts, nothing else
    assert np.allclose(SB._model_box(sc), box, atol=1e-3)
    sc.fresing.background = "FACTORY"
    root = SB.root_object()
    assert np.allclose((root["fr_min"], root["fr_max"]), box, atol=1e-3)
    assert [m[0] for m in SB._models_key(sc)] == [r.name for r in MW.machine_roots(sc)]


def test_a_look_picked_in_the_maker_is_cut_too(sc):
    BG, _j, _l, _c, _d, MW, _s = _m()
    from fresing_render.blender import maker_looks
    sc.fresing.background = KIND

    def bare():
        return [m.name for ob in cut for m in ob.data.materials if m and VIEW.GROUP not in m.node_tree.nodes]
    from fresing_render.blender import bg_workshop_view as VIEW
    cut = [ob for ob in bpy.data.objects if any(ob.get(VIEW.V, ())) and ob.type == "MESH"]
    assert len(cut) > 15 and bare() == []
    maker_looks.set_weather(sc, "old")
    assert bare() == [] and core.touched(MW.get(sc)) is False


def test_saved_reopened_and_updated_to_a_new_revision(sc, tmp_path):
    """Row 5: a model update fits an untouched hall again; after a save and a reopen it still goes with its background."""
    BG, _j, _l, MC, _d, MW, SB = _m()
    from fresing_render.blender import workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    workspaces.use_all(scene)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_crane_a.step"), quality="draft") == {"FINISHED"}
    scene.fresing.background = KIND
    path = str(tmp_path / "hall.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    assert BG.ours(scene) and core.touched(MW.get(scene)) is False
    root, = MW.machine_roots(scene)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_crane_b.step"), quality="draft",
                                       update_root=root.name) == {"FINISHED"}
    assert BG.ours(scene) and core.touched(MW.get(scene)) is False and list(MC.roots(scene)) == ["k1"]
    lo, hi = SB._model_box(scene)
    rec = core.record(MW.get(scene))
    assert np.allclose(rec["box"], (lo, hi), atol=2e-3) and W.room_level(MW.get(scene), "r1") == pytest.approx(lo[2], abs=1e-3)
    scene.fresing.background = "COLOR"
    assert not MW.has_workshop(scene) and not MC.roots(scene)


def test_the_hall_is_lit_by_the_sky_and_the_panel_says_what_it_is(sc):
    """Task 0639c: the sky shows through the open door; Floor and the panel's line."""
    from fresing_render.blender import ui, web3d_env
    from fresing_render.core import shot_rules
    BG, _j, _lm, _MC, _MD, MW, _SB = _m()
    s = sc.fresing
    s.background = KIND
    assert any(n.type == "TEX_SKY" for n in sc.world.node_tree.nodes)
    assert ui.effective_lighting(s) == "SKY" and web3d_env.light_kind(s) == "SKY"
    assert shot_rules.looks_of(KIND) == shot_rules.SKY_LOOKS
    s.env_floor = "CLEAN"
    assert MW.get(sc).weather == "new" and BG.line(sc).startswith("A ")
    s.env_floor = "USED"
    assert MW.get(sc).weather == "used"


# ------------------------------------------------------------------------------------------ Size (task 0639d)

def _names(sc):
    """What stands: the workshop's, the crane's and the doors' joints, lead motions, collections."""
    _bg, _j, _l, MC, _d, MW, SB = _m()
    return (sorted(MW.objects(sc)), len(MC.roots(sc)), sorted(j.name for j in sc.fresing.joints),
            [lm.name for lm in sc.fresing.lead_motions], sorted(c.name for c in bpy.data.collections),
            sorted(ob[SB.TAG] for ob in SB._objects(sc)))


def test_size_there_and_back_leaves_nothing_behind(sc):
    BG, joints, _l, MC, _d, MW, SB = _m()
    s = sc.fresing
    was = _counts(sc)
    at = [np.array(r.matrix_world) for r in MW.machine_roots(sc)]
    assert s.env_workshop_size == "HALL"                                     # the start
    s.background = KIND
    hall, n = _names(sc), len(bpy.data.objects)
    for _ in range(2):
        s.env_workshop_size = "SMALL"
        assert BG.check_test(sc).startswith("small workshop") and core.touched(MW.get(sc)) is False and BG.ours(sc)
        assert "2 t light crane" in BG.line(sc) and MW.checked(sc) == []
        assert W.room_level(MW.get(sc), "r1") == pytest.approx(-0.9, abs=1e-4)
        assert not [j.name for j in s.joints if j.motion is None] and len(s.lead_motions) == 1
        s.env_workshop_size = "HALL"
        assert all(joints.get_value(_d.joint(sc, o.id)) == pytest.approx(0.0, abs=1e-5) for o in MW.get(sc).openings
                   if o.kind != "window" and o.wall != core.END_WALL)
        assert BG.check_test(sc).startswith("hall") and _names(sc) == hall and len(bpy.data.objects) == n
    s.env_workshop_size = "SMALL"
    assert all(np.allclose(a, np.array(r.matrix_world)) for a, r in zip(at, MW.machine_roots(sc)))
    s.background = "COLOR"
    now = _counts(sc)
    assert not MW.has_workshop(sc) and not MC.roots(sc) and not SB._objects(sc) and now[:2] == was[:2] and now[2] <= was[2] + 2


def test_a_machine_too_big_for_the_small_workshop_gets_the_hall_and_the_words(sc):
    from fresing_render.core import bg_workshop_small as small
    BG, _j, _l, _MC, _d, MW, _SB = _m()
    s = sc.fresing
    s.env_workshop_size, s.background = "SMALL", KIND
    MW.machine_roots(sc)[0].scale = (3.0, 3.0, 1.4)
    bpy.context.view_layer.update()
    assert bpy.ops.fresing.env_place() == {"FINISHED"}
    assert core.record(MW.get(sc))["size"] == "HALL" and s.env_workshop_size == "SMALL"          # the row stays
    assert BG.line(sc).startswith(small.NEEDS_HALL) and "crane." in BG.line(sc)


def test_a_small_workshop_changed_in_the_maker_stays(sc):
    BG, _j, _l, _MC, _d, MW, _SB = _m()
    s = sc.fresing
    s.env_workshop_size, s.background = "SMALL", KIND
    MW.set_room(sc, "r1", eaves=4.9)
    text = MW.state(sc).workshop
    s.env_workshop_size = "HALL"
    assert MW.state(sc).workshop == text and BG.line(sc) == BG.CHANGED


def test_the_small_workshops_door_wall_is_never_cut(sc):
    BG, _j, _l, _MC, _d, MW, _SB = _m()
    s = sc.fresing
    s.env_workshop_size, s.background = "SMALL", KIND
    from fresing_render.blender import bg_workshop_view as VIEW
    cut = {ob.name for ob in bpy.data.objects if any(ob.get(VIEW.V, ()))}
    obs = MW.objects(sc)
    assert obs["wall wAB"].name in cut and obs["wall wBC"].name in cut and obs["wall wDA"].name not in cut
    s.env_workshop_size = "HALL"                                             # the hall's end wall is cut, as before
    assert MW.objects(sc)["wall wDA"].name in {ob.name for ob in bpy.data.objects if any(ob.get(VIEW.V, ()))}


def test_the_size_is_kept_in_a_project_and_a_saved_scene(sc, tmp_path):
    import json

    from fresing_render.blender import states
    BG, _j, _l, _MC, _d, MW, _SB = _m()
    s = sc.fresing
    s.env_workshop_size, s.background = "SMALL", KIND
    assert json.loads(states.settings_json(s, ("background",)))["env_workshop_size"] == "SMALL"
    text = MW.state(sc).workshop
    path = str(tmp_path / "small.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert sc.fresing.env_workshop_size == "SMALL" and MW.state(sc).workshop == text and BG.ours(sc)
    sc.fresing.background = "COLOR"
    assert "env_workshop_size" not in json.loads(states.settings_json(sc.fresing, ("background",)))
