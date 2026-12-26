"""Task 0464 (merge train): the precheck's stamps_only judges big files line by line, in linear time.

A batch push merges several tasks; the precheck's "would this be a catch-up?" walk compared big changed files (the test
STEP files) with difflib and ran past its 10-minute limit (run 46434454320)."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import ci_precheck as P  # noqa: E402


def test_big_changed_files_are_judged_fast():
    old = "".join(f"#{i}=CARTESIAN_POINT('',({i}.5,{i * 3}.25,0.));\n" for i in range(200_000))
    new = "".join(f"#{i}=CARTESIAN_POINT('',({i}.5,{i * 3}.75,0.));\n" for i in range(200_000))
    t = time.perf_counter()
    assert not P.stamps_only(old, new, "0.2.11")                       # same line count, every line changed
    assert not P.stamps_only(old, new + "x\n", "0.2.11")               # a line more
    assert not P.stamps_only(old, new[: len(new) // 2], "0.2.11")      # half the lines
    assert time.perf_counter() - t < 5.0


def test_stamps_pair_up_by_place():
    old = 'stop("a", since="0.2.3")\n' * 3000 + 'x = 1\n'
    new = 'stop("a", since="0.2.11")\n' * 3000 + 'x = 1\n'
    assert P.stamps_only(old, new, "0.2.11")
    assert not P.stamps_only(old, new.replace("x = 1", "x = 2"), "0.2.11")
    lines = old.splitlines(keepends=True)
    assert not P.stamps_only(old, "".join(lines[1:] + lines[:1]), "0.2.11")   # lines moved, no stamp set
