"""Task 0857b on the test model (tools/make_test_cams.py): a tappet on a real cam, a Geneva wheel, a carrier between a sun
and a ring, a bolt with a stop – and what works on couplings: Build, copy, model update, save, mechanisms, sliders, the
3D page. Expected values come from the machine itself (``follow_example.wanted``), never from the app's curve."""

import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, build, copy, follow_example as E, joints, lead_motions,  # noqa: E402
                                    linkages, review_motions, same_setup, web3d)
from fresing_render.core import lead_motions as lm, web3d as core, web3d_env, web3d_lead  # noqa: E402

DATA = os.path.join(os.path.dirname(__file__), "data")
MODEL = os.path.join(DATA, "test_cams.step")
ON = {"Tappet": 0.003, "Geneva wheel": 0.006}          # mm / °; everything else 0.001


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    sc = bpy.context.scene
    assert bpy.ops.fresing.import_step(filepath=MODEL, quality="draft") == {"FINISHED"}
    E.set_up_test_model(sc)
    path = str(tmp_path_factory.mktemp("cams") / "cams.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    yield path
    fresing_render.unregister()


@pytest.fixture()
def scene(made):
    bpy.ops.wm.open_mainfile(filepath=made)
    bpy.context.view_layer.update()
    return bpy.context.scene


def put(sc, tail="", **deg):
    for n, v in deg.items():
        j = joints.find(sc, n + tail)
        joints.set_value(j, joints.from_display(j.kind, v))
    bpy.context.view_layer.update()


def right(sc):
    for n, v in E.test_errors(sc).items():
        assert v < ON.get(n, 0.001), (n, v)


def test_a_reopened_project_moves_right_and_needs_no_scripts(scene):
    assert joints.couplings_simple(scene)
    rng = np.random.default_rng(7)
    for turns in (1, 1, 10, -10, 40):
        for _ in range(6):
            put(scene, Shaft=360 * turns * rng.uniform(0, 1), Sun=rng.uniform(-800, 800), Ring=rng.uniform(-170, 170),
                Pusher=rng.uniform(0, 100))
            right(scene)


def test_the_film(scene):
    a = scene.fresing.animations.add()
    a.name = "Run"

    def step(kind, joint, start, seconds, **kw):
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration = kind, joint, start, seconds
        for k, v in kw.items():
            setattr(b, k, v)
    step("MOTOR", "Shaft", 0.0, 3.0, speed_rpm=40.0)
    step("JOINT", "Sun", 0.0, 2.0, to_angle=math.radians(200))
    step("JOINT", "Ring", 1.0, 2.0, to_angle=math.radians(60))
    step("JOINT", "Pusher", 0.5, 1.5, to_dist=0.1)
    assert animation.bake(scene, a)["warnings"] == []
    far = 0.0
    for f in range(1, scene.frame_end + 1, 4):
        scene.frame_set(f)
        right(scene)
        far = max(far, joints.get_value(joints.find(scene, "Bolt")))
        got = joints.played(scene, joints.find(scene, "Tappet"), [f])
        assert abs(got[0] - joints.get_value(joints.find(scene, "Tappet"))) < 1e-6
    assert far == pytest.approx(0.06, abs=1e-6)
    # a follower that does not stop is said when it goes past its limits – also when a cam does so between two keys
    j = joints.find(scene, "Tappet")
    j.slide_min, j.slide_max, j.use_limits = 0.0, 0.030, True
    joints.set_hold(scene, joints.find(scene, "Bolt"), False)
    said = animation.bake(scene, a)["warnings"]
    assert len(said) == 2 and any("'Tappet'" in w for w in said) and any("'Bolt'" in w for w in said), said


def test_a_copy_and_a_model_update_keep_it(scene):
    top = build.model_roots(scene)[0]
    copy.paste(scene, [top])
    names = [j.name for j in scene.fresing.joints]
    assert len(names) == 2 * len(E.NAMES)
    tail = names[len(E.NAMES)][len("Shaft"):]
    assert joints.find(scene, "Carrier" + tail).follows2 == "Ring" + tail
    put(scene, tail, Shaft=100, Sun=70, Ring=-40, Pusher=90)          # only the copy moves
    want = E.wanted(100, 70, -40, 90)
    for n, v in want.items():
        j, k = joints.find(scene, n + tail), joints.find(scene, n)
        assert joints.to_display(j.kind, joints.get_value(j)) == pytest.approx(v, abs=0.006)
        assert abs(joints.get_value(k)) < 1e-9
    before = {n: joints.more_of(joints.find(scene, n)) for n in E.NAMES}
    root = build.model_roots(scene)[0]
    assert bpy.ops.fresing.import_step(filepath=MODEL, quality="draft", update_root=root.name) == {"FINISHED"}
    assert {n: joints.more_of(joints.find(scene, n)) for n in E.NAMES} == before
    put(scene, Shaft=200, Sun=-70, Ring=40, Pusher=80)
    right(scene)


def test_a_copy_without_the_second_leader_says_so(scene):
    tops = [E._named(scene, n) for n in ("SUN.ASM", "CARRIER.ASM")]
    said = " ".join(copy.paste(scene, tops)["left"])
    assert "'Carrier' also follows 'Ring', which is not in the copy" in said
    j = scene.fresing.joints[-1]
    assert not j.follows2 and j.follows


def test_the_same_set_up_turned_round():
    """Use this set-up on… where a joint goes the other way: its curve is turned over, its place at 0 stays."""
    specs = {"T": {"kind": "SLIDE", "follows": "S", "ratio": 2.0, "offset_dist": 0.005, "slide_min": 0.0, "slide_max": 0.025,
                   "more": {"curve": [[0.0, 0.0], [90.0, 20.0], [360.0, 0.0]], "repeat": True}},
             "N": {"kind": "SLIDE", "follows": "T", "ratio": 1.0, "slide_min": 0.0, "slide_max": 0.03}}
    r = {"tables": []}
    same_setup._turn_round(specs, {"T"}, r)
    assert specs["T"]["more"]["curve"] == [[0.0, 0.0], [90.0, -20.0], [360.0, 0.0]] and r["tables"] == []
    assert specs["T"]["slide_min"] == pytest.approx(-0.015) and specs["T"]["slide_max"] == pytest.approx(0.010)
    assert specs["N"]["slide_min"] == pytest.approx(-0.02) and specs["N"]["slide_max"] == pytest.approx(0.01)


def test_review_says_what_is_wrong(scene):
    def said(name):
        return " ".join(c["says"] for c in review_motions._joint_checks(scene, joints.find(scene, name), False, None, {}))
    assert "beyond its own limits" not in said("Bolt")                 # it stops there
    joints.set_hold(scene, joints.find(scene, "Bolt"), False)
    assert "'Bolt' follows another joint and is taken to 0.0 mm … 100.0 mm" in said("Bolt").replace(" 0 mm", " 0.0 mm") \
        .replace(" 100 mm", " 100.0 mm")
    assert "no longer in the project" not in said("Carrier")
    step = {"kind": "joint", "id": "", "name": "Carrier"}
    j = joints.find(scene, "Carrier")
    before = review_motions._more_print(scene, j)
    joints.set_second(scene, j, "Ring", 0.5)
    assert review_motions._more_print(scene, joints.find(scene, "Carrier")) != before and step
    assert review_motions._more_print(scene, joints.find(scene, "Shaft")) == []


def test_a_mechanism_behind_a_cam(scene, tmp_path):
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_linkage_a.step"), quality="draft") == {"FINISHED"}
    m = linkages.create(scene, "SLIDER", [[E._named(scene, n)] for n in ("CRANK.CRANK.ASM", "CRANK.ROD.ASM",
                                                                         "CRANK.PISTON.ASM")],
                        base=E._named(scene, "CRANK.BASE.ASM"))
    j = linkages.input_joint(scene, m)
    name = j.name
    joints.set_follows(scene, j, "Shaft")
    joints.set_curve(scene, joints.find(scene, name), [(0, 0), (90, 60), (180, 60), (270, 0), (360, 0)], True)
    joints.set_second(scene, joints.find(scene, name), "Ring", 0.5)
    a = scene.fresing.animations.add()
    for joint, kind, kw in (("Shaft", "MOTOR", {"speed_rpm": 60.0}), ("Ring", "JOINT", {"to_angle": math.radians(40)})):
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration = kind, joint, 0.0, 2.0
        for k, v in kw.items():
            setattr(b, k, v)
    animation.bake(scene, a)
    piston = E._named(scene, "CRANK.PISTON.ASM")
    film = {}
    for f in (6, 17, 30, 45):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        film[f] = (joints.get_value(joints.find(scene, name)), piston.matrix_world.translation.copy())
    animation.clear_keys(scene)
    seen = set()
    for f, (v, p) in film.items():
        joints.set_follows(scene, joints.find(scene, name), "")
        joints.set_value(joints.find(scene, name), v)
        for _ in range(2):
            bpy.context.view_layer.update()
        assert (piston.matrix_world.translation - p).length < 2e-5, f
        seen.add(round(v, 3))
    assert len(seen) == 4


@pytest.fixture()
def page(scene, tmp_path):
    lead_motions.add(scene, "Turn", [lm.Row("Shaft", 0.0, math.radians(1080), easing="LINEAR")])
    lead_motions.add(scene, "Gears", [lm.Row("Sun", 0.0, math.radians(300)), lm.Row("Ring", 0.0, math.radians(-80))])
    lead_motions.add(scene, "Push", [lm.Row("Pusher", 0.0, 0.1)])
    job = web3d.Job(scene, str(tmp_path / "cams.glb"), size=256, hide_names=False, animation=False, light="LIVE")
    out = job.run()
    doc, binary = core.read_glb(open(out["path"], "rb").read())
    return job, out, doc, binary, web3d_env.page_settings(open(out["html"], encoding="utf-8").read())["lead"]


def test_sliders_and_the_page(scene, page):
    job, out, doc, binary, lead = page
    names = [x["name"] for x in lead["motions"]]
    for name, at in (("Turn", (7.0, 26.0, 48.5, 81.0)), ("Gears", (35.0, 100.0)), ("Push", (40.0, 90.0))):
        for p in at:
            lead_motions.apply(scene, scene.fresing.lead_motions[name], p, refresh=True)
            bpy.context.view_layer.update()
            right(scene)
            want = np.array([np.array(ob.matrix_world) for ob, _n in job._nodes])
            got = web3d_lead.page_places(doc, binary, lead, [n for _o, n in job._nodes], [(names.index(name), p)])
            off = np.linalg.norm(got[:, :3, 3] - want[:, :3, 3], axis=1)
            assert off.max() < 5e-4, (name, p, job._nodes[int(off.argmax())][0].name, off.max())
            assert np.abs(got[:, :3, :3] - want[:, :3, :3]).max() < 6e-3, (name, p)
        lead_motions.apply(scene, scene.fresing.lead_motions[name], 0.0, refresh=True)
    assert "lead_two" not in out
    assert sum("sum" in e for e in lead["joints"]) == 3      # the planets; the carrier's two shares add up by themselves


def test_two_joints_through_a_curve_or_to_a_stop_on_the_page(scene, tmp_path):
    joints.set_curve(scene, joints.find(scene, "Carrier"), [(0, 0), (90, 40), (180, 10), (360, 0)], True)
    j = joints.find(scene, "Planet 1")
    j.angle_min, j.angle_max, j.use_limits = math.radians(-20), math.radians(35), True
    joints.set_hold(scene, j, True)
    lead_motions.add(scene, "Gears", [lm.Row("Sun", 0.0, math.radians(700)), lm.Row("Ring", 0.0, math.radians(-80))])
    job = web3d.Job(scene, str(tmp_path / "two.glb"), size=256, hide_names=False, animation=False, light="LIVE")
    out = job.run()
    doc, binary = core.read_glb(open(out["path"], "rb").read())
    page_ = web3d_env.page_settings(open(out["html"], encoding="utf-8").read())["lead"]
    for p in (5.0, 33.0, 64.0, 100.0):
        lead_motions.apply(scene, scene.fresing.lead_motions["Gears"], p, refresh=True)
        bpy.context.view_layer.update()
        want = np.array([np.array(ob.matrix_world) for ob, _n in job._nodes])
        got = web3d_lead.page_places(doc, binary, page_, [n for _o, n in job._nodes], [(0, p)])
        assert np.linalg.norm(got[:, :3, 3] - want[:, :3, 3], axis=1).max() < 5e-4, p


def test_the_page_works_two_joints_out_itself(page):
    """fr_page.js and its twin ``core.web3d_lead.sum_value`` give the same values in a browser."""
    from test_web_player import NODE, _browser_works, probe
    html, lead = page[1]["html"], page[4]
    if not NODE or not _browser_works(os.path.dirname(html)):
        pytest.skip("no browser (GitHub's Linux runners)")
    k = [x["name"] for x in lead["motions"]].index("Gears")
    o = probe(html, [{"eval": f"frPage.setMotion({k}, 35), frPage.leadState()"}], query="soft=0")
    assert o["ok"], o
    pos, used = [0.0] * len(lead["motions"]), [0] * len(lead["motions"])
    pos[k], used[k] = 35.0, 1
    want = web3d_lead.with_followers(web3d_lead.joint_values(lead["motions"], pos, used), lead["joints"])
    got = o["out"][0]["joints"]
    assert len(want) >= 5 and all(abs(got[j] - v) < 1e-9 for j, v in want.items()), (want, got)


def test_a_page_without_two_leaders_is_what_it_was():
    plain = web3d_env.page_script({"lead": {"joints": [{"of": 0}]}})
    assert "[two]" not in plain and "jd.sum" not in plain
    assert "jd.sum" in web3d_env.page_script({"lead": {"joints": [{"sum": []}]}})


# ------------------------------------------------------------------------------------------- the buttons of the panel

def pick(sc, name):
    sc.fresing.joints_index = sc.fresing.joints.find(name)
    return joints.find(sc, name)


def test_the_buttons(scene):
    j = pick(scene, "Bolt")
    op = bpy.ops.fresing
    assert joints.curve_points(j) == [] and not op.curve_point.poll()
    assert op.joint_by(mode="CURVE") == {"FINISHED"}
    assert joints.curve_points(j) == [(0.0, 0.0), (100.0, 100.0)]          # its pusher's limits, on the ratio's line
    put(scene, Pusher=37)
    assert joints.get_value(joints.find(scene, "Bolt")) == pytest.approx(0.037, abs=1e-6)
    j = pick(scene, "Bolt")
    j.curve_index = 0
    assert op.curve_point(action="ADD") == {"FINISHED"} and len(joints.find(scene, "Bolt").curve) == 3
    j = pick(scene, "Bolt")
    assert joints.curve_points(j)[j.curve_index] == (50.0, 50.0)
    j.curve[j.curve_index].y = 20.0                                       # typed in the list
    put(scene, Pusher=50)
    assert joints.get_value(joints.find(scene, "Bolt")) == pytest.approx(0.020, abs=2e-6)
    assert op.curve_point(action="REMOVE") == {"FINISHED"} and op.curve_point(action="REMOVE") == {"CANCELLED"}
    assert not op.curve_shape.poll()                                      # the pusher slides: a shape is for a turn
    assert op.joint_by(mode="RATIO") == {"FINISHED"} and len(joints.find(scene, "Bolt").curve) == 0
    put(scene, Pusher=37)
    assert joints.get_value(joints.find(scene, "Bolt")) == pytest.approx(0.037, abs=1e-6)


def test_the_ready_shapes(scene):
    op = bpy.ops.fresing
    j = pick(scene, "Tappet")
    for shape, kw, at, want in (("CAM", {"size": 12.0, "moving": 80.0, "rest": 40.0, "start": 20.0}, 110.0, 12.0),
                                ("VALVE", {"size": 9.0, "moving": 60.0, "start": 0.0}, 60.0, 9.0),
                                ("SINE", {"size": 6.0, "start": 0.0}, 0.0, 0.0)):
        assert op.curve_shape(shape=shape, **kw) == {"FINISHED"}
        put(scene, Shaft=at + 720.0)
        assert 1000.0 * joints.get_value(joints.find(scene, "Tappet")) == pytest.approx(want, abs=0.002), shape
    with pytest.raises(RuntimeError, match="'Tappet' slides"):
        op.curve_shape(shape="GENEVA")
    with pytest.raises(RuntimeError, match="more than one turn"):
        op.curve_shape(shape="CAM", moving=170.0, rest=100.0)
    pick(scene, "Geneva wheel")
    assert op.curve_shape(shape="GENEVA", size=1.0, slots=6, start=10.0) == {"FINISHED"}
    put(scene, Shaft=360.0 * 3)
    v = joints.to_display("ROTATE", joints.get_value(joints.find(scene, "Geneva wheel")))
    assert abs(v) == pytest.approx(180.0, abs=0.01)
    assert j is not None


def test_every_field_can_be_set_as_the_panel_does(scene):
    j = pick(scene, "Carrier")
    j.ratio2 = 0.25
    put(scene, Sun=0, Ring=80)
    assert joints.to_display("ROTATE", joints.get_value(joints.find(scene, "Carrier"))) == pytest.approx(20.0, abs=1e-4)
    joints.find(scene, "Carrier").follows2 = ""
    put(scene, Sun=70, Ring=80)
    assert joints.to_display("ROTATE", joints.get_value(joints.find(scene, "Carrier"))) == pytest.approx(20.0, abs=1e-4)
    j = pick(scene, "Tappet")
    j.curve_repeat = False
    put(scene, Shaft=360 + 120)
    assert abs(joints.get_value(joints.find(scene, "Tappet"))) < 1e-7      # beyond its last point it waits
    joints.find(scene, "Tappet").curve_repeat = True
    put(scene, Shaft=360 + 121)
    assert joints.get_value(joints.find(scene, "Tappet")) == pytest.approx(0.04, abs=1e-7)
