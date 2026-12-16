"""Task 0746: REAL undo in a real Blender 5.2.3 (background), started by ``tests/test_surroundings_first.py``: an empty
project, a terrain with a hill in the middle, the first import makes the level pad in the import's own undo step – one
Ctrl+Z takes the model and the pad away; redo brings both back. Blender as a Python module keeps no undo stack.

    blender -b --factory-startup --python tests/surroundings_first_undo_child.py -- <repo> <work folder>

Prints one "CHECK <name> ok|FAIL <why>" line per check and "DONE <n failed>" at the end.
"""

import os
import sys
import traceback

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
REPO, WORK = argv[0], argv[1]
sys.path.insert(0, REPO)

import bpy  # noqa: E402

import fresing_render  # noqa: E402

fresing_render.register()
from fresing_render.blender import build, maker_terrain as MT, panel_cache, workspaces  # noqa: E402

CRANE = os.path.join(REPO, "tests", "data", "test_crane_a.step")
FAILED = []


def check(name, ok, why=""):
    print(f"CHECK {name} {'ok' if ok else 'FAIL ' + str(why)}", flush=True)
    if not ok:
        FAILED.append(name)


def sc():
    return bpy.context.scene


def models():
    panel_cache.drop()
    return len(build.model_roots(sc()))


def main():
    workspaces.use_all(sc())
    sc().fresing.out_folder = WORK
    MT.make(sc(), 60.0, 60.0, 0.5)
    MT.current(sc()).dab("raise", 0.0, 0.0, 12.0, 3.0)
    MT.update(sc())
    bpy.ops.ed.undo_push(message="terrain")
    check("no_pad_before", MT.pad_settings(sc()) == {})
    res = bpy.ops.fresing.import_step("EXEC_DEFAULT", True, filepath=CRANE, quality="draft")
    check("imported", res == {"FINISHED"} and models() == 1, res)
    check("pad_made", bool(MT.pad_settings(sc())), sc().fresing.last_message)
    bpy.ops.ed.undo()
    MT.forget()
    check("undo_model_gone", models() == 0, models())
    check("undo_pad_gone", MT.current(sc()) is not None and MT.pad_settings(sc()) == {}, MT.pad_settings(sc()))
    check("undo_hill_kept", float(MT.current(sc()).h.max()) > 0.5)
    bpy.ops.ed.redo()
    MT.forget()
    check("redo_both_back", models() == 1 and bool(MT.pad_settings(sc())))


try:
    main()
except Exception:  # noqa: BLE001
    traceback.print_exc()
    FAILED.append("crash")
print(f"DONE {len(FAILED)} {' '.join(FAILED)}", flush=True)
sys.stdout.flush()
os._exit(0)
