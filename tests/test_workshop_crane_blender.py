"""Task 0617: the overhead crane in Blender (``blender/workshop_crane.py``) – an app-made model the rest of the app
takes like an imported one: three stacked slide joints with limits, the hook where the shape module says at every
value, the rope reaching the hook block at every hook height through a driver that runs with scripts off, a change of
span / height / capacity in place (the same objects, the same joints), the lead motion "Lift and move", no clash of
the crane with itself along it, and what a project keeps: the crane's choices.

Blender as a Python module; no model file needed (the crane is made by the app).
"""

import json
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, clash, joints, lead_motions, logic  # noqa: E402
from fresing_render.blender import workshop_crane as wc  # noqa: E402
from fresing_render.core import workshop_crane as core  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def scene(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    return sc


def update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def set_values(sc, root, **kw):
    for key, v in kw.items():
        joints.set_value(wc.joint(sc, root, key), v)
    update()


def world_points(ob):
    """The object's points as drawn (modifiers, shape keys and drivers worked out), in the world."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", v)
    ev.to_mesh_clear()
    m = np.array(ob.matrix_world)
    return v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]


def box_of(ob):
    v = world_points(ob)
    return v.min(axis=0), v.max(axis=0)


CRANES = [core.Crane(), core.Crane(span=8.0, capacity_t=5.0, girders=1, rail_z=5.0, length=16.0),
          core.Crane(span=28.0, capacity_t=32.0, rail_z=9.0, length=36.0, control="RADIO")]
IDS = ["15m-10t-double", "8m-5t-single", "28m-32t-double"]


# ----------------------------------------------------------------------------------------------------------------------
# made like an import
# ----------------------------------------------------------------------------------------------------------------------

def test_a_crane_is_a_model_of_the_project(scene):
    root = wc.make(scene)
    assert build.model_roots(scene) == [root] and wc.cranes(scene) == [root] and wc.is_crane(root)
    assert root[build.PROP_KIND] == "assembly" and root[build.PROP_ROOT] and root[build.PROP_UID]
    have = wc.objects(root)
    assert {"bridge", "trolley", "hook"} <= set(have)
    parts = [o for o in have.values() if o.type == "MESH"]
    assert len(parts) >= 12 and all(o[build.PROP_KIND] == "part" for o in parts)
    uids = [o[build.PROP_UID] for o in have.values()] + [root[build.PROP_UID]]
    assert len(set(uids)) == len(uids)                                       # every object its own part ID
    # the tree: runway under the root, trolley on the bridge, hook on the trolley
    assert build.logical_parent(have["runway"]) == root and build.logical_parent(have["bridge"]) == have["runway"]
    assert build.logical_parent(have["trolley"]) == have["bridge"]
    assert build.logical_parent(have["hook"]) == have["trolley"]
    assert have["runway/Runway beams"].parent is have["runway"] and have["hook/Hook block"].parent is have["hook"]
    # nothing is placed by an object's own matrix: the sizes live in the meshes (a change moves no object)
    for o in have.values():
        assert np.allclose(np.array(o.matrix_world), np.eye(4), atol=1e-5), o.name
    # the choices, and only those, on the root
    c = wc.crane_of(root)
    assert json.loads(root[wc.TAG]) == c.to_data() and c.span == 15.0 and c.girders == 2
    # every part has a look: a material in slot 0 and a group in 3 Looks
    for o in parts:
        assert o.material_slots and o.material_slots[0].material is not None, o.name
    assert {"Crane paint", "Crane rails", "Crane hook"} <= {g.name for g in scene.fresing.groups}
    assert logic.Tree(scene) is not None                                     # the part tree reads it


def test_the_triangles_in_blender_are_the_shape_modules(scene):
    root = wc.make(scene, CRANES[1])
    n = sum(len(o.data.polygons) for o in wc.objects(root).values() if o.type == "MESH")
    assert n == core.triangles(wc.crane_of(root))


@pytest.mark.parametrize("crane", CRANES, ids=IDS)
def test_three_stacked_slide_joints_with_limits(scene, crane):
    root = wc.make(scene, crane)
    c = wc.crane_of(root)
    lim = core.sizes(c).limits
    js = {k: wc.joint(scene, root, k) for k in ("bridge", "trolley", "hoist")}
    assert all(j is not None and j.kind == "SLIDE" and j.use_limits for j in js.values())
    assert [j.name for j in js.values()] == [f"{c.name} {k}" for k in ("bridge", "trolley", "hoist")]
    for k, j in js.items():
        assert (j.slide_min, j.slide_max) == pytest.approx(lim[k], abs=1e-5)
        assert joints.get_value(j) == 0.0
    # each rides on the one before: the bridge takes the trolley and the hook along, the trolley the hook
    block = wc.objects(root)["hook/Hook block"]
    frame = next(o for k, o in wc.objects(root).items() if k.startswith("trolley/"))
    b0, f0 = Vector(block.matrix_world.translation), Vector(frame.matrix_world.translation)
    set_values(scene, root, bridge=3.0)
    assert (block.matrix_world.translation - b0 - Vector((3, 0, 0))).length < 1e-5
    assert (frame.matrix_world.translation - f0 - Vector((3, 0, 0))).length < 1e-5
    set_values(scene, root, trolley=-1.5)
    assert (block.matrix_world.translation - b0 - Vector((3, -1.5, 0))).length < 1e-5
    assert (frame.matrix_world.translation - f0 - Vector((3, -1.5, 0))).length < 1e-5
    set_values(scene, root, hoist=2.0)
    assert (block.matrix_world.translation - b0 - Vector((3, -1.5, -2.0))).length < 1e-5
    assert (frame.matrix_world.translation - f0 - Vector((3, -1.5, 0))).length < 1e-5
    assert not joints.free_moves(scene)                                      # nothing reads as moved by hand


@pytest.mark.parametrize("crane", CRANES, ids=IDS)
def test_the_hook_is_where_the_shape_module_says(scene, crane):
    root = wc.make(scene, crane, at=(4.0, -2.0, 0.0))
    c = wc.crane_of(root)
    s = core.sizes(c)
    lim = s.limits
    block = wc.objects(root)["hook/Hook block"]
    for fb, ft, fh in ((0, 0.5, 0), (1, 0, 1), (0.4, 1, 0.3), (0.9, 0.2, 0.75)):
        vals = {k: lim[k][0] + f * (lim[k][1] - lim[k][0]) for k, f in zip(("bridge", "trolley", "hoist"), (fb, ft, fh))}
        set_values(scene, root, **vals)
        p = wc.hook_point(scene, root)
        want = Vector(core.hook_point(c, vals["bridge"], vals["trolley"], vals["hoist"])) + Vector((4.0, -2.0, 0.0))
        assert (p - want).length < 1e-4
        lo, hi = box_of(block)
        assert lo[0] - 1e-3 < p.x < hi[0] + 1e-3 and lo[1] - 1e-3 < p.y < hi[1] + 1e-3      # the block hangs over it
        assert lo[2] < p.z < hi[2]                                           # the seat is inside the hook's height
    set_values(scene, root, hoist=lim["hoist"][1])
    assert wc.hook_point(scene, root).z == pytest.approx(c.hook_low, abs=1e-4)             # down to the lowest asked


# ----------------------------------------------------------------------------------------------------------------------
# the rope
# ----------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("crane", CRANES, ids=IDS)
def test_the_rope_reaches_the_block_at_every_hook_height(scene, crane):
    root = wc.make(scene, crane)
    c = wc.crane_of(root)
    s = core.sizes(c)
    have = wc.objects(root)
    rope, block = have["rope/Hoist rope"], have["hook/Hook block"]
    top = s.z_rope
    lim = s.limits["hoist"]
    for h in np.linspace(lim[0], lim[1], 7):
        set_values(scene, root, hoist=float(h))
        v = world_points(rope)
        zb = s.z_rope - s.block_gap - h                                      # the block's sheave axis
        assert v[:, 2].max() == pytest.approx(top, abs=2e-3)                 # hangs from the trolley, as before
        assert v[:, 2].min() == pytest.approx(zb, abs=2e-3)                  # ends at the block's sheaves
        lo, hi = box_of(block)
        assert lo[2] < v[:, 2].min() < hi[2]
        # straight falls: only two heights, and each fall's lower end under its upper end (2 and 4 falls exactly; on
        # 8 falls the ropes from the drum lean by less than a sheave's width, as a real reeving's fleet angle)
        low = v[v[:, 2] < zb + 1e-3]
        high = v[v[:, 2] > top - 1e-3]
        assert len(low) == len(high) == len(v) // 2
        lean = 1e-4 if s.falls < 8 else 1.5 * s.sheave_w
        assert np.allclose(np.sort(low[:, 0]), np.sort(high[:, 0]), atol=lean)
        assert np.allclose(np.sort(low[:, 1]), np.sort(high[:, 1]), atol=lean)
        assert abs(low[:, :2].mean(axis=0) - high[:, :2].mean(axis=0)).max() < 1e-4       # the block hangs plumb


def test_the_rope_hangs_on_the_hoist_joint_without_python(scene):
    """Task 0803c: a Hook modifier holds the falls' lower ends – no driver, no shape key, nothing for scripts to run."""
    root = wc.make(scene)
    rope = wc.objects(root)["rope/Hoist rope"]
    assert rope.data.shape_keys is None and rope.animation_data is None
    assert [m.type for m in rope.modifiers] == ["HOOK"] and wc.rope_hooked(rope)
    j = wc.joint(scene, root, "hoist")
    assert rope.modifiers[0].object == j.motion
    s = core.sizes(wc.crane_of(root))
    assert j.swing_top == pytest.approx(s.block_gap, abs=1e-6)
    assert np.allclose(np.array(rope.matrix_basis), np.eye(4))               # the object itself is not moved or scaled
    assert clash.left_out(rope, scene)                                       # it touches the sheaves by design
    set_values(scene, root, hoist=3.0)
    assert world_points(rope)[:, 2].min() == pytest.approx(s.z_rope - s.block_gap - 3.0, abs=1e-4)


# ----------------------------------------------------------------------------------------------------------------------
# a change in place
# ----------------------------------------------------------------------------------------------------------------------

def test_a_change_of_span_height_and_capacity_keeps_the_objects_and_the_joints(scene):
    root = wc.make(scene)
    names = {k: o.name for k, o in wc.objects(root).items()}
    pointers = {k: o.as_pointer() for k, o in wc.objects(root).items()}
    jn = [j.name for j in scene.fresing.joints]
    set_values(scene, root, bridge=5.0, trolley=2.0, hoist=1.5)
    n_objects = len(bpy.data.objects)
    new = wc.crane_of(root)
    new.span, new.rail_z, new.capacity_t = 22.0, 8.0, 16.0
    assert wc.remake(scene, root, new) is root
    update()
    have = wc.objects(root)
    c = wc.crane_of(root)
    assert (c.span, c.rail_z, c.capacity_t) == (22.0, 8.0, 16.0)
    for k, name in names.items():                                            # every object that was there still is
        assert k in have and have[k].name == name and have[k].as_pointer() == pointers[k], k
    assert len(bpy.data.objects) >= n_objects                                # (a bigger crane may gain a walkway)
    assert [j.name for j in scene.fresing.joints] == jn                      # the same three joints
    vals = {k: joints.get_value(wc.joint(scene, root, k)) for k in ("bridge", "trolley", "hoist")}
    assert vals == pytest.approx({"bridge": 5.0, "trolley": 2.0, "hoist": 1.5})            # … at their values
    lim = core.sizes(c).limits
    for k in lim:
        j = wc.joint(scene, root, k)
        assert (j.slide_min, j.slide_max) == pytest.approx(lim[k], abs=1e-5)
    # the new sizes show: the rails' tops at the new height, the girders over the new span
    lo, hi = box_of(have["runway/Runway rails"])
    assert hi[1] - lo[1] > 22.0 and hi[2] == pytest.approx(8.0, abs=1e-3)
    assert wc.hook_point(scene, root).z == pytest.approx(core.sizes(c).hook_high - 1.5, abs=1e-4)
    assert not joints.free_moves(scene)
    set_values(scene, root, bridge=0.0, trolley=0.0, hoist=0.0)
    for o in have.values():                                                  # no object was moved for the new sizes
        assert np.allclose(np.array(o.matrix_world), np.eye(4), atol=1e-5), o.name


def test_a_smaller_crane_brings_the_values_inside_its_limits(scene):
    root = wc.make(scene, core.Crane(span=20.0, length=30.0))
    lim = core.sizes(wc.crane_of(root)).limits
    set_values(scene, root, bridge=lim["bridge"][1], trolley=lim["trolley"][1], hoist=lim["hoist"][1])
    new = wc.crane_of(root)
    new.span, new.length, new.rail_z = 8.0, 14.0, 4.0
    wc.remake(scene, root, new)
    update()
    lim = core.sizes(wc.crane_of(root)).limits
    for k in lim:
        v = joints.get_value(wc.joint(scene, root, k))
        assert lim[k][0] - 1e-6 <= v <= lim[k][1] + 1e-6, k


def test_single_and_double_girder_swap_only_their_own_pieces(scene):
    root = wc.make(scene)
    double = set(wc.objects(root))
    new = wc.crane_of(root)
    new.girders, new.control = 1, "RADIO"
    wc.remake(scene, root, new)
    single = set(wc.objects(root))
    assert {"bridge", "trolley", "hook", "hook/Hook block", "rope/Hoist rope", "bridge/Girders"} <= single & double
    assert "bridge/Crab rails" in double - single and not any(k.startswith("pendant/") for k in single)
    assert all(wc.joint(scene, root, k) is not None for k in ("bridge", "trolley", "hoist"))
    rope = wc.objects(root)["rope/Hoist rope"]
    assert wc.rope_hooked(rope) and rope.modifiers[0].object == wc.joint(scene, root, "hoist").motion   # hung again
    assert wc.joint(scene, root, "hoist").swing_top == pytest.approx(core.sizes(wc.crane_of(root)).block_gap, abs=1e-6)
    new.girders, new.control = 2, "PENDANT"
    wc.remake(scene, root, new)
    assert set(wc.objects(root)) == double
    n = sum(len(o.data.polygons) for o in wc.objects(root).values() if o.type == "MESH")
    assert n == core.triangles(wc.crane_of(root))


def test_two_cranes_and_taking_one_out(scene):
    a = wc.make(scene)
    b = wc.make(scene, core.Crane(span=10.0, capacity_t=3.2, girders=1), at=Matrix.Translation((0, 30, 0)))
    assert a.name != b.name and wc.crane_of(a).name != wc.crane_of(b).name
    assert a[build.PROP_UID] != b[build.PROP_UID] and len(scene.fresing.joints) == 6
    assert len({j.name for j in scene.fresing.joints}) == 6
    set_values(scene, b, bridge=2.0)
    assert joints.get_value(wc.joint(scene, a, "bridge")) == 0.0
    assert wc.hook_point(scene, b).y == pytest.approx(30.0, abs=1e-4)
    wc.remove(scene, a)
    assert wc.cranes(scene) == [b] and len(scene.fresing.joints) == 3
    assert all(wc.joint(scene, b, k) is not None for k in ("bridge", "trolley", "hoist"))
    wc.remove(scene, b)
    assert not wc.cranes(scene) and not scene.fresing.joints and not [o for o in bpy.data.objects if wc.PART in o]


# ----------------------------------------------------------------------------------------------------------------------
# the lead motion, the animation, the clash check
# ----------------------------------------------------------------------------------------------------------------------

def lift(scene, root):
    c = wc.crane_of(root)
    pick, place = Vector((6.0, -4.0, 1.2)), Vector((17.0, 3.5, 2.0))
    return c, pick, place, wc.lift_and_move(scene, root, pick, place)


def test_lift_and_move_takes_the_hook_from_pick_to_place(scene):
    root = wc.make(scene, core.Crane(length=30.0))
    c, pick, place, lm = lift(scene, root)
    s = core.sizes(c)
    assert lm.name == wc.LIFT_AND_MOVE and not [r for r in lm.rows if lead_motions.row_problem(scene, r)]
    lm.position = 0.0
    update()
    assert (wc.hook_point(scene, root) - pick).length < 1e-3
    lm.position = 50.0
    update()
    p = wc.hook_point(scene, root)
    assert p.z == pytest.approx(s.hook_high - 0.5, abs=1e-3)                 # travelling high
    assert pick.x < p.x < place.x and pick.y < p.y < place.y
    lm.position = 100.0
    update()
    assert (wc.hook_point(scene, root) - place).length < 1e-3
    # the hook never goes down while it travels: its height along the slider is up, level, down
    z = []
    for pos in range(0, 101, 4):
        lm.position = float(pos)
        update()
        z.append(wc.hook_point(scene, root).z)
    top = int(np.argmax(z))
    assert all(b >= a - 1e-6 for a, b in zip(z[:top], z[1:top + 1]))
    assert all(b <= a + 1e-6 for a, b in zip(z[top:], z[top + 1:]))


def test_the_animation_plays_it_and_the_crane_does_not_clash_with_itself(scene):
    root = wc.make(scene, core.Crane(length=30.0))
    c, pick, place, lm = lift(scene, root)
    a = scene.fresing.animations.add()
    a.name, a.fps = "Lift", "25"
    lead_motions.add_step(scene, a, lm, 0.0, 100.0, start=0.0, seconds=6.0)
    lm.position = 0.0                                                        # the animation starts over the pick
    update()
    r = animation.bake(scene, a)
    assert not r["warnings"]
    scene.frame_set(scene.frame_start)
    update()
    assert (wc.hook_point(scene, root) - pick).length < 2e-3
    scene.frame_set(scene.frame_end)
    update()
    assert (wc.hook_point(scene, root) - place).length < 2e-3
    rope = wc.objects(root)["rope/Hoist rope"]
    s = core.sizes(c)
    assert world_points(rope)[:, 2].min() == pytest.approx(place.z + (s.z_rope - s.block_gap - s.hook_high), abs=3e-3)
    rows = clash.check(scene, store=False).rows
    assert not rows, [(x.a, x.b, round(x.depth * 1000, 2)) for x in rows][:5]


# ----------------------------------------------------------------------------------------------------------------------
# what a project keeps
# ----------------------------------------------------------------------------------------------------------------------

def test_save_and_reopen_keeps_the_crane(scene, tmp_path):
    root = wc.make(scene, core.Crane(span=12.0, capacity_t=5.0, girders=1, colour="RAL 5015"))
    name = root.name
    set_values(scene, root, bridge=4.0, trolley=-1.0, hoist=2.5)
    before = wc.hook_point(scene, root).copy()
    data = wc.crane_of(root).to_data()
    path = os.path.join(str(tmp_path), "crane.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    update()
    root = bpy.data.objects[name]
    assert wc.cranes(sc) == [root] and wc.crane_of(root).to_data() == data
    assert (wc.hook_point(sc, root) - before).length < 1e-4
    rope = wc.objects(root)["rope/Hoist rope"]
    s = core.sizes(wc.crane_of(root))
    assert world_points(rope)[:, 2].min() == pytest.approx(s.z_rope - s.block_gap - 2.5, abs=2e-3)
    new = wc.crane_of(root)                                                  # … and it can still be changed
    new.span = 14.0
    wc.remake(sc, root, new)
    update()
    assert wc.crane_of(root).span == 14.0
    assert [joints.get_value(wc.joint(sc, root, k)) for k in ("bridge", "trolley", "hoist")] == \
        pytest.approx([4.0, -1.0, 2.5])


def test_choices_that_cannot_be_made_are_fitted_not_refused(scene):
    root = wc.make(scene, core.Crane(span=80.0, capacity_t=500.0, rail_z=1.0, girders=7))
    c = wc.crane_of(root)
    assert core.SPAN[0] <= c.span <= core.SPAN[1] and core.CAPACITY[0] <= c.capacity_t <= core.CAPACITY[1]
    assert c.girders in (1, 2) and not core.problems(c)
    root[wc.TAG] = "not json"                                            # a damaged tag still gives a crane
    assert isinstance(wc.crane_of(root), core.Crane)


# ----------------------------------------------------------------------------------------------------------------------
# the owner's pictures (tools/workshop_crane_pictures.py)
# ----------------------------------------------------------------------------------------------------------------------

def test_the_picture_script_renders_a_picture(scene, tmp_path):
    import importlib.util
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools", "workshop_crane_pictures.py")
    spec = importlib.util.spec_from_file_location("workshop_crane_pictures", path)
    workshop_crane_pictures = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(workshop_crane_pictures)
    out = str(tmp_path / "pictures")
    os.makedirs(out)
    workshop_crane_pictures.pictures(out, 192, "draft", ["hook"], 2)
    png = os.path.join(out, "3_hook.png")
    assert os.path.isfile(png) and os.path.getsize(png) > 2000
    img = bpy.data.images.load(png)
    px = np.array(img.pixels[:]).reshape(-1, 4)[:, :3]
    assert img.size[0] == 192 and px.std() > 0.02                            # a picture, not one flat colour
    sc = bpy.context.scene
    assert len(wc.cranes(sc)) == 1 and any(o.name.startswith("Corbel") for o in sc.objects)     # its hall shell


# ----------------------------------------------------------------------------------------------------------------------
# colours by section, and the radio remote (the owner's wishes on the first pictures, 11 Dec 2026)
# ----------------------------------------------------------------------------------------------------------------------

def group_of(scene, ob):
    return scene.fresing.groups.get(ob[build.PROP_GROUP])


def test_the_sections_are_groups_with_the_cranes_colours(scene):
    root = wc.make(scene)                                                    # start colours: the shared groups
    have = wc.objects(root)
    names = {k: have[k][build.PROP_GROUP] for k in ("bridge/Girders", "trolley/Trolley frame", "hook/Hook block",
                                                    "runway/Runway beams")}
    assert names == {"bridge/Girders": "Crane paint", "trolley/Trolley frame": "Crane trolley",
                     "hook/Hook block": "Crane hook block", "runway/Runway beams": "Crane runway"}
    assert [group_of(scene, have[k]).color for k in names] == ["RAL 1003", "RAL 1003", "RAL 1003", "RAL 7001"]
    two = wc.make(scene, core.Crane(colour="RAL 5010", colour_trolley="RAL 2004", colour_runway="RAL 6011"),
                  at=(0.0, 40.0, 0.0))
    h2 = wc.objects(two)
    got = {k: (h2[k][build.PROP_GROUP], group_of(scene, h2[k]).color) for k in names}
    assert got == {"bridge/Girders": ("Crane paint RAL 5010", "RAL 5010"),
                   "trolley/Trolley frame": ("Crane trolley RAL 2004", "RAL 2004"),
                   "hook/Hook block": ("Crane hook block RAL 5010", "RAL 5010"),     # follows the bridge
                   "runway/Runway beams": ("Crane runway RAL 6011", "RAL 6011")}
    assert {k: have[k][build.PROP_GROUP] for k in names} == names            # the first crane kept its own
    for k in names:
        assert h2[k].material_slots[0].material is not have[k].material_slots[0].material


def test_a_new_section_colour_repaints_only_that_section(scene):
    root = wc.make(scene)
    have = wc.objects(root)
    c = wc.crane_of(root)
    c.colour_hook = "RAL 2004"
    wc.remake(scene, root, c)
    assert have["hook/Hook block"][build.PROP_GROUP] == "Crane hook block RAL 2004"
    assert group_of(scene, have["hook/Hook block"]).color == "RAL 2004"
    assert have["bridge/Girders"][build.PROP_GROUP] == "Crane paint"
    assert have["trolley/Trolley frame"][build.PROP_GROUP] == "Crane trolley"
    assert wc.crane_of(root).colour_hook == "RAL 2004"
    c.colour_hook = ""                                                       # back to "as the bridge"
    wc.remake(scene, root, c)
    assert have["hook/Hook block"][build.PROP_GROUP] == "Crane hook block"
    # a part the user moved to a group of their own stays there through a new colour
    mine = logic.ensure_group(scene.fresing, "My own red")
    have["trolley/Trolley frame"]["fr_group_manual"] = mine.name
    have["trolley/Trolley frame"][build.PROP_GROUP] = mine.name
    c.colour_trolley = "RAL 6011"
    wc.remake(scene, root, c)
    assert have["trolley/Trolley frame"][build.PROP_GROUP] == "My own red"


def test_the_radio_remote_is_an_object_the_user_may_move(scene):
    root = wc.make(scene, core.Crane(control="RADIO"), at=(3.0, 2.0, 0.0))
    update()
    have = wc.objects(root)
    c = wc.crane_of(root)
    rem, stand = have["remote/Radio remote"], have["remote/Remote stand"]
    assert "bridge/Pendant" not in have and "pendant/Pendant" not in have
    assert rem.parent is have["runway"] and stand.parent is have["runway"]   # they stand still
    x, y, zs = core.remote_place(c)
    assert (rem.matrix_world.translation - Vector((3.0 + x + 0.01, 2.0 + y, zs + 0.0005))).length < 1e-5
    assert not any(rem.lock_location) and not any(rem.lock_rotation) and all(stand.lock_location)
    lo, hi = box_of(rem)
    slo, shi = box_of(stand)
    assert lo[2] > shi[2] - 0.021 and lo[2] == pytest.approx(zs + 0.0005, abs=1e-4)      # it lies on the shelf
    assert not joints.free_moves(scene)                                      # where it was made is its rest place
    # moved by hand – into somebody's hands: a change of the crane leaves it there
    rem.matrix_basis = Matrix.Translation((6.0, 1.0, 1.1)) @ Matrix.Rotation(0.4, 4, "Z")
    update()
    assert list(joints.free_moves(scene)) == [rem.name]
    was = rem.matrix_world.copy()
    c.span = 20.0
    wc.remake(scene, root, c)
    update()
    assert wc.objects(root)["remote/Radio remote"] is rem
    assert np.allclose(np.array(rem.matrix_world), np.array(was), atol=1e-6)
    assert box_of(stand)[0][1] == pytest.approx(2.0 - (10.0 - 0.6) - 0.12, abs=2e-3)     # the stand went with the rail
    # left out of the scene, and in again: at its stand
    c.remote = False
    wc.remake(scene, root, c)
    assert not [k for k in wc.objects(root) if k.startswith("remote/")]
    c.remote = True
    wc.remake(scene, root, c)
    update()
    rem = wc.objects(root)["remote/Radio remote"]
    x, y, zs = core.remote_place(wc.crane_of(root))
    assert (rem.matrix_world.translation - Vector((3.0 + x + 0.01, 2.0 + y, zs + 0.0005))).length < 1e-5
    # a pendant instead: no remote
    c.control = "PENDANT"
    wc.remake(scene, root, c)
    assert not [k for k in wc.objects(root) if k.startswith("remote/")] and "pendant/Pendant" in wc.objects(root)


def test_a_radio_crane_with_its_remote_does_not_clash(scene):
    root = wc.make(scene, core.Crane(length=30.0, control="RADIO"))
    _c, _pick, _place, lm = lift(scene, root)
    a = scene.fresing.animations.add()
    a.name, a.fps = "Lift", "25"
    lead_motions.add_step(scene, a, lm, 0.0, 100.0, start=0.0, seconds=4.0)
    lm.position = 0.0
    update()
    assert not animation.bake(scene, a)["warnings"]
    rows = clash.check(scene, store=False).rows
    assert not rows, [(x.a, x.b, round(x.depth * 1000, 2)) for x in rows][:5]
