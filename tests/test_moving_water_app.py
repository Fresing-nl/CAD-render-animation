"""Task 0862b: "Moves the water" in the app (``blender/moving_water.py``): the tick, the film, what makes it be worked out
again, what is saved. The real undo stack: ``moving_water_undo_child.py`` in a real Blender (skipped where there is none)."""

from __future__ import annotations

import json
import math
import os
import re
import subprocess

import numpy as np
import pytest

pytest.importorskip("bpy")

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
BLENDER = os.path.expanduser("~/blender-5.2.3/blender-5.2.3-linux-x64/blender")


@pytest.fixture(scope="module")
def blender_app():
    import fresing_render
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def site(blender_app):
    """The test river with a pile in it, 24 pictures, nothing ticked. (scene, pile)"""
    import bpy

    from fresing_render.blender import maker_terrain as MT
    from fresing_render.blender import maker_water as WA
    from fresing_render.blender import moving_water as MW
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MW.forget()
    scene = bpy.context.scene
    MT.set_up_test(scene)
    WA.set_up_test(scene)
    scene.frame_start, scene.frame_end = 1, 24
    yield scene, thing("Pile", (-1.0, 22.1, 0.0))
    MW.forget()


def thing(name, at, r=0.4, h=5.0, kind="cylinder"):
    import bpy
    if kind == "cylinder":
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=at, vertices=24)
    else:
        bpy.ops.mesh.primitive_cube_add(size=2 * r, location=at)
    ob = bpy.context.object
    ob.name = name
    return ob


def tick(*obs):
    import bpy
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    assert bpy.ops.fresing.moving_water_tick() == {"FINISHED"}


def ready(scene):
    from fresing_render.blender import moving_water as MW
    MW.prepare(scene)
    return MW.runtime(scene)


def sheet(scene, bid="river 1"):
    from fresing_render.blender import moving_water as MW
    ob = MW.objects(scene).get(bid)
    if ob is None or not len(ob.data.vertices):
        return None
    co = np.empty(len(ob.data.vertices) * 3, np.float32)
    ob.data.attributes["position"].data.foreach_get("vector", co)
    return co.reshape(-1, 3)


def move(ob, to, f0=1, f1=24):
    ob.keyframe_insert("location", frame=f0)
    ob.location = to
    ob.keyframe_insert("location", frame=f1)


def test_the_tick_names_the_water_and_the_river_meets_it(site):
    from fresing_render.blender import maker_water as WA
    from fresing_render.blender import moving_water as MW
    from fresing_render.blender import moving_water_bench as B
    scene, pile = site
    whole = len(WA.objects(scene)["river 1"].data.polygons)
    assert MW.words_for(scene, pile)[0] == "Stands in River 1: the water does not move round it"
    assert MW.words_for(scene, pile)[2], "a remark, grey"
    tick(pile)
    assert MW.words_for(scene, pile)[:2] == ("Moves River 1", "CHECKMARK")
    rt = ready(scene)
    for f in (1, 24, 7):
        scene.frame_set(f)
        gap, n = B.edge_gap(scene)
        assert n > 100 and gap < 0.05, f"{gap} mm at the edge of picture {f}"
        assert B.moved(rt.areas[0]) > 0.05
    assert len(WA.objects(scene)["river 1"].data.polygons) < whole
    tick(pile)
    assert not MW.objects(scene) and len(WA.objects(scene)["river 1"].data.polygons) == whole
    assert MW.words_for(scene, pile)[0].startswith("Stands in River 1")


def test_beside_the_water_and_without_faces_says_so_and_never_fails(site):
    import bpy

    from fresing_render.blender import moving_water as MW
    scene, _pile = site
    dry = thing("Dry", (-1.0, 0.0, 0.0))
    tick(dry)
    text, icon, _ = MW.words_for(scene, dry)
    assert "reaches no water" in text and icon == "ERROR"
    bare = bpy.data.objects.new("Bare", bpy.data.meshes.new("Bare"))
    scene.collection.objects.link(bare)
    bare.location = (-1.0, 22.1, 0.0)
    line = bpy.data.objects.new("Line", bpy.data.meshes.new("Line"))
    line.data.from_pydata([(0, 0, -1), (0, 0, 1)], [(0, 1)], [])
    scene.collection.objects.link(line)
    line.location = (-1.0, 22.1, 0.0)
    bpy.context.view_layer.update()
    tick(bare)
    assert "no surface" in MW.words_for(scene, bare)[0]
    tick(line)
    assert "no surface" in MW.words_for(scene, line)[0]
    ready(scene)


def test_a_jump_shows_what_playing_shows(site):
    scene, pile = site
    move(pile, (3.0, 22.4, 0.0))
    tick(pile)
    ready(scene)
    played = {}
    for f in range(1, 25):
        scene.frame_set(f)
        played[f] = sheet(scene)
    for f in (24, 3, 17, 1, 9):
        scene.frame_set(f)
        assert np.array_equal(sheet(scene), played[f]), f
    assert np.abs(played[24] - played[1]).max() > 0.02


def test_a_changed_movement_keeps_what_came_before_it(site):
    from fresing_render.blender import moving_water as MW
    scene, pile = site
    pile.keyframe_insert("location", frame=1)
    move(pile, (2.0, 22.3, 0.0), 12, 24)
    tick(pile)
    rt = ready(scene)
    for f in range(1, 25):
        scene.frame_set(f)
    a = rt.areas[0]
    assert a.reach == 24
    old = sheet(scene)
    from fresing_render.blender import machining
    fc = next(fc for fc in machining._fcurves(pile) if fc.data_path == "location" and fc.array_index == 0)
    fc.keyframe_points[-1].co[1] = 1.5
    fc.update()
    MW.plan(scene, read=True)
    assert MW.runtime(scene).areas[0] is a, "the window was laid again"
    assert 11 <= a.reach < 24, a.reach
    scene.frame_set(24)
    assert not np.array_equal(sheet(scene), old)


def test_the_same_again_after_nothing_changed_costs_nothing(site):
    from fresing_render.blender import moving_water as MW
    scene, pile = site
    move(pile, (2.0, 22.3, 0.0))
    tick(pile)
    ready(scene)
    for f in range(1, 25):
        scene.frame_set(f)
    laid, reads = MW.STATS["laid"], MW.STATS["reads"]
    pile.name = "Another name"
    MW.plan(scene, read=True)
    a = MW.runtime(scene).areas[0]
    assert (MW.STATS["laid"], MW.STATS["reads"], a.reach) == (laid, reads, 24)
    assert MW.ticked(scene, pile) is pile


def test_hidden_and_faded_parts_move_no_water(site):
    from fresing_render.blender import fade
    from fresing_render.blender import moving_water as MW
    from fresing_render.blender import moving_water_bench as B
    scene, pile = site
    tick(pile)
    ready(scene)
    scene.frame_set(20)
    assert B.moved(MW.runtime(scene).areas[0]) > 0.05
    pile.hide_render = True
    rt = ready(scene)
    assert not rt.areas, "a hidden part moves water"
    pile.hide_render = False
    pile.keyframe_insert("hide_render", frame=1)
    pile.hide_render = True
    pile.keyframe_insert("hide_render", frame=10)
    rt = ready(scene)
    p = rt.parts[0]
    assert p.at(0) is not None and p.at(8) is not None and p.at(9) is None and p.at(23) is None
    pile.animation_data_clear()
    pile.hide_render = False
    pile[fade.FADE] = 1.0
    assert not ready(scene).areas
    pile[fade.XRAY] = 1.0                                        # (to X-ray: it is still there)
    assert ready(scene).areas


def test_a_part_with_modifiers_moves_the_water_as_it_is_drawn(site):
    scene, _pile = site
    small = thing("Small", (-1.0, 22.1, 0.0), r=0.1)
    m = small.modifiers.new("Thick", "SOLIDIFY")
    m.thickness, m.offset = 0.6, 1.0
    tick(small)
    rt = ready(scene)
    p = rt.parts[0]
    assert p.hi[0] > 0.4, "only the thin shape was read"


def test_moved_by_hand_without_a_key(site):
    import bpy

    from fresing_render.blender import moving_water as MW
    from fresing_render.blender import moving_water_bench as B
    scene, pile = site
    tick(pile)
    rt = ready(scene)
    before = sheet(scene)
    pile.location.x += 0.5
    bpy.context.view_layer.update()
    rt.now, rt.mode = None, "live"
    for _ in range(5):
        assert MW._live(scene, rt) is not None
    assert not np.array_equal(sheet(scene), before)
    pile.location.x += 14.0                                      # out of the window: another one is laid on the way
    bpy.context.view_layer.update()
    laid = MW.STATS["laid"]
    MW._live(scene, rt)
    assert MW.STATS["laid"] == laid + 1 and rt.areas[0].rect[0] < pile.location.x < rt.areas[0].rect[2]
    assert B.edge_gap(scene)[0] < 0.05
    rt.calm_at -= 100.0
    assert MW._live(scene, rt) is None
    ready(scene)
    assert rt.areas[0].film is not None


def test_two_waters_two_windows_and_the_memory_limit(site, monkeypatch):
    from fresing_render.blender import moving_water as MW
    from fresing_render.blender import moving_water_bench as B
    monkeypatch.setattr(MW, "KEEP_MB", 6.0)
    scene, pile = site
    far = thing("Far", (25.0, 25.3, 0.0))
    pond = thing("Block", (-30.0, -31.0, 0.0), kind="cube", r=0.8)
    pond.location.z = MW.maker_water.water(scene).body("pond 1").level
    tick(pile, far, pond)
    rt = ready(scene)
    assert sorted(a.win.body for a in rt.areas) == ["pond 1", "river 1", "river 1"]
    for f in range(1, 25):
        scene.frame_set(f)
    assert sum(a.film.size_mb() for a in rt.areas) <= 6.5, [a.film.size_mb() for a in rt.areas]
    assert B.edge_gap(scene)[0] < 0.05
    late = sheet(scene)
    scene.frame_set(2)
    scene.frame_set(24)
    assert np.array_equal(sheet(scene), late), "a picture that was thrown away came back different"


def test_only_choices_are_saved_and_a_render_works_out_the_same(site, tmp_path):
    import bpy

    from fresing_render.blender import maker_water as WA
    from fresing_render.blender import moving_water as MW
    scene, pile = site
    move(pile, (1.5, 22.3, 0.0))
    tick(pile)
    ready(scene)
    scene.frame_set(20)
    seen, cut = sheet(scene), len(WA.objects(scene)["river 1"].data.polygons)
    path = str(tmp_path / "w.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    assert np.array_equal(sheet(scene), seen), "a save takes the water away"
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    assert sheet(scene) is None and not len(MW.objects(scene)["spray"].data.vertices)
    laid = json.loads(scene.fresing.moving_water.laid)
    assert laid["rects"][0][0] == "river 1" and laid["card"] is False
    scene.frame_set(1)
    ready(scene)                                                  # (a render: straight to its first picture)
    scene.frame_set(20)
    assert np.array_equal(sheet(scene), seen), "the render shows other water than the view"
    assert len(WA.objects(scene)["river 1"].data.polygons) == cut


def test_the_river_edited_later(site):
    from fresing_render.blender import moving_water as MW
    from fresing_render.blender import moving_water_bench as B
    from fresing_render.blender import ops_maker_water as OW
    scene, pile = site
    tick(pile)
    ready(scene)
    scene.frame_set(5)
    OW.change(scene, "river 1", width=6.5)
    assert sheet(scene) is None, "the old water over the new river"
    rt = ready(scene)
    assert rt.areas[0].body is MW.maker_water.water(scene).body("river 1")
    assert B.edge_gap(scene)[0] < 0.05
    OW.remove(scene, "river 1")
    rt = ready(scene)
    assert not rt.areas and "reaches no water" in MW.words_for(scene, pile)[0]


def test_ground_first_then_water(site, monkeypatch):
    """0861's place: the ground of a frame is asked before that frame's water, every frame once and in order."""
    from fresing_render.blender import moving_water as MW
    scene, pile = site
    asked = []

    class Bed:
        def __init__(self, patch):
            self.b = np.array(patch.B, np.float32)

        def ground(self, frame):
            asked.append(frame)
            return self.b

        def cloud(self, frame):
            return None

    monkeypatch.setattr(MW, "BEDS", [lambda scene, patch: Bed(patch)])
    tick(pile)
    ready(scene)
    for f in range(1, 8):
        scene.frame_set(f)
    got = [f for f in asked if f is not None and f >= 1]
    assert [f for i, f in enumerate(got) if f not in got[:i]] == list(range(1, 8))
    MW.ground_changed(scene, 4)
    assert MW.runtime(scene).areas[0].reach == 3


def test_ticks_and_sub_assemblies(site):
    import bpy

    from fresing_render.blender import moving_water as MW
    scene, pile = site
    top = bpy.data.objects.new("Frame", None)
    scene.collection.objects.link(top)
    leg = thing("Leg", (1.0, 22.3, 0.0))
    for o in (pile, leg):
        o.parent = top
    bpy.context.view_layer.update()
    MW.add(scene, [pile])
    assert MW.nodes(scene) == [pile]
    MW.add(scene, [top, leg])
    assert top in MW.nodes(scene) and leg not in MW.nodes(scene)
    assert MW.ticked(scene, leg) is top
    rt = ready(scene)
    assert {p.ob.name for p in rt.parts} == {"Pile", "Leg"}
    assert MW.words_for(scene, leg)[0] == "Moves River 1 (with 'Frame')"
    MW.remove(scene, [leg])
    assert MW.nodes(scene) == [pile]


def test_a_new_part_after_a_model_update_keeps_the_tick(site):
    from fresing_render.blender import moving_water as MW
    scene, pile = site
    tick(pile)
    new = thing("Pile B", (-1.0, 22.1, 0.0))
    MW.carry_over(scene, pile, new)
    assert MW.nodes(scene) == [new] and MW.names_in(scene, {"Pile B"}) == [new]


def test_every_edit_is_noticed_and_a_frame_alone_is_not(site):
    """Found by the independent tester: places alone do not say that a movement, a shape or the film's range changed."""
    import bpy

    from fresing_render.blender import moving_water as MW
    scene, pile = site
    lead = bpy.data.objects.new("Leader", None)
    scene.collection.objects.link(lead)
    for x, f in ((0.0, 1), (3.0, 24)):
        lead.location.x = x
        lead.keyframe_insert("location", index=0, frame=f)
    c = pile.constraints.new("COPY_LOCATION")
    c.target, c.use_offset = lead, True
    m = pile.modifiers.new("Row", "ARRAY")
    m.count = 1
    d = lead.driver_add("scale", 0).driver
    d.expression = "1.0"
    tick(pile)
    MW.plan(scene, read=True)
    rt = MW.runtime(scene)
    for f in (7, 24, 1):                                # another picture is no edit
        scene.frame_set(f)
        assert not MW._changed(scene, rt), f

    def edit(what, do):
        do()
        bpy.context.view_layer.update()
        assert MW._changed(scene, rt), what
        MW.plan(scene, read=True)
        assert not MW._changed(scene, rt), what

    edit("a constraint's setting", lambda: setattr(c, "invert_x", True))
    edit("a modifier's setting", lambda: setattr(m, "count", 2))
    edit("a mesh", lambda: pile.data.vertices[0].co.__setitem__(2, 3.0))
    edit("a channel without keys", lambda: setattr(lead, "location", (lead.location.x, 0.5, 0.0)))
    edit("a driver", lambda: setattr(d, "expression", "1.5"))
    edit("the film's range", lambda: setattr(scene, "frame_end", 30))
    edit("hidden in renders by its collection", lambda: hide_collection(scene, pile))
    assert not rt.areas, "a part no render shows moves no water"


def hide_collection(scene, ob):
    import bpy
    c = bpy.data.collections.new("Hidden")
    scene.collection.children.link(c)
    c.objects.link(ob)
    scene.collection.objects.unlink(ob)
    c.hide_render = True


def test_a_shape_that_changes_is_the_same_from_every_frame(site):
    from fresing_render.blender import moving_water as MW
    scene, pile = site
    m = pile.modifiers.new("Row", "ARRAY")
    m.use_relative_offset, m.use_constant_offset = False, True
    m.constant_offset_displace = (0.0, 0.0, 2.0)
    for n, f in ((1, 1), (3, 24)):
        m.count = n
        m.keyframe_insert("count", frame=f)
    tick(pile)
    got = []
    for f in (1, 24, 12):
        MW.forget()
        scene.frame_set(f)
        MW.plan(scene, read=True)
        rt = MW.runtime(scene)
        assert scene.frame_current == f, "the frame is put back"
        got.append((len(rt.parts[0].thing.V) if hasattr(rt.parts[0].thing, "V") else rt.parts[0].hi[2], rt.areas[0].rect))
        assert any("changes its shape" in t for t in rt.left)
        assert not MW._changed(scene, rt)
    assert got[0] == got[1] == got[2]


def test_the_graphics_are_not_started_where_that_stops_blender(site, monkeypatch):
    """A project made with a card, rendered on a Windows PC without one: ``gpu.init`` crashes Blender there – not called."""
    import gpu

    from fresing_render.blender import moving_water as MW
    from fresing_render.blender import moving_water_gpu as G
    from fresing_render.blender import render
    scene, pile = site
    called = []
    monkeypatch.setattr(gpu, "init", lambda: called.append(1), raising=False)
    monkeypatch.setattr(render, "cycles_devices", lambda *a, **k: [])
    monkeypatch.setattr("sys.platform", "win32")
    assert G.start() == (False, "no graphics card and no window in this run") and not called
    tick(pile)
    MW.forget()
    scene.fresing.moving_water.laid = json.dumps({"card": True})
    MW.plan(scene, read=True)
    assert MW.runtime(scene).areas and not MW.runtime(scene).card and not called
    assert any("graphics card cannot be used here" in t for t in MW.runtime(scene).left)


def test_a_film_from_picture_0_and_one_of_one_picture(site):
    from fresing_render.blender import moving_water as MW
    scene, pile = site
    for x, f in ((-1.0, 0), (1.0, 10)):
        pile.location.x = x
        pile.keyframe_insert("location", index=0, frame=f)
    tick(pile)
    for a, b in ((0, 4), (3, 3)):
        scene.frame_start, scene.frame_end = a, b
        scene.frame_set(b)
        MW.prepare(scene)
        rt = MW.runtime(scene)
        assert rt.areas[0].at == b and (rt.first, rt.last) == (a, b)
        assert abs(rt.parts[0].at(b - a)[0, 3] - pile.matrix_world.translation.x) < 1e-4


def test_the_test_scene_builds_and_moves(blender_app):
    """The tour's and the PC check's scene: built as a user builds it, a wheel that is known as one, its own check."""
    import bpy

    from fresing_render.blender import animation, moving_water as MW, moving_water_bench as B
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MW.forget()
    scene = bpy.context.scene
    d = B.set_up(scene)
    info = animation.bake(scene, d["anim"])
    assert info["warnings"] == [] and info["frames"] > 100
    rt = MW.runtime(scene)
    wheels = [p.thing for p in rt.parts if p.thing.wheel]
    assert wheels and math.isclose(max(w.wheel for w in wheels), B.R, rel_tol=0.03)
    assert len(rt.areas) == 1
    said = B.check(scene)
    assert "mm at the edge" in said
    animation.clear_keys(scene)
    assert MW.runtime(scene).dirty
    MW.forget()


def test_nothing_ticked_costs_nothing(blender_app):
    import bpy

    from fresing_render.blender import moving_water as MW
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MW.forget()
    scene = bpy.context.scene
    for f in range(5):
        scene.frame_set(f)
    MW.prepare(scene)
    MW.sync(scene)
    MW.soon(scene)
    assert not MW._RT


def test_real_undo_redo_save_and_open_in_a_real_blender(tmp_path):
    if not os.path.isfile(BLENDER):
        pytest.skip("no real Blender here")
    manifold = pytest.importorskip("manifold3d")
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python", os.path.join(HERE, "moving_water_undo_child.py"),
                        "--", REPO, str(tmp_path), os.path.dirname(manifold.__file__)
                        if os.path.basename(manifold.__file__).startswith("manifold3d")
                        else os.path.dirname(os.path.dirname(manifold.__file__))],
                       capture_output=True, text=True, timeout=400)
    out = r.stdout + r.stderr
    done = re.search(r"^DONE (\d+) ?(.*)$", out, re.M)
    assert done is not None, out[-3000:]
    checks = re.findall(r"^CHECK (\S+) (ok|FAIL.*)$", out, re.M)
    assert len(checks) >= 9, out[-3000:]
    assert done.group(1) == "0" and all(c[1] == "ok" for c in checks), (checks, out[-3000:])
