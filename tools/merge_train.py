"""Task 0584 (study prototype, branch only): the pieces a merge without waiting needs.

1. The queue (``tasks/QUEUE.md`` on main): a session whose ``[full run]`` is green adds one line and may end its turn;
   whoever merges (a train workflow, or the next free session) takes the lines in order.
       python3 tools/merge_train.py --queue              # add this branch (its head must have a green full run)
       python3 tools/merge_train.py --queued             # show the queue
2. A git merge driver for the files every task counts in (``MIN_LINES_FULL``, ``MIN_CHECKS``, the GROUPS comments, the
   version lines): two sides that each raised a count from the same base -> base + both raises; two sides that each
   added at the same place -> both kept; version lines -> the higher. Anything else stays a conflict.
       git config merge.frcounts.driver "python3 tools/merge_train.py --merge-driver %O %A %B"
       (.gitattributes: tools/ci_check_pccheck.py merge=frcounts, ...)
3. Version written at merge time: ``since="next"`` / ``changed="next"`` / ``added="next"`` stamps become the version;
   ``changes/<task>.md`` fragments become the CHANGELOG section; the two version lines are set.
4. A batch: several queued branches merged onto main in order (``build``, local git), each one that does not merge
   cleanly handed back; a red batch -> who goes back (``after_red``).

No network in 2-4; 1 uses ``gh`` and pushes ``tasks/QUEUE.md`` to main the way ``ci_status.py --claim`` does.
"""
from __future__ import annotations

import argparse
import datetime as dt
import difflib
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUEUE = "tasks/QUEUE.md"
QUEUE_HEAD = ("# Merge queue – green tasks waiting to merge\n\n"
              "One line per task whose `[full run]` is green, oldest first (task 0584 prototype). The train takes them "
              "in order;\na task that does not merge cleanly or goes red is handed back (its line is removed, a note "
              "says why).\nFormat: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>`\n\n")
QUEUE_LINE = re.compile(r"^task (?P<task>\d{4}[a-z]?) · (?P<branch>\S+) · (?P<sha>[0-9a-f]{40}) · run (?P<run>\d+) · "
                        r"queued (?P<when>\d{1,2} \w{3} \d\d:\d\d)$")
VERSION_FILES = ("fresing_render/__init__.py", "fresing_render/blender_manifest.toml")
VERSION_LINE = re.compile(r'^(__version__ = "|version = ")(\d+\.\d+\.\d+)(")\s*$')
NEXT_STAMP = re.compile(r'\b(since|changed|added)="next"')
COUNT_FILES = ("tools/ci_check_pccheck.py", "tools/ci_real_app.py") + VERSION_FILES


# ------------------------------------------------------------------------------------------------------ 1. the queue

def parse_queue(text: str) -> list[dict]:
    return [m.groupdict() for m in (QUEUE_LINE.match(ln.strip()) for ln in text.splitlines()) if m]


def format_entry(e: dict) -> str:
    return f"task {e['task']} · {e['branch']} · {e['sha']} · run {e['run']} · queued {e['when']}"


def write_queue(entries: list[dict], notes: list[str] = ()) -> str:
    body = "".join(format_entry(e) + "\n" for e in entries)
    tail = ("\n" + "".join(f"- {n}\n" for n in notes)) if notes else ""
    return QUEUE_HEAD + body + tail


def enqueue(text: str, entry: dict) -> str:
    """The queue with ``entry`` added at the end; a task already in it is replaced in its place (a newer green
    commit keeps the task's turn)."""
    entries = parse_queue(text)
    for i, e in enumerate(entries):
        if e["task"] == entry["task"]:
            entries[i] = entry
            break
    else:
        entries.append(entry)
    return write_queue(entries)


def dequeue(text: str, tasks: set[str], notes: list[str] = ()) -> str:
    return write_queue([e for e in parse_queue(text) if e["task"] not in tasks], notes)


# -------------------------------------------------------------------------------------------- 2. the merge driver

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


def merge_driver(o: str, a: str, b: str) -> int:
    """git's merge driver: %O %A %B; the result goes into %A; exit 0 = settled, 1 = conflicts left."""
    read = lambda p: open(p, encoding="utf-8", newline="").read()
    text, left = merge_files(read(o), read(a), read(b))
    with open(a, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)
    return 1 if left else 0


# ----------------------------------------------------------------------------- 3. the version written at merge time

def set_version(text: str, version: str) -> str:
    out = []
    for ln in text.splitlines(keepends=True):
        body = ln.rstrip("\r\n")
        m = VERSION_LINE.match(body)
        out.append(m.group(1) + version + m.group(3) + ln[len(body):] if m else ln)
    return "".join(out)


def stamp_next(text: str, version: str) -> str:
    """``since="next"`` (and changed= / added=) -> the version this merge gets."""
    return NEXT_STAMP.sub(lambda m: f'{m.group(1)}="{version}"', text)


def changelog_section(version: str, date: str, fragments: dict[str, str]) -> str:
    """The CHANGELOG section of one merge from its tasks' fragments (``changes/<task>.md``: first line the short
    title, then the bullets). One task: its title; several: each title, joined."""
    titles, bodies = [], []
    for task in sorted(fragments):
        lines = fragments[task].strip("\n").splitlines()
        if not lines:
            continue
        titles.append(f"{lines[0].strip()} (task {task})")
        bodies.append("\n".join(lines[1:]).strip("\n"))
    head = f"## {version} – {date} – " + "; ".join(titles)
    return head + "\n\n" + "\n\n".join(b for b in bodies if b) + "\n"


def add_changelog(changelog: str, section: str) -> str:
    """The new section above the newest one."""
    i = changelog.find("\n## ")
    if i < 0:
        return changelog.rstrip("\n") + "\n\n" + section
    return changelog[:i + 1] + section + "\n" + changelog[i + 1:]


# --------------------------------------------------------------------------------------------------- 4. a batch

def git(*args, cwd: str = ROOT, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, check=check)


def install_driver(cwd: str = ROOT) -> None:
    git("config", "merge.frcounts.name", "Fresing counts and version lines (task 0584)", cwd=cwd)
    git("config", "merge.frcounts.driver",
        f"{sys.executable} {os.path.join(ROOT, 'tools', 'merge_train.py')} --merge-driver %O %A %B", cwd=cwd)
    info = os.path.join(git("rev-parse", "--git-dir", cwd=cwd).stdout.strip(), "info")
    if not os.path.isabs(info):
        info = os.path.join(cwd, info)
    os.makedirs(info, exist_ok=True)
    with open(os.path.join(info, "attributes"), "w") as fh:          # local only: nothing changes on main
        fh.write("".join(f"{f} merge=frcounts\n" for f in COUNT_FILES))


def build(main: str, entries: list[dict], version: str, date: str, cwd: str) -> dict:
    """Merge the queued branches' green commits onto ``main`` one by one in the worktree ``cwd`` (detached), then
    write the version, the stamps and the CHANGELOG. {merged, back: {task: why}, head}."""
    install_driver(cwd)
    git("checkout", "-q", "--detach", main, cwd=cwd)
    merged, back = [], {}
    for e in entries:
        head = git("rev-parse", "HEAD", cwd=cwd).stdout.strip()
        base = git("merge-base", head, e["sha"], cwd=cwd).stdout.strip()
        r = git("merge", "--no-ff", "--no-edit", "-q", e["sha"], "-m", f"Train: task {e['task']}", cwd=cwd, check=False)
        if r.returncode == 0 and recount(cwd, base, head, e["sha"]):
            git("commit", "-q", "-a", "--amend", "--no-edit", cwd=cwd)
        if r.returncode != 0:
            files = git("diff", "--name-only", "--diff-filter=U", cwd=cwd).stdout.split()
            git("merge", "--abort", cwd=cwd, check=False)
            back[e["task"]] = "a conflict in " + ", ".join(files[:3]) + " – merge main into your branch, push, queue again"
            continue
        merged.append(e["task"])
    if not merged:
        return {"merged": [], "back": back, "head": main}
    frags = {}
    cdir = os.path.join(cwd, "changes")
    for name in sorted(os.listdir(cdir)) if os.path.isdir(cdir) else []:
        if name.endswith(".md") and name[:-3] in merged:
            frags[name[:-3]] = open(os.path.join(cdir, name), encoding="utf-8").read()
            os.remove(os.path.join(cdir, name))
    for f in VERSION_FILES:
        p = os.path.join(cwd, f)
        if os.path.exists(p):
            new = set_version(open(p, encoding="utf-8").read(), version)
            open(p, "w", encoding="utf-8").write(new)
    for f in git("grep", "-l", "-E", r'(since|changed|added)="next"', cwd=cwd, check=False).stdout.split():
        p = os.path.join(cwd, f)
        new = stamp_next(open(p, encoding="utf-8").read(), version)
        open(p, "w", encoding="utf-8").write(new)
    if frags:
        p = os.path.join(cwd, "CHANGELOG.md")
        old = open(p, encoding="utf-8").read() if os.path.exists(p) else "# Changelog\n"
        new = add_changelog(old, changelog_section(version, date, frags))
        open(p, "w", encoding="utf-8").write(new)
    git("add", "-A", cwd=cwd)
    git("commit", "-q", "--allow-empty", "-m", f"Train {version}: tasks {', '.join(merged)}", cwd=cwd)
    return {"merged": merged, "back": back, "head": git("rev-parse", "HEAD", cwd=cwd).stdout.strip()}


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


def after_red(batch: list[str], failing_files: set[str], changed: dict[str, set[str]]) -> dict:
    """A red batch run. ``failing_files`` = the test files of the failed tests (+ the modules their errors name);
    ``changed`` = each task's own changed files. The tasks whose files the failure names go back; with none or all
    named, the batch is split in halves. {back: [...], next: [[...], ...]}"""
    named = [t for t in batch if changed.get(t, set()) & failing_files]
    if named and len(named) < len(batch):
        return {"back": named, "next": [[t for t in batch if t not in named]]}
    if len(batch) == 1:
        return {"back": list(batch), "next": []}
    h = len(batch) // 2
    return {"back": [], "next": [batch[:h], batch[h:]]}


# ------------------------------------------------------------------------------- 5. the claim taken by itself (today)

def claim_when_free(task: str, try_claim, read_queue, minutes: float = 9.0, every: float = 60.0, sleep=None,
                    clock=None) -> int:
    """Today's one-at-a-time claim without a person in the loop: try ``ci_status.py --claim`` every ``every`` seconds
    for ``minutes``, but only while this task is first in the queue (or the queue does not hold it). 0 = claimed,
    2 = still waiting (call again – in the foreground, or as a background command that wakes the session when it
    ends), 1 = an error. ``try_claim()`` -> ci_status's exit code (0 claimed / held by me, 1 held by another);
    ``read_queue()`` -> the queue's entries."""
    import time
    sleep = sleep or time.sleep
    clock = clock or time.monotonic
    end = clock() + minutes * 60
    while True:
        q = [e["task"] for e in read_queue()]
        if task not in q or q[0] == task:
            code = try_claim()
            if code == 0:
                return 0
            if code not in (0, 1):
                return 1
        if clock() + every > end:
            return 2
        sleep(every)


# ------------------------------------------------------------------------------------------------------ command line

def _main_text(path: str) -> str:
    git("fetch", "-q", "origin", "main", check=False)
    r = git("show", f"origin/main:{path}", check=False)
    return r.stdout if r.returncode == 0 else QUEUE_HEAD


def _push(path: str, text: str, message: str) -> bool:
    """Commit ``path`` = text on top of origin/main in a worktree of its own and push it (as ci_status.push_claim)."""
    with tempfile.TemporaryDirectory() as wt:
        git("worktree", "add", "-q", "--detach", wt, "origin/main")
        try:
            with open(os.path.join(wt, path), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
            git("add", path, cwd=wt)
            git("commit", "-q", "-m", message, cwd=wt)
            return git("push", "-q", "origin", "HEAD:main", cwd=wt, check=False).returncode == 0
        finally:
            git("worktree", "remove", "--force", wt, check=False)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--merge-driver", nargs=3, metavar=("O", "A", "B"))
    ap.add_argument("--queue", action="store_true")
    ap.add_argument("--queued", action="store_true")
    ap.add_argument("--task")
    ap.add_argument("--run", help="the green full run's id (default: looked up with ci_status.py)")
    ap.add_argument("--trailer", default="")
    ap.add_argument("--claim-when-free", action="store_true")
    ap.add_argument("--minutes", type=float, default=9.0)
    a = ap.parse_args(argv)
    if a.merge_driver:
        return merge_driver(*a.merge_driver)
    if a.claim_when_free:
        if not a.task:
            print("--claim-when-free needs --task NNNN")
            return 2
        cmd = [sys.executable, os.path.join(ROOT, "tools", "ci_status.py"), "--claim", "--task", a.task]
        cmd += ["--trailer", a.trailer] if a.trailer else []
        code = claim_when_free(a.task, lambda: subprocess.run(cmd).returncode,
                               lambda: parse_queue(_main_text(QUEUE)), minutes=a.minutes)
        print({0: "Claimed.", 2: "Still held by another task (or not your turn in the queue): call again."}.get(
            code, "Error."))
        return code
    if a.queued:
        for e in parse_queue(_main_text(QUEUE)):
            print(format_entry(e))
        return 0
    if a.queue:
        if not (a.task and a.run):
            print("--queue needs --task NNNN and --run <green full run id> (prototype)")
            return 2
        branch = git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
        sha = git("rev-parse", "HEAD").stdout.strip()
        now = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=1)      # Amsterdam, winter
        entry = dict(task=a.task, branch=branch, sha=sha, run=a.run, when=now.strftime("%-d %b %H:%M"))
        text = enqueue(_main_text(QUEUE), entry)
        ok = _push(QUEUE, text, f"Merge queue: task {a.task} [skip ci]" + (f"\n\n{a.trailer}" if a.trailer else ""))
        print("queued" if ok else "push refused: try again")
        return 0 if ok else 1
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
