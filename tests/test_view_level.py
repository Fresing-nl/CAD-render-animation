"""1054b – motion must never trade away a pick, a render, or the user's own preview settings."""

SECS = 3      # until a run has recorded it (task 1022)
from types import SimpleNamespace as NS

import pytest

bpy = pytest.importorskip('bpy')

from fresing_render.blender import view_level as view


@pytest.fixture(scope="module", autouse=True)
def fresh_scene():
    import addon_utils
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)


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
    from fresing_render.blender import clash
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
    geometry = clash._mesh_arrays(box.data)
    try:
        assert view.set_detail(*args, [eye(700)], {}, False)
        assert box.display_type == 'BOUNDS' and ob.display_type == 'TEXTURED'
        assert all((a == b).all() for a, b in zip(geometry, clash._mesh_arrays(box.data)))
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


def test_last_move_sets_the_deadline(monkeypatch):
    sc = bpy.context.scene
    original = view.preview(sc)
    region = NS(type='WINDOW', as_pointer=lambda: 17)
    area = NS(type='VIEW_3D', regions=[region], spaces=NS(active=NS(shading=NS(type='RENDERED'))))
    win = NS(scene=sc, screen=NS(areas=[area], is_animation_playing=False))
    clock = NS(monotonic=lambda: now)
    context = NS(window_manager=NS(windows=[win]))
    app = NS(is_job_running=lambda job: False)
    monkeypatch.setattr(view, 'bpy', NS(context=context, app=app, data=NS(scenes=[sc])))
    monkeypatch.setattr(view, '_choice', lambda: 'BALANCED')
    monkeypatch.setattr(view, 'time', clock)
    def turn(t, seconds):
        view._views[17] = view._View((sc.session_uid, True), t, seconds, 3050*1820, True)
    view.reset()
    try:
        now = 1.
        turn(now, .03)
        assert view._advance() == pytest.approx(.2)
        assert view.preview(sc) == ('4', 1, False)
        now = 1.15
        turn(now, .08)
        now = 1.21
        assert view._advance() == pytest.approx(.14)
        assert view.preview(sc) == ('4', 1, False)
        now = 1.351
        assert view._advance() is None
        assert view.preview(sc) == original
        turn(now, .08)
        view._advance()
        assert view.preview(sc) == ('8', 1, False)
        # A long swap can take longer than the gesture deadline. During
        # Fly a new angle still counts once, but a stationary view expires.
        win.modal_operators = [NS(bl_idname='VIEW3D_OT_fly')]
        turn(now, 1.3)
        now += 1.3
        assert view._advance() == pytest.approx(.2)
        assert view.preview(sc) == ('8', 1, False)
        now += .21
        assert view._advance() is None
        assert view.preview(sc) == original
        win.modal_operators.clear()
        turn(now, 1.3)
        now += 1.3
        assert view._advance() is None
        assert view.preview(sc) == original
        turn(now, .08)
        view._advance()
        win.screen.areas.clear()
        assert view._advance() is None
        assert view.preview(sc) == original
    finally:
        view.reset()


def test_batches_redraw_only_once_and_leave_no_timer_work(monkeypatch):
    start = [1.]
    key = 123, "Layer"
    redraws = []
    objects = {str(i): NS(type='MESH', evaluated_get=lambda dg: NS(display_type='BOUNDS')) for i in range(33)}
    class Objects:
        def __iter__(self):
            return (NS(name=k) for k in objects)

        def get(self, name):
            return objects.get(name)
    layer = NS(objects=Objects(), depsgraph=True)
    area = NS(tag_redraw=lambda: redraws.append(1))
    layers = {key: ({"fr_real_made": True}, layer, [area], [True])}
    monkeypatch.setattr(view, '_plain_views', lambda: layers)
    monkeypatch.setattr(view, 'time', NS(monotonic=lambda: start[0]))
    def update(*args):
        start[0] += .005
        return True
    monkeypatch.setattr(view, 'set_detail', update)
    monkeypatch.setattr(view, '_boxes', {})
    monkeypatch.setattr(view, '_pending', {})
    monkeypatch.setattr(view, '_dirty', {key})
    monkeypatch.setattr(view, '_views', {17: view._View((123, False, (), key), 1., 0, 0, True)})
    assert view._settle(1.1, 'BALANCED') == pytest.approx(.1)
    assert not view._pending
    assert view._settle(1.21, 'BALANCED') == .01
    assert not redraws
    assert view._settle(1.22, 'BALANCED') is None
    assert view._settle(1.23, 'BALANCED') is None
    assert redraws == [1]
    assert view._boxes[key] == set(objects)
