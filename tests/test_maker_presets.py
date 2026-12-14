"""Prep P0625 (prototype): a saved workshop in Blender – save the tab's workshop with its DXF plan, use it in another
project (same settings, same plan place), a built-in hall, Add to the one there, and another project's workshop
through Add model from project's hidden listing. Blender as a Python module.

    ~/venv/bin/python -m pytest -q tests/test_maker_presets.py
"""

from __future__ import annotations

import json
import os
import time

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
    MP.apply_place(sc)
    t = time.perf_counter()
    path = MS.save(sc, "Hall 3", str(folder))
    TIMES["save"] = time.perf_counter() - t
    text = sc.fresing.maker.workshop
    plan = MS.plan_choices(sc)
    blend = str(folder / "source.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend, copy=True)
    return {"path": path, "text": text, "plan": plan, "blend": blend, "folder": folder}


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
    assert W.to_data(ws) == dict(json.loads(saved["text"]), name="Hall 3")
    assert len(MW.objects(sc)) > 5
    p = sc.fresing.maker.plan
    assert p.kind == "DXF" and abs(p.x - saved["plan"]["x"]) < 1e-6 and abs(p.unit_m - saved["plan"]["unit_m"]) < 1e-9
    assert {ly.name: ly.use for ly in p.layers} == saved["plan"]["layers"]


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
    assert MW.get(sc) is not None and W.to_data(MW.get(sc)) == json.loads(saved["text"])
    assert sc.fresing.maker.plan.kind == "DXF" and abs(sc.fresing.maker.plan.x - saved["plan"]["x"]) < 1e-6
    assert not bpy.data.libraries                # nothing of the other project stays linked
