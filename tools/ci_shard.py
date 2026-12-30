"""Task 0583 (prototype): run one piece of a long pytest file – a pytest plugin, no change to the tests.

    FR_SHARDS='{"tests/test_air.py": {"i": 1, "k": 2, "alone": ["tests/test_air.py::test_queue_render_blows_the_part_clean"]}}' \\
        PYTHONPATH=tools python -m pytest -p ci_shard tests/test_air.py

Piece ``i`` of ``k`` of a file: its slow tests named in ``alone`` get pieces 1, 2 … of their own (in that order), the
other tests go round the remaining pieces in the order pytest collects them (all pieces when every piece holds a slow
test). Files not named in FR_SHARDS run whole. A module-scoped fixture runs again in every piece that uses it – the
price of the cut (tools/ci_layout.py counts it).

Task 0791 – **a piece that stops** (21 Dec 2026: 13.7 minutes without a line, then GitHub ended the job and nobody could
see where it stood): ``DUMP_BEFORE_S`` before the job's own time limit (JOB_T0 + FR_JOB_MIN) every test process – the
pytest-xdist workers too – prints where each of its threads is. Nothing is stopped or tried again: a slow piece goes on.
"""

from __future__ import annotations

import faulthandler
import json
import os
import sys
import time

DUMP_BEFORE_S = 90
_DUMP: dict = {"to": None, "at": 0.0}


def dump_at(env) -> float:
    """The time (time.time()) at which the threads' places are printed; 0.0 = not in a job that says its limit."""
    try:
        return float(env["JOB_T0"]) + float(env["FR_JOB_MIN"]) * 60 - DUMP_BEFORE_S
    except (KeyError, ValueError):
        return 0.0


def _listen() -> None:
    """Task 1022: a piece whose time is over asks where the test stands before it stops it (tools/test_reach.py). Not into
    the job's log: a file that was only slow would be read there as one that failed."""
    if os.environ.get("FR_EACH_AT") and hasattr(faulthandler, "register") and "PYTEST_XDIST_WORKER" not in os.environ:
        import signal
        _DUMP["where"] = open(os.environ["FR_EACH_AT"] + ".where", "w")
        faulthandler.register(signal.SIGUSR1, file=_DUMP["where"], all_threads=True, chain=False)


def _open_dump() -> None:
    """The job's real error output, before pytest takes it over: a worker opens the one of the main process."""
    _DUMP["at"] = dump_at(os.environ)
    if not _DUMP["at"] or not hasattr(faulthandler, "dump_traceback_later"):
        return
    path = os.environ.get("FR_DUMP_TO", "")
    try:
        _DUMP["to"] = open(path, "w") if path else os.fdopen(os.dup(2), "w")
    except OSError as exc:
        print(f"ci_shard: no place to print a stopped piece's threads ({exc})", file=sys.stderr)
        return
    if not path:
        os.environ["FR_DUMP_TO"] = f"/proc/{os.getpid()}/fd/{_DUMP['to'].fileno()}"


def _arm() -> None:
    left = _DUMP["at"] - time.time()
    if _DUMP["to"] is not None and left > 0:
        faulthandler.dump_traceback_later(left, file=_DUMP["to"])


_open_dump()
_listen()
_arm()


def pytest_runtest_logstart(nodeid, location):
    at = os.environ.get("FR_EACH_AT")          # task 0877b: tools/test_reach.py names the test a stopped process was in
    if at and "PYTEST_XDIST_WORKER" not in os.environ:
        with open(at, "w", encoding="utf-8") as fh:
            fh.write(nodeid)
    _arm()                 # again for every test: pytest takes the timer off after a failed one


def pytest_runtest_logreport(report):
    """Task 1022: a failure is written down when it happens. After the Ctrl+C of a piece whose time is over nobody can tell
    a fault from the stop (Blender turns the stop into an error of the operator it was in), and a killed process says nothing."""
    at = os.environ.get("FR_EACH_AT")
    if at and report.failed and "PYTEST_XDIST_WORKER" not in os.environ:
        with open(at + ".red", "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"id": report.nodeid, "text": str(report.longrepr)[-6000:]}) + "\n")


def piece_of(nodeids: list[str], k: int, alone: list[str]) -> dict[str, int]:
    """{nodeid: piece 1..k} for one file's tests, in collection order."""
    alone = [n for n in alone if n in nodeids][:k]
    out = {n: i + 1 for i, n in enumerate(alone)}
    rest = [n for n in nodeids if n not in out]
    free = list(range(len(alone) + 1, k + 1)) or list(range(1, k + 1))
    for j, n in enumerate(rest):
        out[n] = free[j % len(free)]
    return out


def pytest_collection_modifyitems(config, items):
    spec = json.loads(os.environ.get("FR_SHARDS") or "{}")
    if not spec:
        return
    by_file: dict[str, list] = {}
    for it in items:
        by_file.setdefault(it.nodeid.split("::")[0], []).append(it)
    drop = set()
    for f, its in by_file.items():
        s = spec.get(f)
        if not s:
            continue
        # a slow test is named without its parameters too (test_x covers test_x[a], test_x[b])
        names = [it.nodeid for it in its]
        alone = [n for a in s.get("alone", []) for n in names if n == a or n.startswith(a + "[")]
        got = piece_of(names, int(s["k"]), list(dict.fromkeys(alone)))
        want = {int(x) for x in (s["i"] if isinstance(s["i"], list) else [s["i"]])}
        drop |= {n for n in names if got[n] not in want}
        print(f"\nci_shard: {f} piece {s['i']}/{s['k']}: {sum(1 for n in names if n not in drop)} of {len(names)} tests")
    if drop:
        config.hook.pytest_deselected(items=[it for it in items if it.nodeid in drop])
        items[:] = [it for it in items if it.nodeid not in drop]
