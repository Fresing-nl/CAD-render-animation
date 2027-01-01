"""0863h. One editable weather report for a moment of the real sun.

MET ForecastJSON periods start at the instant, including the six-hour blocks further
ahead. Directions are compass bearings FROM. Only the sea measures from the bow.
The rain and snow scales are those of study 0636. No network or Blender here.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta

from . import sea, weather

BROKEN = "The forecast could not be read, so type the weather from a report."
OUTSIDE = "The forecast does not cover this time, so pick another time or type the weather."
NO_WAVES = "No waves for this place and time, so leave the sea as it is or type the waves."
CREDIT = "Based on data from MET Norway · api.met.no · CC BY 4.0 · https://creativecommons.org/licenses/by/4.0/"


class Invalid(ValueError):
    """One sentence for the page."""


@dataclass(frozen=True)
class Report:
    cloud: float = 25.0       # percent
    speed: float = 4.4        # m/s
    wind_from: float = 225.0
    rain: float = 0.0         # mm/h
    snow: float = 0.0         # cm/h
    sight: float = 40.0       # km
    waves: bool = False
    height: float = 1.0       # significant height in metres
    period: float = 5.5       # peak period in seconds
    wave_from: float = 270.0


def coordinates(lat, lon):
    # Real sun stores single precision. Recover its five decimal places before truncation.
    from decimal import Decimal, ROUND_DOWN
    return tuple(str(Decimal(f"{v:.5f}").quantize(Decimal("0.0001"), rounding=ROUND_DOWN)) for v in (lat, lon))


def can_fetch(when, now):
    return now.replace(minute=0, second=0, microsecond=0) <= when <= now + timedelta(days=9)


def _at(answer, when):
    rows = answer["properties"]["timeseries"]
    if not isinstance(rows, list) or not rows:
        raise Invalid(BROKEN)
    for row in reversed(rows):
        at = datetime.fromisoformat(row["time"])
        if at <= when:
            return at, row["data"]
    raise Invalid(OUTSIDE)


def _number(details, key, upper):
    value = details[key]
    if type(value) not in (int, float) or not 0 <= value <= upper:
        raise Invalid(BROKEN)
    return value


def forecast(when, air, ocean=None):
    """Read the block containing the requested UTC moment. Reject a gap or the final instant alone."""
    try:
        at, data = _at(air, when)
        d = data["instant"]["details"]
        hours = next((h for h in (1, 6, 12) if f"next_{h}_hours" in data), None)
        if hours is None or when >= at + timedelta(hours=hours):
            raise Invalid(OUTSIDE)
        block = data[f"next_{hours}_hours"]
        rate = _number(block["details"], "precipitation_amount", 2000) / hours
        code = block["summary"]["symbol_code"].lower()
        if not code:
            raise Invalid(BROKEN)
        frozen = 1 if "snow" in code else 0.5 if "sleet" in code else 0
        rain, snow = rate * (1 - frozen), rate * frozen * 0.7
        # The service gives fog cover, not a sight distance. These are rendering estimates.
        fog = "fog" in code or ("fog_area_fraction" in d and _number(d, "fog_area_fraction", 100) >= 50)
        sight = 0.3 if fog else 1 if snow else 2 if rain >= 7.6 else 10 if rain else 40
        note = f"{at:%d %b %Y %H:%M} UTC, {hours} h average precipitation. Sight is an estimate."
        if snow:
            note += " Snow depth per hour is estimated from water."
        waves = {}
        if ocean is not None:
            try:
                sea_at, water = _at(ocean, when)
                w = water["instant"]["details"]
                if when - sea_at >= timedelta(hours=1) or not w or w.get("sea_surface_wave_height") is None:
                    raise Invalid(NO_WAVES)
                hs = _number(w, "sea_surface_wave_height", 20)
                waves = dict(waves=True, height=hs, period=round(sea.tp_typical(hs), 1),
                             wave_from=_number(w, "sea_surface_wave_from_direction", 360))
                note += " Wave period is estimated from height."
            except (ValueError, KeyError, TypeError, AttributeError, OverflowError):
                # Oceanforecast is optional. Its limits or a damaged block cannot spoil good weather.
                note += " " + NO_WAVES
        return Report(_number(d, "cloud_area_fraction", 100), _number(d, "wind_speed", 150),
                      _number(d, "wind_from_direction", 360), rain, snow, sight, **waves), note
    except Invalid:
        raise
    except (ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError):
        raise Invalid(BROKEN) from None


def to_app(r, north, bow_az):
    """Return all changes in advance. No extra swell on top of a combined wave height."""
    rain = round(min(1, (r.rain / 20) ** 0.4), 3)
    snow = round(min(1, math.sqrt(r.snow / 4)), 3)
    wind = round(weather.ms_to_bft(r.speed), 1)
    sky = dict(clouds=r.cloud / 100, wind=wind, wind_ref="NORTH", wind_from=r.wind_from,
               visibility=round(r.sight * 1000), rain=rain, snow=snow,
               wet=min(1, 0.6 + 0.6 * rain) if rain else 0.4 if r.sight < 1 else 0.2 if snow else 0,
               low_clouds=round(r.cloud / 100 * min(1, 0.2 + r.rain / 5), 3),
               mist=0, lightning=0, hail=0, heat=0, snow_cover=0)
    if rain:
        sky["drop_size"] = round(0.5 + 3.5 * rain, 1)
    waves = {}
    if r.waves:
        relative = (r.wave_from - (north - bow_az) + 180) % 360 - 180
        waves = dict(hs=r.height, tp=r.period, from_deg=relative, beaufort=wind, swell_hs=0, swell2_hs=0)
    return sky, waves


def words(r):
    return dict(cloud="Overcast" if r.cloud >= 85 else "Cloudy" if r.cloud >= 50 else "Some cloud" if r.cloud >= 15 else "Clear",
                speed=weather.bft_name(weather.ms_to_bft(r.speed)),
                rain="Heavy rain" if r.rain >= 7.6 else "Rain" if r.rain >= 0.5 else "Drizzle" if r.rain else "No rain",
                snow="Heavy snow" if r.snow >= 4 else "Snow" if r.snow else "No snow",
                sight="Fog" if r.sight < 1 else "Mist" if r.sight < 5 else "Haze" if r.sight <= 10 else "Clear",
                height=sea.sea_state_name(sea.sea_state_code(r.height)),
                period="Long" if r.period >= 10 else "Short" if r.period < 5 else "Moderate")


def read(path):
    import json
    try:
        with path.open("rb") as stream:
            result = json.loads(stream.read((6 << 20) + 1))
        if not isinstance(result, dict):
            raise Invalid(BROKEN)
        return result
    except (OSError, ValueError, RecursionError):
        raise Invalid("The saved forecast could not be read, so type the weather instead.") from None


def write(path, record):
    """Replace only a complete file. The previous answer survives a failed write."""
    import json
    import uuid
    temp = path.with_suffix("." + uuid.uuid4().hex)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with temp.open("x", encoding="utf-8") as stream:
            json.dump(record, stream, allow_nan=False)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
