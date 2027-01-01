"""The kinds of railway track as somebody who is no railwayman looks for them (task 0904c): what it is for first, then the kinds
that lie there, each with a plain name and one sentence. No Blender; a picture of each is ``data/rail_kinds/<type>.jpg``.

``GROUPS`` = what it is for (it gives the bends, slopes and distances: a row of ``rail_types.USES``), ``KINDS`` = every row of
``rail_types.TYPES`` once with its name and sentence, ``of_group(group, country)`` = the kinds offered there, the usual one of
that country first."""

from __future__ import annotations

from dataclasses import dataclass

from . import rail_types as RT


@dataclass(frozen=True)
class Kind:
    """``land``: the country it is from ("" = anywhere)."""
    type: str
    name: str
    words: str
    land: str = ""


KINDS = {k.type: k for k in (
    Kind("nl_main", "Concrete sleepers, Dutch main line", "The track most Dutch trains run on: heavy rails on concrete sleepers in a deep bed of stones.", "NL"),
    Kind("nl_two_block", "Two-block sleepers, Dutch, about 1980", "Two concrete blocks with a steel bar between them instead of one long sleeper.", "NL"),
    Kind("nl_yard", "Concrete sleepers, Dutch yard", "What lies in Dutch yards and ports today: concrete sleepers in a thinner bed.", "NL"),
    Kind("nl_yard_timber", "Old hardwood sleepers, Dutch yard", "Light rails on old wooden sleepers, some weeds and oil: a siding nobody has touched for years.", "NL"),
    Kind("factory", "Old factory track", "Light rails on old wooden sleepers in a thin bed, as in the yard of a works."),
    Kind("de_main", "Concrete sleepers, German main line", "Heavier rails than the Dutch ones on long concrete sleepers.", "DE"),
    Kind("de_side", "Wooden sleepers, German side line", "Wooden sleepers with steel plates under the rails.", "DE"),
    Kind("de_steel", "Steel sleepers, German side line", "Sleepers bent from steel sheet, rusty brown: old side lines and yards.", "DE"),
    Kind("be_main", "Concrete sleepers, Belgian main line", "Heavy rails on concrete sleepers, held by sprung clips.", "BE"),
    Kind("be_side", "Wooden sleepers, Belgian side line", "Wooden sleepers with steel plates under the rails.", "BE"),
    Kind("france_main", "Two-block sleepers, French main line", "Two concrete blocks with a steel bar between them, under heavy rails.", "FR"),
    Kind("france_side", "Wooden sleepers, French side line", "Wooden sleepers with steel plates under the rails.", "FR"),
    Kind("uk_main", "Concrete sleepers, British main line", "Rails on short concrete sleepers, held by sprung clips.", "GB"),
    Kind("uk_siding", "Wooden sleepers, British siding", "Rails spiked to old wooden sleepers.", "GB"),
    Kind("us_main", "Wooden sleepers, American main line", "Very heavy rails spiked to wooden sleepers that lie close together.", "US"),
    Kind("us_concrete", "Concrete sleepers, American main line", "Very heavy rails on concrete sleepers.", "US"),
    Kind("us_yard", "Wooden sleepers, American yard", "Heavy rails spiked to old wooden sleepers in a thin bed.", "US"),
    Kind("plain", "Plain concrete sleepers", "Good anywhere when no country is meant: rails on concrete sleepers in stones."),
    Kind("slab", "On a concrete slab", "No stones and no sleepers: the rails are fixed to a concrete slab, as on fast lines and in tunnels."),
    Kind("cast_in", "Cast into the floor", "The rails lie in the concrete, level with the floor, so forklifts and people cross them: halls, quays, bridges."),
    Kind("port_paved", "Port track in paving", "Grooved rails level with the paving: lorries drive over them."),
    Kind("tram_street", "Tram track in the street", "Grooved rails level with the asphalt."),
    Kind("tram_ballast", "Tram track on its own bed", "Rails on sleepers in stones beside the road."),
    Kind("metro", "Metro track", "Rails fixed to a concrete floor, as in a station or tunnel."),
    Kind("metre", "Metre gauge", "The rails lie 1 m apart: small railways in the mountains, trams."),
    Kind("gauge_1520", "Broad gauge 1,520 mm", "Finland, the Baltic states and further east."),
    Kind("gauge_1600", "Broad gauge 1,600 mm", "Ireland, parts of Australia and Brazil."),
    Kind("gauge_1668", "Broad gauge 1,668 mm", "Spain and Portugal."),
    Kind("gauge_1676", "Broad gauge 1,676 mm", "India and Argentina."),
    Kind("gauge_1067", "Narrow gauge 1,067 mm", "Japan, southern Africa, parts of Australia."),
    Kind("gauge_760", "Narrow gauge 760 mm", "Small old railways: light rails close together."),
    Kind("narrow", "Works track, 600 mm", "The smallest: peat, brick and mine railways with hand-pushed wagons."),
    Kind("two_gauges", "Two gauges in one track", "Three rails, so trains of two widths can use it."),
    Kind("crane", "Crane rail", "One thick flat rail on each side for the wheels of a gantry or port crane, level with the paving."),
    Kind("se_main", "Concrete sleepers, Scandinavian main line", "Heavy rails on concrete sleepers, held by sprung clips: Sweden, Norway, Denmark.", "SE"),
    Kind("se_side", "Wooden sleepers, Scandinavian side line", "Lighter rails on wooden sleepers with steel plates.", "SE"),
    Kind("us_street", "American track in the street", "Plain rails level with the asphalt, with a gap beside them for the wheels.", "US"),
    Kind("jp_main", "Concrete sleepers, Japanese main line", "The rails lie closer together than in Europe (1,067 mm), on short concrete sleepers.", "JP"),
    Kind("jp_side", "Wooden sleepers, Japanese side line", "Rails 1,067 mm apart, spiked to dark wooden sleepers.", "JP"),
    Kind("jp_street", "Japanese tram track in the street", "Rails 1,067 mm apart, level with the paving.", "JP"),
    Kind("desert_main", "Desert line", "Heavy rails on concrete sleepers in pale stones: concrete lasts where wood dries out.", "XD"),
    Kind("haul_main", "Ore and coal line", "The heaviest rails on heavy concrete sleepers, the stones red with iron dust.", "XH"),
)}


@dataclass(frozen=True)
class Group:
    """What a track is for. ``use``: a row of ``rail_types.USES``; ``types``: the kinds offered beside the countries' own."""
    id: str
    name: str
    words: str
    use: str
    types: tuple = ()


GROUPS = {g.id: g for g in (
    Group("main", "Main line", "Trains at 140 km/h: wide bends, gentle slopes.", "main",
          ("nl_main", "nl_two_block", "de_main", "be_main", "france_main", "uk_main", "us_main", "us_concrete", "plain", "slab", "se_main", "jp_main", "desert_main", "haul_main")),
    Group("fast", "High-speed line", "Trains at 300 km/h: very wide bends.", "high_speed", ("slab", "be_main", "france_main", "de_main", "plain", "us_concrete", "se_main", "desert_main")),
    Group("side", "Side line", "A quieter line, 80 km/h.", "side",
          ("nl_main", "nl_two_block", "de_side", "de_steel", "be_side", "france_side", "uk_main", "us_main", "plain", "se_main", "se_side", "jp_main", "jp_side", "desert_main", "haul_main")),
    Group("yard", "Yard", "Where wagons stand and are put together: flat, tighter bends.", "yard",
          ("nl_yard", "nl_yard_timber", "de_side", "de_steel", "be_side", "france_side", "uk_siding", "us_yard", "plain", "se_side", "jp_side", "desert_main", "haul_main")),
    Group("port", "Port", "On a quay or a terminal: slow, often level with the paving.", "port",
          ("port_paved", "cast_in", "nl_yard", "de_side", "be_side", "france_side", "uk_siding", "us_yard", "se_side", "jp_side", "us_street", "jp_street", "desert_main", "haul_main")),
    Group("industry", "Factory or workshop", "In a works yard or a hall: very slow, the tightest bends of a real railway.", "industry",
          ("factory", "cast_in", "port_paved", "nl_yard_timber", "uk_siding", "us_yard", "slab", "plain", "se_side", "jp_side", "us_street", "desert_main", "haul_main")),
    Group("tram", "Tram", "In a street: very tight bends, no gravel.", "tram", ("tram_street", "tram_ballast", "metre", "us_street", "jp_street")),
    Group("metro", "Metro", "In a tunnel or on a viaduct.", "metro", ("metro", "slab", "plain")),
    Group("mountain", "Mountain and narrow gauge", "Small railways: tight bends and steep slopes.", "mountain",
          ("metre", "gauge_1067", "gauge_760", "narrow", "two_gauges")),
    Group("rack", "Rack railway", "So steep that a toothed wheel pulls the train up.", "rack", ("metre", "plain")),
    Group("broad", "Broad gauge", "The rails lie further apart, as in some countries.", "main",
          ("gauge_1520", "gauge_1600", "gauge_1668", "gauge_1676")),
    Group("crane", "Crane rails", "Rails for a gantry crane or a port crane, not for a train.", "industry", ("crane",)),
)}


def usual(group: str, country: str) -> str:
    """The kind that is taken when nobody chooses."""
    g = GROUPS[group]
    t = RT.COUNTRIES[country].type_of(g.use)
    return t if t in g.types else g.types[0]


def of_group(group: str, country: str = "") -> list:
    """The kinds offered there: the country's usual one first, its other ones, those of anywhere, then other countries'."""
    first = usual(group, country)
    return sorted((KINDS[t] for t in GROUPS[group].types),
                  key=lambda k: (k.type != first, k.land not in (country, ""), k.land != country))


def group_of(use: str, type_: str) -> str:
    """The group a track belongs to: of its use, the one that offers its kind."""
    same = [g for g in GROUPS.values() if g.use == use]
    return next((g.id for g in same if type_ in g.types), same[0].id if same else "yard")
