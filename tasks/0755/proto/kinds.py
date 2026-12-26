"""Study 0755 prototype: the building kinds per region – the numbers a generator draws from.

Ranges are (low, high) in metres or degrees; a pick is uniform in the range from the kind's own stream. Where each
number comes from: ``tasks/0755/SOURCES.md`` (the row named in the comment). Two regions: ``nl`` (first) and ``uk``.

Look choices are written as 0621's choice strings where a look exists today ("brick red", "bitumen") and as a new
look id where it does not yet ("tiles_clay red", "frame_timber white") – the Blender side falls back to the nearest
existing look and the report lists what is missing.
"""

from __future__ import annotations

RULES = 3          # raise when a rule changes what a seed gives (the golden test says so)

# what every kind shares unless it says otherwise
BASE = {
    "storey_h": (2.8, 3.0),        # floor to floor (NL Bbl: 2.6 m clear + ~0.3 floor; SOURCES 'regulation')
    "plinth": (0.15, 0.30),        # the ground floor above the street
    "wall": 0.30,                  # outer wall thickness (cavity wall)
    "bay": (2.4, 3.2),             # one window bay along a front
    "win_w": (1.0, 1.6), "win_h": (1.3, 1.6), "sill": (0.8, 0.95),
    "door_w": 0.95, "door_h": 2.3,
    "overhang": (0.25, 0.45),
    "pitch": (40, 50),
    "setback": (3.0, 6.0),         # front garden depth
    "gap": (0.0, 0.0),             # to the next building on the same street (0 = shared wall)
    "attic": 0.5,                  # chance of rooms in the roof (windows in the gables / a dormer)
    "dormer": 0.3, "chimney": 0.2, "rear_ext": 0.0, "bay_window": 0.0, "porch": 0.2,
}

KINDS = {
    "nl": {
        # SOURCES: 'NL detached'
        "detached": dict(use="home", width=(8.0, 12.0), depth=(9.0, 12.0), storeys=(1, 2),
                         roofs={"gable": 5, "hip": 3, "flat": 1}, ridge={"along": 6, "across": 4},
                         gap=(3.0, 8.0), setback=(4.0, 10.0), party=0,
                         walls={"brick red": 4, "brick brown": 3, "brick yellow": 1, "render white": 2},
                         roof_mat={"tiles_concrete dark": 4, "tiles_clay red": 3, "tiles_clay dark": 2},
                         chimney=0.3, dormer=0.4, porch=0.3),
        # SOURCES: 'NL semi-detached' (twee-onder-een-kap)
        "semi": dict(use="home", width=(6.0, 8.0), depth=(9.0, 11.0), storeys=(2, 2),
                     roofs={"gable": 6, "hip": 2, "flat": 1}, ridge={"across": 7, "along": 3},
                     gap=(3.0, 6.0), setback=(3.0, 7.0), party=1, group=2,
                     walls={"brick red": 3, "brick brown": 4, "brick yellow": 1},
                     roof_mat={"tiles_concrete dark": 5, "tiles_clay red": 2}, dormer=0.4),
        # SOURCES: 'NL row house' (rijtjeshuis)
        "row": dict(use="home", width=(5.1, 6.0), depth=(8.5, 10.5), storeys=(2, 3),
                    roofs={"gable": 7, "flat": 2, "mono": 1}, ridge={"along": 9, "across": 1},
                    gap=(0.0, 0.0), setback=(2.0, 5.0), party=2, group=(4, 8),
                    walls={"brick red": 3, "brick brown": 4, "brick yellow": 2},
                    roof_mat={"tiles_concrete dark": 6, "tiles_clay red": 1},
                    win_w=(1.6, 2.4), dormer=0.5, rear_ext=0.5, attic=0.7),
        # SOURCES: 'NL flats' (portiekflat / galerijflat)
        "flats": dict(use="home", width=(24.0, 60.0), depth=(10.0, 12.0), storeys=(3, 5),
                      roofs={"flat": 8, "gable": 2}, ridge={"along": 1}, gap=(10.0, 20.0), setback=(5.0, 12.0),
                      party=0, walls={"brick brown": 3, "brick yellow": 2, "concrete_panel": 2, "brick red": 1},
                      roof_mat={"bitumen": 8, "tiles_concrete dark": 2}, attic=0.0, dormer=0.0, balcony=0.8,
                      bay=(2.7, 3.6)),
        # SOURCES: 'NL farm' (langgevel / kop-hals-romp; the barn a hall behind)
        "farm": dict(use="home", width=(8.0, 11.0), depth=(12.0, 18.0), storeys=(1, 1),
                     roofs={"gable": 6, "hip": 4}, ridge={"across": 9, "along": 1}, pitch=(45, 55),
                     gap=(15.0, 40.0), setback=(8.0, 25.0), party=0,
                     walls={"brick red": 5, "brick brown": 3},
                     roof_mat={"tiles_clay red": 4, "thatch": 2, "tiles_clay dark": 3},
                     attic=0.9, eaves_low=(2.4, 3.2)),
        "barn": dict(use="barn", width=(12.0, 24.0), depth=(20.0, 50.0), storeys=(1, 1),
                     roofs={"gable": 8, "mono": 1}, ridge={"across": 9, "along": 1}, pitch=(18, 30),
                     gap=(6.0, 20.0), setback=(10.0, 30.0), party=0,
                     walls={"timber": 3, "corrugated": 2, "block": 2, "brick red": 1},
                     roof_mat={"fibre_cement": 6, "corrugated": 2, "roof_sandwich": 2}, attic=0.0, dormer=0.0,
                     eaves_low=(3.5, 5.0), big_door=True, bay=(4.5, 6.0)),
        # SOURCES: 'NL shop street' (winkel met bovenwoning)
        "shop": dict(use="shop", width=(5.0, 9.0), depth=(12.0, 20.0), storeys=(2, 4),
                     roofs={"gable": 5, "flat": 5}, ridge={"along": 3, "across": 7},
                     gap=(0.0, 0.0), setback=(0.0, 0.0), party=2, group=(3, 8),
                     walls={"brick red": 3, "brick brown": 3, "render white": 2, "brick yellow": 1},
                     roof_mat={"tiles_clay dark": 4, "bitumen": 5}, shopfront=True, attic=0.4,
                     storey_h=(3.0, 3.4)),
        # SOURCES: 'NL office'
        "office": dict(use="office", width=(16.0, 40.0), depth=(12.0, 16.0), storeys=(2, 5),
                       roofs={"flat": 1}, ridge={"along": 1}, gap=(8.0, 20.0), setback=(4.0, 10.0), party=0,
                       walls={"brick grey": 2, "concrete_panel": 3, "sandwich": 1, "render white": 1},
                       roof_mat={"bitumen": 1}, storey_h=(3.3, 3.6), win_w=(1.6, 2.4), win_h=(1.8, 2.4),
                       sill=(0.6, 0.8), attic=0.0, dormer=0.0, chimney=0.0, bay=(1.8, 2.7)),
        # SOURCES: 'NL school'
        "school": dict(use="school", width=(30.0, 60.0), depth=(14.0, 20.0), storeys=(1, 2),
                       roofs={"flat": 6, "gable": 3, "mono": 1}, ridge={"along": 1}, gap=(15.0, 30.0),
                       setback=(8.0, 20.0), party=0, walls={"brick brown": 3, "brick yellow": 2, "brick red": 2},
                       roof_mat={"bitumen": 6, "tiles_concrete dark": 3}, storey_h=(3.4, 3.8),
                       win_w=(2.4, 3.6), win_h=(1.8, 2.4), sill=(0.6, 0.9), attic=0.0, dormer=0.0, chimney=0.0,
                       bay=(3.6, 3.6)),
        # SOURCES: 'NL small business unit' – above ~600 m² or eaves > 6 m it is 0635's workshop kinds
        "industry": dict(use="industry", width=(10.0, 30.0), depth=(15.0, 40.0), storeys=(1, 1),
                         roofs={"flat": 6, "gable": 4}, ridge={"across": 1}, pitch=(6, 12), gap=(6.0, 20.0),
                         setback=(6.0, 15.0), party=0, walls={"sandwich": 4, "trapezoid": 3, "block": 1},
                         roof_mat={"roof_sandwich": 6, "bitumen": 4}, attic=0.0, dormer=0.0, chimney=0.0,
                         eaves_low=(5.0, 7.0), big_door=True, handover="workshop", bay=(4.5, 6.0)),
    },
    "uk": {
        "detached": dict(use="home", width=(8.0, 12.0), depth=(7.5, 10.0), storeys=(2, 2),
                         roofs={"hip": 5, "gable": 5}, ridge={"along": 8, "across": 2}, pitch=(35, 45),
                         gap=(2.0, 6.0), setback=(5.0, 9.0), party=0,
                         walls={"brick red": 4, "brick brown": 2, "render white": 2},
                         roof_mat={"tiles_concrete dark": 4, "slate": 2, "tiles_clay red": 2},
                         chimney=0.7, bay_window=0.5, porch=0.5, dormer=0.1, attic=0.1),
        "semi": dict(use="home", width=(6.5, 8.0), depth=(7.5, 9.0), storeys=(2, 2),
                     roofs={"hip": 6, "gable": 4}, ridge={"along": 9, "across": 1}, pitch=(35, 45),
                     gap=(2.0, 4.0), setback=(5.0, 8.0), party=1, group=2,
                     walls={"brick red": 4, "render white": 3, "brick brown": 1},
                     roof_mat={"tiles_clay red": 4, "slate": 2, "tiles_concrete dark": 2},
                     chimney=0.9, bay_window=0.7, porch=0.4, attic=0.1, dormer=0.1),
        "row": dict(use="home", width=(4.3, 5.5), depth=(8.0, 12.0), storeys=(2, 2),
                    roofs={"gable": 9, "hip": 1}, ridge={"along": 10}, pitch=(30, 40),
                    gap=(0.0, 0.0), setback=(0.0, 3.0), party=2, group=(6, 14),
                    walls={"brick red": 5, "brick brown": 2, "render white": 1},
                    roof_mat={"slate": 6, "tiles_clay red": 2}, chimney=0.9, bay_window=0.5, rear_ext=0.7,
                    win_w=(0.8, 1.1), win_h=(1.4, 1.8), attic=0.1, dormer=0.1, sash=True),
        "flats": dict(use="home", width=(20.0, 50.0), depth=(10.0, 14.0), storeys=(3, 5),
                      roofs={"flat": 5, "hip": 3, "gable": 2}, ridge={"along": 1}, gap=(10.0, 20.0),
                      setback=(4.0, 10.0), party=0, walls={"brick red": 3, "brick brown": 3, "render white": 2},
                      roof_mat={"bitumen": 5, "tiles_concrete dark": 5}, attic=0.0, dormer=0.0, balcony=0.4),
        "farm": dict(use="home", width=(9.0, 12.0), depth=(6.0, 8.0), storeys=(2, 2),
                     roofs={"gable": 8, "hip": 2}, ridge={"along": 9, "across": 1}, pitch=(35, 50),
                     gap=(15.0, 40.0), setback=(10.0, 30.0), party=0,
                     walls={"stone": 5, "render white": 3, "brick red": 2},
                     roof_mat={"slate": 6, "tiles_clay red": 4}, chimney=0.9, attic=0.3),
        "barn": dict(use="barn", width=(9.0, 18.0), depth=(18.0, 40.0), storeys=(1, 1),
                     roofs={"gable": 9, "mono": 1}, ridge={"across": 9, "along": 1}, pitch=(15, 25),
                     gap=(6.0, 20.0), setback=(10.0, 30.0), party=0,
                     walls={"timber": 2, "corrugated": 3, "block": 3},
                     roof_mat={"fibre_cement": 7, "corrugated": 3}, attic=0.0, dormer=0.0,
                     eaves_low=(3.5, 5.0), big_door=True, bay=(4.5, 6.0)),
        "shop": dict(use="shop", width=(5.0, 8.0), depth=(12.0, 20.0), storeys=(2, 3),
                     roofs={"gable": 6, "flat": 4}, ridge={"along": 8, "across": 2},
                     gap=(0.0, 0.0), setback=(0.0, 0.0), party=2, group=(4, 10),
                     walls={"brick red": 4, "render white": 3, "brick yellow": 1},
                     roof_mat={"slate": 6, "bitumen": 4}, shopfront=True, chimney=0.6, sash=True,
                     storey_h=(3.0, 3.4)),
        "office": dict(use="office", width=(16.0, 40.0), depth=(12.0, 16.0), storeys=(2, 4),
                       roofs={"flat": 1}, ridge={"along": 1}, gap=(8.0, 20.0), setback=(4.0, 10.0), party=0,
                       walls={"brick red": 2, "concrete_panel": 3, "render white": 1},
                       roof_mat={"bitumen": 1}, storey_h=(3.3, 3.6), win_w=(1.6, 2.4), win_h=(1.8, 2.4),
                       sill=(0.6, 0.8), attic=0.0, dormer=0.0, chimney=0.0, bay=(1.8, 2.7)),
        "school": dict(use="school", width=(30.0, 60.0), depth=(14.0, 20.0), storeys=(1, 2),
                       roofs={"flat": 5, "gable": 3, "hip": 2}, ridge={"along": 1}, gap=(15.0, 30.0),
                       setback=(8.0, 20.0), party=0, walls={"brick red": 4, "brick yellow": 2},
                       roof_mat={"bitumen": 5, "slate": 3}, storey_h=(3.4, 3.8), win_w=(2.4, 3.6),
                       win_h=(1.8, 2.4), sill=(0.6, 0.9), attic=0.0, dormer=0.0, chimney=0.0, bay=(3.6, 3.6)),
        "industry": dict(use="industry", width=(10.0, 30.0), depth=(15.0, 40.0), storeys=(1, 1),
                         roofs={"gable": 6, "flat": 4}, ridge={"across": 1}, pitch=(6, 12), gap=(6.0, 20.0),
                         setback=(6.0, 15.0), party=0, walls={"sandwich": 4, "trapezoid": 2, "block": 2},
                         roof_mat={"roof_sandwich": 6, "fibre_cement": 4}, attic=0.0, dormer=0.0, chimney=0.0,
                         eaves_low=(5.0, 7.0), big_door=True, handover="workshop", bay=(4.5, 6.0)),
    },
}

# what a region changes for every kind (SOURCES: 'regulation' rows)
REGION_BASE = {
    "nl": {"stair": (0.188, 0.22), "bedroom_min": 2.4},
    "uk": {"stair": (0.20, 0.225), "bedroom_min": 2.15, "storey_h": (2.6, 2.75)},   # ADK rise ≤ 0.22, pitch ≤ 42°; NDSS
}

REGIONS = tuple(KINDS)
KIND_IDS = tuple(KINDS["nl"])

# the smallest a kind can be built (checks): narrowest wing, floor area of one home
MIN_WIDTH = {"row": 4.0, "semi": 5.0, "detached": 5.5, "flats": 8.0, "shop": 4.0, "office": 8.0, "school": 8.0,
             "farm": 6.0, "barn": 6.0, "industry": 6.0}


def spec(region: str, kind: str) -> dict:
    """The kind's numbers with the shared ones filled in."""
    if region not in KINDS:
        raise ValueError(f"No region {region!r} (there are {', '.join(REGIONS)}).")
    if kind not in KINDS[region]:
        raise ValueError(f"No kind {kind!r} in {region} (there are {', '.join(KINDS[region])}).")
    s = dict(BASE)
    s.update(REGION_BASE.get(region, {}))
    s.update(KINDS[region][kind])
    return s


# what a map's own words say (OpenStreetMap's building=* and a few shop / amenity words), first match wins
MAP_WORDS = [
    ({"building": ("terrace",)}, "row"),
    ({"building": ("semidetached_house",)}, "semi"),
    ({"building": ("detached", "house", "bungalow")}, "detached"),
    ({"building": ("apartments", "residential", "dormitory")}, "flats"),
    ({"building": ("retail", "supermarket", "kiosk")}, "shop"),
    ({"shop": None}, "shop"),
    ({"building": ("office", "commercial")}, "office"),
    ({"building": ("school", "college", "university", "public", "civic", "townhall", "kindergarten")}, "school"),
    ({"amenity": ("school", "townhall", "library", "community_centre")}, "school"),
    ({"building": ("farm",)}, "farm"),
    ({"building": ("barn", "cowshed", "stable", "farm_auxiliary", "shed", "greenhouse")}, "barn"),
    ({"building": ("industrial", "warehouse", "manufacture", "garages", "service")}, "industry"),
]
