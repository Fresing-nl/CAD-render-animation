"""Shared set-up for the area-A proofs (task 0666): Blender as a Python module, the add-on registered, an empty
scene with the app's workspace 'All functions'. Run each proof as ~/venv/bin/python <proof>.py from the repo root."""
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("FRESING_NO_WELCOME", "1")
os.environ.setdefault("FRESING_NO_USAGE", "1")

import bpy  # noqa: E402
import fresing_render  # noqa: E402

if not hasattr(bpy.types.Scene, "fresing"):
    fresing_render.register()

from fresing_render.core import workshop as W  # noqa: E402,F401
from fresing_render.blender import maker_workshop as MW  # noqa: E402,F401


def scene():
    from fresing_render.blender import workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    MW.forget()
    return bpy.context.scene


def example(sc=None):
    sc = sc or scene()
    MW.new_from(sc, W.example())
    return sc


RESULTS = []


def say(ok_bad: str, text: str):
    line = f"{ok_bad}: {text}"
    RESULTS.append(line)
    print(line, flush=True)
