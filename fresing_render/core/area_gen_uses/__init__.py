"""Work on each plot, rules 2 and 3. Add <kind>_<use>.py with the next ORDER for its menu.
STOCK, WALL and EDGE are separate even where all three allow the same thing.
"""
from dataclasses import dataclass
from importlib import import_module
from pathlib import Path
import re


@dataclass(frozen=True)
class Work:
    label: str
    order: int
    hall: str
    surface: str
    fence: str
    gate: float
    mast: float
    zones: tuple
    stock: tuple
    wall: tuple
    edge: tuple
    traffic: tuple
    tags: tuple
    access: str


def _read():
    for path in sorted(Path(__file__).parent.glob("*.py")):
        if path.stem.startswith("_"):
            continue
        kind, use = path.stem.split("_", 1)
        m = import_module("." + path.stem, __name__)
        yield (kind, use), Work(m.LABEL, m.ORDER, m.HALL, m.SURFACE, m.FENCE, m.GATE, m.MAST,
                                *(tuple(s.split()) for s in (m.ZONES, m.STOCK, m.WALL, m.EDGE, m.TRAFFIC)), m.TAGS, getattr(m, "ACCESS", "ring"))


RULES = dict(_read())
OLD_COUNT = {"yard": 14, "quay": 10, "field": 9}
ROUTES = ("dock", "elbow", "hook", "fork", "return", "ring")
# Which approach suits the original trades. Use the same choices for new
# numbers of a held trade, with its usual one twice as likely as any other.
USUAL = {
    "dock": "solar garden passenger fishing transport",
    "elbow": "wind repair sports tanker laid_up",
    "hook": "tanks concrete bulk farm quarry",
    "fork": "ferry festival dealer site council",
    "return": "steel timber cable building shipyard laydown",
}


def access(kind, use, number):
    usual = next((name for name, uses in USUAL.items() if use in uses.split()), RULES[kind, use].access)
    return (usual, *(name for name in ROUTES if name != usual), usual)[(number - 5) % 7]



def choices(kind, rules=3):
    return tuple((use, r.label) for (k, use), r in sorted(RULES.items(), key=lambda item: item[1].order) if k == kind and (rules >= 3 or r.order <= OLD_COUNT[kind]))


# This list also covers goods made by the shared layouts, independently of
# the code that places them. Gate furniture never leaks into an open field.
COMMON = {
    "yard": "gully cover lodge arm_barrier_up signs cone bike",
    "quay": "gully cover lodge arm_barrier_up signs lifebuoy shore_power rope_coil ladder gangway spare_fenders",
    "field": "",
}
ZONE_GOODS = {
    "boxes": "c20 c40 reefer tank20", "crane": "gantry", "bays": "bay_sand bay_empty bay_gravel",
    "waste": "skip rolloff skip_lid bins paper_bales scrap wood_scrap tyres_heap pallets_fallen bins_small",
    "fuel": "tank_diesel ibc drums tank_standing post extinguisher", "charging": "charger",
    "staff": "bikes shelter picnic board bins_small", "offices": "cabin cabin_double wc board store_open bins_small",
    "pitch": "goal", "trucks": "", "machines": "", "display": "car", "queue": "car", "walk": "shelter",
    "stock": "",
}
CRANES = ("containers", "heavy", "bulk", "wind", "shipyard", "steel", "ore", "logs", "dredge")


def _belongs():
    table = {}
    for (kind, use), r in RULES.items():
        goods = ["post", *COMMON[kind].split(), *r.stock, *r.wall, *r.edge]
        for zone in r.zones:
            goods.extend(ZONE_GOODS.get(zone, zone).split())
        if kind == "quay" and use in CRANES:
            goods.append("portal_crane")
        if kind == "field" and use == "site":
            goods.extend(("signs", "board", "fence_panel"))
        for g in goods:
            table.setdefault(g, set()).add((kind, use))
    return {g: frozenset(keys) for g, keys in table.items()}


BELONGS = _belongs()

# Plain rows for Real place (1035z). No Blender, downloads or project edits.
MAP_RULES = tuple({"kind": k, "use": u, "terms": (r.label, *r.tags)} for (k, u), r in RULES.items())


def _words(text):
    return " ".join(re.findall(r"[^\W_]+", str(text or "").casefold()))


def from_map(tags, kind=None):
    """Return (kind, use) or None for an unknown/ambiguous plot. Explicit kind wins."""
    harbour = _words(tags.get("harbour"))
    land = _words(tags.get("landuse"))
    industry = _words(tags.get("industrial"))
    ports = ("port", "harbour", "harbor", "shipyard")
    if not kind:
        if harbour not in ("", "no", "false", "0") or land in ports or industry in ports:
            kind = "quay"
        elif land in ("farmland", "farmyard", "construction", "quarry", "greenhouse horticulture"):
            kind = "field"
        elif land in ("industrial", "commercial", "retail") or industry:
            kind = "yard"
    for field in ("industrial", "harbour", "landuse", "use", "name"):
        value = _words(tags.get(field))
        if not value:
            continue
        matches = [(len(term), (row["kind"], row["use"])) for row in MAP_RULES if not kind or kind == row["kind"]
                   for term in map(_words, row["terms"]) if f" {term} " in f" {value} "]
        if matches:
            longest = max(n for n, _ in matches)
            best = {key for n, key in matches if n == longest}
            if len(best) == 1:
                return best.pop()
    return None
