"""Task 0585: how many code tasks ran at once, 25 Nov – 9 Dec (TASKS.md rows in "running", findings-only studies apart).

    python3 tasks/0585/concurrency.py > tasks/0585/concurrency.txt
Sampled at every TASKS.md change on main; per day: median and max of running rows.
"""
import collections, datetime as dt, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from waits import rows, W0, W1  # noqa: E402

log = subprocess.run(["git", "log", "origin/main", "--reverse", "--since=2026-11-24", "--format=%H %cI", "--", "TASKS.md"],
                     capture_output=True, text=True).stdout.split("\n")
samples = []
for line in filter(None, log):
    h, t = line.split()
    when = dt.datetime.fromisoformat(t)
    if not (W0 <= when < W1):
        continue
    text = subprocess.run(["git", "show", f"{h}:TASKS.md"], capture_output=True, text=True).stdout
    titles = {}
    for l in text.split("## Open and running", 1)[-1].split("## Done", 1)[0].splitlines():
        m = re.match(r"^\| (0\d{3}[a-z]?) \| (.*?) \|", l)
        if m:
            titles[m.group(1)] = m.group(2)
    run = [k for k, s in rows(text).items() if re.match(r"\W*running", s, re.I)]
    code = [k for k in run if "Study" not in titles.get(k, "") and "findings" not in rows(text)[k]]
    samples.append((when, len(run), len(code)))
by_day = collections.defaultdict(list)
for w, a, c in samples:
    by_day[w.date()].append(c)
print("day         samples  code tasks running: median  max")
for d, v in sorted(by_day.items()):
    v2 = sorted(v)
    print(f"{d}  {len(v):6}  {v2[len(v2)//2]:16}  {v2[-1]:4}")
allc = sorted(c for _, _, c in samples)
print(f"window: median {allc[len(allc)//2]}, 90th percentile {allc[int(len(allc)*0.9)]}, max {allc[-1]}")
