"""Model for 3D printing, task 1010: what the window says before Make. A made chain that holds a joint is named and left out at
one click; the joints are tried with the same functions as Make; two colours at a time by a choice per colour."""

import os
import time

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, chain_make, joints, ops_print_model as OP, print_model as P  # noqa: E402
from fresing_render.core import print_model as core  # noqa: E402

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    OP.stop_trial()
    fresing_render.unregister()


def bring(name, set_up):
    OP.stop_trial()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, name), quality="draft") == {"FINISHED"}
    scene = bpy.context.scene
    set_up(scene)
    bpy.context.view_layer.update()
    return scene


def tried(scene):
    """What the window's timer does, until the trial has said something."""
    OP.reading(bpy.context, again=True)
    end = time.monotonic() + 240
    while time.monotonic() < end:
        OP.trial_step(bpy.context)
        t = OP.STATE["trial"]
        if t is not None and (t.got is not None or t.error):
            assert not t.error, t.error
            return t.got
        time.sleep(0.05)
    raise AssertionError("no trial in 240 s")


def test_a_made_chain_that_holds_a_joint_is_named_and_left_out_at_a_click():
    scene = bring("test_chains.step", chain_make.set_up_test_model)
    chain = chain_make.TEST_MADE[3]
    r = OP.reading(bpy.context, again=True)
    assert r.has_loop and r.loops, [(t[1], t[3]) for t in P.loops(scene, P.Bodies(scene))]
    assert set(r.loops.values()) == {chain}
    held = set(r.loops)
    words = OP.before_words(scene, r)["joints"]
    for name in held:
        assert any(w.startswith(f"{name}: the chain {r.loops[name]}") and OP.LOOPS_OUT in w for w in words), words
    job, _me = P.collect_joints(bpy.context)
    assert any(len(p.get("loop", ())) > 1 for p in job["parts"])
    scene.fresing.print_loops_out = True
    r = OP.reading(bpy.context, again=True)
    assert not r.loops and r.has_loop
    assert not any(OP.LOOPS_OUT in w for w in OP.before_words(scene, r)["joints"])
    assert any("left out, buy one that fits" in w for w in OP.before_words(scene, r)["left"])
    job, _me = P.collect_joints(bpy.context)
    assert not any(len(p.get("loop", ())) > 1 for p in job["parts"])
    assert held <= {j["name"] for j in job["joints"]}
    assert P.left_out(scene, P.Bodies(scene))
    assert any(len(p.get("loop", ())) == 1 for p in job["parts"])      # the tracks on one frame are printed as before


def test_the_window_tries_the_joints_with_what_make_does():
    scene = bring("test_print_crane.step", P.set_up_test_model)
    s = scene.fresing.printing
    s.scale_pick, s.base, s.strip = "150", False, False
    r = OP.reading(bpy.context, again=True)
    assert OP.trial_line(scene, r)[1] == "SORTTIME"
    got = tried(scene)
    job, me = P.collect(bpy.context)
    made = core.work(job, me)
    assert {j["name"]: (j["style"], round(j["least"], 3) if j["least"] is not None else None, j["warn"]) for j in got["joints"]} \
        == {j["name"]: (j["style"], round(j["least"], 3) if j["least"] is not None else None, j["warn"]) for j in made["joints"]}
    r = OP.reading(bpy.context)
    line = OP.trial_line(scene, r)
    assert line[0].startswith("Tried: ") and not line[2]
    # another scale: that trial is of the past, and a joint that cannot be made is named with what helps
    s.scale_pick, s.scale_own = "OWN", 700.0
    assert OP.trial_now(scene, r) is None
    got = tried(scene)
    assert got["stiff"] and all("fixed" in w and (" it moves (tried)" in w or "Or " in w) for _n, w in got["stiff"]), "\n".join(w for _n, w in got["stiff"])
    r = OP.reading(bpy.context)
    assert OP.before_words(scene, r)["joints"] == [w for _n, w in got["stiff"]]
    # what is only for the beds asks for no new trial
    key = P.trial_key(scene, r)
    scene.fresing.print_room, scene.fresing.print_two, s.base = 20.0, True, True
    assert P.trial_key(scene, r) == key
    # a change stops the program that runs
    s.scale_own = 710.0
    OP.trial_step(bpy.context, force=True)
    OP.trial_step(bpy.context, force=True)
    task = OP.STATE["trial"].task
    assert task is not None and os.path.isdir(task.tmp)
    s.scale_own = 720.0
    OP.trial_step(bpy.context)
    assert task.proc.poll() is not None and not os.path.exists(task.tmp)
    OP.stop_trial()


def test_two_colours_by_a_choice_per_colour():
    scene = bring("test_print_crane.step", P.set_up_test_model)
    r = OP.reading(bpy.context, again=True)
    rows = P.tones(scene, r)
    assert len(rows) > 1 and {t for _c, _n, t in rows} <= {"light", "dark"}
    c, _names, tone = rows[0]
    assert bpy.ops.fresing.print_colour(colour=c) == {"FINISHED"}
    assert P.tones(scene, r)[0][2] == ("dark" if tone == "light" else "light")
    st = P.settings(scene, r.longest)
    assert st["swap"] == [c] and "room" not in st and not st["two"]
    scene.fresing.print_room = 16.0
    assert P.settings(scene, r.longest)["room"] == 16.0
    assert bpy.ops.fresing.print_colour(colour=c) == {"FINISHED"}
    assert not P.settings(scene, r.longest)["swap"]


def test_trial_shows_the_hook_and_replaces_the_rope():
    scene = bring("test_print_crane.step", P.set_up_test_model)
    s = scene.fresing.printing
    s.scale_pick, s.printer, s.base = "50", "OWN", False
    got = tried(scene)
    r = OP.reading(bpy.context)
    words = OP.before_words(scene, r)
    assert any(line.startswith("HOOK:") for line in words["thick"]), words
    assert not any("HOOK ROPE" in line for line in words["thick"])
    assert any("HOOK ROPE" in line for line in got["pins"])
    assert "assembled" in OP.size_words(scene, r)[1]


def test_hinge_choices_are_for_the_print():
    scene = bring("test_print_crane.step", P.set_up_test_model)
    scene.fresing.printing.scale_pick, scene.fresing.printing.scale_own = "OWN", 700.0
    r = OP.reading(bpy.context, again=True)
    words = OP.before_words(scene, r)["joints"]
    assert any("eye" in w and "available" in w for w in words), words
    joint = next(j for j in P.ticked(scene) if any(w.startswith(j.name + ":") for w in words))
    key = P.trial_key(scene, r)
    assert bpy.ops.fresing.print_eye(joint=joint.name, choice="THICK") == {"FINISHED"}
    assert key != P.trial_key(scene, r)
    job, _ = P.collect_joints(bpy.context)
    assert [j["name"] for j in job["joints"] if j.get("thicken")] == [joint.name]
    assert bpy.ops.fresing.print_eye(joint=joint.name, choice="FIXED") == {"FINISHED"}
    assert not joint.print_moves and joint.motion
