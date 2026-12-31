"""What the independent tester of task 0891d, round 2 found on the boom lifts, the spiders and the trailer lifts (30 Dec 2026): each fault is a test that fails until it is put right; the last ones hold
and are worth keeping. Measured with the tools of ``test_machine_round2_tester``: every connected solid against every other one, without a list of what is meant."""
import math
import os
import random
import sys

import bpy
import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(__file__))
import test_machine_round2_tester as X                           # noqa: E402

from fresing_render.core.vehicles import machine_frame as F, modular as M                                  # noqa: E402

X.KIND.update({"bent": "boom_lift_bent", "straight": "boom_lift_straight", "boom_old": "boom_lift_old", "spider": "spider", "trailer": "trailer_lift"})
DOWN = {"legs": 1.0}
WORK = {"legs": 1.0, "riser": .45, "raise": .6}


def poses(start, *ps):
    """``ps`` with only the moves this machine has."""
    ids = {q.id for q in X.stood(start).rig.moves}
    return [{k: v for k, v in p.items() if k in ids} for p in ps]


def clear(start, a, b, ps, level="near", most=.002, own=(), of=None):
    """``X.clear`` for poses with moves this machine may not have; ``of`` = how fine ``b`` is drawn when not as ``a`` (a house or chassis in full takes long to draw)."""
    worst = (0.0, "")
    for p in poses(start, *ps):
        lay = X.stood(start, own, tuple(p.items()))
        d, words = X.deepest(X.bits(lay, *a, level=level), X.bits(lay, *b, level=of or level))
        worst = max(worst, (d, f"{start} {dict(own)} {p}: {words}"))
    assert worst[0] <= most, worst[1]


# ----------------------------------------------------------------------------------------------------------------------- steering
@pytest.mark.parametrize("start", ("bent_11m", "bent_14m", "straight_20m", "straight_40m", "boom_old_12m"))
def test_a_steered_wheel_stays_on_its_axle(start):
    """A steered wheel turns about its own middle, not about the pin at the end of the axle: at full lock its hub has left the axle altogether (35 to 159 mm of air) and holds on nothing."""
    far = {}
    for s in (0.0, .5, 1.0):
        lay = X.stood(start, (), (("steer", s),))
        for w in ("wheel_rl", "wheel_rr"):
            far[w, s] = round(X.gap(X.bits(lay, "HUB", w, only="spindle"), X.bits(lay, ("AXLE", "STEERING PIN"), "body", only="axle")) * 1000, 1)
    assert max(far.values()) <= 3, f"{start}: mm between the hub and the axle at each share of the steering: {far}"


@pytest.mark.parametrize("start", ("bent_11m", "bent_14m", "straight_40m", "boom_old_12m"))
def test_the_steering_arm_does_not_roll_with_the_wheel(start):
    """``wheel_rl`` rolls when the machine drives, and the arm (or plate) the cylinder pushes on is a piece of it: it goes round like a spoke, through the axle and the cylinder."""
    assert not [pc.node for pc in X.stood(start).pieces() if pc.module.id in ("lift_steer_arm", "lift_steer_plate") and pc.node.startswith("wheel_")]


@pytest.mark.parametrize("start", ("bent_14m", "straight_40m"))
def test_the_steering_cylinder_holds_together_when_it_drives(start, monkeypatch, tmp_path):
    """Set up to drive on its wheels: the rod goes with the wheel, round with its rolling too (300 to 420 mm out of the barrel after a quarter turn), and the barrel stays where it is (up to 172 mm)."""
    import fresing_render
    from fresing_render.blender import joints, vehicle_rig, vehicles
    real = M.model_of
    monkeypatch.setattr(M, "model_of", lambda p, level, split, budget: real(p, "near", split, budget))          # (light leaves the rods out)
    monkeypatch.setattr(vehicles, "_folder", lambda: str(tmp_path))                                             # these shapes are for nobody else
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    try:
        scene, lay, out = bpy.context.scene, X.stood(start), {}
        top = vehicles.add(scene, X.spec(start), parts=True)
        parts = {o.get(vehicles.PART): o for o in vehicles._own_objects(top)}
        rig = vehicle_rig.set_up(scene, top, vehicles.rig(top))
        bpy.context.view_layer.update()
        was = {k: np.array(parts[k].matrix_world) for k in parts if k and k.startswith("ram_steer_r")}
        s = lay.rig.solve(lay.pose)
        for how, turn in (("steer", .4), ("2L.roll", math.pi / 2)):
            joints.set_value(vehicle_rig.joints_of(scene, rig)[how], turn)
            bpy.context.view_layer.update()
            for r in lay.rig.rams:
                if r.id.startswith("steer_r"):
                    a, b = (np.append(s.at(*q), 1.0) for q in (r.a, r.b))
                    move = lambda n: np.array(parts[n].matrix_world) @ np.linalg.inv(was[n])                            # noqa: E731
                    barrel, rod = move(f"ram_{r.id}"), move(f"ram_{r.id}_rod")
                    d = ((barrel @ b) - (barrel @ a))[:3]
                    out[how, r.id] = round(float(np.linalg.norm(np.cross((rod @ b - barrel @ a)[:3], d / np.linalg.norm(d)))) * 1000)
            joints.set_value(vehicle_rig.joints_of(scene, rig)[how], 0.0)
            bpy.context.view_layer.update()
    finally:
        fresing_render.unregister()
    assert out and max(out.values()) <= 3, f"{start}: mm the rod's eye is off its barrel's axis: {out}"


# ----------------------------------------------------------------------------------------------------------------------- the trailer lifts and the spiders
@pytest.mark.parametrize("start", ("trailer_12m",))
def test_the_turntable_passes_the_mudguards(start):
    """The mudguards reach up to 0.80 m, the turntable's underside is at 0.77 m: it sweeps through both of them (14 mm thick plate, 670 cm3)."""
    clear(start, ("TURNTABLE", "upper"), ("MUDGUARD", "raised"), [{"legs": 1.0, "riser": .9, "raise": .8, "slew": s} for s in (.6, .7, .79, .9)])


@pytest.mark.parametrize("start", ("spider_17m", "spider_30m", "trailer_12m"))
def test_a_foot_folds_clear_of_its_leg(start):
    """On its way down the foot's plate, sole and tray stand in the leg and its fork (up to 26 mm)."""
    lay = X.stood(start)
    last = max(n for n in lay.rig.nodes if n.startswith("leg_fl"))
    clear(start, (("FOOT PLATE", "FOOT SOLE", "FOOT TRAY", "FOOT TRAY STOP", "FOOT PAD"), ("foot_fl", "glide_fl")), (("LEG", "LEG FORK"), last), [{"legs": x} for x in (0.0, .1, .2, .3, .4, .5)], "close")


@pytest.mark.parametrize("start", ("spider_17m", "spider_23m", "spider_30m"))
def test_the_lower_arms_cylinder_stands_over_the_turntable(start):
    """Its holding valve and port lie in the turntable's plate as it drives (25 mm)."""
    clear(start, (("HOLDING VALVE", "HOLDING VALVE INSERT", "CYLINDER PORT"), "ram_riser"), ("TURNTABLE", "upper"), [{}], "close", of="near")


def test_the_front_legs_of_the_small_spider_pass_each_other():
    """The brackets of its two front legs, and of its two rear ones, cross in the middle (11 mm), at every place of the legs."""
    for e in "fr":
        for p in ({}, {"legs": .5}, DOWN):
            lay = X.stood("spider_17m", (), tuple(p.items()))
            d, words = X.deepest(X.bits(lay, "LEG BRACKET", f"swing_{e}l"), X.bits(lay, "LEG BRACKET", f"swing_{e}r"))
            assert d <= .002, words


@pytest.mark.parametrize("start", ("spider_17m", "spider_30m"))
def test_the_rubber_tracks_run_clear_of_the_frame(start):
    """The step, the beam of the legs and the seat of the slewing ring stand in the running track (9 to 12 mm)."""
    clear(start, (("STEP", "LEG BEAM", "RING SEAT"), "raised"), ("TRACK", "raised"), [{}], "close")


def test_the_rear_leg_brackets_of_the_trailer_lift_stay_out_of_its_frame():
    """The bracket (10 mm), the leg cylinder's eye (10 mm) and the light bar at the rear end."""
    clear("trailer_12m", (("CHASSIS SIDE", "LAMP BAR"), "raised"), (("LEG BRACKET", "CYLINDER EYE", "PIPE"), ("swing_r", "ram_leg_r")), [{}, {"legs": .5}, DOWN], "close")


# ----------------------------------------------------------------------------------------------------------------------- cylinders, hoses and tracks of all of them
@pytest.mark.parametrize("start, a, b, ps", (
    ("spider_30m", (("CYLINDER PORT", "CYLINDER PIPE", "ROD EYE"), "ram_raise"), ("BOOM", "boom"), {**WORK, "raise": 0.0}),
    ("spider_30m", (("CYLINDER", "CYLINDER GLAND", "ROD EYE"), "ram_riser"), ("RISER", "riser"), {"legs": 1.0, "riser": 1.0, "raise": .5}),
    ("straight_40m", (("CYLINDER PORT", "CYLINDER PIPE"), "ram_level"), ("BOOM", "boom_4"), {"raise": 1.0}),
    ("bent_18m", ("HOLDING VALVE", "ram_extend"), ("BOOM", "boom_2"), {}),
    ("straight_20m", ("CYLINDER PIPE", "ram_extend"), ("PUSH YOKE", "boom_2"), {"raise": .5}),
    ("trailer_12m", (("HOLDING VALVE", "HOLDING VALVE INSERT"), "ram_riser"), ("HOSE", "upper"), {}),
))
def test_a_cylinder_and_its_valves_have_room(start, a, b, ps):
    clear(start, a, b, [ps], "close")


HOSES = (("HOSE", "HOSE SLEEVE", "HOSE END"), "")


@pytest.mark.parametrize("start, a, b, ps", (
    ("bent_18m", (HOSES[0], "boom_hose"), (HOSES[0], "tower_hose"), {"riser": .45, "raise": .25}),
    ("bent_14m", (HOSES[0], "boom_hose"), (HOSES[0], "tower_hose"), {"riser": .25, "raise": .6}),
    ("bent_18m", (HOSES[0], "boom_hose"), ("PIPE", "riser_2_bar"), {"riser": 1.0, "raise": .26}),
    ("bent_18m", (HOSES[0], ("head_hose", "jib_hose")), ("RAILING", "platform"), {"riser": .45, "raise": .6, "turn": 0.0}),
    ("bent_18m", ("HOSE END", "riser_hose"), ("COUNTERWEIGHT", "upper"), {}),
    ("bent_11m", (HOSES[0], "level_hose"), ("BOOM NOSE", "boom_2"), {"riser": .78, "raise": 0.0, "extend": .21}),
    ("spider_30m", (HOSES[0], "tower_hose"), (("RISER HEAD", "RISER HEAD BOSS"), "lift_tower"), DOWN),
    ("spider_30m", (HOSES[0], "tower_hose"), ("RISER PIN", "riser_2"), {"legs": 1.0, "riser": .5}),
    ("spider_30m", (HOSES[0], "push_hose"), (("BOOM", "BOOM END"), "boom"), {"legs": 1.0, "riser": .1, "raise": 1.0}),
    ("spider_30m", (HOSES[0], "leg_f"), (("LEG CRANK", "LEG"), "leg_f"), {}),
    ("trailer_12m", (HOSES[0], "push_hose"), ("RISER HEAD WEB", "lift_tower"), {"legs": 1.0, "raise": .16, "riser": 0.0}),
    ("trailer_12m", (("HOSE", "HOSE END"), "lift_level"), ("BASKET MOUNT", "platform"), {**WORK, "turn": 0.0}),
    ("straight_20m", ("HOSE", "lift_head"), ("JIB BOOM", "jib"), {"raise": .5}),
    ("straight_20m", (HOSES[0], "turn_loom"), ("HOSE", "platform"), {"raise": .5, "turn": 1.0}),
))
def test_a_hose_goes_round_the_steel(start, a, b, ps):
    """A hose through a plate, a pin or another hose."""
    clear(start, a, b, [ps], "close", of="near" if b[1] == "upper" else None)


@pytest.mark.parametrize("start", ("bent_14m", "straight_20m", "straight_40m", "spider_17m"))
def test_the_jibs_link_passes_the_hose_saddles(start):
    """With the jib up its link bar goes through the feet of the hose saddles on the jib (11 mm)."""
    clear(start, (("HOSE SADDLE FOOT", "HOSE SADDLE"), "jib"), ("JIB LINK", "jib_link"), [{**WORK, "jib": j} for j in (0.0, .5, 1.0)], "close")


@pytest.mark.parametrize("start", ("bent_11m", "straight_20m", "spider_30m", "trailer_12m"))
def test_the_pipes_on_the_boom_pass_the_sliding_tube_of_the_track(start):
    """The two steel pipes on the outer boom end in the tube that slides out with the cable track (9 mm: their whole thickness), on every one of these machines."""
    clear(start, ("BOOM PIPE", "boom"), ("TRACK TUBE", "boom_"), [{**WORK, "extend": e} for e in (0.0, .2)], "close")


def test_the_slewing_motor_passes_the_boom_cylinder():
    """The 26 m one with its boom low: the lifting cylinder lies in the motor (10 mm)."""
    clear("straight_20m", ("CYLINDER", "ram_raise"), ("SLEW MOTOR", "upper"), [{"raise": 0.0, "extend": 0.0, "jib": 1.0, "turn": 0.0}], own=(("size", "26"),))


@pytest.mark.parametrize("start, own, a, b, ps", (
    ("straight_40m", {"width": 2.24}, ("TYRE BLOCK", "wheel_fl"), ("LONG BEAM", "body"), {"steer": 1.0}),
    ("trailer_15m", {"top": 1.93}, (("CYLINDER EYE", "CYLINDER", "CYLINDER PORT"), "ram_riser"), ("TURNTABLE", "upper"), {}),
    ("spider_17m", {"wheelbase": 1.03, "width": .71}, ("LEG PIN", "swing_fl"), ("LEG PIN", "swing_fr"), {"legs": .7}),
    ("spider_17m", {"wheelbase": 1.03, "width": .71}, (("FOOT TRAY", "FOOT TRAY KEEPER", "FOOT SOLE"), "foot_f"), (("TRACK TRAY", "TRACK CLAMP"), "boom"), {}),
    ("boom_old_12m", {"top": 2.24}, ("CYLINDER PISTON", "ram_raise_rod"), ("CYLINDER", "ram_raise"), {}),
    ("boom_old_12m", {"wheelbase": 1.98, "width": 2.07, "top": 2.24}, (("HOSE", "HOSE SLEEVE"), "boom_hose"), ("HOOD", "upper"), {}),
    ("straight_40m", {"top": 2.75}, ("CYLINDER", "ram_raise"), ("SLEW MOTOR", "upper"), {}),
    ("bent_14m", {"steer": "all"}, (("CYLINDER ROD", "CYLINDER PISTON", "CYLINDER"), "ram_steer_f"), ("TYRE BLOCK", "wheel_f"), {"steer": 0.0}),
))
def test_a_machine_as_one_types_it_fits_too(start, own, a, b, ps):
    """Choices the app takes without a word: the 40 m one's steered tyres in its narrow frame (33 mm), the trailer's lower cylinder through the turntable (32 mm), the narrow spider's leg pins in each
    other (13 mm) and its feet in the boom's tray, the old one's piston through the bottom of its cylinder (17 mm) and its hoses through the hood (12 mm), the lifting cylinder in the slewing motor (15 mm),
    the front steering cylinder in the tyre (7 mm)."""
    clear(start, a, b, [ps], "close", own=tuple(own.items()), of="near" if b[1] in ("upper", "body") else None)


@pytest.mark.parametrize("start, ram, ps", (("bent_11m", "ram_level", {"raise": .5}), ("spider_30m", "ram_riser_level", {"legs": 1.0, "riser": .45, "raise": .6})))
def test_a_piston_stops_before_the_gland(start, ram, ps):
    """At the end of its way the piston is 4 mm in the gland its rod goes through."""
    clear(start, ("CYLINDER PISTON", ram + "_rod"), ("CYLINDER GLAND", ram), [ps], "close")


def test_a_knuckle_link_passes_the_hose_saddles():
    """The bent 18 m with its lower arms all the way up: 10 mm."""
    clear("bent_18m", ("KNUCKLE LINK", "knee"), ("HOSE SADDLE FOOT", ("riser_bar", "riser_2_bar")), [{"riser": 1.0, "raise": .26}], "close")


def bend(P):
    """The tightest radius along a line."""
    d = np.diff(np.asarray(P, float), axis=0)
    n = np.linalg.norm(d, axis=1)
    d, n = d[n > 1e-6] / n[n > 1e-6][:, None], n[n > 1e-6]
    a = np.arccos(np.clip((d[1:] * d[:-1]).sum(1), -1, 1))
    return float(((n[1:] + n[:-1]) / 2 / np.maximum(a, 1e-6)).min())


@pytest.mark.parametrize("start", ("bent_14m", "straight_40m", "spider_17m", "spider_30m", "trailer_12m"))
def test_no_hose_is_kinked(start):
    """The middle of a hose bent to less than twice its own thickness: the two hoses to the extension cylinder of the spiders and trailer lifts with the boom up (0.75 to 0.85 of it), the basket's own on all."""
    lay, worst = X.stood(start), {}
    for up in (0.0, .5, 1.0):
        for j in (0.0, .5, 1.0):
            p = {**lay.pose, **{q.id: q.lo + (q.hi - q.lo) * {"legs": 1.0, "jib": j, "turn": j}.get(q.id, up) for q in lay.rig.moves}}
            s = lay.rig.solve(p)
            for q in lay.rig.lines:
                if q.shape != "lift_track":
                    worst[q.id] = min(worst.get(q.id, 99.0), round(bend(q.path(s.at, s.p)) / (2 * q.v.get("r", .01)), 2))
    assert min(worst.values()) >= 2.0, f"{start}: radius of the tightest bend in thicknesses of the hose: { {k: v for k, v in worst.items() if v < 2.0} }"


# ----------------------------------------------------------------------------------------------------------------------- what holds on nothing
@pytest.mark.parametrize("start, name, node, by", (
    ("straight_20m", "HOOD", "upper", ("COUNTERWEIGHT", "TURNTABLE", "HOOD HINGE", "SKIRT")),
    ("trailer_12m", "HUB CAP", "wheel_rl", ("RIM", "BOLT")), ("trailer_15m", "HUB CAP", "wheel_rl", ("RIM", "BOLT")),
    ("straight_40m", "HUB BOLT", "wheel_fl", ("WHEEL HUB", "RIM")), ("boom_old_12m", "HUB BOLT", "wheel_fl", ("WHEEL HUB", "RIM")),
))
def test_nothing_hangs_in_the_air(start, name, node, by):
    lay = X.stood(start)
    A, B = X.bits(lay, name, node, "close"), [b for n in by for b in _some(lay, n, node)]
    far = [round(X.gap([a], B) * 1000, 1) for a in A]
    assert max(far) <= 3.0, f"{start}: {name} hangs in the air, mm to {by}: {far[:6]}"


@pytest.mark.parametrize("start, a, b", (("bent_11m", ("TURNTABLE", "upper"), ("SLEW RING", "body")),
                                         ("spider_30m", ("TRACK ROLLER", "raised"), ("TRACK", "raised"))))
def test_what_carries_the_machine_touches_it(start, a, b):
    """The turntable of the boom lifts stands 4 mm over its ring, the lower rollers of a spider 4 mm over its track."""
    lay = X.stood(start)
    B = X.bits(lay, *b, level="close")
    far = [round(X.gap([q], B) * 1000, 1) for q in X.bits(lay, *a, level="close") if a[0] != "TRACK ROLLER" or q.lo[2] < .2]
    assert (max if a[0] == "TRACK ROLLER" else min)(far) <= 3.0, f"{start}: mm between {a[0]} and {b[0]}: {far}"


def _some(lay, name, node):
    try:
        return X.bits(lay, name, node, "close")
    except AssertionError:
        return []


@pytest.mark.parametrize("start", ("straight_20m", "straight_40m", "spider_30m"))
def test_the_eye_of_the_extension_rod_goes_round_its_pin(start):
    """The rod of the cylinder in the boom hangs on the boom's own pin, and that is as thick as the rod's eye or thicker (99 mm eye on a 131 mm pin): there is no steel round it."""
    lay = X.stood(start)
    eye, = X.bits(lay, "ROD EYE", "ram_extend_rod")
    at = lambda q: (q.lo + q.hi)[[0, 2]] / 2                                                                             # noqa: E731
    pins = [p for p in X.bits(lay, ("PIN", "RISER HEAD PIN"), ("upper", "lift_tower")) if np.abs(at(p) - at(eye)).max() < .03]
    thick = max(p.hi[2] - p.lo[2] for p in pins)
    assert eye.hi[2] - eye.lo[2] >= 1.2 * thick, f"{start}: eye {(eye.hi - eye.lo)[2] * 1000:.0f} mm, pin {thick * 1000:.0f} mm"


@pytest.mark.parametrize("start, steer", (("bent_18m", "all"), ("bent_14m", "crab")))
def test_triangles_with_every_wheel_steered(start, steer):
    """The bent ones pass the limit from near (60,000) with the steering a user can choose: 60,741 and 60,323."""
    n = sum(len(p.T) for pc in X.stood(start, (("steer", steer),)).pieces() for p in X.shape(pc, "near").parts)
    assert n <= 60000, f"{start} {steer}: {n}"


# ----------------------------------------------------------------------------------------------------------------------- these hold: keep them
ALL = ("bent_11m", "bent_14m", "bent_18m", "straight_20m", "straight_40m", "boom_old_12m", "spider_17m", "spider_23m", "spider_30m", "trailer_12m", "trailer_15m")


def test_cylinders_and_hoses_wherever_they_go():
    """Any pose the app allows, as wide, long and high as can be typed too: a cylinder between its shortest and its longest, a hose as long as it was."""
    rnd = random.Random(7)
    for start in ALL:
        base = X.stood(start)
        for own in ({}, {"wheelbase": round(base.wheelbase * .9, 2), "width": round(base.width * .9, 2)}, {"wheelbase": round(base.wheelbase * 1.1, 2), "width": round(base.width * 1.1, 2)}):
            lay = F.FRAME.layout({**X.spec(start), **own})
            if lay.clashes:
                continue
            rig, long, done = lay.rig, {}, 0
            sizes = rig.sizes()
            for _ in range(24):
                p = {q.id: q.on_step(rnd.choice([q.lo, q.hi, rnd.uniform(q.lo, q.hi)])) for q in rig.moves}
                if "legs" in p and rnd.random() < .8:                    # (the arms move only on its legs)
                    p["legs"] = 100.0
                try:
                    if F.FRAME.layout({**X.spec(start), **own, **{"to_" + k: v for k, v in p.items()}}).clashes:
                        continue
                except ValueError:
                    continue
                s, done = rig.solve(p), done + 1
                for r in rig.rams:
                    d = float(np.linalg.norm(s.at(*r.b) - s.at(*r.a)))
                    assert sizes[r.id][0] - .001 < d < sizes[r.id][1] + .001, (start, own, p, r.id, d, sizes[r.id])
                if done < 8:
                    for q in rig.lines:
                        long.setdefault(q.id, []).append(float(np.linalg.norm(np.diff(np.asarray(q.path(s.at, s.p), float), axis=0), axis=1).sum()))
            assert done > 2, (start, own)
            for k, d in long.items():
                assert max(d) - min(d) < .003, (start, own, k, min(d), max(d))


@pytest.mark.parametrize("start", ("bent_18m", "spider_30m"))
def test_triangles_of_the_heaviest(start):
    lay = X.stood(start)
    for level, most in (("near", 60000), ("light", 6000)):
        assert sum(len(p.T) for pc in lay.pieces() for p in X.shape(pc, level).parts) <= most, level


@pytest.mark.parametrize("start", ("bent_14m", "straight_20m"))
def test_the_baskets_gate_opens(start):
    """Swung inward on its hinges to a right angle it meets nothing in the basket: console, foot switch, papers, toe board."""
    lay = X.stood(start)
    names = ("BASKET GATE", "GATE TOE BOARD", "GATE HANDLE", "GATE CATCH")
    leaf = X.bits(lay, names, "platform")
    other = X.bits(lay, ("RAILING", "TOE BOARD", "CONTROL BOX", "FOOT SWITCH", "MANUAL BOX", "ANCHOR SADDLE", "BASKET FRAME", "GRATING"), "platform")
    hinge = max(X.bits(lay, "GATE HINGE", "platform"), key=lambda q: (q.hi - q.lo)[2])
    x, y = (hinge.lo + hinge.hi)[:2] / 2
    for deg in range(0, 91, 10):
        a = math.radians(-deg)
        c, s = math.cos(a), math.sin(a)
        R = [[c, -s, 0, x - c * x + s * y], [s, c, 0, y - s * x - c * y], [0, 0, 1, 0]]
        for q in leaf:
            t = q.solid.transform(np.array(R))
            for o in other:
                assert (t ^ o.solid).volume() < 1e-7, (start, deg, q.name, o.name)
