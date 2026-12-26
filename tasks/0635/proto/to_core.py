"""Study 0635 – the prototype's stand-in settings written as task 0618's workshop dict (``core/workshop.py``).

0618's code came onto its branch (``claude/admiring-mendel-ni364e``) while this study was being finished; its note
``tasks/0618/WORKSHOP-API.md`` was on ``main`` before. ``convert`` is the mapping of the report's section 9 as code;
``core_check.py`` runs every generated workshop through the real ``from_data`` / ``check`` / ``parts``.

Nothing of 0618's code is copied here: ``load_core`` reads it from a path (``FR_WORKSHOP_CORE`` = the folder that
holds ``workshop.py``) or straight from git (``FR_WORKSHOP_REF``, default ``origin/main``, then 0618's branch).
"""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import tempfile

import workshop_gen as G

LAMPS = {"linear": "line", "highbay": "highbay", "bulkhead": "line"}
KNOWN = ("door", "double", "roller", "sectional", "gate", "window")
BRANCH_0618 = "origin/claude/admiring-mendel-ni364e"


def load_core():
    """0618's ``core/workshop.py`` as a module (never imported from this study's folder)."""
    folder = os.environ.get("FR_WORKSHOP_CORE")
    if not folder:
        repo = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
        folder = tempfile.mkdtemp(prefix="core0618_")
        for ref in (os.environ.get("FR_WORKSHOP_REF"), "origin/main", BRANCH_0618):
            if not ref:
                continue
            got = subprocess.run(["git", "-C", repo, "show", f"{ref}:fresing_render/core/workshop.py"],
                                 capture_output=True)
            if got.returncode == 0:
                with open(os.path.join(folder, "workshop.py"), "wb") as f:
                    f.write(got.stdout)
                break
        else:
            raise SystemExit("0618's core/workshop.py is on no ref I can read: set FR_WORKSHOP_CORE to its folder.")
    spec = importlib.util.spec_from_file_location("fr_workshop_core", os.path.join(folder, "workshop.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["fr_workshop_core"] = mod
    spec.loader.exec_module(mod)
    return mod


def convert(d: dict, core=None) -> dict:
    """The stand-in dict as 0618's. Rule settings stay rules; what 0618 does not know yet rides as unknown keys."""
    out = {"format": 1, "name": d["name"], "nodes": {k: list(v) for k, v in d["nodes"].items()}}
    fit = d.get("fittings", {})
    wid = {}
    walls = []
    for w in d["walls"]:
        i = f"w_{w['a']}{w['b']}"
        wid[frozenset((w["a"], w["b"]))] = (i, w["a"])
        row = {"id": i, "a": w["a"], "b": w["b"], "thickness": w["t"], "material": w.get("material", "")}
        if fit.get("plinth"):
            row["plinth"] = fit["plinth"]
        walls.append(row)
    out["walls"] = walls
    rooms = []
    for n, r in enumerate(d["rooms"]):
        x0, x1, y0, y1 = G.room_rect(d, r)
        row = {"id": f"r{n + 1}", "nodes": list(r["nodes"]), "name": r["name"], "eaves": r["eaves"],
               "roof": r["roof"], "roof_material": r.get("roof_material", ""), "floor": r.get("floor", ""),
               "roof_lights": 2 if r.get("roof_lights") else 0}
        if r["roof"] != "flat":
            row["pitch"] = r["pitch"]
            row["ridge"] = 0.0 if r.get("ridge", "x") == "x" else 90.0
        c = r.get("columns")
        if c:
            row["columns"] = "grid" if c.get("inner_rows") else "walls"
            row["column_bay"] = c["bay"]
            if c.get("inner_rows"):
                row["column_across"] = round(min(x1 - x0, y1 - y0) / (c["inner_rows"] + 1), 3)
        lamp = r.get("lamps")
        if lamp:
            row["lamps"] = LAMPS.get(lamp["kind"], "line")
            row["lamp_spacing"] = lamp["spacing"]
            row["lamp_drop"] = round(max(0.05, r["eaves"] - lamp["height"]), 3)
            if lamp["kind"] not in LAMPS or lamp["kind"] == "bulkhead":
                row["lamp_kind_0635"] = lamp["kind"]          # an unknown key inside a room: must come back
        rooms.append(row)
    out["rooms"] = rooms
    ops = []
    for n, o in enumerate(d["openings"]):
        i, first = wid[frozenset(o["wall"])]
        (ax, ay), (bx, by) = d["nodes"][o["wall"][0]], d["nodes"][o["wall"][1]]
        length = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
        at = o["at"] if o["wall"][0] == first else length - o["at"]
        kind = o["kind"] if o["kind"] in KNOWN else "gate"
        row = {"id": f"o{n + 1}", "wall": i, "at": round(at, 3), "width": o["width"], "height": o["height"],
               "sill": o["sill"], "kind": kind}
        if kind != o["kind"]:
            row["kind_0635"] = o["kind"]
        ops.append(row)
    out["openings"] = ops
    out["columns"] = []
    out["mezzanines"] = [dict(m) for m in d.get("mezzanines", [])]
    out["cranes"] = [dict(c) for c in d.get("cranes", [])]
    out["markings"] = [{"kind": "walkway", "line": w} for w in d.get("walkways", [])]
    out["plan"] = None
    for k in ("generated", "things", "fittings", "front", "machine_spot"):          # unknown keys at the top
        if k in d:
            out[k] = d[k]
    return out
