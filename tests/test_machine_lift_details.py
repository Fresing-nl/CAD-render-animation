"""Task 0891d, round 2 (boom lifts, spiders, trailer lifts): a foot stays where it stands, wear pads lie in the bore and never in steel, every line begins and ends at a fitting and keeps its
length, tracks and a cylinder over all slides, what stands in the basket is held and moves free, a trailer's arm lies in its saddle. Tried on what is drawn, as real solids."""
import functools
import os
import random
import sys

import bpy                                                       # noqa: F401  (mathutils)
import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(__file__))
import machine_hits as H                                         # noqa: E402

from fresing_render.core import vehicles as V                    # noqa: E402
from fresing_render.core.vehicles import machine_frame as F, modular as M                                  # noqa: E402
from fresing_render.core.vehicles.machine_parts import fold_lift as G, lift_services as S, lift_slides as D, lift_turntable as T   # noqa: E402

KINDS = {"bent": "boom_lift_bent", "straight": "boom_lift_straight", "boom": "boom_lift_old", "spider": "spider", "trailer": "trailer_lift"}
FOLDS = ("spider_17m", "spider_23m", "spider_30m", "trailer_12m", "trailer_15m")
BOOMS = ("bent_11m", "bent_14m", "bent_18m", "straight_20m", "straight_40m", "boom_old_12m")
POSES = (dict(), dict(legs=1.0, riser=.5, reach=.5, raise_=.5, extend=.5, jib=.5), dict(legs=1.0, riser=1.0, reach=1.0, raise_=.9, extend=1.0, jib=.9, turn=.8))


@functools.lru_cache(4)
def lay(i, k=0):
    """A ready machine; ``k`` = as it drives, half way, all the way out."""
    sp = F.starts(KINDS[i.split("_")[0]])[i][1]
    mv = {q.id: q for q in F.FRAME.layout(sp).rig.moves}
    return F.FRAME.layout(V.change(sp, **{"to_" + n.rstrip("_"): mv[n.rstrip("_")].on_step(mv[n.rstrip("_")].lo + x * (mv[n.rstrip("_")].hi - mv[n.rstrip("_")].lo)) for n, x in POSES[k].items() if n.rstrip("_") in mv}))


def parts(q, level, *names, node=None, kinds=None):
    """[(name, node, solid), …] of the parts so named (their beginning), where they stand."""
    out = []
    for pc in q.pieces():
        if (node is None or pc.node == node) and (kinds is None or pc.kind in kinds) and pc.kind not in ("wheel", "tyre"):
            out += [(p.name, pc.node, H.solid(p)) for p in M.placed(M.model_of(pc, level, False, F.BUDGET), pc).parts if p.name.startswith(names)]
    return [x for x in out if x[2].num_tri()]


def gap(a, b) -> float:
    """The least distance between two lists of parts, 1 m if there is none near."""
    return min((x.min_gap(y, 1.0) for _n, _k, x in a for _m, _l, y in b), default=1.0)


def shared(a, b) -> float:
    """Cubic millimetres two lists of parts have in common."""
    return sum((x ^ y).volume() for _n, _k, x in a for _m, _l, y in b) * 1e9


# --------------------------------------------------------------------------------------------- feet
@pytest.mark.parametrize("i", FOLDS)
def test_a_foot_stays_where_it_stands(i):
    """From the moment it touches the ground until the machine is up: the same place on the ground, every percent."""
    q = lay(i)
    marks = [(n, p) for n, p in q.rig.marks if n.startswith("foot_")]
    assert len({n for n, _p in marks}) == 4
    where = []
    for p in range(int(G.TOUCH), 101):
        s = q.rig.solve({**q.pose, "legs": float(p)})
        where.append([np.asarray(s.at(n, x)) for n, x in marks])
    where = np.array(where)
    assert np.abs(where - where[-1]).max() < .001 and np.abs(where[..., 2]).max() < .001, np.abs(where - where[-1]).max()


@pytest.mark.parametrize("i", ("spider_17m", "trailer_12m", "trailer_15m"))
def test_a_leg_of_one_piece_slides_in_its_shoe(i):
    """The plate under its pin stays between the shoe's stops, at both ends of its way."""
    q = lay(i)
    g = T.LOOKS[q.plan.look].legs
    assert G.shoe_way(g) > .010
    for p in (0.0, G.TOUCH, 85.0, 100.0):
        assert abs(G.shoe_at(g, p)) <= G.shoe_way(g) / 2 + 1e-6
    assert G.shoe_at(g, G.TOUCH) != pytest.approx(G.shoe_at(g, 100.0), abs=.005)


# --------------------------------------------------------------------------------------------- wear pads
@pytest.mark.parametrize("name", T.LOOKS)
def test_pads_fill_the_gap_in_the_bore(name):
    """Every slide of every size: pad and shims between the bore and the slide, a millimetre free, never in either."""
    s = T.LOOKS[name]
    slides = [(T.of_section(s, k), T.of_section(s, k + 1), None) for k in range(s.n - 1)]
    a, g = s.arms, getattr(s, "legs", None)
    if g:
        d = min(a["h"], a["w"]) * .16
        slides += [((a["h"], a["w"]), (a["h"] - d, a["w"] - d), max(.006, a["h"] * .035))] if a["out"] else []
        slides += [(G.beam_size(g, k), G.beam_size(g, k + 1), .006) for k in range(g["parts"] - 1)]
    for (H0, W0), (h, w), t in slides:
        t = t or D.wall(H0)
        for size, wide, inner, axis in ((H0, W0, h, 0), (W0, H0, w, 1)):
            free = size / 2 - t - inner / 2
            assert free >= .003, (name, size, inner, free)                     # room for a pad worth the name
        got = D.pads(H0, W0, t, (h, w))
        assert {p[0] for p in got} >= {(0, 1), (0, -1)} and any(p[0][0] for p in got)
        for (gy, _gz), _at, _wide, free, thick in got:
            real = (W0 - w) / 2 - t if gy else (H0 - h) / 2 - t
            assert free == pytest.approx(real, abs=1e-4) and .0005 <= free - thick <= .0015, (name, free, thick)


@pytest.mark.parametrize("i", ("straight_20m", "bent_11m", "straight_40m", "spider_30m"))
def test_no_pad_in_steel_as_it_is_drawn(i):
    q = lay(i, 2)
    n = T.LOOKS[q.plan.look].n
    for k in range(n - 1):
        a, b = ("boom" if j == 0 else f"boom_{j + 1}" for j in (k, k + 1))
        pads = parts(q, "close", "WEAR PAD", "PAD SHIM", node=a)
        outer, inner = (parts(q, "close", "BOOM", node=x) for x in (a, b))
        outer, inner = ([p for p in x if p[0] == "BOOM"] for x in (outer, inner))
        assert len(pads) >= 6 and shared(pads, inner) < 20 and shared(outer, inner) < 20
        assert gap(pads, inner) < .0025


# --------------------------------------------------------------------------------------------- hoses, tracks, the cylinder
@pytest.mark.parametrize("i", (*BOOMS, *FOLDS))
def test_every_line_begins_and_ends_at_a_fitting(i):
    """Of each bundle: the fittings it is screwed to stand at both its ends, on the node it hangs on; it keeps its length over all poses; its bow does not lie in the machine (``hits``)."""
    long = {}
    for k in range(3):
        q = lay(i, k)
        st = q.state
        unions = {}
        for n, node, s in parts(q, "near", "UNION", "PIN PORT", "LOOM CLAMP"):
            b = np.array(s.bounding_box())
            unions.setdefault(node, []).append((b[:3], b[3:]))
        for ln in q.rig.lines:
            P = np.asarray(ln.path(st.at, st.p), float)
            P = np.array([st.at(ln.on, p) for p in P])
            long.setdefault(ln.id, []).append(float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum()))
            if ln.shape != "lift_bundle":
                continue
            for end in (P[0], P[-1]):
                near = min(float(np.linalg.norm(np.maximum(0, np.maximum(a - end, end - b)))) for v in unions.values() for a, b in v)
                assert near < .035, (i, ln.id, k, end, near)
    assert sum(n.endswith("hose") for n in long) >= 3 and "cable_track" in long
    for n, x in long.items():
        assert max(x) - min(x) < .012 * max(x) + .004, (n, x)


@pytest.mark.parametrize("name", T.LOOKS)
def test_tracks_over_every_slide(name):
    """From the first section to the last without a slide left out; each half as long as its way and lying on its bed."""
    s = T.LOOKS[name]
    L = S.layout(s)
    ends = [(t["on"], t["to"]) for t in L["tracks"]]
    assert ends[0][0] == 0 and ends[-1][1] == s.n - 1 and all(a[1] == b[0] for a, b in zip(ends, ends[1:]))
    for t in L["tracks"]:
        assert t["way"] == pytest.approx(s.out / (s.n - 1) * (t["to"] - t["on"]), abs=1e-3)
        assert t["fixed"] - t["a"] == pytest.approx(t["way"] / 2, abs=1e-3)                          # it rolls half as far as the tube goes
        assert t["z"] - .016 == pytest.approx(t["bed"], abs=.001)                                  # its links on the strip
        assert t["tray"][0] < t["a"] and t["tray"][1] > t["fixed"]                              # the strip is under all of it, in and out
        assert t["fixed"] < T.ends(s)[t["on"]][1]


@pytest.mark.parametrize("i", (*BOOMS, *FOLDS))
def test_a_cylinder_drives_the_first_slide(i):
    q = lay(i, 2)
    s = T.LOOKS[q.plan.look]
    c = {r.id: r for r in q.rig.rams}["extend"]
    assert {c.a[0], c.b[0]} == {"boom", "boom_2"}
    out = []
    for x in (0.0, s.out):
        st = q.rig.solve({**q.pose, "extend": x})
        out.append(float(np.linalg.norm(np.subtract(st.at(*c.a), st.at(*c.b)))))
    assert out[1] - out[0] == pytest.approx(s.out / (s.n - 1), abs=.01)
    h, w = T.of_section(s, s.n - 1)
    assert 2 * c.r < min(h, w) - .02                                         # it lies inside even the last section


# --------------------------------------------------------------------------------------------- the basket
@pytest.mark.parametrize("i", ("straight_20m", "bent_11m", "spider_17m"))
def test_what_is_in_the_basket_is_held(i):
    """At its finest: every part of it touches the rest; the way in moves free of the posts; eyes and switch on steel."""
    q = lay(i)
    P = parts(q, "close", "", node="platform")
    n, of = len(P), list(range(len(P)))
    B = np.array([np.array(p[2].bounding_box()) for p in P])

    def root(k):
        while of[k] != k:
            k = of[k]
        return k
    for a in range(n):
        for b in np.nonzero((np.maximum(B[a + 1:, :3], B[a, :3]) - np.minimum(B[a + 1:, 3:], B[a, 3:])).max(1) < .003)[0] + a + 1:
            if root(a) != root(b) and P[a][2].min_gap(P[b][2], .01) < .0025:
                of[root(b)] = root(a)
    main = root(max(range(n), key=lambda k: P[k][2].volume()))
    assert [P[k][0] for k in range(n) if root(k) != main] == []
    get = lambda *names: [p for p in P if p[0].startswith(names)]                                         # noqa: E731
    assert len(get("HARNESS EYE")) == 2 and get("FOOT SWITCH") and get("SWITCH TREAD")
    swing = [p for p in get("BASKET GATE", "GATE BUSH", "GATE TOE BOARD")]
    assert gap(swing, get("RAILING", "BASKET FRAME")) > .003
    assert gap(get("HARNESS EYE"), get("GRATING", "TOE BOARD", "RAILING")) > .003 and gap(get("ANCHOR SADDLE"), get("BASKET FRAME")) < .001
    assert gap(get("SWITCH GASKET"), get("GRATING")) < .001


# --------------------------------------------------------------------------------------------- legs and the road
@pytest.mark.parametrize("i", FOLDS)
def test_a_leg_presses_its_switch_when_it_is_down(i):
    down, up = lay(i, 2), lay(i, 0)
    for q, most, least in ((down, .002, 0.0), (up, 9.0, .010)):
        for f in ("fl", "rr"):
            d = gap(parts(q, "close", "SWITCH PLUNGER", node=f"swing_{f}"), [p for p in parts(q, "close", "LEG", node=f"leg_{f}") if p[0] == "LEG"])
            assert least <= d <= most, (i, f, d)


@pytest.mark.parametrize("i", ("trailer_12m", "trailer_15m"))
def test_the_folded_arm_lies_in_its_saddle(i):
    q = lay(i)
    arm = [p for p in parts(q, "close", "RISER", node="riser")]
    liner, pin = parts(q, "close", "SADDLE LINER"), parts(q, "close", "SADDLE PIN", node="saddle_pin")
    assert len(liner) == 2 and gap(liner, arm) < .003 and shared(parts(q, "close", "SADDLE LINER", "SADDLE POST"), arm) < 300
    lug = min((p[2].bounding_box() for p in arm if p[0] == "RISER EAR"), key=lambda b: b[4] - b[1])
    y = [np.array(p[2].bounding_box())[[1, 4]] for p in pin]
    assert min(a for a, _b in y) < lug[1] and max(b for _a, b in y) > lug[4]                             # through the lug on the road
    q = lay(i, 1)
    y = [np.array(p[2].bounding_box())[[1, 4]] for p in parts(q, "close", "SADDLE PIN", node="saddle_pin")]
    assert min(a for a, _b in y) > .008                                      # out of it on its legs


def test_a_trailer_lifts_its_arm_out_of_the_saddle_before_it_turns():
    sp = F.starts("trailer_lift")["trailer_12m"][1]
    said = ""
    try:
        said = " ".join(c.text for c in F.FRAME.layout(V.change(sp, to_legs=100.0, to_riser=-6.0, to_raise=8.0, to_slew=174.0)).clashes)
    except ValueError as e:
        said = str(e)
    assert "saddle" in said
    assert not F.FRAME.layout(V.change(sp, to_legs=100.0, to_riser=20.0, to_raise=20.0, to_slew=174.0)).clashes


def test_a_basket_turns_only_when_the_legs_are_down():
    """On the road it lies between the raised rear legs: turned there it went through one."""
    sp = F.starts("trailer_lift")["trailer_15m"][1]
    said = ""
    try:
        said = " ".join(c.text for c in F.FRAME.layout(V.change(sp, to_legs=0.0, to_turn=60.0)).clashes)
    except ValueError as e:
        said = str(e)
    assert "legs down first" in said


@pytest.mark.parametrize("seed", range(3))
def test_whole_at_any_pose_close_up(seed):
    """Random ones of all kinds: nothing in each other in the finest drawing either."""
    rng = random.Random(9100 + seed)
    sp = H.anyone(rng, [d for d in F.designs() if d.id in tuple("machine_" + k for k in KINDS.values())], sizes=0.0)
    q = F.FRAME.layout(sp)
    assert q.clashes or H.hits(q, "close", nodes=True) == [], sp
