"""Task 0579e: the ready-made screens' shapes (``core/screen_models.py``) – no Blender."""

import numpy as np
import pytest

from fresing_render.core import screen_models as M
from fresing_render.core import screens as S


def volume(m) -> float:
    p = m.v[m.t]
    return float(np.einsum("ij,ij->i", p[:, 0], np.cross(p[:, 1], p[:, 2])).sum() / 6)


def face_tris(m, f):
    lo, hi = m.starts[f], m.starts[f + 1]
    return m.v[m.t[lo:hi]]


def face_normal_and_area(m, f):
    p = face_tris(m, f)
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]) / 2
    s = n.sum(axis=0)
    return s / np.linalg.norm(s), float(np.linalg.norm(n, axis=1).sum())


ALL = [M.Choices(what=M.MONITOR, style=st, diagonal_in=S.default_size(st), aspect=S.DEFAULT_ASPECT[st], mount=mo)
       for st in S.KINDS for mo in (M.STAND, M.FLAT)]
ALL += [M.Choices(what=M.DESK, monitors=2), M.Choices(what=M.DESK, monitors=3),
        M.Choices(what=M.WALL, cols=3, rows=3, mount=M.FLAT), M.Choices(what=M.WALL, cols=2, rows=2, one_picture=False,
                                                                       mount=M.FLAT),
        M.Choices(what=M.WALL, cols=2, rows=1, diagonal_in=43, mount=M.STAND)]


@pytest.mark.parametrize("c", ALL, ids=lambda c: c.key())
def test_every_shape_is_solid_and_its_pictures_lie_flat_facing_out(c):
    m = M.make(c)
    assert volume(m) > 0                                       # every piece closed and facing out
    assert m.starts[0] == 0 and m.starts[-1] == len(m.t) and np.all(np.diff(m.starts) >= 0)
    assert m.screens
    for sf in m.screens:
        n, area = face_normal_and_area(m, sf.face)
        assert n @ np.asarray(sf.normal) > 0.9999               # the picture's face looks where the screen says
        assert area == pytest.approx(sf.w * sf.h, rel=0.01)     # and is exactly the picture
        p = face_tris(m, sf.face).reshape(-1, 3)
        assert np.abs((p - np.asarray(sf.centre)) @ np.asarray(sf.normal)).max() < 1e-6     # flat, through its centre
        assert abs(np.asarray(sf.up) @ np.asarray(sf.normal)) < 1e-9
    lo, hi = m.box()
    if c.mount == M.FLAT and c.what != M.DESK:
        assert hi[1] == pytest.approx(0.0, abs=1e-9)             # its back on the face
    else:
        assert lo[2] == pytest.approx(0.0, abs=1e-6)             # standing on the surface


@pytest.mark.parametrize("style,inch", [(S.HMI, 7.0), (S.HMI, 21.0), (S.TV, 55.0), (S.DESKTOP, 24.0)])
def test_the_frame_keeps_its_millimetres(style, inch):
    """A 7" HMI keeps its sturdy frame, a 55" TV its thin one: the outline is the picture + the style's own frame."""
    m = M.make(M.Choices(what=M.MONITOR, style=style, diagonal_in=inch, mount=M.FLAT))
    mon = S.Monitor(diagonal_in=inch, aspect=(16, 9), kind=style)
    lo, hi = m.box()
    assert hi[0] - lo[0] == pytest.approx(mon.active[0] + 2 * mon.bezel, abs=1e-6)
    assert hi[2] - lo[2] == pytest.approx(mon.active[1] + mon.bezel + mon.chin, abs=1e-6)
    assert hi[1] - lo[1] == pytest.approx(mon.depth, abs=1e-6)
    sf = m.screens[0]
    assert (sf.w, sf.h) == pytest.approx(mon.active)


def test_a_turned_screen_is_a_portrait_one_with_its_picture_upright():
    m = M.make(M.Choices(what=M.MONITOR, style=S.HMI, diagonal_in=10, mount=M.FLAT, turns=1))
    sf = m.screens[0]
    assert sf.h > sf.w
    assert sf.up == (0.0, 0.0, 1.0)
    lo, hi = m.box()
    assert hi[2] - lo[2] > hi[0] - lo[0]


def test_desk_and_wall_counts():
    assert len(M.make(M.Choices(what=M.DESK, monitors=2)).screens) == 3       # the HMI + 2 monitors
    assert len(M.make(M.Choices(what=M.DESK, monitors=3)).screens) == 4
    assert len(M.make(M.Choices(what=M.WALL, cols=3, rows=2)).screens) == 1   # one picture over the wall
    per = M.make(M.Choices(what=M.WALL, cols=3, rows=2, one_picture=False))
    assert len(per.screens) == 6 and len({s.face for s in per.screens}) == 6
    z = M.wall_sizes(3, 2, 55)
    one = M.make(M.Choices(what=M.WALL, cols=3, rows=2, diagonal_in=55)).screens[0]
    assert (one.w, one.h) == pytest.approx(z["picture"])
    assert z["seam"] == pytest.approx(0.0035)


def test_limits_hold():
    assert len(M.make(M.Choices(what=M.DESK, monitors=7)).screens) == 4
    assert len(M.make(M.Choices(what=M.WALL, cols=40, rows=40, one_picture=False)).screens) == M.WALL_MAX ** 2
    small = M.make(M.Choices(what=M.MONITOR, style=S.STATUS, diagonal_in=0.5, mount=M.FLAT)).screens[0]
    assert np.hypot(small.w, small.h) == pytest.approx(M.DIAG_MIN * S.INCH)


def test_the_key_names_every_choice_and_the_maker():
    a = M.Choices()
    assert a.key().startswith(f"v{M.MAKER_VERSION}|")
    for change in (dict(style=S.TV), dict(diagonal_in=27.0), dict(aspect="4:3"), dict(mount=M.FLAT), dict(turns=1),
                   dict(what=M.DESK), dict(monitors=3), dict(cols=2), dict(rows=2), dict(one_picture=False)):
        assert M.Choices(**change).key() != a.key(), change


def test_names_and_sizes_in_words():
    assert M.title(M.Choices(style=S.DESKTOP, diagonal_in=24)) == "Desktop monitor 24″ · 610 mm"
    assert M.short_name(M.Choices(style=S.HMI, diagonal_in=15.6)) == "HMI touch panel 15.6″"
    assert M.short_name(M.Choices(what=M.WALL, cols=3, rows=2)) == "Video wall 3×2"
    assert M.read_size("24") == 24.0
    assert M.read_size("15,6") == 15.6
    assert M.read_size("610 mm") == pytest.approx(24.016, abs=1e-3)
    assert M.read_size("24″ · 610 mm") == 24.0
    with pytest.raises(ValueError):
        M.read_size("big")


def test_glass_follows_the_style():
    assert M.glass_of(S.TV) == "GLOSSY" and M.glass_of(S.HMI) == "MATT"
