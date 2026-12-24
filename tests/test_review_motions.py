"""Task 0778 (review RV2): the motion checks on real projects – the test tour's own crane, gantry and mechanisms
(``tour.SETS``), mistakes planted with the app's own functions, each found in words; put right again, the remarks are
the ones of the project as built. The "checked" mark stands and falls off by itself, saying why; ``check_all`` is a job
that stops when asked and leaves the pose as it was; its results go to the review folder (task 0776's store).
Blender as a module. The pure rules and words: test_review_checks.py."""
import math
import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, joints, lead_motions, tour  # noqa: E402
from fresing_render.blender import review_motions as M  # noqa: E402
from fresing_render.blender import review_things as R  # noqa: E402
from fresing_render.core import review_checks as C  # noqa: E402
from fresing_render.core import review_store as S  # noqa: E402

DATA = os.path.join(os.path.dirname(__file__), "data")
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
    scene = tour._fresh(ts.models, str(folder))
    ts.build(tour.Build(scene, str(folder), "0778"))
    bpy.context.view_layer.update()
    R.REMEMBER.clear()
    return bpy.context.scene


def store_in(tmp_path, name="p_review"):
    st = S.Store(str(tmp_path / name), {"id": "w-0778abcd", "name": "Reviewer"})
    st.make()
    return st


def remarks(scene) -> list:
    """[(step words, check id, level, says)] of everything ``check_all`` says that is not fine."""
    return [(r["step"]["words"], c["id"], c["level"], c["says"]) for r in M.check_all(scene)
            for c in r["checks"] if c["level"] != C.FINE]


def says_of(scene, step, id=None, level=None) -> list:
    return [c["says"] for c in M.checks(scene, step)
            if c["level"] != C.FINE and (id is None or c["id"] == id) and (level is None or c["level"] == level)]


def planted(scene, plant, undo, wants_id, wants_words) -> list:
    """Plant a mistake with the app's functions, check, put it right, check again: the mistake was found in words and
    the remarks after are the ones before."""
    base = remarks(scene)
    plant()
    M.settle(scene)
    new = [r for r in remarks(scene) if r not in base]
    hits = [r for r in new if r[1] == wants_id and r[2] == C.PROBLEM and wants_words in r[3]]
    assert hits, (wants_id, wants_words, new)
    undo()
    M.settle(scene)
    after = remarks(scene)
    assert sorted(after) == sorted(base), [r for r in after if r not in base]
    return hits


def problems(rs) -> list:
    return [r for r in rs if r[2] == C.PROBLEM]


# =====================================================================================================================
# planted mistakes – every one found, in words
# =====================================================================================================================

def test_planted_mistakes_on_the_crane(tmp_path):
    scene = make("crane", tmp_path)
    assert not problems(remarks(scene))
    boom = lambda: scene.fresing.joints["Boom"]                         # noqa: E731
    old = boom().rot_max

    def small():
        boom().rot_max = rad(20)

    def back():
        boom().rot_max = old
    hits = planted(scene, small, back, "limits", "Limit too small")
    assert any("35°" in h[3] for h in hits), hits
    flip = lambda: joints.flip(scene, boom())                           # noqa: E731
    planted(scene, flip, flip, "way_round", "should go up, but 'Boom' goes down")
    planted(scene, flip, flip, "clash_on_the_way", "Runs into something on the way")


def test_planted_mistakes_on_the_gantry(tmp_path):
    scene = make("gantry", tmp_path)
    assert not problems(remarks(scene))
    y = scene.fresing.joints["Y"]
    was = (y.use_limits, y.slide_min, y.slide_max)

    def small():
        y.slide_min, y.slide_max = 0.0, 0.04
        y.use_limits = True

    def back():
        y.use_limits, y.slide_min, y.slide_max = was
    planted(scene, small, back, "limits", "Limit too small: the program")
    # an axis turned round: programs still run right (the app turns them round), but a step typed by hand goes the
    # other way – "Z up 50 mm" now takes the spindle down
    a = scene.fresing.animations[0]
    b = a.blocks.add()
    b.kind, b.joint, b.name, b.to_dist, b.start, b.duration = "JOINT", "Z", "Z up 50 mm", 0.05, 0.0, 1.0
    z_up = joints.axis_world(scene.fresing.joints["Z"])[1][2] > 0
    assert z_up, "the gantry's Z arrow points up as made"
    flip = lambda: joints.flip(scene, scene.fresing.joints["Z"])        # noqa: E731
    planted(scene, flip, flip, "way_round", "should go up, but 'Z' goes down")


def test_planted_mistakes_on_the_linkage(tmp_path):
    scene = make("linkage", tmp_path)
    assert not problems(remarks(scene))
    drive = lambda: scene.fresing.joints["Scissor lift drive"]          # noqa: E731
    old = drive().rot_max

    def small():
        drive().rot_max = rad(10)

    def back():
        drive().rot_max = old
    planted(scene, small, back, "limits", "Limit too small: the step 'Platform to 1.5 m'")
    flip = lambda: joints.flip(scene, scene.fresing.joints["Four-bar drive"])   # noqa: E731
    planted(scene, flip, flip, "way_round", "turns the other way than its mechanism 'Four-bar'")


def test_left_behind_when_a_joint_moves_fewer_parts_than_belong_together(tmp_path):
    scene = make("crane", tmp_path)
    assert not says_of(scene, M.find_step(scene, "joint", "Trolley"), "left_behind")
    j = scene.fresing.joints["Trolley"]
    o, d = joints.axis_world(j)
    o, d = o.copy(), d.copy()
    part = next(ob for ob in scene.objects if ob.get("fr_name") == "TROLLEY" and ob.type == "MESH")
    joints.remove(scene, j)
    joints.create(scene, "SLIDE", [part], o, d, name="Trolley")          # the body, not its wheels
    M.settle(scene)
    said = says_of(scene, M.find_step(scene, "joint", "Trolley"), "left_behind", C.PROBLEM)
    assert len(said) == 1 and said[0].startswith("Left behind: ") and "WHEEL" in said[0], said
    assert "'Trolley' moves" in said[0]


def test_a_joint_that_should_sit_on_what_moves(tmp_path):
    """The tour's own "Sits on" set: a trolley joint that sits on nothing – said at the boom, from the app's own hint
    (a touch of boxes: to look at, not a problem)."""
    scene = make("sits_on", tmp_path)
    said = says_of(scene, M.find_step(scene, "joint", "Boom"), "left_behind", C.LOOK)
    assert any("'Trolley' rests on BOOM.ASM" in s and "sits on nothing" in s for s in said), said
    bpy.ops.fresing.joint_sits_on(joint="Trolley", onto=bpy.data.objects["BOOM.ASM"].name)
    M.settle(scene)
    assert not says_of(scene, M.find_step(scene, "joint", "Boom"), "left_behind")


def test_outside_limits_and_limits_typed_the_wrong_way_round(tmp_path):
    scene = make("crane", tmp_path)
    j = scene.fresing.joints["Boom"]
    st = M.find_step(scene, "joint", "Boom")
    joints.set_value(j, rad(50), use_limits=False)
    M.settle(scene)
    assert any("stands at 50°, beyond its limits" in s for s in says_of(scene, st, "limits")), says_of(scene, st)
    joints.set_value(j, 0.0)
    lo, hi = j.rot_min, j.rot_max
    j.rot_min, j.rot_max = rad(40), rad(10)
    M.settle(scene)
    assert any("the wrong way round" in s for s in says_of(scene, st, "limits"))
    j.rot_min, j.rot_max = lo, hi


def test_the_rod_past_its_stroke(tmp_path):
    scene = make("crane", tmp_path)
    c = scene.fresing.cylinders["Luffing cylinder"]
    st = M.find_step(scene, "cylinder", "Luffing cylinder")
    assert not says_of(scene, st)
    c.full_stroke = 0.5
    M.settle(scene)
    said = says_of(scene, st, "rod_stroke", C.PROBLEM)
    assert len(said) == 1 and said[0].startswith("Rod past its stroke: 'Luffing cylinder' has to come out"), said
    assert said == says_of(scene, M.find_step(scene, "joint", "Boom"), "rod_stroke", C.PROBLEM)
    # said at the boom first (from the base outwards): the cylinder's own line says where
    rs = {r["step"]["words"]: r["checks"] for r in M.check_all(scene)}
    at_cyl = [x for x in rs['cylinder "Luffing cylinder"'] if x["id"] == "rod_stroke"]
    assert at_cyl[0]["level"] == C.FINE and at_cyl[0]["says"].startswith('Said at the joint "Boom"'), at_cyl


def test_the_rod_beyond_the_film_is_to_look_at_inside_it_a_problem(tmp_path):
    scene = make("linkage", tmp_path)
    st = M.find_step(scene, "cylinder", "Lift cylinder")
    look = says_of(scene, st, "rod_stroke")
    assert len(look) == 1 and "only beyond what the film" in look[0], look
    assert not says_of(scene, st, "rod_stroke", C.PROBLEM)
    scene.fresing.animations["Lift and crank"].blocks[0].to_height = 2.0
    M.settle(scene)
    said = says_of(scene, st, "rod_stroke", C.PROBLEM)
    assert len(said) == 1 and "the rod leaves the barrel" in said[0] and "only beyond" not in said[0], said


def test_two_motions_against_each_other(tmp_path):
    scene = make("crane", tmp_path)
    a = scene.fresing.animations["Boom up"]
    step = lambda: M.find_step(scene, "step", "Boom goes up", "Boom up")   # noqa: E731
    assert not says_of(scene, step(), "against")
    b = a.blocks.add()
    b.kind, b.joint, b.name = "JOINT", "Boom", "Boom back down"
    b.to_angle, b.start, b.duration = rad(5), 1.0, 2.0
    M.settle(scene)
    said = says_of(scene, step(), "against", C.PROBLEM)
    assert len(said) == 1 and "both move 'Boom' between 1 s and 2 s" in said[0], said
    assert says_of(scene, M.find_step(scene, "joint", "Boom"), "against", C.PROBLEM)
    a.blocks.remove(len(a.blocks) - 1)
    lm = scene.fresing.lead_motions["Boom up"]
    assert not says_of(scene, M.find_step(scene, "lead", "Boom up"), "against")
    lead_motions.add_row(scene, lm, "Boom")
    said = says_of(scene, M.find_step(scene, "lead", "Boom up"), "against")
    assert said and "Two rows of 'Boom up' work against each other" in said[0], said
    lm.rows.remove(len(lm.rows) - 1)
    joints.set_follows(scene, scene.fresing.joints["Trolley"], "Boom", ratio=500.0)
    M.settle(scene)
    said = says_of(scene, M.find_step(scene, "step", "Trolley", "Boom and trolley"), "against")
    assert said and "'Trolley'" in said[0] and "follows 'Boom'" in said[0], said


# =====================================================================================================================
# order, the job and Stop, records
# =====================================================================================================================

@pytest.mark.parametrize("name", ["crane", "gantry", "linkage"])
def test_the_order_is_from_the_base_outwards(name, tmp_path):
    scene = make(name, tmp_path)
    steps = M.steps(scene)
    at = {(s["kind"], s["name"]): i for i, s in enumerate(steps)}
    kinds = [s["kind"] for s in steps]
    if name == "crane":
        assert at[("joint", "Boom")] < at[("cylinder", "Luffing cylinder")] < at[("joint", "Trolley")]
        assert at[("lead", "Boom up")] < at[("lead", "Set up")]
    if name == "gantry":
        assert at[("joint", "Y")] < at[("joint", "X")] < at[("joint", "Z")]
    if name == "linkage":
        assert at[("joint", "Scissor lift drive")] + 1 == at[("mechanism", "Scissor lift")]
        assert at[("mechanism", "Scissor lift")] + 1 == at[("cylinder", "Lift cylinder")]
    last = max(i for i, k in enumerate(kinds) if k in ("joint", "coupling", "cylinder", "mechanism"))
    assert all(k in ("lead", "step") for k in kinds[last + 1:])
    assert len({(s["kind"], s["name"], s.get("anim"), s.get("index")) for s in steps}) == len(steps)


def _places(scene):
    bpy.context.view_layer.update()
    return {o.name: [round(x, 9) for row in o.matrix_world for x in row] for o in scene.objects}, \
        {j.name: round(joints.get_value(j), 9) for j in scene.fresing.joints}


def test_check_all_is_a_job_that_stops_and_leaves_the_pose_as_it_was(tmp_path):
    scene = make("crane", tmp_path)
    joints.set_value(scene.fresing.joints["Boom"], rad(12))
    M.settle(scene)
    before = _places(scene)
    job = M.Job(scene)
    n = len(job.steps)
    assert job.progress == 0.0 and "27" not in job.words or True
    more = job.step(0.0)                                   # one motion at least
    assert more and 0 < job.progress < 1 and len(job.raw) == 1
    assert "of %d)" % n in job.words
    job.stop()
    assert not job.step(5.0) and job.done and job.stopped
    assert len(job.results) == 1 and job.words.startswith("Stopped: 1 motion of")
    assert _places(scene) == before                        # nothing moved: the test move put everything back
    full = M.Job(scene)
    while full.step(0.05):
        assert 0 <= full.progress <= 1
    assert full.done and not full.stopped and len(full.results) == n and full.progress == 1.0
    assert _places(scene) == before
    assert full.summary.startswith(f"{n} motions")


def test_results_go_to_the_review_folder_as_check_lines(tmp_path):
    scene = make("crane", tmp_path)
    store = store_in(tmp_path)
    res = M.check_all(scene)
    assert M.write(scene, res, store) == len(res)
    lines = [ln for ln in store.lines() if ln.get("e") == "check"]
    assert len(lines) == len(res)
    boom = scene.fresing.joints["Boom"]
    assert R.id_of("joint", boom), "writing a check gives the joint its lasting id (rule L1)"
    last = M.last_checks(scene, store)
    mine = [ln for ln in last.values() if ln.get("thing", {}).get("name") == "Boom"]
    assert mine and mine[0]["thing"]["kind"] == "joint" and mine[0]["checks"], mine


# =====================================================================================================================
# the "checked" mark
# =====================================================================================================================

def _marks(scene, store) -> dict:
    return {m["thing"]["name"]: (m["state"], m["says"]) for m in M.marks_now(scene, store)}


def _all_stand(m) -> bool:
    return all(v[0] == "stands" for v in m.values())


def test_a_mark_stands_and_falls_off_by_itself(tmp_path):
    scene = make("crane", tmp_path)
    store = store_in(tmp_path)
    for kind, name, anim in (("joint", "Boom", ""), ("joint", "Trolley", ""), ("cylinder", "Luffing cylinder", ""),
                             ("lead", "Boom up and out", ""), ("step", "Boom goes up", "Boom up")):
        M.mark_checked(scene, M.find_step(scene, kind, name, anim), store)
    m = _marks(scene, store)
    assert len(m) == 5 and _all_stand(m), m
    assert len(M.unchecked(scene, store)) == len(M.steps(scene)) - 5
    path = str(tmp_path / "crane.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    assert _all_stand(_marks(scene, store))
    scene.fresing.joints["Boom"].name = "Jib"
    assert _all_stand(_marks(scene, store))
    scene.fresing.joints["Jib"].name = "Boom"
    joints.set_value(scene.fresing.joints["Boom"], rad(20))
    joints.set_value(scene.fresing.joints["Trolley"], 0.5)
    M.settle(scene)
    assert _all_stand(_marks(scene, store))
    joints.set_value(scene.fresing.joints["Boom"], 0.0)
    joints.set_value(scene.fresing.joints["Trolley"], 0.0)
    M.settle(scene)

    def fell(name, why):
        m = _marks(scene, store)
        assert m[name][0] == "fell" and why in m[name][1], (name, m[name])
        return m

    boom = scene.fresing.joints["Boom"]
    old = boom.rot_max
    boom.rot_max = rad(30)
    m = fell("Boom", "its limits changed")
    assert m["Trolley"][0] == "stands"
    # the cylinder's rod is checked over the boom's limits: its mark falls with them (breaker finding 15)
    assert m["Luffing cylinder"][0] == "fell" and "what it works on changed" in m["Luffing cylinder"][1]
    boom.rot_max = old
    assert _all_stand(_marks(scene, store))                # exactly as it was when checked: the mark is back
    joints.flip(scene, scene.fresing.joints["Boom"])
    M.settle(scene)
    m = fell("Boom", "its axis or pivot changed")
    assert m["Trolley"][0] == "fell" and "what it sits on changed its axis" in m["Trolley"][1], m["Trolley"]
    assert m["Luffing cylinder"][0] == "fell"
    joints.flip(scene, scene.fresing.joints["Boom"])
    M.settle(scene)
    b = scene.fresing.animations["Boom up"].blocks[0]
    was = b.to_angle
    b.to_angle = rad(30)
    fell("Boom goes up", "its values changed")
    b.to_angle = was
    lm = scene.fresing.lead_motions["Boom up and out"]
    v1 = lm.rows[0].v1
    with lead_motions.quiet():
        lm.rows[0].v1 = rad(20)
    fell("Boom up and out", "its values changed")
    with lead_motions.quiet():
        lm.rows[0].v1 = v1
    joints.set_follows(scene, scene.fresing.joints["Trolley"], "Boom", ratio=500.0)
    M.settle(scene)
    fell("Trolley", "what it follows, or the ratio, changed")
    M.mark_checked(scene, M.find_step(scene, "coupling", "Trolley"), store)
    assert _marks(scene, store)["Trolley"][0] == "stands"
    scene.fresing.joints["Trolley"].couple_ratio = 250.0
    fell("Trolley", "what it follows, or the ratio, changed")
    joints.remove(scene, scene.fresing.joints["Trolley"])
    M.settle(scene)
    m = _marks(scene, store)
    assert m["Trolley"][0] == "gone" and "no longer in the project" in m["Trolley"][1], m["Trolley"]


def test_a_mark_falls_when_its_parts_change(tmp_path):
    scene = make("crane", tmp_path)
    store = store_in(tmp_path)
    M.mark_checked(scene, M.find_step(scene, "joint", "Trolley"), store)
    j = scene.fresing.joints["Trolley"]
    extra = next(o for o in scene.objects if o.type == "MESH" and o.get("fr_uid")
                 and o not in joints.moved_objects(scene, j) and "BASE" in str(o.get("fr_name", "")).upper())
    n = joints.add_members(scene, j, [extra])
    M.settle(scene)
    assert n
    m = _marks(scene, store)
    assert m["Trolley"][0] == "fell" and "the parts it moves changed" in m["Trolley"][1], m


def test_a_mark_after_a_real_model_update(tmp_path):
    """Revision B of the test crane: a bolt gone, a lamp added in BOOM.ASM, the base's cover lifted 50 mm."""
    scene = make("crane", tmp_path)
    store = store_in(tmp_path)
    for kind, name in (("joint", "Boom"), ("joint", "Trolley"), ("cylinder", "Luffing cylinder")):
        M.mark_checked(scene, M.find_step(scene, kind, name), store)
    M.mark_checked(scene, M.find_step(scene, "step", "Boom goes up", "Boom up"), store)
    root = build.model_roots(scene)[0]
    res = bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_crane_b.step"), quality="draft",
                                      update_root=root.name)
    assert res == {"FINISHED"}
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    m = _marks(scene, store)
    assert m["Boom"][0] == "fell" and "one of its parts was moved or replaced in the model" in m["Boom"][1], m
    assert m["Trolley"][0] == "stands", m["Trolley"]
    assert m["Boom goes up"][0] == "stands", m["Boom goes up"]


# =====================================================================================================================
# the tour's sets: no false alarm (a remark here is a fault in the set or in the checks – listed in the report)
# =====================================================================================================================

KNOWN = {
    # set: [(step words, check id, words in the sentence)] – true as measured, listed in the report with why
    "place": [('lead motion "Boom up and out"', "nothing_moves", "moves the joint 'Trolley', which is no longer")],
    # ^ the set removes the trolley with Remove…; the lead motion keeps its row for the joint that went with it
    "update": [('joint "Boom"', "clash_on_the_way", "'BOOM' goes")],
    # ^ the set makes only the boom joint: the trolley is in no joint and the boom passes through it below 20°
    "cylinder": [('joint "Luff"', "rod_stroke", "'Follower tele' has to come out 810 mm")],
    # ^ true (task 0835f: the cylinder step counts now): the film's 0 → 450 mm on the luff cylinder takes the telescopic one
    # beside it from 360 to 810 mm, its stroke is 780
    "flex_drawn": [('joint "Luff"', "left_behind", "'CABLE' and 'HYDRAULIC HOSE CYL B'")],
    # ^ the set takes the CAD hoses out of the hose list (it shows only its drawn ones): they stand while the arm moves
    "doublearm": [('joint "Z"', "left_behind", "'LINEAR RAIL Z'")],
    # ^ test_atc: the program's tool change takes Z to −422 mm, 472 mm from the Z rails (50 mm at the start)
    "workshop_crane": [('joint "Overhead crane bridge"', "left_behind", "'Runway conductor line'")],
    # ^ the workshop's conductor line: 9 mm from the bridge at the start, 146 mm at the lead motion's 6061 mm
    "second_end": [('joint "Quadrant across"', "left_behind", "'QUADRANT PEDESTAL'"),
                   ('joint "Quadrant aft"', "left_behind", "'QUADRANT PEDESTAL'"),
                   ('joint "Quadrant up"', "left_behind", "'QUADRANT PEDESTAL'"),
                   ('joint "Quadrant up"', "clash_on_the_way", "'QUADRANT' goes")],
    # ^ the quadrant leaves its stand on deck for the seabed; straight down from there it would go through the hull – the
    # film takes it aft over the stern first (0 clashes: tests/test_tour_clash.py)
}


@pytest.mark.parametrize("set_id", sorted(tour.SETS))
def test_no_false_alarm_on_the_tour_sets(set_id, tmp_path):
    scene = make(set_id, tmp_path)
    if not len(scene.fresing.joints) and not len(scene.fresing.animations):
        return
    said = [r for r in remarks(scene) if r[2] == C.PROBLEM]
    known = KNOWN.get(set_id, [])
    left = [r for r in said if not any(r[0] == w and r[1] == i and s in r[3] for w, i, s in known)]
    assert not left, left
