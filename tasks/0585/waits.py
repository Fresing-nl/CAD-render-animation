"""Task 0585: how long tasks waited, from the history of TASKS.md's "Open and running" table.

    python3 tasks/0585/waits.py > tasks/0585/waits.txt

Every version of TASKS.md on origin/main from 20 Nov is read; each row's status cell is followed over time.
A row is WAITING while its status starts with waits / waiting / brief later / later / reserved / blocked, and the
wait is put down to a FILE when the status names a file (`x.py`, `.md`, `.json`, "same file", "lane") – otherwise to
another task (code it needs, or a file the lead did not name). The wait ends when the row turns open – can start,
running or done. Hours are counted only inside the window (25 Nov – 10 Dec) and only for rows that ran or finished
in it (so a far-future "reserved" row does not count).
"""
from __future__ import annotations

import collections
import datetime as dt
import re
import subprocess

REF = "origin/main"
W0 = dt.datetime(2026, 11, 25, tzinfo=dt.timezone.utc)
W1 = dt.datetime(2026, 12, 10, tzinfo=dt.timezone.utc)
WAIT = re.compile(r"^\W*(waits|waiting|brief later|brief next|later|reserved|blocked|0536a ✓ – waits)", re.I)
FILE = re.compile(r"`[^`]+\.(py|md|json|toml|js)`|\b\w+\.py\b|same file|same files|\blane\b|chain", re.I)
TASK = re.compile(r"(?<![\d.])0\d{3}[a-z]?(?![\d.])")


def rows(text: str) -> dict[str, str]:
    out = {}
    part = text.split("## Open and running", 1)[-1].split("## Done", 1)[0]
    for line in part.splitlines():
        m = re.match(r"^\| (0\d{3}[a-z]?) \|", line)
        if m:
            cols = line.split("|")
            if len(cols) >= 5:
                out[m.group(1)] = cols[-3].strip()
    return out


def main():
    log = subprocess.run(["git", "log", REF, "--reverse", "--since=2026-11-20", "--format=%H %cI", "--", "TASKS.md"],
                         capture_output=True, text=True).stdout.split("\n")
    history: dict[str, list] = collections.defaultdict(list)  # task -> [(time, status)]
    for line in filter(None, log):
        h, t = line.split()
        when = dt.datetime.fromisoformat(t)
        text = subprocess.run(["git", "show", f"{h}:TASKS.md"], capture_output=True, text=True).stdout
        for task, st in rows(text).items():
            hist = history[task]
            if not hist or hist[-1][1] != st:
                hist.append((when, st))
    file_h = collections.Counter()
    task_h = collections.Counter()
    reasons = collections.defaultdict(list)
    started = 0
    for task, hist in history.items():
        ran = any(re.match(r"\W*(running|\*\*running|done|\*\*done)", s, re.I) and W0 <= t < W1 for t, s in hist)
        if not ran:
            continue
        started += 1
        for (t, s), nxt in zip(hist, hist[1:] + [(W1, "")]):
            if not WAIT.match(s):
                continue
            a, b = max(t, W0), min(nxt[0], W1)
            if b <= a:
                continue
            hours = (b - a).total_seconds() / 3600
            if FILE.search(s):
                file_h[task] += hours
                reasons[task].append(f"{hours:5.1f} h  {s[:400]}")
            else:
                task_h[task] += hours
    print(f"rows that ran or finished in the window: {started}")
    print(f"waiting with a FILE named in the status: {len(file_h)} tasks, {sum(file_h.values()):.0f} h "
          f"(median {sorted(file_h.values())[len(file_h)//2] if file_h else 0:.1f} h)")
    print(f"waiting on another task (no file named): {len(task_h)} tasks, {sum(task_h.values()):.0f} h")
    print()
    for task, h in file_h.most_common():
        print(f"{task}: {h:.1f} h")
        for r in reasons[task]:
            print("     " + r)




def per_file():
    """Hours of file-named waits per file named (a wait naming two files counts for both)."""
    import io, contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        main()
    hours = collections.Counter()
    tasks = collections.defaultdict(set)
    cur = None
    for line in buf.getvalue().splitlines():
        m = re.match(r"^(0\d{3}[a-z]?): ", line)
        if m:
            cur = m.group(1)
            continue
        m = re.match(r"^\s+([\d.]+) h  (.*)$", line)
        if m and cur:
            names = set(re.findall(r"`([^`]+\.(?:py|md|json|toml|js))`", m.group(2)))
            names |= {n for n in re.findall(r"\b([a-z_]+\.py)\b", m.group(2))}
            names = {n.split("/")[-1] for n in names}
            for n in names or {"(lane, no file named)"}:
                hours[n] += float(m.group(1))
                tasks[n].add(cur)
    print(buf.getvalue())
    print("\nHours waited per file named in the wait (a wait naming two files counts for both):")
    for n, h in hours.most_common(30):
        print(f"  {h:6.0f} h  {len(tasks[n]):3} tasks  {n}")


if __name__ == "__main__":
    per_file()
