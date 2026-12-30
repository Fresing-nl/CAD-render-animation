"""Task 1018b: the looks for buildings without Blender (core/building_looks.py) – every choice reads, a wrong one falls
back in words, the ridge follows its roof, the shares of lit windows follow the clock and the sun.

    ~/venv/bin/python -m pytest -q tests/test_building_looks.py
"""

from __future__ import annotations

import pytest

from fresing_render.core import building_looks as BL
from fresing_render.core import lamps


def test_every_look_reads_in_every_tone():
    assert len(BL.LOOK) == len(BL.LOOKS)
    for lk in BL.LOOKS:
        assert lk.words and lk.tip and 0.0 <= lk.porous <= 1.0
        for f in lk.fits:
            assert f in BL.FIELDS
            for tone in lk.tones:
                r = BL.resolve(f, f"{lk.id} {tone}")
                assert r.look is lk and not r.note and len(r.colour) == 3 and r.key.startswith(lk.id + ":")
    keys = [BL.resolve(lk.fits[0], f"{lk.id} {t}").key for lk in BL.LOOKS for t in lk.tones or [""]]
    assert len(keys) == len(set(keys))                          # no two choices share a material by accident


def test_what_the_brief_asks_for_is_there():
    ids = set(BL.LOOK)
    assert {"tiles_pan", "tiles_mission", "tiles_plain", "tiles_beaver", "tiles_concrete", "slate", "reed", "sheet_seam",
            "bitumen", "ridge_tiles"} <= ids
    assert {"render_smooth", "render_rough", "limewash", "stone_rubble", "half_timber", "boards_up", "boards_lying",
            "curtain"} <= ids
    assert {"frame_timber", "frame_plastic", "frame_steel", "frame_alu"} <= ids
    assert len(BL.BRICK_TONES) == 6
    assert {lk.numbers["bond"] for lk in BL.LOOKS if lk.recipe == "brick"} == set(BL.BONDS)
    assert set(BL.AGES) == set(BL.AGE_WORDS) and list(BL.AGES.values()) == sorted(BL.AGES.values())


def test_a_wrong_choice_never_stops_a_building():
    for f in BL.FIELDS:
        std = BL.resolve(f, "")
        assert std.look.id == BL.DEFAULTS[f] and not std.note
        assert BL.resolve(f, "marble pink").look is std.look and "not known" in BL.resolve(f, "marble pink").note
        assert BL.choices(f)[0][0] == BL.DEFAULTS[f]
    r = BL.resolve("roof", "brick red")
    assert r.look.id == "tiles_pan" and "does not go on a roof" in r.note
    r = BL.resolve("wall", "brick nocolour")
    assert r.colour == BL.resolve("wall", "brick").colour and "does not read" in r.note
    assert BL.resolve("wall", "render_smooth RAL 9010").key != BL.resolve("wall", "render_smooth").key
    with pytest.raises(KeyError):
        BL.resolve("carpet", "")


def test_the_ridge_goes_with_its_roof():
    for lk in BL.LOOKS:
        if "roof" not in lk.fits:
            continue
        for tone in lk.tones:
            r = BL.resolve("ridge", BL.ridge_of(f"{lk.id} {tone}"))
            assert not r.note, (lk.id, tone)
            if lk.recipe == "tiles_wave":
                assert r.colour == pytest.approx(BL.resolve("roof", f"{lk.id} {tone}").colour, abs=0.003)
    assert BL.parse(BL.ridge_of("slate"))[0] == "ridge_metal" and BL.ridge_of("reed") == "ridge_reed"


def test_windows_are_lit_by_the_hour():
    assert BL.DUSK == lamps.DUSK_EL                                       # the lamps of the app come on at the same moment
    home, office, shop = range(3)
    for h in range(0, 25):
        assert all(0.0 <= x <= 1.0 for x in BL.lit(h, -20) + BL.lit(h, 40))
    assert BL.lit(20, -20)[home] > 0.5 > BL.lit(3, -20)[home]
    assert BL.lit(20, -20)[home] > 5 * BL.lit(20, 30)[home]                 # a summer's evening in daylight
    assert BL.lit(11, 40)[office] > 0.5 and BL.lit(23, -30)[office] < 0.15
    assert BL.lit(11, 40)[shop] == 1.0
    assert BL.lit(24, -30) == pytest.approx(BL.lit(0, -30))
    assert BL.NO_CLOCK == BL.lit(20, -20)
