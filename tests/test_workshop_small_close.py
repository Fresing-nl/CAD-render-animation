"""Task 0860c round 2: the Close-up forms of the small things outside a workshop, their shapes
(``core/workshop_small_close.py``) and the swap in the scene (``blender/maker_looks_small_close.py``).

    ~/venv/bin/python -m pytest -q tests/test_workshop_small_close.py
"""

from __future__ import annotations

SECS = 105      # until a run has recorded it (task 1022)

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")                         # the shapes use mathutils

import fresing_render  # noqa: E402
from fresing_render.core import lamps as LC  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_gen as G  # noqa: E402
from fresing_render.core import workshop_wall_fittings as S  # noqa: E402
from fresing_render.core import workshop_small_close as C  # noqa: E402

HALLS = (("small", "M", 3), ("shed", "L", 3), ("fabrication", "M", 3), ("machine", "M", 3), ("assembly", "L", 2), ("assembly", "L", 4), ("shipyard", "L", 2))
# how far a shape may stand out of the room its thing keeps: sealant and screws a little, glands and a cable end more
OUT = {"meter": 0.028, "extract": 0.018, "foot": 0.009, "louvre": 0.0065, "ridge": 0.005}


def outside(V, solid):
    dist = np.full(len(V), 9.0)
    for ring, z0, z1 in solid:
        R = np.array(ring, float)
        d = np.maximum(z0 - V[:, 2], V[:, 2] - z1)
        sg = 1.0 if W._area(ring) > 0 else -1.0
        for i in range(len(R)):
            e = R[(i + 1) % len(R)] - R[i]
            d = np.maximum(d, (V[:, :2] - R[i]) @ (np.array([e[1], -e[0]]) / np.linalg.norm(e) * sg))
        dist = np.minimum(dist, d)
    return dist


@pytest.fixture(scope="module")
def things():
    """Three of every kind: (topology, building, item)."""
    got: dict = {}
    for kind, size, n in HALLS:
        ws = G.make(kind, size, n).ws
        S.put(ws, "many")
        T = W._Topo(ws)
        for key, _rid in S._wanted(T):
            S.build(T, key)
            B = S.layout(T, key)
            for it in B.items:
                got.setdefault(it.close[0], []).append((T, B, it))
    if "entrance" not in got:                                # beside a double door only
        for kind in ("machine", "assembly", "warehouse", "shed", "small"):
            ws = G.make(kind, "L", 2).ws
            for o in ws.openings:
                if o.kind == "door":
                    o.kind, o.width = "double", max(o.width, 1.8)
            S.put(ws, "many")
            T = W._Topo(ws)
            for key, _rid in S._wanted(T):
                S.build(T, key)
                B = S.layout(T, key)
                got.setdefault("entrance", []).extend([(T, B, it) for it in B.items if it.close[0] == "entrance"])
    return {k: sorted(v, key=lambda r: -max(max(z1 - z0, *(np.ptp(np.array(ring), axis=0))) for ring, z0, z1 in r[2].solid))[:3]
            for k, v in got.items()}                         # the longest three: they take the most triangles


def test_every_kind_has_a_close_up_form(things):
    assert {k for k, v in things.items() if v} == set(C.SIZE)


@pytest.mark.parametrize("kind", sorted(C.SIZE))
def test_a_shape_keeps_its_place_and_its_limit(things, kind):
    for T, B, it in things[kind]:
        parts = C.shape(T, B, it)
        assert 0 < C.triangles(parts) <= C.MOST[C.SIZE[kind]]
        assert len({p.mat for p in parts}) == len(parts)
        for p in parts:
            assert np.isfinite(p.V).all() and np.isfinite(p.N).all()
            assert p.T.min() >= 0 and p.T.max() < len(p.V)
            if p.mat not in ("rust", "dirt", "lime"):        # the streaks lie flat on the wall below it
                assert outside(p.V, it.solid).max() <= OUT.get(kind, 0.0035), p.mat


def test_the_same_thing_comes_out_the_same_twice(things):
    for kind in ("bin", "lamp"):
        T, B, it = things[kind][0]
        a, b = C.shape(T, B, it), C.shape(T, B, it)
        assert all(np.array_equal(p.V, q.V) for p, q in zip(a, b))


# ---- in the scene ----------------------------------------------------------------------------------------------------

@pytest.fixture
def scene():
    from fresing_render.blender import maker_workshop as MW
    from fresing_render.blender import workspaces
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    MW.forget()
    ws = G.make("small", "M", 3).ws
    S.put(ws, "many")
    MW.new_from(sc, ws)
    yield sc
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _state(sc):
    from fresing_render.blender import maker_workshop as MW
    return ({o.name: (o.data.name, len(o.data.polygons)) for o in MW.collection(sc).objects if o.type == "MESH"}, len(bpy.data.meshes))


def test_shown_and_hidden_again_leaves_nothing(scene):
    from fresing_render.blender import maker_looks_small as MS
    from fresing_render.blender import maker_looks_small_close as MC
    was = _state(scene)
    name, rows = next(iter(MC.items(scene).items()))
    pick = [i for i, r in enumerate(rows) if r[0] in ("lamp", "tap", "meter")][:4]
    lamps = [i for i in pick if rows[i][0] == "lamp"]
    assert lamps
    full = was[0]
    made = MC.show(scene, {name: pick})
    now = _state(scene)[0]
    assert len(made) >= len(pick)
    small = next(o for o in full if o == name or full[o][0].endswith(name))
    assert now[small][1] < full[small][1]                    # its Normal form is out of the merged part
    carrier = MS.carriers(scene)[name]
    row = np.empty(3 * len(carrier.data.polygons), np.float32)
    carrier.data.attributes["fr_lamp_i"].data.foreach_get("vector", row)
    whole = np.empty(3 * full[carrier.name][1], np.float32)
    bpy.data.meshes[full[carrier.name][0]].attributes["fr_lamp_i"].data.foreach_get("vector", whole)
    assert len(set(whole[::3])) - len(set(row[::3])) == len(lamps)
    lit = [o for o in made if any(LC.prop(fn) in o for fn in MS.FUNCTIONS)]
    assert len(lit) == len(lamps)
    for ob in made:
        assert not any(m is None for m in ob.data.materials)
    MC.show(scene, {name: pick})                             # again: not twice
    assert _state(scene)[0].keys() == now.keys()
    MC.hide(scene)
    assert _state(scene) == was


def test_every_look_is_made(things, scene):
    from fresing_render.blender import maker_looks_small_close as MC
    names = {p.mat for rows in things.values() for T, B, it in rows[:1] for p in C.shape(T, B, it)}
    for n in sorted(names):
        if not n.startswith("lamp:"):
            m = MC.material(n)
            assert m is not None and m == MC.material(n)
            out = m.node_tree.nodes.get("Material Output") or next(x for x in m.node_tree.nodes if x.type == "OUTPUT_MATERIAL")
            assert out.inputs["Surface"].is_linked, n


def test_how_worn_is_six_numbers_and_none_is_brand_new(scene, tmp_path):
    """Task 0921's rule: the looks read the six numbers, and at 0 a painted plate has one even colour."""
    from fresing_render.blender import maker_looks_small_close as MC
    name, rows = next(iter(MC.items(scene).items()))
    made = MC.show(scene, {name: [0]})
    from fresing_render.blender import condition
    from fresing_render.core import condition as CO
    for k, v in CO.vectors(CO.amounts("THING", "NEARLY")).items():
        assert np.allclose(made[0][k], v)
    MC.hide(scene)
    read = set()
    for n in ("paint RAL 9016", "scraped tape RAL 1023", "plastic RAL 6005", "galv", "steel", "brass", "rubber", "concrete", "iron", "leaf", *MC.RUNS):
        has = {o.name for x in MC.material(n).node_tree.nodes if x.type == "GROUP" and x.node_tree.name == condition.NUMBERS
               for o in x.outputs if o.is_linked}
        assert has, n
        read |= has
    assert read == {"edge", "rust", "fade", "dirt", "dust", "grease"}

    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    bpy.ops.mesh.primitive_plane_add(size=0.6, rotation=(1.5708, 0, 0))
    ob = bpy.context.object
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.location, cam.rotation_euler, cam.data.type, cam.data.ortho_scale = (0, -2, 0), (1.5708, 0, 0), "ORTHO", 0.4
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine, sc.cycles.samples, sc.cycles.use_denoising = "CYCLES", 1, False
    sc.render.resolution_x = sc.render.resolution_y = 96
    spread = {}
    for look in ("paint RAL 3020", "plastic RAL 6005"):      # not zinc: its flakes are there from the first day
        ob.data.materials.clear()
        ob.data.materials.append(_bare(MC.material(look)))
        for wear in ("new", "used", "worn"):
            MC.set_wear(ob, wear)
            ob.update_tag()
            spread[look, wear] = _spread(sc, tmp_path)
        assert spread[look, "new"] < 0.5 * spread[look, "used"]
        assert spread[look, "used"] < spread[look, "worn"]
    assert spread["paint RAL 3020", "new"] < 0.005


def _bare(m):
    """The look with only its colour, lit by itself."""
    m = m.copy()
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(p.inputs["Base Color"].links[0].from_socket, em.inputs["Color"])
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m


def _spread(sc, folder):
    """How uneven the plate's colour is."""
    sc.render.image_settings.file_format = "OPEN_EXR"
    sc.render.filepath = str(folder / "p.exr")
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(sc.render.filepath)
    a = np.array(im.pixels[:], np.float32).reshape(-1, im.channels)[:, :3]
    bpy.data.images.remove(im)
    assert a.max() > 0.01
    lo, hi = np.percentile(a, (2, 98), axis=0)               # a pixel at the picture's edge says nothing
    return float((hi - lo).max())
