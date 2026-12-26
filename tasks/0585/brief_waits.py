"""Task 0585: hours rows stood ready but without a brief ("brief by the lead", "brief next (lead)"), and ready but not
started ("open – can start"), 25 Nov – 10 Dec, for rows that ran or finished in the window.

    python3 tasks/0585/brief_waits.py > tasks/0585/brief_waits.txt
"""
import collections, datetime as dt, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from waits import rows, W0, W1  # noqa: E402

log = subprocess.run(["git", "log", "origin/main", "--reverse", "--since=2026-11-20", "--format=%H %cI", "--", "TASKS.md"],
                     capture_output=True, text=True).stdout.split("\n")
hist = collections.defaultdict(list)
for line in filter(None, log):
    h, t = line.split()
    text = subprocess.run(["git", "show", f"{h}:TASKS.md"], capture_output=True, text=True).stdout
    for k, s in rows(text).items():
        if not hist[k] or hist[k][-1][1] != s:
            hist[k].append((dt.datetime.fromisoformat(t), s))
KINDS = {"no brief yet (lead)": re.compile(r"^\W*(brief by the lead|brief next|\*\*brief next)", re.I),
         "can start, not started (owner)": re.compile(r"^\W*open\s*[–-]\s*can start", re.I)}
tot = collections.Counter(); n = collections.Counter(); per = collections.defaultdict(list)
for k, hs in hist.items():
    if not any(re.match(r"\W*(running|done)", s, re.I) and W0 <= t < W1 for t, s in hs):
        continue
    for (t, s), nxt in zip(hs, hs[1:] + [(W1, "")]):
        a, b = max(t, W0), min(nxt[0], W1)
        if b <= a:
            continue
        for name, pat in KINDS.items():
            if pat.match(s):
                hrs = (b - a).total_seconds() / 3600
                tot[name] += hrs; per[name].append(hrs); n[name] += 1
for name in KINDS:
    v = sorted(per[name])
    print(f"{name}: {len(v)} stretches, {tot[name]:.0f} h, median {v[len(v)//2] if v else 0:.1f} h, max {v[-1] if v else 0:.0f} h")
