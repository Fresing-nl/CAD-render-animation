"""Task 0737: on the web 3D page a look repeats at its own size – a chequer comes out as the chequer Blender shows, on
every side of a part; the workshop's looks lie as in the app; looks without a size are what they were, byte for byte."""

from __future__ import annotations

import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import addon_utils  # noqa: E402
import test_lifting_rigging as T  # noqa: E402
import web3d_look as L  # noqa: E402

from fresing_render.core import web3d as core  # noqa: E402
from fresing_render.core import web3d_size as ws  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402

registered = T.registered
SIDES = {"+X": (1, 0, 0), "-X": (-1, 0, 0), "+Y": (0, 1, 0), "-Y": (0, -1, 0), "+Z": (0, 0, 1), "-Z": (0, 0, -1)}


def write_picture(path, a: np.ndarray) -> str:
    path = str(path)
    with open(path, "wb") as f:
        f.write(core.png(core.to_bytes(a[::-1])))
    return path


def tones(n=256, cells=4) -> np.ndarray:
    """(n, n, 3), row 0 at the bottom: dark / light squares; red grows to the right, green upwards."""
    j, i = np.mgrid[0:n, 0:n] * cells // n
    light = ((i + j) % 2).astype(np.float32)
    return np.stack([.15 + .15 * i + .1 * light, .15 + .15 * j + .1 * light, .1 + .8 * light], -1).astype(np.float32)


def box(sc, name="BOX", at=(0.13, -0.07, 0.31), dims=(1.1, 0.7, 0.5)):
    from fresing_render.blender import build
    from mathutils import Matrix
    v = [(x, y, z) for x in (0, dims[0]) for y in (0, dims[1]) for z in (0, dims[2])]
    v = [tuple(np.add(p, at)) for p in v]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    ob = bpy.data.objects.new(name, me)
    ob[build.PROP_KIND] = "part"
    ob[build.PROP_NAME] = name
    sc.collection.objects.link(ob)
    ob.matrix_world = Matrix.Translation((0.4, 0.2, 0.0))
    return ob


def export(sc, folder, name="page.glb", **kw):
    from fresing_render.blender import web3d
    job = web3d.Job(sc, os.path.join(str(folder), name), **{"size": 512, "light": "LIVE", "hide_names": False, **kw})
    out = job.run()
    data = open(out["path"], "rb").read()
    assert core.problems(data) == []
    return (*core.read_glb(data), out)


def spots_on(ob, normal, n=400, seed=1):
    rnd = np.random.default_rng(seed)
    c = np.array([tuple(ob.matrix_world @ v.co) for v in ob.data.vertices])
    lo, hi = c.min(0), c.max(0)
    p = lo + (hi - lo) * rnd.uniform(.02, .98, (n, 3))
    a = int(np.argmax(np.abs(normal)))
    p[:, a] = hi[a] if normal[a] > 0 else lo[a]
    return p


@pytest.mark.parametrize("size_m", [0.13, 0.5, 2.0])
def test_a_chequer_is_the_chequer_blender_shows_on_every_side(registered, tmp_path, size_m):
    from fresing_render.blender import texture_material
    sc = T._new()
    ob = box(sc)
    mat = texture_material.build("Chequer", {"colour": write_picture(tmp_path / "c.png", tones())}, size_m)
    ob.data.materials.append(mat)
    bpy.context.view_layer.update()
    doc, binary, out = export(sc, tmp_path)
    assert out["looks_sized"]["Chequer"][0] == pytest.approx(ws.picture_tile(size_m, 512).pu, abs=1e-3)
    for side, nrm in SIDES.items():
        p = spots_on(ob, nrm)
        page, app = L.shown(doc, binary, "BOX", p, nrm), L.blender_shows(ob, mat, p, nrm)
        assert not np.isnan(page).any(), side
        same = np.abs(page - app).max(1) < 0.06
        assert same.mean() > (0.93 if size_m > 0.2 else 0.85), (side, same.mean())       # the rest lies on a cell's edge


def pictures(doc, binary):
    return {core.view_bytes(doc, binary, i["bufferView"]) for i in doc["images"]}


def test_looks_without_a_size_are_what_they_were_byte_for_byte(registered, tmp_path, monkeypatch):
    """The test mill alone: the same file with and without the task's code. Beside a chequered box: every other look's
    picture and every part's mesh stay the same bytes; only the chequer's picture is another one."""
    from fresing_render.blender import texture_material, web3d_size
    mill = os.path.join(os.path.dirname(__file__), "data", "test_mill.step")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=mill, quality="draft") == {"FINISHED"}
    sc = bpy.context.scene

    def both(name):
        new = export(sc, tmp_path, name + "_new.glb", size=256)
        with monkeypatch.context() as m:
            m.setattr(web3d_size, "find", lambda *a, **k: {})
            old = export(sc, tmp_path, name + "_old.glb", size=256)
        return old, new

    both("mill")
    assert (tmp_path / "mill_new.glb").read_bytes() == (tmp_path / "mill_old.glb").read_bytes()
    ob = box(sc, "CHEQUER BOX")
    ob.data.materials.append(texture_material.build("Chequer", {"colour": write_picture(tmp_path / "c.png", tones())}, .5))
    bpy.context.view_layer.update()
    old, new = both("mixed")
    assert list(new[2]["looks_sized"]) == ["Chequer"]
    a, b = pictures(*old[:2]), pictures(*new[:2])
    assert len(a) == len(b) > 3 and len(a - b) == len(b - a) == 1
    own = [m for m in new[0]["materials"] if (L.info(m) or {}).get("extensions", core.UV_TRANSFORM) != core.UV_TRANSFORM]
    assert len(own) == 1


def hall():
    from fresing_render.blender import maker_workshop as MW
    sc = T._new()
    MW.forget()
    ws_ = W.rectangle(16.0, 12.0, eaves=6.0, doors=False)
    MW.new_from(sc, ws_)
    bpy.context.view_layer.update()
    return sc


def spots_in(ob, mat, normal, n=1200):
    """Spots all over the faces of ``ob`` that wear ``mat`` and look along ``normal``."""
    rnd = np.random.default_rng(3)
    me = ob.data
    me.calc_loop_triangles()
    names = [s.material.name if s.material else "" for s in ob.material_slots]
    tris = [[tuple(ob.matrix_world @ me.vertices[i].co) for i in t.vertices] for t in me.loop_triangles
            if names[t.material_index] == mat.name]
    if not tris:
        return None
    p = np.array(tris)
    x = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    a = np.linalg.norm(x, axis=1)
    on = (a > 1e-9) & (x @ np.array(normal, float) > .99 * a)
    if not on.any():
        return None
    p, a = p[on], a[on]
    k, r = rnd.choice(len(p), n, p=a / a.sum()), rnd.random((n, 2))
    r[r.sum(1) > 1] = 1 - r[r.sum(1) > 1]
    p = p[k]
    return p[:, 0] + r[:, :1] * (p[:, 1] - p[:, 0]) + r[:, 1:] * (p[:, 2] - p[:, 0])


def alike(a, b):
    return float(np.corrcoef(a, b)[0, 1])


def test_the_workshops_walls_and_floor_are_drawn_as_in_the_app(registered, tmp_path):
    """The dirt at a wall's foot, the panels' joints and the floor's wear lie where Blender draws them (before: a 20 cm
    square repeated – no likeness); a trapezoid sheet's ribs lean the way they do in Blender, on all four walls."""
    from fresing_render.blender import maker_workshop as MW
    sc = hall()
    MW.set_wall(sc, "wAB", material="trapezoid")
    MW.set_wall(sc, "wDA", material="trapezoid")
    MW.set_wall(sc, "wCD", material="brick")
    bpy.context.view_layer.update()
    doc, binary, out = export(sc, tmp_path, size=1024)

    def look(ob, word):
        return next(s.material for s in ob.material_slots if s.material and s.material.name.startswith("FR_ws " + word)
                    and any(ob.material_slots[p.material_index].material == s.material for p in ob.data.polygons))

    floor = bpy.data.objects["FR ws floor r1"]
    m = look(floor, "concrete")
    p = spots_in(floor, m, (0, 0, 1))
    page, app = L.shown(doc, binary, floor.name, p, (0, 0, 1)), L.blender_shows(floor, m, p, (0, 0, 1))
    assert alike(page.mean(1), app.mean(1)) > 0.9
    wall = bpy.data.objects["FR ws wall wBC"]
    m = look(wall, "sandwich")
    p = spots_in(wall, m, (1, 0, 0))
    page, app = L.shown(doc, binary, wall.name, p, (1, 0, 0)), L.blender_shows(wall, m, p, (1, 0, 0))
    assert alike(page.mean(1), app.mean(1)) > 0.6
    for name, nrm, along in (("wAB", (0, -1, 0), 0), ("wDA", (-1, 0, 0), 1)):
        wall = bpy.data.objects["FR ws wall " + name]
        m = look(wall, "trapezoid")
        p = spots_in(wall, m, nrm)
        lean = L.shown(doc, binary, wall.name, p, nrm, "normal")[:, 0] * 2 - 1          # along the picture's u …
        app = L.blender_shows(wall, m, p, nrm, "Normal")[:, along]
        lean *= L.u_way(doc, binary, wall.name, nrm, along, "normal")                   # … in the world
        assert alike(lean, app) > 0.6, name
    wall = bpy.data.objects["FR ws wall wCD"]
    m = look(wall, "brick")
    p = spots_in(wall, m, (0, 1, 0))
    page, app = L.shown(doc, binary, wall.name, p, (0, 1, 0)), L.blender_shows(wall, m, p, (0, 1, 0))
    red, want = page.max(1) - page.min(1), app.max(1) - app.min(1)                    # mortar is grey, a brick is red
    assert alike(red, want) > 0.6, alike(red, want)


def test_the_looks_of_0820b_are_drawn_as_in_the_app(registered, tmp_path):
    """Task 0881c (review 0865b, finding 8): before, these repeated as a 20 cm square (likeness 0.0)."""
    from fresing_render.blender import maker_workshop as MW
    sc = hall()
    MW.set_wall(sc, "wAB", material="cassette")
    MW.set_wall(sc, "wBC", material="plaster")
    MW.set_room(sc, "r1", floor="floor_tiles")
    bpy.context.view_layer.update()
    doc, binary, out = export(sc, tmp_path, size=1024)
    for name, nrm, word, least in (("FR ws wall wAB", (0, -1, 0), "cassette", 0.75),
                                   ("FR ws wall wBC", (1, 0, 0), "plaster", 0.9),
                                   ("FR ws floor r1", (0, 0, 1), "floor_tiles", 0.9)):
        ob = bpy.data.objects[name]
        m = next(s.material for s in ob.material_slots if s.material and s.material.name.startswith("FR_ws " + word)
                 and spots_in(ob, s.material, nrm) is not None)
        p = spots_in(ob, m, nrm)
        page, app = L.shown(doc, binary, name, p, nrm), L.blender_shows(ob, m, p, nrm)
        assert alike(page.mean(1), app.mean(1)) > least, (word, alike(page.mean(1), app.mean(1)))
