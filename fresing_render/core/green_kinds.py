"""Drawing estimates for 1035j. See tasks/1035/REF-j.md and the source on each 0818 plant.
A row is candidates per 100 square metres, low and high in metres, then relative shares.
Ground cover below the herbs is continuous paint. Empty strata cost nothing.
"""
from . import plant_regions, plant_sets


def _layer(role, count, low, high, **mix):
    total = sum(mix.values())
    return dict(role=role, count=count, height=[low, high],
                mix={pid: weight / total for pid, weight in mix.items()})


def herbs(*args, **kw):
    return _layer("herbs", *args, **kw)


def shrubs(*args, **kw):
    return _layer("shrubs", *args, **kw)


def trees(*args, **kw):
    return _layer("trees", *args, **kw)


def wood(canopy, under, floor, young=1.6, dead=.14):
    return (canopy, _layer("young", young, 1.1, 4.2, **canopy["mix"]),
            _layer("dead", dead, 2.4, 7.5, dead_tree=1), under, floor, herbs(420, .036, .08, litter=1),
            herbs(45, .046, .105, moss_mat=1), herbs(2.5, .15, .26, fallen_limb=1))


# First value is ground paint. Use different mixes even for stands with similar silhouettes.
LITTER = {"mud": .68, "grass": .32}
TURF = {"grass": .94, "mud": .06}
WET = {"mud": .53, "grass": .47}
DRY = {"sand": .69, "gravel": .17, "grass": .14}
STONY = {"rock": .34, "grass": .5, "gravel": .16}
SHADE = herbs(135, .12, .43, sedge=3, meadow=2, fern=2)
FLOWERS = herbs(126, .38, .71, oxeye=7, poppy=1)
HAY = herbs(930, .29, .67, hay_tuft=8, feather_grass=1)
SHORT = herbs(480, .055, .14, meadow=1)
BRUSH = shrubs(6, .7, 2.5, elder=2, hazel=4, bramble=3)
BERRY = shrubs(19, .23, .71, bilberry=7, heather=2, juniper=1)
REEDS = herbs(690, 1.2, 2.4, reed=8, sedge=1)

LAND = {
    "beech": (LITTER, *wood(trees(1.95, 14, 22, beech=9, ash=1), shrubs(2, .5, 2, hazel=1), SHADE)),
    "oak": (LITTER, *wood(trees(2.2, 12, 20, old_oak=8, lime=2), BRUSH, SHADE)),
    "spruce": (LITTER, *wood(trees(4.5, 16, 25, norway_spruce=9, silver_fir=1), BERRY, SHADE)),
    "birch": (TURF, *wood(trees(3.6, 10, 18, silver_birch=9, aspen=1), BERRY, HAY)),
    "mixed": (LITTER, *wood(trees(3, 12, 21, old_oak=3, beech=3, silver_birch=2, forest_pine=2), BRUSH, SHADE)),
    "pine": (LITTER, *wood(trees(3.8, 14, 23, forest_pine=8, silver_birch=2), BERRY, SHADE)),
    "plantation": (LITTER, *wood(trees(5, 16, 21, forest_pine=1), BERRY, SHADE, .4, .04)),
    "river_wood": (WET, *wood(trees(2.8, 9, 17, white_willow=5, alder=4, cottonwood=1),
                              shrubs(12, 1, 3, downy_willow=4, elder=1), herbs(260, .32, .94, sedge=4, nettle=1))),
    "swamp": (WET, *wood(trees(1.7, 8, 16, alder=4, white_willow=1),
                         shrubs(8, .8, 2.6, grey_willow=1), herbs(230, .45, 1.4, sedge=4, reed=1))),
    "heath": (TURF, shrubs(245, .21, .64, heather=9, gorse=1), herbs(320, .18, .49, hay_tuft=3, sedge=1), SHORT),
    "moor": (WET, shrubs(56, .15, .55, heather=5, bilberry=2), herbs(320, .21, .64, sedge=1)),
    "dune": (DRY, herbs(255, .33, .85, marram=1), shrubs(2, .65, 1.6, sea_buckthorn=1)),
    "salt_marsh": (WET, herbs(285, .14, .43, sedge=5, marram=1), shrubs(9, .18, .45, saltbush=1)),
    "reed_bed": (WET, REEDS),
    "hay_meadow": (TURF, HAY, FLOWERS, SHORT),
    "pasture": (TURF, herbs(470, .065, .24, meadow=1), herbs(8, .28, .5, oxeye=1)),
    "verge": (TURF, HAY, herbs(46, .42, .88, nettle=2, oxeye=3, poppy=1)),
    "waste": ({"gravel": .5, "mud": .34, "grass": .16}, BRUSH, herbs(122, .3, .9, nettle=1, dry_grass=5, poppy=1)),
    "maquis": (DRY, shrubs(36, .51, 1.9, mastic=6, lavender=4), trees(.47, 5, 10, holm_oak=2, aleppo_pine=1)),
    "olive_terrace": (DRY, trees(1.6, 4.5, 8, olive=1), herbs(118, .11, .38, dry_grass=1)),
    "savanna": ({"grass": .57, "sand": .43}, trees(.29, 6, 14, umbrella_acacia=8, marula=2),
                shrubs(2.4, .86, 2, sickle_bush=1), herbs(465, .32, .87, straw_tuft=7, elephant_grass=1)),
    "steppe": ({"grass": .63, "mud": .37}, herbs(360, .24, .81, feather_grass=5, dry_grass=1),
               shrubs(4, .36, .84, sagebrush=1)),
    "half_desert": (DRY, shrubs(5, .4, 1.3, creosote=3, agave=1), herbs(26, .15, .6, dry_grass=1),
                    trees(.29, 2.6, 7.4, saguaro=1)),
    "rainforest": (WET, *wood(trees(2.8, 19, 34, kapok=2, meranti=6, banyan=2),
                              shrubs(14, 1.4, 4.5, tree_fern=3, fan_palm=2, banana=2),
                              herbs(61, .45, 1.4, heliconia=2, cogon=3), 4, .3)),
    "mangrove": (WET, *wood(trees(4, 6, 16, red_mangrove=1), shrubs(7, .8, 2, naupaka=1),
                            herbs(28, .21, .5, sedge=1), 3)),
    "alpine_meadow": (TURF, herbs(412, .09, .31, meadow=4, sedge=2), herbs(48, .16, .37, oxeye=1)),
    "dwarf_shrubs": (STONY, shrubs(27, .33, 1.5, dwarf_pine=5, dwarf_birch=3, juniper=1), SHADE),
    "tundra": (STONY, shrubs(77, .08, .36, cushion=5, dwarf_birch=2), herbs(120, .09, .26, sedge=1)),
    "coastal_wood": (DRY, *wood(trees(1, 4.5, 10, wind_oak=2, wind_pine=3),
                                shrubs(9, .6, 1.5, sea_buckthorn=1), herbs(174, .29, .6, marram=1))),
    "prairie": (TURF, herbs(352, .5, 1.43, prairie_grass=5, feather_grass=2), FLOWERS),
    "arid_scrub": (DRY, shrubs(6, .48, 1.4, thorn_bush=3, saltbush=1), herbs(31, .18, .59, dry_grass=1)),
    "gum_wood": (DRY, *wood(trees(.95, 10, 22, river_red_gum=4, ghost_gum=1),
                            shrubs(6, .5, 1.5, spinifex=1), herbs(102, .29, .73, dry_grass=1))),
}
PARKS = ("english", "french", "town_1900", "estate_1970", "pocket", "japanese", "botanic", "cemetery")
BEDS = {
    "lawn": (TURF, herbs(680, .055, .095, mown=1)),
    "wet_verge": (WET, HAY, REEDS),
    "worn": (TURF, herbs(720, .026, .06, trodden=4, mown=1)),
    "flowers": (WET, herbs(330, .28, .57, poppy=3, oxeye=5)),
    "hedge": (LITTER, shrubs(390, .78, .81, box_hedge=1)),
    "azaleas": (TURF, shrubs(46, .64, 1.32, azalea=3, cushion=1)),
    "grove": (TURF, trees(1.3, 11, 19, old_oak=4, horse_chestnut=2, lime=1), SHORT),
    "collection": (TURF, trees(1.8, 6, 12, ginkgo=2, camphor=1, japanese_cedar=2), shrubs(11, .5, 1.3, azalea=1)),
    "screen": (TURF, trees(3, 5, 12, black_pine=2, japanese_maple=3), shrubs(13, .6, 1.5, azalea=1)),
    "moss": (TURF, herbs(315, .064, .14, moss_mat=1)),
    "wood_edge": (TURF, HAY, herbs(105, .31, .76, fern=3, nettle=1)),
    "thicket": (TURF, shrubs(39, .55, 1.56, bramble=4, hazel=2, holly=1), SHADE),
    "saplings": (LITTER, _layer("saplings", 14, 1.9, 4.7, beech=2, elder=3), BRUSH, SHADE),
    "ditch_foot": (WET, herbs(186, .54, 1.33, nettle=7, sedge=3)),
    "wall_foot": (LITTER, herbs(140, .15, .57, meadow=3, poppy=1)),
    "hedge_foot": (TURF, herbs(225, .35, .76, nettle=1, meadow=4), shrubs(5, .38, .9, bramble=1)),
}
ALL = LAND | BEDS


def layers(name, dominant=None):
    """Independent JSON rows. A map species replaces both age classes."""
    out = []
    for layer in ALL[name][1:]:
        row = dict(layer, mix=layer["mix"].copy(), height=layer["height"][:])
        if dominant and row["role"] in ("trees", "young", "saplings"):
            row["mix"] = {dominant: 1.}
            if row["role"] == "trees":
                row["height"] = list(plant_sets.plants()[dominant].tall)
        out.append(row)
    return out


def choose(what, tags, region, profile, year):
    """Recipe, map's chosen tree (if any), and whether the recipe itself is explicit."""
    named = tags.get("green_kind", "")
    if named in LAND or named in PARKS:
        return named, None, "sure"
    if what in ("park", "garden", "cemetery", "grave_yard"):
        if what in ("cemetery", "grave_yard"):
            return "cemetery", None, "sure"
        style = tags.get("garden:style", tags.get("park:type", tags.get("garden:type", "")))
        style = {"botanical": "botanic", "formal": "french", "landscape": "english"}.get(style, style)
        if style in PARKS:
            return style, None, "sure"
        if year and 1960 <= year <= 1985:
            return "estate_1970", None, "guess"
        if year and 1870 <= year <= 1925:
            return "town_1900", None, "guess"
        return {"JP": "japanese", "FR": "french", "GB": "english"}.get(profile, "town_1900"), None, "guess"
    if what in ("forest", "wood"):
        pick = plant_regions.pick(tags, region=region, place="wood")
        plant = pick.plant.id if pick.plant and pick.why in ("species", "genus") else None
        if tags.get("forest") == "plantation" or tags.get("plantation") == "yes":
            return "plantation", plant, "sure"
        if plant:
            name = {"old_oak": "oak", "silver_birch": "birch", "norway_spruce": "spruce",
                    "red_mangrove": "mangrove", "alder": "river_wood", "forest_pine": "pine"}.get(plant, plant)
            return name if name in LAND else "mixed", plant, "sure"
        if tags.get("leaf_type") == "needleleaved" or tags.get("wood") == "coniferous":
            return "spruce", "larch" if tags.get("leaf_cycle") == "deciduous" else None, "guess"
        if tags.get("leaf_type") == "broadleaved" or tags.get("wood") == "deciduous":
            if region in ("rainforest", "tropic_coast"):
                return "rainforest", None, "guess"
            return "oak", "holm_oak" if tags.get("leaf_cycle") == "evergreen" else None, "guess"
        if tags.get("leaf_type") == "mixed":
            return "mixed", None, "sure"
        name = {"taiga": "spruce", "rainforest": "rainforest", "tropic_coast": "rainforest",
                "australia": "gum_wood", "dunes": "coastal_wood"}.get(region, "mixed")
        return name, None, "guess"
    if what == "wetland":
        sub = tags.get("wetland", "")
        wet = {"saltmarsh": "salt_marsh", "reedbed": "reed_bed", "bog": "moor",
               "mangrove": "mangrove", "swamp": "swamp"}
        return wet.get(sub, "reed_bed"), None, "sure" if sub in wet else "guess"
    if what == "orchard" and tags.get("trees", tags.get("crop")) in ("olive_trees", "olive", "olives"):
        return "olive_terrace", None, "sure"
    if what in ("scrub", "grassland"):
        dry = "half_desert" if region == "desert_america" else "arid_scrub"
        name = {"savanna": "savanna", "steppe": "steppe", "desert": dry, "desert_america": dry,
                "mediterranean": "maquis", "tundra": "tundra"}.get(region, "waste" if what == "scrub" else "hay_meadow")
        return name, None, "guess"
    return {"grass": "verge", "meadow": "pasture" if tags.get("meadow") == "pasture" else "hay_meadow",
            "brownfield": "waste", "fell": "dwarf_shrubs"}.get(what, what if what in LAND else ""), None, "guess"


def season(pid, month):
    """State, optional linear colour endpoints and whether to show terminal flowers."""
    p = plant_sets.plants()[pid]
    if pid in ("litter", "fallen_limb", "moss_mat"):
        return "ground", None, False
    if pid == "heather":
        return "summer", None, month in (7, 8, 9)
    deciduous = p.bare or p.cycle == "deciduous"
    if deciduous and month in (11, 12, 1, 2):
        return "bare", None, False
    if deciduous and month in (9, 10):
        return "autumn", p.autumn or ((.20, .048, .009), (.58, .26, .027)), False
    if p.kind == "grass" and month in (8, 9, 12, 1, 2):
        return "dry", ((.16, .094, .03), (.48, .34, .12)), False
    spring = month in (3, 4, 5) and (deciduous or p.kind == "grass")
    return ("spring" if spring else "summer", ((.06, .15, .013), (.27, .43, .06)) if spring else None,
            month in (4, 5, 6, 7))
