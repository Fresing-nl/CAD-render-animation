"""Country defaults for made places (1020d). Plain data, never a direction to replace map facts.

See tasks/1020/REGION-API.md. The year is the house's construction year.
"""
from __future__ import annotations

import json
import math
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path

from . import plant_regions, rail_types, real_tables

_FOLDER = Path(__file__).with_name("place_regions")
_CODES = frozenset(p.stem for p in _FOLDER.glob("*.json")) - {"default"}

# Guesses. Use a bordering country when available, else a regional or
# overseas stand-in with similar street conventions. Antarctica stays plain.
_NEIGHBOURS = {
    "BE": "LU",
    "DE": "AT CH CZ LI",
    "FR": "MC DZ BF BJ CF CG CI CM GA GN GQ ML MR NE SN TD TG CD DJ MG KM RE YT",
    "ES": "AD MA EH GI",
    "PT": "CV GW ST AO MZ",
    "IT": "SM VA SI HR MT TN AL BA BG CY EG GR IL IQ JO LB LY ME MK PS RS SY TR SA AE BH KW OM QA YE SD SS",
    "PL": "SK UA BY LT LV HU RO MD AM AZ GE KZ KG TJ TM UZ AF IR XK",
    "SE": "FI EE AX",
    "NO": "IS SJ BV",
    "DK": "FO GL",
    "GB": "IM GG JE IN BD BT LK MV NP PK IO BW GH KE LS MW MU NA NG SH SC SL SZ TZ UG ZA ZM ZW GM LR ET ER SO BI RW",
    "US": ("CA MX BS CU PR VI AG AI AR AW BB BL BM BO BQ BR BZ CL CO CR CW DM DO EC FK GD GF GP GS GT GY HN HT "
           "JM KN KY LC MF MQ MS NI PA PE PM PY SR SV SX TC TT UY VC VE VG AS GU MP UM"),
    "JP": "KR KP TW RU CN HK MN MO PH",
    "AU": "NZ PG ID TL NC BN CC CK CX FJ FM HM KH KI LA MH MM MY NF NR NU PF PN PW SB SG TH TK TO TV VN VU WF WS TF",
}
# Driving side is a separate guess for borrowed profiles. A nearby country
# can drive on the opposite side (South Korea and Japan, for instance).
_LEFT = frozenset((
    "AG AI BB BD BM BN BS BT BW CC CK CX CY DM FJ FK GD GG GY HK ID IM IN IO JE JM KE KI KN KY LC LK LS "
    "MO MS MT MU MV MW MY MZ NA NF NP NR NU NZ PG PK PN SB SC SG SH SR SZ TC TH TK TL TO TT TV TZ UG VC VG VI "
    "WS ZA ZM ZW"
).split())
_BORROW = {other: code for code, others in _NEIGHBOURS.items() for other in others.split()}


@lru_cache(maxsize=None)
def _table(profile):
    return json.loads((_FOLDER / (profile + ".json")).read_text(encoding="utf-8"))


def _profile(code, profile, year):
    table = _table(profile)
    # Copy nested data too. A street maker may change its own choices.
    fields = {k: v for k, v in table.items() if k not in ("houses", "outlines")}
    row = {key: item["value"] for key, item in fields.items()}
    row["markings"] = row["markings"].copy()
    sources = {key: item["source"] for key, item in fields.items()}
    kinds = dict(rail_types.COUNTRIES[row["rail_country"]].types)
    sources["rail_kinds"] = "rail_types.COUNTRIES"
    if "main_track" in row:
        kinds["main"] = row.pop("main_track")
        sources.pop("main_track")
    row["rail_kinds"] = kinds
    sources["rail_kinds"] = "rail_types.COUNTRIES and rail_types.TYPES"

    periods = table["houses"]
    row["houses"] = [period.copy() for period in periods]
    if year is not None:
        if type(year) is not int or not 1 <= year <= 9999:
            raise ValueError("Give a house year from 1 to 9999")
        period = next(p for p in periods if p["first"] <= year <= p["last"])
        row["fence"] = period["fence"]
        sources["fence"] = period["fence_source"]
        row["house_style"] = period["style"]
        row["wanted"] = period["wanted"]
        sources["house_style"] = sources["wanted"] = period["source"]

    if profile == "default":
        why = f"No profile or neighbour for {code or 'this site'}. Using plain defaults."
    elif code != profile:
        why = (f"No profile for {code}. Borrowing {profile} as a stand-in." if code else
               f"Outside the country outlines. Borrowing from the nearest neighbour {profile}.")
    else:
        why = f"Usual choices for {code}."
    sources["profile"] = "guess" if profile != code else "place_regions/" + profile + ".json"
    row.update(country=code, profile=profile, confidence="guess", why=why, sources=sources)
    return row


def for_country(country: str, year: int | None = None) -> dict:
    """An ISO alpha-2 code, or blank for plain. No location means the plants are a guess too."""
    code = (country or "").strip().upper()
    if code == "UK":
        code = "GB"
    profile = code if code in _CODES else _BORROW.get(code, "default")
    row = _profile(code, profile, year)
    row["sources"]["country"] = "given" if code else "guess"
    if profile != code and profile != "default":
        row["driving_side"] = "left" if code in _LEFT else "right"
        row["sources"]["driving_side"] = "guess"
    return row


@lru_cache(maxsize=1)
def _outlines():
    # Keep 0863's shared borders. Portugal before the wider Iberian outline.
    rings = [(code, ring) for code, ring in real_tables.COUNTRY_OUTLINES.items() if code in _CODES]
    for code in sorted(_CODES, key=lambda c: (c == "ES", c)):
        for ring in _table(code).get("outlines", {}).get("value", ()):
            rings.append((code, ring))
    return rings


def _locate(lat, lon):
    """Country guess, nearest profile. Distance to the segments in local degrees."""
    scale = math.cos(math.radians(lat))
    nearest = math.inf
    neighbour = ""
    for code, ring in _outlines():
        inside = False
        for (a, b), (c, d) in zip(ring, ring[1:] + ring[:1]):
            if (a > lat) != (c > lat) and lon < b + (lat - a) * (d - b) / (c - a):
                inside = not inside
            x, y = lat - a, ((lon - b + 180) % 360 - 180) * scale
            u, v = c - a, (d - b) * scale
            t = min(1., max(0., (x*u + y*v) / (u*u + v*v)))
            distance = (x - t*u)**2 + (y - t*v)**2
            if distance < nearest:
                neighbour, nearest = code, distance
        if inside:
            return code, code
    return "", neighbour


def region_at(lat, lon, country: str | None = None, year: int | None = None) -> dict:
    """Defaults at latitude and longitude in degrees. A supplied country wins over rough outlines."""
    plants = plant_regions.region_at(lat, lon)  # also checks the coordinates
    lat, lon = float(lat), (float(lon) + 180) % 360 - 180
    # Guess: keep nearby ports, but do not assign roads to open ocean or ice.
    if country and country.strip():
        row = for_country(country, year)
    elif plants.land_km > 25 or plants.region == "ice":
        row = for_country("", year)
    else:
        code, profile = _locate(lat, lon)
        row = _profile(code, profile, year)
        row["sources"]["country"] = "guess"
    row["plant_region"] = plants.region
    row["sources"]["plant_region"] = "plant_regions.region_at"
    return row


def for_place(place, country: str | None = None, year: int | None = None) -> dict:
    """Read only the centre of a real_place.Place."""
    return region_at(place.lat, place.lon, country, year)


def rail_defaults(lat, lon, country):
    """Rail maker id and usual main-line gauge (mm). A blank override means plain."""
    if country is not None:
        # Keep the railway maker's strict country ids, including plain ("").
        if not isinstance(country, str) or country not in _CODES and country not in _BORROW:
            rail_types.need(rail_types.COUNTRIES, country, "country")
        row = for_country(country)
    elif lat is not None and lon is not None:
        row = region_at(lat, lon)
    else:
        row = for_country("")
    track = rail_types.TYPES[row["rail_kinds"]["main"]]
    return row["rail_country"], round(track.gauge * 1000)


@contextmanager
def road_defaults(pl, country, notes):
    """Keep the regional profile separate from the five supported junction looks."""
    from . import road_look, roads

    row = for_place(pl) if country is None else for_country(country)
    code = row["country"] or row["profile"]
    if code == "default":
        code = ""
    pl.raw.country = code
    look = code if code in road_look.COUNTRIES else ""
    tags = {th.id: th.tags for th in pl.raw.map.of("road")} if pl.raw.map else {}
    ids = {f.piece: f.thing for f in pl.facts if f.what == "width"}
    marks = row["markings"]
    streets = roads.roads(pl.terrain)
    if code and streets:
        notes.append(f"Road defaults for {code} (a guess where the map is silent) include "
                     f"{row['driving_side']}-hand traffic, {marks['centre']} lines and {marks['give_way']} for give way.")
    for road in streets:
        tag = tags.get(ids.get(road.id), {})
        side = tag.get("driving_side")
        lines = tag.get("markings")
        if lines not in roads.MARKINGS:
            lines = {"no": "none", "yes": "centre"}.get(tag.get("lane_markings"))
        drive = side if side in ("left", "right") else row["driving_side"]
        road._place_defaults = drive, marks["centre"], lines
    try:
        yield look
    finally:
        for road in streets:
            vars(road).pop("_place_defaults", None)
