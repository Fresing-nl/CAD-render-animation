"""1040c timings. Run a pair of processes, one per checkout on separate CPUs.

Run from the checkout being measured. Give PYTHONPATH=.:tests:<1040c-checkout>/tests
so the same fixtures are available on unmodified main. Use a fresh output folder.
python measure.py OUTPUT {main,new} [cable joints rain water ground final]
Both processes must use the same empty output directory and list of cases.
"""
import sys
from pathlib import Path
from statistics import median
from time import perf_counter, sleep

import bpy
import addon_utils
import bmesh
import fresing_render
from fresing_render.blender import animation, build, cameras, context_menu, ops_anim_bars, queue, render
from fresing_render.core import anim_bars
from test_build_many_parts import cable, model
from test_panel_cache import _model
from test_soil_app import load, ready
from test_underwater import _sea
from test_weather_fx import _fresh, _weather


def pad(sc, count):
    extra = count - len(list(build.iter_parts(sc)))
    root, groups, parts = _model(extra, 100, 'Fixed')
    mesh = bmesh.new()
    bmesh.ops.create_cube(mesh, size=.02)
    mesh.to_mesh(parts[0].data)
    mesh.free()
    for ob in [root, *groups, *parts]:
        ob[build.PROP_UID] = ob[build.PROP_NAME] = ob.name
    for i, ob in enumerate(parts):
        ob.location = (10 + i % 200 * .03, i // 200 * .03, 0)
    build.ensure_bases(sc)
    bpy.context.view_layer.update()
    assert len(list(build.iter_parts(sc))) == count
    return parts


def together(folder, label):
    (folder / label).touch()
    other = folder.parent / ('main' if folder.name == 'new' else 'new')
    start = perf_counter()
    while not (other / label).exists():
        if perf_counter() - start > 240:
            raise TimeoutError(label)
        sleep(.05)


def seconds(fn, *args, **kwargs):
    t = perf_counter()
    fn(*args, **kwargs)
    return perf_counter() - t


def builds(folder, kind, n):
    sc, a = cable(folder) if kind == 'cable' else model('rotate', 10)[:2]
    sc.fresing.animations_index = 0
    parts = pad(sc, n)
    times = []
    for i in range(4):
        together(folder, f'{kind}-{n}-build-{i}')
        times.append(seconds(animation.bake, sc, a))
    print('TIME', kind, n, 'first/repeat', times[0], median(times[1:]), times, flush=True)
    if n != 25000 or kind != 'joints':
        return

    def select(part):
        context_menu.select(bpy.context, part, part)
        bpy.context.view_layer.update()
        assert part.select_get()

    def drag():
        d = ops_anim_bars.Drag(sc, a, 0, anim_bars.BODY, 50.)
        d.to(4.)
        note, changed = d.finish()
        assert changed and 'Build & play to see it' in note, note

    def report(key, runs):
        print('TIME', kind, n, key, median(runs), runs, flush=True)

    together(folder, 'actions')
    report('select', [seconds(select, p) for p in parts[:5]])
    report('play', [seconds(sc.frame_set, f) for f in range(2, 7)])
    sc.frame_set(1)
    report('drag', [seconds(drag) for _ in range(3)])
    path = str(folder / (kind + '.blend'))
    bpy.context.preferences.filepaths.save_version = 0
    report('save', [seconds(bpy.ops.wm.save_as_mainfile, filepath=path, compress=False) for _ in range(3)])
    report('open', [seconds(bpy.ops.wm.open_mainfile, filepath=path) for _ in range(3)])


def pictures(folder, kind, n):
    if kind == 'ground':
        sc = load(folder)
        ready(sc)
        sc.camera = cameras.add_camera(sc, 'ISO', 50., 'Ground')
    else:
        sc = _fresh('SEA' if kind == 'water' else 'SKY')
        if kind == 'water':
            _sea(sc)
        else:
            _weather(sc, rain=1.)
    pad(sc, n)
    render.apply_quality(sc, 'final' if kind == 'final' else 'preview', False)
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = 96, 54, 100
    r.image_settings.file_format = 'PNG'
    r.use_persistent_data = True
    sc.cycles.samples, sc.cycles.use_denoising = 1, False
    times = []
    for f in range(14, 20):
        together(folder, f'{kind}-{n}-frame-{f}')
        path = folder / f'{kind}-{n}-{f}.png'
        times.append(seconds(queue._render_frame, sc, dict(composite=False), f, str(path)))
    print('TIME', kind, n, 'picture', median(times[1:]), times, flush=True)


if __name__ == '__main__':
    folder = Path(sys.argv[1]).resolve() / sys.argv[2]
    folder.mkdir(exist_ok=True, parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable('cycles', default_set=True)
    fresing_render.register()
    for kind in sys.argv[3:]:
        run = builds if kind in ('cable', 'joints') else pictures
        for count in ((2000,) if kind == 'final' else (2000, 10000, 25000)):
            run(folder, kind, count)
    fresing_render.unregister()
