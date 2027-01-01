"""1018r. Inspect the actual faces and tags of a drawn house after adding and removing things."""

import numpy as np
import pytest

from fresing_render.core import building_draw as D, building_gen as G, building_grow as H


def _faces(d, place, what=None):
    p = d.whole()
    if place not in d.slots:
        return p.V[:0]
    keep = p.tag // D.STEP == d.slots.index(place)
    if what:
        keep &= p.tag % D.STEP == D.WHAT[what]
    return p.V[np.repeat(keep, p.N)]


@pytest.mark.parametrize("key", sorted(H.rules()))
def test_dated_drawings(key):
    """Check actual mesh faces, including embedded volumes and roof records."""
    from test_building_grow import example

    b = example(key)
    (item,) = H.items(b)
    slot = item["part"] or "growth/" + key
    for level in ("block", "light", "full"):
        d = D.draw(b, level)
        points = _faces(d, slot)
        assert len(points), (key, level)
        assert not d.said
        assert np.isfinite(points).all() and d.slots.count(slot) == 1
        ring = np.array(item["outline"])
        assert (points[:, :2].max(0) >= ring.min(0) - 0.01).all(), key
        assert (points[:, :2].min(0) <= ring.max(0) + 0.01).all(), key
    assert slot not in D.draw(H.change(b, key, None), "full").slots


def test_removed_panels_and_moved_door():

    no = H.grow(G.make("row", 3, "nl_thirties"), fixed={"solar": None})
    porch = H.grow(G.make("row", 2, "nl_thirties"), fixed={"closed_porch": {}})
    threshold = next(i["detail"]["front_door"] for i in H.items(porch) if i["id"] == "closed_porch")
    x, y = np.mean(threshold, axis=0)
    for level in D.LEVELS:
        d = D.draw(no, level)
        assert not np.any(d.whole().tag % D.STEP == D.WHAT["solar"])
        if level != "block":
            d = D.draw(porch, level)
            path = _faces(d, "plot", "path")
            assert len(path) and np.isclose(np.mean(path[:, 0]), x)
            assert y - 0.31 < path[:, 1].max() < y
            fence = _faces(d, "plot", "fence")
            assert np.min(np.abs(fence[:, 0] - x)) > 0.42


def test_landings_guards_and_stairs():
    from test_building_grow import example

    for key in ("balcony_slab", "loggia", "balcony_posts", "balcony_brackets", "outside_stairs"):
        b = example(key)
        (item,) = H.items(b)
        floor = item["z1"] - 1 if key == "outside_stairs" else item["z0"] + 0.16
        slot = "growth/" + key
        d = D.draw(b, "full")
        rail = _faces(d, slot, "rail")
        deck = _faces(d, slot, "step" if key == "outside_stairs" else "balcony")
        assert len(rail) and np.max(rail[:, 2]) >= floor + 0.95
        assert np.isclose(deck[:, 2], floor).any()
        assert len(_faces(d, item["slot"], "door"))
        if key == "outside_stairs":
            assert np.min(deck[:, 2]) <= 0.001
            for z in np.linspace(0, floor, item["detail"]["steps"] + 1):
                assert np.isclose(deck[:, 2], z).any()


def test_dormer_height_and_fall():
    from test_building_grow import example

    b = example("box_dormer")
    (item,) = H.items(b)
    expected = item["z1"] - item["detail"]["run"] * item["detail"]["fall"]
    for level in D.LEVELS:
        d = D.draw(b, level)
        points = _faces(d, "growth/box_dormer", "dormer")
        assert np.isclose(points[:, 2].max(), item["z1"])
        assert np.isclose(points[:, 2], expected).any()
        assert np.isclose(points[:, 2], item["z0"] - 0.02).any()


def test_big_italian_shop_retains_shutters_on_pins():
    for n in (10, 11, 18):
        b = G.make("shop", n, "it_old_town")
        d = D.draw(b, "close")
        assert d.level == D.CLOSE and d.mesh.triangles() <= 400000
        leaves = [p for p in d.puts if p.key[0] in ("shutters/louvred", "shutters/panel")]
        assert leaves
        for p in leaves:
            assert p.pack.triangles() <= 40000
            v = p.placed().V
            # The hinge penetrates the wall plane even on a turned leaf.
            _, wall, *_ = d.place(p.tag)[0].split("/")
            ring = b.parts[0].outline
            a = np.array(ring[int(wall)])
            dx, dy = np.subtract(ring[(int(wall) + 1) % len(ring)], a)
            assert np.max((v[:, :2] - a) @ [-dy, dx]) > 0, (n, p.key)


def test_close_materials_are_local_to_the_nearest_building():
    from fresing_render.blender import buildings as BL

    b = G.make("row", 24, "nl_thirties")
    full = BL.add(b, "full")[0]
    (close,) = BL.street([b], lambda _: BL.level_at(1, close=6))
    assert not any(m.get("fr_house_close") for m in full.data.materials)
    names = {m.name for m in close.data.materials if m.get("fr_house_close")}
    assert any(n.endswith(" sill") for n in names)
    assert any(n.endswith(" step") for n in names)


def test_shop_sign_and_lamps_clear_the_brackets():
    # The Italian style now has narrow shops and no automatic signs.
    # Give both shop windows a sign and a bracketed balcony directly above.
    b = G.make("shop", 75, "it_old_town", fixed={"w": 8.5})
    for bay in (1, 2):
        b = G.change(b, f"main/0/1/{bay}", "B")
        b = G.change(b, f"things/main/0/0/{bay}", "sign")
    b.care = "old"
    d = D.draw(H.grow(b), "full")
    boards = [p for p in d.puts if p.key[0] == "life/sign" and d.place(p.tag)[0].startswith("main/0/")]
    assert len(boards) == 2
    for board in boards:
        points = board.placed().V
        # The ground floor awning and the underside of the first-floor bracket on this shop.
        assert points[:, 2].min() >= 3.25
        assert points[:, 2].max() < 3.95 - 0.46


def test_block_keeps_the_height_of_the_landing():
    from test_building_grow import example

    for key in ("loggia", "outside_stairs"):
        b = example(key)
        (item,) = H.items(b)
        level = item["z1"] - 1 if key == "outside_stairs" else item["z0"] + 0.16
        d = D.draw(b, "block")
        rail = _faces(d, "growth/" + key, "rail")
        assert np.isclose(rail[:, 2].max(), level + item["detail"]["rail"])
        if key == "outside_stairs":
            assert np.isclose(rail[:, 2].min(), 0)


def test_removing_steps_does_not_restore_default_steps():
    from test_building_grow import example

    b = H.change(example("door_steps"), "door_steps", None)
    for level in D.LEVELS:
        d = D.draw(b, level)
        assert "growth/door_steps" not in d.slots
        step = _faces(d, "main/0/0/0", "step")
        # A close door still has its metal threshold above the floor.
        assert not len(step) or step[:, 2].min() >= b.parts[0].base - 1e-5
