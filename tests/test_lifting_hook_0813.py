"""Task 0813 without the app: the hook measured from its mesh (single, double, the workshop crane's), what hangs in it
(eye, link, two links in a link, both horns, a shackle in the hole), the next bigger link and its words, nothing in
anything else, near and far."""

import itertools
import math

import numpy as np
import pytest

pytest.importorskip("bpy")                # (its BVH tree)

import mesh_depth as MD  # noqa: E402

from fresing_render.core import lifting_hook as LH  # noqa: E402
from fresing_render.core import lifting_shapes as SH  # noqa: E402
from fresing_render.core import workshop_crane as WC  # noqa: E402

SIZES = {"chain": dict(d=0.010, wll=3150.0), "wire": dict(d=0.018, wll=3000.0),
         "round": dict(d=0.05, strand=0.05, thick=0.012, wll=3000.0), "web": dict(d=0.09, strand=0.09, thick=0.006, wll=3000.0)}


def ring_hook(a1=0.08, width=0.07):
    """A plain bow of round bar, 270° of it, open to one side: a single hook with its seat at the origin."""
    A = np.radians(np.linspace(100.0, 370.0, 60))
    r = a1 / 2 + width / 2
    P = np.stack([r * np.cos(A), np.zeros_like(A), r * np.sin(A) + a1 / 2], axis=1)
    return SH.tube(P, width / 2, n=32)


def workshop_hook(a1=0.05):
    m = WC._hook(a1)[0]
    return m.v - [0.0, 0.0, -1.8 * a1], m.t            # the seat's lowest place at the origin


def test_a_round_bow_is_measured():
    m = ring_hook()
    h = LH.measure(m.verts, m.tris)
    assert h.measured and h.kind == "single"
    assert h.seat.R == pytest.approx(0.04, rel=0.05)
    assert h.seat.width == pytest.approx(0.07, abs=0.002) and h.seat.depth == pytest.approx(0.07, abs=0.002)


def test_no_steel_under_the_point_gives_a_plain_bar():
    m = ring_hook().moved(LH._mat([1, 0, 0], [0, 1, 0], [0, 0, 1], [5.0, 0, 0]))
    h = LH.measure(m.verts, m.tris)
    assert not h.measured and LH.arrange(h, 2, "chain", 0.010).how == "link"


@pytest.mark.parametrize("n,material,how", [(1, "web", "eye"), (2, "web", "eye"), (2, "round", "eye"), (1, "wire", "eye"),
                                            (1, "chain", "link"), (2, "chain", "link"), (2, "wire", "link"),
                                            (3, "chain", "quad"), (4, "wire", "quad"), (4, "round", "quad")])
def test_what_hangs_in_what(n, material, how):
    m = ring_hook()
    h = LH.measure(m.verts, m.tris)
    s = SIZES[material]
    p = LH.arrange(h, n, material, s["d"], s.get("strand", 0.0), s["wll"])
    assert p.how == how
    assert (p.drop == 0.0) == (how == "eye")
    if how == "quad":
        assert p.mid and p.drop > p.link[1]


def test_a_link_too_small_for_the_steel_is_the_next_size_and_says_so():
    big = ring_hook(0.20, 0.16)
    h = LH.measure(big.verts, big.tris)
    p = LH.arrange(h, 2, "chain", 0.008)
    assert p.needs_longer and p.link[2] > 0.16 and "needs a longer link" in p.words and "shackle" in p.words
    small = ring_hook(0.05, 0.03)
    q = LH.arrange(LH.measure(small.verts, small.tris), 2, "chain", 0.010)
    assert not q.needs_longer and q.words == "" and q.link == q.own


def drawn(mesh, n, material, near=1):
    h = LH.measure(*mesh)
    s = SIZES[material]
    p = LH.arrange(h, n, material, s["d"], s.get("strand", 0.0), s["wll"], thick=s.get("thick", 0.0))
    r = {1: [(0, 0)], 2: [(-.8, 0), (.8, 0)], 3: [(-.8, -.6), (.8, -.6), (0, .7)],
         4: [(-.8, -.6), (.8, -.6), (.8, .6), (-.8, .6)]}[n]
    pins = [np.array([x, y, -2.5]) for x, y in r]
    kind = {"web": "web_sling", "round": "round_sling"}.get(material, material)
    links, legs, shs = LH.hang_on(h, p, pins, dict(s, kind=kind, stripes=2), [(0.022, 0.035, 0.085, 0.019)] * n)
    out = [("hook", SH.Mesh(*mesh))]
    out += [("link", SH.join(*[m for lv, _s, m in links if lv == near]))] if links else []
    out += [(f"leg {i}", SH.join(*[m for lv, _s, m in lg if lv == near])) for i, lg in enumerate(legs)]
    return out + [(f"shackle {i}", s.mesh(near)) for i, s in enumerate(shs)]


@pytest.mark.parametrize("n,material", [(1, "chain"), (2, "chain"), (4, "chain"), (1, "web"), (2, "web"), (2, "round"),
                                        (3, "wire")])
def test_the_workshop_cranes_hook_takes_it_too(n, material):
    """No plan hangs slings on the workshop's overhead crane today; its hook's shape fits the same functions."""
    trees = {}
    for (na, a), (nb, b) in itertools.permutations(drawn(workshop_hook(0.08), n, material), 2):
        assert MD.depth(a, b, trees) <= 1.0, (na, nb)


@pytest.mark.parametrize("n,material", [(2, "chain"), (4, "chain"), (2, "round"), (4, "wire")])
def test_far_away_it_is_light_and_as_big(n, material):
    m = ring_hook()
    near, far = drawn((m.verts, m.tris), n, material), drawn((m.verts, m.tris), n, material, LH.FAR)
    for (what, a), (_w, b) in zip(near[1:], far[1:]):
        assert len(b.tris) <= 520 and len(b.tris) < 0.4 * len(a.tris), what
        assert np.abs(a.verts.min(0) - b.verts.min(0)).max() < 0.03, what
        assert np.abs(a.verts.max(0) - b.verts.max(0)).max() < 0.03, what


def test_slings_too_thick_for_the_hook_are_said():
    m = ring_hook()
    hk = LH.measure(m.verts, m.tris)
    assert not hk.off and not LH.arrange(hk, 2, "chain", 0.1 * hk.seat.R).words.startswith("These slings")
    assert LH.arrange(hk, 2, "chain", 0.8 * hk.seat.R).words == LH.THICK
    for d in ((0, 0, -0.03), (0, 0, 0.05), (0.03, 0, 0), (0, 0.03, 0)):
        assert LH.arrange(LH.measure(m.verts + np.array(d), m.tris), 2, "chain", 0.013).words == LH.OFF, d


def test_legs_on_both_horns_as_even_as_they_can():
    P = [np.array([x, y, -2.0]) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    assert sorted(LH.share(P, np.array([1.0, 0, 0]))) == [0, 0, 1, 1]
    assert sorted(LH.share(P[:3], np.array([1.0, 0, 0]))).count(0) in (1, 2)


def test_two_slings_in_one_shackle_lie_beside_each_other():
    p = LH.Plan("hole", 2, "round", 0.05, 0.05, 0.012)
    sh = LH.shackle_at([0, 0, 0], [0, 0, -1], (0.05, 0.10, 0.2, 0.045), [1, 0, 0])
    a, b = LH.in_shackle(p, sh, [[-1.0, 0, -3.0], [1.0, 0, -3.0]])
    assert a.top[0] < -0.01 and b.top[0] > 0.01 and math.isclose(a.top[2], b.top[2], abs_tol=1e-6)
