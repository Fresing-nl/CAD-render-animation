"""1037k – the generated land's date, with no machine calendar or random state."""
import pytest


def test_local_calendar():
    from fresing_render.core.place_seasons import year
    assert year(52, 5).leaves > year(61, 5).leaves
    assert year(52, 4, 28).leaves > year(52, 4, 2).leaves
    assert year(52, 10).autumn > .7
    assert year(52, 1).leaves == 0
    assert year(52, 7).snow == 0 < year(52, 1).snow < year(62, 1).snow
    assert year(52, 7).water < year(52, 3).water
    assert year(0, 1).snow == 0 and year(0, 1).leaves == 1
    assert year(-52, 7).snow == year(52, 1).snow
    assert year(-52, 1).leaves == year(52, 7).leaves
    assert year(52, 1).aspect == -year(-52, 1).aspect
    assert len({year(52, m).crop for m in range(1,13)}) == 5
    with pytest.raises(ValueError):
        year(52, 0)


def test_plots_and_hand_paint():
    from test_make_place import small
    from fresing_render.core import place_seasons as seasons
    pl = small("farmland", 200.)
    seasons.plots(pl)
    t = pl.terrain
    mask = t.channels[seasons.PLOTS]
    assert mask.max() == 1
    t.paint_dab(3, 5, 50, 4)
    assert mask[mask.shape[0]//2+50, mask.shape[1]//2+5] == 0
