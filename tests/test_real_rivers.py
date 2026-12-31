"""1035h. Invented reaches in local metres. No requests."""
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
