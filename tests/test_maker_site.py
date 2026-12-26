"""Task 0630b: the buildings and yards on the terrain (blender/maker_site.py), the Outdoor tab's Buildings step
(ops_maker_site.py, ui_maker_site.py) and taking hold of a building in the view (maker_site_view.py), driven with
made-up events. The real app's mouse: ``tools/ui_test_maker_site.py``. Blender as a Python module.

    ~/venv/bin/python -m pytest -q tests/test_maker_site.py
"""

from __future__ import annotations

import math
from types import SimpleNamespace

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import site_move as M  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_site as S  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def mod(name):
    import importlib
    return importlib.import_module("fresing_render.blender." + name)


MS = mod("maker_site")
MT = mod("maker_terrain")
MW = mod("maker_workshop")
OS = mod("ops_maker_site")
V = mod("maker_site_view")


def _scene():
    bpy.ops.wm.read_homefile(use_empty=True)
    mod("workspaces").use_all(bpy.context.scene)
    MT.forget()
    MS.forget()
    mod("panel_cache").drop()
    OS.SAID.update(text="", bad=False, ws=None)
    V.STATE.update(hover="", hold=None, mine="", mouse=(0, 0))
    return bpy.context.scene


def _machine(sc, size=2.0):
    """A model's root with one box: "the machine"."""
    build = mod("build")
    root = bpy.data.objects.new("Machine", None)
    sc.collection.objects.link(root)
    me = bpy.data.meshes.new("box")
    h = size / 2
    me.from_pydata([(x, y, z) for x in (-h, h) for y in (-h, h) for z in (0, size)], [],
                   [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    ob = bpy.data.objects.new("Box", me)
    sc.collection.objects.link(ob)
    ob.parent = root
    root[build.PROP_ROOT] = True
    ob[build.PROP_KIND] = "part"
    mod("panel_cache").drop()
    return root


def _site(machine=False):
    """Hills with a hall on the pad at the middle; ``machine`` stands in it."""
    sc = _scene()
    root = _machine(sc) if machine else None
    t = MT.make(sc, 160.0, 160.0, 0.5)
    t.hills(amp=4.0, scale=45.0, seed=4, keep_flat=18.0, centre=(0.0, 0.0))
    MT.update(sc)
    ws = W.rectangle(26.0, 20.0, eaves=7.0, name="Hall")
    S.move_building(ws, S.buildings(ws)[0], -13.0, -10.0)          # (a rectangle starts at its corner)
    MW.new_from(sc, ws)
    return sc, t, root


def _z(ob):
    """The lowest and highest world height of a part's points."""
    co = np.empty(len(ob.data.vertices) * 3, np.float32)
    ob.data.vertices.foreach_get("co", co)
    z = co.reshape(-1, 3)[:, 2] + ob.location.z
    return float(z.min()), float(z.max())


def _drawn(sc, x, y):
    """The ground's height in the tiles' MESHES (what is drawn), nearest point."""
    best = None
    for ob in MT.collection(sc).all_objects:
        if ob.type != "MESH" or not len(ob.data.vertices):
            continue
        co = np.empty(len(ob.data.vertices) * 3, np.float32)
        ob.data.vertices.foreach_get("co", co)
        P = co.reshape(-1, 3) + np.array(ob.matrix_world.translation, np.float32)
        d = np.hypot(P[:, 0] - x, P[:, 1] - y)
        i = int(d.argmin())
        if best is None or d[i] < best[0]:
            best = (float(d[i]), float(P[i, 2]))
    return best[1]


# --------------------------------------------------------------------------------------------------------------------
# the ground follows the walls

def test_the_hall_puts_its_ground_down_and_the_drawn_tiles_follow():
    sc, t, _r = _site()
    b = MS.buildings(sc)[0]
    assert [s.id for s in t.stamps if s.KIND == "building"] == [b.stamp_id]
    MS.set_level(sc, b.id, 1.5)
    assert MS.buildings(sc)[0].level == pytest.approx(1.5)
    assert float(t.height(0.0, 0.0)) == pytest.approx(1.5 - S.STEP_DOWN, abs=1e-3)
    assert _drawn(sc, 0.0, 0.0) == pytest.approx(1.5 - S.STEP_DOWN, abs=2e-3)      # the mesh, not only the numbers


def test_a_terrain_made_after_the_workshop_gets_its_buildings():
    sc = _scene()
    MW.new_from(sc, W.rectangle(12.0, 8.0, name="Hall"))
    assert MS.sync(sc) == {}                               # no terrain: nothing to do
    t = MT.make(sc, 120.0, 120.0, 0.5)
    assert any(s.KIND == "building" for s in t.stamps)


def test_removing_the_workshop_gives_the_ground_back():
    sc, t, _r = _site()
    before = float(t._bilinear(t.base, np.array([12.0]), np.array([9.0]))[0])
    MW.remove(sc)
    assert not any(s.KIND == "building" for s in t.stamps)
    assert float(t.height(12.0, 9.0)) == pytest.approx(before, abs=1e-3)


def test_add_fits_the_floor_names_it_and_picks_it():
    sc, t, _r = _site()
    bid = MS.add(sc, "store", 48.0, 30.0, 25.0)
    b = MS.building(sc, bid)
    assert b.name == "Store" and MS.picked(sc) == ("bld", b)
    assert b.middle == pytest.approx((48.0, 30.0), abs=0.01)
    f = S.fit_level(t, b, own=b.stamp_id)
    assert b.level == pytest.approx(f.level, abs=0.02) and abs(f.cut - f.fill) < 0.25 * max(f.cut, f.fill, 20.0)
    bid2 = MS.add(sc, "store", -50.0, 30.0)
    assert MS.building(sc, bid2).name == "Store 2"
    assert len(MS.buildings(sc)) == 3
    # its walls stand on its floor
    walls = [ob for n, ob in MW.objects(sc).items() if n.startswith("wall") and ob.data and any(
        n.endswith(w) for w in b.walls)]
    assert walls and min(_z(o)[0] for o in walls) >= b.level - 0.7


def test_add_without_a_workshop_or_terrain():
    sc = _scene()
    bid = MS.add(sc, "shed", 3.0, 4.0)
    assert MS.building(sc, bid).level == 0.0
    MS.remove(sc, bid)
    assert not MW.has_workshop(sc)


def test_a_building_on_another_is_said_not_refused():
    sc, t, _r = _site()
    MS.add(sc, "store", 13.0, 0.0)
    assert len(MS.buildings(sc)) == 2
    assert "The Store stands on the Hall." in MS.problems(sc)


def test_move_takes_walls_and_ground_along_and_back():
    sc, t, _r = _site()
    bid = MS.add(sc, "store", 48.0, 30.0)
    free = float(t._bilinear(t.base, np.array([48.0]), np.array([30.0]))[0])
    MS.move(sc, bid, -90.0, 6.0, 30.0)
    b = MS.picked(sc)[1]
    assert b.middle == pytest.approx((-42.0, 36.0), abs=0.01)
    assert _drawn(sc, -42.0, 36.0) == pytest.approx(b.level - S.STEP_DOWN, abs=3e-3)
    assert _drawn(sc, 48.0, 30.0) == pytest.approx(free, abs=3e-3)          # the old place is the hill again
    MS.place(sc, b.id, x=48.0, y=30.0, turn=0.0)
    b = MS.picked(sc)[1]
    assert b.middle == pytest.approx((48.0, 30.0), abs=0.01) and abs(MS.direction(b)) < 0.01


def test_remove_one_building_keeps_the_others():
    sc, t, _r = _site()
    bid = MS.add(sc, "office", 50.0, 0.0)
    assert MS.remove(sc, bid) == "Office"
    assert [b.name for b in MS.buildings(sc)] == ["Hall"] and sc.fresing.maker.site_pick == ""
    assert len([s for s in t.stamps if s.KIND == "building"]) == 1


def test_an_overhead_crane_goes_along_with_its_building_and_leaves_with_it():
    """Task 0623d's crane is a model too: it is no machine (the floor is fitted), and it is moved once, not twice."""
    MC, OC = mod("maker_cranes"), mod("ops_maker_cranes")
    sc, t, _r = _site()
    bid = MS.add(sc, "hall", 48.0, 30.0)
    cid = OC.add_by_size(sc, MS.building(sc, bid).rooms[0])

    def seen():
        bpy.context.view_layer.update()
        b = MS.building(sc, bid)
        at = MC.roots(sc)[cid].matrix_world.translation
        d = np.radians(MS.direction(b))
        x, y = at.x - b.middle[0], at.y - b.middle[1]
        return (x * np.cos(d) + y * np.sin(d), -x * np.sin(d) + y * np.cos(d), at.z - b.level), b
    rel, b = seen()
    assert not MS.machines_in(sc, b)
    for step in ((-90.0, 6.0, 0.0), (4.0, 5.0, 90.0)):
        MS.move(sc, bid, *step)
        now, b = seen()
        assert now == pytest.approx(rel, abs=0.01), step
        assert abs(b.level) > 0.01                       # fitted to the ground, not kept at 0 as a machine's is
    MS.remove(sc, bid)
    assert not MC.roots(sc) and not MW.get(sc).cranes


# --------------------------------------------------------------------------------------------------------------------
# the machine's building

def test_the_machines_building_stays_at_zero():
    sc, t, root = _site(machine=True)
    b = MS.buildings(sc)[0]
    assert MS.machine_buildings(sc) == {b.id}
    for call in (lambda: MS.set_level(sc, b.id, 1.0), lambda: MS.fit(sc, b.id)):
        with pytest.raises(MS.ERRORS, match="machine stands in the Hall"):
            call()
    assert MS.buildings(sc)[0].level == 0.0
    st = t.stamp(b.stamp_id)
    assert st.over_pad and float(t.height(0.0, 0.0)) == pytest.approx(-S.STEP_DOWN, abs=1e-3)


def test_the_machine_moves_with_its_building():
    sc, t, root = _site(machine=True)
    b = MS.buildings(sc)[0]
    MS.move(sc, b.id, 30.0, 10.0, 90.0)
    bpy.context.view_layer.update()
    assert tuple(root.matrix_world.translation) == pytest.approx((30.0, 10.0, 0.0), abs=1e-3)
    b = MS.buildings(sc)[0]
    assert b.middle == pytest.approx((30.0, 10.0), abs=0.01) and b.level == 0.0
    assert MS.machine_buildings(sc) == {b.id}
    assert not MT.pad_off(sc)                               # its pad came along
    assert float(t.height(30.0, 10.0)) == pytest.approx(-S.STEP_DOWN, abs=1e-3)


def test_a_refused_move_puts_the_machine_back():
    sc, t, root = _site(machine=True)
    MS.add(sc, "store", 60.0, 0.0)
    b = MS.building(sc, next(iter(MS.machine_buildings(sc))))
    before = sc.fresing.maker.workshop
    try:
        MS.move(sc, b.id, 60.0 - 13.0, 0.0)                 # its wall through the store
    except MS.ERRORS:
        bpy.context.view_layer.update()
        assert tuple(root.matrix_world.translation) == pytest.approx((0.0, 0.0, 0.0), abs=1e-6)
        assert sc.fresing.maker.workshop == before
    else:                                                   # allowed (it stands on it): then it is said
        assert MS.problems(sc)


def test_a_machine_placed_in_a_raised_building_takes_its_level_away():
    sc, t, root = _site(machine=True)
    root.location = (0.0, 60.0, 0.0)
    bpy.context.view_layer.update()
    b = MS.buildings(sc)[0]
    MS.set_level(sc, b.id, 1.2)
    root.location = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    assert "machine stands in it" in MS.machine_placed(sc)
    assert MS.buildings(sc)[0].level == 0.0 and t.stamp(b.stamp_id).over_pad


# --------------------------------------------------------------------------------------------------------------------
# yards

def _yard(sc):
    """A yard along the hall's front (its door side), 14 m deep."""
    return MS.draw_yard(sc, [(-10.0, -26.0), (10.0, -26.0), (10.0, -11.5), (-10.0, -11.5)])


def test_a_yard_is_asphalt_with_a_look_and_lies_on_the_ground():
    sc, t, _r = _site()
    yid = _yard(sc)
    y = MS.picked(sc)[1]
    assert y["id"] == yid and y["surface"] == "asphalt" and MS.yard_name(y).startswith("Yard ")
    ob = MW.objects(sc)[f"yard {yid}"]
    mat = ob.material_slots[ob.data.polygons[0].material_index].material
    assert mat is not None and "asphalt" in (mat.name + str(dict(mat.items()))).lower()      # no white slab (F1)
    MS.set_surface(sc, yid, "gravel")
    assert f"yard {yid}" not in MW.objects(sc)               # gravel is painted, no slab
    MS.set_surface(sc, yid, "concrete")
    assert f"yard {yid}" in MW.objects(sc)
    assert MS.fit_yard(sc, yid)
    MS.remove_yard(sc, yid)
    assert not MS.yards(sc) and f"yard {yid}" not in MW.objects(sc)


def test_the_hall_s_flat_ground_never_comes_through_the_yard():
    """Seen in the first picture: 12 cm of grass over the asphalt along the hall."""
    sc, t, _r = _site(machine=True)
    _yard(sc)
    c, gx, gy = MS.yards(sc)[0]["plane"]
    X, Y = np.meshgrid(np.arange(-9.8, 9.9, 0.25), np.arange(-25.8, -11.6, 0.25))
    assert float((t.height(X, Y) - (c + gx * X + gy * Y)).max()) <= 0.001
    assert float(t.height(0.0, 0.0)) == pytest.approx(-S.STEP_DOWN, abs=1e-3)       # inside the hall: as before


def test_a_camera_sees_across_the_whole_ground():
    """Found in the first picture: a camera fitted to a small machine cut the office off at 100 m."""
    from fresing_render.blender import cameras
    sc = _scene()
    _machine(sc)
    before = cameras.add_camera(sc, "HIGH", 35.0, "before")
    assert before.data.clip_end < 300.0
    t = MT.make(sc, 160.0, 160.0, 0.5)
    after = cameras.add_camera(sc, "HIGH", 35.0, "after")
    x0, y0, x1, y1 = t.rect
    assert min(before.data.clip_end, after.data.clip_end) >= 2.0 * math.hypot(x1 - x0, y1 - y0) - 1.0
    was = before.data.clip_end
    MT.grow(sc, 40.0)
    assert before.data.clip_end > was


def test_no_grass_grows_through_an_apron():
    """The grass follows the ground kinds: under an apron, along the wall and in the yard there is none of it."""
    from fresing_render.core import scatter
    sc, t, _r = _site()
    _yard(sc)
    P = []
    for b in MS.buildings(sc):
        for a in S.aprons(b):
            for s in np.linspace(0.05, a.depth - 0.5, 12):
                for side in np.linspace(0.5 - a.half_w, a.half_w - 0.5, 9):
                    P.append((a.origin[0] + a.out[0] * s - a.out[1] * side, a.origin[1] + a.out[1] * s + a.out[0] * side))
    n = len(P)
    P += [(x, -10.0 - 0.5) for x in np.linspace(-12.0, 12.0, 60)]
    P = np.array(P)
    got = scatter.grows_on(t, scatter.KINDS["grass"], P[:, 0], P[:, 1])
    assert float(got[:n].max()) <= 0.01 and float(got[n:].max()) <= 0.06          # (the gravel strip grows 0.05)
    assert float(scatter.grows_on(t, scatter.KINDS["grass"], np.array([40.0]), np.array([-30.0]))[0]) > 0.9


def test_a_yard_needs_a_terrain():
    sc = _scene()
    with pytest.raises(MS.ERRORS, match="Make the terrain first"):
        MS.draw_yard(sc, [(0, 0), (5, 0), (5, 5)])


# --------------------------------------------------------------------------------------------------------------------
# doors and cranes in a raised building; a saved project

def test_a_crane_in_a_raised_building_goes_up_with_its_floor():
    MC, WC = mod("maker_cranes"), mod("workshop_crane")
    sc, t, _r = _site()
    ws = W.rectangle(30.0, 18.0, eaves=8.0, roof="pitched", pitch=8, name="Hall")
    ws.rooms[0].columns = "walls"
    S.move_building(ws, S.buildings(ws)[0], -15.0, -9.0)
    MW.new_from(sc, ws)
    b = MS.buildings(sc)[0]
    MC.add(sc, b.rooms[0], capacity_t=10, girders=2)

    def lowest_rail():
        bpy.context.view_layer.update()
        c = WC.crane_of(MC.roots(sc)["k1"])
        objs = [o for k, o in WC.objects(MC.roots(sc)["k1"]).items() if o.type == "MESH" and len(o.data.vertices)]
        return c, min(min((o.matrix_world @ v.co).z for v in o.data.vertices) for o in objs)
    c0, low0 = lowest_rail()
    MS.set_level(sc, b.id, b.level + 1.0)
    c1, low1 = lowest_rail()
    assert low1 - low0 == pytest.approx(1.0, abs=0.02)
    pick, place, _said = MC.lift_points(sc, "k1")
    assert pick.z == pytest.approx(b.level + 1.0) and place.z == pytest.approx(b.level + 1.0)


def test_a_door_in_a_raised_building_stands_on_its_floor():
    sc, t, _r = _site()
    bid = MS.add(sc, "store", 48.0, 30.0)
    b = MS.building(sc, bid)
    MS.set_level(sc, bid, b.level + 1.0)
    b = MS.building(sc, bid)
    bpy.context.view_layer.update()
    lows = []
    for ob in sc.objects:
        if ob.type == "MESH" and ob.data.vertices and ob.get("fr_ws_part") is None and "door" in (
                ob.name + (ob.parent.name if ob.parent else "")).lower():
            P = np.array([tuple(ob.matrix_world @ v.co) for v in ob.data.vertices])
            if math.hypot(P[:, 0].mean() - 48.0, P[:, 1].mean() - 30.0) < 12.0:
                lows.append(float(P[:, 2].min()))
    assert lows and min(lows) == pytest.approx(b.level, abs=0.06)


def test_a_saved_project_reads_its_building_stamp(tmp_path):
    sc, t, _r = _site()
    MS.add(sc, "store", 48.0, 30.0)
    want = [(s.id, float(t.height(48.0, 30.0))) for s in t.stamps if s.KIND == "building"]
    path = str(tmp_path / "site.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, check_existing=False)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    t = MT.current(sc)
    assert t is not None, MT.problem(sc)
    got = [(s.id, float(t.height(48.0, 30.0))) for s in t.stamps if s.KIND == "building"]
    assert [g[0] for g in got] == [w[0] for w in want]
    assert got[0][1] == pytest.approx(want[0][1], abs=2e-3)


# --------------------------------------------------------------------------------------------------------------------
# the page

def _draw(sc, mode="MORE"):
    from test_maker_water_step import _Layout
    sc.fresing.maker.mode = mode
    out, errors = [], []
    ctx = SimpleNamespace(scene=sc, region=None, preferences=bpy.context.preferences)
    mod("ui_maker_outdoor").draw(_Layout(out, errors), ctx)
    assert not errors, errors
    return out


@pytest.mark.parametrize("mode", ["SIMPLE", "MORE"])
def test_the_page_draws_the_buildings_step(mode):
    sc, t, _r = _site()
    out = _draw(sc, mode)
    text = " | ".join(out)
    assert "Buildings – a later update" not in text and "Hall · floor at" in text
    MS.add(sc, "store", 48.0, 30.0)
    out = _draw(sc, mode)
    assert ("op:site_fit" in out) == (mode == "MORE") and ("op:yard_draw" in out) == (mode == "MORE")
    n = len(out)
    OS.say(sc, "something went wrong", bad=True)
    assert len(_draw(sc, mode)) == n                         # the panel stays still


def test_the_fields_change_the_picked_building_and_a_refusal_is_said():
    sc, t, root = _site(machine=True)
    mk = sc.fresing.maker
    MS.pick(sc, MS.buildings(sc)[0].stamp_id)
    mk.site_level = 1.0
    assert mk.site_level == 0.0 and OS.said(sc)[1] and "machine" in OS.said(sc)[0]
    MS.add(sc, "store", 48.0, 30.0)
    mk.site_level = 2.0
    assert MS.picked(sc)[1].level == pytest.approx(2.0)
    mk.site_x = 50.0
    assert MS.picked(sc)[1].middle[0] == pytest.approx(50.0, abs=0.01)
    mk.site_turn = math.radians(30.0)
    assert MS.direction(MS.picked(sc)[1]) == pytest.approx(30.0, abs=0.05)
    _yard(sc)
    mk.site_surface = "CONCRETE"
    assert MS.picked(sc)[1]["surface"] == "concrete"


def test_the_buttons():
    sc, t, _r = _site()
    bid = MS.add(sc, "store", 48.0, 30.0)
    assert bpy.ops.fresing.site_turn(degrees=15.0) == {"FINISHED"}
    assert bpy.ops.fresing.site_fit() == {"FINISHED"} and "m³" in OS.said(sc)[0]
    assert bpy.ops.fresing.site_edit() == {"FINISHED"}
    assert sc.fresing.maker.tab == "WORKSHOP" and sc.fresing.maker.pick.startswith("room ")
    assert bpy.ops.fresing.site_remove() == {"FINISHED"} and MS.building(sc, bid) is None
    for op in ("site_pick", "site_fit", "site_turn", "site_edit", "site_remove", "site_add", "yard_draw"):
        assert len(getattr(bpy.ops.fresing, op).get_rna_type().description) > 30, op


# --------------------------------------------------------------------------------------------------------------------
# the drag

class _Ev(SimpleNamespace):
    def __init__(self, type, value="PRESS", x=0, y=0, ctrl=False, shift=False, uni=""):
        super().__init__(type=type, value=value, ctrl=ctrl, shift=shift, alt=False, oskey=False, mouse_x=x, mouse_y=y,
                         unicode=uni)


@pytest.fixture
def view(monkeypatch):
    """A view straight from above, 10 pixels a metre: pixel (x, y) = metres * 10. The timer: at once."""
    monkeypatch.setattr(V, "_spot", lambda ev, area: (None, None, ev.mouse_x, ev.mouse_y))
    monkeypatch.setattr(V, "_ray", lambda s: ((s[2] / 10.0, s[3] / 10.0, 100.0), (0.0, 0.0, -1.0)))
    monkeypatch.setattr(V, "metres_per_px", lambda area, p: 0.1)
    monkeypatch.setattr(V, "_pixel", lambda area, p: __import__("mathutils").Vector((p[0] * 10.0, p[1] * 10.0)))
    monkeypatch.setattr(V, "start_timer", lambda op, ctx: None)
    monkeypatch.setattr(V, "stop_timer", lambda op: None)
    steps = []
    monkeypatch.setattr(mod("ops_panels"), "undo_step", lambda m: steps.append(m))
    return steps


def test_press_drag_release_moves_once_and_nothing_before(view):
    sc, t, _r = _site()
    bid = MS.add(sc, "store", 48.0, 30.0)
    before, version = sc.fresing.maker.workshop, t.version
    h = V.hold_at(sc, _Ev("LEFTMOUSE", x=480, y=300), None)
    assert h.b.id == bid and h.mode == "move"
    ctx = SimpleNamespace(scene=sc)
    for k in range(1, 40):
        assert h.event(None, ctx, _Ev("MOUSEMOVE", "NOTHING", x=480 - 2 * k, y=300 + 3 * k, ctrl=True), None) == "run"
    assert sc.fresing.maker.workshop == before and t.version == version         # nothing of the scene yet
    assert h.placed.dx == pytest.approx(-7.8, abs=0.01) and h.placed.dy == pytest.approx(11.7, abs=0.01)
    assert h.event(None, ctx, _Ev("LEFTMOUSE", "RELEASE"), None) == "run" and h.busy     # "Putting the Store down …"
    assert view == []
    assert h.event(None, ctx, _Ev("TIMER", "NOTHING"), None) == "put"
    assert view == ["Move the Store"]
    assert MS.picked(sc)[1].middle == pytest.approx((40.2, 41.7), abs=0.02)


def test_a_press_without_a_move_is_a_click_and_esc_puts_back(view):
    sc, t, _r = _site()
    MS.add(sc, "store", 48.0, 30.0)
    ctx = SimpleNamespace(scene=sc)
    before = sc.fresing.maker.workshop
    h = V.hold_at(sc, _Ev("LEFTMOUSE", x=480, y=300), None)
    assert h.event(None, ctx, _Ev("MOUSEMOVE", "NOTHING", x=482, y=301), None) == "run"
    assert h.event(None, ctx, _Ev("LEFTMOUSE", "RELEASE"), None) == "click"
    h = V.hold_at(sc, _Ev("LEFTMOUSE", x=480, y=300), None)
    h.event(None, ctx, _Ev("MOUSEMOVE", "NOTHING", x=600, y=301), None)
    assert h.event(None, ctx, _Ev("Z", ctrl=True), None) == "run"               # Ctrl+Z: nothing has changed yet
    assert h.event(None, ctx, _Ev("ESC"), None) == "back"
    assert sc.fresing.maker.workshop == before and view == []
    assert V.hold_at(sc, _Ev("LEFTMOUSE", x=700, y=700), None) is None           # beside every building: Blender's


def test_the_keys_of_a_drag(view):
    sc, t, _r = _site()
    MS.add(sc, "store", 48.0, 30.0)
    ctx = SimpleNamespace(scene=sc)
    h = V.hold_at(sc, _Ev("LEFTMOUSE", x=480, y=300), None)

    def press(type, uni="", **k):
        assert h.event(None, ctx, _Ev(type, uni=uni, **k), None) == "run"
    press("R")
    press("R")
    assert h.placed.turn == pytest.approx(30.0)
    press("R", shift=True)
    assert h.placed.turn == pytest.approx(15.0)
    press("BACK_SPACE")
    h2 = V.hold_at(sc, _Ev("LEFTMOUSE", x=480, y=300), None)
    h = h2
    press("R")
    for ch, name in (("3", "THREE"), ("7", "SEVEN")):
        press(name, uni=ch)
    assert h.placed.turn == pytest.approx(37.0)                                  # R 37 = 37 degrees, not 15 + 37
    h = V.hold_at(sc, _Ev("LEFTMOUSE", x=480, y=300), None)
    h.event(None, ctx, _Ev("MOUSEMOVE", "NOTHING", x=490, y=300), None)
    press("SIX", uni="6")
    assert (h.placed.dx, h.placed.dy) == pytest.approx((6.0, 0.0))
    assert h.event(None, ctx, _Ev("RET"), None) == "run" and h.busy
    assert h.event(None, ctx, _Ev("TIMER", "NOTHING"), None) == "put"
    assert MS.picked(sc)[1].middle[0] == pytest.approx(54.0, abs=0.01)


def test_the_knob_turns_and_the_arrow_stays_straight(view):
    sc, t, _r = _site()
    MS.add(sc, "store", 48.0, 30.0)
    ctx = SimpleNamespace(scene=sc)
    b = MS.picked(sc)[1]
    q = V.handles(b, t)
    assert q["knob"][2] >= float(t.height(q["knob"][0], q["knob"][1]))      # on the ground, not in the hill
    kx, ky = int(q["knob"][0] * 10), int(q["knob"][1] * 10)
    h = V.hold_at(sc, _Ev("LEFTMOUSE", x=kx, y=ky), None)
    assert h.mode == "knob"
    r = math.hypot(kx - 480, ky - 300)
    a = math.radians(45.0 + 29.0)
    h.event(None, ctx, _Ev("MOUSEMOVE", "NOTHING", x=480 + int(r * math.cos(a)), y=300 + int(r * math.sin(a))), None)
    assert h.placed.turn == pytest.approx(30.0) and h.placed.dx == 0.0
    p = q["x"][1]
    h = V.hold_at(sc, _Ev("LEFTMOUSE", x=int(p[0] * 10), y=int(p[1] * 10)), None)
    assert h.mode == "x"
    h.event(None, ctx, _Ev("MOUSEMOVE", "NOTHING", x=int(p[0] * 10) + 50, y=int(p[1] * 10) + 40, ctrl=True), None)
    assert h.placed.dx == pytest.approx(5.0, abs=0.1) and abs(h.placed.dy) < 1e-6


def test_red_on_another_building_and_off_the_ground(view):
    sc, t, _r = _site()
    MS.add(sc, "store", 48.0, 30.0)
    ctx = SimpleNamespace(scene=sc)
    h = V.hold_at(sc, _Ev("LEFTMOUSE", x=480, y=300), None)
    h.event(None, ctx, _Ev("MOUSEMOVE", "NOTHING", x=20, y=20, ctrl=True), None)
    assert h.overlaps == ["Hall"] and h.bad
    h.event(None, ctx, _Ev("MOUSEMOVE", "NOTHING", x=1000, y=300, ctrl=True), None)
    assert h.off and h.bad


def test_a_new_buildings_click(view):
    sc, t, _r = _site()
    h = V.new_hold(sc, "store")
    h.follow((48.0, 30.0), 1.2, False)
    assert h.middle_now() == pytest.approx((48.0, 30.0)) and not h.bad
    op = SimpleNamespace(_hold=h, kind="store", _end_asked=False, _area=None, gone=lambda: False,
                         finish=lambda how="CANCELLED": {how}, ground=lambda ev: (48.0, 30.0, 0.0))
    op.modal = OS.FRESING_OT_site_add.modal.__get__(op)
    op._put = OS.FRESING_OT_site_add._put.__get__(op)
    ctx = SimpleNamespace(scene=sc)
    assert op.modal(ctx, _Ev("R")) == {"RUNNING_MODAL"} and h.placed.turn == 15.0
    assert op.modal(ctx, _Ev("LEFTMOUSE", ctrl=True)) == {"RUNNING_MODAL"} and h.busy
    assert op.modal(ctx, _Ev("TIMER", "NOTHING")) == {"FINISHED"}
    b = MS.picked(sc)[1]
    assert b.name == "Store" and view == ["Add building"] and b.middle == pytest.approx((48.0, 30.0), abs=0.01)


def test_the_yard_tool(view):
    sc, t, _r = _site()
    ground = [None]
    op = SimpleNamespace(_pts=[], _made=0, _end_asked=False, gone=lambda: False, ground=lambda ev: ground[0],
                         pixels=lambda a, b: math.dist(a[:2], b[:2]) * 10.0, finish=lambda how="CANCELLED": {how})
    for n in ("modal", "_make", "_show"):
        setattr(op, n, getattr(OS.FRESING_OT_yard_draw, n).__get__(op))
    ctx = SimpleNamespace(scene=sc)
    for x, y in ((-10.0, -26.0), (10.0, -26.0), (10.0, -11.5), (-10.0, -11.5), (0.0, 0.0)):
        ground[0] = (x, y, 0.0)
        op.modal(ctx, _Ev("LEFTMOUSE"))
    op.modal(ctx, _Ev("BACK_SPACE"))
    assert op.modal(ctx, _Ev("Z", ctrl=True)) == {"RUNNING_MODAL"} and not MS.yards(sc)
    op.modal(ctx, _Ev("RET"))
    assert len(MS.yards(sc)) == 1 and view == ["Draw a yard"]
    assert op.modal(ctx, _Ev("Z", ctrl=True)) == {"PASS_THROUGH"}
    assert op.modal(ctx, _Ev("ESC")) == {"FINISHED"}


def test_an_office_has_an_entrance_and_two_rows_of_windows():
    ws = W.Workshop(name="x")
    S.add_building(ws, "office")
    kinds = [o.kind for o in ws.openings]
    assert kinds.count("double") == 1 and "roller" not in kinds and kinds.count("window") >= 10
    assert len({o.sill for o in ws.openings if o.kind == "window"}) == 2 and not W.check(ws)


def test_a_moved_building_takes_its_loose_walls_doors_along():
    """Task 0834e (0829b's B14): the hall's walls at the shop's corners stand loose; the shop goes 30 m away."""
    MW, ST = mod("maker_workshop"), mod("maker_site")
    sc = _scene()
    MW.new_from(sc, W.example())
    MW._change(sc, lambda ws: (ws.remove_wall("wDE"), {"node": "D"}))

    def places():
        bpy.context.view_layer.update()
        out = {}
        for o in sc.objects:
            if o.type == "MESH" and len(o.data.vertices) and not o.name.startswith("FR terrain"):
                dg = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
                pts = np.array([dg.matrix_world @ v.co for v in dg.data.vertices])
                if len(pts):
                    out[o.name.split(".")[0], len(out)] = np.concatenate([pts.min(0), pts.max(0)])
        return sorted((k[0], *np.round(v, 2)) for k, v in out.items())
    ST.move(sc, ST.buildings(sc)[0].id, 0, 30)
    kept, data = places(), W.to_data(MW.get(sc))
    fresh = W.parts(MW.get(sc))
    for n in ("wall wCD", "opening o3 frame", "opening o4 frame"):
        o = MW.objects(sc)[n]
        y = np.array([(o.matrix_world @ v.co).y for v in o.data.vertices])
        a = np.asarray(fresh[n].arrays()["co"]).reshape(-1, 3)[:, 1]
        assert (y.min(), y.max()) == pytest.approx((a.min(), a.max()), abs=0.01), n
    sc = _scene()                                        # the same workshop made at once: every part, the doors' leaves too
    MW.new_from(sc, W.from_data(data))
    assert [k[0] for k in kept] == [k[0] for k in places()]
    assert np.abs(np.array([k[1:] for k in kept]) - np.array([k[1:] for k in places()])).max() < 0.02
