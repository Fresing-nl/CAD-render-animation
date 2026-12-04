"""Task 0362: surroundings, props and people ask the Fresing assets pack first (``blender/assets_scene.py``), and the
Person prop's place (0440 row 9, 0455 rows 12 and 26).

Blender as a Python module with the app registered and 0354's made-up test pack (written at test time). Without a pack
(or in a project made before it) everything is today's code; with it a new project takes the pack's pallet, the pack's
figure on the app's rig, the pack's floor tile and benches in the code hall and its keyed wall material. Broken items
fall back with one log line. A client opens the saved project alone, complete.
"""

from __future__ import annotations

import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import fresing_render  # noqa: E402
from fresing_render.blender import (assets, assets_scene, build, cameras, people, person_rig,  # noqa: E402
                                    props_place, props_scale, surroundings)
from fresing_render.core import assets_pack as ap  # noqa: E402
from fresing_render.core import person_rig as rigc  # noqa: E402
from fresing_render.core import props_detail as P  # noqa: E402
from fresing_render.pccheck import assets_test_pack as tp  # noqa: E402

from test_assets_bring import client, complete  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture(scope="module")
def pack(tmp_path_factory):
    base = tmp_path_factory.mktemp("packs")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    folder = str(base / "1.0.0" / ap.FOLDER)
    tp.make(folder, "1.0.0")
    none = str(base / "none")
    os.makedirs(none)
    return {"pack": folder, "none": none}


@pytest.fixture()
def use(monkeypatch):
    monkeypatch.setitem(assets.SWITCH, "read", None)
    monkeypatch.setitem(assets.STATE, "notes", [])
    monkeypatch.setitem(assets.STATE, "log", [])

    def point(folder):
        monkeypatch.setenv(ap.ENV, folder)
        assets.forget()
        assets_scene.forget()
        return assets.registry()
    yield point
    assets.forget()
    assets_scene.forget()


def new_project(size=0.3):
    """An empty project with one small part (a product ``size`` m wide) and a camera on it."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assets.forget()
    assets_scene.forget()
    sc = bpy.context.scene
    me = bpy.data.meshes.new("product")
    h = size / 2
    me.from_pydata([(x * h, y * h, z * size) for x in (-1, 1) for y in (-1, 1) for z in (0, 1)], [],
                   [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    ob = bpy.data.objects.new("product", me)
    ob[build.PROP_KIND] = "part"
    sc.collection.objects.link(ob)
    from mathutils import Vector
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location = Vector((size * 2.5, -size * 4.0, size * 1.6))
    cam.rotation_euler = (Vector((0, 0, size / 2)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cameras.fit(cam, sc, margin=1.06)
    return sc


def hall(sc, kind="FACTORY"):
    f = sc.fresing
    f.env_detail = "DETAILED"
    f.background = kind
    surroundings.ensure(sc, f)
    return {o.name: o for o in surroundings._objects(sc)}


def mat_names(obs) -> dict:
    return {n: sorted(m.name for m in o.data.materials) for n, o in obs.items() if o.type == "MESH"}


def stamped() -> list:
    return [idb.name for c in ("objects", "meshes", "materials", "collections", "armatures")
            for idb in getattr(bpy.data, c) if assets.stamp_of(idb)]


# ---------------------------------------------------------------------------
# without the pack: today's code, nothing stamped
# ---------------------------------------------------------------------------

def test_without_the_pack_props_people_and_halls_are_todays(pack, use):
    use(pack["none"])
    sc = new_project()
    obs = hall(sc)
    prop = surroundings.add_prop(sc, "PALLET")
    anna = people.add_person(sc, (1.0, 0.0, 0.0), "Anna")
    assert assets.source(sc) == "code"
    assert not stamped()
    assert surroundings.root_object().get("fr_env_pack") is None
    assert all(not n.startswith("FRP") for names in mat_names(obs).values() for n in names)
    assert not any(assets_scene.is_pack(x) for x in (prop.data, anna.data))
    assert all(m.name.startswith(surroundings.MAT_PREFIX) or not m.name.startswith("FRP")
               for m in prop.data.materials)
    # point 5: fr_prop_ver is no longer written
    assert props_scale.VER_KEY not in prop and props_scale.VER_KEY not in anna
    walls = next(o for n, o in obs.items() if n.endswith(": shell"))
    assert "FR_env wall_panel" in {m.name for m in walls.data.materials}


def test_a_project_made_before_the_pack_stays_as_it_is_with_the_pack_there(pack, use):
    use(pack["none"])
    sc = new_project()
    before = mat_names(hall(sc))
    prop = surroundings.add_prop(sc, "PALLET")
    pallet = prop.data.name
    use(pack["pack"])
    sc.fresing.assets_source = "code"            # stored by the app at the first save; set here as it would be
    assert assets.source(sc) == "code"
    surroundings.ensure(sc, sc.fresing, replace=True)
    assert mat_names({o.name: o for o in surroundings._objects(sc)}) == before
    again = surroundings.add_prop(sc, "PALLET")
    assert not assets_scene.is_pack(again.data) and prop.data.name == pallet
    assert not stamped()
    # the update engine lists what "Use the new Fresing looks" would change – it changes nothing by itself
    ids = {c.id for c in assets.changes(sc)}
    assert {"prop:PALLET", "environment:FACTORY"} <= ids, ids


# ---------------------------------------------------------------------------
# with the pack: props, people, halls
# ---------------------------------------------------------------------------

def test_a_pack_project_takes_the_packs_prop_through_make_mesh(pack, use):
    use(pack["pack"])
    sc = new_project()
    assert assets.source(sc) == "pack"
    a = surroundings.add_prop(sc, "PALLET")
    b = surroundings.add_prop(sc, "PALLET")
    assert a.data == b.data and assets_scene.is_pack(a.data), a.data.name    # one shared mesh
    assert a.data.get(assets_scene.SRC) == "prop:PALLET@1.0.0"
    assert all(m.name.startswith("FRP") for m in a.data.materials)
    assert not assets_scene.check_prop(a, "PALLET")
    assert a.modifiers.get(props_scale.MODIFIER) is not None
    assert props_scale.VER_KEY not in a
    # a prop the pack does not have stays today's
    c = surroundings.add_prop(sc, "CONTAINER")
    assert not assets_scene.is_pack(c.data)
    assert not assets.STATE["log"]
    # Remove all props keeps the pack's copy for the project (it is the project's own now)
    surroundings.remove_props(sc)
    assert any(o.name.startswith("FRP PALLET") for o in bpy.data.objects)


def test_a_prop_that_breaks_the_contract_falls_back_with_one_line(pack, use, capsys):
    use(pack["pack"])
    sc = new_project()
    surroundings.add_prop(sc, "PALLET")
    src = next(o for o in bpy.data.objects if o.name.startswith("FRP PALLET") and o.type == "MESH")
    src.data.transform(__import__("mathutils").Matrix.Translation((0, 0, 0.5)))   # it floats: off the floor
    assets_scene.forget()
    one = surroundings.add_prop(sc, "PALLET")
    two = surroundings.add_prop(sc, "PALLET")
    assert not assets_scene.is_pack(one.data) and not assets_scene.is_pack(two.data)
    lines = [ln for ln in capsys.readouterr().out.splitlines() if "prop:PALLET" in ln]
    assert len(lines) == 1 and "floor" in lines[0], lines


@pytest.mark.parametrize("break_it", ["bone", "parent", "group", "key", "height", "pose"])
def test_the_person_contract(pack, use, break_it):
    use(pack["pack"])
    new_project()
    fig = assets_scene.person_figure(None, "WORKSHOP")
    assert fig is not None and not assets_scene.check_person(fig)
    ob, arm = assets_scene._figure_parts(fig)
    if break_it == "bone":
        arm.data.bones[rigc.BONES[-1]].name = "tail"
    elif break_it == "parent":
        bpy.context.scene.collection.objects.link(arm)     # (edit bones need it in the view layer)
        bpy.context.view_layer.objects.active = arm
        arm.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        eb = arm.data.edit_bones
        eb[rigc.BONES[-1]].parent = eb[rigc.BONES[0]] if rigc.PARENT[rigc.BONES[-1]] != rigc.BONES[0] else None
        bpy.ops.object.mode_set(mode="OBJECT")
    elif break_it == "group":
        ob.vertex_groups.remove(ob.vertex_groups[rigc.BONES[3]])
    elif break_it == "key":
        ob.shape_key_remove(ob.data.shape_keys.key_blocks[person_rig.FINGER_KEYS[0]])
    elif break_it == "pose":                          # a T-pose: the arms' bones stand out sideways
        bpy.context.scene.collection.objects.link(arm)
        bpy.context.view_layer.objects.active = arm
        arm.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        eb = arm.data.edit_bones["l_arm"]
        eb.tail = eb.head + (eb.tail - eb.head).length * __import__("mathutils").Vector((1.0, 0.0, 0.0))
        bpy.ops.object.mode_set(mode="OBJECT")
    else:
        ob.data.transform(__import__("mathutils").Matrix.Scale(1.2, 4))
    assert assets_scene.check_person(fig), break_it


def test_a_pack_person_wears_the_packs_figure_on_the_apps_rig(pack, use):
    use(pack["pack"])
    sc = new_project()
    anna = people.add_person(sc, (1.0, 0.0, 0.0), "Anna", height="1.65")
    ben = people.add_person(sc, (2.0, 0.0, 0.0), "Ben", height="1.85")
    for ob, h in ((anna, 1.65), (ben, 1.85)):
        assert ob.data.get(assets_scene.SRC) == "person:WORKSHOP@1.0.0"
        assert person_rig.rig_of(ob) is not None
        assert {g.name for g in ob.vertex_groups} >= set(rigc.BONES)
        assert set(person_rig.FINGER_KEYS) <= {k.name for k in ob.data.shape_keys.key_blocks}
        co = np.array([v.co[:] for v in ob.data.vertices])
        assert abs(co[:, 2].min()) < 0.01 and abs(co[:, 2].max() - h) < 0.02 * h, (h, co[:, 2].max())
        assert props_scale.VER_KEY not in ob
    assert anna.data != ben.data                                  # each person has its own (scaled) copy
    # the pose still works on the pack figure
    anna.fresing_person.pose = "POINTING"
    bpy.context.view_layer.update()
    assert person_rig.rig_of(anna) is not None
    # an outfit the pack does not have: today's figure
    anna.fresing_person.outfit = next(o for o in P.OUTFITS if o != "WORKSHOP")
    person_rig.rebuild(anna)
    assert not assets_scene.is_pack(anna.data)


def test_a_pack_hall_takes_its_modules_and_its_keyed_wall(pack, use):
    use(pack["pack"])
    sc = new_project(size=2.0)
    obs = hall(sc)
    root = surroundings.root_object()
    assert root["fr_env_pack"] == "environment:FACTORY"
    floor = [o for n, o in obs.items() if ": floor " in n]
    benches = [o for n, o in obs.items() if ": bench " in n]
    assert len(floor) == 1 and floor[0].data.name.startswith("FRP FACTORY floor")
    assert benches and all(b.data.name.startswith("FRP FACTORY bench") for b in benches)
    # the tiles fill the code floor exactly
    from fresing_render.core import surroundings as S
    lay = S.build("FACTORY", tuple(float(v) for v in np.asarray(root["fr_max"]) - np.asarray(root["fr_min"])),
                  "DETAILED", sc.fresing.water_level)
    m = next(x for x in lay.modules if x.key == "floor")
    bpy.context.view_layer.update()
    ev = floor[0].evaluated_get(bpy.context.evaluated_depsgraph_get())
    co = np.array([floor[0].matrix_world @ v.co for v in ev.data.vertices])
    mn, mx = co.min(axis=0), co.max(axis=0)
    want = np.array(root.matrix_world.translation)[:2]
    assert np.allclose(mx[:2] - mn[:2], m.size[:2], atol=1e-3), (mx - mn, m.size)
    assert np.allclose((mn[:2] + mx[:2]) / 2, want, atol=1e-3)
    assert abs(mx[2] - root.matrix_world.translation.z) < 1e-4                 # its top on the floor
    assert len(benches) == sum(1 for x in lay.modules if x.key == "bench")
    # the code floor and the code benches are gone; the walls wear the pack's keyed material
    code_floor = next(o for n, o in obs.items() if n.endswith(": floor"))
    assert not any(m.get("fr_env") == "floor_epoxy" for m in code_floor.data.materials)
    contents = next(o for n, o in obs.items() if n.endswith(": contents"))
    assert "FR_env bench_top" not in {m.name for m in contents.data.materials}
    names = {m.name for m in code_floor.data.materials}
    assert "FRP FACTORY line" in names and "FR_env line_yellow" not in names
    # the walls keep today's one-sided material (a hall is seen into from outside), the cut-away roles theirs
    walls = next(o for n, o in obs.items() if n.endswith(": shell"))
    assert {m.name for m in walls.data.materials} >= {"FR_env wall_panel", "FR_env roof"}
    assert all(m.name.startswith("FR_env") for m in walls.data.materials)
    # another kind the pack does not have: today's hall
    obs = hall(sc, "ASSEMBLY")
    assert surroundings.root_object().get("fr_env_pack") is None
    assert not any(n.startswith("FRP") for names in mat_names(obs).values() for n in names)


def test_the_same_material_key_stays_todays_outside_its_pack_item(pack, use):
    use(pack["pack"])
    new_project()
    hall(bpy.context.scene)
    assert surroundings.material("line_yellow").name == "FR_env line_yellow"
    assert surroundings.material("line_yellow", of="environment:FACTORY").name == "FRP FACTORY line"
    assert surroundings.material("line_yellow", of="environment:QUAY").name == "FR_env line_yellow"
    pack_wall = bpy.data.materials["FRP FACTORY line"]
    pack_wall["fr_env"] = "wall_panel"                 # a one-sided key never takes a pack material
    try:
        assets_scene.forget()
        assert surroundings.material("wall_panel", of="environment:FACTORY").name == "FR_env wall_panel"
    finally:
        pack_wall["fr_env"] = "line_yellow"
        assets_scene.forget()


def test_a_pack_project_is_complete_on_a_client(pack, use, tmp_path):
    use(pack["pack"])
    sc = new_project(size=1.0)
    hall(sc)
    surroundings.add_prop(sc, "PALLET")
    people.add_person(sc, (1.5, 0.0, 0.0), "Anna")
    path = str(tmp_path / "work é" / "Hall.blend")
    os.makedirs(os.path.dirname(path))
    bpy.ops.wm.save_as_mainfile(filepath=path)
    alone = client(path, [pack["pack"]], render=False, tmp=str(tmp_path))
    complete(alone)
    # opened again in the app with no pack at all: the project's copies still answer
    use(pack["none"])
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert any(assets_scene.is_pack(o.data) for o in surroundings.props(sc) if o.data is not None)
    assert surroundings.root_object()["fr_env_pack"] == "environment:FACTORY"


def test_without_the_pack_a_hall_renders_the_same_with_the_pack_beside_it(pack, use, tmp_path):
    def shot(name):
        sc = bpy.context.scene
        sc.render.engine = "CYCLES"
        sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.seed = "CPU", 4, False, 1
        sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 64, 36, 100
        sc.render.filepath = str(tmp_path / name)
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(sc.render.filepath, check_existing=False)
        px = np.array(img.pixels[:])
        bpy.data.images.remove(img)
        return px
    use(pack["none"])
    sc = new_project(size=1.0)
    hall(sc)
    surroundings.add_prop(sc, "PALLET")
    a = shot("none.png")
    path = str(tmp_path / "code.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    use(pack["pack"])
    bpy.ops.wm.open_mainfile(filepath=path)
    assert assets.source(bpy.context.scene) == "code"
    b = shot("with.png")
    assert np.abs(a - b).max() < 1e-6


# ---------------------------------------------------------------------------
# the Person prop's place (0440 row 9, 0455 row 12) and Fit
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("size", [0.3, 3.0])
def test_a_person_prop_stands_beside_the_model_on_the_cameras_side_in_the_frame(pack, use, size):
    use(pack["none"])
    sc = new_project(size=size)
    sc.fresing.props_visible = True
    assert bpy.ops.fresing.prop_add(kind="PERSON") == {"FINISHED"}
    ob = bpy.context.view_layer.objects.active
    assert ob.get(surroundings.PROP_TAG) == "PERSON"
    bpy.context.view_layer.update()
    cam = sc.camera
    corners = props_place._corners(ob, ob.matrix_world)
    assert props_place.in_frame(sc, cam, corners)
    model = cameras.frame_points(sc, "MODEL")[0]
    assert props_place.in_frame(sc, cam, model)
    # on the camera's side: nearer the camera than the model's far side, beside it (not in it)
    c = np.array([0.0, 0.0])
    p = np.array(cam.matrix_world.translation)[:2]
    to_cam = (p - c) / np.linalg.norm(p - c)
    xy = np.array(ob.location[:2])
    assert float((xy - c) @ to_cam) >= -1e-6
    assert np.linalg.norm(xy) > size / 2
    # facing the camera (the figure's front is -y)
    from mathutils import Vector
    front = np.array((ob.matrix_world.to_quaternion() @ Vector((0, -1, 0)))[:2])
    assert front @ to_cam > 0.99
    # beside a small product the person does not fill the picture: the shot is scaled, never the person
    assert abs(ob.dimensions.z - 1.75) < 0.05
    # a second person does not stand in the first
    bpy.ops.fresing.prop_add(kind="PERSON")
    two = bpy.context.view_layer.objects.active
    assert np.linalg.norm(np.array(two.location[:2]) - xy) > 0.4


def test_fit_counts_the_props_shown(pack, use):
    use(pack["none"])
    sc = new_project(size=0.3)
    ob = surroundings.add_prop(sc, "PERSON")           # the script's spot (right-hand row), maybe out of the frame
    ob.location = (3.0, 0.0, 0.0)
    sc.fresing.props_visible = True
    surroundings.set_props_visible(sc, True)
    bpy.context.view_layer.update()
    assert bpy.ops.fresing.camera_fit() == {"FINISHED"}
    bpy.context.view_layer.update()
    assert props_place.in_frame(sc, sc.camera, props_place._corners(ob, ob.matrix_world))
    surroundings.set_props_visible(sc, False)          # hidden props are not counted
    pts = cameras.frame_points(sc, "MODEL")[0]
    assert float(pts[:, 0].max()) < 1.0


def test_without_a_camera_a_prop_keeps_todays_spot(pack, use):
    use(pack["none"])
    sc = new_project()
    bpy.data.objects.remove(sc.camera)
    assert sc.camera is None
    bpy.ops.fresing.prop_add(kind="PALLET")
    ob = bpy.context.view_layer.objects.active
    assert ob.location.x > 0.15                       # the row along the model's right-hand side


# ---------------------------------------------------------------------------
# 0455 row 26: Build keeps a moved person's start; Tab leaves Edit points
# ---------------------------------------------------------------------------

def test_build_keeps_a_person_moved_by_hand_and_tab_leaves_edit_points(pack, use):
    import addon_utils
    from fresing_render.blender import animation, lock
    use(pack["none"])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    sc = bpy.context.scene
    anna, _ben, _box = people.set_up_example(sc)
    bpy.ops.fresing.anim_add()
    a = animation.active(sc)
    animation.bake(sc, a)
    start = np.array(anna.location)
    anna.location.x += 0.5                            # G in the view, at the first frame
    animation.bake(sc, a)
    sc.frame_set(1)
    assert abs(anna.location.x - (start[0] + 0.5)) < 1e-4, (anna.location.x, start[0])
    animation.clear_keys(sc)
    assert abs(people.home(anna)[0] - (start[0] + 0.5)) < 1e-4
    # Edit points: Tab (swallowed outside Full access) leaves it like Done, with the person selected again
    bpy.context.view_layer.objects.active = anna
    anna.select_set(True)
    assert bpy.ops.fresing.person_path_edit() == {"FINISHED"}
    assert bpy.context.mode == "EDIT_CURVE"
    old = lock._SHOWN[0]
    lock._SHOWN[0] = False
    try:
        assert bpy.ops.fresing.blender_key(key="Tab") == {"FINISHED"}
    finally:
        lock._SHOWN[0] = old
    assert bpy.context.mode == "OBJECT" and bpy.context.view_layer.objects.active == anna


# ---------------------------------------------------------------------------
# 0355's update engine: Use the new Fresing looks, and a newer pack (the hooks of assets_scene)
# ---------------------------------------------------------------------------

def test_use_the_new_looks_turns_a_code_projects_props_people_and_hall_to_the_pack(pack, use, tmp_path):
    use(pack["none"])
    sc = new_project(size=2.0)
    hall(sc)
    prop = surroundings.add_prop(sc, "PALLET")
    anna = people.add_person(sc, (2.5, 0.0, 0.0), "Anna")
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "code.blend"))
    reg = use(pack["pack"])
    sc = bpy.context.scene
    sc.fresing.assets_source = "code"
    assert not assets_scene.is_pack(prop.data) and not assets_scene.is_pack(anna.data)   # nothing by itself
    res = assets.apply(sc, reg)
    assert {"prop:PALLET", "person:WORKSHOP", "environment:FACTORY"} <= {c.id for c in res.done}, res
    prop, anna = bpy.data.objects[prop.name], bpy.data.objects[anna.name]
    assert assets_scene.is_pack(prop.data) and anna.data.get(assets_scene.SRC) == "person:WORKSHOP@1.0.0"
    assert surroundings.root_object()["fr_env_pack"] == "environment:FACTORY"
    assert assets.changes(sc, reg) == []


def _newer(item, tag):
    """A copy of a brought pack item as a newer version would bring it (stamped 1.1.0, its meshes marked ``tag``)."""
    new = bpy.data.collections.new(item.name + " 1.1")
    objs = {}
    for ob in item.all_objects:
        c = ob.copy()
        if ob.data is not None:
            c.data = ob.data.copy()
            if ob.type == "MESH":
                c.data["tag"] = tag
        objs[ob] = c
        new.objects.link(c)
    for ob, c in objs.items():
        if ob.parent in objs:
            c.parent = objs[ob.parent]
        for m in c.modifiers:
            if getattr(m, "object", None) in objs:
                m.object = objs[m.object]
    new[assets.STAMP] = {**assets.stamp_of(item), "version": "1.1.0"}
    return new


def test_a_newer_pack_person_and_hall_are_built_from_the_new_copy(pack, use):
    use(pack["pack"])
    sc = new_project(size=2.0)
    hall(sc)
    anna = people.add_person(sc, (2.5, 0.0, 0.0), "Anna")
    fig = next(c for c in bpy.data.collections if assets.stamp_of(c).get("id") == "person:WORKSHOP")
    env = next(c for c in bpy.data.collections if assets.stamp_of(c).get("id") == "environment:FACTORY")
    new_fig, new_env = _newer(fig, "v2"), _newer(env, "v2")
    assets_scene._swap_person(fig, new_fig)
    assert anna.data.get(assets_scene.SRC) == "person:WORKSHOP@1.1.0", anna.data.get(assets_scene.SRC)
    assert assets.STAMP not in anna.data                       # a person's own copy is not a pack datablock
    assets_scene._swap_environment(env, new_env)
    mods = [o for o in surroundings._objects(sc) if ": floor " in o.name or ": bench " in o.name]
    assert mods and all(o.data.get("tag") == "v2" for o in mods)
    assert not assets_scene._PREFER


# ---------------------------------------------------------------------------
# the camera Add prop may move (review finding 4)
# ---------------------------------------------------------------------------

def test_a_keyed_camera_is_not_moved_and_a_person_clicked_outside_the_picture_stays_there(pack, use):
    use(pack["none"])
    sc = new_project(size=0.3)
    cam = sc.camera
    cam.keyframe_insert("location", frame=1)
    before = cam.location.copy()
    bpy.ops.fresing.prop_add(kind="PERSON")
    assert (cam.location - before).length < 1e-9
    cam.animation_data_clear()
    # Add person, clicked far outside the picture: the camera stays (she walks in later)
    loc = cam.location.copy()
    bpy.ops.fresing.person_add(location=(40.0, 40.0, 0.0), at=True)
    assert (cam.location - loc).length < 1e-9
    # clicked half in the picture: the camera moves back
    bpy.ops.fresing.person_add(location=(0.3, 0.0, 0.0), at=True)
    assert (cam.location - loc).length > 0.1
