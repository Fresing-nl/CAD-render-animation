"""Task 0890e2: every picture of the page of the dredgers (tools/ship_pictures.py), into e2/img/<ship>/<name>.jpg.

    ~/venv/bin/python tasks/0890_page/pictures_e2.py [h] [--only bow,side] [--quick]"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))


def cam(at, aim, lens, look="day"):
    return {"at": at, "aim": aim, "lens": lens, "look": look}


DIG = {"length": 201, "load": "sand", "load_kind": "mix", "load_full": 45, "stands": [["suction_pipe", {"side": "starboard", "state": "dig"}], ["suction_pipe", {"side": "port", "long": 60.5}]]}
# ship -> (design, the runs: (choices, level, named shots of the tool, own cameras))
SHIPS = {
    "h": ("hopper_dredger", [
        ({"length": 201}, "close", "bow,side,stern,above,mid", {}),
        ({"length": 201}, "close", "pipe,head,hopper,sand,bridge,house_aft", {}),
        ({"length": 201}, "close", "anchor,foredeck,bow_pipe,dry_bow,dry_stern,scale", {}),
        ({"length": 201}, "close", "dusk,grey,grey_pipe", {}),
        ({"length": 201}, "near", "", {"grey_near": cam([169, 80, 28], [22, 0, 5], 40, "grey"), "mid_near": cam([68, -46, 25], [17, -4, 6], 34)}),
        (DIG, "close", "low", {"work": cam([118, -104, 26], [2, -14, 2], 34), "work_near": cam([-20, -62, 14], [28, -16, 5], 30)}),
        ({"length": 92.1}, "close", "", {"small": cam([84, 34, 7], [10, 0, 4], 46), "small_mid": cam([34, -34, 15], [2, -5, 3], 30)}),
        ({"length": 92.1, "load": "none"}, "close", "", {"small_empty": cam([-74, -38, 8], [-8, 0, 5], 44)}),
        ({"length": 225}, "close", "", {"large": cam([203, 81, 7], [27, 0, 6], 48)})]),
}


def main(argv):
    only = argv[argv.index("--only") + 1].split(",") if "--only" in argv else None
    quick = ["--size", ".5", "--samples", "8"] if "--quick" in argv else ["--width", "1300", "--samples", "24", "--quality", "84"]
    out = os.environ.get("OUT", os.path.join(HERE, "e2", "img"))
    for k in [a for a in argv if a in SHIPS] or list(SHIPS):
        design, runs = SHIPS[k]
        for choices, level, named, cams in runs:
            named = ",".join(n for n in named.split(",") if n and (not only or n in only))
            cams = {n: c for n, c in cams.items() if not only or n in only}
            base = [sys.executable, os.path.join(ROOT, "tools", "ship_pictures.py"), "--design", design, "--set", json.dumps(choices), "--level", level, *quick]
            for more in ([["--shots", named, "--out", os.path.join(out, k)]] if named else []) + ([["--cam", json.dumps(cams), "--out", os.path.join(out, k)]] if cams else []):
                r = subprocess.run(base + more, capture_output=True, text=True)
                print(k, "\n".join(q for q in r.stdout.splitlines() if q.endswith(" s")) or r.stderr[-900:], flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
