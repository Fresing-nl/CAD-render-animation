"""1052b · invented place, in local metres. The square is also the old project."""
SECS = 5      # until a run has recorded it (task 1022)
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
        np.testing.assert_array_equal(g.outside(), ~g.inside(*g.grid(g.whole())))
        assert g.ray((109,80,30), (0,0,-1)) is None
        assert g.window(109,80,109,80) is None
        assert g.keep(np.array([109]), np.array([80]))[0] == 0
        assert g.ray((-35,-30,30), (0,0,-1)) is not None


def test_reenter_across_inlet():
    pl = village(INLET)
    assert pl.counts["roads"] == 2
    assert place_fit.dry_spot(pl, type("Dry", (), {"bodies":[]})(), 0, 40, 2)


def test_square_tiles_unchanged_and_brush_stops_at_boundary():
    old, new = village().terrain, village(Shape.square(200)).terrain
    assert terrain.store_text(old) == terrain.store_text(new)
    for tile in old.tile_ids():
        a, b = old.tile_arrays(*tile), new.tile_arrays(*tile)
        assert a.keys() == b.keys()
        for key in a:
            np.testing.assert_array_equal(a[key], b[key])
    t = village(CIRCLE).terrain
    x, y = t.grid(t.whole())
    t.channel_dab("test", 89, 0, 10)
    assert t.channels["test"].max() > .9
    assert not t.channels["test"][~t.inside(x,y)].any()
    assert t.paint[real_place.PR.T_SLOTS["asphalt"]][(x == 100) & (y == 30)].max() > .5


def test_brush_replay_and_ai_protection_across_the_inlet():
    from fresing_render.core import place_outline, world_names
    t = village(CIRCLE).terrain
    t.dab("raise", 0,-30,5)
    t.paint_dab(3, 0,-30,5)
    t.channel_dab("test", 0,-30,5)
    snapshot = place_outline.Brush(t, {}, dict(ground=1, paint=1, plants=1))
    u = terrain.Terrain.new(320,320,1.)
    u.outline = INLET
    snapshot.apply(u)
    for attr in ("base","paint"):
        def values(g):
            x,y = g.grid(g.whole())
            return getattr(g,attr)[..., (x==0) & (y==-30)]
        np.testing.assert_array_equal(values(t), values(u))
    assert u.channels["test"].max() == 1
    book = world_names.Book(rect=t.rect, outline=INLET)
    again = world_names.Book.from_text(book.to_text())
    assert again.inside(-70,30) and again.inside(70,30)
    assert not again.covers(np.array([(-70,30),(70,30)]))


def test_measured_rail_keeps_two_distinct_intervals():
    from fresing_render.core import place_outline, real_rails_given as given
    row = given.Row(240., 0., 0., (-120.,30.,0.), (120.,30.,0.))
    profile = given.Given([row])
    points, _ = profile.points()
    th = mapdata.Thing("test", "rail", "rail", {}, points, tuple(range(len(points))))
    profiles = {th.id: profile}
    runs = list(place_outline.lines(INLET, th, points, profiles))
    assert len(runs) == 2 and runs[0][0].id != runs[1][0].id
    for piece, p in runs:
        assert profiles[piece.id].length == pytest.approx(p[-1,0] - p[0,0])
