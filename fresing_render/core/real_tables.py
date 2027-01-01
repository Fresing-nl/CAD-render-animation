"""How big, how deep, what ground: the class tables of a real place (task 0863a), and where every number comes from.

The map gives a width for under 10 % of its roads and a height for about a quarter of its buildings (study 0636). What
the map says always wins; else the number comes from its class – a **guess**, marked as one on every piece made with it.

The source beside a number says which guideline it follows. **The guidelines themselves are sold, not free: none was read
at its source.** Checked on 23 Dec 2026 = found quoted by a public body; "not checked" = the usual value, from memory.
  RAL       German guideline for rural roads: lanes of 3.50 m (checked: BASt, Bavarian RQ 11 drawings); widths of the
            smaller classes and of slip roads: not checked
  CROW      Dutch design guides: minor road out of town 4.5-6.2 m (checked: SWOV); cycle path 2.5 m, footpath 1.8 m: not
            checked
  CEMT      waterway classes: II-III 6.6-8.2 m beam, 2.5 m draught; Va 11.4 m, 2.5-4.5 m (checked: resolution 92/2 as
            quoted, Flemish network data)
  RASt 06   German guideline for urban streets: residential street 4.75-5.50 m, bus lane 3.25 m: not checked
  RAA       German guideline for motorways: 2 lanes of 3.75 m + a hard shoulder of 3.00 m per direction: not checked
  OSM       the map's own wiki: what a tag is used for
  study     chosen in study 0636 by looking at seven real places
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RoadRow:
    rank: int                 # the higher one runs through where two meet
    width: float              # carriageway, m
    kind: str                 # core/roads.py's kind out of town; "" = painted on the ground, no road of its own
    town: str                 # … inside a town
    slot: str                 # its ground: a terrain slot's kind
    words: str
    source: str
    radius: float = 12.0      # m: the bend its corners get


ROADS = {
    "motorway": RoadRow(12, 11.0, "road", "road", "asphalt", "a motorway, one direction", "RAA RQ 31", 60.0),
    "motorway_link": RoadRow(9, 5.5, "road", "road", "asphalt", "a motorway slip road", "RAA", 30.0),
    "trunk": RoadRow(11, 8.5, "road", "road", "asphalt", "a trunk road", "RAL RQ 11.5", 50.0),
    "trunk_link": RoadRow(8, 5.5, "road", "road", "asphalt", "a slip road", "RAL", 25.0),
    "primary": RoadRow(10, 8.0, "road", "street", "asphalt", "a main road", "RAL RQ 11", 40.0),
    "primary_link": RoadRow(7, 5.0, "road", "street", "asphalt", "a slip road", "RAL", 20.0),
    "secondary": RoadRow(9, 7.0, "road", "street", "asphalt", "a secondary road", "RAL RQ 11", 30.0),
    "secondary_link": RoadRow(6, 5.0, "road", "street", "asphalt", "a slip road", "RAL", 20.0),
    "tertiary": RoadRow(8, 6.5, "road", "street", "asphalt", "a local main road", "RASt 06", 20.0),
    "tertiary_link": RoadRow(5, 5.0, "road", "street", "asphalt", "a slip road", "RASt 06", 15.0),
    "unclassified": RoadRow(7, 5.5, "lane", "street", "asphalt", "a minor road", "CROW", 15.0),
    "residential": RoadRow(6, 5.5, "street", "street", "asphalt", "a residential street", "RASt 06", 12.0),
    "living_street": RoadRow(5, 4.75, "yard", "yard", "concrete", "a living street", "RASt 06", 10.0),
    "road": RoadRow(5, 5.0, "lane", "street", "asphalt", "a road of unknown kind", "study", 12.0),
    "busway": RoadRow(6, 6.5, "road", "road", "asphalt", "a bus road", "RASt 06", 20.0),
    "raceway": RoadRow(4, 10.0, "yard", "yard", "asphalt", "a race track", "study", 25.0),
    "service": RoadRow(4, 4.0, "yard", "yard", "asphalt", "a service road", "study", 9.0),
    "track": RoadRow(3, 3.0, "farm", "track", "gravel", "a farm track", "OSM", 10.0),
    "pedestrian": RoadRow(2, 4.0, "", "", "concrete", "a pedestrian street", "RASt 06"),
    "footway": RoadRow(1, 1.8, "", "", "concrete", "a footpath", "CROW"),
    "steps": RoadRow(1, 1.5, "", "", "concrete", "steps", "study"),
    "cycleway": RoadRow(1, 2.5, "", "", "asphalt", "a cycle path", "CROW"),
    "path": RoadRow(1, 1.2, "", "", "gravel", "a path", "study"),
    "bridleway": RoadRow(1, 2.0, "", "", "gravel", "a riding path", "study"),
}
PAINTED_SERVICE = {"driveway": 3.0, "parking_aisle": 5.5, "drive-through": 3.0, "emergency_access": 3.5}
#                          m: these are painted (a town has hundreds of them; a car park's aisle is no road)
LANE = 3.25                    # m per lane when the map gives only the number of lanes (RASt 06, buses)

SURFACES = {                   # the map's surface word -> the ground slot's kind
    "asphalt": "asphalt", "chipseal": "asphalt", "paved": "", "concrete": "concrete", "concrete:lanes": "concrete",
    "concrete:plates": "concrete", "paving_stones": "concrete", "sett": "concrete", "cobblestone": "concrete",
    "unhewn_cobblestone": "concrete", "bricks": "concrete", "wood": "concrete", "metal": "concrete",
    "unpaved": "gravel", "gravel": "gravel", "fine_gravel": "gravel", "compacted": "gravel", "pebblestone": "gravel",
    "ground": "gravel", "dirt": "mud", "earth": "mud", "mud": "mud", "sand": "sand", "grass": "grass",
    "grass_paver": "grass", "woodchips": "mud", "rock": "rock", "snow": "snow", "ice": "snow", "artificial_turf": "grass",
}


@dataclass(frozen=True)
class WaterRow:
    depth: float              # m in the middle
    width: float              # m of a line without an outline (0 = areas only)
    bank: float               # the bed falls 1 m per this many metres out from the shore
    words: str
    source: str
    rank: int = 0             # the waters drawn first when there are many


WATER = {
    "river": WaterRow(4.0, 12.0, 3.0, "a river", "study (a small river; big ones are drawn as areas)", 5),
    "canal": WaterRow(3.0, 10.0, 1.5, "a canal", "CEMT class II-III", 4),
    "tidal_channel": WaterRow(1.5, 5.0, 4.0, "a tidal channel", "study", 3),
    "stream": WaterRow(0.4, 2.0, 2.0, "a stream", "OSM: one can jump over it", 2),
    "drain": WaterRow(0.5, 1.5, 1.0, "a drain", "OSM", 1),
    "ditch": WaterRow(0.4, 1.2, 1.0, "a ditch", "OSM", 0),
    "lake": WaterRow(8.0, 0.0, 5.0, "a lake", "study"),
    "reservoir": WaterRow(8.0, 0.0, 3.0, "a reservoir", "study"),
    "pond": WaterRow(1.5, 0.0, 3.0, "a pond", "study"),
    "basin": WaterRow(2.0, 0.0, 1.5, "a basin", "study"),
    "dock": WaterRow(10.0, 0.0, 0.3, "a dock", "a harbour basin for sea ships: 10-16 m"),
    "harbour": WaterRow(8.0, 0.0, 0.5, "a harbour", "study"),
    "lagoon": WaterRow(2.0, 0.0, 8.0, "a lagoon", "study"),
    "moat": WaterRow(1.5, 0.0, 1.0, "a moat", "study"),
    "wastewater": WaterRow(3.0, 0.0, 0.5, "a treatment basin", "study"),
    "sea": WaterRow(12.0, 0.0, 12.0, "the sea", "study: a beach falls about 1 in 12"),
    "water": WaterRow(3.0, 0.0, 3.0, "water", "study"),
}
QUAY_ABOVE = 1.8               # m: a quay or pier stands this far over the water (study: 5 m in a sea port, 1 m inland)
BANK_ABOVE = 0.25              # m: land beside water stands at least this far over it
BRIDGE_CLEAR = {"road": 5.5, "rail": 6.5, "water": 1.5}      # m under a bridge: 4.5-4.7 m clear + the deck; rail + wire
PIER_WIDTH = 3.0               # m of a pier or jetty drawn as a line
BREAKWATER_WIDTH = 8.0

# land: value -> (shares of the terrain's ground kinds, trees 0 … 1, scrub 0 … 1, words)
_G = {"grass": 1.0}
_P = {"concrete": 1.0}
LAND = {
    "forest": (_G, 1.0, 0.15, "forest"), "wood": (_G, 1.0, 0.2, "wood"),
    "orchard": (_G, 0.55, 0.0, "orchard"), "plant_nursery": (_G, 0.1, 0.4, "tree nursery"),
    "vineyard": ({"grass": 0.6, "mud": 0.4}, 0.0, 0.5, "vineyard"),
    "scrub": (_G, 0.08, 0.8, "scrub"), "shrubbery": (_G, 0.0, 0.8, "shrubs"),
    "heath": ({"grass": 0.8, "sand": 0.2}, 0.0, 0.4, "heath"), "moor": (_G, 0.0, 0.1, "moor"),
    "fell": ({"grass": 0.75, "rock": 0.25}, 0.0, 0.0, "fell"), "tundra": (_G, 0.0, 0.05, "tundra"),
    "meadow": (_G, 0.0, 0.0, "meadow"), "grass": (_G, 0.0, 0.0, "grass"), "grassland": (_G, 0.0, 0.0, "grassland"),
    "farmland": (None, 0.0, 0.0, "farmland"),          # every other field ploughed: see FIELDS
    "farmyard": ({"concrete": 0.6, "gravel": 0.4}, 0.0, 0.0, "farmyard"),
    "residential": (_G, 0.10, 0.12, "gardens"), "allotments": ({"grass": 0.8, "mud": 0.2}, 0.1, 0.25, "allotments"),
    "cemetery": (_G, 0.25, 0.1, "cemetery"), "grave_yard": (_G, 0.25, 0.1, "cemetery"),
    "village_green": (_G, 0.1, 0.0, "village green"), "recreation_ground": (_G, 0.08, 0.05, "recreation ground"),
    "park": (_G, 0.25, 0.08, "park"), "garden": (_G, 0.12, 0.25, "garden"), "common": (_G, 0.05, 0.05, "common"),
    "golf_course": (_G, 0.05, 0.02, "golf course"), "pitch": (_G, 0.0, 0.0, "playing field"),
    "nature_reserve": (None, 0.0, 0.0, ""), "dog_park": (_G, 0.05, 0.0, "dog park"),
    "playground": ({"sand": 0.6, "grass": 0.4}, 0.0, 0.0, "playground"), "greenfield": (_G, 0.0, 0.05, "open land"),
    "brownfield": ({"gravel": 0.6, "grass": 0.4}, 0.0, 0.15, "waste ground"),
    "construction": ({"mud": 0.6, "gravel": 0.4}, 0.0, 0.0, "building site"),
    "industrial": (_P, 0.0, 0.0, "works yard"), "commercial": (_P, 0.0, 0.0, "business yard"),
    "retail": ({"asphalt": 0.5, "concrete": 0.5}, 0.0, 0.0, "shops"), "port": (_P, 0.0, 0.0, "port"),
    "harbour": (_P, 0.0, 0.0, "port"), "depot": (_P, 0.0, 0.0, "depot"), "garages": (_P, 0.0, 0.0, "garages"),
    "works": (_P, 0.0, 0.0, "works yard"), "wastewater_plant": (_G, 0.0, 0.0, "treatment plant"),
    "water_works": (_G, 0.0, 0.0, "waterworks"), "substation": ({"gravel": 1.0}, 0.0, 0.0, "substation"),
    "military": (_G, 0.0, 0.05, "military ground"), "education": (_G, 0.05, 0.0, "school ground"),
    "institutional": (_G, 0.05, 0.05, "grounds"), "religious": (_G, 0.1, 0.05, "church ground"),
    "railway": ({"gravel": 1.0}, 0.0, 0.05, "railway land"),
    "quarry": ({"rock": 0.7, "gravel": 0.3}, 0.0, 0.0, "quarry"),
    "landfill": ({"mud": 0.7, "gravel": 0.3}, 0.0, 0.0, "landfill"),
    "sand": ({"sand": 1.0}, 0.0, 0.0, "sand"), "beach": ({"sand": 1.0}, 0.0, 0.0, "beach"),
    "dune": ({"sand": 0.6, "grass": 0.4}, 0.0, 0.05, "dunes"), "shingle": ({"gravel": 1.0}, 0.0, 0.0, "shingle"),
    "scree": ({"rock": 0.5, "gravel": 0.5}, 0.0, 0.0, "scree"), "bare_rock": ({"rock": 1.0}, 0.0, 0.0, "rock"),
    "rock": ({"rock": 1.0}, 0.0, 0.0, "rock"), "mud": ({"mud": 1.0}, 0.0, 0.0, "mud"),
    "wetland": ({"mud": 0.5, "grass": 0.5}, 0.0, 0.1, "wetland"), "glacier": ({"snow": 1.0}, 0.0, 0.0, "glacier"),
    "parking": ({"asphalt": 1.0}, 0.0, 0.0, "car park"), "bus_station": ({"asphalt": 1.0}, 0.0, 0.0, "bus station"),
    "bicycle_parking": (_P, 0.0, 0.0, "bicycle park"), "motorcycle_parking": ({"asphalt": 1.0}, 0.0, 0.0, "car park"),
    "fuel": (_P, 0.0, 0.0, "filling station"), "marketplace": (_P, 0.0, 0.0, "market square"),
    "school": (_G, 0.04, 0.03, "school ground"), "schoolyard": (_P, 0.0, 0.0, "school yard"),
    "kindergarten": (_G, 0.04, 0.05, "school ground"), "college": (_G, 0.05, 0.03, "school ground"),
    "university": (_G, 0.05, 0.03, "campus"), "hospital": (_G, 0.05, 0.03, "hospital ground"),
    "sports_centre": (_G, 0.02, 0.0, "sports ground"), "track": ({"asphalt": 0.5, "gravel": 0.5}, 0.0, 0.0, "track"),
    "marina": (None, 0.0, 0.0, ""), "recycling": (_P, 0.0, 0.0, "recycling yard"),
    "square": (_P, 0.0, 0.0, "square"), "roadway": ({"asphalt": 1.0}, 0.0, 0.0, "road surface"),
    "platform": (_P, 0.0, 0.0, "platform"), "bridge": (None, 0.0, 0.0, ""),
    "runway": ({"asphalt": 1.0}, 0.0, 0.0, "runway"), "taxiway": ({"asphalt": 1.0}, 0.0, 0.0, "taxiway"),
    "apron": (_P, 0.0, 0.0, "apron"), "helipad": (_P, 0.0, 0.0, "helipad"), "aerodrome": (_G, 0.0, 0.0, "airfield"),
}
FIELDS = ({"grass": 1.0}, {"mud": 0.75, "grass": 0.25}, {"grass": 0.8, "mud": 0.2})      # a field without its crop: one of these
TOWN_LAND = {"residential", "commercial", "retail", "industrial", "port", "harbour", "education", "garages"}
UNDER = {"residential", "commercial", "industrial", "retail", "nature_reserve", "aerodrome", "military", "education",
         "farmland", "port", "harbour", "institutional", "religious", "school", "university", "college", "hospital"}
#        the wide uses: everything smaller lies on top of them, whatever its size

# the 10 m land cover (core/geotiff.WORLDCOVER) under it all: code -> (ground shares, trees, scrub)
COVER = {10: (_G, 0.8, 0.1), 20: (_G, 0.0, 0.7), 30: (_G, 0.0, 0.0), 40: ({"grass": 0.75, "mud": 0.25}, 0.0, 0.0),
         50: ({"grass": 0.4, "concrete": 0.6}, 0.0, 0.0), 60: ({"gravel": 0.6, "sand": 0.4}, 0.0, 0.0),
         70: ({"snow": 1.0}, 0.0, 0.0), 80: ({"sand": 1.0}, 0.0, 0.0), 90: ({"mud": 0.5, "grass": 0.5}, 0.0, 0.1),
         95: ({"mud": 1.0}, 0.6, 0.0), 100: ({"grass": 0.7, "rock": 0.3}, 0.0, 0.0)}


@dataclass(frozen=True)
class HouseRow:
    height: float             # m to the top of its roof
    roof: str                 # "flat", "pitched", "mono"
    pitch: float              # degrees
    words: str
    floor: float = 2.9        # m per storey when the map gives the storeys


_HOUSE = HouseRow(8.5, "pitched", 38.0, "a house of two storeys")
_FLATS = HouseRow(12.0, "flat", 0.0, "a block of flats of four storeys", 2.9)
_HALL = HouseRow(8.0, "pitched", 6.0, "a hall", 4.0)
_SHED = HouseRow(2.8, "flat", 0.0, "a shed or garage", 2.8)
_OFFICE = HouseRow(11.0, "flat", 0.0, "an office of three storeys", 3.6)
_FARM = HouseRow(7.5, "pitched", 20.0, "a barn", 3.5)
BUILDINGS = {
    "house": _HOUSE, "detached": _HOUSE, "semidetached_house": _HOUSE, "terrace": _HOUSE, "residential": _HOUSE,
    "bungalow": HouseRow(5.5, "pitched", 30.0, "a bungalow"), "farm": _HOUSE, "cabin": HouseRow(4.0, "pitched", 30.0, "a cabin"),
    "static_caravan": _SHED, "apartments": _FLATS, "dormitory": _FLATS, "hotel": _FLATS,
    "office": _OFFICE, "commercial": _OFFICE, "public": _OFFICE, "government": _OFFICE, "civic": _OFFICE,
    "school": HouseRow(7.5, "flat", 0.0, "a school of two storeys", 3.6), "kindergarten": HouseRow(4.5, "flat", 0.0, "a kindergarten", 3.6),
    "university": _OFFICE, "college": _OFFICE, "hospital": HouseRow(15.0, "flat", 0.0, "a hospital of four storeys", 3.8),
    "retail": HouseRow(6.0, "flat", 0.0, "a shop", 4.0), "supermarket": HouseRow(6.0, "flat", 0.0, "a supermarket", 4.5),
    "kiosk": _SHED, "warehouse": HouseRow(10.0, "flat", 0.0, "a warehouse", 5.0), "industrial": _HALL, "manufacture": _HALL,
    "factory": _HALL, "hangar": HouseRow(12.0, "pitched", 8.0, "a hangar", 6.0), "transportation": _HALL,
    "train_station": HouseRow(8.0, "pitched", 20.0, "a station", 4.0), "sports_hall": HouseRow(9.0, "flat", 0.0, "a sports hall", 6.0),
    "barn": _FARM, "farm_auxiliary": _FARM, "stable": HouseRow(5.0, "pitched", 20.0, "a stable", 3.5), "cowshed": _FARM,
    "sty": HouseRow(4.5, "pitched", 18.0, "a sty", 3.5), "greenhouse": HouseRow(5.0, "pitched", 22.0, "a greenhouse", 4.0),
    "garage": _SHED, "garages": _SHED, "carport": _SHED, "shed": _SHED, "hut": _SHED, "roof": HouseRow(4.0, "flat", 0.0, "a canopy", 4.0),
    "service": HouseRow(3.0, "flat", 0.0, "a small technical building", 3.0), "transformer_tower": HouseRow(3.0, "flat", 0.0, "a transformer house"),
    "church": HouseRow(14.0, "pitched", 48.0, "a church", 5.0), "chapel": HouseRow(8.0, "pitched", 45.0, "a chapel", 5.0),
    "cathedral": HouseRow(24.0, "pitched", 50.0, "a cathedral", 6.0), "mosque": HouseRow(12.0, "flat", 0.0, "a mosque", 5.0),
}
SMALL_AREA = 30.0              # m²: a "yes" building smaller than this is a shed
BIG_AREA = 500.0               # m²: … and bigger than this a hall
TANKS = {"storage_tank": 1.4, "silo": 4.0, "gasometer": 1.0, "water_tank": 1.2, "tank": 1.0}      # height / radius
TANK_MOST = 20.0               # m: no guessed tank stands higher
ROOFS = {                      # the map's roof word -> (the workshop's roof, how it is said when it is not the same)
    "flat": ("flat", ""), "gabled": ("pitched", ""), "pitched": ("pitched", ""), "skillion": ("mono", ""),
    "lean_to": ("mono", ""), "hipped": ("pitched", "hipped"), "half-hipped": ("pitched", "half-hipped"),
    "half_hipped": ("pitched", "half-hipped"), "gambrel": ("pitched", "gambrel"), "mansard": ("pitched", "mansard"),
    "saltbox": ("pitched", "saltbox"), "pyramidal": ("pitched", "pyramid"), "round": ("pitched", "round"),
    "sawtooth": ("sawtooth", ""), "many": ("pitched", "many-sided"), "quadruple_saltbox": ("pitched", "saltbox"),
    "side_hipped": ("pitched", "hipped"), "cross_gabled": ("pitched", "cross-gabled"), "dome": ("flat", "domed"),
    "onion": ("flat", "onion"), "cone": ("flat", "cone"),
}
WALL = 0.30                    # m: a building's walls


# ---------------------------------------------------------------------------------------------- railways (task 0906a)
# How often the map says a thing: tasks/0904/REF-track.md part 5. What it leaves open is a guess, always said as one.

RAIL_FAMILY = {             # the map's value -> (family, words); tracks of one family and gauge are joined
    "rail": ("rail", "railway"), "preserved": ("rail", "museum line"), "narrow_gauge": ("rail", "narrow gauge line"),
    "light_rail": ("tram", "light rail"), "tram": ("tram", "tram"), "subway": ("metro", "metro"),
}
RAIL_NOT = {"monorail": "monorails (they have no two rails)", "funicular": "funiculars (pulled up by a cable)",
            "miniature": "miniature railways"}
# gauge in mm -> the kind of track ("" = the country's usual one); the nearest within ``GAUGE_NEAR`` counts
RAIL_GAUGES = {1435: "", 1520: "gauge_1520", 1600: "gauge_1600", 1668: "gauge_1668", 1676: "gauge_1676", 1067: "gauge_1067",
               1000: "metre", 760: "gauge_760", 600: "narrow"}
GAUGE_NEAR = 60.0
GAUGE_USUAL = {"narrow_gauge": 1000}                       # where the map says no gauge (all others: 1,435)
RAIL_OWNERS = (             # who runs it -> the country it lies in
    ("prorail", "NL"), ("db netz", "DE"), ("db infrago", "DE"), ("infrabel", "BE"),
    ("sncf", "FR"), ("network rail", "GB"), ("bnsf", "US"), ("csx", "US"), ("norfolk southern", "US"),
    ("union pacific", "US"), ("amtrak", "US"))
RAIL_CLEAR = {"road": 6.1, "path": 4.0, "water": 2.6, "rail": 6.8}         # m from what lies below up to the rails' top
RAIL_COVER = 7.0            # m the rails lie under the ground in a tunnel, at least
# rough outlines of the countries that have their own rows (lat, lon), drawn from memory: a guess near a border
COUNTRY_OUTLINES = {
    "NL": ((53.70, 6.90), (53.60, 4.60), (52.30, 4.00), (51.60, 3.20), (51.37, 3.36), (51.25, 3.80), (51.37, 4.25), (51.48, 4.45),
           (51.45, 4.80), (51.45, 5.05), (51.27, 5.25), (51.15, 5.85), (50.85, 5.65), (50.75, 5.72), (50.75, 6.02),
           (50.92, 6.08), (51.05, 5.88), (51.16, 6.17), (51.40, 6.22), (51.50, 6.10), (51.80, 5.96), (51.83, 6.40),
           (51.97, 6.83), (52.07, 6.70), (52.24, 7.06), (52.40, 7.06), (52.50, 6.70), (52.64, 6.75), (52.65, 7.05), (53.00, 7.21),
           (53.25, 7.20), (53.35, 6.95)),
    "BE": ((51.10, 2.54), (51.37, 3.36), (51.25, 3.80), (51.37, 4.25), (51.48, 4.45), (51.45, 4.80), (51.45, 5.05), (51.27, 5.25),
           (51.15, 5.85), (50.85, 5.65), (50.75, 5.72), (50.75, 6.02), (50.60, 6.25), (50.33, 6.40), (50.13, 6.13), (49.80, 5.75),
           (49.55, 5.80), (49.50, 5.40), (49.80, 4.85), (50.15, 4.85), (49.96, 4.20), (50.30, 4.10), (50.50, 3.60), (50.70, 3.25),
           (50.70, 2.85), (50.85, 2.60)),
    "DE": ((53.75, 7.00), (53.35, 6.95), (53.25, 7.20), (53.00, 7.21), (52.65, 7.05), (52.64, 6.75), (52.50, 6.70), (52.40, 7.06),
           (52.24, 7.06), (52.07, 6.70), (51.97, 6.83), (51.83, 6.40), (51.80, 5.96), (51.50, 6.10), (51.40, 6.22), (51.16, 6.17),
           (51.05, 5.88), (50.92, 6.08), (50.75, 6.02), (50.60, 6.25), (50.33, 6.40), (50.13, 6.13), (49.80, 6.50), (49.46, 6.35),
           (49.15, 6.75), (49.17, 7.40), (48.97, 8.20), (48.50, 7.80), (47.60, 7.55), (47.70, 8.50), (47.55, 9.60), (47.45, 10.40),
           (47.50, 13.00), (48.10, 12.80), (48.75, 13.80), (49.90, 12.50), (50.30, 12.10), (51.05, 14.30), (51.00, 15.00),
           (51.50, 14.75), (52.50, 14.60), (53.20, 14.40), (54.00, 14.20), (54.75, 11.00), (54.83, 9.40), (54.92, 8.40)),
    "FR": ((51.10, 2.54), (50.85, 2.60), (50.70, 2.85), (50.70, 3.25), (50.50, 3.60), (50.30, 4.10), (49.96, 4.20), (50.15, 4.85),
           (49.80, 4.85), (49.50, 5.40), (49.55, 5.80), (49.46, 6.35), (49.15, 6.75), (49.17, 7.40), (48.97, 8.20), (48.50, 7.80),
           (47.60, 7.55), (47.35, 6.90), (46.60, 6.10), (46.15, 6.00), (46.40, 6.80), (45.90, 7.05), (45.10, 6.90), (44.20, 7.00),
           (43.75, 7.50), (43.00, 6.50), (43.10, 3.20), (42.43, 3.15), (42.80, 0.70), (43.35, -1.80), (44.50, -1.60),
           (47.20, -2.80), (47.80, -4.60), (48.70, -5.00), (48.90, -2.00), (49.80, -1.90), (49.60, 0.00), (50.20, 1.40),
           (51.00, 1.60)),
    "GB": ((49.80, -6.50), (50.70, 1.50), (52.80, 2.00), (53.80, 0.30), (55.50, -1.30), (57.50, -1.60), (60.90, -0.60),
           (58.70, -8.00), (56.50, -7.50), (55.20, -5.80), (53.50, -5.00), (51.70, -5.50)),
    "US": ((48.50, -124.90), (49.00, -123.20), (49.00, -95.10), (48.00, -89.50), (46.50, -84.70), (45.30, -82.50), (42.60, -82.50),
           (42.00, -82.80), (42.70, -79.50), (43.30, -79.00), (44.10, -76.50), (45.00, -74.90), (45.10, -71.40), (47.40, -69.20),
           (47.10, -67.80), (44.80, -66.90), (41.20, -69.90), (35.00, -75.30), (31.00, -80.90), (25.00, -79.90), (24.40, -82.00),
           (29.00, -84.00), (28.90, -89.00), (25.90, -97.10), (26.50, -99.20), (29.70, -101.40), (29.00, -103.20), (30.60, -104.90),
           (31.75, -106.50), (31.30, -111.00), (32.50, -114.80), (32.50, -117.20), (34.40, -120.70), (40.30, -124.50)),
}
BORDER_NEAR = 0.15          # degrees from such an outline: the country is said as a guess


def country_of(lat: float, lon: float) -> tuple:
    """(country, sure): "" = none of those with rows of their own."""
    near, best = 1e9, ""
    for name, ring in COUNTRY_OUTLINES.items():
        inside = False
        for (a0, b0), (a1, b1) in zip(ring, ring[1:] + ring[:1]):
            if (a0 > lat) != (a1 > lat) and lon < b0 + (lat - a0) * (b1 - b0) / (a1 - a0):
                inside = not inside
            u, v = a1 - a0, (b1 - b0) * 0.65
            p, q = lat - a0, (lon - b0) * 0.65
            t = min(max((p * u + q * v) / (u * u + v * v), 0.0), 1.0)
            near = min(near, ((p - t * u) ** 2 + (q - t * v) ** 2) ** 0.5)
        if inside:
            best = best or name
    return best, near > BORDER_NEAR
