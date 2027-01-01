"""Task 0778, the independent breaker: findings against the motion checks (core/review_checks.py,
blender/review_motions.py), each a test that fails while the fault is there; tests whose docstring starts with "Holds"
show something important that held. Blender as a module, on the test tour's own sets."""
import math
import time

import pytest
bpy = pytest.importorskip("bpy")
import addon_utils  # noqa
import fresing_render  # noqa
from fresing_render.blender import build, joints, lead_motions, tour, animation, cylinders, linkages  # noqa
from fresing_render.blender import review_motions as M  # noqa
from fresing_render.blender import review_things as R  # noqa
from fresing_render.core import review_checks as C  # noqa
from fresing_render.core import review_store as S  # noqa
rad = math.radians


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture(autouse=True)
def _clean():
    M.forget()
    yield
    M.forget()


def make(set_id, folder):
    ts = tour.SETS[set_id]
    scene = tour._fresh(ts.models, str(folder), ts.quality)
    ts.build(tour.Build(scene, str(folder), "0778"))
    bpy.context.view_layer.update()
    R.REMEMBER.clear()
    return bpy.context.scene



def store_in(tmp_path, name="p_break"):
    st = S.Store(str(tmp_path / name), {"id": "w-0778bbbb", "name": "Breaker"})
    st.make()
    return st


def bad(cs, id=None):
    return [c for c in cs if c["level"] != C.FINE and (id is None or c["id"] == id)]


def marks(scene, store) -> dict:
    return {m["thing"]["name"]: (m["state"], m["says"]) for m in M.marks_now(scene, store)}


def pose(scene):
    bpy.context.view_layer.update()
    return ({o.name: [round(x, 9) for row in o.matrix_world for x in row] for o in scene.objects},
            {j.name: round(joints.get_value(j), 9) for j in scene.fresing.joints},
            {o.name: (o.hide_viewport, o.hide_render, o.hide_get()) for o in scene.objects})


def box_centre(ob):
    from mathutils import Vector
    pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    return sum(pts, Vector()) / 8.0


def boom_parts(scene):
    return [o for o in M._parts_of(scene, scene.fresing.joints["Boom"])]


def still_part(scene):
    """A part of the crane's base that no motion moves."""
    moved = set()
    for j in scene.fresing.joints:
        moved |= {o.name for o in M._parts_of(scene, j)}
    for c in scene.fresing.cylinders:
        moved |= {o.name for o in cylinders.members(c)}
    cands = [o for o in scene.objects if o.type == "MESH" and o.get("fr_uid") and o.name not in moved
             and not o.hide_render]
    return max(cands, key=lambda o: o.dimensions.length)


# =====================================================================================================================
# the kept test move
# =====================================================================================================================

def _put_in_the_boom_s_way(scene):
    """Moves a standing part (by hand, as Blender's move tool does) to where the boom's longest part is at its top."""
    boom = scene.fresing.joints["Boom"]
    tip = max(boom_parts(scene), key=lambda o: o.dimensions.length)
    joints.set_value(boom, boom.rot_max)
    M.settle(scene)
    at_top = box_centre(tip)
    joints.set_value(boom, 0.0)
    M.settle(scene)
    p = still_part(scene)
    p.matrix_world.translation += at_top - box_centre(p)
    bpy.context.view_layer.update()
    return p


def test_a_kept_test_move_is_used_after_a_standing_part_was_moved_into_the_way(tmp_path):
    """A standing part moved into the boom's way after a first check is missed: the kept test move (and its kept
    checks) are used again although the scene around the motion changed – a new check should see the clash."""
    scene = make("crane", tmp_path)
    st = M.find_step(scene, "joint", "Boom")
    assert not bad(M.checks(scene, st), "clash_on_the_way")
    _put_in_the_boom_s_way(scene)
    again = [c["says"] for c in bad(M.checks(scene, st), "clash_on_the_way")]
    M.forget()
    fresh = [c["says"] for c in bad(M.checks(scene, st), "clash_on_the_way")]
    assert fresh, "precondition: a fresh check finds the part in the boom's way"
    assert again == fresh, (again, fresh)


def test_check_all_after_a_standing_part_was_moved_into_the_way(tmp_path):
    """The same through check_all (a new job): a second Check all after moving a part still says nothing, because
    the test moves are kept across jobs."""
    scene = make("crane", tmp_path)
    M.check_all(scene)
    _put_in_the_boom_s_way(scene)
    res = {r["step"]["words"]: r["checks"] for r in M.check_all(scene)}
    assert bad(res['joint "Boom"'], "clash_on_the_way"), res['joint "Boom"']


def test_a_kept_test_move_after_a_near_part_was_hidden(tmp_path):
    """Every boom part hidden after a first check: the "What it moves" line says they are all hidden, but the clash
    line is the kept one of the first check, which still says the hidden boom runs into the base – the two disagree;
    a new check should measure the parts as they are now."""
    scene = make("crane", tmp_path)
    joints.flip(scene, scene.fresing.joints["Boom"])
    M.settle(scene)
    st = M.find_step(scene, "joint", "Boom")
    assert bad(M.checks(scene, st), "clash_on_the_way")
    hidden = {str(o.get("fr_name") or o.name) for o in boom_parts(scene)}
    for o in boom_parts(scene):
        o.hide_render = True
    cs = M.checks(scene, st)
    assert bad(cs, "nothing_moves"), cs
    # (worker: the cylinder's rod is shown and still runs into the pedestal – a true remark; no HIDDEN part may be named)
    named = [c["says"] for c in bad(cs, "clash_on_the_way") if any(f"'{h}'" in c["says"] for h in hidden)]
    assert not named, ("hidden parts cannot clash, yet the kept test move says they do", named)


# =====================================================================================================================
# missed mistakes
# =====================================================================================================================

def _no_asks_for(scene, name):
    for a in list(scene.fresing.animations):
        for i in reversed(range(len(a.blocks))):
            b = a.blocks[i]
            if b.kind in ("JOINT", "MOTOR", "LEAD", "CYLINDER") or getattr(b, "joint", "") == name:
                a.blocks.remove(i)
    with lead_motions.quiet():
        while len(scene.fresing.lead_motions):
            scene.fresing.lead_motions.remove(0)


def test_a_motor_is_looked_at_for_one_full_turn(tmp_path):
    """A motor joint that no step asks for is swept only 30° ("a small move"): a motor turns without end, so a part
    it runs into half a turn round is never said – it should be looked at over one full turn."""
    scene = make("crane", tmp_path)
    _no_asks_for(scene, "Boom")
    boom = scene.fresing.joints["Boom"]
    joints.set_motor(scene, boom, True)
    M.settle(scene)
    assert joints.is_motor(boom)
    cs = M.checks(scene, M.find_step(scene, "joint", "Boom"))
    assert bad(cs, "clash_on_the_way"), [c["says"] for c in cs]


def test_a_clash_is_said_wherever_the_slider_was_left(tmp_path):
    """Holds: the boom turned the wrong way runs into the base; the clash is found with the boom at 0° and also with
    its slider left at the top end (the start depth is taken in the pose it stands in and at the CAD pose)."""
    scene = make("crane", tmp_path)
    boom = scene.fresing.joints["Boom"]
    joints.flip(scene, boom)
    M.settle(scene)
    st = M.find_step(scene, "joint", "Boom")
    at0 = bad(M.checks(scene, st), "clash_on_the_way")
    assert at0
    joints.set_value(boom, boom.rot_max)
    M.settle(scene)
    M.forget()
    at_top = bad(M.checks(scene, st), "clash_on_the_way")
    joints.set_value(boom, 0.0)
    M.settle(scene)
    assert at_top, [c["says"] for c in M.checks(scene, st)]


def test_way_round_is_measured_where_the_step_moves_the_joint(tmp_path):
    """A boom whose limits go over the top: the step "Boom down" from 120° to 160° really lowers it, but "+" is
    measured only at the lowest values (where it lifts) – a false "wrong way round"."""
    scene = make("crane", tmp_path)
    boom = scene.fresing.joints["Boom"]
    boom.rot_min, boom.rot_max = rad(-1.5), rad(170)
    a = scene.fresing.animations["Boom up"]
    b = a.blocks.add()
    b.kind, b.joint, b.name, b.use_from = "JOINT", "Boom", "Boom down", False
    b.from_angle, b.to_angle, b.start, b.duration = rad(120), rad(160), 3.0, 2.0
    M.settle(scene)
    tips = []
    for v in (120, 160):
        joints.set_value(boom, rad(v))
        M.settle(scene)
        tips.append(sum(box_centre(o).z for o in boom_parts(scene)))
    joints.set_value(boom, 0.0)
    M.settle(scene)
    assert tips[1] < tips[0], "precondition: from 120° to 160° the boom goes down"
    said = [c["says"] for c in bad(M.checks(scene, M.find_step(scene, "joint", "Boom")), "way_round")]
    assert not any("Boom down" in s for s in said), said


def test_a_move_cylinder_step_beyond_the_stroke_is_said(tmp_path):
    """A Move cylinder step that asks the rod 200 mm past the cylinder's stroke (Build warns and stops it at the
    end) gets no remark at all: the step, the cylinder and its arm joint all say fine."""
    scene = make("crane", tmp_path)
    c = scene.fresing.cylinders["Luffing cylinder"]
    a = scene.fresing.animations["Boom up"]
    b = a.blocks.add()
    b.kind, b.cylinder, b.name, b.use_from = "CYLINDER", c.name, "Rod out", True
    b.to_stroke, b.start, b.duration = c.full_stroke + 0.2, 3.0, 2.0
    M.settle(scene)
    res = M.check_all(scene)
    said = [(r["step"]["words"], x["says"]) for r in res for x in bad(r["checks"])
            if "Rod out" in r["step"]["words"] or r["step"]["words"] in ('cylinder "Luffing cylinder"', 'joint "Boom"')]
    assert said, "the step asks more stroke than the cylinder has – nothing says it"


def test_a_rod_on_a_follower_joint_is_checked(tmp_path):
    """When the cylinder's arm joint follows another joint, the rod is never checked: the follower's own test move
    is skipped and the cylinder's sweeps the follower (whose value its leader decides), so a rod taken far out of its
    barrel by the leader's range is not said anywhere."""
    scene = make("crane", tmp_path)
    boom = scene.fresing.joints["Boom"]
    joints.set_follows(scene, boom, "Trolley", ratio=0.06)       # 0.06° per mm: 1750 mm -> 105°
    M.settle(scene)
    joints.set_value(scene.fresing.joints["Trolley"], 1.75)
    M.settle(scene)
    c = scene.fresing.cylinders["Luffing cylinder"]
    out = cylinders.length_now(c) - c.closed_length
    joints.set_value(scene.fresing.joints["Trolley"], 0.0)
    M.settle(scene)
    assert out > c.full_stroke + 0.05, ("precondition: the leader takes the rod out of the barrel", out)
    res = M.check_all(scene)
    rods = [(r["step"]["words"], x["says"]) for r in res for x in bad(r["checks"], "rod_stroke")]
    assert rods, [(r["step"]["words"], [x["says"] for x in bad(r["checks"])]) for r in res][:4]


def test_two_lead_motions_with_the_same_mistake_both_say_it(tmp_path):
    """Two lead motions that each have two rows moving 'Boom' at once: the second one's own mistake becomes "Said at
    the lead motion …" (fine) only because its sentence does not name the lead motion – it is a mistake of its own
    and must stay a problem there."""
    scene = make("crane", tmp_path)
    for name in ("Boom up", "Boom up and out"):
        lm = scene.fresing.lead_motions[name]
        lead_motions.add_row(scene, lm, "Boom")
        with lead_motions.quiet():
            for r in lm.rows:
                if r.joint == "Boom":
                    r.start, r.end = 0.0, 100.0
    M.settle(scene)
    res = {r["step"]["words"]: r["checks"] for r in M.check_all(scene)}
    one = [c["says"] for c in res['lead motion "Boom up"'] if c["id"] == "against" and c["level"] == C.PROBLEM]
    two = [c["says"] for c in res['lead motion "Boom up and out"'] if c["id"] == "against" and c["level"] == C.PROBLEM]
    assert one and two, (res['lead motion "Boom up"'], res['lead motion "Boom up and out"'])


# =====================================================================================================================
# the "checked" mark
# =====================================================================================================================

def test_a_step_mark_falls_when_its_joint_s_limits_no_longer_reach(tmp_path):
    """A Move joint step marked checked keeps its mark after its joint's limits were cut below the step's target,
    although the step's own check now says "Limit too small" – what it hangs on changed."""
    scene = make("crane", tmp_path)
    store = store_in(tmp_path)
    st = M.find_step(scene, "step", "Boom goes up", "Boom up")
    assert not bad(M.checks(scene, st))
    M.mark_checked(scene, st, store)
    scene.fresing.joints["Boom"].rot_max = rad(20)
    assert bad(M.checks(scene, M.find_step(scene, "step", "Boom goes up", "Boom up")), "limits")
    assert marks(scene, store)["Boom goes up"][0] == "fell", marks(scene, store)


def test_a_cylinder_mark_falls_when_its_arm_joint_s_limits_change(tmp_path):
    """The cylinder marked checked keeps its mark after the boom's limits were opened so far that the rod leaves the
    barrel – the rod's answer changed, the mark should fall."""
    scene = make("crane", tmp_path)
    store = store_in(tmp_path)
    st = M.find_step(scene, "cylinder", "Luffing cylinder")
    assert not bad(M.checks(scene, st))
    M.mark_checked(scene, st, store)
    scene.fresing.joints["Boom"].rot_max = rad(80)
    M.settle(scene)
    M.forget()
    now = [c["says"] for c in M.checks(scene, M.find_step(scene, "joint", "Boom")) if c["id"] == "rod_stroke"]
    assert now and "Rod past its stroke" in now[0], now
    assert marks(scene, store)["Luffing cylinder"][0] == "fell", marks(scene, store)


def test_a_coupling_mark_falls_when_its_leader_s_limits_change(tmp_path):
    """A follower marked checked keeps its mark after its leader's limits were opened so that the follower is taken
    beyond its own limits (its check now says so) – the leader is what it hangs on."""
    scene = make("crane", tmp_path)
    store = store_in(tmp_path)
    tr = scene.fresing.joints["Trolley"]
    tr.use_limits, tr.slide_min, tr.slide_max = True, 0.0, 0.02       # 500 mm per turn: 10° = 14 mm, 37° = 51 mm
    joints.set_follows(scene, tr, "Boom", ratio=500.0)
    M.settle(scene)
    boom = scene.fresing.joints["Boom"]
    boom.rot_min, boom.rot_max = 0.0, rad(10)
    st = M.find_step(scene, "coupling", "Trolley")
    assert not bad(M.checks(scene, st), "limits")
    M.mark_checked(scene, st, store)
    boom.rot_max = rad(37)
    assert bad(M.checks(scene, M.find_step(scene, "coupling", "Trolley")), "limits")
    assert marks(scene, store)["Trolley"][0] == "fell", marks(scene, store)


def test_a_lead_step_mark_falls_when_its_slider_values_change(tmp_path):
    """A Lead motion step marked checked keeps its mark after its From / To slider positions were changed – those
    are its values, but they are not in its print."""
    scene = make("crane", tmp_path)
    store = store_in(tmp_path)
    a = scene.fresing.animations["Every function"]
    i = next(i for i, b in enumerate(a.blocks) if b.kind == "LEAD")
    st = M.find_step(scene, "step", "", "Every function", index=i)
    M.mark_checked(scene, st, store)
    name = st["name"]
    assert marks(scene, store)[name][0] == "stands"
    b = a.blocks[i]
    b.lead_use_from = False
    b.lead_from, b.lead_to = 20.0, 60.0
    assert marks(scene, store)[name][0] == "fell", marks(scene, store)


def test_a_cylinder_step_mark_falls_when_its_stroke_changes(tmp_path):
    """A Move cylinder step marked checked keeps its mark after its To stroke was changed."""
    scene = make("crane", tmp_path)
    store = store_in(tmp_path)
    c = scene.fresing.cylinders["Luffing cylinder"]
    a = scene.fresing.animations["Boom up"]
    b = a.blocks.add()
    b.kind, b.cylinder, b.name = "CYLINDER", c.name, "Rod out"
    b.to_stroke, b.start, b.duration = 0.2, 3.0, 2.0
    st = M.find_step(scene, "step", "Rod out", "Boom up")
    M.mark_checked(scene, st, store)
    assert marks(scene, store)["Rod out"][0] == "stands"
    a.blocks[st["index"]].to_stroke = 0.6
    assert marks(scene, store)["Rod out"][0] == "fell", marks(scene, store)



def _boom_on_its_body_only(scene):
    """The boom joint made again on the BOOM part alone: its pins stay where they are when it turns."""
    j = scene.fresing.joints["Boom"]
    o, d = joints.axis_world(j)
    o, d = o.copy(), d.copy()
    lim = (j.rot_min, j.rot_max)
    joints.remove(scene, j)
    body = next(ob for ob in scene.objects if ob.get("fr_name") == "BOOM" and ob.type == "MESH")
    j = joints.create(scene, "ROTATE", [body], o, d, name="Boom")
    j = scene.fresing.joints["Boom"]
    j.use_limits, j.rot_min, j.rot_max = True, lim[0], lim[1]
    M.settle(scene)
    return j


def test_left_behind_on_a_joint_whose_limits_are_one_full_turn(tmp_path):
    """A rotate joint with limits 0° … 360° and no step: the left-behind check compares the start with the value
    furthest from it – 360°, which is the start again – so the boom's pins left behind are never said (with limits
    0° … 37.6° they are)."""
    scene = make("crane", tmp_path)
    _no_asks_for(scene, "Boom")
    j = _boom_on_its_body_only(scene)
    st = M.find_step(scene, "joint", "Boom")
    short = bad(M.checks(scene, st), "left_behind")
    assert short and "PIN" in short[0]["says"], "precondition: the pins are left behind on a short turn"
    j.rot_max = rad(360)
    M.settle(scene)
    M.forget()
    full = [c["says"] for c in bad(M.checks(scene, M.find_step(scene, "joint", "Boom")), "left_behind")
            if "PIN" in c["says"]]
    assert full, "the same pins are left behind on a full turn, yet nothing is said"


def test_a_built_animation_does_not_stop_the_test_move(tmp_path):
    """Holds: after Build (the joints carry keys), the frame in the middle of the film, the boom turned the wrong way
    is still found to run into the base, and the pose is exactly as before."""
    scene = make("crane", tmp_path)
    joints.flip(scene, scene.fresing.joints["Boom"])
    M.settle(scene)
    animation.bake(scene, scene.fresing.animations["Boom up"])
    scene.frame_set(scene.frame_start + 10)
    M.settle(scene)
    before = pose(scene)
    cs = M.checks(scene, M.find_step(scene, "joint", "Boom"))
    assert bad(cs, "clash_on_the_way"), [c["says"] for c in cs]
    after = pose(scene)
    assert after[1] == before[1] and after[0] == before[0], "the pose changed"


@pytest.mark.parametrize("set_id", ["linkage", "cylinder", "gantry", "hoses", "cables", "tracks", "drums",
                                    "moving_cable", "chains", "doublearm"])
def test_the_pose_after_check_all_and_after_a_stop(set_id, tmp_path):
    """Holds: every object's world place, every joint's value and every hide flag exactly as before after a Stop
    half way and after a whole Check all, on ten tour sets (joints left at 37 % of their limits first)."""
    scene = make(set_id, tmp_path)
    for j in scene.fresing.joints:                         # a pose away from the CAD one
        if not j.follows:
            lo, hi = joints.limits(j)
            if j.use_limits and hi > lo:
                joints.set_value(j, lo + 0.37 * (hi - lo))
    M.settle(scene)
    before = pose(scene)
    job = M.Job(scene)
    job.step(0.0)
    job.stop()
    job.step(1.0)
    mid = pose(scene)
    M.check_all(scene)
    after = pose(scene)
    for what, b, x in (("after a stop", before, mid), ("after check all", before, after)):
        moved = [n for n in b[0] if n in x[0] and max(abs(p - q) for p, q in zip(b[0][n], x[0][n])) > 1e-6]
        vals = [n for n in b[1] if abs(b[1][n] - x[1].get(n, 1e9)) > 1e-9]
        hides = [n for n in b[2] if b[2][n] != x[2].get(n)]
        assert not moved and not vals and not hides, (what, moved[:5], vals, hides[:5])


def test_a_joint_whose_parts_were_all_deleted(tmp_path):
    """Holds: every part of the trolley deleted in Blender: Check all says so in words (no "Could not be
    checked"), and the results can be written to the review folder."""
    scene = make("crane", tmp_path)
    for name in ("TROLLEY", "WHEEL", "WHEEL.001", "TROLLEY.ASM"):
        bpy.data.objects.remove(bpy.data.objects[name])
    M.settle(scene)
    res = M.check_all(scene)
    said = [(r["step"]["words"], c["says"]) for r in res for c in bad(r["checks"])]
    assert not any("Could not be checked" in s for _w, s in said), said
    tr = [s for w, s in said if w.endswith('"Trolley"') and w.startswith("joint")]
    assert tr and any("moves no part" in s for s in tr), said
    store = store_in(tmp_path)
    assert M.write(scene, res, store) == len(res)


LONG = 'The "big" boom\'s – 60 m luffing jib ' * 4


def test_very_long_names_with_quotes(tmp_path):
    """Holds: a joint renamed to a 150-character name with quotes and a dash: checked, written, marked, the mark stands
   ."""
    scene = make("crane", tmp_path)
    store = store_in(tmp_path)
    j = scene.fresing.joints["Boom"]
    j.name = LONG
    name = j.name
    a = scene.fresing.animations["Boom up"]
    a.blocks[0].name = LONG
    a.name = LONG[:60]
    M.settle(scene)
    res = M.check_all(scene)
    assert not [c for r in res for c in r["checks"] if "Could not be checked" in c["says"]]
    assert M.write(scene, res, store) == len(res)
    M.mark_checked(scene, M.find_step(scene, "joint", name), store)
    M.mark_checked(scene, M.find_step(scene, "step", a.blocks[0].name, a.name, index=0), store)
    m = [(x["state"], x["says"]) for x in M.marks_now(scene, store)]
    assert [v[0] for v in m] == ["stands", "stands"], m


def test_a_mechanism_step_it_cannot_reach(tmp_path):
    """Holds: a scissor lift step that asks for a 50 m platform: said as a problem in words."""
    scene = make("linkage", tmp_path)
    a = scene.fresing.animations["Lift and crank"]
    a.blocks[0].to_height = 50.0
    res = M.check_all(scene)
    said = [c["says"] for r in res for c in r["checks"] if c["level"] == C.PROBLEM]
    assert any("cannot reach" in s for s in said), said


def test_checks_after_save_and_reopen(tmp_path):
    """Holds: a check, a save, a reopen, a check: the kept test move of the old file is not used."""
    scene = make("crane", tmp_path)
    M.checks(scene, M.find_step(scene, "joint", "Boom"))
    path = str(tmp_path / "c.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    joints.flip(scene, scene.fresing.joints["Boom"])
    M.settle(scene)
    assert bad(M.checks(scene, M.find_step(scene, "joint", "Boom")), "clash_on_the_way")


def test_an_edited_program_file_is_read_again(tmp_path):
    """The G-code program's ends are kept by the file's NAME and the machine's numbers: after the program file was
    edited on disk (a move far past Y's limits), the next check still uses the old ends and says nothing."""
    scene = make("gantry", tmp_path)
    y = scene.fresing.joints["Y"]
    y.use_limits, y.slide_min, y.slide_max = True, -0.5, 0.5
    st = M.find_step(scene, "joint", "Y")
    assert not [s for s in [c["says"] for c in bad(M.checks(scene, st), "limits")] if "the program" in s]
    blk = next(b for a in scene.fresing.animations for b in a.blocks if b.kind == "GCODE")
    path = bpy.path.abspath(blk.gcode_file)
    text = open(path, encoding="utf-8").read()
    assert "G0 X-40 Y-30 Z5" in text
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text.replace("G0 X-40 Y-30 Z5", "G0 X-40 Y-3000 Z5"))
    said = [c["says"] for c in bad(M.checks(scene, M.find_step(scene, "joint", "Y")), "limits")]
    M.forget()
    fresh = [c["says"] for c in bad(M.checks(scene, M.find_step(scene, "joint", "Y")), "limits")]
    assert any("the program" in s for s in fresh), ("precondition: read fresh, the program goes too far", fresh)
    assert said == fresh, (said, fresh)


def test_a_mark_stands_again_after_flipping_the_axis_twice(tmp_path):
    """Holds: the boom's axis turned round and back with the app's own Flip (three times): the joint is exactly as
    it was when checked, so its mark and the trolley's (which rides on it) stand again."""
    scene = make("crane", tmp_path)
    store = store_in(tmp_path)
    for name in ("Boom", "Trolley"):
        M.mark_checked(scene, M.find_step(scene, "joint", name), store)
    for _ in range(3):
        joints.flip(scene, scene.fresing.joints["Boom"])
        joints.flip(scene, scene.fresing.joints["Boom"])
        M.settle(scene)
        m = marks(scene, store)
        assert all(v[0] == "stands" for v in m.values()), m


def test_listing_the_steps_stays_quick_once_ids_are_given(tmp_path):
    """steps() on a film of 120 steps that all hold their lasting ids (given by a first write): each step's link looks
    every other step up again (``_own_id`` -> ``things``), so listing grows with the square of the steps – it should
    stay well under a second (measured: see the assertion)."""
    scene = make("crane", tmp_path)
    a = scene.fresing.animations["Boom up"]
    for i in range(119):
        b = a.blocks.add()
        b.kind, b.joint, b.name = "JOINT", "Boom", f"Boom step {i}"
        b.to_angle, b.start, b.duration = rad(i % 30), 2.0 + i, 1.0
    t = time.perf_counter()
    M.steps(scene)
    cold = time.perf_counter() - t
    for st in M.steps(scene):
        M.link_of(scene, st, give=True)
    t = time.perf_counter()
    M.steps(scene)
    warm = time.perf_counter() - t
    assert warm < max(1.0, 5 * cold), (round(cold, 3), round(warm, 3))



def test_left_behind_does_not_depend_on_where_the_slider_was_left(tmp_path):
    """The trolley joint made on the trolley's body only leaves its wheels behind; found while the trolley stands at
    0 mm, but not when its slider was left at the far end (1750 mm): the "before" gaps are measured in the pose it
    stands in, where the wheels are already 1.75 m away."""
    scene = make("crane", tmp_path)
    j = scene.fresing.joints["Trolley"]
    o, d = joints.axis_world(j)
    o, d = o.copy(), d.copy()
    part = next(ob for ob in scene.objects if ob.get("fr_name") == "TROLLEY" and ob.type == "MESH")
    joints.remove(scene, j)
    joints.create(scene, "SLIDE", [part], o, d, name="Trolley")
    M.settle(scene)
    st = lambda: M.find_step(scene, "joint", "Trolley")          # noqa: E731
    assert [c for c in bad(M.checks(scene, st()), "left_behind") if "WHEEL" in c["says"]]
    joints.set_value(scene.fresing.joints["Trolley"], 1.75)
    M.settle(scene)
    M.forget()
    said = [c["says"] for c in bad(M.checks(scene, st()), "left_behind") if "WHEEL" in c["says"]]
    joints.set_value(scene.fresing.joints["Trolley"], 0.0)
    M.settle(scene)
    assert said, [c["says"] for c in M.checks(scene, st())]


def test_a_job_stops_when_its_project_is_closed(tmp_path):
    """Another project opened while Check all runs (its scene has the same name 'Scene'): the job goes on over the
    old project's freed motions and fills its results with "Could not be checked" – it should stop."""
    scene = make("crane", tmp_path)
    path = str(tmp_path / "c.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    scene = bpy.context.scene
    job = M.Job(scene)
    assert job.step(0.0)
    bpy.ops.wm.open_mainfile(filepath=path)
    assert bpy.context.scene.name == job.scene_name
    job.step(30.0)
    junk = [c["says"] for r in job.results for c in r["checks"] if "Could not be checked" in c["says"]]
    assert job.stopped and not junk, (job.stopped, len(junk), junk[:1])


def test_a_name_that_says_where_a_joint_sits_is_no_promise_of_direction(tmp_path):
    """A joint called "Lower boom" (the lower of two booms) is read as "+ should go down": its + lifts, so a false
    "The wrong way round" problem is said – a word that names a place ("lower", "upper") promises no direction."""
    scene = make("crane", tmp_path)
    scene.fresing.joints["Boom"].name = "Lower boom"
    M.settle(scene)
    said = [c["says"] for c in bad(M.checks(scene, M.find_step(scene, "joint", "Lower boom")), "way_round")]
    assert not said, said


def test_a_set_up_step_is_no_promise_of_up(tmp_path):
    """A Move joint step named "Set-up for transport" that lowers the boom to 0° reads as "should go up" (the
    hyphen splits off "up"), and its downward move is said to be the wrong way round."""
    scene = make("crane", tmp_path)
    a = scene.fresing.animations["Boom up"]
    b = a.blocks.add()
    b.kind, b.joint, b.name, b.use_from = "JOINT", "Boom", "Set-up for transport", True
    b.to_angle, b.start, b.duration = 0.0, 3.0, 2.0
    M.settle(scene)
    said = [c["says"] for c in bad(M.checks(scene, M.find_step(scene, "joint", "Boom")), "way_round")]
    assert not said, said


def test_a_cylinder_whose_arm_joint_was_removed(tmp_path):
    """Holds: the boom joint removed: the luffing cylinder has no arm joint; Check all says so in words, every step
    whose joint is gone says it too, nothing "Could not be checked", the pose is as before."""
    scene = make("crane", tmp_path)
    joints.remove(scene, scene.fresing.joints["Boom"])
    M.settle(scene)
    before = pose(scene)
    res = M.check_all(scene)
    said = [(r["step"]["words"], c["says"]) for r in res for c in bad(r["checks"])]
    assert not any("Could not be checked" in s for _w, s in said), said
    assert any(w == 'cylinder "Luffing cylinder"' and "Nothing moves the rod" in s for w, s in said), said
    assert any("moves the joint 'Boom', which is no" in s for _w, s in said), said
    assert pose(scene)[0] == before[0]
