"""Task 0874: a machine that drives from the beach into the sea, in the app: the way under water, the sea round it, the trench under
water, wet and dry, how deep, the cut-away, the same film every time."""

from __future__ import annotations

import os

import numpy as np
import pytest

pytest.importorskip("bpy")

HERE = os.path.dirname(os.path.abspath(__file__))


@pytest.fixture(scope="module")
def film(tmp_path_factory):
    """A film of 5 s that begins in 0.5 m of water. (scene, what ``set_up`` gives, folder)"""
    import addon_utils
    import bpy

    import fresing_render
    fresing_render.register()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    from fresing_render.blender import wading_example as X
    assert "FINISHED" in bpy.ops.fresing.import_step(filepath=os.path.join(HERE, "data", X.MODEL), quality="draft")
    scene = bpy.context.scene
    got = X.set_up(scene, seconds=5.0, before=-1.2)
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    folder = tmp_path_factory.mktemp("wading")
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "film.blend"))
    yield scene, got, folder
    from fresing_render.blender import moving_water as MW
    from fresing_render.blender import soil
    MW.forget()
    soil._RUNS.clear()
    fresing_render.unregister()


def part(scene, name):
    from fresing_render.blender import wading_example as X
    return X.named(scene, name)


def ready(scene, frame):
    from fresing_render.blender import moving_water as MW
    from fresing_render.blender import soil
    scene.frame_set(frame)
    soil.sync_for_render(scene)
    MW.prepare(scene)
    scene.frame_set(frame)
    return MW.runtime(scene)


def test_the_tracks_stay_on_the_ground_under_water(film):
    from fresing_render.blender import ops_track_ride, surroundings
    from fresing_render.blender import maker_terrain as MT
    scene, got, _f = film
    r = ops_track_ride.test_check(scene, got["rig"], np.linspace(1, scene.frame_end, 4).astype(int))
    assert r["went"] > 5.0
    assert r["sinks"] < 0.06 and r["hangs"] < 0.06, r
    at = got["machine"].matrix_world.translation
    assert MT.current(scene).height(at.x, at.y) < surroundings.waterline(scene) - 0.5


def test_picking_an_ocean_keeps_the_beach_s_own_bed(film):
    from fresing_render.blender import maker_coast
    scene, _got, _f = film
    c = maker_coast.current(scene)
    assert abs(scene.fresing.sea_depth - max(1.0, c.edge_depth + c.sea_level)) < 1e-3


def test_the_sea_moves_round_it_and_ends_in_nothing(film, monkeypatch):
    from fresing_render.blender import moving_water, wading
    scene, _got, _f = film
    rt = ready(scene, scene.frame_end)
    a = next(a for a in rt.areas if a.win.body == wading.SEA)
    z = np.asarray(a.pic["z"], float)
    assert 0.005 < np.abs(z).max() < 1.0
    rim = np.concatenate([z[0], z[-1], z[:, 0], z[:, -1]])
    assert np.abs(rim).max() < 1e-3                                              # (no step where the window ends)
    sea = wading.sea_object(scene)
    # 1026d: contact is measured on the displaced points, including the ones added by Moves.
    assert list(sea.modifiers.keys())[-2:] == [wading.MOD, "Water's edge"]
    # Writing another picture must not repeat setup just because the edge follows Moves.
    def unexpected_setup(*args):
        pytest.fail("Moves already has its carrier and its place before Water's edge")

    monkeypatch.setattr(wading, "look", unexpected_setup)
    assert wading.write(scene, rt, moving_water.objects(scene)[wading.SEA], [a])
    names = [p.ob.name for p in rt.parts]
    assert sum("TRACK LINK" in n for n in names) <= 2                             # (a track is one body)


def test_it_digs_under_water_and_the_water_stands_in_the_trench(film):
    from fresing_render.blender import soil, surroundings, wading
    scene, _got, _f = film
    rt = ready(scene, scene.frame_end)
    share = part(scene, "SHARE").matrix_world.translation
    y = np.arange(share.y - 5.0, share.y, 0.1)
    d = soil.dug(scene, np.full(len(y), share.x), y, scene.frame_end)
    assert d.min() < -0.3
    a = next(a for a in rt.areas if a.win.body == wading.SEA)
    p = a.patch
    j, i = int((y[d.argmin()] - p.y0) / p.dx), int((share.x - p.x0) / p.dx)
    assert (p.b0 - p.b_ref)[j - 2:j + 3, i - 2:i + 3].min() < -0.1
    assert p.b_ref[j, i] < surroundings.waterline(scene)


def test_wet_up_to_the_water_and_dry_above(film):
    from fresing_render.blender import wading_machine as WM
    scene, got, _f = film
    scene.frame_set(scene.frame_end)
    box, deck, pipe = part(scene, "BOX"), part(scene, "BOX LID"), part(scene, "AIR PIPE")
    share = part(scene, "SHARE")
    assert share[WM.FILM] > 0.9
    assert box[WM.FILM] > 0.0
    assert WM.FILM not in deck and WM.FILM not in pipe
    link = part(scene, "TRACK LINK")
    assert abs(link[WM.SAND] - 0.5) < 1e-6


def test_a_jump_gives_what_playing_gives(film):
    from fresing_render.blender import moving_water as MW
    from fresing_render.blender import wading
    scene, _got, _f = film
    last = scene.frame_end

    def picture():
        rt = ready(scene, last)
        return np.array(next(a for a in rt.areas if a.win.body == wading.SEA).pic["z"], float)
    one = picture()
    scene.frame_set(3)
    ready(scene, 3)
    MW.forget()
    assert np.array_equal(one, picture())
    MW.forget()                                      # looked at first at another picture: the tracks stand elsewhere then
    ready(scene, 40)
    assert np.array_equal(one, picture())


def test_a_machine_on_tracks_is_no_ship(film):
    """Task 0862e: it stands 0.4 m clear of the bed at its start, so the tick took it for a hull that floats."""
    from fresing_render.blender import moving_water as MW, moving_water_hulls as MH
    scene, got, _f = film
    rt = ready(scene, scene.frame_end)
    assert not MH.floats(scene, got["machine"]) and not rt.hulls
    assert all(it.body == "AUTO" for it in MW.settings(scene).parts)


def test_the_surf_shows_with_a_machine_that_starts_in_the_water(film):
    from fresing_render.blender import shore, surroundings, wading
    scene, got, _f = film
    ready(scene, scene.frame_end)
    assert got["machine"].name in wading.names(scene)
    assert wading.sea_object(scene).modifiers[shore.MOD].show_render, "the drawn sea has no surf, the water round the machine has"
    assert not any(o.get(surroundings.TAG) == "hull_foam" for o in scene.objects), "a ring of foam where the machine once stood"


def test_wet_and_sand_changed_on_a_built_film(film):
    from fresing_render.blender import wading_machine as WM
    scene, _got, _f = film
    s = scene.fresing.wading

    def count():
        return sum(WM.FILM in o for o in scene.objects), sum(WM.SAND in o for o in scene.objects)
    was = count()
    assert min(was) > 20
    s.sand, s.wet = 0.0, False
    assert count() == (0, 0)
    s.wet = True
    assert count() == (was[0], 0)
    s.sand = 0.5
    assert count() == was
    assert not WM.other_sea(scene)
    bft = scene.fresing.sea.beaufort
    scene.fresing.sea.beaufort = bft + 2
    assert WM.other_sea(scene), "another sea after Build, and nothing says that the wet parts are the old one's"
    scene.fresing.sea.beaufort = bft
    assert not WM.other_sea(scene)


@pytest.mark.parametrize("deep", [2.0, 6.0, 10.0])
def test_how_deep_it_can_go(film, deep):
    """On the machine's own way moved out to where the sea is 2, 6 and 10 m deep: the numbers are the shapes' own."""
    from fresing_render.blender import wading as W
    from fresing_render.blender import wading_machine as WM
    from fresing_render.core import wading as A
    scene, got, _f = film
    waves = W.waves(scene)
    top = got["machine"]
    under = WM._underside(top, part(scene, "BOX LID"))
    n = 6
    places = np.repeat(np.eye(4)[None], n, 0)
    x, y = top.matrix_world.translation.x, top.matrix_world.translation.y
    way = np.linspace(0.0, 10.0, n)
    fall = np.linspace(0.5, deep, n)
    places[:, 0, 3], places[:, 1, 3], places[:, 2, 3] = x, y + way, waves.level - fall

    def bed(px, py):
        return waves.level - np.interp(np.asarray(py) - y, way, fall)
    d = A.how_deep(places, under, bed, waves)
    room = float(under[:, 2].min())
    assert abs(d.water - deep) < 0.15
    assert abs(d.room - (room - deep)) < 0.05
    assert (d.touch is None) == (deep == 2.0), A.deep_words(d)
    assert A.deep_words(d).startswith("Deepest water")


def test_the_line_of_the_drive(film):
    from fresing_render.blender import wading_machine as WM
    scene, got, _f = film
    text = WM.words(scene, got["drive"])
    assert text.startswith("Deepest water") and "from the water to the deck" in text
    deck, picked = WM.deck_of(scene, got["machine"])
    assert deck == part(scene, "BOX LID") and not picked


def test_which_part_it_takes_as_the_deck(film):
    """The largest flat part clear of the ground: a smaller plate and one that lies on the ground change nothing, a larger one does."""
    import bpy

    from fresing_render.blender import wading_machine as WM
    scene, got, _f = film
    scene.frame_set(scene.frame_start)                                            # (the share is up: the tracks are its lowest parts)
    top, lid = got["machine"], part(scene, "BOX LID")
    ground = WM._underside(top, lid)[:, 2].min() - 3.0                            # (the lid lies 3 m over it, as drawn)

    def plate(x, y, over):
        me = bpy.data.meshes.new("plate")
        v = [(a * x / 2, b * y / 2, ground + over + c * 0.1) for a in (-1, 1) for b in (-1, 1) for c in (0, 1)]
        me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        ob = bpy.data.objects.new("plate", me)
        scene.collection.objects.link(ob)
        ob.parent = top
        bpy.context.view_layer.update()
        return ob
    for size, taken in (((8.0, 2.8, 1.9), False), ((10.4, 6.8, 0.1), False), ((10.4, 6.8, 1.9), True)):
        ob = plate(*size)
        try:
            assert WM.deck_of(scene, top) == ((ob if taken else lid), False), size
        finally:
            bpy.data.objects.remove(ob)
            bpy.context.view_layer.update()


def test_the_whole_underside_of_a_pitched_deck(film):
    """0933a's review: with the machine pitched, the four lowest corners were both ends of one edge, two of them on top."""
    import bpy
    from mathutils import Matrix

    from fresing_render.blender import wading_machine as WM
    scene, got, _f = film
    top, deck = got["machine"], part(scene, "BOX LID")
    level = WM._underside(top, deck)
    assert np.ptp(level[:, 0]) > 1 and np.ptp(level[:, 1]) > 1 and np.ptp(level[:, 2]) < 1e-4
    was = top.matrix_world.copy()
    try:
        for a, axis in ((5, "X"), (-5, "Y"), (20, "Y")):
            top.matrix_world = was @ Matrix.Rotation(np.radians(a), 4, axis)
            bpy.context.view_layer.update()
            P = WM._underside(top, deck)
            assert np.abs(P[np.lexsort(P.round(3).T)] - level[np.lexsort(level.round(3).T)]).max() < 1e-3
    finally:
        top.matrix_world = was
        bpy.context.view_layer.update()


def test_another_ground_another_clearance(film):
    """0933a's review: gravel, then mud – the line still said the gravel's metres."""
    from fresing_render.blender import wading_machine as WM
    scene, got, _f = film
    so = scene.fresing.soil
    was = so.kind
    try:
        room = {}
        for kind in ("GRAVEL", "MUD"):
            so.kind = kind
            room[kind] = WM.deep(scene, got["drive"])[0].room
        assert abs(room["GRAVEL"] - room["MUD"] - 0.05) < 0.015, room
    finally:
        so.kind = was


def test_a_link_keeps_its_own_wet_side(film):
    """The mark of a track's link is asked in the link's own places as it runs round; what the nodes draw is what was read – but
    for the upper run of a long track: drawn it hangs in bows, up to 0.21 m under the straight line it is asked on (task 0949b)."""
    import bpy

    from fresing_render.blender import tracks, wading_machine as WM
    scene, got, _f = film
    links = [o for o in WM.parts_of(got["machine"]) if o.get(tracks.TAG)]
    n = int(scene.frame_end - scene.frame_start + 1)
    where = WM._links(scene, links, scene.frame_start, n)
    assert len(where) == len(links) > 20
    f = scene.frame_end - 7
    scene.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    axle, near = part(scene, "TRACK DRIVE WHEEL").matrix_world.translation.z, 0
    for o in links[::9]:
        e, c = o.evaluated_get(dg), where[o][0]
        a, b = (np.array([v.co[:] for v in m.vertices]) for m in (o.data, e.data))
        W, M = np.array(e.matrix_world), np.array(c.matrix_world) @ where[o][1][f - scene.frame_start]
        drawn, asked = b @ W[:3, :3].T + W[:3, 3], a @ M[:3, :3].T + M[:3, 3]
        off = np.abs(drawn - asked).max()
        if off < 0.06:                                                                             # (the ground under it: cm)
            near += 1
        else:
            assert off < 0.25 and drawn[:, 2].mean() < asked[:, 2].mean() and asked[:, 2].mean() > axle, (o.name, off)
        assert o.data.attributes.get("fr_wet_rest") is not None and WM.WAY in o
    assert near >= 0.5 * len(links[::9])
    ways = [np.array(o[WM.WAY][:]) for o in links]
    assert min(w[2] for w in ways) < -0.5 or max(np.ptp([w[i] for w in ways]) for i in range(3)) > 1.0


def test_the_sea_bed_of_the_background_above_the_beach(film):
    """The Water level typed 2 m higher: the flat sea bed lies over the beach, the machine drives on it, and so does the line."""
    from fresing_render.blender import wading_machine as WM
    scene, got, _f = film
    s = scene.fresing
    was = s.water_level
    try:
        s.water_level = was + 4.0
        d = WM._look(scene, got["drive"], got["machine"], 0.0)
        assert abs(d.water - s.sea_depth) < 0.05, (d, s.sea_depth)
    finally:
        s.water_level = was


def test_the_cut_away_stands_round_the_machine(film):
    from fresing_render.blender import surroundings
    from fresing_render.blender import wading_machine as WM
    scene, got, _f = film
    WM.cut_open(scene, got["machine"])
    try:
        box = surroundings.sea_cut_box(scene)
        at = got["machine"].matrix_world.translation
        aft = box["origin"][0] - at.x
        assert 0 < aft < box["length"] and abs(box["origin"][1] - at.y) < 0.5 * box["width"] - 3.0
    finally:
        scene.fresing.sea_cutaway = False


def test_stop_puts_the_looks_back(film):
    import bpy

    from fresing_render.blender import animation
    from fresing_render.blender import wading_machine as WM
    scene, _got, folder = film
    assert any(WM.FILM in o for o in scene.objects)
    animation.clear_keys(scene)
    assert not any(WM.FILM in o or WM.SAND in o or WM.HIGH in o for o in scene.objects)
    assert not any(m.get("fr_wet_on") for m in bpy.data.materials)
    assert not any(m.attributes.get("fr_wet_rest") for m in bpy.data.meshes), "a number worked out stays in the project"
    assert WM.SEA_WAS not in scene


def test_a_saved_film_is_the_same_film(film):
    """Opened again (another PC, the render queue): the same water, the same trench, the same wet parts."""
    import bpy

    from fresing_render.blender import moving_water as MW
    from fresing_render.blender import soil, wading
    from fresing_render.blender import wading_machine as WM
    _scene, _got, folder = film

    def numbers():
        MW.forget()
        soil._RUNS.clear()
        bpy.ops.wm.open_mainfile(filepath=str(folder / "film.blend"))
        scene = bpy.context.scene
        rt = ready(scene, scene.frame_end)
        z = np.array(next(a for a in rt.areas if a.win.body == wading.SEA).pic["z"], float)
        s = part(scene, "SHARE")
        y = np.arange(-4.0, 0.0, 0.1) + s.matrix_world.translation.y
        return z, soil.dug(scene, np.full(len(y), s.matrix_world.translation.x), y, scene.frame_end), (s[WM.FILM], s[WM.HIGH])
    a, b = numbers(), numbers()
    assert np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1]) and a[2] == b[2]


def test_a_pile_in_a_river_and_a_machine_in_the_sea_each_have_one_wet_look(film):
    """Task 0862c: the river's wet band on the pile only, the sea's numbers ("FR wet") on the machine only; and a part that is wet
    from the sea carries no band, at any picture, played or jumped to."""
    import bpy

    from fresing_render.blender import maker_terrain as MT
    from fresing_render.blender import maker_water as WA
    from fresing_render.blender import moving_water as MW
    from fresing_render.blender import soil, wading
    from fresing_render.blender import wading_machine as WM
    from fresing_render.core import water as W
    _scene, _got, folder = film
    MW.forget()
    soil._RUNS.clear()
    bpy.ops.wm.open_mainfile(filepath=str(folder / "film.blend"))
    scene = bpy.context.scene
    from fresing_render.blender import maker_coast
    x, y = maker_coast.current(scene).place("INLAND")
    t = MT.current(scene)
    W.add_body(t, W.fit_river(t, ((x - 25.0, y), (x, y + 2.0), (x + 25.0, y)), width=5.0, depth=0.8, rid="river 1"))
    WA._changed(scene, t)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.4, depth=6.0, location=(x, y + 2.0, float(t.height(x, y + 2.0))), vertices=24)
    pile = bpy.context.object
    pile.name = "Pile in the river"
    MW.add(scene, [pile])
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    scene = bpy.context.scene
    pile = bpy.data.objects["Pile in the river"]

    def bands(f):
        rt = ready(scene, f)
        assert {a.win.body for a in rt.areas} == {"river 1", wading.SEA}
        who = {rt.parts[k].ob.name for a in rt.areas for k, w in zip(a.things, a.wets) if w is not None}
        me = MW.objects(scene)["wet"].data
        co = np.empty(3 * len(me.vertices), np.float32)
        me.vertices.foreach_get("co", co)
        return who, co.reshape(-1, 3)
    who, co = bands(scene.frame_end)
    assert who == {pile.name}
    assert len(co) and np.hypot(co[:, 0] - x, co[:, 1] - y - 2.0).max() < 0.45          # (the band lies on the pile, nowhere else)
    assert WM.FILM not in pile and WM.wet_from_sea(part(scene, "SHARE"), scene.frame_end)
    # the pile, had it stood in the sea before: the sea's look alone, until that has dried
    pile[WM.FILM] = 1.0
    pile.keyframe_insert(f'["{WM.FILM}"]', frame=10)
    pile[WM.FILM] = 0.0
    pile.keyframe_insert(f'["{WM.FILM}"]', frame=30)
    seen = [len(bands(f)[1]) for f in (5, 40, 5)]
    assert seen[0] == seen[2] == 0 and seen[1] == len(co)
