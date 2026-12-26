"""Study 0755 – form (a): a generated house written as task 0618's workshop dict and run through the REAL
``core/workshop.py`` (``from_data`` / ``check`` / ``parts``) as it is on ``main``. What breaks is the finding.

    ~/venv/bin/python form_a.py            # every kind x seeds 1-3 (NL), and a row of three as one workshop

Mapping: outline corners → nodes, edges → walls (thickness = the wall), the building → one room (eaves, roof, pitch,
ridge), every window / door of every storey → an opening with its sill above the ground (0618 has one floor: an upper
window is a high window in a tall wall). What 0618 has no field for rides as an unknown key (``storeys_0755`` …).
"""

from __future__ import annotations

import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import gen  # noqa: E402
import geom as G  # noqa: E402
import mesh as MS  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402

ROOF_MAP = {"flat": "flat", "gable": "pitched", "mono": "mono", "hip": "pitched"}


def convert(d: dict, prefix="", at=(0.0, 0.0)) -> tuple[dict, list]:
    """(workshop dict, what was lost on the way – plain sentences)."""
    lost = []
    o = [tuple(p) for p in d["outline"]]
    nodes = {f"{prefix}n{i}": [round(p[0] + at[0], 3), round(p[1] + at[1], 3)] for i, p in enumerate(o)}
    walls, ops = [], []
    for i, (a, b) in enumerate(G.edges(o)):
        wid = f"{prefix}w{i}"
        walls.append({"id": wid, "a": f"{prefix}n{i}", "b": f"{prefix}n{(i + 1) % len(o)}", "thickness": d["wall"],
                      "material": d["walls"]})
        L = G.length((a, b))
        for st in range(d["storeys"]):
            for ch, u0, u1, z0, z1 in MS._openings(d, i, L, st):
                kind = "door" if ch == "D" else "gate" if ch == "R" else "window"
                if ch == "S":
                    lost.append("a shop window became a plain window")
                ops.append({"id": f"{prefix}o{len(ops)}", "wall": wid, "at": round((u0 + u1) / 2, 3),
                            "width": round(u1 - u0, 3), "height": round(z1 - z0, 3), "sill": round(z0, 3),
                            "kind": kind})
        if d["attic"] and d["edges"][i]["attic"]:
            lost.append("the attic window in a gable (0618's gable has no openings above the eaves)")
    rx = d["roof"]
    room = {"id": f"{prefix}r", "nodes": list(nodes), "name": d["kind"], "eaves": d["eaves"],
            "roof": ROOF_MAP.get(rx["type"], "flat"), "roof_material": d["roof_mat"], "floor": ""}
    if rx["type"] == "hip":
        lost.append("the hip roof (0618 has flat / pitched / mono / open / saw-tooth: drawn as a gable)")
    if room["roof"] != "flat":
        room["pitch"] = rx["pitch"]
        room["ridge"] = 0.0 if rx["parts"] and rx["parts"][0]["ridge"] == "x" else 90.0
        if len(rx["parts"]) > 1:
            lost.append(f"an L / T roof of {len(rx['parts'])} parts (0618: one ridge per room)")
    if d["storeys"] > 1:
        lost.append(f"{d['storeys']} storeys: no floors, no inner stair (one room, one floor level)")
    for k, v in d["extras"].items():
        if v not in (None, [], {}, False):
            lost.append(f"extras '{k}' ({len(v) if isinstance(v, list) else 1})")
    out = {"format": 1, "name": d["name"], "nodes": nodes, "walls": walls, "rooms": [room], "openings": ops,
           "columns": [], "plan": None, "storeys_0755": d["storeys"], "generated": d["generated"]}
    return out, lost


def merge(dicts):
    """Several converted houses as one workshop (a row): party walls shared – the same two corners → one wall."""
    out = {"format": 1, "name": "row", "nodes": {}, "walls": [], "rooms": [], "openings": [], "columns": [],
           "plan": None}
    by_xy = {}
    rename = {}
    for dd in dicts:
        for k, v in dd["nodes"].items():
            key = (round(v[0], 2), round(v[1], 2))
            if key in by_xy:
                rename[k] = by_xy[key]
            else:
                by_xy[key] = k
                rename[k] = k
                out["nodes"][k] = v
    seen = {}
    wren = {}
    for dd in dicts:
        for w in dd["walls"]:
            a, b = rename[w["a"]], rename[w["b"]]
            key = frozenset((a, b))
            if key in seen:
                wren[w["id"]] = seen[key]
                continue
            seen[key] = w["id"]
            wren[w["id"]] = w["id"]
            out["walls"].append({**w, "a": a, "b": b})
        for r in dd["rooms"]:
            out["rooms"].append({**r, "nodes": [rename[n] for n in r["nodes"]]})
        for o in dd["openings"]:
            out["openings"].append({**o, "wall": wren[o["wall"]]})
    return out


def run(dct):
    try:
        ws = W.from_data(dct)
    except Exception as e:      # noqa: BLE001
        return {"error": f"from_data: {type(e).__name__}: {e}"}
    probs = W.check(ws)
    try:
        ps = W.parts(ws, detail="full")
        tri = sum(sum(n - 2 for n in p.N) for p in ps.values())
    except Exception as e:      # noqa: BLE001
        return {"problems": probs, "error": f"parts: {type(e).__name__}: {e}"}
    back = W.to_data(ws) if hasattr(W, "to_data") else {}
    kept = [k for k in ("storeys_0755", "generated") if k in back]
    return {"problems": probs, "parts": len(ps), "triangles": tri, "unknown_keys_kept": kept,
            "levels": sorted({r.get("level", 0) for r in back.get("rooms", [])})}


def main():
    rows = []
    lost_all = Counter()
    for kind in ("detached", "semi", "row", "flats", "farm", "barn", "shop", "office", "school", "industry"):
        for seed in (1, 2, 3):
            d = gen.generate(kind, seed, "nl")
            dct, lost = convert(d)
            r = run(dct)
            for x in set(lost):
                lost_all[x.split(" (")[0] if "storeys" not in x else "storeys > 1: no floors, no inner stair"] += 1
            rows.append({"kind": kind, "seed": seed, "lost": sorted(set(lost)), **{k: v for k, v in r.items()
                                                                                    if k != "problems"},
                         "problems": [str(p)[:160] for p in r.get("problems", [])][:6]})
    for r in rows:
        print(json.dumps(r))
    # a row of three generated as one group, as one workshop
    road = [(0.0, 0.0), (40.0, 0.0)]
    ds = [d for d in gen.street(road, 1, "nl", {"row": 1}, seed=5)][:3]
    conv = []
    for k, d in enumerate(ds):
        wo = gen.world_outline(d)
        d2 = dict(d, outline=[[round(x, 3), round(y, 3)] for x, y in wo])
        c, _l = convert(d2, prefix=f"h{k}")
        conv.append(c)
    m = merge(conv)
    r = run(m)
    print(json.dumps({"row_of_three": True, "walls": len(m["walls"]), "rooms": len(m["rooms"]),
                      **{k: v for k, v in r.items() if k != "problems"},
                      "problems": [str(p)[:200] for p in r.get("problems", [])][:8]}))
    print(json.dumps({"lost_counts": lost_all}))


if __name__ == "__main__":
    main()
