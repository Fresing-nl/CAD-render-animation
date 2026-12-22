"""Real-app test, task 0821: ``ui_test_window_areas.py`` without its round of openings, in a small main window (1000 x 700).
There nearly every app window is bigger than half of the main view, so nearly every one goes the long way (the user's own
view is the piece); with this size a region switched from a timer without a window in the context stopped Blender every time.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/wa xvfb-run -a -s "-screen 0 1800x1200x24" blender \\
        -p 0 0 1000 700 --app-template fresing_render --enable-event-simulate --python tools/ui_test_window_areas_small.py
"""

META = {
    "key": "windowareas_small",
    "checks": 28,
    "run": "app",
    "about": "Real app: the app windows in a small main window, resized and interrupted (ui_test_window_areas_small.py)",
}

import os
import runpy

os.environ["UITEST_SKIP_OPEN"] = "1"
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ui_test_window_areas.py"), run_name="__main__")
