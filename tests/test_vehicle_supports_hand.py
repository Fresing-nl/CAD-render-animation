"""Carry my model, round 2 (task 0889d): supports moved, sized and made of something else by hand, in the scene. The sums: test_heavy_edit.py."""

SECS = 215      # until a run has recorded it (task 1022)
import json
import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from fresing_render.blender import condition, transporter as T, transporter_ways as W, vehicle_supports as SU  # noqa: E402
from test_vehicle_supports import addon, gaps, scene, world  # noqa: E402,F401


def text(ob):
    return json.loads(ob[SU.PIECE])


def kinds(top, kind):
    return [o for _t, o, q in SU.listed(top) if q["kind"] == kind]


def pick(*obs):
    for o in list(bpy.context.selected_objects):
        o.select_set(False)
    for o in obs:
        o.select_set(True)
        bpy.context.view_layer.objects.active = o


@pytest.fixture
def carried(scene):
    ob = SU.add_load(scene, "separator")
    return scene, ob, SU.carry(scene, ob)


def test_pulled_and_put_back_as_if_nothing_had_been(carried):
    scene, _ob, top = carried
    one = kinds(top, "stool")[1]
    was = {o.name: (o.data.name, o[SU.PIECE], tuple(o.matrix_basis.translation)) for o in top.children if SU.PIECE in o}
    meshes, words = len(bpy.data.meshes), top[SU.TEXT]
    pull = SU.Pull(scene, top, [one])
    for k in range(6):
        pull.to(-.3 * k, .05 * k)
        g = gaps(scene, top)
        assert all(v < .03 for v in g), "its height follows at every step"
    pull.back()
    assert {o.name: (o.data.name, o[SU.PIECE], tuple(o.matrix_basis.translation)) for o in top.children if SU.PIECE in o} == was
    assert len(bpy.data.meshes) == meshes and top[SU.TEXT] == words


def test_a_beam_and_two_marked_together_move_together(carried):
    scene, _ob, top = carried
    beam, stools = kinds(top, "cross")[0], kinds(top, "stool")
    at = {o.name: o.matrix_local.translation.copy() for o in stools}
    pick(beam)
    assert bpy.ops.fresing.supports_move(dx=-.35) == {"FINISHED"}
    went = [o for o in stools if abs(o.matrix_local.translation.x - at[o.name].x + .35) < 1e-3]
    assert len(went) == 2 and all(text(o)["mine"] for o in (*went, beam))
    pair = [o for o in stools if o not in went][:2]
    pick(*pair)
    assert bpy.ops.fresing.supports_move(dy=.1) == {"FINISHED"}
    assert all(abs(o.matrix_local.translation.y - at[o.name].y - .1) < 1e-3 for o in pair)


def test_his_own_stay_with_another_weight_and_come_back_when_asked(carried):
    scene, ob, top = carried
    one = kinds(top, "stool")[0]
    n = len(SU.listed(top))
    pick(one)
    bpy.ops.fresing.supports_set(what="body", value="mats")
    now = scene.fresing.vehicle_support.now
    now.wide = .8
    assert abs(now.wide - .8) < 1e-5 and abs(now.high - text(one)["size"]["high"]) < 1e-5
    at = one.matrix_local.translation - ob.matrix_world.translation
    scene.fresing.vehicle_support.tonnes = 190.0
    pick(ob)
    assert bpy.ops.fresing.supports_carry() == {"FINISHED"}
    top = SU.tops(scene)[0]
    mine = [(o, q) for _t, o, q in SU.listed(top) if q["mine"]]
    assert len(mine) == 1 and mine[0][1]["size"]["body"] == "mats" and abs(mine[0][1]["size"]["d"] - .8) < 1e-5
    assert (mine[0][0].matrix_local.translation - ob.matrix_world.translation - at).to_2d().length < .01, "it stands at the same place under the load"
    assert bpy.ops.fresing.supports_auto(every=True) == {"FINISHED"}
    assert not any(q["mine"] or q["set"] for _t, _o, q in SU.listed(top)) and len(SU.listed(top)) >= n


def test_one_moved_by_blender_itself_is_his_too(carried):
    scene, _ob, top = carried
    one = kinds(top, "stool")[0]
    one.location.y += .2
    y = one.location.y
    SU.fit(scene, top)
    assert text(one)["mine"] and abs(one.location.y - y) < 1e-4 and all(v < .03 for v in gaps(scene, top))


def test_kind_materials_and_sizes(carried):
    scene, _ob, top = carried
    saddle = kinds(top, "saddle")[0]
    pick(saddle)
    bpy.ops.fresing.supports_set(what="kind", value="cradle")
    one = kinds(top, "cradle")[0]
    pick(one)
    for body in ("hard", "concrete", "galv"):
        assert bpy.ops.fresing.supports_set(what="body", value=body) == {"FINISHED"}
        assert text(one)["size"]["body"] == body and not text(one)["said"]
    assert bpy.ops.fresing.supports_set(what="body", value="rubber") == {"FINISHED"} and text(one)["size"]["body"] == "galv", "no cradle is made of rubber"
    beam = kinds(top, "cross")[0]
    pick(beam)
    bpy.ops.fresing.supports_set(what="section", value="HEB 300")
    scene.fresing.vehicle_support.now.long = 6.0
    assert (text(beam)["size"]["high"], text(beam)["size"]["long"]) == (.3, 6.0)
    assert bpy.ops.fresing.supports_all(what="body", value="hard") == {"FINISHED"}
    assert {q["size"]["body"] for _t, _o, q in SU.listed(top)} == {"hard"}
    assert all(v < .03 for v in gaps(scene, top))


def test_copy_turn_add_and_remove(carried):
    scene, _ob, top = carried
    n = len(SU.listed(top))
    saddle = kinds(top, "saddle")[0]
    pick(saddle)
    assert bpy.ops.fresing.supports_move(copy=True, dx=2.4) == {"FINISHED"}
    assert len(SU.listed(top)) == n + 1 and len(kinds(top, "saddle")) == 2
    for kind in ("trestle", "stool", "along"):
        x = kinds(top, "saddle")[0].matrix_local.translation.x - .1
        SU.add_piece(scene, top, kind, x + (1.4 if kind != "along" else 0.0), .0 if kind == "stool" else .2)
    new = kinds(top, "trestle")[0]
    pick(new)
    assert bpy.ops.fresing.supports_quarter() == {"FINISHED"} and abs(text(new)["turn"] - math.pi / 2) < 1e-4
    assert abs(new.rotation_euler.z - math.pi / 2) < 1e-4
    beam = kinds(top, "cross")[0]
    on = [o for o in kinds(top, "stool") if abs(o.matrix_local.translation.x - beam.matrix_local.translation.x) < .1]
    was = [text(o)["size"]["high"] for o in on]
    SU.remove_pieces(scene, [beam])
    assert on and all(text(o)["size"]["high"] > w + .2 for o, w in zip(on, was)), "what stood on the beam stands on the bed now"
    SU.fit(scene, top)
    assert not any(abs(o.matrix_local.translation.x - on[0].matrix_local.translation.x) < .1 for o in kinds(top, "cross")), "it does not come back by itself"


def test_saved_opened_and_in_a_film_the_same(carried, tmp_path):
    scene, ob, top = carried
    one = kinds(top, "stool")[1]
    pick(one)
    bpy.ops.fresing.supports_set(what="body", value="blocks")
    bpy.ops.fresing.supports_move(dx=-.25)
    bpy.ops.fresing.supports_all(what="condition", value="WORN")
    assert condition.level_of(top) == "WORN"
    was = [(o.name, o[SU.PIECE], np.array(o.matrix_local).round(5).tolist()) for _t, o, _q in SU.listed(top)]
    path, name = str(tmp_path / "carried.blend"), ob.name
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    top, ob = SU.tops(scene)[0], bpy.data.objects[name]
    assert [(o.name, o[SU.PIECE], np.array(o.matrix_local).round(5).tolist()) for _t, o, _q in SU.listed(top)] == was
    pick(kinds(top, "stool")[1])
    assert bpy.ops.fresing.supports_move(dy=.1) == {"FINISHED"}, "and it can be moved on"
    d = world(ob)[:3, 3] - world(top)[:3, 3]
    got = SU.item_of(scene, top)
    got.top.location.x += 3.0                                        # it goes along with the transporter as before
    bpy.context.view_layer.update()
    assert np.allclose(world(ob)[:3, 3] - world(top)[:3, 3], d, atol=1e-3)


def test_an_older_project_without_the_new_marks(carried):
    scene, _ob, top = carried
    for _t, o, q in SU.listed(top):
        o[SU.PIECE] = json.dumps({"kind": q["kind"], "size": {k: v for k, v in q["size"].items() if k not in ("body",)}})
    t = SU.kept(top)
    top[SU.TEXT] = json.dumps({k: v for k, v in t.items() if k not in ("at", "placed", "mid", "gone", "body", "lines")})
    assert SU.fit(scene, top) == [] and all(v < .03 for v in gaps(scene, top))
    assert not any(q["mine"] for _t, _o, q in SU.listed(top))
    assert SU.automatic(scene, top) == []


def test_the_words_beside_the_supports(carried):
    from fresing_render.blender import support_tags
    _scene, ob, top = carried
    rows = support_tags.words(top)
    assert len(rows) == len(SU.listed(top)) and all(w.endswith(" t") for _p, w, _s, _sel in rows)
    assert support_tags._top(kinds(top, "stool")[0]) == top == support_tags._top(ob) and support_tags._top(None) is None


def test_the_chains_keep_clear_of_a_changed_support(carried):
    from fresing_render.core.vehicles import heavy_lashing as LA
    scene, _ob, top = carried
    n = len(SU.ties_of(top))

    def struck():
        _got, plan, _item = SU._now(scene, top)
        return [ob.name for ob, t in SU.ties_of(top) if LA.in_the_way(plan, t)]
    assert n >= 4 and struck() == []
    SU.set_one(scene, top, kinds(top, "saddle"), kind="cradle")
    assert struck() == [] and len(SU.ties_of(top)) == n
    pull = SU.Pull(scene, top, kinds(top, "cradle"))
    for dx in (.3, .7, 1.1):
        pull.to(dx, 0.0)
    pull.done()
    assert struck() == [] and len(SU.ties_of(top)) == n
