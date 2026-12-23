"""Task 0846a: the table of DRIVE-API 11 made again with the app's own core. No Blender, about 20 s.

    ~/venv/bin/python tasks/0846/measure.py [land]

Every number is this script's own: the raw rows against the curve as a fine polyline (brute force), the replay of the EDITED
form (recording left out) against the recording at the same moment, the unedited take against the recording."""

from __future__ import annotations

import json
import math
import os
import sys
import time
from dataclasses import replace

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]

from fresing_render.core import drive as D, drive_fit as F, drive_plan as P   # noqa: E402
import drive_test_models as M                                                  # noqa: E402


def off_line(pts, line):
    """Every point against every segment."""
    a, ab = line[:-1], np.diff(line, axis=0)
    n2 = np.maximum((ab ** 2).sum(1), 1e-18)
    out = np.empty(len(pts))
    for i, p in enumerate(pts):
        ap = p - a
        f = np.clip((ap * ab).sum(1) / n2, 0, 1)[:, None]
        out[i] = np.sqrt(((ap - f * ab) ** 2).sum(1).min())
    return out


def same_moment(trk, smp):
    t = smp[:, 0] - smp[0, 0]
    d = np.hypot(np.interp(t, trk.t, trk.x) - smp[:, 1], np.interp(t, trk.t, trk.y) - smp[:, 2])
    h = np.degrees(np.abs(D.wrap(np.interp(t, trk.t, trk.heading) - smp[:, 3])))
    return d, h


def as_form(drive):
    return replace(drive, pieces=[replace(p, samples=None) for p in drive.pieces])


def row(name, model, smp):
    t0 = time.perf_counter()
    drive, rep = F.fit(smp, model)
    ms = (time.perf_counter() - t0) * 1000
    dev = []
    for p in drive.pieces:
        if p.kind == "drive":
            line = D.Curve(p.points, p.start_dir, p.end_dir, step=0.02 if model.follows == "exact" else 0.25).xy
            dev.append(off_line(p.samples[p.samples[:, 0] >= p.wait, 1:3], line) * 1000)
    t0 = time.perf_counter()
    form = P.plan(as_form(drive), model, 25.0)
    plan_ms = (time.perf_counter() - t0) * 1000
    fd, fh = same_moment(form, smp)
    td, th = same_moment(P.plan(drive, model, 30.0), smp)
    q = [r for r in rep if r["kind"] == "drive"]
    return dict(kind=name, driven_m=round(sum(r["driven_m"] for r in q), 1), pieces=len(q),
                other=",".join(p.kind for p in drive.pieces if p.kind != "drive"),
                points=sum(r["points"] for r in q), speed=sum(r["speed_keys"] for r in q), heading=sum(r["heading_keys"] for r in q),
                worst_mm=[round(float(d.max()), 1) for d in dev], mean_mm=round(float(np.concatenate(dev).mean()), 1),
                report_mm=max(r["max_dev_mm"] for r in q), fit_ms=round(ms), plan_ms=round(plan_ms),
                form_m=(round(float(fd.mean()), 3), round(float(fd.max()), 3)), form_deg=round(float(fh.max()), 1),
                form_s=(round(form.seconds, 2), round(float(smp[-1, 0]), 2)),
                take_mm=round(float(td.max()) * 1000, 3), take_deg=round(float(th.max()), 3), notes=form.notes)


def ships():
    import drive_vessel_0597 as V
    n = [e for k in range(8) for e in M.tap("UP", 1.0 + 0.4 * k)]
    yield ("harbour tug", V.ship("TUG"), 240.0, n + M.hold("LEFT", 40.0, 70.0) + M.hold("RIGHT", 95.0, 120.0)
           + M.hold("SPACE", 150.0, 152.0) + M.hold("Q", 175.0, 195.0) + M.hold("A", 200.0, 215.0))
    yield ("supply vessel", V.ship("PSV"), 420.0, n[:14] + M.hold("LEFT", 90.0, 150.0) + M.hold("RIGHT", 200.0, 250.0)
           + M.hold("SPACE", 300.0, 302.0) + M.hold("E", 350.0, 390.0))


if __name__ == "__main__":
    for name, model, secs, ev in M.study_drives() + ([] if "land" in sys.argv else list(ships())):
        print(json.dumps(row(name, model, D.play(model, ev, secs, ticks=M.ticks(secs))), ensure_ascii=False))
