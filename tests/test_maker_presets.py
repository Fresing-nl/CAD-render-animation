"""Task 0625a (from prep P0625): a saved workshop in Blender – save the tab's workshop with its DXF plan, use it in
another project (same settings, same plan place, layers and fade), a PDF page's plan with its snapping lines, a photo,
the four built-in halls round the test mill, Add to the one there, the presets list, where it came from (the travel
check), and another project's workshop through Add model from project's hidden listing. Blender as a Python module.

    ~/venv/bin/python -m pytest -q tests/test_maker_presets.py
"""

from __future__ import annotations

import json
import os
import time

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_presets as P  # noqa: E402

TIMES: dict = {}


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()
    print("\nP0625 times:", json.dumps({k: round(v, 4) for k, v in TIMES.items()}))


def _mods():
    from fresing_render.blender import maker_plan, maker_presets, maker_workshop, models_listing
    return maker_workshop, maker_plan, maker_presets, models_listing


def _fresh():
    MW, *_ = _mods()
    bpy.ops.wm.read_homefile(use_empty=True)
    MW.forget()
    return bpy.context.scene


@pytest.fixture(scope="module")
def saved(tmp_path_factory):
    MW, MP, MS, _ = _mods()
    folder = tmp_path_factory.mktemp("p0625")
    sc = _fresh()
    MW.set_up_test(sc, str(folder))              # the DXF hall of 0619 + walls / doors from its layers (0620e)
    sc.fresing.maker.plan.x += 3.0               # the plan moved by the user: the place must travel
    sc.fresing.maker.plan.fade = 0.35
    for ly in sc.fresing.maker.plan.layers:      # a layer unticked: the ticks travel too
        if ly.name == "S-GRID":
            ly.use = False
    MP.apply_place(sc)
    t = time.perf_counter()
    path = MS.save(sc, "Hall 3", str(folder))
    TIMES["save"] = time.perf_counter() - t
    text = sc.fresing.maker.workshop
    plan = MS.plan_choices(sc)
    blend = str(folder / "source.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend, copy=True)
    return {"path": path, "text": text, "plan": plan, "blend": blend, "folder": folder}


def _plain(data: dict) -> dict:
    """A workshop's settings without the token ``use`` puts in (``maker_presets.SOURCE_KEY``; ``more`` keys are
    top-level keys of ``to_data``)."""
    return {k: v for k, v in data.items() if k != "source_key"}


def test_a_saved_workshop_comes_back_the_same(saved):
    MW, MP, MS, _ = _mods()
    got = P.read(saved["path"])
    assert got.name == "Hall 3" and got.plan["kind"] == "DXF" and b"SECTION" in got.plan_bytes[:40]
    TIMES["file_kb"] = os.path.getsize(saved["path"]) / 1024
    sc = _fresh()
    t = time.perf_counter()
    MS.use(sc, got, where="own")
    TIMES["use"] = time.perf_counter() - t
    ws = MW.get(sc)
    assert _plain(W.to_data(ws)) == dict(json.loads(saved["text"]), name="Hall 3")
    assert len(MW.objects(sc)) > 5
    p = sc.fresing.maker.plan
    assert p.kind == "DXF" and abs(p.x - saved["plan"]["x"]) < 1e-6 and abs(p.unit_m - saved["plan"]["unit_m"]) < 1e-9
    assert abs(p.y - saved["plan"]["y"]) < 1e-6 and abs(p.turn - saved["plan"]["turn"]) < 1e-9
    assert {ly.name: ly.use for ly in p.layers} == saved["plan"]["layers"] and not saved["plan"]["layers"]["S-GRID"]
    assert abs(p.fade - 0.35) < 1e-6 and abs(p.object.color[3] - 0.35) < 1e-6
    assert len(MP.native_lines(sc)) > 0           # snapping lines of the ticked layers
    src = MS.source_of(sc)
    assert src is not None and src["name"] == "Hall 3"
    assert not bpy.data.libraries


def test_a_built_in_hall_and_add_to_it(saved):
    MW, MP, MS, _ = _mods()
    sc = _fresh()
    t = time.perf_counter()
    MS.use(sc, P.builtin("ASSEMBLY"))
    TIMES["builtin"] = time.perf_counter() - t
    assert len(MW.get(sc).rooms) == 1 and MW.get(sc).rooms[0].eaves >= 11.0
    other = P.placed(P.read(saved["path"]).workshop, to=(60.0, 0.0))
    MS.use(sc, P.Saved("workshop", "Hall 3", other), how="add", where="own")
    ws = MW.get(sc)
    assert len(W.layout(ws)) == 2 and len({w.id for w in ws.walls}) == len(ws.walls)


def test_another_projects_workshop_through_the_listing(saved):
    MW, MP, MS, ML = _mods()
    sc = _fresh()
    t = time.perf_counter()
    got = ML.read(saved["blend"])               # what Add model from project reads: one small text
    TIMES["listing_read"] = time.perf_counter() - t
    entry = got["scenes"][0]["workshop"]
    TIMES["listing_ws_kb"] = len(json.dumps(entry)) / 1024
    assert entry["text"] == saved["text"] and entry["plan"]["dxf"]
    t = time.perf_counter()
    MS.bring_from_project(sc, saved["blend"], entry, where="own")
    TIMES["bring"] = time.perf_counter() - t
    assert MW.get(sc) is not None and _plain(W.to_data(MW.get(sc))) == json.loads(saved["text"])
    assert MS.source_of(sc)["level"] == "project" and MS.source_of(sc)["file"] == "source.blend"
    assert sc.fresing.maker.plan.kind == "DXF" and abs(sc.fresing.maker.plan.x - saved["plan"]["x"]) < 1e-6
    assert not bpy.data.libraries                # nothing of the other project stays linked


# ------------------------------------------------------------------------------------------------- task 0625a: more

def test_a_pdf_plan_comes_back_with_its_snapping_lines(tmp_path):
    from fresing_render.core import plan as PL
    if not PL.have_pdf():
        pytest.skip("no pypdfium2")
    MW, MP, MS, _ = _mods()
    sc = _fresh()
    MP.set_up_test(sc, str(tmp_path), "PDF", in_picture=False)
    MW.new_from(sc, W.rectangle(40.0, 22.0, 7.0, "flat", name="PDF hall"))
    before = np.array(MP.native_lines(sc))
    place = MP.placement(sc)
    p0 = sc.fresing.maker.plan
    size, page, pages = tuple(p0.image.size), p0.page, p0.pages
    assert len(before) > 4
    path = MS.save(sc, "PDF hall", str(tmp_path))
    got = P.read(path)
    assert got.plan["kind"] == "PDF" and got.plan["file"] == "plan.png" and got.plan_lines is not None
    sc = _fresh()
    MS.use(sc, got, where="own")
    assert MS.LAST["notes"] == []
    p = sc.fresing.maker.plan
    assert p.kind == "PDF" and tuple(p.image.size) == size and (p.page, p.pages) == (page, pages)
    assert MP.placement(sc) == place or all(abs(a - b) < 1e-6 for a, b in zip(
        (place.unit_m, place.turn, place.x, place.y), (p.unit_m, p.turn, p.x, p.y)))
    after = np.array(MP.native_lines(sc))
    assert after.shape == before.shape and np.allclose(after, before, atol=1e-3)
    end = MP.placement(sc).to_floor(float(after[0][0]), float(after[0][1]))
    assert MP.snap(sc, (end[0] + 0.05, end[1]), 0.5)[0] != "none"       # snapping works after a use


def test_a_photo_plan_comes_back_as_it_came(tmp_path):
    MW, MP, MS, _ = _mods()
    sc = _fresh()
    img = bpy.data.images.new("photo", 64, 48, alpha=True)
    img.pixels.foreach_set(np.random.default_rng(3).random(64 * 48 * 4).astype(np.float32))
    f = str(tmp_path / "hall photo.png")
    img.filepath_raw, img.file_format = f, "PNG"
    img.save()
    bpy.data.images.remove(img)
    MP.load(sc, f)
    MW.new_from(sc, W.rectangle(12.0, 8.0, 5.0, "flat", name="Photo hall"))
    sc.fresing.maker.plan.unit_m = 0.25
    raw = open(f, "rb").read()
    path = MS.save(sc, "Photo hall", str(tmp_path))
    got = P.read(path)
    assert got.plan_bytes == raw and got.plan["file"] == "plan.png"
    sc = _fresh()
    MS.use(sc, got, where="own")
    p = sc.fresing.maker.plan
    assert p.kind == "PICTURE" and tuple(p.image.size) == (64, 48) and bytes(p.image.packed_file.data) == raw
    assert abs(p.unit_m - 0.25) < 1e-9 and p.file_name == "hall photo.png"
    # without the plan: the file holds none
    sc2 = _fresh()
    MP.load(sc2, f)
    MW.new_from(sc2, W.rectangle(12.0, 8.0, 5.0, "flat"))
    assert P.read(MS.save(sc2, "No plan", str(tmp_path), keep_plan=False)).plan is None


@pytest.fixture(scope="module")
def mill():
    """A project with the test mill (draft), saved once; each test opens it."""
    import tempfile
    sc = _fresh()
    here = os.path.dirname(os.path.abspath(__file__))
    assert bpy.ops.fresing.import_step(filepath=os.path.join(here, "data", "test_mill.step"),
                                       quality="draft") == {"FINISHED"}
    folder = tempfile.mkdtemp(prefix="p0625-mill-")
    blend = os.path.join(folder, "mill.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend, copy=True)
    return blend


def _open(blend):
    MW, *_ = _mods()
    bpy.ops.wm.open_mainfile(filepath=blend)
    MW.forget()
    return bpy.context.scene


def test_the_four_halls_round_the_test_mill(mill):
    from fresing_render.blender import logic
    from fresing_render.core import surroundings as S
    MW, MP, MS, _ = _mods()
    sc = _open(mill)
    roots = MW.machine_roots(sc)
    assert roots
    was = {r.name: r.matrix_world.copy() for r in roots}
    parts = {o.name: o.matrix_world.copy() for o in sc.objects if o.type == "MESH"}
    lo, hi = logic.cached_bounds(sc)
    size = tuple(float(v) for v in (np.asarray(hi) - np.asarray(lo)))
    assert MS.model_size(sc) == pytest.approx(size)
    mid = MS.models_middle(sc)
    for entry in [e for e in MS.presets() if e.builtin]:
        t = time.perf_counter()
        MS.use(sc, MS.load(entry, sc))
        TIMES["hall_" + entry.builtin] = time.perf_counter() - t
        ws = MW.get(sc)
        hx, hy, hh = S.hall_size(entry.builtin, *size)
        x0, y0, x1, y1 = P.bounds(ws)
        assert (x1 - x0, y1 - y0) == pytest.approx((2 * hx, 2 * hy), abs=1e-6), entry.builtin
        assert ws.rooms[0].eaves == pytest.approx(hh)
        assert [p.sentence() for p in W.check(ws) if p.stops] == [], entry.builtin
        assert P.main_room_middle(ws) == pytest.approx(mid, abs=1e-6)       # round the machine
        assert MS.source_of(sc)["level"] == "builtin"
    for r in MW.machine_roots(sc):                       # the machine never moved (0468)
        assert r.matrix_world == was[r.name]
    for name, m in parts.items():
        ob = sc.objects.get(name)
        if ob is not None and not ob.name.startswith("FR "):
            assert ob.matrix_world == m, name


def test_replace_and_add_never_move_the_machine(mill, saved):
    MW, MP, MS, _ = _mods()
    sc = _open(mill)
    was = {r.name: r.matrix_world.copy() for r in MW.machine_roots(sc)}
    MS.use(sc, P.builtin("CNC", MS.model_size(sc)))
    n = len(W.layout(MW.get(sc)))
    t = time.perf_counter()
    MS.use(sc, P.read(saved["path"]), how="add", where="own")
    TIMES["add_mill"] = time.perf_counter() - t
    assert len(W.layout(MW.get(sc))) > n
    assert MS.source_of(sc)["level"] == "builtin"        # Add keeps the source of the one that was there
    t = time.perf_counter()
    MS.use(sc, P.read(saved["path"]), how="replace", where="model")
    TIMES["replace_mill"] = time.perf_counter() - t
    assert P.main_room_middle(MW.get(sc)) == pytest.approx(MS.models_middle(sc), abs=1e-6)
    for r in MW.machine_roots(sc):
        assert r.matrix_world == was[r.name]


def test_the_presets_list_and_the_travel_check_line(tmp_path, monkeypatch, saved):
    import shutil

    from fresing_render.blender import locations
    from fresing_render.core import locations as L
    MW, MP, MS, _ = _mods()
    monkeypatch.setenv(locations.ENV, str(tmp_path / "config" / L.STATE_FILE))
    monkeypatch.setattr(locations, "documents", lambda: str(tmp_path / "Docs"))
    locations.forget()
    try:
        mine = tmp_path / "My workshops"
        mine.mkdir()
        assert locations.add_mine("surroundings", str(mine))
        shutil.copy(saved["path"], mine / "Hall 3.frsurr")
        (mine / "notes.txt").write_text("not a workshop")
        locations.wait_reach()
        got = MS.presets()
        assert [e.builtin for e in got[:4]] == ["FACTORY", "CNC", "ASSEMBLY", "WAREHOUSE"]
        assert [(e.name, e.level, e.badge) for e in got[4:]] == [("Hall 3", "mine", "Mine")]
        sc = _fresh()
        MS.use(sc, MS.load(got[4], sc), where="own")
        src = MS.source_of(sc)
        assert src["level"] == "mine" and src["file"] == "Hall 3.frsurr" and len(src["sha256"]) == 64
        assert MW.travel_item(sc).name == "Hall 3"        # Mine: no word about the company
        stamp = json.loads(sc.fresing.maker.source)
        stamp["level"] = "company"
        sc.fresing.maker.source = json.dumps(stamp)
        assert MW.travel_item(sc).name == "Hall 3 (your company's saved workshop Hall 3.frsurr)"
        MW.new_from(sc, W.rectangle(10.0, 8.0, 4.0, "flat", name="Shed"))   # another workshop: the source is gone
        assert MS.source_of(sc) is None and MW.travel_item(sc).name == "Shed"
    finally:
        locations.forget()


def test_the_listing_follows_a_workshop_change(tmp_path):
    from fresing_render.blender import copy as CP
    MW, MP, MS, ML = _mods()
    sc = _fresh()
    MW.new_from(sc, W.rectangle(10.0, 8.0, 4.0, "flat", name="First"))
    f = str(tmp_path / "p.blend")
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "open.blend"))
    bpy.ops.wm.save_as_mainfile(filepath=f, copy=True)
    assert json.loads(ML.read(f)["scenes"][0]["workshop"]["text"])["name"] == "First"
    ws = MW.copy(sc)
    ws.name = "Second"
    MW.new_from(sc, ws)
    assert CP.listing_key() is not None
    bpy.ops.wm.save_as_mainfile(filepath=f, copy=True)
    assert json.loads(ML.read(f)["scenes"][0]["workshop"]["text"])["name"] == "Second"


def test_save_refuses_in_words(tmp_path):
    MW, MP, MS, _ = _mods()
    sc = _fresh()
    with pytest.raises(P.PresetError, match="no workshop"):
        MS.save(sc, "x", str(tmp_path))
    MW.new_from(sc, W.rectangle(10.0, 8.0, 4.0, "flat"))
    for bad in ("a/b", "CON", "x:y"):
        with pytest.raises(P.PresetError):
            MS.save(sc, bad, str(tmp_path))
