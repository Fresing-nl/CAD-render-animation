"""PYTHONPATH=. python tasks/1018_page/w2/measure.py [--new] > walk.jsonl

Run once per checkout. A row is one real close drawing, including shared courses.
"""

from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
import math
import sys
import time

import numpy as np

from fresing_render.core import building as B, building_draw as D, building_rows as R, building_styles as ST
from fresing_render.core.building_pieces import roof_parts as RP

STREETS = (
    ("nl_thirties", "row"),
    ("gb_thirties", "semi"),
    ("it_old_town", "row"),
    ("plain", "row"),
    ("plain", "shop"),
    ("it_old_town", "shop"),
)
NAMES = ("NL", "GB", "IT", "P", "PS", "IS")
ROOF = {
    "tiles",
    "roof",
    "ridge",
    "verge",
    "valley",
    "chimney",
    "pot",
    "gutter",
    "downpipe",
    "flashing",
    "roof window",
    "antenna",
    "eaves",
    "dormer",
    "solar",
}


def street(index):
    style, kind = STREETS[index]
    return R.street([(0, 0), (3000, 0)], 1018, {kind: 1}, {style: 1}, 9, (1,)).buildings[:200]


def one(job):
    index, j, b, new = job
    if new:
        b = RP.varied(b)
    start = time.perf_counter()
    d = D.draw(b, "close")
    elapsed = time.perf_counter() - start
    tags = {d.place(t) for t in np.unique(d.mesh.tag)}
    r = b.parts[0].roof
    det = ST.details(b)
    groups = {"roof": r.type}
    keys = [p for p in d.puts if p.key[0] == "roof/course" and d.slots[p.tag // D.STEP] == "main"]
    if keys:
        groups["tile"] = (
            keys[0].key[9] if len(keys[0].key) > 9 and keys[0].key[9] != "standard" else RP.profile(keys[0].key[2])
        )
    if ("main", "gutter") in tags:
        eaves = det.get("eaves", "gutter")
        groups["edge"] = [eaves, RP.trough(b) if new else None]
        groups["trough"] = (RP.trough(b) if new else None) or ("tray" if eaves == "box_gutter" else "round")
    if ("main/0", "downpipe") in tags:
        groups["pipe"] = (RP.drop(b, 0) if new else None) or det.get("downpipes", "round")
    if ("main/chimney/0", "chimney") in tags:
        top = det.get("chimney_top", "plain")
        variant = RP.terminal(b, "main/chimney/0") if new and min(r.chimneys[0][2:4]) >= 0.26 else None
        cowl = top in ("pots", "tall_pots") or B.place_number(B.number_of(b), "main/chimney/0/pot0") > 0.6
        groups["top"] = variant or ("hood" if top == "hood" else [top in ("band", "tall_pots"), cowl])
    for k, dormer in enumerate(r.dormers):
        if dormer["wall"] == 0 and (f"main/dormer/{k}", "dormer") in tags:
            groups["dormer"] = (RP.brow(b, dormer, k) if new else None) or dormer.get("form", "flat")
            break
    if ("main/roof window", "roof window") in tags:
        groups["light"] = (RP.light(b) if new else None) or "single"
    if ("main/antenna", "antenna") in tags:
        groups["aerial"] = (RP.mount(b) if new else None) or "ridge"
    mask = np.isin(d.mesh.tag % D.STEP, [D.WHAT[t] for t in ROOF])
    for tag in np.unique(d.mesh.tag[d.mesh.tag % D.STEP == D.WHAT["rail"]]):
        if "/" not in d.place(tag)[0]:
            mask |= d.mesh.tag == tag
    corners = np.repeat(mask, d.mesh.N)

    def packed(m, which=None):
        total = 0
        for key in m.KEYS:
            a = getattr(m, key)
            if a is not None:
                total += a.nbytes if which is None else a[corners if key in ("V", "UV", "D", "P") else which].nbytes
        return total

    own = int(np.sum(d.mesh.N[mask].astype(int) - 2))
    return dict(
        packed=packed(d.mesh, mask),
        piece=max((packed(p.pack) for p in keys), default=0),
        name=NAMES[index],
        j=j,
        n=B.number_of(b),
        at=b.at[0],
        kinds=groups,
        time=round(elapsed, 4),
        roof=own,
        body=d.mesh.triangles(),
        level=d.level,
        shared=max((p.pack.triangles() for p in keys), default=0),
        largest=max((p.pack.triangles() for p in d.puts), default=0),
        warnings=sorted(d.said),
    )


def block():
    """Compare the same mixed block, including neighbours around a corner."""
    houses = R.block([(0, 0), (95, 0), (95, 78), (0, 78)], 1018, {"shop": 1, "row": 2}, "plain", depth=10)
    for new in (False, True):
        rows = [one((3, j, b, new)) for j, b in enumerate(houses)]
        assert all(r["level"] == D.CLOSE and not r["warnings"] for r in rows)
        pairs = [(i, j) for i, a in enumerate(houses) for j, b in enumerate(houses[:i]) if math.dist(a.at, b.at) <= 30]
        same = [(i, j) for i, j in pairs if rows[i]["kinds"] == rows[j]["kinds"]]
        print(
            "varied",
            new,
            "houses",
            len(rows),
            "pairs",
            len(pairs),
            "repeated",
            len(same),
            "roof",
            max(r["roof"] for r in rows),
            "body",
            max(r["body"] for r in rows),
            flush=True,
        )


def summary(path):
    rows = [json.loads(line) for line in open(path)]
    for name in (*NAMES, "four", "six"):
        sample = [r for r in rows if name == "six" or name == "four" and r["name"] in NAMES[:4] or name == r["name"]]
        for field in ("roof", "tile", "edge", "trough", "pipe", "top", "dormer", "light", "aerial"):

            def seen(n):
                return Counter(str(r["kinds"][field]) for r in sample if r["j"] < n and field in r["kinds"])

            print(name, field, len(seen(40)), len(seen(200)), seen(200) if name == "six" else "")
    print({k: max(r.get(k, 0) for r in rows) for k in ("body", "roof", "shared", "largest", "packed", "piece")})
    print("warnings", sum(bool(r["warnings"]) for r in rows), "levels", Counter(r["level"] for r in rows))


if __name__ == "__main__":
    if "--block" in sys.argv:
        block()
    elif "--summary" in sys.argv:
        summary(sys.argv[-1])
    else:
        with ProcessPoolExecutor(3) as pool:
            for index in range(6):
                jobs = ((index, j, b, "--new" in sys.argv) for j, b in enumerate(street(index)))
                for row in pool.map(one, jobs, chunksize=4):
                    print(json.dumps(row), flush=True)
