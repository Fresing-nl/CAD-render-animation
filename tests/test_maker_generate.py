"""Task 0860b: **Generate…** in the Surroundings maker (blender/ops_maker_generate.py, ui_maker_generate.py) – every kind
round a machine, Again and Back, the wishes, the question before the user's changes go, several halls outdoors. The real
app's clicks: ``tools/ui_test_maker_generate.py``. Blender as a Python module.

    ~/venv/bin/python -m pytest -q tests/test_maker_generate.py
"""

from __future__ import annotations

import math

import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_gen as G  # noqa: E402
from fresing_render.core import workshop_halls as H  # noqa: E402
from fresing_render.core import workshop_kinds as K  # noqa: E402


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


MS, MT, MW, OG = mod("maker_site"), mod("maker_terrain"), mod("maker_workshop"), mod("ops_maker_generate")


def scene_(at=None, size=2.0, tall=2.0, z=0.0):
    """An empty project; ``at`` = a machine (one box) standing there."""
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    mod("workspaces").use_all(sc)
    MT.forget()
    MS.forget()
    OG.forget()
    mod("panel_cache").drop()
    if at is not None:
        machine(sc, at, size, tall, z)
    return sc


def machine(sc, at=(0.0, 0.0), size=2.0, tall=2.0, z=0.0, name="Machine"):
    build = mod("build")
    root = bpy.data.objects.new(name, None)
    sc.collection.objects.link(root)
    me = bpy.data.meshes.new("box")
    h = size / 2
    me.from_pydata([(x, y, q) for x in (-h, h) for y in (-h, h) for q in (0, tall)], [],
                   [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    ob = bpy.data.objects.new(name + " box", me)
    sc.collection.objects.link(ob)
    ob.parent = root
    root[build.PROP_ROOT] = True
    ob[build.PROP_KIND] = "part"
    root.location = (*at, z)
    bpy.context.view_layer.update()
    mod("panel_cache").drop()
    sc.fresing.bounds_valid = False
    return root


def halls(sc):
    return H.halls(MW.get(sc), MS.buildings(sc))


def sub(sc, i=0):
    return H.pull(MW.get(sc), halls(sc)[i])[0]


def text(sc):
    return sc.fresing.maker.workshop


def stand_alone(sc):
    """The parts in the scene are those of the stored settings, and nothing else."""
    want = set(W.part_names(MW.get(sc), detail=MW.detail(sc))) - MW._leaf_names(MW._claims(MW.get(sc)))
    assert set(MW.objects(sc)) == want


@pytest.mark.parametrize("kind", K.ORDER)
def test_every_kind_round_the_machine(kind):
    sc = scene_(at=(7.0, -3.0), size=1.0, tall=1.5)
    OG.pick_kind(kind)
    OG.generate(sc, "217")
    h, = halls(sc)
    assert (h.rec["kind"], h.rec["seed"]) == (kind, 217)
    assert H.changed(sub(sc)) == (set(), [])                # nothing the app did counts as the user's
    spot = G.spot(sub(sc))
    assert math.hypot(spot["x"] - 7.0, spot["y"] + 3.0) < 0.01
    assert MS.machines_in(sc, h.building) and h.building.name == K.table()[kind]["words"]
    stand_alone(sc)
    again = G.make(kind, "M", 217).ws                       # the same number = the same workshop
    assert {w.id for w in again.walls} == {w.id for w in sub(sc).walls}


def test_again_ten_times_back_to_the_first():
    sc = scene_(at=(0.0, 0.0), size=3.0)
    OG.generate(sc)
    first, seen = text(sc), []
    middle = G._frame_of(sub(sc))
    for i in range(10):
        OG.again(sc)
        seen.append(halls(sc)[0].rec["seed"])
        assert H.fits(G.spot(sub(sc)), (-1.5, -1.5, 1.5, 1.5, 2.0))
        assert MS.machines_in(sc, halls(sc)[0].building)
    stand_alone(sc)
    assert seen == list(range(2, 12))
    for i in range(10):
        OG.back(sc)
    now = halls(sc)[0].rec
    assert now["seed"] == 1
    assert math.dist(G._frame_of(sub(sc))[:2], middle[:2]) < 6.0
    assert set(W.part_names(MW.get(sc))) and len(first) > 100


def test_only_the_looks_and_only_the_things():
    sc = scene_()
    OG.generate(sc, "4")
    was = sub(sc)
    OG.again(sc, "looks")
    rec = halls(sc)[0].rec
    assert G.number_text(rec) == "4-5-4" and OG.number_now(sc) == "4-5-4"
    assert sub(sc).nodes == was.nodes
    OG.again(sc, "things")
    assert G.number_text(halls(sc)[0].rec) == "4-5-5"
    OG.back(sc)
    assert G.number_text(halls(sc)[0].rec) == "4-5-4"
    OG.back(sc)
    assert G.number_text(halls(sc)[0].rec) == "4"
    assert W.to_data(sub(sc))["rooms"] == W.to_data(was)["rooms"]


def test_a_typed_number_and_a_wrong_one():
    sc = scene_()
    f = OG.form()
    f.number = " 4-5-6 "
    OG.generate(sc)
    assert G.number_text(halls(sc)[0].rec) == "4-5-6" == f.number
    f.number = "four"
    before = text(sc)
    with pytest.raises(W.WorkshopError, match="whole number"):
        OG.generate(sc)
    assert text(sc) == before and f.number == "four"
    f.number = ""                                          # emptied: the hall's own again
    assert f.number == "4-5-6"


def test_wishes_hold_whatever_the_number():
    sc = scene_()
    f = OG.form()
    OG.generate(sc)
    came = H.came(sub(sc))
    f.h_eaves = True
    assert f.w_eaves == pytest.approx(came["eaves"], abs=1e-3)   # it starts from what stands there
    f.w_eaves_u = 9.0
    f.w_roof = "flat"
    f.w_crane = "NO"
    f.h_doors = True
    f.w_doors = 1
    assert OG.held_words() == "4 wishes held"
    for _ in range(4):
        OG.again(sc)
        rec, ws = halls(sc)[0].rec, sub(sc)
        assert rec["fixed"] == {"eaves": 9.0, "roof": "flat", "doors": 1, "crane": False}
        assert ws.rooms[0].eaves == 9.0 and ws.rooms[0].roof == "flat" and not ws.cranes
    f.w_roof = "ANY"
    f.h_eaves = False
    assert set(OG.fixed()) == {"doors", "crane"}
    f.w_crane = "TONNES"
    assert OG.fixed()["crane"] == 5.0


def test_a_typed_size_and_what_did_not_fit():
    sc = scene_()
    f = OG.form()
    f.size = "T"
    f.length_u, f.width_u = 48.0, 21.0
    line = OG.generate(sc)
    ws = sub(sc)
    A, B, D = (ws.nodes[k] for k in "ABD")
    assert (math.dist(A, B), math.dist(A, D)) == pytest.approx((48.0, 21.0), abs=0.01)
    assert f.size == "T"
    f.length_u = 390.0                                     # more than a machine shop takes: said, and what is used shown
    line = OG.generate(sc)
    assert "Length" in line and f.length_u == pytest.approx(120.0)
    f.size = "S"
    OG.generate(sc)
    assert "length" not in halls(sc)[0].rec["fixed"]


def test_a_machine_too_big_is_said():
    sc = scene_(at=(0.0, 0.0), size=30.0)
    OG.pick_kind("shed")
    assert "bigger than its free floor" in OG.generate(sc)


def test_the_question_names_what_was_changed():
    sc = scene_(at=(0.0, 0.0))
    assert OG.would_lose(sc) == ("", "")
    OG.generate(sc, "4")
    assert OG.would_lose(sc) == ("", "") == OG.would_lose(sc, "looks")
    ws = MW.get(sc)
    big = next(o for o in ws.openings if o.kind not in ("window", "door"))
    MW.set_opening(sc, big.id, at=big.at + 0.2)
    title, words = OG.would_lose(sc)
    assert "moved a door" in words and title
    assert OG.would_lose(sc, "looks") == ("", "")          # that stays: no question
    OG.again(sc, "looks")
    assert next(o for o in MW.get(sc).openings if o.id == big.id).at == pytest.approx(big.at + 0.2)
    OG.generate(sc)
    assert OG.would_lose(sc) == ("", "")


def test_a_hall_drawn_by_hand_is_asked_about_and_replaced():
    sc = scene_(at=(3.0, 3.0))
    MW.new_from(sc, W.rectangle(20.0, 12.0))
    _title, words = OG.would_lose(sc)
    assert "4 walls" in words
    OG.generate(sc, "8")
    assert len(MS.buildings(sc)) == 1 and halls(sc)[0].rec["seed"] == 8
    stand_alone(sc)


def test_the_ordinary_pages_work_on_it():
    sc = scene_()
    OG.generate(sc, "4")
    ws = MW.get(sc)
    MW.set_room(sc, ws.rooms[0].id, eaves=ws.rooms[0].eaves + 0.5)
    MW.remove_opening(sc, ws.openings[0].id)
    stand_alone(sc)


def test_the_floor_goes_under_a_machine_on_a_hill():
    sc = scene_(at=(0.0, 0.0), z=1.25)
    OG.generate(sc)
    assert halls(sc)[0].building.level == pytest.approx(1.25)
    OG.again(sc)
    assert halls(sc)[0].building.level == pytest.approx(1.25)


def _outdoor(with_machine=False):
    sc = scene_(at=(0.0, 0.0) if with_machine else None)
    MT.make(sc, 400.0, 400.0, 1.0)
    sc.fresing.maker.tab = "OUTDOOR"
    return sc


def test_several_halls_each_with_its_number():
    sc = _outdoor(with_machine=True)
    OG.generate(sc)
    first = halls(sc)[0]
    assert MS.machines_in(sc, first.building)              # the first one stands round the machine
    for kind in ("warehouse", "small"):
        bpy.ops.fresing.ws_generate_new()
        assert OG.target(sc) is None
        OG.pick_kind(kind)
        OG.generate(sc)
    got = halls(sc)
    assert [h.rec["seed"] for h in got] == [1, 2, 3] and len(MS.buildings(sc)) == 3
    assert len({h.building.name for h in got}) == 3
    assert not [p for p in W.check(MW.get(sc)) if p.stops]
    stand_alone(sc)
    kept = [W.to_data(sub(sc, 0)), W.to_data(sub(sc, 2))]
    MS.pick(sc, f"bld {got[1].id}")
    OG.again(sc)
    now = halls(sc)
    assert {h.id for h in now} == {h.id for h in got}         # still the same halls: doors and cranes keep theirs
    assert sorted(h.rec["seed"] for h in now) == [1, 3, 3]
    by = {h.id: i for i, h in enumerate(now)}
    assert [W.to_data(sub(sc, by[got[0].id])), W.to_data(sub(sc, by[got[2].id]))] == kept
    stand_alone(sc)
    name = MS.remove(sc, got[1].id)                        # Remove takes its number and its things along
    assert name and len(halls(sc)) == 2 and len(MW.get(sc).more.get("halls", [])) == 1
    MS.move(sc, got[2].id, 5.0, 3.0)                       # moved as any building: nothing the user is asked about
    MS.pick(sc, f"bld {got[2].id}")
    assert OG.would_lose(sc) == ("", "")
    where = MS.building(sc, got[2].id).middle
    OG.again(sc)
    assert math.dist(MS.building(sc, got[2].id).middle, where) < 0.5 + 3.0


def test_the_buttons_and_the_page():
    sc = scene_(at=(0.0, 0.0))
    ops = bpy.ops.fresing
    assert not ops.ws_generate_again.poll() and not ops.ws_generate_back.poll()
    ops.ws_generate_kind(kind="fabrication")
    ops.ws_generate()
    assert halls(sc)[0].rec["kind"] == "fabrication" and OG.said(sc)[0].startswith("Fabrication hall, number 1")
    ops.ws_generate_again(what="everything")
    assert halls(sc)[0].rec["seed"] == 2
    ops.ws_generate_back()
    assert halls(sc)[0].rec["seed"] == 1
    OG.form().number = "x"
    with pytest.raises(RuntimeError):
        ops.ws_generate()
    assert OG.said(sc)[1]


def test_the_client_views_lock(monkeypatch):
    sc = scene_()
    monkeypatch.setattr(MW, "locked", lambda _s: True)
    with pytest.raises(W.WorkshopError, match="locked"):
        OG.generate(sc)
    assert not MW.has_workshop(sc)


def test_a_crane_that_goes_takes_only_its_rows_of_the_list():
    sc = scene_(at=(0.0, 0.0))
    tree = mod("tree")
    OG.pick_kind("fabrication")
    f = OG.form()
    f.w_crane = "YES"
    OG.generate(sc)
    f.w_crane = "NO"
    rows = len(sc.fresing.tree)
    OG.generate(sc)

    def listed():
        return [(r.obj.name, r.depth, r.parent_index, r.label, r.parts) for r in sc.fresing.tree]
    got = listed()
    assert len(got) < rows and not any("crane" in g[0].lower() for g in got)
    tree.rebuild(sc)
    assert listed() == got


def test_one_bin_leaves_nothing_behind():
    sc = scene_()
    OG.pick_kind("fabrication")
    OG.generate(sc, "1")
    for _ in range(4):
        OG.again(sc)
    assert not [d.name for c in (bpy.data.objects, bpy.data.meshes, bpy.data.collections) for d in c
                if d.name.startswith("FR gone")]
    left = [m.name for m in bpy.data.meshes if m.users == 0]
    assert not left
