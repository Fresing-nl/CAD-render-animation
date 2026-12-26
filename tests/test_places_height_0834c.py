"""Task 0834c: a machine, its building and the ground keep one height; what follows a machine moves with it. The cases are
the review's own (tasks/0829/b, findings B1, B2, B3, B16, B19 and the suspected cables, drums and ship's motion): each
was red on the code before. Blender as a Python module.

    ~/venv/bin/python -m pytest -q tests/test_places_height_0834c.py
"""

from __future__ import annotations

import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_presets as P  # noqa: E402
from fresing_render.core import workshop_site as S  # noqa: E402

import test_maker_site as site  # noqa: E402  (its little machine, its hills)

MM = 0.0011                     # what a machine may stand off its floor: 1 mm (a floor is drawn 1 mm over its level)


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


mod = site.mod
MF, MS, MT, MW, OS = (mod(n) for n in ("machine_floor", "maker_site", "maker_terrain", "maker_workshop", "ops_maker_site"))


def low(root) -> float:
    bpy.context.view_layer.update()
    return min((o.matrix_world @ v.co).z for o in root.children_recursive if o.type == "MESH" for v in o.data.vertices)


def scene(at=(0.0, 0.0, 0.0), hills=True):
    """A machine at ``at`` (its feet at that height), hills round the middle."""
    sc = site._scene()
    root = site._machine(sc)
    if hills:
        t = MT.make(sc, 160.0, 160.0, 0.5)
        t.hills(amp=4.0, scale=45.0, seed=4, keep_flat=18.0, centre=(0.0, 0.0))
        MT.update(sc)
    root.location = at
    bpy.context.view_layer.update()
    return sc, root


def drag_to(sc, root, x, y):
    D = mod("ground_drag")
    D.forget()
    d = D.Drag(sc, [root])
    d.put(x, y)
    d.release()
    bpy.context.view_layer.update()


def on_floor(sc, root, bid=None) -> float:
    b = next(b for b in MS.buildings(sc) if root in MS.machines_in(sc, b)) if bid is None else MS.building(sc, bid)
    return low(root) - b.level


# ------------------------------------------------------------------------------------------ B2: every way into a building

def test_a_hall_moved_with_a_machine_that_stands_high():
    sc, root = scene()
    s = MS.add(sc, "store", 40.0, 25.0)
    level = MS.building(sc, s).level
    assert abs(level) > 0.1
    drag_to(sc, root, 40.0, 25.0)
    assert abs(on_floor(sc, root, s)) < MM
    MS.move(sc, s, 1.0, 0.0, 10.0)
    assert MS.building(sc, s).level == pytest.approx(level)
    assert abs(on_floor(sc, root, s)) < MM and MS.problems(sc) == []
    x, y = MS.building(sc, s).middle
    assert abs(site._drawn(sc, x, y) - (level - S.STEP_DOWN)) < 0.02              # the ground under the floor
    with pytest.raises(MS.SiteRefused, match="its floor stays at " + MS._show(level).replace(".", r"\.")):
        MS.set_level(sc, s, 0.0)


def test_the_pad_goes_under_a_machine_dragged_up_the_hill():
    sc, root = scene()
    drag_to(sc, root, 45.0, 30.0)
    z = low(root)
    assert abs(z) > 0.1 and MT.pad_off(sc)
    assert MT.fit_pad(sc) and not MT.pad_off(sc)
    assert low(root) == pytest.approx(z) and MT.pad_settings(sc)["z"] == pytest.approx(z, abs=MM)
    assert abs(site._drawn(sc, 45.0, 30.0) - z) < 2e-3


def test_the_pad_is_not_stretched_to_a_second_machine_on_the_hill():
    sc, root = scene()
    other = site._machine(sc)
    drag_to(sc, other, 45.0, 30.0)
    assert MT.fit_pad(sc)
    st = MT.pad_settings(sc)
    assert st["z"] == pytest.approx(0.0, abs=1e-6) and st["rect"] == pytest.approx((-1.0, -1.0, 1.0, 1.0), abs=1e-4)
    assert abs(low(other) - site._drawn(sc, 45.0, 30.0)) < 0.2 and not MT.pad_off(sc)


def test_a_new_terrain_starts_where_the_machine_stands():
    """A file whose feet lie 0.9 m under its origin: the ground begins there, the Reset brush goes back there."""
    sc, root = scene((0.0, 0.0, -0.9), hills=False)
    t = MT.make(sc, 60.0, 60.0, 0.5)
    assert MT.pad_settings(sc)["z"] == pytest.approx(-0.9, abs=1e-5)
    assert np.allclose(t.h, -0.9, atol=1e-5) and abs(site._drawn(sc, 20.0, 20.0) + 0.9) < 1e-3
    t.dab("raise", 20.0, 20.0, 3.0, 1.0)
    for _ in range(3):
        t.dab("reset", 20.0, 20.0, 3.0, 1.0, hardness=1.0)
    assert float(t.height(20.0, 20.0)) == pytest.approx(-0.9, abs=1e-3)


@pytest.mark.parametrize("z", [0.0, 2.14, -0.9])
def test_a_ready_made_hall_and_an_added_building(z):
    sc, root = scene((3.0, 2.0, z))
    MP = mod("maker_presets")
    MP.use(sc, P.Saved("workshop", "Hall", W.rectangle(26.0, 20.0, eaves=7.0, name="Hall", roof="pitched")))
    b = next(b for b in MS.buildings(sc) if root in MS.machines_in(sc, b))
    assert b.level == pytest.approx(z, abs=1e-5) and abs(low(root) - z) < 1e-6
    sc, root = scene((3.0, 2.0, z))
    s = MS.add(sc, "store", 3.0, 2.0)
    assert MS.building(sc, s).level == pytest.approx(z, abs=1e-5) and root in MS.machines_in(sc, MS.building(sc, s))
    assert abs(site._drawn(sc, 3.0, 2.0) - (z - S.STEP_DOWN)) < 0.02


def test_walls_drawn_round_a_machine_and_a_corner_dragged_past_it():
    from fresing_render.core import workshop_draw as D
    sc, root = scene((3.0, 2.0, 1.5), hills=False)
    ch = D.Chain(W.Workshop(name="Workshop"), [])
    for p in ((-5.0, -5.0), (8.0, -5.0), (8.0, 8.0), (-5.0, 8.0), (-5.0, -5.0)):
        ch.click(p, 0.01)
    MW.apply_chain(sc, ch)
    assert MS.buildings(sc)[0].level == pytest.approx(1.5)
    # a hall beside it; its corners go past the machine: at the release its floor is under it, not while it is dragged
    sc, root = scene((14.0, 2.0, 1.5), hills=False)
    MW.new_from(sc, W.rectangle(10.0, 10.0, eaves=5.0, name="Hall"))
    MC = mod("maker_cranes")
    MS.hold(sc)
    MC.HOLD[0] += 1
    try:
        ws = MW.get(sc)
        for nid in [k for k, (x, _y) in ws.nodes.items() if x > 5.0]:
            MW.move_corner(sc, nid, 20.0, ws.nodes[nid][1])
        assert MS.buildings(sc)[0].level == 0.0
    finally:
        MC.release(sc)
        MS.release(sc)
    assert MS.buildings(sc)[0].level == pytest.approx(1.5)


def test_a_machine_put_into_a_building():
    sc, root = scene((40.0, 25.0, 0.0))
    s = MS.add(sc, "store", -40.0, 25.0)
    MW.place_machine(sc, -40.0, 25.0)
    said = MS.machine_placed(sc)
    assert "'s floor went to" in said and abs(on_floor(sc, root, s)) < MM and abs(low(root)) < 1e-6
    # a second one goes onto the floor the first one stands on
    other = site._machine(sc)
    other.location = (-38.0, 23.0, 0.7)
    bpy.context.view_layer.update()
    assert "It was put down on the Store's floor" in MS.machine_placed(sc, [other])
    assert abs(on_floor(sc, other, s)) < MM and abs(on_floor(sc, root, s)) < MM


def test_put_on_the_floor_knows_a_raised_floor_and_the_ground():
    PL = mod("place")
    sc, root = scene((40.0, 25.0, 9.0))
    PL.put_on_floor(sc, [root])
    want = max(site._drawn(sc, x, y) for x in (39.0, 40.0, 41.0) for y in (24.0, 25.0, 26.0))
    assert abs(low(root) - want) < 0.05
    s = MS.add(sc, "store", -40.0, 25.0)
    PL.move(sc, [root], Matrix.Translation((-80.0, 0.0, 5.0)))
    PL.put_on_floor(sc, [root])
    assert abs(on_floor(sc, root, s)) < MM


# ------------------------------------------------------------------------------------------------ B3: a saved raised hall

def test_a_hall_saved_on_a_hill_comes_down_to_the_machine(tmp_path):
    MP = mod("maker_presets")
    sc, t, _r = site._site()
    b = MS.buildings(sc)[0]
    MS.set_level(sc, b.id, 2.5)
    y = MS.draw_yard(sc, [(-10.0, -30.0), (10.0, -30.0), (10.0, -14.0), (-10.0, -14.0)], "concrete")
    plane = next(q for q in MS.yards(sc) if q["id"] == y)["plane"][0]
    f = MP.save(sc, "Hill hall", str(tmp_path))
    for hills in (False, True):
        sc, root = scene(hills=hills)
        MP.use(sc, P.read(f))
        assert MS.buildings(sc)[0].level == pytest.approx(0.0, abs=1e-6) and abs(on_floor(sc, root)) < MM
        assert MS.yards(sc)[0]["plane"][0] == pytest.approx(plane - 2.5, abs=1e-5)
        assert abs(site._z(MW.objects(sc)["floor r1"])[1] - 0.001) < 1e-5
    # put beside the workshop there: on that one's floor; without a machine and a workshop: as it was saved
    MP.use(sc, P.read(f), how="add", where="beside")
    assert {round(b.level, 6) for b in MS.buildings(sc)} == {0.0}
    sc = site._scene()
    MP.use(sc, P.read(f))
    assert MS.buildings(sc)[0].level == pytest.approx(2.5)


# ------------------------------------------------------------------------------------- an older project, and its problem

def old_project():
    """Saved before 0834c: the hall at 0, the machine hangs 1.98 m over its floor."""
    sc, root = scene((0.0, 0.0, 0.0))
    MW.new_from(sc, W.rectangle(26.0, 20.0, eaves=7.0, name="Hall"))
    ws = MW.copy(sc)
    root.location = (13.0, 10.0, 1.98)
    bpy.context.view_layer.update()
    MF.forget()
    MS.sync(sc)
    return sc, root, MS.buildings(sc)[0].id


def test_an_older_project_keeps_its_floor_and_says_so():
    sc, root, b = old_project()
    MW.set_room(sc, MS.building(sc, b).rooms[0], eaves=8.0)               # work in it goes on as it was
    assert MS.building(sc, b).level == 0.0
    line = [p for p in MS.problems(sc) if "hangs" in p]
    assert len(line) == 1 and "over the Hall's floor" in line[0] and "Fit to the ground" in line[0]
    assert "hangs" in MS.held_words(sc, MS.building(sc, b))
    MS.pick(sc, MS.building(sc, b).stamp_id)
    assert OS.FRESING_OT_site_fit.poll(bpy.context)
    MS.fit(sc, b)
    assert abs(on_floor(sc, root, b)) < MM and not [p for p in MS.problems(sc) if "hangs" in p]
    assert not OS.FRESING_OT_site_fit.poll(bpy.context)


def test_a_redraw_never_measures_twice():
    sc, root, b = old_project()
    MS.problems(sc)
    n = MF.MEASURED[0]
    for _ in range(20):
        MS._KEPT["problems_key"] = None
        MS.problems(sc)
        MS.held_words(sc, MS.building(sc, b))
        MT.pad_off(sc)
    assert MF.MEASURED[0] == n


# --------------------------------------------------------------------------------------- the height a machine stands on

def test_the_lowest_point_is_the_shown_parts_as_they_stand():
    sc, root = scene((0.0, 0.0, 0.5), hills=False)
    build = mod("build")
    foot = root.children[0].copy()
    foot.data = foot.data.copy()
    sc.collection.objects.link(foot)
    foot.location = (0.0, 0.0, -1.0)
    foot.rotation_euler = (math.radians(30.0), math.radians(20.0), 0.0)      # its box reaches lower than its points
    mod("panel_cache").drop()
    bpy.context.view_layer.update()
    want = min((foot.matrix_world @ v.co).z for v in foot.data.vertices)
    assert MF.heights(sc)[root.name] == pytest.approx(want, abs=1e-5)
    foot.hide_set(True)
    assert MF.heights(sc)[root.name] == pytest.approx(0.5, abs=1e-6)
    foot.hide_set(False)
    foot[build.PROP_EXCLUDED] = True
    assert MF.heights(sc)[root.name] == pytest.approx(0.5, abs=1e-6)
    assert MF.level_for([1.0, 0.2], 1.0005) == 1.0005 and MF.level_for([1.0, 0.2], 0.9) == 0.2 and MF.level_for([], 3.0) == 3.0


# ---------------------------------------------------------------------------------------------- B19: inside another one

def test_a_building_moved_into_another_one_says_so():
    sc, _root = scene((60.0, 60.0, 0.0))
    MS.add(sc, "hall", 0.0, 0.0)
    s = MS.add(sc, "store", 30.0, 0.0)
    was = MW.state(sc).workshop
    with pytest.raises(MS.SiteRefused, match="The Store cannot stand inside the Hall"):
        MS.move(sc, s, -30.0, 0.0)
    assert MW.state(sc).workshop == was
    big = next(b.id for b in MS.buildings(sc) if b.name == "Hall")
    with pytest.raises(MS.SiteRefused, match="The Hall cannot stand over the Store"):
        MS.move(sc, big, 30.0, 0.0)
    assert MW.state(sc).workshop == was and len(MS.buildings(sc)) == 2


def test_a_refused_move_leaves_the_machine_and_its_building():
    sc, root = scene()
    h = MS.add(sc, "store", 0.0, 0.0)
    MS.add(sc, "hall", 40.0, 0.0)
    m, was = root.matrix_world.copy(), MW.state(sc).workshop
    with pytest.raises(MS.SiteRefused, match="inside the Hall"):
        MS.move(sc, h, 40.0, 0.0)
    assert np.allclose(root.matrix_world, m, atol=1e-6) and MW.state(sc).workshop == was


# --------------------------------------------------------------------------------- the clicks in a hall with a raised floor

def test_a_click_lands_on_the_raised_floor():
    sc, _root = scene((60.0, 60.0, 0.0), hills=False)
    ws = W.rectangle(20.0, 20.0, eaves=6.0, name="Hall")
    ws.rooms[0].level = 3.0
    MW.new_from(sc, ws)
    eye, at = Vector((10.0, -30.0, 25.0)), Vector((10.0, 12.0, 3.0))
    d = (at - eye).normalized()
    p = MF.on_ray(sc, eye, d)
    assert p == pytest.approx((10.0, 12.0, 3.0), abs=1e-4)
    p = MF.on_ray(sc, eye, d, level=0.0)                          # a drag that began on the ground stays on it
    assert p[2] == 0.0 and p[1] > 16.0
    d = (Vector((10.0, -12.0, 0.0)) - eye).normalized()           # beside the hall: the ground
    assert MF.on_ray(sc, eye, d) == pytest.approx((10.0, -12.0, 0.0), abs=1e-4)
    assert MF.on_ray(sc, eye, Vector((0.0, 1.0, 0.0))) is None
    assert MF.level_at(sc, 10.0, -0.5, MF.NEAR) == 3.0 and MF.level_at(sc, 10.0, -0.5) is None
    DR = mod("maker_workshop_draw")
    assert DR._z(sc, (10.0, 10.0)) == pytest.approx(3.0 + DR.Z) and DR._z(sc, (10.0, -9.0)) == pytest.approx(DR.Z)
    MWI = mod("maker_window")
    assert MWI._floor_z(sc, (10.0, 10.0)) == 3.0


# ------------------------------------------------------------------------ item 2: what follows a machine, a built animation

def _cloud(ob) -> np.ndarray:
    """The points of what is drawn, in the world."""
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    M = np.array(ev.matrix_world)
    ev.to_mesh_clear()
    return co.reshape(-1, 3).astype(float) @ M[:3, :3].T + M[:3, 3]


def _follows(sc, soft, bid, dx, dy, turn, film=None):
    """The hall moved: every soft thing drawn where the move brings it. The largest distance, mm. ``film`` builds an
    animation between: the move takes it off, and the shapes are those from before it."""
    was = {n: _cloud(bpy.data.objects[n]) for n in soft}
    was = {n: p for n, p in was.items() if len(p)}                       # (a CAD coil its spool draws instead: empty)
    assert len(was) >= 2
    D = np.array(MS._turned_move(MS.building(sc, bid).middle, dx, dy, turn))
    if film is not None:
        film()
    MS.move(sc, bid, dx, dy, turn)
    assert not mod("animation").has_keys(sc)
    bpy.context.view_layer.update()
    worst = 0.0
    for n, p in was.items():
        q = _cloud(bpy.data.objects[n])
        assert len(q) == len(p) > 0, n
        want = p @ D[:3, :3].T + D[:3, 3]
        worst = max(worst, float(np.abs(q - want).max()) * 1000)
    return worst


def test_hoses_go_with_the_hall_and_the_page_says_the_animation_went(tmp_path):
    import test_flex as T
    flex, animation = mod("flex"), mod("animation")
    sc = T.load(str(tmp_path), T.HOSES_A)
    mod("workspaces").use_all(sc)
    flex.set_up_test_hoses(sc)
    T.update()
    b = MS.add(sc, "hall", 0.0, 0.0)
    T.built(sc, (("Luff", 0.0, 1.0, math.radians(18)), ("Slide", 0.0, 1.0, 0.3)))
    sc.frame_set(1)
    T.update()
    before = MW.state(sc).pick
    with MF.film(sc) as film:
        MS.move(sc, b, 5.0, 3.0, 30.0)
    T.update()
    assert film.words == MF.FILM_OFF and not animation.has_keys(sc) and MW.state(sc).pick == before
    assert mod("tour").flex_errors(sc)[0] < 5e-4                          # (6.2 m before)
    root = MW.machine_roots(sc)[0]
    assert abs(on_floor(sc, root)) < MM
    # the page: adding, moving and removing a building say it (B16)
    T.built(sc, (("Luff", 0.0, 1.0, math.radians(18)),))
    MS.pick(sc, MS.building(sc, b).stamp_id)
    sc.fresing.maker.site_x = sc.fresing.maker.site_x + 2.0
    assert OS.said(sc)[0].startswith(MF.FILM_OFF)
    s = MS.add(sc, "store", 60.0, 0.0)
    T.built(sc, (("Luff", 0.0, 1.0, math.radians(18)),))
    MS.pick(sc, MS.building(sc, s).stamp_id)
    assert bpy.ops.fresing.site_remove() == {"FINISHED"} and not animation.has_keys(sc)
    assert OS.said(sc)[0] == f"{MF.FILM_OFF}. Store was removed"
    T.built(sc, (("Luff", 0.0, 1.0, math.radians(18)),))
    assert OS.said(sc)[0] == f"{MF.FILM_OFF}. Store was removed" or OS.said(sc)[0] == ""
    # Make the workshop (Simple): its doors end the film too
    SI = mod("maker_simple")
    assert bpy.ops.fresing.ws_make() == {"FINISHED"} and not animation.has_keys(sc)
    assert SI.SAID["line"].startswith(MF.FILM_OFF + ". ")
    assert abs(on_floor(sc, root)) < MM
    with MF.film(sc) as film:
        MS.pick(sc, "")
    assert film.words == "" and film.add("x") == "x"


@pytest.mark.parametrize("built", [False, True])
@pytest.mark.parametrize("ship", [False, True])
def test_a_cable_and_its_drum_go_with_the_hall(ship, built, tmp_path):
    sc = _spool_scene(str(tmp_path))
    lo, hi = _box(sc)
    if ship:
        VM = mod("vessel_motion")
        sc.fresing.vessel.enabled = True
        VM.sync(sc)
        bpy.context.view_layer.update()
    b = MS.add(sc, "hall", (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2)
    root = MW.machine_roots(sc)[0]
    assert root in MS.machines_in(sc, MS.building(sc, b))
    with mod("vessel_motion").at_rest(sc):
        assert abs(MF.heights(sc)[root.name] - MS.building(sc, b).level) < MM
    def film():
        from fresing_render.blender import animation, paths
        a = sc.fresing.animations.add()
        a.name = "Pay out"
        k = a.blocks.add()
        k.kind, k.joint, k.start, k.duration, k.to_value = "JOINT", paths.active(sc).joint, 0.0, 1.0, 4.0
        animation.bake(sc, a)
        sc.frame_set(12)
        assert animation.has_keys(sc)

    soft = [o.name for o in sc.objects if o.type == "MESH" and any(m.type == "NODES" and m.name.startswith(
        ("FR cable", "FR spool")) for m in o.modifiers) and o.visible_get()]
    assert soft
    with mod("vessel_motion").at_rest(sc):
        worst = _follows(sc, soft, b, 5.0, 3.0, 30.0, film if built else None)
    assert worst < 2.0, f"{worst:.1f} mm"


def _spool_scene(folder):
    from fresing_render.blender import spool
    import test_spool as T
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = folder
    mod("workspaces").use_all(sc)
    assert bpy.ops.fresing.import_step(filepath=T.MODEL, quality="draft") == {"FINISHED"}
    spool.set_up_test_model(sc)
    MS.forget()
    MT.forget()
    bpy.context.view_layer.update()
    return sc


def _box(sc):
    PL = mod("place")
    return PL.bounds_many(sc, [MW.machine_roots(sc)[0]])[0]


# ------------------------------------------------------------------------------------- put down with a film; on something

def test_put_on_the_floor_takes_the_film_off_only_when_it_moves():
    import test_places_height_break_0834c as B
    sc, (m,) = B.new_scene(("leg",))
    b = MS.add(sc, "hall", 0.0, 0.0)
    PL, AN = mod("place"), mod("animation")
    B.film(sc, 12)
    assert PL.put_on_floor(sc, [m]) == 0.0 and AN.has_keys(sc)                 # it stands there: the film stays
    AN.clear_keys(sc)
    PL.move(sc, [m], Matrix.Translation((0.0, 0.0, 0.7)))
    B.film(sc, 12)
    assert PL.put_on_floor(sc, [m]) == pytest.approx(-0.7, abs=1e-5) and not AN.has_keys(sc)
    assert abs(low(m) - MS.building(sc, b).level) < MM


def test_no_floor_goes_up_to_a_machine_on_a_roof_or_a_load_over_another():
    import test_places_height_break_0834c as B
    sc, (m,) = B.new_scene(("plain",), hills=0)
    s = MS.add(sc, "shed", -30.0, 0.0)
    mod("place").move(sc, [m], Matrix.Translation((-30.0, 0.0, 6.0)))            # over the roof, then dragged there
    B.drag(sc, m, -30.0, 0.2)
    assert low(m) > 2.0 and MF.on_a_thing(m)
    assert MF.off_floor(sc, MS.building(sc, s)) == 0.0 and not [p for p in MS.problems(sc) if "hangs" in p]
    MW.set_room(sc, MS.building(sc, s).rooms[0], eaves=2.7)
    assert MS.building(sc, s).level == 0.0
    # a load hangs over the machine on purpose; beside it, it is said with what to do
    sc, (a, b) = B.new_scene(("plain", "plain"), hills=0)
    h = MS.add(sc, "hall", 0.0, 0.0)
    b.location = (0.3, 0.2, 3.0)
    bpy.context.view_layer.update()
    MF.forget()
    assert MF.others_off(sc, MS.building(sc, h)) == [] and MS.problems(sc) == []
    b.location = (6.0, 0.0, 3.0)
    bpy.context.view_layer.update()
    MF.forget()
    line = [p for p in MS.problems(sc) if "hangs" in p]
    assert len(line) == 1 and "Put on the floor" in line[0] and "3.00 m over the Hall's floor" in line[0]


def test_the_heights_before_a_build_are_there_in_an_opened_project(tmp_path):
    import test_places_height_break_0834c as B
    sc, (m,) = B.new_scene(("leg",), hills=0)
    B.film(sc, 1)
    f = str(tmp_path / "film é.blend")
    bpy.ops.wm.save_as_mainfile(filepath=f)
    bpy.ops.wm.open_mainfile(filepath=f)
    MF.forget()
    sc = bpy.context.scene
    m = MW.machine_roots(sc)[0]
    sc.frame_set(20)
    assert mod("animation").has_keys(sc) and MF.heights(sc)[m.name] == pytest.approx(0.0, abs=1e-5)
