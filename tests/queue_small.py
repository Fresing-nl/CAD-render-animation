"""Task 0583c: a queued animation in a test renders small frames.

The real queue (a background Blender started by ``queue.start``) spends nearly all of a test's time in Cycles: a
960 x 540 Draft frame took 29 s on the 4-core web machine, the app's own work per frame (milling, chips, air) under
0.1 s of it. ``small_frames`` gives every job of the next started queue the job key ``scale`` – the one the automatic
test tour uses for its small frames (``queue._setup_animation``) – by writing it into the queue's ``queue.json`` just
before the runner starts. Everything else runs as before: the project copy, the background runner, its frame
handlers, the saving of every frame and the video. Use it only where the test does not check the picture's size.
"""

import json
import os


def small_frames(monkeypatch, scale: float) -> None:
    from fresing_render.blender import queue
    plain = queue._spawn

    def spawn(qdir, exe=None):
        path = os.path.join(qdir, "queue.json")
        with open(path, encoding="utf-8") as fh:
            q = json.load(fh)
        for job in q["jobs"]:
            job["scale"] = scale
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(q, fh, indent=1)
        return plain(qdir, exe)
    monkeypatch.setattr(queue, "_spawn", spawn)
