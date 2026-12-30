"""Model for 3D printing, task 0953: what is left out is left out whole (an assembly with its parts), a hidden machine is no
part of the print, and no file holds a flat triangle."""

import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, cylinders, joints, paths, print_model as P, workspaces  # noqa: E402
from fresing_render.core import print_files as pf  # noqa: E402

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
Y = Vector((0, 1, 0))
PIVOT, FOOT, HEAD = (0.3, 0.6, 1.8), (1.5, 0.0, 0.45), (2.4, 0.0, 1.35)       # tools/make_test_cylinder.py, m


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def bring(name):
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, name), quality="draft") == {"FINISHED"}
    workspaces.switch(bpy.context.scene, "All functions")
    return bpy.context.scene


def named(scene, name):
    return [o for o in scene.objects if o.get(build.PROP_NAME) == name]


def meshes_under(ob):
    return [o for o in [ob, *ob.children_recursive] if o.type == "MESH"]


@pytest.fixture()
def luffer():
    """The arm with its joint and both cylinders, each a tube and a rod drawn as assemblies; the telescopic one hidden."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    scene = bring("test_cylinder_a.step")
    joints.create(scene, "ROTATE", named(scene, "ARM.ASM"), Vector(PIVOT), Y, name="Luff")
    j = joints.find(scene, "Luff")
    j.rot_min, j.rot_max, j.use_limits = math.radians(-5), 0.0, True
    base, arm = named(scene, "BASE.PIN")[0], named(scene, "ARM.ROD.PIN")[0]
    side = lambda o: np.mean([(m.matrix_world @ Vector(c)).y for m in meshes_under(o) for c in m.bound_box])  # noqa: E731
    pairs = list(zip(sorted(named(scene, "CYL.BARREL"), key=side), sorted(named(scene, "CYL.ROD"), key=side)))
    assert len(pairs) == 2
    for n, (tube, rod) in enumerate(pairs, 1):
        assert tube.type == "EMPTY" and len(meshes_under(tube)) + len(meshes_under(rod)) == 6
        cylinders.create(scene, [tube], [rod], (Vector(FOOT), Y, base), (Vector(HEAD), Y, arm), name=f"Lift {n}")
    tele = [o for o in scene.objects if o.type == "MESH" and any("TELE" in str(q.get(build.PROP_NAME, "")) for q in above(o))]
    for o in tele:
        o.hide_set(True)
        o.hide_render = o.hide_viewport = True
    bpy.context.view_layer.update()
    return scene, pairs


def above(ob):
    while ob is not None:
        yield ob
        ob = ob.parent


def test_both_cylinders_are_left_out_with_all_their_parts(luffer):
    scene, pairs = luffer
    inside = {str(m.get(build.PROP_NAME)) for pair in pairs for o in pair for m in meshes_under(o)}
    job, _m = P.collect(bpy.context)
    assert not {p["name"] for p in job["parts"]} & inside
    left = dict((why.split(" joins")[0], name) for name, why in job["left"])
    assert len(job["left"]) == 4 and all("left out" in why for _n, why in job["left"])        # a line per tube and rod
    assert {n for n, _w in job["left"]} == {"CYL.BARREL", "CYL.ROD"}
    assert any("3 parts, cylinder Lift 1" in w for w in left) and any("cylinder Lift 2" in w for w in left)
    assert not {n for n in P.Reading(bpy.context).names} & inside               # the window reads the same
    joints.find(scene, "Luff").print_moves = False                                           # stiff: nothing to follow
    assert inside <= {p["name"] for p in P.collect(bpy.context)[0]["parts"]}


def test_the_window_says_before_make_what_make_leaves_out(luffer):
    """0970b, 6: both cylinders and a joint that stays put stood in Make's list only."""
    from fresing_render.blender import ops_print_model as OP
    scene, _pairs = luffer
    scene.fresing.printing.scale_pick = "100"
    r = OP.reading(bpy.context, again=True)
    before = OP.before_words(scene, r)
    after = [f"{n}: {why}" for n, why in P.collect(bpy.context)[0]["left"]]
    assert len(before["left"]) == 4 and before["left"] == after and not before["still"]
    assert drawn(scene) >= set(after)                              # they stand in the window, under "At this size"
    j = joints.find(scene, "Luff")
    m = scene.fresing.mechanisms.add()
    m.name, m.joint_motion, j.print_moves = "Luffing gear", j.motion, False
    r = OP.reading(bpy.context, again=True)
    before = OP.before_words(scene, r)
    after = [f"{n}: {why}" for n, why in P.collect(bpy.context)[0]["left"]]
    assert before["still"] == after == ["Luff: part of the mechanism Luffing gear, printed in the pose shown"]
    assert not before["left"] and drawn(scene) >= set(after)


def drawn(scene) -> set:
    """Every text the window draws, a wrapped one whole."""
    from fresing_render.blender import ops_print_model as OP, ui, ui_settings
    said = set()

    Layout = ui_settings._Any
    old = ui.wrap
    ui.wrap = lambda _l, _c, text, *_a, **_k: said.add(text) or Layout()
    try:
        OP.draw_form(Layout(), bpy.context)
    finally:
        ui.wrap = old
    return said


def test_every_copy_counts_by_its_own_size():
    """0970b, 5: one small copy counted for all of them. A copy bigger, smaller, squeezed, turned and hidden; Make's own list."""
    from fresing_render.blender import ops_print_model as OP
    from fresing_render.core import print_model as core
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    scene = bpy.context.scene
    V = [(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)]
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me = bpy.data.meshes.new("Pad")
    me.from_pydata(V, [], F)
    top = bpy.data.objects.new("Outer", None)
    scene.collection.objects.link(top)
    top[build.PROP_KIND], top[build.PROP_NAME], top[build.PROP_ROOT] = "assembly", "Outer", True

    def copy(name, x, scale, turn=0.0):
        ob = bpy.data.objects.new(name, me)
        scene.collection.objects.link(ob)
        ob.parent, ob.location, ob.scale, ob.rotation_euler = top, (x, 0, 0), scale, (0, 0, turn)
        ob[build.PROP_KIND], ob[build.PROP_NAME] = "part", name
        return ob
    copy("Pad", 0, (1, 1, 1))
    first = copy("Pad", 2, (0.1, 0.1, 0.1))
    copy("Pad", 4, (0.1, 0.1, 0.1)).hide_set(True)
    second = copy("Pad", 6, (0.15, 0.05, 0.15), 0.6)                        # its longest side is 1.5 mm: gone
    copy("Pad", 8, (3, 0.02, 0.02), math.pi / 4)                   # a thin bar: stays, made thicker
    bpy.context.view_layer.update()
    s = scene.fresing.printing
    s.scale_pick, s.small = "100", 2.0
    r = OP.reading(bpy.context, again=True)
    job, meshes = P.collect(bpy.context)
    st = core.settings(job["settings"])
    _keep, small = core.wanted(job["parts"], [np.ptp(v, axis=0) for v, _t in meshes], 10.0, st)
    words = OP.before_words(scene, r)
    assert small == [("Pad", 2)] and words["gone"] == ["2 × Pad"]
    assert words["thick"] == ["Pad: about 0.10 mm, minimum wall 0.8 mm"]                  # (a bar is told by its half thickness)
    s.scale_pick = "50"                                             # at 1 : 50 the small one is 2 mm: it stays
    assert OP.before_words(scene, r)["gone"] == []
    # the size it says is the size Make works with, also with a turned part at the end
    s.size_by, s.length = "LENGTH", 300.0
    assert P.settings(scene, r.longest)["ratio"] == P.collect(bpy.context)[0]["settings"]["ratio"]

    s.size_by, s.scale_pick = "SCALE", "100"
    second.rotation_euler.z = 0
    for a, b in ((.199999, .200001), (.200001, .199999)):
        first.scale, second.scale = (a,) * 3, (b,) * 3
        bpy.context.view_layer.update()
        assert OP.before_words(scene, OP.reading(bpy.context, again=True))["gone"] == ["1 × Pad"]


def test_a_part_with_a_ticked_joint_of_its_own_stays(luffer):
    scene, pairs = luffer
    rod = pairs[0][1]
    eye = meshes_under(rod)[0]
    joints.create(scene, "ROTATE", [eye], eye.matrix_world.translation.copy(), Y, name="Eye")
    bpy.context.view_layer.update()
    b = P.Bodies(scene)
    left = P.left_out(scene, b)
    assert P.left_with(eye, left, b) is None and P.left_with(meshes_under(rod)[1], left, b) is rod
    joints.find(scene, "Eye").print_moves = False
    b = P.Bodies(scene)
    assert P.left_with(eye, P.left_out(scene, b), b) is rod


def test_the_arm_is_printed_with_its_joint_free_and_a_hidden_machine_says_nothing(luffer, tmp_path):
    scene, _pairs = luffer
    bring("test_ground_cables.step")
    joints.create(scene, "SLIDE", named(scene, "GUIDE.ASM"), Vector((0, 0, 0)), Vector((0, 0, 1)), name="Hidden slide")
    root = named(scene, "GUIDE.ASM")[0]
    top = [o for o in above(root)][-1]
    for o in meshes_under(top):
        o.hide_render = o.hide_viewport = True
        o.hide_set(True)
    bpy.context.view_layer.update()
    s = scene.fresing.printing
    s.folder, s.title, s.scale_pick = str(tmp_path), "Arm", "100"
    from fresing_render.blender import ops_print_model as OP
    assert "Hidden slide" in {j.name for j in P.ticked(scene)}
    assert "Hidden slide" not in P.Reading(bpy.context).up
    assert bpy.ops.fresing.print_model() == {"FINISHED"}, scene.fresing.last_message
    got = OP.STATE["result"]
    assert [j["name"] for j in got["joints"]] == ["Luff"] and got["joints"][0]["least"] > 0 and not got["wrong"]
    assert "Hidden slide" not in repr(got["notes"]) and not [t for k, _n, t in got["notes"] if k == "joint" and "fixed" in t]
    text = " | ".join(t for k, _n, t in got["notes"] if k == "left")
    assert "cylinder Lift 1" in text and "cylinder Lift 2" in text
    for f in got["files"]:
        path = os.path.join(OP.STATE["folder"], f)
        for V, T in ([pf.read_stl(path)] if f.endswith(".stl") else [r[1:3] for r in pf.read_3mf(path)] if f.endswith(".3mf") else []):
            assert flat(V, T) == 0, f


def test_hidden_joints_keep_the_ones_that_carry_something_shown(luffer):
    scene, _pairs = luffer
    pin = named(scene, "ARM.ROD.PIN")[0]
    joints.create(scene, "ROTATE", [pin], Vector(HEAD), Y, name="On the arm")
    bpy.context.view_layer.update()
    arm = [m for m in meshes_under(named(scene, "ARM.ASM")[0]) if m is not pin]
    for o in arm:
        o.hide_render = o.hide_viewport = True
        o.hide_set(True)
    names = lambda: {j["name"] for j in P.collect(bpy.context)[0]["joints"]}  # noqa: E731
    assert names() == {"Luff", "On the arm"}                       # the arm is hidden, what it carries is not
    pin.hide_render = pin.hide_viewport = True
    pin.hide_set(True)
    assert names() == set()


def test_a_hose_a_chain_and_a_cable_held_by_an_assembly():
    """Between two bodies: out with its parts, one line. All ends on one body: its parts go with that body."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    scene = bring("test_cylinder_a.step")
    joints.create(scene, "ROTATE", named(scene, "ARM.ASM"), Vector(PIVOT), Y, name="Luff")
    arm, base = named(scene, "ARM.ROD.PIN")[0], named(scene, "BASE.PIN")[0]
    root = build.model_roots(scene)[0]
    me = bpy.data.meshes.new("t")
    me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)], [], [(0, 2, 1), (0, 1, 3), (1, 2, 3), (0, 3, 2)])
    held = {}
    for n in ("hose", "chain", "cable", "rider"):
        asm = bpy.data.objects.new(f"{n} asm", None)
        scene.collection.objects.link(asm)
        asm.parent, asm[build.PROP_KIND], asm[build.PROP_NAME] = root, "assembly", f"{n} asm"
        kids = [bpy.data.objects.new(f"{n} {i}", me) for i in (1, 2)]
        for k in kids:
            scene.collection.objects.link(k)
            k.parent, k[build.PROP_KIND], k[build.PROP_NAME] = asm, "part", k.name
        held[n] = (asm, kids)
    s = scene.fresing
    hose = s.flex.add()
    hose["name"], hose.part, hose.a_part, hose.b_part = "H", held["hose"][0], base, arm
    chain = s.flex.add()
    chain["name"], chain["kind"], chain.a_part, chain.b_part = "C", 1, base, arm
    chain.links.add().obj = held["chain"][0]
    it = paths.add_cable(scene, "K")
    with paths._quiet(it):
        it.part, it.a_part, it.b_part = held["cable"][0], base, arm
        it.riders.add().parts.add().part = held["rider"][0]
    bpy.context.view_layer.update()
    kids = {k.name for _a, ks in held.values() for k in ks}
    job, _m = P.collect(bpy.context)
    assert not {p["name"] for p in job["parts"]} & kids
    assert {n for n, _w in job["left"]} == {a.name for a, _k in held.values()}
    assert all(w.startswith("2 parts, ") for _n, w in job["left"])
    hose.a_part = chain.a_part = arm
    with paths._quiet(it):
        it.a_part = arm
    job, _m = P.collect(bpy.context)
    assert not job["left"] and {p["body"] for p in job["parts"] if p["name"] in kids} == {1}
    b = P.Bodies(scene)                                            # asked before it was put: not remembered wrongly
    assert b.body(held["hose"][1][0]) == 0
    P.left_out(scene, b)
    assert b.body(held["hose"][1][0]) == 1


# ---- the files -----------------------------------------------------------------------------------------------------

def flat(V, T) -> int:
    """Triangles without a surface, counted here and not with the module's own check: by where the corners are."""
    P3 = np.asarray(V, float)[np.asarray(T)]
    same = (P3 == np.roll(P3, 1, axis=1)).all(2).any(1)
    return int((same | (np.linalg.norm(np.cross(P3[:, 1] - P3[:, 0], P3[:, 2] - P3[:, 0]), axis=1) < 1e-9)).sum())


def block(extra):
    """A closed 10 x 5 x 2 block whose top's long edge has one more corner at each place of ``extra``."""
    V = [(0, 0, 0), (10, 0, 0), (10, 5, 0), (0, 5, 0), (0, 0, 2), (10, 0, 2), (10, 5, 2), (0, 5, 2), *extra]
    line = [4, *range(8, 8 + len(extra)), 5]                       # along the front's upper edge
    T = [(0, 2, 1), (0, 3, 2), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7), (6, 7, 4)]
    T += [(0, b, a) for a, b in zip(line, line[1:])] + [(0, 1, 5)]
    T += [(6, a, b) for a, b in zip(line, line[1:])]
    return np.array(V, float), np.array(T)


@pytest.mark.parametrize("extra", [[(5, 0, 2), (5.00001, 0, 2)], [(0.00001, 0, 2)], [(3, 0, 2), (3, 0.00001, 2), (3.00002, 0, 2)]])
def test_corners_the_file_rounds_together_leave_no_flat_triangle(extra, tmp_path):
    V, T = block(extra)
    assert pf.open_edges(T) == 0 and pf.volume(V, T) == pytest.approx(100, abs=0.01)
    a, b = str(tmp_path / "a.stl"), str(tmp_path / "a.3mf")
    pf.write_stl(a, V, T)
    pf.write_3mf(b, [("Block", V, T, (1, 0, 0))])
    for V2, T2 in (pf.read_stl(a), pf.read_3mf(b)[0][1:3]):
        assert pf.check(V2, T2, (10, 5, 2), 100.0) == "" and pf.open_edges(T2) == 0
    _n, V2, T2, _c = pf.read_3mf(b)[0]
    assert flat(V2, T2) == 0 and len(T2) < len(T)


def test_three_corners_on_a_line_give_their_edge_to_the_triangle_beyond():
    V, T = block([])
    V = np.vstack([V, (5, 0, 2)])                                  # on the edge 4-5: the front keeps 4-5, the top is cut
    T = np.array([t for t in T.tolist() if t != [6, 4, 5]] + [[6, 4, 8], [6, 8, 5], [4, 5, 8]])
    assert pf.open_edges(T) == 0 and flat(V, T) == 1
    W, q = pf.tidy(V, T)
    assert flat(W, q) == 0 and pf.open_edges(q) == 0 and pf.volume(W, q) == pytest.approx(100.0) and len(q) == len(T)


def test_the_check_says_a_flat_triangle_by_index_and_by_place():
    V, T = block([(5, 0, 2)])
    assert pf.check(V, T, (10, 5, 2), 100.0) == ""
    assert "1 triangle with two corners in one place" in pf.check(V, np.vstack([T, (1, 1, 2)]), (10, 5, 2), 100.0)
    V, T = block([(5, 0, 2), (5, 0, 2)])                           # two corners, one place: 2 triangles without a surface
    assert pf.check(V, T, (10, 5, 2), 100.0).startswith("2 triangles with two corners")


def test_a_joint_that_is_fixed_is_not_said_to_have_been_made_for_a_range():
    from fresing_render.core import print_model as core
    V, T = block([])
    part = {"name": "BLOCK", "mesh": 0, "at": np.eye(4), "group": "g", "path": [], "bolt": False, "colour": [0.5] * 3, "body": 0}
    slide = {"name": "Slide", "kind": "SLIDE", "origin": [0, 0, 0], "axis": [1, 0, 0], "parent": 0, "child": 1, "lo": None,
             "hi": None, "style": "AUTO"}
    res = core.work({"parts": [part], "joints": [slide], "settings": {"name": "B", "ratio": 100.0}, "left": []}, [(V, T)])
    assert [t for k, _n, t in res["notes"] if k == "joint" and "fixed" in t]
    assert not [t for k, _n, t in res["notes"] if "made for" in t]
