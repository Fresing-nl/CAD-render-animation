"""Task 0842c: the wet ground of the terrain's coast in Blender – nothing without a coast, the nodes against the formulas, what
the tiles carry, a changed coast against a changed hill, the dry hollow behind a dune, a pond beside the beach."""
from __future__ import annotations

import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.blender import maker_terrain as MT  # noqa: E402
from fresing_render.blender import maker_water as MW  # noqa: E402
from fresing_render.blender import shore, shore_maps, shore_sand, surroundings  # noqa: E402
from fresing_render.core import surf as U  # noqa: E402
from fresing_render.core import water as W  # noqa: E402
from fresing_render.core import wet_sand as WS  # noqa: E402
from num_nodes import Num, _Node  # noqa: E402
from test_shore_scene import cache, ground, lay, new_sea  # noqa: E402,F401


@pytest.fixture(scope="module")
def made(cache):  # noqa: F811
    sc = new_sea()
    lay(sc, lambda X, Y, z: np.where((np.hypot(X - 48.0, Y) < 7.0), z - 0.5, ground(X, Y, z)))     # a hollow behind the beach
    before = [(g[shore_sand.TREE], len(g.nodes)) for g in shore_sand._have()]
    bare = [ob.name for ob in MT.tiles(sc) if ob.data.attributes.get(WS.ATTR) is not None]
    assert shore_maps.sync(sc)
    path = str(cache / "sand.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    yield path, before, bare
    fresing_render.unregister()


@pytest.fixture
def scene(made):
    bpy.ops.wm.open_mainfile(filepath=made[0])
    sc = bpy.context.scene
    assert shore_maps.sync(sc)
    return sc


def on_tiles(sc) -> np.ndarray:
    """What the tiles carry, put together on the terrain's grid."""
    t = MT.current(sc)
    out = np.zeros((*t.shape, 4), np.float32)
    have = MT._tile_map(MT.collection(sc))
    for tid in t.tile_ids():
        at = have[tid].data.attributes.get(WS.ATTR)
        if at is not None:
            a = np.zeros(len(at.data) * 4, np.float32)
            at.data.foreach_get("color", a)
            w = t.tile_window(*tid)
            out[w] = a.reshape(w[0].stop - w[0].start, w[1].stop - w[1].start, 4)
    return out


def test_nothing_before_there_are_waves(made):
    _path, before, bare = made
    assert sorted(before) == [("near", 0), ("wet", 0)] and not bare


class Numbers(Num):
    """The shader's nodes as numbers: the noises stand still in their middle, as ``surf.Arrays``' do."""

    def __init__(self, v, x, y, t, drain, tops, order):
        super().__init__({})
        self.v, self.p = v, (x, y)
        self.values = [t, 0.8, 3.0, -2.0]                # the time, the swash's frequency, the sea's own place
        self.gin = {"Drain": drain, "Tops": tops, "Order": order}
        self.out = _Node()

    def new(self, kind, **props):
        if kind == "NodeGroupInput":
            return _Node(self.gin)
        if kind == "NodeGroupOutput":
            return self.out
        if kind == "ShaderNodeAttribute":
            assert props == {"attribute_type": "GEOMETRY", "attribute_name": WS.ATTR}
            return _Node({"Color": self.v[..., :3], "Alpha": self.v[..., 3].astype(float)})
        if kind == "ShaderNodeSeparateColor":
            n = _Node()
            n.outputs = [self.v[..., i].astype(float) for i in range(3)]
            return n
        if kind == "ShaderNodeNewGeometry":
            return _Node({"Position": (*self.p, 0.0 * self.p[0])})
        if kind == "ShaderNodeValue":
            return _Node([np.asarray(self.values.pop(0), float)])
        assert kind == "ShaderNodeTexNoise", kind
        return _Node([np.asarray(0.5)])

    def math(self, op, a, b=None, c=None):
        if op == "ARCTAN2":
            return np.arctan2(a, b)
        if op == "FLOORED_MODULO":
            return np.mod(a, b)
        return super().math(op, a, b, c)


@pytest.mark.parametrize("kind", ("sand", "gravel", "rock"))
def test_the_nodes_are_the_formulas(monkeypatch, kind):
    rng = np.random.default_rng(4)
    n = 4000
    ph = rng.uniform(-math.pi, math.pi, n)
    v = np.stack([rng.uniform(-3, 3, n), np.cos(ph), np.sin(ph), np.where(rng.random(n) < 0.3, 1.4, 1.0)], -1)
    x, y, order = rng.uniform(-50, 50, n), rng.uniform(-50, 50, n), rng.random(n)
    k = WS.of(kind)
    nodes = Numbers(v, x + 3.0, y - 2.0, 12.7, k.drain, k.tops, order)
    monkeypatch.setattr(surroundings, "_NB", lambda _nt: nodes)
    monkeypatch.setattr(shore.N, "_op", lambda s, op, p, q: shore.N(s.b, s.b.math(op, *(
        w.s if isinstance(w, shore.N) else float(w) for w in (p, q)))))
    shore_sand._wet_nodes(None)
    damp, film, _s = WS.wet(U.Arrays(None), [v[:, i] for i in range(4)], x, y, 12.7, 0.8, k.drain, k.tops, order)
    also = v[:, 3] - 1.0
    got = {name: nodes.out.inputs[name].default_value for name in ("Here", "Damp", "Film")}
    assert np.allclose(got["Here"], 1.0)
    assert np.allclose(got["Damp"], np.maximum(damp, also), atol=1e-9)
    assert np.allclose(got["Film"], np.maximum(film, also * 0.5), atol=1e-9)


def test_land_far_from_the_sea_is_not_drawn_as_the_beach(monkeypatch):
    """A tile that carries nothing: Cycles gives its colour as 0 and its alpha as 1 (task 0879b: all the grass behind a coast was drawn darker)."""
    monkeypatch.setattr(shore.N, "_op", lambda s, op, p, q: shore.N(s.b, s.b.math(op, *(
        w.s if isinstance(w, shore.N) else float(w) for w in (p, q)))))
    none, there = np.array([[0.0, 0.0, 0.0, 1.0]] * 3), np.array([[0.0, 0.6, -0.8, 1.0]] * 3)
    for v, want in ((none, 0.0), (there, 1.0)):
        for fill, out in ((shore_sand._wet_nodes, "Here"), (shore_sand._near_nodes, "Near")):
            nodes = Numbers(v, np.zeros(3), np.zeros(3), 1.0, 2.6, 0.0, 0.5)
            monkeypatch.setattr(surroundings, "_NB", lambda _nt, nodes=nodes: nodes)
            fill(None)
            assert np.allclose(nodes.out.inputs[out].default_value, want), out


def test_the_beach_carries_its_numbers(scene):
    v, t, info = on_tiles(scene), MT.current(scene), shore.INFO[scene.name]
    X, Y = t.grid(t.whole())
    here = v[..., 3] > 0
    assert here.any() and not here.all()
    a = U.Arrays(info["atlas"])
    setup, half, _c, _s = a.tile(info["atlas"].groups + 2, X - info["at"][0], Y - info["at"][1])
    level = info["maps"].level
    at = here & (np.abs(v[..., 0]) < 2.0)
    assert np.abs(t.h - level - setup - half * v[..., 0])[at].max() < 1e-3
    wet = shore_sand.group("wet")
    assert abs(wet.nodes[shore_sand.OMEGA].outputs[0].default_value - info["atlas"].omega) < 1e-6
    assert len(wet.animation_data.drivers) == 1 and wet.animation_data.drivers[0].driver.is_simple_expression


def test_a_hollow_behind_the_beach_stays_dry(scene):
    v, t = on_tiles(scene), MT.current(scene)
    X, Y = t.grid(t.whole())
    low = (np.hypot(X - 48.0, Y) < 5.0) & (v[..., 3] > 0)
    assert low.any() and (v[..., 0][low] == WS.HIGH).all()


def test_a_hill_inland_is_quiet_and_a_trench_in_the_surf_is_not(scene):
    t = MT.current(scene)
    was = shore.INFO[scene.name]["maps"]

    def look():
        sig, tt, sh, level, spec = shore_maps._signature(scene)
        assert sig != shore_maps._SIGS[scene.name]
        job = shore_maps._job(scene, sig, tt, sh, level, spec)
        job.run()
        assert not job.error and job.result is not None
        return job
    before = on_tiles(scene)
    t.dab("raise", 58.0, 40.0, 4.0, 1.0)
    MT.update(scene)
    job = look()
    assert not job.working and job.result["maps"] is was, "dry land: nothing is worked out, nothing is said"
    shore_maps._JOBS[scene.name] = job
    assert shore_maps.words(scene) == ""
    shore_maps._JOBS.clear()
    assert np.array_equal(on_tiles(scene)[..., 1:3], before[..., 1:3])
    t.dab("lower", -14.0, 0.0, 8.0, 1.0)
    MT.update(scene)
    assert not np.array_equal(on_tiles(scene)[..., 0], before[..., 0]), "the ground's height counts at once"
    job = look()
    assert job.working and job.result["maps"].key != was.key
    shore_maps._JOBS[scene.name] = job
    assert "being worked out" in shore_maps.words(scene)
    shore_maps._JOBS.clear()


def test_a_pond_beside_the_beach_keeps_its_edge(scene):
    t = MT.current(scene)
    pts = tuple((40.0 + 7.0 * math.cos(a), -40.0 + 7.0 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)[:-1])
    MW.add(scene, W.Pond(id="pond 1", outline=pts, level=round(W.pond_level(t, pts), 3), depth=1.0))
    v = on_tiles(scene)
    X, Y = t.grid(t.whole())
    by = np.hypot(X - 40.0, Y + 40.0) < 5.0
    assert (v[..., 3][by & (v[..., 3] > 0)] > 1.9).all() and (v[..., 3][by] > 0).any()


def test_no_coast_any_more(scene):
    names = {g.name for g in bpy.data.node_groups}
    scene.fresing.background = "COLOR"
    from fresing_render.blender import world
    world.apply(scene, scene.fresing)
    shore_maps.sync(scene)
    assert not on_tiles(scene).any()
    assert all(not len(g.nodes) and g.animation_data is None for g in shore_sand._have())
    assert {"FR ground shore", "FR ground shore near"} <= names


def test_put_on_again_nothing_is_written_twice(scene):
    assert shore_sand.write(scene) == 0
    n = (len(bpy.data.node_groups), len(bpy.data.images), len(bpy.data.materials), len(bpy.data.meshes))
    shore_sand.forget()
    shore_sand.write(scene)
    assert n == (len(bpy.data.node_groups), len(bpy.data.images), len(bpy.data.materials), len(bpy.data.meshes))
