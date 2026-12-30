"""Task 1000g: what an independent helper found when it tried to lose work in a model update – work that went to the wrong
part without a word, work that went without being named before or after, and warnings about nothing."""
import types

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
import update_models as um  # noqa: E402
from fresing_render.blender import build, joints, logic, reimport, update_losses  # noqa: E402

S = (0.1, 0.2, 0.3)


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    return bpy.context.scene


def make(tmp_path, name, root):
    folder = str(tmp_path / name)
    return folder, um.write(root, folder)


def part(uid):
    return next((o for o in bpy.data.objects if build.unscoped(o.get(build.PROP_UID, "") or "") == uid), None)


def turning(scene, ob, name="Turn", base=None):
    bpy.context.view_layer.update()
    return joints.create(scene, "ROTATE", [ob], ob.matrix_world.translation.copy(), Vector((0, 0, 1)), name=name, base=base)


def frame():
    return um.box("FRAME", (9, 2, 0.1), at=(0, -3, 0), tag="f")


def three(ks=(0, 1, 2), name="P", dx=0.0, **kw):
    return [um.box(f"{name}{k}", (0.05 + 0.01 * k, 0.05, 0.05), at=(0.2 * k + dx, 0, 0), tag=k, **kw) for k in ks]


def update(scene, root, folder, answers=None):
    """(the lines named before, the report's notes after) – the look before changed nothing."""
    p = update_losses.preview(scene, root, folder, answers=answers)
    out = reimport.update_model(bpy.context, root, folder, answers=answers)
    assert (p.gone, p.new) == (out["missing"], out["new"])
    return p, [n.text for n in scene.fresing.report_notes]


# --- 1: a line of equal modules, one pitch on ------------------------------------------------------------------------

def module(name, at, tag, parts=("P", "Q")):
    return um.asm(name, um.box(parts[0], (0.05, 0.06, 0.07), tag=(tag, 0)),
                  um.box(parts[1], (0.08, 0.05, 0.05), at=(0, 0.2, 0), tag=(tag, 1)), at=(at, 0, 0), tag=tag)


OLD, NEW = [f"MOD {x}" for x in "ABCDE"], [f"UNIT {x}" for x in "VWXYZ"]


@pytest.mark.parametrize("names, dx, parts, line", [
    (NEW, 1.0, ("P", "Q"), "LINE"), (NEW, 1.0, ("R", "S"), "LINE"), (NEW, 0.37, ("P", "Q"), "LINE"),
    (OLD, 1.0, ("P", "Q"), "LINE"), (["MOD"] * 5, 1.0, ("P", "Q"), "NEWLINE")])
def test_equal_modules_go_with_their_line(scene, tmp_path, names, dx, parts, line):
    was = ["MOD"] * 5 if names[0] == "MOD" else OLD
    a, ia = make(tmp_path, "a", um.asm("M", frame(), um.asm("LINE", *[module(n, 1.0 * k, k) for k, n in enumerate(was)])))
    b, ib = make(tmp_path, "b", um.asm("M", frame(), um.asm(
        line, *[module(n, 1.0 * k, k, parts) for k, n in enumerate(names)], at=(dx, 0, 0))))
    root = build.build(a)
    logic.set_hidden(part(ia[(1, 0)]), True)
    part(ia[(2, 1)])["fr_group_manual"] = "Mine"
    turning(scene, part(ia[3]))
    p, _said = update(scene, root, b)
    assert p.quiet
    assert [t for t, u in ib.items() if logic.is_hidden(part(u))] == [(1, 0)]
    assert [t for t, u in ib.items() if part(u).get("fr_group_manual")] == [(2, 1)]
    assert [m.obj for m in scene.fresing.joints[0].members] == [part(ib[3])]


def test_equal_modules_without_a_line_are_asked(scene, tmp_path):
    """Right under the model nothing says that they all went one pitch on: four stand where another one stood."""
    a, ia = make(tmp_path, "a", um.asm("M", frame(), *[module(n, 1.0 * k, k) for k, n in enumerate(OLD)]))
    b, ib = make(tmp_path, "b", um.asm("M", frame(), *[module(n, 1.0 * k + 1.0, k) for k, n in enumerate(NEW)]))
    root = build.build(a)
    turning(scene, part(ia[3]))
    p = update_losses.preview(scene, root, b)
    row, = p.rows
    assert row.equal and row.uid == ia[3] and ib[3] in [u for u, _n, _h in row.new]
    p, _said = update(scene, root, b, answers={ia[3]: ib[3]})
    assert [m.obj for m in scene.fresing.joints[0].members] == [part(ib[3])]


def test_equal_posts_one_pitch_on_are_asked(scene, tmp_path):
    def posts(name, dx):
        return um.asm("M", frame(), um.asm("C", *[um.box(f"{name}{k}", (0.05, 0.05, 0.5), at=(0.1 * k + dx, 0, 0), tag=k)
                                                  for k in range(5)]))
    a, ia = make(tmp_path, "a", posts("O", 0.0))
    b, ib = make(tmp_path, "b", posts("N", 0.1))
    root = build.build(a)
    logic.set_hidden(part(ia[1]), True)
    p, said = update(scene, root, b)
    assert p.rows and p.rows[0].equal and {ib[0], ib[1]} <= {u for u, _n, _h in p.rows[0].new}
    assert not any(logic.is_hidden(part(u)) for u in ib.values())            # not on the wrong one
    assert any("equally well: not guessed" in t for t in said), said


# --- 2, 3: an assembly that is gone -----------------------------------------------------------------------------------

def test_the_work_of_a_deleted_module_does_not_jump_to_the_line(scene, tmp_path):
    def model(mods, line, dx):
        return um.asm("M", frame(), um.asm(line, *[module(n, 1.0 * k, n) for k, n in mods], at=(dx, 0, 0), tag="line"))
    a, ia = make(tmp_path, "a", model([(0, "MOD A"), (1, "MOD B")], "LINE", 0.0))
    b, _ib = make(tmp_path, "b", model([(0, "MOD A")], "RAIL", 0.7))
    root = build.build(a)
    turning(scene, part(ia["MOD B"]))
    p, said = update(scene, root, b)
    assert any('Joint "Turn" goes' in t for t in p.lines), p.lines
    assert not len(scene.fresing.joints) and any("Joint 'Turn' removed" in t for t in said)


@pytest.mark.parametrize("what", ["hidden", "group", "out"])
def test_an_assembly_dissolved_into_its_parts_is_named(scene, tmp_path, what):
    a, ia = make(tmp_path, "a", um.asm("M", frame(), um.asm("GUARD", *three(), tag="g")))
    b, ib = make(tmp_path, "b", um.asm("M", frame(), *three()))
    root = build.build(a)
    guard = part(ia["g"])
    if what == "hidden":
        logic.set_hidden(guard, True)
    elif what == "group":
        guard["fr_group_manual"] = "Mine"
    else:
        logic.exclude([guard], True)
    p, said = update(scene, root, b)
    if what == "out":                                # its parts are left out themselves, and stay so: nothing is lost
        assert p.quiet and all(part(ib[k]).get(build.PROP_EXCLUDED) for k in range(3))
        assert not any("Left out" in t for t in said)
        return
    word = "Hidden: GUARD" if what == "hidden" else 'Material group "Mine": GUARD'
    assert any(t.startswith(word) for t in p.lines), p.lines
    assert any(t.startswith(word) for t in said), said


# --- 4: the report names what the look before named -------------------------------------------------------------------

def test_the_report_names_paint_and_poses_of_a_part_that_is_gone(scene, tmp_path):
    from fresing_render.blender import faces
    a, ia = make(tmp_path, "a", um.asm("M", frame(), um.asm("C", um.box("Lid", S, tag=1), um.box("Pin", (.05, .06, .07), tag=2))))
    b, _ib = make(tmp_path, "b", um.asm("M", frame(), um.asm("C", um.box("Cap", (.3, .3, .31), at=(2, 2, 0)),
                                                             um.box("Pin", (.05, .06, .07), tag=2))))
    root = build.build(a)
    lid = part(ia[1])
    faces._write(lid.data, [{"key": "hand:1", "kind": "hand", "group": "", "faces": [0, 1]}])
    bpy.context.view_layer.update()
    lid.location.x += 0.5
    bpy.context.view_layer.update()
    pose = scene.fresing.poses.add()
    pose.name = "Open"
    place = pose.places.add()
    place.uid = lid[build.PROP_UID]
    p, said = update(scene, root, b)
    for word in ("Painted faces", 'Pose "Open"', "Moved by hand"):
        assert any(word in t for t in p.lines), (word, p.lines)
        assert any(word in t for t in said), (word, said)


# --- 5, 6: the joint's axis -------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", ["P", "New"])
def test_the_axis_goes_along_when_the_move_is_written_into_the_parts(scene, tmp_path, name):
    a, ia = make(tmp_path, "a", um.asm("M", frame(), um.asm("CART", *three(range(4)), tag="c")))
    b, ib = make(tmp_path, "b", um.asm("M", frame(), um.asm("CART", *three(range(4), name, 0.5), tag="c")))
    root = build.build(a)
    turning(scene, part(ia[2]))
    update(scene, root, b)
    j = scene.fresing.joints[0]
    joints.set_value(j, 1.5708)
    bpy.context.view_layer.update()
    assert np.allclose(part(ib[2]).matrix_world.translation, (0.9, 0, 0), atol=1e-5)          # it turns on the spot


def cart(dx, base=True):
    return um.asm("M", frame(), um.asm("CART", *([um.box("BASE", (0.5, 0.4, 0.02), tag="base")] if base else []),
                                       um.box("ARM", (0.3, 0.05, 0.05), at=(0.1, 0.1, 0.02), tag="arm"),
                                       um.box("WHEEL", (0.06, 0.07, 0.08), at=(0.4, 0, 0), tag="w"), at=(dx, 0, 0)))


def test_the_axis_goes_along_when_the_part_it_sat_on_is_gone(scene, tmp_path):
    a, ia = make(tmp_path, "a", cart(0.0))
    b, ib = make(tmp_path, "b", cart(0.7, base=False))
    root = build.build(a)
    turning(scene, part(ia["arm"]), base=part(ia["base"]))
    p, _said = update(scene, root, b)
    assert any('"Turn" loses the part it sits on, BASE' in t for t in p.lines), p.lines
    joints.set_value(scene.fresing.joints[0], 1.5708)
    bpy.context.view_layer.update()
    assert np.allclose(part(ib["arm"]).matrix_world.translation, (0.8, 0.1, 0.02), atol=1e-5)


@pytest.mark.parametrize("dx, base", [(0.5, True), (0.7, False)])
def test_a_failed_update_leaves_the_axis_where_it_was(scene, tmp_path, monkeypatch, dx, base):
    def model(new):
        if base:
            return um.asm("M", frame(), um.asm("CART", *three(range(4), "P", dx if new else 0.0), tag="c"))
        return cart(dx if new else 0.0, base=not new)
    a, ia = make(tmp_path, "a", model(False))
    b, _ib = make(tmp_path, "b", model(True))
    root = build.build(a)
    tag = 2 if base else "arm"
    turning(scene, part(ia[tag]), base=None if base else part(ia["base"]))
    at = part(ia[tag]).matrix_world.translation.copy()

    def boom(*_a, **_k):
        raise RuntimeError("made up")
    monkeypatch.setattr(reimport, "_lost_notes", boom)
    with pytest.raises(reimport.UpdateFailed):
        reimport.update_model(bpy.context, root, b)
    joints.set_value(scene.fresing.joints[0], 1.5708)
    bpy.context.view_layer.update()
    assert np.allclose(part(ia[tag]).matrix_world.translation, at, atol=1e-5)


# --- 7: work on the faces of a part that is found ---------------------------------------------------------------------

def test_a_logo_whose_face_is_gone_is_named_before(scene, tmp_path):
    from fresing_render.blender import decals

    def model(size):
        return um.asm("M", frame(), um.asm("C", um.box("Lid", size, tag=1)))
    a, ia = make(tmp_path, "a", model(S))
    short, _i = make(tmp_path, "short", model((0.1, 0.2, 0.1)))
    longer, _i = make(tmp_path, "long", model((0.1, 0.2, 0.4)))
    root = build.build(a)
    decals.add(part(ia[1]), 5, (0.1, 0.1, 0.27), (1, 0, 0), "STICKER", sticker="CE")
    meshes = len(bpy.data.meshes)
    lines = update_losses.preview(scene, root, short).lines
    assert len(lines) == 1 and "on Lid" in lines[0] and "off until placed again" in lines[0], lines
    assert update_losses.preview(scene, root, longer).quiet                  # still on its face
    assert len(bpy.data.meshes) == meshes


def test_painted_faces_that_other_faces_lose_are_named_before(scene, tmp_path):
    from fresing_render.blender import faces
    a, ia = make(tmp_path, "a", um.asm("M", frame(), um.asm("C", um.box("Lid", S, tag=1))))
    b, _ib = make(tmp_path, "b", um.asm("M", frame(), um.asm("C", um.box("Lid", (0.5, 0.2, 0.3), tag=1))))
    same, _i = make(tmp_path, "same", um.asm("M", frame(), um.asm("C", um.box("Lid", S, tag=1), at=(1, 0, 0))))
    root = build.build(a)
    faces._write(part(ia[1]).data, [{"key": "hand:1", "kind": "hand", "group": "", "faces": [0, 1]}])
    assert update_losses.preview(scene, root, same).quiet
    new = np.load(b + "/meshes.npz")
    arrays = dict(new)
    mid = next(k[1:] for k in arrays if k[0] == "p" and abs(arrays[k].max(axis=0)[0] - 0.5) < 1e-6)
    arrays[f"f{mid}"] = np.array([0, 4, 6, 8, 10, 12], dtype=np.int32)       # two faces became one
    np.savez(b + "/meshes.npz", **arrays)
    p, said = update(scene, root, b)
    assert any(t.startswith("Painted faces: Lid") for t in p.lines), p.lines
    assert any("the faces painted on it are gone" in t for t in said), said


# --- 8: one object per sub-assembly -----------------------------------------------------------------------------------

def test_one_object_per_sub_assembly_loses_nothing_and_says_nothing(scene, tmp_path, monkeypatch):
    from fresing_render.blender import import_settings
    monkeypatch.setattr(import_settings, "merge_for", lambda *_a, **_k: 1)

    def model(names):
        return um.asm("M", frame(), *[um.asm(n, *[um.box(f"P{q}{k}", (0.05 + 0.01 * (k + 3 * q), 0.05, 0.05), at=(0.2 * k, 0, 0))
                                                  for k in range(3)], at=(0, q, 0), tag=q) for q, n in enumerate(names)])
    a, ia = make(tmp_path, "a", model("ABC"))
    b, ib = make(tmp_path, "b", model("XYZ"))
    less, _i = make(tmp_path, "less", um.asm("M", frame(), *model("A").kids[1:], um.box("NEW", (0.3, 0.3, 0.3), at=(4, 4, 0))))
    root = build.build(a, merge=1)
    assert update_losses.preview(scene, root, less).quiet                    # no painted faces: nobody painted any
    logic.set_hidden(part(ia[1]), True)
    p, _said = update(scene, root, b)
    assert p.quiet, p.lines
    assert [q for q in range(3) if logic.is_hidden(part(ib[q]))] == [1]


# --- 10: answers of a window whose update never came ------------------------------------------------------------------

def test_answers_that_were_never_used_are_forgotten(scene, tmp_path):
    from fresing_render.blender import update_ask
    root = types.SimpleNamespace(name="M")
    update_ask.SURE.update(root="M", folder=update_ask._norm("x"), answers={"a": "b"})
    update_ask.STARTING[0] = True                    # the import the window itself starts
    try:
        update_ask.begins()
    finally:
        update_ask.STARTING[0] = False
    assert update_ask.SURE
    try:                                             # any other import: here one whose file is not there
        bpy.ops.fresing.import_step("EXEC_DEFAULT", filepath=str(tmp_path / "none.step"))
    except RuntimeError:
        pass
    assert update_ask.taken(root, "x") is None
