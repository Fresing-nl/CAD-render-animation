"""Task 0585: where tasks collide – files per task, merge conflicts re-done, waits from TASKS.md.

Run from the repository root (history back to 18 Nov needed: `git fetch --shallow-since=2026-11-18 origin main`
and the same for `'+refs/heads/*:refs/remotes/origin/*'`):

    python3 tasks/0585/hotspots.py            # writes tasks/0585/hotspots.json + prints the tables

Window: commits on origin/main with a committer date from 25 Nov 00:00 to 10 Dec 00:00 (UTC).
A commit belongs to the task its subject names first (``Task 0520: …``, ``0551h: …``, ``0.2.426: task 0575``);
"Lead …" commits are the lead's, "Version claim …" the claim's. A merge belongs to the task of the nearest
non-merge commit on its first-parent side.
"""
from __future__ import annotations

import collections
import json
import re
import subprocess
import sys
from pathlib import Path

SINCE, UNTIL = "2026-11-25T00:00:00Z", "2026-12-10T00:00:00Z"
REF = "origin/main"
OUT = Path(__file__).with_name("hotspots.json")
TASK_RE = re.compile(r"(?<![\d.])(0\d{3}[a-z]?)(?![\d.])")
DOCS = ("TASKS.md", "tasks/")


def git(*a: str, ok=(0,)) -> str:
    p = subprocess.run(["git", *a], capture_output=True, text=True)
    if p.returncode not in ok:
        raise RuntimeError(f"git {' '.join(a)}: {p.stderr.strip()}")
    return p.stdout


def task_of(subject: str) -> str:
    if subject.startswith("Lead"):
        return "lead"
    if subject.startswith("Version claim"):
        return "claim"
    m = TASK_RE.search(subject)
    return m.group(1) if m else "?"


def commits():
    """Non-merge commits of the window with their files."""
    raw = git("log", REF, "--no-merges", f"--since={SINCE}", f"--until={UNTIL}", "--format=\x01%H|%cI|%s",
              "--name-only", "--no-renames")
    out = []
    for block in raw.split("\x01")[1:]:
        head, *files = block.strip("\n").split("\n")
        h, date, subj = head.split("|", 2)
        out.append({"h": h, "date": date, "subject": subj, "task": task_of(subj), "files": [f for f in files if f]})
    return out


def merges():
    raw = git("log", REF, "--merges", f"--since={SINCE}", f"--until={UNTIL}", "--format=%H|%P|%cI|%s")
    out = []
    for line in raw.splitlines():
        h, parents, date, subj = line.split("|", 3)
        ps = parents.split()
        out.append({"h": h, "p1": ps[0], "p2": ps[1], "date": date, "subject": subj})
    return out


def first_parent_task(h: str, cache: dict) -> str:
    """The task of the nearest non-merge commit on h's first-parent chain."""
    seen = []
    cur = h
    for _ in range(60):
        if cur in cache:
            t = cache[cur]
            break
        line = git("log", "-1", "--format=%P|%s", cur).strip()
        parents, subj = line.split("|", 1)
        ps = parents.split()
        seen.append(cur)
        if len(ps) == 1:
            t = task_of(subj)
            if t not in ("?", "claim"):
                break
        m = TASK_RE.search(subj)
        if m and len(ps) > 1 and not subj.startswith("Merge remote-tracking branch 'origin/main'"):
            t = m.group(1)
            break
        if not ps:
            t = "?"
            break
        cur = ps[0]
    else:
        t = "?"
    for s in seen:
        cache[s] = t
    return t


def redo(m: dict) -> list[str]:
    """Conflicted files when the merge is done again (git merge-tree, 2.38+)."""
    p = subprocess.run(["git", "merge-tree", "--write-tree", "--name-only", "--no-messages", m["p1"], m["p2"]],
                       capture_output=True, text=True)
    if p.returncode == 0:
        return []
    if p.returncode == 1:
        return [l for l in p.stdout.splitlines()[1:] if l.strip()]
    return ["<merge-tree failed: " + p.stderr.strip()[:80] + ">"]


def side_tasks(base: str, tip: str, path: str) -> list[str]:
    raw = git("log", "--no-merges", "--format=%s", f"{base}..{tip}", "--", path)
    return sorted({task_of(s) for s in raw.splitlines()} - {"claim"})


def main():
    cs = commits()
    per_task_files: dict[str, set] = collections.defaultdict(set)
    per_task_commits = collections.Counter()
    for c in cs:
        per_task_commits[c["task"]] += 1
        per_task_files[c["task"]].update(c["files"])
    tasks = sorted(t for t in per_task_files if t not in ("lead", "claim", "?"))
    file_tasks: dict[str, set] = collections.defaultdict(set)
    for t in tasks:
        for f in per_task_files[t]:
            file_tasks[f].add(t)

    ms = merges()
    cache: dict = {}
    conflicts = []
    for i, m in enumerate(ms):
        m["task"] = first_parent_task(m["p1"], cache)
        if TASK_RE.search(m["subject"]) and not m["subject"].startswith("Merge remote-tracking"):
            m["task"] = TASK_RE.search(m["subject"]).group(1)
        files = redo(m)
        m["conflicts"] = files
        if files:
            base = git("merge-base", m["p1"], m["p2"], ok=(0, 1)).strip()
            for f in files:
                conflicts.append({"merge": m["h"][:10], "date": m["date"], "task": m["task"], "file": f,
                                  "theirs": side_tasks(base, m["p2"], f) if base else [],
                                  "ours": side_tasks(base, m["p1"], f) if base else []})
        if i % 50 == 0:
            print(f"  merges {i}/{len(ms)}", file=sys.stderr)

    data = {"window": [SINCE, UNTIL], "commits": len(cs), "merges": len(ms),
            "commits_per_kind": dict(per_task_commits.most_common()),
            "tasks": {t: sorted(per_task_files[t]) for t in tasks},
            "merges_list": [{k: m[k] for k in ("h", "date", "subject", "task", "conflicts")} for m in ms],
            "conflicts": conflicts}
    OUT.write_text(json.dumps(data, indent=1))
    print(f"{len(cs)} commits, {len(tasks)} tasks, {len(ms)} merges, "
          f"{sum(1 for m in ms if m['conflicts'])} merges with a conflict, {len(conflicts)} conflicted files")


if __name__ == "__main__":
    main()
