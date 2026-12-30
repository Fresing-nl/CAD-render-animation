"""Task 0963 (0959a 3 and 5): How deep asks again when the deck, the machine or what lies on its way moved, and only then; the wash
that runs up the beach counts for a low deck."""
from __future__ import annotations

import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Matrix  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


@pytest.fixture(scope="module")
def set_up(tmp_path_factory):
    """The box on two tracks on its beach, its way into the sea; nothing is built. -> the saved project"""
    import addon_utils

    import fresing_render
    fresing_render.register()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    from fresing_render.blender import wading_example as X
    assert "FINISHED" in bpy.ops.fresing.import_step(filepath=os.path.join(HERE, "data", X.MODEL), quality="draft")
    X.set_up(bpy.context.scene, seconds=5.0, before=-0.2)
    bpy.context.view_layer.update()
    path = str(tmp_path_factory.mktemp("moved") / "sea box.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    yield path
    fresing_render.unregister()


@pytest.fixture
def sea(set_up):
    """(scene, the drive, the machine, its deck)"""
    from fresing_render.blender import drive, wading
    from fresing_render.blender import wading_example as X
    bpy.ops.wm.open_mainfile(filepath=set_up)
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    wading.waves(scene)
    item = drive.items(scene)[0]
    return scene, item, drive.thing_of(scene, item), X.named(scene, "BOX LID")


def fresh(scene, item):
    """What a project just opened says."""
    from fresing_render.blender import wading_machine as WM
    WM.forget()
    return WM.deep(scene, item)[0]


def close(a, b) -> bool:
    if a.room is None or b.room is None:
        return a.room is b.room and abs(a.water - b.water) < 2e-3
    return abs(a.room - b.room) < 2e-3 and abs(a.water - b.water) < 2e-3 and (a.touch is None) == (b.touch is None) and \
        (a.touch is None or abs(a.touch - b.touch) < 0.6)


def test_a_deck_moved_alone(sea, tmp_path):
    from fresing_render.blender import place
    from fresing_render.blender import wading_machine as WM
    scene, item, _top, deck = sea
    assert WM.deep(scene, item)[0].room > 1.5
    place.move(scene, [deck], Matrix.Translation((0, 0, -3.5)))
    bpy.context.view_layer.update()
    said, text = WM.deep(scene, item)[0], WM.words(scene, item)
    assert said.room < 0 and "under water" in text and "a wave reaches the deck" in text
    path = str(tmp_path / "moved.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    from fresing_render.blender import drive
    assert WM.words(bpy.context.scene, drive.items(bpy.context.scene)[0]) == text


def test_a_deck_of_another_shape(sea):
    from fresing_render.blender import wading_machine as WM
    scene, item, _top, deck = sea
    was = WM.deep(scene, item)[0].room
    c = np.empty(3 * len(deck.data.vertices), np.float32)
    deck.data.vertices.foreach_get("co", c)
    low = c[2::3] < c[2::3].mean()
    c[2::3][low] -= 0.8 / deck.matrix_world.to_scale().z
    deck.data.vertices.foreach_set("co", c)
    deck.data.update()
    assert abs(was - WM.deep(scene, item)[0].room - 0.8) < 0.01


def test_100_poses_say_what_a_project_just_opened_says(sea, monkeypatch):
    from fresing_render.blender import place
    from fresing_render.blender import wading_machine as WM
    scene, item, top, deck = sea
    monkeypatch.setattr(WM, "MINUTES", 0.5)                              # (as many poses, a tenth of the waves)
    rng = np.random.default_rng(963)
    home, seen = {o: o.matrix_world.copy() for o in (top, deck)}, []
    for n in range(100):
        # three of four with the lid picked by hand; else the app looks for the deck itself, and a lid that leans or lies low is none
        if n % 4 < 3:
            top[WM.DECK] = str(deck["fr_uid"])
        elif WM.DECK in top:
            del top[WM.DECK]
        if n % 2 == 0:
            x, y = rng.uniform(-3, 3, 2)
            to = Matrix.Translation((x, y, rng.uniform(-0.3, 0.3))) @ home[top] @ Matrix.Rotation(rng.uniform(-0.3, 0.3), 4, "Z")
            place.move(scene, [top], to @ top.matrix_world.inverted())
            bpy.context.view_layer.update()
        local = Matrix.Translation((0, 0, rng.uniform(-4.0, 0.5))) @ Matrix.Rotation(rng.uniform(-0.15, 0.15), 4, "XYZ"[n % 3])
        to = top.matrix_world @ home[top].inverted() @ local @ home[deck]
        place.move(scene, [deck], to @ deck.matrix_world.inverted())
        bpy.context.view_layer.update()
        said = WM.deep(scene, item)[0]
        now = fresh(scene, item)
        assert close(said, now), (n, said, now)
        assert now.room is not None or n % 4 == 3
        if now.room is not None:
            seen.append((round(now.room, 2), now.touch is not None))
    assert len({r for r, _t in seen}) > 60 and {t for _r, t in seen} == {True, False}, "the poses do not try enough"


def test_a_moved_deck_does_not_ask_for_the_way_again(sea, monkeypatch):
    """The way over the ground is nearly all the time of a look: the deck's own move asks for the water alone."""
    from fresing_render.blender import place
    from fresing_render.blender import wading_machine as WM
    scene, item, top, deck = sea
    asked, looked, way, look = [], [], WM._way, WM._look
    monkeypatch.setattr(WM, "_way", lambda *a: asked.append(1) or way(*a))
    monkeypatch.setattr(WM, "_look", lambda *a: looked.append(1) or look(*a))
    WM.forget()
    for k in range(4):
        WM.deep(scene, item)
        WM.deep(scene, item)
        place.move(scene, [deck], Matrix.Translation((0, 0, -0.2)))
        bpy.context.view_layer.update()
    assert (len(asked), len(looked)) == (1, 4)
    place.move(scene, [top], Matrix.Translation((0.5, 0, 0)))
    bpy.context.view_layer.update()
    WM.deep(scene, item)
    assert len(asked) == 2


def test_a_plate_laid_on_its_way(sea):
    """What it drives over belongs to the answer too: a slab comes, goes up and is taken away."""
    from fresing_render.blender import drive
    from fresing_render.blender import wading_machine as WM
    scene, item, _top, _deck = sea
    bare = WM.deep(scene, item)[0]
    P = np.asarray(drive.read(item).pieces[-1].points, float)
    from fresing_render.blender import maker_terrain as MT
    x, y = P[-1][:2]
    z = float(MT.current(scene).height(x, y))
    me = bpy.data.meshes.new("slab")
    a, b = np.array([-40.0, -40, -1]), np.array([40.0, 40, 0.0])
    me.from_pydata([(p, q, r) for p in (a[0], b[0]) for q in (a[1], b[1]) for r in (a[2], b[2])], [],
                   [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    slab = bpy.data.objects.new("slab", me)
    slab.location = (x + 200.0, y, z + 0.6)
    scene.collection.objects.link(slab)
    bpy.context.view_layer.update()
    assert close(WM.deep(scene, item)[0], bare)
    slab.location.x = x
    bpy.context.view_layer.update()
    on = WM.deep(scene, item)[0]
    assert on.room > bare.room + 0.2 and close(on, fresh(scene, item))
    for height in (-.9, 0.):
        me.vertices[1].co.z = me.vertices[3].co.z = height
        me.update()
        bpy.context.view_layer.update()
        assert close(WM.deep(scene, item)[0], fresh(scene, item))
    slab.location.x = x + 200.0
    bpy.context.view_layer.update()
    assert close(WM.deep(scene, item)[0], bare)


def beach(scene, x: float, low: float, high: float) -> tuple:
    """Places along the beach's own slope at ``x`` where the ground lies between two heights over the still water."""
    from fresing_render.blender import maker_terrain, wading
    t, ground, waves = maker_terrain.current(scene), wading.ground(scene), wading.waves(scene)
    y = np.linspace(t.rect[1] + 1, t.rect[3] - 1, 4000)
    b = ground(np.full(len(y), x), y)
    on = (b > waves.level + low) & (b < waves.level + high)
    P = np.repeat(np.eye(4)[None], int(on.sum()), 0)
    P[:, 0, 3], P[:, 1, 3], P[:, 2, 3] = x, y[on], b[on]
    return P, ground, waves


def test_the_wash_of_the_app_s_beach_reaches_a_low_deck(sea):
    from fresing_render.blender import wading_machine as WM
    from fresing_render.core import wading as A
    scene, _item, top, _deck = sea
    P, ground, waves = beach(scene, top.matrix_world.translation.x, 0.02, 0.09)
    assert len(P) > 3 and waves.atlas is not None
    under = np.array([(a, b, 0.05) for a in (-0.5, 0, 0.5) for b in (-0.02, 0, 0.02)])
    d = A.how_deep(P, under, ground, waves, minutes=5, feet=[(0, 0, 0)], strand=WM._strand(scene, waves))
    assert d.water == 0.0 and d.touch is not None
    assert A.deep_words(d) == f"Stays out of the still water · a wave reaches the deck after {d.touch:.0f} m"
    # … nothing where the sea cannot come, nothing higher up the beach
    assert A.how_deep(P, under, ground, waves, minutes=5, feet=[(0, 0, 0)], strand=lambda x, y: np.zeros(len(x), bool)).touch is None
    P, ground, waves = beach(scene, top.matrix_world.translation.x, 0.3, 0.6)
    d = A.how_deep(P, under, ground, waves, minutes=5, feet=[(0, 0, 0)])
    assert d.touch is None and A.deep_words(d) == "Stays on dry ground"


def test_low_ground_behind_a_dune_stays_dry(sea):
    from fresing_render.blender import maker_terrain
    from fresing_render.blender import wading_machine as WM
    from fresing_render.blender import wading
    scene, _item, top, _deck = sea
    t, waves = maker_terrain.current(scene), wading.waves(scene)
    x = top.matrix_world.translation.x
    P, _g, _w = beach(scene, x, 0.02, 0.09)
    i, was = int(round((x - t.rect[0]) / t.step)), t.h.copy()
    land = np.flatnonzero(was[:, i] > waves.level + 1.0)
    try:
        t.h[land[len(land) // 2] - 3:land[len(land) // 2] + 4, i - 3:i + 4] = waves.level + 0.05
        WM._STRAND.clear()
        at = WM._strand(scene, waves)
        assert at(P[:, 0, 3], P[:, 1, 3]).all()
        assert not at(np.array([x]), np.array([t.rect[1] + land[len(land) // 2] * t.step])).any()
    finally:
        t.h[:] = was
        WM._STRAND.clear()
