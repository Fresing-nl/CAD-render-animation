"""Task 0432 (0414 point 15): the see-through finishes on a part that has a thickness.

The picture of ``tasks/0414/p15_grille.py``, smaller: a 1 mm and a 20 mm plate with "Plastic grille, fine holes",
seen at 40° in front of a red wall that glows. Before 0432 the thick plate showed its front and back hole grids on
top of each other (a moiré of light and dark rings) and holes on its sides. Now: one even grid on the thick plate,
solid sides, and the 1 mm plate as before (its back face keeps its holes, as a real thin sheet seen at an angle)."""

import math

import numpy as np
import pytest

MM = 0.001


def _box(bpy, sc, name, size, at):
    me = bpy.data.meshes.new(name)
    sx, sy, sz = (s / 2 for s in size)
    v = [(x, y, z) for x in (-sx, sx) for y in (-sy, sy) for z in (-sz, sz)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me.from_pydata(v, [], f)
    me.update()
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.location = at
    return ob


@pytest.fixture(scope="module")
def blender():
    bpy = pytest.importorskip("bpy")
    import addon_utils

    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield bpy
    fresing_render.unregister()


@pytest.fixture(scope="module")
def picture(blender, tmp_path_factory):
    bpy = blender
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector

    from fresing_render.blender import materials
    sc = bpy.context.scene
    thin = _box(bpy, sc, "thin plate", (40 * MM, 1 * MM, 40 * MM), (-25 * MM, 0, 0))
    thick = _box(bpy, sc, "thick plate", (40 * MM, 20 * MM, 40 * MM), (25 * MM, 0, 0))
    mat = materials.ensure_material("Grille", "grille", "RAL 7016", 0.0)
    for ob in (thin, thick):
        materials.assign(ob, mat)
    wall = _box(bpy, sc, "red wall", (400 * MM, 1 * MM, 400 * MM), (0, 150 * MM, 0))
    red = bpy.data.materials.new("red")
    nt = red.node_tree
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1, 0, 0, 1)
    em.inputs["Strength"].default_value = 2.0
    nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    wall.data.materials.append(red)
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(-50), 0, math.radians(20))
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    d, a = 0.22, math.radians(40)
    cam.location = (d * math.sin(a), -d * math.cos(a), 0.0)
    cam.rotation_euler = (math.radians(90), 0, a)
    cam.data.lens = 50
    sc.view_settings.view_transform = "AgX"         # (the limits below were measured in it, before task 0855a)
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 16
    sc.cycles.use_denoising = False
    sc.cycles.transparent_max_bounces = 32
    r.resolution_x, r.resolution_y = 720, 400
    r.resolution_percentage = 100
    r.filepath = str(tmp_path_factory.mktemp("grille") / "grille.png")
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(r.filepath)
    px = np.array(img.pixels[:], np.float32).reshape(img.size[1], img.size[0], 4)[::-1, :, :3]

    def patch(ob, pts):
        """The picture inside the points (object space) of ``ob``."""
        uv = [world_to_camera_view(sc, cam, ob.matrix_world @ Vector(p)) for p in pts]
        xs = [int(p.x * r.resolution_x) for p in uv]
        ys = [int((1 - p.y) * r.resolution_y) for p in uv]
        return px[min(ys):max(ys), min(xs):max(xs)]

    def front(ob):                                   # the middle of the plate's front face
        return patch(ob, [(x * 0.012, -ob.dimensions.y / 2, z * 0.012) for x in (-1, 1) for z in (-1, 1)])

    side = patch(thick, [(0.02, y * 0.007, z * 0.012) for y in (-1, 1) for z in (-1, 1)])     # its +x side
    return dict(thin=front(thin), thick=front(thick), side=side, thin_ob=thin, thick_ob=thick)


def _red(p):
    return (p[..., 0] > 0.6) & (p[..., 0] > 2.5 * p[..., 1])       # the wall glows; a lit side is darker


def test_the_thick_plate_shows_one_even_grid(picture):
    thick = picture["thick"]
    assert 0.2 < _red(thick).mean() < 0.36, _red(thick).mean()     # measured 0.28 (before 0432: 0.22)
    # no moiré: the light let through, averaged over blocks of ~2 x 2 holes (12 px), varies little from block to
    # block – measured 0.05 of its mean, before 0432 0.14 (the rings of the two grids)
    r = thick[..., 0] - thick[..., 1]
    h, w = r.shape
    b = 12
    blocks = np.array([r[i:i + b, j:j + b].mean() for i in range(0, h - b + 1, b) for j in range(0, w - b + 1, b)])
    assert blocks.std() / blocks.mean() < 0.08, (blocks.std() / blocks.mean(), blocks.min(), blocks.max())


def test_the_thick_plate_has_no_holes_on_its_sides(picture):
    assert _red(picture["side"]).mean() < 0.01


def test_the_thin_plate_keeps_its_look(picture):
    thin = _red(picture["thin"])
    assert 0.2 < thin.mean() < 0.32, thin.mean()           # measured 0.26 before and after task 0432
    me = picture["thin_ob"].data
    t = np.empty(len(me.polygons), np.float32)
    me.attributes["fr_sht"].data.foreach_get("value", t)
    assert sorted(np.round(t, 4)) == [-1, -1, -1, -1, 0.001, 0.001]    # front and back: the sheet; four sides: edges
    me = picture["thick_ob"].data
    me.attributes["fr_sht"].data.foreach_get("value", t)
    assert sorted(np.round(t, 4)) == [-1, -1, -1, -1, 0.02, 0.02]


