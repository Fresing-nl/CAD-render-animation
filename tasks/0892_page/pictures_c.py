"""Task 0892c: the pictures of the page, c/img/<type>_<picture>.jpg – as she comes, at work, in her other sizes, in grey.

    ~/venv/bin/python tasks/0892_page/pictures_c.py [<type> …] [--again]        about a minute a picture; one that is there is left alone.
After a change of a shape first empty the store of made shapes (<Blender's data folder>/fresing_render/cache/boats): it goes by the choices, not by the code."""
import glob
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
OUT = os.path.join(HERE, "c", "img")

POLE = [["sonar_pole", {"side": "starboard", "rest": "work"}]]
# type: [(picture, the tool's shot, what is set, paint)]
PICTURES = {
    "ctv_wheelhouse_forward_2": [("bow", "bow", {}, ""), ("stern", "stern", {}, ""), ("side", "side", {}, ""), ("grey", "grey", {}, ""), ("long", "bow", {"length": 24.0, "house_roof": "all"}, "ORANGE")],
    "ctv_large_2": [("bow", "bow", {"length": 34.2}, ""), ("stern", "stern", {"length": 34.2}, ""), ("side", "side", {"length": 53.2}, ""), ("grey", "grey", {"length": 34.2}, ""), ("empty", "stern", {"length": 53.2, "load": "none", "cranes": []}, "GREEN"), ("long", "bow", {"length": 73.6}, "GREEN")],
    "pilot_boat": [("bow", "bow", {}, ""), ("stern", "stern", {}, ""), ("side", "side", {}, ""), ("grey", "grey", {}, ""), ("small", "bow", {"length": 15.7, "hull_bow": "plain", "house_mast": "short"}, "ORANGE")],
    "rescue_boat": [("bow", "bow", {}, ""), ("stern", "stern", {}, ""), ("side", "side", {}, ""), ("grey", "grey", {}, ""), ("small", "bow", {"length": 15.7, "hull_fender": "strip"}, "RED")],
    "patrol_boat": [("bow", "bow", {}, ""), ("stern", "stern", {}, ""), ("side", "side", {}, ""), ("grey", "grey", {}, ""), ("small", "bow", {"length": 14.5}, "BLACK")],
    "patrol_vessel": [("bow", "bow", {}, ""), ("stern", "stern", {}, ""), ("side", "side", {}, ""), ("grey", "grey", {}, ""), ("small", "bow", {"length": 30.0}, "SKY_BLUE")],
    "ctv_axe_bows_2": [("bow", "bow", {}, ""), ("stern", "stern", {}, ""), ("side", "side", {}, ""), ("grey", "grey", {}, ""), ("work", "crane_work", {}, ""), ("long", "bow", {"length": 34, "hull_fender": "tubes", "house_rafts": "four"}, "RED")],
    "crew_small_waterplane": [("stern", "stern", {}, ""), ("side", "side", {}, ""), ("grey", "grey", {}, ""), ("under", "dry_bow", {}, ""), ("long", "side", {"length": 28, "house_rafts": "four"}, "ORANGE")],
    "landing_craft_2": [("stern", "stern", {}, ""), ("side", "side", {}, ""), ("grey", "grey", {}, ""), ("small", "bow", {"length": 14.5, "load": "boxes"}, "SKY_BLUE")],
    "survey_boat": [("bow", "bow", {}, ""), ("stern", "stern", {}, ""), ("side", "side", {}, ""), ("grey", "grey", {}, ""), ("work", "work", {"stands": POLE}, ""), ("long", "bow", {"length": 28.0}, "BLUE")],
}
CAMS = {"work": {"at": [11.5, -15.5, 5.0], "aim": [0, -.6, 1.2], "lens": 46}}


def framed(names, again):
    """The pictures with a camera of their own, as the ones who drew the boats framed them: c/shots_*.json."""
    for f in sorted(glob.glob(os.path.join(HERE, "c", "shots_*.json"))):
        for o in json.load(open(f)):
            if (names and not any(o["name"].startswith(n) for n in names)) or (os.path.exists(os.path.join(OUT, o["name"] + ".jpg")) and not again):
                continue
            r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "boat_pictures.py"), "--design", o["design"], "--out", OUT, "--shots", "fit", "--name", o["name"], "--look", o["look"], "--set", json.dumps(o["set"]), "--cam", json.dumps(o["cam"]),
                                "--scheme", o.get("scheme", ""), "--width", "1200", "--samples", "26", "--quality", "84", "--dirt", ".25"], capture_output=True, text=True)
            print(o["name"], "made" if os.path.exists(os.path.join(OUT, o["name"] + ".jpg")) else "NOT MADE " + (r.stdout + r.stderr)[-600:], flush=True)


def main():
    again = "--again" in sys.argv
    asked = [q for q in sys.argv[1:] if not q.startswith("-")]
    os.makedirs(OUT, exist_ok=True)
    for name in [n for n in PICTURES if n in (asked or PICTURES)]:
        groups = {}
        for pic, shot, more, paint in PICTURES[name]:
            if again or not os.path.exists(os.path.join(OUT, f"{name}_{pic}.jpg")):
                groups.setdefault((json.dumps(more, sort_keys=True), paint, shot if shot in CAMS else ""), []).append((pic, shot))
        for (more, paint, cam), pics in groups.items():
            with tempfile.TemporaryDirectory() as d:
                run = [sys.executable, os.path.join(ROOT, "tools", "boat_pictures.py"), "--design", name, "--out", d, "--set", more, "--scheme", paint, "--width", "1200", "--samples", "26", "--quality", "84", "--dirt", ".25",
                       "--shots", "fit" if cam else ",".join(dict.fromkeys(s for _p, s in pics)), *(["--cam", json.dumps(CAMS[cam]), "--look", "day"] if cam else [])]
                r = subprocess.run(run, capture_output=True, text=True)
                for pic, shot in pics:
                    f = os.path.join(d, ("fit" if cam else shot) + ".jpg")
                    if os.path.exists(f):
                        os.replace(f, os.path.join(OUT, f"{name}_{pic}.jpg")) if os.stat(f).st_dev == os.stat(OUT).st_dev else open(os.path.join(OUT, f"{name}_{pic}.jpg"), "wb").write(open(f, "rb").read())
                        print(name, pic, "made", flush=True)
                    else:
                        print(name, pic, "NOT MADE", (r.stdout + r.stderr)[-600:], flush=True)
    framed(asked, again)


if __name__ == "__main__":
    main()
