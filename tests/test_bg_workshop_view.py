"""Task 0639b: the doll's house of the background "Workshop with overhead crane" (blender/bg_workshop_view.py) and the looks
of what stands in it (bg_workshop_looks.py): a camera on each side, from above, inside, and one that goes round."""

from __future__ import annotations

SECS = 126      # until a run has recorded it (task 1022)

import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.core import bg_workshop as core  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402

DATA = os.path.join(os.path.dirname(__file__), "..", "fresing_render", "data")
SIDE = {"wAB": (0, -1), "wBC": (1, 0), "wCD": (0, 1), "wDA": (-1, 0)}


@pytest.fixture(scope="module")
def hall(tmp_path_factory):
    """The test mill in its hall, made once; no test here changes it for the next."""
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    from fresing_render.blender import maker_workshop, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    maker_workshop.forget()
    sc.fresing.out_folder = str(tmp_path_factory.mktemp("hall"))
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_mill.step"), quality="draft") == {"FINISHED"}
    sc.fresing.background = "WORKSHOP_CRANE"
    bpy.context.view_layer.update()
    yield sc
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _parts(sc):
    """(the machine's middle, {name: V of what a whole object carries}, half length, half width, the roof's top)."""
    from fresing_render.blender import bg_workshop_view as VIEW
    from fresing_render.blender import maker_workshop as MW
    obs = MW.objects(sc)
    ws = MW.get(sc)
    xs, ys = [p[0] for p in ws.nodes.values()], [p[1] for p in ws.nodes.values()]
    c = Vector(obs["wall wAB"][VIEW.C])
    top = max((obs["roof r1"].matrix_world @ v.co).z for v in obs["roof r1"].data.vertices)
    return c, {n: tuple(ob[VIEW.V]) for n, ob in obs.items() if VIEW.V in ob}, (min(xs), max(xs), min(ys), max(ys)), top


def _left_out(sc, eye):
    from fresing_render.blender import bg_workshop_view as VIEW
    c, v, _box, _top = _parts(sc)
    return {n for n, w in v.items() if VIEW.hidden(eye, c, w)}


@pytest.mark.parametrize("wall", SIDE)
def test_the_wall_that_faces_the_camera_goes_with_all_that_is_on_it(hall, wall):
    from fresing_render.blender import maker_workshop as MW
    c, _v, _box, _top = _parts(hall)
    gone = _left_out(hall, (c.x + 60 * SIDE[wall][0], c.y + 60 * SIDE[wall][1], c.z + 2))
    on_it = {f"opening {o.id} frame" for o in MW.get(hall).openings if o.wall == wall}
    assert gone == {f"wall {wall}", f"flashings {wall}"} | on_it


def test_inside_nothing_goes_and_from_above_the_roof(hall):
    c, _v, (x0, x1, y0, y1), top = _parts(hall)
    level = W.room_level(__import__("fresing_render.blender.maker_workshop", fromlist=["x"]).get(hall), "r1")
    for x in np.linspace(x0 + 0.16, x1 - 0.16, 7):
        for y in np.linspace(y0 + 0.16, y1 - 0.16, 5):
            for z in (level + 0.1, level + 3.0, top - 0.4):
                assert _left_out(hall, (x, y, z)) == set()
    assert _left_out(hall, (c.x, c.y, top + 5.0)) == {"roof r1", "lamps r1"}


@pytest.mark.parametrize("radius,up", [(10.0, 2.0), (17.0, 3.0), (30.0, 4.0), (30.0, 20.0)])
def test_a_turntable_takes_each_wall_away_once(hall, radius, up):
    """Round the machine: a thing goes once and comes back once, whatever the radius (at 10 m the camera is inside on two
    sides); and a wall goes and comes when the camera is beside it, seen edge on."""
    from fresing_render.blender import bg_workshop_view as VIEW
    c, v, _box, _top = _parts(hall)
    turns = np.linspace(0.0, 2 * math.pi, 721)[:-1]
    eyes = [(c.x + radius * math.cos(a), c.y + radius * math.sin(a), c.z + up) for a in turns]
    for name, w in v.items():
        seen = [VIEW.hidden(e, c, w) for e in eyes]
        changes = [i for i in range(len(seen)) if seen[i] != seen[i - 1]]
        assert len(changes) <= 2, name
        far = Vector(w).length
        for i in changes:
            off = abs((Vector(eyes[i]) - c).dot(Vector(w)) / far - far)
            assert off < 2 * math.pi * radius / 720 + 1e-6, name


def test_downpipes_go_with_their_wall_and_gutters_with_the_roof(hall):
    from fresing_render.blender import bg_workshop_view as VIEW
    from fresing_render.blender import maker_workshop as MW
    ob = MW.objects(hall)["trim r1"]
    n = len(ob.data.vertices)
    v, co = np.empty(n * 3, np.float32), np.empty(n * 3, np.float32)
    ob.data.attributes[VIEW.V].data.foreach_get("vector", v)
    ob.data.vertices.foreach_get("co", co)
    v, co = v.reshape(-1, 3), co.reshape(-1, 3)
    low = co[:, 2] < co[:, 2].min() + 1.0                            # the feet of the pipes
    assert low.any() and np.all(v[low, 2] == 0.0)
    c = np.array(ob[VIEW.C])
    assert np.all(np.sign(v[low, 1]) == np.sign(co[low, 1] - c[1]))
    high = co[:, 2] > co[:, 2].max() - 0.3
    assert np.all(v[high, 2] > 0.0) and VIEW.V not in ob


def test_an_l_shaped_and_a_turned_hall():
    """An inner corner's walls never go (a camera in the other leg stands beyond their line); a turned hall works too."""
    from fresing_render.blender import bg_workshop_view as VIEW
    ws = W.rectangle(20.0, 10.0)
    a = math.radians(30)
    for k, (x, y) in list(ws.nodes.items()):
        ws.nodes[k] = (x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a))
    mid = tuple(sum(p[i] for p in ws.nodes.values()) / 4 for i in (0, 1))
    got = VIEW.walls(ws, ws.rooms[0].id, mid)
    assert sorted(round(math.hypot(*v), 3) for v in got.values()) == [5.0, 5.0, 10.0, 10.0]

    ell = W.rectangle(20.0, 10.0)
    ell.walls.clear()
    ell.nodes = dict(zip("ABCDEF", [(0.0, 0.0), (20.0, 0.0), (20.0, 8.0), (8.0, 8.0), (8.0, 20.0), (0.0, 20.0)]))
    ell.walls = [W.Wall(f"w{p}{q}", p, q, 0.3) for p, q in zip("ABCDEF", "BCDEFA")]
    ell.sync_rooms()
    room = core.room_with(ell, 4.0, 4.0)
    assert room and set(VIEW.walls(ell, room, (4.0, 4.0))) == {"wAB", "wBC", "wEF", "wFA"}


# ------------------------------------------------------------------------------------------- what Cycles draws of it

def _shoot(sc, eye, at, folder, size=(96, 54), lens=60.0):
    """A small render; the machine shines magenta and is the only thing that does."""
    cam = bpy.data.objects.get("view cam") or bpy.data.objects.new("view cam", bpy.data.cameras.new("view cam"))
    if cam.name not in sc.collection.objects:
        sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.lens, cam.data.clip_end = lens, 500.0
    cam.location = eye
    cam.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    r = sc.render
    if r.engine != "CYCLES":
        r.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.device, sc.cycles.use_denoising = 4, "CPU", False
    sc.cycles.max_bounces, sc.cycles.seed = 2, 0
    r.resolution_x, r.resolution_y, r.resolution_percentage = *size, 100
    r.image_settings.file_format = "PNG"
    sc.view_settings.view_transform, sc.view_settings.look = "Standard", "None"
    r.filepath = os.path.join(str(folder), "shot.png")
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(r.filepath, check_existing=False)
    px = np.array(img.pixels[:], np.float32).reshape(size[1], size[0], 4)[:, :, :3]
    bpy.data.images.remove(img)
    return px


@pytest.fixture(scope="module")
def shining(hall):
    from fresing_render.blender import build
    from fresing_render.blender import surroundings as SB
    m = bpy.data.materials.new("shine")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    e, o = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
    e.inputs["Color"].default_value, e.inputs["Strength"].default_value = (1.0, 0.0, 1.0, 1.0), 20.0
    nt.links.new(e.outputs[0], o.inputs[0])
    n = 0
    for ob in build.iter_parts(hall):
        if ob.type == "MESH" and not SB._is_crane(build.model_root_of(ob)):
            for s in ob.material_slots:
                s.material = m
                n += 1
    assert n
    return hall


def _magenta(px) -> int:
    return int(np.sum((px[:, :, 0] > 0.6) & (px[:, :, 2] > 0.6) & (px[:, :, 1] < 0.45 * px[:, :, 0])))


def _uncut(sc):
    """Every hall object without its plane; returns what puts them back."""
    from fresing_render.blender import bg_workshop_view as VIEW
    had = [(ob, list(ob[VIEW.V])) for ob in bpy.data.objects if any(ob.get(VIEW.V, ()))]
    for ob, _v in had:
        ob[VIEW.V] = [0.0, 0.0, 0.0]
        ob.update_tag()

    def back():
        for ob, v in had:
            ob[VIEW.V] = v
            ob.update_tag()
    return back


VIEWS = {"front": (1.5, -22, 4), "back": (-1.5, 22, 4), "far end": (30, 1, 4), "door end": (-26, 5, 4), "above": (4, -10, 22)}


@pytest.mark.parametrize("view", VIEWS)
def test_a_camera_outside_sees_the_machine(shining, view, tmp_path):
    c, _v, _box, _top = _parts(shining)
    eye = c + Vector(VIEWS[view])
    cut = _magenta(_shoot(shining, eye, c, tmp_path))
    back = _uncut(shining)
    try:
        closed = _magenta(_shoot(shining, eye, c, tmp_path))
    finally:
        back()
    # (the big door stands open: through it the closed hall shows part of the machine too)
    most = 0.6 if view == "door end" else 0.35
    assert cut >= 30 and closed < cut * most, (cut, closed)


def test_a_camera_inside_sees_the_closed_hall(shining, tmp_path):
    c, _v, (x0, _x1, y0, _y1), _top = _parts(shining)
    eye, at = (x0 + 1.0, y0 + 1.0, c.z + 0.6), c + Vector((6, 3, 1))
    a = _shoot(shining, eye, at, tmp_path, lens=16.0)
    back = _uncut(shining)
    try:
        b = _shoot(shining, eye, at, tmp_path, lens=16.0)
    finally:
        back()
    assert np.abs(a - b).max() < 0.02


# --------------------------------------------------------------------------------------------- what stands in the hall

def test_the_looks_and_the_ground(hall):
    from fresing_render.blender import bg_workshop_looks as LOOKS
    from fresing_render.blender import bg_workshop_view as VIEW
    from fresing_render.blender import surroundings as SB
    obs = {ob[SB.TAG]: ob for ob in SB._objects(hall)}
    assert set(obs) == set(core.ROLES) | {"yard", "land"}
    worn = {m["fr_env"] for ob in obs.values() for m in ob.data.materials}
    assert set(LOOKS.KEYS) <= worn
    for k in LOOKS.KEYS:
        m = SB.material(k)
        assert m.get("fr_out_v") == LOOKS.VERSION and m.node_tree.get_output_node("ALL").inputs["Surface"].is_linked
    # the tall things go whole, with their shadow; the ground lies under the floor and the yard
    assert all(obs[r].get(VIEW.WHOLE) for r in core.ROLES[1:]) and not any(obs[core.ROLES[0]].get(VIEW.V, ()))
    z = lambda ob: ob.matrix_world.translation.z                                      # noqa: E731
    assert z(obs["land"]) == pytest.approx(z(obs["contents"])) and core.LAND > 0
    tall = max((obs["contents"].matrix_world @ v.co).z for v in obs["contents"].data.vertices)
    assert tall < z(obs["contents"]) + 1.3                                            # what stays is low


def test_no_open_ground_where_there_is_a_terrain(hall, monkeypatch):
    from fresing_render.blender import bg_workshop as BG
    from fresing_render.blender import maker_workshop as MW
    from fresing_render.blender import surroundings as SB
    monkeypatch.setattr(SB, "_terrain", lambda scene: object())
    n = len(bpy.data.objects)
    assert BG._land(hall, hall.fresing, SB.root_object(), None, MW.get(hall)) == 0.0 and len(bpy.data.objects) == n
