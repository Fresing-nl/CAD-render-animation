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
    python3 tools/merge_train.py --queue [--no-version]   # a session, after its green [full run] (then end the turn)
    python3 tools/merge_train.py --queued                 # the train's waiting list, the train on its way, the log
    python3 tools/merge_train.py --step                   # one step of the train (the workflow runs it)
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

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERSION_FILES = ("fresing_render/__init__.py", "fresing_render/blender_manifest.toml")
VERSION_LINE = re.compile(r'^(__version__ = "|version = ")(\d+\.\d+\.\d+)(")\s*$')
#: the files .gitattributes gives ``merge=frcounts`` (tests/test_merge_driver.py compares the two lists)
DRIVER_FILES = ("tools/ci_check_pccheck.py", "tools/ci_real_app.py", "fresing_render/__init__.py",
                "fresing_render/blender/tour.py", "fresing_render/pccheck/checks.py", "fresing_render/core/functions/*.py")
#: the files ``recount`` looks at (counts, not version lines)
COUNT_FILES = ("tools/ci_check_pccheck.py", "tools/ci_real_app.py")


def git(*args, cwd: str = ROOT, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, check=check)


TOKEN = re.compile(r"\d+|\w+|\s+|.", re.S)


def _edits(base: list[str], side: list[str]) -> list[tuple[int, int, list[str]]]:
    """(i1, i2, replacement) for each change from base to side, in base token positions."""
    sm = difflib.SequenceMatcher(None, base, side, autojunk=False)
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
    tb = TOKEN.findall(base)
    ea, eb = _edits(tb, TOKEN.findall(ours)), _edits(tb, TOKEN.findall(theirs))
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
    lines that meet – fast on big files. None when a meeting cannot be settled."""
    lb, la, lt = (x.splitlines(keepends=True) for x in (base, ours, theirs))
    ea, eb = _edits(lb, la), _edits(lb, lt)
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


CONFLICT = re.compile(r"^<<<<<<< .*\n(?P<a>(?:.*\n)*?)\|\|\|\|\|\|\| .*\n(?P<o>(?:.*\n)*?)=======\n(?P<b>(?:.*\n)*?)"
                      r">>>>>>> .*\n", re.M)


def merge_files(base: str, ours: str, theirs: str) -> tuple[str, int]:
    """(merged text, conflicts left). git merge-file makes the hunks; each conflicting hunk is settled by
    ``_version_hunk`` or ``merge_text``, else kept with its markers."""
    with tempfile.TemporaryDirectory() as d:
        paths = []
        for name, txt in (("ours", ours), ("base", base), ("theirs", theirs)):
            p = os.path.join(d, name)
            with open(p, "w", encoding="utf-8", newline="") as fh:
                fh.write(txt)
            paths.append(p)
        r = subprocess.run(["git", "merge-file", "-p", "--diff3", *paths], capture_output=True, text=True)
    text, left = r.stdout, 0

    def settle(m):
        nonlocal left
        a, o, b = m.group("a"), m.group("o"), m.group("b")
        v = _version_hunk(o.splitlines(), a.splitlines(), b.splitlines())
        if v is not None:
            return "".join(x + "\n" for x in v)
        got = merge_text(o, a, b)
        if got is None:
            left += 1
            return m.group(0)
        return got

    return CONFLICT.sub(settle, text), left


def merge_driver(o: str, a: str, b: str, path: str = "") -> int:
    """git's merge driver: %O %A %B (%P); the result goes into %A; exit 0 = settled, 1 = conflicts left.
    In the count files two equal raises are added too (git itself would merge them into one)."""
    read = lambda p: open(p, encoding="utf-8", newline="").read()
    base, ours, theirs = read(o), read(a), read(b)
    text, left = None, 0
    if path.replace("\\", "/") in COUNT_FILES:
        text = merge_lines(base, ours, theirs, add_same=True)
    if text is None:
        text, left = merge_files(base, ours, theirs)
    with open(a, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)
    return 1 if left else 0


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


# ------------------------------------------------------------------------------------------ task 0584d: the train
# The waiting list is its own file, tasks/TRAIN.md (not tasks/QUEUE.md): a session still on the claim path runs its own
# checked-out ci_status.py, whose write_queue() rewrites QUEUE.md whole and would drop any line it does not know.

TRAIN = "tasks/TRAIN.md"
MERGING = "tasks/MERGING.md"
K = 6                                             # tasks per train at most (study 0584: 6 at a 15-min run = ~250 a day)
RERUNS = 2                                        # a red train's failed jobs are re-run at most this often ...
NO_RUN_MIN = 20                                   # a train pushed this long ago with no run: something is wrong
TASK_NO = r"\d{4}(?:[a-z][a-z0-9]*)?"             # = ci_status.TASK_NO (task 0654)
WHEN = r"\d{1,2} \w{3} \d{1,2}:\d{2}"
WAIT_LINE = re.compile(rf"^task (?P<task>{TASK_NO}) · (?P<branch>\S+) · (?P<sha>[0-9a-f]{{40}}) · run (?P<run>\d+)"
                       rf"(?P<nv> · no version)? · queued (?P<when>{WHEN})\s*$")
RIDE_LINE = re.compile(rf"^train (?P<version>\d+\.\d+\.\d+|no version) · (?P<branch>train/\S+) · (?P<sha>[0-9a-f]{{40}})"
                       rf" · tasks (?P<tasks>{TASK_NO}(?:, {TASK_NO})*) · started (?P<when>{WHEN})"
                       rf"(?: · re-runs (?P<reruns>\d+))?\s*$")
HOLD_LINE = re.compile(r"^next train: at most (?P<n>\d+) tasks?\b")
WAIT_HEAD, RIDE_HEAD, LOG_HEAD = "## Waiting", "## On the train", "## Left the train"
LOG_KEEP = 30
TRAIN_HEAD = (
    "# Merge train – green tasks waiting to merge (task 0584d)\n\n"
    "A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow\n"
    "\"Merge train\" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,\n"
    "writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that\n"
    "does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.\n"
    "`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.\n"
    "Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).\n")
#: every failing test here is known to fail now and then on a slow runner (memory of tasks 0579c – 0695): a train whose
#: failures are all among them gets a second re-run before anyone is sent back
FLAKY = ("tests/test_lifting_path_app.py", "tests/test_lead_bars.py", "tests/test_project_files.py",
         "tests/test_drum_side_0409_independent.py", "liftdrawing", "lessoni", "switch", "quiet")
DOC_PATHS = ("TASKS.md", "tasks/")                # a conflict only here is settled for the task (its own row)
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
    out = {"waiting": [], "train": None, "riding": [], "hold": None, "log": []}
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
        if part == LOG_HEAD and s_.startswith("- "):
            out["log"].append(s_)
    return out


def format_wait(e: dict) -> str:
    return (f"task {e['task']} · {e['branch']} · {e['sha']} · run {e['run']}"
            + (" · no version" if e.get("no_version") else "") + f" · queued {e['when']}")


def format_ride(t: dict) -> str:
    return (f"train {t['version']} · {t['branch']} · {t['sha']} · tasks {', '.join(t['tasks'])} · started {t['when']}"
            + (f" · re-runs {t['reruns']}" if t.get("reruns") else ""))


def write_train(state: dict, log_add=()) -> str:
    log = (state.get("log", []) + [f"- {x}" for x in log_add])[-LOG_KEEP:]
    out = TRAIN_HEAD + "\n" + WAIT_HEAD + "\n\n" + "".join(format_wait(e) + "\n" for e in state["waiting"])
    ride = ([format_ride(state["train"])] + [format_wait(e) for e in state.get("riding", [])]
            if state.get("train") else []) + (
        [f"next train: at most {state['hold']} task{'s' if state['hold'] != 1 else ''} (a red train named no task)"]
        if state.get("hold") else [])
    if ride:
        out += "\n" + RIDE_HEAD + "\n\n" + "".join(x + "\n" for x in ride)
    if log:
        out += "\n" + LOG_HEAD + "\n\n" + "".join(x + "\n" for x in log)
    return out


def train_enqueue(state: dict, entry: dict) -> dict:
    """A task queued again (a new green commit) keeps its place; a new one goes to the end. A task on the train now
    is refused by the caller, not here."""
    w = list(state["waiting"])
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

def _settle_docs(cwd: str) -> list[str]:
    """In a merge stopped on conflicts: every conflicted file under DOC_PATHS is settled – edits of neighbouring lines
    (two tasks' rows in TASKS.md) both kept, an edit of the same line takes the incoming task's (git merge-file
    --theirs; the rest of main's edits stay). Returns the conflicted files left (not documents)."""
    left = []
    for f in git("diff", "--name-only", "--diff-filter=U", cwd=cwd).stdout.split():
        if not (f == DOC_PATHS[0] or f.startswith(DOC_PATHS[1])):
            left.append(f)
            continue
        stages = {n: git("show", f":{n}:{f}", cwd=cwd, check=False) for n in (1, 2, 3)}
        if stages[2].returncode or stages[3].returncode:          # deleted on one side: not a plain text conflict
            left.append(f)
            continue
        base = stages[1].stdout if not stages[1].returncode else ""
        text = merge_lines(base, stages[2].stdout, stages[3].stdout)      # neighbouring rows: both kept
        if text is None:                                                  # the same row: the task's own words win
            with tempfile.TemporaryDirectory() as d:
                paths = []
                for n, txt in ((2, stages[2].stdout), (1, base), (3, stages[3].stdout)):
                    p_ = os.path.join(d, str(n))
                    with open(p_, "w", encoding="utf-8", newline="") as fh:
                        fh.write(txt)
                    paths.append(p_)
                text = subprocess.run(["git", "merge-file", "-p", "--theirs", *paths], capture_output=True,
                                      text=True).stdout
        with open(os.path.join(cwd, f), "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
        git("add", f, cwd=cwd)
    return left


def _merge(cwd: str, sha: str, message: str) -> list[str]:
    """Merge ``sha`` into the worktree's HEAD (counts driver, counts summed again); [] = merged and committed, else the
    files left in conflict (the merge is aborted)."""
    head = git("rev-parse", "HEAD", cwd=cwd).stdout.strip()
    if git("merge-base", "--is-ancestor", sha, head, cwd=cwd, check=False).returncode == 0:
        return []                                                  # nothing new (main already in a task's commit)
    base = git("merge-base", head, sha, cwd=cwd).stdout.strip()
    r = git("merge", "--no-ff", "--no-edit", "-m", message, sha, cwd=cwd, check=False)
    if r.returncode:
        left = _settle_docs(cwd)
        if left or git("diff", "--name-only", "--diff-filter=U", cwd=cwd).stdout.strip():
            git("merge", "--abort", cwd=cwd, check=False)
            return left or ["(git named none)"]
        git("commit", "-q", "--no-edit", "-m", message, cwd=cwd)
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


def build(main: str, entries: list[dict], version_of, today, cwd: str, trailer: str = "") -> dict:
    """Merge the entries' green commits with ``main`` in the worktree ``cwd`` (detached). The first task that merges
    with main is the base (so a train of one is shaped exactly like ``stamps.py --land``: G, main merged in, the
    numbers – a catch-up for the precheck); every next task is merged into it. A task that conflicts outside the task
    list is handed back. Then ONE version for all (``version_of()`` is asked only when the batch needs one) written by
    ``stamps.stamp`` – version lines, "next" stamps, tour sets, CHANGELOG from every fragment. One commit.
    -> {merged, back: {task: why}, head, version ('' = none), message}."""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import stamps
    install_driver(cwd)
    merged, back = [], {}
    started = False
    for e in entries:
        if not started:
            git("checkout", "-q", "--detach", e["sha"], cwd=cwd)
            left = _merge(cwd, main, f"Train: main into task {e['task']} ({e['branch']})")
            if left:
                back[e["task"]] = "a conflict with main in " + ", ".join(left[:3])
                continue
            started = True
        else:
            left = _merge(cwd, e["sha"], f"Train: task {e['task']} ({e['branch']})")
            if left:
                back[e["task"]] = "a conflict with task(s) " + ", ".join(merged) + " in " + ", ".join(left[:3])
                continue
        merged.append(e["task"])
    if not merged:
        return {"merged": [], "back": back, "head": "", "version": "", "message": ""}
    main_v = stamps.version_of(stamps.show(main, stamps.MANIFEST, cwd))
    version = version_of() if _versioned(cwd, main) else ""
    landed = None
    if version:
        landed = stamps.stamp(cwd, version, since_v=main_v, main_ref=main, today=today, cwd=cwd)
        bad = stamps.written_problems(cwd)
        if bad:
            git("checkout", "--", ".", cwd=cwd, check=False)
            raise ValueError("the numbers would leave: " + "; ".join(bad[:5]))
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
    return {"merged": merged, "back": back, "head": head, "version": version, "message": msg}


# ------------------------------------------------------------------------------------------- after a red train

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


# ---------------------------------------------------------------------------------- GitHub and git, for the step

class Env:
    """What a train step reads and writes outside its worktree. Tests give a fake one."""

    def __init__(self, cwd: str = ROOT):
        self.cwd = cwd
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import ci_status
        self.cs = ci_status

    def now(self) -> str:
        return _amsterdam_now()

    def today(self):
        import datetime as dt
        return self.cs.amsterdam(dt.datetime.now(dt.timezone.utc)).date()

    def fetch_main(self) -> str:
        git("fetch", "-q", "origin", "main:refs/remotes/origin/main", cwd=self.cwd, check=False)
        return git("rev-parse", "origin/main", cwd=self.cwd).stdout.strip()

    def main_text(self, path: str) -> str:
        return git("show", f"origin/main:{path}", cwd=self.cwd, check=False).stdout

    def push_main(self, files: dict, message: str) -> tuple[bool, str]:
        return self.cs.push_claim(None, message, extra=files)

    def fetch_branch(self, branch: str) -> str:
        """The branch's head on GitHub (fetched, so its commits are here); '' when it is gone."""
        r = git("fetch", "-q", "origin", f"+refs/heads/{branch}:refs/remotes/origin/{branch}", cwd=self.cwd, check=False)
        if r.returncode:
            return ""
        return git("rev-parse", f"origin/{branch}", cwd=self.cwd).stdout.strip()

    def diff_files(self, a: str, b: str) -> list[str]:
        return git("diff", "--name-only", a, b, cwd=self.cwd, check=False).stdout.split()

    def merge_base(self, a: str, b: str) -> str:
        return git("merge-base", a, b, cwd=self.cwd, check=False).stdout.strip()

    def is_ancestor(self, a: str, b: str) -> bool:
        return git("merge-base", "--is-ancestor", a, b, cwd=self.cwd, check=False).returncode == 0

    def run(self, run_id) -> dict | None:
        try:
            return self.cs.gh(f"repos/{self.cs.REPO}/actions/runs/{run_id}")
        except RuntimeError:
            return None

    def run_of(self, sha: str, branch: str) -> dict | None:
        try:
            runs = self.cs.gh(f"repos/{self.cs.REPO}/actions/workflows/{self.cs.WORKFLOW}/runs?head_sha={sha}"
                              f"&per_page=20")["workflow_runs"]
        except (RuntimeError, KeyError):
            return None
        runs = [r for r in runs if r["head_sha"] == sha and r.get("head_branch") == branch]
        return max(runs, key=lambda r: r["created_at"]) if runs else None

    def proven(self, run: dict) -> tuple[bool, str]:
        import ci_precheck
        return ci_precheck.run_is_proven(run, self.cs._jobs(self.cs.gh, run["id"], latest=True))

    def failed_logs(self, run: dict) -> str:
        jobs = self.cs._jobs(self.cs.gh, run["id"], latest=True)
        out = []
        for j in jobs:
            if j.get("conclusion") == "failure" and "verdict" not in j["name"]:
                try:
                    out.append(self.cs._log(j["id"]))
                except Exception as exc:                   # a log that cannot be read names nothing
                    out.append(f"(log of {j['name']} unreadable: {exc})")
        return "\n".join(out)

    def rerun_failed(self, run: dict) -> bool:
        r = subprocess.run(["gh", "api", "-X", "POST",
                            f"repos/{self.cs.REPO}/actions/runs/{run['id']}/rerun-failed-jobs"],
                           capture_output=True, text=True)
        return r.returncode == 0

    def released(self) -> set[str]:
        return self.cs._released()

    def push_branch(self, sha: str, branch: str) -> tuple[bool, str]:
        r = git("push", "-f", "origin", f"{sha}:refs/heads/{branch}", cwd=self.cwd, check=False)
        return r.returncode == 0, (r.stderr or r.stdout).strip()

    def push_main_ff(self, sha: str) -> tuple[bool, str]:
        r = git("push", "origin", f"{sha}:refs/heads/main", cwd=self.cwd, check=False)
        return r.returncode == 0, (r.stderr or r.stdout).strip()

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


def _claim_free(env, merging: str, queue_text: str, now: str) -> str:
    """'' when the train may take the claim: tasks/MERGING.md free and no session of the claim path still waiting in
    tasks/QUEUE.md (they go first – the claim path stays the fallback). Else why not."""
    cs = env.cs
    claims = cs.read_claims(merging)
    if claims:
        c = claims[0]
        return f"the version claim is held by task {c['task']} ({c['branch']}, {c['version']})"
    import datetime as dt
    now_dt = dt.datetime.now(dt.timezone.utc)
    waiting = [e for e in cs.read_queue(queue_text) if not cs.entry_gone(e, now_dt)]
    if waiting:
        return f"{len(waiting)} task(s) of the claim path still wait in {cs.QUEUE} (task {waiting[0]['task']} first)"
    return ""


def _claim_line(version: str, task: str, branch: str, when: str) -> str:
    return f"{version or 'no version'} · task {task} · {branch} · claimed {when}"


def _ready(env, e: dict, main_sha: str) -> tuple[str, str]:
    """(the commit the train takes, '') or ('', why the task goes back). The queued commit must have a green run that
    proves it (not a lane run); the branch may have moved since only by task-list commits (the report push)."""
    head = env.fetch_branch(e["branch"])
    if not head:
        return "", f"its branch {e['branch']} is gone"
    if env.is_ancestor(head, main_sha):
        return "", "main has its branch's head already"
    if head != e["sha"]:
        if not env.is_ancestor(e["sha"], head):
            return "", "its branch was pushed over after it queued (not on top of the green commit) – queue again"
        more = [f for f in env.diff_files(e["sha"], head) if not _doc_only([f])]
        if more:
            return "", ("its branch moved on after it queued (" + ", ".join(more[:3]) + ") – wait for that run, "
                        "then queue again")
    run = env.run(e["run"])
    if not run or run.get("head_sha") != e["sha"]:
        return "", f"run {e['run']} is not the run of its queued commit"
    ok, why = env.proven(run)
    if not ok:
        return "", why
    return head, ""


def step(env, k: int = K, dry: bool = False, entries: list[dict] | None = None, trailer: str = "",
         log=print) -> int:
    """One step of the train. 0 = done (whatever it did, it says), 1 = could not (it says why)."""
    main_sha = env.fetch_main()
    state = read_train(env.main_text(TRAIN))
    now = env.now()
    if dry:
        return _dry_step(env, main_sha, entries if entries is not None else state["waiting"], k, trailer, log)
    t = state["train"]
    if t:
        return _ride(env, state, t, main_sha, now, log)
    if not state["waiting"]:
        log("Nothing waits for the train.")
        return 0
    why = _claim_free(env, env.main_text(MERGING), env.main_text(env.cs.QUEUE), now)
    if why:
        log(f"The train waits: {why}.")
        return 0
    return _start(env, state, main_sha, now, k, trailer, log)


def _take(env, state: dict, main_sha: str, k: int) -> tuple[list[dict], dict]:
    """The first ``k`` (or the hold) waiting tasks that are ready, and the ones that go back (task -> why)."""
    limit = min(k, state.get("hold") or k)
    take, back = [], {}
    for e in state["waiting"]:
        if len(take) >= limit:
            break
        sha, why = _ready(env, e, main_sha)
        if why:
            back[e["task"]] = why
        else:
            take.append(dict(e, sha=sha))
    return take, back


def _version_fn(env, main_sha: str):
    def f():
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import stamps
        main_v = stamps.version_of(stamps.show(main_sha, stamps.MANIFEST, env.cwd))
        held = {c["version"] for c in env.cs.read_claims(env.main_text(MERGING)) if VERSION_ONLY.match(c["version"])}
        return env.cs.next_version(main_v, env.released() | held)       # a dry run beside a held claim: one higher
    return f


def _start(env, state, main_sha, now, k, trailer, log) -> int:
    take, back = _take(env, state, main_sha, k)
    logs = [f"{now} task {t} sent back: {why}" for t, why in back.items()]
    if not take:
        state = dict(state, waiting=[e for e in state["waiting"] if e["task"] not in back])
        ok, err = env.push_main({TRAIN: write_train(state, logs)}, "Merge train: tasks sent back [skip ci]")
        log("\n".join(logs) or "Nothing ready.")
        return 0 if ok else 1
    with env.worktree() as wt:
        try:
            got = build(main_sha, take, _version_fn(env, main_sha), env.today(), wt, trailer)
        except ValueError as exc:
            log(f"The train could not write its numbers: {exc}")
            return 1
        for t_, why in got["back"].items():
            logs.append(f"{now} task {t_} sent back: {why} – merge main into your branch, push, queue again")
            back[t_] = why
        if not got["merged"]:
            state = dict(state, waiting=[e for e in state["waiting"] if e["task"] not in back])
            ok, _ = env.push_main({TRAIN: write_train(state, logs)}, "Merge train: tasks sent back [skip ci]")
            log("\n".join(logs))
            return 0 if ok else 1
        version = got["version"]
        branch = f"train/{version}" if version else f"train/no-version-{now.replace(' ', '-').replace(':', '')}"
        ride = {"version": version or "no version", "branch": branch, "sha": got["head"], "tasks": got["merged"],
                "when": now, "reruns": 0}
        waiting = [e for e in state["waiting"] if e["task"] not in back and e["task"] not in got["merged"]]
        new = dict(state, waiting=waiting, train=ride, hold=None,
                   riding=[e for e in take if e["task"] in got["merged"]])
        merging = env.cs.write_claim(env.main_text(MERGING), _claim_line(version, got["merged"][0], branch, now))
        ok, err = env.push_main({TRAIN: write_train(new, logs), MERGING: merging},
                                f"Merge train {version or 'no version'}: tasks {', '.join(got['merged'])} claim "
                                "[skip ci]")
        if not ok:
            log(f"Could not write the claim (main moved?): {err} – the next step tries again.")
            return 1
        ok, err = env.push_branch(got["head"], branch)
        if not ok:
            log(f"The train branch {branch} could not be pushed: {err}")
            return 1
    log(f"Train {version or '(no version)'} on {branch}: tasks {', '.join(got['merged'])}"
        + (f"; sent back: {', '.join(back)}" if back else "") + ".")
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


def _ride(env, state, t, main_sha, now, log) -> int:
    env.fetch_branch(t["branch"])
    st, run = _proven_sha(env, t["sha"], t["branch"])
    if st == "going":
        log(f"Train {t['version']} ({', '.join(t['tasks'])}): run {run['id']} is going.")
        return 0
    if st == "none":
        import datetime as dt
        now_dt = dt.datetime.now(dt.timezone.utc)
        started = env.cs.claim_time(t["when"], now_dt)
        if started is not None and (now_dt - started).total_seconds() / 60 > NO_RUN_MIN:
            return _send_all_back(env, state, t, now, f"no test run started for {t['sha'][:7]} on {t['branch']} in "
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
    target = t["sha"]
    if not env.is_ancestor(main_sha, t["sha"]):
        # main moved since the train left. Only by the task list (queue lines, the claim, a lead's TASKS.md edit – the
        # claim keeps code off main meanwhile): merge it in and land that; its diff to the green commit is task-list
        # only, so main's run is a docs run on the green one (as a session does it). Anything else: test again.
        brought = env.diff_files(env.merge_base(main_sha, t["sha"]), main_sha)
        with env.worktree() as wt:
            git("checkout", "-q", "--detach", t["sha"], cwd=wt)
            install_driver(wt)
            left = _merge(wt, main_sha, "Train: main moved – merged in again")
            if left:
                return _send_all_back(env, state, t, now, f"main moved and conflicts with the train in "
                                      f"{', '.join(left[:3])}", log)
            head = git("rev-parse", "HEAD", cwd=wt).stdout.strip()
        if _doc_only(brought):
            target = head
            ok, err = env.push_branch(head, t["branch"])
        else:
            ok, err = env.push_branch(head, t["branch"])
            if not ok:
                log(f"Could not push the train again: {err}")
                return 1
            new = dict(state, train=dict(t, sha=head, reruns=0))
            env.push_main({TRAIN: write_train(new)}, f"Merge train {t['version']}: main merged in again [skip ci]")
            log(f"Train {t['version']}: main had moved ({', '.join(brought[:3])}) – merged in, pushed {head[:7]}; "
                "waiting for its run.")
            return 0
    ok, err = env.push_main_ff(target)
    if not ok:
        log(f"The fast-forward of main was refused ({err}) – the next step merges main in again.")
        return 0
    env.fetch_main()
    state = read_train(env.main_text(TRAIN))
    merging = env.cs.remove_claims(env.main_text(MERGING), [ln for ln in env.main_text(MERGING).splitlines()
                                                              if env.cs.is_claim_line(ln) and t["branch"] in ln])
    new = dict(state, train=None, riding=[])
    note = f"{now} train {t['version']} landed on main: tasks {', '.join(t['tasks'])} ({target[:7]})"
    for _ in range(3):                    # main may have moved by a queue line meanwhile: read it again and retry
        ok, err = env.push_main({TRAIN: write_train(new, [note]), MERGING: merging},
                                f"Merge train {t['version']}: landed, claim free [skip ci]")
        if ok:
            break
        env.fetch_main()
        new = dict(read_train(env.main_text(TRAIN)), train=None, riding=[])
        merging = env.cs.remove_claims(env.main_text(MERGING), [ln for ln in env.main_text(MERGING).splitlines()
                                                                  if env.cs.is_claim_line(ln) and t["branch"] in ln])
    log(note + ("" if ok else f" (the train file could not be written: {err})"))
    return 0


def _send_all_back(env, state, t, now, why, log) -> int:
    lines = [f"{now} train {t['version']} stopped: {why}; tasks {', '.join(t['tasks'])} wait again at the front"]
    return _clear(env, state, t, list(state.get("riding", [])) + _rest(state, t), lines, None, log)


def _rest(state, t):
    return [e for e in state["waiting"] if e["task"] not in t["tasks"]]


def _clear(env, state, t, waiting, lines, hold, log) -> int:
    merging = env.cs.remove_claims(env.main_text(MERGING), [ln for ln in env.main_text(MERGING).splitlines()
                                                              if env.cs.is_claim_line(ln) and t["branch"] in ln])
    new = dict(state, waiting=waiting, train=None, riding=[], hold=hold)
    ok, err = env.push_main({TRAIN: write_train(new, lines), MERGING: merging},
                            f"Merge train {t['version']}: red, claim free [skip ci]")
    log("\n".join(lines) + ("" if ok else f" (could not write: {err})"))
    return 0 if ok else 1


def _red(env, state, t, run, now, log) -> int:
    text = env.failed_logs(run)
    failing = {("realapp:" + _realapp_key(f[8:])) if f.startswith("realapp:") else f for f in failing_names(text)}
    attempt = int(run.get("run_attempt") or 1)
    allowed = RERUNS if only_flaky(failing) else 1
    if attempt - 1 < allowed and t.get("reruns", 0) < allowed:
        if env.rerun_failed(run):
            new = dict(state, train=dict(t, reruns=t.get("reruns", 0) + 1))
            env.push_main({TRAIN: write_train(new)}, f"Merge train {t['version']}: failed jobs re-run [skip ci]")
            log(f"Train {t['version']}: run {run['id']} red ({', '.join(sorted(failing)[:4]) or 'no test named'}) – "
                "failed jobs re-run.")
            return 0
    # who: each task's own changes since it left main
    main_sha = env.fetch_main()
    entries = {e["task"]: e for e in state.get("riding", [])}
    changed, tests = {}, {}
    for x in t["tasks"]:
        e = entries.get(x)
        if e:
            env.fetch_branch(e["branch"])
        changed[x] = set(env.diff_files(env.merge_base(main_sha, e["sha"]), e["sha"])) if e else set()
        tests[x] = tests_of(changed[x]) if changed[x] else set()
    res = after_red(t["tasks"], failing, tests, changed)
    names = ", ".join(sorted(failing)[:5]) or "no test named in the logs"
    lines = [f"{now} task {x} sent back: train {t['version']} red in run {run['id']} ({names}) – fix, push, wait for "
             "green, queue again" for x in res["back"]]
    again = [entries[x] for x in res["again"] if x in entries]
    if res["hold"]:
        lines.append(f"{now} train {t['version']} red in run {run['id']} ({names}), no single task named: the next "
                     f"train takes at most {res['hold']}")
    return _clear(env, state, t, again + _rest(state, t), lines, res["hold"], log)


def _dry_step(env, main_sha, entries, k, trailer, log) -> int:
    take, back = [], {}
    for e in entries:
        if len(take) >= k:
            break
        sha, why = _ready(env, e, main_sha)
        if why:
            back[e["task"]] = why
        else:
            take.append(dict(e, sha=sha))
    for t_, why in back.items():
        log(f"dry: task {t_} left out: {why}")
    if not take:
        log("dry: no task ready – nothing built.")
        return 1
    import time
    t0 = time.monotonic()
    note = "Dry run of the merge train (task 0584d): built and tested, never merged into main"
    with env.worktree() as wt:
        got = build(main_sha, take, _version_fn(env, main_sha), env.today(), wt, note + ("\n\n" + trailer if trailer
                                                                                           else ""))
        secs = time.monotonic() - t0
        for t_, why in got["back"].items():
            log(f"dry: task {t_} would go back: {why}")
        if not got["merged"]:
            log("dry: nothing merged.")
            return 1
        branch = "train/dry-" + env.now().replace(" ", "-").replace(":", "")
        ok, err = env.push_branch(got["head"], branch)
    log(f"dry: built {got['version'] or 'no version'} from tasks {', '.join(got['merged'])} in {secs:.0f} s; "
        + (f"pushed {branch} ({got['head'][:7]}) – its Tests run is the dry run" if ok else f"push failed: {err}"))
    return 0 if ok else 1


# ------------------------------------------------------------------------------------------ the session's side

def queue(task: str, branch: str, no_version: bool, env=None, log=print) -> int:
    """``--queue``: this branch's head must have a green run that proves it; then one line in tasks/TRAIN.md on
    main. 0 = queued (end the turn), 1 = not (it says why)."""
    env = env or Env()
    main_sha = env.fetch_main()
    head = env.fetch_branch(branch)
    if not head:
        log(f"The branch {branch} is not on GitHub: push it first.")
        return 1
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    sha, run = green_commit(env, branch, head)        # the report push (task list only) gets no run: its parent's counts
    if not run:
        log(f"No test run for {sha[:7]} on {branch}: push with [full run] and wait for green first.")
        return 1
    ok, why = env.proven(run)
    if not ok:
        log(f"Not queued: {why}. The train takes a green [full run] (or catch-up) only.")
        return 1
    if not no_version:
        import stamps
        files = env.diff_files(env.merge_base(main_sha, sha), sha)
        if f"{stamps.CHANGES}/{task}.md" not in files:
            log(f"Not queued: no changes/{task}.md in the green commit – write What's new there "
                "(changes/README.md), or queue with --no-version when nothing the owner sees changed.")
            return 1
    for _ in range(3):
        state = read_train(env.main_text(TRAIN))
        if state["train"] and task in state["train"]["tasks"]:
            log(f"Task {task} is on train {state['train']['version']} now: nothing to do.")
            return 0
        entry = {"task": task, "branch": branch, "sha": sha, "run": str(run["id"]), "no_version": no_version,
                 "when": env.now()}
        new = train_enqueue(state, entry)
        ok, err = env.push_main({TRAIN: write_train(new)}, f"Merge train: task {task} queued [skip ci]")
        if ok:
            pos = [e["task"] for e in new["waiting"]].index(task) + 1
            log(f"QUEUED for the merge train: task {task} ({sha[:7]}, run {run['id']}), place {pos}. End the turn: "
                "the train merges it, or sends it back with a line in tasks/TRAIN.md.")
            return 0
        env.fetch_main()
    log(f"Could not write tasks/TRAIN.md on main: {err}")
    return 1


def describe_train(text: str) -> list[str]:
    st = read_train(text)
    out = []
    if st["train"]:
        t = st["train"]
        out.append(f"On the train: {t['version']} · {t['branch']} · tasks {', '.join(t['tasks'])} · started {t['when']}"
                   + (f" · re-runs {t['reruns']}" if t["reruns"] else ""))
    if st["hold"]:
        out.append(f"The next train takes at most {st['hold']} (a red train named no task).")
    out.append(f"Waiting ({len(st['waiting'])}):" if st["waiting"] else "Nothing waits for the train.")
    for i, e in enumerate(st["waiting"], 1):
        out.append(f"  {i}. task {e['task']} · {e['branch']} · {e['sha'][:7]} · run {e['run']} · queued {e['when']}"
                   + (" · no version" if e["no_version"] else ""))
    if st["log"]:
        out.append("Last left:")
        out += ["  " + x[2:] for x in st["log"][-5:]]
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--merge-driver", nargs="+", metavar="O A B [P]")
    ap.add_argument("--install-driver", action="store_true")
    ap.add_argument("--recount", action="store_true", help="after a clean git merge: add up equal raises")
    ap.add_argument("--queue", action="store_true", help="queue this branch for the merge train (after a green run)")
    ap.add_argument("--queued", action="store_true", help="show tasks/TRAIN.md on main")
    ap.add_argument("--step", action="store_true", help="one train step (the workflow runs it)")
    ap.add_argument("--dry", action="store_true", help="with --step: build + push train/dry-<time>, never main")
    ap.add_argument("--branches", default="", help="with --dry: these branches (their heads) instead of the queue")
    ap.add_argument("--k", type=int, default=K, help=f"tasks per train at most (default {K})")
    ap.add_argument("--task", default="", help="--queue on a branch not named task/NNNN-…")
    ap.add_argument("--no-version", action="store_true", help="--queue: nothing the owner sees changed")
    ap.add_argument("--trailer", action="append", default=[], help="a line for the train's commit message")
    a = ap.parse_args(argv)
    if a.merge_driver:
        return merge_driver(*a.merge_driver)
    if a.install_driver:
        install_driver()
        print("merge driver 'frcounts' installed in this clone's .git/config")
        return 0
    if a.recount:
        files = recount_merge()
        print("recount changed: " + ", ".join(files) if files else "recount: nothing to change")
        return 0
    if a.queued:
        git("fetch", "-q", "origin", "main:refs/remotes/origin/main", check=False)
        print("\n".join(describe_train(git("show", f"origin/main:{TRAIN}", check=False).stdout)))
        return 0
    if a.queue:
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import ci_status
        branch = git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
        task = a.task or ci_status.task_of_branch(branch)
        if not task:
            print("On a branch not named task/NNNN-…: give --task NNNN.")
            return 1
        return queue(task, branch, a.no_version)
    if a.step:
        env = Env()
        entries = None
        if a.branches:
            entries = []
            env.fetch_main()
            for b in [x.strip() for x in a.branches.split(",") if x.strip()]:
                head = env.fetch_branch(b)
                sha, run = green_commit(env, b, head) if head else ("", None)
                task = env.cs.task_of_branch(b) or (re.search(TASK_NO, b).group(0) if re.search(TASK_NO, b) else b)
                entries.append({"task": task, "branch": b, "sha": sha or "0" * 40,
                                "run": str(run["id"]) if run else "0", "no_version": False, "when": env.now()})
        return step(env, k=a.k, dry=a.dry, entries=entries, trailer="\n".join(a.trailer))
    ap.print_help()
    return 0

if __name__ == "__main__":
    sys.exit(main())
