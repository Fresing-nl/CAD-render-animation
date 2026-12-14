"""Real-app test, task 0681: Ctrl+Z while a CNC pick runs (0670's crash C1) and after Check rotary axes (C5).

0670 found (real app, Linux): Set work zero, Coolant nozzle and Air nozzle (4 Motion > CNC machine) kept the CNC set-up
from their ``invoke``; Ctrl+Z during the pick freed it and the next mouse move over the model stopped Blender – 3 times
out of 3. Check rotary axes had no undo step of its own (C5). Since 0681 a pick ends itself at Ctrl+Z / Ctrl+Shift+Z
(``hover.undo_asked``): end the pick, then undo.

The test builds the test tour's "Milling a slot", "4th axis" and "Double-arm" projects in the app (only those), then
runs each case of ``ui_undo_cases.py`` (its text says what a case does): Set work zero, Coolant and Air nozzle 3 times
each, a pocket and the arm's hub once; Check rotary axes and the double arm's Check (Ctrl+Z while they play, and after
the whole check). ``PICKUNDO_ONLY=zero`` (keys: zero coolant air pocket rotary hub armcheck) runs only some.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1200x24" blender --app-template fresing_render --enable-event-simulate \\
        --python tools/ui_test_pick_undo.py
ui_test_pick_undo.log goes to $UITEST_OUT (default ~/fresing_ui_test_pick_undo).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "pickundo",
    "checks": 64,
    "run": "app",
    "about": ("Real app: Ctrl+Z / Ctrl+Shift+Z while a CNC pick runs (Set work zero, Coolant / Air nozzle, a pocket, the "
              "double arm's hub) and while Check rotary axes / the double arm's Check plays, mouse moves and clicks over "
              "the model after it: no crash, the pick ends, undo and redo right (0670's C1, C5; ui_test_pick_undo.py)"),
}

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_undo_cases as U  # noqa: E402

OUT = U.setup("pick_undo")

CASES = (   # (key, project, steps, how the project is opened)
    # "Milling a slot": the CNC machine is set up (tool, workpiece, zero) – 0670's C1 picks
    ("zero", "mill", lambda: U.pick_case("Set work zero", "fresing.cnc_zero_click"), {}),
    ("coolant", "mill", lambda: U.pick_case("Coolant nozzle", "fresing.cnc_coolant_click"), {}),
    ("air", "mill", lambda: U.pick_case("Air nozzle", "fresing.cnc_air_click"), {}),
    ("pocket", "mill", lambda: U.pick_case("Click a pocket", "fresing.cnc_pocket_click", times=1), {}),
    # "4th axis": Check rotary axes on a built animation (0670's C5)
    ("rotary", "rotary4", lambda: U.timer_case("Check rotary axes", "fresing.cnc_rotary_check"), {"build": True}),
    # "Double-arm": its hub pick and its Check
    ("hub", "doublearm", lambda: U.pick_case("The arm's hub", "fresing.cnc_arm_hub", times=1), {"build": True}),
    ("armcheck", "doublearm", lambda: U.timer_case("Double arm Check", "fresing.cnc_arm_check", times=1),
     {"build": True}),
)

U.run(("mill", "rotary4", "doublearm"), CASES, OUT)
