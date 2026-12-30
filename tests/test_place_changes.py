"""Task 1025. Work on the old square is still the user's until the new one is accepted."""

import json

import bpy

from fresing_render.blender import make_place as MP, maker_roads, maker_site, maker_terrain
from fresing_render.blender import maker_workshop as MW, ops_real_place as OP
from test_make_place import app, scene  # noqa: F401


def finish(j):
    j._thread.join(60)
    assert not j._thread.is_alive()
    while j.running:
        MP.step(j, 1)
    return j.state


def village():
    sc = scene()
    # A few houses keep a move's floor wear map small.
    k = OP.test_kept(130)
    near = sorted(k.map.of("building"), key=lambda b: sum((v - c) ** 2 for v, c in zip(b.rings[0].mean(axis=0), OP.TEST_AT)))
    ids = {b.id for b in near[:6]}
    k.map.things = [t for t in k.map.things if t.kind != "building" or t.id in ids]
    OP.state(sc).update(kept=k, looked=True)
    OP.set_square(sc, k.square)
    MP.make_now(sc, k.make, k.square, OP.country(sc))
    assert not OP.replaces(sc)
    return sc


def test_edits_between_press_and_switch_even_after_agreeing_to_the_same_count():
    sc = village()
    b = maker_site.buildings(sc)[0]
    maker_site.move(sc, b.id, 2, 0)
    assert OP.replaces(sc) == ["1 building"]
    assert OP.make(sc) is None
    j = OP.make(sc, sure=True)
    maker_site.move(sc, b.id, 3, 0)
    old = MW.state(sc).workshop
    assert finish(j) == "waiting"
    assert MP.busy() and not j.switched and MP._builders() and any("building" in x for x in j.waiting)
    assert MW.state(sc).workshop == old
    assert OP.make(sc, sure=True) is j
    assert finish(j) == "done" and not MP._builders()
    assert not OP.replaces(sc)


def test_late_deletion_cancel_and_the_old_scene_survives():
    sc = village()
    j = OP.make(sc)
    wall = MW.objects(sc)["wall w1"]
    bpy.data.objects.remove(wall, do_unlink=True)
    assert finish(j) == "waiting"
    assert MP.cancel() and not MP._builders()
    assert "wall w1" not in MW.objects(sc) and OP.replaces(sc)
    assert OP.make(sc) is None
    assert bpy.ops.fresing.place_show_changes() == {"FINISHED"}
    assert len(OP.state(sc)["marks"]) == 1
    # Another deletion before the answer must not inherit the first approval.
    bpy.data.objects.remove(MW.objects(sc)["wall w2"], do_unlink=True)
    assert OP.make(sc, sure=True) is None
    assert "2 changed parts" in OP.state(sc)["sure"]


def test_replacement_drops_both_picks_and_undo_and_redo_cannot_retarget_them():
    sc = village()
    mk = MW.state(sc)
    mk.site_pick, mk.pick = maker_site.buildings(sc)[0].stamp_id, "wall w1"
    bpy.ops.ed.undo_push(message="Before replacing")
    assert finish(OP.make(sc)) == "done"
    assert not mk.pick and not mk.site_pick
    mk.site_pick, mk.pick = maker_site.buildings(sc)[0].stamp_id, "roof r1"
    bpy.ops.ed.undo_push(message="After replacing")
    bpy.ops.ed.undo()
    assert not MW.state(scene()).site_pick and not MW.state(scene()).pick
    bpy.ops.ed.redo()
    assert not MW.state(scene()).site_pick and not MW.state(scene()).pick


def test_one_face_or_a_slot_on_every_kind_of_piece(tmp_path):
    sc = village()
    red = bpy.data.materials.new("My red")
    parts = MW.objects(sc)
    objs = {"wall": parts["wall w1"], "roof": parts["roof r1"],
            "road": next(o for o in maker_roads.ribbons(sc) if o.data.polygons),
            "ground": maker_terrain.tiles(sc)[0]}
    for kind, ob in objs.items():
        me = ob.data
        face = me.polygons[0]
        old = face.material_index
        mat = me.materials[old]
        me.materials[old] = red
        assert f"1 {kind} colour" in OP.replaces(sc)
        me.materials[old] = mat
        assert not OP.replaces(sc)
        me.materials.append(red)
        face.material_index = len(me.materials) - 1
        assert f"1 {kind} colour" in OP.replaces(sc)
        face.material_index = old
        me.materials.pop()
    assert not OP.replaces(sc)
    names = [ob.name for ob in objs.values()]
    for ob in objs.values():
        ob.data.materials.append(red)
        ob.data.polygons[0].material_index = len(ob.data.materials) - 1
    assert OP.make(sc) is None
    assert bpy.ops.fresing.place_show_changes() == {"FINISHED"}
    path = str(tmp_path / "colours.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    # The first read after Undo must not give every tile the first tile's slots.
    maker_terrain.forget()
    maker_terrain.current(scene())
    for name in names:
        me = scene().objects[name].data
        assert me.materials[me.polygons[0].material_index].name == "My red", name
    assert all(f"1 {kind} colour" in OP.replaces(scene()) for kind in objs)


def test_user_objects_and_copies_are_kept():
    sc = village()
    wall = MW.objects(sc)["wall w1"]
    copy = wall.copy()
    MW.collection(sc).objects.link(copy)
    own = bpy.data.objects.new("My own", None)
    MW.collection(sc).objects.link(own)
    prop = bpy.data.objects.new("Tree house", None)
    prop["catalogue"] = 10
    maker_terrain.collection(sc).objects.link(prop)
    names = [ob.name for ob in (copy, own, prop)]
    assert OP.replaces(sc) == []
    assert finish(OP.make(sc)) == "done"
    assert all(name in sc.objects for name in names)
    assert MW.TAG not in copy and copy.data.polygons


def test_a_wall_edit_while_working_and_a_second_one_while_waiting():
    sc = village()
    j = OP.make(sc)
    wall = MW.objects(sc)["wall w1"]
    wall.hide_render = True
    assert finish(j) == "waiting"
    wall.name = "My wall"
    assert finish(OP.make(sc, sure=True)) == "waiting"
    assert bpy.ops.fresing.place_keep() == {"FINISHED"}
    assert not MP.busy() and not MP._builders() and wall.hide_render and wall.name == "My wall"


def test_wear_is_one_edit_and_a_hand_colour_still_counts():
    from fresing_render.blender import maker_looks
    sc = village()
    maker_looks.set_weather(sc, "old")
    assert OP.replaces(sc) == ["the age of the buildings"]
    me = MW.objects(sc)["wall w1"].data
    me.materials[me.polygons[0].material_index] = bpy.data.materials.new("A new colour")
    assert "1 wall colour" in OP.replaces(sc)
    bpy.data.objects.remove(MW.objects(sc)["wall w2"], do_unlink=True)
    assert "1 changed part" in OP.replaces(sc)


def test_tagged_extra_in_a_child_collection_and_fall_choices():
    """No dependency on the separate makers of gardens and bridges."""
    from fresing_render.blender import maker_falls, place_changes
    sc = scene()
    terrain = bpy.data.collections.new("Invented place")
    terrain[maker_terrain.COLL_TAG] = sc.name
    sc.collection.children.link(terrain)
    extras = bpy.data.collections.new("Other pieces")
    terrain.children.link(extras)
    me = bpy.data.meshes.new("Piece")
    me.from_pydata([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], [], [(0, 1, 2), (0, 2, 3)])
    ob = bpy.data.objects.new("A small extra", me)
    extras.objects.link(ob)
    ob["fr_test_piece"] = "piece 1"
    me.materials.append(bpy.data.materials.new("First"))
    me.materials.append(bpy.data.materials.new("Second"))
    before = place_changes.stamp(sc, {}, fresh=True)
    me.polygons[0].material_index = 1
    assert place_changes.changed(before, place_changes.stamp(sc, {}, fresh=False)) == ["1 extra colour"]
    me.polygons[1].material_index = 1
    assert place_changes.changed(before, place_changes.stamp(sc, {}, fresh=False)) == ["1 extra colour"]
    me.polygons[0].material_index = me.polygons[1].material_index = 0
    maker_falls._put(sc, [maker_falls.F.Choice("river 1", "waterfall")])
    fall = place_changes.stamp(sc, {}, fresh=False)
    assert "waterfalls or rapids" in place_changes.changed(before, fall)
    maker_falls._put(sc, [maker_falls.F.Choice("river 1", "rapid")])
    assert "waterfalls or rapids" in place_changes.changed(fall, place_changes.stamp(sc, {}, fresh=False))

    # Simulate the save handlers rebuilding a ribbon that was added after Make.
    sc[MP.MADE] = json.dumps({"stamp": before})
    ob[maker_roads.TAG] = "Spur"
    me.polygons[0].material_index = 1
    assert "1 road colour" in place_changes.changed(before, place_changes.stamp(sc, {}, fresh=False))
    place_changes.before_save()
    me.polygons[0].material_index = 0
    place_changes.after_refill()
    assert me.polygons[0].material_index == 1
