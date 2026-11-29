"""Shared bits of the 0396 prototype scripts (throw-away, not part of the app). Run from the repository root with
~/venv/bin/python (Blender 5.2.3 as a Python module where a script needs bpy)."""
from __future__ import annotations

import json
import os
import platform
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
RESULTS = os.path.join(HERE, "results")
IMG = os.path.join(ROOT, "tasks", "0396_page", "img")
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
os.environ.setdefault("FRESING_WORKSPACE_START", "All functions")


def machine() -> str:
    try:
        with open("/proc/cpuinfo") as fh:
            model = next((l.split(":", 1)[1].strip() for l in fh if l.startswith("model name")), "?")
    except OSError:
        model = platform.processor()
    return f"web machine, {os.cpu_count()} cores ({model}), no graphics card, {platform.system()}"


def save(name: str, data: dict) -> str:
    os.makedirs(RESULTS, exist_ok=True)
    data = dict(data)
    data.setdefault("machine", machine())
    data.setdefault("when", time.strftime("%Y-%m-%d %H:%M"))
    path = os.path.join(RESULTS, name + ".json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1)
    print("wrote", path)
    return path


class Clock:
    def __init__(self):
        self.t = time.perf_counter()

    def lap(self) -> float:
        t = time.perf_counter()
        d, self.t = t - self.t, t
        return d
