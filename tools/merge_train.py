"""Task 0584a: the counts merge driver – git settles the one-line counts and list ends every task raises.

Files that every task appends to (``MIN_LINES_FULL``, ``MIN_CHECKS`` – both gone since task 0585a –, the GROUPS lists,
tour / function stamps, the version lines) conflict at almost every merge of ``main``. ``.gitattributes`` names them
``merge=frcounts``; once the driver is installed in a clone, git calls this file for them:
two sides that each raised a count from the same base -> base + both raises; two sides that each added at the same
place -> both kept (ours, then theirs); version lines -> the higher. Anything else stays a real conflict.
A clone without the driver installed falls back to git's normal merge – nothing breaks.
    python3 tools/merge_train.py --install-driver     # once per clone (tools/web_setup.sh does it)
    python3 tools/merge_train.py --recount            # after a CLEAN `git merge origin/main`, see below
Git merges two EQUAL raises (240 -> 241 on both sides) silently into one (241): after a merge that git reports as
clean, ``--recount`` (or the driver itself, which sees both sides) puts the sum (242) in and says which files changed.

Task 0584d: the merge train. A task whose ``[full run]`` is green queues and ends its turn; the workflow
``.github/workflows/merge-train.yml`` (with the owner's GitHub App "Fresing merge train") runs ``--step``: it takes up to
K waiting tasks, merges them onto main with the counts driver, writes ONE version for them (``tools/stamps.py``'s
``stamp``), pushes ``train/<version>`` and, when that run is green, fast-forwards main (a reuse run publishes the
release). A red train: failed jobs re-run once; still red -> ``after_red`` sends back the tasks the failing tests name,
else the next train takes half. The train holds the version claim (tasks/MERGING.md) like a session, so the claim path
(``ci_status.py --claim``) stays the fallback and both never merge at once.
    python3 tools/merge_train.py --queue [--no-version]   # a session, after its green [full run] AND its report push
                                                          # (then end the turn: nothing pushed after it rides along)
    python3 tools/merge_train.py --queue --when-green    # after the report, while [full run] is still going
    python3 tools/merge_train.py --queued                 # the train's waiting list, the train on its way, the log
    python3 tools/merge_train.py --step                   # one step of the train (the workflow runs it)
    python3 tools/merge_train.py --red RUN_ID             # the failing tests of a red run, as the train reads them
    python3 tools/merge_train.py --step --dry [--branches a,b]   # build + push train/dry-<time>; never main, no claim
"""
from __future__ import annotations

import argparse
import difflib
import os
import re
import subprocess
import sys
import tempfile
import time
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERSION_FILES = ("fresing_render/__init__.py", "fresing_render/blender_manifest.toml")
VERSION_LINE = re.compile(r'^(__version__ = "|version = ")(\d+\.\d+\.\d+)(")\s*$')
#: the files .gitattributes gives ``merge=frcounts`` (tests/test_merge_driver.py compares the two lists)
DRIVER_FILES = ("tools/ci_check_pccheck.py", "tools/ci_real_app.py", "fresing_render/__init__.py",
                "fresing_render/blender/tour.py", "fresing_render/pccheck/checks.py", "fresing_render/core/functions/*.py",
                "fresing_render/pccheck/lines/*.py", "fresing_render/blender/tour_sets/*.py", "docs/COMPANY-USE.md",
                # task 0792: the lists every task adds rows to (tools/shared_lists.py ROWS)
                "tests/data/guide_questions.json", "docs/SEARCH-WORDS.md", "tests/data/tour_set_seconds.json",
                "tests/data/compat/fields.json", "tools/ci_times.json", "tools/ci_layout_times.json",
                "TASKS.md")                       # task 0853: row by row (tools/task_list.py)
#: the files ``recount`` looks at (counts, not version lines)
COUNT_FILES = ("tools/ci_check_pccheck.py", "tools/ci_real_app.py")


def git(*args, cwd: str = ROOT, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, check=check)


TOKEN = re.compile(r"\d+|\w+|\s+|.", re.S)


class TooMuch(Exception):
    """Two texts that would keep ``difflib`` busy for minutes."""


class _Matcher(difflib.SequenceMatcher):
    """difflib that gives up after ``WORK`` pairs of equal lines looked at (task 0902: 8,000 lines that repeat took
    minutes; a line that stands 800 times on both sides is 640,000 pairs, looked at again for every change found)."""

    def __init__(self, a, b):
        super().__init__(None, a, b, autojunk=False)
        self.pairs = sum(len(self.b2j.get(x, ())) for x in a) / max(1, len(a))
        self.left = WORK

    def find_longest_match(self, alo=0, ahi=None, blo=0, bhi=None):
        self.left -= self.pairs * ((len(self.a) if ahi is None else ahi) - alo)
        if self.left < 0:
            raise TooMuch
        return super().find_longest_match(alo, ahi, blo, bhi)


def _edits(base: list[str], side: list[str]) -> list[tuple[int, int, list[str]]]:
    """(i1, i2, replacement) for each change from base to side, in base token positions."""
    sm = _Matcher(base, side)
    return [(i1, i2, side[j1:j2]) for op, i1, i2, j1, j2 in sm.get_opcodes() if op != "equal"]


def _int_raise(base: list[str], a: tuple, b: tuple) -> list[str] | None:
    """Both sides replaced the same single integer token: base + both raises."""
    (i1, i2, ra), (k1, k2, rb) = a, b
    if (i1, i2) != (k1, k2) or i2 - i1 != 1 or len(ra) != 1 or len(rb) != 1:
        return None
    if not (base[i1].isdigit() and ra[0].isdigit() and rb[0].isdigit()):
        return None
    return [str(int(ra[0]) + int(rb[0]) - int(base[i1]))]


def merge_text(base: str, ours: str, theirs: str, add_same: bool = False) -> str | None:
    """A 3-way merge of a small hunk at token level. None when the two sides' edits meet in any other way than
    "both raised the same count" or "both inserted at the same place" (then: ours, then theirs). ``add_same``: the same
    raise on both sides counts twice (240 -> 241 on both = 242) – git itself merges two equal edits into one."""
    tb, ta, tt = (TOKEN.findall(x) for x in (base, ours, theirs))
    count = Counter(tb)
    if sum(count[x] for x in ta) + sum(count[x] for x in tt) > PAIRS:
        return None                                   # difflib would look for hours (task 0902)
    try:
        ea, eb = _edits(tb, ta), _edits(tb, tt)
    except TooMuch:
        return None
    out, pos = [], 0
    ia = ib = 0
    while ia < len(ea) or ib < len(eb):
        a = ea[ia] if ia < len(ea) else None
        b = eb[ib] if ib < len(eb) else None
        # the next edit by its start; equal inserts (i1 == i2 at the same place) meet
        if a and b and a[0] < b[1] and b[0] < a[1] or (a and b and a[0] == b[0] and (a[0] == a[1] or b[0] == b[1])):
            if a[:2] == b[:2] and a[2] == b[2] and not (add_same and _int_raise(tb, a, b)):
                rep = a[2]
            elif a[0] == a[1] == b[0] == b[1]:
                rep = a[2] + b[2]                     # both inserted here: ours, then theirs
            else:
                rep = _int_raise(tb, a, b)
                if rep is None:
                    return None
            start, end = min(a[0], b[0]), max(a[1], b[1])
            ia += 1
            ib += 1
        elif b is None or (a is not None and a[0] <= b[0]):
            start, end, rep = a
            ia += 1
        else:
            start, end, rep = b
            ib += 1
        if start < pos:
            return None
        out += tb[pos:start] + rep
        pos = end
    return "".join(out + tb[pos:])


def merge_lines(base: str, ours: str, theirs: str, add_same: bool = False) -> str | None:
    """A 3-way merge of whole files: line by line, and token by token (``merge_text``) only where both sides changed
    lines that meet – fast on big files. None when a meeting cannot be settled, or there is no base to compare with."""
    if not base.strip() and ours.strip() and theirs.strip():
        return ours if ours == theirs else None
    lb, la, lt = (x.splitlines(keepends=True) for x in (base, ours, theirs))
    try:
        ea, eb = _edits(lb, la), _edits(lb, lt)
    except TooMuch:
        return None
    out, pos, ia, ib = [], 0, 0, 0
    while ia < len(ea) or ib < len(eb):
        a = ea[ia] if ia < len(ea) else None
        b = eb[ib] if ib < len(eb) else None
        meet = a and b and ((a[0] < b[1] and b[0] < a[1]) or a[0] == b[0] or
                            (a[0] == a[1] and b[0] < a[0] < b[1]) or (b[0] == b[1] and a[0] < b[0] < a[1]))
        if meet:
            start, end = min(a[0], b[0]), max(a[1], b[1])
            ra = lb[start:a[0]] + a[2] + lb[a[1]:end]
            rb = lb[start:b[0]] + b[2] + lb[b[1]:end]
            if ra == rb and not add_same:
                rep = ra
            else:
                got = merge_text("".join(lb[start:end]), "".join(ra), "".join(rb), add_same=add_same)
                if got is None:
                    return None
                rep = [got]
            ia += 1
            ib += 1
        elif b is None or (a is not None and a[0] <= b[0]):
            start, end, rep = a
            ia += 1
        else:
            start, end, rep = b
            ib += 1
        if start < pos:
            return None
        out += lb[pos:start] + rep
        pos = end
    return "".join(out + lb[pos:])


def _version_hunk(o: list[str], a: list[str], b: list[str]) -> list[str] | None:
    """A hunk of version lines only: the higher version on each line."""
    if not (len(o) == len(a) == len(b)) or not all(VERSION_LINE.match(x) for x in a + b):
        return None
    out = []
    for x, y in zip(a, b):
        vx, vy = VERSION_LINE.match(x).group(2), VERSION_LINE.match(y).group(2)
        out.append(x if tuple(map(int, vx.split("."))) >= tuple(map(int, vy.split("."))) else y)
    return out


MARK = re.compile(r"(?m)^(<{7,}|\|{7,}|={7,}|>{7,})")
#: token pairs a hunk may ask ``difflib`` to look at (task 0902): above it, no small hunk – git's conflict stands
PAIRS = 3_000_000
#: … and pairs looked at in one comparison, over all its steps (about 5 s of work): above it the files are not compared
WORK = 60_000_000


def git_hunks(base: str, ours: str, theirs: str) -> tuple[str, int, bool]:
    """(git merge-file's text with diff3 marks, how long its marks are, did git settle everything). The marks are longer
    than any the texts hold themselves (a base git made from two ancestors holds some), so each mark line is git's own."""
    size = max([7] + [len(m) + 1 for t in (base, ours, theirs) for m in MARK.findall(t)])
    with tempfile.TemporaryDirectory() as d:
        paths = []
        for name, txt in (("ours", ours), ("base", base), ("theirs", theirs)):
            p = os.path.join(d, name)
            with open(p, "w", encoding="utf-8", newline="") as fh:
                fh.write(txt)
            paths.append(p)
        r = subprocess.run(["git", "merge-file", "-p", "--diff3", f"--marker-size={size}", *paths], capture_output=True)
    if not 0 <= r.returncode < 128:                       # 255: git gave up (not a text); 1 … 127: conflicts
        return ours, size, False
    return r.stdout.decode("utf-8"), size, r.returncode == 0


def merge_files(base: str, ours: str, theirs: str) -> tuple[str, int]:
    """(merged text, conflicts left). git merge-file makes the hunks; each conflicting hunk is settled by
    ``_version_hunk`` or ``merge_text``, else kept with its markers. Two whole files with no common text to compare them
    with (new on both sides, or – in a shallow clone – two commits without a common ancestor) are git's conflict, never
    one behind the other. The marks are read line by line, once (task 0902: by one pattern it took n³ steps)."""
    text, size, clean = git_hunks(base, ours, theirs)
    if clean:
        return text, 0
    if not base.strip() or text == ours:
        return text, 1
    marks = {ch * size: part for ch, part in (("<", 0), ("|", 1), ("=", 2), (">", 3))}
    out, left, parts, whole = [], 0, None, []
    for ln in re.findall(r"[^\n]*\n|[^\n]+", text):
        at = marks.get(ln[:size]) if ln[size:size + 1] in (" ", "\n", "\r", "") else None
        if parts is None and at != 0:
            out.append(ln)
            continue
        whole.append(ln)
        if at is None:
            parts[-1].append(ln)
        elif at == 0:
            parts, whole = [[]], [ln]
        elif at < 3:
            parts.append([])
        else:
            a, o, b = ("".join(x) for x in parts)
            got = None
            if not any(MARK.search(x) for x in (a, o, b)):          # marks inside marks: for a person
                v = _version_hunk(o.splitlines(), a.splitlines(), b.splitlines())
                got = "".join(x + "\n" for x in v) if v is not None else merge_text(o, a, b)
            left += got is None
            out.append("".join(whole) if got is None else got)
            parts = None
    return "".join(out), left


def merge_driver(o: str, a: str, b: str, path: str = "") -> int:
    """git's merge driver: %O %A %B (%P); the result goes into %A; exit 0 = settled, 1 = conflicts left.
    In the count files two equal raises are added too (git itself would merge them into one). A file that takes longer
    than ``shared_lists.FILE_S`` stays git's conflict, and a line on stderr says so (task 0902)."""
    read = lambda p: open(p, encoding="utf-8", newline="").read()
    base, ours, theirs = read(o), read(a), read(b)
    path = path.replace("\\", "/")
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import shared_lists
    try:
        with shared_lists.time_limit(shared_lists.FILE_S, path):
            text, left = _driver_text(base, ours, theirs, path)
    except shared_lists.TooLong:
        print(f"{SLOW}{path}", file=sys.stderr)
        text, left = git_hunks(base, ours, theirs)[0], 1
    with open(a, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)
    return 1 if left else 0


SLOW = "merge driver: stopped, it took too long: "       # + the path: ``_merge`` reads it back from git's stderr


def _driver_text(base: str, ours: str, theirs: str, path: str) -> tuple[str, int]:
    import shared_lists
    import merge_entries
    if family := merge_entries.kind(path):
        marked, _, clean = git_hunks(base, ours, theirs)
        result = merge_entries.settle(family, base, ours, theirs, marked, clean)
        return (marked, 1) if result is None else (result, 0)
    text = None
    if path in COUNT_FILES:
        text = merge_lines(base, ours, theirs, add_same=True)
    elif path in shared_lists.BY_PATH and shared_lists.BY_PATH[path].kind == "rows":     # task 0792: row by row
        text = shared_lists.settle_rows(path, base, ours, theirs)
        if text is None:                       # both changed one row: git's conflict, also where the lines do not meet
            why = shared_lists.no_base(path, base)
            if why:
                print(f"{path}: {why}", file=sys.stderr)
                return git_hunks(base, ours, theirs)[0], 1
            return merge_files(base, ours, theirs)[0], 1
    elif path == "TASKS.md":                                                # task 0853: row by row
        import task_list
        clashes = []

        def words(*three):
            got = merge_lines(*three)
            if got is None:
                clashes.append("the text round the tables")
            return got if got is not None else three[1]
        text = task_list.merge(base, ours, theirs, words, side="ours", clashes=clashes)
        if clashes:                                  # who is the task? --settle knows (ours), the train too
            text = None
    if text is not None:
        return text, 0
    text, left = merge_files(base, ours, theirs)
    return text, max(left, path == "TASKS.md")


def recount(cwd: str, base: str, ours: str, theirs: str) -> bool:
    """After a clean merge: a count both sides raised by the same amount was merged by git as ONE raise. Put the sum
    in (COUNT_FILES without the version lines). True when a file was changed."""
    changed = False
    for f in COUNT_FILES:
        if f in VERSION_FILES:
            continue
        o, a, b = (git("show", f"{c}:{f}", cwd=cwd, check=False).stdout for c in (base, ours, theirs))
        if not o or a == o or b == o:
            continue
        got = merge_lines(o, a, b, add_same=True)
        p = os.path.join(cwd, f)
        if got is not None and got != open(p, encoding="utf-8", newline="").read():
            open(p, "w", encoding="utf-8", newline="").write(got)
            changed = True
    return changed


def install_driver(cwd: str = ROOT) -> None:
    """Write the driver into the clone's ``.git/config`` (``merge.frcounts``); idempotent."""
    git("config", "merge.frcounts.name", "Fresing counts and version lines (task 0584a)", cwd=cwd)
    git("config", "merge.frcounts.driver",
        f'"{sys.executable}" "{os.path.join(ROOT, "tools", "merge_train.py")}" --merge-driver %O %A %B %P', cwd=cwd)


def recount_merge(cwd: str = ROOT) -> list[str]:
    """After ``git merge origin/main`` (clean, a merge commit or a merge in progress): the sum for equal raises.
    Returns the files changed (not committed)."""
    head = git("rev-parse", "HEAD", cwd=cwd).stdout.strip()
    heads = git("rev-parse", "HEAD^1", "HEAD^2", cwd=cwd, check=False).stdout.split()
    if len(heads) != 2:
        return []
    ours, theirs = heads
    base = git("merge-base", ours, theirs, cwd=cwd).stdout.strip()
    before = {f: open(os.path.join(cwd, f), encoding="utf-8", newline="").read() for f in COUNT_FILES
              if os.path.exists(os.path.join(cwd, f))}
    recount(cwd, base, ours, theirs)
    return [f for f, t in before.items() if open(os.path.join(cwd, f), encoding="utf-8", newline="").read() != t]


MEANT = ("(Taken out on purpose in this merge? Commit it as it is, and say so later with --as-merged – at "
         "merge_train.py --queue or stamps.py --land.)")


def settle(cwd: str = ROOT, log=print) -> int:
    """``--settle`` (task 0792): in a merge a session made itself and git stopped – the listed files of
    ``tools/shared_lists.py`` are settled and staged. 0 = nothing left to settle (commit the merge), 1 = the files
    named stay for a person (settle them, ``git add``, run it again: the written files need the merged code)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import shared_lists
    if not os.path.exists(_git_path(cwd, "MERGE_HEAD")):
        log("No merge is going on here: git merge origin/main first.")
        return 1
    ours, theirs = git("rev-parse", "HEAD", "MERGE_HEAD", cwd=cwd).stdout.split()[:2]
    lists = shared_lists.Expected(cwd)
    lists.add(shared_lists.bases(cwd, ours, theirs), ours, theirs, person=True)
    rows = settle_tasks(cwd, ours, theirs, "ours", person=True)            # task 0853
    left = _unmerged(cwd)
    if left:
        log("\n".join(lists.settled + ["For you to settle: " + ", ".join(left)
                                       + " – then git add, and --settle once more."]))
        return 1
    bad = rows + (lists.write_again() or [x for x, _ in lists.problems()])
    if lists.want:
        git("add", "-u", "--", *lists.want, cwd=cwd, check=False)
    log("\n".join(lists.settled + (["NOT settled: " + x for x in bad] + [MEANT] * bool(bad) or
                                   ["Settled: " + (", ".join(lists.want) or "nothing to do") + " – commit the merge."])))
    return 1 if bad else 0


# ------------------------------------------------------------------------------------------ task 0584d: the train
# The waiting list is its own file, tasks/TRAIN.md (not tasks/QUEUE.md): a session still on the claim path runs its own
# checked-out ci_status.py, whose write_queue() rewrites QUEUE.md whole and would drop any line it does not know.

TRAIN = "tasks/TRAIN.md"
MERGING = "tasks/MERGING.md"
K = 6                                             # tasks per train at most (study 0584: 6 at a 15-min run = ~250 a day)
RERUNS = 2                                        # a red train's failed jobs are re-run at most this often ...
TRIES = 4                                         # a write to main that main's next push beat: tried so often in a row
BUILDS = 3                                        # a train whose main got new code while it was built: built so often
WAKES = 5                                         # the train starts its own next step at most so often in a row
AGAIN, LATER = 2, 3                               # a step's inner answers (task 0835j): lost to main's next push / GitHub
                                                  # could not be asked – nothing outside will wake the train for either
STOP_READ = 8                                     # the logs of so many stopped pieces are read (a cancelled run has 150)
RUN_WAIT_MIN = 24 * 60                            # a task's run still unfinished after a day: send it back
ACTIVE_RUN = {"queued", "in_progress", "pending", "requested", "waiting"}
NO_RUN_MIN = 20                                   # a train pushed this long ago with no run: something is wrong
TASK_NO = r"\d{4}(?:[a-z][a-z0-9]*)?"             # = ci_status.TASK_NO (task 0654)
WHEN = r"\d{1,2} \w{3} \d{1,2}:\d{2}"
WAIT_LINE = re.compile(rf"^task (?P<task>{TASK_NO}) · (?P<branch>\S+) · (?P<sha>[0-9a-f]{{40}}) · run (?P<run>\d+)"
                       rf"(?P<nv> · no version)? · queued (?P<when>{WHEN})"
                       rf"(?: · waits for its run since (?P<since>{WHEN}) · head (?P<queued_head>[0-9a-f]{{40}})"
                       rf"(?: · retry (?P<retry>{WHEN}))?)?\s*$")
RIDE_LINE = re.compile(rf"^train (?P<version>\d+\.\d+\.\d+|no version) · (?P<branch>train/\S+) · (?P<sha>[0-9a-f]{{40}})"
                       rf" · tasks (?P<tasks>{TASK_NO}(?:, {TASK_NO})*) · started (?P<when>{WHEN})"
                       rf"(?: · re-runs (?P<reruns>\d+))?\s*$")
HOLD_LINE = re.compile(r"^next train: at most (?P<n>\d+) tasks?\b")
#: task 0584e (M2): main's own run is red (after one re-run of its failed jobs) – no new train until it is green
MAIN_RED_LINE = re.compile(rf"^main red: run (?P<run>\d+) · since (?P<when>{WHEN})\b")
WAIT_HEAD, RIDE_HEAD, LOG_HEAD = "## Waiting", "## On the train", "## Left the train"
LOG_KEEP = 30
TRAIN_HEAD = (
    "# Merge train – tasks waiting to merge (task 0584d)\n\n"
    "Run `python3 tools/merge_train.py --queue` when green or add `--when-green` during `[full run]`. The workflow\n"
    "\"Merge train\" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,\n"
    "writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that\n"
    "does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.\n"
    "`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.\n"
    "Waiting: `task NNNN · <branch> · <tested commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).\n")
#: every failing test here is known to fail now and then on a slow runner (memory of tasks 0579c – 0695): a train whose
#: failures are all among them gets a second re-run before anyone is sent back. Task 0745 made the drag, drum, lead bars,
#: liftdrawing and lessoni checks steady and took them out; left: a segfault at teardown (project files) and two
#: real-app pieces no task has looked at yet
FLAKY = ("tests/test_project_files.py", "switch", "quiet")
CLAUDE = "CLAUDE.md"
CLAUDE_HINT = (" (CLAUDE.md is short since task 0880a: take main's version of it – git checkout --theirs CLAUDE.md – and put "
               "your own lines into tasks/layout/<task>.md)")
DOC_PATHS = ("TASKS.md", "tasks/")                # a conflict only here is settled for the task
VERSION_ONLY = re.compile(r"\d+\.\d+\.\d+\Z")


def _amsterdam_now() -> str:
    import datetime as dt
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import ci_status
    return ci_status._hm(ci_status.amsterdam(dt.datetime.now(dt.timezone.utc)))


def read_train(text: str) -> dict:
    """tasks/TRAIN.md -> {waiting: [entries], train: entry | None, riding: [entries of the tasks on it], hold: int |
    None, log: [lines]}. A task's line moves from Waiting to On the train while it rides, so a red train can put it
    back with its green commit and run."""
    out = {"waiting": [], "train": None, "riding": [], "hold": None, "main_red": None, "log": []}
    part = ""
    for ln in (text or "").splitlines():
        s_ = ln.strip()
        if s_ in (WAIT_HEAD, RIDE_HEAD, LOG_HEAD):
            part = s_
            continue
        m = WAIT_LINE.match(s_)
        if m and part != LOG_HEAD:
            e = m.groupdict()
            e["no_version"] = bool(e.pop("nv"))
            e = {k: v for k, v in e.items() if v is not None}
            out["riding" if part == RIDE_HEAD else "waiting"].append(e)
            continue
        m = RIDE_LINE.match(s_)
        if m and part != LOG_HEAD:
            e = m.groupdict()
            e["tasks"] = e["tasks"].split(", ")
            e["reruns"] = int(e["reruns"] or 0)
            out["train"] = e
            continue
        m = HOLD_LINE.match(s_)
        if m and part != LOG_HEAD:
            out["hold"] = int(m.group("n"))
            continue
        m = MAIN_RED_LINE.match(s_)
        if m and part != LOG_HEAD:
            out["main_red"] = m.groupdict()
            continue
        if part == LOG_HEAD and s_.startswith("- "):
            out["log"].append(s_)
    return out


def format_wait(e: dict) -> str:
    return (f"task {e['task']} · {e['branch']} · {e['sha']} · run {e['run']}"
            + (" · no version" if e.get("no_version") else "") + f" · queued {e['when']}"
            + (f" · waits for its run since {e['since']} · head {e['queued_head']}" if e.get("queued_head") else "")
            + (f" · retry {e['retry']}" if e.get("retry") else ""))


def format_ride(t: dict) -> str:
    return (f"train {t['version']} · {t['branch']} · {t['sha']} · tasks {', '.join(t['tasks'])} · started {t['when']}"
            + (f" · re-runs {t['reruns']}" if t.get("reruns") else ""))


def write_train(state: dict, log_add=()) -> str:
    log = (state.get("log", []) + [f"- {x}" for x in log_add])[-LOG_KEEP:]
    out = TRAIN_HEAD + "\n" + WAIT_HEAD + "\n\n" + "".join(format_wait(e) + "\n" for e in state["waiting"])
    ride = ([format_ride(state["train"])] + [format_wait(e) for e in state.get("riding", [])]
            if state.get("train") else []) + (
        [f"next train: at most {state['hold']} task{'s' if state['hold'] != 1 else ''} ({limit_why(log)})"]
        if state.get("hold") else []) + (
        [f"main red: run {state['main_red']['run']} · since {state['main_red']['when']} (no new train until main's "
         "run is green)"] if state.get("main_red") else [])
    if ride:
        out += "\n" + RIDE_HEAD + "\n\n" + "".join(x + "\n" for x in ride)
    if log:
        out += "\n" + LOG_HEAD + "\n\n" + "".join(x + "\n" for x in log)
    return out


def limit_why(log: list[str]) -> str:
    return f"the last one {UNWRITTEN}" if limit_unwritten(log) else "a red train named no task"


def _any_tasks_mark(state: dict) -> bool:
    """Is the mark ``main red`` the one of a test that failed whatever tasks rode (task 0835j)? Said by the log line of
    its run – the line itself has no room for it: an older checkout's --queue writes it again as it knows it."""
    mark = state.get("main_red")
    return bool(mark) and any((LOOKS in x or GITHUB_SAYS in x) and f"red in run {mark['run']} " in x for x in state["log"])


def train_enqueue(state: dict, entry: dict) -> dict:
    """A task queued again (a new green commit) keeps its place; a new one goes to the end. A task on the train now
    is refused by the caller, not here."""
    w = list(state["waiting"])
    if entry.get("queued_head"):
        # Re-queueing the same run (even for another task) cannot reset its clock or spend another retry.
        old = next((e for e in w if e["run"] == entry["run"] and e.get("queued_head")), None)
        if old:
            entry = dict(entry, since=old["since"])
            if old.get("retry"):
                entry["retry"] = old["retry"]
    for i, e in enumerate(w):
        if e["task"] == entry["task"]:
            w[i] = dict(entry, when=e["when"])
            break
    else:
        w.append(entry)
    return dict(state, waiting=w)


def _doc_only(files) -> bool:
    return all(f == DOC_PATHS[0] or f.startswith(DOC_PATHS[1]) for f in files)


def green_commit(env, branch: str, head: str) -> tuple[str, dict | None]:
    """The newest commit at or under ``head`` that has a test run on ``branch``, walking back over commits that change
    only the task list (the report push gets no run): (that commit, its run) or (head, None)."""
    sha = head
    for _ in range(10):
        run = env.run_of(sha, branch)
        if run:
            return sha, run
        parent = git("rev-parse", "-q", "--verify", f"{sha}^1", cwd=env.cwd, check=False).stdout.strip()
        files = env.diff_files(parent, sha) if parent else []
        if not parent or not files or not _doc_only(files):
            break
        sha = parent
    return head, None


# ------------------------------------------------------------------ the batch (a local git worktree; no network)

def merge_words_of(base: str, ours: str, theirs: str, task_side: str = "theirs") -> str:
    """The text of a document both sides changed: neighbouring lines both kept; the same line: the task's words win. New
    on both sides: both texts, what they have in common once."""
    text = merge_lines(base, ours, theirs)
    if text is not None:
        return text
    how = f"--{task_side}" if base.strip() else "--union"
    ours, theirs = (x if base.strip() or x.endswith("\n") else x + "\n" for x in (ours, theirs))
    with tempfile.TemporaryDirectory() as d:
        paths = []
        for n, txt in (("ours", ours), ("base", base), ("theirs", theirs)):
            paths.append(os.path.join(d, n))
            with open(paths[-1], "w", encoding="utf-8", newline="") as fh:
                fh.write(txt)
        return subprocess.run(["git", "merge-file", "-p", how, *paths], capture_output=True, text=True,
                              encoding="utf-8").stdout


def settle_tasks(cwd: str, ours: str, theirs: str, task_side: str = "theirs", person: bool = False) -> list[str]:
    """Task 0853: in (or right after) the merge of ``theirs`` into ``ours``: TASKS.md, when both sides changed it, is
    merged row by row (``tools/task_list.py``) and staged – also when git called it clean. ``person``: a person makes
    this merge; a list git has no conflict in (any more) is theirs and only compared. [] or the rows that are lost."""
    import task_list
    from shared_lists import UNREADABLE, blob
    o, t = (blob(cwd, r, task_list.PATH) for r in (ours, theirs))
    if o is None or t is None:
        return []                                                 # no such file on one side: git's / _settle_docs' work
    try:
        b = tasks_base(cwd, ours, theirs)
        for text in (o, t):
            task_list.parse(text)                                 # not UTF-8: said, never a list without rows
        if o == t or b in (o, t):
            return []
        if person and task_list.PATH not in _unmerged(cwd):
            with open(os.path.join(cwd, task_list.PATH), encoding="utf-8", newline="") as fh:
                return [f"{task_list.PATH}: {x}" for x in task_list.lost(b, o, t, fh.read(), by_hand=True)]
        text = task_list.merge(b, o, t, lambda *x: merge_words_of(*x, task_side), side=task_side)
        gone = task_list.lost(b, o, t, text)
    except UNREADABLE as exc:
        gone, text = [str(exc)], None
    if gone:
        return [f"{task_list.PATH}: {x}" for x in gone]
    with open(os.path.join(cwd, task_list.PATH), "w", encoding="utf-8", newline="") as fh:
        fh.write(text)
    git("add", "--", task_list.PATH, cwd=cwd)
    return []


def tasks_base(cwd: str, ours: str, theirs: str) -> str:
    """TASKS.md where the two commits parted; with several such places, their own merge (as git makes one)."""
    import task_list
    from shared_lists import bases, blob
    commits = bases(cwd, ours, theirs).split()
    text = (blob(cwd, commits[0], task_list.PATH) or "") if commits else ""
    for c in commits[1:]:
        other = blob(cwd, c, task_list.PATH) or ""
        if other != text:
            text = task_list.merge(tasks_base(cwd, commits[0], c), text, other, merge_words_of)
    return text


def landed_rows(cwd: str, tasks, version: str, titles: dict | None = None) -> bool:
    """TASKS.md in the work tree: every task that lands gets its one row under Done, with ``version`` ('' = none)."""
    import stamps
    import task_list
    path = os.path.join(cwd, task_list.PATH)
    if not os.path.exists(path):
        return False
    try:
        with open(path, encoding="utf-8", newline="") as fh:
            old = fh.read()
    except UnicodeDecodeError:
        raise TrainError(f"{task_list.PATH} is not UTF-8 text – save it as UTF-8", list(tasks)[:1]) from None
    new = task_list.landed(old, tasks, version, stamps._read(cwd, stamps.CHANGELOG), titles)
    if new != old:
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(new)
    return new != old


def _settle_docs(cwd: str, task_side: str = "theirs") -> list[str]:
    """In a merge stopped on conflicts: every conflicted file under DOC_PATHS is settled (TASKS.md by ``settle_tasks``
    before this, row by row) – edits of neighbouring lines both kept, an edit of the same line takes the TASK's words (``task_side``: "theirs"
    when a task is merged into the train, "ours" when main is merged into the first task – git merge-file --ours /
    --theirs; the rest of the other side's edits stay). Returns the conflicted files left (not documents)."""
    left = []
    for f in git("diff", "--name-only", "--diff-filter=U", cwd=cwd).stdout.split():
        if not (f == DOC_PATHS[0] or f.startswith(DOC_PATHS[1])):
            left.append(f)
            continue
        stages = {n: git("show", f":{n}:{f}", cwd=cwd, check=False) for n in (1, 2, 3)}
        if stages[2].returncode or stages[3].returncode:          # deleted on one side (task 0584e): the task's side
            own = stages[3] if task_side == "theirs" else stages[2]
            if own.returncode:                                    # the task deleted it: gone
                git("rm", "-q", "--cached", "--ignore-unmatch", "--", f, cwd=cwd, check=False)
                path = os.path.join(cwd, f)
                if os.path.exists(path):
                    os.remove(path)
            else:                                                 # the task kept / edited it: its words
                with open(os.path.join(cwd, f), "w", encoding="utf-8", newline="") as fh:
                    fh.write(own.stdout)
                git("add", f, cwd=cwd)
            continue
        text = merge_words_of(stages[1].stdout if not stages[1].returncode else "", stages[2].stdout, stages[3].stdout,
                              task_side)
        with open(os.path.join(cwd, f), "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
        git("add", f, cwd=cwd)
    return left


def claude_hint(why: str) -> str:
    """Task 0880a: what a worker sent back for ``CLAUDE.md`` does – its lines have a file of their own now."""
    return CLAUDE_HINT if CLAUDE in why else ""


def _git_path(cwd: str, name: str) -> str:
    return os.path.join(cwd, git("rev-parse", "--git-path", name, cwd=cwd).stdout.strip())


def _unmerged(cwd: str) -> list[str]:
    return git("diff", "--name-only", "--diff-filter=U", cwd=cwd).stdout.split()


MERGE_S = 240                                     # one commit's whole merge may take so long (task 0902), and one file
                                                  # of it shared_lists.FILE_S
BUILD_S = 480                                     # after so long no further task is merged into the train: it waits
IN_TIME = "not merged in time"


def _drop_lock(cwd: str) -> None:
    """The lock file of a git that was stopped half-way, if it is there (a git just ending may take it itself)."""
    try:
        os.remove(_git_path(cwd, "index.lock"))
    except FileNotFoundError:
        pass


def _strangers(cwd: str) -> set[str]:
    """The files of the work tree git does not know (the ignored ones too)."""
    return set(filter(None, git("ls-files", "-z", "--others", cwd=cwd, check=False).stdout.split("\0")))


def git_in_time(*args, cwd: str) -> subprocess.CompletedProcess:
    """``git`` with everything it starts (our merge driver) in a group of its own: when a ``time_limit`` round it rings,
    all of them end, and the lock file git would leave goes."""
    p = subprocess.Popen(["git", "-C", cwd, *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                         encoding="utf-8", errors="replace", start_new_session=True)
    try:
        out, err = p.communicate()
    except BaseException:
        import signal
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except (OSError, AttributeError):
            p.kill()
        p.communicate()
        _drop_lock(cwd)
        raise
    return subprocess.CompletedProcess(p.args, p.returncode, out, err)


def _in_time(left: list[str], slow) -> list[str]:
    """The files left in conflict, the ones whose merge was stopped by the clock first and with a word that says so."""
    return [f"{f} ({IN_TIME})" for f in left if f in slow] + [f for f in left if f not in slow]


def _slow_files(stderr: str) -> set[str]:
    return {ln[len(SLOW):].strip() for ln in stderr.splitlines() if ln.startswith(SLOW)}


def _merge(cwd: str, sha: str, message: str, task_side: str = "theirs", lists=None, tasks=("", "")) -> list[str]:
    """``_merge_once`` within ``MERGE_S`` (task 0902): over it the merge is undone and is a conflict that says so."""
    from shared_lists import TooLong, time_limit
    head, before = git("rev-parse", "HEAD", cwd=cwd).stdout.strip(), lists.copy() if lists else None
    known = _strangers(cwd)
    try:
        with time_limit(MERGE_S, "the merge"):
            return _merge_once(cwd, sha, message, task_side, lists, tasks)
    except TooLong as exc:
        _drop_lock(cwd)
        git("merge", "--abort", cwd=cwd, check=False)
        git("reset", "-q", "--hard", head, cwd=cwd)
        for f in _strangers(cwd) - known:                        # written before git was stopped: reset does not know it
            try:
                os.remove(os.path.join(cwd, f))
            except OSError:
                pass
        if lists:
            lists.back_to(before)
        return [f"{exc} ({IN_TIME})"]


def _merge_once(cwd: str, sha: str, message: str, task_side: str, lists, tasks) -> list[str]:
    """Merge ``sha`` into the worktree's HEAD (counts driver, counts summed again); [] = merged and committed, else the
    files left in conflict (the merge is undone). ``task_side``: which side's words a task-list row takes. ``lists``
    (task 0792, ``shared_lists.Expected``): the lists every task writes again are settled there – also when git called
    the merge clean; ``tasks`` = whose rows (HEAD's, ``sha``'s) are new."""
    head = git("rev-parse", "HEAD", cwd=cwd).stdout.strip()
    if git("merge-base", "--is-ancestor", sha, head, cwd=cwd, check=False).returncode == 0:
        if lists:
            lists.own(sha, head, tasks[0])
        return []                                                  # nothing new (main already in a task's commit)
    base = git("merge-base", head, sha, cwd=cwd).stdout.strip()
    if lists:
        from shared_lists import bases
    r = git_in_time("merge", "--no-ff", "--no-edit", "-m", message, sha, cwd=cwd)
    if r.returncode and not os.path.exists(_git_path(cwd, "MERGE_HEAD")):     # git gave up: no conflict, nobody's fault
        git("reset", "-q", "--hard", head, cwd=cwd, check=False)
        raise Later(f"git could not merge {sha[:8]} at all: {(r.stderr or r.stdout).strip()[-300:]}")
    before = lists.copy() if lists else None
    clash = lists.add(bases(cwd, head, sha), head, sha, task=tasks[1], ours_task=tasks[0]) if lists else []
    gone = settle_tasks(cwd, head, sha, task_side)
    left = _settle_docs(cwd, task_side) if r.returncode and not gone else []
    left += gone
    left += [f for f in clash if f not in left]
    if left or _unmerged(cwd):
        git("merge", "--abort", cwd=cwd, check=False)
        git("reset", "-q", "--hard", head, cwd=cwd)              # git called it clean, a list did not
        if lists:
            lists.back_to(before)
        slow = _slow_files(r.stderr) | (lists.slow if lists else set())
        return _in_time(left, slow) or ["(git named none)"]
    if r.returncode:
        git("commit", "-q", "--no-edit", "-m", message, cwd=cwd)
    elif git("diff", "--cached", "--quiet", cwd=cwd, check=False).returncode:
        git("commit", "-q", "--amend", "--no-edit", cwd=cwd)
    if recount(cwd, base, head, sha):
        git("commit", "-q", "-a", "--amend", "--no-edit", cwd=cwd)
    return []


def _versioned(cwd: str, main_ref: str) -> bool:
    """Does the merged batch need a version? Any changes/ fragment, "next" stamp or changed test tour set."""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import stamps
    if stamps.fragment_files(cwd) or stamps.next_problems(cwd):
        return True
    try:
        import tour_versions
        rec = tour_versions.read_record(stamps.show(main_ref, tour_versions.RECORD, cwd))
        cur = tour_versions.current(cwd)
    except Exception:                                  # a tree without the tour (the tests' small repos)
        return False
    return any(sid not in rec or rec[sid].get("fp") != f["fp"] for sid, f in cur.items())


class TrainError(ValueError):
    """The batch could not be written. ``tasks``: the tasks it names (their own file or fragment), else []. ``lists``
    (task 0912): {listed file: its problem lines} when it was the lists every task writes again; ``riders``: the merged."""

    def __init__(self, why: str, tasks=(), lists=None, riders=()):
        super().__init__(why)
        self.tasks, self.lists, self.riders = list(tasks), lists or {}, list(riders)


class Later(Exception):
    """GitHub or git could not be asked just now: try at the next step, send nobody back for it."""


class GoOn(Exception):
    """The task that kept a train from being written is sent back (task 0912): read main again, build with the others."""


class Moved(Exception):
    """main moved so that what this step worked out no longer holds (task 0835j): read everything again, start over."""


def _named(text: str, tasks) -> list[str]:
    """The tasks whose own changes/<task>.md a message names."""
    return [t for t in tasks if f"changes/{t}.md" in text or f"{t}.md:" in text]


def fragment_problem(env, sha: str, task: str) -> str:
    """'' or why the task's changes/<task>.md in commit ``sha`` cannot be turned into What's new (stamps.read_fragment
    – the land step would stop on it)."""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import stamps
    r = git("show", f"{sha}:{stamps.CHANGES}/{task}.md", cwd=env.cwd, check=False)
    if r.returncode:
        return ""
    try:
        stamps.read_fragment(r.stdout)
    except ValueError as exc:
        return f"its changes/{task}.md cannot be read: {exc}"
    return ""


def _titles(cwd: str, tasks) -> dict[str, str]:
    """{task: the first line of its changes/<task>.md} – for a task with no row in TASKS.md."""
    import stamps
    out = {}
    for t in tasks:
        try:
            out[t] = "**" + stamps._read(cwd, f"{stamps.CHANGES}/{t}.md").splitlines()[0].lstrip("# ").strip() + "**"
        except (OSError, IndexError):
            pass
    return out


def conflict_words(who: str, files: list[str]) -> str:
    """"a conflict with main in a.py, b.py" – or, when the clock stopped it, that."""
    slow = [f.removesuffix(f" ({IN_TIME})") for f in files if f.endswith(f" ({IN_TIME})")]
    real = [f for f in files if not f.endswith(f" ({IN_TIME})")]
    if slow:
        import shared_lists
        return (f"its merge with {who} did not end in time in {', '.join(slow[:3])} (limit: {shared_lists.FILE_S:.0f} s a "
                f"file, {MERGE_S} s in all) and was stopped"
                + (f"; a conflict with {who} in {', '.join(real[:3])}" if real else ""))
    return f"a conflict with {who} in " + ", ".join(files[:3])


def _conflicts_with(cwd: str, main: str, sha: str) -> list[str] | None:
    """The files in which ``sha`` conflicts with ``main`` alone (what the lists and the task list settle left out);
    [] = none, None = git could not say."""
    import shared_lists
    try:
        with shared_lists.time_limit(MERGE_S, "the merge"):
            r = git_in_time("merge-tree", "--write-tree", "--name-only", "--no-messages", main, sha, cwd=cwd)
            if r.returncode not in (0, 1):
                return None
            files = [f for f in r.stdout.splitlines()[1:] if f.strip()] if r.returncode else []
            fork = shared_lists.bases(cwd, main, sha)
            files = [f for f in files if not shared_lists.can_settle(cwd, fork, main, sha, f)]
            return _in_time([f for f in files if not _doc_only([f])], _slow_files(r.stderr))
    except shared_lists.TooLong as exc:
        return [f"{exc} ({IN_TIME})"]


# ------------------------------------------------ task 0912: a train that could not be written – which rider is it?
# On 26 Dec 2026 0854c's step dump stopped the train twice; the message named nobody, so six became three became one, and
# the limit of one stayed for the next train although 0854c had gone. The question is 0902's, and so is the judgement
# (``train_search.verdict``): main alone, then main + each rider alone – here, in the step itself (no test to run on
# GitHub), and only the listed files that failed: some seconds a rider.

LISTS = "the lists every task writes again"
UNWRITTEN = "could not be written"                # in the log line that sets a limit for this reason (``limit_unwritten``)
RED_BEFORE = "(a red run had set a limit already)"
WHO_S = 300                                       # so long the search may take ...
STEP_S = 720                                      # ... and no longer than until the step is this old
FEWER_S = 1200                                    # a step older than this builds no smaller train any more (task 1004)
GO_ON_S = 540                                     # a step older than this leaves the train of the others to the next one


def _alone(cwd: str, main: str, task: str, sha: str, about: dict) -> dict | None:
    """What is wrong with the listed files ``about`` in ``main`` + this one task (``task`` '' = main alone), in the work
    tree ``cwd``. None = not known (it does not merge). A fault counts when it shows twice (0902's rule: nobody goes back
    on one failure – a command may stop once)."""
    import shared_lists
    _drop_lock(cwd)
    git("reset", "-q", "--hard", cwd=cwd)
    git("checkout", "-q", "--detach", sha or main, cwd=cwd)
    lists = shared_lists.Expected(cwd)
    if task and _merge(cwd, main, f"Search: main into task {task}", task_side="ours", lists=lists, tasks=(task, "")):
        return None
    got = lists.alone(about)
    bad = {p: about[p] for p, lines in got.items() if lines}
    return {**got, **lists.alone(bad)} if bad else got


def who_unwritten(env, main_sha: str, exc: TrainError, entries: list[dict], cwd: str, log) -> dict | None:
    """The riders that alone make the lists fail as the train's did: ``train_search.verdict`` with ``guilty`` = {task:
    [(file, words)]}, + ``late`` = its time was over before every rider was tried, ``main`` = what main alone answered.
    None = not searched (the numbers, not the lists; no time left; it broke)."""
    import shared_lists
    import train_search
    batch = [e for e in entries if e["task"] in exc.riders]
    left = min(WHO_S, STEP_S - env.age())
    if not exc.lists or not batch or left < 5:
        return None
    answers, late, t0 = {}, False, time.monotonic()

    def answer(who, sha):
        got = _alone(cwd, main_sha, who if sha else "", sha, exc.lists)
        if got is not None:
            answers[who] = {p: ["red" if bad else "green", "; ".join(bad[:2])
                                + (f" (and {len(bad) - 2} more)" if len(bad) > 2 else "")] for p, bad in got.items()}
    try:
        with shared_lists.time_limit(left, "the search"):
            answer(train_search.MAIN, "")
            if all(s == "green" for s, _ in answers[train_search.MAIN].values()):
                for e in batch:
                    if len(batch) == 1:                      # it rode alone: that was its answer
                        answers[e["task"]] = {p: ["red", "; ".join(bad[:2])] for p, bad in exc.lists.items()}
                    else:
                        answer(e["task"], e.get("head") or e["sha"])
    except shared_lists.TooLong:
        late = True
    except Exception as err:                                 # never worse than without the search
        log(f"Who it is could not be looked for ({str(err)[:300]}).")
        return None
    names = [e["task"] for e in batch]
    out = dict(train_search.verdict(names, list(exc.lists), answers), late=late)
    reds = {t: [(p, w) for p, (s_, w) in answers.get(t, {}).items() if s_ == "red" and p not in out["on_main"]] for t in names}
    if not out["on_main"] and not late and all(reds.values()) and len({str(x) for x in reds.values()}) == len(names):
        out["guilty"] = dict.fromkeys(names)                 # every one of them, each with a fault of its own
    out["guilty"] = {t: reds[t] for t in out["guilty"]}
    out["main"] = "; ".join(f"{p}: {w}" for p, (s_, w) in answers.get(train_search.MAIN, {}).items() if s_ == "red")
    log(f"Each alone with main ({time.monotonic() - t0:.0f} s): " + ", ".join(
        f"{w} {'cannot be written' if any(s == 'red' for s, _ in a.values()) else 'can be written'}"
        for w, a in answers.items()) + (" – then its time was over" if late else ""))
    return out


def quoted(text: str, most: int = 700) -> str:
    """Words of a list or a test in the log: marked, so nobody reads them as the train's own (``red_history``)."""
    text = " ".join(text.replace("«", '"').replace("»", '"').split())
    return "«" + (text if len(text) <= most else text[:most - 1] + "…") + "»"


def back_words(faults: list[tuple[str, str]]) -> str:
    """Why a task goes back that alone makes a list (or more) fail, and what to do."""
    import shared_lists
    said = "; ".join(f"{p} {UNWRITTEN} {quoted(w)}" for p, w in faults)
    again = " and ".join("~/venv/bin/python " + " ".join(shared_lists.BY_PATH[p].command) for p, _ in faults
                         if shared_lists.BY_PATH[p].command)
    return (f"with this task alone on main {said} – merge main into your branch"
            + (f", write the list again ({again})" if again else "") + ", push, wait for green, queue again")


def limit_unwritten(log: list[str]) -> bool:
    """Does the limit of the next train come from a train that could not be written (task 0912), not from a red run? Said
    by the last log line that sets one – no word of its own in the file, as for ``_any_tasks_mark``. A red run's limit that
    an unwritten train made smaller is still the red run's."""
    for ln in reversed(log):
        ln = "" if " sent back: " in ln else re.sub("«.*»", "", ln)
        if re.search(r"\bat most \d+\b", ln):
            return f") {UNWRITTEN}" in ln and RED_BEFORE not in ln
    return False


def build(main: str, entries: list[dict], version_of, today, cwd: str, trailer: str = "") -> dict:
    """Merge the entries' green commits with ``main`` in the worktree ``cwd`` (detached). The first task that merges
    with main is the base (so a train of one is shaped exactly like ``stamps.py --land``: G, main merged in, the
    numbers – a catch-up for the precheck); every next task is merged into it. A task that conflicts outside the task
    list is handed back. Then ONE version for all (``version_of()`` is asked only when the batch needs one) written by
    ``stamps.stamp`` – version lines, "next" stamps, tour sets, CHANGELOG from every fragment. One commit.
    A task that conflicts only with a fellow passenger (not with main) is not sent back: that task is not on main yet,
    so merging main helps nothing – it waits again at the front (``wait``) and meets only main on a later train (task
    0584e). -> {merged, back: {task: why}, wait: {task: why}, head, version ('' = none), message}."""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import shared_lists
    import stamps
    install_driver(cwd)
    lists = shared_lists.Expected(cwd)           # task 0792: the lists every task writes again
    merged, back, wait = [], {}, {}
    started, t0 = False, time.monotonic()
    for e in entries:
        if time.monotonic() - t0 > BUILD_S:
            wait[e["task"]] = "the merges before it took too long"
            continue
        sha = e.get("head") or e["sha"]          # the branch's head: the green commit plus its report push, if any
        if not started:
            git("checkout", "-q", "--detach", sha, cwd=cwd)
            left = _merge(cwd, main, f"Train: main into task {e['task']} ({e['branch']})", task_side="ours",
                          lists=lists, tasks=(e["task"], ""))
            if left:
                back[e["task"]] = conflict_words("main", left)
                continue
            started = True
        else:
            left = _merge(cwd, sha, f"Train: task {e['task']} ({e['branch']})", lists=lists, tasks=("", e["task"]))
            if left:
                # with main alone it merges? Then the conflict is with a passenger: it waits, it is not sent back
                alone = _conflicts_with(cwd, main, sha)
                if alone == []:
                    wait[e["task"]] = (conflict_words("task(s) " + ", ".join(merged), left) + ", which are not on main yet")
                else:
                    back[e["task"]] = conflict_words("main", alone or left)
                continue
        merged.append(e["task"])
    if not merged:
        return {"merged": [], "back": back, "wait": wait, "head": "", "version": "", "message": "",
                "settled": lists.settled}
    # where the tasks first left main: a number a branch guessed (or a claim it lost) above that is moved to the new
    # version, as stamps.py --land does with its own fork point – the oldest fork of the batch covers every task's
    forks = [stamps.fork_version(e.get("head") or e["sha"], main, cwd) for e in entries if e["task"] in merged]
    since_v = min(forks, key=stamps.vtuple)
    titles = _titles(cwd, merged)
    version = version_of() if _versioned(cwd, main) else ""
    landed = None
    if version:
        log_now = stamps._read(cwd, stamps.CHANGELOG)
        if not stamps.fragment_files(cwd) and not stamps.own_headings(log_now, stamps.show(main, stamps.CHANGELOG, cwd)):
            raise TrainError(f"a version without What's new (no changes/ file in tasks {', '.join(merged)}: a test "
                             "tour set or a \"next\" stamp changed) – queue that task with its changes/<task>.md",
                             [e["task"] for e in entries if e["task"] in merged and e.get("no_version")])
        try:
            landed = stamps.stamp(cwd, version, since_v=since_v, main_ref=main, today=today, cwd=cwd)
        except ValueError as exc:
            raise TrainError(f"the numbers could not be written: {exc}", _named(str(exc), merged)) from None
        bad = stamps.written_problems(cwd)
        if bad:
            git("checkout", "--", ".", cwd=cwd, check=False)
            raise TrainError("the numbers would leave: " + "; ".join(bad[:5]), _named(" ".join(bad), merged))
    bad = [(x, "") for x in lists.write_again()] or lists.problems()       # after the numbers: they stand in them too
    if bad:
        git("checkout", "--", ".", cwd=cwd, check=False)
        about = {}
        for x, _ in bad:                                                   # "<listed file>: …" / "<listed file> could not …"
            path = next(p for p in shared_lists.BY_PATH if x.startswith((p + ":", p + " ")))
            about.setdefault(path, []).append(x[len(path):].removeprefix(":").strip())
        raise TrainError(f"{LISTS}: " + "; ".join(x for x, _ in bad[:5])
                         + (f" (and {len(bad) - 5} more)" if len(bad) > 5 else ""),
                         sorted({t for _, t in bad if t in merged}), about, merged)
    landed_rows(cwd, merged, version, titles)
    git("add", "-u", "--", ".", cwd=cwd)
    tasks = ", ".join(merged)
    if version:
        msg = (f"Train {version}: tasks {tasks} (tools/merge_train.py)\n\n{landed.stamps} stamps, tour sets "
               f"{', '.join(landed.sets) or 'none'}, CHANGELOG {landed.changelog}")
    else:
        msg = (f"Train, no version: tasks {tasks} (tools/merge_train.py) [full run]\n\nNo What's new in these tasks: "
               "no version; [full run] so the run proves the tree")
    if trailer:
        msg += "\n\n" + trailer
    git("commit", "-q", "--allow-empty", "-m", msg, cwd=cwd)
    head = git("rev-parse", "HEAD", cwd=cwd).stdout.strip()
    return {"merged": merged, "back": back, "wait": wait, "head": head, "version": version, "message": msg,
            "settled": lists.settled}


# ------------------------------------------------------------------------------------------- after a red train

UNREAD = "(log not available"                     # what ci_status._log and failed_logs put where a log should be

def failing_names(log: str) -> set[str]:
    """The test files and real-app tests a failed job's log names: pytest's FAILED / ERROR lines, the real-app summary
    ("== <title>: FAIL"), tracebacks into the app's files."""
    out = set()
    for m in re.finditer(r"(?m)^(?:\S+\s+)?(?:FAILED|ERROR) (tests/[\w/.-]+\.py)", log):
        out.add(m.group(1))
    for m in re.finditer(r"(?m)== (.+?): FAIL\b", log):
        out.add("realapp:" + m.group(1).strip())
    for m in re.finditer(r'File "[^"]*?((?:fresing_render|tools|tests)/[\w/.-]+\.py)"', log):
        out.add(m.group(1))
    return out


def unnamed(log: str) -> str:
    """Why ``failing_names`` found nothing: the logs name no test, or they could not be read (task 0792: on 22 Dec 2026
    two red trains said "no test named" although the log, read elsewhere, named it)."""
    return "its logs could not be read" if UNREAD in log else "no test named in the logs"


SHOWN = 5                                         # failing tests a log line names
MORE_TESTS = "more failing tests"


def _items(failing: set[str], log: str) -> list[str]:
    """The failing tests one by one: a test file as the tests in it that failed (task 0823), else as the file; of the PC
    check and the test tour (run in pieces) the lines that failed (task 0835j)."""
    out = []
    for f in sorted(failing):
        ids = sorted(set(re.findall(rf"(?:FAILED|ERROR) ({re.escape(f)}::[^\s\[]+)", log)))
        if f in LINE_TESTS:
            ids = [f"{f}:{x}" for x in sorted(set(re.findall(r"(?m)^(?:NEW )?\[FAIL\] ([\w.]+) ", log)
                                                   + [x for ln in re.findall(r"(?m)^== .+?: FAIL - .*$", log)
                                                      for x in re.findall(r"; ([a-z]\w*\.[\w.]+): ", ln)]
                                                   + [x for part in re.findall(r"are not in the report: ([\w., ]+)", log)
                                                      for x in re.findall(r"[a-z]\w*\.[\w.]*\w", part)]))]
        out += ids or [f]
    return out


def shown(failing: set[str], log: str) -> str:
    """The failing tests (first: ``judge`` reads them back from the log line), the other files a traceback names and the
    stopped pieces, as "Left the train" names them."""
    tests = failing_tests(failing, log)
    names = tests[:SHOWN] + [f"{len(tests) - SHOWN} {MORE_TESTS}"] * (len(tests) > SHOWN)
    names += [x for x in _items(failing, log) if x not in tests][:max(0, SHOWN - len(tests))]
    stopped = [stop_words(p) for p in stopped_pieces(log)]
    more = [f"{len(stopped) - 3} more pieces stopped"] if len(stopped) > 3 else []
    github = github_words(log)
    if github and only_github(log):
        return github
    return ", ".join(names + stopped[:3] + more or [unnamed(log)]) + (f", {github}" if github else "")


# ------------------------------------------------------- task 0835j: a piece GitHub stopped at its time limit
# Its job ends "cancelled" (or "timed_out"), not "failure"; no test failed in it. ``Env.failed_logs`` puts one line per
# stopped piece in the text the train reads; the piece's own FAILED lines, when it got that far, count as always.

STOPPED = "== STOPPED "
LINE_TESTS = ("realapp:pccheck", "realapp:pccheckheavy", "realapp:tour")      # one key, many lines
#: tools/ci_shard.py (task 0791) prints every thread's place 90 s before the limit – not a fault: it names no culprit
DUMP = re.compile(r"(?ms)^[^\n]*Timeout \(\d+:\d\d:\d\d.*?(?=^[^\n]*(?:={5,} |\[ *\d+%\]|\d+ (?:passed|failed)|FAILED |ERROR "
                  r"|PYTEST_FILE_SECS)|\Z)")


def without_dump(log: str) -> str:
    return DUMP.sub("", log)


def stood_in(log: str) -> list[str]:
    """Where a stopped piece was: the test files its threads' places name, else the real-app test begun and not ended."""
    found = {m for d in DUMP.findall(log) for m in re.findall(r"tests/test_\w+\.py", d)}
    if found:
        return sorted(found)[:3]
    begun = ""
    for title in re.findall(r"(?m)^== (.+?)\s*$", log):
        done = re.search(r": (?:PASS|FAIL|OUT OF TIME)\b", title)
        begun = "" if done or title.startswith(("installing ", "installed ")) else title
    return ["realapp:" + _realapp_key(begun)] if begun else []


def stop_line(job: str, minutes: str, tests, before: bool) -> str:
    return STOPPED + " | ".join([job, minutes, " ".join(tests), "before" if before else ""])


def stopped_pieces(log: str) -> list[dict]:
    """The stopped pieces in ``Env.failed_logs``' text: [{job, minutes, tests, before}] – ``before``: this piece was
    stopped in an earlier attempt of the run too."""
    out = []
    for ln in log.splitlines():
        if ln.startswith(STOPPED):
            job, minutes, tests, before = (ln[len(STOPPED):].split(" | ") + ["", "", ""])[:4]
            out.append({"job": job, "minutes": minutes, "tests": tests.split(), "before": before == "before"})
    return out


def stop_words(p: dict) -> str:
    return (f"{p['job']} stopped" + (f" at its {p['minutes']} minutes" if p["minutes"] else " before its end")
            + (" twice" if p["before"] else "") + (" in " + " + ".join(p["tests"]) if p["tests"] else ""))


# --------------------------------------------------------------- task 0956: GitHub's own trouble, never a task's
# 28 – 29 Dec 2026: ~26 full runs at once. Checkouts hung, Windows pieces waited in vain for an installer whose build job
# had no machine. ``Env.failed_logs`` puts one line per such piece in the text instead of its log: it names no test, it
# blames nobody, and its piece is run again (up to GITHUB_RERUNS times when nothing else is red).

GITHUB = "== GITHUB "
GITHUB_RERUNS = 3
GITHUB_TRAINS = 3                                 # so many trains in a row red by GitHub alone: no new one until a person says so
STOPPED_TRAINS = 3                                # the same for pieces that ran out of time (task 1022)
GITHUB_SAYS = "GitHub, not the task"
HUNG, NO_ZIP = "checkout hung", "waited in vain for the installer"
NO_MACHINE_S = 600                                # a build job that waited this long for its machine really had none
HUNG_S = 100                                      # a checkout cut off after less was not hanging (a run cancelled early)
TIMED_OUT = re.compile(r"The action '([^'\n]*)' has timed out after (\d+) minutes")      # a step's own timeout-minutes


def out_of_time(log: str) -> list[str]:
    """What a piece that did the rest of others had no time for either (tools/ci_rest.py): the machine, not a test."""
    names = list(dict.fromkeys(re.findall(r"(?m)^(?:\S+Z )?OUT OF TIME (\S+)", log)))
    return [n if n.startswith("tests/") else "realapp:" + n.split("#")[0] for n in names]


def step_limit(log: str) -> str:
    """The minutes of the step whose own time limit ended a job ('' = none; a checkout tried again does not count)."""
    over = [m for m in TIMED_OUT.findall(log) if "checkout" not in m[0].lower()]
    return over[-1][1] if over else ""


def _took(step: dict) -> float:
    import datetime as dt
    try:
        a, b = (dt.datetime.fromisoformat(step[k].replace("Z", "+00:00")) for k in ("started_at", "completed_at"))
        return (b - a).total_seconds()
    except (KeyError, AttributeError, ValueError, TypeError):
        return 0.0


def checkout_hung(job: dict) -> bool:
    """The job ended in a checkout that hung: the third try too, or (a run before task 0956) the job's time ran out in it.
    One that fails within seconds is no slow GitHub (a file name Windows cannot write, a full disk): red like any other."""
    for st in job.get("steps") or []:
        name = (st.get("name") or "").lower()
        if "checkout" in name and not name.startswith("post") and (
                st.get("conclusion") in ("failure", "cancelled") and _took(st) >= HUNG_S):
            return True
    return False


def no_zip(job: dict, notes: list, jobs: list[dict]) -> bool:
    """A Windows piece that waited in vain for the installer, and not by the build's own fault: the build job got no
    machine, hung in its checkout, or was green in the end (the old wait gave up before it had begun)."""
    said = " ".join(a.get("message") or "" for a in notes if a.get("title") == "Build")
    if not said or not job["name"].startswith("Windows - install"):
        return False
    build = next((j for j in jobs if j["name"].startswith("Build the Windows")), None)
    if not build:                                     # renamed, or never planned: a fault of the workflow
        return False
    if "got no machine from GitHub" in said:          # held against what GitHub says of the build job itself
        return build.get("status") == "queued" or _took(dict(started_at=build.get("created_at"),
                                                            completed_at=build.get("started_at"))) >= NO_MACHINE_S
    return (checkout_hung(build) or "did not finish within" in said and build.get("conclusion") == "success")


def github_pieces(log: str) -> list[tuple[str, str]]:
    """GitHub's own failures in ``Env.failed_logs``' text: [(job, HUNG | NO_ZIP)]."""
    return [tuple((ln[len(GITHUB):].split(" | ") + [""])[:2]) for ln in log.splitlines() if ln.startswith(GITHUB)]


def github_words(log: str) -> str:
    """"GitHub, not the task: 6 pieces waited in vain for the installer", '' when there are none. (Without " stopped ",
    which ``red_history`` reads, and without brackets.)"""
    by: dict[str, list[str]] = {}
    for job, why in github_pieces(log):
        by.setdefault(why, []).append(job.split(":")[0].split(" (")[0])
    return f"{GITHUB_SAYS}: " + " and ".join(
        (f"{jobs[0]} {why}" if len(jobs) == 1 else f"{len(jobs)} pieces {why}") for why, jobs in by.items()) if by else ""


def only_github(log: str) -> bool:
    """Nothing else is red: no failing test, no piece stopped, no other job that failed."""
    return bool(github_pieces(log)) and not any(ln.strip() and not ln.startswith(GITHUB) for ln in log.splitlines())


def only_stopped(log: str) -> bool:
    """Nothing but pieces that ran out of time (and GitHub's own trouble) is red. Task 1022: a failed job that names no
    test – a PC-check line on Windows, the build, a log nobody can read – beside a slow piece is still a failure."""
    return bool(stopped_pieces(log)) and not any(ln.strip() and not ln.startswith((GITHUB, STOPPED)) for ln in log.splitlines())


def noted(job: str, notes: list) -> str:
    """Task 0823: a failed job's annotations as the lines ``failing_names`` reads, for a log that cannot be read:
    pytest's "Failing test <module>" (tools/ci_pytest_summary.py) and a real-app job's "<test's title>"
    (tools/ci_real_app.py). '' = they name no test."""
    out = []
    for a in notes:
        title, message = a.get("title") or "", a.get("message") or ""
        if a.get("annotation_level") != "failure" or not title:
            continue
        if title.startswith("Failing test"):
            m = re.search(r"tests(?:\.[a-z0-9_]+)+", f"{title} {message}")
            if m:
                test = re.match(r"(\w+)::", message)
                out.append(f"FAILED {m.group(0).replace('.', '/')}.py" + (f"::{test.group(1)}" if test else ""))
        elif job.startswith("Linux - real app"):
            out.append(f"== {title}: FAIL")
    return "\n".join(out)


def _realapp_key(title: str) -> str:
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    try:
        import ci_real_app
        t = title.split(" – piece")[0].strip()
        for k, v in ci_real_app.TESTS.items():
            if k == t or (v[0] and (v[0] == t or v[0].startswith(t))):
                return k
    except Exception:
        pass
    return title


def tests_of(files: set[str], plan=None) -> set[str]:
    """The test files and real-app keys a lane run of these changed files picks (``ci_groups.lane_plan``) – the tests
    that can show this task's fault. ``{"*"}`` when the files are shared (a lane run would be full)."""
    if plan is None:
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import ci_groups
        plan = ci_groups.lane_plan(sorted(files))
    if plan.get("full"):
        return {"*"}
    out = set()
    for m in plan.get("pytest", []) + plan.get("demo", []):
        out |= set(m.get("files", "").split())
    for m in plan.get("realapp", []):
        out |= {"realapp:" + k for k in m.get("tests", "").split(",") if k}
    return out | {f for f in files if f.startswith("tests/")}


def after_red(batch: list[str], failing: set[str], tests: dict[str, set[str]], changed: dict[str, set[str]]) -> dict:
    """A red train after its re-runs. ``failing`` = failing_names() of its failed jobs (real-app titles turned into
    keys); ``tests[task]`` = tests_of(its changed files); ``changed[task]`` = its own changed files. A task is named
    when a failing test is one its lane run picks, or when a traceback runs through a file it changed. Named, but not
    all: those go back, the rest ride again. None or all named: a train of one goes back, else the next takes half.
    -> {back: [...], again: [...], hold: int | None}"""
    named = []
    for t in batch:
        picks = tests.get(t, set())
        if (failing & picks) or (failing & changed.get(t, set())):
            named.append(t)
    named_specific = [t for t in named if "*" not in tests.get(t, set())]
    if named_specific and len(named_specific) < len(batch):
        return {"back": named_specific, "again": [t for t in batch if t not in named_specific], "hold": None}
    if len(batch) == 1:
        return {"back": list(batch), "again": [], "hold": None}
    return {"back": [], "again": list(batch), "hold": max(1, len(batch) // 2)}


def only_flaky(failing: set[str]) -> bool:
    keys = {f.split(":", 1)[1] if f.startswith("realapp:") else f for f in failing}
    tests = {k for k in keys if not k.startswith(("fresing_render/", "tools/"))}
    return bool(tests) and all(k in FLAKY for k in tests)


# task 0835j: is it the tasks at all? On the evening of 22 Dec a test that failed at random (crashstart, 0832) turned
# train after train red, and each time the tasks that happened to ride were sent away, green and finished. The log in
# tasks/TRAIN.md ("Left the train") is the memory: every red train's line names its tasks and its failing tests. No new
# kind of line in the file: a session's older --queue writes the whole file again and drops what it does not know.

LOOKS = "looks like main or the test, not the tasks"
GOES_ON = "the train goes on"                     # main green again / a mark taken off
RED_LINE = re.compile(rf"\btrain (?:\d+\.\d+\.\d+|no version) \(tasks (?P<tasks>{TASK_NO}(?:, {TASK_NO})*)\) red in run "
                      r"(?P<run>\d+) \((?P<names>.*?)\)(?= – |, no single|: |$)")


def red_words(t: dict, run_id, names: str) -> str:
    """The part of a log line ``red_history`` reads again."""
    return f"train {t['version']} (tasks {', '.join(t['tasks'])}) red in run {run_id} ({names})"


def red_history(log: list[str]) -> tuple[list[dict], int]:
    """"Left the train" -> (the red trains, oldest first: {run, tasks, tests, more: tests beyond the named ones, stuck:
    where its stopped pieces were, looks, github: red by GitHub alone, at}, the place of the last line that says a train landed or the train goes on;
    -1 = none)."""
    reds, passed = {}, -1
    for i, ln in enumerate(log):
        ln = re.sub("«.*»", "", ln)                             # a test's own words
        if " landed on main" in ln or GOES_ON in ln:
            passed = i
        m = RED_LINE.search(ln)
        if m:
            items = m.group("names").split(", ")
            r = reds.setdefault(m.group("run"), {"run": m.group("run"), "tasks": set(m.group("tasks").split(", ")),
                                                 "tests": set(), "more": False, "stuck": set(), "looks": False,
                                                 "github": m.group("names").startswith(GITHUB_SAYS), "at": i})
            stops = [x for x in items if " stopped " in x]
            r["tests"] |= {x for x in items if x.startswith(("tests/", "realapp:")) and x not in stops}
            r["more"] |= any(x.endswith(MORE_TESTS) for x in items)
            for x in stops:
                job, _, where = x.partition(" stopped ")
                r["stuck"] |= set(where.partition(" in ")[2].split(" + ")) - {""} or {job}
            r["looks"] |= LOOKS in ln
    return list(reds.values()), passed


def _same_test(a: str, b: str) -> bool:
    """One test, or – where a log named only its file – one file."""
    return a == b or ("::" not in a or "::" not in b) and a.split("::")[0] == b.split("::")[0]


def failing_tests(failing: set[str], log: str) -> list[str]:
    """The tests that failed (test file::test, real-app keys), without the files a traceback only runs through."""
    items = [x for x in _items(failing, log) if x.startswith(("tests/", "realapp:"))]
    said = [x for x in items if "::" in x or x.startswith("realapp:")
            or re.search(rf"(?:FAILED|ERROR) {re.escape(x)}(?!:)", log)]
    return said or items


def _failed_with(r: dict, x: str, mine: list[str]) -> bool:
    """Did test ``x`` fail on the red train ``r``? Its line names only the first ``SHOWN``: with more than those, the
    others count when most of the named ones failed now too (one fault on main often breaks dozens of tests)."""
    if any(_same_test(x, y) for y in r["tests"]):
        return True
    return r["more"] and 2 * sum(any(_same_test(m, y) for m in mine) for y in r["tests"]) > len(r["tests"])


def _whatever_rides(batch: list[str], same: list[dict]) -> bool:
    """It happened on ``same`` too, and no task was on board every time."""
    return bool(same) and not set(batch).intersection(*(r["tasks"] for r in same))


def judge(batch: list[str], failing: set[str], log: str, tests: dict, changed: dict, history: list[str],
          run_id="", on_main=(), by_chance=()) -> dict:
    """A red train after its re-runs: ``after_red`` – but first: are the tasks to blame at all (task 0835j)?
    ``history`` = the lines under "Left the train".

    A test that failed (or that a piece was stopped in, twice) on trains with no task in common: main or the test. The
    tasks wait again in front, once. It happens with them again: when trains with no task in common failed on it since
    the last train landed (or the train went on), main itself is broken – ``stop``: no new train until main has new code
    or a person says so; else the test can pass – the tasks are judged as always.

    Only pieces that ran out of time (task 1022): nobody goes back and the train is not halved, whoever rides and wherever
    the pieces stood – the machine was slow; a test that hangs is a failing test, by its name (tools/ci_rest.py). They
    wait again in front, together. ``STOPPED_TRAINS`` such trains in a row, every piece run three times on each: no slow
    machine any more. Always in the same test, with the same task on board (it breaks the machine itself): ``after_red``;
    else ``stop``, a person looks at it.

    ``on_main`` (task 0902): the tests a search saw fail on main without any rider – they count as a test that fails
    whatever rides. With the same tasks again: no new train, main first – nobody goes back for it. ``by_chance``: the
    tests of a train of ONE that pass with that task alone: it waits again in front, once.
    -> {back, again, hold, looks: [tests], others: [tasks of the other trains], stop: bool}"""
    out = {"back": [], "again": list(batch), "hold": None, "looks": [], "others": [], "stop": False}
    reds, passed = red_history(history)
    if only_github(log):                              # task 0956: nobody is to blame, whoever rides – but not for ever
        before = [r for r in reds if r["github"] and r["at"] > passed and r["run"] != str(run_id)]
        return dict(out, stop=len(before) + 1 >= GITHUB_TRAINS)
    reds = [r for r in reds if r["run"] != str(run_id)]
    if only_stopped(log):
        stopped = stopped_pieces(log)
        before = [r for r in reds if r["stuck"] and not r["tests"] and r["at"] > passed]
        if len(before) + 1 < STOPPED_TRAINS:
            return out
        place = {x for p in stopped for x in p["tests"]}.intersection(*(r["stuck"] for r in before))
        if place and set(batch).intersection(*(r["tasks"] for r in before)):
            return dict(out, **after_red(batch, place, tests, changed))
        return dict(out, stop=True)
    mine = failing_tests(failing, log)
    same = {x: [r for r in reds if _failed_with(r, x, mine)] for x in mine}
    suspects = [x for x in mine if _whatever_rides(batch, same[x]) or x in on_main or x in by_chance]
    stop = False
    if any(r["looks"] and r["tasks"] & set(batch) for x in suspects for r in same[x]):       # they had their second try
        suspects = [x for x in suspects if x in on_main
                    or _whatever_rides(batch, [r for r in same[x] if r["at"] > passed])]
        stop = bool(suspects)
    if suspects:
        others = sorted({t for x in suspects for r in same[x] for t in r["tasks"]} - set(batch))
        out = dict(out, looks=suspects, others=others)
        if len(suspects) == len(mine):
            return dict(out, stop=stop)
        rest = {x.split("::")[0] for x in mine if x not in suspects}       # other tests failed too: judged by themselves
        rest = {":".join(x.split(":")[:2]) if x.startswith("realapp:") else x for x in rest}
        return dict(out, **after_red(batch, rest, tests, changed))
    return dict(out, **after_red(batch, failing, tests, changed))


# ---------------------------------------------------------------------------------- GitHub and git, for the step

class Env:
    """What a train step reads and writes outside its worktree. Tests give a fake one."""

    def __init__(self, cwd: str = ROOT):
        self.cwd = cwd
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import ci_status
        self.cs = ci_status

    began = None                                         # when the step started (time.monotonic)

    def age(self) -> float:
        """Seconds since the step started."""
        return time.monotonic() - self.began if self.began is not None else 0.0

    def now(self) -> str:
        return _amsterdam_now()

    def today(self):
        import datetime as dt
        return self.cs.amsterdam(dt.datetime.now(dt.timezone.utc)).date()

    def minutes_since(self, when: str) -> float | None:
        """Minutes from ``when`` (a time this Env's ``now`` wrote, Amsterdam '15 Dec 01:00') to now; None unreadable."""
        import datetime as dt
        now_dt = dt.datetime.now(dt.timezone.utc)
        t = self.cs.claim_time(when, now_dt)
        return None if t is None else (now_dt - t).total_seconds() / 60

    def fetch_main(self) -> str:
        git("fetch", "-q", "origin", "main:refs/remotes/origin/main", cwd=self.cwd, check=False)
        return git("rev-parse", "origin/main", cwd=self.cwd).stdout.strip()

    def main_text(self, path: str) -> str:
        return self.cs._main_text(path, self.cwd)

    def push_main(self, files: dict, message: str) -> tuple[bool, str]:
        return self.cs.push_claim(None, message, extra=files)

    def fetch_branch(self, branch: str) -> str:
        """The branch's head on GitHub (fetched, so its commits are here); '' when it is gone (GitHub says so: git
        ls-remote's exit 2). Any other failure is not an answer: ``Later``."""
        r = git("ls-remote", "--exit-code", "origin", f"refs/heads/{branch}", cwd=self.cwd, check=False)
        if r.returncode == 2:
            return ""
        if r.returncode:
            raise Later(f"git could not reach GitHub for {branch}: {(r.stderr or r.stdout).strip()[:200]}")
        r = git("fetch", "-q", "origin", f"+refs/heads/{branch}:refs/remotes/origin/{branch}", cwd=self.cwd, check=False)
        if r.returncode:
            raise Later(f"git could not fetch {branch}: {(r.stderr or r.stdout).strip()[:200]}")
        return git("rev-parse", f"origin/{branch}", cwd=self.cwd).stdout.strip()

    def diff_files(self, a: str, b: str) -> list[str]:
        """Every file that differs; a moved one under both names (task 0914: a move into tasks/ is no task-list change)."""
        # A single "TASKS.md tasks/extra.py" must never look like two report paths.
        result = git("diff", "--name-only", "--no-renames", "-z", a, b, cwd=self.cwd, check=False)
        if result.returncode:
            raise Later(f"git could not compare {a[:7]} with {b[:7]}")
        return result.stdout.rstrip("\0").split("\0") if result.stdout else []

    def merge_base(self, a: str, b: str) -> str:
        return git("merge-base", a, b, cwd=self.cwd, check=False).stdout.strip()

    def marked_at(self, run_id) -> str:
        """The code of main the red train of this run was tested with: main's commit that wrote the run into
        tasks/TRAIN.md – while a train rides its claim keeps other code off main. (Not the train's own commit: a fresh
        clone has it only while its branch is there.)"""
        return git("log", "--reverse", "--format=%H", f"-Sred in run {run_id} ", "origin/main", "--", TRAIN,
                   cwd=self.cwd, check=False).stdout.partition("\n")[0].strip()

    def is_ancestor(self, a: str, b: str) -> bool:
        return git("merge-base", "--is-ancestor", a, b, cwd=self.cwd, check=False).returncode == 0

    def run(self, run_id) -> dict | None:
        """The run; None only when GitHub says it does not exist (404). Any other error: ``Later``."""
        try:
            return self.cs.gh(f"repos/{self.cs.REPO}/actions/runs/{run_id}")
        except RuntimeError as exc:
            if "HTTP 404" in str(exc) or "Not Found" in str(exc):
                return None
            raise Later(str(exc)[:200]) from None

    def run_of(self, sha: str, branch: str) -> dict | None:
        try:
            runs = self.cs.gh(f"repos/{self.cs.REPO}/actions/workflows/{self.cs.WORKFLOW}/runs?head_sha={sha}"
                              f"&per_page=20")["workflow_runs"]
        except (RuntimeError, KeyError) as exc:
            raise Later(f"the runs of {sha[:7]} could not be read: {str(exc)[:200]}") from None
        runs = [r for r in runs if r["head_sha"] == sha and r.get("head_branch") == branch]
        return max(runs, key=lambda r: r["created_at"]) if runs else None

    def run_among(self, shas: list[str], branch: str) -> tuple[str, dict | None]:
        """(the first of ``shas`` – newest first – that has a run on ``branch``, its newest run) or ('', None): the
        branch's last 100 runs in one ask (main has far fewer runs than that between two code commits)."""
        try:
            runs = self.cs.gh(f"repos/{self.cs.REPO}/actions/workflows/{self.cs.WORKFLOW}/runs?branch={branch}"
                              f"&per_page=100")["workflow_runs"]
        except (RuntimeError, KeyError) as exc:
            raise Later(f"the runs of {branch} could not be read: {str(exc)[:200]}") from None
        by = {}
        for r in runs:
            if r.get("head_branch") == branch and (r["head_sha"] not in by
                                                   or r["created_at"] > by[r["head_sha"]]["created_at"]):
                by[r["head_sha"]] = r
        for sha in shas:
            if sha in by:
                return sha, by[sha]
        return "", None

    def main_greens(self) -> list[str]:
        """The commits of main with a green run among its last 100 runs, newest first."""
        try:
            runs = self.cs.gh(f"repos/{self.cs.REPO}/actions/workflows/{self.cs.WORKFLOW}/runs?branch=main"
                              f"&per_page=100")["workflow_runs"]
        except (RuntimeError, KeyError) as exc:
            raise Later(f"the runs of main could not be read: {str(exc)[:200]}") from None
        runs = [r for r in runs if r.get("head_branch") == "main" and r.get("status") == "completed"
                and r.get("conclusion") == "success"]
        return list(dict.fromkeys(r["head_sha"] for r in sorted(runs, key=lambda r: r["created_at"], reverse=True)))

    def proven_commit(self, sha: str) -> bool:
        """Has this commit a green run that proves its files, on any branch (a train's, a task's before it landed)?"""
        try:
            runs = self.cs.gh(f"repos/{self.cs.REPO}/actions/workflows/{self.cs.WORKFLOW}/runs?head_sha={sha}"
                              f"&per_page=20")["workflow_runs"]
            return any(r["head_sha"] == sha and r.get("conclusion") == "success" and self.proven(r)[0] for r in runs)
        except (RuntimeError, KeyError) as exc:
            raise Later(f"the runs of {sha[:7]} could not be read: {str(exc)[:200]}") from None

    def proven(self, run: dict) -> tuple[bool, str]:
        import ci_precheck
        return ci_precheck.run_is_proven(run, self.cs._jobs(self.cs.gh, run["id"], latest=True))

    def failed_logs(self, run: dict) -> str:
        """What a red run's failed jobs say, and a line per piece GitHub stopped (task 0835j: "cancelled" /
        "timed_out" – before it the train read nothing there and halved itself)."""
        jobs = [j for j in self.cs._jobs(self.cs.gh, run["id"], latest=True) if "verdict" not in j["name"]]
        out = []
        github, limits = set(), []
        for j in jobs:                                   # task 0956: GitHub's own trouble, not the task's
            if j.get("conclusion") not in ("failure", "cancelled", "timed_out"):
                continue
            why = HUNG if checkout_hung(j) else NO_ZIP if (
                j["conclusion"] == "failure" and j["name"].startswith("Windows - install")
                and no_zip(j, self.notes_of(j), jobs)) else ""
            if why:
                github.add(j["name"])
                out.append(f"{GITHUB}{j['name']} | {why}")
        jobs = [j for j in jobs if j["name"] not in github]
        for j in jobs:
            if j.get("conclusion") == "failure":
                text = self._log_of(j)
                if step_limit(text) and not failing_names(without_dump(text)):       # its work step's own limit: a stopped piece
                    limits.append((j["name"], step_limit(text), stood_in(text)))
                    continue
                if out_of_time(text) and not failing_names(text):      # task 1022: no time on a second slow machine either
                    limits.append((j["name"], "", out_of_time(text)))
                    continue
                if text.startswith(UNREAD):     # task 0823: the annotations name the test; gh's words stay in the step
                    text = noted(j["name"], self.notes_of(j)) or f"{UNREAD})"
                text = without_dump(text)
                out.append(text if text.strip() else f"{UNREAD})")     # never nothing: it is red (``only_github``)
        stopped = [j for j in jobs if j.get("conclusion") in ("cancelled", "timed_out")]
        before = {}
        for n in range(1, int(run.get("run_attempt") or 1)) if stopped or limits else ():   # a run's own list has the last attempt
            for j in self.cs._jobs(self.cs.gh, f"{run['id']}/attempts/{n}", latest=False):
                if j.get("conclusion") in ("cancelled", "timed_out"):
                    before.setdefault(j["name"], []).append(j)
                elif j.get("conclusion") == "failure" and j["name"] in {x[0] for x in limits} and (
                        lambda text: step_limit(text) or out_of_time(text))(self._log_of(j)):
                    before.setdefault(j["name"], []).append(j)
        out += [stop_line(name, minutes, where, name in before) for name, minutes, where in limits]
        for n, j in enumerate(stopped):
            text, notes = (self._log_of(j), self.notes_of(j)) if n < STOP_READ else ("", [])
            limit = re.search(r"maximum execution time of (\d+)m", " ".join(a.get("message") or "" for a in notes))
            where = stood_in(text)
            for old in before.get(j["name"], []) if where else ():    # stopped somewhere else before: that names nobody
                there = stood_in(self._log_of(old))
                where = [x for x in where if x in there]
            out.append(stop_line(j["name"], limit.group(1) if limit else "", where, j["name"] in before))
            out += [ln for ln in without_dump(text).splitlines()     # what failed in it before it was stopped
                    if re.match(r"(?:FAILED|ERROR) tests/|== .+: FAIL\b", ln)]
        return "\n".join(out)

    def _log_of(self, job: dict) -> str:
        try:
            text = self.cs._log(job["id"])
        except Exception as exc:
            text = f"{UNREAD}: {exc})"
        if text.startswith(UNREAD):
            print(f"{job['name']}: {text}", file=sys.stderr)
        return text

    def notes_of(self, job: dict) -> list:
        try:
            return self.cs.gh(f"repos/{self.cs.REPO}/check-runs/{job['id']}/annotations?per_page=100")
        except Exception as exc:
            print(f"{job['name']}: annotations not available: {exc}", file=sys.stderr)
            return []

    def _post(self, path: str, *fields) -> bool:
        r = subprocess.run(["gh", "api", "-X", "POST", f"repos/{self.cs.REPO}/actions/{path}", *fields],
                           capture_output=True, text=True)
        if r.returncode:
            print(f"{path}: {(r.stderr or r.stdout).strip()[:300]}", file=sys.stderr)
        return r.returncode == 0

    def rerun_failed(self, run: dict) -> bool:
        """The failed jobs of the run again – GitHub counts a stopped (cancelled) job among them."""
        return self._post(f"runs/{run['id']}/rerun-failed-jobs")

    def start_search(self, key: str, main_sha: str, tests: list[str], riders: dict[str, str]) -> bool:
        """Task 0902: start the workflow that tries the failing tests on main and with each rider alone."""
        import train_search
        if not all(train_search.SHA.match(x) for x in (main_sha, *riders.values())):
            return False
        fields = [x for k, v in train_search.inputs(key, main_sha, tests, riders).items() for x in ("-f", f"inputs[{k}]={v}")]
        return self._post(f"workflows/{train_search.WORKFLOW}/dispatches", "-f", "ref=main", *fields)

    def search_of(self, key: str) -> dict | None:
        """The newest search for the red run ``key`` (id/attempt): {id, status, minutes since it was started} or None."""
        import datetime as dt
        import train_search
        runs = self.cs.gh(f"repos/{self.cs.REPO}/actions/workflows/{train_search.WORKFLOW}/runs?per_page=30")["workflow_runs"]
        runs = [r for r in runs if r.get("display_title") == train_search.TITLE + key]
        if not runs:
            return None
        r = max(runs, key=lambda r: r["created_at"])
        age = dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(r["created_at"].replace("Z", "+00:00"))
        return {"id": r["id"], "status": r["status"], "minutes": age.total_seconds() / 60}

    def search_answers(self, search_id) -> dict:
        import train_search
        out = {}
        for j in self.cs._jobs(self.cs.gh, search_id, latest=True):
            who, got = train_search.answer_of(self._log_of(j))
            if who and j["name"] == f"Search - {who}":
                out[who] = got
        return out

    def stop_search(self, search_id) -> None:
        self._post(f"runs/{search_id}/cancel")

    def pause(self, seconds: float) -> None:
        time.sleep(seconds)

    def again(self) -> int | None:
        """How often in a row the train has started its own step up to this one; None = not in the workflow."""
        n = os.environ.get("TRAIN_AGAIN", "")
        return int(n) if n.isdigit() else None

    def start_step(self, again: int) -> bool:
        """Start the workflow's next step by hand (it waits until this one has ended: ``concurrency``)."""
        return self._post("workflows/merge-train.yml/dispatches", "-f", "ref=main", "-F", "inputs[dry]=false",
                          "-f", f"inputs[again]={again}")

    def released(self) -> set[str]:
        return self.cs._released()

    def claim_expired(self, claim: dict) -> str:
        """Why a claim of the old path no longer holds ('' = it holds): its task merged and never unclaimed, or it was
        quiet past ci_status.EXPIRE_MIN – what the next ``--claim`` would free (task 0438). Unreadable: it holds."""
        import datetime as dt
        return self.cs.claim_expired(claim, dt.datetime.now(dt.timezone.utc))

    def push_branch(self, sha: str, branch: str) -> tuple[bool, str]:
        r = git("push", "-f", "origin", f"{sha}:refs/heads/{branch}", cwd=self.cwd, check=False)
        return r.returncode == 0, (r.stderr or r.stdout).strip()

    def push_main_ff(self, sha: str) -> tuple[bool, str]:
        r = git("push", "origin", f"{sha}:refs/heads/main", cwd=self.cwd, check=False)
        return r.returncode == 0, (r.stderr or r.stdout).strip()

    def too_many_jobs(self, cwd: str) -> str:
        """Task 1004: why a full run of the tree ``cwd`` has too many jobs, by that tree's own planner; '' = it fits, or it
        could not be worked out (the run judges it then, as before)."""
        try:
            r = subprocess.run([sys.executable, os.path.join(cwd, "tools", "ci_layout.py"), "--fits"], cwd=cwd,
                               capture_output=True, text=True, timeout=180)
        except (OSError, subprocess.SubprocessError) as exc:
            print(f"how many jobs the run has could not be worked out: {exc}", file=sys.stderr)
            return ""
        if r.returncode not in (0, 3):
            print(f"how many jobs the run has could not be worked out: {r.stderr.strip()[-300:]}", file=sys.stderr)
        words = r.stdout.strip().splitlines()
        return words[-1] if r.returncode == 3 and words else ""

    def worktree(self):
        import contextlib

        @contextlib.contextmanager
        def wt():
            d = tempfile.mkdtemp(prefix="fr-train-")
            path = os.path.join(d, "t")
            git("worktree", "add", "-q", "--detach", path, "origin/main", cwd=self.cwd)
            try:
                yield path
            finally:
                git("worktree", "remove", "--force", path, cwd=self.cwd, check=False)
                git("worktree", "prune", cwd=self.cwd, check=False)
        return wt()


def _claim_free(env, merging: str, queue_text: str, now: str, riding: bool = False) -> tuple[str, list[str], str]:
    """('', claim lines to free, note) when the train may take the claim: tasks/MERGING.md free – or held only by a
    claim the next ``--claim`` would free too (its task merged and never unclaimed, or quiet past
    ci_status.EXPIRE_MIN; a train claim left with no train riding) – and no session of the claim path still waiting in
    tasks/QUEUE.md (they go first: the claim path stays the fallback). Else (why not, [], '')."""
    cs = env.cs
    drop, notes = [], []
    for line, c, _ in cs.claim_blocks(merging):
        if c.get("unreadable"):
            return f"a claim line is held that cannot be read («{c['unreadable']}»)", [], ""
        if c["branch"].startswith("train/") and not riding:
            gone = f"took over from task {c['task']} ({c['version']}, {c['branch']}): a train claim with no train"
        else:
            try:
                gone = env.claim_expired(c)
            except (RuntimeError, Later):
                gone = ""
        if not gone:
            return f"the version claim is held by task {c['task']} ({c['branch']}, {c['version']})", [], ""
        drop.append(line)
        notes.append(gone[len("merged: "):] if gone.startswith("merged: ") else gone)
    import datetime as dt
    now_dt = dt.datetime.now(dt.timezone.utc)
    try:
        waiting = [e for e in cs.read_queue(queue_text) if not cs.entry_gone(e, now_dt)]
    except (RuntimeError, Later):
        return "GitHub could not be asked about tasks/QUEUE.md just now", [], ""
    if waiting:
        return (f"{len(waiting)} task(s) of the claim path still wait in {cs.QUEUE} (task {waiting[0]['task']} first)",
                [], "")
    return "", drop, "; ".join(notes)


def _claim_line(version: str, task: str, branch: str, when: str) -> str:
    return f"{version or 'no version'} · task {task} · {branch} · claimed {when}"


def _holds_claim(env, t: dict) -> str:
    """'' when the riding train ``t`` is the only claim on main now; else why not (taken over, freed, a second line)."""
    claims = env.cs.read_claims(env.main_text(MERGING))
    mine = [c for c in claims if c.get("branch") == t["branch"]]
    if not mine:
        held = ", ".join(f"task {c['task']} ({c['branch']}, {c['version']})" for c in claims) or "nobody"
        return f"its version claim is gone from {MERGING} (now: {held})"
    if len(claims) > 1:
        return f"{MERGING} holds {len(claims)} claim lines"
    return ""


def _waiting_problem(env, e, run, retries) -> str | None:
    """For --when-green only. None keeps the place, a reason sends it back. Success still needs proven()."""
    rid = e["run"]
    age = env.minutes_since(e["since"])
    if run.get("status") != "completed":
        if age is None or age >= RUN_WAIT_MIN:
            return f"run {rid} has not finished within a day – check it and queue again"
        if run.get("status") not in ACTIVE_RUN or run.get("conclusion") is not None:
            raise Later(f"GitHub gave no clear state for run {rid}")
        return None
    result = run.get("conclusion")
    if not result:
        raise Later(f"GitHub gave no result for run {rid}")
    if result not in ("failure", "timed_out"):
        return f"run {rid} ended with {result} – check it and queue again"
    if run.get("run_attempt") == 1 and e.get("retry"):
        # GitHub can still show the first red attempt after accepting the request.
        elapsed = env.minutes_since(e["retry"])
        if elapsed is not None and elapsed < NO_RUN_MIN:
            return None
        return f"the retry of run {rid} never started – check it and queue again"
    text = env.failed_logs(run)
    if (retries is not None and run.get("run_attempt") == 1 and age is not None and age < RUN_WAIT_MIN
            and (only_stopped(text) or only_github(text))):
        retries[rid] = run
        return None
    failing = {("realapp:" + _realapp_key(f[8:])) if f.startswith("realapp:") else f for f in failing_names(text)}
    return f"run {rid} failed ({shown(failing, text)}) – fix it and queue again"


def _ready(env, e: dict, main_sha: str, retries=None) -> tuple[str | None, str]:
    """(head to merge, ''), ('', reason to go back) or (None, '') while the task waits for its run.
    The queued commit must have a green run that proves it. A normal line allows later report pushes.
    Only _take collects retry requests. GitHub could not be asked: Later, the task keeps its place."""
    try:
        head = env.fetch_branch(e["branch"])
        if not head:
            return "", f"its branch {e['branch']} is gone"
        if e.get("queued_head") and head != e["queued_head"]:
            return "", "its branch changed after it queued – check the newer push and queue again"
        if env.is_ancestor(head, main_sha):
            return "", "main has its branch's head already"
        if head != e["sha"]:
            if not env.is_ancestor(e["sha"], head):
                return "", "its branch was pushed over after it queued (not on top of the green commit) – queue again"
            more = [f for f in env.diff_files(e["sha"], head) if not _doc_only([f])]
            if more:
                return "", ("its branch moved on after it queued (" + ", ".join(more[:3]) + ") – wait for that run, "
                            "then queue again")
        run = env.run(e["run"]) or env.run(e["run"])          # one "not found" is no answer yet
        if run is None:
            return "", f"its run {e['run']} is no longer on GitHub – push [full run] again, wait for green, queue again"
        if e.get("queued_head") and (not run.get("head_sha") or not run.get("id") or not run.get("head_branch")):
            raise Later(f"GitHub gave an incomplete answer for run {e['run']}")
        if run.get("head_sha") != e["sha"]:
            return "", f"run {e['run']} is not the run of its queued commit"
        if e.get("queued_head"):
            if str(run.get("id")) != e["run"] or run.get("head_branch") != e["branch"]:
                return "", f"run {e['run']} does not match the queued branch"
            if run.get("status") != "completed" or run.get("conclusion") != "success":
                why = _waiting_problem(env, e, run, retries)
                return ("", why) if why else (None, "")
        ok, why = env.proven(run)
    except RuntimeError as exc:
        raise Later(str(exc)[:200]) from None
    if not ok:
        return "", why
    bad = "" if e.get("no_version") else fragment_problem(env, e["sha"], e["task"])
    if bad:
        return "", bad + " – fix it, push, wait for green, queue again"
    return head, ""


def _write_state(env, change, message: str, merging=None, tries: int = 4) -> tuple[bool, str]:
    """Write tasks/TRAIN.md (and, with ``merging``, tasks/MERGING.md) from main AS IT IS NOW: fetch, read, apply
    ``change(state) -> (state, log lines)`` / ``merging(text) -> text``, push – again from the top when main moved
    meanwhile (a session queued). Never writes a state read before the push."""
    err = ""
    for n in range(tries):
        if n:
            env.pause(2 * n)
        env.fetch_main()
        new, lines = change(read_train(env.main_text(TRAIN)))
        files = {TRAIN: write_train(new, lines)}
        if merging is not None:
            files[MERGING] = merging(env.main_text(MERGING))
        ok, err = env.push_main(files, message)
        if ok:
            return True, ""
    return False, err


def _drop_claim(env, branch: str):
    def f(text):
        return env.cs.remove_claims(text, [ln for ln, c, _ in env.cs.claim_blocks(text) if c.get("branch") == branch])
    return f


def step(env, k: int = K, dry: bool = False, entries: list[dict] | None = None, trailer: str = "",
         log=print, start: bool = True, by_hand: bool = False) -> int:
    """One step of the train. 0 = done (whatever it did, it says), 1 = could not (it says why). ``start`` False (task
    0792): no new train in this step – the workflow found nobody waiting and prepared no Blender for it. ``by_hand``:
    started by a person: a mark "a test fails whatever rides" is taken off.

    Task 0835j: main moved meanwhile = once more at once, ``BUILDS`` times; a step that still got nowhere starts the
    next one itself (``_wake``) – on 22 Dec three lost races left the train standing until something else woke it."""
    env.began = time.monotonic()
    again = env.again()
    if again and not dry:
        env.pause(min(30 * again, 150))
    code = AGAIN
    for n in range(BUILDS):
        if n:
            env.pause(3 * n)
        try:
            code = _step(env, k, dry, entries, trailer, log, start, by_hand)
            break
        except GoOn as exc:                              # its push wakes the next step too: this one need not finish
            code = 0
            log(str(exc))
        except Moved as exc:
            code = AGAIN
            log(f"main moved while the train was made ready: {exc}"
                + (" – once more from main as it is now." if n + 1 < BUILDS else f" – {BUILDS} times in a row."))
        except Exception:                                # never a red step that nothing wakes again
            if again is None or dry:
                raise
            import traceback
            log("The step stopped on an error:\n" + traceback.format_exc())
            code = 1
            break
    if dry or code == 0:
        return code
    woke = _wake(env, again, log)
    return 1 if code == 1 or woke is False or (code == AGAIN and not woke) else 0


def _wake(env, again: int | None, log) -> bool | None:
    """Start the next step ourselves. None = not in the workflow, False = not started (nothing wakes the train then)."""
    if again is None:
        return None
    if again >= WAKES:
        log(f"The train started itself {again} times in a row and got no further: it stops here. The next queue line or "
            "the end of any Tests run wakes it; by hand: Actions → Merge train → Run workflow.")
        return False
    if not env.start_step(again + 1):
        log("The next step could not be started (GitHub refused): by hand: Actions → Merge train → Run workflow.")
        return False
    log(f"The next step is started by the train itself ({again + 1} of at most {WAKES} in a row).")
    return True


def _step(env, k, dry, entries, trailer, log, start, by_hand) -> int:
    try:
        main_sha = env.fetch_main()
        state = read_train(env.main_text(TRAIN))
        now = env.now()
        if dry or state["train"] or state["waiting"] or state.get("main_red"):
            main_sha = _main_now(env, log, main_sha, dry)         # whole, or the step ends here (task 0914)
            state = read_train(env.main_text(TRAIN))
        if dry:
            return _dry_step(env, main_sha, entries if entries is not None else state["waiting"], k, trailer, log)
        t = state["train"]
        if t:
            return _ride(env, state, t, main_sha, now, log)
        if not state["waiting"] and not state.get("main_red"):
            log("Nothing waits for the train.")
            return 0
        if state.get("main_red"):
            stop = _test_mark(env, state, main_sha, now, log, by_hand)
            if stop is not None:
                return stop
            main_sha = _main_now(env, log)               # the mark was taken off, or it is main's own (looked at next)
            state = read_train(env.main_text(TRAIN))
        stop = _main_check(env, state, main_sha, now, log)
        if stop is not None:
            return stop
        if state.get("main_red"):                        # main is green again: the mark was taken off
            main_sha = _main_now(env, log)
            state = read_train(env.main_text(TRAIN))
        if not state["waiting"]:
            log("Nothing waits for the train.")
            return 0
        why, drop, note = _claim_free(env, env.main_text(MERGING), env.main_text(env.cs.QUEUE), now)
        if why:
            log(f"The train waits: {why}.")
            return 0
        why = "" if by_hand else _branch_refused(env, state["log"])
        if why:
            log(f"The train waits: {why}.")
            return 0
        if not start:
            log("A task queued while this step was starting: the step its queue line woke builds the train.")
            return 0
        return _start(env, state, main_sha, now, k, trailer, log, drop, note)
    except MainLost as exc:
        if exc.woken:
            log(f"{exc} – the next step starts from a whole main.")
            return 0
        log(f"{exc} – nothing changed; the train goes on by itself when they are back ({MEANT_SO}).")
        return 1 if dry else LATER
    except (Later, RuntimeError) as exc:                 # RuntimeError: ci_status.gh, its words
        log(f"GitHub could not be asked just now ({exc}) – nothing changed; the next step tries again.")
        return LATER


def _test_mark(env, state: dict, main_sha: str, now: str, log, by_hand: bool) -> int | None:
    """Task 0835j: the mark ``main red`` set by a TRAIN's run (``judge``'s stop: a test fails whatever rides; main's own
    run is often a reuse run that tested nothing, so its green proves nothing here). It goes when main has new code since
    that train was built, or with a step started by hand. None = go on; an int = the step ends here."""
    mark = state["main_red"]
    if not _any_tasks_mark(state):
        run = env.run(mark["run"])                        # its log line is gone: GitHub says whose run it was
        if not run or not (run.get("head_branch") or "").startswith("train/"):
            return None                                   # main's own red run: ``_main_check``
    why = "a step was started by hand"
    if not by_hand:
        base = env.marked_at(mark["run"])
        new = [f for f in env.diff_files(base, main_sha) if not (_doc_only([f]) or f.endswith(".md")
                                                                  or f.startswith("docs/"))] if base else []
        if not new:
            log(f"No new train: a test failed in run {mark['run']} whatever tasks rode (since {mark['when']}) and main "
                "has no new code since. The fix goes in by the claim path; Run workflow by hand tries again.")
            return 0
        why = f"main has new code ({', '.join(new[:3])})"
    line = f"{now} {why}: {GOES_ON}"

    def clear(st):
        return dict(st, main_red=None), [line]
    ok, err = _write_state(env, clear, "Merge train: goes on")
    log(line + ("" if ok else f" (could not write: {err})"))
    return None if ok else 1


# --------------------------------------------------------------- task 0914: a main that lost its files judges nobody
# On 26 Dec 2026 a task-list push from a worktree that held only part of the files took 10,368 files out of main (3,844
# of them outside tasks/) for 19 seconds; the step that ran in them sent six finished tasks back for "conflicts with
# main". Now every step looks at main first, and at the very commit it then merges with. The largest real clean-up in one
# commit up to that day: 38 files.

LOST_FROM = 50                                    # so many files outside tasks/ gone, with no green run that proves it
LOST_ASKS = 40                                    # commits whose runs are looked up one by one (never reached so far)
LOST_WAITS = (30, 60, 90, 120)                    # s: a step looks again so often before it ends (they were back in 19 s)
LANDED = re.compile(rf"^(?:- )?{WHEN} train (?:\d+\.\d+\.\d+|no version) landed on main: .*\((?P<sha>[0-9a-f]{{7,40}})\)$")
NOT_TASKS = (".", ":(exclude)TASKS.md", ":(exclude)tasks")


class MainLost(Exception):
    """main has lost its files: no train, nobody goes back, the waiting list stays. ``woken``: they came back, and the line
    that says so wakes a new step."""
    woken = False


def _files_of(cwd: str, sha: str) -> dict[str, str]:
    """{file: its content's id} of a commit."""
    r = git("ls-tree", "-r", "-z", sha, cwd=cwd, check=False)
    if r.returncode:
        raise Later(f"git could not list the files of {sha[:8]}: {r.stderr.strip()[:200]}")
    rows = (x.split("\t", 1) for x in r.stdout.split("\0") if x)
    return {path: about.split()[2] for about, path in rows}


def _whole_bases(env, main_sha: str, log: list[str]) -> list[str]:
    """The last commits of main known to be whole: the newest train that landed (its line in the log) and, when other
    files than the task list changed since (a landing by the claim path) or no such line is left, main's newest green run.
    Neither, and only part of the history here (a session's ``--queued``): the oldest commit there is."""
    out = []
    for ln in reversed(log):
        m = LANDED.match(ln)
        sha = m and git("rev-parse", "-q", "--verify", m.group("sha") + "^{commit}", cwd=env.cwd, check=False).stdout.strip()
        if sha and env.is_ancestor(sha, main_sha):
            out.append(sha)
            break
    if out and not git("rev-list", "-n", "1", "--full-history", f"{out[0]}..{main_sha}", "--", *NOT_TASKS,
                       cwd=env.cwd).stdout.strip():
        return out
    green = next((s for s in env.main_greens() if env.is_ancestor(s, main_sha)), "")
    if green and not (out and env.is_ancestor(green, out[0])):
        out.append(green)
    if not out and git("rev-parse", "--is-shallow-repository", cwd=env.cwd, check=False).stdout.strip() == "true":
        out = git("rev-list", "--first-parent", main_sha, cwd=env.cwd).stdout.split()[-1:]
    return out


def lost_files(env, main_sha: str, log: list[str]) -> dict | None:
    """None = ``main_sha`` is whole. Else {files, commit, subject}: at least ``LOST_FROM`` files outside the task list
    that the last whole main had are gone, and no green run says that they were meant to go: a clean-up that landed by the
    train or the claim path was tested without them; a push of the task list was not. A file that only moved is not gone.
    GitHub is asked only when so many are gone, or main got other files than the task list since a train landed."""
    return next((x for x in (_lost_since(env, base, main_sha) for base in _whole_bases(env, main_sha, log)
                             if base != main_sha) if x), None)


def _lost_since(env, base: str, main_sha: str) -> dict | None:
    cwd = env.cwd
    had, now = _files_of(cwd, base), _files_of(cwd, main_sha)
    moved = {i for f, i in now.items() if f not in had}
    gone = {f for f, i in had.items() if f not in now and i not in moved and not _doc_only([f])}
    if len(gone) < LOST_FROM:
        return None

    def without(sha):
        return gone & set(git("diff", "--name-only", "--no-renames", "--diff-filter=D", "-z", base, sha, "--", *NOT_TASKS,
                              cwd=cwd).stdout.split("\0"))
    since = git("rev-list", "--topo-order", "--ancestry-path", f"{base}..{main_sha}", cwd=cwd).stdout.split()
    greens = set(env.main_greens())
    for sha in since:                             # main itself ran green without them
        if sha in greens:
            gone -= without(sha)
    code = [c for c in since if c not in greens and not _task_list_commit(env, c)] if len(gone) >= LOST_FROM else []
    asked = 0
    for sha in code:                              # a branch's or a train's run, before main has one of its own
        if len(gone) < LOST_FROM or asked >= LOST_ASKS:
            break
        out = without(sha)
        if out:
            asked += 1
            if env.proven_commit(sha):
                gone -= out
    if len(gone) < LOST_FROM:
        return None
    # never main's newest commit just because it is that: it may be the train's own line (its name would be new each time)
    who = next((c for c in reversed(since) if 2 * len(gone & without(c)) > len(gone)), since[-1])
    return {"files": sorted(gone), "commit": who,
            "subject": git("log", "-1", "--format=%s", who, cwd=cwd).stdout.strip()}


def _task_list_commit(env, sha: str) -> bool:
    """A commit with one parent that changed only the task list."""
    parents = git("rev-list", "--parents", "-n", "1", sha, cwd=env.cwd).stdout.split()[1:]
    return len(parents) == 1 and _doc_only(env.diff_files(parents[0], sha))


def _in_commit(lost: dict) -> str:
    return f"files outside tasks/ in commit {lost['commit'][:9]} "


def lost_words(lost: dict) -> str:
    return f"main lost {len(lost['files'])} {_in_commit(lost)}{quoted(lost['subject'], 100)}"


MEANT_SO = "taken out on purpose? Actions → Tests → Run workflow on main: green = they are not waited for"


def _main_now(env, log, sha: str = "", dry: bool = False) -> str:
    """main as it is on GitHub (``sha``: just fetched), and whole: every step's main comes from here, and all it reads and
    merges is this commit. Files lost: the step looks again for some minutes – whoever took them out is putting them
    back, so nothing is pushed in the first ``LOST_WAITS`` –, then says it in ONE line on main; ``MainLost`` = still gone.
    They come back: the step ends too – this step's own checkout and Blender may come from the main without them, so the line it
    writes wakes a new one."""
    was = None
    for n, wait in enumerate((*LOST_WAITS, 0)):
        sha = env.fetch_main() if n or not sha else sha
        state = read_train(env.main_text(TRAIN))
        lost = lost_files(env, sha, state["log"])
        if lost and n == 0:
            log(f"{lost_words(lost)} (such as {', '.join(lost['files'][:3])}): no train starts, nobody goes back.")
        if dry and lost:
            raise MainLost(lost_words(lost))
        if not lost and not was:
            return sha
        if not lost:
            line = f"{env.now()} {lost_words(was)}: main is whole again; the train waited and nobody went back"
            ok, err = _write_state(env, lambda st: (st, [line]), "Merge train: main has its files again")
            exc = MainLost(line + ("" if ok else f" (could not write: {err})"))
            exc.woken = ok
            raise exc
        if n and not any(_in_commit(lost) in x for x in state["log"]):
            line = (f"{env.now()} {lost_words(lost)}: no train starts and nobody goes back until they are on main again "
                    f"({MEANT_SO})")
            _write_state(env, lambda st: (st, [line]), "Merge train: main lost files")
            log(line)
        was = lost
        if wait:
            env.pause(wait)
    raise MainLost(lost_words(was))


MAIN_WALK = 300                                   # task-list commits on main looked through for main's newest run


def _main_run(env, main_sha: str) -> tuple[str, dict | None]:
    """main's newest run: the commits from ``main_sha`` back over task-list-only commits (queue lines, the claim, the
    train's own writes, a lead's TASKS.md edit – none gets a run) to the first other commit, every one of them looked up
    in ONE ask (``Env.run_among``). ('going' | 'green' | 'red' | 'none', run). The breaker of 0584e: a walk of 5 missed a
    red main under 6 queue lines, and so cleared the red mark."""
    shas, sha = [], main_sha
    for _ in range(MAIN_WALK):
        shas.append(sha)
        parent = git("rev-parse", "-q", "--verify", f"{sha}^1", cwd=env.cwd, check=False).stdout.strip()
        files = env.diff_files(parent, sha) if parent else []
        if not parent or not files or not _doc_only(files):
            break
        sha = parent
    sha, run = env.run_among(shas, "main")
    if not run:
        return "none", None
    if run.get("status") != "completed":
        return "going", run
    return ("green" if run.get("conclusion") == "success" else "red"), run


def _main_check(env, state: dict, main_sha: str, now: str, log) -> int | None:
    """Task 0584e (M2): before a new train, main's own Tests run – the newest commit of main that has a run (the
    task-list commits get none; as ``_proven_sha``). Red: its failed jobs are re-run once and the train waits for that;
    still red: NO new train – one line in "Left the train" per red run, and a mark ``--queued`` shows – until main's
    run is green (the fix comes by the claim path or a train the lead lets through by hand). A run going, or no run at
    all: the train goes on. None = go on; an int = the step ends here with it."""
    st, run = _main_run(env, main_sha)
    attempt = int((run or {}).get("run_attempt") or 1)
    if st == "red" and attempt <= 1:
        if env.rerun_failed(run):
            log(f"main's run {run['id']} is red – its failed jobs are re-run once; the train waits for it.")
            return 0
    if st == "red" and attempt <= GITHUB_RERUNS and not state.get("main_red"):
        text = env.failed_logs(run)
        slow = only_stopped(text)                        # task 1022
        if (only_github(text) or slow) and env.rerun_failed(run):
            log(f"main's run {run['id']} is red by " + ("pieces that ran out of time" if slow else "GitHub's own trouble")
                + " again – re-run once more; the train waits for it.")
            return 0
    if st == "going" and attempt > 1:
        log(f"main's run {run['id']} is being re-run (attempt {attempt}) – the train waits for it.")
        return 0
    mark = state.get("main_red")
    if mark and st == "none":           # a commit of main with no run yet (it comes within seconds): still waiting
        log(f"No new train: main's run {mark['run']} was red and main's newest commit has no run yet.")
        return 0
    if st == "red":
        if mark and mark["run"] == str(run["id"]):
            log(f"No new train: main's run {run['id']} is red (since {mark['when']}).")
            return 0
        text = env.failed_logs(run)
        failing = sorted(failing_names(text))
        names = shown(set(failing), text)
        line = (f"{now} main red in run {run['id']} after a re-run ({names}): no new train until main is green – "
                "the fix goes in by the claim path")

        def change(st_):
            return dict(st_, main_red={"run": str(run["id"]), "when": now}), [line]
        ok, err = _write_state(env, change, f"Merge train: main's run {run['id']} is red – no new train")
        log(line + ("" if ok else f" (could not write: {err})"))
        return 0 if ok else 1
    if mark:
        line = f"{now} main green again ({st}, run {(run or {}).get('id', '–')}): the train goes on"

        def clear(st_):
            return dict(st_, main_red=None), [line]
        ok, err = _write_state(env, clear, "Merge train: main green again")
        log(line + ("" if ok else f" (could not write: {err})"))
        if not ok:
            return 1
    return None


def _take(env, state: dict, main_sha: str, k: int) -> tuple[list[dict], dict]:
    """Ready tasks in order, and the ones that go back (task -> why). Pass a task waiting for its own run.
    Failure to reach GitHub for a normal line still ends the take."""
    limit = min(k, state.get("hold") or k)
    take, back, retries = [], {}, {}
    unavailable = None
    for e in state["waiting"]:
        if len(take) >= limit:
            break
        try:
            sha, why = _ready(env, e, main_sha, retries) if e.get("queued_head") else _ready(env, e, main_sha)
        except Later as exc:
            if not e.get("queued_head"):
                unavailable = exc
                break
            age = env.minutes_since(e["since"])
            if age is None or age >= RUN_WAIT_MIN:
                back[e["task"]] = f"run {e['run']} could not be checked within a day – check it and queue again"
            else:
                unavailable = exc
            continue
        if why:
            back[e["task"]] = why
        elif sha:
            take.append(dict(e, head=sha))        # sha stays the green commit (its run); head = what is merged
    if retries:
        # Record the one request per run before posting. A lost race writes nothing and starts no jobs.
        waiting = [dict(e, retry=env.now()) if e.get("queued_head") and e["run"] in retries else e
                   for e in state["waiting"]]
        ok, err = env.push_main({TRAIN: write_train(dict(state, waiting=waiting))}, "Merge train: retry failed jobs")
        if not ok:
            raise Moved(err)
        for run in retries.values():
            env.rerun_failed(run)
        raise GoOn("Requested a retry of the failed jobs. Checking the other tasks now.")
    if unavailable and not (take or back):
        raise unavailable
    return take, back


def _version_fn(env, main_sha: str):
    def f():
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import stamps
        main_v = stamps.version_of(stamps.show(main_sha, stamps.MANIFEST, env.cwd))
        held = {c["version"] for c in env.cs.read_claims(env.main_text(MERGING)) if VERSION_ONLY.match(c["version"])}
        return env.cs.next_version(main_v, env.released() | held)       # beside a held (or freed) claim: one higher
    return f


def _send_back_lines(now, back: dict) -> list[str]:
    return [f"{now} task {t} sent back: {why}" for t, why in back.items()]


def _without(back, seen: dict):
    """The tasks that go back leave the list – the lines this step read (``seen`` = its state): one whose fix was queued
    meanwhile (a search takes minutes) keeps its new line."""
    old = [e for e in seen["waiting"] if e["task"] in back]

    def change(st):
        return dict(st, waiting=[e for e in st["waiting"] if e not in old]), []
    return change


def _take_claim(env, state, main_sha, ride, riding, back, lines, drop, note) -> tuple[bool, str]:
    """Write the train built on ``main_sha`` and its version claim to main, in one push. Task 0835j: another push was
    first (a queue line, a lead's TASKS.md edit; three trains on 22 Dec) = read main again and write on top of that, at
    once – what came is only the task list, as after the claim, where ``_land`` merges it in. Anything the train was
    built from is different (code on main, a rider's line, the claim, the claim path's queue): ``Moved``."""
    merging, queue_ = env.main_text(MERGING), env.main_text(env.cs.QUEUE)
    first, seen, err = state, main_sha, ""
    said = lambda st, t_: next((e for e in st["waiting"] if e["task"] == t_), None)
    for n in range(TRIES):
        if n:
            env.pause(2 * n)
            head = env.fetch_main()
            if head != seen:
                state = read_train(env.main_text(TRAIN))
                if state["train"] and state["train"]["sha"] == ride["sha"]:
                    return True, ""                       # our push had arrived; only its answer was lost
                code = [f for f in env.diff_files(main_sha, head) if not _doc_only([f])]
                if code:
                    raise Moved(f"new code ({', '.join(code[:3])})")
                if state["train"] or (state["hold"], state["main_red"]) != (first["hold"], first["main_red"]):
                    raise Moved("another step wrote the train")
                if (env.main_text(MERGING), env.main_text(env.cs.QUEUE)) != (merging, queue_):
                    raise Moved("the version claim or its queue changed")
                gone = [e["task"] for e in riding if said(state, e["task"]) != e]
                if gone:
                    raise Moved(f"task {', '.join(gone)} queued again")
                seen = head
        # a task sent back that queued a newer commit meanwhile keeps that line
        left = {e["task"] for e in riding} | {t_ for t_ in back if said(state, t_) == said(first, t_)}
        new = dict(state, waiting=[e for e in state["waiting"] if e["task"] not in left], train=ride, hold=None,
                   riding=[{k: v for k, v in e.items() if k not in ("since", "queued_head", "retry")} for e in riding])
        text = env.cs.remove_claims(merging, list(drop)) if drop else merging
        text = env.cs.write_claim(text, _claim_line(ride["version"], ride["tasks"][0], ride["branch"], ride["when"]),
                                  note if note.startswith(("took over from task ", "task ")) else "")
        ok, err = env.push_main({TRAIN: write_train(new, lines), MERGING: text},
                                f"Merge train {ride['version']}: tasks {', '.join(ride['tasks'])} claim")
        if ok:
            return True, ""
    if seen != main_sha:
        raise Moved(f"{TRIES} pushes in a row were beaten to it")
    return False, err


MAIN_LISTS = "no train: main's own lists do not come out as they stand on main"


def _build_fitting(env, main_sha: str, take: list[dict], wt: str, trailer: str, log) -> tuple[dict, str]:
    """``build``, and with half the tasks again while the run of the merged tree would have too many jobs (task 1004: the
    train of 29 Dec found that out from its red run, an hour later). (what ``build`` says, why it took fewer or ''). The
    tasks left out keep their places at the front. One task alone rides whatever it says: nobody goes back for the size,
    that is ``tools/ci_layout.py``'s to mend."""
    got = build(main_sha, take, _version_fn(env, main_sha), env.today(), wt, trailer)
    all_, first = got["merged"], ""
    while len(got["merged"]) > 1:
        why = env.too_many_jobs(wt)
        first = first or why
        if not why:
            break
        if env.age() > FEWER_S:
            log(f"The train has too many jobs and there is no time left to build a smaller one: {why}")
            break
        keep = got["merged"][:len(got["merged"]) // 2]
        log(f"Tasks {', '.join(got['merged'])}: {why} – built again with {', '.join(keep)}.")
        less = build(main_sha, [e for e in take if e["task"] in keep], _version_fn(env, main_sha), env.today(), wt, trailer)
        got = dict(less, back={**got["back"], **less["back"]}, wait={**got["wait"], **less["wait"]})
    if got["merged"] == all_:
        return got, ""
    return got, f"{len(got['merged'])} of {len(all_)} tasks taken, the others wait in front: with all of them {first.partition(':')[0]}"


def _start(env, state, main_sha, now, k, trailer, log, drop=(), note="") -> int:
    take, back = _take(env, state, main_sha, k)
    if not take and not back:
        log("The waiting tasks still need their runs. The end of a Tests run wakes the train.")
        return 0
    hold, told, others = state.get("hold"), [], 0
    with env.worktree() as wt:
        got = None
        if take:
            try:
                got, fewer = _build_fitting(env, main_sha, take, wt, trailer, log)
                told += [f"{now} {fewer}"] if fewer else []
            except Later as exc:                          # git or GitHub, no task: nobody goes back, the step is red
                log(f"No train was built, every task keeps its place: {exc}")
                return 1
            except TrainError as exc:
                log(f"The train {UNWRITTEN}: {exc}")
                found = who_unwritten(env, main_sha, exc, take, wt, log)
                guilty = found["guilty"] if found else {}
                riders = exc.riders or [e["task"] for e in take]
                train = f"{now} the train (tasks {', '.join(riders)}) {UNWRITTEN}"
                named = exc.tasks or ([take[0]["task"]] if len(take) == 1 else [])
                if found and found["on_main"]:            # main's lists fail without any task: nobody goes back for it
                    line = (f"{MAIN_LISTS}, with no task on it {quoted(found['main'])} – nobody goes back, the tasks keep their "
                            "places until main is mended (by the claim path)")
                    if not state["log"] or MAIN_LISTS not in state["log"][-1]:
                        _write_state(env, lambda st: (st, [f"{now} {line}"]), "Merge train: main's lists")
                    log(line)
                    return LATER
                if guilty:
                    others = len(riders) - len(guilty)
                    back.update({t_: back_words(why) for t_, why in guilty.items()})
                    if others:
                        told = [f"{train}: {', '.join(guilty)} alone is the cause; the other {others} "
                                f"ride{'s' if others == 1 else ''}" if len(guilty) == 1 else
                                f"{train}: {', '.join(guilty)}, each alone, are the cause; the other {others} "
                                f"ride{'s' if others == 1 else ''}"]
                elif named:
                    back.update({t_: f"the train {UNWRITTEN}: {quoted(str(exc))}" for t_ in named})
                else:                                     # who is not clear: a smaller train next time
                    hold = max(1, len(take) // 2)
                    told = [f"{train} {quoted(str(exc))}, " + (
                        "who it is was not found in time" if found and found["late"] else
                        "each task alone can be written" if found and found["alone"] else
                        "no single task is the cause" if found else "no task named")
                        + f": the next train takes at most {hold}"
                        + (f" {RED_BEFORE}" if state.get("hold") and not limit_unwritten(state["log"]) else "")]
            if got:
                for t_, why in got["back"].items():
                    back[t_] = f"{why} – merge main into your branch{claude_hint(why)}, push, queue again"
        waits = (got or {}).get("wait") or {}
        lines = told + _send_back_lines(now, back) + [f"{now} task {t_} waits for the next train: {why}"
                                               for t_, why in waits.items()]
        if not got or not got["merged"]:
            if back and hold == state.get("hold") and limit_unwritten(state["log"]):
                hold = None                               # the smaller train did its work (task 0912): six again

            def change(st):
                new, _ = _without(back, state)(st)
                return dict(new, hold=hold), lines
            if not back and hold == state.get("hold"):
                log("Nothing ready (GitHub could not be asked about the first task) – the next step tries again.")
                return LATER
            ok, err = _write_state(env, change, "Merge train: tasks sent back")
            log("\n".join(lines))
            if ok and others and env.age() < GO_ON_S:
                raise GoOn(f"The train is built again without {', '.join(guilty)}.")
            return 0 if ok else 1
        version = got["version"]
        branch = f"train/{version}" if version else f"train/no-version-{now.replace(' ', '-').replace(':', '')}"
        ride = {"version": version or "no version", "branch": branch, "sha": got["head"], "tasks": got["merged"],
                "when": now, "reruns": 0}
        riding = [{x: v for x, v in e.items() if x != "head"} for e in take if e["task"] in got["merged"]]
        ok, err = _take_claim(env, state, main_sha, ride, riding, back, lines, drop, note)
        if not ok:
            log(f"Could not write the claim: {err}")
            return 1
        for n in range(TRIES):
            if n:
                env.pause(2 * n)
            ok, err = env.push_branch(got["head"], branch)
            if ok:
                break
        if not ok:
            log(f"The train branch {branch} could not be pushed: {err}")
            return 1
    log(f"Train {version or '(no version)'} on {branch}: tasks {', '.join(got['merged'])}"
        + (f"; sent back: {', '.join(back)}" if back else "")
        + (f"; waiting for the next train: {', '.join(waits)}" if waits else "") + ".")
    return 0


def _proven_sha(env, sha: str, branch: str) -> tuple[str, dict | None]:
    """The state of the train's commit: its own run, or – for a commit that only merged task-list changes (no run is
    started for it) – its first parent's. ('going' | 'green' | 'red' | 'none', run)."""
    for _ in range(5):
        run = env.run_of(sha, branch)
        if run:
            if run.get("status") != "completed":
                return "going", run
            return ("green" if run.get("conclusion") == "success" else "red"), run
        parent = git("rev-parse", "-q", "--verify", f"{sha}^1", cwd=env.cwd, check=False).stdout.strip()
        files = env.diff_files(parent, sha) if parent else []
        if not parent or not files or not _doc_only(files):
            return "none", None
        sha = parent
    return "none", None


NO_BRANCH = "its branch"                          # the train was claimed, but GitHub does not have its commit
NO_BRANCH_MAX, NO_BRANCH_MIN = 3, 60


def _branch_refused(env, log_lines: list[str]) -> str:
    """Why no new train is claimed now ('' = go on): the last ``NO_BRANCH_MAX`` trains, in a row, all stopped because
    their branch never reached GitHub. Every claim and every "wait again" is a push that wakes the next step, so without
    this the train went round for ever; it tries again after an hour, or by hand."""
    last = log_lines[-NO_BRANCH_MAX:]
    if len(last) < NO_BRANCH_MAX or not all(f" stopped: {NO_BRANCH} train/" in x for x in last):
        return ""
    when = re.match(r"(?:- )?(\d+ \w+ \d\d:\d\d) ", last[-1])
    age = env.minutes_since(when.group(1)) if when else None
    if age is not None and age > NO_BRANCH_MIN:
        return ""
    return (f"GitHub refused the train's branch {NO_BRANCH_MAX} times in a row – it tries again after {NO_BRANCH_MIN} "
            "minutes, or by hand (Run workflow)")


def _ride(env, state, t, main_sha, now, log) -> int:
    head = env.fetch_branch(t["branch"])
    if not head or head != t["sha"] and not env.is_ancestor(t["sha"], head):       # none, or an older train's (its number)
        if env.is_ancestor(t["sha"], main_sha):
            return _landed(env, t, t["sha"], now, log)     # landed, then its branch was deleted
        return _send_all_back(env, t, now, f"{NO_BRANCH} {t['branch']} " + ("is another train's" if head else "is gone"),
                              log)
    st, run = _proven_sha(env, t["sha"], t["branch"])
    if st == "going":
        log(f"Train {t['version']} ({', '.join(t['tasks'])}): run {run['id']} is going.")
        return 0
    if st == "none":
        age = env.minutes_since(t["when"])
        if age is not None and age > NO_RUN_MIN:
            return _send_all_back(env, t, now, f"{GITHUB_SAYS}: no test run started for {t['sha'][:7]} on {t['branch']} in "
                                  f"{NO_RUN_MIN} min", log)
        log(f"Train {t['version']}: no run yet for {t['sha'][:7]} on {t['branch']}.")
        return 0
    if st == "green":
        ok, why = env.proven(run)
        if not ok:
            st = "red"
            log(f"Train {t['version']}: {why}")
    if st == "green":
        return _land(env, state, t, main_sha, now, log)
    return _red(env, state, t, run, now, log)


def _land(env, state, t, main_sha, now, log) -> int:
    """Fast-forward main to the green train; refused because main moved just then: once more at once (task 0835j)."""
    for n in range(TRIES):
        if n:
            env.pause(2 * n)
            main_sha = _main_now(env, log)
        code = _land_once(env, state, t, main_sha, now, log)
        if code != AGAIN:
            return code
    log(f"main was pushed to {TRIES} times in a row just before the fast-forward: train {t['version']} still rides.")
    return AGAIN


def _land_once(env, state, t, main_sha, now, log) -> int:
    lost = _holds_claim(env, t)
    if lost:
        if env.is_ancestor(t["sha"], main_sha):          # landed already (the state write after it was lost)
            return _landed(env, t, main_sha, now, log)
        # never land without the claim: a session may hold the same number now (task 0438's take-over)
        return _send_all_back(env, t, now, lost + " – not landed", log, free=False)
    target = t["sha"]
    if not env.is_ancestor(main_sha, t["sha"]):
        # main moved since the train left. Only by the task list (queue lines, the claim, a lead's TASKS.md edit – the
        # claim keeps code off main meanwhile): merge it in and land that; its diff to the green commit is task-list
        # only, so main's run is a docs run on the green one (as a session does it). Anything else: test again.
        brought = env.diff_files(env.merge_base(main_sha, t["sha"]), main_sha)
        with env.worktree() as wt:
            git("checkout", "-q", "--detach", t["sha"], cwd=wt)
            install_driver(wt)
            try:
                left = _merge(wt, main_sha, "Train: main moved – merged in again")
            except Later as exc:
                log(f"The green train waits: {exc} – the next step tries again.")
                return 1
            if left:
                return _send_all_back(env, t, now, f"main moved and conflicts with the train in "
                                      f"{', '.join(left[:3])}", log)
            if landed_rows(wt, t["tasks"], t["version"]):     # main has a row of them again
                git("commit", "-q", "-a", "--amend", "--no-edit", cwd=wt)
            head = git("rev-parse", "HEAD", cwd=wt).stdout.strip()
        ok, err = env.push_branch(head, t["branch"])
        if not ok:
            log(f"Could not push the train again: {err} – the next step tries again.")
            return 1
        if _doc_only(brought):
            target = head
        else:
            def change(st):
                if not st["train"] or st["train"]["branch"] != t["branch"]:
                    return st, []
                return dict(st, train=dict(st["train"], sha=head, reruns=0)), []
            ok, err = _write_state(env, change, f"Merge train {t['version']}: main merged in again")
            log(f"Train {t['version']}: main had moved ({', '.join(brought[:3])}) – merged in, pushed {head[:7]}; "
                "waiting for its run." + ("" if ok else f" (the train file could not be written: {err})"))
            return 0 if ok else 1
    ok, err = env.push_main_ff(target)
    if not ok:
        log(f"The fast-forward of main was refused ({err}).")
        return AGAIN
    return _landed(env, t, target, now, log)


def _landed(env, t, target, now, log) -> int:
    note = f"{now} train {t['version']} landed on main: tasks {', '.join(t['tasks'])} ({target[:7]})"

    def change(st):
        if st["train"] and st["train"]["branch"] != t["branch"]:
            return st, [note]
        return dict(st, train=None, riding=[]), [note]
    ok, err = _write_state(env, change, f"Merge train {t['version']}: landed, claim free",
                           merging=_drop_claim(env, t["branch"]))
    log(note + ("" if ok else f" (the train file could not be written: {err} – the next step writes it)"))
    return 0 if ok else 1


def _put_back(front: list[dict], st: dict) -> list[dict]:
    """The riders that wait again go to the front – unless the task queued a newer commit meanwhile (that one waits
    in its place)."""
    newer = {e["task"] for e in st["waiting"]}
    return [e for e in front if e["task"] not in newer] + st["waiting"]


def _send_all_back(env, t, now, why, log, free: bool = True) -> int:
    lines = [f"{now} train {t['version']} stopped: {why}; tasks {', '.join(t['tasks'])} wait again at the front"]

    def change(st):
        riders = st["riding"] if st["train"] and st["train"]["branch"] == t["branch"] else []
        return dict(st, waiting=_put_back(riders, st), train=None, riding=[]), lines
    ok, err = _write_state(env, change, f"Merge train {t['version']}: stopped" + (", claim free" if free else ""),
                           merging=_drop_claim(env, t["branch"]) if free else None)
    log("\n".join(lines) + ("" if ok else f" (could not write: {err})"))
    return 0 if ok else 1


def _red(env, state, t, run, now, log) -> int:
    import train_search
    text = env.failed_logs(run)
    failing = {("realapp:" + _realapp_key(f[8:])) if f.startswith("realapp:") else f for f in failing_names(text)}
    attempt = int(run.get("run_attempt") or 1)
    # pieces that ran out of time are tried again (task 1022: twice, wherever they stood – only those pieces run), also when
    # that was the re-run of another failure (task 0835j)
    allowed = GITHUB_RERUNS if only_github(text) else RERUNS if only_flaky(failing) or only_stopped(text) else 1
    if attempt - 1 < allowed and t.get("reruns", 0) < allowed:
        if env.rerun_failed(run):
            def change(st):
                if not st["train"] or st["train"]["branch"] != t["branch"]:
                    return st, []
                return dict(st, train=dict(st["train"], reruns=st["train"].get("reruns", 0) + 1)), []
            _write_state(env, change, f"Merge train {t['version']}: failed jobs re-run")
            log(f"Train {t['version']}: run {run['id']} red ({shown(failing, text)}) – failed jobs re-run.")
            return 0
    # who: each task's own changes since it left main
    main_sha = _main_now(env, log)
    entries = {e["task"]: e for e in state.get("riding", [])}
    changed, tests = {}, {}
    for x in t["tasks"]:
        e = entries.get(x)
        if e:
            env.fetch_branch(e["branch"])
        changed[x] = set(env.diff_files(env.merge_base(main_sha, e["sha"]), e["sha"])) if e else set()
        tests[x] = tests_of(changed[x]) if changed[x] else set()
    found = _search(env, t, f"{run['id']}/{attempt}", main_sha, text, entries, log)
    if found == GOING:
        return 0
    if found and found["guilty"]:
        return _guilty(env, t, run, found, now, log)
    now_state = read_train(env.main_text(TRAIN))
    if found:                                         # tried alone and green: the old rule does not blame it for them
        files = {x.split("::")[0] for x in found["tests"]}
        for x in found["cleared"]:
            tests[x] = tests[x] - files
            if not any(f.startswith("realapp:") for f in failing):         # the tracebacks are those tests' own
                changed[x] = set()
    plain = lambda ids: sorted({x.split("[")[0] for x in ids})          # the log's lines name a test without its case
    on_main = plain(found["on_main"]) if found else ()
    chance = plain(found["tests"]) if found and found["alone"] and len(t["tasks"]) == 1 else ()
    res = judge(t["tasks"], failing, text, tests, changed, now_state["log"], run["id"], on_main, chance)
    red = red_words(t, run["id"], shown(failing, text))
    lines = [f"{now} task {x} sent back: {red} – fix, push, wait for green, queue again" for x in res["back"]]
    front = ", ".join(res["again"])
    if res["looks"]:
        lines.append(f"{now} {red}: {LOOKS} ({', '.join(res['looks'][:3])} failed "
                     + (f"with task(s) {', '.join(res['others'][:6])} on board too)" if res["others"] else
                        "on main alone too)" if set(res["looks"]) & set(on_main) else
                        "on the train, but pass with the task alone)" if set(res["looks"]) & set(chance) else
                        "on trains with no task in common)")
                     + (f" – tasks {front} wait again in front" if res["again"] else "")
                     + (f", at most {res['hold']} on the next train" if res["hold"] else "")
                     + (" – NO NEW TRAIN until main has new code (the fix goes in by the claim path) or a step is "
                        "started by hand" if res["stop"] else ""))
    elif res["hold"]:
        lines.append(f"{now} {red}, no single task named: the next train takes at most {res['hold']}"
                     + (" (with each task alone the test passes)" if found and found["alone"] else
                        train_search.unknown_words(found, found["id"]) if found else ""))
    elif not res["back"]:
        lines.append(f"{now} {red}: no test failed – tasks {front} wait again in front"
                     + (f" – NO NEW TRAIN, the {GITHUB_TRAINS if only_github(text) else STOPPED_TRAINS}rd in a row: look at "
                        "GitHub's machines and at the pieces named here, then start a step by hand"
                        if res["stop"] else ""))

    return _end_red(env, t, res["again"], res["hold"], {"run": str(run["id"]), "when": now} if res["stop"] else None, lines, log)


def _end_red(env, t, again: list[str], hold, mark, lines: list[str], log) -> int:
    """Write a red train's end: ``again`` wait in front, the rest of its riders left, its claim is free."""
    def change(st):
        riders = st["riding"] if st["train"] and st["train"]["branch"] == t["branch"] else []
        front = [e for e in riders if e["task"] in again]
        return dict(st, waiting=_put_back(front, st), train=None, riding=[], hold=hold,
                    main_red=mark or st.get("main_red")), lines
    ok, err = _write_state(env, change, f"Merge train {t['version']}: red, claim free",
                           merging=_drop_claim(env, t["branch"]))
    log("\n".join(lines) + ("" if ok else f" (could not write: {err})"))
    return 0 if ok else 1


GOING = "going"


def _search(env, t, key: str, main_sha: str, text: str, entries: dict, log):
    """Task 0902: the failing tests on main alone and with each rider alone (``train_search``). None = no search, or no
    answer from it: the old way; ``GOING`` = it runs (or was started now): its end wakes the next step; else its
    ``verdict``. The train keeps its claim meanwhile, 12 minutes at most."""
    import train_search
    tests = train_search.wanted(text)
    riders = {x: entries[x]["sha"] for x in t["tasks"] if x in entries}
    if not tests or len(riders) < len(t["tasks"]):
        return None
    try:
        s_ = env.search_of(key)
        if s_ is None:
            if not env.start_search(key, main_sha, tests, riders):
                log("The search for the task that did it could not be started – judged without it.")
                return None
            for _ in range(8):                            # GitHub lists a started run after some seconds
                env.pause(5)
                s_ = env.search_of(key)
                if s_:
                    break
            else:
                log("The search for the task that did it does not show up – judged without it.")
                return None
        if s_["status"] != "completed":
            if s_["minutes"] > train_search.MAX_MIN:
                log(f"The search {s_['id']} has no answer after {s_['minutes']:.0f} min – judged without it.")
                env.stop_search(s_["id"])
                return None
            log(f"Train {t['version']}: {', '.join(tests)} failed – search {s_['id']} tries main and each of "
                f"{', '.join(t['tasks'])} alone.")
            return GOING
        return dict(train_search.verdict(t["tasks"], tests, env.search_answers(s_["id"])), id=s_["id"], tests=tests)
    except (Later, RuntimeError, KeyError, ValueError, TypeError, AttributeError) as exc:
        log(f"The search for the task that did it could not be read ({str(exc)[:200]}) – judged without it.")
        return None


def _guilty(env, t, run, found: dict, now: str, log) -> int:
    """The tasks that fail a test alone, on a main that passes it, go back with the test's own words; the others ride
    again at once, together. (Never the words ``red_history`` counts: this red says nothing about main or the test.)"""
    again = [x for x in t["tasks"] if x not in found["guilty"]]
    lines = [f"{now} task {x} sent back: {test} fails on main with this task alone, and passes on main without it «"
             + words.replace("«", '"').replace("»", '"') + f"» (train {t['version']}, run {run['id']}, search {found['id']}) – "
             "merge main into your branch, fix, push, wait for green, queue again" for x, (test, words) in found["guilty"].items()]
    if again:
        lines.append(f"{now} train {t['version']}: tasks {', '.join(again)} wait again in front, together")
    return _end_red(env, t, again, None, None, lines, log)


def _dry_step(env, main_sha, entries, k, trailer, log) -> int:
    take, back = [], {}
    for e in entries:
        if len(take) >= k:
            break
        try:
            sha, why = _ready(env, e, main_sha)
        except Later as exc:
            back[e["task"]] = f"GitHub could not be asked ({exc})"
            continue
        if why:
            back[e["task"]] = why
        elif not sha:
            back[e["task"]] = "waits for its run"
        else:
            take.append(dict(e, head=sha))
    for t_, why in back.items():
        log(f"dry: task {t_} left out: {why}")
    if not take:
        log("dry: no task ready – nothing built." if entries else "dry: no task given and none waiting – nothing "
            "built (the App's key and the checkout worked).")
        return 1 if entries else 0
    t0 = time.monotonic()
    note = "Dry run of the merge train (task 0584d): built and tested, never merged into main"
    with env.worktree() as wt:
        try:
            got = build(main_sha, take, _version_fn(env, main_sha), env.today(), wt,
                        note + ("\n\n" + trailer if trailer else ""))
        except Later as exc:
            log(f"dry: no train was built: {exc}")
            return 1
        except TrainError as exc:
            log(f"dry: the train {UNWRITTEN}: {exc}" + (f" (tasks {', '.join(exc.tasks)})" if exc.tasks else ""))
            found = who_unwritten(env, main_sha, exc, take, wt, log)
            for t_, why in (found["guilty"] if found else {}).items():
                log(f"dry: task {t_} would go back: {back_words(why)}")
            return 1
        secs = time.monotonic() - t0
        for t_, why in got["back"].items():
            log(f"dry: task {t_} would go back: {why}")
        for t_, why in got.get("wait", {}).items():
            log(f"dry: task {t_} would wait for the next train: {why}")
        if not got["merged"]:
            log("dry: nothing merged.")
            return 1
        branch = "train/dry-" + env.now().replace(" ", "-").replace(":", "")
        ok, err = env.push_branch(got["head"], branch)
    log(f"dry: built {got['version'] or 'no version'} from tasks {', '.join(got['merged'])} in {secs:.0f} s; "
        + (f"pushed {branch} ({got['head'][:7]}) – its Tests run is the dry run" if ok else f"push failed: {err}"))
    return 0 if ok else 1


# ------------------------------------------------------------------------------------------ the session's side

def no_version_problem(env, sha: str, main_sha: str) -> str:
    """'' or why a --no-version task cannot land without a version: a "next" stamp, a changes/ file or a changed test
    tour set in its green commit (what stamps.py --land refuses for a 'no version' claim), read against the record
    where it left main."""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import stamps
    with env.worktree() as wt:
        git("checkout", "-q", "--detach", sha, cwd=wt)
        try:
            stamps.stamp(wt, "", since_v="", main_ref=env.merge_base(main_sha, sha), today=env.today(), cwd=wt,
                         no_version=True)
        except ValueError as exc:
            return str(exc)
        except Exception:                      # a tree without the tour (the tests' small repos): nothing to refuse
            return ""
    return ""


def also_problems(env, task: str, also: list[str], sha: str, head: str, main_sha: str) -> list[str]:
    """Task 0915: ``task``'s branch holds other finished tasks (``also``), which land with it. [] or what would leave one of
    them without its row and its version. The train itself knows nothing of them: it writes What's new and the number
    from every changes/ file it finds, and gives a "train" row the version whose heading names the task – so each needs its
    changes/ file, or its number in brackets in the title of ``task``'s own, and one row under Done in the report push."""
    import stamps
    import task_list
    show = lambda at, path: git("show", f"{at}:{path}", cwd=env.cwd, check=False).stdout
    done = lambda text: task_list.parse(text)[1].get(task_list.DONE)
    out = []
    try:
        text = show(head, task_list.PATH)
        mine, mains = done(text), done(show(main_sha, task_list.PATH))
        title = stamps.read_fragment(show(sha, f"{stamps.CHANGES}/{task}.md"))[0]
    except ValueError as exc:
        return [str(exc)]
    st = read_train(env.main_text(TRAIN))
    named = task_list.versions(f"## 0.0.0 – {title}")
    rows = lambda table, t: [r for r in (table.rows.values() if table else ()) if task_list.number(r) == t]
    last = lambda row: task_list.cells(row)[-1].strip()
    for t in also:
        if not re.fullmatch(TASK_NO, t):
            out.append(f"{t} is no task number")
            continue
        if t == task or also.count(t) > 1:
            out.append(f"{t} is named twice")
        if any(e["task"] == t for e in st["waiting"] + st["riding"]):
            out.append(f"task {t} is in the train's list itself")
        landed_ = [r for r in rows(mains, t) if task_list.VERSION.search(last(r))]
        if landed_:
            out.append(f"task {t} is on main already ({last(landed_[0])})")
            continue
        row = rows(mine, t)
        if len(row) != 1 or not task_list.TRAIN_WORD.match(last(row[0])):
            out.append(f"task {t} needs one row under Done in TASKS.md with the version \"train\" (report push)")
        elif len(task_list.landed(text, [t], "0.0.0").splitlines()) < len(text.splitlines()):
            out.append(f"task {t} still has its row in the open lists: take it out there")
        if show(sha, f"{stamps.CHANGES}/{t}.md"):
            bad = fragment_problem(env, sha, t)
            if bad:
                out.append(bad)
        elif t not in named:
            out.append(f"task {t} has no changes/{t}.md: name it in brackets in the title of changes/{task}.md, or it lands "
                       "without a version")
    names = git("ls-tree", "--name-only", sha, f"{stamps.CHANGES}/", cwd=env.cwd).stdout.split()
    for n in names:
        m = stamps.FRAGMENT.match(os.path.basename(n))
        if m and m.group("task") not in (task, *also):
            out.append(f"{n} rides along: add {m.group('task')} to --also, or take the file out when that task has landed")
    return list(dict.fromkeys(out))


def queue(task: str, branch: str, no_version: bool, env=None, log=print, as_merged: bool = False, also=(),
          when_green: bool = False) -> int:
    """``--queue``: a proven run, or with --when-green a full run in progress, gets one line on main.
    ``also``: other finished tasks this branch holds. 0 = queued (end the turn), 1 = not (it says why)."""
    env = env or Env()
    try:
        main_sha = env.fetch_main()
        head = env.fetch_branch(branch)
        if not head:
            log(f"The branch {branch} is not on GitHub: push it first.")
            return 1
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        sha, run = green_commit(env, branch, head)    # the report push (task list only) gets no run: its parent's counts
        if not run:
            log(f"No test run for {sha[:7]} on {branch}: push with [full run] and wait for green first.")
            return 1
        waiting = when_green and run.get("status") in ACTIVE_RUN and run.get("conclusion") is None
        if waiting:
            if "[full run]" not in git("log", "-1", "--format=%B", sha, cwd=env.cwd).stdout:
                log("Not queued: --when-green needs [full run] in the tested commit's message.")
                return 1
        else:
            ok, why = env.proven(run)
            if not ok:
                log(f"Not queued: {why}. The train takes a green [full run] (or catch-up) only.")
                return 1
    except (Later, RuntimeError) as exc:
        log(f"GitHub could not be asked just now ({str(exc)[:200]}): run --queue again in a minute.")
        return 1
    import stamps
    if no_version:
        bad = no_version_problem(env, sha, main_sha)
        if bad:
            log(f"Not queued with --no-version: {bad}. Write changes/{task}.md (changes/README.md) and queue without "
                "--no-version.")
            return 1
    else:
        files = env.diff_files(env.merge_base(main_sha, sha), sha)
        if f"{stamps.CHANGES}/{task}.md" not in files:
            kind = "tested" if waiting else "green"
            log(f"Not queued: no changes/{task}.md in the {kind} commit – write What's new there "
                "(changes/README.md), or queue with --no-version when nothing the owner sees changed.")
            return 1
        bad = fragment_problem(env, sha, task)
        if bad:
            log(f"Not queued: {bad}.")
            return 1
    if also:
        bad = (["--also needs What's new: not with --no-version"] if no_version
               else also_problems(env, task, list(also), sha, head, main_sha))
        if bad:
            log("Not queued:\n  " + "\n  ".join(bad))
            return 1
    import shared_lists
    lost = shared_lists.lost_by_hand(env.cwd, head, main_sha)       # task 0792: the merges of main made on the branch
    if lost:
        log(("Left out on purpose (--as-merged):" if as_merged else "Not queued: a merge of main on this branch lost")
            + "\n  " + "\n  ".join(lost[:12]) + ("" if as_merged else "\nPut it back in and run [full run] again – or, when it "
                                               "was taken out on purpose, queue with --as-merged and say why in the report."))
        if not as_merged:
            return 1
    entry = {"task": task, "branch": branch, "sha": sha, "run": str(run["id"]), "no_version": no_version,
             "when": env.now()}
    if waiting:
        entry.update(queued_head=head, since=entry["when"])
    said = []

    def change(st):
        said.clear()
        if st["train"] and task in st["train"]["tasks"]:
            rider = next((e for e in st["riding"] if e["task"] == task), None)
            if rider and rider["sha"] == sha:
                said.append("riding")
                return st, []
            said.append("newer")                 # a fix pushed after it got on: it waits for the next train
        return train_enqueue(st, entry), []
    ok, err = _write_state(env, change, f"Merge train: task {task} queued" + (f", with {', '.join(also)}" if also else ""))
    if not ok:
        log(f"Could not write tasks/TRAIN.md on main: {err}")
        return 1
    if said == ["riding"]:
        log(f"Task {task} is on train {read_train(env.main_text(TRAIN))['train']['version']} now with this commit "
            f"({sha[:7]}): nothing to do. End the turn.")
        return 0
    st = read_train(env.main_text(TRAIN))
    pos = [e["task"] for e in st["waiting"]].index(task) + 1
    extra = (" It rides now with an older commit; this one waits for the next train." if said == ["newer"] else "")
    if waiting:
        extra += " The task waits for its run."
    tested = "tested commit" if waiting else "green run"
    report = "" if head != sha else (f" (No report push after the {tested}: the train takes the branch as it is "
                                     "– the report push comes BEFORE --queue.)")
    log(f"QUEUED for the merge train: task {task}{' with ' + ', '.join(also) if also else ''} ({sha[:7]}, run {run['id']}), place {pos}.{extra}{report} End the "
        "turn: nothing pushed after this rides along – the train merges the branch as it is now, or sends it back "
        "with a line in tasks/TRAIN.md.")
    return 0


def task_for_branch(env, branch: str) -> str:
    """The task number of a branch: its line in tasks/QUEUE.md or tasks/TRAIN.md on main (a web session's branch name
    has none), else from its name (task/NNNN-…, or a number standing alone in it), else the name itself."""
    known = {e["branch"]: e["task"] for e in env.cs.read_queue(env.main_text(env.cs.QUEUE))}
    known.update({e["branch"]: e["task"] for e in read_train(env.main_text(TRAIN))["waiting"]})
    m = re.search(rf"(?<![0-9a-z]){TASK_NO}(?![0-9])", branch)
    return known.get(branch) or env.cs.task_of_branch(branch) or (m.group(0) if m else branch)


def train_waits(state: dict, merging: str, queue_text: str, now=None) -> str:
    """Task 0584e (lead's addition): why the next train cannot start, read from main's files alone (no GitHub ask):
    a version claim held (by a session of the claim path, or a train claim with no train), or tasks of the claim path
    still waiting in tasks/QUEUE.md (lines renewed within ci_status.QUEUE_STALE_MIN). '' = nothing holds it back, or no
    task waits for the train. ``--queued`` shows it, so the train never waits for hours without saying so."""
    if state["train"] or not state["waiting"]:
        return ""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import datetime as dt
    import ci_status as cs
    now = now or dt.datetime.now(dt.timezone.utc)

    def since(when):
        t = cs.claim_time(when, now)
        if t is None:
            return when
        mins = int((now - t).total_seconds() // 60)
        return f"{when}, {mins // 60} h {mins % 60:02d} min ago" if mins >= 60 else f"{when}, {mins} min ago"

    held = []
    for _line, c, _ in cs.claim_blocks(merging or ""):
        if c.get("unreadable"):
            held.append(f"an unreadable claim line («{c['unreadable']}»)")
        else:
            held.append(f"task {c['task']} ({c['branch']}, {c['version']}, claimed {since(c['when'])})")
    if held:
        return ("THE TRAIN WAITS: the version claim is held by " + "; ".join(held) + " – the claim path goes first; "
                "a claim quiet for 45 min, or whose task merged, is freed by the next train step.")
    waiting = [e for e in cs.read_queue(queue_text or "") if not cs.entry_gone(e, now)]
    if waiting:
        first = waiting[0]
        return (f"THE TRAIN WAITS: {len(waiting)} task(s) of the claim path wait in {cs.QUEUE} (task {first['task']} "
                f"first, queued {since(first['when'])}, seen {first['seen']}) – they go first; a line not renewed for "
                f"{cs.QUEUE_STALE_MIN} min stops counting.")
    return ""


def main_lost_line(env) -> str:
    """Task 0914: the first line of ``--queued`` when main has lost its files; '' = it is whole."""
    try:
        lost = lost_files(env, git("rev-parse", "origin/main", cwd=env.cwd).stdout.strip(),
                          read_train(env.main_text(TRAIN))["log"])
    except (Later, RuntimeError) as exc:
        return f"(Whether main has all its files could not be looked up: {str(exc)[:200]})"
    return (f"NO TRAIN: {lost_words(lost)} (such as {', '.join(lost['files'][:3])}). Put them back first; nobody goes back "
            f"and the train goes on by itself then ({MEANT_SO}).") if lost else ""


def _progress(env, e):
    if not e.get("queued_head"):
        return ""
    words = " · waits for its run"
    if env is None:
        return words
    try:
        jobs = env.cs._jobs(env.cs.gh, e["run"], latest=True)
        if jobs:
            left = sum(j["status"] != "completed" for j in jobs)
            return f"{words}, {left} of {len(jobs)} jobs open"
    except (Later, RuntimeError, KeyError, OSError, ValueError):
        pass
    return words + ", job count unknown"


def describe_train(text: str, merging: str = "", queue_text: str = "", now=None, lost: str = "", env=None) -> list[str]:
    """``lost``: ``main_lost_line`` – it stands first."""
    st = read_train(text)
    out = [lost] if lost else []
    if st["train"]:
        t = st["train"]
        out.append(f"On the train: {t['version']} · {t['branch']} · tasks {', '.join(t['tasks'])} · started {t['when']}"
                   + (f" · re-runs {t['reruns']}" if t["reruns"] else ""))
    if _any_tasks_mark(st):
        out.append(f"NO NEW TRAIN: a test failed in run {st['main_red']['run']} whatever tasks rode (since "
                   f"{st['main_red']['when']}) – {LOOKS}. The train starts again when main has new code (the fix goes in "
                   "by the claim path) or by hand: Actions → Merge train → Run workflow.")
    elif st["main_red"]:
        out.append(f"NO NEW TRAIN: main's run {st['main_red']['run']} is red (since {st['main_red']['when']}) – the "
                   "fix goes in by the claim path; the train starts again when main's run is green.")
    if st["hold"]:
        out.append(f"The next train takes at most {st['hold']} ({limit_why(st['log'])}).")
    if not st["main_red"]:
        why = train_waits(st, merging, queue_text, now)
        if why:
            out.append(why)
    out.append(f"Waiting ({len(st['waiting'])}):" if st["waiting"] else "Nothing waits for the train.")
    for i, e in enumerate(st["waiting"], 1):
        out.append(f"  {i}. task {e['task']} · {e['branch']} · {e['sha'][:7]} · run {e['run']} · queued {e['when']}"
                   + (" · no version" if e["no_version"] else "") + _progress(env, e))
    if st["log"]:
        out.append("Last left:")
        out += ["  " + x[2:] for x in st["log"][-5:]]
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--merge-driver", nargs="+", metavar="O A B [P]")
    ap.add_argument("--install-driver", action="store_true")
    ap.add_argument("--recount", action="store_true", help="after a clean git merge: add up equal raises")
    ap.add_argument("--settle", action="store_true",
                    help="in a merge git stopped: settle the lists every task writes again (tools/shared_lists.py)")
    ap.add_argument("--queue", action="store_true", help="queue this branch for the merge train (after a green run)")
    ap.add_argument("--when-green", action="store_true", help="--queue: wait in line during a [full run]")
    ap.add_argument("--queued", action="store_true", help="show tasks/TRAIN.md on main")
    ap.add_argument("--red", metavar="RUN_ID", help="what the train reads from a red run: its failing tests (read only)")
    ap.add_argument("--waits", action="store_true", help="exit 0 when a task waits for the train in this checkout's "
                    "tasks/TRAIN.md (the workflow: does this step build one?)")
    ap.add_argument("--step", action="store_true", help="one train step (the workflow runs it)")
    ap.add_argument("--no-start", action="store_true", help="with --step: look after a riding train, start no new one")
    ap.add_argument("--by-hand", action="store_true", help="with --step: a person started it – also try again when a "
                    "test failed whatever tasks rode")
    ap.add_argument("--dry", action="store_true", help="with --step: build + push train/dry-<time>, never main")
    ap.add_argument("--branches", default="", help="with --dry: these branches (their heads) instead of the queue")
    ap.add_argument("--k", type=int, default=K, help=f"tasks per train at most (default {K})")
    ap.add_argument("--task", default="", help="--queue on a branch not named task/NNNN-…")
    ap.add_argument("--also", default="", metavar="NNNN,NNNN", help="--queue: other finished tasks this branch holds")
    ap.add_argument("--no-version", action="store_true", help="--queue: nothing the owner sees changed")
    ap.add_argument("--as-merged", action="store_true", help="--queue: what a merge of main on this branch left out of "
                    "the lists (tools/shared_lists.py) was left out on purpose")
    ap.add_argument("--trailer", action="append", default=[], help="a line for the train's commit message")
    a = ap.parse_args(argv)
    if a.when_green and not a.queue:
        ap.error("--when-green needs --queue")
    if a.merge_driver:
        return merge_driver(*a.merge_driver)
    if a.install_driver:
        install_driver()
        print("merge driver 'frcounts' installed in this clone's .git/config")
        return 0
    if a.waits:
        p = os.path.join(ROOT, TRAIN)
        state = read_train(open(p, encoding="utf-8").read() if os.path.exists(p) else "")
        return 0 if state["waiting"] and not state["train"] else 1
    if a.red:
        env = Env()
        text = env.failed_logs(env.cs.gh(f"repos/{env.cs.REPO}/actions/runs/{a.red}"))
        failing = {("realapp:" + _realapp_key(f[8:])) if f.startswith("realapp:") else f for f in failing_names(text)}
        print(f"run {a.red}: {shown(failing, text)}")
        for job, why in github_pieces(text):
            print(f"  {GITHUB_SAYS}: {job} – {why}")
        if only_github(text):
            print("  Nothing else is red: \"Re-run failed jobs\" on the run's page runs only these again.")
        return 0 if failing or stopped_pieces(text) or github_pieces(text) else 1
    if a.settle:
        return settle(os.getcwd() if os.path.exists(os.path.join(os.getcwd(), ".git")) else ROOT)
    if a.recount:
        files = recount_merge()
        print("recount changed: " + ", ".join(files) if files else "recount: nothing to change")
        return 0
    if a.queued:
        git("fetch", "-q", "origin", "main:refs/remotes/origin/main", check=False)
        env = Env()
        print("\n".join(describe_train(*map(env.main_text, (TRAIN, MERGING, env.cs.QUEUE)), lost=main_lost_line(env), env=env)))
        return 0
    if a.queue:
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import ci_status
        branch = git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
        task = a.task or ci_status.task_of_branch(branch)
        if not task:
            print("On a branch not named task/NNNN-…: give --task NNNN.")
            return 1
        return queue(task, branch, a.no_version, as_merged=a.as_merged, when_green=a.when_green,
                     also=[x.strip() for x in a.also.split(",") if x.strip()])
    if a.step:
        env = Env()
        entries = None
        if a.branches:
            entries = []
            env.fetch_main()
            for b in [x.strip() for x in a.branches.split(",") if x.strip()]:
                head = env.fetch_branch(b)
                sha, run = green_commit(env, b, head) if head else ("", None)
                task = task_for_branch(env, b)
                entries.append({"task": task, "branch": b, "sha": sha or "0" * 40,
                                "run": str(run["id"]) if run else "0", "no_version": False, "when": env.now()})
        return step(env, k=a.k, dry=a.dry, entries=entries, trailer="\n".join(a.trailer),
                    start=not a.no_start, by_hand=a.by_hand)
    ap.print_help()
    return 0

if __name__ == "__main__":
    sys.exit(main())
