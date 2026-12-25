"""Task 0825c: spreader beams, frames, beam clamps, hoists and the hook block are made as real ones are – closed shapes with
their holes where the sums have them, a section that carries the load, and nothing that says a rating nobody gave."""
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
    assert far.triangles < 0.25 * near.triangles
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
