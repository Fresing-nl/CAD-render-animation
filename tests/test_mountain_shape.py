"""Task 1035a: the shape and cover of mountains below the height data's 30 m, on made-up land (``mountain_places``)."""

SECS = 129      # until a run has recorded it (task 1022)
import math

import numpy as np
import pytest

import mountain_places as P
from fresing_render.core import mountain_kinds as MK
from fresing_render.core import mountain_shape as MS
from fresing_render.core import mountain_walls as MW

_MADE: dict = {}


def land(kind, seed=None):
    key = kind, seed or 1 + P.KINDS.index(kind)
    if key not in _MADE:
        pl = P.make(*key, size=2600.0)
        _MADE[key] = pl, MS.Shape(MS.Measured(pl.z, pl.x0, pl.y0, pl.step, pl.ice), kind, pl.lat, 7.0, 1, sea=pl.sea)
    return _MADE[key]


def steepest(pl, half=256.0):
    """The middle of the place's steepest 2 x 256 m."""
    gy, gx = np.gradient(pl.z, pl.step)
    s = np.hypot(gx, gy)
    n = int(half / pl.step) + 5
    best = max(((s[j - 8:j + 9, i - 8:i + 9].mean(), j, i) for j in range(n, s.shape[0] - n, 4) for i in range(n, s.shape[1] - n, 4)))
    x, y = (round((a + q * pl.step) / 2) * 2.0 for a, q in ((pl.x0, best[2]), (pl.y0, best[1])))
    return x - half, y - half, x + half, y + half


def test_the_table_is_sound_and_its_plants_exist():
    from fresing_render.core import plant_sets
    assert MK.problems() == []
    assert len(MK.KINDS) >= 8 and set(P.KINDS) == set(MK.KINDS)
    known = plant_sets.plants()
    assert not [p for k in MK.KINDS.values() for p, _s in (*k.wood, *k.dwarf) if p not in known]


@pytest.mark.parametrize("kind", P.KINDS)
def test_true_to_every_measured_point(kind):
    pl, sh = land(kind)
    sq = sh.square(steepest(pl), 2.0)
    got = MS.missed(sh, sq)
    assert got["points"] > 200 and got["over"] == 0 and got["most"] <= 2.0
    tot = sum(sq.cover[k] for k in MS.LAYERS)
    assert np.allclose(tot, 1.0, atol=1e-4) and all(v.min() >= -1e-6 for v in sq.cover.values())
    # … and it is more than the measured land drawn round
    X, Y = np.meshgrid(*sq.xy)
    assert np.abs(sq.h - sh.m.grid(sh.m.z, X, Y)).max() > 1.5


def test_flat_ground_stays_flat():
    z = np.full((60, 60), 512.0) + 0.02 * np.arange(60)
    sh = MS.Shape(MS.Measured(z, 0.0, 0.0, 30.0), "high_alps", 46.5)
    sq = sh.square((400, 400, 900, 900), 2.0)
    X, Y = np.meshgrid(*sq.xy)
    assert np.abs(sq.h - sh.m.grid(sh.m.z, X, Y)).max() < 0.02
    assert sq.wall.max() == 0 and MW.skin(sh, sq) is None


def test_the_same_number_gives_the_same_land_wherever_the_square_begins():
    pl, sh = land("high_alps")
    x0, y0, x1, y1 = steepest(pl)
    a = sh.square((x0, y0, x1, y1), 2.0)
    b = MS.Shape(MS.Measured(pl.z, pl.x0, pl.y0, pl.step, pl.ice), "high_alps", pl.lat, 7.0, 1).square((x0 + 64, y0 + 32, x1, y1), 2.0)
    assert np.allclose(a.h[16:, 32:], b.h, atol=1e-6)
    c = MS.Shape(MS.Measured(pl.z, pl.x0, pl.y0, pl.step, pl.ice), "high_alps", pl.lat, 7.0, 2).square((x0, y0, x1, y1), 2.0)
    assert np.abs(a.h - c.h).max() > 1.0


def test_streams_run_downhill():
    pl, sh = land("british_hills")
    x, y = (round(v / 4) * 4.0 for v in (pl.x0 + 400, pl.y0 + 400))
    sq = sh.square((x, y, x + 1600, y + 1600), 4.0)
    assert sq.streams
    for s in sq.streams:
        assert np.all(np.diff(s["line"][:, 2]) <= 1e-9) and s["source"] == "guess" and np.all(s["width"] > 0)
    assert len({s["id"] for s in sq.streams}) == len(sq.streams)


def test_the_far_land_meets_the_square_without_a_step():
    pl, sh = land("fjord_wall")
    r = steepest(pl)
    sq = sh.square(r, 2.0)
    far = MW.far(sh, sq)
    x, y = far.v[:, 0], far.v[:, 1]
    on = (np.abs(x - r[0]) < 1e-6) | (np.abs(x - r[2]) < 1e-6) | (np.abs(y - r[1]) < 1e-6) | (np.abs(y - r[3]) < 1e-6)
    on &= (x >= r[0]) & (x <= r[2]) & (y >= r[1]) & (y <= r[3])
    i, j = np.round((x[on] - r[0]) / 2).astype(int), np.round((y[on] - r[1]) / 2).astype(int)
    assert on.sum() == 4 * 256                              # every one of the square's edge points
    assert np.abs(sq.h[j, i] - far.v[on, 2]).max() < 1e-6
    # no hole and no slit: its only open edges are the square's own ones and the end of the measured land
    edge, most = _open_edges(far.f)
    assert most == 2
    p = far.v[edge]
    ends = (sh.m.rect[0], sh.m.rect[1], sh.m.rect[2], sh.m.rect[3])
    mine = on[edge].all(1)
    rim = np.zeros(len(edge), bool)
    for q, k in ((0, 0), (1, 1), (2, 0), (3, 1)):
        rim |= (np.abs(p[:, :, k] - ends[q]) < 70.0).all(1)            # (its last whole cell ends up to 64 m before the data does)
    assert mine.sum() == 4 * 256 and (mine | rim).all()


def _open_edges(f):
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1)
    key, n = np.unique(e, axis=0, return_counts=True)
    return key[n == 1], n.max()


def test_a_wall_has_no_slit_and_its_rim_lies_in_the_ground():
    pl, sh = land("high_alps")
    r = steepest(pl)
    sq = sh.square(r, 2.0)
    j, i = np.unravel_index(int(np.argmax(sq.wall)), sq.wall.shape)
    eye = (float(sq.xy[0][i]), float(sq.xy[1][j]), float(sq.h[j, i]) + 2.0)
    m = MW.skin(sh, sq, MW.Fine(eyes=(eye,), per_m=0.02, least=0.3))
    assert np.isfinite(m.v).all() and m.triangles > 5000
    edge, most = _open_edges(m.f)
    assert most <= 2
    p = m.v[np.unique(edge)]
    # an open edge only where the wall ends: under the ground there (or on the square's own edge)
    low = p[:, 2] - sq.at(sq.h, p[:, 0], p[:, 1])
    on_edge = (np.abs(p[:, 0] - r[0]) < 1) | (np.abs(p[:, 0] - r[2]) < 1) | (np.abs(p[:, 1] - r[1]) < 1) | (np.abs(p[:, 1] - r[3]) < 1)
    assert (low[~on_edge] < 0.25).mean() > 0.98
    # overhangs: some faces look down, which no grid of heights can do
    a, b, c = (m.v[m.f[:, q]].astype(float) for q in range(3))
    down = np.cross(b - a, c - a)[:, 2] < 0
    assert down.any()


def test_a_wall_and_a_boulder_can_be_changed_and_stay_so():
    pl, sh = land("high_alps")
    r = steepest(pl)
    sq = sh.square(r, 2.0)
    walls = MW.walls(sq)
    big = max(walls, key=lambda w: w["area"])
    a, b = MW.skin(sh, sq), MW.skin(sh, sq, edits={big["id"]: {"delete": True}})
    assert b is None or b.triangles < a.triangles
    r = (-704.0, -704.0, 704.0, 704.0)
    sq = sh.square(r, 4.0)
    s = MW.stones(sh, sq)
    ids = s.ids
    assert len(ids) == len(set(ids)) > 3
    smaller = sh.square((r[0] + 32, r[1] + 32, r[2], r[3]), 4.0)
    edits = {ids[-1]: {"move": (1.0, 0.0, 0.5), "size": 2.0}, ids[-2]: {"delete": True}, "boulder/99999/1": {"delete": True}}
    t = MW.stones(sh, sq, edits=edits)
    assert len(t) == len(s) - 1 and ids[-2] not in t.ids
    n = t.ids.index(ids[-1])
    assert np.allclose(t.at[n] - s.at[-1], (1.0, 0.0, 0.5)) and t.size[n] == pytest.approx(2 * s.size[-1])
    again = MW.stones(sh, smaller, edits=edits)                        # another square: the same names, the same change
    if ids[-1] in again.ids:
        assert np.allclose(again.at[again.ids.index(ids[-1])][:2], t.at[n][:2])
    with pytest.raises(MS.MountainError):
        MW.skin(sh, sq, edits={big["id"]: {"size": "much"}})


def test_the_maps_cliff_ridge_and_peak_pull_the_shape():
    n = 80
    z = 1000.0 + 0.45 * 30.0 * np.arange(n)[:, None] * np.ones(n)      # a slope up to the north
    m = MS.Measured(z, 0.0, 0.0, 30.0)
    line = [(2400.0, 1210.0), (0.0, 1210.0)]                          # running west: high side (north) on the left … is the right: turned below
    high_left = [line[1], line[0]]                                    # running east, north is on the left
    plain = MS.Shape(m, "high_alps", 46.5)
    sh = MS.Shape(m, "high_alps", 46.5, cliffs=[(high_left, 14.0)], peaks=[(1200.0, 1800.0, float(1000 + 0.45 * 1800) + 9.0), (300.0, 1800.0, 5000.0)])
    x = np.linspace(700, 900, 40)
    rise = (sh.height(x, x * 0 + 1216.0) - sh.height(x, x * 0 + 1204.0)).mean()
    before = (plain.height(x, x * 0 + 1216.0) - plain.height(x, x * 0 + 1204.0)).mean()
    assert rise > before + 5.0
    assert float(sh.height(1200.0, 1800.0) - plain.height(1200.0, 1800.0)) == pytest.approx(9.0, abs=2.5)
    assert len(sh.peaks) == 1 and any("left as measured" in s for s in sh.notes)


def test_snow_trees_and_ice_follow_height_side_and_month():
    k = MK.kind("high_alps")
    assert MK.snow_line(k, 46.5, 1) < MK.snow_line(k, 46.5, 5) < MK.snow_line(k, 46.5, 8)
    assert MK.snow_line(k, -46.5, 7) == pytest.approx(MK.snow_line(k, 46.5, 1), abs=1)
    assert MK.snow_line("desert_table", 37, 1) == math.inf
    assert MK.tree_line(k, 46.5) > MK.tree_line("fjord_wall", 62) > 400
    pl, _ = land("high_alps")
    r = (-800.0, -800.0, 800.0, 800.0)
    m = MS.Measured(pl.z, pl.x0, pl.y0, pl.step)
    w, s = (MS.Shape(m, k, 46.5, month).square(r, 8.0).cover["snow"].mean() for month in (2, 8))
    assert w > s + 0.2


def _nasty():
    r = np.random.default_rng(3)
    n = 50
    ramp = np.arange(n)[:, None] * np.ones(n) * 30.0
    spike = np.zeros((n, n))
    spike[25, 25] = 900.0
    step = np.where(np.arange(n)[:, None] < 25, 0.0, 700.0) * np.ones(n)
    return {"a wall of 700 m from one point to the next": step, "one point 900 m up": spike, "45 degrees all over": ramp, "salt and pepper": r.normal(0, 60, (n, n)),
            "8,000 m up": ramp + 7000.0, "below the sea": ramp - 900.0, "whole metres in steps": np.round(ramp / 60) * 25.0}


@pytest.mark.parametrize("name", list(_nasty()))
def test_nasty_land(name):
    z = _nasty()[name]
    for kind in ("high_alps", "desert_table"):
        sh = MS.Shape(MS.Measured(z, 0.0, 0.0, 30.0), kind, 46.5, sea=0.0 if name == "below the sea" else None)
        sq = sh.square((500, 500, 1012, 1012), 2.0)                    # (the app's steps end at 2 m)
        assert np.isfinite(sq.h).all() and MS.missed(sh, sq)["most"] <= 2.0
        skin = MW.skin(sh, sq, MW.Fine(base=8.0))
        assert skin is None or np.isfinite(skin.v).all()


def test_twenty_lands_by_chance():
    kinds = list(MK.KINDS)
    for seed in range(20):
        r = np.random.default_rng(seed)
        n = 34
        z = sum(a * np.kron(r.normal(size=(c, c)), np.ones((8, 8)))[:n, :n] for a, c in ((r.uniform(5, 160), 5),))
        z = MS._blur(z, 3) * 3 + r.uniform(0, 2500)
        sh = MS.Shape(MS.Measured(z, -500.0, -500.0, 30.0), kinds[seed % len(kinds)], r.uniform(-65, 65), r.uniform(1, 12), seed)
        sq = sh.square((-128, -128, 128, 128), 2.0)
        assert MS.missed(sh, sq)["over"] == 0, seed
        assert all(np.isfinite(v).all() for v in (sq.h, *sq.cover.values())), seed
        st = MW.stones(sh, sq)
        if len(st):                                              # a stone lies in the ground, not on or over it
            up = st.at[:, 2] - st.size * 0.5 - sq.at(sq.h, st.at[:, 0], st.at[:, 1])
            assert up.max() < 0.0


def test_what_is_wrong_is_said_in_a_sentence():
    for z, why in ((np.zeros((2, 2)), "small"), (np.full((9, 9), np.nan), "")):
        with pytest.raises(MS.MountainError):
            MS.Measured(z, 0.0, 0.0, 30.0)
    m = MS.Measured(np.zeros((20, 20)), 0.0, 0.0, 30.0)
    with pytest.raises(ValueError):
        MS.Shape(m, "moon", 0.0)
    with pytest.raises(MS.MountainError):
        MS.Shape(m, "high_alps", 0.0).square((-900, 0, 100, 100))


def test_a_guess_is_only_a_guess():
    hi = P.make("high_alps", 1, 2600.0).z + 700
    assert MK.guess(hi, 30.0, 46.5, "CH")[0] == "high_alps"
    assert MK.guess(P.make("british_hills", 3, 2600.0).z, 30.0, 56.7, "GB")[0] == "british_hills"
    assert MK.guess(P.make("fjord_wall", 2, 2600.0).z, 30.0, 62.0, "NO")[0] == "fjord_wall"
    assert MK.guess(P.make("tropical", 7, 2600.0).z, 30.0, -17.5, "", 0.2)[0] == "tropical"
    assert MK.guess(np.zeros((9, 9)), 30.0, 52.0, "NL")[1] <= 0.5


@pytest.mark.parametrize("number", range(6))
def test_a_boulder_is_whole(number):
    v, f = MW.boulder(number, 3)
    edge, most = _open_edges(f)
    assert len(edge) == 0 and most == 2 and 0.5 < np.ptp(v, 0).max() < 1.7


def test_stones_lie_on_the_rock_that_is_drawn():
    pl = P.make("high_alps", 1, 2600.0)
    sh = MS.Shape(MS.Measured(pl.z, pl.x0, pl.y0, pl.step), "high_alps", pl.lat)
    sq = sh.square((-256, -256, 256, 256), 4.0)
    m = MW.skin(sh, sq, MW.Fine(base=4.0))
    lies = sq.at(sq.slope, m.v[:, 0].astype(float), m.v[:, 1].astype(float)) < 40              # (nothing lies on an upright wall)
    v = m.v[lies].astype(float)
    at = v[np.linspace(0, len(v) - 1, 60).astype(int)]
    n = len(at)
    s = MW.Stones(at + [0, 0, 9.0], np.zeros((n, 3)), np.full(n, 0.5), np.zeros(n, int), np.zeros((n, 3)), np.zeros((n, 3), np.int64))
    got = MW.settle(s, m, sq)
    bare = sq.at(sq.h, at[:, 0], at[:, 1])
    rise = got.at[:, 2] - s.at[:, 2]                         # it moves by what the rock stands off the bare ground there
    assert np.allclose(rise, at[:, 2] - bare, atol=0.8) and np.abs(rise).max() > 0.3
    assert MW.settle(s, None, sq) is s


def test_no_boulder_and_no_rock_where_something_else_stands():
    """1020a's check over a made-up road, house and pond among the boulders."""
    from fresing_render.core import world_check as WC
    k = "british_hills"
    pl = P.make(k, 1 + P.KINDS.index(k), 2600.0)
    sh = MS.Shape(MS.Measured(pl.z, pl.x0, pl.y0, pl.step), k, pl.lat)
    sq = sh.square((-704, -704, 704, 704), 4.0)
    all_ = MW.stones(sh, sq)
    all_ = all_.some(all_.cell[:, 0] == 0)                                # (the stones of a block field do lie on each other)
    assert len(all_) > 20
    a, b, c = (all_.at[i, :2] for i in (0, len(all_) // 2, len(all_) - 1))                 # each stands on a boulder
    x, y = sq.xy
    X, Y = np.meshgrid(x, y)

    def box(q, w, d):
        return tuple((q[0] + u * w, q[1] + v * d) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)))

    def level(q):
        return float(sq.at(sq.h, q[:1], q[1:2])[0])
    line = [(float(u), float(b[1]), level(np.array([u, b[1]]))) for u in np.arange(-690, 691, 10)]
    rows = [WC.Piece("house", "building", (*a, level(a)), 7.0, outline=box(a, 6, 5)), WC.Piece("pond", "water", (*c, level(c) + 1.0), outline=box(c, 20, 15)),
            WC.Piece("way", "road", line=tuple(line), width=6.0)]

    def rocks(s):
        return [WC.Piece(n, "rock", (*p[:2], level(p[:2])), height=0.6 * z, radius=0.5 * z) for n, p, z in zip(s.ids, s.at, s.size)]

    def bad(s):
        return [f for f in WC.check(pieces=[*rows, *rocks(s)], limits={"floating": 9e3, "buried": 9e3, "pose": 0.0}) if "boulder" in f.piece + f.other and f.severity == "wrong"]
    assert bad(all_)                                                      # the check sees them
    off = (np.abs(X - a[0]) < 12) & (np.abs(Y - a[1]) < 11) | (np.abs(Y - b[1]) < 9) | (np.abs(X - c[0]) < 25) & (np.abs(Y - c[1]) < 20)
    sq.keep_clear(off)
    left = MW.stones(sh, sq)
    i, j = np.round((left.at[:, 0] + 704) / 4).astype(int), np.round((left.at[:, 1] + 704) / 4).astype(int)
    assert not off[j, i].any()
    left = left.some(left.cell[:, 0] == 0)
    assert not bad(left) and len(all_) - 40 < len(left) < len(all_)
    assert set(left.ids) <= set(all_.ids)
    assert sum(sq.cover.values()) == pytest.approx(1.0, abs=1e-5) and sq.wall[off].max() == 0


def test_no_slit_where_a_wall_or_the_ice_crosses_the_edge_of_the_square():
    """The land outside is not lowered: so the ground under a piece must be back at its own height on the square's edge."""
    for kind, up, month in (("volcano", 0.0, 7.0), ("high_alps", 650.0, 8.5)):
        pl = P.make(kind, 1 + P.KINDS.index(kind), up=up)
        sh = MS.Shape(MS.Measured(pl.z, pl.x0, pl.y0, pl.step, pl.ice), kind, pl.lat, month, 1, sea=pl.sea)
        if kind == "volcano":                                    # through the middle of the cone
            j, i = np.unravel_index(int(np.argmax(pl.z)), pl.z.shape)
        else:                                                    # through the middle of the glacier
            jj, ii = np.nonzero(pl.ice)
            n = int(np.argmin((jj - jj.mean()) ** 2 + (ii - ii.mean()) ** 2))
            j, i = int(jj[n]), int(ii[n])
        x, y = pl.x0 + i * pl.step, pl.y0 + j * pl.step
        sq = sh.square((x, y - 256.0, x + 512.0, y + 256.0), 2.0)
        piece = MW.skin(sh, sq, MW.Fine(base=8.0)) if kind == "volcano" else MW.glacier(sh, sq, 4.0)
        cut = (sq.wall > 0.5) if kind == "volcano" else (sq.cover["ice"] > 0.5)
        assert cut[:, 0].any(), kind                             # (the case is there at all)
        u = piece.under
        assert max(u[0].max(), u[-1].max(), u[:, 0].max(), u[:, -1].max()) == 0.0, kind


def test_more_kinds_have_a_place_and_map_clues_win():
    assert len(MK.KINDS) >= 20
    assert MK.KINDS.keys() == MK.REGIONS.keys()
    y, x = np.mgrid[-15:16, -15:16] * 30.
    cone = 2800. - np.hypot(x, y)
    assert MK.guess(cone, 30, 46.5, 'IT', lon=12.)[0] == 'dolomite'
    assert MK.guess(cone, 30, 46.5, 'IT', lon=12., volcano=True)[0] == 'volcano'
    assert MK.guess(cone, 30, 46.5, 'IT', lon=12., clues={'glacier'})[0] == 'glacial_valley'
    assert MK.guess(cone, 30, 46.5, 'IT', lon=12., clues={'arete'})[0] == 'horn'
    assert MK.guess(cone, 30, 37.7, 'US', lon=-119.5)[0] == 'granite_dome'
    assert MK.guess(cone, 30, 35., 'JP', lon=138.7)[0] == 'volcano'
    assert MK.guess(3000.-cone, 30, 35., 'JP', lon=138.7)[0] == 'caldera'
    assert MK.guess(cone*.1, 30, 50.8, 'GB', lon=1.2, clues={'cliff'})[0] == 'chalk'
    assert MK.guess(cone*.1, 30, 50.8, 'GB', lon=1.2)[0] != 'chalk'
    assert MK.guess(np.zeros_like(x), 30, 46.5, 'IT', lon=12.)[1] < .5


def test_mapped_ice_edge_breaks_between_the_survey_points():
    from fresing_render.core import geo, mapdata, place_details, real_shapes
    from types import SimpleNamespace
    local = geo.Local(46., 10.)
    drawing = place_details.Drawing.__new__(place_details.Drawing)
    drawing.local = local
    area = np.array([[-400, -400], [-15, -400], [-15, 400], [-400, 400]])
    def glacier(shift):
        return mapdata.Thing(str(shift), "land", "glacier", {}, rings=[np.column_stack(local.ll(*(area+shift).T))])
    drawing.map = mapdata.MapData()
    drawing.map.things = [glacier(2000)]
    grid = real_shapes.Grid((-450., -450.), 30., (31, 31))
    assert drawing._mountain_map(grid, 4) == (set(), None)
    drawing.map.things.append(glacier(0))
    clues, ice = drawing._mountain_map(grid, 4)
    assert clues == {"glacier"} and ice[15, 14] and not ice[15, 15]
    shape = MS.Shape(MS.Measured(np.zeros_like(ice, float), *grid.origin, grid.step, ice), "glacial_valley")
    y = np.arange(-270., 270.)
    assert np.ptp(shape._ice(np.full_like(y, -15.), y)) > .7
    assert np.all(shape._ice(np.full_like(y, -30.), y) == 1.)
    assert np.all(shape._ice(np.zeros_like(y), y) == 0.)
