"""Which boundary suits a plot (1037g). Picture estimates, not a planning check.

Local examples, product sizes and conditions: tasks/1037/g/REF.md. Metres.
The shares in barrier_kinds/where.json are the starting point for each street.
"""

import random
import re
import zlib

from . import barrier_kinds as BK

# Conservative drawing limits within the examples. Front, side/back.
HEIGHTS = {"NL": (1., 2.), "BE": (1., 2.), "DE": (1.2, 2.), "GB": (1., 2.),
           "FR": (1., 1.8), "ES": (1.2, 2.), "IT": (1.2, 2.2), "DK": (1., 1.8),
           "NO": (1.2, 1.8), "PL": (1.2, 2.2), "US": (1., 2.4), "JP": (1.2, 2.2)}
# Local favourites supplement the existing shares, particularly along water.
LOCAL = {"NL": "beech wood", "BE": "brick_flemish hornbeam", "DE": "hornbeam weld_mesh yew",
         "GB": "brick_english hedge holly cottage", "FR": "rendered laurel lilac", "ES": "rendered iron_low_wall firethorn",
         "IT": "iron_low_wall stone", "DK": "beech wood slat_screen", "NO": "picket ranch",
         "PL": "concrete_panel chain_link", "US": "picket wood shadowbox", "JP": "block bamboo"}
DISTRICTS = {
    "old town": ("front", "iron_low_wall brick_flemish stone hedge"),
    "1930s rows": ("front", "hedge brick beech iron_low_wall"),
    "new estate": ("front", "boards_lying wood hornbeam box"),
    "villa": ("front", "laurel iron_low_wall conifer beech"),
    "farm": ("farm", "ranch mixed hawthorn post_wire dry_stone hazel dogrose blackthorn four_rail"),
    "flats": ("public", "bars weld_mesh hedge hornbeam"),
    "industry": ("works", "weld_mesh chain_link pales concrete_panel"),
    "port": ("works", "pales chain_link weld_mesh"),
    "school": ("public", "weld_mesh hedge bars chain_link"),
    "railway": ("works", "pales weld_mesh chain_link"),
    "motorway": ("road", "post_wire weld_mesh gabion concrete_panel"),
}
SIDES = {"street": "picket hedge box brick", "between neighbours": "wood boards_lying hornbeam",
         "back": "conifer wood laurel trellis", "water": "ranch post_wire iron_low_wall"}
AGES = ((1918, "stone brick_english iron_low_wall"), (1950, "hedge beech brick"),
        (1990, "chain_link wood conifer"), (9999, "boards_lying hornbeam weld_mesh"))
STOCK = {"pine": (.140, .018, .010), "hardwood": (.145, .016, .006)}
POSTS = {"wood": ("bw_larch", .10), "concrete": ("bw_precast", .10), "steel": ("bw_grey", .06)}
CUTS = ("usual", "trimmed", "last", "grown", "broken", "square", "round", "high", "wild")
TOPS = ("flat", "pointed", "rounded", "slanted", "dog_eared", "lattice")
# Winter, flowering months (north temperate estimates), conspicuous clusters/m².
# Conifers bear cones. Wind-pollinated trees have no showy petalled flowers.
PLANTS = {
    "hedge": ("bare", (6, 7), 12), "box": ("keep", (3, 4), 0),
    "beech": ("brown", (4, 5), 0), "hornbeam": ("brown", (4, 5), 0),
    "conifer": ("keep", (), 0), "laurel": ("keep", (4, 5), 11),
    "hawthorn": ("bare", (5, 6), 24), "ivy": ("keep", (9, 10), 8),
    "holly": ("keep", (5, 6), 7), "yew": ("keep", (), 0),
    "blackthorn": ("bare", (4,), 38), "hazel": ("bare", (1, 2, 3), 0),
    "lilac": ("bare", (5, 6), 32), "dogrose": ("bare", (6, 7), 16),
    "firethorn": ("keep", (5, 6), 31), "flowering": ("bare", (5, 6, 7), 42),
}
LAYOUTS = ("single", "overlap", "both")


def season(month):
    return "winter" if int(month) in (11, 12, 1, 2, 3) else "summer"


def district(tags):
    """Explicit local description first, building use next, construction year last."""
    year = re.search(r'\b(1[0-9]{3}|20[0-9]{2})\b', str(tags.get("start_date", "")))
    year = int(year.group()) if year else 0
    for key in ("neighbourhood", "amenity", "building", "landuse", "highway"):
        word = str(tags.get(key, "")).lower().replace("_", " ")
        word = {"apartments": "flats", "industrial": "industry", "farmyard": "farm",
                "harbour": "port", "detached": "villa", "terrace": "1930s rows"}.get(word, word)
        if word in DISTRICTS:
            return word, year
    return ("old town" if 0 < year < 1919 else "1930s rows" if 0 < year < 1951 else "new estate"), year


def choose(country, neighbourhood, side, year, number, street=""):
    """Keep the street's typical kind on most plots. Wear and sizes belong to each plot."""
    code = str(country).upper()
    code = BK.where()["like"].get(code, code)
    side = {"front": "street", "side": "between neighbours"}.get(side, side)
    place, favourites = DISTRICTS[neighbourhood]
    secure = neighbourhood in ("industry", "port", "railway", "motorway", "school")
    if place == "front" and side != "street":
        place = "side" if side == "between neighbours" else "back"
    if side == "water" and not secure:
        place = "field"
    weights = BK.mix(code, place)
    if secure:
        weights = {k: v for k, v in weights.items() if k in favourites.split()}

    def prefer(group, weight):
        for k in group.split():
            weights[k] = weights.get(k, 0.) + weight

    prefer(favourites, .28)
    if not secure:
        prefer(LOCAL.get(code, ""), .15)
        prefer(SIDES[side], .84 if side == "water" else .19)
        if year:
            prefer(next((group for last, group in AGES if year <= last), AGES[-1][1]), .22)
    rng = random.Random(int(number))
    block = random.Random(zlib.crc32(f"{code}/{street}/{neighbourhood}/{side}".encode()))
    chooser = block if street and rng.random() < .68 else rng
    style = chooser.choices(list(weights), weights=list(weights.values()))[0]
    front, back = HEIGHTS.get(code, (1., 2.))
    limit = back if secure or side not in ("street", "water") else front
    if secure:
        high = rng.choice((1.8, 2., 2.4))
    elif side in ("street", "water"):
        high = rng.choice((.6, .9, 1., 1.2))
    else:
        high = rng.choice((1.2, 1.5, 1.8, 1.8, 2.))
    worn = rng.random() < .17
    age = rng.uniform(.72, .96) if worn else rng.uniform(.04, .39)
    details = {}
    if style in ("wood", "boards_lying"):
        width, thickness, gap = rng.choice(list(STOCK.values()))
        details = dict(board=width, thickness=thickness, gap=gap, post=rng.choice(tuple(POSTS)),
                       layout=rng.choice(LAYOUTS))
        if style == "wood":
            details["top"] = rng.choice(TOPS)
    elif BK.kinds()[style].family == "hedge":
        details = dict(cut="broken" if worn else "grown" if neighbourhood == "farm" else rng.choice(("trimmed", "last")))
    return dict(style=style, height=min(high, limit), age=round(age, 3), details=details)


def checked(details):
    """Only store the settings the user or plot selected. Sizes in m."""
    if not isinstance(details, dict):
        raise ValueError("A fence needs its size settings")
    out = {}
    for key, value in details.items():
        limits = {"board": (.070, .200), "thickness": (.012, .028), "gap": (0., .060)}
        if key in limits:
            lo, hi = limits[key]
            if type(value) in (float, int) and lo <= round(value, 6) <= hi:
                out[key] = round(value, 6)
                continue
        elif (key == "wire" and isinstance(value, bool)) or value in {"post": tuple(POSTS), "cut": CUTS, "layout": LAYOUTS, "top": TOPS}.get(key, ()):
            out[key] = value
            continue
        raise ValueError(f"Check the fence setting {key}")
    return out
