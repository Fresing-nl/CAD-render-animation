"""1052b · invented place, in local metres. The square is also the old project."""
import numpy as np
import pytest

from fresing_render.core import geo, mapdata, place_fit, real_place, terrain
from fresing_render.core.place_shape import Shape

CIRCLE = Shape("CIRCLE", radius=90)
INLET = Shape("LINES", ((-96,-90), (96,-90), (96,86), (36,86), (0,-15), (-36,86), (-96,86)))
HAND = Shape("LINES", tuple((90*np.cos(a), (83+6*np.cos(5*a))*np.sin(a))
                            for a in np.arange(60)*np.pi/30))
RIVER = Shape("LINES", ((-95,-86), (95,50), (95,86), (-95,-50)))


def village(shape=None, ground=None):
    loc = geo.Local(51, 4)
    def ll(p):
        return np.column_stack(loc.ll(*np.array(p).T))
    items = [mapdata.Thing("w1", "road", "residential", {"highway":"residential"},
                           ll([(-140,30), (0,30), (140,30)]), (1,2,3))]
    for i, (x, y) in enumerate(((87,0), (78,78), (-40,-40))):
        ring = ll(np.array([(-7,-5),(7,-5),(7,5),(-7,5)]) + [x,y])
        items.append(mapdata.Thing(f"w{10+i}", "building", "house", {"building":"house"}, rings=[ring]))
    kw = {} if shape is None else {"outline": shape}
    return real_place.make(mapdata.MapData(items), 51, 4, 200, ground=ground, **kw)


def test_centre_keeps_whole_house_and_drops_other_corner():
    old, pl = village(), village(CIRCLE)
    assert len(pl.workshop.rooms) == 2 < len(old.workshop.rooms)
    assert max(max(x for x, y in r.outline) for r in real_place.WS.layout(pl.workshop)) > 93


@pytest.mark.parametrize("shape", [CIRCLE, INLET, HAND, RIVER])
def test_pick_and_reopen(shape):
    t = village(shape).terrain
    for g in (t, terrain.from_store(terrain.store_text(t))):
        assert g.outline == shape
        assert g.ray((109,80,30), (0,0,-1)) is None
        assert g.window(109,80,109,80) is None
        assert g.keep(np.array([109]), np.array([80]))[0] == 0
        assert g.ray((-35,-30,30), (0,0,-1)) is not None


def test_reenter_across_inlet():
    pl = village(INLET)
    assert pl.counts["roads"] == 2
    assert place_fit.dry_spot(pl, type("Dry", (), {"bodies":[]})(), 0, 40, 2)
