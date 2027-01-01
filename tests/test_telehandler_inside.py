"""Task 0891d, round 2: what drives the site telehandlers' boom – chains that keep their length, wheels and hoses with room between the boxes, pads that fill what
lies between them – and feet that stand still under their ears."""
import math

import manifold3d as m3
import numpy as np
import pytest
import machine_hits as TS
from test_machine_hose_ends import loose
from test_machine_round2_tester import cut
from test_machine_telescopes import SITE, TT, TURNING, lay

from fresing_render.core.vehicles import machine_frame as F, modular as M
from fresing_render.core.vehicles.machine_arm import length
from fresing_render.core.vehicles.machine_looks import telehandler_site as T
from fresing_render.core.vehicles.machine_parts import telehandler_17 as T17, telehandler_inside as I


def boom(q):
    """[(name, node, solid)] of the boom, its chains and hoses, at the machine's pose."""
    out = []
    for pc in q.pieces():
        if pc.module.id.startswith(("tele17_outer", "tele17_inner", "tele17_chain", "tele17_fold")):
            out += [(p.name, pc.node, TS.solid(p)) for p in M.placed(M.model_of(pc, "close", False, F.BUDGET), pc).parts]
    return out


@pytest.mark.parametrize("i", SITE)
def test_every_chain_and_hose_keeps_its_length_over_the_whole_travel(i):
    q = lay(i)
    n, rig = int(q.v("arm").sections), q.rig
    mine = [c for c in rig.lines if c.id.startswith(("boom_chain", "boom_fold"))]
    assert len(mine) == 3 * (n - 2) + n - 1
    most = next(m.hi for m in rig.moves if m.id == "extend")
    first = {}
    for e in np.linspace(0, most, 9):
        st = rig.solve({**q.pose, "extend": float(e), "raise": 40.0})
        for c in mine:
            P = c.path(st.at, st.p)
            assert abs(length(P) - first.setdefault(c.id, length(P))) < 1e-4, (c.id, e)
        # what one chain set is for: each box goes as far out of the one before as the first does
        x = [st.at(k, (0, 0, 0), "boom")[0] for k in ("boom_2", "boom_3", "boom_4")[:n - 1]]
        assert np.allclose(np.diff([0, *x]), e / (n - 1), atol=1e-6)


@pytest.mark.parametrize("out", (0.0, .5, 1.0))
@pytest.mark.parametrize("i", ("site_17m", "site_14m"))
def test_chains_and_hoses_have_room_between_the_boxes(i, out):
    q = lay(i)
    most = next(m.hi for m in q.rig.moves if m.id == "extend")
    P = boom(lay(i, to_extend=most * out))
    boxes = [p for p in P if p[0] in ("BOOM", "BOOM COLLAR", "WEAR PAD", "RAM YOKE", "FITTING PLATE", "HEEL SHOE", "MANIFOLD", "BOOM PIN TUBE", "HEEL STOP", "CHAIN STUD BLOCK")]
    moving = [p for p in P if p[0] in ("CHAIN", "HOSE", "CHAIN WHEEL", "CHAIN CLEVIS", "CHAIN BRIDGE", "WHEEL SHAFT", "WHEEL CHEEK", "SUPPLY HOSE", "CHAIN STUD", "CHAIN NUT", "PIPE")]
    bad = []
    for name, node, a in moving:
        assert a.num_tri(), name
        for other, on, b in boxes + [p for p in moving if p[0] in ("CHAIN", "HOSE") and name not in ("CHAIN", "HOSE")]:
            if a is b or (on == node and other != "BOOM PIN TUBE") or {name, other} == {"CHAIN", "CHAIN WHEEL"}:
                continue
            c = a ^ b
            if c.volume() > 1e-7 and not ({name, other} <= {"CHAIN", "CHAIN CLEVIS", "CHAIN STUD", "HOSE", "FITTING PLATE"} and c.volume() < 2e-5):
                bad.append((name, node, other, on, round(c.volume() * 1e6, 2)))
    assert bad == [], "\n" + "\n".join(map(str, bad))


@pytest.mark.parametrize("i", SITE)
def test_a_pad_fills_the_room_between_two_boxes_but_for_two_millimetres(i):
    """As in the real one's manual: 1.8 to 3.3 mm from side to side in all; no pad stands in the wall it is screwed to."""
    q = lay(i)
    S = T17.sections(q.v("arm"), int(q.v("arm").sections))
    for k in range(len(S) - 1):
        ps = T17.pads(T, S, k)
        (w, h, off, *_a), (w2, h2, o2, *_b) = S[k], S[k + 1]
        lo, hi = np.min([p.V.min(0) for p in ps], 0), np.max([p.V.max(0) for p in ps], 0)
        assert hi[1] <= w - I.WALL + 1e-9 and hi[2] <= T.AXIS + off + h - I.WALL + 1e-9 and lo[2] >= T.AXIS + off - h + I.WALL - 1e-9
        top, low, left = ps[0], ps[1], ps[2]
        across, up = 2 * (left.V[:, 1].min() - w2), top.V[:, 2].min() - (T.AXIS + o2 + h2) + (T.AXIS + o2 - h2) - low.V[:, 2].max()
        assert .00178 <= across <= .0033 and .00178 <= up <= .0033, (k, across, up)


@pytest.mark.parametrize("i", TURNING)
def test_a_crossed_leg_does_not_rub_over_the_ground(i):
    """From the touch until the machine stands on its legs every foot stays where it came down."""
    q = lay(i)
    at = {f: next(p for n, p in q.rig.marks if n == f"foot_{f}") for f in ("fl", "fr", "rl", "rr")}
    down = q.rig.solve({**q.pose, "legs": TT.TOUCH})
    slide = []
    for p in range(int(TT.TOUCH), 101):
        st = q.rig.solve({**q.pose, "legs": float(p)})
        for f, m in at.items():
            assert np.linalg.norm(st.at(f"foot_{f}", m) - down.at(f"foot_{f}", m)) < 1e-3, (f, p)
        slide.append(st.value["leg_fl_2"])
    assert min(np.diff(slide)) > 0 and slide[-1] - slide[0] > .01        # it is the leg that grows while the machine rises


def test_the_stabilisers_sole_reaches_under_both_its_ears():
    ps = T17._at_level(type("V", (), {"level": "close"}), lambda _t: [p for p in T17.group("legs", "close").parts if p.name.startswith("LEG FOOT") and p.node == "leg_l"])
    sole = next(p for p in ps if p.name == "LEG FOOT")
    ears = [p for p in ps if p.name == "LEG FOOT EAR"]
    webs = [p for p in ps if p.name == "LEG FOOT WEB"]
    assert len(ears) == 2 and len(webs) == 2
    for p in ears + webs:
        assert sole.V[:, 0].min() + .015 < p.V[:, 0].min() and p.V[:, 0].max() < sole.V[:, 0].max() - .015
    f = np.array(T.FOOT)                                                                         # the pin can be driven out between the webs (the foot is drawn folded up)
    for p in webs:
        assert np.linalg.norm(p.V[:, 1:] - f, axis=1).min() > .045


def test_the_solids_the_room_is_measured_with_are_solids():
    a = m3.Manifold.cube([1, 1, 1])
    assert abs((a ^ a.translate([.5, 0, 0])).volume() - .5) < 1e-6 and math.isclose(a.volume(), 1.0)


@pytest.mark.parametrize("i, out", (("site_17m", 0.0), ("site_12m", .6), ("rotating_16m", .6), ("rotating_30m", 0.0)))
def test_every_hose_ends_on_something(i, out):
    m = {q.id: q for q in F.FRAME.layout(F.starts()[i][1]).rig.moves}
    assert not loose(i, {"to_raise": m["raise"].share(.3), "to_extend": m["extend"].share(out)})


@pytest.mark.parametrize("i", SITE)
def test_the_pads_rub_where_they_stand(i):
    """The lane on a section's flank lies from the pad's place with the boom out to its place with it in, thinner than the play beside the pad."""
    q = lay(i)
    S = T17.sections(T17._V(next(p.v for p in q.pieces() if p.module.id == "tele17_outer")), int(q.v("arm").sections))
    for k in range(1, len(S)):
        w, _h, _o, s0, _s1 = S[k]
        lane = [p for p in T17.lanes(T, S, k) if p.name == "RUB LANE"]
        assert lane and max(np.abs(p.V[:, 1]).max() for p in lane) - w < I.PAD
        x = np.concatenate([p.V[:, 0] for p in lane])
        assert x.min() > s0 and abs(x.max() - S[k - 1][4]) < .02 and np.ptp(x) > .5 * (S[k - 1][4] - s0)


def test_the_steel_box_keeps_its_wall_from_some_way_off():
    """Thinned with the rest, a section's inner skin came out through the outer one: the chains then "stood in the steel"."""
    for pc in lay("site_17m").pieces():
        if pc.module.id in ("tele17_outer", "tele17_inner"):
            vol = [sum(TS.solid(p).volume() for p in M.model_of(pc, level, False, F.BUDGET).parts if p.name == "BOOM") for level in ("close", "near")]
            assert abs(vol[1] / vol[0] - 1) < .03, (pc.node, vol)


@pytest.mark.parametrize("i", TURNING[:2])
def test_a_shoes_sole_is_what_stands_on_the_ground(i):
    feet = [M.placed(M.model_of(pc, "near", False, F.BUDGET), pc) for pc in lay(i, to_legs=100.0).pieces() if pc.module.id == "cross_foot"]
    assert len(feet) == 4
    for f in feet:
        low = {n: min(p.V[:, 2].min() for p in f.parts if p.name == n) for n in ("FOOT SOLE", "FOOT PLATE")}
        assert abs(low["FOOT SOLE"]) < .002 and .010 < low["FOOT PLATE"] - low["FOOT SOLE"] < .020


@pytest.mark.parametrize("i", SITE[:2])
def test_the_stabilisers_stand_on_their_soles(i):
    """Down, the foot was turned the wrong way: its sole lay over the pin, through the leg's plates, and the ears stood in the air."""
    at = {}
    for pc in lay(i, to_legs=100.0).pieces():
        if pc.module.id in ("tele17_leg", "tele17_foot"):
            for p in M.placed(M.model_of(pc, "close", False, F.BUDGET), pc).parts:
                at.setdefault(p.name, []).append((p.V[:, 2].min(), p.V[:, 2].max()))
    sole = at["LEG FOOT"]
    assert len(sole) == 2 and all(abs(a) < .001 and b < .03 for a, b in sole)
    assert min(a for a, _b in at["LEG PLATE"]) > max(b for _a, b in sole) + .002           # the plates' round ends clear of it
    assert min(b for _a, b in at["LEG FOOT EAR"]) > .12                                         # the ears reach up over the pin


@pytest.mark.parametrize("i", ["rotating_16m", "rotating_25m", "rotating_30m"])
def test_the_lifting_cylinder_lies_under_the_boom(i):
    """Boom down: the cylinder with its pipe, ports and holding valve stood up to 54 mm in the boom's floor."""
    up = np.array([math.sin(math.radians(2)), 0, math.cos(math.radians(2))])                    # square to a boom that hangs 2 degrees
    floor, top = [], []
    for pc in lay(i).pieces():
        if pc.node in ("boom", "ram_raise", "ram_raise_2"):
            for p in M.placed(M.model_of(pc, "close", False, F.BUDGET), pc).parts:
                if pc.node != "boom":
                    top.append((float((p.V @ up).max()), p.name))
                elif p.name == "BOOM":
                    floor.append(float((p.V @ up).min()))
    assert max(top)[0] < min(floor) - .004, max(top)


@pytest.mark.parametrize("i, level", [("site_17m", "close"), ("rotating_30m", "near")])
def test_no_closed_piece_is_inside_out(i, level):
    """The lever's rubber boot showed its inside (found by the round's tester on another machine)."""
    bad = {}
    for pc in lay(i).pieces():
        for p in M.placed(M.model_of(pc, level, False, F.BUDGET), pc).parts:
            for v, t in cut(p.V, p.T) if len(p.T) else ():
                k, e = len(v), np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
                if np.array_equal(np.unique(e[:, 0] * k + e[:, 1]), np.unique(e[:, 1] * k + e[:, 0])):
                    B = v[t] - v.mean(0)
                    vol = float(np.einsum("ij,ij->i", np.cross(B[:, 0], B[:, 1]), B[:, 2]).sum() / 6)
                    if vol < -1e-9:
                        bad[p.name] = round(vol * 1e6, 1)
    assert not bad, bad


def test_the_big_pin_s_keeper_turns_with_the_carriage():
    """The plate in the slot of the carriage's pin is bolted on the arm, not in it: pin, plate and bolts turn with the forks, nothing of it stays on the boom's head."""
    import test_machine_round2_tester as X
    X.KIND.setdefault("site", "telehandler")
    lay = X.stood("site_12m", (), (("raise", .46), ("extend", .6), ("tip", .5)))
    on = {pc.node for pc in lay.pieces() for p in X.shape(pc, "close").parts if p.name == "PIN KEEPER"}
    assert on == {"head"}
    keeper, arm = X.bits(lay, "PIN KEEPER", "head", "close"), X.bits(lay, "CARRIAGE ARM", "head", "close")
    assert len(keeper) == 2 and X.deepest(keeper, arm)[0] <= .001 and X.gap(keeper, arm) <= .002


def test_a_narrow_machine_steers_less():
    """Its tyres stand nearer to the frame: the usual width turns its inner wheel 42 degrees, a narrow one less, never nothing."""
    from fresing_render.core.vehicles.machine_parts import telehandler_17 as T17
    usual, narrow = T17.turns_by(2.75, 1.015), T17.turns_by(2.75, .82)
    assert all(15 < narrow[k] < usual[k] - 3 for k in ("all", "front")) and T17.turns_by(2.75, .87)["all"] >= 28
