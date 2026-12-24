"""Task 0859a: the parts library in the scene (``blender/parts.py``) – a part is a model like an imported one: made,
changed, fixed to a machine's part, copied, hidden, X-rayed, painted, checked for clashes, updated beside, exported.
Blender as a module; a real Ctrl+Z: ``parts_undo_child.py`` in the real Blender. The kinds themselves:
``test_parts_kinds.py``."""

import json
import math
import os
import re
import subprocess

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, build, clash, copy, decals, faces, joints, logic, parts,  # noqa: E402
                                    place, remove, vessel_motion, workspaces)
from fresing_render.core import parts as core  # noqa: E402
from fresing_render.core.parts import shapes  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
CRANE_A, CRANE_B = (os.path.join(HERE, "data", f"test_crane_{x}.step") for x in "ab")
BLENDER = os.path.expanduser("~/blender-5.2.3/blender-5.2.3-linux-x64/blender")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def empty():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    scene = bpy.context.scene
    workspaces.use_all(scene)
    return scene


@pytest.fixture()
def crane(empty):
    """The test crane with a joint on its boom."""
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    scene = bpy.context.scene
    asm = named(scene, "BOOM.ASM")
    pin = asm.matrix_world.translation.copy()
    joints.create(scene, "ROTATE", [asm], pin, Vector((0, 1, 0)), name="Boom")
    return scene


def named(scene, name, root=None):
    return next(o for o in scene.objects if o.get(build.PROP_NAME) == name and (root is None or build.model_root_of(o) == root))


def update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def close(a, b, tol=2e-5):
    return max(abs(a[r][c] - b[r][c]) for r in range(3) for c in range(4)) < tol


def size(ob):
    """The box of a part in mm, its own frame."""
    co = np.empty(len(ob.data.vertices) * 3, np.float32)
    ob.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3) * 1000
    return co.max(0) - co.min(0)


def beam(root):
    return next(o for k, o in parts.objects(root).items() if k.startswith("/"))


# ---------------------------------------------------------------------------------------------------- made and changed

@pytest.mark.parametrize("kind", sorted(core.kinds()))
def test_every_kind_is_a_model_like_an_imported_one(empty, kind):
    scene = empty
    k = core.get(kind)
    root = parts.make(scene, kind, at=(1, 2, 3))
    s = scene.fresing
    obs = parts.objects(root)
    meshes = [o for o in obs.values() if o.type == "MESH"]
    assert root in build.model_roots(scene) and s.model_count == 1 and meshes
    assert [r.obj for r in s.tree][0] == root and len(s.tree) >= 1 + len(meshes) - 1
    assert root.matrix_world.translation == Vector((1, 2, 3))
    for o in meshes:
        me = o.data
        assert not me.validate(verbose=False), o.name
        g = s.groups[o[build.PROP_GROUP]]
        assert g.count and o.material_slots[0].material is not None and o.material_slots[0].link == "OBJECT"
        starts, axes, af = me["fr_face_starts"], me["fr_axes"], me["fr_axis_faces"]
        assert starts[0] == 0 and starts[-1] == len(me.polygons) and len(axes) % 7 == 0 and len(af) % 3 == 0
        assert len(me["fr_axis_radii"]) == len(af) // 3
    assert len({o[build.PROP_UID] for o in [root, *obs.values()]}) == 1 + len(obs)
    # only the choices are stored
    d = json.loads(root[parts.TAG])
    assert d == {"kind": kind, "v": k.version, "s": k.settle(k.start).s}


def test_a_changed_size_keeps_the_objects_their_look_and_their_name(empty):
    scene = empty
    root = parts.make(scene, "beam", {"length": 2000})
    ob = beam(root)
    before = (ob.name, ob[build.PROP_UID], root.name)
    w = size(ob)
    assert w[2] == pytest.approx(2000, abs=0.01) or max(w) == pytest.approx(2000, abs=0.01)
    grp = logic.ensure_group(scene.fresing, "My own")
    ob["fr_group_manual"] = grp.name
    logic.apply_rules(scene, objs=[ob])
    assert parts.change(scene, root, {"length": 3500}) == ""
    assert (beam(root).name, beam(root)[build.PROP_UID], root.name) == before
    assert max(size(beam(root))) == pytest.approx(3500, abs=0.01)
    assert beam(root)[build.PROP_GROUP] == "My own"
    assert parts.settings(root)["length"] == 3500
    me = beam(root).data
    assert parts.change(scene, root, {"length": 3500}) == "" and beam(root).data == me        # nothing to do: nothing done
    assert not [m for m in bpy.data.meshes if m.users == 0]


def test_nothing_kept_from_the_old_shape(empty):
    """A size changes in the mesh there is (another mesh would cost 1.6 s in a big project); what the app keeps per mesh –
    the hover's points and box, the measured faces, the decals' and the lifting plan's readings – is read afresh."""
    from fresing_render.blender import hover, lifting, lifting_plan, measure
    root = parts.make(empty, "beam", {"length": 2000})
    ob, me = beam(root), beam(root).data
    n, names = len(bpy.data.meshes), []

    def read():
        bpy.context.view_layer.update()
        names.append(me.name)
        lo, hi = hover._mesh_box(me)
        assert max(np.ptp(np.array(hover._mesh(me)[3]), axis=0)) == pytest.approx(max(size(ob)) / 1000, abs=1e-5)
        assert max(np.array(hi) - np.array(lo)) == pytest.approx(max(size(ob)) / 1000, abs=1e-5)
        return (measure.data_of(me), lifting._solid_of(ob), lifting_plan._support_of(ob).tobytes())
    a = read()
    counts = len(me.vertices), len(me.polygons)
    parts.change(empty, root, {"length": 2600})
    b = read()
    assert beam(root).data == me and len(bpy.data.meshes) == n and (len(me.vertices), len(me.polygons)) == counts
    assert names[0] != names[1]
    assert a[0] is not b[0] and a[1] is not b[1] and a[2] != b[2]


def test_what_a_size_brings_and_takes(empty):
    """A pipe's flanges come and go: objects made, removed, the tree and the groups agree."""
    scene = empty
    root = parts.make(scene, "pipe")
    n = {}
    for v in ("none", "both", "first", "both"):
        parts.change(scene, root, {"ends": v, "bolts": v != "none"})
        obs = parts.objects(root)
        n.setdefault(v, len(obs))
        assert n[v] == len(obs)
        assert len(logic.cached_tree(scene).descendants(root)) == len(obs)
        assert all(o.material_slots[0].material for o in obs.values() if o.type == "MESH")
    assert n["none"] == 1 < n["both"]


def test_a_part_keeps_its_shape_until_the_new_one_is_taken(empty, monkeypatch, tmp_path):
    scene = empty
    root = parts.make(scene, "beam")
    assert not parts.is_old(root)
    k = core.get("beam")
    drawn = type(k).parts
    monkeypatch.setattr(type(k), "version", k.version + 1)
    calls = []
    monkeypatch.setattr(type(k), "parts", lambda self, s: calls.append(1) or drawn(self, s))
    path = str(tmp_path / "p.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    root = parts.roots(scene)[0]
    assert parts.is_old(root) and not calls                     # opened: nothing made again
    parts.take_new(scene, root)
    assert calls and not parts.is_old(root)


def test_a_part_of_a_newer_app_stays_and_says_so(empty):
    scene = empty
    root = parts.make(scene, "beam")
    for d in ({"kind": "spaceship", "v": 1, "s": {}}, {"kind": "beam", "v": 99, "s": {}}):
        root[parts.TAG] = json.dumps(d)
        assert not parts.is_old(root)
        with pytest.raises(parts.PartError, match="newer version"):
            parts.change(scene, root, {"length": 10})
    with pytest.raises(parts.PartError):
        parts.make(scene, "spaceship")


def test_nonsense_settings_make_a_part_all_the_same(empty):
    root = parts.make(empty, "gears", {"m": "x", "z1": -4, "z2": math.nan, "w": 0})
    s = parts.settings(root)
    assert set(s) == set(core.get("gears").start) and s["z1"] == 8
    with pytest.raises(KeyError, match="no setting"):
        parts.change(empty, root, {"nothing": 1})
    with pytest.raises(ValueError):
        parts.make(empty, "beam", at=(math.nan, 0, 0))
    assert len(parts.roots(empty)) == 1 and len(empty.collection.children) == 1


def test_two_of_a_kind_have_names_and_ids_of_their_own(empty):
    a, b = parts.make(empty, "bolt"), parts.make(empty, "bolt")
    assert a[build.PROP_NAME] != b[build.PROP_NAME]
    assert not {o[build.PROP_UID] for o in parts.objects(a).values()} & {o[build.PROP_UID] for o in parts.objects(b).values()}


# ---------------------------------------------------------------------------------------------------- joints

def test_make_it_turn_and_other_sizes_keep_it_turning(empty):
    scene = empty
    M = Matrix.LocRotScale(Vector((1, 2, 3)), Matrix.Rotation(0.7, 3, "X"), None)
    root = parts.make(scene, "gears", {"m": 4, "z1": 24, "z2": 48}, at=M, turns=True)
    s = scene.fresing
    one, two = (joints.find(scene, n) for n in parts.turns(scene, root))
    assert two.follows == one.name and two.couple_ratio == pytest.approx(-0.5)
    joints.set_value(one, 1.0)
    update()
    c = parts.kind_of(root).centre(parts.settings(root)) / 1000
    assert (two.frame.matrix_world.translation - M @ Vector((c, 0, 0))).length < 1e-6
    parts.change(scene, root, {"z1": 12, "z2": 60, "m": 6})
    update()
    one, two = (joints.find(scene, n) for n in parts.turns(scene, root))
    c = parts.kind_of(root).centre(parts.settings(root)) / 1000
    assert len(s.joints) == 2 and joints.get_value(one) == pytest.approx(1.0) and joints.get_value(two) == pytest.approx(-0.2)
    assert (two.frame.matrix_world.translation - M @ Vector((c, 0, 0))).length < 1e-6
    # the second gear turned about its own middle: the middle of its box stands on the axis
    ob = parts.objects(root)["Gear 2/Gear"]
    co = np.empty(len(ob.data.vertices) * 3, np.float32)
    ob.data.vertices.foreach_get("co", co)
    mid = ob.matrix_world @ Vector(co.reshape(-1, 3).mean(0).tolist())
    assert (M.inverted() @ mid - Vector((c, 0, 0))).xy.length < 1e-3
    joints.set_value(one, 0.0)
    update()
    assert close(ob.matrix_world, M)
    # a joint the user took away stays away; Make it turn brings it back
    joints.remove(scene, joints.find(scene, two.name))
    parts.change(scene, root, {"z2": 40})
    assert len(parts.turns(scene, root)) == 1
    parts.turn(scene, root)
    assert len(parts.turns(scene, root)) == 2
    parts.turn(scene, root, on=False)
    assert not parts.turns(scene, root) and not len(s.joints)
    assert close(parts.objects(root)["Gear 2/Gear"].matrix_world, M)


def test_a_beam_does_not_turn(empty):
    root = parts.make(empty, "beam")
    assert not parts.can_turn(root)
    with pytest.raises(parts.PartError):
        parts.turn(empty, root)


def test_gears_turn_through_each_other_without_a_clash(empty):
    """The app's own clash check over a built turn: the teeth run free."""
    scene = empty
    root = parts.make(scene, "gears", {"m": 5, "z1": 9, "z2": 20}, turns=True)
    s = scene.fresing
    assert bpy.ops.fresing.anim_add() == {"FINISHED"}
    s.joints_index = 0
    assert bpy.ops.fresing.block_add(kind="JOINT") == {"FINISHED"}
    a = s.animations[s.animations_index]
    b = a.blocks[0]
    b.joint = parts.turns(scene, root)[0]
    b.duration, b.to_angle = 1.0, 2 * math.pi / 9
    animation.bake(scene, a)
    run = clash.check(scene)
    assert not [r for r in run.rows if r.kind == "CLASH"], [(r.a, r.b, r.depth) for r in run.rows]
    animation.clear_keys(scene)


# ---------------------------------------------------------------------------------------------------- on a machine

def boom_up(scene, deg):
    joints.set_value(joints.find(scene, "Boom"), math.radians(deg), use_limits=False)
    update()


def test_fixed_to_a_part_it_rides_along(crane):
    scene = crane
    boom = named(scene, "BOOM")
    boom_up(scene, 10)
    at = boom.matrix_world @ Matrix.Translation((0.3, 0, 0.2))
    root = parts.make(scene, "pipe", at=at, on=boom)
    update()
    assert parts.host(root) == boom and close(root.matrix_world, at)
    rel = boom.matrix_world.inverted() @ root.matrix_world
    boom_up(scene, 35)
    assert close(boom.matrix_world.inverted() @ root.matrix_world, rel) and not close(root.matrix_world, at)
    parts.change(scene, root, {"dn": 100})
    update()
    assert close(boom.matrix_world.inverted() @ root.matrix_world, rel)
    # moved by hand (Place): it goes where it is asked and still rides
    w = root.matrix_world.copy()
    place.move(scene, [root], Matrix.Translation((0, 0, 0.5)))
    update()
    assert close(root.matrix_world, Matrix.Translation((0, 0, 0.5)) @ w)
    # moved together with its machine: once, not twice
    w, m = root.matrix_world.copy(), build.model_root_of(boom)
    place.move(scene, [root, m], Matrix.Translation((2, 0, 0)))
    update()
    assert close(root.matrix_world, Matrix.Translation((2, 0, 0)) @ w)
    parts.let_go(scene, root)
    w = root.matrix_world.copy()
    boom_up(scene, 0)
    assert parts.host(root) is None and close(root.matrix_world, w)
    parts.attach(scene, root, boom)
    assert close(root.matrix_world, w)
    with pytest.raises(parts.PartError):
        parts.attach(scene, root, beam(root))
    other = parts.make(scene, "bolt", on=beam(root))
    with pytest.raises(parts.PartError):
        parts.attach(scene, root, beam(other))


def test_gears_on_a_boom_turn_there(crane):
    """Joints on a part that is itself held by a machine's part, made in a turned pose."""
    scene = crane
    boom = named(scene, "BOOM")
    boom_up(scene, 20)
    root = parts.make(scene, "gears", at=boom.matrix_world @ Matrix.Translation((0, 0, 0.5)), on=boom, turns=True)
    update()
    g = parts.objects(root)["Gear 1/Gear"]
    assert close(g.matrix_world, root.matrix_world)
    joints.set_value(joints.find(scene, parts.turns(scene, root)[0]), 0.5)
    boom_up(scene, 40)
    assert close(g.matrix_world, root.matrix_world @ Matrix.Rotation(0.5, 4, "Z"))
    parts.change(scene, root, {"m": 8})
    update()
    g = parts.objects(root)["Gear 1/Gear"]
    assert close(g.matrix_world, root.matrix_world @ Matrix.Rotation(0.5, 4, "Z"))


def test_a_model_update_keeps_it_on_its_machine(crane):
    scene = crane
    boom = named(scene, "BOOM")
    held = parts.make(scene, "pipe", at=boom.matrix_world @ Matrix.Translation((0.3, 0, 0.2)), on=boom)
    free = parts.make(scene, "gears", at=(5, 0, 0), turns=True)
    update()
    f = free.matrix_world.copy()
    before = {o.name: o.data.name for o in parts.objects(held).values() if o.type == "MESH"}
    root = next(r for r in build.model_roots(scene) if not parts.is_part(r))
    assert bpy.ops.fresing.import_step(filepath=CRANE_B, quality="draft", update_root=root.name) == {"FINISHED"}
    update()
    boom = named(scene, "BOOM")
    held, free = (next(r for r in parts.roots(scene) if parts.data(r)["kind"] == k) for k in ("pipe", "gears"))
    assert parts.host(held) == boom and close(free.matrix_world, f)
    assert before == {o.name: o.data.name for o in parts.objects(held).values() if o.type == "MESH"}
    assert len(parts.turns(scene, free)) == 2
    rel = boom.matrix_world.inverted() @ held.matrix_world
    boom_up(scene, 25)
    assert close(boom.matrix_world.inverted() @ held.matrix_world, rel)


def test_its_machine_part_removed_it_stays_free(crane):
    scene = crane
    boom = named(scene, "BOOM")
    root = parts.make(scene, "pipe", at=boom.matrix_world @ Matrix.Translation((0.3, 0, 0.2)), on=boom)
    update()
    w = root.matrix_world.copy()
    out = remove.remove(scene, [boom])
    update()
    root = parts.roots(scene)[0]
    assert parts.host(root) is None and close(root.matrix_world, w)
    assert "fixed to is gone" in str(out)


def test_on_a_moving_ship(crane):
    """Vessel motion moves the machine: a held part with it (once), a free one by its own."""
    scene = crane
    s = scene.fresing
    boom = named(scene, "BOOM")
    s.background = "DECK"
    s.vessel.enabled = True
    update()
    scene.frame_set(40)
    update()
    at = boom.matrix_world @ Matrix.Translation((0.3, 0, 0.2))
    root = parts.make(scene, "pipe", at=at, on=boom)
    free = parts.make(scene, "beam", at=(3, 0, 1))
    update()
    assert close(root.matrix_world, at, 1e-4)
    assert vessel_motion.CON not in root.constraints and vessel_motion.CON in free.constraints
    assert (free.matrix_world.translation - Vector((3, 0, 1))).length < 1e-4
    rel = boom.matrix_world.inverted() @ root.matrix_world
    assert vessel_motion.ride(root)[1] == vessel_motion.ride(boom)[1]
    for f in (1, 90):
        scene.frame_set(f)
        update()
        assert close(boom.matrix_world.inverted() @ root.matrix_world, rel, 1e-4)
        assert close(vessel_motion.moved(root), vessel_motion.moved(boom))
    w = root.matrix_world.copy()
    parts.let_go(scene, root)
    update()
    assert close(root.matrix_world, w, 1e-4) and vessel_motion.CON in root.constraints


# ---------------------------------------------------------------------------------------------------- copies

def test_a_copy_with_its_joints_is_a_part_of_its_own(empty):
    scene = empty
    root = parts.make(scene, "gears", turns=True)
    p = copy.paste(scene, [root])
    top = bpy.data.objects[p["roots"][0]]
    assert p["joints"] == 2 and parts.is_part(top) and len(parts.turns(scene, top)) == 2
    a, b = parts.objects(root)["Gear 1/Gear"], parts.objects(top)["Gear 1/Gear"]
    assert a.data == b.data
    n = len(a.data.vertices)
    parts.change(scene, top, {"z1": 40})
    assert len(a.data.vertices) == n and parts.settings(root)["z1"] == 24 and parts.settings(top)["z1"] == 40
    assert parts.objects(root)["Gear 1/Gear"].data != parts.objects(top)["Gear 1/Gear"].data
    one, two = (joints.find(scene, x) for x in parts.turns(scene, top))
    assert two.follows == one.name and two.couple_ratio == pytest.approx(-40 / 48)
    assert joints.find(scene, parts.turns(scene, root)[1]).couple_ratio == pytest.approx(-0.5)


def test_copied_with_its_machine_it_sits_on_the_copy(crane):
    scene = crane
    boom = named(scene, "BOOM")
    m = build.model_root_of(boom)
    root = parts.make(scene, "pipe", at=boom.matrix_world @ Matrix.Translation((0.3, 0, 0.2)), on=boom)
    update()
    rel = boom.matrix_world.inverted() @ root.matrix_world
    p = copy.paste(scene, [m, root])
    tops = [bpy.data.objects[n] for n in p["roots"]]
    held = next(t for t in tops if parts.is_part(t))
    boom2 = named(scene, "BOOM", next(t for t in tops if not parts.is_part(t)))
    update()
    assert parts.host(held) == boom2 and close(boom2.matrix_world.inverted() @ held.matrix_world, rel)
    assert parts.host(root) == boom
    alone = bpy.data.objects[copy.paste(scene, [root])["roots"][0]]
    assert parts.host(alone) is None


# ---------------------------------------------------------------------------------------------------- the rest of the app

def test_hide_look_sticker_and_paint_through_a_change(empty):
    scene = empty
    root = parts.make(scene, "beam", {"length": 2000})
    ob = beam(root)
    logic.set_hidden_many([ob], True)
    assert ob.hide_viewport and ob.hide_render
    parts.change(scene, root, {"length": 2500})
    ob = beam(root)
    assert ob.hide_viewport and ob.hide_render
    logic.set_hidden_many([ob], False)
    logic.ensure_group(scene.fresing, "Red")
    faces.paint(ob, [0], "Red")
    face = max(range(len(ob.data["fr_face_starts"]) - 1), key=lambda f: ob.data["fr_face_starts"][f + 1] - ob.data["fr_face_starts"][f])
    tri = ob.data["fr_face_starts"][face]
    pol = ob.data.polygons[tri]
    decals.add(ob, face, pol.center, pol.normal, "TEXT", text="A")
    parts.change(scene, root, {"length": 3000})
    ob = beam(root)
    assert faces.get_sets(ob.data)[0]["group"] == "Red" and max(p.material_index for p in ob.data.polygons) == 1
    assert ob.data.fresing_decals[0].lost is False
    parts.change(scene, root, {"length": 100})
    assert len(beam(root).data.fresing_decals) == 1


def test_xray(empty):
    root = parts.make(empty, "beam")
    ob = beam(root)
    for o in empty.objects:
        o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    assert bpy.ops.fresing.xray_selected() == {"FINISHED"}
    parts.change(empty, root, {"length": 1234})
    assert bpy.ops.fresing.xray_clear_all() == {"FINISHED"}


def test_removed_like_a_model(empty):
    scene = empty
    root = parts.make(scene, "gears", turns=True)
    remove.remove(scene, [root])
    assert not parts.roots(scene) and not len(scene.fresing.joints)


def test_the_page_shows_it_where_it_is(crane, tmp_path):
    """The web 3D model: a held part and a pair of gears are on it, in their looks."""
    scene = crane
    from fresing_render.blender import web3d
    boom = named(scene, "BOOM")
    root = parts.make(scene, "pipe", at=boom.matrix_world @ Matrix.Translation((0.3, 0, 0.2)), on=boom)
    gears = parts.make(scene, "gears", at=(1, 0, 0), turns=True)
    update()
    shown = {o.name for o in web3d.objects(scene)[0]}
    assert {o.name for r in (root, gears) for o in parts.objects(r).values() if o.type == "MESH"} <= shown


# ---------------------------------------------------------------------------- what the independent tester found

class Castor(core.Kind):
    """A fork that swivels and a wheel that rolls in it."""
    id, label, set, tries = "test_castor", "Castor", "Test", ("125",)
    start = {"d": 125, "kind": "swivel"}
    fields = (core.Field("d", "Wheel", 50, 400), core.Field("kind", "Kind", choices=(("swivel", "Swivels"), ("fixed", "Fixed"))))

    def parts(self, s):
        d = s["d"]
        return {"Fork": {"Fork": ("galvanised", [shapes.Plate(shapes.circle(20), 0, 0.4 * d)])},
                "Wheel": {"Wheel": ("rubber", [shapes.Turn(shapes.poly((5, -15), (d / 2, -15), (d / 2, 15), (5, 15)),
                                                           m=shapes.T(0.3 * d, 0, d) @ shapes.R("x", 90))])}}

    def joints(self, s):
        roll = core.Joint("roll", "Wheel", (0.3 * s["d"], 0, s["d"]), (0, 1, 0), on="swivel" if s["kind"] == "swivel" else "")
        return [core.Joint("swivel", "Fork", (0, 0, 0), (0, 0, 1)), roll] if s["kind"] == "swivel" else [roll]


@pytest.fixture()
def castor():
    core.add(Castor())
    yield
    core._KINDS.pop("test_castor")


def test_a_joint_rides_on_another(empty, castor):
    scene = empty
    root = parts.make(scene, "test_castor", at=(1, 2, 0), turns=True)
    wheel = parts.objects(root)["Wheel/Wheel"]
    swivel, roll = parts.turns(scene, root)

    def middle():
        update()
        return wheel.matrix_world @ (sum((Vector(c) for c in wheel.bound_box), Vector()) / 8)
    assert (middle() - Vector((1.0375, 2, 0.125))).length < 1e-4
    joints.set_value(joints.find(scene, swivel), math.pi / 2)
    joints.set_value(joints.find(scene, roll), 0.7)
    assert (middle() - Vector((1, 2.0375, 0.125))).length < 1e-4
    parts.change(scene, root, {"d": 200})                                # while it stands turned
    assert (middle() - Vector((1, 2.06, 0.2))).length < 1e-4
    o, d = joints.axis_world(joints.find(scene, roll))
    assert abs(abs(d.x) - 1) < 1e-5 and (o - Vector((o.x, 2.06, 0.2))).length < 1e-5
    joints.set_value(joints.find(scene, swivel), 0)
    assert (middle() - Vector((1.06, 2, 0.2))).length < 1e-4
    joints.set_value(joints.find(scene, swivel), 1.0)
    parts.change(scene, root, {"kind": "fixed"})                         # its joint goes, and what it did
    assert parts.turns(scene, root) == [roll] and len(scene.fresing.joints) == 1
    assert (middle() - Vector((1.06, 2, 0.2))).length < 1e-4
    parts.change(scene, root, {"kind": "swivel"})
    assert len(parts.turns(scene, root)) == 2
    joints.set_value(joints.find(scene, parts.turns(scene, root)[0]), math.pi / 2)
    assert (middle() - Vector((1, 2.06, 0.2))).length < 1e-4
    parts.turn(scene, root, False)
    assert not len(scene.fresing.joints) and (middle() - Vector((1.06, 2, 0.2))).length < 1e-4


def test_a_hidden_part_stays_where_it_is(crane):
    """Its place is not worked out by Blender while it is hidden."""
    scene = crane
    boom = named(scene, "BOOM")
    root = parts.make(scene, "gears", at=boom.matrix_world @ Matrix.Translation((0.3, 0, 0.2)), on=boom)
    rel = boom.matrix_world.inverted() @ root.matrix_world
    logic.set_hidden_many([root], True)
    for step in (parts.let_go, lambda sc, r: parts.attach(sc, r, boom)):
        boom_up(scene, 30 if step is parts.let_go else 50)
        at = logic.world(boom) @ rel if parts.host(root) else root.matrix_basis.copy()
        assert close(logic.world(root), at)
        step(scene, root)
        assert close(logic.world(root), at)
        rel = boom.matrix_world.inverted() @ at
    parts.turn(scene, root)
    logic.set_hidden_many([root], False)
    update()
    assert close(root.matrix_world, at)
    o, d = joints.axis_world(joints.find(scene, parts.turns(scene, root)[0]))
    assert (at.inverted() @ o).xy.length < 1e-5 and abs(d.dot(at.to_3x3() @ Vector((0, 0, 1)))) > 1 - 1e-6


def test_a_knurl_follows_the_new_size(empty):
    from fresing_render.blender import finishes
    scene = empty
    root = parts.make(scene, "wheel", {"d": 200})
    ob = parts.objects(root)["Wheel/Centre"]
    g = logic.ensure_group(scene.fresing, "Knurled")
    g.material = "knurl_diamond"
    ob["fr_group_manual"] = "Knurled"
    logic.apply_rules(scene, objs=[ob])
    assert finishes.has_faces(ob.data)
    parts.change(scene, root, {"d": 300})
    assert finishes.has_faces(ob.data)


def test_a_check_of_the_old_size_no_longer_counts(empty):
    """The clash check, a motion's mark and a lifting check: another size is another answer, the old size the old one."""
    from fresing_render.blender import lifting_zones, review_motions
    scene = empty
    root = parts.make(scene, "gears", turns=True)
    ob = parts.objects(root)["Gear 1/Gear"]

    def seen():
        update()
        return (clash.build_signature(scene), str(review_motions._places([ob], {})), lifting_zones._walk(scene)[0])
    was = seen()
    geo = review_motions.Geo(scene)
    assert geo.still_good(scene) and seen() == was
    parts.change(scene, root, {"w": 90})
    assert all(a != b for a, b in zip(was, seen())) and not geo.still_good(scene)
    parts.change(scene, root, {"w": 40})
    assert seen() == was and geo.still_good(scene)


def test_moved_to_another_collection_it_is_still_one_part(empty):
    scene = empty
    root = parts.make(scene, "gears")
    col = bpy.data.collections.new("Mine")
    scene.collection.children.link(col)
    for ob in (root, parts.objects(root)["Gear 1/Gear"]):
        ob.users_collection[0].objects.unlink(ob)
        col.objects.link(ob)
    n = len(bpy.data.objects)
    parts.change(scene, root, {"w": 60})
    assert len(bpy.data.objects) == n and len(parts.objects(root)) == 4


def test_on_the_page_it_moves_with_its_machine(crane, tmp_path):
    """The boom's animation, exported: a pipe fixed to the boom goes up with it there as it does in the app."""
    from fresing_render.blender import web3d
    from fresing_render.core import web3d as core3d
    scene, s = crane, crane.fresing
    boom = named(scene, "BOOM")
    root = parts.make(scene, "pipe", {"bolts": False}, at=boom.matrix_world @ Matrix.Translation((0.3, 0, 0.2)), on=boom)
    pipe = next(o for o in parts.objects(root).values() if o.type == "MESH")
    assert bpy.ops.fresing.anim_add() == {"FINISHED"}
    s.joints_index = 0
    assert bpy.ops.fresing.block_add(kind="JOINT") == {"FINISHED"}
    a = s.animations[s.animations_index]
    a.blocks[0].joint, a.blocks[0].duration, a.blocks[0].to_angle = "Boom", 1.0, math.radians(30)
    animation.bake(scene, a)
    job = web3d.Job(scene, str(tmp_path / "m.glb"), size=512, page=False, light="LIVE", animation=True)
    doc, binary = core3d.read_glb(open(job.run()["path"], "rb").read())
    node = next(n for ob, n in job._nodes if ob == pipe)
    anim = doc["animations"][0]
    last = {c["target"]["path"]: core3d.accessor_array(doc, binary, anim["samplers"][c["sampler"]]["output"])[-1]
            for c in anim["channels"] if c["target"]["node"] == node}
    start = pipe.matrix_world.copy()
    scene.frame_set(scene.frame_end)
    assert (pipe.matrix_world.translation - start.translation).length > 0.05
    assert last["translation"] == pytest.approx(tuple(pipe.matrix_world.translation), abs=1e-4)
    animation.clear_keys(scene)


# ---------------------------------------------------------------------------------------------------- STEP out and in

def cylinders(ob) -> set:
    """The radii (mm, 0.01) of the round faces of a part; a key or a name plate has none."""
    return {round(r * 1000, 2) for r in ob.data.get("fr_axis_radii", ())}


@pytest.mark.parametrize("kind", sorted(core.kinds()))
def test_out_as_step_and_in_again_gives_the_same_sizes(empty, kind, tmp_path):
    """Written as STEP, read by the app's importer: the same box and the same round faces."""
    scene = empty
    root = parts.make(scene, kind, {"z1": 12, "z2": 15} if kind == "gears" else {})
    path = str(tmp_path / "out.step")
    n = parts.to_step(root, path)
    assert bpy.ops.fresing.import_step(filepath=path, quality="fine" if kind == "gears" else "normal") == {"FINISHED"}
    back = next(r for r in build.model_roots(scene) if not parts.is_part(r))
    got = [o for o in scene.objects if o.type == "MESH" and o.get(build.PROP_KIND) == "part" and build.model_root_of(o) == back]
    mine = [o for o in parts.objects(root).values() if o.type == "MESH"]
    assert len(got) == n >= len(mine)
    a, b = (np.concatenate([np.array(v) for v in place.bounds(scene, o)]) for o in (root, back))
    assert np.abs(a - b).max() < 0.0006, (a, b)                       # facets of a round face, 0.6 mm at most
    s = parts.settings(root)
    drawn = {"beam": [18], "bolt": [s.get("d", 0) / 2], "wheel": [s.get("d", 0) / 2, s.get("bore", 0) / 2],
             "gears": [s.get("bore1", 0) / 2, s.get("bore2", 0) / 2], "pipe": [219.1 / 2, 340 / 2]}.get(kind, [])
    for obs in (mine, got):
        have = set().union(*(cylinders(o) for o in obs))
        assert all(min(abs(r - h) for h in have) < 0.011 for r in drawn), (drawn, have)


# ---------------------------------------------------------------------------------------------------- undo

def test_a_real_ctrl_z_in_a_real_blender(tmp_path):
    import manifold3d
    for f in os.listdir(os.path.dirname(manifold3d.__file__)):        # (the app brings it along; this Blender has no app)
        if f.startswith("manifold3d"):
            os.symlink(os.path.join(os.path.dirname(manifold3d.__file__), f), tmp_path / f)
    if not os.path.isfile(BLENDER):
        pytest.skip("no real Blender here")
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python", os.path.join(HERE, "parts_undo_child.py"), "--",
                        os.path.dirname(HERE), str(tmp_path)], capture_output=True, text=True, timeout=300)
    out = r.stdout + r.stderr
    checks = re.findall(r"^CHECK (\S+) (ok|FAIL.*)$", out, re.M)
    assert "DONE" in out and len(checks) >= 6 and all(c[1] == "ok" for c in checks), out[-3000:]
