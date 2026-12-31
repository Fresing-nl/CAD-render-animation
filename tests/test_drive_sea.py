"""Task 0843b in the app (Blender as a module): a drawn line and a ship driven with the keys become her film – her rig's keys,
her propellers, their streams and her wake –, and driving her live leaves the scene as it was."""

from __future__ import annotations

import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import sail_scenes as S  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, ops_import  # noqa: E402
from fresing_render.blender import drive as DR  # noqa: E402
from fresing_render.blender import drive_live as L  # noqa: E402
from fresing_render.blender import drive_sea as SEA  # noqa: E402
from fresing_render.blender import vessel_motion as VM  # noqa: E402
from fresing_render.blender import vessel_sail as VS  # noqa: E402
from fresing_render.blender import vessel_work as VW  # noqa: E402
from fresing_render.blender import wake  # noqa: E402
from fresing_render.core import vessel_kinds as VK  # noqa: E402
from fresing_render.core import vessel_work as CW  # noqa: E402

KN = 1852.0 / 3600.0
CREW = VK.BY_KEY["CTV"]
WAY = [(80.0, 0.0), (160.0, 30.0), (200.0, 110.0)]


@pytest.fixture(scope="module", autouse=True)
def app(tmp_path_factory):
    fresing_render.register()
    keep = list(ops_import._ROOT_OVERRIDE)
    ops_import._ROOT_OVERRIDE[:] = [str(tmp_path_factory.mktemp("sea") / "cache")]
    yield
    ops_import._ROOT_OVERRIDE[:] = keep
    fresing_render.unregister()


def ship(ocean="CUSTOM", work=False, listed=True, **kw):
    """One workboat on the open sea. -> (scene, her model's root)"""
    sc = S.empty()
    a = S.model(**kw)
    if work:
        VW.set_up_test_model(sc)
        sc.fresing.vessel_work.mode = "STILL"
        S.update()
    else:
        S.sea(sc, level=5.15, ocean=ocean)
    if listed:
        VS.add(sc, [a], "Anna")
    return sc, a


def start(sc, ob):
    return VS.start_of(sc, SEA.vessel_of(sc, ob))


def line(sc, ob, way=WAY, kind="vessel", preset="", knots=8.0):
    x, y = start(sc, ob) if SEA.vessel_of(sc, ob) is not None else tuple(ob.matrix_world.translation)[:2]
    it = DR.add(sc, ob, [(x, y), *[(x + a, y + b) for a, b in way]], kind=kind, preset=preset)
    it.speed = knots * KN
    return it


def film(sc, *items):
    for it in items:
        a, b = DR.add_step(sc, it)
        a.fps, a.tail = "25", 1.0
    DR.changed(sc, items[0])
    return a


def built(sc, a):
    info = animation.bake(sc, a)
    S.update()
    return info


def hull_at(sc, sh, ob, rest, f):
    """(x, y, heading) of her pivot at frame ``f``, from where Blender puts her model."""
    S.at(sc, f)
    h = VS.hull(sc, sh)
    M = ob.matrix_world @ rest.inverted()
    x, y = start(sc, ob)
    p = M @ S.Vector((x, y, h.mid.z))
    d = M.to_3x3() @ S.Vector((math.cos(h.psi), math.sin(h.psi), 0.0))
    return p.x, p.y, math.atan2(d.y, d.x)


def test_a_drawn_line_is_her_way_in_the_film():
    sc, a = ship(x=20.0, y=-5.0, deg=25.0)
    rest, basis = S.rest(sc, [a])[a.name], a.matrix_basis.copy()
    it = line(sc, a)
    assert DR.read(it).kind == "vessel" and DR.read(it).preset
    an = film(sc, it)
    info = built(sc, an)
    tr = DR.track_of(sc, it, 25.0)
    sh = SEA.vessel_of(sc, a)
    assert not a.animation_data and not it.home and VS.is_keyed(sh)
    for f in (1, len(tr) // 3, 2 * len(tr) // 3, len(tr), info["frames"]):
        x, y, h = hull_at(sc, sh, a, rest, f)
        i = min(f - 1, len(tr) - 1)
        assert math.hypot(x - tr.x[i], y - tr.y[i]) < 0.6 and abs(math.remainder(h - tr.heading[i], math.tau)) < 0.02, f
    assert info["frames"] >= len(tr)
    animation.clear_keys(sc)
    S.update()
    with VM.at_rest(sc):
        S.update()
        assert np.abs(np.array(a.matrix_world) - np.array(rest)).max() < 1e-4
    assert np.abs(np.array(a.matrix_basis) - np.array(basis)).max() < 1e-9


def test_a_model_becomes_a_vessel_when_it_is_driven_as_one():
    sc, a = ship(listed=False)
    x, y = tuple(a.matrix_world.translation)[:2]
    it = DR.add(sc, a, [(x, y), (x + 80, y), (x + 160, y + 40)])
    assert DR.read(it).kind == "glide" and SEA.vessel_of(sc, a) is None
    DR.set_kind(sc, it, "vessel", CREW.name)
    sh = SEA.vessel_of(sc, a)
    assert sh is not None and sh.kind == CREW.key and DR.read(it).preset == CREW.name
    assert it.speed == pytest.approx(CREW.cruise * KN)
    p = DR.read(it).pieces[0].points[0]
    assert math.dist(p, start(sc, a)) < 1e-3
    DR.set_kind(sc, it, "glide")
    assert DR.read(it).kind == "glide"
    assert VS.ships(sc)                                              # she stays a vessel


def test_without_a_sea_it_is_refused_in_words():
    sc, a = ship(listed=False)
    x, y = tuple(a.matrix_world.translation)[:2]
    it = DR.add(sc, a, [(x, y), (x + 80, y)])
    sc.fresing.background = "COLOR"
    was = it.data, it.measured, it.speed
    with pytest.raises(ValueError, match="Open sea"):
        DR.set_kind(sc, it, "vessel", "Harbour tug")
    assert was == (it.data, it.measured, it.speed) and not len(sc.fresing.vessel.ships)


def curves(sc) -> dict:
    return {(c.data_path, c.array_index): c for c in VW._scene_curves(sc)}


def test_her_propellers_and_her_wake_follow_the_drive():
    sc, a = ship(work=True)
    it = line(sc, a)
    an = film(sc, it)
    info = built(sc, an)
    n = len(DR.track_of(sc, it, 25.0))
    c = curves(sc)
    ahead = c[(f'["{CW.prop("ahead")}"]', 0)]
    got = np.array([ahead.evaluate(f) for f in range(1, n + 1)])
    want = np.maximum(DR.track_of(sc, it, 25.0).u, 0.0) / KN
    assert np.abs(got - want).max() < 0.1 and got.max() > 5.0
    for name in ("Azimuth PS: Propeller turn", "Azimuth SB: Propeller turn"):
        j = sc.fresing.joints[name]
        from fresing_render.blender import joints
        S.at(sc, 1)
        v0 = joints.get_value(j)
        S.at(sc, n // 2)
        assert abs(joints.get_value(j) - v0) > 100.0, name
    lay = VW.stored_layout(sc)
    assert len(lay["thrusters"]) == 3 and lay["both"] == [2]
    assert VW.film(sc) is not None
    s = np.arange(1, n + 1) / 25.0
    tr = wake.sailed(sc, np.arange(1, n + 1), s)
    way = SEA.trip(sc, SEA.vessel_of(sc, a))[0].track(s)
    assert np.hypot(tr.x - tr.ox - way.x, tr.y - tr.oy - way.y).max() < 1e-6
    assert info["warnings"] == [] or not any("thrusters" in w for w in info["warnings"])


def test_a_vessel_without_propeller_parts_has_the_streams_of_her_kind():
    sc, a = ship()
    it = line(sc, a, preset="Harbour tug")
    built(sc, film(sc, it))
    lay = VW.stored_layout(sc)
    k = DR.model_of(it).vessel
    assert 0 < len(lay["thrusters"]) == min(len(k.thrusters), CW.MAX_THRUSTERS)
    assert any(p.startswith('["' + CW.prop("s0_0")) for p, _i in curves(sc))


def test_a_vessel_that_lies_turned_has_her_thrusters_in_her_own_frame():
    sc, a = ship(work=True)
    flat = VW.layout(sc)["thrusters"]
    a.matrix_basis = S.Matrix.Translation((30.0, 40.0, 0.0)) @ S.Matrix.Rotation(math.radians(60), 4, "Z") @ a.matrix_basis
    S.update()
    VS.measure(sc, SEA.vessel_of(sc, a), 0.0)
    line(sc, a)
    film(sc, sc.fresing.drives[0])
    turned = VW.layout(sc)
    for p, q in zip(flat, turned["thrusters"]):
        assert p[0] == q[0] and math.dist(p[1:3], q[1:3]) < 0.7, (p, q)
    assert turned["hl"] == pytest.approx(19.75, abs=0.6)


def test_two_drives_one_after_the_other_and_a_wait_between():
    sc, a = ship()
    one = line(sc, a, [(90.0, 0.0)])
    end = DR.read(one).pieces[-1].points[-1]
    two = DR.add(sc, a, [tuple(end), (end[0] + 70, end[1] + 10), (end[0] + 130, end[1] + 60)], kind="vessel")
    an = film(sc, one, two)
    an.blocks[1].start_rule, an.blocks[1].start = "AT", an.blocks[0].duration + 4.0
    built(sc, an)
    way, why = SEA.trip(sc, SEA.vessel_of(sc, a))
    assert why == "" and len(way.parts) == 2
    p, q = way.parts
    t = way.track(np.arange(1, q.f1 + 40) / 25.0)
    gap = slice(p.f1, q.f0 - 2)
    assert np.ptp(t.px[gap]) < 1e-9 and np.abs(t.ug[gap]).max() == 0.0
    assert np.hypot(np.diff(t.px), np.diff(t.py)).max() < 0.35              # no jump anywhere
    assert np.ptp(t.px[-30:]) < 1e-9


def test_the_wind_and_the_current_carry_her_and_a_reload_finds_the_same(tmp_path):
    sc, a = ship(ocean="NORTH_SEA")
    cx, cy = VS.current(sc)
    it = line(sc, a)
    made = SEA.made_from(it)
    assert SEA.Water(sc).flow(0, 0, 0) == (cx, cy) and math.hypot(*SEA.wind(sc)) > 1.0
    an = film(sc, it)
    built(sc, an)
    k = SEA.key(sc, SEA.vessel_of(sc, a))
    path = str(tmp_path / "s.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    it = sc.fresing.drives[0]
    assert SEA.made_from(it) == made
    assert SEA.key(sc, SEA.vessel_of(sc, it.thing)) == k
    assert not sc.get(animation.STALE)


def everything(sc) -> dict:
    return {o.name: [round(v, 6) for row in o.matrix_world for v in row] for o in sc.objects}


def test_driven_with_the_keys_she_takes_all_on_board_along_and_all_is_put_back():
    sc, a = ship(x=10.0, deg=40.0, listed=False)
    from fresing_render.blender import surroundings
    man = surroundings.add_prop(sc, "PERSON")
    man.matrix_basis = S.Matrix.Translation((25.0, 12.8, 3.0))        # (amidships)
    S.update()
    VS.add(sc, [a], "Anna")
    S.update()
    was = everything(sc)
    live = L.Live(sc, a, kind="vessel")
    live.tick((), (), 0.02)
    S.update()
    assert max(abs(p - q) for n, w in everything(sc).items() for p, q in zip(w, was[n])) < 1e-3      # at the start nothing jumps
    apart = (a.matrix_world.inverted() @ man.matrix_world).translation.copy()
    for held, s in ((("UP",), 12.0), (("UP", "LEFT"), 6.0)):
        for _ in range(int(s * 30)):
            live.tick(held, (), 1 / 30)
    S.update()
    st = live.rec.state
    x0, y0, z0 = (was[a.name][i] for i in (3, 7, 11))
    assert math.dist(tuple(a.matrix_world.translation)[:2], (x0, y0)) > 15.0
    assert ((a.matrix_world.inverted() @ man.matrix_world).translation - apart).length < 1e-3
    h = VS.hull(sc, SEA.vessel_of(sc, a))
    d = a.matrix_world.to_3x3() @ a.matrix_basis.to_3x3().inverted() @ S.Vector((math.cos(h.psi), math.sin(h.psi), 0))
    assert abs(math.remainder(math.atan2(d.y, d.x) - st.heading, math.tau)) < 0.02
    item, words = live.keep()
    S.update()
    now = everything(sc)
    assert max(abs(p - q) for n, w in now.items() for p, q in zip(w, was[n])) < 1e-6, words
    assert DR.read(item).kind == "vessel" and DR.read(item).as_driven
    an = film(sc, item)
    info = built(sc, an)
    tr = DR.track_of(sc, item, 25.0)
    rest = S.Matrix([was[a.name][i:i + 4] for i in (0, 4, 8, 12)])
    x, y, _h = hull_at(sc, SEA.vessel_of(sc, a), a, rest, len(tr))
    assert math.hypot(x - tr.x[-1], y - tr.y[-1]) < 0.8
    assert info["frames"] >= len(tr)


def test_two_driven_vessels_one_wake_and_it_is_said():
    sc = S.empty()
    a, b = S.model(), S.model(y=90.0)
    S.sea(sc, level=5.15)
    VS.add(sc, [a], "Anna"), VS.add(sc, [b], "Berta")
    an = film(sc, line(sc, a, [(90.0, 0.0)]), line(sc, b, [(90.0, 20.0)]))
    info = built(sc, an)
    said = [w for w in info["warnings"] if "wake of one vessel" in w]
    assert len(said) == 1 and "'Berta'" in said[0]
    assert all(VS.is_keyed(sh) for sh in VS.ships(sc))


def test_the_note_says_her_speed_in_knots_once():
    """Task 0843c: 40 knots read as 78."""
    sc, a = ship()
    an = film(sc, line(sc, a))
    built(sc, an)
    way, _why = SEA.trip(sc, SEA.vessel_of(sc, a))
    part = way.parts[0]
    part.way.ug[-1], part.way.vg[-1] = 40.0 * KN, 0.0
    notes = SEA.Way(way.parts, way.fps, way.current).notes
    assert len(notes) == 1 and "still makes 40" in notes[0] and "kn" in notes[0], notes


def test_the_users_own_vessels_are_offered_and_a_damaged_file_hides_none(tmp_path, monkeypatch):
    """Task 0843c: the first own vessel stopped the reading, so none was offered."""
    from dataclasses import replace
    from fresing_render.blender import locations
    from fresing_render.core import drive_models
    paths = []
    for i, name in enumerate(("Aurora", "Zephyr")):
        paths.append(VK.save(str(tmp_path), replace(CREW, key=VK.OWN, base="CTV", name=name)))
        bad = tmp_path / f"damaged{i}{VK.EXT}"
        bad.write_bytes((b"\xff\xfe\x00", b'{"format": "fresing-vessel-kind", "version": 1, "vessel": [1]}')[i])
        paths.append(str(bad))
    paths.insert(0, str(tmp_path / f"gone{VK.EXT}"))
    monkeypatch.setattr(locations, "items", lambda *_a: [("k", "n", q, None) for q in paths])
    real = VK.load
    odd = paths[2]                                          # (a fault nobody thought of, in one file)
    monkeypatch.setattr(VK, "load", lambda q: {}["?"] if q == odd else real(q))
    try:
        SEA.know()
        assert set(SEA.OWN) == {"Aurora", "Zephyr"} and all(isinstance(k, VK.Kind) for k in SEA.OWN.values())
        assert {"Aurora", "Zephyr", CREW.name} <= set(drive_models.presets("vessel"))
        sc, a = ship()
        an = film(sc, line(sc, a, preset="Zephyr"))
        built(sc, an)
        way, why = SEA.trip(sc, SEA.vessel_of(sc, a))
        assert why == "" and len(way.parts) == 1
    finally:
        monkeypatch.undo()
        SEA.know()
    assert not SEA.OWN
