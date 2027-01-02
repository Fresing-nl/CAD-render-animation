"""1054b – motion must never trade away a pick, a render, or the user's own preview settings."""
import bpy
import pytest

from fresing_render.blender import view_level as view


def test_preview_budget():
    assert view.pixel_size('SHARP', 8_000_000, .09) == 1
    assert view.pixel_size('BALANCED', 3050*1820, .03) == 4
    assert view.pixel_size('SMOOTH', 3050*1820, .03) == 8
    assert view.pixel_size('BALANCED', 3050*1820, .09) == 8
    assert view.pixel_size('BALANCED', 640*480, .01) == 1


def test_preview_one_restart_and_restore():
    sc = bpy.context.scene
    c = sc.cycles
    old = view.preview(sc)
    try:
        sc.render.preview_pixel_size = '2'
        c.preview_samples, c.use_preview_denoising = 47, True
        final = (c.samples, c.use_denoising, sc.render.resolution_percentage)
        view.moving(sc, 4)
        assert view.preview(sc) == ('4', 1, False)
        view.moving(sc, 8)
        assert view.preview(sc) == ('4', 1, False)
        assert final == (c.samples, c.use_denoising, sc.render.resolution_percentage)
        view.reset()
        assert view.preview(sc) == ('2', 47, True)
        view.moving(sc, 4)
        c.preview_samples = 32
        view.reset()
        assert view.preview(sc) == ('2', 32, True)
    finally:
        sc.render.preview_pixel_size, c.preview_samples, c.use_preview_denoising = old


def test_copy_and_undo_during_motion():
    sc = bpy.context.scene
    original = view.preview(sc)
    view.moving(sc, 4)
    other = sc.copy()
    try:
        other.cycles.preview_samples = 31
        view.reset()
        assert view.preview(other) == (original[0], 31, original[2])
        assert view._RESTORE not in other.cycles and view._RESTORE not in sc.cycles
        other.render.preview_pixel_size = '4'
        other.cycles.preview_samples, other.cycles.use_preview_denoising = 1, False
        view.reset()
        assert view.preview(other) == ('4', 1, False)
    finally:
        bpy.data.scenes.remove(other)


def test_plain_keeps_original_ray_and_other_views():
    from mathutils import Matrix, Vector
    sc = bpy.context.scene
    bpy.ops.mesh.primitive_uv_sphere_add(location=(100, 100, 1))
    ob = bpy.context.object
    ob['fr_ws_part'] = 'roof'
    ob.select_set(False)
    dg = bpy.context.evaluated_depsgraph_get()
    box = ob.evaluated_get(dg)
    def eye(z):
        return Matrix.Translation(Vector((-100, -100, -z))), 1800, True
    args = ob, box, bpy.context.view_layer
    ray = (100.55,100,10), (0,0,-1)
    original = sc.ray_cast(dg,*ray)
    try:
        assert view.set_detail(*args, [eye(700)], {}, False)
        assert box.display_type == 'BOUNDS' and ob.display_type == 'TEXTURED'
        hit = sc.ray_cast(dg,*ray)
        assert hit[4] == ob and hit[1] == original[1] and hit[1].z < 1.99
        assert view.set_detail(*args,[eye(700),eye(4)], {}, False)
        assert box.display_type == 'TEXTURED'
        ob.select_set(True)
        assert not view.set_detail(*args,[eye(700)], {}, False)
        del ob['fr_ws_part']
        ob.select_set(False)
        assert not view.set_detail(*args,[eye(700)], {}, False)
    finally:
        bpy.data.objects.remove(ob, do_unlink=True)
