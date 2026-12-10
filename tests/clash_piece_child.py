"""Task 0583c: one piece of a project's clash check, in its own process – for tests that split a long check over several
pytest tests (so they can run in different jobs).

    python clash_piece_child.py <project.blend> <pieces> <piece>

Opens the saved, built project, reads its whole animation once (``clash_windows_child.hold_whole``: which parts are
held still and which pairs are checked once per stretch of a turn, decided over the whole animation as the whole check
decides it) and runs the app's clash check on window ``piece`` of ``clash_windows_child.windows(first, last, pieces)``
– the same window check as task 0108's workers (``GlobalStart``: start overlaps measured at the animation's first
frame; proved equal to the whole check in ``tests/test_clash_windows.py``). The windows overlap by one frame, so
together they hold every moment and every step between two moments. Prints ``RESULT {json}``: the window, the
moments checked, the rows, the seconds.
"""

from __future__ import annotations

import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)


def main(argv: list[str]) -> int:
    blend, pieces, piece = argv[0], int(argv[1]), int(argv[2])
    import bpy  # noqa: I001 - bpy first: it makes addon_utils importable
    import addon_utils

    import fresing_render
    import clash_windows_child as cw
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    from fresing_render.blender import clash, vessel_motion
    from fresing_render.core import clash as core
    bpy.ops.wm.open_mainfile(filepath=blend)
    sc = bpy.context.scene
    assert clash.is_built(sc), "the saved project is not built"
    t0 = time.perf_counter()
    whole = clash.sample_times(sc)
    f0, f1 = int(sc.frame_start), int(sc.frame_end)
    wins = cw.windows(f0, f1, pieces)
    assert len(wins) == pieces and wins[0][0] == f0 and wins[-1][1] == f1
    assert all(a[1] == b[0] for a, b in zip(wins, wins[1:])), wins          # one frame shared: every step in one
    a, b = wins[piece]
    GlobalStart = cw.make_class(clash)
    with vessel_motion.at_rest(sc):
        GlobalStart.whole = cw.hold_whole(clash, GlobalStart, sc)
        assert GlobalStart.whole["times"] == whole
        GlobalStart.start = (GlobalStart.whole["mats"][0].copy(), GlobalStart.whole["times"][0])
        read_s = time.perf_counter() - t0
        mine = [t for t in whole if a <= t <= b]
        real = clash.sample_times
        clash.sample_times = lambda _scene: list(mine)
        try:
            t1 = time.perf_counter()
            run = GlobalStart(sc)
            for _p in run.steps():
                pass
        finally:
            clash.sample_times = real
    assert list(run.times) == mine
    assert run.names == GlobalStart.whole["names"], "the parts checked differ from the whole animation's"
    out = {"window": [a, b], "times": list(run.times), "read_s": round(read_s, 1),
           "check_s": round(time.perf_counter() - t1, 1), "rows": [core.row_text(r) for r in run.rows],
           "kinds": [r.kind for r in run.rows]}
    print("RESULT " + json.dumps(out), flush=True)
    fresing_render.unregister()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
