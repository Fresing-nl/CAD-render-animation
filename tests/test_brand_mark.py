"""Task 0919: the owner's mark on the vehicles and on the update's window comes from ``brand/fr-mark.json``; the code holds no part of it."""
import json
import pathlib
import re
import shutil
import subprocess
import sys

import bpy  # noqa: F401 – brings mathutils
import numpy as np

from fresing_render import update_window as W
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import bake, parts
from fresing_render.core.vehicles.cranes._shape import badge

ROOT = pathlib.Path(__file__).resolve().parent.parent
MARK = ROOT / "fresing_render" / "brand" / "fr-mark.json"


def test_no_py_file_holds_the_marks_numbers():
    d = json.loads(MARK.read_text(encoding="utf-8"))
    nums = re.findall(r"-?\d+(?:\.\d+)?", d["swoosh"] + " " + d["letters"])
    pairs = {(a, b) for a, b in zip(nums, nums[1:]) if "." in a + b}                       # two numbers in a row, one with a fraction
    pairs |= {(f"{d['size'][0]}", f"{d['size'][1]}"), (f"-{d['size'][0] / 2}", f"{d['size'][1] // 2}")}
    pattern = re.compile("|".join(rf"(?<![\d.]){re.escape(a)}(?:\s*,\s*|\s+){re.escape(b)}(?![\d])" for a, b in sorted(pairs)))
    files = subprocess.run(["git", "ls-files", "*.py"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
    found = [f"{f}: {m.group(0)}" for f in files if f and (ROOT / f).is_file()
             for m in pattern.finditer((ROOT / f).read_text(encoding="utf-8"))]
    assert not found, found
    w, h = d["size"]
    assert pattern.search(d["swoosh"]) and pattern.search(f"({w}, {h}.0)")              # the search does find them


def test_without_the_file_the_badge_is_a_plain_plate_and_nothing_fails(tmp_path, monkeypatch):
    with_mark = parts.fr_badge(np.zeros(3), (1, 0, 0), .2)
    boom = badge(1, .3, False)
    monkeypatch.setattr(parts, "MARK_FILE", str(tmp_path / "gone.json"))
    plain = parts.fr_badge(np.zeros(3), (1, 0, 0), .2)
    assert [p.name for p in plain] == ["BADGE", "BADGE"] and len(with_mark) == 5         # tile and rim stay; the swoosh and two letters go
    assert len(badge(1, .3, False)) == 1 and len(boom) == 4
    assert len(badge(-1, .3, True)) == 2
    for kind in ("truck", "van"):
        assert bake.bake(V.new(kind, dirt=0.0))["near"]
    assert W.read_mark(str(tmp_path / "gone.json")) == ((0.0, 1.0), ())


def test_the_update_window_without_the_file_draws_no_mark(monkeypatch):
    monkeypatch.setattr(W, "MARK_SIZE", (0.0, 1.0))
    monkeypatch.setattr(W, "MARK_PATHS", ())
    assert W.mark_shapes(20, 15, 28) == [] and W.layout(1.0)["mark"] == (20, 15, 20, 43)


def test_the_update_windows_copy_reads_the_mark_beside_it(tmp_path):
    """As ``updates.launch_window`` lays it out: the program and the mark's file beside it, the package gone."""
    shutil.copy2(W.__file__, tmp_path / "update_window.py")
    code = "import sys; sys.path.insert(0, sys.argv[1]); import update_window as W; print(len(W.MARK_PATHS))"
    run = lambda: subprocess.run([sys.executable, "-I", "-c", code, str(tmp_path)], capture_output=True, text=True, check=True).stdout.strip()      # noqa: E731
    assert run() == "0"
    shutil.copy2(MARK, tmp_path / W.MARK_NAME)
    assert run() == "3"
