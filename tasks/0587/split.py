"""Task 0587: split py-spy samples (``record --native -f raw``) into where the time went.

    python3 tasks/0587/split.py <raw.txt> [--rate 50] [--group stress|module|none] [--top 40] [--json out.json]

Every sample is put in ONE kind by its innermost frame that says something (frames of libc, libm, libstdc++, the
loader and the kernel are passed over – they work for whoever called them):

- **python**  – the interpreter itself (``python3.13``, a ``.py`` frame on top): pure-Python loops, attribute and dict
  look-ups, calls, building lists. This is what Rust or better NumPy could take away.
- **blender** – ``bpy/__init__.so`` (Blender: RNA access, depsgraph, mathutils, BVH trees, file reading / writing).
- **numpy**   – NumPy's compiled code (``_multiarray_umath``, OpenBLAS) and its Python wrappers (``numpy/*.py``).
- **cpp**     – the other C / C++ libraries (OpenCascade ``OCP``, ``manifold3d``, ``scipy`` …).
- **wait**    – sleeping / waiting on a pipe, a lock or a child process (``poll``, ``select``, ``futex``, ``wait4``).

Each sample is also charged to the innermost frame in ``fresing_render`` (the app's own function that asked for the
work): ``--top`` lists those, with their kinds, in seconds (samples / rate).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import re

PASS = ("libc.so", "libc-", "libm.so", "libpthread", "libstdc++", "ld-linux", "libgcc_s", "[kernel", "libdl",
        "librt", "libgomp", "libtbb", "libjemalloc")
WAIT = ("poll", "select", "epoll_wait", "futex", "wait4", "waitpid", "nanosleep", "clock_nanosleep", "sem_wait",
        "pthread_cond_wait", "pthread_cond_timedwait", "__GI___poll", "accept", "recv", "read (libc", "sleep",
        "time.sleep", "_wait_for_tstate_lock", "lock_PyThread_acquire_lock", "PyThread_acquire_lock",
        "PyEvent_Wait", "PyMutex_Lock", "_PySemaphore_Wait", "pysleep")
FRAME = re.compile(r"^(?P<name>.*?) \((?P<where>[^()]*)\)$")


def kind_of(frames: list[str]) -> str:
    """The kind of one sample (frames outermost first)."""
    for fr in reversed(frames):
        m = FRAME.match(fr)
        name, where = (m.group("name"), m.group("where")) if m else (fr, "")
        low = fr.lower()
        if any(w in name for w in WAIT) or "select.poll" in low:
            return "wait"
        if any(p in where for p in PASS) or where.startswith("0x") or not where:
            continue
        if where.endswith(".py") or ".py:" in where or where.startswith("<frozen"):
            if "numpy/" in where:
                return "numpy"
            return "python"
        if "python3" in where or "libpython" in where:
            return "python"
        if "bpy/" in where or "__init__.so" in where:
            return "blender"
        if "numpy" in where or "openblas" in where.lower() or "scipy_openblas" in where:
            return "numpy"
        return "cpp"
    return "python"


def app_frame(frames: list[str]) -> str:
    for fr in reversed(frames):
        m = FRAME.match(fr)
        if m and "fresing_render/" in m.group("where"):
            w = m.group("where").split("fresing_render/", 1)[1]
            return f"{m.group('name')} ({w.rsplit(':', 1)[0]})"
    return "(outside the app)"


def stress_lines(root: str) -> dict:
    """def-name -> line id, read from pccheck/stress.py."""
    out, pend = {}, None
    for ln in open(os.path.join(root, "fresing_render", "pccheck", "stress.py"), encoding="utf-8"):
        m = re.match(r'@stress_line\("([^"]+)"', ln)
        if m:
            pend = m.group(1)
        m = re.match(r"def (\w+)\(", ln)
        if m and pend:
            out[m.group(1)] = pend
            pend = None
    return out


def group_of(frames: list[str], mode: str, lines: dict) -> str:
    procs = [f for f in frames if f.startswith("process ")]
    if len(procs) > 1:                                   # a helper program started by the app
        cmd = procs[-1]
        for key, tag in (("step_reader", "helpers: STEP reader"), ("clash", "helpers: clash"),
                         ("liquid", "helpers: liquid"), ("weld", "helpers: welds"),
                         ("stress_scene", "helpers: stress model maker")):
            if key in cmd:
                return tag
        return "helpers: other"
    frames = [f for f in frames if not f.startswith("process ")]
    if frames and frames[0].startswith("Thread._bootstrap"):
        return "(other threads of the app)"
    if mode == "stress":
        for fr in frames:
            m = FRAME.match(fr)
            if m and "pccheck/stress.py" in m.group("where") and m.group("name") in lines:
                return lines[m.group("name")]
        return "(set-up)"
    if mode == "lay":                                    # tasks/0532/run_big.py: which step of the study
        names = ";".join(frames)
        for key, tag in (("bake (fresing_render/blender/animation.py", "Build (251 frames)"),
                         ("set_up (lay_set_up.py", "draw + wind + hang the cable"),
                         ("import", "import"), ("_play", "playing"), ("frame_set", "playing")):
            if key in names:
                return tag
        return "(rest)"
    if mode == "case":
        for fr in frames:
            m = FRAME.match(fr)
            if m and m.group("name").startswith("case_"):
                return m.group("name")[5:]
        return "(set-up)"
    return "all"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("raw")
    ap.add_argument("--rate", type=float, default=50.0)
    ap.add_argument("--group", default="none")
    ap.add_argument("--top", type=int, default=40)
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    lines = stress_lines(root)
    kinds = collections.defaultdict(collections.Counter)          # group -> kind -> samples
    spots = collections.defaultdict(collections.Counter)          # (group, app frame) -> kind -> samples
    for raw in open(a.raw, encoding="utf-8", errors="replace"):
        raw = raw.rstrip("\n")
        if not raw:
            continue
        stack, _, n = raw.rpartition(" ")
        n = int(n)
        frames = stack.split(";")
        g = group_of(frames, a.group, lines)
        k = kind_of(frames)
        kinds[g][k] += n
        spots[(g, app_frame(frames))][k] += n
    r = a.rate
    order = ["python", "blender", "numpy", "cpp", "wait"]
    print(f"{'group':34} {'total s':>8} " + " ".join(f"{k:>8}" for k in order))
    tot = collections.Counter()
    for g, c in sorted(kinds.items(), key=lambda x: -sum(x[1].values())):
        tot.update(c)
        print(f"{g[:34]:34} {sum(c.values()) / r:8.1f} " + " ".join(f"{c[k] / r:8.1f}" for k in order))
    print(f"{'ALL':34} {sum(tot.values()) / r:8.1f} " + " ".join(f"{tot[k] / r:8.1f}" for k in order))
    print(f"\nTop app functions by pure-Python seconds (the app frame nearest the work):")
    rows = sorted(spots.items(), key=lambda x: -x[1]["python"])[: a.top]
    for (g, f), c in rows:
        print(f"{c['python'] / r:7.2f} py {c['blender'] / r:6.2f} bl {c['numpy'] / r:6.2f} np  {g[:22]:22} {f}")
    if a.json:
        json.dump({"rate": r, "kinds": {g: dict(c) for g, c in kinds.items()},
                   "spots": [[g, f, dict(c)] for (g, f), c in spots.items()]}, open(a.json, "w"), indent=0)


if __name__ == "__main__":
    main()
