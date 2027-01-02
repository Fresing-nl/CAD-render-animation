"""1035h. Invented reaches in local metres. No requests."""

SECS = 5      # until a run has recorded it (task 1022)
import numpy as np
import pytest

from fresing_render.core import river_data as data, river_shape as river


def test_runoff_and_flow():
    y, x = np.indices((5, 5))
    assert data.catchment(abs(x - 2) + y, 100, (0, 2)) == pytest.approx(.25)
    assert data.flow(None, 31.536, 1000).q == pytest.approx(1)
    assert data.flow({"DIS_AV_CMS": "0"}, 1, 100).q == 0
    assert data.flow({"DIS_AV_CMS": "nan"}, 1, 100).source == "catchment guess"


def test_map_and_lake():
    r = river.build("a", [(0, 0), (50, 0), (100, 0)], [14, 15, 2],
                    widths=[5, 6, 8], tags={"width": "4"}, lake=4,
                    features=[dict(id="f", xy=(50, 0), tags={"waterway": "waterfall", "height": "30 ft"})])
    assert np.all(np.diff(r.levels) <= 0)
    assert r.levels[-1] == 4
    assert r.widths[[0, -1]].tolist() == [5, 8]
    assert len(r.drops) == 1
    assert r.drops[0].height == pytest.approx(9.144)


def channel(**kw):
    return river.build("way", [(0, 0), (40, 0), (80, 0), (120, 0)], [3, 2.9, 2.8, 2.7], **kw)


def grid(r, key="bed"):
    return r.meshes[key]["V"].reshape(len(r.s), -1, 3)


def test_discharge_and_grade():
    narrow, wide = [channel(reach={"DIS_AV_CMS": x}) for x in (2, 20)]
    assert np.all(narrow.widths < wide.widths)
    assert np.all(narrow.depths < wide.depths)
    np.testing.assert_allclose(wide.widths*wide.depths*wide.speeds*2/3, 20)
    assert data.sections(10, .02)[2] > data.sections(10, .001)[2]
    assert data.sections(10, .02)[0] < data.sections(10, .001)[0]


def test_bend_and_bars():
    t = np.linspace(0, 2, 31)
    r = river.build("arc", np.column_stack([25*np.sin(t), 25*(1-np.cos(t))]), 1-t*.1,
                    widths=10, detail="near")
    bed = grid(r)[:, 3:-3, 2]
    i = len(bed)//2
    assert bed[i, 10] < bed[i, 40] < bed[i, -11]
    assert bed[i, -11] > r.levels[i]
    assert "roots" in {p["kind"] for p in r.pieces}
    plain = channel(widths=8)
    d = plain.levels-grid(plain)[:, 19, 2]
    assert d.max() > d.min()*1.25


@pytest.mark.parametrize("kind", ["side_arm", "delta", "braided"])
def test_split_and_rejoin(kind):
    r = channel(tags={kind: "yes"}, widths=10, detail="near")
    wet = grid(r)[:, 3:-3, 2] < r.levels[:, None]
    count = (wet[:, 1:] & ~wet[:, :-1]).sum(1)+wet[:, 0]
    assert max(count) >= 2
    if kind == "delta":
        assert count[-1] >= 3
    if kind == "side_arm":
        assert count[0] == count[-1] == 1


def test_island_stage_and_tide():
    ring = [(20, -1), (30, -1), (30, 1), (20, 1)]
    r = channel(islands=[ring], widths=10)
    i = np.searchsorted(r.s, 24)
    assert grid(r)[i, 19, 2] > r.levels[i] > grid(r)[i, 13, 2]
    low, high = (channel(stage=x) for x in (-1, 1))
    assert np.all(high.levels > low.levels)
    np.testing.assert_array_equal(grid(low)[:, 3:-3], grid(high)[:, 3:-3])
    estuary = channel(tags={"tidal": "yes"}, tide=2.85)
    assert estuary.levels[-1] == 2.85 and estuary.widths[-1] > estuary.widths[0]
    dry = channel(tags={"intermittent": "yes"}, stage=-1)
    assert dry.ends[0]["surface"] == "dry" and "water" not in dry.meshes
    assert not dry.speeds.any()


def cascade(style="block", kind="waterfall", height=22, **kw):
    feat = dict(id="lip", xy=(40, 0), tags={"waterway": kind, "height": height, "waterfall": style})
    return river.build("way", [(0, 0), (40, 0), (70, 0), (110, 0)], [height+.2, height, 0, -.2],
                       features=[feat], widths=7, **kw)


@pytest.mark.parametrize("style", ["veil", "horse tail", "steps", "block", "curtain"])
def test_spring_to_lake(style):
    r = cascade(style, height=300, lake=0.)
    assert len(r.drops) == 1
    d = r.drops[0]
    i, j = np.searchsorted(r.s, [d.along, d.toe])
    assert r.levels[i]-r.levels[j] == pytest.approx(300)
    assert r.levels[-1] == 0
    assert np.all(np.diff(r.levels) <= 0)
    assert grid(r)[j, 19, 2] < grid(r)[-1, 19, 2]
    for m in r.meshes.values():
        assert all(np.isfinite(v).all() for v in m.values())
        assert m["F"].max() < len(m["V"])
    surface = grid(r, "water")
    assert len(r.meshes["water"]["F"]) == (len(r.s)-1)*(surface.shape[1]-1)
    np.testing.assert_allclose(surface[:, surface.shape[1]//2, 2], r.levels, atol=.0001)
    # A drop follows the existing point-player equation all the way to its pool.
    batch = r.points["lip"]
    assert set(batch) == {"drops", "mist", "splash"}
    p = batch["drops"]
    life = p["fr_k"][:, 1]
    end = p["V"][:, 2]+p["fr_v"][:, 2]*life-4.905*life**2
    np.testing.assert_allclose(end, batch["splash"]["V"][:, 2], atol=.0002)
    assert np.min(p["fr_k"][:, 2]-life) > 0


@pytest.mark.parametrize("kind", ["rapids", "waterfall", "weir", "dam"])
def test_features_and_edits(kind):
    r = cascade(kind=kind, edits={"lip": {"height": 9, "along": 30}})
    assert len(r.drops) == 1
    d = r.drops[0]
    assert (d.kind, d.height, d.source, d.along) == (kind, 9., "user", 30.)
    assert not cascade(kind=kind, edits={"lip": {"deleted": True}}).drops
    assert channel(edits={"way": {"deleted": True}}) is None


def test_ground_steps_and_wind():
    r = river.build("x", [(0, 0), (120, 0)], lambda x, y: np.where(x < 60, 42, .3))
    assert r.drops[0].source == "ground guess"
    assert r.drops[0].height == pytest.approx(41.7)
    a, b = cascade(), cascade(wind=(0., 8.))
    assert (b.points["lip"]["mist"]["fr_v"][:, 1] > a.points["lip"]["mist"]["fr_v"][:, 1]).all()
    assert len(grid(cascade(detail="near"))) > len(grid(a)) > len(grid(cascade(detail="far")))


def test_bed_edits_and_clearance():
    a = channel()
    assert a.pieces == channel().pieces
    p = next(p for p in a.pieces if p["kind"] == "wood")
    b = channel(edits={p["id"]: {"offset": (0, 12, 0), "scale": .5}})
    moved = next(v for v in b.pieces if v["id"] == p["id"])
    assert moved["radius"] == p["radius"]*.5
    assert moved["at"][1] == p["at"][1]+12
    c = channel(edits={p["id"]: {"deleted": True}}, reserved=lambda x, y, radius: x-radius < 55)
    assert all(v["at"][0]-v["radius"] >= 55 and v["id"] != p["id"] for v in c.pieces)
    for m in river.shapes(a.pieces).values():
        assert np.isfinite(m["V"]).all() and m["F"].max() < len(m["V"])


def test_outline_and_map_features():
    from fresing_render.core import geo, mapdata
    local = geo.Local(44., -30.)
    line = [(0., 0.), (20., 0.), (40., 0.)]
    mid, width = data.outline_sections(line, [(-1, -3), (41, -3), (41, 5), (-1, 5)])
    np.testing.assert_array_equal(width, 8.)
    np.testing.assert_array_equal(mid[:, 1], 1.)
    ll = np.column_stack(local.ll(np.array([18., 18.]), np.array([-50., 20.])))
    tag = mapdata.Thing("way/9", "water_feature", "weir", {"waterway": "weir"}, points=ll)
    features = data.features_on(mid, [tag], local)
    r = river.build("way", mid, [3, 2, 1], features=features, widths=width)
    assert r.drops[0].along == pytest.approx(18., abs=.01)
    assert r.drops[0].source == "ground guess"


def test_nasty_streams():
    import test_nasty_maps as nasty
    local = nasty.geo.Local(nasty.LAT, nasty.LON)
    seen = set()
    for name, (draw, ground) in nasty.MAPS.items():
        parsed = nasty.M.read(nasty.answer(draw))
        for way in parsed.of("river"):
            if way.what not in ("river", "stream"):
                continue
            seen.add(name)
            xy = np.column_stack(local.xy(*way.points.T))
            if np.linalg.norm(xy[-1]-xy[0]) < .01:
                # The place fitter handles rings as standing water.
                continue
            r = river.build(way.id, xy, ground if ground is not None else 0., tags=way.tags, detail="far")
            assert np.isfinite(grid(r)).all() and np.all(np.diff(r.levels) <= 0)
    assert {"rivers", "shore", "slope"} <= seen


def test_twenty_random_maps():
    from types import SimpleNamespace
    import test_nasty_maps as nasty
    from fresing_render.core import world_check as check

    local = nasty.geo.Local(nasty.LAT, nasty.LON)
    for seed in range(20):
        rng = np.random.default_rng(seed)
        xy = list(zip(range(-80, 81, 10), rng.uniform(-2, 2, 17)))
        tag = {"waterway": "stream", "width": str(rng.uniform(3., 7.))}
        raw = nasty.answer(lambda m: m.way(xy, **tag))
        way, = nasty.M.read(raw).of("river")
        points = np.column_stack(local.xy(*way.points.T))
        r = river.build(way.id, points, -points[:, 0]*rng.uniform(.001, .055),
                        tags=way.tags, reserved=lambda x, y, radius: abs(x) <= 4+radius, seed=seed)
        assert np.all(np.diff(r.levels) <= 0)
        # 1020a samples at feet. Read the actual bed vertices at those places.
        bed = grid(r).reshape(-1, 3).astype(float)

        def height(x, y):
            if np.ndim(x) > 1:  # world_check also samples long sight lines
                return np.interp(x, r.xy[:, 0], r.levels)

            ix = ((np.asarray(x)[..., None]-bed[:, 0])**2 +
                  (np.asarray(y)[..., None]-bed[:, 1])**2).argmin(axis=-1)
            return bed[ix, 2]

        terrain = nasty.T.Terrain.new(200, 200, 1.)
        terrain.height = height
        pl = SimpleNamespace(terrain=terrain, sea=None, workshop=None, scatter=None)
        road = check.Piece("crossing", "road", line=((0., -10., 0.), (0., 10., 0.)), width=8.)
        pieces = [check.Piece(p["id"], "river detail", p["at"], p["radius"], p["radius"])
                  for p in r.pieces]
        assert pieces and all(abs(p.at[0]) > 4+p.radius for p in pieces)
        # Bed stones are meant to be submerged. Stranded wood and root
        # anchors must stand on a dry bank. Check each against the local
        # water level, including the low end of a sloping reach.
        for item in r.pieces:
            if item["kind"] in ("wood", "roots"):
                x, y, z = item["at"]
                ix = np.argmin((r.xy[:, 0]-x)**2+(r.xy[:, 1]-y)**2)
                assert z >= r.levels[ix]-.15
        faults = check.check(pl, pieces=[road, *pieces])
        assert not [f for f in faults if f.code in {"overlap", "street", "floating", "buried", "water"}]


def test_more_flow_after_a_tributary():
    rows = [{"along": 40, "DIS_AV_CMS": 1, "HYRIV_ID": 1},
            {"along": 80, "DIS_AV_CMS": 4, "HYRIV_ID": 2}]
    r = channel(reach=rows)
    assert r.discharge[0] == 1 and r.discharge[-1] == 4
    np.testing.assert_allclose(r.speeds*r.depths*r.widths*2/3, r.discharge)
    assert len(r.sources["samples"]) == 2
    assert np.all(np.diff(r.s) > 0) and np.all(np.diff(r.levels) <= 0)
    assert (channel(reach=rows, edits={"way": {"discharge": 3}}).discharge == 3).all()


def test_long_rapid_keeps_its_length_and_bad_heights_are_handled():
    r = river.build("run", [(0, 0), (50, 0), (120, 0)], [22, np.nan, 0])
    assert len(r.drops) == 1 and r.drops[0].kind == "rapids"
    assert r.drops[0].toe == 120
    with pytest.raises(ValueError):
        river.build("x", [(0, 0), (0, 0)], [1, 0])
    with pytest.raises(ValueError):
        river.build("x", [(0, 0), (2, 0)], [np.inf, np.nan])


def test_broken_crests_shelves_and_slide():
    from fresing_render.core import falls_from_map as steps
    assert len(steps.STYLES) >= 10
    shapes = set()
    for style in steps.STYLES:
        r = cascade(style)
        assert r.drops[0].style == style
        d = r.drops[0]
        assert np.all(np.diff(r.levels) <= 1e-8)
        m = r.meshes["water"]
        t = (r.s-d.along)/(d.toe-d.along)
        tear = m["fr_w"][:, 1].reshape(len(t), -1)
        assert not tear[t == 0].any()
        assert tear[(t > .45) & (t < .97)].max() > .35
        shapes.add(tear.round(3).tobytes())
        if style == "slide":
            assert d.toe-d.along > d.height
        if style == "strands":
            assert (tear.max(axis=0) > .9).any()
    assert len(shapes) == len(steps.STYLES)
    r = cascade("fan", edits={"lip": {"style": "slide"}})
    assert r.drops[0].style == "slide"


def test_stones_move_the_surface_and_spray_reaches_downwind_bank():
    def mountain(**kw):
        return river.build("run", [(0, 0), (42, 0)], [2, 0], widths=4, detail="near",
                           reach={"DIS_AV_CMS": 2}, **kw)
    r = mountain()
    bare = mountain(reserved=lambda *args: True)
    assert np.ptp(grid(r, "water")[:, :, 2]-grid(bare, "water")[:, :, 2]) > .02
    assert {p["kind"] for p in r.pieces} >= {"slab", "boulder"}
    assert r.sources["channel"] == "step pool"
    left, right = [cascade(wind=(0., y)) for y in (-7., 7.)]
    for sign, plan in [(-1, left), (1, right)]:
        walls = [p for p in plan.pieces if p["kind"] == "strata"]
        assert walls
        assert np.mean([p["wet"] for p in walls if p["at"][1]*sign > 0]) > np.mean(
            [p["wet"] for p in walls if p["at"][1]*sign < 0])
    assert not channel().meshes["water"]["fr_w"][:, 0].any()
    assert any(p["kind"] == "sedge" for p in channel(tags={"water_colour": "PEAT"}).pieces)


def test_splash_wets_nearby_trees_and_rings_fade():
    from fresing_render.core import river_detail
    r = cascade(wind=(0., 8.))
    j = np.searchsorted(r.s, r.drops[0].toe)
    x = r.xy[j, 0]
    sites = [(x, 17), (x, -17), (x+50, 0)]
    assert river_detail.splash_zone([r], sites, (0., 8.)).tolist() == [True, False, False]
    assert river_detail.splash_zone([r], sites, (0., -8.)).tolist() == [False, True, False]
    amplitude = r.meshes["water"]["fr_river_ring"][:, 1].reshape(len(r.s), -1)
    assert not amplitude[:j].any() and amplitude[j].max() == 1
    assert (np.diff(amplitude[j:].max(axis=1)) < 0).all()


def test_edit_of_one_wall_keeps_every_other_wall_in_place():
    r = cascade("fan")
    walls = [p for p in r.pieces if p["kind"] == "strata"]
    again = cascade("fan", edits={walls[0]["id"]: {"deleted": True}})
    assert [p for p in again.pieces if p["kind"] == "strata"] == walls[1:]
    lip = np.searchsorted(r.s, r.drops[0].along)
    assert np.ptp(grid(r, "water")[lip, :, 0]) > .1


def test_fork_has_a_rock_between_the_two_jets():
    r = cascade("fork")
    rock, = [p for p in r.pieces if p["id"] == "lip/divider"]
    assert rock["kind"] == "strata"
    assert rock["at"][2] < r.levels[-1]
    assert rock["at"][2]+rock["height"] > r.levels[np.searchsorted(r.s, 40)]
    assert not any(p["id"] == rock["id"] for p in cascade("fork", edits={rock["id"]: {"deleted": True}}).pieces)


def test_mapped_island_has_a_shallow_sloping_rim():
    ring = [(20, -1), (30, -1), (30, 1), (20, 1)]
    r = channel(islands=[ring], widths=10, detail="near")
    i = np.searchsorted(r.s, 24)
    section = grid(r)[i, 3:-3, 2] - r.levels[i]
    # The mapped shoreline is at 1 m, eight near samples from mid-channel.
    assert section[47] > 0 > section[49]
    assert abs(section[48]) < .001
    assert np.abs(np.diff(section[46:51])).max() < .15


def test_deep_lowland_bend_builds_a_low_bar_not_a_bank_high_peak():
    x = np.arange(-100., 101., 2.)
    r = river.build("bend", np.column_stack([x, 36*np.sin(x/44)]), -x*.0003,
                    widths=20., reach={"DIS_AV_CMS": 23}, seed=5, detail="near")
    heights = grid(r)[:, 3:-3, 2] - r.levels[:, None]
    assert .1 < heights.max() <= .46


def test_small_water_flow_limit_only_applies_to_class_guess():
    guess = channel(widths=1.6, tags={"waterway": "drain"})
    assert guess.flow.source == "width guess"
    np.testing.assert_allclose(guess.depths, .4)
    for kw in (dict(reach={"DIS_AV_CMS": 8}), dict(edits={"way": {"discharge": 8}})):
        measured = channel(widths=1.6, **kw)
        np.testing.assert_allclose(measured.discharge, 8.)
        np.testing.assert_allclose(measured.widths*measured.depths*measured.speeds*2/3, 8.)


def test_clear_lip_then_torn_sheet_then_impact():
    r = cascade("block", height=15, detail="near")
    d, = r.drops
    i, j = np.searchsorted(r.s, [d.along, d.toe])
    water = r.meshes["water"]
    white, torn, _ = water["fr_w"].reshape(len(r.s), -1, 3).transpose(2, 0, 1)
    relief = water["fr_h"][:, 0].reshape(len(r.s), -1)
    depth = water["fr_depth"].reshape(len(r.s), -1)
    descent = r.levels[i]-r.levels
    # The free sheet thins with speed. The distance to the cliff behind
    # it is air and must not feed the water's absorption.
    assert white[i].max() == relief[i].max() == torn[i].max() == 0
    assert np.allclose(depth[i], depth[i-1], atol=.05)
    assert not torn[(descent >= 0) & (descent < 1.)].any()
    mid = (descent > 4) & (descent < 10)
    assert 0 < depth[mid].mean() < depth[i].mean()
    assert torn[mid].max() > .8 and torn[mid].min() < .35
    assert white[mid].max() < .45 < white[j].mean()
    assert relief[j].max() == 0


def test_shallow_drain_can_carry_less_than_ten_litres_per_second():
    r = river.build("ditch", [(0, 0), (12, 0)], [0, 0], tags={"waterway": "ditch", "width": "0.4"})
    assert 0 < r.flow.q < .01
    np.testing.assert_allclose(r.depths, .10)
    np.testing.assert_allclose(r.widths*r.depths*r.speeds*2/3, r.discharge)
