"""1035l. Trial envelopes in metres, not surveys. Three comparisons per row in tasks/1035/REF-l.md."""

from typing import NamedTuple


class Type(NamedTuple):
    name: str
    width: float
    depth: float
    eaves: float
    pitch: float
    wall: str
    roof: str
    head: str = "round"
    crown: str = ""
    height: float = 0  # top of tower, including sign
    aisles: bool = False
    apse: bool = False


TYPES = {
    "brick": Type(
        "Northern brick village church",
        9.6,
        27,
        7.4,
        49,
        "brick red",
        "tiles_pan red",
        "round",
        "saddle",
        22,
        False,
        True,
    ),
    "romanesque": Type(
        "Romanesque abbey", 23, 48, 14, 38, "stone_ashlar #b78869", "sheet green", "round", "helm", 31, True, True
    ),
    "gothic": Type(
        "Gothic town church", 20, 45, 16, 51, "brick brown", "slate dark", "pointed", "broach", 49, True, True
    ),
    "cathedral": Type(
        "Gothic cathedral", 34, 86, 28, 52, "stone_ashlar cream", "slate grey", "pointed", "needle", 68, True, True
    ),
    "parish": Type(
        "English parish church", 16, 34, 10, 28, "stone_rubble brown", "slate dark", "pointed", "battlement", 26, True
    ),
    "timber": Type(
        "White Norwegian timber church", 11, 25, 7, 42, "boards_upright white", "slate grey", "flat", "broach", 24
    ),
    "stave": Type("Stave church", 10, 15, 5, 54, "boards_upright dark", "shingles brown", "round", "helm", 19),
    "alpine": Type(
        "Alpine onion tower", 12, 28, 9, 43, "limewash white", "tiles_pan red", "round", "onion", 29, False, True
    ),
    "baroque": Type("Baroque church", 18, 33, 13, 23, "render_smooth cream", "tiles_barrel orange"),
    "bell_wall": Type("Whitewashed chapel with bell wall", 7, 13, 4.5, 18, "limewash white", "tiles_barrel red"),
    "greek": Type("Greek cross church", 16, 17, 7, 26, "stone_rubble cream", "tiles_barrel red"),
    "russian": Type("Five onion domes", 19, 23, 14, 0, "limewash white", "sheet green", apse=True),
    "steeple": Type(
        "New England meeting house", 14, 24, 8, 24, "boards_lying white", "slate dark", "flat", "lantern", 31
    ),
    "concrete": Type("Modern concrete church", 14, 27, 10, 0, "concrete grey", "bitumen grey", "flat"),
    "chapel": Type("Wayside chapel", 3, 3.8, 2.8, 43, "brick brown", "tiles_pan red"),
    "mosque": Type("Single dome mosque", 16, 16, 8, 0, "stone_ashlar cream", "sheet grey", "pointed", "turkish", 27),
    "cascade": Type(
        "Mosque with cascading domes", 36, 36, 13, 0, "stone_ashlar white", "sheet grey", "pointed", "turkish", 47
    ),
    "maghreb": Type(
        "Maghrebi square minaret", 27, 24, 8, 0, "render_rough #c49060", "tiles_barrel green", "pointed", "moroccan", 32
    ),
    "egypt": Type(
        "Egyptian lantern minaret", 21, 28, 12, 0, "stone_ashlar yellow", "sheet #c9ab7c", "pointed", "egyptian", 34
    ),
    "pagoda": Type("Five storey pagoda", 11, 11, 4.2, 0, "boards_lying brown", "slate black", "flat"),
    "hall": Type("Temple hall", 24, 17, 7.2, 0, "render_smooth cream", "slate grey", "flat"),
    "hindu": Type("South Indian temple tower", 14, 24, 6, 0, "stone_ashlar #bc8757", "tiles_flat brown", "flat"),
    "synagogue": Type("Twin tower synagogue", 23, 39, 15, 28, "brick yellow", "sheet green", "round", "onion", 32),
}


# Reuse the family construction methods. Local examples vary section, plan, fittings and finishes.
# Sizes are estimates for unsurveyed sites. See tasks/1043/k/REF.md.
REGIONAL = {
    "finnish": ("timber", Type("Finnish plank church", 15, 29, 8, 41, "boards_lying #dfc181", "sheet_seam dark",
                              "round", "lantern", 26)),
    "polish": ("alpine", Type("Polish timber parish", 10, 23, 7, 51, "boards_upright brown", "shingles dark",
                             "round", "onion", 23, apse=True)),
    "danish": ("brick", Type("Danish white village church", 10, 25, 7, 48, "limewash white", "tiles_pan red",
                            "round", "saddle", 18)),
    "swedish": ("steeple", Type("Swedish neoclassical church", 16, 36, 10, 26, "limewash cream", "sheet_seam black",
                               "round", "lantern", 33)),
    "irish": ("parish", Type("Irish stone parish", 13, 30, 9, 47, "stone_rubble grey", "slate dark",
                            "pointed", "broach", 32, apse=True)),
    "scottish": ("gothic", Type("Scottish kirk", 12, 26, 8, 40, "stone_ashlar #ac9482", "slate grey",
                               "pointed", "needle", 31)),
    "rhenish": ("romanesque", Type("Rhenish twin west towers", 21, 44, 13, 42, "stone_ashlar #be8d78",
                                  "slate dark", "round", "helm", 35, True, True)),
    "flemish": ("gothic", Type("Flemish brick basilica", 22, 52, 16, 53, "brick red", "slate grey",
                               "pointed", "needle", 57, True, True)),
    "french": ("cathedral", Type("French west front", 30, 64, 21, 47, "stone_ashlar #d4c7ad", "slate dark",
                                 "pointed", "battlement", 39, True, True)),
    "bohemian": ("baroque", Type("Bohemian parish", 16, 32, 11, 34, "render_smooth #efe0ab", "sheet green",
                                "round", "onion", 32, apse=True)),
    "adriatic": ("bell_wall", Type("Adriatic stone chapel", 6, 14, 5, 23, "stone_ashlar cream", "tiles_barrel orange",
                                  apse=True)),
    "balkan": ("greek", Type("Serbian cross church", 14, 21, 8, 32, "brick brown", "sheet_seam green", apse=True)),
    "carpathian": ("russian", Type("Ukrainian cupola church", 16, 22, 10, 0, "render_rough white", "sheet green",
                                  apse=True)),
    "mission": ("bell_wall", Type("California mission chapel", 9, 27, 6, 20, "limewash cream", "tiles_barrel red")),
    "quebec": ("cathedral", Type("Québec twin steeples", 23, 46, 13, 38, "stone_rubble grey", "sheet_seam #a7afb4",
                                "round", "lantern", 36, True, True)),
    "persian": ("mosque", Type("Iranian tiled dome", 22, 26, 11, 0, "brick yellow", "sheet #168e9b",
                              "pointed", "turkish", 35)),
    "andalusi": ("maghreb", Type("Andalusi prayer hall", 31, 26, 7, 16, "limewash cream", "tiles_barrel red",
                                "round", "moroccan", 27)),
    "levant": ("egypt", Type("Levantine prayer hall", 19, 27, 9, 0, "stone_ashlar #d3b88f", "sheet #909489",
                            "pointed", "egyptian", 29)),
    "chinese": ("hall", Type("Chinese timber hall", 27, 15, 8, 0, "boards_upright red", "tiles_barrel yellow", "flat")),
    "korean": ("hall", Type("Korean mountain hall", 18, 12, 5, 0, "boards_lying #955546", "slate dark", "flat")),
    "thai": ("hall", Type("Thai ordination hall", 12, 24, 7, 0, "render_smooth white", "tiles_flat red", "flat")),
}
TYPES.update({key: spec for key, (_, spec) in REGIONAL.items()})

CHURCHES = {
    "FI": "finnish", "PL": "polish", "DK": "danish", "SE": "swedish", "IE": "irish",
    "GB": "parish", "US": "steeple", "AT": "alpine", "ES": "bell_wall", "PT": "bell_wall",
    "DE": "rhenish", "BE": "flemish", "FR": "french", "CZ": "bohemian", "HR": "adriatic",
    "RS": "balkan", "UA": "carpathian", "CA": "quebec",
}


def choose(tags, country, year):
    """Only for sites already classified as places of worship. Year means construction, not scene date."""
    b, religion = tags.get("building"), tags.get("religion")
    style = tags.get("building:architecture", tags.get("architecture", "")).lower().replace("-", "_")
    style = {"neo_gothic": "gothic", "gothic_revival": "gothic", "byzantine": "greek",
             "ottoman": "mosque", "modernism": "concrete"}.get(style, style)
    # A shared period name must not transfer the symbols of a different faith.
    family = REGIONAL[style][0] if style in REGIONAL else style
    if b == "synagogue" or religion == "jewish":
        return "synagogue"
    if b == "mosque" or religion == "muslim":
        if family in ("mosque", "cascade", "egypt", "maghreb"):
            return style
        return {"MA": "maghreb", "TN": "maghreb", "EG": "egypt", "IR": "persian",
                "ES": "andalusi", "SY": "levant", "LB": "levant"}.get(
            country, "cascade" if tags.get("domes") in ("3", "5", "9") else "mosque"
        )
    if religion == "hindu":
        return "hindu"
    if b == "pagoda" or tags.get("tower:type") == "pagoda":
        return "pagoda"
    if b == "temple" or religion in ("buddhist", "shinto"):
        if family in ("hall", "pagoda", "hindu"):
            return style
        return {"CN": "chinese", "TW": "chinese", "KR": "korean", "TH": "thai"}.get(country, "hall")
    if style in TYPES:
        return style
    if b == "chapel":
        if country == "US" and 0 < year < 1850:
            return "mission"
        return "adriatic" if country == "HR" else "chapel"
    if b == "cathedral":
        return {"FR": "french", "CA": "quebec"}.get(country, "cathedral")
    if country == "RU" or tags.get("denomination") == "russian_orthodox":
        return "russian"
    if country == "GR" or tags.get("denomination") in ("orthodox", "greek_orthodox"):
        return "greek"
    if country == "NO":
        return "stave" if 0 < year < 1500 else "timber"
    if year >= 1950 and tags.get("building:material") == "concrete":
        return "concrete"
    if 0 < year < 1200:
        return "romanesque"
    if 1600 <= year < 1770 and country in ("IT", "ES", "PT"):
        return "baroque"
    if country == "GB" and tags.get("denomination") == "presbyterian":
        return "scottish"
    return CHURCHES.get(country, "brick")
