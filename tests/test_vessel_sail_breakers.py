"""Task 0839b, the independent test: vessels that sail, used the wrong way round. Written by someone who did not write
``vessel_sail.py``; places are compared with the core's own way (``sail_scenes.truth``), never with the rig itself."""

from __future__ import annotations

import math
import os
import subprocess

import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Matrix, Vector  # noqa: E402

import sail_scenes as S  # noqa: E402
from sail_scenes import apart, at, film, fleet, mods, model, parts, sea, truth, update  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER = os.environ.get("FRESING_TEST_BLENDER",
                         os.path.expanduser("~/blender-5.2.3/blender-5.2.3-linux-x64/blender"))


@pytest.fixture(scope="module", autouse=True)
def registered():
    import fresing_render
    S.empty()
    fresing_render.register()
    yield
    fresing_render.unregister()


def bake(sc):
    return mods()[0].bake(sc, sc.fresing.animations[0])["warnings"]


def stale(sc) -> bool:
    return bool(sc.get(mods()[0].STALE))


def named(sc, root, name):
    from fresing_render.blender import build
    return next(o for o in sc.objects if o.get(build.PROP_NAME) == name and build.model_root_of(o) == root)


def straight(sc, uid, *pts, speed=12.0):
    VS = mods()[3]
    sh = VS.ship(sc, uid)
    VS.set_line(sh, [VS.start_of(sc, sh), *pts])
    sh.begins, sh.speed = "SAILING", speed


def lamp(sc, name="Lamp", parent=None):
    ob = bpy.data.objects.new(name, bpy.data.lights.new(name, "POINT"))
    sc.collection.objects.link(ob)
    ob.parent = parent
    update()
    return ob


def slewing(sc, root, seconds=8.0, to=1.57):
    """A film in which the boom of the test crane turns about its pedestal."""
    from fresing_render.blender import joints
    joints.create(sc, "ROTATE", [named(sc, root, "BOOM.ASM")], named(sc, root, "PEDESTAL").matrix_world.translation,
                  Vector((0, 0, 1)), name="Slew")
    b = film(sc, seconds).blocks.add()
    b.kind, b.joint, b.start, b.duration = "JOINT", "Slew", 0.0, seconds
    b.use_from, b.from_angle, b.to_angle = False, 0.0, to


# ---- undo -----------------------------------------------------------------------------------------------------------

CHILD = r'''
import os, sys
REPO, WORK = sys.argv[sys.argv.index("--") + 1:][:2]
sys.path.insert(0, REPO)
import bpy
from mathutils import Matrix
import fresing_render
fresing_render.register()
from fresing_render.blender import build, vessel_motion as VM, vessel_sail as VS
sc = lambda: bpy.context.scene
bpy.ops.wm.open_mainfile(filepath=os.path.join(WORK, "start.blend"))
name = next(r.name for r in build.model_roots(sc()) if "CRANE" in r.name)
uid = VS.ships(sc())[0].uid
bpy.context.view_layer.update()
bpy.ops.ed.undo_push(message="Ready")
# The crane is dragged onto the deck: Blender's step first, the app follows 0.3 s later (vessel_motion._resync's timer)
VM._STATE["busy"] = True
bpy.data.objects[name].matrix_basis = Matrix.Translation((16, 0, 3))
bpy.context.view_layer.update()
bpy.ops.ed.undo_push(message="Move")
VM._STATE["busy"] = False
VM._resync()
print("ON_DECK", VS.assign(sc())[name] == uid, flush=True)
for step in (bpy.ops.ed.undo, bpy.ops.ed.redo, bpy.ops.ed.undo):
    step()
    bpy.context.view_layer.update()
print("ALIVE", flush=True)
'''


def test_undo_after_a_crane_with_a_still_part_was_dragged_onto_a_vessel(tmp_path):
    """The rig's extra empties are made after the undo step of the drag: Ctrl+Z then must not leave the part's constraint
    pointing at them (Blender stops)."""
    if not os.path.isfile(BLENDER):
        pytest.skip("no real Blender here")
    from fresing_render.blender import workspaces
    _an, _bd, VM, VS = mods()
    sc = S.empty()
    workspaces.use_all(sc)
    a, c = model(), model(S.CRANE, y=-90.0)
    sea(sc)
    VS.add(sc, [a], "Anna")
    VM.add_marks(sc, [parts(sc, c)[0]], "STILL")
    update()
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "start.blend"))
    (tmp_path / "child.py").write_text(CHILD)
    env = dict(os.environ, BLENDER_USER_RESOURCES=str(tmp_path / "user"))
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python", str(tmp_path / "child.py"), "--",
                        os.path.dirname(HERE), str(tmp_path)], capture_output=True, text=True, timeout=200, env=env)
    out = r.stdout + r.stderr
    assert "ON_DECK True" in out, out[-3000:]
    assert "ALIVE" in out and r.returncode == 0, (r.returncode, out[-1500:])


# ---- who goes along -------------------------------------------------------------------------------------------------

def test_a_crane_on_deck_still_sails_after_save_and_open_in_the_middle_of_its_swing(tmp_path):
    """What a crane stands on does not hang on where its boom points at the frame the project was saved."""
    _an, _bd, _vm, VS = mods()
    sc = S.empty()
    a, c = model(), model(S.CRANE, x=18.0, y=2.6, z=1.0)
    sea(sc)
    S.no_camera(sc)
    u = VS.add(sc, [a], "Anna").uid
    slewing(sc, c)
    straight(sc, u, (250.0, 0.0))
    bake(sc)
    at(sc, 200)
    assert VS.assign(sc)[c.name] == u
    name, was = c.name, c.matrix_world.copy()
    path = str(tmp_path / "slewed.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    S.empty()
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    at(sc, 200)
    assert apart(bpy.data.objects[name], was) < 1e-3


def test_a_crane_on_deck_with_its_boom_over_the_side_goes_along():
    """Its pedestal stands on the deck; only the middle of its box lies outside. It sails along, or it is named."""
    _an, _bd, _vm, VS = mods()
    sc = S.empty()
    a, c = model(), model(S.CRANE, x=18.0, y=3.0, deg=90.0, z=3.0)
    sea(sc)
    u = VS.add(sc, [a], "Anna").uid
    straight(sc, u, (250.0, 0.0))
    foot = named(sc, c, "PEDESTAL")
    h = VS.hull(sc, VS.ship(sc, u))
    assert all(h.inside(*(foot.matrix_world @ Vector(p)).xy) < 0.0 for p in foot.bound_box)
    assert VS.assign(sc)[c.name] == u or any("CRANE" in t for t in VS.problems(sc)), VS.problems(sc)


def test_a_prop_stands_on_the_hull_under_it_not_on_the_one_beside_it():
    _an, _bd, VM, VS = mods()
    sc, _a, b, _q, on, _off, ua, ub = fleet(line=False)
    b.matrix_basis = Matrix.Translation((0.0, 12.0, 0.0))
    on.matrix_basis = Matrix.Translation((12.0, 6.3, 3.0))
    update()
    VM.sync(sc)
    assert VS.hull(sc, VS.ship(sc, ub)).inside(12.0, 6.3) < 0.0 < VS.hull(sc, VS.ship(sc, ua)).inside(12.0, 6.3)
    assert VS.assign(sc)[on.name] == ub


def test_a_light_hanging_on_a_part_and_given_to_the_vessel_moves_once():
    _an, _bd, VM, VS = mods()
    sc, a, _b, _q, on, _off, ua, _ub = fleet(seconds=6.0)
    S.no_camera(sc)
    part = parts(sc, a)[0]
    hung, free = lamp(sc, "Hung", part), lamp(sc, "Free")
    VS.give(sc, [hung, free], ua)
    VM.changed(sc)
    base = S.rest(sc, [hung, free])
    bake(sc)
    at(sc, 140)
    M = truth(sc, VS.ship(sc, ua), 140)
    assert apart(free, M @ base["Free"]) < 0.02
    assert apart(hung, M @ base["Hung"]) < 0.02


# ---- the list -------------------------------------------------------------------------------------------------------

def test_adding_and_removing_leaves_vessel_motion_and_the_typed_size_as_they_were():
    """One ship on the Open sea, vessel motion on, its size typed: she becomes a vessel of the list and is taken off."""
    _an, _bd, VM, VS = mods()
    sc = S.empty()
    a = model()
    sea(sc)
    v = sc.fresing.vessel
    v.auto_size, v.length, v.beam, v.roll_period, v.enabled = False, 90.0, 20.0, 15.0, True
    at(sc, 60)
    was = a.matrix_world.copy()
    uid = VS.add(sc, [a]).uid
    sh = VS.ship(sc, uid)
    now = (VS.hull(sc, sh).length, VS.hull(sc, sh).beam, sh.roll_period)
    VS.remove(sc, uid)
    at(sc, 60)
    assert v.enabled and apart(a, was) < 1e-6
    assert now == pytest.approx((90.0, 20.0, 15.0))


def test_the_same_model_added_twice_stays_one_vessel_with_its_line():
    _an, _bd, _vm, VS = mods()
    sc = S.empty()
    a = model()
    sea(sc)
    u = VS.add(sc, [a], "Anna").uid
    straight(sc, u, (200.0, 0.0))
    for o in bpy.context.selected_objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = a
    a.select_set(True)
    bpy.ops.fresing.ship_add()
    assert VS.hull(sc, VS.ship(sc, u)) is not None and len(VS.ships(sc)) == 1, VS.problems(sc)


def test_the_bow_of_a_floating_crane_stays_where_it_is_when_its_boom_turns():
    """A model without a hull at the water: a change in the list at frame 150 measures it again, its boom turned."""
    _an, _bd, VM, VS = mods()
    sc = S.empty()
    a = model(S.CRANE)
    model(S.CRANE, x=60.0)
    sea(sc)
    S.no_camera(sc)
    u = VS.add(sc, [a], "Crane").uid
    slewing(sc, a, 6.0)
    straight(sc, u, (100.0, 0.0))
    bake(sc)
    at(sc, 140)
    psi, was = VS.hull(sc, VS.ship(sc, u)).psi, a.matrix_world.copy()
    VS.give(sc, [lamp(sc)], u)
    VM.changed(sc)
    at(sc, 140)
    assert VS.hull(sc, VS.ship(sc, u)).psi == pytest.approx(psi, abs=1e-3) and apart(a, was) < 0.01


# ---- after Build ----------------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def film_file(tmp_path_factory):
    """Built once, opened again for every test."""
    sc, a, b, _q, on, _off, _ua, _ub = fleet(seconds=6.0)
    a.name, b.name, on.name = "Model A", "Model B", "On A"
    S.no_camera(sc)
    bake(sc)
    path = str(tmp_path_factory.mktemp("built") / "built.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    return path


@pytest.fixture()
def built(film_file):
    bpy.ops.wm.open_mainfile(filepath=film_file)
    sc = bpy.context.scene
    at(sc, 140)
    assert not stale(sc)
    ua, ub = (x.uid for x in mods()[3].ships(sc))
    return sc, *(bpy.data.objects[n] for n in ("Model A", "Model B", "On A")), ua, ub


def test_a_new_line_is_not_sailed_by_a_change_of_the_strength(built):
    """"… it is sailed at the next Build & play": the camera, hoses and cables still follow the old line."""
    _an, _bd, _vm, VS = mods()
    sc, a, _b, _on, ua, _ub = built
    was = a.matrix_world.copy()
    VS.ship(sc, ua).points[1].at = (100.0, -80.0)
    assert stale(sc)
    sc.fresing.vessel.strength = 99.0
    at(sc, 140)
    assert apart(a, was) < 0.5


def test_a_shorter_scene_end_does_not_cut_the_way_off(built):
    """The end of the scene set earlier for a look, a setting changed, the end put back."""
    _an, _bd, VM, _vs = mods()
    sc, a, *_ = built
    was, end = a.matrix_world.copy(), sc.frame_end
    sc.frame_end = 50
    sc.fresing.vessel.strength = 99.0
    sc.frame_end = end
    VM.sync(sc)
    at(sc, 140)
    assert apart(a, was) < 0.5 or stale(sc)


def test_a_vessel_removed_after_build_asks_for_build(built):
    _an, _bd, _vm, VS = mods()
    sc, a, _b, _on, ua, _ub = built
    was = a.matrix_world.copy()
    VS.remove(sc, ua)
    at(sc, 140)
    assert apart(a, was) > 10.0 and stale(sc)


def test_a_vessel_tilted_after_build_asks_for_build(built):
    sc, a, *_ = built
    a.matrix_basis = Matrix.Rotation(0.3, 4, "X") @ a.matrix_basis
    update()
    assert stale(sc)


def test_a_vessel_far_from_the_camera_moved_after_build_asks_for_build():
    """One that lies still far away gets keys too (``refine``); they belong to the place where she lay."""
    _an, _bd, VM, VS = mods()
    from fresing_render.blender import cameras
    sc, _a, b, _q, _on, _off, _ua, ub = fleet(seconds=3.0)
    b.matrix_basis = Matrix.Translation((0.0, 900.0, 0.0)) @ b.matrix_basis
    VS.ship(sc, ub).points.clear()
    update()
    sc.camera = cameras.add_camera(sc, "ISO", name="Start")
    VM.changed(sc)
    bake(sc)
    assert VS.is_keyed(VS.ship(sc, ub)) and not stale(sc)
    b.matrix_basis = Matrix.Translation((0.0, -850.0, 0.0)) @ b.matrix_basis
    update()
    at(sc, 40)
    piv = VS._top(VS.ship(sc, ub)).matrix_world.translation
    assert stale(sc) or (piv.xy - VS.hull(sc, VS.ship(sc, ub)).mid.xy).length < 1.0


# ---- what is said before Build --------------------------------------------------------------------------------------

def test_what_never_shows_in_the_film_is_no_problem_and_what_does_not_sail_is_said():
    _an, _bd, _vm, VS = mods()
    sc = S.empty()
    a, b = model(), model()
    b.matrix_basis = Matrix.Translation((-80.0, 0.0, 0.0))
    update()
    sea(sc)
    ua, ub = VS.add(sc, [a], "Anna").uid, VS.add(sc, [b], "Berta").uid
    film(sc, 8.0)
    sh = VS.ship(sc, ua)
    said = []
    VS.set_line(sh, [VS.start_of(sc, sh)])
    if not VS.problems(sc):
        said.append("a line of one point: nothing said")
    straight(sc, ua, (600.0, 300.0), (0.0, 600.0), (-600.0, 300.0), (-80.0, 0.0))
    late = [t for t in VS.problems(sc) if "run into each other" in t]
    if late:
        said.append(f"a film of 8 s: {late[0]}")
    sc.fresing.background = "SKY"
    if not VS.problems(sc):
        said.append("no sea: nothing said, the vessels stay where they are")
    assert not said, said


# ---- held -----------------------------------------------------------------------------------------------------------

def test_odd_lines_are_sailed_as_the_core_says_or_refused_in_words():
    _an, _bd, _vm, VS = mods()
    sc = S.empty()
    a = model()
    sea(sc)
    S.no_camera(sc)
    u = VS.add(sc, [a], "Anna").uid
    film(sc, 2.0)
    x, y = VS.start_of(sc, VS.ship(sc, u))
    lines = {
        "equal": [(x, y), (x, y)], "too far": [(x, y), (1e9, 1e9)], "no number": [(x, y), (float("nan"), 0.0)],
        "standstill": [(x, y), {"at": (x + 100, y), "speed": 0.0}, (x + 200, y)],
        "back": [(x, y), (x + 60, y), (x, y)], "behind": [(x, y), (x - 200, y)],
        "stop first": [{"at": (x, y), "stop": 1.0}, (x + 200, y)], "stop last": [(x, y), {"at": (x + 100, y), "stop": 3.0}],
        "astern": [{"at": (x, y), "astern": True}, (x - 100, y), {"at": (x - 200, y + 30), "astern": False}, (x, y + 100)],
        "round": [(x + 200 * math.sin(t / 2), y + 200 - 200 * math.cos(t / 2)) for t in range(26)]}
    refused = set()
    for name, pts in lines.items():
        sh = VS.ship(sc, u)
        VS.set_line(sh, pts)
        sh.begins = "SAILING"
        said = VS.problems(sc)
        assert set(bake(sc)) >= set(said)
        base = S.rest(sc, [a])[a.name]
        at(sc, 45)
        if VS.trip(sc, VS.ship(sc, u))[0] is None:
            refused.add(name)
            assert len(said) == 1 and "'Anna' stays where it lies: " in said[0], said
        else:
            assert apart(a, truth(sc, VS.ship(sc, u), 45) @ base) < 0.02, name
    assert refused == {"equal", "too far", "no number", "standstill"}


def test_a_load_hangs_with_one_vessel_and_set_down_goes_with_the_other():
    """A crane on Anna, its load over Berta's deck: on the hook it sails with Anna, set down with Berta."""
    import addon_utils
    import test_lifting_at_sea as TS
    import test_lifting_rigging as T
    from fresing_render.blender import lifting as BL
    animation, _bd, _vm, VS = mods()
    sc = T._new()
    c = T._crane(sc)
    c.load_swing = "NONE"                       # with whom it sails, not how it swings (task 0803b: a new crane is Calm)
    ld = T._skid(sc)
    T._above(sc, c, ld)
    addon_utils.enable("cycles", default_set=True)
    a, b = model(), model()
    a.matrix_basis, b.matrix_basis = Matrix.Translation((-20, 11, -3.7)), Matrix.Translation((-20, -3, -3.7))
    update()
    sea(sc)
    S.no_camera(sc)
    ua, ub = VS.add(sc, [a], "Anna").uid, VS.add(sc, [b], "Berta").uid
    straight(sc, ua, (200.0, 60.0))
    straight(sc, ub, (200.0, -80.0))
    film(sc, 3.0)
    for down, u, other in ((False, ua, ub), (True, ub, ua)):
        animation.clear_keys(sc)
        BL.set_down(sc, ld) if down else BL.hang(sc, c, ld)
        update()
        things = TS.ld_parts(ld)
        bake(sc)
        base = S.rest(sc, things)
        at(sc, 70)
        M, N = truth(sc, VS.ship(sc, u), 70), truth(sc, VS.ship(sc, other), 70)
        assert max(apart(o, M @ base[o.name]) for o in things) < 0.02, down
        assert max(apart(o, N @ base[o.name]) for o in things) > 0.5
