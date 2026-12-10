"""Task 0584: what each merge route would have done with the green tasks of 5-9 Dec (data/green_times.json).

Plain Python, no dependencies. Each route is a queue in front of one door (one merge run at a time):

  today       - measured (claim time - green time), from the claim log
  single      - one task per merge run, claimed the moment the door is free (no idle hours)
  train K     - up to K green tasks per merge run (our own train / GitHub's merge queue: same arithmetic)

A merge run lasts L minutes (+ O minutes to merge, push, precheck and fast-forward). Each task is red in its merge run
with probability P_REAL (a real meeting with main, measured 5 of 70) and a run fails on a runner fault with probability
P_FLAKE (3 of 70 - a re-run of the failed job, about L more minutes). A red task goes back to its session and comes back
RETURN minutes later. A red batch: the failing test's files name the culprit with probability FIND (then: drop it, run
the rest again); otherwise the batch is split in halves.

python3 tasks/0584/simulate.py            -> the table of the report
"""
from __future__ import annotations

import datetime as dt
import json
import os
import random
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
O = 4.0                 # merge main + version + push + precheck + fast-forward (measured: 1.6 + 0.6 + 0.8, rounded up)
P_REAL = 5 / 70         # measured: 0481a, 0563, 0523, 0480d, 0506 (5 of 70 merges)
P_FLAKE = 3 / 70        # measured: 0513, 0480e, 0520
RETURN = 90.0           # a red task: its session fixes it and runs its [full run] again (assumed)
FIND = 0.8              # a red batch: the failing test names one task's files (assumed)


def load(path=os.path.join(HERE, "data", "green_times.json")):
    rows = json.load(open(path))
    t0 = min(dt.datetime.fromisoformat(r["green"]) for r in rows)
    out = []
    for r in rows:
        g = (dt.datetime.fromisoformat(r["green"]) - t0).total_seconds() / 60
        c = (dt.datetime.fromisoformat(r["claim"]) - t0).total_seconds() / 60
        out.append((g, c, r["task"]))
    return sorted(out)


def run_batch(batch, L, rng):
    """Minutes the door is busy for this batch, the tasks merged, the tasks sent back."""
    busy, merged, back = 0.0, [], []
    todo = [list(batch)]
    while todo:
        part = todo.pop(0)
        if not part:
            continue
        busy += L + O
        if rng.random() < P_FLAKE:
            busy += L                                  # re-run the failed job
        red = [t for t in part if rng.random() < P_REAL]
        if not red:
            merged += part
            continue
        if len(part) == 1:
            back += part
            continue
        if rng.random() < FIND:                        # culprit(s) named by the failing test's files
            back += red
            todo.insert(0, [t for t in part if t not in red])
        else:                                          # split in halves (the red flags stay with their tasks)
            h = len(part) // 2
            todo[:0] = [part[:h], part[h:]]
            busy += 0                                  # the halves pay their own runs above
    return busy, merged, back


def simulate(arrivals, L, K, seed=1, speed=1.0):
    """arrivals: [(green minute, task)]; speed > 1 squeezes the arrivals (more tasks a day)."""
    rng = random.Random(seed)
    pending = sorted((g / speed, t) for g, t in arrivals)
    queue, waits, door, done = [], {}, 0.0, 0
    green_at = {t: g for g, t in pending}
    clock = 0.0
    while pending or queue:
        while pending and pending[0][0] <= clock:
            queue.append(pending.pop(0))
        if not queue:
            clock = pending[0][0]
            continue
        batch = [t for _, t in queue[:K]]
        queue = queue[K:]
        busy, merged, back = run_batch(batch, L, rng)
        clock += busy
        for t in merged:
            waits[t] = clock - green_at[t]
            done += 1
        for t in back:
            pending.append((clock + RETURN, t))
            pending.sort()
    end = clock
    return dict(merged=done, hours=end / 60, wait_med=st.median(waits.values()), wait_p90=sorted(waits.values())[
        int(0.9 * (len(waits) - 1))])


def capacity(L, K, seed=1, hours=24 * 7):
    """Merges a day with a queue that is never empty."""
    rng = random.Random(seed)
    clock, done, n = 0.0, 0, 0
    while clock < hours * 60:
        batch = list(range(n, n + K))
        n += K
        busy, merged, back = run_batch(batch, L, rng)
        clock += busy
        done += len(merged)
    return done / (clock / 60 / 24)


def table():
    rows = load()
    arrivals = [(g, t) for g, c, t in rows]
    today = [c - g for g, c, t in rows]
    lines = [f"today (measured): green -> claim median {st.median(today):.0f} min, p90 "
             f"{sorted(today)[int(.9 * (len(today) - 1))]:.0f} min; + ~41 min hold",
             "",
             "| route | merge run L | merges / day (queue never empty) | 5-9 Dec tasks: green -> on main, median / p90 "
             "| same tasks x2 a day | x4 a day |",
             "| --- | --- | --- | --- | --- | --- |"]
    for L in (36.0, 30.0, 15.0):
        for K in (1, 3, 6):
            name = "single, claimed by itself" if K == 1 else f"train, up to {K} a run"
            cap = st.mean(capacity(L, K, seed=s) for s in range(20))
            cells = []
            for speed in (1, 2, 4):
                r = [simulate(arrivals, L, K, seed=s, speed=speed) for s in range(20)]
                cells.append(f"{st.median(x['wait_med'] for x in r):.0f} / {st.median(x['wait_p90'] for x in r):.0f} min")
            lines.append(f"| {name} | {L:.0f} min | {cap:.0f} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


if __name__ == "__main__":
    print(table())
