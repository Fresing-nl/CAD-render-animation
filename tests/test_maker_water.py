"""Task 0631b: the water on the terrain in the scene (blender/maker_water.py) – one object per body with the sea's own
material and the body's own waves, the depth layer, the tiles' wet band read inside the ground's look groups (no
extra closure), drawn again only when a body changed (a dab away from water costs nothing, a stroke that meets water
draws it at its end), save + open, the walks that must leave the water out, scripts off. Blender as a Python module;
``tests/water_undo_child.py`` does a real undo / redo and an open in a real Blender (background).

    ~/venv/bin/python -m pytest -q tests/test_maker_water.py
"""

from __future__ import annotations

import os
import re
import subprocess
import time

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import sea as S  # noqa: E402
from fresing_render.core import terrain as T  # noqa: E402
from fresing_render.core import water as W  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
PACKAGES = os.path.dirname(np.__path__[0])          # a bare Blender has no manifold3d
BLENDER = os.path.expanduser("~/blender-5.2.3/blender-5.2.3-linux-x64/blender")


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    MT().register()
    MW().register()
    yield
    MW().unregister()
    MT().unregister()
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def MT():
    from fresing_render.blender import maker_terrain
    return maker_terrain


def MW():
    from fresing_render.blender import maker_water
    return maker_water


def _scene():
    from fresing_render.blender import panel_cache, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    MT().forget()
    MW().forget()
    panel_cache.drop()
    return bpy.context.scene


def _site():
    sc = _scene()
    MT().set_up_test(sc)
    t = MW().set_up_test(sc)
    return sc, t


def _points(ob) -> np.ndarray:
    me = ob.data
    co = np.zeros(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


def _wet(ob) -> np.ndarray | None:
    at = ob.data.attributes.get(MW().WET)
    if at is None:
        return None
    a = np.zeros(len(ob.data.vertices), np.float32)
    at.data.foreach_get("value", a)
    return a


# ---------------------------------------------------------------------------------------------------- the objects

def test_one_object_per_body_in_the_water_collection():
    sc, t = _site()
    obs = MW().objects(sc)
    assert set(obs) == {"lake 1", "pond 1", "river 1"}
    coll = MW().collection(sc)
    assert coll.name.startswith(MW().COLL) and coll.name in MT().collection(sc).children
    w = MW().water(sc)
    for b in w.bodies:
        ob = obs[b.id]
        assert ob[MW().TAG] == b.id and ob.hide_select
        assert ob.get("fr_kind") is None and ob.get("fr_env") is None
        V, F, A = W.surface_mesh(t, b)
        assert np.allclose(_points(ob), V, atol=1e-5)
        assert len(ob.data.polygons) == len(F)
        d = np.zeros(len(V), np.float32)
        ob.data.attributes["fr_depth"].data.foreach_get("value", d)
        assert np.allclose(d, A["fr_depth"])
        assert (ob.data.attributes.get("fr_flow") is not None) == (b.kind == "river")
        assert tuple(ob.matrix_world.translation) == (0.0, 0.0, 0.0)
    # the pond's edge lies on its outline (the core cuts it there): every rim point within 0.1 m
    pond = t.stamp("pond 1")
    P = _points(obs["pond 1"])
    d, _s, _n = W._seg_dist(P[:, 0].astype(np.float64), P[:, 1].astype(np.float64), np.asarray(pond.outline, float),
                            True)
    inside = W._inside(P[:, 0], P[:, 1], np.asarray(pond.outline, float))
    assert float(np.max(np.where(inside, 0.0, d))) <= 0.1


def test_the_walks_leave_the_water_out():
    from fresing_render.blender import build, clash, logic, panel_cache, surroundings, web3d
    sc, _t = _site()
    names = {ob.name for ob in MW().objects(sc).values()}
    assert names
    panel_cache.drop()
    assert not names & {ob.name for ob in build.iter_parts(sc)}
    assert not names & {ob.name for ob in clash.objects(sc)}
    tree = logic.Tree(sc)
    assert not names & {o.name for kids in tree.kids.values() for o in kids} and not names & set(tree.kids)
    assert build.model_roots(sc) == [] and panel_cache.part_count(sc) == 0
    parts, marks = web3d.objects(sc)
    assert not names & {o.name for o in parts + marks}
    surroundings.clear(sc)                                         # another background never takes the water away
    assert {ob.name for ob in MW().objects(sc).values()} == names


def test_removing_the_terrain_takes_the_water_away():
    sc, _t = _site()
    mats = {ob.data.materials[0].name for ob in MW().objects(sc).values()}
    MT().remove(sc)
    assert MW().collection(sc) is None
    assert not [c for c in bpy.data.collections if c.get(MW().COLL_TAG)]
    assert not [ob for ob in bpy.data.objects if ob.get(MW().TAG) is not None]
    assert not mats & {m.name for m in bpy.data.materials}


# ---------------------------------------------------------------------------------------------------- the material

def test_a_ponds_material_is_the_seas_with_its_own_waves():
    """One sea (0646): the body's material is ``surroundings._water_material`` fed with ``water.spec_of``'s rows – a
    Sea-lane change that breaks it shows here – plus 0631's depth layer; never the sea's to reuse."""
    from fresing_render.blender import surroundings as SU
    sc, t = _site()
    ob = MW().objects(sc)["pond 1"]
    mat = ob.data.materials[0]
    assert mat.get(MW().MAT_TAG) == "pond 1" and mat.name == "FR water · pond 1"
    b = MW().water(sc).body("pond 1")
    bft, toward = MW().wind(sc)
    spec = W.spec_of(b, t.stamp("pond 1"), bft, toward, t.step)
    rows = S.sines(spec, MW().ROWS)
    import json
    got = json.loads(mat["fr_waves"])
    assert len(got) == MW().ROWS and np.allclose(got, rows, atol=1e-6)
    assert tuple(mat["fr_deep"]) == pytest.approx(W.FRESH[0])
    assert mat.get("fr_env") is None and mat.get(SU.ORDER_KEY) is None          # the sea never takes it as a spare
    assert SU._spare_water(False, True, False, False, False, False, mat.get("fr_sig")) != mat
    nt = mat.node_tree
    assert nt.nodes.get(MW().DEPTH) is not None and nt.nodes.get(MW().DEPTH).attribute_name == "fr_depth"
    out = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputMaterial")
    assert out.inputs["Surface"].links[0].from_node.bl_idname == "ShaderNodeMixShader"
    assert nt.nodes.get("fr_time") is not None                      # the waves move (the sea's time driver)


def test_no_python_driver_anywhere_in_the_water():
    sc, _t = _site()
    n = 0
    for ob in MW().objects(sc).values():
        for owner in (ob, ob.data, ob.data.materials[0], ob.data.materials[0].node_tree):
            ad = getattr(owner, "animation_data", None)
            for fc in (ad.drivers if ad else ()):
                n += 1
                d = fc.driver
                assert d.type != "SCRIPTED" or d.is_simple_expression, (owner.name, d.expression)
    assert n >= 3


def test_the_material_is_made_again_only_when_its_waves_change():
    sc, _t = _site()
    ob = MW().objects(sc)["lake 1"]
    mat = ob.data.materials[0]
    MW().move(sc, "lake 1", level=float(MW().bodies(sc)[0].level) - 0.02)    # a little lower: the same waves
    assert ob.data.materials[0] == mat
    sc.fresing.weather.enabled = True
    sc.fresing.weather.wind = 7.0                                    # a strong wind: new waves
    MW().refresh(sc)
    MW().move(sc, "lake 1", level=float(MW().bodies(sc)[0].level) + 0.02)
    new = ob.data.materials[0]
    assert new != mat and new.name == "FR water · lake 1"
    assert not [m for m in bpy.data.materials if m.get(MW().MAT_TAG) == "lake 1" and m != new]   # the old one gone


# ---------------------------------------------------------------------------------------------------- the wet band

def test_the_tiles_wet_band():
    sc, t = _site()
    w = MW().water(sc)
    wb = W.bank_height(t, w)
    wet = np.zeros(t.shape, np.float32)
    dry = 0
    for ob in MT().tiles(sc):
        a = _wet(ob)
        win = t.tile_window(*(int(v) for v in ob[MT().TAG]))
        if a is None:
            dry += 1
            assert (wb[win] > W.STILL_BAND + MW().FADE - 1e-6).all()     # no attribute: nowhere near water
            continue
        wet[win] = a.reshape(wet[win].shape)
    assert dry > 0
    assert (wet[wb <= W.STILL_BAND] == 1.0).all()                       # wet from under the water up to the band
    assert (wet[wb >= W.STILL_BAND + MW().FADE] == 0.0).all()            # dry above it
    assert 0 < int(((wet > 0) & (wet < 1)).sum())                        # fading out between


def test_the_wet_band_is_in_every_ground_of_the_terrains_material():
    """Task 0800: a shader per painted ground (only the one that shows is worked out), the band in each of them; the plain
    shader of ground far away never shows where it is wet."""
    from fresing_render.blender import ground_looks as GL
    sc = _scene()
    MT().set_up_test(sc)
    MW().set_up_test(sc)
    mats = list(MT().tiles(sc)[0].data.materials)
    trees = {n.node_tree for m in mats for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeGroup"}
    mix = GL.mixer(mats[0])
    inside = [n.node_tree for n in mix.nodes if n.bl_idname == "ShaderNodeGroup" and GL.NEAR_KEY in n.node_tree]
    assert mix in trees and len(inside) >= 2 and len(set(inside)) == 1        # one shader, used by every ground
    trees |= set(inside)
    # no Principled BSDF: Cycles counts all its parts for every ground (eight grounds: 106 of 64)
    shaders = [n for n in inside[0].nodes if n.bl_idname.startswith("ShaderNodeBsdf")]
    assert not [n for tree in trees for n in tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"]
    assert len(shaders) == 3 and 8 * len(shaders) + 2 < 64
    wet = [n.inputs[i].links[0].from_node for n in shaders for i in ("Color", "Roughness")
           if n.inputs[i].is_linked and n.inputs[i].links[0].from_node.bl_idname == "ShaderNodeMix"]
    assert len(wet) == 2                                                      # the dark soil and the smooth film
    for src in wet:
        seen, todo = set(), [src]                                             # (task 0842c: on a coast the waves' own instead)
        while todo:
            n = todo.pop()
            seen.add(n.name)
            todo += [lk.from_node for i in n.inputs for lk in i.links if lk.from_node.name not in seen]
        assert GL.WET_NODE in seen
    dist = next(t for t in trees if t.get(GL.DIST_KEY))
    assert any(n.name == GL.WET_NODE for n in dist.nodes)


def test_the_seas_shore_wets_up_to_its_run_up():
    """With a sea the band at its shore is the sea's set-up + R2 (``water.shore``, Stockdon), not the still film."""
    sc = _scene()
    t = MT().make(sc, 96.0, 64.0, 0.5, centre=(-30.0, 0.0))
    X, _Y = t.grid(t.whole())
    t.base[:] = np.where(X > -10.0, 2.0, 2.0 + (X + 10.0) / 12.0).astype(np.float32)    # a 1:12 beach to -x
    t.refresh_all()
    MT().update(sc)
    spec = S.Spec(hs=1.0, tp=5.5)
    sh = W.shore(t, 0.0, spec)
    w = W.sync(t)
    wet = MW().wetness(t, w, sh)
    band = sh.setup + sh.r2
    assert band > 0.3
    hb = t.h - 0.0
    assert (wet[(hb <= band) & ~sh.sea & ~sh.dry_below] == 1.0).all()   # up the whole run-up, not only 3 m
    assert int(((hb > 0.0) & (hb <= band)).sum()) > 0
    assert (wet[hb >= band + MW().FADE] == 0.0).all()
    assert (MW().wetness(t, w, None) == 0.0).all()                       # no sea, no body: dry everywhere


def test_a_beach_on_the_sea_is_wet_without_any_pond_lake_or_river():
    """The sea background alone: the terrain's shore gets the run-up band at the next terrain change."""
    from fresing_render.blender import world
    sc = _scene()
    s = sc.fresing
    s.background = "SEA"
    s.water_level = -2.0
    world.apply(sc, s)
    bpy.context.view_layer.update()
    level = MW().sea_level(sc)
    assert level is not None
    t = MT().make(sc, 96.0, 64.0, 0.5, centre=(-30.0, 0.0))
    X, _Y = t.grid(t.whole())
    t.base[:] = np.where(X > -10.0, 0.0, (X + 10.0) / 12.0).astype(np.float32)
    t.refresh_all()
    MT().update(sc)
    wet = [a for a in (_wet(ob) for ob in MT().tiles(sc)) if a is not None]
    assert wet and max(float(a.max()) for a in wet) == 1.0
    assert MW().objects(sc) == {} and MW().collection(sc) is None


# ---------------------------------------------------------------------------------------------------- when it is drawn

def _drawn(sc) -> dict:
    return {bid: _points(ob).tobytes() for bid, ob in MW().objects(sc).items()}


def test_nothing_is_written_when_nothing_changed():
    sc, _t = _site()
    assert MW().refresh(sc) == 0 and MW().STATS["tiles"] == 0


def test_a_dab_away_from_the_water_costs_nothing_and_writes_nothing():
    """A stroke far from water: while it runs the hook only looks (well under 2 ms a dab); at its end nothing of the
    water or of the tiles' wet band is written."""
    from fresing_render.blender import ops_maker_terrain as OT
    sc, t = _site()
    before = _drawn(sc)
    wets = {ob.name: _wet(ob) for ob in MT().tiles(sc)}
    hooks = list(MT().AFTER_UPDATE)
    times = {}
    try:
        for name, keep in (("without", [h for h in hooks if h is not MW().on_tiles]), ("with", hooks)):
            MT().AFTER_UPDATE[:] = keep
            best = 1e9
            for k in range(7):
                OT._TOOL["stroking"] = True
                try:
                    a = time.perf_counter()
                    t.dab("raise", 50.0 + 0.1 * k, 50.0, 3.0, 0.05)
                    MT().update(sc)
                    best = min(best, time.perf_counter() - a)
                finally:
                    OT._TOOL["stroking"] = False
            times[name] = best
    finally:
        MT().AFTER_UPDATE[:] = hooks
    assert times["with"] - times["without"] < 0.002, times                 # the hook's look: well under 2 ms
    a = time.perf_counter()
    for fn in OT.STROKE_END:
        fn(sc)
    end = time.perf_counter() - a
    assert MW().STATS["bodies"] == 0 and MW().STATS["tiles"] == 0 and MW().STATS["materials"] == 0
    assert end < 0.25, end
    assert _drawn(sc) == before
    for ob in MT().tiles(sc):
        x, y = _wet(ob), wets[ob.name]
        assert (x is None) == (y is None) and (x is None or np.array_equal(x, y))


def _stroke_in_the_lake(sc, t):
    """What the brush tool does: dabs while stroking (each writes its tiles), then the stroke-end hooks."""
    from fresing_render.blender import ops_maker_terrain as OT
    sx, sy = t.stamp("lake 1").seed          # an island beside the point the lake fills round
    OT._TOOL["stroking"] = True
    try:
        for k in range(5):
            t.dab("raise", sx + 5.0 + 0.3 * k, sy, 2.0, 1.0)
            MT().update(sc)
    finally:
        OT._TOOL["stroking"] = False
    return OT.STROKE_END


def test_a_stroke_in_the_lake_draws_it_at_the_strokes_end():
    sc, t = _site()
    lake_before = _points(MW().objects(sc)["lake 1"]).copy()
    river_before = _points(MW().objects(sc)["river 1"]).tobytes()
    ends = _stroke_in_the_lake(sc, t)
    assert np.array_equal(_points(MW().objects(sc)["lake 1"]), lake_before)       # not per dab
    assert MW()._PENDING
    for fn in ends:
        fn(sc)
    after = _points(MW().objects(sc)["lake 1"])
    assert 0 < len(after) < len(lake_before)                               # an island shows
    assert _points(MW().objects(sc)["river 1"]).tobytes() == river_before
    assert MW().STATS["bodies"] == 1 and MW().STATS["materials"] <= 1 and not MW()._PENDING   # (its waves: fetch)


def test_add_move_remove():
    sc, t = _site()
    cx, cy = MT()._middle(t)
    outline = ((cx + 20, cy + 40), (cx + 30, cy + 40), (cx + 30, cy + 48), (cx + 20, cy + 48))
    MW().add(sc, W.Pond(id="pond 2", outline=outline, level=W.pond_level(t, outline)))
    assert "pond 2" in MW().objects(sc)
    assert "pond 2" in MT().collection(sc)[MT().META]                  # in the settings: undo brings it back
    with pytest.raises(W.WaterError):
        MW().add(sc, W.Pond(id="pond 3", outline=outline, level=0.0))     # overlapping ponds are refused
    MW().move(sc, "pond 2", depth=0.6)
    assert t.stamp("pond 2").depth == 0.6
    name = MW().objects(sc)["pond 2"].data.materials[0].name
    MW().remove(sc, "pond 2")
    assert "pond 2" not in MW().objects(sc) and name not in bpy.data.materials


# ---------------------------------------------------------------------------------------------------- save, open, undo

def test_save_keeps_the_project_small_and_open_writes_the_water(tmp_path):
    sc, _t = _site()
    before = _drawn(sc)
    wets = {ob.name: _wet(ob) for ob in MT().tiles(sc)}
    MW().save_pre()
    assert all(not len(ob.data.vertices) for ob in MW().objects(sc).values())      # derived: not in the file
    MW().save_post()
    assert _drawn(sc) == before
    path = str(tmp_path / "water.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    assert _drawn(bpy.context.scene) == before
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert _drawn(sc) == before
    for ob in MT().tiles(sc):
        a, b = _wet(ob), wets[ob.name]
        assert (a is None) == (b is None) and (a is None or np.array_equal(a, b))


def test_undo_by_hand_reads_the_water_back():
    """What undo does, by hand: the tiles, the water meshes and the collection's settings go back to an earlier step,
    then ``undo_post`` runs; the next refresh writes nothing new (the step had the water as it was)."""
    sc, t = _site()
    meta0 = MT().collection(sc)[MT().META]
    mats0 = len(bpy.data.materials)
    MW().forget()
    MT().forget()
    MT().undo_post()
    MW().undo_post()
    assert MT().collection(sc)[MT().META] == meta0
    for fn in list(MT().AFTER_UPDATE):                      # (0628b / 0629b: the hooks after a read)
        fn(sc, MT().current(sc).tile_ids())
    assert len(bpy.data.materials) == mats0
    assert MW().refresh(sc, new=False) == 0 or MW().STATS["materials"] == 0


def test_real_undo_redo_and_open_in_a_real_blender(tmp_path):
    if not os.path.isfile(BLENDER):
        pytest.skip("no real Blender here")
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python", os.path.join(HERE, "water_undo_child.py"),
                        "--", REPO, str(tmp_path), PACKAGES], capture_output=True, text=True, timeout=400)
    out = r.stdout + r.stderr
    done = re.search(r"^DONE (\d+) ?(.*)$", out, re.M)
    assert done is not None, out[-3000:]
    checks = re.findall(r"^CHECK (\S+) (ok|FAIL.*)$", out, re.M)
    assert len(checks) >= 10, out[-3000:]
    bad = [c for c in checks if c[1] != "ok"]
    assert done.group(1) == "0" and not bad, (bad, done.group(2), out[-3000:])
