"""Steering that pushes (task 0891d, round 2): the rods meet the arms at every angle, a tie rod keeps its length, the outer wheel turns less, the rod passes the rim; a cylinder is hollow down to its cap."""
import math

import numpy as np
import pytest

import bpy                                                       # noqa: F401  (mathutils)
import machine_hits as H
from fresing_render.core.vehicles import machine_frame as F, modular as M
from fresing_render.core.vehicles.machine_parts import shapes, steering as S

LINKED = ("compact_4m", "compact_6m", "farm_9m", "farm_old_6m", "heavy_23t")
LIFTS = ("bent_14m", "bent_18m", "straight_20m", "straight_40m", "boom_old_12m")      # these steer behind, or with all four



def link(lay, end):
    """The steering of one axle: its ``Link``, the solved ``Linkage``, its place and which way is ahead."""
    x, y, _front, steer, _d, _t = lay.rows[0 if end == "f" else -1]
    mid, _far = lay.way_of()
    g, r, w = 1 if x > mid else -1, lay.tyre["tyre_r"], lay.tyre["tyre_w"]
    k, far = lay.plan.link(g, y, r, w), abs(x - mid)
    most = math.degrees(math.atan2(far, far / math.tan(math.radians(lay.turns_to())) - y))
    return k, S.fitted(k, round(y, 4), round(w, 4), round(most, 2), round(lay.wheelbase, 4)), (x, y, r * .985), g


@pytest.mark.parametrize("start", LINKED + LIFTS)
def test_rods_meet_the_arms(start):
    lay = F.FRAME.layout(F.starts()[start][1])
    most = lay.steer_move.hi
    for end in lay.rods:
        k, q, (x, y, z), g = link(lay, end)
        for a in np.linspace(-most, most, 13):
            s = lay.rig.solve({"steer": float(a)})
            for e, side in (("l", 1), ("r", -1)):
                ball = s.at(f"wheel_{end}{e}", (x + g * q.back, side * (y + q.arm), z + k.high))
                pin = np.array(lay.rig.nodes[f"steer_link_{end}{e}"].at)
                tip = s.at(f"steer_link_{end}{e}", pin + (g * (q.back - q.rod), side * (y + q.arm - q.end), 0))
                assert np.linalg.norm(ball - tip) < 1e-4, (start, end, e, a)
                assert abs(np.linalg.norm(s.at(f"steer_link_{end}{e}", pin) - ball) - q.long) < 1e-4
            rod = s.value[f"steer_rod_{end}"]
            assert abs(rod) < q.stroke + 1e-3
            assert abs(a) < 1 or rod * a > 0                     # it goes to the side the machine turns to: the cylinder does work


@pytest.mark.parametrize("start", LINKED)
def test_outer_wheel_turns_less(start):
    lay = F.FRAME.layout(F.starts()[start][1])
    s = lay.rig.solve({"steer": lay.steer_move.hi})
    inner, outer = s.value["wheel_fl"], s.value["wheel_fr"]
    assert 38 < inner < 48 and 20 < outer < inner - 5
    b = lay.rig.solve({"steer": -lay.steer_move.hi})
    assert abs(b.value["wheel_fr"] + inner) < 1e-6 and abs(b.value["wheel_fl"] + outer) < 1e-6            # both sides alike
    _k, q, _at, _g = link(lay, "f")
    assert math.degrees(q.off) < 7                               # off what a machine with two steered wheels wants


def test_crab_shares_the_angle():
    """All wheels the same way: the two of an axle turn by what is asked for between them."""
    _k, q, _at, _g = link(F.FRAME.layout(F.starts()["farm_7m"][1]), "f")
    for a in np.radians((5, 15, 28)):
        i = q.both(a)
        assert i >= a - .06 and abs(i - q.at(i)[1] - 2 * a) < 1e-6


@pytest.mark.parametrize("foot", (True, False))
def test_a_cylinder_is_hollow_and_its_piston_fits(foot):
    by = {m.id: m for m in shapes.MODULES}
    tube = by["ram_tube"].make(M.Values(by["ram_tube"], {"long": 1.0, "r": .05, "bore": .03, "foot": foot}, "close", False))
    rod = by["ram_rod"].make(M.Values(by["ram_rod"], {"long": .9, "r": .028, "eye": .05, "bore": .0425}, "close", False))
    wall = [H.solid(p) for p in tube.parts if p.name in ("CYLINDER", "CYLINDER GLAND") and p.mat != "black"]
    inner = [H.solid(p) for p in rod.parts if p.name != "ROD EYE"]
    assert all(not w.is_empty() for w in wall + inner)
    for out in (.97, 1.3, 1.84):                                 # in, half way, out: the rod's eye from the barrel's
        for w in wall:
            assert all((w ^ i.translate((out, 0, 0))).volume() < 1e-9 for i in inner), out


@pytest.mark.parametrize("start", LINKED + LIFTS)
def test_a_machine_that_drives_takes_its_rods_along(start):
    """The app's own drive steers every wheel as the ground wants it, the outer one as its rods let it: they come within 2 mm of it."""
    from fresing_render.core import vehicle_rig as V
    lay = F.FRAME.layout(F.starts()[start][1])
    axles = []
    for k, (x, y, _front, steer, _d, _t) in enumerate(lay.rows):
        r, w, m = lay.tyre["tyre_r"], lay.tyre["tyre_w"], "f" if k == 0 else "r"
        a = {"name": "", "steered": bool(steer), "suspension": "SIMPLE", "sides": {
            s: {"wheel": {"parts": [f"w{m}{s}"], "at": [x, y * g, r * .985], "r": r, "w": w, "axis": [0, 1, 0]}} for s, g in (("L", 1), ("R", -1))}}
        if m in lay.rods:
            q = lay.rods[m]
            a["rack"] = {"parts": [q["rack"]], "linked": True}
            for s in "LR":
                a["sides"][s].update(knuckle=[f"k{m}{s}"], tie_rod=[q[s]["tie_rod"]], points={p: list(map(float, q[s][p])) for p in ("tie_in", "tie_out")})
        axles.append(a)
    sp = {"format": 1, "name": "", "max_steer": math.radians(40), "axles": axles}
    assert not V.problems(sp) and {q["rack"] for q in lay.rods.values()} <= V.all_parts(sp)
    plan = V.tidy(V.plan(sp))
    for a in np.radians(np.linspace(-40, 40, 9)):
        at = V.place(plan, {"steer": float(a)})
        for i, ax in enumerate(axles):
            for s in "LR" if "rack" in ax else "":
                p = np.append(ax["sides"][s]["points"]["tie_in"], 1.0)
                far = np.linalg.norm((at[V.key(i, "", "rack")] @ p - at[V.key(i, s, "tie_rod.height")] @ p)[:3])
                assert far < .002, (i, s, round(math.degrees(a)), round(far * 1000, 1))


@pytest.mark.parametrize("start", ("scissor_6m", "scissor_old_8m", "mast_6m", "scissor_rough_13m"))
def test_a_lift_that_drives_takes_its_steering_along(start):
    """The lifts whose front wheels sit in yokes: rod and tie rods, or a cylinder for each wheel, stay together while the app's own drive steers."""
    from fresing_render.blender import vehicles
    from fresing_render.core import vehicle_rig as V
    bpy.ops.wm.read_homefile(use_empty=True, app_template="")
    sp = vehicles.rig(vehicles.add(bpy.context.scene, F.starts()[start][1], parts=True, lights=False))
    assert not V.problems(sp), V.problems(sp)
    plan = V.tidy(V.plan(sp))
    ax = sp["axles"][0]
    for a in np.radians(np.linspace(-40, 40, 9)):
        at = V.place(plan, {"steer": float(a)})
        go = lambda k, p: (at[k] @ np.append(p, 1.0))[:3]                                      # noqa: E731, B023
        for s in "LR":
            d, P = ax["sides"][s], ax["sides"][s]["points"]
            assert d["knuckle"], start
            if "ram_barrel" in d:
                foot, eye = np.array(P["ram_in"]), np.array(P["ram_out"])
                on = go(V.key(0, s, "steer"), eye)
                aim = go(V.key(0, s, "ram_barrel"), eye) - foot
                assert np.linalg.norm(np.cross(aim, on - foot)) / np.linalg.norm(aim) < .001, (s, a)          # the barrel looks at the rod's eye
                back = go(V.key(0, s, "ram_rod"), foot) - on
                assert np.linalg.norm(np.cross(back, foot - on)) / np.linalg.norm(back) < .001 and back @ (foot - on) > 0, (s, a)
            else:
                assert ax["rack"]["parts"]
                far = np.linalg.norm(go(V.key(0, "", "rack"), P["tie_in"]) - go(V.key(0, s, "tie_rod.height"), P["tie_in"]))
                assert far < .002, (s, round(math.degrees(a)), round(far * 1000, 1))


@pytest.mark.parametrize("start", LINKED + LIFTS + ("site_17m", "rotating_25m", "farm_7m", "heavy_12t", "bent_11m", "trailer_12m", "scissor_6m", "scissor_old_8m", "scissor_rough_13m", "mast_6m"))
@pytest.mark.parametrize("level", ("close", "near"))
def test_a_wheel_s_disc_has_no_holes(start, level):
    """Looked at from outside along its axle a wheel is closed: thinned for "near" the site one's disc closed up in large triangles beside its rim, and one saw through."""
    lay, seen = F.FRAME.layout(F.starts()[start][1]), set()
    for pc in lay.pieces():
        if not pc.node.startswith("wheel_") or "wheel" not in pc.module.id or pc.key in seen:
            continue
        seen.add(pc.key)
        parts = [p for p in M.model_of(pc, level, False, F.BUDGET).parts if len(p.T)]
        far = max(np.hypot(p.V[:, 0], p.V[:, 2]).max() for p in parts)
        a, r = np.meshgrid(np.arange(0, 2 * math.pi, .11) + .013, np.linspace(.03, .85, 14) * far)
        Q = np.stack([(r * np.cos(a)).ravel(), (r * np.sin(a)).ravel()], 1)
        open_ = np.ones(len(Q), bool)
        for p in parts:
            t = p.V[p.T][:, :, (0, 2)]
            for k in range(0, len(t), 400):
                A, B, C = t[k:k + 400, 0], t[k:k + 400, 1], t[k:k + 400, 2]
                q = Q[open_][:, None]
                side_ = [(v[:, 0] - u[:, 0]) * (q[..., 1] - u[:, 1]) - (v[:, 1] - u[:, 1]) * (q[..., 0] - u[:, 0]) for u, v in ((A, B), (B, C), (C, A))]
                hit = ((side_[0] >= 0) & (side_[1] >= 0) & (side_[2] >= 0)) | ((side_[0] <= 0) & (side_[1] <= 0) & (side_[2] <= 0))
                open_[np.nonzero(open_)[0][hit.any(1)]] = False
        assert not open_.any(), (start, level, pc.node, f"{open_.sum()} of {len(Q)} looks go through", Q[open_][:3].round(3))
    assert seen, start
