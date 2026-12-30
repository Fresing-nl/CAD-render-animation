"""Task 0820c: a site of many buildings in Blender – each far building one object, one change worked out on that building only,
its lamps quick to render – against the same site part by part and built anew."""

import json
import math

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


# --------------------------------------------------------------------------------------------------------- one change

def state_of(scene):
    _MF, MW, LF = mods()
    img = bpy.data.images.get(LF.FL.MAP_IMAGE) if hasattr(LF.FL, "MAP_IMAGE") else None
    lamp = MW.lamp_object(scene)
    n = len(lamp.data.vertices)
    co = np.empty(n * 3, np.float32)
    lamp.data.vertices.foreach_get("co", co)
    return {"names": sorted(MW.objects(scene)), "faces": faces_of(scene),
            "problems": sorted(repr(p) for p in MW.checked(scene)),
            "lamps": np.array(sorted(map(tuple, co.reshape(-1, 3).round(3)))),
            "map": LF.MAP[scene.name][3].copy() if scene.name in LF.MAP else None}


CHANGES = {
    "eaves": lambda MW, sc: MW.set_room(sc, "b2r1", eaves=5.0),
    "roof": lambda MW, sc: MW.set_room(sc, "b3r1", roof="pitched", pitch=12.0),
    "a door wider": lambda MW, sc: MW.set_opening(sc, "b4o1", width=2.8),
    "a door more": lambda MW, sc: MW.add_opening(sc, "b5wCD", 6.0, "roller"),
    "a door less": lambda MW, sc: MW.remove_opening(sc, "b1o2"),
    "moved": lambda MW, sc: __import__("fresing_render.blender.maker_site", fromlist=["x"]).move(
        sc, next(b.id for b in __import__("fresing_render.blender.maker_site", fromlist=["x"]).buildings(sc)
                 if "b6r1" in b.rooms), 2.0, -1.0, 10.0),
}


@pytest.mark.parametrize("what", list(CHANGES))
def test_one_change_gives_what_a_fresh_build_gives(what):
    MF, MW, LF = mods()
    sc = site()
    MW.checked(sc)
    kept = {n: ob.data.as_pointer() for n, ob in MW.objects(sc).items()}
    CHANGES[what](MW, sc)
    assert MW.TIMES["short"] and MW.TIMES["changed"] == 1, MW.TIMES
    assert {n: ob.data.as_pointer() for n, ob in MW.objects(sc).items()} == kept
    a = state_of(sc)
    ws = W.from_data(W.to_data(MW.get(sc)))
    sc = fresh()
    MW.new_from(sc, ws)
    b = state_of(sc)
    assert a["names"] == b["names"]
    assert near(a["faces"], b["faces"])
    assert a["problems"] == b["problems"]
    assert a["lamps"].shape == b["lamps"].shape and np.abs(a["lamps"] - b["lamps"]).max() < 2e-3
    assert a["map"] is not None and a["map"].shape == b["map"].shape
    assert np.abs(a["map"].astype(float) - b["map"].astype(float)).max() < 1e-4


def test_a_copy_is_what_reading_the_settings_again_gives():
    ws = estate.workshop(3)
    ws.yards = [{"id": "y1", "points": [[0.0, 0.0], [1.0, 0.0], [1.0, 1.0]], "surface": "concrete", "plane": [0.0, 0.0, 0.0]}]
    a, b = W.duplicate(ws), W.from_data(W.to_data(ws))
    assert json.dumps(W.to_data(a), sort_keys=True) == json.dumps(W.to_data(b), sort_keys=True)
    a.rooms[0].more["looks"] = {}
    a.walls[0].thickness = 9.0
    a.nodes.clear()
    assert ws.rooms[0].more["looks"] and ws.walls[0].thickness != 9.0 and ws.nodes


# ------------------------------------------------------------------------------------------------- apart, together again

def test_a_machine_that_comes_in_sets_its_building_apart(monkeypatch):
    MF, MW, _LF = mods()
    from fresing_render.blender import maker_doors as MD
    from fresing_render.blender import maker_site as MS
    sc = site()
    name = MF.joined(sc)["b1r1"]
    x, y = MS.building(sc, next(b.id for b in MS.buildings(sc) if "b1r1" in b.rooms)).middle
    monkeypatch.setattr(MS, "_machine_points", lambda scene: [(None, (x, y))])
    monkeypatch.setattr(MF, "_stood_on", lambda scene: [])
    assert MF.follow(sc) == 1
    assert name not in MW.objects(sc) and "wall b1wAB" in MW.objects(sc)
    assert len(MF.joined(sc)) == HALLS - 1
    assert {d[MD.DOOR_TAG] for d in MD.doors(sc)} == {o.id for o in MW.get(sc).openings
                                                      if o.id.startswith("b1o") and D.opens(o)}
    assert MF.follow(sc) == 0
    monkeypatch.setattr(MS, "_machine_points", lambda scene: [])
    MW.set_room(sc, "b1r1", eaves=5.5)                       # it stays apart until everything is made again
    assert "wall b1wAB" in MW.objects(sc)
    MW.build(sc)
    assert MF.joined(sc)["b1r1"] == name and not MD.doors(sc)


def test_open_the_doors_hangs_the_picked_buildings_doors():
    MF, MW, _LF = mods()
    from fresing_render.blender import maker_doors as MD
    sc = site()
    MW.state(sc)["pick"] = "opening b2o1"
    assert bpy.ops.fresing.maker_open_doors() == {"FINISHED"}
    assert MD.doors(sc) and all(d[MD.DOOR_TAG].startswith("b2") for d in MD.doors(sc))
    MW.build(sc)                                             # a lead motion moves them: they stay hung
    assert all(d[MD.DOOR_TAG].startswith("b2") for d in MD.doors(sc)) and MD.doors(sc)


def test_a_wall_of_a_far_building_is_hit_through_its_roof():
    from mathutils import Vector
    MF, MW, _LF = mods()
    sc = site()
    ob = MW.objects(sc)[MF.joined(sc)["b1r1"]]
    ws = MW.get(sc)
    (ax, ay), (bx, by) = (ws.nodes[k] for k in (ws.wall("b1wBC").a, ws.wall("b1wBC").b))
    cx, cy = (np.array([ws.nodes[k] for k in ws.rooms[0].nodes]).mean(axis=0))
    to = Vector(((ax + bx) / 2, (ay + by) / 2, ws.rooms[0].level + 2.0))
    start = to + (Vector((cx, cy, to.z)) - to).normalized() * 6.0 + Vector((0.0, 0.0, 30.0))
    ok, _p, _n, face = ob.ray_cast(start, (to - start).normalized())
    assert ok and not MF.part_at(ob.data, face).startswith("wall ")                   # (the roof is in front)
    got = MF.ray_to_wall(ob, start, to - start)
    assert got is not None

    def off(w):
        (ax, ay), (bx, by) = ws.nodes[w.a], ws.nodes[w.b]
        L = math.hypot(bx - ax, by - ay)
        return abs((got[0].x - ax) * (by - ay) - (got[0].y - ay) * (bx - ax)) / L
    assert min(off(w) for w in ws.walls if w.id.startswith("b1w")) < 0.4


def test_the_weather_reaches_a_far_building():
    MF, MW, _LF = mods()
    from fresing_render.blender import maker_looks, ui_maker_looks
    sc = site()
    maker_looks.set_weather(sc, "old")
    assert "FR" or ui_maker_looks
    for ob in MW.objects(sc).values():
        used = {p.material_index for p in ob.data.polygons}
        assert {ob.data.materials[i].get("fr_ws_age") for i in used} == {"old"}


# ----------------------------------------------------------------------------------------------------------- the lamps

def lit(scene) -> int:
    from fresing_render.blender import maker_workshop as MW
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    return sum(1 for i in dg.object_instances if i.is_instance and i.object.type == "LIGHT" and i.parent
               and i.parent.name == MW.lamp_object(scene).name)


def test_the_lamps_are_as_cheap_as_they_can_be():
    from fresing_render.blender import maker_lamps as ML
    MF, MW, _LF = mods()
    sc = site()
    s = sc.fresing
    s.live_update = False
    s.lighting = "SKY"
    s.sun_elevation = 40.0
    first, second = [ob.data for ob in MW._lamp_light().objects if ob.type == "LIGHT"]
    assert first.cycles.use_multiple_importance_sampling and not second.cycles.use_multiple_importance_sampling
    assert (first.energy, first.shadow_soft_size) == (second.energy, second.shadow_soft_size)
    rooms = MW._CACHE["lamps"]
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    p = rooms["b1r1"][0]
    cam.location = (p[0], p[1], p[2] - 2.0)
    bpy.context.view_layer.update()
    ML.sync_for_render(sc)
    assert not sc.cycles.use_light_tree and ML._around(MW.lamp_object(sc), [cam.location]) == len(rooms["b1r1"])
    g = MW.lamp_object(sc).modifiers[0].node_group
    assert ML.is_new(g)
    cam.location = (0.0, 0.0, 200.0)
    bpy.context.view_layer.update()
    ML.sync_for_render(sc)
    assert sc.cycles.use_light_tree
    assert lit(sc) == sum(map(len, rooms.values()))


def test_one_building_changed_while_a_machine_came_into_another(monkeypatch):
    MF, MW, _LF = mods()
    from fresing_render.blender import maker_site as MS
    sc = site()
    x, y = next(b for b in MS.buildings(sc) if "b2r1" in b.rooms).middle
    monkeypatch.setattr(MS, "_machine_points", lambda scene: [(None, (x, y))])
    MW.set_room(sc, "b1r1", eaves=5.5)                       # nobody told the workshop about the machine
    assert "wall b2wAB" in MW.objects(sc) and "b2r1" not in MF.joined(sc) and "b1r1" in MF.joined(sc)
    a = sorted((round(f[1]), round(f[2]), f[0]) for f in faces_of(sc))
    ws = W.from_data(W.to_data(MW.get(sc)))
    sc = fresh()
    MW.new_from(sc, ws)
    assert a == sorted((round(f[1]), round(f[2]), f[0]) for f in faces_of(sc))


def test_from_eight_buildings_to_seven_and_back():
    MF, MW, _LF = mods()
    from fresing_render.blender import maker_site as MS
    sc = site(F.MANY)
    assert len(set(MF.joined(sc).values())) == F.MANY
    b = next(b for b in MS.buildings(sc) if "b8r1" in b.rooms)
    def edit(ws):
        for w in [w for w in ws.walls if w.id in b.walls]:
            ws.openings = [o for o in ws.openings if o.wall != w.id]
            ws.walls.remove(w)
        ws.rooms = [r for r in ws.rooms if r.id not in b.rooms]
        used = {k for w in ws.walls for k in (w.a, w.b)}
        ws.nodes = {k: p for k, p in ws.nodes.items() if k in used}
    MW._change(sc, edit)
    assert not MF.joined(sc) and "wall b1wAB" in MW.objects(sc) and not [n for n in MW.objects(sc) if n.startswith("building")]
    n = len(MW.objects(sc))
    MS.add(sc, "store", 300.0, 0.0, 0.0)
    assert len(set(MF.joined(sc).values())) == 1 and len(MW.objects(sc)) == n + 1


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


def _instanced_lights(sc) -> dict:
    """{light data name: how many of it the lamps put into the scene}."""
    out: dict = {}
    dg = bpy.context.evaluated_depsgraph_get()
    for i in dg.object_instances:
        if i.is_instance and i.object.type == "LIGHT":
            out[i.object.data.name] = out.get(i.object.data.name, 0) + 1
    return out


def test_near_halls_keep_the_light_a_small_site_has(monkeypatch):
    """Far from the camera the lamps hang on the quick light, near it (and on a small site all) on the one of before."""
    from fresing_render.blender import maker_lamps as ML
    MF, MW, _LF = mods()
    sc = site()
    ob = MW.lamp_object(sc)
    n = len(ob.data.vertices)
    first, second = [o.data.name for o in MW._lamp_light().objects]
    monkeypatch.setattr(ML, "SMALL", n)
    ML._hang(ob.data, ML._far(ob.data, [(1e4, 0.0, 0.0)]))
    bpy.context.view_layer.update()
    assert _instanced_lights(sc) == {first: n}
    monkeypatch.setattr(ML, "SMALL", 3)
    monkeypatch.setattr(ML, "CLOSE", 5.0)
    rooms = MW._CACHE["lamps"]
    p, q = rooms["b1r1"][0], rooms["b2r1"][0]
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location = (p[0], p[1], 60.0)
    bpy.context.view_layer.update()
    ML.sync_for_render(sc)
    bpy.context.view_layer.update()
    near = len(rooms["b1r1"])
    assert _instanced_lights(sc) == {first: near, second: n - near}
    ML.sync_for_render(sc, [p, q])                            # a film: near at any frame is near for all of it
    bpy.context.view_layer.update()
    assert _instanced_lights(sc)[first] == near + len(rooms["b2r1"])


def test_the_picture_is_the_same_joined_and_in_parts(tmp_path, monkeypatch):
    """The faces, looks and randoms can all agree and the picture still differ (a look that read the random one bit off drew
    another pattern on the gate and the slab): a small Cycles picture of a hall's front, both ways."""
    from mathutils import Vector

    from fresing_render.blender import world
    from fresing_render.core import studio
    MF, MW, _LF = mods()

    def picture(name):
        sc = site()
        s = sc.fresing
        s.live_update = False
        for k, v in studio.look_settings("SUN", s.background).items():
            setattr(s, k, v)
        world.apply(sc, s)
        ws = MW.get(sc)
        w = ws.wall("b1wAB")
        a, b = (Vector((*ws.nodes[k], 0.0)) for k in (w.a, w.b))
        room = next(r for r in ws.rooms if r.id == "b1r1")
        out = ((a + b) / 2 - sum((Vector((*ws.nodes[k], 0.0)) for k in room.nodes), Vector()) / len(room.nodes)).normalized()
        cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
        sc.collection.objects.link(cam)
        sc.camera, cam.data.lens, cam.data.clip_end = cam, 28.0, 2000.0
        m = (-out).to_track_quat("-Z", "Y").to_matrix().to_4x4()
        m.translation = (a + b) / 2 + out * 22.0 + Vector((0.0, 0.0, 3.0))
        cam.matrix_world = m
        r, c = sc.render, sc.cycles
        r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage = "CYCLES", 320, 160, 100
        r.filepath = str(tmp_path / f"{name}.exr")
        r.image_settings.file_format = "OPEN_EXR"
        c.device, c.samples, c.use_adaptive_sampling, c.use_denoising, c.seed = "CPU", 8, False, False, 0
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(r.filepath)
        px = np.empty(len(img.pixels), np.float32)
        img.pixels.foreach_get(px)
        return px.reshape(-1, img.channels)[:, :3], len(MW.objects(sc))
    one, n = picture("one")
    monkeypatch.setattr(MF, "choose", lambda *a, **k: set())
    parts, many = picture("parts")
    assert many > 10 * n and parts.mean() > 0.05
    off = np.abs(one - parts).max(axis=1) > 0.05 * parts.mean()
    assert off.mean() < 1e-3
