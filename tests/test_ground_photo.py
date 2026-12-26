"""Prep 0632 (prototype): photo grounds on the terrain's slots – the core's rules (``core/ground_photo.py``), no Blender.

    ~/venv/bin/python -m pytest -q tests/test_ground_photo.py
"""

from __future__ import annotations

import pytest

from fresing_render.core import ground_photo as GP
from fresing_render.core import terrain as T


def test_ids():
    assert GP.is_photo("own:lib0123abcd") and GP.is_photo("own:my_gravel")
    assert not GP.is_photo("ground:grass") and not GP.is_photo("own:") and not GP.is_photo(None)
    assert GP.known("ground:grass") and GP.known("own:lib1") and not GP.known("lib:x")
    assert GP.check_look("own:lib1") == "own:lib1"
    with pytest.raises(T.TerrainError):
        GP.check_look("polyhaven:forrest_ground_01")


def test_a_slot_keeps_its_kind_when_it_takes_a_photo_and_the_store_keeps_the_id():
    t = T.Terrain.new(40, 40, step=1.0)
    t.set_slot(1, look="own:lib0123")
    assert t.slots[1].look == "own:lib0123" and t.slots[1].kind == T.default_slots()[1].kind
    t2 = T.from_store(T.store_text(t))
    assert t2.slots[1].look == "own:lib0123"
    t2.set_slot(1, kind="snow")                       # a new kind: a picker look stays
    assert t2.slots[1].look == "own:lib0123" and t2.slots[1].kind == "snow"


@pytest.mark.parametrize("name, tags, kind", [
    ("Forrest ground 01", ("leaves", "twigs"), "grass"),
    ("gravel_floor_02", (), "gravel"),
    ("Aerial rocks 02", (), "rock"),
    ("Asfalt nat", (), "asphalt"),
    ("Grind", (), "gravel"),
    ("Brown mud", ("wet soil",), "mud"),
    ("Snow 02", (), "snow"),
    ("Plaster wall", (), ""),
])
def test_guess_kind(name, tags, kind):
    assert GP.guess_kind(name, tags) == kind


def test_size_note():
    assert GP.size_note(2.0) == "" and GP.size_note(10) == ""
    assert "repeats every 0.3 m" in GP.size_note(0.3)
    assert "larger than a ground" in GP.size_note(50)
    assert "No real size" in GP.size_note(None)


def test_group_key_changes_with_what_it_is_made_from():
    a = GP.group_key("own:lib1", "FRM a|x", True)
    assert a != GP.group_key("own:lib1", "FRM a|y", True) != GP.group_key("own:lib1", "FRM a|x", False)
    assert GP.break_numbers(2.0)["low"] < 0.5 < GP.break_numbers(2.0)["high"]


def test_what_a_ground_may_take():
    assert GP.takes("own:lib0123", True) == ""
    assert GP.takes("own:abcd", True) == ""                       # a texture of Mine
    assert GP.takes("own:abcd", False) == GP.REFUSED              # an own paint / part look (no Blender material)
    assert GP.takes("builtin:paint_satin", False) == GP.REFUSED   # the app's part looks
    assert GP.takes("builtin:x", True) == GP.REFUSED


def test_the_swatch_name_and_the_kind_offer():
    assert GP.swatch_name("  Forest   ground 01 ") == "Forest ground 01"
    long = GP.swatch_name("x" * 80)
    assert len(long) == GP.NAME_MAX and long.endswith("…")
    assert GP.offer_kind("Gravel floor 02", "grass") == "gravel"
    assert GP.offer_kind("Gravel floor 02", "gravel") == ""       # already that kind: nothing offered
    assert GP.offer_kind("Plaster wall", "grass") == ""


def test_the_window_target():
    assert GP.target_slot("terrain:3") == 3
    assert GP.target_slot("terrain:8") is None and GP.target_slot("terrain:x") is None
    assert GP.target_slot("") is None and GP.target_slot(None) is None
