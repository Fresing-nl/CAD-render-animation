"""Study 0755 prototype: the checks of a building's settings, in plain sentences (never an exception).

The owner's own house builder taught the shape of these: every rule a sentence that says what is wrong and where, a
building with problems still drawn (to fix it) but never exported. Its rules for the inside are in ``inside.py``.
"""

from __future__ import annotations

import math

import geom as G
import kinds as K

LETTERS = set("WDSRB-")


def _on_edge(p, poly, tol=0.02):
    for a, b in G.edges(poly):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L2 = dx * dx + dy * dy or 1e-12
        t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
        if math.dist(p, (a[0] + t * dx, a[1] + t * dy)) < tol:
            return True
    return False


def check(d: dict, neighbours=()) -> list:
    """Plain sentences; never raises (a check that fails on odd settings says so in a sentence – breaker 21)."""
    try:
        return _check(d, neighbours)
    except Exception as e:      # noqa: BLE001
        return [f"The settings could not be checked ({type(e).__name__}: {e}) – a value has the wrong kind."]


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _check(d: dict, neighbours=()) -> list:
    out = []
    # numbers a hand change can break (breaker 13)
    for key, lo, hi, what in (("plinth", 0.0, 1.5, "the floor above the ground"), ("storey_h", 2.6, 6.0, "a storey"),
                              ("wall", 0.1, 1.0, "the wall"), ("eaves", 2.2, 150.0, "the eaves")):
        v = d.get(key)
        if not _num(v):
            out.append(f"{what.capitalize()} ({key}) is {v!r} – not a number.")
            return out
        if not lo <= v <= hi:
            out.append(f"{what.capitalize()} is {v:g} m – it goes from {lo:g} to {hi:g} m.")
    if not isinstance(d.get("storeys"), int) or isinstance(d.get("storeys"), bool):
        return out + [f"{d.get('storeys')!r} storeys – a whole number is needed."]
    # the eaves agree with the storeys (breaker 13: eaves 50 m for 3 storeys); a farm's low eaves may be lower
    full = d["plinth"] + d["storeys"] * d["storey_h"]
    low = K.spec(d["region"], d["kind"]).get("eaves_low") and d["storeys"] == 1
    lo_hi = K.spec(d["region"], d["kind"]).get("eaves_low") or (0, 0)
    if low and lo_hi[0] - 0.3 <= d["eaves"] <= max(lo_hi[1], full) + 0.3:
        pass                                   # a one-storey shed or farm with its own eaves height
    elif abs(d["eaves"] - full) > 0.3:
        out.append(f"The eaves at {d['eaves']:.2f} m do not fit {d['storeys']} storeys of {d['storey_h']:.2f} m "
                   f"(about {full:.2f} m).")
    win = d.get("win", {})
    if not all(_num(win.get(k)) for k in ("w", "h", "sill")) or win["sill"] < 0 or win["w"] < 0.3 or win["h"] < 0.3:
        out.append(f"The window size {win} does not make a window (width and height at least 0.3 m, sill not below "
                   f"the floor).")
    elif win["sill"] + win["h"] > d["storey_h"] - 0.25:      # breaker round 2: a sill of 3 m, a 0.32 m slit
        out.append(f"A window from {win['sill']:.2f} m up, {win['h']:.2f} m high, does not fit a storey of "
                   f"{d['storey_h']:.2f} m (it needs 0.25 m for the floor above).")
    elif win["sill"] > 1.8:
        out.append(f"A window sill at {win['sill']:.2f} m is too high to look out of (at most 1.8 m).")
    pts = list(d["outline"]) + [p for h in d.get("holes", []) for p in h]
    if not all(isinstance(p, (list, tuple)) and len(p) == 2 and all(_num(c) for c in p) for p in pts):
        return out + ["An outline corner is not a pair of finite numbers."]      # breaker round 2: inf passed
    o = [tuple(p) for p in d["outline"]]
    holes = [[tuple(p) for p in h] for h in d.get("holes", [])]
    if len(o) < 3:
        return ["The outline has fewer than 3 corners."]
    if abs(G.area(o)) < 4.0:
        out.append(f"The outline is only {abs(G.area(o)):.1f} m² – too small for a building.")
    if G.self_crossing(o):
        out.append("The outline crosses itself.")
    for h in holes:
        if not all(G.inside(p, o) for p in h):
            out.append("An inner yard reaches outside the building.")
        if abs(G.area(h)) < 9.0:
            out.append(f"An inner yard of {abs(G.area(h)):.1f} m² is too small to be a yard (light well?).")
    nw = G.narrowest(o, holes)
    mn = K.MIN_WIDTH.get(d["kind"], 4.0)
    if nw < mn - 1e-6:
        out.append(f"The building is {nw:.2f} m wide at its narrowest; a {d['kind']} needs at least {mn:.1f} m.")
    if not 1 <= d["storeys"] <= 40:
        out.append(f"{d['storeys']} storeys is out of range (1–40).")
    r = d["roof"]
    if r["type"] not in ("flat", "gable", "hip", "mono"):
        out.append(f"Unknown roof '{r['type']}'.")
    if r["type"] != "flat":
        if not 5 <= r["pitch"] <= 65:
            out.append(f"A roof pitch of {r['pitch']}° is out of range (5–65°).")
        if not r["parts"]:
            out.append("A pitched roof needs right-angled corners (no roof parts were found).")
    # the roof parts must lie on the building and cover it (breaker 13: a corner moved, a part shrunk)
    if not _num(r.get("overhang")) or not 0 <= r["overhang"] <= 1.0:
        out.append(f"A roof overhang of {r.get('overhang')!r} – it goes from 0 to 1 m.")
    if r["parts"]:
        # on a 0.25 m raster (breaker round 2: corners and centre alone let a part roof a notch; areas added up let
        # two parts lie on top of each other): every sample of a part on the building, every sample of the building
        # under exactly one part
        x0, y0, x1, y1 = G.bbox(o)
        st = max(0.25, max(x1 - x0, y1 - y0) / 160)
        rects = [p["rect"] for p in r["parts"]]
        off, under, twice, n_in = set(), 0, 0, 0
        y = y0 + st / 2
        while y < y1:
            x = x0 + st / 2
            while x < x1:
                ins = G.inside_shape((x, y), o, holes)
                k = [i for i, (a, b, c, e) in enumerate(rects) if a < x < c and b < y < e]
                if ins:
                    n_in += 1
                    under += not k
                    twice += len(k) > 1
                else:
                    off.update(i for i in k if not _on_edge((x, y), o, st))
                x += st
            y += st
        for k in sorted(off):
            out.append(f"Roof part {k} reaches beyond the building (its outline changed?).")
        if n_in and under > 0.02 * n_in:
            out.append(f"About {100 * under / n_in:.0f} % of the building has no roof over it (its outline changed?).")
        if n_in and twice > 0.02 * n_in:
            out.append(f"Two roof parts lie on top of each other over about {100 * twice / n_in:.0f} % of the building.")
    edges = d["edges"]
    if len(edges) != len(o):
        out.append(f"{len(edges)} fronts for {len(o)} walls.")
    door = False
    for i, e in enumerate(edges[:len(o)]):
        L = G.length((o[i], o[(i + 1) % len(o)]))
        if len(e["lines"]) != d["storeys"]:
            out.append(f"Wall {i}: {len(e['lines'])} lines of windows for {d['storeys']} storeys.")
        for st, line in enumerate(e["lines"]):
            if len(line) != e["bays"]:
                out.append(f"Wall {i}, storey {st}: {len(line)} letters for {e['bays']} bays.")
            bad = set(line) - LETTERS
            if bad:
                out.append(f"Wall {i}, storey {st}: unknown letter(s) {''.join(sorted(bad))}.")
            if st > 0 and set(line) & set("DSR"):
                out.append(f"Wall {i} has a door to the outside on storey {st}: a door to nowhere upstairs.")
            if e["role"] == "party" and set(line) - {"-"}:
                out.append(f"Wall {i} is shared with the neighbour but has a window or door in it.")
        if e["lines"] and set(e["lines"][0]) & set("DSR"):
            door = True
        if e["bays"]:
            bw = L / e["bays"]
            ww = d["win"]["w"]
            for st, line in enumerate(e["lines"]):
                for ch in line:
                    need = {"W": ww, "B": 1.0, "D": 1.0, "S": 1.8, "R": 3.0}.get(ch, 0)
                    if need and need + 0.3 > bw + 1e-6 and ch != "S":
                        out.append(f"Wall {i}, storey {st}: a '{ch}' {need:.1f} m wide does not fit a bay of "
                                   f"{bw:.2f} m.")
                        break
    if not door:
        out.append("No door to the outside on the ground floor.")
    # every opening below the eaves (breaker 11); the gable's attic window is above them on purpose
    import mesh as MS
    for i, e in enumerate(edges[:len(o)]):
        L = G.length((o[i], o[(i + 1) % len(o)]))
        for st in range(min(d["storeys"], len(e["lines"]))):
            for ch, u0, u1, z0, z1 in MS._openings(d, i, L, st):
                if z1 > d["eaves"] - 0.1:
                    out.append(f"Wall {i}, storey {st}: a '{ch}' reaches {z1:.2f} m – above the eaves at "
                               f"{d['eaves']:.2f} m.")
                    break
    # windows facing a neighbour closer than 1 m (a window in a neighbour's wall)
    if neighbours:
        from gen import world_outline
        wo = world_outline(d)
        for i, e in enumerate(edges[:len(o)]):
            if not any(set(l) & set("WDSB") for l in e["lines"]):
                continue
            a, b = wo[i], wo[(i + 1) % len(wo)]
            nx, ny = G.outward((a, b))
            L = G.length((a, b))
            ux, uy = G.direction((a, b))
            # at every opening, 0.3 m and 1.0 m out (breaker 7: a neighbour along part of the wall; 20: 0.7 m away)
            hit = False
            for st in range(d["storeys"]):
                for ch, u0, u1, _z0, _z1 in __import__("mesh")._openings(d, i, L, st):
                    for u in (u0 + 0.05, (u0 + u1) / 2, u1 - 0.05):
                        for dist in (0.3, 1.0):
                            p = (a[0] + ux * u + nx * dist, a[1] + uy * u + ny * dist)
                            if any(G.inside(p, nb) for nb in neighbours):
                                hit = True
            if hit:
                out.append(f"Wall {i} has windows but a neighbour's building stands within 1 m of them.")
    x = d["extras"]
    ne = len(o)
    if x.get("porch") is not None and not (isinstance(x["porch"], int) and not isinstance(x["porch"], bool)
                                           and 0 <= x["porch"] < ne):
        out.append(f"The porch is on wall {x['porch']!r} – there is no such wall.")
    for k, dm in enumerate(x.get("dormers", [])):
        if not (isinstance(dm, dict) and isinstance(dm.get("edge"), int) and 0 <= dm["edge"] < ne
                and _num(dm.get("at")) and _num(dm.get("w"))):
            out.append(f"Dormer {k} ({dm!r}) is not on a wall of the building.")
            continue
        L = G.length((o[dm["edge"]], o[(dm["edge"] + 1) % ne]))
        if dm["w"] < 0.8 or dm["at"] - dm["w"] / 2 < 0.5 or dm["at"] + dm["w"] / 2 > L - 0.5:
            out.append(f"Dormer {k} ({dm['w']:.2f} m wide at {dm['at']:.2f} m) does not fit its {L:.2f} m roof side.")
        if d["roof"]["type"] not in ("gable", "hip"):
            out.append(f"Dormer {k} needs a pitched roof.")
    for k, bw in enumerate(x.get("bay_windows", [])):
        if not (isinstance(bw, dict) and isinstance(bw.get("edge"), int) and 0 <= bw["edge"] < ne
                and isinstance(bw.get("bay"), int) and 0 <= bw["bay"] < d["edges"][bw["edge"]]["bays"]):
            out.append(f"Bay window {k} ({bw!r}) is not on a bay of a wall.")
    for k, an in enumerate(x.get("annex", [])):
        r4 = an.get("rect") if isinstance(an, dict) else None
        if not (isinstance(r4, list) and len(r4) == 4 and all(_num(v) for v in r4) and r4[0] < r4[2] and r4[1] < r4[3]):
            out.append(f"Extension {k} has no proper rectangle.")
            continue
        if not all(_on_edge((r4[0] + (r4[2] - r4[0]) * t / 10, r4[1]), o) for t in range(11)):
            out.append(f"Extension {k} does not stand against the house along its whole width.")
    for k, c in enumerate(d["extras"]["chimneys"]):
        if not G.inside_shape(tuple(c), o, holes):
            out.append(f"Chimney {k} stands outside the building.")
    return out
