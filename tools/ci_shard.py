"""Task 0583 (prototype): run one piece of a long pytest file – a pytest plugin, no change to the tests.

    FR_SHARDS='{"tests/test_air.py": {"i": 1, "k": 2, "alone": ["tests/test_air.py::test_queue_render_blows_the_part_clean"]}}' \\
        PYTHONPATH=tools python -m pytest -p ci_shard tests/test_air.py

Piece ``i`` of ``k`` of a file: its slow tests named in ``alone`` get pieces 1, 2 … of their own (in that order), the
other tests go round the remaining pieces in the order pytest collects them (all pieces when every piece holds a slow
test). Files not named in FR_SHARDS run whole. A module-scoped fixture runs again in every piece that uses it – the
price of the cut (tools/ci_layout.py counts it).
"""

from __future__ import annotations

import json
import os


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
