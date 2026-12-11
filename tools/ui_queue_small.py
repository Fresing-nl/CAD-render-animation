"""Task 0583d: a real-app test's queued animations render small frames.

The real-app tests ui1, callouts, surroundings and video spent 80–95 % of their time (4–12 minutes on GitHub's
runners) in the background queue rendering a short animation at 960 x 540 or 540 x 540 – Cycles Draft, or EEVEE on
the runner's software graphics. None of their checks reads a picture's size beyond "the video has the job's size", so
their queued animations now render at a quarter of the size: the queue's own job key ``scale`` (the one the automatic
test tour uses for its small frames, ``queue._setup_animation``) is written into the queue's ``queue.json`` just
before the background runner starts – the same as ``tests/queue_small.py`` does for the pytest tests (task 0583c).
Everything else runs as before: the project copy, the background Blender, its frame handlers, every frame saved and
the video made with its title card, labels, captions and sound. Stills are not touched (the key applies to animation
jobs only), so the checks that read a still's pixels read the same picture.

    import ui_queue_small
    ui_queue_small.small_frames(mod("blender.queue"))       # before the queue starts
    want = ui_queue_small.size(960, 540)                     # the size the video must have now

The scripts run inside the real Blender: ``tools/`` is on ``sys.path`` (``sys.path.insert`` at their top).
"""

import json
import os

SCALE = 0.25                     # the frames' share of the job's width and height (the tour's small frames are 0.25)


def size(width: int, height: int, scale: float = SCALE) -> tuple[int, int]:
    """The frame size the queue renders for a job of ``width`` x ``height`` with ``scale`` – the queue's own rounding
    (``queue._setup_animation``: even numbers, at least 16)."""
    return (max(16, round(width * scale / 2) * 2), max(16, round(height * scale / 2) * 2))


def small_frames(queue, scale: float = SCALE) -> None:
    """Every job of every queue started after this gets the job key ``scale`` (once per module: a second call keeps
    the first wrapper)."""
    plain = queue._spawn
    if getattr(plain, "fr_small_frames", None) is not None:
        return

    def spawn(qdir, exe=None):
        path = os.path.join(qdir, "queue.json")
        with open(path, encoding="utf-8") as fh:
            q = json.load(fh)
        for job in q.get("jobs", []):
            job["scale"] = scale
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(q, fh, indent=1)
        return plain(qdir, exe)

    spawn.fr_small_frames = scale
    queue._spawn = spawn
