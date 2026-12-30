# 1020d – Country defaults for a place

Pure Python in `fresing_render.core.place_region`. Offline. All 16 country files and
`default.json` live in `core/place_regions/`. Nothing is added to a scene or a project.

```python
from fresing_render.core import place_region

street = place_region.for_country("GB")
assert street["driving_side"] == "left"
assert street["markings"]["give_way"] == "double"

land = place_region.for_country("NZ")
assert land["country"] == "NZ" and land["profile"] == "AU"

house = place_region.region_at(52.22, 5.42, year=1934)
assert house["house_style"] == "nl_thirties"
# For a real_place.Place use place_region.for_place(pl, country="NL", year=1934).
```

## Choosing a table

- `for_country(country, year=None)` accepts an ISO two-letter code, case insensitive.
  UK means GB. Blank or unknown codes and Antarctica give the plain table.
  Other countries borrow a table. The `_NEIGHBOURS` groups are guesses, first by
  border, then by region or similar street conventions where no adjacent profile
  exists. A borrowed table may be a distant approximation. The driving side is
  guessed separately so borrowing Japan's table for Korea keeps right-hand traffic.
- `region_at(lat, lon, country=None, year=None)` takes degrees, latitude first.
  `for_place(place, country=None, year=None)` reads only `place.lat` and `place.lon`.
  Give the country when known. Otherwise 0863's six rough country outlines and
  the additional guessed rings in the JSON files give a first choice. They share
  some edges and can miss islands or cross borders. They are unsuitable for
  deciding jurisdiction. Outside them, `country` stays empty and the closest
  outline in local latitude and longitude scaled for latitude supplies `profile`.
  For ice and sea more than 25 km from land the profile is plain (cutoff guessed).
  Coordinates always select the local 0818 plant region, even with a country override.
- `country` is the input or inferred code. `profile` names the table used.
  `why` explains any substitution. `sources` records each choice, including
  whether the country was given or guessed. A reference to a core table means
  the value comes from that table, with its own limits. `confidence` is always
  `guess`. A country default never establishes a map fact. Use the map first,
  and keep the user's edits and deletions. Calls return fresh ordinary data.
- `year` is the building year, an integer from 1 to 9999. The streets describe
  present-day surroundings. Without a year the caller gets all the house
  periods and a typical fence, with no arbitrary house year chosen.

## What to read

| Keys | Meaning |
| --- | --- |
| `driving_side`, `markings`, `sign_family` | Road traffic left or right, centre colour and give-way pattern, local family of signs. Only pass existing IDs to `road_look`. |
| `lamp`, `pole`, `overhead_power` | Street light form, local distribution pole material and whether to expect overhead distribution. A tagged wire wins. |
| `kerb`, `paving`, `fence`, `hedge` | Kerb type, footway surface, 1018 plot boundary and typical hedge plant. |
| `bin`, `bus_stop` | Typical waste collection and bus stop forms. |
| `plant_region` | Pass to `plant_regions.mix` or `pick`. Empty on open sea. With only a country the region is a guess. |
| `rail_country`, `rail_kinds` | Valid 0904 country key (empty means plain) and track IDs by use. For conventional main lines IE, ES/PT and JP use the 1600, 1668 and 1067 mm kinds respectively. A known gauge wins. Road driving side says nothing about train direction. |
| `houses` | Inclusive first and last years, 1018a style ID, wanted description, fence and sources per period. |
| `house_style`, `wanted` | With a year, use this style and the dated `fence`. Missing styles use `plain` and name the gap in `wanted`. Only the style ID goes to 1018. Its own limits on a fixed year still apply. |

1020b reads driving side and give-way pattern. 1020c uses the profile code
for its crop rules. Other descriptive words are choices for matching available
pieces. Skip missing pieces. Never construct an asset ID from these words.

## Wanted

Sizes below are guesses for planning, in metres. No new shapes or looks here.

| Missing coverage | Size | Use |
| --- | --- | --- |
| Named styles in each country's `houses[].wanted` | Terrace frontage 5–7, detached 8–12, flats 12–24 | Replace the plain house for the indicated years. The three specific styles follow 1018a's exact dates. |
| Local sign faces beyond the five 0629 junction families | Face 0.6–0.9 across | Approach signs in the indicated family. |
| Regional lamp arms and distribution poles | Light 5–10 high, pole 8–12 high | Street variants where only the common lamp or pole exists. |
| Local stop flags, cases and shelters | Flag 0.4 wide, shelter 3 × 1.5 | Match the bus stop where the map gives a stop. |
| Local carts, communal containers and collection cages | Cart 0.6 wide, shared unit 1.5–2 wide | Match the collection system at the kerb. |
| Additional 0904 country rows for DK, NO, SE, IE, ES, PT, IT, PL, JP and AU | One row per country with eight track uses | Replace the plain rail choices and retain local gauge distinctions. |
