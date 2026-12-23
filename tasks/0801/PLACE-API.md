# A real place in numbers – for R2, R4, R5, R7 (and R9)

`fresing_render/core/geo.py` and `core/sun.py`. No Blender, no network, nothing stored. Angles in **degrees**, lengths
in **metres**, moments in **UTC**. Latitude always comes before longitude; north and east are positive.

## Axes

The picked centre is the scene's origin. **+x = east, +y = true north, +z = up.** Exactly true north at the centre and
on its meridian; 10 km east of it +y is turned 0.11° clockwise at 52° N (`Local.convergence`).

## Where on earth (`geo`)

| Call | Gives |
| --- | --- |
| `read_place(text)` | `Reading`: `status` "ok" (`lat`, `lon`, `zoom` or None) · "ask" (`choices` = two (lat, lon), `message` = the question) · "no" (`message` = why, and what to type) |
| `in_words(lat, lon)` | "53.5373 N 9.918 E" – reads back without a question |
| `Local(lat0, lon0)` | the projection; keep one per place |
| `.xy(lat, lon)` → (x, y) · `.ll(x, y)` → (lat, lon) | numbers or arrays, both ways |
| `.convergence(lat, lon)` · `.scale(x)` | how far +y is off true north there · how much a length is stretched |
| `box_around(lat, lon, width_m, height_m)` | (west, south, east, north) in degrees; across the date line west > east |
| `box_size(west, south, east, north)` | (width m, height m, km²) |
| `tile_of`, `tile_pixel_ll`, `tile_metres_per_pixel` | web-map tiles (to 85.05° north and south) |
| `metres_per_degree(lat)` | (per degree of latitude, of longitude) |

- **User text goes through `read_place`, never `parse_place`.** Two bare numbers such as "53.5373, 9.9180" fit both
  ways round: show `message` and let the user pick one of `choices`. `parse_place` takes the latitude first without
  asking; it is only for text a program wrote in that order.
- **R9's Copy bar should write letters** ("53.5373 N 9.9180 E"), then the app never has to ask.
- Read: links of OpenStreetMap, Google Maps, Bing, Apple, `geo:` – a pin or a searched place before the view (task
  0834g); decimal degrees, degrees and minutes, degrees-minutes-seconds with N S E W (Z = Dutch south), also in
  brackets or with a "/" between; `lat … lon …`; decimal commas when they are clear.
- Refused, in plain words: short links (they hold no numbers), names, "53,53", 60 minutes and more, numbers off the
  earth, a first number that can only be a longitude.
- Asked as well as two bare numbers: the letter "O" (east in German, west in French).
- ValueError: a centre off the earth; an area without a size or reaching a pole.
- `flat` is the quick formula, kept only to show its error (12 m at 10 km). Do not place anything with it.

## The sun (`sun`)

| Call | Gives |
| --- | --- |
| `to_utc(clock, offset_hours, summer="", second=False)` | the moment of a clock time at the place |
| `position(when_utc, lat, lon, height_m=0, refraction=True)` | (azimuth, elevation): azimuth clockwise from true north |
| `rise_set(day, lat, lon)` | (sunrise, noon, sunset); None where the sun does not rise or set |
| `blender_sun(azimuth, elevation, north_offset_deg=0)` | unit vector towards the sun in the scene |

- `offset_hours` is the zone's **winter** time (Amsterdam 1, New York -5). `summer`: "" · "eu" (from 1996) · "us"
  (from 2007) · "au" (from 2008). **The app does not know a place's time zone**: R7 asks for it. Blender on Windows
  has no time zone tables, so never use `zoneinfo` names in the app.
- ValueError: the hour the clock skips in spring; a rule before its first year. The hour that comes twice in autumn is
  the first one unless `second=True`.
- A `datetime` without a zone given to `position` is taken as UTC.
- `refraction=False` to aim a lamp when the sun is below the horizon.
- The app's Weather & time counts **solar** time and has its own simple sun (`core/weather.py`): give it `north = 90 +
  Local.convergence(…)`, and the direction from here. (elevation, bearing) there, (azimuth, elevation) here.
- Good for 1800–2150.

## Measured (22 Dec 2026, web machine)

- Projection against pyproj 3.8.0, 60 km round nine centres with both poles: 0.00001 mm there, 0.003 mm back.
- Sun against the full NREL method (pvlib 0.16.2), 2,000 moments 1950–2100: at most 0.0015°.
- The tests read stored values (`tests/data/place/`, written by `tasks/0801/make_reference.py`).
