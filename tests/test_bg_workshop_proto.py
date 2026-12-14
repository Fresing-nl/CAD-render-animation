"""PROTOTYPE tests (prep P0639, branch ``prep/0639-workshop-crane`` – never merged): the one-click background
"Workshop with overhead crane" as a maker workshop sized round the machine. Writes its numbers to
tasks/0639_prep/numbers.json when FR_P0639_NUMBERS is set.

    FR_P0639_NUMBERS=tasks/0639_prep/numbers.json ~/venv/bin/python -m pytest -q -s tests/test_bg_workshop_proto.py
"""

from __future__ import annotations

import json
import os
import time

import numpy as np
import pytest

from fresing_render.core import bg_workshop as BG
from fresing_render.core import surroundings as S
from fresing_render.core import workshop as W
from fresing_render.core import workshop_crane as C
from fresing_render.core import workshop_runway as R

NUMBERS: dict = {}
DATA = os.path.join(os.path.dirname(__file__), "..", "fresing_render", "data")
MACHINES = {"bench 1.2 x 0.8 x 1.4": (1.2, 0.8, 1.4), "test mill 2.5 x 2.2 x 2.8": (2.5, 2.2, 2.8),
            "frame 8 x 4 x 4": (8.0, 4.0, 4.0), "big 14 x 9 x 9": (14.0, 9.0, 9.0),
            "too wide 10 x 34 x 6": (10.0, 34.0, 6.0)}


def _box(w, d, h, at=(3.0, -2.0, 0.0)):
    lo = (at[0] - w / 2, at[1] - d / 2, at[2])
    return lo, (lo[0] + w, lo[1] + d, at[2] + h)


@pytest.fixture(scope="module", autouse=True)
def numbers():
    yield NUMBERS
    out = os.environ.get("FR_P0639_NUMBERS")
    if out:
        with open(out, "w") as f:
            json.dump(NUMBERS, f, indent=1, sort_keys=True)


# ---------------------------------------------------------------------------------------------- the plan (no Blender)

@pytest.mark.parametrize("name", list(MACHINES))
def test_the_hall_fits_round_the_machine_and_the_hook_clears_it(name):
    w, d, h = MACHINES[name]
    lo, hi = _box(w, d, h)
    t0 = time.perf_counter()
    p = BG.plan(lo, hi)
    dt = time.perf_counter() - t0
    L, Wd, eaves = p.hall
    stops = [q for q in W.check(p.ws) if q.stops]
    assert not stops, [q.sentence() for q in stops]
    placed = R.plan(p.ws)
    assert len(placed) == 1 and placed[0].matrix
    c = placed[0].crane
    s = C.sizes(c)
    # the machine inside the hall, with aisles; the crane spans the hall
    ox, oy = p.origin
    assert ox + BG.LOAD_BAY <= lo[0] and hi[0] <= ox + L - BG.WELD_BAYS + 1e-6
    if Wd < BG.MAX_WIDTH:
        assert oy + BG.AISLE_Y <= lo[1] and hi[1] <= oy + Wd - BG.AISLE_Y
        assert s.hook_high >= h + BG.CLEAR_OVER - 1e-6, (s.hook_high, h)
    else:
        assert p.notes, "a hall at its widest says so"
    # contents never in the machine's space
    keep = (w / 2 + 1.2, d / 2 + 1.2, 99.0)
    assert not any(S.overlaps_keepout(sh, keep) for sh in p.contents)
    NUMBERS[f"plan {name}"] = {"hall_m": [round(v, 2) for v in p.hall], "span_m": round(c.span, 2),
                               "rail_m": round(c.rail_z, 2), "hook_high_m": round(s.hook_high, 2),
                               "capacity_t": p.capacity_t, "plan_s": round(dt, 3), "shapes": len(p.contents),
                               "notes": p.notes}


def test_a_change_in_the_maker_is_seen():
    p = BG.plan(*_box(2.5, 2.2, 2.8))
    ws = W.from_data(json.loads(json.dumps(W.to_data(p.ws))))      # as stored in the project and read back
    assert BG.touched(ws) is False
    ws.rooms[0].eaves += 0.5
    assert BG.touched(ws) is True
    assert BG.touched(W.rectangle(20, 12)) is None                  # the maker's own workshop


# ------------------------------------------------------------------------------------------------- in Blender

bpy = None


@pytest.fixture(scope="module")
def app():
    global bpy
    bpy = pytest.importorskip("bpy")
    import fresing_render
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    from fresing_render.blender import maker_cranes
    maker_cranes.unregister()
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _fresh(tmp_path):
    from fresing_render.blender import maker_workshop, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    maker_workshop.forget()
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_mill.step"), quality="draft") == {"FINISHED"}
    bpy.context.view_layer.update()
    # finding F2 (DESIGN §6): the maker's workshop floor is always z = 0, the test mill's feet stand at z = -0.9 m. The
    # build gives the workshop a floor height; here the mill's root is put on z = 0 first (as "stand on the floor")
    from fresing_render.blender import build, logic
    mn, _mx = logic.cached_bounds(sc)
    NUMBERS["F2 machine feet z"] = round(float(mn[2]), 3)
    for r in build.model_roots(sc):
        r.location.z -= float(mn[2])
    bpy.context.view_layer.update()
    sc.fresing.bounds_valid = False
    return sc


def _pick(sc, kind):
    from fresing_render.blender import world
    t0 = time.perf_counter()
    sc.fresing.background = kind
    world.apply(sc, sc.fresing)
    return time.perf_counter() - t0


def test_the_background_builds_a_maker_workshop_with_a_working_crane(app, tmp_path):
    from fresing_render.blender import bg_workshop, joints, lead_motions, maker_cranes, maker_workshop as MW
    from fresing_render.blender import surroundings as SB
    from fresing_render.blender import workshop_crane as WC
    sc = _fresh(tmp_path)
    box0 = [np.array(v).round(4).tolist() for v in SB._model_box(sc)]
    dt = _pick(sc, "WORKSHOP_CRANE")
    ws = MW.get(sc)
    assert ws is not None and BG.touched(ws) is False
    roots = list(maker_cranes.roots(sc).values())
    assert len(roots) == 1
    croot = roots[0]
    assert all(WC.joint(sc, croot, k) is not None for k in ("bridge", "trolley", "hoist"))
    lm = next((m for m in sc.fresing.lead_motions if m.name == WC.LIFT_AND_MOVE), None)
    assert lm is not None and len(lm.rows) == 4
    # the crane and the doors are no machine: the machine's box is what it was (the background does not grow round
    # its own crane at the next Fit)
    box1 = [np.array(v).round(4).tolist() for v in SB._model_box(sc)]
    assert box0 == box1
    # the machine's floor is the workshop's floor (z = 0 here): the background's floor and the maker's agree
    assert abs(SB.root_object().location.z - 0.0) < 1e-3
    # the lead motion plays: halfway the hook is over the hall, at the end over the machine
    lm.position = 100.0
    bpy.context.view_layer.update()
    hook = WC.hook_point(sc, croot)
    mn, mx = SB._model_box(sc)
    assert mn[0] - 0.5 <= hook.x <= mx[0] + 0.5 and mn[1] - 0.5 <= hook.y <= mx[1] + 0.5 and hook.z > mx[2]
    lm.position = 0.0
    # the walls carry the cut-away keys, the looks end in the cut-away group
    walls = [ob for n, ob in MW.objects(sc).items() if n.startswith("wall")]
    assert walls and all("fr_cut_r" in ob for ob in walls)
    mats = {s.material for ob in walls for s in ob.material_slots if s.material}
    assert any(n.type == "GROUP" and n.node_tree and n.node_tree.name == bg_workshop.GROUP
               for m in mats if m.node_tree for n in m.node_tree.nodes)
    tri = sum(len(ob.data.polygons) for ob in MW.objects(sc).values() if ob.type == "MESH")
    NUMBERS["blender test mill"] = {"apply_s": round(dt, 2), **{k: (round(v, 3) if isinstance(v, float) else v)
                                                                for k, v in bg_workshop.TIMES.items()},
                                    "workshop_faces": tri, "crane": WC.crane_of(croot).to_data()}
    # switching the background away takes the untouched workshop and its crane with it
    dt2 = _pick(sc, "COLOR")
    assert MW.get(sc) is None and not maker_cranes.roots(sc)
    NUMBERS["blender switch away_s"] = round(dt2, 2)


def test_a_workshop_changed_in_the_maker_stays(app, tmp_path):
    from fresing_render.blender import maker_cranes, maker_workshop as MW
    sc = _fresh(tmp_path)
    _pick(sc, "WORKSHOP_CRANE")
    rid = MW.get(sc).rooms[0].id
    MW.set_room(sc, rid, eaves=MW.get(sc).rooms[0].eaves + 1.0)       # the user raises the eaves in the maker
    assert BG.touched(MW.get(sc)) is True
    rail = maker_cranes.roots(sc)
    _pick(sc, "COLOR")
    assert MW.get(sc) is not None and len(maker_cranes.roots(sc)) == 1   # his workshop and its crane stay
