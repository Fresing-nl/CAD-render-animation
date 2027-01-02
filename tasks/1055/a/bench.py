"""Reproduce the 1055a measurements. Run in the bpy test environment with PYTHONPATH set to the checkout.

    python tasks/1055/a/bench.py /tmp/models make
    python tasks/1055/a/bench.py /tmp/models run before    # with PYTHONPATH pointing at the base version
    python tasks/1055/a/bench.py /tmp/models run after     # with PYTHONPATH pointing at this branch
    python tasks/1055/a/bench.py /tmp/models compare before after

Use a new folder for each pair of runs. No project or machine data is needed.
"""
import json
from pathlib import Path
import subprocess
import sys
import time

STRESS, SWEEPS, SMALL = MODELS = ("Fresing stress topside", "Sweeps", "Small")


def model(folder, name, revision):
    return folder / (name + (" rev B" if revision else "") + ".step")


def make(folder):
    from fresing_render.pccheck import stress_scene
    folder.mkdir(parents=True, exist_ok=True)
    for name in MODELS:
        for revision in (0, 1):
            path = model(folder, name, revision)
            if path.exists():
                raise FileExistsError(path)
            if name == STRESS:
                stress_scene.build(str(path), revision="AB"[revision], info_path=str(path.with_suffix(".info.json")))
                continue
            maker = stress_scene.Maker(stress_scene.FULL)
            g = maker.g
            root = maker.asm(name)
            if name == SWEEPS:
                for i in range(12):
                    shape = maker.cable(30000, 800, i, 22, revision and i == 1)
                    root.add(g.Part(f"Cable {i}", shape, None), g.T(0, 0, i * 200))
            else:
                pin = g.Part("Pin", g.box(0, 0, 0, 10, 10, 10), None)
                for i in range(100):
                    row = maker.asm(f"Row {i}")
                    for j in range(5):
                        row.add(pin, g.T(j * 15, 0, 0))
                    for k in range(100):
                        root.add(row, g.T(k * 90, i * 15, revision * 10 if i == 0 else 0))
            g.write_step(root, str(path))


def measure(folder, run, name, mode):
    import bpy
    import addon_utils
    import fresing_render
    from fresing_render.blender import build, logic, ops_import
    from fresing_render.pccheck.stress import MemoryWatch

    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    ops_import.use_cache_root(str(folder / run / name))
    original = logic.apply_rules

    def timed(*args, **kw):
        nonlocal sort
        start = time.monotonic()
        try:
            return original(*args, **kw)
        finally:
            sort += time.monotonic() - start

    logic.apply_rules = timed
    try:
        for action in (("fresh", "update") if mode == "fresh" else ("cached",)):
            path = model(folder, name, action == "update")
            parent = build.model_roots(bpy.context.scene)[0].name if action == "update" else ""
            sort = 0
            with MemoryWatch() as watch:
                start = time.monotonic()
                result = bpy.ops.fresing.import_step(filepath=str(path), quality="normal", update_root=parent)
                seconds = time.monotonic() - start
            assert result == {"FINISHED"}, result
            root = build.model_roots(bpy.context.scene)[0]
            info = json.loads((Path(root["fr_cache"]) / "tree.json").read_bytes())
            print("RESULT", name, action, round(seconds, 3), round(sort, 3), watch.metrics(), build.LAST_TIMES,
                  root.get("fr_update_stats"), info["stats"], flush=True)
    finally:
        logic.apply_rules = original
        fresing_render.unregister()


def caches(folder):
    result = {}
    for path in folder.glob("*/*/tree.json"):
        tree = json.loads(path.read_bytes())
        result[Path(tree["source"]).name] = (path.parent / "meshes.npz", tree)
    assert len(result) == 6, result.keys()
    return result


def compare(folder, before, after):
    import numpy as np
    a, b = caches(folder / before), caches(folder / after)
    assert a.keys() == b.keys()
    for name in sorted(a):
        left, right = a[name], b[name]
        for field in ("nodes", "meshes"):
            assert left[1][field] == right[1][field], (name, field)
        with np.load(left[0]) as x, np.load(right[0]) as y:
            assert set(x.files) == set(y.files)
            for key in x.files:
                np.testing.assert_array_equal(x[key], y[key], err_msg=f"{name} {key}", strict=True)
            print(name, len(left[1]["nodes"]), "nodes,", len(left[1]["meshes"]), "meshes,", len(x.files), "arrays")


if __name__ == "__main__":
    folder = Path(sys.argv[1]).resolve()
    command, *args = sys.argv[2:]
    if command == "make":
        make(folder)
    elif command == "run":
        (folder / args[0]).mkdir()
        for name in MODELS:
            for mode in ("fresh", "cached"):
                subprocess.run([sys.executable, __file__, str(folder), "measure", args[0], name, mode], check=True)
    elif command == "measure":
        measure(folder, *args)
    elif command == "compare":
        compare(folder, *args)
    else:
        raise ValueError(command)
