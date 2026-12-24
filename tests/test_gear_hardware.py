"""Task 0825a: the forged, turned and welded hardware of the lifting gear (``core/gear_hardware``) – no Blender."""
import math

import numpy as np
import pytest

from fresing_render.core import gear_hardware as HW
from fresing_render.core import lifting_gear as GR
from fresing_render.core import lifting_shapes as SH


def shackle(wll, style="bow", pin="safety", lv=1):
    n = GR.shackle_numbers(wll, style) if style != "bow" else GR.shackle_numbers(wll)
    return HW.shackle(*(n[k] / 1000.0 for k in ("pin", "inside_width", "inside_length", "bow")), style, pin, lv)


KINDS = {"bow": lambda k, lv: shackle((2.0, 150.0)[k], lv=lv), "screw": lambda k, lv: shackle((2.0, 55.0)[k], "d", "screw", lv),
         "self-locking": lambda k, lv: HW.hook((0.022, 0.12)[k], lv=lv),
         "eye hook": lambda k, lv: HW.hook((0.022, 0.12)[k], True, "eye_latch", lv),
         "master": lambda k, lv: HW.master_link((0.01, 0.08)[k], (0.1, 0.8)[k], (0.056, 0.45)[k], lv),
         "swivel": lambda k, lv: HW.swivel((1.0, 50.0)[k], lv), "eye bolt": lambda k, lv: HW.eye_bolt((0.006, 0.064)[k], lv),
         "lift point": lambda k, lv: HW.swivel_point((0.008, 0.064)[k], lv),
         "padeye": lambda k, lv: HW.padeye((1.0, 100.0)[k], bool(k), lv),
         "lug": lambda k, lv: HW.lug((0.014, 0.12)[k], (0.022, 0.19)[k], lv)}


def closed(m):
    t, n = m.tris, len(m.verts)
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    key = e[:, 0] * n + e[:, 1]
    return len(np.unique(key)) == len(key) and bool(np.isin(e[:, 1] * n + e[:, 0], key).all())


def volume(m):
    a, b, c = (m.verts[m.tris[:, k]] for k in range(3))
    return float(np.einsum("ij,ij->", a, np.cross(b, c))) / 6.0


@pytest.mark.parametrize("name", KINDS)
@pytest.mark.parametrize("size", (0, 1))
def test_every_piece_is_closed_has_normals_and_is_light_far_away(name, size):
    near, far = KINDS[name](size, 1), KINDS[name](size, 2)
    for m in (near, far):
        assert closed(m) and volume(m) > 0 and np.isfinite(m.verts).all()
        N = m.attrs["corner"]
        assert N.shape == (3 * len(m.tris), 3) and np.allclose(np.linalg.norm(N, axis=1), 1.0, atol=1e-6)
        assert len(m.look) == len(m.tris)
    assert far.triangles <= 520 and far.triangles < 0.4 * near.triangles <= 1500
    for f in (np.min, np.max):                                      # the same outline
        assert np.abs(f(near.verts, 0) - f(far.verts, 0)).max() < 0.12 * np.ptp(near.verts, 0).max()


@pytest.mark.parametrize("m", sorted(HW.DIN580))
def test_eye_bolt_has_the_sizes_of_din_580(m):
    collar, outside, inside, _foot, height, _bar, length = HW.DIN580[m]
    b = HW.eye_bolt(m / 1000.0)
    lo, hi = b.verts.min(0) * 1000, b.verts.max(0) * 1000
    assert hi[2] == pytest.approx(height, abs=0.02 * height) and lo[2] == pytest.approx(-length, abs=0.1)
    assert hi[1] - lo[1] == pytest.approx(outside, rel=0.02)
    assert hi[0] - lo[0] == pytest.approx(collar, rel=0.02)
    eye = b.points["eye"] * 1000
    q = np.hypot(b.verts[:, 1] * 1000, b.verts[:, 2] * 1000 - eye[2])
    assert q.min() == pytest.approx(inside / 2, rel=0.06)           # nothing stands in the ring's hole


def test_flat_faces_are_flat_and_round_ones_round():
    m = HW.plate(np.array([(1, 1), (-1, 1), (-1, -1), (1, -1)]) * 0.1, 0.02, 0.0, 0.002)
    HW.crisp(m)
    F = np.cross(m.verts[m.tris[:, 1]] - m.verts[m.tris[:, 0]], m.verts[m.tris[:, 2]] - m.verts[m.tris[:, 0]])
    F /= np.linalg.norm(F, axis=1)[:, None]
    flat = np.abs(F[:, 1]) > 0.999
    assert np.allclose(m.attrs["corner"].reshape(-1, 3, 3)[flat], F[flat][:, None], atol=1e-6)
    ring = HW.master_link(0.02, 0.2, 0.112)
    p = ring.verts[ring.tris].reshape(-1, 3)
    out = p - np.stack([np.clip(p[:, 0], -1, 1) * 0, 0 * p[:, 1], 0 * p[:, 2]], 1)
    straight = np.abs(p[:, 2]) < 0.03                               # on a straight side the normal leaves the bar's middle
    side = np.sign(out[straight, 0]) * 0.066
    want = np.stack([p[straight, 0] - side, p[straight, 1]], 1)
    want /= np.linalg.norm(want, axis=1)[:, None]
    assert (np.einsum("ij,ij->i", want, ring.attrs["corner"][straight][:, :2]) > 0.93).all()


def test_the_lug_fits_its_shackle_and_the_shackle_turns_free():
    for wll in (2.0, 4.75, 17.0, 55.0, 150.0):
        n = GR.shackle_numbers(wll)
        pin, jaw = n["pin"] / 1000, n["inside_width"] / 1000
        g = HW.lug(pin, jaw)
        t = np.ptp(g.verts[np.abs(g.verts[:, 2] - HW.lug_height(pin)) < 0.3 * pin][:, 1])
        assert 0.75 * jaw <= t < 0.85 * jaw                         # 75 % of the jaw or more (SIZES.md)
        q = np.hypot(g.verts[:, 0], g.verts[:, 2] - HW.lug_height(pin)).min()
        assert pin / 2 + 0.0009 < q < pin / 2 + 0.0031
        s = shackle(wll)
        for ang in np.radians((-80, -40, 0, 40, 80)):               # turned about its pin it stays over the face
            z = s.verts[:, 2] * math.cos(ang) - s.verts[:, 1] * math.sin(ang)
            assert z.min() + HW.lug_height(pin) > 0.0


def test_the_hook_belongs_to_its_chain():
    for chain, reach in ((8, 95), (10, 125), (13, 157), (16, 189)):  # tasks/0825/SIZES.md
        m = HW.hook(HW.hook_for(chain / 1000))
        assert (m.points["top"] - m.points["seat"])[2] * 1000 == pytest.approx(reach, rel=0.055)


def test_a_piece_handed_out_can_be_changed():
    a = HW.eye_bolt(0.02)
    a.verts += 1.0
    a.points["eye"] += 1.0
    b = HW.eye_bolt(0.02)
    assert b.verts.max() < 0.2 and b.points["eye"][2] < 0.2


def test_the_kit():
    way = np.array([(0, 0, 0), (0.2, 0, 0), (0.2, 0.1, 0)], float)
    for lv in (1, 2):
        for m in (HW.bead(way, 0.01, False, lv), HW.bolt(0.02, 0.05, lv), HW.load_plate(["WLL 10 t", "SB-10"], 0.2, lv),
                  HW.tag("4.75 t", 0.06, lv)):
            assert closed(m) and volume(m) > 0
    assert closed(HW.stripes(0.5, 0.1)) and set(HW.stripes(0.5, 0.1).look) == {HW.INK}
    s = HW.stripes(0.5, 0.1).verts
    assert np.abs(s[:, 0]).max() <= 0.2501 and np.abs(s[:, 2]).max() <= 0.0501
    b = HW.bolt(0.02, 0.05)
    assert np.ptp(b.verts[:, 0]) == pytest.approx(0.04, abs=0.002)   # its washer; the head 30 mm across flats
    assert HW.letters("", 0.01, 0.001) is None
    for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789abcdefghijklmnopqrstuvwxyz.,:/-+%()°":
        assert HW.letters(ch, 0.01, 0.001) is not None, ch
    looks = {k for k, _m in HW.by_look(HW.load_plate("WLL 5 t", 0.1))}
    assert {HW.PLATE, HW.INK, HW.FITTING} <= looks


def test_looks_and_normals_follow_a_moved_and_joined_piece():
    a = HW.hook(0.03)
    b = SH.join(a.moved(SH.rot((0, 1, 0), 0.7, (1, 2, 3))), SH.box((0, 0, 0), (0.1, 0.1, 0.1)))
    assert len(b.look) == len(b.tris) and b.attrs["corner"].shape == (3 * len(b.tris), 3)
    R = SH.rot((0, 1, 0), 0.7, (0, 0, 0))[:3, :3]
    k = len(a.tris) * 3
    assert np.allclose(b.attrs["corner"][:k], a.attrs["corner"] @ R.T, atol=1e-6)


def _weld(m):
    on = m.look == HW.WELD
    return m.verts[np.unique(m.tris[on])], m.attrs["weld"][np.repeat(on, 3)], np.repeat(on, 3)


@pytest.mark.parametrize("wll", [0.5, 4.75, 55.0])
def test_a_lugs_weld_runs_out_into_the_plate_and_the_box(wll):
    """The owner on the first pictures: the welds did not look good (steps cut in a round bar beside the plate)."""
    n = GR.shackle_numbers(wll, "bow")
    pin, jaw = n["pin"] / 1000, n["inside_width"] / 1000
    m = HW.lug(pin, jaw)
    V, uv, on = _weld(m)
    leg, t = 0.25 * pin, 0.78 * jaw
    side = V[np.abs(V[:, 0]) < pin]                                  # beside the plate's face
    assert side[:, 2].max() == pytest.approx(leg, rel=0.12)          # as high on the plate …
    assert np.abs(side[:, 1]).max() - t / 2 == pytest.approx(leg, rel=0.12)     # … as wide on the box
    high = side[side[:, 2] > 0.8 * leg]
    low = side[np.abs(side[:, 1]) > t / 2 + 0.8 * leg]
    assert np.abs(high[:, 1]).min() < t / 2 and low[:, 2].min() < 0  # both toes in the steel: no edge stands free
    assert uv[:, 1].min() == 0 and uv[:, 1].max() == 1
    k = uv[:, 0].max() / HW.RIPPLE                                   # a whole number of ripples: no seam
    assert k > 20 and abs(k - round(k)) < 0.4


def test_a_weld_keeps_its_ripples_when_moved_joined_and_taken_apart():
    a = HW.padeye(5.0)
    b = SH.join(SH.box((0, 0, 0), (0.1, 0.1, 0.1)), a.moved(SH.rot((0, 1, 0), 0.7, (1, 2, 3))))
    for m in (a, b):
        assert m.attrs["weld"].shape == (3 * len(m.tris), 2)
        weld = dict(HW.by_look(m))[HW.WELD]
        assert weld.attrs["weld"].shape == (3 * len(weld.tris), 2) and np.ptp(weld.attrs["weld"][:, 0]) > 0.05
    assert (b.attrs["weld"][:36] == 0).all()
