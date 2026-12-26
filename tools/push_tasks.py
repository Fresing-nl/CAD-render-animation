#!/usr/bin/env python3
"""Task 0914: push your change of the task list to ``main`` – and nothing else.

    python3 tools/push_tasks.py TASKS.md -m "TASKS: 0914 running"
    python3 tools/push_tasks.py TASKS.md tasks/0914-x.md -m "Brief 0914" --trailer "<attribution line>"

Edit the file in your checkout, do NOT commit it, then run this. It takes ``main`` as it is on GitHub now, puts in what you
changed in the named files since your checkout's last commit (``--base <commit>``: since that one, when you committed the
edit already) and pushes one commit with only those files. What else your checkout holds or lacks is never looked at: a
worktree with only part of the files cannot take one out (26 Dec 2026: 10,368 files were gone from ``main``).

``TASKS.md`` is merged row by row, as the merge train does (``task_list.py``); other files line by line. Somebody changed
the same cell, row or line meanwhile: nothing is pushed, and it says which. What stands there from your own last push out
of this checkout ("running", now "built") is no somebody else's. ``main`` moved while it pushed: once more.
Only ``TASKS.md`` and files under ``tasks/``; never the files the merge train and the claim write themselves. It never
deletes a file. Your checkout stays as it is. Exit 0 = on main (or it was there already), 1 = not pushed (it says why).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ci_status  # noqa: E402
import merge_train  # noqa: E402
import task_list  # noqa: E402

TRIES = 6
MARKS = re.compile(rb"(?m)^(?:<{7} |>{7} )")
OWN = {merge_train.TRAIN: "tools/merge_train.py", merge_train.MERGING: "tools/ci_status.py",
       ci_status.QUEUE: "tools/ci_status.py"}


class Refused(Exception):
    pass


class Clash(Refused):
    """Both sides changed the same thing."""


def _git(*args, text: bool = False):
    return subprocess.run(["git", *args], capture_output=True, text=text)


def _show(ref: str, path: str) -> bytes | None:
    r = _git("show", f"{ref}:{path}")
    return None if r.returncode else r.stdout


def allowed(name: str, top: str) -> str:
    """The path from the top of the checkout, or ``Refused``."""
    full = os.path.join(os.path.realpath(os.path.dirname(os.path.abspath(name))), os.path.basename(name))
    path = os.path.relpath(full, os.path.realpath(top)).replace(os.sep, "/")
    if path != task_list.PATH and not path.startswith("tasks/"):
        raise Refused(f"{name}: only {task_list.PATH} and files under tasks/ – anything else goes by a branch and the merge train")
    if path in OWN:
        raise Refused(f"{path} is written by {OWN[path]}, never by hand")
    if os.path.islink(full) or not os.path.isfile(full):
        raise Refused(f"{path} is no file in this checkout (this command never takes a file out of main; a folder: name "
                      "its files)")
    return path


def _text(data: bytes | None) -> str | None:
    """Text with \\n line ends; None = no text (a picture)."""
    try:
        text = (data or b"").decode("utf-8")
    except UnicodeDecodeError:
        return None
    return None if "\0" in text else text.replace("\r\n", "\n")


def _lines(what: str):
    def words(base: str, ours: str, theirs: str) -> str:
        got = merge_train.merge_lines(base, ours, theirs)
        if got is None:
            raise Clash(f"{what}: somebody changed the same lines on main meanwhile")
        return got
    return words


def merged_list(base: str, main: str, mine: str) -> str:
    """``TASKS.md`` of main with my rows in it. A row both changed in the same cell, or that main has no more: ``Refused``."""
    clashes: list[str] = []
    try:
        got = task_list.merge(base, main, mine, _lines(f"{task_list.PATH}, the text round the tables"), clashes=clashes)
        rows = [{k: r for name, t in task_list.parse(x)[1].items() for k, r in ((f"{key} under {name}", row)
                                                                                for key, row in t.rows.items())}
                for x in (base, main, mine, got)]
        gone = task_list.lost(base, main, mine, got)
    except ValueError as exc:
        raise Refused(f"{task_list.PATH}: {exc}") from None
    was, there, my, new = rows
    clashes += _moved(base, main, mine)
    same = lambda a, b: task_list._same(a, b)
    for k in my:                                       # what I wrote and main would not show
        if not same(my[k], was.get(k)) and k not in new:
            clashes.append(k)
    for k in was:                                      # what I took out and main still has
        if k not in my and k in new:
            clashes.append(k)
    if clashes:
        said = [f"  {k}" + (f"\n    on main now: {there[k][:400]}" if k in there else "\n    on main now: not there (moved or taken out)")
                for k in dict.fromkeys(clashes)]
        raise Clash(f"{task_list.PATH}: somebody changed the same row on main meanwhile:\n" + "\n".join(said))
    gone += _not_mine(base, mine, got)
    if gone:
        raise Refused(f"{task_list.PATH}: " + "; ".join(gone[:5]))
    return got


def _moved(base: str, main: str, mine: str) -> list[str]:
    """Rows one side moved to another table (Done) and the other side changed: the words of the other would be dropped."""
    def by_number(text):
        out: dict[str, dict] = {}
        for name, t in task_list.parse(text)[1].items():
            for row in t.rows.values():
                if task_list.number(row):
                    out.setdefault(task_list.number(row), {})[name] = task_list._bare(row)
        return out
    b, o, t = (by_number(x) for x in (base, main, mine))
    out = []
    for n, was in b.items():
        a, m = o.get(n, {}), t.get(n, {})
        if a != m and a != was and m != was and (set(a) != set(was) or set(m) != set(was)):
            out += [f"{n} under {name}" for name in (a or was)]
    return out


def _not_mine(base: str, mine: str, got: str) -> list[str]:
    """A table's names, or an order of its rows, that I changed and that main changed too: main's would stay unsaid."""
    b, m, g = (task_list.parse(x)[1] for x in (base, mine, got))
    out = []
    for name in m.keys() & b.keys() & g.keys():
        if m[name].head != b[name].head and m[name].head != g[name].head:
            out.append(f"the names of the table {name}: somebody changed them on main meanwhile")
        both = [k for k in b[name].rows if k in m[name].rows and k in g[name].rows]
        order = lambda t: [k for k in t[name].rows if k in both]
        if order(m) != both and order(m) != order(g):
            out.append(f"the order of the rows under {name}: somebody changed it on main meanwhile")
    return out


def merged(path: str, base: bytes | None, main: bytes | None, mine: bytes) -> bytes:
    """What goes onto main for one file."""
    if main == mine or base == main:
        return mine
    if main is None:
        raise Refused(f"{path} is not on main any more (moved or taken out meanwhile)")
    three = [_text(x) for x in (base, main, mine)]
    if None in three or base is None:
        raise Refused(f"{path}: main has another version of it"
                      + (" (new on both sides)" if base is None else " and it is no text to merge"))
    if path == task_list.PATH:
        return merged_list(*three).encode("utf-8")
    return _lines(path)(*three).encode("utf-8")


def _memory() -> str:
    return os.path.abspath(_git("rev-parse", "--git-path", "push_tasks.json", text=True).stdout.strip())


def _remember(mine: dict[str, bytes]) -> None:
    """What this checkout's files were at its last push: a second change of the same row starts from there."""
    try:
        with open(_memory(), encoding="utf-8") as fh:
            known = json.load(fh)
    except (OSError, ValueError):
        known = {}
    for p, data in mine.items():
        known[p] = subprocess.run(["git", "hash-object", "-w", "--stdin"], input=data, capture_output=True).stdout.decode().strip()
    try:
        with open(_memory(), "w", encoding="utf-8") as fh:
            json.dump(known, fh)
    except OSError:
        pass                                           # then a second change is refused, with the way out


def _last_push(path: str) -> bytes | None:
    try:
        with open(_memory(), encoding="utf-8") as fh:
            r = _git("cat-file", "blob", json.load(fh)[path])
        return None if r.returncode else r.stdout
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _apart(a: bytes, b: bytes) -> int:
    """How many lines two versions do not share."""
    x, y = Counter(a.splitlines()), Counter(b.splitlines())
    return sum(((x - y) + (y - x)).values())


def _merged_or_own(path: str, base: bytes | None, main: bytes | None, mine: bytes) -> bytes:
    """``merged``; where both changed the same thing, once more from this checkout's own last push – if the edit goes on from
    that one (it is no further from it than from ``base``: a checkout set back since would take its other rows out again)."""
    try:
        return merged(path, base, main, mine)
    except Clash:
        last = _last_push(path)
        if last is None or _apart(last, mine) > _apart(base or b"", mine):
            raise
        return merged(path, last, main, mine)


def push(names: list[str], message: str, base: str = "HEAD", log=print, pause=time.sleep) -> int:
    top = _git("rev-parse", "--show-toplevel", text=True).stdout.strip()
    if not top:
        log("Not pushed: run it in a checkout of the repository.")
        return 1
    try:
        paths = list(dict.fromkeys(allowed(n, top) for n in names))
        # its commit now: a name such as origin/main means another one after the fetch
        name, base = base, _git("rev-parse", "-q", "--verify", f"{base}^{{commit}}", text=True).stdout.strip()
        if not base:
            raise Refused(f"no commit {name} here")
        mine = {}
        for p in paths:
            with open(os.path.join(top, p), "rb") as fh:
                data = fh.read()
            was = _show(base, p)
            if _git("ls-files", "-u", "--", f":(top,literal){p}").stdout or (
                    MARKS.search(data) and not MARKS.search(was or b"")):
                raise Refused(f"{p} has an unsettled conflict in this checkout (<<<<<<<): settle it, then git add {p}")
            crlf = was is not None and b"\r\n" not in was and b"\r\n" in data and _text(data) is not None
            mine[p] = data.replace(b"\r\n", b"\n") if crlf else data           # a Windows editor's line ends
            if mine[p] == was:
                raise Refused(f"{p} has no change since {name} in this checkout (committed already? --base <the commit "
                              "before your edit>)")
        err = ""
        for n in range(TRIES):
            if n:
                pause(2 * n)
            r = _git("fetch", "-q", "origin", "main:refs/remotes/origin/main", text=True)
            if r.returncode:
                err = r.stderr.strip()
                continue
            now = _git("rev-parse", "origin/main", text=True).stdout.strip()      # one commit: what is read is pushed on
            try:
                files = {p: _merged_or_own(p, _show(base, p), _show(now, p), mine[p]) for p in paths}
            except Clash as exc:
                raise Refused(f"{exc}\n  Start from main's version (your edit of the file goes, note it first): git checkout "
                              f"{now[:12]} -- <file>, make your change again, and run this with --base {now[:12]}") from None
            files = {p: d for p, d in files.items() if d != _show(now, p)}
            if not files:
                _remember(mine)
                log("main has it already: nothing to push.")
                return 0
            ok, err = ci_status.push_claim(None, message, files, base=now)
            if ok:
                _remember(mine)
                log(f"On main: {', '.join(files)}. "
                    "Your checkout still has the edit uncommitted: git checkout -- <file> drops it, or commit it on your branch.")
                return 0
            if "not pushed:" in err:
                break
        log(f"Not pushed: {err}")
    except Refused as exc:
        log(f"Not pushed – {exc}")
    return 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+", help="TASKS.md and files under tasks/")
    ap.add_argument("-m", "--message", required=True)
    ap.add_argument("--trailer", action="append", default=[], help="a line for the end of the commit message")
    ap.add_argument("--base", default="HEAD", help="the commit your edit started from (default: HEAD – the edit is not committed)")
    a = ap.parse_args(argv)
    return push(a.files, a.message + ("\n\n" + "\n".join(a.trailer) if a.trailer else ""), a.base)


if __name__ == "__main__":
    sys.exit(main())
