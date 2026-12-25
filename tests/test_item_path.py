"""Task 0875a: a list row's address without Blender's search over every row of the scene – the same text as Blender's
own, for every kind of row the table names and for every list of ``part_rows.ROWS``."""

import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.blender import item_path, part_rows  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _items(holder, names, n=3):
    """Every row the path can name, with ``n`` rows in each list on the way."""
    name, rest = names[0], names[1:]
    value = getattr(holder, name.removesuffix("[]"))
    rows = [value]
    if name.endswith("[]"):
        while len(value) < n:
            value.add()
        rows = list(value)
    return [y for x in rows for y in (_items(x, rest, n) if rest else [x])]


@pytest.mark.parametrize("kind", sorted(item_path.HELD))
def test_the_same_address_as_blender_s(kind):
    scene = bpy.context.scene
    items = _items(scene, item_path.HELD[kind].split("."))
    assert items
    before = item_path.STATS["searched"]
    for it in items:
        assert it.bl_rna.identifier == kind                     # the table names the right list
        path = item_path.path_of(it)
        assert path == it.path_from_id()
        assert scene.path_resolve(path) == it
    assert item_path.STATS["searched"] == before                # and Blender was not asked to search


def test_a_kind_the_table_does_not_know_gets_blender_s_answer():
    v = bpy.context.scene.fresing.visibility_sets.add()
    before = item_path.STATS["searched"]
    assert item_path.path_of(v) == v.path_from_id()
    assert item_path.STATS["searched"] == before + 1


def test_every_list_that_shows_its_parts_is_in_the_table():
    """The zoom icon asks the owner's address at every redraw of its list (``ops_part_show.draw_icon``). A new list
    whose owner is not in ``HELD`` would search the whole scene there again: add its owner to the table."""
    on_an_object = {"FRPersonSettings"}                          # held by a person, not by the scene
    assert {r.owner for r in part_rows.ROWS} - on_an_object <= set(item_path.HELD)


def test_the_address_moves_along_with_the_row():
    s = bpy.context.scene.fresing
    s.animations.clear()
    for name in "ABC":
        s.animations.add().name = name
    s.animations.move(2, 0)
    assert item_path.path_of(s.animations["C"]) == "fresing.animations[0]"
    s.animations.remove(0)
    assert item_path.path_of(s.animations["B"]) == "fresing.animations[1]"
    assert part_rows._address(s.animations["B"]) == ("scenes", bpy.context.scene.name, "fresing.animations[1]")
