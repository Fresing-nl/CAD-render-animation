"""The finer sea's FFT detail tiles (task 0404, ``core/sea_detail.py``) – no Blender.

What is checked: which seas get tiles at which level, the bake's key (what makes a bake stale), the tiles' wave
height against the Spec's own short-wave part (two ways: the 2-D density and the 1-D spectra), the loop (frame N + 1
is frame 1, the foam too), the push towards the crests (sharp crests, broad troughs), the squeeze foam (born at the
crests, faded by Foam fade), the size and time estimate against the measured numbers of the findings, and the
bilinear read-back that the Blender nodes do.
"""

import math

import numpy as np
import pytest

from fresing_render.core import sea as S
from fresing_render.core import sea_detail as D
from fresing_render.core import sea_types as T


def _spec(type_id="NORTH_SEA", **over):
    v = dict(T.type_values(type_id))
    v.update(over)
    return T.spec_of(v)


@pytest.fixture()
def small(monkeypatch):
    """A small level (64 x 64, a 1 s loop) for the loop and foam checks: the same code, a fraction of the time."""
    monkeypatch.setitem(D.LEVELS, "MEDIUM", D.Level("MEDIUM", 64, 1.0, "ZIP", 0.06, 2.0))
    return D.LEVELS["MEDIUM"]


def test_which_seas_get_tiles():
    ns = _spec()
    assert D.plan(ns, "LOW") is None                        # Low: nothing to make
    assert D.plan(None, "MEDIUM") is None                   # Custom: today's sea
    for level in ("MEDIUM", "HIGH"):
        p = D.plan(ns, level)
        assert p is not None and p.n == D.LEVELS[level].n and p.frames == 720          # 30 s at 24 fps
        assert p.sizes[0] / p.sizes[1] == pytest.approx(D.TILE_RATIO, rel=1e-3)
        # the big tile holds TILE_WAVES of the tiles' longest wave, which is the shortest the sines draw
        assert 2 * math.pi / p.k_from == pytest.approx(p.sizes[0] / D.TILE_WAVES, rel=1e-3)
        assert S.omega_of(p.k_from, ns.depth) == pytest.approx(S.detail_from(ns), rel=1e-6)
    for glassy in ("HARBOUR", "FJORD", "GLASSY"):          # (no short wind waves worth a bake)
        assert D.plan(_spec(glassy), "MEDIUM") is None, glassy
    assert D.plan(_spec("STORM"), "HIGH").sizes[0] > D.plan(ns, "HIGH").sizes[0]


def test_the_key_follows_what_the_bake_holds():
    ns = _spec()
    k = D.plan(ns, "MEDIUM").key
    assert D.plan(ns, "MEDIUM").key == k                                         # the same every time
    assert D.plan(ns, "HIGH").key != k
    assert D.plan(ns, "MEDIUM", fps=25).key != k
    assert D.plan(ns, "MEDIUM", foam_fade=6).key != k
    assert D.plan(_spec(seed=8), "MEDIUM").key != k                              # another sea
    assert D.plan(_spec(hs=ns.hs * 1.2), "MEDIUM").key != k
    # a look only (the water's colour, the shader's ripples, the crest push): the same bake
    assert D.plan(_spec(ripples=2.0), "MEDIUM").key == k
    assert D.plan(_spec(chop=0.9), "MEDIUM").key == k


@pytest.mark.parametrize("type_id", ["NORTH_SEA", "STORM"])
def test_the_tiles_wave_height_is_the_specs_short_wave_part(type_id):
    p = D.plan(_spec(type_id), "MEDIUM")
    t = D.Tiles(p)
    big, small = p.sizes
    one_d = D.short_hs(p.spec, p.k_from, math.pi * p.n / small)
    assert t.hs_wanted() == pytest.approx(one_d, rel=0.05)                       # the 2-D density = the 1-D spectra
    assert t.hs() == pytest.approx(t.hs_wanted(), rel=0.05)                      # the random draw keeps it
    # and the drawn surface itself (one moment, both tiles' heights over the big tile's area)
    x, y = np.meshgrid(np.linspace(0, big, 384, endpoint=False), np.linspace(0, big, 384, endpoint=False))
    k, imgs = next(t.frames())
    h = D.height(imgs, p.sizes, x, y)
    assert 4 * h.std() == pytest.approx(one_d, rel=0.15)
    assert one_d < 0.1 * p.spec.hs                         # short waves: a small share of the sea's height


def test_the_loop_is_seamless_foam_included(small):
    p = D.plan(_spec(), "MEDIUM")
    t = D.Tiles(p)
    N = p.frames
    a, b = t.fields(0), t.fields(N)
    for fa, fb in zip(a, b):
        for ca, cb in zip(fa, fb):
            assert np.allclose(ca, cb, atol=1e-6)
    frames = list(t.frames())
    assert [k for k, _ in frames] == list(range(1, N + 1))
    # the foam of frame N + 1 (a second loop) is the foam of frame 1: the warm-up loop made it periodic
    keep = math.exp(-1.0 / (p.fps * p.foam_fade))
    last = [im[..., 3] for im in frames[-1][1]]
    again = [np.maximum(bn, f * keep) for bn, f in zip(t.born(N + 1), last)]
    for x, y in zip(again, frames[0][1]):
        assert np.allclose(x, y[..., 3], atol=1e-5)
    # and the step from N to 1 is no bigger than any other step
    steps = [max(float(np.abs(frames[i][1][0][..., 2] - frames[i - 1][1][0][..., 2]).max()) for i in range(1, N))]
    jump = float(np.abs(frames[0][1][0][..., 2] - frames[-1][1][0][..., 2]).max())
    assert jump <= 1.5 * max(steps)


def test_the_push_makes_sharp_crests_and_never_folds(small):
    p = D.plan(_spec("STORM"), "MEDIUM")
    t = D.Tiles(p)
    assert 0 < t.lam <= min(t.lams)
    for k in (1, p.frames // 2):
        for (dx, dy, dz), jac in zip(t.fields(k), t.squeeze(k)):
            # towards the crests: the push's divergence is negative where the water is high
            assert jac.min() > 0.1                          # each tile's own push never folds (SAFETY)
            hi = dz > np.percentile(dz, 90)
            lo = dz < np.percentile(dz, 10)
            assert jac[hi].mean() < 1.0 < jac[lo].mean()


def test_foam_is_born_at_the_squeezed_crests_and_fades_by_foam_fade(small):
    fast = D.Tiles(D.plan(_spec("STORM"), "MEDIUM", foam_fade=1.0))
    slow = D.Tiles(D.plan(_spec("STORM"), "MEDIUM", foam_fade=8.0))
    f_fast = np.mean([im[..., 3].mean() for _k, ims in fast.frames() for im in ims])
    f_slow = np.mean([im[..., 3].mean() for _k, ims in slow.frames() for im in ims])
    assert 0 < f_fast < f_slow                              # foam that stays longer covers more water
    born = fast.born(5)
    sq = fast.squeeze(5)
    for b, j in zip(born, sq):
        assert b[j > D.SQUEEZE[0]].max() == 0.0             # no foam where the water is not squeezed
        assert b[j < D.SQUEEZE[1]].min() == pytest.approx(1.0) if (j < D.SQUEEZE[1]).any() else True


def test_the_estimate_matches_the_findings():
    ns, storm = _spec(), _spec("SEVERE_STORM")
    mb, s = D.estimate(D.plan(ns, "MEDIUM"))
    assert 550 < mb < 700 and s < 60                        # measured 616 MB, 23 s (findings, 7 Dec)
    mb, s = D.estimate(D.plan(storm, "HIGH"))
    assert 1300 < mb < 1700 and s < 240                     # measured 1.49 GB, 136 s


def test_sample_reads_as_blender_does():
    img = np.arange(16, dtype=float).reshape(4, 4)
    # texel (i, j) sits at u = (i + 0.5) / n: its own value there
    assert D.sample(img, 4.0, 2.5, 1.5) == pytest.approx(img[1, 2])
    # half way between two texels: their mean; across the edge: the tile repeats
    assert D.sample(img, 4.0, 3.0, 1.5) == pytest.approx((img[1, 2] + img[1, 3]) / 2)
    assert D.sample(img, 4.0, 4.0, 1.5) == pytest.approx((img[1, 3] + img[1, 0]) / 2)
    assert D.sample(img, 4.0, 2.5 + 4.0, 1.5 - 8.0) == pytest.approx(img[1, 2])
