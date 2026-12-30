"""1006k. Linux, repository root, fresh output directory outside this public tree.
PYTHONPATH=. ~/venv/bin/python tasks/1006/k/repeat.py /path/to/new/output
Each large job gets a fresh process. This serial replay can take hours.
"""
import json
import os
from pathlib import Path
import subprocess
import sys

from report import read, delta

HERE = Path(__file__).parent
SIZES = (2000, 10000, 25000, 100000)


def run(script, folder, *args):
    subprocess.run([sys.executable, HERE / script, folder, *map(str, args)], check=True)


def verify(folder):
    from trial import STOPS
    from coverage_check import MORE
    pairs = list(read(folder))
    main = {(p["before"]["stop"], p["before"]["n"]) for p in pairs if p["after"]["mode"] in ("blocks", "swap")}
    assert main == {(stop, n) for stop in STOPS for n in SIZES} | {(s, 100) for s in MORE}
    assert len(pairs) == len(main) + 4
    for p in pairs:
        trial = p["after"]
        if trial["mode"] in ("nodes", "collection"):
            assert (trial["stop"], trial["n"]) in (("lead_motions", 2000), ("weather_step", 25000))
        else:
            assert bool(trial.get("swap")) == (trial["n"] >= 25000)
        assert len(p["max_delta"]) == 6 and len(p["changed_pixels"]) == 6
        assert all(bool(d) == bool(n) for d, n in zip(p["max_delta"], p["changed_pixels"]))
    for mode in ("plain", "blocks"):
        for f in range(14, 20):
            assert delta(folder / f"soil-2000-{mode}-{f}.png",
                         folder / f"soil-2000-again_{mode}-{f}.png") == (0, 0)
    for n in SIZES[:3]:
        for rep in range(5):
            for mode in ("plain", "blocks"):
                assert len(json.loads((folder / "five-results" / f"{n}-{rep}-{mode}.json").read_text())) == 4
    print(len(pairs), "complete pairs,", sum(sum(p["changed_pixels"]) for p in pairs), "changed points")
    if any(max(p["max_delta"]) for p in pairs):
        print("Exact picture parity FAILED.")
        if "--require-exact" in sys.argv:
            raise SystemExit(1)


if __name__ == "__main__":
    folder = Path(sys.argv[1]).resolve()
    if sys.argv[2:] in (["--verify"], ["--verify", "--require-exact"]):
        verify(folder)
    else:
        folder.mkdir(parents=True, exist_ok=False)
        os.environ.update(BLENDER_USER_RESOURCES=str(folder / "settings"), XDG_CACHE_HOME=str(folder / "cache"),
                          OPENBLAS_NUM_THREADS="1")
        run("trial.py", folder)
        from trial import STOPS
        for n in SIZES:
            for stop in STOPS:
                for mode in ("plain", "blocks"):
                    run("trial.py", folder, stop, n, mode)
        for mode in ("nodes", "collection"):
            run("trial.py", folder, "lead_motions", 2000, mode)
            run("trial.py", folder, "weather_step", 25000, mode)
        for mode in ("again_plain", "again_blocks"):
            run("trial.py", folder, "soil", 2000, mode)
        for script in ("coverage_check.py", "isolate.py", "optics.py"):
            run(script, folder)
        for mode in ("single", "plain_direct", "blocks_direct", "plain_no_shadow", "blocks_no_shadow",
                     "plain_marker", "blocks_marker"):
            run("isolate.py", folder, mode)
        for bg in ("SEA", "SKY"):
            run("wide.py", folder, bg)
        run("five.py", folder / "five-results")
        verify(folder)
        run("report.py", folder, folder / "measurements.json")
