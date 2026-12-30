"""Task 0891d, round 2: what drives the site telehandlers' boom – chains that keep their length, wheels and hoses with room between the boxes, pads that fill what
lies between them – and feet that stand still under their ears."""
import math

import manifold3d as m3
import numpy as np
import pytest
import machine_hits as TS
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
