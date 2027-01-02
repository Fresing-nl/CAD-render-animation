"""PYTHONPATH=. ~/venv/bin/python tasks/1018_page/w1/count.py [new] [street index ...]"""

import json
import sys
import time
from collections import defaultdict

from fresing_render.core import building_draw as D
from fresing_render.core import building_pieces as P
from fresing_render.core import building_rows as R
from fresing_render.core.building_pieces import doors, windows

STREETS = [
    ("nl_thirties", "row"),
    ("gb_thirties", "semi"),
    ("it_old_town", "row"),
    ("plain", "row"),
    ("plain", "shop"),
    ("it_old_town", "shop"),
]


def street(index):
    style, kind = STREETS[index]
    return R.street([(0, 0), (3000, 0)], 1018, {kind: 1}, {style: 1}, width=9, sides=(1,)).buildings[:200]


def items(b, d):
    """Use only actually placed front pieces. Read the clamps after fitting."""
    roles = {f"{p.id}/{i}" for p in b.parts for i, wall in enumerate(p.walls) if wall.role == "front"}
    for p in d.puts:
        slot = d.slots[p.tag // P.STEP]
        if "/".join(slot.split("/")[:2]) not in roles:
            continue
        name = p.key[0]
        if name.startswith("shutters/"):
            yield "shutter", name.split("/")[1]
        if name not in ("window", "door"):
            continue
        _, w, h, lv, raw, room, floor, use, up, *variant = p.key
        words = json.loads(raw)
        op = P.Op(name, w, h, lv, words, room, floor, use=use, up=up)
        if variant:
            op._variant = variant[0]
        if name == "door":
            a, z, top = doors.frame_and_lights(op, op.depth)
            n = max(1, int(words.get("leaves", 1)))
            if (z - a) / n < 0.4:
                n = max(1, int((z - a) / 0.4))
            width = (z - a) / n - 0.003
            panel = words.get("panel", "flush")
            if words.get("joinery"):
                panel = doors.layout(op, width, top) or panel
            if panel == "panelled":
                panel = panel, 3 if top < 2.35 else 4, 2 if width > 0.55 else 1
            elif panel == "half_glazed":
                panel = panel, 1 if width < 1.15 else 2
            left, right, head = doors._shapes(op)
            yield "leaf", panel
            yield (
                "entrance",
                (panel, op.head, n, head <= h - min(0.08, op.f) - 0.02, int(left > 0.05) + int(right < w - 0.05)),
            )
            continue
        if "box" in words:
            form = words["box"]["form"]
            yield "bay", {"cant": "slant", "bow": "round"}.get(form, form)
        else:
            f = min(w * 0.2, h * 0.2, op.f)
            leaves = min(max(1, int(words.get("leaves", 1))), max(1, int((w - f) / 0.22)))
            coarse = (op.head, leaves, words.get("top", 0) > 0.05, words.get("opens") == "sash")
            bars = (words.get("bars", 0), words.get("bars_across", 0), words.get("glass") in ("leaded", "stained"))
            yield "window", words.get("division") or (coarse, bars)
            # Drop bars and lead, but retain real rails and divided fields.
            major = {
                1: "T",
                2: "side vent",
                3: ("flat", 1, False, True),
                4: "cross",
                5: "stack",
                6: "one rail",
                7: ("flat", 1, False, False),
                8: "triple sash",
                9: ("flat", 2, False, False),
            }
            yield "coarse", major.get(words.get("division"), coarse)
        if lv != P.CLOSE or not variant:
            continue
        tags = set(d.mesh.tag[d.mesh.tag // P.STEP == p.tag // P.STEP] % P.STEP)
        if P.WHAT["blind"] not in tags:
            continue
        n = op.number
        if "interior" in words:
            blind, group, sill, *_ = words["interior"]
            if w <= 0.496 or h <= 0.598:
                blind %= 10
        else:
            blind, group, sill = n % 10, n % 3, n % 3
        yield "dressing", 1 if blind == 4 else blind
        if use in ("home", "farm") and w > 0.62 and h > 0.92:
            yield "furniture", group
            if "interior" in words:
                if sill >= 0:
                    yield "sill", sill
            else:
                if P.WHAT["plants"] in tags:
                    yield "sill", 1
                if sill != 1:
                    yield "sill", sill


def size(pack):
    return sum(getattr(pack, k).nbytes for k in pack.KEYS if getattr(pack, k) is not None)


def front(b):
    """Place only the openings of a front, without the cost of the other trades."""
    h = D._House(b, P.CLOSE)
    for part in b.parts:
        sh = D.SH.Shell(h, part)
        D.SP.prepare(sh)
        sh.lean = [0.0] * len(sh.edges)
        sh.blocked = [[] for _ in sh.edges]
        sh.open = [h.openings(part, i) for i in range(len(sh.edges))]
        for i, role in enumerate(sh.role):
            if role == "front":
                row = D._holes(h, sh, i)
                for hole in row:
                    D._opening(h, sh, i, hole, row, ("wall", ("wall", "{wall}")), sh.eaves)
    return D.Drawn(h.level, P.Pack.join(h.packs), h.puts, h.slots, h.said)


def measure(index, new):
    houses = street(index)
    groups = defaultdict(set)
    peak = [0] * 4
    first = {}
    seen = {}
    previous = {}
    adjacent = defaultdict(int)
    last = {}
    gap = {}
    start = time.process_time()
    for i, b in enumerate(houses):
        d = front(windows.for_number(b) if new else b)
        assert not d.said, d.said
        row = defaultdict(set)
        for k, item in items(b, d):
            row[k].add(str(item))
        row["set"].add(str([sorted(row[k]) for k in ("window", "entrance", "bay", "shutter")]))
        for k, s in row.items():
            if i < 40 and s & previous.get(k, set()):
                adjacent[k] += 1
            if s & groups[k]:
                gap.setdefault(k, round(min(b.at[0] - last[k, a] for a in s & groups[k]), 2))
                first.setdefault(k, round(b.at[0] - houses[0].at[0], 2))
            groups[k].update(s)
            for a in s:
                last[k, a] = b.at[0]
        previous = row
        if i == 39:
            seen = {k: len(v) for k, v in groups.items()}
        ours = [p.pack for p in d.puts if p.key[0] in ("window", "door") or p.key[0].startswith("shutters/")]
        peak = list(
            map(
                max,
                peak,
                [
                    d.mesh.triangles(),
                    size(d.mesh),
                    max((m.triangles() for m in ours), default=0),
                    max((size(m) for m in ours), default=0),
                ],
            )
        )
    print(
        json.dumps(
            {
                "index": index,
                "first": first,
                "gap": gap,
                "adjacent": adjacent,
                "peak": peak,
                "counts": seen,
                "all": {k: sorted(v) for k, v in groups.items()},
                "cpu": time.process_time() - start,
            }
        ),
        flush=True,
    )


if __name__ == "__main__":
    for index in map(int, sys.argv[2:] or range(6)):
        measure(index, sys.argv[1:2] == ["new"])
