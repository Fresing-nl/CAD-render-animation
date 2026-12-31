"""Write the app's test cranes of a ship's deck into ``fresing_render/data/deck_cranes/`` (task 0858b): the STEP files of
``make_test_deck_cranes.py``, packed, and the two cranes' equipment files – set up through Set up a crane's own buttons
(``blender/deck_example.py``). Needs ``bpy``:

    ~/venv/bin/python tools/make_deck_crane_files.py [folder]
"""

from __future__ import annotations

import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE]
os.environ.setdefault("FRESING_LIFTING_UNDERSTOOD", "1")

import make_test_deck_cranes as M  # noqa: E402


def main(out: str) -> None:
    import bpy

    import fresing_render
    fresing_render.register()
    from fresing_render.blender import deck_example as DE, lifting, lifting_rig_out, setup_crane as SC, workspaces
    from fresing_render.importer import packed
    os.makedirs(out, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for kind, name, fn in (("aframe", "TEST A-FRAME", DE.set_up_aframe),
                               ("pedestal", "TEST PEDESTAL CRANE", DE.set_up_pedestal)):
            step = os.path.join(tmp, kind + ".step")
            M.write(kind, step)
            bpy.ops.wm.read_homefile(use_empty=True)
            sc = bpy.context.scene
            workspaces.use_all(sc)
            lifting.forget()
            SC.forget()
            assert bpy.ops.fresing.import_step(filepath=step, quality="normal") == {"FINISHED"}
            fn(sc, name=name)
            path = lifting_rig_out.save(sc, out)
            packed.pack(os.path.splitext(path)[0] + ".step")
            print(path)
    ship = os.path.join(out, "test_workboat.step")
    M.write("ship", ship)
    packed.pack(ship)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "fresing_render", "data", "deck_cranes"))
