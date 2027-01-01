"""Task 0820c: a site of many buildings in Blender – each far building one object, one change worked out on that building only,
its lamps quick to render – against the same site part by part and built anew."""

SECS = 87      # until a run has recorded it (task 1022)

import json

import bpy
import numpy as np
import pytest

import fresing_render
from fresing_render.core import workshop as W
from fresing_render.core import workshop_doors as D
from fresing_render.core import workshop_far as F
from fresing_render.pccheck import estate

HALLS = 9


@pytest.fixture(scope="module", autouse=True)
def _registered():
    fresing_render.register()
    yield
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.unregister()


def mods():
    from fresing_render.blender import maker_far, maker_looks_floors, maker_workshop
    return maker_far, maker_workshop, maker_looks_floors


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mods()[1].forget()
    return bpy.context.scene


def site(n=HALLS):
    MF, MW, LF = mods()
    sc = fresh()
    MW.new_from(sc, estate.workshop(n))
    return sc


def attr(me, name, n, kind="value", size=1):
    out = np.zeros(n * size, np.float32)
    a = me.attributes.get(name)
    if a is None:
        return None
    a.data.foreach_get(kind, out)
    return out.reshape(n, size) if size > 1 else out


def faces_of(scene, prefix=("",)) -> list:
    """Every face drawn: (material key, its middle in mm, its corners, its Random) – whatever object it is in."""
    MF, MW, _LF = mods()
    from fresing_render.blender import maker_doors as MD
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    coll = MW.collection(scene)
    doors = MD.collection(scene, make=False)
    for ob in list(coll.all_objects) + [o for o in (doors.all_objects if doors else ()) if o.name not in coll.all_objects]:
        if ob.type != "MESH" or ob.name.startswith("FR ws lamps") and not ob.data.polygons:
            continue
        ev = ob.evaluated_get(dg)
        me = ev.data
        n = len(me.polygons)
        if not n:
            continue
        M = np.array(ob.matrix_world)
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        rnd = attr(me, MF.RND, n, "vector", 3)
        assert rnd is None or (rnd[:, 1] == 1.0).all()
        rnd = rnd[:, 0] if rnd is not None else np.full(n, MF.random_of(ob.name))
        for p in me.polygons:
            c = co[list(p.vertices)].mean(axis=0)
            m = me.materials[p.material_index]
            out.append((m.get("fr_ws_key", m.name), round(float(c[0]), 2), round(float(c[1]), 2), round(float(c[2]), 2),
                        len(p.vertices), round(float(rnd[p.index]), 4)))
    return out


def near(a: list, b: list) -> bool:
    """The same faces, in any order (places to 1 cm and its rounding)."""
    if len(a) != len(b):
        return False
    def heap(rows):
        d = {}
        for k, x, y, z, n, r in rows:
            d.setdefault((k, n, r), []).append((x, y, z))
        return {k: np.array(v) for k, v in d.items()}
    A, B = heap(a), heap(b)
    if {k: len(v) for k, v in A.items()} != {k: len(v) for k, v in B.items()}:
        return False
    return all(np.abs(v[:, None] - B[k][None]).max(axis=2).min(axis=1).max() < 0.021 for k, v in A.items())


# --------------------------------------------------------------------------------------------------- the drawn building

@pytest.mark.parametrize("kept", (False, True))
def test_the_random_of_a_name_is_blenders(tmp_path, kept):
    """To the last bit: the looks make white noise of it."""
    MF, _MW, _LF = mods()
    sc = fresh()
    names = ["FR ws wall w1", "FR ws roof b12r1", "a", "FR ws opening b3o7 leaf", "Ä straße", "Gate b1o1 leaf 2",
             "FR ws floor b1r1", "FR ws wall b2wAB"]
    for n in names:
        sc.collection.objects.link(bpy.data.objects.new(n, bpy.data.meshes.new(n)))
    # what a look reads is Object Info's Random: a picture of it, one square per name
    mat = bpy.data.materials.new("ask")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    em, out = (nt.nodes.new("ShaderNode" + t) for t in ("Emission", "OutputMaterial"))
    from fresing_render.blender import maker_looks as ML
    t = ML.T.__new__(ML.T)
    t.nt, t.x = nt, 0
    nt.links.new(t.obj_random(), em.inputs[0])                       # (what every look reads)
    nt.links.new(em.outputs[0], out.inputs[0])
    for i, n in enumerate(names):
        me = bpy.data.meshes[n]
        me.from_pydata([(i, 0, 0), (i + 1, 0, 0), (i + 1, 1, 0), (i, 1, 0)], [], [(0, 1, 2, 3)])
        me.materials.append(mat)
        if kept:                                                      # … and on a building that is one object
            me.attributes.new(MF.RND, "FLOAT_VECTOR", "FACE").data[0].vector = (MF.random_of(n), 1.0, 0.0)
            bpy.data.objects[n].name = f"other {i}"
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    cam.data.type, cam.data.ortho_scale, cam.location = "ORTHO", len(names), (len(names) / 2, 0.5, 2.0)
    sc.camera = cam
    r = sc.render
    r.engine, r.resolution_x, r.resolution_y, r.filepath = "CYCLES", 8 * len(names), 8, str(tmp_path / "ask.exr")
    r.image_settings.file_format = "OPEN_EXR"
    r.image_settings.color_depth = "32"
    sc.cycles.samples, sc.cycles.device, sc.cycles.use_denoising, sc.cycles.pixel_filter_type = 1, "CPU", False, "BOX"
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(r.filepath)
    px = np.empty(len(img.pixels), np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(8, -1, img.channels)[4, 4::8, 0]
    assert px.tolist() == [MF.random_of(n) for n in names]


@pytest.mark.parametrize("opened", (0.0, 0.35, 1.0))
def test_a_drawn_door_stands_where_the_hung_one_does(opened):
    _MF, MW, _LF = mods()
    from fresing_render.blender import maker_doors as MD
    sc = fresh()
    ws = W.rectangle(60.0, 20.0, doors=False, eaves=9.0)
    at = 5.0
    for kind, more in (("door", {}), ("door", {"hand": "right"}), ("double", {}), ("gate", {"style": "swing"}),
                       ("gate", {"style": "sliding"}), ("roller", {}), ("sectional", {})):
        o = ws.add_opening("wAB", at, kind)
        o.more.update(more)
        o.open = opened
        at += 8.0
    MW.new_from(sc, ws)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    worst = 0.0
    for o in ws.openings:
        spec = W.opening_spec(ws, o.id)
        M = np.array(D.frame(spec), float)
        have = MD.objects(sc, o.id)
        for piece, co in D.still(spec, D.door_of(o), o.open):
            ob = have[piece.key]
            me = ob.evaluated_get(dg).data
            v = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get("co", v)
            m = np.array(ob.evaluated_get(dg).matrix_world)
            v = v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
            want = co @ M[:3, :3].T + M[:3, 3]
            assert len(v) == len(want), (o.kind, piece.key)
            d = float(np.abs(v - want).max())
            assert d < 2e-4, (o.kind, o.more, piece.key, d)
            worst = max(worst, d)


def test_far_buildings_are_one_object_each_and_draw_the_same(monkeypatch):
    MF, MW, _LF = mods()
    sc = site()
    assert sorted(MW.objects(sc)) == sorted(set(MF.joined(sc).values())) and len(MW.objects(sc)) == HALLS
    a = faces_of(sc)
    monkeypatch.setattr(MF, "choose", lambda *x, **k: set())
    sc = site()
    assert len(MW.objects(sc)) > 5 * HALLS
    b = faces_of(sc)
    assert near(a, b)


def test_few_buildings_stay_as_they_were():
    MF, MW, _LF = mods()
    sc = site(F.MANY - 1)
    assert not MF.joined(sc) and "wall b1wAB" in MW.objects(sc)


def test_the_doors_that_are_only_drawn_count_for_the_models_size(monkeypatch):
    MF, MW, _LF = mods()
    from fresing_render.blender import logic, surroundings
    sc = site()
    a = np.array(surroundings._model_box(sc)), np.array(logic.update_bounds(sc))
    monkeypatch.setattr(MF, "choose", lambda *x, **k: set())
    sc = site()
    b = np.array(surroundings._model_box(sc)), np.array(logic.update_bounds(sc))
    assert np.abs(a[0] - b[0]).max() < 2e-3 and np.abs(a[1] - b[1]).max() < 0.2      # (a turned door's box is larger than it)


def test_a_drawn_doors_own_values_come_along():
    """A sectional door's look counts its ribs from each panel's lower edge (``fr_s0`` on the points)."""
    MF, MW, _LF = mods()
    sc = site()
    ws = MW.get(sc)
    o = next(o for o in ws.openings if o.kind == "sectional")
    ob = next(ob for ob in MW.objects(sc).values() if json.loads(ob[MF.ROOMS])[0].split("r")[0] == o.id.split("o")[0])
    piece = next(p for p in D.model(W.opening_spec(ws, o.id), D.door_of(o)).pieces if p.attrs)
    n = len(ob.data.vertices)
    for k, v in piece.attrs.items():
        got = attr(ob.data, k, n)
        assert got is not None and set(np.round(v, 4)) <= set(np.round(got, 4))
