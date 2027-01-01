"""Task 0858b, written by the independent tester (who did not write the code): cranes on a ship's deck. The checks marked FAULT
in their first line failed when they were written; each says what should happen."""

import math
import os
import re
import subprocess
import sys
from types import SimpleNamespace as NS

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Matrix  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("FRESING_LIFTING_UNDERSTOOD", "1")
import test_deck_cranes as T  # noqa: E402

from fresing_render.core import lifting_frame as F  # noqa: E402

BLENDER = os.environ.get("FRESING_TEST_BLENDER", os.path.expanduser("~/blender-5.2.3/blender-5.2.3-linux-x64/blender"))


@pytest.fixture(scope="module", autouse=True)
def registered():
    import fresing_render
    fresing_render.register()
    yield
    bpy.ops.wm.read_homefile(use_empty=True)
    fresing_render.unregister()


def mods():
    from fresing_render.blender import deck_example as DE, lifting, lifting_deck as LDK, logic, ops_lifting
    return DE, lifting, LDK, logic, ops_lifting


@pytest.fixture(scope="module")
def ship_file(tmp_path_factory):
    """The small workboat with the two cranes of her own model in the plan."""
    DE = mods()[0]
    d = str(tmp_path_factory.mktemp("own"))
    sc = T.new(DE.WORKBOAT)
    DE.set_up_aframe(sc, DE.IN_SHIP["A"])
    DE.adopt(sc, d)
    DE.set_up_pedestal(sc, DE.IN_SHIP["P"])
    DE.adopt(sc, d)
    path = os.path.join(d, "own.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    return path


# --- the load table ----------------------------------------------------------------------------------------------------

def test_wave_height_columns_are_never_taken_for_the_load_while_tilting():
    """FAULT: the columns a chart may have ('still water; Hs 1.0 m') in a tilt table are read as standing still / while tilting,
    without a word. Right: understood, or refused."""
    got, bad = F.csv_tables("tilt;still water;Hs 1.0 m\n0;20;14\n10;18;12\n", "t")
    assert bad or [t.get("hs") for t in got] == [None, 1.0], got


def test_a_swapped_or_only_while_tilting_column_is_not_misread():
    """FAULT: 'tilt; while tilting' is read as the load standing still."""
    got, bad = F.csv_tables("tilt;while tilting\n0;12\n10;10\n", "t")
    assert bad or got[0]["moving"] == [12.0, 10.0], got


# --- the A-frame -------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("side", ["stern", "starboard", "port"])
def test_the_hook_by_a_hand_sum(side):
    DE, lifting, LDK, _l, _o = mods()
    sc = T.on_deck()
    a = T.crane(sc, 0)
    if side != "stern":
        s = 1 if side == "starboard" else -1
        lifting.place_at(a, (3.0, 6.0 * s, 0.0), math.radians(90.0 * s))
        T.update()
    assert side in LDK.words(sc, a)
    inv = np.linalg.inv(np.array(a.root.matrix_world))
    for hold in (True, False):
        a.hold = hold
        T.update()
        for t in (-25.0, 0.0, 20.0, 45.0):
            DE.set_to(sc, a, Tilt=t, Hoist=2000.0)
            x, y, z = (inv @ np.r_[lifting._hook_block_world(sc, a), 1.0])[:3]
            q = math.radians(t)
            xs, zs = 0.9 * math.cos(q) + 7.7 * math.sin(q), 7.7 * math.cos(q) - 0.9 * math.sin(q)
            rope = math.hypot(xs + 9.0, zs - 0.3) - math.hypot(9.9, 7.4)
            want = 6.223 - 2.0 + (0.0 if hold else zs - 7.7 + rope / 2.0)
            assert (x, y, z) == pytest.approx((xs, 0.0, want), abs=2e-4), (hold, t)


def test_hold_keeps_the_hook_level_between_the_frames_of_a_film():
    DE, lifting, _D, _l, _o = mods()
    from fresing_render.blender import animation
    sc = T.on_deck()
    a = T.crane(sc, 0)
    a.load_swing = "NONE"                       # the hold alone (task 0803b: a new crane's load swings, up to 5 mm higher)
    DE.set_to(sc, a, Tilt=-25.0, Hoist=2000.0)
    z = lifting._hook_block_world(sc, a)[2]
    an = sc.fresing.animations.add()
    b = an.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.to_angle = "JOINT", lifting.prefix(a) + "Tilt", 0.0, 3.0, math.radians(45.0)
    animation.bake(sc, an)
    off = []
    for f in np.arange(1, sc.frame_end, 3.5):
        sc.frame_set(int(f), subframe=float(f - int(f)))
        off.append(abs(lifting._hook_block_world(sc, a)[2] - z))
    assert max(off) < 5e-4


def test_hook_to_here_does_not_put_the_hook_into_the_sheave():
    """FAULT: a point 0.5 m above the sheave of the tilted frame is answered 'ok'; the block then stands 2.6 m past its end."""
    import json
    from fresing_render.core import lifting_reach as LR
    with open(os.path.join(HERE, "..", "fresing_render", "data", "deck_cranes", "TEST A-FRAME", "TEST A-FRAME.json"),
              encoding="utf-8") as fh:
        rig = F.FrameRig(json.load(fh), hold=True)
    q = math.radians(45.0)
    x = 900 * math.cos(q) + 7700 * math.sin(q)
    ans = LR.hook_to(rig, (x, 0.0, 5900.0), {"Tilt": 0.0, "Hoist": 2000.0})
    assert not ans.ok or rig.left_above(ans.values) > -0.05, (ans.reason, rig.left_above(ans.values))


def test_the_proposed_path_keeps_the_hook_out_of_the_sheave_or_says_so():
    """FAULT: Propose hoists clear first and tilts then: the hook ends 1.7 m in the sheave, and Propose says all is well."""
    from fresing_render.blender import animation, lifting_path as LP, lifting_rig as RG
    DE, lifting, _D, _l, _o = mods()
    sc = T.on_deck()
    a = T.crane(sc, 0)
    lifting.plan(sc).crane_index = 0
    DE.set_to(sc, a, Tilt=0.0, Hoist=2500.0)
    hk = lifting.hook_world(sc, a)
    ld = lifting.new_box(sc, (1, 1, 1), 3.0, location=(hk[0], hk[1], hk[2] - 3.7), name="Box")
    T.update()
    for x in (-0.4, 0.4):
        for y in (-0.4, 0.4):
            RG.add_point(sc, ld, ld.box, np.array(ld.box.matrix_world @ Matrix.Translation((x, y, 1.0)).translation))
    ld.sling, ld.leg_length = "builtin:CH8-4L-10", 1.5
    RG.hang(sc, a, ld)
    T.update()
    pt = np.array(a.root.matrix_world.translation) + np.array(a.root.matrix_world)[:3, 0] * 5.5
    pr = LP.propose(sc, point=(pt[0], pt[1], 1.0))
    if not pr.ok:
        return
    if not animation.has_keys(sc):
        animation.bake(sc, LP.path_anim(sc))
    left = []
    for f in range(1, sc.frame_end + 1, 10):
        sc.frame_set(f)
        left.append(lifting.rig_of(a).left_above(lifting.values(sc, a)))
    assert min(left) > -0.05 or "sheave" in " ".join([pr.reason, *pr.notes]), min(left)


# --- whose crane it is -------------------------------------------------------------------------------------------------

def two_ships():
    DE, lifting, LDK, logic, _o = mods()
    from fresing_render.blender import build
    sc = T.new(DE.WORKBOAT)
    one = build.model_roots(sc)[0]
    bpy.ops.fresing.import_step(filepath=DE.WORKBOAT, quality="draft")
    two = next(r for r in build.model_roots(sc) if r != one)
    two.matrix_basis = Matrix.Translation((0, 40, 0)) @ two.matrix_basis
    T.update()
    decks = [next(o for o in logic.subtree(r) if o.type == "MESH" and o.name.startswith("HULL")) for r in (one, two)]
    c = lifting.place(bpy.context, DE.item("pedestal"), (2.0, -3.6, 0.0), math.radians(-90.0), on=decks[0])
    LDK.add_area(sc, c, "Mast", 260.0, 280.0)
    return sc, c, (one, two), decks


def test_areas_of_one_ship_do_not_count_on_another():
    """FAULT: with no sea on every ship has the same key, so the first ship's areas are judged on the second."""
    _DE, lifting, LDK, _l, _o = mods()
    sc, c, _ships, decks = two_ships()
    assert "Mast" in LDK.state(sc, c)
    lifting.place_at(c, (2.0, 36.4, 0.0), math.radians(-90.0))
    LDK.stand_on(sc, c, decks[1])
    assert LDK.moved_ship(sc, c) and not LDK.state(sc, c)


def test_a_model_update_of_the_ship_keeps_the_placed_crane_on_her():
    _DE, _li, LDK, _l, _o = mods()
    from fresing_render.blender import reimport
    sc, c, ships, _decks = two_ships()
    reimport.update_model(bpy.context, ships[0], ships[0]["fr_cache"])
    T.update()
    c = T.crane(sc, 0)
    assert LDK.on(sc, c).name == "TEST WORKBOAT" and not LDK.moved_ship(sc, c) and "Mast" in LDK.state(sc, c)


def test_a_click_on_the_water_takes_the_crane_off_the_ship():
    """FAULT: the guide says so; with the Vessel deck and no vessel list it stays 'on the Vessel deck', 80 m beside her."""
    _DE, lifting, LDK, _l, _o = mods()
    sc = T.on_deck()
    p = T.crane(sc, 1)
    lifting.place_at(p, (0.0, 80.0, 0.0), 0.0)
    LDK.stand_on(sc, p, None)
    assert LDK.on(sc, p).key == LDK.GROUND


def test_angles_turn_with_the_ship(ship_file):
    """FAULT: her own model turned 90° (no vessel list): the angles stay with the world, so starboard reads as the bow and the
    areas lie wrong, without a word."""
    _DE, _li, LDK, _l, _o = mods()
    sc = T.reopen(ship_file)
    p = T.crane(sc, 1)
    LDK.propose(sc, p)
    was, state = LDK.angle(sc, p), LDK.state(sc, p)
    p.root.matrix_basis = Matrix.Translation((30, 5, 0)) @ Matrix.Rotation(math.radians(90.0), 4, "Z") @ p.root.matrix_basis
    T.update()
    assert LDK.moved_ship(sc, p) or (LDK.angle(sc, p) == pytest.approx(was, abs=0.1) and LDK.state(sc, p) == state)


# --- a crane of the ship's own model is not the whole ship --------------------------------------------------------------

@pytest.mark.parametrize("name", ["hook_here", "set_down_point"])
def test_a_click_on_her_own_deck_lands_on_the_deck(ship_file, monkeypatch, name):
    """FAULT: the click leaves out the whole ship, so it goes through her deck to the floor below."""
    _DE, lifting, _D, _l, OL = mods()
    sc = T.reopen(ship_file)
    lifting.plan(sc).crane_index = 1
    monkeypatch.setattr(OL.hover, "watch", lambda *_a: None)
    ctx = NS(scene=sc, area=NS(type="VIEW_3D", header_text_set=lambda *_a: None, tag_redraw=lambda: None),
             window=NS(cursor_modal_set=lambda *_a: None), window_manager=NS(modal_handler_add=lambda *_a: None),
             workspace=NS(status_text_set=lambda *_a: None))
    me = NS()
    getattr(OL, "FRESING_OT_lifting_" + name).__dict__["invoke"](me, ctx, None)
    hit, what = OL.surface_hit(bpy.context, (4.0, -2.0, 30.0), (0.0, 0.0, -1.0), me._ignore, me._ground)
    assert hit[2] == pytest.approx(0.0, abs=1e-3), (hit, what)


def test_condition_of_a_ships_crane_wears_the_crane_only(ship_file):
    """FAULT: Condition in the crane's box made all of the ship's parts worn. The box has no Condition now: she wears as a whole,
    in 3 Looks."""
    _DE, lifting, _D, _l, _o = mods()
    from fresing_render.blender import ui_lifting
    import inspect
    sc = T.reopen(ship_file)
    assert T.crane(sc, 1).in_ship and lifting.crane_of_root(sc, T.crane(sc, 1).root) is None
    src = inspect.getsource(ui_lifting)
    at = src.index("ops_condition.draw_crane(layout, c)")
    assert "if not c.in_ship:" in src[at - 120:at]


def test_the_clearance_check_does_not_judge_the_crane_against_its_own_foot(ship_file):
    """FAULT: 'HINGE PIN PORT to HINGE FOOT PORT (structure) – red', 0.00 m, always."""
    _DE, lifting, _D, _l, _o = mods()
    from fresing_render.blender import lifting_zones as LZ
    sc = T.reopen(ship_file)
    for k, own in ((0, ("HINGE FOOT", "WINCH FRAME", "CYLINDER FOOT")), (1, ("PEDESTAL",))):
        c = T.crane(sc, k)
        obs = LZ.obstacle_objects(sc, c, None, LZ.moving_objects(sc, c, None))
        assert not [o.name for o in obs if o.name.startswith(own)], c.name


def test_remove_of_the_ship_removes_the_ship(ship_file):
    """FAULT: 2 Structure > Remove on the ship takes ONE crane off the plan and leaves the ship."""
    _DE, lifting, _D, _l, _o = mods()
    from fresing_render.blender import build, remove
    sc = T.reopen(ship_file)
    remove.remove(sc, [T.crane(sc, 0).root])
    T.update()
    assert not build.model_roots(sc) and not len(lifting.plan(sc).cranes)


def test_a_model_update_and_a_copy_of_the_scene_keep_her_own_cranes(ship_file):
    _DE, lifting, LDK, _l, _o = mods()
    from fresing_render.blender import reimport
    sc = T.reopen(ship_file)
    p = T.crane(sc, 1)
    LDK.propose(sc, p)

    def seen(s):
        return [(c.name, c.in_ship, c.hold, len(lifting.crane_objects(s, c)), LDK.words(s, c), LDK.state(s, c),
                 tuple(a.name for a in c.areas), tuple(np.round(lifting._hook_block_world(s, c), 4))) for c in
                lifting.plan(s).cranes]
    was = seen(sc)
    reimport.update_model(bpy.context, p.root, p.root["fr_cache"])
    T.update()
    assert seen(sc) == was
    bpy.ops.scene.new(type="FULL_COPY")
    T.update()
    s2 = bpy.context.scene
    assert seen(s2) == was and all(c.root.name in s2.objects for c in lifting.plan(s2).cranes)


# --- undo --------------------------------------------------------------------------------------------------------------

def test_undo_and_redo_at_every_step(ship_file, tmp_path):
    if not os.path.isfile(BLENDER):
        pytest.skip("no real Blender here")
    DE, lifting, _D, _l, _o = mods()
    T.new(DE.WORKBOAT)                                                # (the real Blender has no STEP reader: both models cached)
    lifting.place(bpy.context, DE.item("pedestal"), (2.0, -3.6, 0.0), 0.0)
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python", os.path.join(HERE, "deck_cranes_undo_child.py"), "--",
                        os.path.dirname(HERE), str(tmp_path)], capture_output=True, text=True, timeout=200)
    out = r.stdout + r.stderr
    done = re.search(r"^DONE (\d+)", out, re.M)
    assert done is not None, out[-3000:]
    bad = re.findall(r"^CHECK (\S+) (FAIL.*)$", out, re.M)
    assert done.group(1) == "0" and not bad and len(re.findall(r"^CHECK \S+ ok$", out, re.M)) >= 35, (bad, out[-2000:])
