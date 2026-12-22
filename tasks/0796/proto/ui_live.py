"""Task 0796: the Live water in the REAL Blender window. FR0796_CASE=rock|wheels, FR0796_OUT=<folder>.
xvfb-run -a -s "-screen 0 1280x800x24" blender -p 0 0 1280 800 --enable-event-simulate --python ui_live.py"""
import json, os, subprocess, sys, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
CASE, OUT = os.environ.get('FR0796_CASE', 'rock'), os.environ['FR0796_OUT']
DX = float(os.environ.get('FR0796_DX', '0.1'))
os.makedirs(OUT, exist_ok=True)
R, BAD = {}, []


def check(n, ok, d=''):
    print('PASS' if ok else 'FAIL', n, d, flush=True)
    R[n] = [bool(ok), str(d)]
    if not ok:
        BAD.append(n)


def win():
    return bpy.context.window_manager.windows[0]


def view():
    a = max((a for a in win().screen.areas if a.type == 'VIEW_3D'), key=lambda a: a.width * a.height)
    return a, next(r for r in a.regions if r.type == 'WINDOW')


def shot(n):
    subprocess.run(['import', '-window', 'root', os.path.join(OUT, n + '.png')])


def key(t, **k):
    a, r = view()
    x, y = r.x + r.width // 2, r.y + r.height // 2
    win().event_simulate('MOUSEMOVE', 'NOTHING', x=x, y=y)
    win().event_simulate(t, 'PRESS', x=x, y=y, **k)
    win().event_simulate(t, 'RELEASE', x=x, y=y, **k)


def Z():
    import live
    ob = bpy.data.objects[live.NAME]
    a = np.zeros(len(ob.data.vertices) * 3, 'f')
    ob.data.attributes['position'].data.foreach_get('vector', a)
    return a.reshape(-1, 3)[:, 2].copy()


def look(i, shading='SOLID'):
    import scenes
    sc = bpy.context.scene
    a, r = view()
    x, y, z = *i['at'], i['level']
    eye, at = {'rock': ((x + 4.6, y - 5.0, z + 2.6), (x + 1.6, y + .2, z)),
               'wheels': ((x + 6.0, y + 5.2, z + 2.3), (x - .2, y - .5, z + .1))}[CASE]
    scenes.light(sc, (960, 540), 8)
    scenes.camera(sc, eye, at, 26)
    sp = a.spaces.active
    sp.region_3d.view_perspective = 'CAMERA'
    sp.shading.type = shading
    sp.shading.color_type = 'MATERIAL'
    sp.overlay.show_overlays = False
    sp.region_3d.view_camera_zoom = 21
    import live
    bpy.data.objects[live.NAME].data.materials[0].diffuse_color = (.16, .30, .36, 1)
    m = bpy.data.objects[live.W.river].data.materials
    if m[0]: m[0].diffuse_color = (.16, .30, .36, 1)


def steps():
    import live, scenes
    yield 1.0
    t = time.time()
    sc, W, i = getattr(scenes, CASE)(DX)
    R['solver'] = type(W.p).__name__
    R['cells'] = [W.p.nx, W.p.ny]
    R['set-up s'] = time.time() - t
    yield 1.0
    look(i)
    bpy.ops.ed.undo_push(message='Ready')
    yield 2.0
    shot('0_ready')
    names = [n for n, _b in W.things]
    ob = bpy.data.objects[names[0]]
    if CASE == 'wheels':
        a, r = view()
        sc.frame_set(1)
        yield .5
        T, own = [], []
        def stamp(s, d=None):
            T.append((time.perf_counter(), s.frame_current)); own.append(W.times.get('frame', 0))
        bpy.app.handlers.frame_change_post.append(stamp)
        for rnd in ('first', 'kept'):
            T.clear(); own.clear()
            sc.frame_set(1)
            sc.sync_mode = 'NONE'
            with bpy.context.temp_override(window=win(), area=a, region=r):
                bpy.ops.screen.animation_play()
            for k in range(600):
                yield .1
                if rnd == 'first' and k % 6 == 0 and k < 60:
                    shot(f'play_{sc.frame_current:03d}')
                if sc.frame_current > 90 or len(T) > 95:
                    break
            with bpy.context.temp_override(window=win(), area=a, region=r):
                if win().screen.is_animation_playing:
                    bpy.ops.screen.animation_cancel(restore_frame=False)
            n = len([1 for t, f in T if f > 1])
            R[f'pictures per s, {rnd} time'] = n / (T[-1][0] - T[0][0])
            R[f'our ms per picture, {rnd} time'] = 1e3 * float(np.median(own[2:]))
            yield .5
        bpy.app.handlers.frame_change_post.remove(stamp)
        sc.frame_set(60)
        yield .3
        z60 = Z()
        sc.frame_set(20)
        yield .3
        z20 = Z()
        sc.frame_set(60)
        yield .3
        check('scrub back and forth: the same water', np.array_equal(z60, Z()) and not np.array_equal(z60, z20))
        W.seen.clear()
        W.f = None
        sc.frame_set(59)
        for _ in range(100):
            yield .1
            if W.f == 59:
                break
        sc.frame_set(60)
        yield 1.0
        check('worked out again from a kept state: the same water', np.array_equal(z60, Z()), float(np.abs(z60 - Z()).max()))
        shot('scrub_60')
        # a changed path from frame 40 on
        z30 = W.seen[30]['z'].copy() if 30 in W.seen else None
        for o in names:
            for fc in fcurves(bpy.data.objects[o]):
                if fc.data_path == 'location' and fc.array_index == 0:
                    for k in fc.keyframe_points:
                        if k.co[0] > 40:
                            k.co[1] += (k.co[0] - 40) * .02
                    fc.update()
        sc.frame_set(60)
        yield 1.5
        for _ in range(100):
            yield .1
            if W.f is not None and W.f >= 60:
                break
        check('changed path: the water after it is another', np.abs(z60 - Z()).max() > .01, float(np.abs(z60 - Z()).max()))
        check('changed path: kept before it', z30 is None or 30 in W.seen and np.array_equal(W.seen[30]['z'], z30), sorted(W.seen)[-1])
    # drag
    sc.frame_set(1)
    yield 1.0
    if CASE == 'rock':
        for _ in range(300):                             # the river has settled round the rock first
            if 1 in W.seen:
                break
            yield .1
        yield .5
        z0 = Z()
        m0 = np.array(ob.matrix_world)
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        a, r = view()
        key('G')
        yield .3
        x, y = r.x + r.width // 2, r.y + r.height // 2
        T = []
        n0 = W.p.t
        t0 = time.perf_counter()
        for k in range(24):
            win().event_simulate('MOUSEMOVE', 'NOTHING', x=x + 6 * k, y=y - 3 * k)
            yield .05
            T.append(W.times.get('drag', 0))
            if k % 6 == 5:
                shot(f'drag_{k:02d}')
        R['drag: pictures per s'] = (W.p.t - n0) * W.p.fps / (time.perf_counter() - t0)
        check('drag: the water moves while the part is dragged', np.abs(Z() - z0).max() > .02, float(np.abs(Z() - z0).max()))
        win().event_simulate('LEFTMOUSE', 'PRESS', x=x + 140, y=y - 70)
        win().event_simulate('LEFTMOUSE', 'RELEASE', x=x + 140, y=y - 70)
        yield 1.0
        check('dragged: the part is elsewhere', np.abs(np.array(ob.matrix_world) - m0).max() > .1)
        shot('dragged')
        R['drag ms'] = 1e3 * float(np.median(T))
        key('Z', ctrl=True)
        t1 = time.time()
        for _ in range(150):                             # the water of THIS frame, not only of the first one
            yield .2
            o = bpy.data.objects[names[0]]
            fr_ = bpy.context.scene.frame_current
            if np.abs(np.array(o.matrix_world) - m0).max() < 1e-5 and live.W.mode == 'time' and fr_ in live.W.seen \
                    and (live.W.f in (None, fr_) or live.W.f > fr_):
                break
        R['back after Ctrl+Z s'] = time.time() - t1
        yield 1.0
        check('Ctrl+Z: the part is back', np.abs(np.array(bpy.data.objects[names[0]].matrix_world) - m0).max() < 1e-5)
        check('Ctrl+Z: the water is back', np.abs(Z() - z0).max() < 1e-4, float(np.abs(Z() - z0).max()))
        shot('undone')
        key('Z', ctrl=True, shift=True)
        yield 3.0
        check('Ctrl+Shift+Z: the part is where it was dragged', np.abs(np.array(bpy.data.objects[names[0]].matrix_world) - m0).max() > .1)
        key('Z', ctrl=True)
        yield 3.0
        for k in range(12):
            bpy.data.objects[names[0]].location.x += .1 * (-1) ** k
            bpy.ops.ed.undo_push(message='move')
            yield .1
        for k in range(16):
            key('Z', ctrl=True)
            yield .08
        yield 2.0
        check('16 x Ctrl+Z quickly: still alive', True)
    R['memory MB'] = live.W.bytes() / 1e6 if live.W else None


def fcurves(ob):
    ac = ob.animation_data.action
    try:
        return list(ac.fcurves)
    except AttributeError:
        return [fc for l in ac.layers for s in l.strips for b in s.channelbags if b.slot == ob.animation_data.action_slot for fc in b.fcurves]


def clip():
    """The view in Material preview, frame by frame (this machine draws it on the processor: slower than real)."""
    import live, scenes
    live.SLICE = 1e9
    yield 1.0
    sc, W, i = getattr(scenes, CASE)(DX)
    yield 1.0
    look(i, 'MATERIAL')
    sc.world.node_tree.nodes['Background'].inputs[1].default_value = .1
    sp = view()[0].spaces.active
    sp.shading.use_scene_lights = sp.shading.use_scene_world = True
    a, b = json.loads(os.environ['FR0796_CLIP'])
    t = time.time()
    for f in range(1, a):
        sc.frame_set(f)
    for f in range(a, b + 1):
        sc.frame_set(f)
        yield (8.0 if f == a else .02)
        bpy.ops.wm.redraw_timer(type='DRAW_WIN', iterations=1)
        shot(f'clip_{f:04d}')
    R['s'] = time.time() - t


G = clip() if os.environ.get('FR0796_CLIP') else steps()


def tick():
    try:
        return next(G)
    except StopIteration:
        pass
    except Exception:
        traceback.print_exc()
        BAD.append('error')
        R['error'] = traceback.format_exc()
    json.dump(R, open(os.path.join(OUT, 'result.json'), 'w'), indent=1)
    print('DONE', 'bad', BAD, flush=True)
    os._exit(1 if BAD else 0)


bpy.app.timers.register(tick, first_interval=2.0, persistent=True)
