"""1020i – measure the two meshes which actually meet, in metres."""

SECS = 175      # until a run has recorded it (task 1022)
import numpy as np

import test_place_extras as places
from fresing_render.core import extra_pieces as X, place_far as F, roads as R, terrain as T


def test_bridge_both_approaches():
    got = places.work(places.over)
    b, = places.pieces(got, X.Bridge)
    shape = got.pieces[b.id]
    t = got.place.terrain
    x, y = t.grid(t.whole())
    dry = (abs(x) < 2) & (abs(y) > 15) & (abs(y) < 25)
    assert np.max(t.shares[0, dry]) < .001
    assert np.max(t.shares[1, dry]) > .5
    for name, end in (("South", -1), ("North", 0)):
        road = next(r for r in R.roads(t) if r.id == name)
        m = R.mesh(road, (), t)
        rows = m["co"].reshape(-1, 5, 3)
        p, q = rows[end], rows[-2 if end else 1]
        xy = shape.co[shape.wear == 1].reshape(-1, 5, 3)
        a, c = (xy[0], xy[1]) if end else (xy[-1], xy[-2])
        assert np.linalg.norm(a - p, axis=1).max() < 0.01
        assert np.abs(grade(p, q) + grade(a, c)).max() <= 0.015


def grade(p, q):
    return (p[:, 2] - q[:, 2]) / np.linalg.norm(p[:, :2] - q[:, :2], axis=1)


def test_field_colour_reaches_the_square():
    t = T.Terrain.new(80, 80, 1)
    t.refresh_all()
    b = F.Border.of(t, np.ones((T.SLOTS, 3)))
    b.colour[:20] = 0.2
    u = F.Rays(t.rect).u_of(b.along)
    assert np.allclose(F.edge_colours(b, u, u, np.zeros(len(u)))[:, :3], b.colour)


def measure_road(got, piece, road, k, i):
    """Match columns in their real order, from walk to walk, also on reversed streets."""
    shape = got.pieces[piece.id]
    approach = got.ribbons[road.id]
    length = road.line().length
    v = approach["uv"][:, 1]
    row = abs(v - k * length) < 1e-6
    step = length / np.ceil(length / R.MESH_STEP)
    prev = abs(v - (k * length + (1 - 2 * k) * step)) < 1e-6
    p, q = approach["co"][row], approach["co"][prev]
    ids = np.flatnonzero(shape.wear == 1).reshape(-1, len(p))
    a, b = ids[-i], ids[-2 if i else 1]
    if i == k and isinstance(piece, X.Bridge):
        p, q = p[::-1], q[::-1]
    assert np.max(np.linalg.norm(p[:, :2] - shape.co[a, :2], axis=1)) < .001
    assert np.abs(p[:, 2] + .001 * road.tier - shape.co[a, 2]).max() <= .01
    assert np.abs(grade(p, q) + grade(shape.co[a], shape.co[b])).max() <= .015
    # Compare asphalt, kerb and walk assignments on either side of the shared edge.
    mats = ["road", "road_kerb", "road_walk"]
    faces = approach["faces"]
    left = [mats[m] for m in approach["mat"][row[faces].sum(axis=1) == 2]]
    quads = (np.cumsum(shape.total) - shape.total)[shape.total == 4]
    right = [shape.looks[m] for m in shape.look[shape.total == 4][
        np.isin(shape.loops[quads[:, None] + np.arange(4)], a).sum(axis=1) == 2]]
    assert left == right and "road" in right
    assert len(left) == len(p) - 1
    assert np.allclose(np.diff(shape.co[a], axis=0), np.diff(p, axis=0), atol=.001)
    assert np.all(shape.mark[a] == 1)
    assert shape.road.markings == road.markings and shape.road.country == road.country
    phase = length * k
    if isinstance(piece, X.Bridge) and i == k:
        phase = 3 - phase
    assert np.max(abs((shape.uv[a, 1] - phase + 4.5) % 9 - 4.5)) < 1e-4
    # The faces span opposite sides of the joint, with neither a gap nor an overlap.
    assert (((p - q)[:, :2] * (shape.co[b] - shape.co[a])[:, :2]).sum(1) > 0).all()


def check_pieces(got):
    t = got.place.terrain
    count = 0
    for st in X.pieces(t):
        if not isinstance(st, (X.Bridge, X.TunnelMouth)):
            continue
        if isinstance(st, X.Bridge) and st.carries != "road":
            continue
        for end in ((0, 1) if isinstance(st, X.Bridge) else (1,)):
            for road in R.roads(t):
                for k in (0, 1):
                    if np.linalg.norm(np.subtract(st.points[-end], road.points[-k])) < .001:
                        measure_road(got, st, road, k, end if isinstance(st, X.Bridge) else 0)
                        count += 1
    return count


def check_border(t):
    from fresing_render.core import place_seams as S
    b = F.Border.of(t, np.random.default_rng(42).random((T.SLOTS, 3)))
    j, i = F.around(*t.h.shape)
    u = F.Rays(t.rect).u_of(b.along)
    z = np.zeros(3 * len(u))
    F.join_edge(z, np.tile(u, 3), b, b.z, np.zeros_like(z))
    near, top, far = np.split(z, 3)
    assert np.array_equal(near, top)
    # Independent reading of the adjoining cell, all four sides including the corners.
    xy = S.outer(b.xy, b.rect)
    behind = b.xy - (xy - b.xy) * t.step / S.STRIP
    dx = t.h[j, i] - t.height(behind[:, 0], b.xy[:, 1])
    dy = t.h[j, i] - t.height(b.xy[:, 0], behind[:, 1])
    expected = (dx + dy) / t.step
    slope = np.abs(expected) <= 3
    assert np.max(abs((far - top)[slope] / S.STRIP - expected[slope])) <= .015
    tint = F.edge_colours(b, u, u, np.full(len(u), S.STRIP))
    assert np.allclose(tint[:, :3], b.colour) and (tint[:, 3] == 1).all()


def test_joins_on_nasty_maps_and_twenty_random_maps():
    import test_place_extras_break as maps
    n = 0
    assert len(maps.SEEDS) == 20
    for draw, ground in [*maps.N.MAPS.values(), *(maps.chance(s) for s in maps.SEEDS)]:
        got = maps.work(draw, ground)
        check_border(got.place.terrain)
        n += check_pieces(got)
    assert n >= 20


def test_reversed_street_and_walks():
    def draw(m):
        m.street([(-180, 0), (180, 0)], "secondary", name="Under")
        m.street([(0, -30), (0, -180)], "residential", name="South")
        m.street([(0, -30), (0, 30)], "residential", name="Bridge", bridge="yes", layer=1)
        m.street([(0, 180), (0, 30)], "residential", name="North")
    got = places.work(draw)
    assert check_pieces(got) == 2
    b, = places.pieces(got, X.Bridge)
    shape = got.pieces[b.id]
    assert {"road_kerb", "road_walk", "steel", "felt", "stone"} <= set(shape.looks)
    assert shape.co[:, 1].min() < -33 and shape.co[:, 1].max() > 33


def test_tunnel_road_at_both_portals():
    assert check_pieces(places.work(places.tunnel, places.hill)) == 2


def test_outside_strip_geometry_after_an_edit(monkeypatch):
    import test_place_far_break as far
    monkeypatch.setattr(F, "picture", lambda *a, **kw: np.zeros((32, 64, 4), np.uint8))
    t = T.Terrain.new(128, 80, 1)
    x, y = t.grid(t.whole())
    t.base[:] = .04 * x - .07 * y
    t.refresh_all()
    b = F.Border.of(t, np.ones((T.SLOTS, 3)))
    land = F.work_out(far.Land(lambda x, y: x * 0), b)
    g, n = land.ground, land.edge
    q = np.arange(n, 2 * n)
    for dx in (.04, -.11):
        t.base[:] = dx * x - .07 * y
        t.refresh_all()
        border = F.Border.of(t, np.ones((T.SLOTS, 3)))
        F.heights_of(land, border)
        assert np.array_equal(g.xy[q], border.xy)
        assert np.array_equal(g.z[q], border.z)
        run = g.xy[q + n] - g.xy[q]
        assert (np.abs(run).max(axis=1) == .25).all()
        assert np.max(abs(g.z[q + n] - g.z[q] - run @ [dx, -.07])) / .25 < .015
    # Each perimeter segment has exactly one strip face, wound upwards.
    strip = g.face[(g.face >= n).all(1) & (g.face < 3 * n).all(1)]
    assert np.array_equal(strip, np.stack([q, q + n, np.roll(q + n, -1), np.roll(q, -1)], 1))
    u, v = run.T
    x, y = (g.xy[np.roll(q, -1)] - g.xy[q]).T
    assert (u * y - v * x > 0).all()


def test_planks_at_quay_and_returns():
    def basin(m):
        m.area([(-100, 20), (100, 20), (100, 80), (-100, 80)], natural="water", name="Basin")
        m.way([(-70, 20), (70, 20)], man_made="quay")
        m.way([(8, 21), (8, 46)], man_made="jetty", width=3)
    got = places.work(basin)
    jetty, = places.pieces(got, X.Bridge)
    wall, = places.pieces(got, X.A.Quay)
    dock = got.pieces[jetty.id].co
    front = dock[[0, 3]]
    assert np.max(abs(wall._where(*front[:, :2].T)[2] + .03)) < .001
    assert np.max(abs(front[:, 2] - wall.top)) < .01
    assert np.max(abs(grade(front, dock[[4, 7]]))) <= .015
    quay = got.pieces[wall.id].co
    # Neither a kerb nor a mooring fitting obstructs the landing.
    assert not ((abs(quay[:, 0] - 8) < 1.5) & (quay[:, 2] > wall.top + .001)).any()
    assert quay[:, 0].max() > 70.2 and quay[:, 0].min() < -70.2
    from fresing_render.blender import maker_extras as ME
    t = got.place.terrain
    key = ME._key(t, wall)
    t.remove_stamp(jetty.id)
    assert key != ME._key(t, wall)
    assert not list(X.seams.landings(t, wall))
    # No cut for a jetty that has been removed.
    assert len(X.shape(t, wall).co) < len(quay)


def test_wall_and_grass_edge():
    def yard(m):
        m.area([(-30, -25), (45, -25), (45, 0), (-30, 0)], landuse="industrial", surface="concrete")
        m.way([(-14, 8), (20, 8)], barrier="retaining_wall", height=1.2)
    got = places.work(yard, lambda x, y: 1.25 * np.clip((y - 7) / 2, 0, 1))
    wall, = places.pieces(got, X.Barrier)
    t = got.place.terrain
    x, y, z = got.pieces[wall.id].co.T
    gap = z - t.height(x, y)
    for side in (y < 8, y > 8):
        assert gap[side].min() < 0 and gap[side].max() > 1
    x, y = t.grid(t.whole())
    edge = (abs(x) < 15) & (abs(y) < 3)
    assert np.max(t.paint[1][edge]) > .3
    assert np.allclose(t.paint[:, edge].sum(axis=0), 1)
