"""Task 0584: the counts merge driver (tools/merge_train.py) on the real merges of 5-9 Dec.

For each merge in data/merges.json (G = the branch's green [full run] commit, C = the commit the session pushed after
merging main): M = the main commit merged in C. Every file below that changed on both sides since merge-base(G, M) is
merged three ways – by plain git and by the driver – and compared with what the session pushed in C (version lines
and version stamps left out: the session also raised its version there).
Needs the commits: git fetch origin $(python3 -c "...G and C of data/merges.json").
    python3 tasks/0584/driver_check.py
"""
import collections
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import merge_train as mt  # noqa: E402

FILES = ("tools/ci_check_pccheck.py", "tools/ci_real_app.py", "fresing_render/__init__.py",
         "fresing_render/blender/tour.py", "fresing_render/pccheck/checks.py", "fresing_render/core/functions.py")


def git(*a):
    return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True).stdout


def anc(a, b):
    return subprocess.run(["git", "-C", ROOT, "merge-base", "--is-ancestor", a, b]).returncode == 0


def main_merged(g, c):
    for x in git("rev-list", "--merges", f"{g}..{c}").split():
        for p in git("rev-list", "--parents", "-n1", x).split()[1:]:
            if not anc(g, p):
                return p
    return None


def plain_git(o, a, b):
    with tempfile.TemporaryDirectory() as d:
        ps = []
        for n, t in (("a", a), ("o", o), ("b", b)):
            ps.append(os.path.join(d, n))
            open(ps[-1], "w", encoding="utf-8", newline="").write(t)
        return subprocess.run(["git", "merge-file", "-p", *ps], capture_output=True, text=True).returncode != 0


VERSION = __import__("re").compile(r"\b0\.2\.\d+\b")


def strip(t):
    """The lines, version lines dropped and every version number written as V (the session stamped its own)."""
    return [VERSION.sub("V", ln) for ln in t.splitlines() if not mt.VERSION_LINE.match(ln)]


def entries(t):
    """Order-free view: the lines' words, sorted (two sides kept in the other order compare equal)."""
    import re
    return sorted(w for ln in strip(t) for w in re.findall(r'"[^"]*": *\d+|[\w.]+', ln))


def main():
    rows = json.load(open(os.path.join(HERE, "data", "merges.json")))
    stat, per_file, diffs = collections.Counter(), collections.defaultdict(collections.Counter), []
    for r in rows:
        g, c = r["G"], r["first_cu"]
        m = main_merged(g, c)
        if not m:
            continue
        base = git("merge-base", g, m).strip()
        for f in FILES:
            o, a, b = (git("show", f"{x}:{f}") for x in (base, g, m))
            if not o or a == o or b == o:
                continue
            conflict = plain_git(o, a, b)
            text, left = mt.merge_files(o, a, b)
            if not left and f in mt.COUNT_FILES and f not in mt.VERSION_FILES:
                text = mt.merge_lines(o, a, b, add_same=True) or text
            hand = git("show", f"{c}:{f}")
            res = ("conflict left" if left else "same as by hand" if strip(text) == strip(hand)
                   else "same, both sides in the other order" if entries(text) == entries(hand)
                   else "differs from by hand")
            key = ("git: conflict" if conflict else "git: clean", "driver: " + res)
            stat[key] += 1
            per_file[f][key] += 1
            if res == "differs from by hand":
                import difflib
                d = [ln for ln in difflib.unified_diff(strip(hand), strip(text), "by hand", "driver", lineterm="", n=0)
                     if ln[:1] in "+-" and not ln.startswith(("+++", "---"))]
                diffs.append(f"{r['task']} {f}: " + " | ".join(x[:110] for x in d[:4]))
    print("merges:", len(rows))
    for k, v in sorted(stat.items()):
        print(f"{v:3d}  {k[0]:14s} {k[1]}")
    print()
    for f, cnt in per_file.items():
        print(f, {f"{a} / {b}": n for (a, b), n in cnt.items()})
    print()
    print("\n".join(diffs))


if __name__ == "__main__":
    main()
