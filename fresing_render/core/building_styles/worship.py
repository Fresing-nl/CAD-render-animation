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


def choose(tags, country, year):
    """Only for sites already classified as places of worship. Year means construction, not scene date."""
    b, religion = tags.get("building"), tags.get("religion")
    if b == "synagogue" or religion == "jewish":
        return "synagogue"
    if b == "mosque" or religion == "muslim":
        return {"MA": "maghreb", "TN": "maghreb", "EG": "egypt"}.get(
            country, "cascade" if tags.get("domes") in ("3", "5", "9") else "mosque"
        )
    if religion == "hindu":
        return "hindu"
    if b == "pagoda" or tags.get("tower:type") == "pagoda":
        return "pagoda"
    if b == "temple" or religion in ("buddhist", "shinto"):
        return "hall"
    style = tags.get("building:architecture", tags.get("architecture", "")).lower()
    if style in TYPES:
        return style
    if b == "chapel":
        return "chapel"
    if b == "cathedral":
        return "cathedral"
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
    return {"GB": "parish", "US": "steeple", "AT": "alpine", "ES": "bell_wall", "PT": "bell_wall"}.get(country, "brick")
