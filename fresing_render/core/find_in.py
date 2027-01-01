"""Right-click "Find in" (task 0658, owner 12 Dec 2026): every place the app knows a part – no Blender here.

The Blender side (``blender/part_rows.places_of``) finds the places of one part; this module holds what needs no
Blender: the lists' names and where each is shown (``LISTS``), the order of the sections, the line of each place, the
cap of the right-click sub-menu (``LIMIT`` lines, then "All n places…") and the filter of the "All places" window.

A **place** is one row of one list: ``path`` = the rows from the top list down, ``((key, row number), …)`` – a row of a
sub-list (a cable's contacts, a load's lift points) names its parent row first, so the jump opens that one first.
"""

from __future__ import annotations

from dataclasses import dataclass, field

LIMIT = 12                      # lines of the sub-menu; past that the 12th is "All n places…"
SEP = " › "

# the sections, in the order the sub-menu shows them
SECTIONS = ("structure", "group", "faces", "joints", "lists")
SECTION_TITLES = {"structure": "Structure", "group": "Paint group", "faces": "Painted faces", "joints": "Joints",
                  "lists": "Other lists"}

# how a joint / mechanism is related to the part
MOVES, CARRIES = "moves it", "carries it"


@dataclass(frozen=True)
class ListInfo:
    title: str                  # the list's name in a line ("Welds · W12")
    panel: str                  # the side-panel panel that draws it ('' = a window of its own)
    fold: str = ""              # a fold inside that panel the list sits in
    parent: str = ""            # the list whose row holds this list (a sub-list)


# Every list "Find in" names (task 0476b's ``part_rows.ROWS`` + Structure, joints, mechanisms and the animations whose
# steps are a sub-list). ``tests/test_find_in.py`` checks the keys against ``ROWS`` and the panels against places.py.
LISTS = {
    "tree": ListInfo("Structure", "FRESING_PT_structure"),
    "groups": ListInfo("Paint groups", "FRESING_PT_looks"),
    "rules": ListInfo("Sorting rules", "FRESING_PT_rules"),
    "found": ListInfo("Search results", "FRESING_PT_find"),
    "welds": ListInfo("Welds", "FRESING_PT_welds"),
    "joints": ListInfo("Joints", "FRESING_PT_joints"),
    "mechanisms": ListInfo("Mechanisms", "FRESING_PT_mechanisms"),
    "cylinders": ListInfo("Cylinders", "FRESING_PT_cylinders"),
    "loops": ListInfo("Closed rings", "FRESING_PT_loops"),
    "lead": ListInfo("Lead motions", ""),
    "lead_rows": ListInfo("Lead motions", "", parent="lead"),
    "animations": ListInfo("Animations", "FRESING_PT_animation"),
    "steps": ListInfo("Animation steps", "FRESING_PT_animation", parent="animations"),
    "flex": ListInfo("Hoses and drag chains", "FRESING_PT_flex"),
    "cables": ListInfo("Cables", "FRESING_PT_cables"),
    "contacts": ListInfo("Cable contacts", "FRESING_PT_cables", parent="cables"),
    "riders": ListInfo("Things on a cable", "FRESING_PT_cables", "fr_cables_sea", parent="cables"),
    "spools": ListInfo("Drums and carousels", "FRESING_PT_spools"),
    "followers": ListInfo("Drum followers", "FRESING_PT_spools", parent="spools"),
    "tracks": ListInfo("Tracks and belts", "FRESING_PT_tracks"),
    "wheels": ListInfo("Track wheels", "FRESING_PT_tracks", parent="tracks"),
    "vehicles": ListInfo("Vehicles", "FRESING_PT_vehicles"),
    "platforms": ListInfo("Platforms on cylinders", "FRESING_PT_platforms"),
    "swashplates": ListInfo("Swashplates", "FRESING_PT_swashplates"),
    "track_rides": ListInfo("Machines on track sets", "FRESING_PT_track_sets"),
    "track_sets": ListInfo("Track sets", "FRESING_PT_track_sets", parent="track_rides"),
    "waycovers": ListInfo("Way covers", "FRESING_PT_waycover"),
    "sections": ListInfo("Way-cover sections", "FRESING_PT_waycover", parent="waycovers"),
    "drives": ListInfo("Drives", "FRESING_PT_drive"),
    "soil": ListInfo("Parts that move the ground", "FRESING_PT_soil"),
    "carried": ListInfo("Parts that carry material", "FRESING_PT_carried"),
    "cuts": ListInfo("Cut-aways", "FRESING_PT_cutaway"),
    "cranes": ListInfo("Cranes", "FRESING_PT_lifting_equipment"),
    "loads": ListInfo("Loads", "FRESING_PT_lifting_load"),
    "points": ListInfo("Lift points", "FRESING_PT_lifting_rigging", parent="loads"),
    "visibility": ListInfo("Visibility sets", "FRESING_PT_visibility"),
    "still": ListInfo("Still parts", "FRESING_PT_vessel_motion", "fr_vessel_still"),
    "floating": ListInfo("Things that float", "FRESING_PT_floaters"),
    "thrusters": ListInfo("Thrusters", "FRESING_PT_vessel_work", "fr_vessel_thrusters"),
    "callouts": ListInfo("Labels", "FRESING_PT_labels"),
    "trails": ListInfo("Trail lines", "FRESING_PT_trails"),
    "bits": ListInfo("Milling bits", "FRESING_PT_milling"),
    "tools": ListInfo("CNC tools", "FRESING_PT_cnc_tools"),
    "pockets": ListInfo("Tool pockets", "FRESING_PT_cnc_changes"),
    "nozzles": ListInfo("Coolant nozzles", "FRESING_PT_cnc_coolant"),
    "actions": ListInfo("Person actions", "FRESING_PT_people"),
}


@dataclass(frozen=True)
class Place:
    section: str                # one of SECTIONS
    key: str                    # the list of the row it jumps to (the last of ``path``)
    path: tuple                 # ((list key, row number), …) from the top list down; () for Structure
    label: str                  # the row's own words ("W12", "Boom luff", "Deck frame › Boom › Plate 12")
    how: str = ""               # joints: MOVES / CARRIES
    faces: int = 0              # painted faces: how many CAD faces
    sets: tuple = ()            # painted faces: the face sets (their numbers on the copy) the jump shows
    part: str = ""              # the object the place is about (Structure: the row's object)
    hidden: bool = False        # its panel is not in this workspace (greyed)
    where: str = ""             # "4 Motion > Joints" – where its panel is (tooltip, status line)
    extra: dict = field(default_factory=dict, compare=False, hash=False)

    @property
    def text(self) -> str:
        return line(self)


def line(p: Place) -> str:
    """The words of a place in the menu: "Deck frame › Boom › Plate 12", "RAL 3000 Red", "4 faces · RAL 3000 Red",
    "Boom luff – moves it", "Welds · W12"."""
    if p.section == "faces":
        return f"{p.faces} {'face' if p.faces == 1 else 'faces'} · {p.label}"
    if p.section == "joints":
        return f"{p.label} – {p.how}" if p.how else p.label
    if p.section == "lists":
        info = LISTS.get(p.key)
        return f"{info.title} · {p.label}" if info is not None else p.label
    return p.label


def path_text(path: str) -> tuple:
    """The text a button carries -> (("cables", 2), ("contacts", 1)); a broken text -> (). JSON, so a name with any
    sign in it (a person "Fitter A/B") comes back whole (found by task 0658's independent tester)."""
    import json
    try:
        got = json.loads(path or "[]")
        out = tuple((str(k), int(i)) for k, i in got)
    except (ValueError, TypeError):
        return ()
    if any(isinstance(i, bool) for _k, i in got):
        return ()
    return out


def path_str(path) -> str:
    import json
    return json.dumps([[k, int(i)] for k, i in path], ensure_ascii=False)


def ordered(places) -> list:
    """The places sorted by section (``SECTIONS``), each section in the order it was found; the same row once."""
    rank = {s: i for i, s in enumerate(SECTIONS)}
    seen, out = set(), []
    for n, p in sorted(enumerate(places), key=lambda np_: (rank.get(np_[1].section, len(SECTIONS)), np_[0])):
        k = (p.section, p.key, p.path, p.label, p.sets)
        if k in seen:
            continue
        seen.add(k)
        out.append(p)
    return out


def cap(places, limit: int = LIMIT) -> tuple:
    """(the places the sub-menu shows, the number behind "All n places…" or 0). Up to ``limit`` places all show;
    past that ``limit - 1`` show and the last line is "All n places…"."""
    places = list(places)
    if len(places) <= limit:
        return places, 0
    return places[:max(limit - 1, 0)], len(places)


def more_text(n: int) -> str:
    return f"All {n} places…"


def sections(places) -> list:
    """[(section title, [places])] in order, empty sections left out."""
    out: dict = {}
    for p in ordered(places):
        out.setdefault(p.section, []).append(p)
    return [(SECTION_TITLES[s], out[s]) for s in SECTIONS if s in out]


def matches(p: Place, words: str) -> bool:
    """The "All places" window's filter: every word of ``words`` is in the line, its section or its list (any case)."""
    hay = " ".join((line(p), SECTION_TITLES.get(p.section, ""), getattr(LISTS.get(p.key), "title", ""))).lower()
    return all(w in hay for w in (words or "").lower().split())


def chain_text(names, keep: int = 3) -> str:
    """The Structure line: the part and the sub-assemblies above it, top first, at most ``keep`` names
    ("… › Boom › Plate 12")."""
    names = [n for n in names if n]
    if len(names) > keep:
        return "…" + SEP + SEP.join(names[-keep:])
    return SEP.join(names)


def status_line(label: str, where: str) -> str:
    """The status bar after a jump: "Boom luff: picked in 4 Motion › Joints"."""
    return f"{label}: picked in {where.replace(' > ', SEP)}" if where else f"{label}: picked"


EMPTY = "Not in any list"
