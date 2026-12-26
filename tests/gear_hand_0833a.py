"""Task 0833a: random gear sets and what each piece carries BY HAND – the independent side of the comparison.

The rules (rigid load; LEEA / EN 818-4's user rules as study 0829 wrote them down): one way down carries all, two carry
half each, of three or more any two must carry (half each). A leg at angle b to the vertical pulls its share / cos b, and
so does every piece in line with it down to the next place where ways part. The drops of a spreader and a single way hang
plumb. A spreader's and a hoist's own mass hangs on every piece above it, through the same legs. A sling round a part
carries (hitch factor × WLL); a shackle pulled sideways carries (its share × WLL)."""

import collections
import math
import random

SL = ("chain", "wire", "round_sling", "web_sling")
WRAPS = {"choke": (0.8, 0.72, 0.4), "basket": (2.0, 1.4)}
SIDE = (1.0, 0.7, 0.5)


def random_set(rng: random.Random, deep: int = 2):
    """(set, {leg: angle}, {shackle: its side share}, {round-part end: its hitch factor}) – a hook, then ways down."""
    nodes, links = [{"id": "h", "kind": "crane_hook"}], []
    angle, side, hitch = {}, {}, {}
    wrapped = rng.random() < 0.45                    # one set: lift points or round parts, never both

    def add(up, port, kind, **k):
        nid = f"n{len(nodes)}"
        nodes.append({"id": nid, "kind": kind, **k})
        links.append({"from": up, "to": nid, **({} if port is None else {"port": port})})
        return nid

    def pieces(up, port):
        for _ in range(rng.choice((0, 0, 1, 1, 2))):
            kind = rng.choice(("shackle", "shackle", "hook", "swivel", "hoist"))
            up = add(up, port, kind, wll=rng.choice((1.0, 2.0, 4.75, 50.0)),
                     **({"mass": rng.choice((40.0, 160.0))} if kind == "hoist" else {}))
            port = None
            if kind == "shackle":
                side[up] = rng.choice(SIDE)
        return up, port

    def sling(up, port, kinds):
        up = add(up, port, rng.choice(kinds), wll=rng.choice((1.0, 2.0, 3.0)), length=2.0)
        angle[up] = rng.choice((0.0, 20.0, 44.9, 45.0, 55.0, 60.0))
        return up

    def way(up, port, left):
        up, port = pieces(up, port)
        if left and rng.random() < 0.45:
            if rng.random() < 0.85:
                up, port = pieces(sling(up, port, ("chain", "round_sling", "wire")), None)
            part(up, port, left - 1)
        elif wrapped:
            up = sling(up, port, ("round_sling", "web_sling"))
            how = rng.choice(("choke", "basket"))
            if how == "basket":
                angle[up] = 0.0                      # its factor holds its legs' angle (EN 1492-1, table)
            e = add(up, None, "round_part", hitch=how, wraps=1, part="P", spot=[0.0, 0.0, 0.0])
            hitch[e] = rng.choice(WRAPS[how])
        else:
            if rng.random() < 0.85:
                up, port = pieces(sling(up, port, ("chain", "round_sling", "wire")), None)
            add(up, port, "lift_point")

    def part(up, port, left):
        kind = rng.choice(("master_link", "quad_set", "spreader", "spreader"))
        n = rng.randint(1, 2) if kind == "master_link" else rng.randint(2, 4)
        x = add(up, port, kind, wll=rng.choice((5.0, 50.0)), **({
            "bottom": [[i, 0, 0] for i in range(n)], "mass": rng.choice((100.0, 350.0, 900.0, 2600.0))}
            if kind == "spreader" else {}))
        for i in range(n):
            way(x, i, left)

    up, port = "h", 0
    if rng.random() < 0.5:                           # a sling above it all: what the own masses hang on
        up, port = pieces(sling(up, port, ("chain", "wire")), None)
    part(up, port, deep - 1)
    return {"method": rng.choice(("uniform", "uniform", "trig")), "nodes": nodes, "links": links}, angle, side, hitch


def by_hand(d: dict, angle: dict, side: dict, hitch: dict):
    """{piece: (pull per kg of load, kg of the set's own mass on it, kg it may carry)}"""
    kids, kind = collections.defaultdict(list), {n["id"]: n["kind"] for n in d["nodes"]}
    parent = {}
    for k in d["links"]:
        kids[k["from"]].append(k["to"])
        parent[k["to"]] = k["from"]
    share, cos = {}, {}

    def first_cos(c):                                # the pieces above a leg pull along it too
        while kind[c] not in SL:
            if len(kids[c]) != 1 or kind[c] == "spreader":
                return 1.0
            c = kids[c][0]
        return math.cos(math.radians(angle.get(c, 0.0)))

    def down(x, part, c0):
        share[x], cos[x] = part, c0
        k = kids[x]
        if kind[x] == "spreader" or len(k) > 1:
            for c in k:
                down(c, part * (1.0 if len(k) == 1 else 0.5), 1.0 if kind[x] == "spreader" else first_cos(c))
        elif k:
            down(k[0], part, c0)
    down("h", 1.0, 1.0)
    below_own = collections.defaultdict(float)
    round_part = any(v == "round_part" for v in kind.values())
    for n in d["nodes"]:
        if n["kind"] not in ("spreader", "hoist"):
            continue
        m, x = float(n.get("mass", 0.0)), n["id"]
        while x in parent:
            x = parent[x]
            below_own[x] += m
    out = {}
    for n in d["nodes"]:
        x = n["id"]
        if not n.get("wll"):
            continue
        may = n["wll"] * 1000.0 * side.get(x, 1.0)
        end = next((c for c in kids[x] if kind[c] == "round_part"), None)
        may *= hitch.get(end, 1.0)
        out[x] = (share[x] / cos[x], below_own[x] / cos[x], may)
    return out, round_part
