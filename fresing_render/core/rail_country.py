"""Equipment chosen together, independent of track gauge (1045). Estimates in tasks/1045/REF.md."""
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Equipment:
    buffer: str
    wall: str
    lamp: str
    spacing: float
    house: str
    door: tuple
    crossing: str
    bridge: str


COUNTRIES = {"NL": "Netherlands", "DE": "Germany", "BE": "Belgium", "FR": "France", "GB": "Britain",
             "US": "United States", "SE": "Sweden", "NO": "Norway", "DK": "Denmark", "JP": "Japan"}


ROWS = {
    "NL": Equipment("frame", "glass", "flat", 22, "flat", (.06, .16, .12), "red", "whipple"),
    "DE": Equipment("rails", "metal", "twin", 24, "gable", (.13, .22, .18), "upright", "howe"),
    "BE": Equipment("frame", "concrete", "twin", 20, "flat", (.18, .24, .26), "red", "lattice"),
    "FR": Equipment("rails", "concrete", "round", 21, "gable", (.12, .18, .32), "red", "lattice"),
    "GB": Equipment("rails", "wood", "flat", 18, "gable", (.09, .12, .16), "white", "howe"),
    "US": Equipment("block", "concrete", "twin", 30, "shed", (.54, .56, .57), "white", "camel"),
    "SE": Equipment("frame", "wood", "round", 20, "gable", (.38, .08, .045), "gold", "whipple"),
    "NO": Equipment("rails", "stone", "flat", 23, "gable", (.18, .11, .065), "red", "howe"),
    "DK": Equipment("frame", "glass", "round", 19, "flat", (.08, .17, .24), "red", "lattice"),
    "JP": Equipment("shoes", "metal", "twin", 16, "shed", (.34, .37, .38), "black", "k_frame"),
}


def of(country):
    return ROWS.get(country, ROWS["NL"])


def changed(net, selected, all_lines, style, fleet):
    """Only explicit choices are stored. A tram choice cannot turn a metro into a tram."""
    from .vehicles.city_fleet import FLEETS
    use = net.track(selected).use
    rows = []
    for t in net.tracks:
        if t.id == selected or all_lines:
            stock = t.fleet
            if t.use == use and use in ("metro", "tram") and fleet != "keep":
                stock = fleet if fleet in FLEETS and FLEETS[fleet].use == use else ""
            t = replace(t, style=style if style != "keep" else t.style, fleet=stock)
        rows.append(t)
    return replace(net, tracks=tuple(rows))
