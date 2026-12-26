"""Task 0625b: the ready-made halls and saved workshops on the Simple and More pages (blender/ops_maker_presets.py) –
sizes round the machine or typed, Make from a preset, a saved one from a Mine folder, Save as my workshop…, Replace /
Add beside, both pages draw in every state. And core/workshop_presets: a moved or added workshop takes its mezzanines,
markings and cranes along. Blender as a Python module.

    ~/venv/bin/python -m pytest -q tests/test_ops_maker_presets.py
"""

from __future__ import annotations

import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_presets as P  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _mods():
    from fresing_render.blender import maker_presets, maker_simple, maker_workshop, ops_maker_presets
    return ops_maker_presets, maker_simple, maker_workshop, maker_presets


@pytest.fixture
def scene(tmp_path, monkeypatch):
    from fresing_render.blender import locations, workspaces
    OMP, MS, MW, _ = _mods()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    MW.forget()
    OMP.forget()
    folder = tmp_path / "Surroundings"
    folder.mkdir()
    was = [dict(m) for m in locations.mine_list("surroundings")]
    locations.state()["mine"]["surroundings"] = [{"path": str(folder), "on": True, "ready": False}]
    locations.made(str(folder))
    f = MS.form()
    f.start, f.preset, f.hall_auto, f.hall_crane, f.how = "PRESET", "builtin:FACTORY", True, False, "REPLACE"
    sc["folder"] = str(folder)
    yield sc
    locations.state()["mine"]["surroundings"] = was
    OMP.forget()


def _stops(sc):
    return [p for p in _mods()[2].checked(sc) if p.stops]


def _size(ws):
    x0, y0, x1, y1 = P.bounds(ws)
    return x1 - x0, y1 - y0


# ------------------------------------------------------------------------------------------------------- the core

@pytest.mark.parametrize("bid", [b.id for b in P.BUILTIN])
def test_a_typed_hall_has_that_size_and_no_problem(bid):
    for size in ((8.0, 8.0, 4.0), (9.5, 14.0, 4.5), (60.0, 9.0, 6.0), (24.0, 70.0, 15.0)):
        ws = P.builtin(bid, size=size)
        assert _size(ws) == pytest.approx(size[:2])
        assert ws.rooms[0].eaves == size[2]
        assert not [p.text for p in W.check(ws) if p.stops], (bid, size)
    small = P.builtin(bid, size=(1.0, 1.0, 1.0))                     # never smaller than the doors need
    assert _size(small) == pytest.approx(P.SMALLEST[:2])
    assert W.to_data(P.builtin(bid)) == W.to_data(P.builtin(bid, size=P.builtin_size(bid)))


def _furnished():
    ws = W.rectangle(30.0, 20.0, eaves=8.0, name="Hall", doors=False)
    ws.mezzanines.append({"id": "m1", "x": 6.0, "y": 15.0, "length": 8.0, "depth": 4.0, "turn": 10.0, "deck": 3.0,
                          "stairs": [], "rails": "free"})
    ws.markings.append({"id": "mk1", "kind": "line", "points": [[2.0, 3.0], [20.0, 3.0]]})
    ws.cranes.append({"id": "k1", "room": "r1", "on": "auto", "bay": 0, "rail_z": None,
                      "cranes": [{"capacity_t": 5, "girders": 1}]})
    return ws


def test_a_moved_workshop_takes_its_mezzanine_and_markings_along():
    ws = _furnished()
    out = P.placed(ws, to=(100.0, 50.0), turn=90.0, about=(0.0, 0.0))
    m = out.mezzanines[0]
    assert (m["x"], m["y"], m["turn"]) == pytest.approx((85.0, 56.0, 100.0))
    assert out.markings[0]["points"][1] == pytest.approx([97.0, 70.0])
    assert ws.mezzanines[0]["x"] == 6.0 and ws.markings[0]["points"][1] == [20.0, 3.0]        # the original stays
    bad = _furnished()
    bad.markings.append({"id": "mk2", "points": [None, [1.0]]})
    bad.mezzanines.append("nonsense")
    assert P.placed(bad, to=(1.0, 1.0)).markings[1]["points"] == [None, [1.0]]


def test_an_added_workshop_keeps_its_own_crane_mezzanine_and_markings():
    one, two = _furnished(), P.placed(_furnished(), to=(40.0, 0.0), about=(0.0, 0.0))
    both, _ren = P.merge(one, two, tag="b")
    assert two.cranes[0]["id"] == "k1" and two.cranes[0]["room"] == "r1" and len(one.cranes) == 1     # untouched
    assert [k["id"] for k in both.cranes] == ["k1", "k2"]
    rooms = [k["room"] for k in both.cranes]
    assert rooms[0] == "r1" and rooms[1] != "r1" and both.room(rooms[1])
    assert len({m["id"] for m in both.mezzanines}) == 2 and len({m["id"] for m in both.markings}) == 2
    assert both.mezzanines[1]["x"] == pytest.approx(46.0)
    from fresing_render.core import workshop_runway as R
    placed = R.plan(both)
    assert len(placed) == 2 and {p.room for p in placed} == set(rooms)


def test_beside_shares_a_wall_when_it_can_and_leaves_a_gap_when_not():
    a = W.rectangle(20.0, 12.0, eaves=6.0, doors=False)
    same = W.rectangle(10.0, 12.0, eaves=6.0, doors=False)
    dx, dy = P.beside(a, same)
    assert (dx, dy) == pytest.approx((20.0, 0.0))
    both, _ = P.merge(a, P.placed(same, to=(dx, dy), about=(0.0, 0.0)), tag="b")
    assert len(both.walls) == 7 and len(both.rooms) == 2
    for depth in (8.0, 17.0):
        other = W.rectangle(10.0, depth, eaves=6.0, doors=False)
        d = P.beside(a, other)
        both, _ = P.merge(a, P.placed(other, to=d, about=(0.0, 0.0)), tag="b")
        assert not [p.text for p in W.check(both) if p.stops], depth
        assert len(both.rooms) == 2


# ------------------------------------------------------------------------------------------------------- Simple

def test_a_hall_follows_the_machine_until_a_number_is_typed(scene, monkeypatch):
    OMP, MS, MW, MP = _mods()
    f = MS.form()
    machine = [None]
    monkeypatch.setattr(MP, "model_size", lambda sc: machine[0])
    assert (f.hall_width, f.hall_depth, f.hall_eaves) == pytest.approx(P.builtin_size("FACTORY"), abs=1e-4)
    machine[0] = (30.0, 20.0, 9.0)
    big = P.builtin_size("FACTORY", machine[0])
    assert (f.hall_width, f.hall_depth, f.hall_eaves) == pytest.approx(big, abs=1e-4) and f.hall_auto
    f.hall_depth = 41.0                                             # typed: the other two keep what they showed
    assert not f.hall_auto and (f.hall_width, f.hall_depth, f.hall_eaves) == pytest.approx(
        (big[0], 41.0, big[2]), abs=1e-4)
    machine[0] = None
    assert f.hall_width == pytest.approx(big[0], abs=1e-4)
    f.hall_auto = True
    assert f.hall_depth == pytest.approx(P.builtin_size("FACTORY")[1], abs=1e-4)


def test_make_the_workshop_from_a_ready_made_hall(scene):
    OMP, MS, MW, MP = _mods()
    f = MS.form()
    scene.fresing.background = "FACTORY"
    assert bpy.ops.fresing.ws_preset_pick(key="builtin:CNC") == {"FINISHED"}
    assert f.preset == "builtin:CNC" and f.hall_crane and f.hall_auto and MW.get(scene) is None
    f.hall_width, f.hall_depth, f.hall_eaves = 32.0, 18.0, 9.0
    assert bpy.ops.fresing.ws_make() == {"FINISHED"}
    ws = MW.get(scene)
    assert _size(ws) == pytest.approx((32.0, 18.0)) and ws.rooms[0].eaves == pytest.approx(9.0)
    assert ws.rooms[0].floor == "epoxy_green" and ws.rooms[0].steel == "trusses"
    assert len(ws.cranes) == 1, MS.SAID["line"]
    assert scene.fresing.background == "COLOR"
    assert MP.source_of(scene)["level"] == "builtin" and not _stops(scene)
    assert MS.SAID["line"] == "CNC machining hall made."
    bpy.ops.fresing.ws_preset_pick(key="builtin:WAREHOUSE")
    assert not f.hall_crane
    assert bpy.ops.fresing.ws_make() == {"FINISHED"}                  # replaces: one room, no crane
    ws = MW.get(scene)
    assert len(ws.rooms) == 1 and not ws.cranes and ws.name == "Warehouse"


def test_save_then_use_in_a_new_project(scene):
    OMP, MS, MW, MP = _mods()
    assert not bpy.ops.fresing.ws_preset_save.poll()
    MS.make(scene, 26.0, 14.0, 7.0, crane=True)
    want = MW.get(scene)
    assert bpy.ops.fresing.ws_preset_save("EXEC_DEFAULT", name="Hall 3") == {"FINISHED"}
    path = os.path.join(scene["folder"], "Hall 3.frsurr")
    assert os.path.isfile(path)
    e = next(e for e in OMP.rows() if e.path)                        # in the list at once
    assert e.name == "Hall 3" and e.level == "mine" and OMP.words(e).startswith("Hall 3")
    MW.remove(scene)
    assert bpy.ops.fresing.ws_preset_pick(key=e.key) == {"FINISHED"}
    f = MS.form()
    assert (f.hall_width, f.hall_depth, f.hall_eaves) == pytest.approx((26.0, 14.0, 7.0), abs=1e-3)
    f.hall_width = 50.0                                              # a saved one's size is not typed here
    assert f.hall_width == pytest.approx(26.0, abs=1e-3)
    assert bpy.ops.fresing.ws_make() == {"FINISHED"}
    got = MW.get(scene)
    assert _size(got) == pytest.approx(_size(want)) and len(got.cranes) == 1
    assert len(got.openings) == len(want.openings) and MP.source_of(scene)["level"] == "mine"


def test_a_saved_workshop_that_is_gone_or_broken_is_said_in_words(scene):
    OMP, MS, MW, _ = _mods()
    MS.make(scene, 12.0, 8.0, 4.0)
    bpy.ops.fresing.ws_preset_save("EXEC_DEFAULT", name="Shed")
    e = next(e for e in OMP.rows() if e.path)
    MS.form().preset = e.key
    with open(e.path, "wb") as fh:
        fh.write(b"not a zip")
    OMP._ABOUT.clear()
    assert "not a saved workshop" in OMP.about(e)["error"]
    text = MW.state(scene).workshop
    with pytest.raises(RuntimeError, match="not a saved workshop"):
        bpy.ops.fresing.ws_make()
    os.remove(e.path)
    OMP._ABOUT.clear()
    assert "not there any more" in OMP.about(e)["error"]
    OMP.forget()
    with pytest.raises(RuntimeError, match="Pick a ready-made or saved workshop"):
        bpy.ops.fresing.ws_make()
    assert MW.state(scene).workshop == text                          # the workshop there is untouched


# --------------------------------------------------------------------------------------------------------- More

def test_use_replaces_or_is_added_beside(scene):
    OMP, MS, MW, _ = _mods()
    MS.make(scene, 20.0, 12.0, 6.0)
    bpy.ops.fresing.ws_preset_save("EXEC_DEFAULT", name="Bay")
    key = next(e for e in OMP.rows() if e.path).key
    MS.form().how = "ADD"
    assert bpy.ops.fresing.ws_preset_use(key=key) == {"FINISHED"}
    ws = MW.get(scene)
    assert len(ws.rooms) == 2 and _size(ws) == pytest.approx((40.0, 12.0)) and not _stops(scene)
    MS.form().how = "REPLACE"
    assert bpy.ops.fresing.ws_preset_use(key="builtin:ASSEMBLY") == {"FINISHED"}
    ws = MW.get(scene)
    assert len(ws.rooms) == 1 and ws.rooms[0].eaves == pytest.approx(P.builtin_size("ASSEMBLY")[2])
    MW.remove(scene)
    MS.form().how = "ADD"                                            # nothing there: it is simply brought in
    assert bpy.ops.fresing.ws_preset_use(key=key) == {"FINISHED"}
    assert len(MW.get(scene).rooms) == 1


class _Layout:
    """A layout that takes everything and notes the texts, buttons and menus."""
    def __init__(self, seen=None):
        object.__setattr__(self, "seen", seen if seen is not None else [])

    def __setattr__(self, k, v):
        if k == "enabled":
            self.seen.append(("enabled", v))

    def __getattr__(self, name):
        def call(*a, **k):
            self.seen.append((name, a, k.get("text")))
            return _Layout(self.seen)
        return call


def test_both_pages_draw_in_every_state_with_the_same_rows(scene):
    from fresing_render.blender import ui_maker_workshop as UW
    OMP, MS, MW, _ = _mods()

    def shape(draw):
        lay = _Layout()
        draw(lay)
        return lay, [x[0] for x in lay.seen]

    ctx = bpy.context
    MS.make(scene, 20.0, 12.0, 6.0)
    bpy.ops.fresing.ws_preset_save("EXEC_DEFAULT", name="Bay")
    key = next(e for e in OMP.rows() if e.path).key
    f = MS.form()
    shapes = []
    for k in ("builtin:FACTORY", key, "gone.frsurr"):
        f.preset = k
        lay, kinds = shape(lambda la: OMP.draw_simple(la, ctx, f))
        shapes.append(kinds)
        assert ("operator", ("fresing.ws_make",), None) in lay.seen
    assert shapes[0] == shapes[1] == shapes[2]                       # the panel stays still
    a = shape(lambda la: OMP.draw_more(la, ctx, scene))[1]
    MW.remove(scene)
    b = shape(lambda la: OMP.draw_more(la, ctx, scene))[1]
    assert a == b
    lay, _k = shape(lambda la: UW.draw_building(la, ctx, scene, None))
    assert any(x[0] == "menu" for x in lay.seen)
    lay, _k = shape(lambda la: UW.draw_walls(la, ctx, scene, None))
    assert any(x[0] == "menu" for x in lay.seen)
    lay, _k = shape(lambda la: OMP._menu(la, "fresing.ws_preset_use"))
    assert sum(x[0] == "operator" for x in lay.seen) == 5


def test_save_as_environment(scene, tmp_path):
    """Task 0625d: the workshop as one collection in an Environments folder, the project left as it was; used in a new
    project it stands round the machine's place."""
    from fresing_render.blender import locations, ops_library_keep
    OMP, _MS, MW, MP = _mods()
    assert not bpy.ops.fresing.ws_environment_save.poll()             # no workshop yet
    folder = tmp_path / "Environments"
    folder.mkdir()
    was = [dict(m) for m in locations.mine_list("environments")]
    locations.state()["mine"]["environments"] = [{"path": str(folder), "on": True, "ready": False}]
    locations.made(str(folder))
    try:
        assert bpy.ops.fresing.ws_preset_use(key="builtin:ASSEMBLY") == {"FINISHED"}
        lamps = len(MW.lamp_positions(scene, MW.get(scene)))
        coll = MW.collection(scene, make=False)
        coll.hide_viewport = True                                     # a hidden workshop is saved whole all the same
        count = lambda: (len(bpy.data.objects), len(bpy.data.meshes), len(bpy.data.collections),  # noqa: E731
                         len(bpy.data.libraries))
        before, text = count(), scene.fresing.maker.workshop
        assert bpy.ops.fresing.ws_environment_save("EXEC_DEFAULT", name="Hall 9") == {"FINISHED"}
        assert bpy.ops.fresing.ws_environment_save("EXEC_DEFAULT", name="Hall 9") == {"FINISHED"}
        assert count() == before and scene.fresing.maker.workshop == text and coll.hide_viewport
        path = folder / "Hall 9" / "Hall 9.blend"
        assert path.is_file() and (folder / "Hall 9" / "preview.png").is_file()
        assert (folder / "Hall 9 (2)" / "Hall 9.blend").is_file()      # nothing is overwritten
        info = ops_library_keep.blend_contents(str(path))
        assert info["kinds"] == ["environment", "prop"] and info["collections"] == 1
        assert not info["missing"] and not info["outside"]
        with bpy.data.libraries.load(str(path)) as (src, dst):
            dst.collections = list(src.collections)
        got = dst.collections[0]
        meshes = [o for o in got.objects if o.type == "MESH"]
        lights = [o for o in got.objects if o.type == "LIGHT"]
        assert meshes and lamps and len(lights) == lamps and len({o.data for o in lights}) == 1
        assert not any(o.animation_data or o.modifiers or o.constraints for o in got.objects)
        for bad in ("", "a/b"):
            with pytest.raises(P.PresetError):
                if not bad:
                    bpy.data.scenes.new("empty")
                    MP.save_environment(bpy.data.scenes["empty"], "x")
                else:
                    MP.save_environment(scene, bad)
    finally:
        locations.state()["mine"]["environments"] = was
