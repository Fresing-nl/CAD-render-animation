"""What the independent tester of task 0891d, round 2 found on the telehandlers for the site and on those that turn (31 Dec 2026): each fault is a test that fails until it is put right; the last ones
hold and are worth keeping. Measured with the tools of ``test_machine_round2_tester``: every connected solid against every other one, without a list of what is meant."""
import math
import os
import sys

import bpy
import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(__file__))
import test_machine_round2_tester as X                           # noqa: E402
import test_machine_round2_tester_b                          # noqa: E402, F401  (tells the tools the boom lifts)

from fresing_render.core.vehicles import machine_frame as F, modular as M                                  # noqa: E402

X.KIND.update({"site": "telehandler", "rotating": "telehandler_turning"})
SITE = ("site_12m", "site_14m", "site_17m")
TURNING = ("rotating_16m", "rotating_21m", "rotating_25m", "rotating_30m")
OUT = {"legs": 1.0, "raise": .46, "extend": .6}


def poses(start, *ps):
    """``ps`` with only the moves this machine has."""
    ids = {q.id for q in X.stood(start).rig.moves}
    return [{k: v for k, v in p.items() if k in ids} for p in ps]


def clear(start, a, b, *ps, own=(), first="near", then="near"):
    """No solid of ``a`` in one of ``b`` (names, nodes) by more than 2 mm; ``first`` / ``then`` = how fine each is drawn (a body or an upper part in full takes long)."""
    worst = (0.0, "")
    for p in poses(start, *(ps or ({},))):
        lay = X.stood(start, own, tuple(p.items()))
        got = X.deepest(X.bits(lay, *a, level=first), X.bits(lay, *b, level=then))
        worst = max(worst, (got[0], f"{start} {dict(own)} {p}: {got[1]}"))
    assert worst[0] <= .002, worst[1]


def air(start, names, but, nodes, level="near", cab=False):
    """How far (mm) the solids called ``names`` are from the nearest thing on the same node that is not one of them and does not begin with one of ``but``."""
    lay = X.stood(start)
    every = {p.name for pc in lay.pieces() if pc.node == nodes and (pc.kind == "cab") == cab for p in X.shape(pc, level).parts}
    rest = tuple(n for n in every if n not in names and not n.startswith(but))
    return round(X.gap(X.bits(lay, names, nodes, level, cab=cab), X.bits(lay, rest, nodes, level, cab=cab)) * 1000, 1)


# ----------------------------------------------------------------------------------------------------------------------- the head and its tipping cylinder
@pytest.mark.parametrize("start", ("site_12m", "site_17m"))
def test_the_tipping_cylinder_stays_out_of_the_boom_s_head(start):
    """Forks tipped forward to their stop: the rod's eye, the gland and the barrel stand in the plate of the boom's head (28 mm, 220 cm3)."""
    clear(start, (("ROD EYE", "CYLINDER ROD", "CYLINDER GLAND", "CYLINDER"), "ram_tip"), ("HEAD", "boom_"), {**OUT, "tip": 0.0}, {**OUT, "tip": .1})


@pytest.mark.parametrize("start", ("site_12m", "site_17m"))
def test_the_carriage_stays_out_of_the_boom_s_head(start):
    clear(start, ("CARRIAGE ARM", "head"), ("HEAD", "boom_"), {**OUT, "tip": 0.0})


@pytest.mark.parametrize("start", TURNING)
def test_the_tipping_rod_does_not_go_through_the_head_s_pin(start):
    """Boom up, forks tipped forward to their stop: the rod runs straight through the pin the head turns on (18 mm)."""
    clear(start, ("CYLINDER ROD", "ram_tip_rod"), ("PIN", "boom_"), {"legs": 1.0, "raise": .85, "extend": .6, "tip": .06})


def test_the_pin_s_keeper_does_not_stand_in_the_carriage():
    """The plate that keeps the pin stood 8 mm in the arm that turns; it is bolted to that arm now and turns with it."""
    clear("site_12m", ("PIN KEEPER", "head"), ("CARRIAGE ARM", "head"), {**OUT, "tip": .5}, first="close", then="close")


@pytest.mark.parametrize("start", ("rotating_16m", "rotating_30m"))
def test_head_hoses_clear_of_the_load_guard(start):
    clear(start, ("HOSE", "head_hose"), ("LOAD GUARD BAR", "head"), {"legs": 1.0, "raise": .12, "extend": .6, "tip": 1.0}, first="close", then="close")


@pytest.mark.parametrize("start", ("rotating_25m", "rotating_30m"))
def test_the_tipping_rod_s_eye_fits_between_the_lever_s_plates(start):
    clear(start, ("ROD EYE", "ram_tip_rod"), ("TIP LEVER", "head"), {**OUT, "tip": .5})


def test_head_hoses_clear_of_the_boom_s_nose():
    clear("rotating_16m", ("HOSE", "head_hose"), ("BOOM NOSE", "boom_4"), {"legs": 1.0, "raise": 0.0, "extend": .54, "tip": 1.0}, {"legs": 1.0, "raise": 0.0, "extend": 0.0, "tip": 1.0}, first="close", then="close")


# ----------------------------------------------------------------------------------------------------------------------- the boom
@pytest.mark.parametrize("start", ("site_12m", "site_17m"))
def test_the_ears_let_the_boom_s_cylinder_through(start):
    """The eye of the rod is wider than the gap between its ears (12 mm in them), the barrel stands in the ears behind (7 mm)."""
    clear(start, (("ROD EYE", "CYLINDER"), "ram_extend"), ("RAM EAR", "boom"))


def test_the_return_chain_does_not_go_through_the_hoses_plate():
    clear("site_17m", ("CHAIN", "boom_chain_"), ("FITTING PLATE", "boom_3"), {"legs": 1.0, "raise": .4, "extend": .5}, first="close", then="close")


@pytest.mark.parametrize("start", ("rotating_16m", "rotating_30m"))
def test_a_section_s_collar_does_not_stand_in_the_one_before(start):
    """All in: each collar's ring stands in the wear pads (11 mm) and the box (4 mm) of the section it slides out of."""
    clear(start, ("BOOM COLLAR", "boom_2"), (("WEAR PAD", "BOOM"), "boom"))


@pytest.mark.parametrize("start", ("site_12m", "site_17m"))
def test_the_boom_s_hoses_do_not_cross_through_each_other(start):
    for p in poses(start, {"raise": 0.0}, {"raise": 0.0, "steer": .5}, {"raise": .2}, {"raise": .46}):
        lay = X.stood(start, (), tuple(p.items()))
        hoses = [[b for b in X.bits(lay, "HOSE", f"boom_hose_{k}", "close")] for k in (1, 2, 3)]
        for i, j in ((0, 1), (0, 2), (1, 2)):
            deep, words = X.deepest(hoses[i], hoses[j])
            assert deep <= .002, (p, words)


def test_the_hoses_to_the_boom_do_not_start_in_the_floor():
    clear("rotating_25m", (("HOSE", "HOSE END"), "boom_hose"), ("TURNTABLE", "upper"), first="close")


@pytest.mark.parametrize("start", ("rotating_16m", "rotating_30m"))
def test_the_bracket_on_the_boom_clears_the_tower(start):
    clear(start, ("SERVICE BRACKET", "boom"), ("TOWER", "upper"))


# ----------------------------------------------------------------------------------------------------------------------- the legs
@pytest.mark.parametrize("start", ("rotating_16m", "rotating_30m"))
def test_a_folded_foot_does_not_stand_in_its_leg(start):
    """As it drives, legs up: the foot hangs level while the leg slopes, and its plate and sole go right through the end of the box, both beams and their collars (18 mm, 100 cm3)."""
    clear(start, (("FOOT PLATE", "FOOT SOLE", "FOOT EAR"), "foot_fl"), (("LEG BOX", "LEG BEAM", "LEG COLLAR"), "leg_fl"), {}, {"legs": .15})


@pytest.mark.parametrize("what", ("LEG BEAM", "LEG BOX"))
def test_a_leg_s_pin_ends_before_the_other_leg(what):
    """The two legs cross: the pin of one goes through the other one's box and through the beam that slides in it (35 mm)."""
    clear("rotating_25m", ("LEG PIVOT PIN", "raised"), (what, ("leg_fl", "leg_fr")), {"legs": .35}, {"legs": .5})


def test_a_leg_turns_in_its_housing():
    clear("rotating_25m", ("LEG BOSS", "leg_f"), ("LEG HOUSING", "raised"), {}, {"legs": .5})


# ----------------------------------------------------------------------------------------------------------------------- wheels and axles
@pytest.mark.parametrize("start, on", (("site_17m", "body"), ("rotating_25m", "raised")))
def test_a_wheel_turns_clear_of_the_axle_s_end(start, on):
    """What does not roll stands in what does: the yoke, both king pins' caps and the steering knuckle go 9 to 16 mm into the wheel's disc and hub."""
    for a in ((("AXLE YOKE", "KINGPIN"), on), (("STEERING KNUCKLE", "STEERING ARM"), "knuckle_f")):
        clear(start, (("DISC", "HUB"), "wheel_f"), a, {"steer": 0.0}, {}, {"steer": 1.0})


@pytest.mark.parametrize("start, on", (("site_17m", "body"), ("rotating_25m", "raised")))
def test_the_axles_are_held_by_the_frame(start, on):
    """The site ones' axles hang in the air: what is nearest on the frame is 27 mm away (the turning ones' lie in cradles, that holds)."""
    axle = ("AXLE", "AXLE HOUSING", "AXLE YOKE")
    assert air(start, axle, ("DRIVE", "KINGPIN", "STEERING", "BOLT"), on) <= 3


def test_the_drive_shaft_reaches_the_front_axle():
    lay = X.stood("site_17m")
    joints = [b for b in X.bits(lay, "DRIVE JOINT", "body") if abs(b.V[:, 1].mean()) < .1 and b.V[:, 0].mean() > -1.0]
    assert X.gap(joints, X.bits(lay, "AXLE HOUSING", "body")) <= .003
    assert all(X.gap([a], [b for b in joints if b is not a] + X.bits(lay, "DRIVE SHAFT", "body")) <= .003 for a in joints)


@pytest.mark.parametrize("start", ("site_17m", "rotating_25m", "bent_14m", "straight_40m"))
def test_the_tie_rods_hold_on_when_it_drives(start, monkeypatch, tmp_path):
    """Set up to drive: at full lock the tie rods ended 14 to 18 mm beside the ball on the rod across the axle (in the machine's own poses they meet it)."""
    import fresing_render
    from fresing_render.blender import joints, vehicle_rig, vehicles
    real = M.model_of
    monkeypatch.setattr(M, "model_of", lambda p, level, split, budget: real(p, "near", split, budget))         # (light leaves the rods out)
    monkeypatch.setattr(vehicles, "_folder", lambda: str(tmp_path))                                         # these shapes are for nobody else
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    try:
        scene, rigged = bpy.context.scene, X.stood(start).rig
        top = vehicles.add(scene, X.spec(start), parts=True)
        parts = {o.get(vehicles.PART): o for o in vehicles._own_objects(top)}
        rig = vehicle_rig.set_up(scene, top, vehicles.rig(top))
        bpy.context.view_layer.update()
        was, off = {k: np.array(o.matrix_world) for k, o in parts.items() if k}, {}
        for turn in (-.48, .2, .48):
            joints.set_value(vehicle_rig.joints_of(scene, rig)["steer"], turn)
            bpy.context.view_layer.update()
            for i in [i for i in ("fl", "fr", "rl", "rr") if f"steer_link_{i}" in rigged.nodes]:
                ball = np.array([*rigged.nodes[f"steer_link_{i}"].at, 1.0])                     # where the tie rod holds on the rod
                a, b = ((np.array(parts[n].matrix_world) @ np.linalg.inv(was[n]) @ ball)[:3] for n in (f"steer_link_{i}", f"steer_rod_{i[0]}"))
                off[turn, i] = round(float(np.linalg.norm(a - b)) * 1000, 1)
                k, w = ((np.array(parts[n].matrix_world) @ np.linalg.inv(was[n]))[:3, :3] @ [0, 1, 0] for n in (f"knuckle_{i}", f"wheel_{i}"))
                assert np.allclose(k, w, atol=1e-4), "the knuckle steers with its wheel"
        assert off and max(off.values()) <= 3, f"{start}: mm between tie rod and rod: {off}"
    finally:
        fresing_render.unregister()


# ----------------------------------------------------------------------------------------------------------------------- what hangs in the air
@pytest.mark.parametrize("start, on", (("site_17m", "body"), ("rotating_25m", "upper")))
def test_the_load_chart_hangs_on_something(start, on):
    """The flip chart in the cab: 20 mm from the pane beside it, 65 mm from the nearest lever, and nothing in between."""
    assert air(start, ("CHART", "CHART RING"), ("CHART",), on, "close", cab=True) <= 3


@pytest.mark.parametrize("start", ("rotating_16m", "rotating_25m"))
def test_the_steps_hold_on_the_tank(start):
    """Both steps stand 10 mm off the fuel tank, with nothing that carries them."""
    assert air(start, ("STEP", "STEP EDGE"), ("STEP",), "raised") <= 3


@pytest.mark.parametrize("own", ({"tool": "bucket"}, {"tool": "hook"}, {"tool": "basket"}, {"coupler": "quick"}), ids=lambda o: "-".join(o.values()))
def test_a_tool_hangs_on_the_carriage(own):
    """Every tool but the forks stands free in front of the site ones' carriage: its claws end 8 mm off the rail. The quick coupler too, and the forks on it."""
    lay = X.stood("site_17m", tuple(own.items()))
    carriage, tool = [], []
    for pc in lay.pieces():
        if pc.node == "head":
            to = carriage if pc.module.id.startswith("tele17_carriage") else tool
            to += [X.Bit(pc.node, p.name, p.mat, v, t) for p in M.placed(X.shape(pc, "near"), pc).parts if len(p.T) for v, t in X.cut(p.V, p.T)]
    assert carriage and tool
    assert X.gap(tool, carriage) <= .003


# ----------------------------------------------------------------------------------------------------------------------- own sizes the app takes without a word, choices
@pytest.mark.parametrize("start, top", (("site_12m", 2.35), ("site_17m", 2.42)))
def test_a_lower_machine_s_boom_pin_stays_out_of_the_hoses(start, top):
    """Lower than usual, the boom's pin goes down and what lies in the boom behind it does not: the pin goes through the hoses' block, their ferrules and the boom's end (16 mm)."""
    clear(start, ("BOOM PIN", "body"), (("MANIFOLD", "BOOM END"), "boom"), {}, {"raise": .4}, own=(("top", top),))


@pytest.mark.parametrize("what", (("LEG PLATE", "leg_l"), ("CYLINDER EYE", "ram_leg_l")))
def test_a_wider_machine_s_legs_stay_out_of_the_front_beam(what):
    clear("site_17m", what, ("FRONT BEAM", "body"), {}, {"legs": .5}, own=(("width", 2.68),))


@pytest.mark.parametrize("start, own, what, on", (("rotating_16m", {"width": 2.18}, "FRAME", "raised"), ("rotating_16m", {"width": 2.18, "steer": "front"}, "FRAME", "raised"),
                                                  ("site_12m", {"width": 2.12}, "TANK COVER", "body")))
def test_a_narrower_machine_s_tyres_stay_out_of_the_frame(start, own, what, on):
    """At full lock the tyres' blocks go into the frame (7 to 15 mm) and the tank's cover (5 to 6 mm); the usual width is clear."""
    clear(start, ("TYRE BLOCK", "wheel_"), (what, on), {"steer": 0.0}, {"steer": 1.0}, own=tuple(own.items()))


def test_a_shorter_one_s_boom_ear_clears_the_turntable():
    clear("rotating_25m", ("CYLINDER EAR", "boom"), ("TURNTABLE", "upper"), own=(("wheelbase", 2.75),))


@pytest.mark.parametrize("start", ("site_17m", "rotating_25m"))
def test_every_way_of_steering_it_should_have_is_offered(start):
    """Both kinds say they steer like a crab too; the choice never shows (``Run.steers`` of the four wheels leaves it out) and asked for by name it "is not known"."""
    want = next(m for m in F.modules("machine") if m.id == X.KIND[start.rsplit("_", 1)[0]]).steers
    got = [o.id for f in F.FRAME.fields(X.spec(start)) if f.id == "steer" for o in f.options]
    assert set(got) == set(want), (got, want)


@pytest.mark.parametrize("start", ("site_17m", "rotating_30m"))
def test_far_and_near_it_stays_within_its_triangles_with_the_broom(start):
    lay = X.stood(start, (("tool", "broom"),))
    for level, most in (("light", 6000), ("near", 60000)):
        n = sum(len(p.T) for pc in lay.pieces() for p in X.shape(pc, level).parts)
        assert n <= most, (level, n)


# ----------------------------------------------------------------------------------------------------------------------- what holds
@pytest.mark.parametrize("start", SITE + TURNING)
def test_cylinders_chains_and_hoses_keep_their_length_wherever_they_go(start):
    lay = X.stood(start)
    r, sizes, rnd, ways = lay.rig, lay.rig.sizes(), np.random.default_rng(4), {}
    for t in range(60):
        p = {**lay.pose, **{q.id: float(rnd.choice([q.lo, q.hi, rnd.uniform(q.lo, q.hi)])) for q in r.moves}}
        if F.FRAME.layout({**X.spec(start), **{f"to_{k}": v for k, v in p.items()}}).clashes:
            continue
        s = r.solve(p)
        for c in r.rams:
            d = float(np.linalg.norm(np.asarray(s.at(*c.b)) - np.asarray(s.at(*c.a))))
            assert sizes[c.id][0] - 5e-4 <= d <= sizes[c.id][1] + 5e-4, (c.id, d, sizes[c.id], p)
        for q in r.lines:
            P = np.asarray(q.path(s.at, s.p))
            ways.setdefault(q.id, []).append(float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum()))
    assert all(len(w) > 15 and max(w) - min(w) < .003 for w in ways.values()), {k: (round(min(w), 3), round(max(w), 3)) for k, w in ways.items()}


@pytest.mark.parametrize("start", ("site_17m", "rotating_30m"))
def test_tyres_clear_of_everything_at_full_lock(start):
    on = ("body", "raised", "upper", "leg_", "foot_")
    for p in ({"steer": 0.0}, {"steer": 1.0}):
        lay = X.stood(start, (), tuple(p.items()))
        names = {q.name for pc in lay.pieces() if pc.node.startswith(on) for q in X.shape(pc, "near").parts}
        got = X.deepest(X.bits(lay, "TYRE", "wheel_"), X.bits(lay, tuple(names), on))
        assert got[0] <= .002, got[1]


@pytest.mark.parametrize("start", ("rotating_16m", "rotating_30m"))
def test_a_foot_stands_still_and_flat_while_it_lifts(start):
    at = []
    for p in (.8, .9, 1.0):
        V = [b.V for b in X.bits(X.stood(start, (), (("legs", p),)), "FOOT SOLE", "foot_fl")][0]
        low = V[V[:, 2] < V[:, 2].min() + 5e-4]
        assert abs(V[:, 2].min()) < .001 and (np.ptp(low[:, :2], axis=0) > .25).all()
        at.append(V.mean(0))
    assert np.ptp(at, axis=0).max() < .001 and math.isfinite(at[0][0])
