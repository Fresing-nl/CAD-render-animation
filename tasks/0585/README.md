# Task 0585 – scripts and results

Run from the repository root with history back to 18 Nov:

```bash
git fetch --shallow-since=2026-11-18 origin main
git fetch --shallow-since=2026-11-18 origin '+refs/heads/*:refs/remotes/origin/*'
python3 tasks/0585/hotspots.py                         # -> hotspots.json (commits, tasks, merges re-done, conflicts)
python3 tasks/0585/hunks.py > tasks/0585/hunks.txt     # which lines collided, per file
python3 tasks/0585/lines.py > tasks/0585/lines.txt     # what tasks change in the shared files (entries, stamps, edits)
python3 tasks/0585/classify.py > tasks/0585/classify.txt   # conflicted merges by kind; which forced a full run
python3 tasks/0585/waits.py > tasks/0585/waits.txt     # waits named after a file, from TASKS.md's history
python3 tasks/0585/brief_waits.py > tasks/0585/brief_waits.txt   # rows ready but without a brief / not started
python3 tasks/0585/concurrency.py > tasks/0585/concurrency.txt   # code tasks running at once, per day
python3 tasks/0585/rank.py > tasks/0585/rank.md        # the hotspot table of the report
```

`ci_failures.txt`: the GitHub runs of 25 Nov – 9 Dec (API, per day) – failed jobs, the five precheck failures.

Window: commits on `origin/main` with a committer date from 25 Nov 00:00 to 10 Dec 00:00 (UTC). A commit belongs to
the task its subject names first; a merge to the task of the nearest non-merge commit on its first-parent side.
Conflicts are exact (every merge done again with `git merge-tree`); hours waited are read from the status cells of
TASKS.md and are an upper bound (a wait often also waited for a brief or a pick).
