"""Study 0595: an invented CAD-motion side file (0104 format v1) for an imported model, as an Inventor add-in would
write it for an assembly built the usual way.

    python gen_sidefile.py <cache dir with tree.json> <joint sheet .joints.json> <out .fresing.json>

Per assembly level: the first child is grounded; every other child is held by three Flush constraints to the first
child (fully constrained = rigid); a fastener (bolt, nut, washer, screw, stud, pin) by one Insert (it may spin: rides
along). Each joint of the sheet becomes an Inventor assembly joint (rotational / slide) of its moving child against the
level's first other child, with the sheet's limits. Numbers are made up; only counts and sizes matter here.
"""
import json
import re
import sys

import numpy as np

FAST = re.compile(r"\b(BOLT|NUT|WASHER|SCREW|STUD|PIN|RIVET)\b", re.I)


def main(cache, sheet_path, out):
    tree = json.load(open(f"{cache}/tree.json"))
    nodes = tree["nodes"]
    scale = 1000.0 if tree.get("units", "m") == "m" else 1.0
    world = [None] * len(nodes)
    path = [None] * len(nodes)
    kids = {i: [] for i in range(-1, len(nodes))}
    for i, n in enumerate(nodes):
        m = np.array(n["matrix"], float)
        m[:3, 3] *= scale
        p = n["parent"]
        world[i] = m if p < 0 else world[p] @ m
        path[i] = () if p < 0 else path[p] + (n["instance"] or n["name"] + ":1",)
        kids[p].append(i)
    by_uid = {n["uid"]: i for i, n in enumerate(nodes)}
    sheet = json.load(open(sheet_path))["joints"]
    moving = {}
    for j in sheet:
        for u in j["parts"]:
            if u in by_uid:
                moving[by_uid[u]] = j
    occs, cons, joints = [], [], []
    nc = 0

    def vec(v):
        return [round(float(x), 4) for x in v]

    for i, n in enumerate(nodes):
        if n["parent"] < 0:
            continue
        w = world[i]
        occs.append({"path": list(path[i]), "kind": n["kind"], "file": n["name"] + (".iam" if n["kind"] == "assembly" else ".ipt"),
                     "part_number": n["name"], "grounded": False, "suppressed": False, "visible": True,
                     "flexible": False, "pattern": False, "matrix": vec(w.reshape(-1)),
                     "dof": {"translations": [], "rotations": []}})
    occ_ix = {tuple(o["path"]): o for o in occs}
    for a, ch in kids.items():
        if a < 0 or not ch:
            continue
        lvl = list(path[a])
        first = next((c for c in ch if c not in moving), ch[0])
        occ_ix[path[first]]["grounded"] = True
        for c in ch:
            if c == first:
                continue
            w = world[c]
            o = w[:3, 3]
            if c in moving:
                j = moving[c]
                d = np.array(j["axis"]["direction"], float)
                x = np.cross(d, [0, 0, 1] if abs(d[2]) < 0.9 else [1, 0, 0])
                org = {"point": vec(j["axis"]["point"]), "z": vec(d), "x": vec(x / np.linalg.norm(x))}
                lim = {"min": j["limits"][0], "max": j["limits"][1]} if j.get("limits") else None
                kind = "rotational" if j["type"] == "rotate" else "slide"
                nc += 1
                joints.append({"name": f"{kind.title()}:{nc}", "type": kind, "assembly": lvl, "suppressed": False,
                               "locked": False, "one": {"occurrence": list(path[c]), "origin": org},
                               "two": {"occurrence": list(path[first]), "origin": org},
                               "angle": 0.0, "linear": 0.0,
                               "angle_limits": lim if kind == "rotational" else None,
                               "linear_limits": lim if kind == "slide" else None})
                continue
            if FAST.search(nodes[c]["name"]):
                z = w[:3, 2]
                nc += 1
                cons.append({"name": f"Insert:{nc}", "type": "insert", "assembly": lvl, "suppressed": False,
                             "healthy": True,
                             "one": {"occurrence": list(path[c]), "geometry": {"type": "circle", "point": vec(o),
                                                                               "direction": vec(z), "radius": 6}},
                             "two": {"occurrence": list(path[first]), "geometry": {"type": "circle", "point": vec(o),
                                                                                   "direction": vec(-z), "radius": 6}},
                             "value": 0.0, "limits": None, "solution": "opposed"})
                continue
            for k in range(3):
                nrm = w[:3, k]
                nc += 1
                g = {"type": "plane", "point": vec(o), "direction": vec(nrm)}
                cons.append({"name": f"Flush:{nc}", "type": "flush", "assembly": lvl, "suppressed": False,
                             "healthy": True, "one": {"occurrence": list(path[c]), "geometry": g},
                             "two": {"occurrence": list(path[first]), "geometry": dict(g)},
                             "value": 0.0, "limits": None, "solution": "aligned"})
    data = {"format": "fresing-cad-motion", "version": 1,
            "written_by": {"app": "invented (study 0595)", "app_version": "", "script": "gen_sidefile.py"},
            "document": {"name": "invented ship", "step_file": tree["source"]}, "units": {"length": "mm", "angle": "deg"},
            "frame": "top assembly", "occurrences": occs, "constraints": cons, "joints": joints, "problems": []}
    with open(out, "w") as fh:
        json.dump(data, fh, separators=(",", ":"))
    print(json.dumps({"occurrences": len(occs), "constraints": len(cons), "joints": len(joints),
                      "sheet_joints": len(sheet)}))


if __name__ == "__main__":
    main(*sys.argv[1:4])
