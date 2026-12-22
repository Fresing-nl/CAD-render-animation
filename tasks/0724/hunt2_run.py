"""Task 0724: ``tasks/0670/hunt_run.py`` with this folder's driver; ``--part i/n`` takes every n-th case, so that n runs
work side by side. Same arguments otherwise.

    ~/venv/bin/python tasks/0724/hunt2_run.py --cases <json> --out <dir> [--part 0/3] [--hang 120]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "0670"))
import hunt_run  # noqa: E402

hunt_run.HERE = HERE
os.environ.setdefault("LP_NUM_THREADS", "1")       # the software drawing on one core: several apps side by side
if "--part" in sys.argv:
    i = sys.argv.index("--part")
    k, n = (int(x) for x in sys.argv[i + 1].split("/"))
    del sys.argv[i:i + 2]
    ci, oi = sys.argv.index("--cases") + 1, sys.argv.index("--out") + 1
    cases = json.load(open(sys.argv[ci]))[k::n]
    sys.argv[oi] = f"{sys.argv[oi]}-{k}"
    os.makedirs(sys.argv[oi], exist_ok=True)
    sys.argv[ci] = os.path.join(sys.argv[oi], "cases.json")
    json.dump(cases, open(sys.argv[ci], "w"))
hunt_run.main()
