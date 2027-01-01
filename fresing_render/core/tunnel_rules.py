"""Visual defaults in metres. Drawing references, scope and guesses in tasks/1043/c/REF.md.

Width is the usable way per tube, excluding the two service strips. A source
only fixes the dimensions named in REF. The combination is an illustration.
"""
from __future__ import annotations

import math
from typing import NamedTuple

import numpy as np


class Profile(NamedTuple):
    country: str
    width: float
    height: float
    shape: str
    mouth: str
    build: str
    finish: str
    use: str = "road"
    lanes: int = 2


SECTIONS = {
    "no-55": Profile("NO", 3.5, 4.6, "horseshoe", "rock", "bare rock", "rock", lanes=1),
    "no-85": Profile("NO", 6.5, 4.6, "horseshoe", "snow", "blasted", "spray"),
    "no-95": Profile("NO", 7, 4.6, "horseshoe", "visor", "blasted", "spray"),
    "no-105": Profile("NO", 8, 4.6, "horseshoe", "slanted", "blasted", "panels"),
    "no-13": Profile("NO", 10.5, 4.6, "horseshoe", "snow", "blasted", "panels", lanes=3),
    "no-path": Profile("NO", 3, 3, "horseshoe", "rock", "blasted", "spray", "path", 1),
    "jp-local": Profile("JP", 6.5, 4.5, "horseshoe", "keystone", "blasted", "paint"),
    "jp-express": Profile("JP", 7, 4.8, "round", "fluted", "bored", "panels"),
    "jp-three": Profile("JP", 10.5, 4.8, "round", "fluted", "bored", "tile", lanes=3),
    "us-city": Profile("US", 7.8, 4.3, "box", "deco", "immersed", "tile"),
    "us-interstate": Profile("US", 7.8, 4.9, "horseshoe", "ribs", "blasted", "panels"),
    "us-three": Profile("US", 11.7, 4.9, "box", "ribs", "cut and cover", "panels", lanes=3),
    "fr-route": Profile("FR", 7, 4.5, "horseshoe", "voussoirs", "stone", "stone"),
    "fr-city": Profile("FR", 6.5, 4.3, "box", "cornice", "cut and cover", "paint"),
    "fr-auto": Profile("FR", 7, 4.75, "horseshoe", "bell", "blasted", "panels"),
    "de-local": Profile("DE", 7, 4.7, "horseshoe", "battered", "blasted", "paint"),
    "de-motorway": Profile("DE", 7, 4.7, "round", "twin", "bored", "panels"),
    "au-city": Profile("AU", 7, 4.9, "round", "blade", "bored", "panels"),
    "au-three": Profile("AU", 10.5, 4.9, "box", "blade", "cut and cover", "tile", lanes=3),
    "gb-trunk": Profile("GB", 7.3, 5.03, "round", "steps", "bored", "tile"),
    "gb-brick": Profile("GB", 6.4, 4.3, "horseshoe", "brick", "brick", "brick"),
    "nl-immersed": Profile("NL", 7, 4.7, "box", "fascia", "immersed", "tile"),
    "nl-tram": Profile("NL", 7, 5.6, "box", "tram", "cut and cover", "tile"),
    "nl-cycle": Profile("NL", 4.8, 2.9, "box", "city", "cut and cover", "tile", "path"),
    "foot": Profile("DK", 2.6, 2.6, "box", "lintel", "cut and cover", "tile", "path", 1),
    "rail": Profile("IN", 5, 6.5, "horseshoe", "gable", "blasted", "spray", "rail", 1),
    "rail-double": Profile("IN", 10.3, 6.5, "horseshoe", "gable", "blasted", "panels", "rail"),
    "metro": Profile("JP", 4.4, 5.6, "round", "collar", "bored", "panels", "rail", 1),
    "wildlife": Profile("CA", 6, 2.5, "box", "animal", "cut and cover", "concrete", "animal", 1),
    "service": Profile("GB", 3.6, 4.2, "round", "collar", "bored", "panels", lanes=1),
    "alpine": Profile("CH", 7, 4.7, "box", "gallery", "cut and cover", "spray"),
    "mexico": Profile("MX", 6, 4.3, "horseshoe", "scallop", "stone", "paint"),
    "jp-city": Profile("JP", 7, 4.5, "box", "cornice", "cut and cover", "tile"),
    "jp-heavy": Profile("JP", 6.5, 4.8, "horseshoe", "visor", "blasted", "spray"),
    "fr-bypass": Profile("FR", 7, 4.3, "box", "ribs", "cut and cover", "panels"),
    "de-three": Profile("DE", 10.5, 4.7, "round", "fluted", "bored", "tile", lanes=3),
    "au-rural": Profile("AU", 7, 4.6, "horseshoe", "battered", "blasted", "spray"),
    "us-cut": Profile("US", 7.8, 4.9, "box", "blade", "cut and cover", "paint"),
    "nl-path": Profile("NL", 4, 2.5, "box", "city", "cut and cover", "tile", "path"),
    "standard": Profile("", 7, 4.7, "horseshoe", "bell", "bored", "lining"),
}

# Structural family for each additional country finish. Old portal names stay valid.
FAMILY = dict(snow="slanted", visor="bell", keystone="stone", fluted="bell", deco="slab",
              ribs="slab", voussoirs="stone", cornice="slab", battered="slanted", blade="bell",
              steps="stone", brick="stone", fascia="slab", tram="slab", lintel="city",
              gable="bell", collar="bell", scallop="stone")


def select(tags, country, old, use):
    if "tunnel:section" in tags:
        name = tags["tunnel:section"]
        if name not in SECTIONS:
            raise ValueError("This tunnel section is unknown.")
        return name
    if use == "rail":
        if tags.get("railway") == "subway":
            return "metro"
        return "rail-double" if str(tags.get("tracks")) == "2" else "rail"
    if use == "animal":
        return "wildlife"
    if use == "path":
        if old:
            return "foot"
        return {"NL": "nl-cycle", "DK": "nl-cycle", "NO": "no-path"}.get(country)
    if use != "road":
        return None
    if tags.get("railway") == "tram":
        return "nl-tram"
    if tags.get("tunnel") == "service":
        return "service"
    if tags.get("tunnel:construction") == "immersed":
        return "nl-immersed"
    if old:
        return "gb-brick" if country == "GB" else "fr-route"
    if str(tags.get("lanes")) == "3":
        return {"US": "us-three", "AU": "au-three", "JP": "jp-three",
                "DE": "de-three"}.get(country, "no-13")
    fast = tags.get("highway") in ("motorway", "trunk")
    if country == "NO":
        return "no-55" if str(tags.get("lanes")) == "1" else "no-105" if fast else "no-95"
    return dict(JP="jp-express" if fast else "jp-local", GB="gb-trunk", MX="mexico",
                US="us-interstate" if fast else "us-city", FR="fr-auto" if fast else "fr-city",
                DE="de-local", AU="au-city").get(country, "standard")


# Each row gives the source, then distances along the way in metres.
class Rule(NamedTuple):
    source: str
    start: int
    escape: int
    cross: int
    signs: int
    station: int
    hydrant: int
    layby: int
    vent: int
    control: int
    traffic: int
    bay_start: int
    signal_start: int
    sign_start: int


ROAD = Rule("2004/54/EC I, III", 500, 500, 500, 25, 150, 250, 1000, 1000, 3000, 2000, 1500, 1000, 500)
NORWAY = ROAD._replace(source="N500 (2020) B/E + EU", cross=250, station=125, layby=500, bay_start=500)
FRANCE = ROAD._replace(source="FR covered trenches §1.1 + EU", escape=200, cross=200)
RAIL = Rule("TSI 1303/2014 §4.2.1.5–6", 1000, 1000, 500, 50, 0, 0, 0, 0, 0, 0, 0, 0, 100)


class Plan(NamedTuple):
    source: str = ""
    exits: tuple = ()
    stations: tuple = ()
    hydrants: tuple = ()
    signs: tuple = ()
    bays: tuple = ()
    vent: str = ""
    controlled: bool = False
    signals: bool = False


def plan(c, tags, length):
    """Distances include the two open ends. Extra visual defaults are not mandates."""
    if c.use not in ("rail", "road"):
        return Plan()
    twin = len(c.centres) == 2
    rail = c.use == "rail"
    rule = (RAIL if rail else NORWAY if c.country == "NO" else
            FRANCE if c.country == "FR" and c.shape == "box" else ROAD)

    def inside(pitch):
        return tuple(np.linspace(0, length, math.ceil(length/pitch)+1)[1:-1])

    def portals(pitch):
        return (1.5, *inside(pitch), length-1.5)

    long = length > rule.start
    exits = inside(rule.cross if twin else rule.escape) if long else ()
    # Centre each pair of arrows in its own interval, away from door frames.
    # This keeps the maximum gap across an exit at or below the sign pitch.
    signs = []
    if length > rule.sign_start:
        for a,b in zip((0., *exits), (*exits, length)):
            count = math.ceil((b-a)/rule.signs)
            signs.extend(a+(np.arange(count)+.5)*(b-a)/count)
    if rail:
        return Plan(rule.source, exits, signs=tuple(signs))
    busy = float(tags.get("traffic:per_lane", 3000)) > rule.traffic
    two_way = not twin and tags.get("oneway") not in ("yes", "1", "-1")
    bays = ()
    if length > rule.bay_start and tags.get("shoulder") not in ("yes", "both"):
        if rule is NORWAY:
            bays = tuple(np.arange(250, length-30, rule.layby))
        elif two_way and busy:
            bays = inside(rule.layby)
    # A shorter urban bore can still have jets. Long two-way and low
    # boxes get an extraction duct. These are illustrative choices.
    mechanical = busy and length > rule.vent
    duct = c.crown < 5.5 or (two_way and length > rule.control)
    guessed = "duct" if mechanical and duct else "jet" if busy and length > 500 and not duct else ""
    vent = tags.get("tunnel:ventilation", guessed)
    if vent in ("no", "natural"):
        vent = ""
    if vent not in ("", "jet", "duct"):
        raise ValueError("Choose jet, duct or natural ventilation.")
    return Plan(rule.source, exits, portals(rule.station) if long else (),
                portals(rule.hydrant) if long else (), tuple(signs),
                bays, vent, busy and length > rule.control, length > rule.signal_start)
