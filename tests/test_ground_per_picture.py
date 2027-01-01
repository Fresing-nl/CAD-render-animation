"""1006h: count writes and searches, and compare the numbers seen by Blender."""

SECS = 213      # until a run has recorded it (task 1022)

import hashlib
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import test_soil_app as ground
from test_soil_app import registered  # noqa: F401
from test_weather_fx import _fresh, _instances, _weather
from fresing_render.blender import render, soil, soil_draw, underwater, weather_fx, xview_trails


def test_identical_tiles_stay_put(tmp_path, monkeypatch):
    sc = ground.load(tmp_path)
    run = ground.ready(sc)
    pool = run.pool
    writes = []
    nudge = pool.nudge

    def count(i):
        writes.append(i)
        nudge(i)

    monkeypatch.setattr(pool, "nudge", count)
    # A solver snapshot can have wholly new arrays with exactly the same contents.
    sc.frame_set(21)
    before = ground.drawn(sc)
    writes.clear()
    run.drawn = {q: tuple(np.copy(v) if isinstance(v, np.ndarray) else v for v in tile)
                 for q, tile in run.drawn.items()}
    assert run.draw(sc) == 0
    assert not writes and ground.drawn(sc) == before
    q = next(iter(pool.of))
    raw = np.frombuffer(before[q], np.float32).reshape(soil_draw.ROWS, soil_draw.N, 4)
    for band in range(soil_draw.BANDS):
        different = raw.copy()
        different.view(np.uint32)[band * soil_draw.N, -1, 3] ^= 1
        assert not pool.matches(q, different)
    for frame in (26, 27, 28, 29, 21, 14, 14, 33):
        writes.clear()
        sc.frame_set(frame)
        after = ground.drawn(sc)
        changed = {pool.of[q] for q in after if after[q] != before.get(q)}
        assert sorted(i for i in writes if i in pool.of.values()) == sorted(changed)
        ground.looks_right(sc)
        before = after


def test_trail_handlers_with_nothing_to_remove(monkeypatch):
    sc = bpy.context.scene
    xview_trails.end()

    class Count(list):
        visits = 0

        def __iter__(self):
            self.visits += 1
            return super().__iter__()

    data = SimpleNamespace(objects=Count(), materials=Count(), meshes=Count())
    monkeypatch.setattr(xview_trails, "bpy", SimpleNamespace(data=data))
    monkeypatch.setattr(xview_trails, "candidates", lambda scene: [])
    assert not xview_trails.begin(sc)
    xview_trails._render_done()
    assert sum(c.visits for c in vars(data).values()) == 0


def test_trail_cleanup_after_partial_creation_and_load(monkeypatch):
    from test_xview_trails import load, make_view
    sc = load()
    make_view(sc)

    def fail(_colour):
        assert xview_trails.leftovers()
        raise RuntimeError("no material")

    monkeypatch.setattr(xview_trails, "_material", fail)
    with pytest.raises(RuntimeError, match="no material"):
        xview_trails.begin(sc)
    xview_trails._render_done(sc)
    assert not xview_trails.leftovers()
    old = bpy.data.meshes.new("leftover")
    old[xview_trails.MARK] = 1
    xview_trails._gone(sc)
    assert not xview_trails.leftovers()


def test_no_water_search_on_dry_land(monkeypatch):
    sc = _fresh("SKY")

    class Objects:
        def __contains__(self, name):
            pytest.fail("walked the scene looking for water")

    monkeypatch.setattr(underwater, "bpy", SimpleNamespace(data=SimpleNamespace(objects=Objects())))
    monkeypatch.setattr(underwater, "_live", lambda *args: pytest.fail("no sea here"))
    underwater._on_update(sc)
    underwater._on_render(sc)


def test_sea_needs_no_global_object_search_and_checks_the_same_wave_once(monkeypatch):
    sc = _fresh("SEA")
    sc.frame_set(9)
    underwater._in_waves.cache_clear()
    monkeypatch.setattr(underwater, "sea_object", lambda: pytest.fail("walked the whole model"))
    for _ in range(4):
        underwater.sync(sc)
    assert underwater._in_waves.cache_info().misses == 1
    sc.camera.location.z += 1
    bpy.context.view_layer.update()
    underwater.sync(sc)
    assert underwater._in_waves.cache_info().misses > 1


def test_preview_thins_only_rain_and_splashes():
    sc = _fresh("SEA")
    _weather(sc, rain=1.0, snow=0.5)
    roles = ("rain", "splash", "splash_sea", "snow")
    # Use the render branch of the node trees in the test depsgraph.
    for role in roles:
        tree = weather_fx.find(role).modifiers[weather_fx.MOD].node_group
        for node in list(tree.nodes):
            if node.bl_idname == "GeometryNodeIsViewport":
                tree.nodes.remove(node)

    def drops(quality):
        render.apply_quality(sc, quality, False)
        sc.frame_set(12)
        return {r: _instances(sc, r) for r in roles}

    full = drops("final")
    assert all(len(d) > 0 for d in full.values())
    preview = drops("preview")
    assert np.array_equal(preview["snow"], full["snow"])
    for role in roles[:-1]:
        assert 0 < len(preview[role]) < len(full[role]) / 2
    for quality in ("best", "preview", "final"):
        want = preview if quality == "preview" else full
        for role, got in drops(quality).items():
            assert np.array_equal(got, want[role])


def test_preview_survives_a_weather_rebuild_and_stops_at_eevee():
    sc = _fresh("SKY")
    render.apply_quality(sc, "preview", False)
    _weather(sc, rain=1.0)

    def share():
        tree = weather_fx.find("rain").modifiers[weather_fx.MOD].node_group
        return tree.nodes[weather_fx.RENDER_SHARE].inputs["False"].default_value

    assert share() == 0.25
    # The queue selects EEVEE directly, without calling apply_quality.
    sc.render.engine = "BLENDER_EEVEE"
    _weather(sc, rain=1.0)
    assert share() == 1.0


def _tile_points(sc):
    """Fingerprint every float of the tile images and the evaluated points, by ground location."""
    pool = soil.run_of(sc).pool
    dg = bpy.context.evaluated_depsgraph_get()
    out = {}
    for q, i in pool.of.items():
        ob = pool.obs[i].evaluated_get(dg)
        me = ob.data
        xyz = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", xyz)
        digest = hashlib.sha256(ground.pixels(pool.pics[i]))
        digest.update(np.asarray(ob.matrix_world.translation, np.float32))
        digest.update(xyz)
        out[q] = digest.digest()
    assert out
    return out


def _example(tmp_path, slot):
    if not slot:
        sc = ground.load(tmp_path)
        ground.ready(sc, seconds=2.4)
    else:
        from fresing_render.blender import slot_example
        sc = ground.load(tmp_path, str(Path(ground.HERE) / "data" / slot_example.MODEL))
        slot_example.set_up(sc, cables=False, **dict(slot_example.DRY, seconds=4.0, long_=6.0))
        assert bpy.ops.fresing.anim_build() == {"FINISHED"}
        soil.prepare(sc)
    return sc


@pytest.mark.parametrize("slot", [False, True], ids=["trencher", "digging_chain"])
def test_sixty_pictures_in_both_directions_and_after_a_stop(tmp_path, monkeypatch, slot):
    sc = _example(tmp_path, slot)
    start = sc.frame_start + (20 if slot else 0)
    frames = range(start, start + 60)
    assert sc.frame_end >= frames[-1]
    run = soil.run_of(sc)

    def picture(frame):
        sc.frame_set(frame)
        assert not run.fault and run.film.k == run.picture_of(sc)
        return _tile_points(sc)

    # Reference path: send every candidate, as before 1006h.
    with monkeypatch.context() as old:
        old.setattr(soil_draw.Pool, "matches", lambda *args: False)
        expected = {frame: picture(frame) for frame in frames}
    for turn, order in enumerate((frames, reversed(frames), frames)):
        soil._on_render_init(sc)
        try:
            for frame in order:
                if turn == 2 and frame == frames[30]:
                    soil._on_render_done(sc)
                    sc.frame_set(sc.frame_start)
                    soil.prepare(sc)
                    soil._on_render_init(sc)
                assert picture(frame) == expected[frame], frame
        finally:
            soil._on_render_done(sc)
