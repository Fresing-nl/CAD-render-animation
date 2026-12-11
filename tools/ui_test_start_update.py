"""Real-app test, task 0583d: the second half of ui_test_start.py – the first start closed, then an existing user after
an update: What's new once with the right functions and test models, Make the tour makes only the new and changed sets
(mod("blender.welcome"), mod("blender.tour"), mod("blender.ops_tour")). The long part of the old "start" test; the rest
stays in "start".

    FRESING_WELCOME_TEST=1 xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_start_update.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "startupdate",
    "checks": 13,
    "run": "app",
    "about": ("Real app: Start here after an update – What's new once with the right functions and test models, Make "
              'the tour makes only the new and changed sets, then nothing more shows (task 0583d: the second half of '
              'the start test; ui_test_start_update.py)'),
}

import os
import runpy

os.environ["UITEST_START_PART"] = "update"
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ui_test_start.py"), run_name="__main__")
