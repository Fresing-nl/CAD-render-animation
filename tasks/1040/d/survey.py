"""Measure built films without creating review files. Run with PYTHONPATH=.:tests in the bpy test environment.
With no arguments use all tour sets. To repeat a subset, pass its set names, e.g. vehicle_ride vehicle_road.
"""
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile

import bpy
import addon_utils

import fresing_render
from fresing_render.blender import animation, review_remarks, tour
from fresing_render.core import practice, review_remarks as rules
from test_review_things import _make


def films(key, folder):
    scene = _make(key, folder)
    print("SET", key, len(scene.fresing.animations), flush=True)
    for index, film in enumerate(scene.fresing.animations):
        animation.clear_keys(scene)
        scene.fresing.animations_index = index
        animation.bake(scene, film)
        length = animation.length_seconds(film)
        report = rules.Report()
        cuts = review_remarks._steps(scene, film, report, length, "")
        checked = review_remarks._clashes(scene, film, report)
        skipped = []
        list(review_remarks._pictures(scene, film, report, length, cuts, "", skipped))
        alarms = [(r.rule, r.start, r.end, r.text) for r in report.top([])]
        yield dict(project=key, name=film.name, length=length, alarms=alarms, clash=checked, skipped=skipped)


def main(keys):
    rows = []
    with tempfile.TemporaryDirectory() as folder:
        for key in keys:
            dest = Path(folder) / key
            dest.mkdir()
            for row in films(key, dest):
                print("FILM", json.dumps(row), flush=True)
                rows.append(row)
    samples = dict(practice.LOOK)
    for name, group in [("View", [r for r in rows if r["project"] in samples]), ("All", rows)]:
        print(name, len(group), sum(r["length"] for r in group),
              Counter(a[0] for r in group for a in r["alarms"]))


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    try:
        main(sys.argv[1:] or tour.SETS)
    finally:
        fresing_render.unregister()
