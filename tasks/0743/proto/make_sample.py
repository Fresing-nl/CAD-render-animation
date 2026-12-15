"""Study 0743 – an invented three weeks of two invented projects, played through the prototype's own code.

    python3 make_sample.py <out folder>

Writes copy-for-ai.md, copy-for-ai-anonymous.md, wishes-for-the-app.md, hours.csv (Dutch Excel: ";" and ","),
sample.json (the pick page's mock-ups read these numbers) and prints the size of a played year.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import random
import sys
import tempfile

import projlog as L

FIRST, LAST = "2026-11-23", "2026-12-11"
APP = "0.2.531"


def days(first, last):
    d = dt.date.fromisoformat(first)
    while d <= dt.date.fromisoformat(last):
        if d.weekday() < 5:
            yield d.isoformat()
        d += dt.timedelta(days=1)


def session(rec, rnd, key, file, day, start_h, minutes, stages):
    """Marks every 20 s with short pauses (thinking) and now and then a break over 2 min."""
    t = L.at(day, start_h, rnd.choice((0, 10, 20, 30)))
    end = t + minutes * 60
    stage = stages[0]
    while t < end:
        if rnd.random() < 0.02:
            stage = rnd.choice(stages)
        rec.mark(t, key, stage, file)
        t += 20 if rnd.random() > 0.01 else rnd.choice((90, 400))   # a 6-min break now and then
    return t


def play(store, rnd, first=FIRST, last=LAST, notes=True):
    jobs = tempfile.mkdtemp(prefix="jobs0743-")
    fa, fb = os.path.join(jobs, "Pump skid video v3.blend"), os.path.join(jobs, "Test gantry.blend")
    ka, _h, _q = L.find_project(store, fa)
    kb, _h, _q = L.find_project(store, fb)
    L.name_project(store, ka, "Pump skid video")
    L.name_project(store, kb, "Test gantry")
    plan = {  # per week: (project, stages it is in)
        0: [(ka, fa, ["import", "looks"]), (kb, fb, ["import"])],
        1: [(ka, fa, ["rigging", "animation", "looks"]), (kb, fb, ["looks", "scene"])],
        2: [(ka, fa, ["animation", "render", "scene"]), (kb, fb, ["scene", "render"])],
    }
    rec = L.Recorder(store, "w1")
    for n, day in enumerate(days(first, last)):
        week = min(2, n // 5)
        t = L.at(day, 9)
        for i, (k, f, stages) in enumerate(plan[week]):
            if rnd.random() < 0.25:
                continue
            t = session(rec, rnd, k, f, day, 9 if i == 0 else 13, rnd.randint(60, 190), stages)
        rec.close(t + 60)
        if rnd.random() < 0.4:
            L.typed(store, L.at(day, 17), ka if rnd.random() < .6 else kb, day, "cad", rnd.choice((30, 45, 60, 90)),
                    "Simplified the model in CAD")
        if rnd.random() < 0.2:
            L.typed(store, L.at(day, 17), ka if rnd.random() < .5 else kb, day, "meeting", rnd.choice((20, 30, 45)),
                    "Call with the customer")
        if week == 2 and rnd.random() < 0.5:
            L.typed(store, L.at(day, 17), ka, day, "changes", rnd.choice((30, 60)), "Changes after the first cut")
    # the PC's work (the renderer writes these)
    L.machine(store, 0, ka, "test", L.at("2026-12-03", 12), L.at("2026-12-03", 12, 20), label="Time test")
    L.machine(store, 0, ka, "video", L.at("2026-12-07", 18), L.at("2026-12-08", 2, 30), busy=6.1 * 3600,
              final=False, video_s=45, label="Draft 720p")
    L.machine(store, 0, ka, "video", L.at("2026-12-10", 17, 30), L.at("2026-12-11", 5, 50), video_s=45,
              label="Final 1080p")
    for i, d in enumerate(("2026-12-02", "2026-12-04", "2026-12-09")):
        L.machine(store, 0, kb, "still", L.at(d, 16), L.at(d, 16, 9 + 3 * i), video_s=0, label="Still 4K")
    L.machine(store, 0, kb, "page", L.at("2026-12-10", 15), L.at("2026-12-10", 15, 22), label="3D page")
    L.machine(store, 0, kb, "bake", L.at("2026-12-09", 11), L.at("2026-12-09", 11, 40), final=False,
              label="Soft light bake")
    tab = L.table(store.rows(), first, last)                       # the biggest measured day of the gantry, cut back
    (_p, cday, ckind), csec = max(((k, v) for k, v in tab["own"].items() if k[0] == kb and k[2] in L.STAGES),
                                  key=lambda kv: kv[1])
    L.correct(store, 0, kb, cday, ckind, round(csec * 0.6 / 60), "left the app open during a long call")
    if notes:
        N = [("2026-11-24", 10, ka, "Customer wants the skid in their blue, RAL 5015.", False, "looks"),
             ("2026-11-26", 14, ka, "Sorting put the 214 bolts in 'Other' – the M12 hex bolts should be found.", True,
              "import"),
             ("2026-11-30", 11, kb, "Gantry beam is 6 m, not 5 – new STEP from CAD on Wednesday.", False, "import"),
             ("2026-12-02", 15, ka, "Joints: I want to copy a joint to the 3 other pump feet in one go.", True,
              "rigging"),
             ("2026-12-04", 16, kb, "Customer liked still 2; wants one from the operator's side.", False, "render"),
             ("2026-12-08", 9, ka, "The draft took 6 h – check the light bounces before the final.", False, "render"),
             ("2026-12-09", 10, ka, "Render queue: show the expected end time in the list itself.", True, "render"),
             ("2026-12-10", 14, kb, "3D page sent; customer asks whether the trolley can move on the page.", False,
              "render")]
        for day, hh, k, text, wish, stage in N:
            L.note(store, L.at(day, hh), k, text, wish=wish, app=APP if wish else "", stage=stage)
    return ka, kb


def main(out):
    os.makedirs(out, exist_ok=True)
    store = L.Store(os.path.join(tempfile.mkdtemp(prefix="log0743s-"), "log"))
    ka, kb = play(store, random.Random(743))
    rows, projects = store.rows(), store.projects()["projects"]
    files = {
        "copy-for-ai.md": L.copy_for_ai(rows, projects, FIRST, LAST),
        "copy-for-ai-anonymous.md": L.copy_for_ai(rows, projects, FIRST, LAST, hide_names=True),
        "wishes-for-the-app.md": L.copy_for_ai(rows, projects, FIRST, LAST, wishes_only=True),
        "hours.csv": L.csv_rows(rows, projects, FIRST, LAST, decimal=",", sep=";"),
    }
    for name, text in files.items():
        with open(os.path.join(out, name), "w", encoding="utf-8-sig" if name.endswith(".csv") else "utf-8",
                  newline="") as fh:
            fh.write(text)
        print(f"{name}: {len(text.encode())} bytes, ~{len(text) // 4} tokens")
    tab = L.table(rows, FIRST, LAST)
    data = {"projects": {k: projects[k]["name"] for k in (ka, kb)}, "kinds": L.KINDS, "pc_what": L.PC_WHAT,
            "own": [[p, d, k, round(s)] for (p, d, k), s in sorted(tab["own"].items())],
            "measured": [[p, d, k, round(s)] for (p, d, k), s in sorted(tab["measured"].items())
                         if abs(s - tab["own"].get((p, d, k), 0)) > 1],
            "pc": [[p, d, w, round(c["busy"]), c["video_s"], c["count"]] for (p, d, w), c in sorted(tab["pc"].items())],
            "notes": [[L.day_of(n["at"]), dt.datetime.fromtimestamp(n["at"], L.TZ).strftime("%H:%M"), n["p"],
                       n["text"], n["wish"], n["app"], n["stage"]] for n in tab["notes"]],
            "first": FIRST, "last": LAST, "app": APP}
    with open(os.path.join(out, "sample.json"), "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, separators=(",", ":"))
    print("three weeks of log:", store.size(), "bytes on disk")
    # a played year (48 weeks, the same habits, notes every few days)
    ys = L.Store(os.path.join(tempfile.mkdtemp(prefix="log0743y-"), "log"))
    rnd = random.Random(1)
    d0 = dt.date(2026, 1, 5)
    for w in range(0, 48, 3):
        a = (d0 + dt.timedelta(weeks=w)).isoformat()
        b = (d0 + dt.timedelta(weeks=w + 3) - dt.timedelta(days=3)).isoformat()
        play(ys, rnd, a, b)
    sizes = {n: os.path.getsize(os.path.join(ys.folder, n)) for n in sorted(os.listdir(ys.folder))}
    rows = ys.rows()
    import time as _t
    t0 = _t.perf_counter()
    L.table(ys.rows(), "2026-01-01", "2026-12-31")
    print(f"a played year: {sum(sizes.values()) / 1024:.0f} kB in {len(sizes)} files, {len(rows)} lines; "
          f"largest month {max(v for n, v in sizes.items() if n.endswith('.jsonl')) / 1024:.0f} kB; "
          f"reading + adding up the whole year {(_t.perf_counter() - t0) * 1000:.0f} ms")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "out")
