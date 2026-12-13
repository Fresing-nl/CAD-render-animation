"""Carry a branch's edits of the old docs/USER-GUIDE.md into docs/guide/ (task 0537b).

    python3 tools/guide_carry.py [--dry-run] [--base REV] [--branch REV]

Run it after ``git merge origin/main`` on a branch that still edited ``docs/USER-GUIDE.md`` (git stops with a
"modify/delete" conflict on it: ``main`` split the file into ``docs/guide/``). It cuts the branch's guide and the guide
where the branch left ``main`` (the merge base) into the same pieces as ``docs/guide/`` (core/guide_source.py: one per
chapter, 4 Motion and 5 Scene one per section, named by the anchor above the heading) and merges every piece the
branch changed into its file with ``git merge-file`` (base = the merge base's piece). A section the branch added gets a
new file between its neighbours; one it took out is deleted (when ``main`` left it as it was). Then
``docs/USER-GUIDE.md`` is removed and the files are staged – commit the merge as usual.

It prints what it did. A real conflict (``main`` and the branch changed the same lines) is written into the file with
git's markers, nothing is staged, and it exits 1: settle the markers, then ``git add docs/guide`` and
``git rm docs/USER-GUIDE.md``.

--base REV / --branch REV: the merge base and the branch's commit (defaults: ``git merge-base HEAD MERGE_HEAD`` – or
``origin/main`` when no merge is going on – and ``HEAD``). --dry-run changes nothing.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def _load_guide_source():
    """core/guide_source.py by its path: importing the package would run fresing_render/__init__.py, which a merge in
    progress may have left with conflict markers."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "fr_guide_source", os.path.join(ROOT, "fresing_render", "core", "guide_source.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


G = _load_guide_source()

OLD = "docs/USER-GUIDE.md"


def git(*args, cwd=ROOT, check=True) -> str:
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8")
    if check and r.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} failed: {r.stderr.strip()}")
    return r.stdout if r.returncode == 0 else ""


def show(rev: str, path: str, cwd=ROOT) -> str | None:
    r = subprocess.run(["git", "show", f"{rev}:{path}"], cwd=cwd, capture_output=True)
    return r.stdout.decode("utf-8") if r.returncode == 0 else None


def merge_file(ours: str, base: str, theirs: str) -> tuple[str, bool]:
    """git merge-file on three texts: (result, True when it had conflicts)."""
    with tempfile.TemporaryDirectory() as d:
        paths = []
        for name, t in (("main", ours), ("base", base), ("branch", theirs)):
            p = os.path.join(d, name)
            with open(p, "w", encoding="utf-8", newline="") as fh:
                fh.write(t)
            paths.append(p)
        r = subprocess.run(["git", "merge-file", "-L", "main", "-L", "base", "-L", "your branch", *paths],
                           capture_output=True)
        if r.returncode < 0 or r.returncode > 127:
            raise SystemExit(f"git merge-file failed: {r.stderr.decode()}")
        with open(paths[0], encoding="utf-8", newline="") as fh:
            return fh.read(), r.returncode > 0


def _num(name: str) -> int:
    m = re.match(r"(\d+)-", name)
    return int(m.group(1)) if m else -1


def _new_path(root: str, key: str, folder, order: list, placed: dict) -> str | None:
    """A file for a piece only the branch has: in the folder of its chapter (or the top), numbered between the piece
    before it (in the branch's order) and the next file there. None when there is no free number."""
    base = G.root_dir(root)
    i = [k for k, _f in order].index(key)
    prev = None
    for k, f in reversed(order[:i]):
        if (f == folder) if folder else True:
            if k in placed:
                prev = placed[k]
                break
    if folder:
        target = os.path.dirname(placed[folder]) if folder in placed else None
        if target is None:
            return None
    else:
        target = base
    if prev is not None and folder is None and os.path.dirname(prev) != base:
        prev = os.path.dirname(prev)                       # after a chapter that is a folder: its folder's number
    p = _num(os.path.basename(prev)) if prev else -1
    nums = sorted(_num(n) for n in os.listdir(target) if _num(n) >= 0)
    q = next((n for n in nums if n > p), p + 2 * G.STEP)
    if q - p < 2:
        return None
    return os.path.join(target, f"{(p + q) // 2:03d}-{key}.md")


def carry(root: str = ROOT, base_rev: str | None = None, branch_rev: str = "HEAD", dry_run: bool = False,
          say=print) -> int:
    """0 = carried (or nothing to carry), 1 = a conflict left in a file, 2 = cannot carry (says why)."""
    theirs_text = show(branch_rev, OLD, cwd=root)
    if theirs_text is None:
        say(f"Nothing to carry: {branch_rev} has no {OLD}.")
        return 0
    if base_rev is None:
        merging = subprocess.run(["git", "rev-parse", "-q", "--verify", "MERGE_HEAD"], cwd=root,
                                 capture_output=True, text=True).stdout.strip()
        base_rev = git("merge-base", branch_rev, merging or "origin/main", cwd=root).strip()
    base_text = show(base_rev, OLD, cwd=root)
    if base_text is None:
        say(f"Cannot carry: the merge base {base_rev[:10]} has no {OLD} (the branch made the file after the split?). "
            f"Move its text into docs/guide/ by hand.")
        return 2
    if not os.path.isdir(G.root_dir(root)):
        say("Cannot carry: there is no docs/guide/ here – merge main first.")
        return 2
    if theirs_text == base_text:
        say(f"Your branch did not change the guide: {OLD} only needs removing.")
        if not dry_run:
            _drop_old(root)
        return 0
    bp = {k: (f, t) for k, f, t in G.split(base_text)}
    tp = {k: (f, t) for k, f, t in G.split(theirs_text)}
    order = [(k, f) for k, f, _t in G.split(theirs_text)]
    placed = G.keys_of(root)
    conflicts, done = [], []

    def ours_of(key):
        path = placed[key]
        with open(path, encoding="utf-8", newline="") as fh:
            t = fh.read()
        return (G.notes_of(t), t) if key == G.NOTES_KEY else (t, t)

    def put(key, path, body, old_file=None):
        out = body
        if key == G.NOTES_KEY:
            a = old_file.index(G.FENCE) + len(G.FENCE)
            out = old_file[:a] + body + old_file[old_file.rindex(G.FENCE_END):]
        if not dry_run:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8", newline="") as fh:
                fh.write(out)

    rel = lambda p: os.path.relpath(p, root)  # noqa: E731
    for key, folder in order + [(k, f) for k, (f, _t) in bp.items() if k not in tp]:
        b = bp.get(key, (None, None))[1]
        t = tp.get(key, (None, None))[1]
        if t == b:
            continue
        if t is None:                                          # the branch took this piece out
            if key not in placed:
                done.append(f"{key}: taken out by your branch and by main")
                continue
            mine, _f = ours_of(key)
            if mine == b:
                done.append(f"deleted {rel(placed[key])} (your branch took the section out)")
                if not dry_run:
                    os.remove(placed[key])
            else:
                conflicts.append(f"{rel(placed[key])}: your branch took this section out, main changed it – "
                                 "decide by hand")
            continue
        if key not in placed:
            if b is not None:
                conflicts.append(f"{key}: your branch changed this section, main no longer has it – put your text "
                                 "into docs/guide/ by hand")
                continue
            path = _new_path(root, key, folder, order, placed)
            if path is None:
                conflicts.append(f"{key}: a new section of your branch, no free file number beside its neighbours – "
                                 "make its file by hand")
                continue
            placed[key] = path
            put(key, path, t)
            done.append(f"new file {rel(path)} (a section your branch added)")
            continue
        mine, whole = ours_of(key)
        merged, clash = merge_file(mine, b if b is not None else "", t)
        put(key, placed[key], merged, whole)
        if clash:
            conflicts.append(f"{rel(placed[key])}: main and your branch changed the same lines – see the markers")
        else:
            done.append(f"merged your edits into {rel(placed[key])}")
    for line in done:
        say("  " + line)
    if conflicts:
        say("Conflicts (fix these, then `git add docs/guide` and `git rm docs/USER-GUIDE.md`):")
        for line in conflicts:
            say("  " + line)
        return 1
    if not dry_run:
        _drop_old(root)
        subprocess.run(["git", "add", "-A", "docs/guide"], cwd=root, check=True)
    say(f"Carried: {len(done)} piece(s); {OLD} removed{' (dry run: nothing changed)' if dry_run else ''}.")
    return 0


def _drop_old(root: str):
    subprocess.run(["git", "rm", "-q", "--cached", "--ignore-unmatch", OLD], cwd=root, capture_output=True)
    if os.path.exists(os.path.join(root, OLD)):
        os.remove(os.path.join(root, OLD))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Carry your branch's edits of docs/USER-GUIDE.md into docs/guide/")
    ap.add_argument("--dry-run", action="store_true", help="only say what would be done")
    ap.add_argument("--base", help="the merge base (default: git merge-base HEAD MERGE_HEAD, or origin/main)")
    ap.add_argument("--branch", default="HEAD", help="the branch's commit holding its USER-GUIDE.md (default HEAD)")
    a = ap.parse_args(argv)
    return carry(ROOT, a.base, a.branch, a.dry_run)


if __name__ == "__main__":
    sys.exit(main())
