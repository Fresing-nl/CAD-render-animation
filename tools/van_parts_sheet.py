"""Pictures of a van with other parts on it (task 0903c): the van itself is drawn once and kept, so a new part is seen in seconds.

    ~/venv/bin/python tools/van_parts_sheet.py --out /tmp/look "step: bumper=bumper_step @ nose" "grey: bumper=bumper_grey, grille=grille_plain @ corner dusk"

Each text = name: choices @ place and light. Places: ``SPOTS`` here, ``SHOTS`` of ``van_sheet.py``, or a camera in quotes as there. Light: ``dusk``, ``grey``.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import pickle
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
SPOTS = {"cab": ((4.6, 2.8, 1.60), (.02, .0, 1.12), 50, .75), "nose": ((4.3, -2.25, 1.10), (.62, -.05, .66), 58, .62), "face": ((6.0, 0, 1.0), (0, 0, .74), 85, .58), "lamps": ((2.75, 2.05, 1.22), (.78, .66, .92), 52, .66), "fogs": ((2.3, 2.05, .75), (.76, .74, .50), 62, .66),
         "mirror": ((1.55, 3.0, 1.70), (-.42, 1.02, 1.50), 62, .70), "mirrorback": ((-2.9, 3.1, 1.75), (-.45, 1.05, 1.48), 70, .70), "handle": ((-.72, 2.25, 1.38), (-1.32, .98, 1.18), 50, .62), "flank": ((1.6, 5.6, 1.25), (-1.95, .9, .78), 50, .52),
         "low": ((.35, 4.4, .95), (-1.75, .95, .48), 50, .50), "arch": ((1.35, 3.1, .95), (-.02, .95, .52), 52, .66), "rail": ((-6.1, -3.3, 1.65), (-3.75, -.97, 1.30), 52, .56), "tail": ((-7.3, 2.0, 1.25), (-4.70, .28, .72), 52, .66), "taillamp": ((-6.7, 1.9, 1.35), (-4.80, .82, 1.0), 66, .80),
         "plate": ((-7.0, .95, 1.25), (-4.85, .30, .86), 58, .72)}


def kept_type(folder):
    """The van's own drawing stays in ``folder`` until the code it is made from changes."""
    from fresing_render.core.vehicles import slots as SL
    base = os.path.join(ROOT, "fresing_render", "core", "vehicles")
    h = hashlib.sha256()
    for n in ("vans_new/large.py", "van_kit.py", "kit.py", "parts.py", "van_people/_seat.py"):
        with open(os.path.join(base, n), "rb") as f:
            h.update(f.read().partition(b"\nTAGS = ")[0])                    # (what a type says of its slots changes nothing in its drawing)
    draw, code = SL._whole, h.hexdigest()

    def whole(t, v, level):
        f = os.path.join(folder, hashlib.sha256(repr((code, t.id, level, v.split, sorted(v._got.items(), key=str))).encode()).hexdigest()[:20] + ".pickle")
        if not os.path.isfile(f):
            m = draw(t, v, level)
            m.skin = m.warp = None
            os.makedirs(folder, exist_ok=True)
            with open(f"{f}.{os.getpid()}", "wb") as q:
                pickle.dump(m, q)
            os.replace(f"{f}.{os.getpid()}", f)
        with open(f, "rb") as q:
            return pickle.load(q)
    SL._whole = whole


# twelve fronts that go together: (name, colour, size, choices)
FRONTS = (
    ("Plain, to work", "RAL 9016", "", dict(bumper="bumper_grey", headlamps="lamps_halogen", grille="grille_plain", foglamps="fog_blank")),
    ("Parcels", "RAL 1021", "", dict(headlamps="lamps_halogen", grille="grille_plain", foglamps="fog_round")),
    ("Standard, as drawn", "RAL 9006", "", {}),
    ("Trade, with a step", "RAL 5010", "", dict(bumper="bumper_step", headlamps="lamps_halogen", grille="grille_bars", foglamps="fog_round")),
    ("All painted", "RAL 7016", "", dict(bumper="bumper_painted", headlamps="lamps_strip", grille="grille_chrome", foglamps="fog_corner", mirrors="mirrors_painted", handles="handles_painted")),
    ("Four-wheel drive", "RAL 6003", "four", dict(bumper="bumper_four", headlamps="lamps_led", grille="grille_plain", foglamps="fog_corner", arches="arches_wide")),
    ("Battery", "RAL 9010", "battery", dict(bumper="bumper_painted", headlamps="lamps_strip", grille="grille_closed", foglamps="fog_blank", mirrors="mirrors_camera", handles="handles_painted")),
    ("Roadside help", "RAL 1003", "", dict(bumper="bumper_grey", headlamps="lamps_led", grille="grille_bars", foglamps="fog_corner", mirrors="mirrors_long")),
    ("Hotel shuttle", "RAL 9005", "", dict(headlamps="lamps_strip", grille="grille_chrome", foglamps="fog_corner", mirrors="mirrors_painted", handles="handles_chrome")),
    ("Red, with a step", "RAL 3000", "", dict(bumper="bumper_step", headlamps="lamps_led", grille="grille_plain", foglamps="fog_corner")),
    ("Forest, skid plate", "RAL 6018", "four", dict(bumper="bumper_four", headlamps="lamps_halogen", grille="grille_bars", foglamps="fog_round", arches="arches_black")),
    ("Chrome and grey", "RAL 5024", "", dict(bumper="bumper_grey", headlamps="lamps_halogen", grille="grille_chrome", foglamps="fog_round")),
)


def model(picks, size="", level="close", cut=True):
    """The van with these parts as one model, always cut into core, slices and parts (``cut`` False: nothing chosen, drawn in one)."""
    from fresing_render.core.vehicles import modular, slots as SL, van_frame as F
    from tools.van_sheet import spec_of
    sp = spec_of("large", size)
    if picks:
        from fresing_render.core import vehicles as V
        sp, said = V.change_said(sp, **picks)
        for w in said:
            print("said:", w)
    lay = F.FRAME.layout(sp)
    if lay.clashes:
        raise SystemExit(f"{picks}: {[c.text for c in lay.clashes]}")
    ps = lay.pieces()
    if cut and ps[0].module.id == "large":                                    # nothing chosen: the kept drawing all the same
        ps = [SL._cut(ps[0], i) for i in ("", *(s.id for s in ps[0].module.slots if s.drawn))] + ps[1:]
    return modular.joined(ps, lay.axle_list(), level, False, F.BUDGET), sp


def read(text):
    name, _, rest = text.partition(":")
    what, _, how = rest.partition("@")
    picks, size = {}, ""
    for q in what.split(","):
        k, eq, v = q.strip().partition("=")
        if eq:
            picks[k] = v.split("+") if k in ("at_front", "at_rear", "on_roof", "front") else v
        elif k:
            size = f"{size} {k}".strip()
    words = how.split()
    if "RAL" in words:
        i = words.index("RAL")
        words[i:i + 2] = [f"RAL {words[i + 1]}"]
    light = {w for w in words if w in ("dusk", "all", "grey", "near", "light", "whole") or w.startswith("RAL")}
    return name.strip(), picks, size, [w for w in words if w not in light], light


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", nargs="*", help="none: every picture of the page that is not there yet (tools/van_parts_page.py)")
    p.add_argument("--out", required=True)
    p.add_argument("--keep", default=os.path.join(os.path.expanduser("~"), ".cache", "van_parts"))
    p.add_argument("--width", type=int, default=640)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--colour", default="")
    a = p.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    import bpy  # noqa: F401  (first: it brings mathutils)
    from tools import van_sheet as VS
    kept_type(a.keep)
    from fresing_render.core import lamps as CL
    CL.STATES.setdefault("ALL", ("Driving, fog lamps on", "", {**CL.STATES["DRIVING"][2], "fogf": CL.STATES["DRIVING"][2]["low"]}))              # for the pictures only
    from tools.van_parts_page import wanted
    for text in a.what or wanted():
        if not a.what:
            name = text.partition(":")[0]
            try:                                                                    # several at once share the work: who makes the mark first
                os.close(os.open(os.path.join(a.out, name + ".busy"), os.O_CREAT | os.O_EXCL))
            except FileExistsError:
                continue
            if os.path.isfile(os.path.join(a.out, name + ".jpg")):
                continue
        t = time.time()
        name, picks, size, places, light = read(text)
        scene = VS.ready(a.samples)
        cam, sun = VS.stage(scene, "dusk" in light, "grey" in light)
        level = next((q for q in ("near", "light") if q in light), "close")
        m, _sp = model(picks, size, level, "whole" not in light)
        colour = next((q for q in light if q.startswith("RAL")), a.colour)
        made, VS.made = VS.made, lambda *_a, **_k: m
        try:
            VS.put(scene, "large", size, level, colour, "ALL" if "all" in light else "DRIVING" if "dusk" in light else "OFF", grey="grey" in light)
        finally:
            VS.made = made
        for place in places:
            shot = {**VS.SHOTS, **SPOTS}.get(place) or VS.cam_text(place.replace("_", " "))
            VS.shoot(scene, cam, sun, os.path.join(a.out, f"{name}{'_' + place if len(places) > 1 else ''}.jpg"), *shot, a.width)
        print(name, round(time.time() - t, 1), "s", flush=True)


if __name__ == "__main__":
    main()
