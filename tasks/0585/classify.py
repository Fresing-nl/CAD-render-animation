"""Task 0585: each conflicted merge (hotspots.json) by what collided.

    python3 tasks/0585/classify.py > tasks/0585/classify.txt
VERSION = 0584's files (CHANGELOG heading, __version__, manifest). ENTRY = a counter, a stamp or the end of a shared
list (the files an additive registry would take away). CODE = everything else.
"""
import collections, json
from pathlib import Path

VERSION = {"CHANGELOG.md", "fresing_render/__init__.py", "fresing_render/blender_manifest.toml"}
ENTRY = {"tools/ci_check_pccheck.py", "tools/ci_real_app.py", "tests/data/tour_versions.json",
         "fresing_render/blender/tour.py", "tests/test_workspaces_independent.py", "fresing_render/blender/lock.py",
         "fresing_render/blender/form_window.py", "fresing_render/core/functions.py", "fresing_render/pccheck/checks.py",
         "fresing_render/pccheck/heavy.py", "tests/data/guide_questions.json", "TASKS.md", "CLAUDE.md",
         "docs/USER-GUIDE.md", "tests/data/compat/fields.json"}
d = json.loads(Path(__file__).with_name("hotspots.json").read_text())
ms = d["merges_list"]
kinds = collections.Counter()
code_files = collections.Counter()
per_task = collections.Counter(m["task"] for m in ms)
for m in ms:
    fs = set(m["conflicts"])
    if not fs:
        kinds["clean"] += 1
    elif fs <= VERSION:
        kinds["version files only"] += 1
    elif fs <= VERSION | ENTRY:
        kinds["version + shared entries only"] += 1
    else:
        kinds["real code"] += 1
        code_files.update(fs - VERSION - ENTRY)
print(f"{len(ms)} merges in the window, {len(per_task)} tasks merged main into their branch")
for k, n in kinds.most_common():
    print(f"  {n:4}  {k}")
print("merges per task: median", sorted(per_task.values())[len(per_task) // 2],
      "max", max(per_task.values()), "| tasks with >= 5:", sum(1 for v in per_task.values() if v >= 5))
print("conflicted files in the 'real code' merges:")
for f, n in code_files.most_common():
    print(f"  {n:3}  {f}")
tasks_conf = collections.defaultdict(set)
for c in d["conflicts"]:
    tasks_conf[c["file"]].add(c["task"])
print("tasks that hit a conflict at least once:", len({c['task'] for c in d['conflicts']}))

# since the version claim (task 0383, 28 Nov evening): the picture as it is today
print("\nSince 29 Nov (version claim + catch-up runs in use):")
late = [m for m in ms if m["date"] >= "2026-11-29"]
k2 = collections.Counter()
f2 = collections.Counter()
t2 = collections.defaultdict(set)
for m in late:
    fs = set(m["conflicts"])
    k2["clean" if not fs else "version files only" if fs <= VERSION else
       "version + shared entries only" if fs <= VERSION | ENTRY else "real code"] += 1
    f2.update(fs)
    for f in fs:
        t2[f].add(m["task"])
print(f"  {len(late)} merges, {len({m['task'] for m in late})} tasks")
for k, n in k2.most_common():
    print(f"  {n:4}  {k}")
print("  conflicted file: merges / tasks")
for f, n in f2.most_common(20):
    print(f"  {n:4} {len(t2[f]):4}  {f}")

# which conflicts cost a full run instead of a catch-up: the task's LAST merge of main (its catch-up merge), with a
# conflict outside the documents and tests/data/tour_versions.json (tools/ci_precheck.py: "settled by hand" -> full)
sys_path = str(Path(__file__).resolve().parents[2] / "tools")
import sys
sys.path.insert(0, sys_path)
import ci_precheck  # noqa: E402
last = {}
for m in sorted(late, key=lambda m: m["date"]):
    last[m["task"]] = m
full = collections.Counter()
n_full = 0
for t, m in last.items():
    code = [f for f in m["conflicts"] if not (ci_precheck.is_doc_path(f) or f in ci_precheck.PRECHECKED)]
    if code:
        n_full += 1
        full.update(code)
print(f"\nLast merge of main per task since 29 Nov: {len(last)} tasks; {n_full} had a conflict the precheck counts as "
      "'settled by hand' (a full run instead of a catch-up):")
for f, n in full.most_common(12):
    print(f"  {n:4}  {f}")
