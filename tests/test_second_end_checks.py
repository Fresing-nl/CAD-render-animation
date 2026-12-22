"""Task 0532g piece D (independent tests, written from the brief's "Done when", not from the engine): a sea cable's second
end comes off the carousel, runs through the lay line, is held on the quadrant, goes down with it and is let go – one
cable. The job is made by tests/second_end_job.py on the invented lay line (tests/data/test_lay.step), built once
(``job``) and saved; every test that changes something opens that file again, so the order does not matter.

Numbers of the brief: length from the off to the end within 1 mm; the line moves less than 0.15 m a frame at the pick-up,
the hold, the let go and the settling; the end stays on one spot of the quadrant within 1 mm; carousel, arm and sheaves
stand still once the end is past; posed by hand = built within 1 mm; 15 and 30 m of water; every refusal says what to do.
"""
import math
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
pytest.importorskip("OCP")
from mathutils import Vector  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import second_end_job as J  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, build, drawn, grips, hover, joints, lay_stations, paths,  # noqa: E402
                                    paths_riders, paths_sea, second_end, spool)
from fresing_render.core import lay_line as L  # noqa: E402

MM, STEP = 1e-3, 0.15                       # m (length, spot, pose); m a frame


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def values(sc, made):
    return [joints.get_value(joints.find(sc, n)) for n in (made["joint"], *(a[0] for a in J.AXES))]


def show(sc, frame):
    sc.frame_set(frame)
    J.update()


def rider_places(sc, made):
    """{name: (m from the cable's sea end to the middle of the part riding there, m it lies beside the line)}, drawn."""
    it, out = J.cable(sc, made), {}
    line = J.tube(sc, made)
    d = np.diff(line, axis=0)
    n = np.linalg.norm(d, axis=1)
    s = np.r_[0.0, np.cumsum(n)]
    for r in it.riders:
        p = r.parts[0]
        r0 = np.array(list(p["fr_r0"]), float).reshape(4, 4)
        mid = np.append(np.array(list(p["fr_mid"]), float), 1.0)
        at = (paths_riders.matrix_now(sc, it, p.part) @ np.linalg.inv(r0) @ mid)[:3]
        w = np.clip(((at - line[:-1]) * d).sum(1) / np.maximum(n * n, 1e-18), 0, 1)
        far = np.linalg.norm(at - line[:-1] - w[:, None] * d, axis=1)
        k = int(far.argmin())
        out[r.name] = (float(s[-1] - s[k] - w[k] * n[k]), float(far[k]))
    return out


FRAMES = (30, 60, 150, 250, 285, 300, 350, 400, 480, 505, 520, 650)


@pytest.fixture(scope="module")
def job(tmp_path_factory):
    folder = tmp_path_factory.mktemp("second_end")
    sc = J.start(folder)
    made = J.line(sc)
    paths_riders.add(sc, J.cable(sc, made), [J.part(sc, "SLEW POST")], where="END", at=60.0, name="From the end")
    paths_riders.add(sc, J.cable(sc, made), [J.part(sc, "DECK ROLLER STAND")], where="MARK", at=-10.0, name="By the mark")
    riders = {"before": rider_places(sc, made)}
    J.fasten(sc, made)
    J.animate(sc, made)
    b = J.build(sc, made)
    b.update(sc=sc, made=made, off=int(np.argmax(b["tail"] > 0.0)), riders=riders, values={}, table={}, spin={}, spot={},
             bed={}, held=int(math.ceil(made["pay"] / J.SPEED * J.FPS)))
    sp = next(iter(sc.fresing.spools))
    q = J.part(sc, "QUADRANT")
    for f in FRAMES:
        show(sc, f)
        b["values"][f] = values(sc, made)
        b["table"][f] = lay_stations.now(sc, J.cable(sc, made))
        riders[f] = rider_places(sc, made)
        b["bed"][f] = float(paths_sea.bed(sc).matrix_world.translation.x)
        b["spin"][f] = {n: np.array(J.part(sc, n).matrix_world) for n in ("GUIDE SHEAVE", "CABLE ROLLER", "ARM.ASM")}
        b["spin"][f]["carousel"] = np.array(joints.find(sc, sp.joint).motion.matrix_world)
        end = np.array(J.tube(sc, made)[0])
        m = q.matrix_world
        b["spot"][f] = np.array(m.to_3x3().normalized().inverted() @ (Vector(end) - m.translation))
    sc.frame_set(1)
    b["file"] = str(folder / "job.blend")
    bpy.ops.wm.save_as_mainfile(filepath=b["file"])
    return b


def again(job, clean=False):
    """The saved job opened again (``clean``: its animation stopped)."""
    bpy.ops.wm.open_mainfile(filepath=job["file"])
    sc = bpy.context.scene
    J.update()
    if clean:
        animation.clear_keys(sc)
        J.update()
    return sc


def check(b, frm=None, limit=STEP):
    """What every build of the job has to be."""
    off = int(np.argmax(b["tail"] > 0.0))
    assert off > 0 and b["r"]["ok"].all()
    assert np.ptp(b["length"][off:]) < MM, "the cable's length from the off to the end"
    assert np.abs(b["drawn"] - b["length"]).max() < MM, "the line as drawn is as long as it is paid out"
    step = J.moves(b["P"], (off if frm is None else frm) - 1)
    k = int(step.argmax()) + (off if frm is None else frm) - 1
    assert step.max() < limit, f"a jump of {step.max():.2f} m from frame {k + 1} to {k + 2}"
    return off


def trouble(b):
    """The notes that speak of a fault of the job (not of the default smallest bend)."""
    return [n for n in b["notes"] if any(w in n for w in ("pile", "too short", "too tight", "so tight", "jump", "side:", "no path"))]


# ---------------------------------------------------------------------------------------------------------------------
# the job
# ---------------------------------------------------------------------------------------------------------------------

def test_one_length_and_no_jump(job):
    off = check(job)
    assert off == int(math.floor(J.OFF_AT / J.SPEED * J.FPS)) + 1        # the first frame past 5 m paid out
    assert not trouble(job)
    assert len(job["sc"].fresing.cables) == 1


def test_the_end_let_go_lies_on_the_seabed_with_things_further_along_the_cable(job):
    """Its riders sit 37 m and more from this end: they cannot carry it."""
    z = job["P"][-1, :, 2]
    assert z.max() - z.min() < 0.02, f"the end hangs {z[0] - z.min():.2f} m above the seabed for good"


def test_the_end_stays_on_one_spot_of_the_quadrant(job):
    spots = np.array([job["spot"][f] for f in (285, 300, 350, 400, 480, 505)])
    assert np.ptp(spots, axis=0).max() < MM
    assert np.linalg.norm(job["spot"][650] - spots[0]) > 1.0             # let go: the quadrant is on its way up
    assert np.linalg.norm(job["P"][650, 0] - job["P"][649, 0]) < MM


def test_carousel_arm_and_sheaves_stand_still_once_past(job):
    spin = job["spin"]
    assert np.abs(spin[30]["GUIDE SHEAVE"] - spin[60]["GUIDE SHEAVE"]).max() > 0.01     # they did turn before
    assert np.abs(spin[30]["carousel"] - spin[60]["carousel"]).max() > 0.01
    for f in FRAMES[2:]:
        for n in ("carousel", "ARM.ASM", "GUIDE SHEAVE"):
            assert np.abs(spin[f][n] - spin[60 if n != "GUIDE SHEAVE" else 150][n]).max() < 2e-4, (n, f)
        if f > 250:
            assert np.abs(spin[f]["CABLE ROLLER"] - spin[285]["CABLE ROLLER"]).max() < 2e-4, f


def test_riders_keep_their_place_on_the_cable(job):
    for f in FRAMES:
        for n, (at, beside) in job["riders"][f].items():
            assert abs(at - job["riders"]["before"][n][0]) < 0.01, (n, f)
            assert beside < 0.03, (n, f)


def test_a_rider_set_by_the_mark_stays_when_another_is_added_while_the_end_is_held(job):
    sc, made = again(job, clean=True), job["made"]
    J.pose(sc, made, *job["values"][400])
    was = rider_places(sc, made)["By the mark"][0]
    paths_riders.add(sc, J.cable(sc, made), [J.part(sc, "QUADRANT PEDESTAL")], where="END", at=50.0, name="One more")
    J.update()
    now = rider_places(sc, made)["By the mark"][0]
    assert abs(now - was) < 0.01, f"it moved {now - was:.2f} m along the cable"


def test_build_twice_gives_the_same(job):
    sc = again(job)
    b = J.build(sc, job["made"])
    assert np.array_equal(b["P"], job["P"]) and np.array_equal(b["s"], job["s"])
    assert b["notes"] == job["notes"]


def test_saved_and_reopened_the_same(job):
    sc, made = again(job), job["made"]
    states = {30: "SPOOL", 150: "OFF", 285: "HELD", 480: "HELD"}
    for f in (30, 150, 285, 480, 520, 650):
        show(sc, f)
        assert J.apart(J.tube(sc, made), job["P"][f - 1]) < MM, f
        if f in states:
            assert second_end.state(sc, J.cable(sc, made)) == states[f], f


def test_posed_by_hand_is_what_was_built_and_paying_back_in_undoes_it(job):
    sc, made = again(job, clean=True), job["made"]
    order = [f for f in FRAMES if f < 511]
    for f in order + order[::-1]:                                        # out, then back in through the hold and the off
        J.pose(sc, made, *job["values"][f])
        assert J.apart(J.tube(sc, made), job["P"][f - 1]) < MM, (f, second_end.state(sc, J.cable(sc, made)))
        assert abs(paths_sea.bed(sc).matrix_world.translation.x - job["bed"][f]) < MM, f
    J.pose(sc, made, 0.0, 0.0, 0.0, 0.0)
    assert J.apart(J.tube(sc, made), job["P"][0]) < MM
    assert second_end.state(sc, J.cable(sc, made)) == "SPOOL" and second_end.ahead(sc, J.cable(sc, made)) == 0.0


def test_stop_animation_puts_the_seabed_back(job):
    sc, made = again(job), job["made"]
    show(sc, 480)
    animation.clear_keys(sc)
    J.pose(sc, made, 0.0, 0.0, 0.0, 0.0)
    assert np.abs(np.array(paths_sea.bed(sc).matrix_world.translation)).max() < MM


# ---------------------------------------------------------------------------------------------------------------------
# paying back in, other times
# ---------------------------------------------------------------------------------------------------------------------

def test_paid_back_in_through_the_hold_and_the_off_in_an_animation(job):
    sc, made = again(job, clean=True), job["made"]
    a = sc.fresing.animations[sc.fresing.animations_index]
    for k in range(len(a.blocks) - 1, 4, -1):                            # lay, bring the quadrant in, hold …
        a.blocks.remove(k)
    J.step(a, made["joint"], 12.0, 11.0, 0.0, "LINEAR")                  # … and all of it back onto the carousel
    paths.hold(sc, J.cable(sc, made), "a")
    b = J.build(sc, made)
    tail = b["tail"]
    on = np.flatnonzero(tail > 0.0)
    assert b["r"]["ok"].all() and tail[-1] == 0.0 and tail.max() == pytest.approx(made["pay"] - J.OFF_AT, abs=MM)
    assert np.ptp(b["length"][on]) < MM and np.abs(b["drawn"] - b["length"]).max() < MM
    assert J.moves(b["P"], on[0] - 1).max() < STEP
    assert abs(b["length"][-1] - job["length"][0]) < MM
    show(sc, sc.frame_end)
    sp = next(iter(sc.fresing.spools))
    turned = np.array(joints.find(sc, sp.joint).motion.matrix_world)
    show(sc, 1)
    assert np.abs(np.array(joints.find(sc, sp.joint).motion.matrix_world) - turned).max() < 1e-3


def test_the_words_when_it_is_paid_back_in_before_the_let_go(job):
    """The let go (frame 511) comes after the hold (frame 280) but the cable was paid back in meanwhile: "it is held only
    at frame 280, let it go later" is no help."""
    sc, made = again(job, clean=True), job["made"]
    a = sc.fresing.animations[sc.fresing.animations_index]
    for k in range(len(a.blocks) - 1, 4, -1):
        a.blocks.remove(k)
    J.step(a, made["joint"], 12.0, 5.0, 10.0, "LINEAR")
    a.tail = 5.0
    b = J.build(sc, made)
    assert len(b["P"]) > made["let_go"]
    says = [n for n in b["notes"] if "let go" in n]
    assert says, "nothing is said although nothing holds the end at the let go"
    assert not any("holds it only at frame 280" in n and "later" in n for n in says), says


def test_the_hold_is_later_while_the_quadrant_goes_down_already(job):
    """The pay-out step takes 14 s instead of 11: at the hold the quadrant is 0.8 s below the pose it was set in. No jump,
    or a sentence that says it."""
    sc, made = again(job, clean=True), job["made"]
    sc.fresing.animations[sc.fresing.animations_index].blocks[0].duration = 14.0
    b = J.build(sc, made)
    assert b["r"]["ok"].all() and np.ptp(b["length"][int(np.argmax(b["tail"] > 0)):]) < MM
    step = J.moves(b["P"], 300, 420)
    told = [n for n in b["notes"] if n not in job["notes"]]
    assert step.max() < STEP or told, f"a jump of {step.max():.2f} m at frame {301 + int(step.argmax())}, nothing said"


def test_another_off_after_the_hold(job):
    """"Comes off at" 5 -> 8 m with the end held already: 3 m of cable less lies past the quadrant."""
    sc, made = again(job, clean=True), job["made"]
    second_end.comes_off(sc, J.cable(sc, made), 8.0)
    b = J.build(sc, made)
    step = J.moves(b["P"], 260, 300)
    told = [n for n in b["notes"] if n not in job["notes"]]
    assert step.max() < STEP or told or second_end.holder_index(J.cable(sc, made)) < 0, \
        f"the end jumps {step.max():.2f} m at frame {261 + int(step.argmax())}, nothing said"


def test_let_go_before_the_hold_is_said_and_does_not_break(job):
    sc, made = again(job, clean=True), job["made"]
    a = sc.fresing.animations[sc.fresing.animations_index]
    a.blocks[0].duration = 22.0                                          # the hold: frame 551; the let go stays 511
    b = J.build(sc, made)
    says = [n for n in b["notes"] if "let go" in n]
    assert says and "511" in says[0] and "551" in says[0] and "ater" in says[0]
    assert np.isfinite(b["P"]).all() and np.ptp(b["length"][int(np.argmax(b["tail"] > 0)):]) < MM


def test_a_new_let_go_frame_after_build_is_no_change_by_hand(job):
    """Let go at another frame on the built animation, then Build: the seabed's keys are the app's own."""
    sc, made = again(job), job["made"]
    paths.let_go(sc, J.cable(sc, made), "a", 500)
    b = J.build(sc, made)
    check(b, 270)
    assert not [n for n in b["notes"] if "own change" in n], [n for n in b["notes"] if "own change" in n]


# ---------------------------------------------------------------------------------------------------------------------
# other water, cables, scenes
# ---------------------------------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def shallow(tmp_path_factory, job):
    """15 m of water, Ø 200 mm, both tensioners with their tracks: they grip."""
    sc = J.start(tmp_path_factory.mktemp("shallow"))
    made = J.fasten(sc, J.line(sc, depth=15.0, diameter=0.2, tracks=True))
    J.animate(sc, made, deep=-18.0)
    b = J.build(sc, made)
    b["made"], b["table"], b["shares"] = made, {}, {}
    for f in (1, 60, 150, 250, 300):
        show(sc, f)
        it = J.cable(sc, made)
        b["table"][f], b["shares"][f] = lay_stations.now(sc, it), grips.tensions(sc, it)
    return b


def test_15_m_of_water_a_thicker_cable_and_two_tensioners(shallow):
    check(shallow)
    assert not trouble(shallow)
    assert np.ptp(shallow["P"][-1, :, 2]) < 0.02


def test_30_m_of_water_and_a_thinner_cable(tmp_path, job):
    sc = J.start(tmp_path)
    made = J.fasten(sc, J.line(sc, depth=30.0, diameter=0.06))
    J.animate(sc, made, deep=-33.0, let_go=24.0, end=29.0, below=-14.0, rise=4.5)
    b = J.build(sc, made)
    check(b)
    assert not trouble(b) and np.ptp(b["P"][-1, :, 2]) < 0.02


def test_the_vessel_moved_on_by_hand(job):
    """"Vessel goes on by itself" off: the pay-out's own step moves the vessel on."""
    sc, made = again(job, clean=True), job["made"]
    second_end.set_lower_ahead(sc, J.cable(sc, made), False)
    J.animate(sc, made, ahead=9.0)
    b = J.build(sc, made)
    check(b, 270)
    assert np.abs(np.array(paths_sea.bed(sc).delta_location)).max() == 0.0
    show(sc, 480)
    assert abs(second_end.ahead(sc, J.cable(sc, made)) - (values(sc, made)[0] - made["pay"])) < MM > 0.0


def test_with_vessel_motion(job):
    sc, made = again(job, clean=True), job["made"]
    sc.fresing.background = "SEA"
    sc.fresing.vessel.enabled = True
    J.update()
    b = J.build(sc, made)
    q, spots = J.part(sc, "QUADRANT"), []
    for f in (285, 350, 420, 505):
        show(sc, f)
        spots.append(np.array(q.matrix_world.to_3x3().normalized().inverted() @ (Vector(J.tube(sc, made)[0]) - q.matrix_world.translation)))
    assert np.ptp(np.array(spots), axis=0).max() < MM
    assert np.ptp(b["length"][60:]) < MM
    assert J.moves(b["P"], 50, 510, exact=0.2).max() < 0.2               # (the vessel's own motion comes on top)
    late = J.moves(b["P"], 510, exact=0.2)
    k = 510 + int(np.argmax(late > 1.0))
    assert late.max() < 0.2, f"a jump of {late.max():.1f} m at frame {k + 2}; {trouble(b)}"
    assert not trouble(b)


def second_cable(sc, name="Second"):
    """Another cable into the sea: from a deck roller over the chute, 0.2 m beside the first."""
    dg = bpy.context.evaluated_depsgraph_get()
    a, c = (hover.cast(sc, dg, Vector((x, 0.2, 8.0)), Vector((0, 0, -1))) for x in (4.3, 1.7))
    paths.draw_cable(sc, drawn.spot(*a), [(c[0], np.array(c[2]), False)], None, name=name, look="POWER", diameter=0.05)
    paths_sea.add_sea_end(sc, paths.find(sc, name))


def test_a_second_sea_cable_leaves_the_job_alone(job):
    sc, made = again(job, clean=True), job["made"]
    second_cable(sc)
    b = J.build(sc, made)
    assert np.abs(b["P"] - job["P"]).max() < MM
    assert any("Second" in n and "short" in n for n in b["notes"])       # (it is held on deck while the vessel sails on)


def test_a_sea_cable_drawn_before_it(tmp_path, job):
    """The first sea cable in the list moves the seabed: the job on the second one must work, or say why not."""
    sc = J.start(tmp_path)
    second_cable(sc)
    made = J.fasten(sc, J.line(sc))
    J.animate(sc, made)
    b = J.build(sc, made)
    assert b["r"]["ok"].all() and np.ptp(b["length"][60:]) < MM
    jump = J.moves(b["P"], 100, 300).max()
    told = [n for n in b["notes"] if "Second" in n and "Lay cable" in n]
    assert told or (jump < STEP and not trouble(b)), f"a jump of {jump:.1f} m; {trouble(b)} – no word of cable 'Second'"


# ---------------------------------------------------------------------------------------------------------------------
# a model update
# ---------------------------------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def updated(job):
    sc, made = again(job, clean=True), job["made"]
    second_end.set_lower_ahead(sc, J.cable(sc, made), False)
    was = _choices(sc, made)
    root = build.model_roots(sc)[0]
    assert bpy.ops.fresing.import_step(filepath=os.path.join(J.DATA, "test_lay.step"), quality="draft",
                                       update_root=root.name) == {"FINISHED"}
    J.update()
    now = _choices(sc, made)
    second_end.set_lower_ahead(sc, J.cable(sc, made), True)
    b = J.build(sc, made)
    riders = rider_places(sc, made)
    return {"was": was, "now": now, "b": b, "riders": riders}


def _choices(sc, made):
    it = J.cable(sc, made)
    c = it.contacts[second_end.holder_index(it)]
    return {"off": it.a_off_at, "holder": c.name, "at": c.holds_at, "point": tuple(c.holds_point), "pull": c.holds_pull,
            "let go": (it.a_let_go_frame, c.let_go_frame), "ahead": bool(it.lower_ahead)}


def test_a_model_update_keeps_off_hold_and_let_go(updated, job):
    assert updated["now"] == updated["was"]
    check(updated["b"], 270)
    assert np.abs(updated["b"]["P"][:511] - job["P"][:511]).max() < MM


def test_after_a_model_update_it_settles_where_it_did(updated, job):
    """The same model again: the let go cable lies down where it did."""
    b = updated["b"]
    assert J.apart(b["P"][-1], job["P"][-1]) < 0.01, \
        f"its end lies at y {b['P'][-1, 0, 1]:.2f} m, before the update at {job['P'][-1, 0, 1]:.2f}"


def test_after_a_model_update_the_riders_are_where_they_were(updated, job):
    for n, (at, _beside) in updated["riders"].items():
        assert abs(at - job["riders"]["before"][n][0]) < 0.01, f"'{n}' moved {at - job['riders']['before'][n][0]:.2f} m"


# ---------------------------------------------------------------------------------------------------------------------
# the pull table
# ---------------------------------------------------------------------------------------------------------------------

def rows(table, word=""):
    return [r for r in table["stations"] if word in r["name"]]


def test_the_table_leaves_out_what_the_end_has_passed(job):
    t = job["table"]
    on = {f: [r["name"] for r in t[f]["stations"] if not r["past"] and r["pull"] is not None] for f in t}
    assert on[30][0] == rows(t[30])[0]["name"] and "GUIDE SHEAVE" in on[30]           # still on the carousel: all of them
    assert "GUIDE SHEAVE" not in on[150] and "STERN CHUTE" in on[150]
    assert not any("ROLL" in n or "CHUTE" in n for n in on[300]) and "QUADRANT" in on[300][0]
    for f in t:
        for r in t[f]["stations"]:
            if r["past"]:
                assert r["pull"] is None and r["r"] is None, (f, r["name"])
    assert t[30]["start"] > 1.0 and t[60]["start"] == 0.0 and t[250]["start"] == 0.0   # the free end pulls nothing
    for f in (285, 300, 400, 505):                                                     # held: the quadrant is the start
        assert t[f]["start"] == pytest.approx(rows(t[f], "QUADRANT")[0]["pull"]) and t[f]["start"] > 1.0
    assert t[400]["start"] < t[300]["start"]                             # less cable hangs from it further down
    assert t[520]["start"] == 0.0 and not t[650]["start"]                # let go; lying on the seabed
    assert not rows(t[60], "QUADRANT")[0]["past"]                        # (not reached yet: that is not "past")


def test_the_tensioners_left_hold_everything(shallow):
    t = shallow["table"]
    g = {f: [r for r in t[f]["stations"] if r["kind"] == "GRIP"] for f in t}
    top = {f: next(r["pull"] for r in t[f]["stations"] if r["kind"] == "HANG") for f in t}
    assert len(g[1]) == 2 and g[1][0]["held"] == pytest.approx(g[1][1]["held"], rel=0.01)
    assert g[60][0]["held"] == pytest.approx(g[60][1]["held"], rel=0.01) and g[60][0]["pull_in"] < 1.5
    assert g[150][0]["past"] and g[150][0]["held"] is None and not g[150][1]["past"]
    assert g[150][1]["pull_in"] == pytest.approx(0.0, abs=0.01) and g[150][1]["held"] > g[60][1]["held"] * 1.5
    assert g[250][0]["past"] and g[250][1]["past"] and top[250] > 1.0


def test_a_tensioner_the_end_has_passed_holds_nothing_in_the_panel(shallow):
    """``grips.tensions`` – the lines of 4 Motion's Tensioners – at the same frames."""
    for f, gone in ((150, 1), (250, 2), (300, 2)):
        for name, _a, _b, held in shallow["shares"][f][:gone]:
            assert abs(held) < 0.01, f"frame {f}: '{name}' holds {held:.1f} kN, but the cable has left it"


def test_pulls_of_end_in_numbers():
    """One moment per state by hand: 10 kg/m on deck (0.0981 kN per m of height), no friction."""
    def line():
        return [L.Station("Carousel", L.SPOOL, z=0.0), L.Station("T1", L.GRIP, z=1.0), L.Station("Sheave", L.SHEAVE, z=3.0),
                L.Station("T2", L.GRIP, z=2.0), L.Station("Chute", L.SHEAVE, z=2.0)]
    top, zt, w = 10.0, 2.0, 10.0
    plain, same = line(), line()
    for st in plain + same:
        st.z = np.full(2, st.z)
    a = L.pulls(plain, np.full(2, top), np.full(2, zt), w, w, back=1.0)
    b = L.pulls_of_end(same, [False, False], 0.0, top, zt, w, w, back=1.0)
    assert all(np.array_equal(np.broadcast_to(x, (2,)), y) for x, y in zip(a, b))      # no free end: the plain numbers
    assert np.array_equal(plain[1].held, same[1].held)
    st = line()
    L.set_past(st[0], [False, True, True, True])
    L.set_past(st[1], [False, False, True, True])
    L.set_past(st[2], [False, False, True, True])
    L.set_past(st[3], [False, False, False, True])
    p = np.array(L.pulls_of_end(st, [False, True, True, True], [0, 0.5, 1.5, 2.0], top, zt, w, w, back=1.0))
    k = w * 9.81 / 1000.0
    assert np.isnan(p[0, 1:]).all() and np.isnan(p[1, 2:]).all() and np.isnan(p[3, 3])
    assert p[4] == pytest.approx(top, abs=1e-6)
    assert st[3].extra["pull_in"][2] == pytest.approx(0.5 * k, abs=1e-6)               # from the end up to T2: 0.5 m
    assert st[3].held[2] == pytest.approx(top - 0.5 * k, abs=1e-6)                     # and it alone holds the rest
    assert st[1].held[1] == pytest.approx(st[3].held[1]) and st[1].held[1] + st[3].held[1] == pytest.approx(
        top - 1.5 * k, abs=1e-6)                                                       # 0.5 -> 2.0 m high
    assert np.isnan(st[1].held[2]) and np.isinf(st[0].radius[1:]).all()


# ---------------------------------------------------------------------------------------------------------------------
# refusals; the plain lay
# ---------------------------------------------------------------------------------------------------------------------

DO = ("type", "set ", "pay ", "pick ", "click", "bring", "let it", "only the last wheel")


def test_every_refusal_says_what_to_do(job):
    sc, made = again(job, clean=True), job["made"]
    said = []

    def no(f, *args):
        it = J.cable(sc, made)
        was = (_choices(sc, made) if second_end.holder_index(it) >= 0 else None, it.a_off_at)
        with pytest.raises(paths.PathError) as err:
            f(sc, it, *args)
        said.append(str(err.value))
        it = J.cable(sc, made)
        assert was == (_choices(sc, made) if second_end.holder_index(it) >= 0 else None, it.a_off_at), said[-1]
    q = second_end.holder_index(J.cable(sc, made))
    no(second_end.comes_off, 1.0e4)
    no(second_end.comes_off, -2.0)
    no(second_end.hold, q)                                               # still on the carousel
    no(second_end.hold, 0)                                               # not the last wheel
    no(second_end.hold, 99)
    no(paths.let_go, "a", 1)                                             # the frame shown: nothing holds it
    second_end.unhold(sc, J.cable(sc, made))
    J.pose(sc, made, 12.0, 0.0, 0.0, 0.0)
    no(second_end.hold, q)                                               # off, the quadrant parked
    J.pose(sc, made, 12.0, 2.0, 4.2, -3.2)
    no(second_end.hold, q)                                               # on the quadrant, the end far before it
    J.pose(sc, made, made["pay"] + 6.0)
    no(second_end.hold, q)                                               # and past it
    second_end.comes_off(sc, J.cable(sc, made), None)
    no(second_end.hold, q)                                               # it never comes off
    with pytest.raises(paths.PathError) as err:
        second_end.add_later(sc, J.cable(sc, made), None, None)
    said.append(str(err.value))
    paths_sea.remove_sea_end(sc, J.cable(sc, made))
    no(second_end.comes_off, 5.0)                                        # no sea
    print("\n".join(said))
    for s in said:
        assert any(w in s.lower() for w in DO), s
        assert len(s) < 200 and "Traceback" not in s and "None" not in s, s


def test_a_plain_lay_never_enters_the_new_code(tmp_path, monkeypatch, job):
    """An older project: the new fields at their defaults. The part of the engine that works on a second end is never
    called, no seabed is carried, the table has its plain numbers (0532d: 6.46 kN at the chute)."""
    def never(name):
        def f(*_a, **_k):
            raise AssertionError(f"second_end.{name} was called for a plain lay")
        return f
    sc = J.start(tmp_path)
    made = paths.set_up_lay_line(sc, seconds=3.0)
    it = J.cable(sc, made)
    assert it.a_off_at == -1.0 and it.lower_ahead and all(c.holds_at == -1.0 for c in it.contacts)
    assert second_end.state(sc, it) == "NONE" and second_end.holder_index(it) == -1 and second_end.carrier(sc) is None
    for n in ("solve", "_goes_on", "write_shift", "hold", "let_go"):
        monkeypatch.setattr(second_end, n, never(n))
    J.pose(sc, made, 3.0)
    J.pose(sc, made, 0.0)
    b = J.build(sc, made)
    assert "tail" not in b["r"] or not np.any(b["tail"])
    assert b["r"]["ok"].all()
    show(sc, 40)
    row = lay_stations.now(sc, J.cable(sc, made))
    assert not any(r.get("past") for r in row["stations"])
    assert next(r["pull"] for r in row["stations"] if r["kind"] == "HANG") == pytest.approx(6.46, abs=0.05)
    assert np.abs(np.array(paths_sea.bed(sc).delta_location)).max() == 0.0
    assert not [k for k in J.cable(sc, made).keys() if str(k).startswith("fr_second")]
    assert spool.of_cable(sc, J.cable(sc, made)) is not None
