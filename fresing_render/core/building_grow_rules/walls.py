"""Fixings, opening surrounds and shallow inhabited projections, dimensioned from actual bays."""
import math

from .. import building as B
from .. import building_check as C
from .. import building_styles as ST
from ..building_styles import layout as LAY
from . import Rule

HOME = "home farm shop"
RULES = {
    "bay_window": Rule("bay", .26, 2, .75, uses=HOME, original=True),
    "oriel": Rule("upper", .09, 1.8, .62, uses=HOME, original=True),
    "open_porch": Rule("door", .18, 1.8, 1.25, uses=HOME),
    "loggia": Rule("upper", .08, 2.4, 1.25, uses=HOME),
    "arcade": Rule("arcade", .09, 5, 1.85, uses="home shop public"),
    "balcony_slab": Rule("upper", .19, 2.35, 1.2, since=1900, uses=HOME),
    "balcony_brackets": Rule("upper", .24, 1.85, .85, uses=HOME),
    "balcony_posts": Rule("upper", .12, 2.35, 1.35, uses=HOME),
    "outside_stairs": Rule("stair", .07, 3.8, 1.15, uses=HOME),
    "canopy": Rule("over", .38, 1.6, .9, .15),
    "awning": Rule("shade", .15, 2, 1.15, .28, 1800),
    "shutters": Rule("pair", .34, .48, .065, uses=HOME),
    "flower_box": Rule("sill", .26, 1.05, .28, .23, uses=HOME),
    "door_steps": Rule("step", .47, 1.55, .75),
    "ramp": Rule("step", .09, 1.4, 2.5, since=1950),
    "boot_scraper": Rule("beside", .1, .32, .22, .17),
    "bell": Rule("beside", .95, .09, .04, .13, 1840),
    "house_number": Rule("beside", 1, .19, .035, .13, 1750),
    "letter_box": Rule("beside", .54, .32, .19, .38, 1850),
    "bracket_lamp": Rule("beside", .57, .22, .4, .45),
    "meter_box": Rule("low", .32, .45, .16, .6, 1890),
    "wall_vent": Rule("low", .36, .29, .05, .17),
    "cellar_hatch": Rule("ground", .09, 1.15, 1.4, .09),
    "coal_hole": Rule("ground", .07, .42, .42, .04, 1750),
    "bricked_window": Rule("infill", .04, 1.1, .04),
    "gutter": Rule("drain", .96, .13, .14, .14),
    "pipe": Rule("vertical", .35, .09, .13),
    "flue": Rule("vertical", .12, .23, .27),
    "cable": Rule("line", .4, 4, .032, .04, 1880),
    "brick_band": Rule("line", .36, 4, .045, .12, original=True),
    "string_course": Rule("line", .29, 4, .09, .11, original=True),
    "cornice": Rule("line", .48, 4, .19, .22, original=True),
    "corner_stones": Rule("vertical", .13, .28, .055, original=True),
    "pilaster": Rule("vertical", .12, .32, .12, original=True),
    "gable_top": Rule("gable", .37, .44, .17, .55, original=True),
    "tie_plate": Rule("tie", .35, .24, .05, .36, original=True),
}


def _anchors(s, i, length, openings, r):
    """u0, u1, bottom, top, openings incorporated in the drawing, extra measurements."""
    p, key, mode, w = s.p, s.key, r.mount, s.w
    floors = B.floors(p)
    high = B.eaves(p)
    if mode == "line":
        z = high-.085 if key == "cornice" else floors[1]-.08
        yield .05, length-.05, z-r.h, z, [], dict(profile=key, courses=2 if key == "brick_band" else 1)
    if mode == "gable" and i in p.roof.ends:
        points = [v for f in s.faces if f.kind == "gable" and f.edge == i for v in f.points]
        if points:
            apex = max(points, key=lambda q: q[2])
            u = math.dist(apex[:2], s.edges[i][0])
            yield u-w/2, u+w/2, apex[2]-.15, apex[2]+r.h, [], dict(coping=.08)
    if mode in ("vertical", "drain", "low", "tie", "ground"):
        if mode == "drain" and (i in p.roof.ends or p.roof.type == "flat" or p.roof.type == "mono" and p.roof.low != i):
            return
        for left in (.04, length-w-.04, (length-w)/2):
            z, top, extra = 0, high - (.35 if key == "pilaster" else 0), {}
            if mode == "drain":
                u = left+w/2
                extra = dict(head=[u, high-.16], pipe_d=.085, outlet=s.point(i, u, s.d),
                             fall=.005, run=[.03, length-.03], projection=p.roof.overhang)
            elif mode == "low":
                z, top = .15, .15+r.h
            elif mode == "tie":
                z, top = floors[1]-.25, floors[1]-.25+r.h
            elif mode == "ground":
                z, top = -r.h, .015
                extra = dict(round=key == "coal_hole", hinged=True)
            elif key == "flue":
                top += .8
            elif key == "corner_stones":
                extra = dict(block_h=.25, bond="alternating")
            yield left, left+w, z, top, [], extra
    if mode == "arcade":
        row = [o for o in openings if o.storey == 0]
        if row:
            yield .12, length-.12, 0, floors[1]-.04, row, dict(arches=len(row), piers=.18, passage=s.d)
    if mode in ("line", "vertical", "low", "tie", "ground", "arcade", "gable", "drain"):
        return
    for o in openings:
        if o.storey < 0 or o.storey > 2:
            continue
        x, width = (o.u0+o.u1)/2, o.u1-o.u0
        floor, ceiling = floors[o.storey:o.storey+2]
        door = o.kind == "door" and o.storey == 0
        window = o.kind == "window"
        if mode == "beside" and door:
            z = {"bell": 1.2, "house_number": 1.65, "letter_box": .7,
                 "bracket_lamp": 1.96, "boot_scraper": 0}[key] + floor
            for u in (o.u1+.12, o.u0-.12-w):
                yield u, u+w, z, z+r.h, [], dict(text=str(1 + B.number_of(s.b) % 299) if key == "house_number" else "")
        if mode == "step" and door and floor > .01:
            count = math.ceil(floor/.18)
            yield x-w/2, x+w/2, 0, floor, [], dict(rail=.9, rise=floor, steps=count if key == "door_steps" else 0,
                                                    run=max(s.d, count*.28 if key == "door_steps" else 12*floor))
        if mode == "door" and door:
            w = max(w, width+.48)
            yield x-w/2, x+w/2, 0, o.z1+.25, [o], dict(posts=.12, clear=width+.16, fall=.035)
        if mode == "over" and door or mode == "shade" and window:
            w = max(w, width+.12)
            yield x-w/2, x+w/2, o.z1+.04, o.z1+.04+r.h, [], dict(fall=.15, folding=mode == "shade")
        if not window:
            continue
        if mode == "bay" and not o.storey:
            row = [o]
            if s.wish.get("storeys", 1+int(s.roll("bay/high") < .44)) == 2:
                row += [q for q in openings if q.storey == 1 and q.kind == "window"
                        and abs(q.u0+q.u1-2*x) < .05]
                if len(row) != 2:
                    continue
            half = max(q.u1-q.u0 for q in row)/2+.09
            yield x-half, x+half, 0, floors[len(row)]-.04, row, dict(storeys=len(row), form="slant", fall=.025)
        if mode == "upper" and o.storey > 0:
            w = max(w, width+.28)
            extra = dict(rail=1.05, support=key.removeprefix("balcony_"), fall=.025)
            top = ceiling-.04 if key in ("oriel", "loggia") else floor+1.05
            yield x-w/2, x+w/2, floor-.16, top, [o], extra
        if mode == "stair" and o.storey == 1:
            width = max(width, .85)
            run = max(w, floor*1.25 + width)
            for u in (x-width/2-.12, x+width/2+.12-run):
                yield u, u+run, 0, floor+1, [o], dict(steps=math.ceil(floor/.18), rail=1, landing=width)
        if mode == "infill":
            yield o.u0, o.u1, o.z0, o.z1, [o], dict(bond="recessed", recess=.03)
        if mode == "sill":
            yield x-w/2, x+w/2, o.z0-r.h-.025, o.z0-.025, [], dict(brackets=2)
        if mode == "pair" and ST.piece(s.b, o.letter).get("shutters", "none") == "none":
            yield o.u0-width/2-.02, o.u1+width/2+.02, o.z0, o.z1, [o], dict(leaf=width/2, clear=width, leaves=2)


def _replace(s, i, opening):
    """Infill or a real balcony door at just this bay, never change the shared letter."""
    b, p = s.b, s.p
    w = p.walls[i]
    n, j = opening.storey, opening.bay
    row = w.rows[n]
    slot = opening.slot(p.id, i)
    if slot in b.edits or slot in b.things:
        return False
    ch = "-"
    if s.key != "bricked_window":
        ch = next((k for k in "zyxwvutsrqponmlkjihgfedcba" if k not in b.openings), "")
        if not ch:
            return False
        b.openings[ch] = B.Opening("balcony", max(.85, min(1.45, opening.u1-opening.u0)), 2.08, .03,
                                   words={"opens": "leaf", "panel": "glazed"})
    w.rows[n] = row[:j]+ch+row[j+1:]
    if C.check(b):
        w.rows[n] = row
        b.openings.pop(ch, None)
        return False
    s.openings.pop(i, None)
    return True


def place(s, rule):
    p, mode, key = s.p, rule.mount, s.key
    if p.taper != 1 or p.body != "walls":
        return False
    for i, length in s.edges_for("front", "back", "side"):
        openings = s.placed(i)
        for a, b, z, top, used, extra in _anchors(s, i, length, openings, rule):
            if a < .01 or b > length-.01 or b <= a or (top > B.eaves(p)+.01 and key not in ("flue", "gable_top")):
                continue
            if any(o not in used and a < o.u1+.015 and b > o.u0-.015 and z < o.z1 and top > o.z0 for o in openings):
                continue
            if key == "cornice" and ST.details(s.b).get("eaves") in ("cornice", "brackets"):
                continue
            if i == s.b.details.get("layout_front", {}).get(p.id, 0):
                layout = LAY.of(s.b, p) if "layout" in s.b.details else {}
                if any(r["kind"] in ("balcony", "gallery") and
                       p.base + sum(p.heights[:r["storey"]]) - .2 < top and
                       p.base + sum(p.heights[:r["storey"]]) + 1.1 > z
                       for r in layout.get("runs", ())):
                    continue
            if mode == "vertical" and any(o.kind == "balcony" and o.u0-.4 < b and o.u1+.4 > a for o in openings):
                continue
            if any(o.slot(p.id, i) in s.b.things for o in used):
                continue
            if any(ST.piece(s.b, o.letter).get("box") for o in used):
                continue
            depth = extra.get("run", s.d) if mode == "step" else s.d
            ring = s.box(i, a, b, depth)
            # Leave a clear view out through the two glazed returns.
            if key in ("bay_window", "oriel") and not s.clear(s.box(i, a-.35, b+.35, depth+.15), z, top):
                continue
            if not s.clear(ring, z, top) or not s.returns_clear(i, ring, z, top):
                continue
            slots = [o.slot(p.id, i) for o in used]
            if mode in ("infill", "stair") or mode == "upper" and key != "oriel":
                if not _replace(s, i, used[0]):
                    continue
            if "fall" in extra:
                extra.setdefault("outlet", ring[0])
            return s.add(ring, z, top, i, slot=slots[0] if slots else "", slots=slots, u=[a, b], **extra)
    return False
