"""0829c: what the merge train reads from a red run whose piece was stopped at its 15-minute limit (GitHub: "cancelled" /
"timed_out") instead of failing. Usage: python3 train_cancelled.py"""
import os, sys, types
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 4, "tools")))
import merge_train as mt
E = mt.Env.__new__(mt.Env)
for how in ("failure", "cancelled", "timed_out"):
    jobs = [{"id": 1, "name": "Linux - test suite 7", "conclusion": how}, {"id": 2, "name": "Tests - verdict", "conclusion": "failure"}]
    E.cs = types.SimpleNamespace(gh=None, _jobs=lambda gh, i, latest: jobs, REPO="x/y",
                                 _log=lambda i: "FAILED tests/test_cables.py::test_slow - Timeout")
    print(how, "-> the train reads:", repr(E.failed_logs({"id": 5})))
