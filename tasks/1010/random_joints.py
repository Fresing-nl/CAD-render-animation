"""200 random joints of the model for 3D printing, tried on the written files (task 1010, the independent tester).

    ~/venv/bin/python tasks/1010/random_joints.py <first seed> <last seed> <out.jsonl>

One line of JSON per machine; the machines and the checks are in ``tests/test_print_random.py``. A seed repeats exactly."""

import faulthandler
import json
import os
import re
import shutil
import signal
import sys
import time
import traceback

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tests"))
import test_print_random as tr  # noqa: E402
from fresing_render.core import print_model as pm  # noqa: E402


class Late(BaseException):
    """(not an Exception: the module under test swallows those)"""


def one(seed: int, again: bool = True) -> dict:
    job, meshes, what = tr.machine(seed)
    st = job["settings"]
    out = {"seed": seed, "what": what, "set": " ".join(str(st[k]) for k in ("ratio", "gap", "pin", "how", "printer"))}
    out["asked"] = [[j["name"], j["style"], [round(float(x), 2) for x in j["axis"]],
                     [None if v is None else round(v * (57.29578 if j["kind"] == "TURN" else 1000 / st["ratio"]), 1)
                      for v in (j["lo"], j["hi"])]] for j in job["joints"]]
    t0 = time.time()
    res, t = tr.played(job, meshes)
    out["work"] = round(res["seconds"], 1)
    out["wall"] = round(time.time() - t0, 1)
    out["rows"] = [{k: (round(r[k], 3) if isinstance(r[k], float) else r[k]) for k in
                    ("name", "style", "option", "least", "warn", "way", "hold", "note", "how", "stops", "my least", "my way", "over",
                     "head mm2", "nut mm2") if k in r} for r in t.got["joints"]]
    out["bad"], out["seen"] = t.bad, t.seen
    out["refused"] = [[q.name, w] for q, w, _f in res["refused"]]
    out["notes"] = [n for n in res["notes"] if n[0] in ("joint", "bump", "loose", "lost")]
    for kind, name, text in res["notes"]:
        n = re.search(r"At 1 : (\d+) it moves \(tried\)", text)
        if kind == "joint" and n and again:
            r2 = pm.work({**job, "settings": {**st, "ratio": float(n.group(1))}}, meshes, scales=False)
            if name not in [m.link.name for m in r2["made"]]:
                t.bad.append((5, name, f"at 1 : {n.group(1)} it does not move: "
                              + str([w for q, w, _f in r2["refused"] if q.name == name])))
    for name, _w in out["refused"]:
        if not any(k == "joint" and n == name and re.search(r"\b(buy|tie)\b", x) for k, n, x in res["notes"]):
            t.bad.append((5, name, "refused without a word of what to do"))
    made = {m.link.name: m.link for m in res["made"]}
    for j in job["joints"]:
        q = made.get(j["name"])
        if q is not None and j["style"] != "THREAD" and (j["lo"] is None) != (j["hi"] is None):
            f = 57.29578 if j["kind"] == "TURN" else 1.0
            told = [x for k, n, x in res["notes"] if k == "joint" and n == j["name"]]
            t.seen.append((j["name"], f"one limit only, made for {q.lo * f:.1f} to {q.hi * f:.1f}; said: {told}"))
    out["all"] = round(time.time() - t0, 1)
    shutil.rmtree(t.folder, ignore_errors=True)
    return out


def main(a, b, path):
    def late(*_x):
        raise Late("over 240 s")
    signal.signal(signal.SIGALRM, late)
    for seed in range(int(a), int(b) + 1):
        signal.alarm(240)
        faulthandler.dump_traceback_later(250, exit=False)      # stuck inside one call of a library: where
        try:
            row = one(seed)
        except BaseException as e:
            row = {"seed": seed, "crash": repr(e), "where": traceback.format_exc()[-900:]}
            if isinstance(e, KeyboardInterrupt):
                raise
        signal.alarm(0)
        faulthandler.cancel_dump_traceback_later()
        with open(path, "a") as fh:
            fh.write(json.dumps(row, default=str) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:4])
