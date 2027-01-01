"""1035n. Test the returned points, including clearance holes and movable pieces."""
import numpy as np
import pytest

from fresing_render.core import landmarks as lm


def points(model):
    return np.vstack([p["co"] for p in model.parts.values()])


@pytest.mark.parametrize("key, size, height", [
    ("eiffel", 125, 330), ("khufu", 230.33, 138.5), ("golden", 2737, 227),
    ("erasmus", 802, 139), ("tower", 940*.3048, 213*.3048), ("forth", 2528, 110),
    ("sydney", 1149, 134), ("brandenburg", 62.5, 26), ("arc", 44.82, 49.54),
    ("pisa", None, 56.67), ("atomium", None, 102), ("colosseum", 189, 48)])
def test_extents_and_mesh(key, size, height):
    counts = []
    for detail in ("far", "normal", "near"):
        m = lm.build(key, detail)
        v = points(m)
        assert np.isfinite(v).all() and m.notice and "\n" not in m.notice
        assert v[:, 2].max() == pytest.approx(height, rel=.01)
        if size:
            assert np.ptp(v[:, 0]) == pytest.approx(size, rel=.01)
        for p in m.parts.values():
            assert p["loops"].size == p["counts"].sum()
            assert 0 <= p["loops"].min() <= p["loops"].max() < len(p["co"])
            assert 0 <= p["mat"].min() <= p["mat"].max() < len(m.materials)
            assert len(p["smooth"]) == len(p["mat"]) == len(p["counts"])
        counts.append(m.triangles)
    assert 0 < counts[0] < counts[1] < counts[2]


def test_hinges_raise_the_free_ends_without_moving_the_shore():
    for key, names, height in (("tower", ("leaf/-1", "leaf/1"), 40), ("erasmus", ("leaf",), 65)):
        closed = lm.build(key)
        raised = lm.build(key, opening=100)
        for name, p in raised.parts.items():
            v = p["co"]
            if name in names:
                assert v[:, 2].max() > height
                assert v[:, 2].min() < closed.site.deck[2]
                # Rigid transformation, including attached rails.
                d = np.linalg.norm(np.diff(v,axis=0),axis=1)
                np.testing.assert_allclose(d, np.linalg.norm(np.diff(closed.parts[name]["co"],axis=0),axis=1), atol=1e-8)
            else:
                np.testing.assert_array_equal(v, closed.parts[name]["co"])


def test_four_piers_reach_the_cornice_and_both_vaults_are_open():
    m = lm.build("arc")
    for s in (-1, 1):
        p = m.parts[f"pier/{s}"]["co"]
        for side in (-1, 1):
            assert p[(p[:,1]*side>10),2].max() >= 39
        assert np.min(np.abs(p[p[:,2]<14,1])) >= 4
        assert np.min(np.abs(p[p[:,2]<14,0])) >= 7
    assert m.parts["vault"]["co"][:,2].min() == pytest.approx(21.88)


def test_map_identity_footprint_height_and_part_overrides():
    item = dict(id="way/7", tags={"wikidata":"Q64436","height":"24.77 m"},
                rings=[[(4,10),(15,10),(15,32),(4,32)]])
    m = lm.from_map(item,level=3)
    v = points(m)
    assert np.ptp(v[:,1]) == pytest.approx(22.41)
    assert np.ptp(v[:,0]) == pytest.approx(11.105)
    assert v[:,2].max() == pytest.approx(27.77)
    mine = dict(turn=0,scale=1,at=(0,0,0),parts={"attic":{"delete":True},
                "vault":{"move":[1,2,3],"material":"iron"}})
    for mode in ("far","near","normal"):
        changed = lm.from_map(item,detail=mode,edits={"way/7":mine})
        assert "attic" not in changed.parts
        vault = changed.parts["vault"]
        assert set(vault["mat"]) == {changed.materials.index("iron")}
        assert vault["co"][:,2].min() == pytest.approx(24.88)
    item["tags"] = {"name":"Arc de Triomphe"}
    assert lm.from_map(item,country="FR")
    assert not lm.from_map(item,country="GB")
    item["tags"]["wikidata"] = "Q9999999"
    assert not lm.from_map(item,country="FR")


def test_complete_bridge_matches_fitted_road_both_ends():
    item = dict(id="way/12",tags={"bridge:wikidata":"Q83125"},points=[(20,14),(20,301)])
    m = lm.from_map(item,levels=(13,16))
    np.testing.assert_allclose([e["line"] for e in m.ends],[[20,14,13],[20,301,16]])
    assert m.parts["leaf/-1"]["co"][:,1].max() < m.parts["leaf/1"]["co"][:,1].min()
    item["points"] = [(20,14),(20,39)]
    assert not lm.from_map(item)
    item["points"] = [(20,14),(120,80),(20,301)]
    assert not lm.from_map(item)


def test_real_place_replaces_only_the_named_block():
    import test_nasty_maps as maps
    from fresing_render.core import place_fit, place_details
    def draw(m):
        m.area(m.box(12,5,45,22),building="yes",wikidata="Q64436",height=49.54)
        m.area(m.box(-30,5,12,15),building="house")
    ready = place_fit.work_out(lambda:maps.make(draw),details=place_details.Options(frozenset({"outlines"})))
    d = ready.details
    assert len(d.landmarks)==len(d.skip_houses)==1
    assert len(d.pl.raw.houses)==2
    assert any("heritage" in note for note in ready.notes)
    assert not d.houses


def test_real_crossing_keeps_the_river_and_removes_the_gap_warning():
    import test_nasty_maps as maps
    from fresing_render.core import place_fit, place_details
    def draw(m):
        m.street([(-255,0),(-143,0)],"secondary")
        m.street([(-143,0),(143,0)],"secondary",bridge="yes",name="Test crossing",wikidata="Q83125")
        m.street([(143,0),(255,0)],"secondary")
        m.way([(0,-275),(0,275)],waterway="river",width=210)
    def make():
        return maps.make(draw,lambda x,y: 10+10*np.clip((np.abs(x)-100)/40,0,1),size=520)
    ready = place_fit.work_out(make,details=place_details.Options(frozenset({"bridges","rivers"})))
    d = ready.details
    assert "Test crossing" in d.landmarks and not d.bridges
    assert d.reaches and not any("bridge left open" in n for n in ready.notes)
