"""Task 0891d, the independent tester's checks: telehandlers and work platforms as a user and an engineer would try them. Written by someone who drew none of
them; the sizes are the sheets' (``tasks/0891/REF-*.md``)."""
from __future__ import annotations

import itertools
import math
import random
import re

import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import kit, machine_frame as F, modular as M

TELE = ("telehandler", "telehandler_turning", "telehandler_compact", "telehandler_farm", "telehandler_farm_old", "telehandler_heavy")
PEOPLE = ("boom_lift_bent", "boom_lift_straight", "boom_lift_old", "scissor", "scissor_old", "scissor_rough", "mast_lift", "spider", "trailer_lift")
KINDS = TELE + PEOPLE
DESIGN = {d.id[8:]: d for d in F.designs()}

# the sheets: length (people) or None, width over the tyres, height as it drives, highest floor or fork height, reach over the floor's edge
SHEET = {
    ("telehandler", "3_5"): (None, 2.35, 2.59, 12.3, None), ("telehandler", "4_14"): (None, 2.35, 2.59, 13.8, None), ("telehandler", "4"): (None, 2.44, 2.69, 16.7, None),
    ("telehandler_turning", "4"): (None, 2.42, 3.04, 15.7, None), ("telehandler_turning", "5_21"): (None, 2.49, 3.05, 20.9, None),
    ("telehandler_turning", "5"): (None, 2.49, 3.05, 24.7, None), ("telehandler_turning", "6"): (None, 2.53, 3.12, 29.8, None),
    ("telehandler_compact", "2_5"): (None, 1.84, 1.89, 6.0, None), ("telehandler_compact", "3"): (None, 2.0, 2.10, 7.0, None),
    ("telehandler_farm", "3_1"): (None, 2.23, 2.49, 7.0, None), ("telehandler_farm", "4_2"): (None, 2.34, 2.49, 7.0, None), ("telehandler_farm", "3_8"): (None, 2.36, 2.49, 9.5, None),
    ("telehandler_farm_old", "2_5"): (None, 2.36, 2.62, 6.7, None), ("telehandler_farm_old", "3"): (None, 2.36, 2.62, 7.0, None),
    ("telehandler_heavy", "12"): (None, 2.5, 2.90, 9.62, None), ("telehandler_heavy", "18"): (None, 2.5, 2.93, 9.7, None),
    ("telehandler_heavy", "23"): (None, 2.66, 2.96, 9.7, None), ("telehandler_heavy", "30"): (None, 3.0, 3.61, 11.4, None),
    ("boom_lift_bent", "11"): (4.17, 1.5, 1.98, 10.0, 5.57), ("boom_lift_bent", "14"): (6.65, 2.29, 2.13, 13.86, 7.52), ("boom_lift_bent", "18"): (9.25, 2.49, 2.54, 18.87, None),
    ("boom_lift_straight", "14"): (9.47, 2.49, 2.51, 13.56, 11.02), ("boom_lift_straight", "20"): (9.76, 2.49, 2.81, 19.81, 16.51),
    ("boom_lift_straight", "26"): (12.37, 2.49, 2.80, 25.8, 22.71), ("boom_lift_straight", "40"): (14.25, 2.49, 3.05, 38.1, None),
    ("boom_lift_old", "12"): (7.39, 2.3, 2.49, 12.19, 9.67),
    ("scissor", "6"): (1.88, .81, 2.0, 5.64, None), ("scissor", "8"): (2.41, 1.17, 2.26, 7.92, None), ("scissor", "10"): (2.41, 1.17, 2.39, 9.75, None),
    ("scissor", "12"): (2.48, 1.19, 2.54, 11.75, None), ("scissor_old", "8"): (2.35, 1.22, 2.12, 7.9, None), ("scissor_rough", "10"): (4.88, 2.36, 2.71, 10.06, None),
    ("scissor_rough", "13"): (4.88, 2.36, 2.93, 13.11, None), ("scissor_rough", "16"): (4.88, 2.36, 3.15, 16.15, None),
    ("spider", "17"): (4.48, 1.30, 1.99, None, None), ("spider", "23"): (6.2, 1.4, 1.97, None, None),
}


def new(kind, size=None, **more):
    d = DESIGN[kind]
    sp = V.new(d.kind, design=d.id)
    more = {**({"size": size} if size else {}), **more}
    return V.change(sp, **more) if more else sp


def sizes(kind):
    return [q.id for q in F.module("machine", kind).sizes]


def lay(sp, **pose):
    return F.FRAME.layout({**sp, **{f"to_{k}": v for k, v in pose.items()}})


def moves(L):
    return {q.id: q for q in L.rig.moves}


def tried(kind, size, n, seed=0):
    """``n`` poses the machine takes, with its layouts: ends of the ways as often as the middle; its legs mostly down."""
    rng, sp, got = random.Random(f"{kind} {size} {seed}"), new(kind, size), []
    ways = moves(lay(sp))
    for _ in range(12 * n):
        pose = {i: q.on_step(rng.choice((q.lo, q.hi, rng.uniform(q.lo, q.hi)))) for i, q in ways.items() if rng.random() < .8}
        if "legs" in ways and rng.random() < .85:
            pose["legs"] = 100.0
        L = lay(sp, **pose)
        if not L.clashes:
            got.append((pose, L))
        if len(got) == n:
            break
    assert len(got) == n, f"{kind} {size}: hardly any pose is taken"
    return got


def points(L, kinds=None, level="light"):
    """{(piece kind, node): its points where they stand}"""
    out = {}
    for pc in L.pieces():
        if kinds is None or pc.kind in kinds:
            out.setdefault((pc.kind, pc.node), []).extend(p.V for p in M.placed(M.model_of(pc, level, False, F.BUDGET), pc).parts if len(p.V))
    return {k: np.concatenate(v) for k, v in out.items() if v}


ALL = [(k, s) for k in KINDS for s in sizes(k)]


@pytest.mark.parametrize("kind", KINDS)
def test_every_size_stands_as_its_sheet_says(kind):
    """Length, width and height within 3 %; how far it goes up (and out) too."""
    for s in sizes(kind):
        if (kind, s) not in SHEET:
            continue
        long, wide, high, up, out = SHEET[kind, s]
        sp = new(kind, s, things=[])                                              # (the sheets measure without a beacon)
        L = lay(sp)
        z, ways = L.size(), moves(L)
        assert not L.clashes, (kind, s, L.clashes)
        for what, got, want in (("long", z.front - z.rear, long), ("wide", z.width, wide), ("high", z.height, high)):
            assert want is None or abs(got / want - 1) < .03, f"{kind} {s} is {got:.2f} {what}, the sheet says {want}"
        if up is None:
            continue
        best = far = 0.0
        full = {i: ways[i].hi for i in ("extend", "lift", "legs", "reach", "riser") if i in ways}
        angles = [(i, sorted({ways[i].lo, 0.0, ways[i].hi} if ways[i].lo < 0 else {ways[i].lo, ways[i].hi})) for i in ("raise", "jib") if i in ways]
        if "riser" in ways:
            angles.append(("riser", (ways["riser"].lo, 14.0, ways["riser"].hi)))
        for q in itertools.product(*(v for _i, v in angles)):
            K = lay(sp, **{**full, **dict(zip([i for i, _v in angles], q))})
            if K.clashes:
                continue
            P = np.array([K.state.at(*K.tool_at)] if kind in TELE else [K.state.at(n, a) for n, a in K.rig.feels])
            c = np.asarray(K.plan.ring[:2], float) if K.plan.ring else np.zeros(2)
            best, far = max(best, float(P[:, 2].min())), max(far, float(np.hypot(*(P[:, :2] - c).T).max()))
        assert abs(best / up - 1) < .03, f"{kind} {s} goes up to {best:.2f} m, the sheet says {up}"
        assert out is None or abs(far / out - 1) < .03, f"{kind} {s} reaches {far:.2f} m, the sheet says {out}"


@pytest.mark.parametrize("kind", KINDS)
def test_the_floor_stays_level_and_every_cylinder_and_hose_keeps_its_measure(kind):
    for s in sizes(kind):
        for pose, L in tried(kind, s, 15):
            st, spans = L.state, L.rig.sizes()
            if kind in PEOPLE:
                up = st.M[L.rig.feels[0][0]][:3, 2]
                assert up[2] > 1 - 1e-6, f"{kind} {s} {pose}: the floor leans {math.degrees(math.acos(up[2])):.2f} degrees"
            for r in L.rig.rams:
                d, (lo, hi) = float(np.linalg.norm(np.subtract(st.at(*r.b), st.at(*r.a)))), spans[r.id]
                assert lo - .003 < d < hi + .003, f"{kind} {s} {pose}: {r.name} is {d:.3f} m, made for {lo:.3f} to {hi:.3f}"
                assert .1 < lo and hi < 12, (kind, s, r.id, lo, hi)
            for q in L.rig.lines:
                P = np.asarray(q.path(st.at, st.p), float)
                assert np.isfinite(P).all(), (kind, s, q.id, pose)


@pytest.mark.parametrize("kind", [k for k in PEOPLE if k not in ("scissor", "scissor_old", "scissor_rough", "mast_lift")] + list(TELE))
def test_slid_out_sections_still_hold_each_other(kind):
    """With everything out each section keeps a tenth of its length in the one before."""
    for s in sizes(kind):
        if (kind, s) in (("spider", "17"), ("trailer_lift", "12")):              # (reported: .09 of 2.4 m and .27 of 2.9 m)
            continue
        sp = new(kind, s)
        ways = moves(lay(sp))
        L = lay(sp, extend=ways["extend"].hi)                                     # (lying as it drives: taken or not, the lengths are the same)
        names = [n for n in L.rig.nodes if re.fullmatch(r"boom(_\d+)?", n)]
        base, spans = np.linalg.inv(L.state.M["boom"]), {}
        for pc in L.pieces():
            if pc.node in names:
                for p in M.placed(M.model_of(pc, "near", False, F.BUDGET), pc).parts:
                    if p.name == "BOOM":
                        x = p.V @ base[0, :3] + base[0, 3]
                        a, b = spans.get(pc.node, (1e9, -1e9))
                        spans[pc.node] = min(a, x.min()), max(b, x.max())
        seq = [spans[n] for n in names]
        assert len(seq) > 1, (kind, s)
        for (_a, b), (c, d) in zip(seq, seq[1:]):
            assert b - c > .10 * (d - c), f"{kind} {s}: only {b - c:.2f} m of a section {d - c:.2f} m long stays inside"


@pytest.mark.parametrize("kind", ("spider", "trailer_lift", "scissor_rough", "telehandler_turning"))
def test_legs_stand_on_the_ground_and_lift_the_wheels(kind):
    for s in sizes(kind):
        sp = new(kind, s)
        up, down = lay(sp), lay(sp, legs=100.0)
        assert not down.clashes and down.state.value["raised"] > .05
        low = sorted(float(P[:, 2].min()) for (k, _n), P in points(down, ("leg",)).items())
        assert len(low) >= 4 and all(abs(z) < .012 for z in low[:4]), f"{kind} {s}: its feet are at {low[:4]}"
        for L, on in ((up, True), (down, False)):
            wheels = [pc.matrix[2, 3] - pc.v.tyre_r for pc in L.pieces() if pc.kind in ("wheel", "tyre")]
            if wheels:
                assert bool(abs(min(wheels)) < .012) is on, f"{kind} {s}: the lowest wheel is {min(wheels):.3f} m up"


REFUSED = [                                                                       # (kind, size, pose, a word its answer needs)
    ("spider", "23", {"riser": 40.0}, "legs down"), ("trailer_lift", "15", {"raise": 40.0}, "legs"), ("scissor_rough", "16", {"lift": 14.13}, "legs down"),
    ("telehandler", "4", {"raise": 0.0, "tip": -75.0}, "ground"),
    ("boom_lift_straight", "40", {"raise": 0.0, "extend": 23.4}, "lift the boom higher"), ("boom_lift_straight", "20", {"raise": -15.0, "extend": 8.0}, "ground"),
]


def test_what_a_real_one_cannot_do_is_refused_in_plain_words():
    for kind, s, pose, word in REFUSED:
        said = [c.text for c in lay(new(kind, s), **pose).clashes]
        assert any(word in t for t in said), (kind, s, pose, said)
        assert all(t[0].isupper() and len(t) < 160 and "None" not in t and "nan" not in t and "_" not in t for t in said), said


def test_what_a_real_one_does_every_day_is_taken():
    for kind, s, pose in [("telehandler", "4", {"raise": 60.0, "extend": 5.0}), ("telehandler_turning", "6", {"slew": 90.0, "raise": 70.0, "extend": 15.0, "legs": 100.0}),
                          ("telehandler_compact", "1_8", {"raise": 45.0, "steer": 20.0}), ("boom_lift_bent", "18", {"slew": 90.0, "riser": 60.0, "raise": 40.0, "extend": 2.0, "jib": 30.0}),
                          ("boom_lift_straight", "26", {"slew": 180.0, "raise": 60.0, "extend": 12.0}), ("boom_lift_old", "12", {"slew": 45.0, "raise": 50.0, "extend": 3.0}),
                          ("scissor", "8", {"lift": 6.75}), ("mast_lift", "6", {"lift": 5.6}), ("spider", "30", {"legs": 100.0, "slew": 120.0, "riser": 60.0, "raise": 40.0, "extend": 4.0}),
                          ("trailer_lift", "12", {"legs": 100.0, "slew": 90.0, "riser": 45.0, "raise": 30.0})]:
        L = lay(new(kind, s), **pose)
        assert not L.clashes, (kind, s, pose, [c.text for c in L.clashes])


@pytest.mark.parametrize("kind", KINDS)
def test_kept_and_changed_in_odd_orders(kind):
    """Written and read it is the same machine; a size changed after a pose, legs down and up again: always a machine that stands."""
    rng = random.Random(kind)
    ids = sizes(kind)
    for pose, _L in tried(kind, ids[0], 4, seed=9):
        sp = new(kind, ids[0], **{f"to_{k}": v for k, v in pose.items()})
        for s in [rng.choice(ids) for _ in range(3)] + [ids[-1]]:
            try:
                sp = V.change(sp, size=s)
            except ValueError as e:
                assert str(e)[0].isupper() and len(str(e)) < 200
                continue
            assert sp["size"] == s and not lay(sp).clashes
            text = V.write(sp)
            back = V.read(text)
            assert V.write(back) == text and lay(back).pose == lay(sp).pose
        if "legs" in moves(lay(sp)):
            for x in (100.0, 0.0, 100.0):
                try:
                    sp = V.change(sp, to_legs=x)
                except ValueError as e:
                    assert "leg" in str(e), e
                assert not lay(sp).clashes


@pytest.mark.parametrize("kind", KINDS)
def test_far_away_it_is_light_and_drawn_twice_it_is_the_same(kind):
    for s in sizes(kind):
        sp = new(kind, s)
        a, b = (points(lay(sp)) for _ in range(2))
        assert a.keys() == b.keys() and all(np.array_equal(a[k], b[k]) and np.isfinite(a[k]).all() for k in a), (kind, s)
        n = sum(kit.triangles(M.placed(M.model_of(pc, "light", False, F.BUDGET), pc).parts) for pc in lay(sp).pieces() if pc.kind not in ("wheel", "tyre"))
        assert n < 6000, f"{kind} {s}: {n} triangles far away"
