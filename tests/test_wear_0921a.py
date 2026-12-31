"""How worn and how dirty: the sliders, per thing, per group, for the whole scene (task 0921a)."""

SECS = 107      # until a run has recorded it (task 1022)

import json
import os

import numpy as np
import pytest

from fresing_render.core import condition as CO

HERE = os.path.dirname(__file__)
CRANE = os.path.join(HERE, "data", "test_crane_a.step")
CRANE_B = os.path.join(HERE, "data", "test_crane_b.step")
KB20 = os.path.join(os.path.dirname(HERE), "fresing_render", "data", "lifting", "KB-20")


# ---- the numbers (no Blender) --------------------------------------------------------------------------------------

def test_the_old_three_are_ready_ones_with_the_same_numbers():
    """Slightly worn was the role's row times SHARE, Worn out the row itself (task 0848)."""
    for role, row in CO.ROLES.items():
        row = dict(zip(CO.KEYS, row))
        assert CO.amounts(role, "NEW") == dict.fromkeys(CO.KEYS, 0.0)
        assert CO.amounts(role, "SLIGHT") == {k: round(v * CO.SHARE[k], 4) for k, v in row.items()}
        assert CO.amounts(role, "WORN") == row
    assert [CO.LABELS[k] for k in CO.LEVELS] == ["Brand new", "Nearly new", "Used", "Worn", "Old and rusty", "Dusty from the store",
                                                 "Muddy from the site"]


def test_more_on_a_slider_is_never_less_wear_and_a_tick_off_is_none():
    for i, s in enumerate(CO.SLIDERS):
        rows = [CO.curves(CO.NEW.but(s, value=x)) for x in np.linspace(0, 1, 41)]
        mine = [k for k in CO.KEYS if CO.OF[k] == s]
        assert mine and all(rows[0][k] == 0.0 and rows[-1][k] == 2.0 for k in mine)
        assert all(a[k] < b[k] for a, b in zip(rows, rows[1:]) for k in mine)
        assert all(r[k] == 0.0 for r in rows for k in CO.KEYS if k not in mine)
        c = CO.ready("WORN").but(s, on=False)
        assert c.v[i] == 0.8 and all((CO.curves(c)[k] == 0.0) == (k in mine) for k in CO.KEYS)


def test_a_choice_is_stored_and_read_back():
    for k in CO.LEVELS:
        assert CO.pack(CO.ready(k)) == k and CO.parse(k).ready() == k
    c = CO.ready("SITE", differ=0.4).but("rust", value=0.33).but("dust", on=False)
    assert CO.parse(CO.pack(c)) == c and c.ready() == "" and c.words() == "Your own mix"
    for bad in (None, "", 3, "GONE", "{", "[]", '{"v": 3}', '{"v": [1, 2]}', '{"v": [1,1,1,1,1,1], "off": 3}'):
        assert CO.parse(bad) is None, bad
    assert CO.parse('{"v": [NaN, 9, -1, "x", null, 0.5]}').v == (0.0, 1.0, 0.0, 0.0, 0.0, 0.5)


def test_a_slider_at_100_covers_what_can_have_it_and_nothing_else():
    full = CO.Choice(v=(1.0,) * 6)
    for role, row in CO.ROLES.items():
        a = CO.amounts(role, full)
        assert all((a[k] == 0.0) == (v == 0.0) and v <= a[k] <= 1.0 for k, v in zip(CO.KEYS, row)), role
    assert CO.amounts("GEAR", CO.ready("SITE"))["dirt"] >= 0.6 > CO.amounts("GEAR", "WORN")["dirt"], "a muddy shackle is muddy"
    assert CO.amounts("ROD", full)["rust"] == 0.0


def test_differences_make_like_things_unlike_and_stay_in_bounds():
    alike = {tuple(CO.amounts("STEEL", CO.ready("SLIGHT"), CO.vary("a", str(i))).values()) for i in range(30)}
    assert len(alike) == 1
    c = CO.ready("SLIGHT", differ=1.0)
    rows = [CO.amounts("STEEL", c, CO.vary(f"crane {i}", "BOOM")) for i in range(60)]
    row = dict(zip(CO.KEYS, CO.ROLES["STEEL"]))
    assert all(0.0 <= r[k] <= CO.most(row[k]) for r in rows for k in CO.KEYS)
    rust = [r["rust"] for r in rows]
    assert max(rust) > 1.5 * np.mean(rust) and min(rust) < 0.5 * np.mean(rust)
    assert CO.vary("a", "b") == CO.vary("a", "b")
    assert all(not any(CO.amounts("STEEL", CO.ready("NEW", 1.0), CO.vary("a", str(i))).values()) for i in range(9)), "new stays new"


bpy = pytest.importorskip("bpy")


@pytest.fixture(scope="module")
def app():
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def two(app):
    """Two machines of the same colours."""
    from fresing_render.blender import build
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for _i in range(2):
        assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    sc = bpy.context.scene
    a, b = build.model_roots(sc)
    return sc, a, b


def parts(sc, root):
    from fresing_render.blender import condition
    return condition.parts_of(sc, root)


def dust(ob):
    """What a material reads of the dust, as ``numbers`` works it out."""
    if CO.USED not in ob:
        return 0.0
    sc = bpy.context.scene
    more = sc.get(CO.S_MORE, (0.0, 0.0, 0.0))
    x = ob[CO.USED][2]
    if CO.VARY in ob:
        x = CO.much(x, sc.get(CO.S_USED, (0, 0, 0))[2] * (1.0 + more[1] * ob[CO.VARY][2]))
    return x * (1.0 - more[2])


def pick(*obs):
    for o in bpy.context.view_layer.objects:
        o.select_set(o in obs)
    bpy.context.view_layer.objects.active = obs[0] if obs else None


def test_the_nearest_choice_wins(two):
    from fresing_render.blender import build, condition
    sc, a, b = two
    part = next(o for o in parts(sc, a) if build.logical_parent(o) != a)
    sub = build.logical_parent(part)
    rest = next(o for o in parts(sc, a) if build.logical_parent(o) != sub)
    who = lambda o: condition.Chosen(sc).of(o)                                         # noqa: E731
    assert who(part)[1] == "start" and dust(part) == 0.0, "an imported machine is new"
    condition.set_scene(sc, "SITE")
    assert who(part)[:2] == (CO.ready("SITE"), "scene") and dust(part) > 0 and dust(parts(sc, b)[0]) > 0
    condition.set_choice(sc, a, "STORE")
    assert who(rest)[2] == a and CO.VARY not in rest and CO.VARY in parts(sc, b)[0]
    k = condition.make_set(sc, [sub], "Winch")
    assert who(part)[2] == a, "a group without a choice does not count"
    condition.set_group(sc, k, "WORN")
    assert who(part)[1:] == ("group", k) and who(rest)[2] == a
    condition.set_choice(sc, part, "NEW")
    assert who(part)[2] == part and dust(part) == 0.0 and CO.USED not in part
    condition.set_choice(sc, part, None)
    assert who(part)[1:] == ("group", k) and dust(part) == pytest.approx(dict(zip(CO.KEYS, CO.ROLES[condition._role(part, {})]))["dust"], abs=1e-4)
    condition.drop_set(sc, k)
    assert who(part)[2] == a and not condition.sets_of(sc) and CO.IN_SET not in sub
    condition.set_choice(sc, a, None)
    assert who(part)[1] == "scene" and CO.VARY in part
    condition.set_scene(sc, None)
    assert not any(k2 in o for o in bpy.data.objects for k2 in (*CO.PROPS, CO.VARY))
    assert not any(m.get(condition.WIRED) for m in bpy.data.materials) and CO.S_MORE not in sc


def test_a_scene_slider_writes_no_part(two):
    from fresing_render.blender import condition
    sc, a, _b = two
    sc.fresing.wear_for = "SCENE"
    sc.fresing.wear_dust = 10.0
    obs = parts(sc, a)
    kept = [{k: tuple(o[k]) for k in CO.PROPS} for o in obs]
    was, real = [dust(o) for o in obs], condition._put
    condition._put = lambda *x: pytest.fail("a part was written")
    try:
        sc.fresing.wear_dust = 80.0
        sc.fresing.wear_differ = 50.0
        sc.fresing.wear_dust = 90.0
        sc.fresing.wear_show = False
        assert all(dust(o) == 0.0 for o in obs) and not sc.fresing.wear_show
        sc.fresing.wear_show = True
    finally:
        condition._put = real
    assert [{k: tuple(o[k]) for k in CO.PROPS} for o in obs] == kept
    assert sum(dust(o) for o in obs) > 3 * sum(was) and sc.fresing.wear_dust == pytest.approx(90.0)


def test_the_panel_says_whose_choice_it_is(two):
    from fresing_render.blender import build, condition, ui_condition as U
    sc, a, b = two
    s = sc.fresing
    part = next(o for o in parts(sc, a) if build.logical_parent(o) != a)
    pick()
    assert U.target(bpy.context).kind == "" and bpy.ops.fresing.condition(level="WORN", machine="PANEL") == {"CANCELLED"}
    s.wear_rust = 50.0                                      # nothing picked: nothing happens
    assert not condition.sets_of(sc) and CO.CHOICE not in a and CO.CHOICE not in sc
    pick(part)
    t = U.target(bpy.context)
    assert (t.kind, t.holder) == ("ob", a) and [k for k, _n in U.around(bpy.context)][-1] == f"ob:{a.name}"
    s.wear_rust = 40.0
    assert CO.parse(a[CO.CHOICE]).v[1] == pytest.approx(0.4) and CO.CHOICE not in b and U.now(sc, t)[2]
    s.wear_for = "THING"
    t = U.target(bpy.context)
    assert t.holder == part and U.now(sc, t)[1].startswith("follows ") and s.wear_rust == pytest.approx(40.0, abs=1e-3)
    s.wear_rust_on = False
    assert CO.USED not in part and s.wear_rust == pytest.approx(40.0, abs=1e-3) and U.now(sc, t)[2]
    assert bpy.ops.fresing.wear_back() == {"FINISHED"} and CO.CHOICE not in part
    assert not bpy.ops.fresing.wear_back.poll()
    other = parts(sc, b)[0]
    pick(part, other)
    assert bpy.ops.fresing.wear_group_make() == {"FINISHED"} and s.wear_for == "GROUP"
    s.wear_group_name = "Old pair"
    assert U.target(bpy.context).name == "Old pair" == s.wear_group_name
    assert bpy.ops.fresing.condition(level="WORN", machine="PANEL") == {"FINISHED"}
    assert dust(part) > 0 and dust(other) > 0 and dust(parts(sc, b)[1]) == 0.0
    s.wear_for = "SCENE"
    assert bpy.ops.fresing.condition(level="SITE", machine="PANEL") == {"FINISHED"}
    assert bpy.ops.fresing.wear_all_alike() == {"FINISHED"}
    assert not any(CO.CHOICE in o for o in bpy.data.objects) and all(CO.VARY in o for r in (a, b) for o in parts(sc, r))
    s.wear_for = "GROUP"
    assert bpy.ops.fresing.wear_group_drop() == {"FINISHED"} and not condition.sets_of(sc)


def test_what_comes_later_is_as_worn_as_its_scene(two):
    from fresing_render.blender import build, condition
    sc, a, b = two
    condition.set_scene(sc, "SLIGHT")
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    c = next(r for r in build.model_roots(sc) if r not in (a, b))
    assert all(CO.VARY in o for o in parts(sc, c))
    assert all(m.node_tree.nodes.get(condition.NODE) for o in parts(sc, c) for m in condition.materials_on(o))


def test_a_model_update_keeps_choices_and_groups(app):
    from fresing_render.blender import build, condition
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    sc = bpy.context.scene
    root = build.model_roots(sc)[0]
    x, y = [o for o in parts(sc, root) if o.get(build.PROP_NAME) in ("BOOM", "TROLLEY")][:2]
    nx, ny = x[build.PROP_NAME], y[build.PROP_NAME]
    condition.set_choice(sc, root, "SITE")
    condition.set_choice(sc, x, "WORN")
    k = condition.make_set(sc, [y])
    condition.set_group(sc, k, "STORE")
    assert bpy.ops.fresing.import_step(filepath=CRANE_B, quality="draft", update_root=root.name) == {"FINISHED"}
    new = {o.get(build.PROP_NAME): o for o in build.iter_parts(sc)}
    who = condition.Chosen(sc)
    assert who.of(new[nx])[0].ready() == "WORN" and who.of(new[ny])[:2] == (CO.ready("STORE"), "group")
    assert condition.level_of(build.model_roots(sc)[0]) == "SITE"
    assert all(condition.is_worn(o) for o in new.values())


def test_the_3d_page_takes_the_scenes_numbers(two):
    from fresing_render.blender import condition
    sc, a, _b = two
    o = parts(sc, a)[0]
    condition.set_choice(sc, a, "SLIGHT")
    own = condition.web_tone(o)
    condition.set_choice(sc, a, None)
    condition.set_scene(sc, "SLIGHT")
    assert CO.VARY in o and condition.web_tone(o) == own
    condition.show(sc, False)
    assert condition.web_tone(o) is None


# ---- what is drawn --------------------------------------------------------------------------------------------------

def shot(tmp_path, name):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.seed = 4, False, 0
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 160, 120, 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = str(tmp_path / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(sc.render.filepath)
    px = np.array(im.pixels[:]).reshape(-1, 4)[:, :3]
    bpy.data.images.remove(im)
    return px


def test_following_the_scene_looks_as_choosing_it(two, tmp_path):
    """The two ways the numbers reach a material give one picture; the tick off gives the new machine's."""
    from fresing_render.blender import condition
    sc, a, b = two
    new = shot(tmp_path, "new")
    for r in (a, b):
        condition.set_choice(sc, r, "SLIGHT")
    own = shot(tmp_path, "own")
    for r in (a, b):
        condition.set_choice(sc, r, None)
    condition.set_scene(sc, "SLIGHT")
    scene = shot(tmp_path, "scene")
    many = CO.Choice(v=(1.0, 0.95, 0.9, 1.0, 1.0, 1.0), differ=0.5)                # past the old Worn out, and unlike each other
    condition.set_scene(sc, many)
    scene2 = shot(tmp_path, "scene2")
    condition.set_scene(sc, None)
    for r in (a, b):
        condition.set_choice(sc, r, many)
    apart = np.abs(shot(tmp_path, "own2") - scene2)                 # (a rounding at the rim of a scratch may turn a pixel)
    assert apart.mean() < 1e-4 and (apart.max(1) > 1.1 / 255).sum() <= 10
    for r in (a, b):
        condition.set_choice(sc, r, None)
    condition.set_scene(sc, "SLIGHT")
    condition.show(sc, False)
    hidden = shot(tmp_path, "hidden")
    assert np.abs(own - new).mean() > 0.004
    assert np.abs(scene - own).max() <= 2.1 / 255
    assert np.abs(hidden - new).mean() < 0.02 * np.abs(own - new).mean() + 1e-4


def test_two_copies_of_one_shared_form_each_show_their_own_wear(app, tmp_path):
    """A Close-up form is one mesh in no scene, put in by each thing's modifier (task 0918): its material must read the numbers of
    the thing, not of the form."""
    from fresing_render.blender import condition, materials
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    me = bpy.data.meshes.new("form")
    me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
    mat = bpy.data.materials.new("m")
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    b = materials._Nodes(mat.node_tree)
    e, out = b.node("ShaderNodeEmission", 0, 0), b.node("ShaderNodeOutputMaterial", 200, 0)
    b.put(e.inputs["Strength"], condition.numbers(b)["rust"])
    mat.node_tree.links.new(e.outputs[0], out.inputs[0])
    me.materials.append(mat)
    form = bpy.data.objects.new("form", me)
    ng = bpy.data.node_groups.new("shown", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    info = ng.nodes.new("GeometryNodeObjectInfo")
    info.inputs["Object"].default_value, info.inputs["As Instance"].default_value = form, True
    ng.links.new(info.outputs["Geometry"], ng.nodes.new("NodeGroupOutput").inputs[0])
    for i, rust in enumerate((None, 0.25, 0.75)):
        dot = bpy.data.meshes.new("dot")
        dot.from_pydata([(0, 0, 0)], [], [])
        ob = bpy.data.objects.new(f"thing {i}", dot)
        ob.location.x = 3.0 * i
        sc.collection.objects.link(ob)
        ob.modifiers.new("n", "NODES").node_group = ng
        if rust is not None:
            ob[CO.RUST] = (rust, 0.0, 0.0)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    cam.data.type, cam.data.ortho_scale, cam.location = "ORTHO", 9.0, (3.0, 0.0, 5.0)
    sc.collection.objects.link(cam)
    sc.camera, sc.view_settings.view_transform = cam, "Raw"
    sc.render.image_settings.color_management = "FOLLOW_SCENE"
    px = shot(tmp_path, "forms").reshape(120, 160, 3)[60]
    left, mid, right = px[26, 0], px[80, 0], px[133, 0]
    assert left == 0.0 < mid < right


# ---- the app's own cranes and gear ----------------------------------------------------------------------------------

def test_a_crane_of_the_library_is_nearly_new_and_its_gear_follows(app):
    from fresing_render.blender import build, condition, lifting
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    c = lifting.place(bpy.context, KB20)
    assert condition.level_of(c.root) == "NEARLY" and CO.CHOICE not in c.root
    obs = parts(sc, c.root)
    assert all(o[CO.RUST][0] == o[CO.EDGE][0] == 0.0 for o in obs if CO.USED in o) and any(o[CO.USED][2] > 0 for o in obs)
    ld = lifting.new_box(sc, (1.0, 1.0, 1.0), 0.5, location=(9.0, 0.0, 0.0))
    me = bpy.data.meshes.new("FR shackle x")
    me.from_pydata([(0, 0, 0), (0.1, 0, 0), (0, 0, 0.1)], [], [(0, 1, 2)])
    from fresing_render.blender import lifting_rig, materials
    me.materials.append(materials.ensure_material("Shackles", "paint_satin", "RAL 2004"))
    ob = bpy.data.objects.new("FR shackle Box x", me)
    sc.collection.objects.link(ob)
    ob[lifting_rig.TAG] = ld.name
    ld.rig_objects.add().obj = ob
    condition.follow_gear(sc, ld)
    assert ob[CO.USED][2] > 0 and ob[CO.RUST][0] == 0.0
    assert bpy.ops.fresing.condition(level="WORN", machine=f"load:{ld.name}") == {"FINISHED"}
    assert ob[CO.RUST][0] == pytest.approx(CO.amounts("GEAR", "WORN")["rust"], abs=1e-4) and json.loads(json.dumps(ld[CO.CHOICE])) == "WORN"
    condition.set_scene(sc, "NEW")
    assert not any(CO.USED in o for o in parts(sc, c.root)) and CO.USED in ob, "the gear has its own choice"
    condition.set_gear(sc, ld, None)
    assert CO.USED not in ob


def _reads(sc, ob):
    from fresing_render.blender import condition
    c, whose, _who = condition.Chosen(sc).of(ob)
    return CO.pack(c), whose, round(dust(ob), 4)


def test_saved_and_opened_again_with_the_scene_off_and_a_group(two, tmp_path):
    """The render queue draws the saved file too: it holds everything the picture needs."""
    from fresing_render.blender import build, condition
    sc, a, b = two
    condition.set_scene(sc, CO.ready("SITE", 0.3).but("rust", value=0.33))
    k = condition.make_set(sc, [b])
    condition.set_group(sc, k, "STORE")
    condition.set_choice(sc, parts(sc, a)[0], "WORN")
    obs = [parts(sc, a)[0], parts(sc, a)[1], parts(sc, b)[0]]
    want = {o.name: _reads(sc, o) for o in obs}
    assert [w[1] for w in want.values()] == ["thing", "scene", "group"] and all(w[2] > 0 for w in want.values())
    for off in (False, True):
        condition.show(sc, not off)
        path = str(tmp_path / f"wear{off}.blend")
        bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
        bpy.ops.wm.open_mainfile(filepath=path)
        sc = bpy.context.scene
        assert condition.shown(sc) is not off
        if off:
            assert all(dust(sc.objects[n]) == 0.0 for n in want)
            condition.show(sc, True)
        assert {n: _reads(sc, sc.objects[n]) for n in want} == want
        assert all(m.node_tree.nodes.get(condition.NODE) for n in want for m in condition.materials_on(sc.objects[n]))
        assert len(build.model_roots(sc)) == 2


def test_undo_takes_back_one_choice_at_a_time(two):
    from fresing_render.blender import build, condition
    sc, a, _b = two
    one, root = parts(sc, a)[0].name, a.name
    bpy.context.preferences.edit.use_global_undo = True
    bpy.ops.ed.undo_push(message="start")
    seen = [_reads(sc, bpy.data.objects[one])]
    s = sc.fresing
    s.wear_for = "SCENE"
    s.wear_dust = 60.0
    bpy.ops.ed.undo_push(message="Dust")
    seen.append(_reads(sc, bpy.data.objects[one]))
    condition.set_choice(sc, bpy.data.objects[root], "WORN")
    bpy.ops.ed.undo_push(message="Old and rusty")
    seen.append(_reads(sc, bpy.data.objects[one]))
    assert len(set(seen)) == 3
    for back in (seen[1], seen[0]):
        bpy.ops.ed.undo()
        assert _reads(bpy.context.scene, bpy.data.objects[one]) == back
    for on in (seen[1], seen[2]):
        bpy.ops.ed.redo()
        assert _reads(bpy.context.scene, bpy.data.objects[one]) == on
    assert build.model_roots(bpy.context.scene)


def test_a_copy_is_as_worn_and_changes_by_itself(two):
    from fresing_render.blender import build, condition, copy
    sc, a, _b = two
    condition.set_choice(sc, a, CO.ready("SITE").but("rust", value=0.7))
    copy.paste(sc, [a])
    bpy.context.view_layer.update()
    new = next(r for r in build.model_roots(sc) if r not in (a, _b))
    assert [condition.Chosen(sc).of(o)[0] for o in (parts(sc, a)[0], parts(sc, new)[0])] == [CO.ready("SITE").but("rust", value=0.7)] * 2
    assert dust(parts(sc, new)[0]) > 0
    condition.set_choice(sc, new, "NEW")
    assert dust(parts(sc, new)[0]) == 0.0 < dust(parts(sc, a)[0])
    assert new in build.model_roots(sc)


def test_a_weld_is_as_worn_as_its_part_and_stays_the_same_weld(two):
    """The weld is a copy of the paint: whether it was made before or after the paint got its wear, it wears, and is not made anew."""
    from fresing_render.blender import condition, materials, weld_looks
    paint = materials.ensure_material("Weld paint", "paint_satin", "RAL 1003")
    sig = weld_looks.source_signature(paint)
    weld = weld_looks.painted(paint, "STICK", {})
    assert weld.node_tree.nodes.get(condition.NODE) is None
    for m in (paint, weld):
        condition.ensure(m)
        assert m.node_tree.nodes.get(condition.NODE) is not None
    assert weld_looks.source_signature(paint) == sig and weld_looks.painted(paint, "STICK", {}) is weld
    condition.unwire(paint)
    assert weld_looks.source_signature(paint) == sig and condition.nodes_of(paint) == 0
