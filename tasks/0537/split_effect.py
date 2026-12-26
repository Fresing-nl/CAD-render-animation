"""Task 0537: would one file per chapter stop tasks from editing the same file? Read from the last 14 days of git.

    python3 tasks/0537/split_effect.py ["### "]
For every non-merge commit that changed docs/USER-GUIDE.md since 20 Nov: the chapters (## headings) its changed lines
lie in. Then per day: pairs of different tasks that changed the guide (today: all of them meet in one file) and pairs
that changed the same chapter (after a split: only these would meet in one file).
"""
import collections
import itertools
import re
import subprocess
import sys

LEVEL = sys.argv[1] if len(sys.argv) > 1 else "## "     # "### " = one file per section

G = "docs/USER-GUIDE.md"


def git(*a):
    return subprocess.run(["git", *a], capture_output=True, text=True, check=True).stdout


commits = git("log", "--no-merges", "--since=2026-11-20", "--format=%h|%ad|%s", "--date=short", "--", G).strip().split("\n")
by_day = collections.defaultdict(list)
multi = 0
chap_count = collections.Counter()
for row in commits:
    h, day, subj = row.split("|", 2)
    t = re.search(r"\b(0\d{3}[a-z]?)\b", subj)
    task = t.group(1) if t else h
    text = git("show", f"{h}:{G}").split("\n")
    chap_at, cur = [], "(top)"
    for ln in text:
        if ln.startswith("## ") or (LEVEL == "### " and ln.startswith("### ")):
            cur = ln[:40]
        chap_at.append(cur)
    chs = set()
    for m in re.finditer(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@", git("show", "-U0", "--format=", h, "--", G), re.M):
        start, n = int(m.group(1)), int(m.group(2) or 1)
        for i in range(max(start - 1, 0), min(start - 1 + max(n, 1), len(chap_at))):
            chs.add(chap_at[i])
    multi += len(chs) > 1
    chap_count.update(chs)
    by_day[day].append((task, chs))
pairs_file = pairs_chapter = 0
for day, rows in by_day.items():
    tasks = collections.defaultdict(set)
    for task, chs in rows:
        tasks[task] |= chs
    for (a, ca), (b, cb) in itertools.combinations(tasks.items(), 2):
        pairs_file += 1
        pairs_chapter += bool(ca & cb)
print(f"commits: {len(commits)}; touching more than one chapter: {multi}")
print(f"pairs of tasks on the same day in the one file: {pairs_file}; of them in the same chapter: {pairs_chapter} "
      f"({100 * pairs_chapter / max(pairs_file, 1):.0f} %)")
print("chapters most edited:", chap_count.most_common(6))
