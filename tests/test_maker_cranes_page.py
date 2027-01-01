"""Task 0623b: the Workshop tab's step 6 Cranes (``blender/ops_maker_cranes.py``, ``ui_maker_workshop.draw_cranes``) and
the Simple page's Overhead crane tick – the picked crane's ``FRMaker.crane_*`` fields (get / set into its entry of the
workshop's text), Add crane by the room's size (the owner's Q7: 5 t one girder up to 12 m span, else 10 t two – and a
size typed afterwards is kept through a workshop change), the colour search, a second crane, Remove, the crane's line
that is always drawn. Blender as a Python module.

    ~/venv/bin/python -m pytest -q tests/test_maker_cranes_page.py
"""

from __future__ import annotations

import time

import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402

from test_ui_maker_workshop import Recorder  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _mods():
    from fresing_render.blender import maker_cranes, maker_workshop, ops_maker_cranes, ui_maker_workshop
    return maker_workshop, maker_cranes, ops_maker_cranes, ui_maker_workshop


def _hall(w=30.0, d=18.0, eaves=8.0):
    from fresing_render.blender import ui, workspaces
    MW, _, K, P = _mods()
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    MW.forget()
    P.forget()
    ui.FOLDS.clear()
    K.SAID.update(line="", cid="")
    K.set_add_room("")
    MW.new_from(sc, W.rectangle(w, d, eaves=eaves, name="Workshop", doors=False))
    sc.fresing.maker.mode = "MORE"
    return sc


def _entry(sc, i=0):
    MW, _, _, _ = _mods()
    return MW.get(sc).cranes[i]


def _draw(sc):
    _, _, _, P = _mods()
    errors = []
    lay = Recorder(errors)
    P.one_open(sc)
    P.draw(lay, bpy.context)
    assert not errors, errors
    return lay.seen


def test_add_by_the_rooms_size_and_the_size_typed_afterwards_is_kept():
    MW, MC, K, _ = _mods()
    sc = _hall(30.0, 18.0)                                         # span ~16.6 m: the bigger crane
    assert bpy.ops.fresing.ws_crane_add() == {"FINISHED"}
    mk = sc.fresing.maker
    assert mk.pick == "crane k1"
    assert _entry(sc)["cranes"][0] == {"capacity_t": 10.0, "girders": 2}
    assert (mk.crane_capacity, mk.crane_girders) == (10.0, "TWO")
    assert set(MC.roots(sc)) == {"k1"}
    sc = _hall(14.0, 10.0, eaves=6.0)                              # a narrow hall: span <= 12 m
    bpy.ops.fresing.ws_crane_add()
    mk = sc.fresing.maker
    p = K.placed_of(sc, "k1")
    assert p.made and p.crane.span <= 12.0
    assert _entry(sc)["cranes"][0] == {"capacity_t": 5.0, "girders": 1}
    # Q7: the size can be changed by hand afterwards, and a workshop change keeps it
    mk.crane_capacity = 3.0
    mk.crane_girders = "TWO"
    assert _entry(sc)["cranes"][0] == {"capacity_t": 3.0, "girders": 2}
    mk.pick = "room r1"
    mk.room_eaves = 7.0
    mk.pick = "crane k1"
    assert _entry(sc)["cranes"][0] == {"capacity_t": 3.0, "girders": 2}
    assert (mk.crane_capacity, mk.crane_girders) == (3.0, "TWO")
    assert K.placed_of(sc, "k1").crane.capacity_t == 3.0 and K.placed_of(sc, "k1").made


def test_each_field_goes_into_the_text_and_comes_back():
    MW, _, K, _ = _mods()
    sc = _hall()
    bpy.ops.fresing.ws_crane_add()
    mk = sc.fresing.maker
    mk.crane_name = "Bay crane"
    mk.crane_hook_low = 1.2
    mk.crane_control = "RADIO"
    mk.crane_remote = False
    mk.crane_walkway = "YES"
    own = _entry(sc)["cranes"][0]
    assert own["name"] == "Bay crane" and own["hook_low"] == pytest.approx(1.2)
    assert (own["control"], own["remote"], own["walkway"]) == ("RADIO", False, "YES")
    assert (mk.crane_name, mk.crane_control, mk.crane_remote, mk.crane_walkway) == ("Bay crane", "RADIO", False, "YES")
    assert mk.crane_hook_low == pytest.approx(1.2)
    # the runway's own: what carries it, the rail as high as fits or typed
    assert mk.crane_on == "AUTO" and mk.crane_rail_auto
    fit = mk.crane_rail_z
    assert fit == pytest.approx(K.placed_of(sc, "k1").rail_fit, abs=1e-5) and fit > 3.0
    mk.crane_on = "WALLS"
    assert _entry(sc)["on"] == "walls" and mk.crane_on == "WALLS"
    mk.crane_rail_auto = False                                    # unticked: the height it had is typed in
    assert _entry(sc)["rail_z"] == pytest.approx(round(fit, 2))
    mk.crane_rail_z = 5.0
    assert _entry(sc)["rail_z"] == pytest.approx(5.0) and not mk.crane_rail_auto
    assert K.placed_of(sc, "k1").crane.rail_z == pytest.approx(5.0)
    mk.crane_rail_auto = True
    assert _entry(sc)["rail_z"] is None and mk.crane_rail_z == pytest.approx(K.placed_of(sc, "k1").rail_fit, abs=1e-5)
    mk.crane_bay = 2
    assert _entry(sc)["bay"] == 2 and mk.crane_bay == 2
    assert mk.crane_room == "r1"
    assert MW.get(sc).cranes[0]["id"] == "k1"
    # nothing picked: the fields read their start values and write nothing
    mk.pick = ""
    text = mk.workshop
    mk.crane_capacity = 30.0
    assert mk.workshop == text and mk.crane_capacity == 10.0


def test_the_colour_search_and_its_start_colour():
    _, _, K, _ = _mods()
    sc = _hall()
    bpy.ops.fresing.ws_crane_add()
    mk = sc.fresing.maker
    assert K.colour_words(sc, "colour").startswith("RAL 1003")
    assert K.colour_words(sc, "colour_trolley").startswith("as the bridge")
    assert bpy.ops.fresing.ws_crane_ral(section="colour", code="5010") == {"FINISHED"}
    assert bpy.ops.fresing.ws_crane_ral(section="colour_hook", code="3000") == {"FINISHED"}
    own = _entry(sc)["cranes"][0]
    assert (own["colour"], own["colour_hook"]) == ("RAL 5010", "RAL 3000")
    assert K.colour_words(sc, "colour_trolley") == "as the bridge"
    assert K.colour_text(sc, "colour_trolley") == "RAL 5010"
    assert K.colour_words(sc, "colour_hook") == "RAL 3000 Flame red"
    r, g, b = mk.crane_paint_hook
    assert r > 0.3 and g < 0.05 and b < 0.05                      # flame red, in Blender's linear numbers
    bpy.ops.fresing.ws_crane_ral(section="colour_hook", code="START")
    bpy.ops.fresing.ws_crane_ral(section="colour", code="START")
    own = _entry(sc)["cranes"][0]
    assert own["colour_hook"] == "" and own["colour"] == "RAL 1003"
    assert K.colour_words(sc, "colour_hook") == "as the bridge" and K.colour_text(sc, "colour_hook") == "RAL 1003"
    assert bpy.ops.fresing.ws_crane_ral(section="nonsense", code="3000") == {"CANCELLED"}


def test_a_second_crane_and_remove():
    MW, MC, K, _ = _mods()
    sc = _hall()
    bpy.ops.fresing.ws_crane_add()
    mk = sc.fresing.maker
    mk.crane_capacity = 16.0
    assert bpy.ops.fresing.ws_crane_second() == {"FINISHED"}
    assert mk.pick == "crane k1.2" and K.crane_ids(sc) == ["k1", "k1.2"]
    assert _entry(sc)["cranes"][1]["capacity_t"] == 16.0           # the second takes the first's size
    assert _entry(sc)["cranes"][1]["name"] == "Overhead crane 2"
    assert set(MC.roots(sc)) == {"k1", "k1.2"}
    assert K.row_state(sc, "k1.2") == "16 t · on the same runway"
    assert not bpy.ops.fresing.ws_crane_second.poll()             # two on a runway at most
    mk.crane_capacity = 8.0                                        # the second's own size
    assert [c["capacity_t"] for c in _entry(sc)["cranes"]] == [16.0, 8.0]
    assert bpy.ops.fresing.ws_crane_remove() == {"FINISHED"}
    assert mk.pick == "" and K.crane_ids(sc) == ["k1"] and set(MC.roots(sc)) == {"k1"}
    assert not bpy.ops.fresing.ws_crane_remove.poll()             # nothing picked
    mk.pick = "crane k1"
    bpy.ops.fresing.ws_crane_remove()                              # the last one: the runway goes too
    assert MW.get(sc).cranes == [] and MC.roots(sc) == {}


def test_the_step_draws_its_rows_fields_and_line():
    MW, _, K, P = _mods()
    sc = _hall()
    seen = _draw(sc)
    assert "6  Cranes" in [t for _i, t, _e in seen["ops"]]
    assert P.state_of(sc, MW.get(sc), "cranes") == "no crane"
    P.ui.fold_set(P.FOLD + "cranes", True)
    seen = _draw(sc)
    assert ("fresing.ws_crane_add", "Add crane", True) in seen["ops"] and "crane_add_room" in seen["props"]
    bpy.ops.fresing.ws_crane_add()
    sc.fresing.maker.pick = "crane k1"
    seen = _draw(sc)                                              # the pick opens step 6
    assert P.open_steps(sc)["cranes"]
    assert ("fresing.ws_show", "Overhead crane", True) in seen["ops"]
    assert {"crane_name", "crane_capacity", "crane_girders", "crane_hook_low", "crane_room", "crane_rail_auto",
            "crane_rail_z", "crane_on", "crane_bay", "crane_control", "crane_remote", "crane_walkway",
            "crane_paint_bridge", "crane_paint_trolley", "crane_paint_hook", "crane_paint_runway"} <= set(seen["props"])
    ops = {i for i, _t, _e in seen["ops"]}
    assert {"fresing.ws_crane_second", "fresing.ws_crane_remove", "fresing.ws_crane_ral"} <= ops
    lead = [(i, t) for i, t, _e in seen["ops"] if t == "Lift and move"]
    assert lead and lead[0][0] in ("fresing.ws_crane_lead", "fresing.ws_later")   # greyed until 0623c's is there
    assert "Fits." in seen["labels"]
    assert P.state_of(sc, MW.get(sc), "cranes") == "1 crane"
    # a crane that cannot stand says why on its line (eaves too low), the line is still the same row
    sc.fresing.maker.pick = "room r1"
    sc.fresing.maker.room_eaves = 2.6
    sc.fresing.maker.pick = "crane k1"
    seen = _draw(sc)
    line = K.problem_line(sc, "k1")
    assert line != "Fits." and line in seen["labels"] and K.problem_stops(sc, "k1")
    assert "not made" in K.row_state(sc, "k1")


def test_a_refused_change_shows_on_the_cranes_line(monkeypatch):
    MW, MC, K, _ = _mods()
    sc = _hall()
    bpy.ops.fresing.ws_crane_add()

    def refuse(*a, **k):
        raise MW.WorkshopError("No, not like that.")
    monkeypatch.setattr(MC, "set_crane", refuse)
    sc.fresing.maker.crane_capacity = 20.0
    assert K.problem_line(sc, "k1") == "No, not like that." and K.problem_stops(sc, "k1")
    monkeypatch.undo()
    sc.fresing.maker.crane_capacity = 20.0
    assert K.problem_line(sc, "k1") == "Fits."


def test_the_simple_pages_crane_tick():
    from fresing_render.blender import maker_simple
    MW, MC, K, _ = _mods()
    sc = _hall()
    line = maker_simple.make(sc, 30.0, 18.0, 8.0, crane=True)
    assert "With a 10 t double-girder crane" in line, line
    assert _entry(sc)["cranes"][0] == {"capacity_t": 10.0, "girders": 2} and set(MC.roots(sc)) == {"k1"}
    line = maker_simple.make(sc, 12.0, 9.0, 6.0, crane=True)        # replaces the workshop, with a small crane
    assert "With a 5 t single-girder crane" in line, line
    assert len(MW.get(sc).cranes) == 1 and set(MC.roots(sc)) == {"k1"}
    line = maker_simple.make(sc, 14.0, 10.0, 6.0)                  # no tick: no crane
    assert "crane" not in line and MW.get(sc).cranes == [] and MC.roots(sc) == {}
    line = maker_simple.make(sc, 8.0, 6.0, 2.5, crane=True)        # a shed: a light crane under its roof (task 0831b)
    assert "t light crane" in line and "Hangs from the roof." in line, line


def test_tooltips_of_the_crane_fields_and_buttons():
    from fresing_render.blender import props
    for name, p in props.FRMaker.bl_rna.properties.items():
        if name.startswith("crane_"):
            assert len(p.description) > 20, name
    for op in ("ws_crane_add", "ws_crane_second", "ws_crane_remove", "ws_crane_ral"):
        assert len(getattr(bpy.ops.fresing, op).get_rna_type().description) > 40, op


def test_draw_time_with_two_cranes():
    _, _, _, P = _mods()
    sc = _hall()
    bpy.ops.fresing.ws_crane_add()
    bpy.ops.fresing.ws_crane_second()
    _draw(sc)
    times = []
    for _ in range(20):
        t0 = time.perf_counter()
        _draw(sc)
        times.append(time.perf_counter() - t0)
    best = sorted(times)[len(times) // 2]
    print(f"page draw, step 6 open with two cranes: median {best * 1000:.2f} ms")
    assert best < 0.005, times


# ------------------------------------------------------------------- task 0834a: runway, doors and a second crane

def _form(sc, **values):
    from fresing_render.blender import maker_simple
    f = maker_simple.form()
    for k in list(f.bl_rna.properties.keys()):
        if k not in ("rna_type", "name"):
            f.property_unset(k)
    for k, v in values.items():
        setattr(f, k, v)
    return f


def test_the_simple_pages_default_hall_with_a_crane_fits_and_says_what_it_did():
    from fresing_render.blender import maker_simple
    from fresing_render.core import workshop_runway as R
    MW, MC, K, _ = _mods()
    sc = _hall()
    _form(sc, crane=True)
    assert bpy.ops.fresing.ws_make() == {"FINISHED"}
    line = maker_simple.SAID["line"]
    assert "runs across the hall, on the other two walls" in line and "\n" not in line
    ws = MW.get(sc)
    p, = R.plan(ws)
    assert p.made and not p.problems and ws.rooms[0].eaves == 6.0 and set(MC.roots(sc)) == {"k1"}
    assert W.check(ws) == []                                       # "Fits." – and it does
    MW.state(sc).pick = f"{K.PICK} k1"
    assert sc.fresing.maker.crane_along == "ACROSS"


def test_an_eaves_height_typed_on_the_page_stays():
    MW, _, _, _ = _mods()
    from fresing_render.blender import units_fields as UF
    for name in ("eaves", UF.name_of(_form(bpy.context.scene), "eaves")):
        sc = _hall()
        f = _form(sc, width=20.0, depth=30.0, crane=True)
        assert not f.is_property_set("eaves")
        setattr(f, name, 6.5)
        assert f.is_property_set("eaves"), name
        assert bpy.ops.fresing.ws_make() == {"FINISHED"}
        assert MW.get(sc).rooms[0].eaves == pytest.approx(6.5)


def test_add_crane_twice_gives_two_on_one_runway_and_a_third_is_refused():
    from fresing_render.core import workshop_runway as R
    MW, MC, K, _ = _mods()
    sc = _hall()
    bpy.ops.ed.undo_push(message="hall")
    for n in (1, 2):
        assert bpy.ops.fresing.ws_crane_add() == {"FINISHED"}
        bpy.ops.ed.undo_push(message=f"crane {n}")
    assert len(MW.get(sc).cranes) == 1 and set(MC.roots(sc)) == {"k1", "k1.2"}
    assert K.picked(sc)[0] == "k1.2" and _entry(sc)["cranes"][1]["name"].endswith(" 2")
    a, b = R.plan(MW.get(sc))
    assert not a.problems and not b.problems
    before = MW.state(sc).workshop
    try:
        assert bpy.ops.fresing.ws_crane_add() == {"CANCELLED"}
    except RuntimeError as exc:                                    # (an operator's error report in the module)
        assert "two cranes" in str(exc)
    assert MW.state(sc).workshop == before
    bpy.ops.ed.undo()                                              # one step: the second crane alone goes
    sc = bpy.context.scene
    assert set(MC.roots(sc)) == {"k1"} and len(_entry(sc)["cranes"]) == 1


def test_the_field_runs_turns_the_runway_and_back():
    from fresing_render.core import workshop_runway as R
    MW, MC, K, P = _mods()
    sc = _hall(30.0, 18.0)
    bpy.ops.fresing.ws_crane_add()
    mk = sc.fresing.maker
    assert mk.crane_along == "ALONG" and "along" not in _entry(sc)
    was = [tuple(r) for r in R.plan(MW.get(sc))[0].rails]
    mk.crane_along = "ACROSS"
    assert _entry(sc)["along"] == "cross"
    p, = R.plan(MW.get(sc))
    bpy.context.view_layer.update()
    root = MC.roots(sc)["k1"]
    for i in range(4):                                             # the model stands where the plan says
        assert tuple(root.matrix_world[i]) == pytest.approx(tuple(p.matrix[i]), abs=1e-4)
    lm, words = MC.lift_and_move(sc, "k1")                          # and Lift and move works on it
    pick, place, _ = MC.lift_points(sc, "k1")
    from fresing_render.blender import workshop_crane as WC
    lm.position = 100.0
    bpy.context.view_layer.update()
    at = WC.hook_point(sc, MC.roots(sc)["k1"])
    assert (at.xy - place.xy).length < 0.02
    assert _draw(sc)
    mk.crane_along = "ALONG"
    assert "along" not in _entry(sc) and [tuple(r) for r in R.plan(MW.get(sc))[0].rails] == was
