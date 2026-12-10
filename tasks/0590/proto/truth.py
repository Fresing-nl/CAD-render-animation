"""Study 0590 – the known joints of the invented test models, written by hand from their makers' numbers.

A model's truth: **links** (name -> a regex on the part's uid path; a part belongs to the last link in the list that
matches it, so list outer links first), **either** (a regex on the part's name: parts that may sit on either side –
pins, way-cover sections that follow a slide, bearings between shaft and housing) and **joints** (link a, link b,
kind, a point on the axis in mm, direction). ``base`` = every part no link takes.
"""

from __future__ import annotations

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.abspath(os.path.join(HERE, "..", "..", "..", "tools"))


def _linkage():
    sys.path.insert(0, TOOLS)
    import make_test_linkage as L
    sys.path.remove(TOOLS)
    links = {"LIFTBASE": r"/LIFT\.BASE\.ASM#1/", "PLAT": r"/LIFT\.PLATFORM\.ASM#1/",
             "BARREL": r"/LIFT\.CYL\.BARREL#1/", "ROD": r"/LIFT\.CYL\.ROD#1/",
             "FBBASE": r"/FOURBAR\.BASE\.ASM#1/", "FBCRANK": r"/FOURBAR\.CRANK\.ASM#1/",
             "FBCOUP": r"/FOURBAR\.COUPLER\.ASM#1/", "FBROCK": r"/FOURBAR\.ROCKER\.ASM#1/",
             "SCBASE": r"/CRANK\.BASE\.ASM#1/", "SCCRANK": r"/CRANK\.CRANK\.ASM#1/", "SCROD": r"/CRANK\.ROD\.ASM#1/",
             "SCPIST": r"/CRANK\.PISTON\.ASM#1/"}
    for i in (1, 2, 3):
        links[f"IN{i}"] = rf"/LIFT\.ARM\.IN\.{i}#1/"
        links[f"OUT{i}"] = rf"/LIFT\.ARM\.OUT\.{i}#1/"
    Y = (0.0, 1.0, 0.0)
    X = (1.0, 0.0, 0.0)
    z = [L.Z0 + i * L.S for i in range(L.STAGES)]
    J = [("LIFTBASE", "IN1", "turn", (0.0, 0.0, L.Z0), Y)]
    for i in (1, 2, 3):
        J.append((f"IN{i}", f"OUT{i}", "turn", (L.C / 2, 0.0, z[i - 1] + L.S / 2), Y))
    for i in (2, 3):
        J.append((f"IN{i - 1}", f"OUT{i}", "turn", (L.C, 0.0, z[i - 1]), Y))
        J.append((f"OUT{i - 1}", f"IN{i}", "turn", (0.0, 0.0, z[i - 1]), Y))
    J.append(("OUT3", "PLAT", "turn", (0.0, 0.0, L.TOP), Y))
    J.append(("LIFTBASE", "OUT1", "slide", (L.C, 0.0, L.Z0), X))          # the roller on the base (rolls)
    J.append(("IN3", "PLAT", "slide", (L.C, 0.0, L.TOP), X))              # the roller under the platform
    gx, gz = L.CYL_G
    rx, rz = L.ARM * L.CYL_AT * math.cos(L.PHI0), L.Z0 + L.ARM * L.CYL_AT * math.sin(L.PHI0)
    ln = math.hypot(rx - gx, rz - gz)
    J += [("LIFTBASE", "BARREL", "turn", (gx, 0.0, gz), Y), ("BARREL", "ROD", "slide", (gx, 0.0, gz),
                                                              ((rx - gx) / ln, 0.0, (rz - gz) / ln)),
          ("ROD", "IN1", "turn", (rx, 0.0, rz), Y)]
    pa, pb, pc, pd = L.four_bar_points()
    J += [("FBBASE", "FBCRANK", "turn", (pa[0], 0, pa[1]), Y), ("FBCRANK", "FBCOUP", "turn", (pb[0], 0, pb[1]), Y),
          ("FBCOUP", "FBROCK", "turn", (pc[0], 0, pc[1]), Y), ("FBBASE", "FBROCK", "turn", (pd[0], 0, pd[1]), Y)]
    po, pbb, pp = L.slider_points()
    J += [("SCBASE", "SCCRANK", "turn", (po[0], 0, po[1]), Y), ("SCCRANK", "SCROD", "turn", (pbb[0], 0, pbb[1]), Y),
          ("SCROD", "SCPIST", "turn", (pp[0], 0, pp[1]), Y), ("SCBASE", "SCPIST", "slide", (pp[0], 0, pp[1]), X)]
    return dict(links=links, either=r"PIN|ROLLER", joints=J, loops=True)


def _cylinder():
    s = math.sqrt(0.5)
    Y = (0.0, 1.0, 0.0)
    links = {"ARM": r"/ARM\.ASM#1/", "B1": r"/CYL\.ASM#1/CYL\.BARREL#1/", "R1": r"/CYL\.ASM#1/CYL\.ROD#1/",
             "B2": r"/CYL\.ASM#2/CYL\.BARREL#1/", "R2": r"/CYL\.ASM#2/CYL\.ROD#1/",
             "TB": r"/TELE\.ASM#1/TELE\.BARREL#", "TS": r"/TELE\.ASM#1/TELE\.STAGE#", "TR": r"/TELE\.ASM#1/TELE\.ROD#"}
    J = [("base", "ARM", "turn", (300.0, 0.0, 1800.0), Y)]
    for b, r in (("B1", "R1"), ("B2", "R2")):
        J += [("base", b, "turn", (1500.0, 0.0, 450.0), Y), (b, r, "slide", (1500.0, 0.0, 450.0), (s, 0.0, s)),
              (r, "ARM", "turn", (2400.0, 0.0, 1350.0), Y)]
    J += [("base", "TB", "turn", (1500.0, 0.0, 450.0), Y), ("TB", "TS", "slide", (1500.0, 0.0, 450.0), (s, 0.0, s)),
          ("TS", "TR", "slide", (1500.0, 0.0, 450.0), (s, 0.0, s)), ("TR", "ARM", "turn", (2400.0, 0.0, 1350.0), Y)]
    return dict(links=links, either=r"PIN", joints=J, loops=True)


TRUTH = {
    "gantry": dict(links={"Y": r"/Y\.ASM#1/", "X": r"/X\.ASM#1/", "Z": r"/Z\.ASM#1/", "CAR": r"/CAROUSEL\.ASM#1/"},
                   either=r"^$",
                   joints=[("base", "Y", "slide", (0, 0, 0), (0, 1, 0)), ("Y", "X", "slide", (0, 0, 0), (1, 0, 0)),
                           ("X", "Z", "slide", (0, 0, 0), (0, 0, 1)),
                           ("base", "CAR", "turn", (1250.0, 0.0, 0.0), (0, 0, 1))]),
    "mill": dict(links={"Y": r"/Y\.ASM#1/", "X": r"/X\.ASM#1/", "Z": r"/Z\.ASM#1/",
                        "SP": r"/Z\.ASM#1/(SPINDLE|END MILL D10)#"},
                 either=r"WAY COVER Y (FRONT [1-5]|BACK [1-4])$",
                 joints=[("base", "Y", "slide", (0, 0, 0), (0, 1, 0)), ("Y", "X", "slide", (0, 0, 0), (1, 0, 0)),
                         ("base", "Z", "slide", (0, 0, 0), (0, 0, 1)), ("Z", "SP", "turn", (0, 0, 0), (0, 0, 1))]),
    "sequence": dict(links={"SHAFT": r"/(SHAFT|PULLEY|SKF KM 5[^/]*)#"}, either=r"BEARING|SPACER",
                     joints=[("base", "SHAFT", "turn", (0, 0, 0), (0, 0, 1))]),
    "sequence_frame": dict(links={"CAR": r"/(CARRIAGE|GRIPPER BLOCK)#"}, either=r"GRIPPER",
                           joints=[("base", "CAR", "slide", (0, 0, 0), (1, 0, 0))]),
}


def get(name: str, stress_joints: str = ""):
    if name == "linkage_a":
        return _linkage()
    if name == "cylinder_a":
        return _cylinder()
    if name == "stress":
        return _stress(stress_joints)
    return TRUTH[name]


def _stress(path):
    """The stress model's own joint sheet (``<step>.joints.json``)."""
    import re
    with open(path, encoding="utf-8") as fh:
        sheet = json.load(fh)
    links, J = {}, []
    specs = []
    for k, j in enumerate(sheet["joints"]):
        name = f"J{k}"
        pref = j["parts"][0]
        specs.append((name, pref, j))
        links[name] = "^" + re.escape(pref) + "(/|$)"
    # outer links first: sort by path depth
    links = dict(sorted(links.items(), key=lambda kv: kv[1].count("/")))
    for name, pref, j in specs:
        parent = "base"
        best = -1
        for n2, p2, _ in specs:
            if n2 != name and pref.startswith(p2 + "/") and p2.count("/") > best:
                parent, best = n2, p2.count("/")
        kind = "turn" if j["type"] == "rotate" else "slide"
        J.append((parent, name, kind, tuple(j["axis"]["point"]), tuple(j["axis"]["direction"])))
    return dict(links=links, either=r"^$", joints=J, names={f"J{k}": j["name"] for k, j in
                                                           enumerate(sheet["joints"])})
