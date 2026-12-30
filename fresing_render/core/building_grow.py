"""1018i. Add to a building before dressing it with building_life. See tasks/1018/GROW-API.md."""
from __future__ import annotations

import math
import json
from copy import deepcopy

from . import building as B
from . import building_check as C
from . import building_gen as G
from . import building_kinds as K
from . import building_shape as S
from . import building_styles as ST
from .building_grow_rules import families


def rules():
    return {key: rule for key, (_, rule, _) in families().items()}


def items(b):
    return deepcopy(b.more.get("growth", {}).get("items", []))


def _crosses(a, b):
    """Also catch a very thin road crossing a corner and coincident rectangles."""
    x0, y0, x1, y1 = S.bbox(a)
    l, bot, r, top = S.bbox(b)
    if x0 >= r or l >= x1 or y0 >= top or bot >= y1:
        return False
    if any(S.cross(*e, *f) for e in S.edges(a) for f in S.edges(b)):
        return True
    for p, q in ((a, b), (b, a)):
        for edge in S.edges(p):
            x, y = [(a + b) / 2 for a, b in zip(*edge)]
            nx, ny = S.outward(edge)
            if S.inside((x - nx * 1e-6, y - ny * 1e-6), q):
                return True
    return False


def _period(year, country):
    if year < 1920:
        wall, frame, leaves, opens = "brick brown", "timber oak", 2, "casement"
    elif year < 1960:
        wall, frame, leaves, opens = "brick red", "timber cream", 3, "casement"
    elif year < 1995:
        wall, frame, leaves, opens = "brick #b97c51", "plastic white", 2, "tilt"
    else:
        wall, frame, leaves, opens = "brick #674f46", "aluminium black", 1, "slide"
    if country in ("IT", "PT", "ES", "GR"):
        wall = "limewash cream" if year < 1960 else "render_smooth white"
    elif country in ("FI", "SE", "NO", "CA"):
        wall = "boards_lying red" if year < 1960 else "boards_upright grey"
    return {"wall": wall, "frame": frame, "leaves": leaves, "opens": opens}


class _Site:
    def __init__(self, b, options):
        self.b = b
        self.p = b.parts[0]
        self.options = options
        self.country = options["country"]
        self.edges = B.wall_edges(self.p)
        self.faces = B.roof_faces(self.p) or []
        self.items = []
        self.obstacles = [q for q, h in options["neighbours"]] + options["streets"]
        if b.made.get("near"):
            self.obstacles += [q for q, h in G._stands(*G.whole(b), b.made["near"])]
        self.occupied = [p.outline for p in b.parts[1:] if not p.on]
        self.top = [p.outline for p in b.parts[1:] if p.on]
        for x, y, w, d, _ in self.p.roof.chimneys:
            self.top.append(S.rect(x-w/2, y-d/2, x+w/2, y+d/2))
        for dormer in self.p.roof.dormers:
            i, u, w = dormer["wall"], dormer["at"], dormer["w"]
            run = (dormer["h"] + .35) / math.tan(math.radians(self.p.roof.pitch))
            self.top.append(self.box(i, u-w/2, u+w/2, -.01, -run))
        self.use = K.spec(b.kind, *ST._style_of(b))["use"]

    def roll(self, name):
        return B.place_number(B.number_of(self.b), "grow/" + name)

    def edges_for(self, *roles):
        for role in roles:
            for i, wall in enumerate(self.p.walls[:len(self.p.outline)]):
                if wall.role == role and self.wish.get("wall", i) == i:
                    yield i, S.length(self.edges[i])

    def point(self, i, u, v):
        (x, y), (a, b) = self.edges[i][0], S.direction(self.edges[i])
        return [x + a*u + b*v, y + b*u - a*v]

    def box(self, i, left, right, outside, inside=0):
        return [self.point(i, u, v) for u, v in
                ((left, outside), (right, outside), (right, inside), (left, inside))]

    def clear(self, outline, z0, z1, roof=False):
        if z1 <= z0 or S.area(outline) <= 1e-6:
            return False
        if any(_crosses(outline, q) for q in self.obstacles + (self.top if roof else self.occupied)):
            return False
        if not roof:
            if _crosses(outline, self.p.outline):
                return False
            # The plot setback measures from the actual street line, including on a side wing.
            if min(y for x, y in outline) < min(y for x, y in self.p.outline) - self.b.plot.get("front", 0) - 1e-7:
                return False
        return not any(z1 > q["z0"] and z0 < q["z1"] and _crosses(outline, q["outline"]) for q in self.items)

    def add(self, outline, z0, z1, wall=-1, part="", slot="", **detail):
        self.items.append(dict(id=self.key, family=self.family, year=self.year, wall=wall, part=part,
                               slot=slot, outline=[list(x) for x in outline], z0=z0, z1=z1,
                               detail={**_period(self.year, self.country), **detail}))
        return True

    def try_rule(self, key, wish):
        self.key, self.wish = key, wish
        self.family, rule, place = families()[key]
        b, end = self.b, self.options["until"]
        first = max(b.year, rule.since)
        year = first if rule.original else first + int((end-first+1)*self.roll(key+"/year"))
        self.year = wish.get("year", year)
        self.period = _period(self.year, self.country)
        if not first <= self.year <= end:
            return False
        if key in self.options["forbid"] or not self.allowed(key, rule):
            return False
        self.w, self.d = wish.get("w", rule.w), wish.get("d", rule.d)
        return place(self, rule)

    def allowed(self, key, rule):
        if rule.uses and self.use not in rule.uses.split():
            return False
        if rule.countries and self.country not in rule.countries.split():
            return False
        return key not in FORBID.get(self.b.style, ())

    def build(self):
        fixed = self.options["fixed"]
        for key, wish in sorted(fixed.items()):
            if wish is not None and not self.try_rule(key, wish):
                self.b.left_out.append(f"The {key.replace('_', ' ')} does not fit the building, site, style or date.")
        for family in dict.fromkeys(name for name, _, _ in families().values()):
            for key, (name, rule, _) in families().items():
                if key in fixed or name != family:
                    continue
                chance = rule.chance
                if self.b.kind == "row" and name == "volumes":
                    chance = 1 / 3 if key == "rear_extension" else 0
                if key == "closed_porch" and self.b.kind == "row":
                    chance = .025
                if self.roll(key) < chance:
                    self.try_rule(key, {})
        self.items.sort(key=lambda i: i["year"])


FORBID = {"it_old_town": {"bay_window", "box_dormer", "rear_lift", "carport"},
          "nl_thirties": {"arcade", "roof_tank"}}


def _validate(fixed, forbid):
    known = rules()
    if not isinstance(fixed, dict) or any(k not in known for k in [*fixed, *forbid]):
        raise B.BuildingError("Choose a known building addition.")
    for key, wish in sorted(fixed.items()):
        if wish is None:
            continue
        if not isinstance(wish, dict):
            raise B.BuildingError(f"Give the changes to {key} as a dictionary.")
        for k, v in wish.items():
            good = type(v) in (float, int) and k in ("w", "d") and .02 <= v <= 40
            good |= type(v) is int and (k == "year" and 1000 <= v <= 2100 or k == "wall" and 0 <= v < 60
                                        or k == "storeys" and v in (1, 2) and known[key].mount in ("back", "side"))
            if not good:
                raise B.BuildingError(f"Check the {k} of the {key}.")


def _before_annex(b):
    """1018a already draws an optional annex per design. Draw once per household instead."""
    if b.kind != "row" or not b.made or not B.part(b, "annex") or b.made.get("given"):
        return b
    if any("annex/" in k for k in (*b.edits, *b.things)):
        return b
    bare = deepcopy(b)
    bare.parts.remove(B.part(bare, "annex"))
    for i, wall in enumerate(bare.parts[0].walls):
        if wall.role != "back" or not wall.rows or "W" not in b.openings:
            continue
        row = list(wall.rows[0])
        for j, ch in enumerate(row):
            slot = B.slot("main", i, 0, j)
            if ch == "-" and slot not in b.edits and slot not in b.things:
                row[j] = "W"
        wall.rows[0] = "".join(row)
    return b if C.check(bare) else bare


def grow(b, *, country=None, until=None, neighbours=None, streets=None, fixed=None, forbid=None):
    """Work from the ungrown house, also when reapplying a saved recipe."""
    previous = b.more.get("growth", {})
    old = previous.get("options", {})
    base = deepcopy(previous.get("base") or B.to_data(b))
    new = B.from_data(base)
    if not new.parts:
        raise B.BuildingError("The house needs a main part.")
    if country is None:
        country = old.get("country", ST.get(new.style)["places"][0].split("-")[0])
    if until is None:
        until = old.get("until", max(2026, new.year))
    if type(until) is not int or until < new.year or until > 2100 or not isinstance(country, str):
        raise B.BuildingError("Choose a country and an end year from construction to 2100.")
    wishes = deepcopy(old.get("fixed", {}))
    if fixed is not None:
        if not isinstance(fixed, dict):
            raise B.BuildingError("Give additions by name.")
        wishes.update(deepcopy(fixed))
    forbid = old.get("forbid", []) if forbid is None else list(forbid)
    _validate(wishes, forbid)
    near = G._neighbours(old.get("neighbours") if neighbours is None else neighbours)
    road = G._neighbours(old.get("streets") if streets is None else streets)
    options = dict(country=country.upper(), until=until, fixed=wishes, forbid=forbid,
                   neighbours=near, streets=[q for q, h in road])
    new = _before_annex(new)
    site = _Site(new, options)
    site.build()
    new.more["growth"] = dict(base=base, options=options, items=site.items)
    return new


def change(b, key, value):
    """Patch one wish. None is a persistent removal, {} requests the default build."""
    old = b.more.get("growth", {}).get("options", {}).get("fixed", {}).get(key)
    if old and isinstance(value, dict):
        value = {**old, **value}
    return grow(b, fixed={key: value})


def again(b, number=None, design=None):
    data = b.more.get("growth", {})
    base = B.from_data(data["base"]) if data else b
    return grow(G.again(base, number, design), **data.get("options", {}))


def check(b):
    """Check the fabric, then reconstruct the placements from their independent inputs."""
    faults = C.check(b)
    try:
        if "growth" in b.more and json.dumps(B.to_data(grow(b)), sort_keys=True) != json.dumps(B.to_data(b), sort_keys=True):
            faults.append(C.Fault("growth", True, "main", "The additions do not match the site or the house."))
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, ArithmeticError):
        faults.append(C.Fault("growth", True, "main", "The additions cannot be read."))
    return faults
