"""Task 0690 (0667 gear rows): the gear window's words follow the user's units and name their places by `places`."""

from __future__ import annotations

import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import gear_layout as GL  # noqa: E402
from fresing_render.core import places, units  # noqa: E402


@pytest.fixture
def imperial():
    old = units.current()
    units.set_current(units.IMPERIAL_CHOICE)
    yield
    units.set_current(old)


def test_the_strip_tooltip_and_node_names_read_in_imperial(imperial):
    from fresing_render.blender import gear_nodes as GN
    tip = GL.tooltip("shackle", "Bow shackle", {"wll": 4.75})
    assert " lb" in tip and " t" not in tip.split("WLL", 1)[1], tip
    name = GN.short_name("shackle", {"wll": 4.75, "style": "bow"})
    assert " lb" in name and name.endswith("lb"), name
    assert "in" in GN.short_name("chain", {"diameter": 10}).split("Chain", 1)[1]


def test_metric_words_are_as_before():
    from fresing_render.blender import gear_nodes as GN
    assert GL.tooltip("shackle", "Bow shackle", {"wll": 4.75}) == "Bow shackle – WLL 4.75 t"
    assert GN.short_name("chain", {"diameter": 10}) == "Chain 10 mm"


def test_the_stale_place_names_are_gone():
    import glob
    import os
    root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fresing_render")
    for name in ("gear_window", "gear_nodes", "ui_gear", "ops_gear", "own_gear", "ui_own_gear"):
        src = open(os.path.join(root, "blender", name + ".py"), encoding="utf-8").read()
        assert "3 Lifting" not in src, name
    assert places.where("lifting_rigging") == "8 Lifting plan > Rigging"
    assert places.where("lifting_load") == "8 Lifting plan > Load"


def test_the_multi_crane_sentence_says_what_is_next_not_later():
    from fresing_render.core import lifting_set as LS
    for name in ("gear_nodes", "lifting_set"):
        import os
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fresing_render",
                            "blender" if name == "gear_nodes" else "core", name + ".py")
        assert "solved in a later version" not in open(path, encoding="utf-8").read()
    assert LS.__doc__ is not None
