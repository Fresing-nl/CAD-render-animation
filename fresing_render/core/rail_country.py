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


def from_map(got):
    """Turn map facts into the same editable choices as drawing by hand. Distances along the line in metres."""
    import numpy as np
    from . import rail_net as N, rail_side as S, rail_wire as W, rail_wire_types as WT, rail_works as RW
    from .vehicles.city_fleet import for_line

    net = got.net
    w = got.worked or N.work(net)
    power, longs, own = [], [], []
    for t in net.tracks:
        source = got.drawn.get(t.id)
        supply = source.power[0] if source else ""
        if supply in ("none", "third rail"):
            power.append((t.id, "none" if supply == "none" else "third_covered"))
        elif supply == "wire" and WT.usual(net.country, t.use) == "none":
            power.append((t.id, "us_main" if net.country == "US" else "plain"))
        if t.use == "metro" and supply in ("wire", "third rail"):
            wire = supply == "wire"
            if (for_line(net.country, t, t.use).power == "wire") != wire:
                net = net.put(replace(t, fleet="lyre" if wire else "reed"))

    for c in got.level_crossings:
        if c.track not in w.tracks:
            continue
        for sign in (-1, 1):
            m = c.m + sign * (1.6 if c.foot else 4.5)
            if 0 < m < w.tracks[c.track].length:
                own.append(("crossbuck", c.track, m, sign, 1))

    for v in got.beside:
        if v.track not in w.tracks or not v.points:
            continue
        t = w.tracks[v.track]
        x, y = np.asarray(v.points).T[:2]
        u, off, _ = t.line.locate(x, y)
        side = 1 if np.mean(off) >= 0 else -1
        if v.what in ("signal", "milestone"):
            own.append(("km" if v.what == "milestone" else "signal", t.id, v.m, side,
                        -1 if v.tags.get("railway:signal:direction") == "backward" else 1))
        elif v.what == "platform":
            a, b = max(0., float(u.min())), min(t.length, float(u.max()))
            if b - a >= 10:
                longs.append(S.Long(f"map{len(longs)}", "platform", t.id, a, b, side))
        elif v.what in ("noise_barrier", "noise_wall") and np.ptp(u) >= 2.:
            longs.append(S.Long(f"map{len(longs)}", "wall_local", t.id, float(u.min()), float(u.max()), side))

    # One deck can carry neighbouring lines too. Check lanes before adding another span.
    covered = []
    for i, a, b, _, _z in got.bridges:
        if i not in w.tracks or b-a < 4. or any(j == i and c < b-.3 and a < d-.3 for j, c, d in covered):
            continue
        candidate = of(net.country).bridge if net.country in ROWS and 40. <= b-a <= 110. else "concrete"
        work = N.Work(net.free_id("map_bridge_"), candidate, i, a, b, span=b-a if candidate != "concrete" else 0.)
        site = RW.Site(w, work)
        if candidate != "concrete" and RW.cannot(site, []):
            work = replace(work, kind="concrete", span=0.)
            site = RW.Site(w, work)
        if any(j == k and p < d-.3 and c < q-.3 for j, c, d in covered for k, p, q, _ in site.lanes):
            continue
        covered.extend((k, p, q) for k, p, q, _ in site.lanes)
        net = net.put(work)
    return net, W.Wire(tracks=tuple(power)), S.Side(longs=tuple(longs), own=tuple(own))
