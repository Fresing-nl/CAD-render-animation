"""Task 0792, step 4: the ten finished branches of 21 Dec 2026 on main as it was that evening (0.2.613), put on a
train by ``merge_train.build`` in a worktree that is thrown away. Nothing is pushed.

    python3 tasks/0792/replay.py [--tools <folder with another merge_train.py>] [--k 10] [--no-limits] [--keep <folder>]
"""
import argparse
import datetime as dt
import os
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MAIN = "263847ab"
TEN = [("0785", "eb5dbc95"), ("0784", "19fec709"), ("0613d", "origin/claude/busy-turing-yctvbz"),
       ("0778", "origin/claude/determined-hopper-e15lso"), ("0777", "origin/claude/gallant-dijkstra-bg5jz2"),
       ("0631d", "origin/claude/happy-lamport-bh1jn7"), ("0655e", "origin/claude/compassionate-maxwell-xuw94r"),
       ("0772", "origin/claude/exciting-ride-oxesxn"), ("0754", "28be6d71"),
       ("0623d", "origin/claude/lucid-cannon-0dttno")]


LIMITS = ("tests/test_tour.py", "tests/test_guide_search.py", "tests/test_ci_tools.py")
FROZEN = "tests/test_client_view_frozen.py"


def without_limits(git, sha, main_sha):
    """The branch as it would be with task 0792's rules: its raises of the limits left out (nothing to raise any more),
    and the count line of the Client view's list as it was where the branch left main."""
    fork = git("merge-base", main_sha, sha)
    env = dict(os.environ, GIT_INDEX_FILE=tempfile.mktemp())
    run = lambda *x, i=None: subprocess.run(["git", "-C", ROOT, *x], capture_output=True, text=True, check=True, env=env,
                                            input=i).stdout.strip()
    run("read-tree", sha)
    for f in LIMITS:
        run("update-index", "--cacheinfo", f"100644,{git('rev-parse', f'{fork}:{f}')},{f}")
    line = lambda ref: next(x for x in git("show", f"{ref}:{FROZEN}").splitlines() if "assert (len(FROZEN_A" in x)
    text = git("show", f"{sha}:{FROZEN}").replace(line(sha), line(fork)) + "\n"
    run("update-index", "--cacheinfo", f"100644,{run('hash-object', '-w', '--stdin', i=text)},{FROZEN}")
    return git("commit-tree", run("write-tree"), "-p", sha, "-m", "replay: without the raised limits")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tools", default=os.path.join(ROOT, "tools"))
    ap.add_argument("--k", type=int, default=len(TEN))
    ap.add_argument("--keep", default="")
    ap.add_argument("--no-limits", action="store_true", help="the branches without their raises of the limits")
    a = ap.parse_args()
    sys.path.insert(0, a.tools)
    import merge_train as mt
    git = lambda *x: subprocess.run(["git", "-C", ROOT, *x], capture_output=True, text=True, check=True).stdout.strip()
    main_sha = git("rev-parse", MAIN)
    entries = [{"task": t, "branch": b, "sha": git("rev-parse", b)} for t, b in TEN][:a.k]
    if a.no_limits:
        entries = [dict(e, sha=without_limits(git, e["sha"], main_sha)) for e in entries]
    wt = a.keep or os.path.join(tempfile.mkdtemp(prefix="fr-replay-"), "t")
    git("worktree", "add", "-q", "--detach", wt, main_sha)
    t0 = time.time()
    try:
        r = mt.build(main_sha, entries, lambda: "0.2.614", dt.date(2026, 12, 21), wt)
        print(f"on the train ({len(r['merged'])} of {len(entries)}): {', '.join(r['merged'])}")
        for kind in ("wait", "back"):
            for t, why in r[kind].items():
                print(f"{kind}: {t} - {why}")
        for n in r.get("settled", []):
            print("settled:", n)
        print("head", r["head"][:8], r["version"], f"{time.time() - t0:.0f} s")
    except mt.TrainError as exc:
        print("REFUSED:", exc, exc.tasks)
    finally:
        if not a.keep:
            subprocess.run(["git", "-C", ROOT, "worktree", "remove", "--force", wt])


if __name__ == "__main__":
    main()
