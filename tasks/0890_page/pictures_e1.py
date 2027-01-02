"""Task 0890e1: every picture of the page of the three offshore work ships (tools/ship_pictures.py), into e1/img/<ship>_<name>.jpg.

    ~/venv/bin/python tasks/0890_page/pictures_e1.py [c|s|w] [--only bow,side] [--quick]"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))


def cam(at, aim, lens, look="day"):
    return {"at": at, "aim": aim, "lens": lens, "look": look}


def views(L, top, high, side=1):
    """The pictures every ship gets: ``top`` = how high she is with everything, ``high`` = what the middle of the picture looks at."""
    far = max(L, 1.25 * top)
    return {"bow": cam([.52 * L + .45 * far, side * .62 * far, 6], [.08 * L, 0, high], 38), "side": cam([0, 1.75 * far, 9], [0, 0, .42 * top], 44),
            "stern": cam([-.50 * L - .42 * far, side * .56 * far, 9], [-.08 * L, 0, high], 36), "above": cam([.5 * L + .28 * far, -.62 * far, .85 * far], [.02 * L, 0, .12 * top], 36),
            "dusk": cam([.5 * L + .42 * far, -.56 * far, 14], [.07 * L, 0, high], 36, "dusk"), "grey": cam([.5 * L + .45 * far, .62 * far, .26 * far], [.06 * L, 0, high], 36, "grey")}


CRANE = {"load": "foundations", "cranes": [["great_crane", {"stand": "starboard", "rise": 58, "turn": -75, "hook": "piece"}], ["knuckle_crane", {"stand": "port"}]]}
GANGWAY = {"load": "none", "stands": [["work_gangway", {"side": "port", "turn": 90, "rise": 4, "out": 60, "crutch": "no"}], ["work_boat", {"side": "starboard"}], ["work_kit", {"side": "starboard", "mix": "1"}],
                                      ["boat_landing", {}]]}
LEGS = {"load": "turbines", "cranes": [["leg_crane", {"stand": "starboard", "rise": 70, "turn": -68, "hook": "tower"}], ["knuckle_crane", {"stand": "port"}]]}
DOWN = ["--pose", '{"leg": -46}', "--lift", "13"]

# ship -> (design, the runs: (choices, level, extra arguments, named shots of the tool, own cameras))
SHIPS = {
    "c": ("crane_ship", [
        ({}, "close", [], "anchor,deck_low,dry_bow,dry_stern,scale", {**views(180, 80, 28), "bridge": cam([94, -21, 32], [66, -2, 30.5], 36)}),
        ({}, "close", [], "", {"foot": cam([-128, -62, 26], [-72, -12, 20], 32), "rest": cam([-20, 52, 24], [12, 0, 24], 32), "house": cam([28, 44, 24], [62, 4, 20], 30)}),
        (CRANE, "close", [], "", {"work": cam([95, -235, 34], [-22, -14, 42], 34), "hook": cam([-10, -92, 30], [-52, -40, 26], 30)}),
        ({}, "near", [], "", {"grey_near": views(180, 80, 28)["grey"], "bow_near": views(180, 80, 28)["bow"]}),
        ({"length": 125}, "close", [], "", {"small": views(125, 62, 20)["bow"]}), ({"length": 225}, "close", [], "", {"large": views(225, 98, 34)["bow"]})]),
    "s": ("service_ship", [
        ({}, "close", [], "bridge,dry_bow,dry_stern,scale", {**views(85, 36, 10), "anchor": cam([54, 24, 6], [36, 6, 4], 40), "deck_low": cam([-39.5, 3, 4.8], [-5, -1, 7.5], 25)}),
        ({}, "close", [], "", {"tower": cam([-34, 30, 20], [-7, 5, 11], 32), "boat": cam([10, -29, 9], [-1, -7, 6], 35), "stern_deck": cam([-52, -12, 11], [-10, 1, 8], 30)}),
        (GANGWAY, "close", [], "", {"work": cam([-75, 70, 24], [2, 8, 10], 36), "hook": cam([18, 46, 15], [-8, 18, 15], 30)}),
        ({}, "near", [], "", {"grey_near": views(85, 36, 10)["grey"], "bow_near": views(85, 36, 10)["bow"]}),
        ({"length": 58}, "close", [], "", {"small": views(58, 26, 7)["bow"]}), ({"length": 120, "house_heli": "yes"}, "close", [], "", {"large": views(120, 44, 13)["bow"]})]),
    "w": ("wind_installer", [
        ({}, "close", [], "dry_bow,dry_stern,scale", {**views(140, 84, 27), "bridge": cam([78, -20, 29], [50, -3, 27], 36), "anchor": cam([80, 38, 8], [56, 18, 5], 40), "deck_low": cam([-67, 4, 6.4], [0, -2, 12], 25)}),
        ({}, "close", [], "", {"leg": cam([-78, -58, 24], [-38, -16, 17], 32), "house": cam([2, 52, 26], [42, 4, 20], 30), "boom": cam([112, -46, 40], [52, -6, 30], 32), "ropes": cam([-4, -66, 90], [-36, -17, 66], 40)}),
        (LEGS, "close", DOWN, "", {"work": cam([150, -180, 22], [-8, -20, 64], 29), "hook": cam([-120, 95, 40], [-14, 0, 30], 32)}),
        ({}, "near", [], "", {"grey_near": views(140, 84, 27)["grey"], "bow_near": views(140, 84, 27)["bow"]}),
        ({"length": 95}, "close", [], "", {"small": views(95, 60, 20)["bow"]}), ({"length": 172}, "close", [], "", {"large": views(172, 120, 38)["bow"]})]),
}


def main(argv):
    only = argv[argv.index("--only") + 1].split(",") if "--only" in argv else None
    quick = ["--size", ".5", "--samples", "8"] if "--quick" in argv else ["--width", "1300", "--samples", "24", "--quality", "84"]
    out = os.environ.get("OUT", os.path.join(HERE, "e1", "img"))
    for k in [a for a in argv if a in SHIPS] or list(SHIPS):
        design, runs = SHIPS[k]
        for choices, level, extra, named, cams in runs:
            named = ",".join(n for n in named.split(",") if n and (not only or n in only))
            cams = {n: c for n, c in cams.items() if not only or n in only}
            base = [sys.executable, os.path.join(ROOT, "tools", "ship_pictures.py"), "--design", design, "--set", json.dumps(choices), "--level", level, *extra, *quick]
            for more in ([["--shots", named, "--out", os.path.join(out, k)]] if named else []) + ([["--cam", json.dumps(cams), "--out", os.path.join(out, k)]] if cams else []):
                r = subprocess.run(base + more, capture_output=True, text=True)
                print(k, "\n".join(q for q in r.stdout.splitlines() if q.endswith(" s")) or r.stderr[-900:], flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
