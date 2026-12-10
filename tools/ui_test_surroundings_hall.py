"""Real-app test, the second half of ``ui_test_surroundings.py`` (task 0583d): import the crane, save a scene on a
vessel deck and one in a detailed factory hall, and let the background queue render the deck still (Cycles) and a
short video of the hall (EEVEE); the still must show the deck, the video's frame the hall. The first half renders the
deck video and does everything else – the queue's EEVEE frames take ~40 s each on a runner, so they are shared out.

What it drives (so a lane run that changes them picks it): the app's surroundings, queue, render and world code
(``mod("blender.surroundings")``, ``mod("blender.queue")`` in the main script).

Run as ``ui_test_surroundings.py`` (the same install, screen and folds); log and pictures go to $UITEST_OUT.
"""

import os
import runpy

os.environ["UITEST_SURROUNDINGS_PART"] = "hall"
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ui_test_surroundings.py"), run_name="__main__")
