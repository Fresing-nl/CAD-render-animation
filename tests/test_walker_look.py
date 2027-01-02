"""How the walking excavator of 14 t looks (task 0908b): sizes as the real ones', the joints of 0908a, nothing touches or hangs loose, large surfaces even."""

SECS = 211      # until a run has recorded it (task 1022)
import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import machine_hits as H                                                 # noqa: E402
from fresing_render.core import vehicles as V                           # noqa: E402
from fresing_render.core.vehicles import kit, machine_frame as F      # noqa: E402

LEGS = ("fl", "fr", "rl", "rr")


def new(**pose):
    d = V.design("machine_walker")
    return {**V.new(d.kind, design=d.id), **{"to_" + k: float(v) for k, v in pose.items()}}


@pytest.fixture(scope="module")
def close():
    return F.make(new(), "close")


def box(m, *names):
    P = np.concatenate([p.V for p in m.parts if p.name.startswith(names)])
    return P.min(0), P.max(0)


def test_its_outline_is_a_real_one_s(close):
    """Metres. The table "Walking excavators" of tasks/0908/REF-excavators.md: the ones of 12 to 14 t."""
    ring = F.FRAME.layout(new()).plan.ring[0]
    cw, tyre, cab = box(close, "COUNTERWEIGHT"), box(close, "TYRE"), box(close, "CAB")
    got = {"tail": ring - cw[0][0], "wheels wide": tyre[1][1] - tyre[0][1], "tyre high": tyre[1][2] - tyre[0][2], "cab": cab[1][2], "upper part wide": cw[1][1] - cw[0][1]}
    real = {"tail": (1.40, 1.50), "wheels wide": (2.25, 2.63), "tyre high": (1.33, 1.35), "cab": (2.55, 2.80), "upper part wide": (2.25, 2.45)}
    assert {k: round(float(got[k]), 3) for k, (a, b) in real.items() if not a <= got[k] <= b} == {}
    assert next(m.hi for m in F.FRAME.layout(new()).rig.moves if m.id == "out") >= 1.15


def test_its_joints_are_those_of_0908a():
    rig = F.FRAME.layout(new()).rig
    got = {m.id: (round(m.lo, 3), round(m.hi, 3)) for m in rig.moves}
    want = {"slew": (-180, 180), "raise": (-45, 55), "stick": (-157, -34), "curl": (-117, 45), "out": (0, 1.15), "foot_fl": (-.36, .85), "foot_fr": (-.36, .85)}
    for k in LEGS:
        want.update({"lift_" + k: (-28, 61), "side_" + k: (-10, 50), "turn_" + k: (-85, 85)})
    assert got == want
    for r in rig.rams:                                                 # every cylinder is long enough, and its tubes fit into it
        assert rig.rods(r, *rig.sizes()[r.id]), r.id


def test_nothing_touches_and_nothing_hangs_in_the_air_as_it_stands():
    lay = F.FRAME.layout(new())
    assert lay.clashes == [] and H.hits(lay) == [] and H.loose(lay) == []


def ends():
    for k in LEGS[::2]:                                                # (the right ones are their mirror image)
        yield from ({"lift_" + k: a, "side_" + k: b} for a in (-28, 61) for b in (-10, 50))
    yield from ({"slew": 90, "raise": -45, "stick": -34, "curl": 0}, {"turn_fl": 45, "side_fl": 50}, {"turn_rl": -45, "side_rl": 50}, {"foot_fl": -.36, "foot_fr": .85}, {"slew": 90}, {"slew": 180})
    yield from ({"raise": r, "stick": s, "curl": c, "out": o} for r, s, c, o in ((55, -34, 45, 1.15), (55, -34, -117, 0), (30, -120, 45, 0), (30, -120, -117, 1.15), (0, -34, 45, 1.15), (-20, -34, -117, 0), (55, -130, -117, 0)))


@pytest.mark.parametrize("pose", list(ends()), ids=lambda p: " ".join(f"{k}{v}" for k, v in p.items()))
def test_nothing_touches_at_the_ends_of_every_move(pose):
    """Folded further than about -135 the plain arm's stick cylinder (0908a's numbers) runs into the boom's own pin: see the report of 0908b."""
    lay = F.FRAME.layout(new(**pose))
    if lay.clashes:                                                    # the app says so itself and does not go there
        assert all(H.sentence(c.text) for c in lay.clashes)
        return
    assert H.hits(lay) == []


@pytest.mark.parametrize("width", (2.2, 2.8))
def test_on_narrow_or_wide_legs_the_upper_part_stays_the_same(width):
    """(The boom once moved sideways with the legs, into the cab or the tool box.)"""
    d = V.design("machine_walker")
    lay, plain = F.FRAME.layout({**V.new(d.kind, design=d.id), "width": width, "to_raise": 50.0}), F.FRAME.layout(new())
    assert abs(lay.plan.arm[1] - plain.plan.arm[1]) < .01
    assert lay.clashes == [] and H.hits(lay) == []


def test_every_piece_keeps_to_its_triangles():
    """Over its share a piece is thinned by itself, and that spoils how light runs over it."""
    lay, over, total = F.FRAME.layout(new()), {}, {}
    for i, level in enumerate(("close", "near", "light")):
        made = {}
        for pc in lay.pieces():
            key = (pc.module.id, pc.v.key())
            if key not in made:
                made[key] = kit.triangles(pc.module.make(pc.v.at(level, False)).parts)
                if made[key] > F.BUDGET[pc.kind][i] * (1.25 if level == "light" else 1.05 if pc.kind == "ram" else 1.0):
                    over[level, pc.module.id] = made[key]
            total[level] = total.get(level, 0) + made[key]
    assert over == {}
    assert total["close"] <= 350_000 and total["near"] <= 60_000 and total["light"] <= 6_000, total


def test_the_body_s_round_parts_only_curve_outwards(close):
    """Smooth as ``tools/smooth_check.py`` measures it: no place on counterweight, hood and cab."""
    import importlib.util
    import os
    s = importlib.util.spec_from_file_location("smooth_check", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools", "smooth_check.py"))
    S = importlib.util.module_from_spec(s)
    import sys
    sys.modules["smooth_check"] = S
    s.loader.exec_module(S)
    parts = [p for p in close.parts if p.name in ("COUNTERWEIGHT", "HOOD", "ENGINE DOOR", "CAB ROOF", "CAB FRAME", "CAB SIDE", "CAB DOOR")]
    faults, _out = S.check(parts)
    assert [f.text() for f in faults] == []


def test_every_corner_has_a_way_out(close):
    """A corner whose shine points nowhere shows as a dark spot."""
    lost = {}
    for m in (close, F.make(new(), "near")):
        for p in m.parts:
            n = np.linalg.norm(p.N[np.unique(p.T)], axis=1)
            if not (n > .9).all():
                lost[p.name] = int((~(n > .9)).sum())
    assert lost == {}


def test_no_large_face_folds_over_itself(close):
    """A corner of a smaller radius than the rim beside it makes the end face fold: black patches (found on the tank's flank)."""
    bad = set()
    for p in close.parts:
        if p.name not in ("TANK", "TOOL BOX", "HOOD", "COUNTERWEIGHT", "FRAME", "STICK", "LEG", "CAB SIDE", "CAB DOOR", "CAB FRAME", "ENGINE DOOR"):
            continue
        A = p.V[p.T]
        n = np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0])
        s = np.linalg.norm(n, axis=1)
        A, n = A[s > 2e-5], n[s > 2e-5] / s[s > 2e-5, None]
        at = (n * A[:, 0]).sum(1)
        for i in np.nonzero(s[s > 2e-5] > 2e-4)[0]:
            back = np.nonzero((np.abs(n + n[i]).max(1) < 1e-3) & (np.abs(at + at[i]) < 1e-4))[0]
            c = A[i].mean(0)
            for t in A[back]:                                          # is the middle of one inside another that looks the other way?
                e1, e2, w = t[1] - t[0], t[2] - t[0], c - t[0]
                u = np.linalg.solve([[e1 @ e1, e1 @ e2], [e1 @ e2, e2 @ e2]], [w @ e1, w @ e2])
                if u.min() > .02 and u.sum() < .98:
                    bad.add((p.name, *c.round(2)))
    assert bad == set()


def test_what_a_real_one_has_is_there(close):
    names = {p.name for p in close.parts}
    want = {"TYRE", "RIM", "SLEW RING", "SWIVEL", "LEG HEAD", "FOOT CLAW", "FOOT SLEEVE", "KINGPIN", "HOSE", "PIPE", "PIPE CLAMP", "GRILLE", "HOOD", "COUNTERWEIGHT", "CAB ROOF", "WIPER", "MIRROR",
            "EXTINGUISHER", "SLIDE TRACK", "WEAR PAD", "STICK COLLAR", "COUPLING", "GREASE NIPPLE", "SEAT CUSHION", "TOOTH"}
    assert {w for w in want if not any(n.startswith(w) for n in names)} == set()
    d = V.design("machine_walker")
    assert d.id == "machine_walker" and not getattr(d, "offered", True)
