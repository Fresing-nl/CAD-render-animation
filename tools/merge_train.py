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
Later tasks (0584b-d) add the queue, the claim loop and the train to this file.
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


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--merge-driver", nargs="+", metavar="O A B [P]")
    ap.add_argument("--install-driver", action="store_true")
    ap.add_argument("--recount", action="store_true", help="after a clean git merge: add up equal raises")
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
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
