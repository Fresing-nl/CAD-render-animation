"""Run from either checkout with Python 3.13 + bpy, one *disposable copy* per process.

    ~/venv/bin/python tasks/1054/e/bench.py /.../farm.blend

With --pieces, force the window path in bpy and drive the timer to completion.
Open ends at return. Click follows at once. Finish measures remaining work.
"""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from time import perf_counter as clock


def check():
    import bpy
    import numpy as np
    sig = hashlib.sha256()
    points = faces = 0
    for m in sorted(bpy.data.meshes, key=lambda a: a.name):
        points += len(m.vertices)
        faces += len(m.polygons)
        sig.update(str((m.name, len(m.vertices), len(m.polygons))).encode())
        for seq, field, dtype, n in [(m.vertices, 'co', 'f', 3), (m.loops, 'vertex_index', 'i', 1),
                                     (m.polygons, 'material_index', 'i', 1)]:
            data = np.empty(n * len(seq), dtype)
            seq.foreach_get(field, data)
            sig.update(data)
    return len(bpy.context.scene.objects), points, faces, sig.hexdigest()


def bench(src, out):
    row = {'file': src.stem}
    def timed(key, fn, *args, **kw):
        t = clock()
        result = fn(*args, **kw)
        row[key] = round(clock() - t, 4)
        print(key, row[key], flush=True)
        return result

    t = clock()
    import bpy
    import fresing_render as app
    bpy.ops.wm.read_factory_settings(use_empty=True)
    app.register()
    row['start'] = round(clock() - t, 4)
    row['modules'] = sum(k.startswith("fresing_render.") for k in sys.modules)
    from fresing_render.blender import backups, build, pick
    import pickrow
    if '--pieces' in sys.argv:
        from fresing_render.blender import place_open
        place_open.interactive = lambda: True
    ctx = bpy.context
    assert timed('open', bpy.ops.wm.open_mainfile, filepath=str(src)) == {'FINISHED'}
    part = next(iter(build.iter_parts(ctx.scene)), None)
    if part is not None:
        pickrow.set_level('PART')

    def click():
        if part is None:
            assert bpy.ops.fresing.panel_tab(tab="2") == {'FINISHED'}
        else:
            assert pick.click(ctx, part, 1, 1) == part
            assert part.select_get()
        ctx.view_layer.update()

    timed('click', click)
    if '--pieces' in sys.argv:
        row['waiting'] = place_open.pending()
        def finish():
            while place_open.pending():
                place_open.step()
            ctx.view_layer.update()
        timed('finish', finish)
    row['shape'] = check()
    ctx.preferences.filepaths.save_version = 0
    ctx.preferences.filepaths.file_preview_type = 'NONE'
    saved = out / 'saved.blend'
    assert timed('save', bpy.ops.wm.save_as_mainfile, filepath=str(saved), compress=False) == {'FINISHED'}
    row['bytes'] = saved.stat().st_size
    row['restored'] = check()
    ctx.scene['bench_edit'] = 1
    timed('backup', backups.write_copy, str(out / 'backup.blend'))
    assert check() == row['restored']
    timed('close', bpy.ops.wm.open_mainfile, filepath=str(src.parent / 'empty.blend'))
    timed('unregister', app.unregister)
    print(json.dumps(row), flush=True)


if __name__ == '__main__':
    sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / 'tests')]
    with tempfile.TemporaryDirectory() as folder:
        bench(Path(sys.argv[1]).resolve(), Path(folder))
