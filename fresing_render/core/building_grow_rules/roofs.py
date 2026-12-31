"""Roof additions. Keep the roof underneath continuous, even under a dormer."""
import math

from .. import building as B
from .. import building_gen as G
from .. import building_roof as BR
from .. import building_shape as S
from . import Rule

RULES = {
    "rear_lift": Rule("dormer", .04, 5, 0, 1.8, 1930, "home"),
    "box_dormer": Rule("dormer", .15, 3.8, 0, 1.35, 1950, "home"),
    "dormer_row": Rule("dormer", .09, 1.15, 0, 1.25, uses="home shop public"),
    "dormer": Rule("dormer", .17, 1.35, 0, 1.25, uses="home shop"),
    "roof_terrace": Rule("flat", .15, 3.8, 3.2, 1.1, uses="home shop"),
    "lift_housing": Rule("flat", .4, 2.8, 2.5, 2.8, 1880),
    "air_handler": Rule("flat", .53, 2.1, 1.3, 1.5, 1950, "work public shop store"),
    "roof_tank": Rule("flat", .14, 1.6, 1.6, 1.85, 1880),
    "roof_walk": Rule("flat", .23, .95, 4, .18, 1880),
    "parapet": Rule("edge", .62, 4, .18, .35, original=True),
    "chimney": Rule("any", .41, .56, .48, .8, uses="home shop farm"),
    "solar": Rule("any", .24, 2.15, 1.15, .12, 1990),
    "roof_window": Rule("pitch", .21, .85, 1.05, .09, 1840, "home shop"),
    "roof_vent": Rule("any", .53, .25, .25, .42, 1850),
    "aerial": Rule("any", .32, .18, .18, 1.65, 1930),
    "snow_guard": Rule("snow", .65, 2.4, .12, .17, countries="DE AT CH FI NO SE PL CA"),
    "ridge_end": Rule("ridge", .33, .24, .24, .27, original=True),
    "weather_vane": Rule("ridge", .08, .15, .15, .85),
    "lightning_rod": Rule("any", .19, .12, .12, 1.5, 1780),
}


def _inside(ring, face):
    """Four corners alone can straddle a re-entrant corner or a courtyard."""
    return all(S.inside(q, face) and S.to_ring(q, face) > .005 for q in ring) and not any(
        S.cross(*a, *b) for a in S.edges(ring) for b in S.edges(face))


def _dormers(site, rule):
    p, key = site.p, site.key
    if p.roof.type not in ("hip", "gable", "halfhip", "mansard") or p.taper != 1:
        return False
    roles = ("back",) if key == "rear_lift" or site.b.style == "gb_byelaw" else ("front", "back", "side")
    slope = math.tan(math.radians(p.roof.pitch))
    for i, length in site.edges_for(*roles):
        count = 3 if key == "dormer_row" else 1
        width = length-.8 if key == "rear_lift" and "w" not in site.wish else site.w
        span = count * width + (count-1)*.52
        if width < .75 or span > length-.6:
            continue
        height = rule.h
        if any(d["wall"] == i for d in p.roof.dormers):
            continue
        start = (length-span)/2
        # The outer sill starts 350 mm up the roof. The top has a fall to the front.
        if slope <= .05:
            continue
        run = height/(slope-.025)
        ring = site.box(i, start, length-start, -.35/slope, -.35/slope-run)
        z = B.eaves(p)+.35
        if not site.clear(ring, z, z+height+.025*run, roof=True):
            continue
        if not any(f.edge == i and f.stage == 0 and f.kind == "slope" and
                   _inside(ring, [q[:2] for q in f.points]) for f in site.faces):
            continue
        letter = next((k for k, o in site.b.openings.items() if o.kind == "window"), None)
        if not letter:
            continue
        row = [dict(wall=i, at=round(start+width/2+n*(width+.52), 3), w=width, h=height,
                    form="flat", letter=letter) for n in range(count)]
        if not all(G.dormer_holds(p, d, site.faces) for d in row):
            continue
        p.roof.dormers.extend(row)
        site.top.append(ring)
        return site.add(ring, z, z+height+.025*run, i, dormers=row, fall=.025, outlet=ring[0],
                        flashing=.12, run=run, cheeks=key != "rear_lift", lights=max(1, round(width/1.1)))
    return False


def _patches(site, face, mode):
    """A plane and the exact contact height at each foot of the fitting."""
    polygon = [v[:2] for v in face.points]
    x, y = S.centre(polygon)
    x0, y0, x1, y1 = S.bbox(polygon)
    if mode in ("edge", "snow"):
        for i, length in site.edges_for("front", "back", "side"):
            if mode == "snow" and i != face.edge:
                continue
            if site.w < length-.1:
                gap = .015 if mode == "edge" else .28
                yield site.box(i, (length-site.w)/2, (length+site.w)/2, -gap, -gap-site.d), i
        return
    if mode == "ridge":
        high = max(q[2] for q in face.points)
        for a, b in S.edges(face.points):
            if min(a[2], b[2]) >= high-.01 and math.dist(a, b) > .6:
                for t in (.1, .9):
                    u, v = (s*(1-t) + e*t for s, e in zip(a[:2], b[:2]))
                    yield S.rect(u-site.w/2, v-site.d/2, u+site.w/2, v+site.d/2), -1
        return
    for u, v in ((x, y), (x0*.65+x1*.35, y0*.65+y1*.35), (x1*.65+x0*.35, y1*.65+y0*.35),
                 (x0*.65+x1*.35, y1*.65+y0*.35), (x1*.65+x0*.35, y0*.65+y1*.35)):
        yield S.rect(u-site.w/2, v-site.d/2, u+site.w/2, v+site.d/2), -1


def place(site, rule):
    key, p, mode = site.key, site.p, rule.mount
    if mode == "dormer":
        return _dormers(site, rule)
    if mode in ("edge", "flat") and p.roof.type != "flat":
        return False
    if key == "lift_housing" and len(p.heights) < 3 or key == "chimney" and not .15 <= min(site.w, site.d) <= max(site.w, site.d) <= 6:
        return False
    for face in site.faces:
        if face.kind == "gable" or mode in ("snow", "pitch", "ridge") and face.kind != "slope":
            continue
        polygon = [q[:2] for q in face.points]
        for ring, wall in _patches(site, face, mode):
            if mode == "ridge":
                if not _inside(ring, p.outline):
                    continue
            elif not _inside(ring, polygon):
                continue
            if any(S.inside(ring[0], yard) or S.inside(yard[0], ring) or
                   any(S.cross(*e, *f) for e in S.edges(yard) for f in S.edges(ring)) for yard in p.yards):
                continue
            feet = [BR.height_at(site.faces if mode == "ridge" else [face], *pt) for pt in ring]
            if None in feet:
                continue
            top = max(feet)+rule.h
            if key == "chimney":
                top = B.eaves(p)+B.roof_height(p)+rule.h
            if not site.clear(ring, min(feet), top, roof=True):
                continue
            detail = dict(feet=feet, flashing=.1, outlet=ring[feet.index(min(feet))], fall=.02)
            if key == "chimney":
                x, y = S.centre(ring)
                p.roof.chimneys.append([x, y, site.w, site.d, rule.h])
                detail.update(pots=2 if site.w >= .5 else 1, pot_height=.32, cap=.08)
            if key == "parapet":
                detail.update(coping=.07, scupper=.15)
            if key == "roof_terrace":
                detail.update(rail=1.1, drain=.08, decking=.08)
            if key in ("lift_housing", "air_handler", "roof_tank"):
                detail.update(plinth=.15, louvres=key == "air_handler", round=key == "roof_tank")
            if key == "solar":
                detail.update(panels=2, rails=.06)
            site.top.append(ring)
            return site.add(ring, min(feet), top, wall, **detail)
    return False
