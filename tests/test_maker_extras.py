"""Task 1015a in Blender: bridges, quays, fences and gardens of a real place drawn (blender/maker_extras.py), picked and changed on
the page (blender/ops_extras.py), known by "what you changed" and by Make again. Invented places, no network."""

SECS = 192      # until a run has recorded it (task 1022)

import os
import subprocess
import sys
from pathlib import Path

import bpy
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tests")]
from test_make_place import CREDIT, TP, app, make, scene  # noqa: E402,F401

from fresing_render.blender import make_place as MP  # noqa: E402
from fresing_render.blender import maker_extras as MX, maker_falls as MF, maker_terrain as MT, maker_water as MW  # noqa: E402
from fresing_render.blender import ops_extras as OX, ops_real_place as OP, units_fields  # noqa: E402,F401
from fresing_render.core import area_pieces as A, extra_pieces as X, place_store as P, water as W  # noqa: E402

BLENDER = os.path.expanduser("~/blender-5.2.3/blender-5.2.3-linux-x64/blender")


def faces(sc, pid):
    ob = next(o for o in MX.objects(sc) if o[MX.TAG] == pid)
    return ob, len(ob.data.polygons)


def test_every_piece_is_an_object_with_its_looks_and_can_be_changed_alone():
    sc = scene()
    make(side=300.0)
    st = MX.pieces(sc)
    obs = {o[MX.TAG]: o for o in MX.objects(sc)}
    assert set(obs) == {s.id for s in st} and len(st) > 20
    for ob in obs.values():
        me = ob.data
        idx = np.zeros(len(me.polygons), int)
        me.polygons.foreach_get("material_index", idx)
        assert len(me.polygons) and all(me.materials) and idx.max() < len(me.materials) and not me.validate()
    g = [s for s in st if isinstance(s, X.Garden) and s.style == "hedge"]
    # A garden mesh can include a roof higher than the hedge. Compare the
    # same hedge before and after the edit, regardless of the order of plots.
    target = min((s for s in g if s.edges and not s.shed), key=lambda s: s.height)
    neighbour = next(s for s in g if s.id != target.id)
    others = {k: len(o.data.polygons) for k, o in obs.items() if k != target.id}
    top = max(v.co.z for v in obs[target.id].data.vertices)
    MX.change(sc, target.id, height=2.4)
    ob, _n = faces(sc, target.id)
    assert max(v.co.z for v in ob.data.vertices) > top + 0.3
    assert {k: faces(sc, k)[1] for k in others} == others
    assert MP.changes(sc) == ["1 bridge, quay, fence or garden"]
    MX.remove(sc, neighbour.id)
    assert MP.changes(sc) == ["2 bridges, quays, fences or gardens"]
    n = len([s for s in MX.pieces(sc) if isinstance(s, X.Garden)])
    assert MX.remove_gardens(sc) == n and not [s for s in MX.pieces(sc) if isinstance(s, X.Garden)]
    make(side=300.0)                                                  # made again: they are back, nothing is left twice
    assert len(MX.objects(sc)) == len(obs) and MP.changes(sc) == []
    sc.fresing.maker.place_gardens = False
    make(side=300.0)
    assert not [s for s in MX.pieces(sc) if isinstance(s, X.Garden)] and MP.changes(sc) == []


def test_a_change_of_one_piece_never_makes_another_plainer(monkeypatch):
    sc = scene()
    make(side=300.0)
    g = [s for s in MX.pieces(sc) if isinstance(s, X.Garden) and s.style == "hedge"]
    before = {o[MX.TAG]: len(o.data.polygons) for o in MX.objects(sc)}
    monkeypatch.setattr(X, "MOST", 1000)                      # nothing may be fine any more: only the piece that is changed is drawn anew
    MX.change(sc, g[0].id, height=1.9)
    now = {o[MX.TAG]: len(o.data.polygons) for o in MX.objects(sc)}
    assert {k for k in now if now[k] != before[k]} == {g[0].id} and now[g[0].id] < before[g[0].id] / 4


def test_the_pages_buttons():
    sc = scene()
    make(side=300.0)
    st = MX.pieces(sc)
    assert not bpy.ops.fresing.extra_remove.poll() and OX.picked(sc) is None
    g = next(s for s in st if isinstance(s, X.Garden) and s.shed and s.style == "hedge")
    # a look straight down on the lawn finds the garden, on the shed too; far away nothing
    x, y = g.shed[:2]
    assert OX.pick(sc, (x, y, 400.0), (0, 0, -1)) == g.id
    inside = np.mean(g.outline, 0)
    if X._inside(inside[:1], inside[1:], g.outline)[0]:
        assert OX.pick(sc, (*inside, 400.0), (0, 0, -1)) == g.id
    assert OX.pick(sc, (5000.0, 0.0, 400.0), (0, 0, -1)) == ""
    OX.select(sc, g.id)
    assert OX.picked(sc) is g and OX.fields(g)[:2] == ("edge", "height") and "shed" in OX.fields(g)
    assert bpy.ops.fresing.extra_change("EXEC_DEFAULT", edge="wood", height=1.1, path=bool(g.path), shed=False) == {"FINISHED"}
    now = OX.picked(sc)
    assert (now.style, round(now.height, 3), now.shed) == ("wood", 1.1, ()) and bool(now.path) == bool(g.path)
    assert bpy.ops.fresing.extra_remove() == {"FINISHED"} and OX.picked(sc) is None
    assert g.id not in {s.id for s in MX.pieces(sc)}
    assert bpy.ops.fresing.extra_no_gardens() == {"FINISHED"} and bpy.ops.fresing.extra_no_gardens() == {"CANCELLED"}


def test_a_fence_becomes_a_wall_with_the_same_gate_and_a_quay_loses_its_bollards():
    sc = scene()
    MT.make(sc, 80.0, 60.0, 0.5, centre=(0.0, 0.0))
    MX.add(sc, A.Fence(points=((-20, 0), (20, 0)), style="mesh", gates=((10.0, 3.0, "swing", 1.0),), id="fence 1"))
    OX.select(sc, "fence 1")
    assert bpy.ops.fresing.extra_change("EXEC_DEFAULT", style="stone", height=1.3) == {"FINISHED"}
    st = OX.picked(sc)
    assert isinstance(st, X.Barrier) and st.style == "stone" and [tuple(g)[:2] for g in st.gates] == [(10.0, 3.0)]
    ob, _n = faces(sc, "fence 1")
    v = np.array([v.co + ob.location for v in ob.data.vertices])
    assert not (np.abs(v[:, 0] + 10.0) < 1.2).any()                  # nothing stands in the gate
    MX.add(sc, A.Quay(points=((-20, -15), (20, -15)), level=-1.0, top=0.5, id="quay 1"))
    many = faces(sc, "quay 1")[1]
    OX.select(sc, "quay 1")
    assert bpy.ops.fresing.extra_change("EXEC_DEFAULT", bollards=False, fenders=True, ladders=True) == {"FINISHED"}
    assert OX.picked(sc).bollards == 0 and OX.picked(sc).fenders > 0 and faces(sc, "quay 1")[1] < many


def test_a_waterfall_or_rapid_of_the_users_own_is_named_before_the_place_is_made_again():
    """Found by task 1011c: Make again threw them away without a word."""
    sc = scene()
    make(side=200.0)
    t = MT.current(sc)
    z = float(t.height(0.0, -60.0))
    MW.add(sc, W.River(id="own river", points=((-40.0, -60.0), (0.0, -60.0), (0.0, -60.0), (40.0, -60.0)),
                       levels=(z, z - 0.1, z - 1.6, z - 1.7), width=4.0, depth=0.8))
    was = MP._stamp(sc)
    from fresing_render.core import place_fit as PF
    assert PF.changed(was, MP._stamp(sc)) == []
    MF.add(sc, MF.places(sc)[0].fall)
    assert PF.changed(was, MP._stamp(sc)) == ["waterfalls or rapids"]
    first = MP._stamp(sc)
    MF.change(sc, MF.choices(sc)[0].id, kind="rapid")
    assert "waterfalls or rapids" in PF.changed(first, MP._stamp(sc))
    assert "waterfalls or rapids" in MP.changes(sc)


def test_a_picked_piece_is_let_go_when_another_place_stands_there():
    """The numbers start again with every place: "garden 1" of the new one is another garden, and Remove must not take it."""
    sc = scene()
    make(side=300.0)
    g = next(s for s in MX.pieces(sc) if isinstance(s, X.Garden))
    OX.select(sc, g.id)
    assert OX.picked(sc) is g
    OP._on_undo()
    assert OX.picked(sc) is None and not bpy.ops.fresing.extra_remove.poll()
    OX.select(sc, g.id)
    make(name="port", side=300.0)
    MX.remove(sc, g.id)
    MX.add(sc, A.Fence(points=((-20, 0), (20, 0)), style="mesh", id=g.id))        # another piece of that name
    assert OX.picked(sc) is None and not bpy.ops.fresing.extra_remove.poll()


def test_a_deeper_deck_that_hangs_too_low_is_refused_and_nothing_changes():
    sc = scene()
    MT.make(sc, 120.0, 60.0, 0.5, centre=(0.0, 0.0))
    MX.add(sc, X.Bridge(points=((-30, 0), (30, 0)), levels=(6.0, 6.0), piers=(20.0, 40.0), free=((30.0, 4.4),), over="Under",
                        id="bridge 1"))
    OX.select(sc, "bridge 1")
    n = faces(sc, "bridge 1")[1]
    assert bpy.ops.fresing.extra_change("EXEC_DEFAULT", depth=5.0, railing=False) == {"CANCELLED"}
    st = OX.picked(sc)
    assert st.depth == 1.0 and st.railing and faces(sc, "bridge 1")[1] == n
    assert bpy.ops.fresing.extra_change("EXEC_DEFAULT", depth=1.2, railing=False) == {"FINISHED"}
    assert round(OX.picked(sc).depth, 3) == 1.2 and not OX.picked(sc).railing


@pytest.mark.parametrize("gardens", (True, False))
@pytest.mark.parametrize("far", (True, False))
def test_every_choice_of_gardens_and_far_land(gardens, far):
    from fresing_render.blender import place_far as PL
    sc = scene()
    sc.fresing.maker.place_gardens = gardens
    OP.set_up_test(sc, side=300.0, far=far)
    st = MX.pieces(sc)
    assert bool([s for s in st if isinstance(s, X.Garden)]) == gardens
    assert {o[MX.TAG] for o in MX.objects(sc)} == {s.id for s in st} and MP.changes(sc) == []
    assert bool(PL.stands(sc)) == far
    if far:
        OP.check_far(sc)


@pytest.mark.skipif(not os.path.exists(BLENDER), reason="no real Blender here")
def test_undo_redo_save_and_open_in_a_real_blender(tmp_path):
    packages = os.path.dirname(np.__path__[0])          # a bare Blender has no manifold3d
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python-exit-code", "7", "--python", str(ROOT / "tests" / "extras_undo_child.py"),
                        "--", str(ROOT), str(tmp_path), packages], capture_output=True, text=True, timeout=300)
    lines = [x for x in r.stdout.splitlines() if x.startswith(("CHECK", "DONE"))]
    assert lines and lines[-1] == "DONE 0", "\n".join([x for x in lines if "FAIL" in x] or [r.stdout[-3000:], r.stderr[-3000:]])


def test_a_yard_made_among_many_parts_has_none_of_a_halls_looks():
    """1006i's rule holds in the quick way of a place too: a wall's mesh starts with every kind's look, a yard's with none."""
    from fresing_render.blender import maker_workshop as MW
    scene()
    with MW.looks_kept():
        wall, slab = MW._new_mesh(MW.PREFIX + "wall w1"), MW._new_mesh(MW.PREFIX + "yard y1")
        assert len(wall.materials) == len(MW.W.KIND_IDS) and len(slab.materials) == 0
    assert "FR workshop slots" not in bpy.data.meshes
    for me in (wall, slab):
        bpy.data.meshes.remove(me)


def test_free_boards_and_scene_month_use_the_changed_objects():
    sc = scene()
    MT.make(sc, 60., 60., 1., centre=(0., 0.))
    MX.add(sc, X.Barrier(points=((-4., 0.), (4., 0.)), id="front", style="wood"))
    OX.select(sc, "front")
    assert bpy.ops.fresing.extra_change("EXEC_DEFAULT", style="boards_lying", height=2.4, thickness=.028, board=.07,
                                        gap=.06, post="steel", layout_face="both") == {"FINISHED"}
    st = OX.picked(sc)
    assert st.details == dict(board=.07, thickness=.028, gap=.06, post="steel", layout="both")
    assert bpy.ops.fresing.extra_change("EXEC_DEFAULT", style="hornbeam", height=1.6, cut="last", wire=True,
                                        season="scene", width=.8) == {"FINISHED"}
    st = OX.picked(sc)
    assert st.thick == pytest.approx(.8) and st.details == {"cut": "last", "wire": True}
    ob, leafy = faces(sc, "front")
    sc.fresing.weather.real_month = "1"
    assert st.season == "scene" and len(ob.data.polygons) != leafy
    assert any("brown" in m.name.lower() for m in ob.data.materials)
    sc.fresing.weather.real_month = "7"
    assert len(ob.data.polygons) == leafy
    assert bpy.ops.fresing.extra_change("EXEC_DEFAULT", style="brick", height=.4, width=.215) == {"FINISHED"}
    assert OX.picked(sc).thick == pytest.approx(.215)
    for style in ("mesh", "palisade"):
        assert bpy.ops.fresing.extra_change("EXEC_DEFAULT", style=style, height=.4) == {"FINISHED"}
        assert OX.picked(sc).height == pytest.approx(.4)
