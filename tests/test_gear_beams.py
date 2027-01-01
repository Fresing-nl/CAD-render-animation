"""Task 0825c: spreader beams, frames, beam clamps, hoists and the hook block are made as real ones are – closed shapes with
their holes where the sums have them, a section that carries the load, and nothing that says a rating nobody gave."""

SECS = 78      # until a run has recorded it (task 1022)
import math

import numpy as np
import pytest

from fresing_render.core import gear_beams as GB
from fresing_render.core import gear_hardware as HW
from fresing_render.core import lifting_gear as LG
from fresing_render.core import lifting_hoist as LH
from fresing_render.core import lifting_shapes as SH
from test_gear_hardware import closed, volume

BEAMS = {d["class"]: d for d in LG.builtin_data() if "bottom" in d["rigging"]}
ODD = {"2 eyes": ([[-0.8, 0.0], [0.8, 0.0]], 10.0), "along y": ([[0, -1, 0], [0, 1, 0]], 5.0, [[0, 0, 0.3]]),
       "askew": ([[-1, -1, 0], [1, 1, 0]], 5.0, [[0, 0, 0.3]]), "one eye": ([[0, 0]], 3.0),
       "frame": ([[-1, -0.6], [1, -0.6], [1, 0.6], [-1, 0.6]], 10.0),
       "three": ([[-1, -0.6, 0], [1, -0.6, 0], [0, 0.6, 0]], 6.0, [[0, 0, 0.4]]),
       "small": ([[-0.25, 0.0], [0.25, 0.0]], 0.25), "large": ([[-6, 0, 0], [6, 0, 0]], 200.0, [[-2, 0, 1.4], [2, 0, 1.4]])}


def args(d):
    r = d["rigging"]
    return r["bottom"], d["wll"], r["top"]


def beams():
    return [pytest.param(*args(d), id=k) for k, d in BEAMS.items()] + [
        pytest.param(*(a + (None,))[:3], id=k) for k, a in ODD.items()]


@pytest.mark.parametrize("bottom,wll,top", beams())
def test_a_spreader_is_closed_light_far_away_and_as_big_from_there(bottom, wll, top):
    near, far = GB.spreader(bottom, wll, top), GB.spreader(bottom, wll, top, lv=2)
    for m in (near, far):
        assert closed(m) and volume(m) > 0 and np.isfinite(m.verts).all()
        assert np.allclose(np.linalg.norm(m.attrs["corner"], axis=1), 1.0, atol=1e-6)
    assert far.triangles < 0.3 * near.triangles
    assert np.abs(near.verts.min(0) - far.verts.min(0)).max() < 0.02 and np.abs(near.verts.max(0) - far.verts.max(0)).max() < 0.02


@pytest.mark.parametrize("bottom,wll,top", [p for p in beams() if p.values[2] and len(p.values[0][0]) > 2])
def test_every_hole_is_free_where_the_sums_have_it(bottom, wll, top):
    """A pin of the hole's size less a hair, square to the padeye, touches nothing; round it stands steel."""
    m = GB.spreader(bottom, wll, top)
    q = GB.layout(bottom, wll, top)
    hole = 0.682 * q.scale
    P = m.verts[m.tris].reshape(-1, 3, 3)
    mids = np.vstack([m.verts, P.mean(1)])
    for x, y, z in [*bottom, *top]:
        d = mids - (x, y, z)
        near = np.abs(d[:, 1]) < 0.6 * q.scale                       # (within the plate: the pin runs along y)
        r = np.hypot(d[near][:, 0], d[near][:, 2])
        assert r.min() > 0.96 * hole and r.min() < 1.06 * hole


@pytest.mark.parametrize("cls", ["SB-10", "SB-25", "SB-50"])
def test_a_beam_carries_its_load(cls):
    """Worked out here again: two top padeyes at 15 % of the span, half the load at each end."""
    d = BEAMS[cls]
    b, wll, top = args(d)
    s = GB.layout(b, wll, top).main
    arm = abs(b[1][0]) - abs(top[1][0])
    stress = wll * 1000 * 9.81 / 2 * arm / s.modulus
    assert 0.35 * 355e6 / 3 < stress <= 355e6 / 3 * 1.001            # three times safe on yield, and no block of steel
    h = s.h
    # its modulus from the outline itself: area and second moment of the drawn section
    m = GB.h_beam(s, 1.0)
    assert volume(m) == pytest.approx(s.area, rel=0.03) and h == pytest.approx(np.ptp(m.verts[:, 2]), abs=1e-6)
    assert volume(GB.spreader(b, wll, top)) * 7850 == pytest.approx(1000 * d["mass"], rel=0.12)    # as heavy as the list says


def test_an_unknown_rating_is_not_written_on_it():
    b, wll, top = args(BEAMS["SB-10"])
    inked = GB.spreader(b, wll, top)
    plain = GB.spreader(b, wll, top, rated=False)
    assert (inked.look == HW.PLATE).any() and not (plain.look == HW.PLATE).any()
    assert np.array_equal(inked.verts.min(0), plain.verts.min(0))


def test_a_gear_picture_that_stands_for_every_size_says_no_rating():
    from fresing_render.core import lifting_pictures as LP
    for kind, node in (("hoist", {"ref": "builtin:CH-5"}), ("hoist", {"ref": "builtin:LH-3"}), ("crane_hook", {}),
                       ("spreader", {"bottom": [[-1, 0, 0], [1, 0, 0]]})):
        assert not any(m.look is not None and (m.look == HW.PLATE).any() for m, _c in LP.parts_of(kind, node))


def test_a_spreader_brings_its_light_form_along():
    m = SH.spreader([[-1, 0, 0], [1, 0, 0]], 5.0, [[0, 0, 0.3]])
    up = SH._at(0, 0, 2.0)
    assert m.far.triangles < m.triangles / 4 and np.allclose(m.moved(up).far.verts, m.far.verts + [0, 0, 2.0])


# ---------------------------------------------------------------------------------------------------------------------
# hoists

@pytest.mark.parametrize("lv", [1, 2])
@pytest.mark.parametrize("cls", list(LH.HOISTS))
def test_a_hoist_is_closed_and_hangs_in_its_room(cls, lv):
    kind, wll, falls, head = LH.HOISTS[cls][:4]
    m = GB.hoist(head, wll, kind, lv)
    assert closed(m) and volume(m) > 0
    assert GB.falls_of(wll, kind) == falls
    out = m.points["out"][2]
    assert -head < out < 0                                           # the load chain leaves above the bottom hook's place
    seat = m.verts[(np.hypot(m.verts[:, 0], m.verts[:, 1]) < 0.3 * GB.hook_size(wll)) & (m.verts[:, 2] > -0.5 * GB.hook_size(wll))]
    assert np.abs(seat[:, 2]).min() < 0.03 * GB.hook_size(wll)       # the top hook's seat at 0
    if kind == "lever_hoist":
        end = m.points["lever"]
        assert m.verts[:, 2].min() == pytest.approx(end[2], abs=0.02)
        assert 0.20 < out - end[2] < 0.45                            # a hand's lever: 0.29 m at 0.75 t, 0.38 m from 1.5 t
    else:
        h, g = m.points["hand"], m.points["grip"]
        assert h[1] < 0 and 0.03 < g[0] < 0.2
    assert m.triangles < (13000 if lv == 1 else 1100)


@pytest.mark.parametrize("w", [0.25, 0.5, 5.0, 50.0])
def test_a_typed_hoist_of_any_size_is_whole(w):
    for kind in ("chain_hoist", "lever_hoist"):
        m = GB.hoist(0.3 * max(w, 0.3) ** 0.33, w, kind)
        assert closed(m) and np.isfinite(m.verts).all()


# ---------------------------------------------------------------------------------------------------------------------
# beam clamps

@pytest.mark.parametrize("lv", [1, 2])
@pytest.mark.parametrize("cls,wll,f0,f1,kg", LG.BEAM_CLAMPS)
def test_a_beam_clamp_grips_the_smallest_and_the_largest_flange(cls, wll, f0, f1, kg, lv):
    for b in (f0 / 1000, f1 / 1000):
        t = 0.008 + 0.05 * b
        m = GB.beam_clamp(b, t, wll, lv)
        assert closed(m) and volume(m) > 0
        V = np.vstack([m.verts, m.verts[m.tris].mean(1)])
        inside = (np.abs(V[:, 1]) < b / 2 - 1e-4) & (V[:, 2] > 1e-4) & (V[:, 2] < t - 1e-4)
        assert not inside.any()                                      # nothing stands in the flange
        over = V[(V[:, 2] >= t - 1e-4) & (np.abs(V[:, 1]) < b / 2)]
        assert over[:, 1].min() < -0.3 * b and over[:, 1].max() > 0.3 * b     # both jaws reach over it
        if lv == 1:
            assert 0.35 * kg < volume(m) * 7850 < 1.3 * kg


def test_a_hoists_hook_hangs_free_in_its_clamp():
    pytest.importorskip("bpy")                                       # (brings mathutils)
    import mesh_depth as MD
    for _cls, w, f0, f1, _kg in LG.BEAM_CLAMPS:
        for b in (f0 / 1000, f1 / 1000):
            c = GB.beam_clamp(b, 0.015, w)
            hook = HW.hook(GB.hook_size(w), True, "eye_latch").moved(SH.rot((1, 0, 0), math.pi))
            hook = hook.moved(SH._at(0, 0, c.points["eye"][2] + GB.SEAT * GB.hook_size(w)) @ SH.rot((0, 0, 1), math.pi / 2))
            assert MD.depth(hook, c) <= 1.0 and MD.depth(c, hook) <= 1.0


def test_a_clamp_without_a_rating_says_none():
    assert not (SH.beam_clamp(0.15, 0.016).look == HW.PLATE).any()
    assert (SH.beam_clamp(0.15, 0.016, 2.0).look == HW.PLATE).any()


# ---------------------------------------------------------------------------------------------------------------------
# the hook block

@pytest.mark.parametrize("w,n", [(1.0, 1), (5.0, 1), (20.0, 2), (100.0, 4), (400.0, 6)])
def test_a_hook_block_is_whole_at_any_size(w, n):
    near, far = GB.crane_hook_block(w, n), GB.crane_hook_block(w, n, 2)
    assert closed(near) and closed(far) and volume(near) > 0 and far.triangles < 1300
    assert near.points["top"][2] == pytest.approx(near.verts[:, 2].max(), abs=0.02 * near.points["top"][2])
    assert np.allclose(near.points["seat"], 0)
    r = 0.028 * w ** 0.4                                             # nothing but the axles comes out at the sides
    side = np.abs(near.verts[:, 1]).max()
    assert side < (max(0.46 * n + 0.08, 1.08) / 2 + 0.11 + 0.60) * r


# ---------------------------------------------------------------------------------------------------------------------
# what the independent tester broke: uneven frames, holes far apart, big loads (task 0825c)

def random_spreaders(n=160):
    r = np.random.default_rng(825)
    for _ in range(n):
        wll = float(r.choice([1.0, 5.0, 10.0, 20.0, 50.0, 100.0]))
        lx, ly = float(r.uniform(0.8, 6.0)), float(r.uniform(0.3, 2.5))
        k = int(r.integers(2, 5))
        off = float(r.choice([0.0, 0.01, 0.08, 0.2])) * ly
        row = [[x, q * ly / 2] for q in (-1, 1) for x in np.linspace(-lx / 2, lx / 2, k)]
        row = [[x + float(r.normal(0, off / 3)), y + float(r.uniform(-off, off))] for x, y in row]
        top = [None, [[0.0, 0.0]], [[-0.3 * lx, 0.0], [0.3 * lx, 0.0]],
               [[a * 0.3 * lx, b * 0.3 * ly] for a in (-1, 1) for b in (-1, 1)]][int(r.integers(0, 4))]
        if top and r.random() < 0.6:
            h = float(r.uniform(0.2, 1.0)) * (wll / 10) ** 0.4
            row, top = [[*p, -h / 2] for p in row], [[*p, h / 2] for p in top]
        yield row, wll, top


def foot_off(q) -> float:
    """m: how far the worst padeye's foot reaches past the flange it stands on (0: all stand on their beam)."""
    worst = 0.0
    for x, y, face, _eye, _way, half in q.eyes:
        best = 9.0
        for b in q.beams:
            if abs(abs(face - b.z) - b.section.h / 2) > 1e-6:
                continue
            M = np.linalg.inv(b.M())
            P = np.array([M @ [x + a * half, y + c * 0.65 * q.scale, 0, 1] for a in (-1, 1) for c in (-1, 1)])
            best = min(best, max(0.0, np.abs(P[:, 0]).max() - b.length / 2, np.abs(P[:, 1]).max() - b.section.b / 2))
        worst = max(worst, best)
    return worst


def test_any_frame_stands_on_its_beams_and_its_beams_fit():
    import itertools
    frames = 0
    for i, (row, wll, top) in enumerate(random_spreaders()):
        q = GB.layout(row, wll, top)
        assert foot_off(q) < 1e-4, (i, row, wll, top)
        side = q.beams[0]
        cross = [b for b in q.beams if b.kind == "cross"]
        frames += bool(cross)
        for c in cross:
            assert c.section.h <= side.section.h + 1e-9, (i, row, wll, top)
            assert all(abs(x) < c.length / 2 for x in c.stops)
        for a, b in itertools.combinations(cross, 2):
            apart = abs((np.array(a.at) - b.at) @ np.array(side.way))
            assert apart > (a.section.b + b.section.b) / 2, (i, row, wll, top)
        for b in q.beams:                                            # the letters keep clear of the stripes
            for at in GB._striped(b):
                assert at is None or at[1] - at[0] < 0.31 * b.length
        if i % 8 == 0:
            m = GB.spreader(row, wll, top)
            assert closed(m) and m.triangles < 25000
    assert frames > 80


def test_a_beam_is_as_strong_as_it_must_be_and_not_ten_times_as_heavy():
    for wll in (0.5, 5.0, 100.0, 500.0):
        for span in (1.0, 6.0, 12.0, 20.0):
            q = GB.layout([[-span / 2, 0], [span / 2, 0]], wll, [[0, 0]])
            s, W = q.main, wll * 9810
            assert W * span / 4 / s.modulus + 0.29 * W / s.area <= GB.ALLOWED * 1.001
            assert s.mass_per_m * span < 700 + 0.6 * wll * 1000 * (span / 12 + 0.2)


def test_a_beam_with_many_padeyes_stays_light():
    for m in (GB.spreader([[x, y] for x in (-4, -1.3, 1.3, 4) for y in (-0.5, 0.5)], 10.0, [[x, y] for x in (-2, 2) for y in (-0.5, 0.5)]),
              GB.spreader([[x, 0.4 * x] for x in np.linspace(-9, 9, 8)], 0.1)):
        assert closed(m) and m.triangles < 25000


def test_close_holes_stay_where_they_are():
    b, t = [[-1, 0, -0.045], [1, 0, -0.045]], [[-0.5, 0, 0.045], [0.5, 0, 0.045]]
    q = GB.layout(b, 10.0, t)
    assert sorted({round(e[2] + e[4] * e[3], 6) for e in q.eyes}) == [-0.045, 0.045]


def loose(m, tol=0.0004):
    """The shells of a shape that touch nothing of its biggest group: [(lowest point, highest point)]."""
    from mathutils.bvhtree import BVHTree
    T, V = np.asarray(m.tris), np.asarray(m.verts)
    _u, one = np.unique(np.round(V, 7), axis=0, return_inverse=True)
    lab = np.arange(len(_u))
    E = one.ravel()[T]
    while True:                                                      # (the shells: points joined by triangles)
        low = lab[E].min(1)
        new = lab.copy()
        for k in range(3):
            np.minimum.at(new, E[:, k], low)
        if (new == lab).all():
            break
        lab = new
    of = lab[E[:, 0]]
    shells = [T[of == q] for q in np.unique(of)]
    trees = [BVHTree.FromPolygons(V.tolist(), t.tolist(), epsilon=tol) for t in shells]
    box = [(V[t].reshape(-1, 3).min(0) - tol, V[t].reshape(-1, 3).max(0) + tol) for t in shells]
    group = list(range(len(shells)))
    for i in range(len(shells)):
        for j in range(i):
            if group[i] != group[j] and (box[i][0] <= box[j][1]).all() and (box[j][0] <= box[i][1]).all() and trees[i].overlap(trees[j]):
                a, b = group[i], group[j]
                group = [b if g == a else g for g in group]
    most = max(set(group), key=group.count)
    return [box[i] for i in range(len(shells)) if group[i] != most]


@pytest.mark.parametrize("kind,wll", [("chain_hoist", 1.0), ("chain_hoist", 10.0), ("chain_hoist", 20.0), ("lever_hoist", 0.75), ("lever_hoist", 6.0)])
def test_a_hoist_holds_together(kind, wll):
    """Only the top hook swings free on its pin; hood, wheels, chain box, bolts and bag are fixed to the body."""
    r, D = GB.hook_size(wll), 0.145 * (wll / GB.falls_of(wll, kind)) ** 0.30
    for lo, _hi in loose(GB.hoist(0.5, wll, kind)):
        if kind == "chain_hoist" and lo[0] > 0.46 * D:               # (a link lying in the chain bag)
            continue
        assert lo[2] > -3.75 * r and abs(lo[0]) < 2.2 * r, (kind, wll, lo / r)
