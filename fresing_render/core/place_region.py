"""Country defaults for made places (1020d). Plain data, never a direction to replace map facts.

See tasks/1020/REGION-API.md. The year is the house's construction year.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from . import rail_types

_FOLDER = Path(__file__).with_name("place_regions")
_CODES = frozenset(p.stem for p in _FOLDER.glob("*.json")) - {"default"}

# Guesses for the closest available neighbour, including across water. Direct
# profiles always win. On ties prefer similar streets and the same driving side.
_NEIGHBOURS = {
    "BE": "LU",
    "DE": "AT CH CZ LI",
    "FR": "MC",
    "ES": "AD MA",
    "IT": "SM VA SI HR MT TN",
    "PL": "SK UA BY LT LV HU RO MD",
    "SE": "FI EE",
    "NO": "IS SJ",
    "DK": "FO GL",
    "GB": "IM GG JE",
    "US": "CA MX BS CU PR VI",
    "JP": "KR KP TW RU",
    "AU": "NZ PG ID TL NC",
}
_BORROW = {other: code for code, others in _NEIGHBOURS.items() for other in others.split()}


@lru_cache(maxsize=None)
def _table(profile):
    return json.loads((_FOLDER / (profile + ".json")).read_text(encoding="utf-8"))


def _profile(code, profile, year):
    table = _table(profile)
    # Copy nested data too. A street maker may change its own choices.
    row = {key: item["value"] for key, item in table.items() if key != "houses"}
    row["markings"] = row["markings"].copy()
    sources = {key: item["source"] for key, item in table.items() if key != "houses"}
    kinds = dict(rail_types.COUNTRIES[row["rail_country"]].types)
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
        row["house_style"] = period["style"]
        row["wanted"] = period["wanted"]
        sources["house_style"] = sources["wanted"] = period["source"]

    if profile == "default":
        why = f"No profile or neighbour for {code or 'this site'}. Using plain defaults."
    elif code != profile:
        why = f"No profile for {code or 'this site'}. Borrowing from neighbour {profile}."
    else:
        why = f"Usual choices for {code}."
    row.update(country=code, profile=profile, confidence="guess", why=why, sources=sources)
    return row


def for_country(country: str, year: int | None = None) -> dict:
    """An ISO alpha-2 code, or blank for plain. No location means the plants are a guess too."""
    code = country.strip().upper()
    if code == "UK":
        code = "GB"
    profile = code if code in _CODES else _BORROW.get(code, "default")
    return _profile(code, profile, year)
