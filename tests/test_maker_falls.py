"""Task 0850a: waterfalls, weirs and rapids in the scene (blender/maker_falls.py) – they stand in the river's own drops,
follow it, leave no datablock behind, save only the choices, play from the time alone (backwards too), and a project
without one is drawn as before. ``tests/falls_undo_child.py`` does the real undo / redo and save / open in a real Blender.

    ~/venv/bin/python -m pytest -q tests/test_maker_falls.py
"""

from __future__ import annotations

import os
import subprocess

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
import steady  # noqa: E402
from fresing_render.core import falls as F  # noqa: E402
from fresing_render.core import water as W  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
PACKAGES = os.path.dirname(np.__path__[0])          # a bare Blender has no manifold3d
BLENDER = os.path.expanduser("~/blender-5.2.3/blender-5.2.3-linux-x64/blender")


def MT():
    from fresing_render.blender import maker_terrain
    return maker_terrain


def MW():
    from fresing_render.blender import maker_water
    return maker_water


def MF():
    from fresing_render.blender import maker_falls
    return maker_falls


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    for m in (MT(), MW(), MF()):
        m.register()
    yield
    for m in (MF(), MW(), MT()):
        m.unregister()
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def site(drops=((-6.0, 2.0), (14.0, 1.0)), width=5.0):
    """A straight river with these drops down a valley."""
    from fresing_render.blender import panel_cache, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    MT().forget()
    MW().forget()
    MF().forget()
    panel_cache.drop()
    t = MT().make(sc, 80.0, 56.0, 0.5, centre=(0.0, 0.0))
    X, _Y = t.grid(t._all())
    z = np.full(X.shape, 4.0)
    pts, lv, now = [(-38.0, 0.0)], [3.2], 3.1
    for x, h in drops:
        z = z - h * (X > x)
        pts += [(x, 0.0), (x, 0.0)]
        lv += [now, now - h]
        now -= h + 0.02
    t.base += z.astype(np.float32)
    t._changed(t._all())
    MT().update(sc)
    MW().add(sc, W.River(id="river 1", points=(*pts, (38.0, 0.0)), levels=(*lv, now), width=width, depth=0.8))
    return sc, t


def points(ob, evaluated=False):
    if evaluated:
        g = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).evaluated_geometry()
        data = g.pointcloud if g.pointcloud is not None else g.mesh
        at = data.attributes["position"].data
    else:
        at = ob.data.attributes["position"].data
    co = np.zeros(len(at) * 3, np.float32)
    at.foreach_get("vector", co)
    return co.reshape(-1, 3)


def area(ob):
    me = ob.data
    a = np.zeros(len(me.polygons), np.float32)
    me.polygons.foreach_get("area", a)
    return float(a.sum())


def counts():
    return {k: len(getattr(bpy.data, k)) for k in ("objects", "meshes", "materials", "node_groups", "collections")}


# ------------------------------------------------------------------------------------------------

def test_a_river_without_a_fall_is_as_before():
    """The hooks change nothing until a fall is added: the river's mesh is ``core/water``'s own, nothing is made."""
    sc, t = site()
    river = MW().objects(sc)["river 1"]
    V, Fa, _A = W.surface_mesh(t, MW().water(sc).body("river 1"))
    assert np.allclose(points(river), V, atol=1e-6) and len(river.data.polygons) == len(Fa)
    assert MF().collection(sc) is None and not any("fall" in g.name for g in bpy.data.node_groups)
    assert [(p.choice, p.proposed) for p in MF().places(sc)] == [(None, "waterfall"), (None, "waterfall")]


def test_add_change_and_remove_leave_nothing_behind():
    sc, _t = site()
    before, whole = counts(), area(MW().objects(sc)["river 1"])
    calm = MW().objects(sc)["river 1"].data.materials[0].get(MW().MAT_KEY)
    falls = [p.fall for p in MF().places(sc)]
    a = MF().add(sc, falls[0])
    b = MF().add(sc, falls[1], "weir", gate=0.5)
    assert (a.id, a.kind, b.id) == ("fall 1", "waterfall", "fall 2")
    obs = MF().objects(sc)
    assert {p for c, p in obs if c == "fall 1"} == {"rock", "water", "drops", "mist"}
    assert {p for c, p in obs if c == "fall 2"} >= {"concrete", "steel", "water", "drops"}
    for ob in obs.values():
        assert ob.hide_select and ob.get("fr_kind") is None and ob.get("fr_env") is None
        assert ob.name.startswith("FR fall") and len(ob.data.vertices)
    assert area(MW().objects(sc)["river 1"]) < whole - 40                        # the falls draw those pieces themselves
    assert MW().objects(sc)["river 1"].data.materials[0].get(MW().MAT_KEY) != calm           # its bank and its calm speed
    rocks = points(obs["fall 1", "rock"]).copy()
    MF().shuffle(sc, "fall 1")
    assert not np.array_equal(points(MF().objects(sc)["fall 1", "rock"]), rocks)
    MF().change(sc, "fall 1", seed=1)
    assert np.array_equal(points(MF().objects(sc)["fall 1", "rock"]), rocks)
    MF().change(sc, "fall 2", kind="waterfall")
    assert {p for c, p in MF().objects(sc) if c == "fall 2"} == {"rock", "water", "drops", "mist"}
    assert MF().remove(sc, "fall 1") and MF().remove(sc, "fall 2") and not MF().remove(sc, "fall 9")
    assert abs(area(MW().objects(sc)["river 1"]) - whole) < 0.01
    assert MW().objects(sc)["river 1"].data.materials[0].get(MW().MAT_KEY) == calm      # the river looks as it always did
    after = counts()
    assert after["objects"] == before["objects"] and after["meshes"] == before["meshes"] and after["collections"] == before["collections"]
    assert not [m.name for m in bpy.data.materials if m.get(MF().look.RIVER_KEY)]


def test_refusals_are_in_words():
    sc, _t = site()
    f = MF().places(sc)[0].fall
    with pytest.raises(F.FallError):
        MF().add(sc, f, "geyser")
    with pytest.raises(F.FallError):
        MF().add(sc, f, water=9)
    with pytest.raises(F.FallError):
        MF().change(sc, "fall 7", water=1)
    MW().remove(sc, "river 1")
    with pytest.raises(F.FallError):
        MF().add(sc, f)
    assert MF().collection(sc) is None


def test_the_falls_follow_their_river():
    sc, _t = site()
    for p in MF().places(sc):
        MF().add(sc, p.fall)
    built = MF().STATS["built"]
    MW().refresh(sc)
    assert MF().STATS["built"] == built and MF().STATS["written"] == 0              # nothing changed: nothing worked out
    r = MW().bodies(sc)[0]
    low = points(MF().objects(sc)["fall 1", "drops"])[:, 2].max()
    lv = list(r.levels)
    MW().move(sc, "river 1", levels=[lv[0], lv[1] - 0.4, *lv[2:]])
    assert abs(points(MF().objects(sc)["fall 1", "drops"])[:, 2].max() - (low - 0.4)) < 0.1
    # its level dragged down until nothing drops: the fall is gone but not forgotten …
    MW().move(sc, "river 1", levels=[lv[0], lv[2], *lv[2:]])
    assert not [k for k in MF().objects(sc) if k[0] == "fall 1"] and len(MF().choices(sc)) == 2
    assert {p for c, p in MF().objects(sc) if c == "fall 2"} == {"rock", "water", "drops", "mist"}
    # … and back
    MW().move(sc, "river 1", levels=lv)
    assert {c for c, _p in MF().objects(sc)} == {"fall 1", "fall 2"}
    # the river moved sideways: both go along
    MW().move(sc, "river 1", points=[(x, y + 6.0) for x, y in r.points])
    assert abs(np.median(points(MF().objects(sc)["fall 1", "drops"])[:, 1]) - 6.0) < 1.0
    MW().remove(sc, "river 1")
    assert MF().collection(sc) is None and not MF().choices(sc)


def test_the_ground_beside_a_fall_changed():
    sc, t = site()
    MF().add(sc, MF().places(sc)[0].fall)
    built = MF().STATS["built"]
    for _ in range(3):
        t.dab("raise", 30.0, 20.0, 3.0, 1.0)
    MT().update(sc)
    assert MF().STATS["built"] == built                                          # far away: nothing
    for _ in range(3):
        t.dab("raise", -5.0, 4.5, 2.0, 1.0)
    MT().update(sc)
    assert MF().STATS["built"] == built + 1


def test_taking_the_terrain_away_takes_the_falls():
    sc, _t = site()
    MF().add(sc, MF().places(sc)[0].fall)
    MT().remove(sc)
    assert not [o.name for o in bpy.data.objects if o.get(MF().TAG)]


def test_played_from_the_time_alone():
    """The same frame gives the same drops, forwards or backwards; another frame others; nothing is baked, no driver
    runs Python."""
    sc, _t = site()
    MF().add(sc, MF().places(sc)[0].fall, detail="simple")
    ob = MF().objects(sc)["fall 1", "drops"]
    got = {}
    for f in (40, 41, 4000, 41, 40, -20):
        sc.frame_set(f)
        P = points(ob, evaluated=True)
        if f in got:
            assert np.array_equal(P, got[f])
        got[f] = P
    assert all(len(P) > 1000 for P in got.values())
    assert len(got[40]) != len(got[41]) or not np.allclose(got[40], got[41])
    for P in got.values():
        assert P[:, 2].max() < 3.6 and P[:, 2].min() > 0.7
    for ids in (bpy.data.objects, bpy.data.materials, bpy.data.node_groups):
        for i in ids:
            for owner in (i, getattr(i, "node_tree", None)):
                ad = getattr(owner, "animation_data", None)
                for d in (ad.drivers if ad else ()):
                    assert d.driver.is_simple_expression or d.driver.type != "SCRIPTED"


def test_no_two_moments_of_a_picture_have_the_same_number_of_points():
    """The veil over 6 of 100 frames of the clip: a torn mesh with by chance the same number of points at two moments was
    smeared by the motion blur. The weir's water does not tear: its points stay the same ones and it blurs."""
    sc, _t = site()
    MF().add(sc, MF().places(sc)[0].fall, detail="simple")
    MF().add(sc, MF().places(sc)[1].fall, "weir", detail="simple")
    obs = MF().objects(sc)
    blur = 0.25                                                                    # Cycles: a shutter of half a frame
    counts = {k: [] for k in ((c, p) for c in ("fall 1", "fall 2") for p in ("water", "mist"))}
    for f in (12, 13, 28, 54, 60, 72):
        for k in counts:
            counts[k].append([])
        for sub in (0, 1, 2):
            at = f + (sub - 1) * blur
            sc.frame_set(int(at // 1), subframe=at % 1)
            for k, rows in counts.items():
                rows[-1].append(len(points(obs[k], evaluated=True)))
    for k in (("fall 1", "water"), ("fall 1", "mist"), ("fall 2", "mist")):
        for row in counts[k]:
            marks = {q % MF().look.PAD for q in row}
            assert len(marks) == 3 and max(row) - min(row) < 3 * MF().look.PAD, (k, row)
            steps = sorted((b - a) % MF().look.PAD for a, b in zip(row, row[1:]))  # a quarter frame = 10 ms = 200 ticks
            assert all(abs(s - blur / sc.render.fps / MF().look.TICK) <= 2 for s in steps), (k, row, steps)
    assert len({q for row in counts["fall 2", "water"] for q in row}) == 1


def test_the_water_moves_and_joins_the_river():
    sc, _t = site()
    MF().add(sc, MF().places(sc)[1].fall, "weir", detail="simple")
    ob = MF().objects(sc)["fall 1", "water"]
    sc.frame_set(10)
    a = points(ob, evaluated=True)
    sc.frame_set(14)
    b = points(ob, evaluated=True)
    end = points(ob)[:, 0].max()
    assert len(a) == len(b) and 0.02 < np.abs(a - b).max() < 1.0
    edge = a[:, 0] > end - 0.05
    assert np.abs(a[edge] - b[edge]).max() < 1e-3                                 # still where the river's own mesh starts
    m = ob.data.materials[0]
    river = MW().objects(sc)["river 1"].data.materials[0]
    assert m != river and m.get(MF().look.RIVER_KEY) and m.get(MW().MAT_TAG) is None
    assert len(m.node_tree.nodes) > len(river.node_tree.nodes)


def test_two_falls_close_together_and_a_very_low_one():
    sc, _t = site(((-6.0, 1.5), (-1.0, 1.2), (12.0, 0.4)))
    ps = MF().places(sc)
    assert [p.proposed for p in ps] == ["waterfall", "waterfall", "rapid"]
    for p in ps:
        MF().add(sc, p.fall, "waterfall")
    assert "rapid" in MF().places(sc)[2].words[0]
    obs = MF().objects(sc)
    assert {c for c, _p in obs} == {"fall 1", "fall 2", "fall 3"}
    upper = points(obs["fall 1", "water"])
    assert upper[:, 0].max() < 2.5


def test_ready_in_five_seconds():
    """The study took 11-29 s; the goal is 5 s on the web machine for a fall as in its pictures."""
    sc, _t = site()
    f = MF().places(sc)[0].fall
    MF()._MADE.clear()
    t0 = steady.start(steady.own_cpu)
    MF().add(sc, f)
    assert steady.since(t0) < 5.0


def test_only_the_choices_are_saved(tmp_path):
    sc, _t = site()
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "a.blend"), compress=False)
    for p in MF().places(sc):
        MF().add(sc, p.fall)
    n = {k: len(ob.data.vertices) for k, ob in MF().objects(sc).items()}
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "b.blend"), compress=False)
    assert {k: len(ob.data.vertices) for k, ob in MF().objects(sc).items()} == n     # written back after the save
    more = os.path.getsize(tmp_path / "b.blend") - os.path.getsize(tmp_path / "a.blend")
    assert more < 3_000_000                                                      # (the materials; the meshes are ~100 MB)
    MF()._MADE.clear()
    bpy.ops.wm.open_mainfile(filepath=str(tmp_path / "b.blend"))
    sc = bpy.context.scene
    assert {k: len(ob.data.vertices) for k, ob in MF().objects(sc).items()} == n
    assert [c.kind for c in MF().choices(sc)] == ["waterfall", "waterfall"]


@pytest.mark.skipif(not os.path.exists(BLENDER), reason="no real Blender here")
def test_undo_redo_in_a_real_blender(tmp_path):
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python-exit-code", "7", "--python", os.path.join(HERE, "falls_undo_child.py"),
                        "--", REPO, str(tmp_path), PACKAGES], capture_output=True, text=True, timeout=400)
    text = r.stdout + r.stderr
    assert r.returncode == 0 and "DONE 0" in text, text[-4000:]


def test_a_level_dragged_away_and_back_keeps_the_fall_at_its_own_drop():
    sc, t = site()
    river = MW().bodies(sc)[0]
    P, L = river.points, list(river.levels)
    MF().add(sc, MF().places(sc)[0].fall, detail="simple")
    MW().move(sc, "river 1", points=P, levels=(L[0], 1.2, *L[2:]))
    assert all(p.choice is None for p in MF().places(sc))
    MW().move(sc, "river 1", points=P, levels=L)
    assert [p.choice is not None for p in MF().places(sc)] == [True, False]


def test_a_fall_that_cannot_be_made_leaves_the_river(monkeypatch):
    sc, t = site()
    monkeypatch.setattr(MF().F, "build", lambda st: (_ for _ in ()).throw(RuntimeError("no")))
    MF().add(sc, MF().places(sc)[0].fall, seed=4711)
    assert len(MW().objects(sc)) == 1 and not MF().objects(sc)


def layers(sc, xy):
    """Per point how many water surfaces lie over it: the river's own, the moving water's and the falls'."""
    from fresing_render.blender import moving_water as M
    n = np.zeros(len(xy), int)
    obs = [MW().objects(sc)["river 1"], *(ob for (_c, part), ob in MF().objects(sc).items() if part == "water")]
    sheet = M.objects(sc).get("river 1")
    for ob in obs + ([sheet] if sheet is not None else []):
        me = ob.data
        me.calc_loop_triangles()
        T = np.zeros(3 * len(me.loop_triangles), np.int32)
        me.loop_triangles.foreach_get("vertices", T)
        A, B, C = np.moveaxis(points(ob).astype(float)[T.reshape(-1, 3)][:, :, :2], 1, 0)
        d = (B[:, 0] - A[:, 0]) * (C[:, 1] - A[:, 1]) - (B[:, 1] - A[:, 1]) * (C[:, 0] - A[:, 0])
        ok = np.abs(d) > 1e-12
        A, B, C, d = A[ok], B[ok], C[ok], d[ok]
        for k, (x, y) in enumerate(xy):
            u = ((x - A[:, 0]) * (C[:, 1] - A[:, 1]) - (y - A[:, 1]) * (C[:, 0] - A[:, 0])) / d
            v = ((B[:, 0] - A[:, 0]) * (y - A[:, 1]) - (B[:, 1] - A[:, 1]) * (x - A[:, 0])) / d
            n[k] += bool(((u > 0) & (v > 0) & (u + v < 1)).any())
    return n


@pytest.fixture()
def moving():
    from fresing_render.blender import moving_water as M
    M.forget()
    M.register()
    yield M
    M.forget()
    M.unregister()


@pytest.mark.parametrize("first", ["fall", "water"])
def test_moving_water_and_a_fall_never_lie_on_each_other(first, moving):
    """A pile below a fall, its window over the fall's own water: one surface everywhere, whichever came first, and
    each one's cut stays when the other is written again or taken away (0850a's cut and 0862's hole in one mesh)."""
    sc, _t = site(drops=((-6.0, 2.0),))
    sc.frame_start, sc.frame_end = 1, 3
    bpy.ops.mesh.primitive_cylinder_add(radius=0.35, depth=6.0, location=(8.0, 0.4, 1.0), vertices=16)
    pile = bpy.context.object
    pile.name = "Pile"
    if first == "fall":
        MF().add(sc, MF().places(sc)[0].fall)
    moving.settings(sc)
    assert moving.add(sc, [pile]) == [pile]
    moving.prepare(sc)
    if first == "water":
        MF().add(sc, MF().places(sc)[0].fall)
        moving.prepare(sc)
    sc.frame_set(2)
    rt = moving.runtime(sc)
    patch = rt.areas[0].patch
    pieces = MW().cut_out(sc, "river 1")
    assert patch.cut and patch.pieces == tuple(tuple(tuple(map(float, c)) for c in q) for q in pieces)
    assert any("waterfall" in w for w in rt.left)
    rng = np.random.default_rng(3)
    xy = np.stack([rng.uniform(-30, 30, 1500), rng.uniform(-1.9, 1.9, 1500)], 1)
    from fresing_render.core import moving_water as CM
    # the way down itself is no single surface seen from above: rocks stand in it, the sheet bends over
    off = (xy[:, 0] < -9.0) | (xy[:, 0] > 0.5)
    n = layers(sc, xy[off])
    assert (n == 1).mean() > 0.995, np.unique(n, return_counts=True)
    ends = np.array([(CM.outside(q, xy[:, 0], xy[:, 1])) for q in pieces]).min(0)
    x0, _y0, x1, _y1 = patch.rect
    near = (np.abs(ends) < 0.15) & (xy[:, 0] > x0) & (xy[:, 0] < x1)
    assert off[near].all()
    # at the seam the moving water is the river's own height: no step
    sheet = points(moving.objects(sc)["river 1"])
    at = np.abs(np.array([CM.outside(q, sheet[:, 0], sheet[:, 1]) for q in pieces]).min(0)) < 1e-4
    river = MW().bodies(sc)[0]
    assert at.sum() > 10 and np.abs(sheet[at, 2] - river.surface(sheet[at, 0], sheet[at, 1])).max() < 0.005
    # the river written again for one keeps the other's cut
    whole = area(MW().objects(sc)["river 1"])
    MW().cut(sc, "river 1")
    assert abs(area(MW().objects(sc)["river 1"]) - whole) < 1e-3
    MF().remove(sc, "fall 1")
    moving.prepare(sc)
    sc.frame_set(3)
    assert not moving.runtime(sc).areas[0].patch.cut
    assert (layers(sc, xy[off]) == 1).mean() > 0.995
    MF().add(sc, MF().places(sc)[0].fall)
    moving.remove(sc, [pile])
    moving.plan(sc)
    assert moving.objects(sc) == {} or not len(moving.objects(sc)["river 1"].data.polygons)
    assert (layers(sc, xy[off]) == 1).mean() > 0.995


def test_a_hull_whose_window_goes_along_says_it_too(moving):
    """Task 0862e (found in reading 1011c): a barge that sails to the foot of a fall has a small window that goes along with her; the
    cut lies in her whole way, and there the note was asked for in the window."""
    from fresing_render.blender import moving_water_harbour as MB
    from fresing_render.core import moving_water_hulls as CH
    sc, _t = site(drops=((-20.0, 1.0),), width=7.0)
    MF().add(sc, MF().places(sc)[0].fall)
    level = float(MW().bodies(sc)[0].surface(np.array([25.0]), np.array([0.0]))[0])
    hull = MB.barge(sc, (30.0, 0.0, level), 180.0, long=5.0, beam=1.6, draught=0.3, rail=0.3, hold=False)
    sc.frame_start, sc.frame_end = 1, 200
    hull.keyframe_insert("location", frame=1)
    hull.location.x = -12.0
    hull.keyframe_insert("location", frame=200)
    bpy.context.view_layer.update()
    moving.settings(sc).cells = "CM10"
    assert moving.add(sc, [hull]) == [hull]
    moving.settings(sc).parts[0].body = "HULL"
    moving.prepare(sc)
    rt = moving.runtime(sc)
    patch = rt.areas[0].patch
    whole = CH.base(patch)
    assert whole is not patch, (patch.nx, patch.ny, patch.dx, rt.areas[0].win, rt.left)
    assert whole.cut and whole.pieces and not patch.cut
    assert any("waterfall" in w for w in rt.left), rt.left
    sc.frame_set(3)
    moving.sync(sc)
    ob = moving.objects(sc)["river 1"]
    from fresing_render.core import moving_water as CM
    xy = points(ob)[:, :2]
    assert min(float(CM.outside(q, xy[:, 0], xy[:, 1]).min()) for q in whole.pieces) > -1e-4         # (nor is it drawn there)
