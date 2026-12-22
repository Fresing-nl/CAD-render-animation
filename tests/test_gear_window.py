"""Task 0546: the Lifting gear window's work without its window – a card, lifting points picked on round holes (both
ways: the next free point and the selected node), the refusals in words, a padeye on a merged object, Put on the load
(G1's place / place_spreader, the gear drawn on the load, the words), today's Rigging hanging the load on the set, Take
off, a saved set in the library and loaded again, the Client view. Blender as a Python module."""

from __future__ import annotations

import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import gear_points as GP  # noqa: E402
from fresing_render.core import lifting_set as LS  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "fresing_render", "data")
LOADS = os.path.join(DATA, "test_loads.step")


@pytest.fixture(scope="module", autouse=True)
def registered():
    os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _m():
    from fresing_render.blender import build, gear_nodes, gear_window, lifting, lifting_rig, logic
    return build, gear_nodes, gear_window, lifting, lifting_rig, logic


def _scene(tmp_path, **settings):
    build, GN, GW, BL, _RG, _logic = _m()
    from fresing_render.blender import import_settings as IS, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    IS.PENDING.clear()
    if settings:
        data = IS.defaults()
        data.update({"picked": [], "paint_look_changed": False})
        data.update(settings)
        data["leave"] = IS.leave_of(data)
        IS.PENDING[IS.path_key(LOADS)] = data
    assert bpy.ops.fresing.import_step(filepath=LOADS, quality="draft") == {"FINISHED"}
    BL.forget()
    bpy.context.view_layer.update()
    return sc


def _named(sc, name):
    build, _GN, _GW, _BL, _RG, logic = _m()
    out = []
    for r in build.model_roots(sc):
        out += [o for o in [r] + list(logic.descendants(r)) if o.get(build.PROP_NAME) == name]
    return sorted(out, key=lambda o: o.name)


def _load(sc, asm, name, t):
    _b, _GN, GW, BL, _RG, _l = _m()
    ld = BL.new_load(sc, [_named(sc, asm)[0]], name)
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", t, "ESTIMATE"
    sc.fresing.lifting.load_index = len(sc.fresing.lifting.loads) - 1
    bpy.context.view_layer.update()
    GW.set_load(ld)
    return ld


def _pick(ob):
    _b, _GN, GW, _BL, _RG, _l = _m()
    rays = GW.hole_rays(ob)
    assert rays, f"{ob.name}: no round face"
    o, d, _dia = rays[0]
    return GW.pick_ray(bpy.context, o, d)


def test_a_card_points_picked_both_ways_refusals_and_numbers(tmp_path):
    sc = _scene(tmp_path)
    _b, GN, GW, BL, _RG, _l = _m()
    _load(sc, "PUMP SKID.ASM", "Pump skid", 6.0)
    assert bpy.ops.fresing.gear_card(card="4 legs") == {"FINISHED"}
    ld = GW.the_load()
    g = GN.graph(ld)
    ids = GP.numbered(g)
    assert len(ids) == 4 and all(g.kind(i) == "lift_point" for i in ids)
    pads = _named(sc, "PADEYE")
    assert len(pads) == 4
    # the next free point: 1, 2
    assert _pick(pads[0]) == (1, "")
    assert _pick(pads[1]) == (2, "")
    # the same hole again: refused in words
    n, why = _pick(pads[0])
    assert n == 0 and why == GP.already(1)
    # a hole for the selected node (point 4 before point 3)
    assert GN.select_node(ids[3])
    assert _pick(pads[2]) == (4, "")
    assert _pick(pads[3]) == (3, "")
    ld = GW.the_load()
    assert {p.node for p in ld.points} == set(ids)
    # a fifth: the set is full
    sh = GW.hole_rays(_named(sc, "LIFTING EYE")[0])[0]
    n, why = GW.pick_ray(bpy.context, sh[0], sh[1])
    assert n == 0 and why == GP.NOT_LOAD                       # (the IBC is not this load)
    n, why = _pick(pads[0])
    assert n == 0 and why == GP.already(1)
    # a flat face of the load: not a round hole
    frame = _named(sc, "SKID FRAME")[0]
    c = frame.matrix_world @ frame.data.polygons[0].center
    nrm = (frame.matrix_world.to_3x3() @ frame.data.polygons[0].normal).normalized()
    n, why = GW.pick_ray(bpy.context, c + nrm * 0.5, -nrm)
    assert n == 0 and why == GP.NOT_HOLE
    # every point: its hole's Ø and plate measured on the round face
    for p in ld.points:
        assert 0.030 < p.hole < 0.040 and 0.008 < p.plate < 0.016
        assert abs(math.hypot(*p.axis) - 1.0) < 1e-3
    # the canvas numbers the nodes as the markers do
    labels = [GN.short_name("lift_point", g.node(i)) for i in ids]
    assert labels == [f"Point {k} · picked" for k in (1, 2, 3, 4)]


def test_put_on_the_load_draws_the_gear_and_rigging_hangs_it(tmp_path):
    sc = _scene(tmp_path)
    _b, GN, GW, BL, RG, _l = _m()
    ld = _load(sc, "IBC ON PALLET.ASM", "IBC", 1.1)
    assert bpy.ops.fresing.gear_card(card="hoist") == {"FINISHED"}
    ld = GW.the_load()
    # a 3.25 t bow (pin 17.7 mm) fits the IBC's 20 mm eyes
    g = GN.graph(ld)
    for n in g.nodes:
        if n["kind"] == "shackle":
            n["wll"] = 3.25
            n.pop("ref", None)
    GN.set_graph(ld, g)
    eyes = _named(sc, "LIFTING EYE")
    assert _pick(eyes[0])[0] == 1 and _pick(eyes[3])[0] == 2
    # not before the load has a mass
    assert bpy.ops.fresing.gear_put_on() == {"FINISHED"}, GW.W["msg"]
    ld = GW.the_load()
    drawn = [r.obj for r in ld.rig_objects]
    assert len([o for o in drawn if "Shackle" in o.name]) == 2
    assert len([o for o in drawn if "Leg" in o.name]) == 2
    assert all(o.get(RG.TAG) == ld.name for o in drawn)
    assert GW.state_of(ld) in ("ok", "warn"), GW.put_words(ld)
    # each shackle's pin goes through its hole: a shackle's points near the hole's middle
    shackles = [o for o in drawn if "Shackle" in o.name]
    for p in ld.points:
        c = GW.world_point(p)
        near = []
        for o in shackles:
            v = np.array([o.matrix_world @ x.co for x in o.data.vertices])
            near.append(float(np.min(np.linalg.norm(v - c, axis=1))))
        assert min(near) < 0.03, near                     # (the pin is drawn with points at its ends only)
    # the legs' lengths went to the points (level): Hang on the hook reads the set
    assert all(p.length > 0 for p in ld.points)
    sling = RG.sling_of(ld)
    assert sling is not None and sling.wll and sling.legs == 2
    assert RG.rigging_mass(ld) == pytest.approx(LS.mass(GN.graph(ld)), rel=1e-6)
    # take off: the drawn gear goes, the set and its points stay
    assert bpy.ops.fresing.gear_take_off() == {"FINISHED"}
    ld = GW.the_load()
    assert len(ld.rig_objects) == 0 and len(ld.points) == 2 and GW.has_set(ld)
    assert not any(o.get(RG.TAG) for o in bpy.data.objects)


def test_every_card_goes_on_the_skid(tmp_path):
    sc = _scene(tmp_path)
    _b, GN, GW, BL, _RG, _l = _m()
    _load(sc, "PUMP SKID.ASM", "Pump skid", 6.0)
    pads = _named(sc, "PADEYE")
    for card in LS.TEMPLATES + LS.MORE_TEMPLATES:
        assert bpy.ops.fresing.gear_card(card=card) == {"FINISHED"}
        ld = GW.the_load()
        assert len(ld.points) == 0                      # a new set: its points are picked anew
        n = len(GP.numbered(GN.graph(ld)))
        for ob in pads[:n]:
            assert _pick(ob)[1] == ""
        assert bpy.ops.fresing.gear_put_on() == {"FINISHED"}, (card, GW.W["msg"])
        ld = GW.the_load()
        assert len(ld.rig_objects) >= n, card
        assert GW.put_words(ld) is not None


def test_put_on_refuses_in_words(tmp_path):
    sc = _scene(tmp_path)
    _b, GN, GW, BL, _RG, _l = _m()
    _load(sc, "PUMP SKID.ASM", "Pump skid", 6.0)
    bpy.ops.fresing.gear_card(card="2 legs")
    with pytest.raises(ValueError, match="Pick the hole of point 1, 2"):
        GW.put_on(bpy.context, GW.the_load())
    ld = GW.the_load()
    ld.mass_t = 0.0
    pads = _named(sc, "PADEYE")
    _pick(pads[0])
    _pick(pads[3])
    with pytest.raises(ValueError, match="no mass"):
        GW.put_on(bpy.context, GW.the_load())


def test_a_padeye_on_a_merged_object_gives_its_hole_and_plate(tmp_path):
    sc = _scene(tmp_path, merge=True, merge_level=1)
    _b, GN, GW, BL, _RG, _l = _m()
    from fresing_render.blender import merged
    big = [o for o in bpy.data.objects if merged.is_merged(o)
           and any(r.get("name") == "PADEYE" for r in merged.members_of(o))]
    assert big, "no merged object holds the padeyes"
    ob = big[0]
    ld = BL.new_load(sc, [ob], "Skid merged")
    ld.mass_mode, ld.mass_t = "ENTERED", 6.0
    sc.fresing.lifting.load_index = len(sc.fresing.lifting.loads) - 1
    GW.set_load(ld)
    bpy.ops.fresing.gear_card(card="4 legs")
    rays = [r for r in GW.hole_rays(ob) if 15.0 < r[2] < 40.0]
    assert len(rays) >= 4
    got = []
    for o, d, _dia in rays:
        n, why = GW.pick_ray(bpy.context, o, d)
        if n:
            got.append(n)
        if len(got) == 4:
            break
    assert got == [1, 2, 3, 4]
    for p in GW.the_load().points:
        assert p.obj == ob
        assert 0.030 < p.hole < 0.040 and 0.008 < p.plate < 0.016


def test_a_set_saved_in_the_library_loads_again(tmp_path, monkeypatch):
    from fresing_render.blender import locations, ops_gear
    from fresing_render.core import locations as L
    from fresing_render.core import lifting_library as LL
    monkeypatch.setenv(locations.ENV, str(tmp_path / "config" / L.STATE_FILE))
    monkeypatch.setattr(locations, "documents", lambda: str(tmp_path / "Docs"))
    locations.forget()
    sc = _scene(tmp_path)
    _b, GN, GW, BL, _RG, _l = _m()
    _load(sc, "PUMP SKID.ASM", "Pump skid", 6.0)
    bpy.ops.fresing.gear_card(card="spreader")
    locations.set_mine_root(str(tmp_path / "mine"))
    for f in locations.paths("lifting") or [p.path for p in locations.folders("lifting")]:
        os.makedirs(f, exist_ok=True)
        locations.made(f)                                 # (a folder's reach is found in a helper thread)
    lib = locations.save_folder("lifting")
    assert lib
    w = LL.write_set(GN.graph(GW.the_load()), "Skid spreader set", lib)
    assert os.path.isfile(getattr(w, "path", "") or os.path.join(lib, "x")) or os.listdir(lib)
    BL.library(force=True)
    sets = ops_gear.own_sets()
    mine = [it for it in sets if it.data.get("name") == "Skid spreader set"]
    assert mine and not mine[0].builtin
    # cranes are not offered as sets
    assert all(it.data.get("kind") in ("rigging_set", "sling") for it in sets)
    bpy.ops.fresing.gear_card(card="1 leg")
    assert bpy.ops.fresing.gear_load_set(item=mine[0].path) == {"FINISHED"}
    g = GN.graph(GW.the_load())
    assert any(n["kind"] == "spreader" for n in g.nodes) and len(GP.numbered(g)) == 4
    locations.forget()


def test_the_client_view_only_looks(tmp_path):
    sc = _scene(tmp_path)
    _b, GN, GW, BL, _RG, _l = _m()
    from fresing_render.blender import lock
    _load(sc, "PUMP SKID.ASM", "Pump skid", 6.0)
    bpy.ops.fresing.gear_card(card="2 legs")
    assert "fresing.gear_window" in lock.ALLOWED and "fresing.gear_window_close" in lock.ALLOWED
    for op in ("fresing.gear_card", "fresing.gear_put_on", "fresing.gear_save", "fresing.gear_load_set",
               "fresing.gear_take_off", "fresing.gear_point_remove", "fresing.gear_use_once", "fresing.gear_stop"):
        assert op not in lock.ALLOWED
    was = GN.lock_on
    GN.lock_on = lambda: True
    try:
        assert not bpy.ops.fresing.gear_card.poll()
        assert not bpy.ops.fresing.gear_put_on.poll()
    finally:
        GN.lock_on = was


def test_stop_using_the_set_gives_the_panel_back(tmp_path):
    sc = _scene(tmp_path)
    _b, GN, GW, BL, RG, _l = _m()
    _load(sc, "PUMP SKID.ASM", "Pump skid", 6.0)
    bpy.ops.fresing.gear_card(card="2 legs")
    assert RG.set_of(GW.the_load()) is not None
    assert bpy.ops.fresing.gear_stop() == {"FINISHED"}
    assert RG.set_of(GW.the_load()) is None


def test_a_click_in_the_middle_of_a_hole_looks_through_it_and_still_picks_it(tmp_path):
    """Seen along its axis a hole is empty: the ray touches no face of the bore. A click there still means that hole
    (a real-app click in the middle of a padeye's eye found the ground behind it)."""
    sc = _scene(tmp_path)
    _b, GN, GW, BL, _RG, _l = _m()
    from mathutils import Vector
    _load(sc, "PUMP SKID.ASM", "Pump skid", 6.0)
    bpy.ops.fresing.gear_card(card="2 legs")
    pad = _named(sc, "PADEYE")[0]
    holes = GW._holes_of(pad)
    assert holes is not None and len(holes) >= 1
    M = pad.matrix_world
    row = holes[0]
    centre = M @ Vector(tuple(row[1:4] + row[4:7] * (row[8] + row[9]) / 2))
    axis = (M.to_3x3() @ Vector(tuple(row[4:7]))).normalized()
    origin = centre - axis * 2.0
    from fresing_render.blender import hover
    _ob, _i, loc, _n = hover.cast(sc, bpy.context.evaluated_depsgraph_get(), origin, axis)
    assert loc is None or (Vector(loc) - centre).length > 0.005        # the ray really goes through
    n, why = GW.pick_ray(bpy.context, origin, axis)
    assert (n, why) == (1, "")
    p = GW.point_of(GW.the_load(), GP.numbered(GN.graph(GW.the_load()))[0])
    assert p.hole == pytest.approx(0.036, abs=0.002) and p.plate == pytest.approx(0.012, abs=0.002)
    assert (Vector(tuple(GW.world_point(p))) - centre).length < 0.002
    # beside the hole (on the plate, 2 cm off the axis): the plate, not the hole
    off = axis.orthogonal().normalized() * 0.03
    h, why2, _nid = GW.look(bpy.context, origin + off, axis, GW.the_load())
    assert why2 and h.kind != "hole"


def test_the_window_closed_before_the_timers_first_look(monkeypatch):
    """Task 0821: closed within half a second of opening, the timer that puts the main view's side panel back stopped
    with an error – and never started again."""
    _b, _n, gear_window, _l, _r, _o = _m()
    monkeypatch.setattr(gear_window, "window", lambda: None)
    monkeypatch.setattr(gear_window, "_main_views", lambda win: [])
    monkeypatch.setattr(gear_window, "W", {"side": [(292, 1.0)], "watching": True})
    looks = 0
    while gear_window._watch_close() is not None:
        looks += 1
        assert looks < 40
    assert looks > 5 and gear_window.W["watching"] is False
