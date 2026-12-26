"""Study 0636 prototype: real weather for a place and a moment → the app's own Weather & time and sea settings.

Pure Python (``math``; ``sun.py`` beside it only when a moment and a place are given). No Blender, no network: the
caller fetches the numbers (or types them) and hands them over as one dict; ``to_app(obs)`` answers with the names and
values of the app's real settings. Nothing here invents a new setting.

**The app's settings this maps to** (read 10 Dec 2026, main):

- ``scene.fresing.weather`` – ``props.FRWeather`` (fresing_render/blender/props.py, line 4887 on): ``enabled``,
  ``preset``, ``hour``, ``use_date``, ``day``, ``latitude``, ``north``, ``clouds``, ``low_clouds``, ``visibility``,
  ``rain``, ``drop_size``, ``wet``, ``snow``, ``snow_cover``, ``wind`` (Beaufort), ``wind_from``, ``wind_ref``,
  ``lightning``, ``mist``, ``hail``, ``heat``. The same numbers without Blender: ``core/weather.State`` (line 68),
  the Beaufort table ``BEAUFORT_MS`` (line 31), the presets ``PRESETS`` (line 99).
- ``scene.fresing.sea`` – ``props.FRSea`` (props.py line 4815 on; the controls' list ``core/sea_types.CONTROLS``,
  line 147): ``hs``, ``tp``, ``beaufort``, ``from_deg``, ``swell_hs``, ``swell_tp``, ``swell_from``, ``current``,
  ``current_from``. Hs + Tp ↔ Beaufort ↔ sea state: ``core/sea.py`` ``wind_sea`` (line 819), ``beaufort_of`` (828),
  ``sea_state_code`` (845), the WMO table (806).
- ``scene.fresing.sea_state`` (props.py line 5935): CALM / ROUGH / WIND – the sea of ocean type "Custom".

**Directions.** The service gives compass bearings a thing comes *from*. The app's wind takes that as it is
(``wind_ref`` NORTH). The app's sea counts "from" seen from the vessel (0 on the bow, 90 from starboard:
``core/sea_types.py`` line 19) and a swell's "from" counted from the waves', so the waves need the vessel's heading:
the compass bearing its bow points to, which is ``north − bow_az`` in the app's own terms (``core/weather.py``:
``north`` = the scene azimuth of true north, ``bow_az`` = that of the bow; the defaults 90 and 180 give a bow
pointing west). A scene laid out by ``geo.Local`` (x east, y north) has ``north = 90 + Local.convergence``.

**The names of the service's fields** (``FIELDS``) are Open-Meteo's as remembered – the forecast API's ``hourly=``
names and the marine API's. They could **not** be checked live in this session: the hosts api.open-meteo.com,
archive-api.open-meteo.com and marine-api.open-meteo.com were refused by the session's network. Check them, the units
(wind in m/s needs ``wind_speed_unit=ms``; snowfall comes in cm), whether a wave "direction" is where the waves come
from, and which period ``wave_period`` is (mean or peak) before a build relies on them.
"""

from __future__ import annotations

import math

# ---- the service's fields ------------------------------------------------------------------------------------------
# obs key: (Open-Meteo parameter, which API, unit this module expects, where it goes in the app)
FIELDS = {
    "cloud_cover": ("cloud_cover", "forecast", "% of the sky", "weather.clouds"),
    "cloud_cover_low": ("cloud_cover_low", "forecast", "%", "weather.low_clouds, weather.clouds"),
    "cloud_cover_mid": ("cloud_cover_mid", "forecast", "%", "weather.clouds"),
    "cloud_cover_high": ("cloud_cover_high", "forecast", "%", "weather.clouds (thin: counts half)"),
    "wind_speed_10m": ("wind_speed_10m", "forecast", "m/s (ask with wind_speed_unit=ms; the default is km/h)",
                       "weather.wind (Beaufort), sea.beaufort"),
    "wind_direction_10m": ("wind_direction_10m", "forecast", "degrees, where it comes FROM", "weather.wind_from"),
    "wind_gusts": ("wind_gusts_10m", "forecast", "m/s", "no setting"),
    "temperature_2m": ("temperature_2m", "forecast", "°C", "weather.heat (hot days only)"),
    "precipitation": ("precipitation", "forecast", "mm in the hour (rain + showers + melted snow)", "weather.rain"),
    "rain": ("rain", "forecast", "mm in the hour", "weather.rain, weather.drop_size, weather.wet"),
    "showers": ("showers", "forecast", "mm in the hour", "weather.rain (added to rain)"),
    "snowfall": ("snowfall", "forecast", "cm of snow in the hour (7 cm of snow = 10 mm of water)", "weather.snow"),
    "snow_depth": ("snow_depth", "forecast", "m", "weather.snow_cover (1 = 10 cm and more)"),
    "visibility": ("visibility", "forecast", "m (the service stops at about 24 km)", "weather.visibility"),
    "relative_humidity": ("relative_humidity_2m", "forecast", "%", "weather.wet (dew at night)"),
    "is_day": ("is_day", "forecast", "1 day, 0 night", "weather.hour only when no moment is given"),
    "weather_code": ("weather_code", "forecast", "WMO code (95 thunderstorm, 96 / 99 with hail, 45 / 48 fog)",
                     "weather.lightning, weather.hail"),
    "precipitation_recent": ("precipitation (sum of the 3 hours before)", "forecast", "mm",
                             "weather.wet after the rain has stopped"),
    "wave_height": ("wave_height", "marine", "m, significant (Hs) of wind waves and swell together", "sea.hs"),
    "wave_period": ("wave_period", "marine", "s (taken as a mean period: x 1.2 = Tp)", "sea.tp"),
    "wave_peak_period": ("wind_wave_peak_period", "marine", "s", "sea.tp (used as it is)"),
    "wave_direction": ("wave_direction", "marine", "degrees, where they come FROM", "sea.from_deg"),
    "wind_wave_height": ("wind_wave_height", "marine", "m", "sea.hs when a swell is given too"),
    "swell_wave_height": ("swell_wave_height", "marine", "m", "sea.swell_hs"),
    "swell_wave_period": ("swell_wave_period", "marine", "s (mean: x 1.1 = the swell's peak)", "sea.swell_tp"),
    "swell_wave_peak_period": ("swell_wave_peak_period", "marine", "s", "sea.swell_tp (used as it is)"),
    "swell_wave_direction": ("swell_wave_direction", "marine", "degrees, where it comes FROM", "sea.swell_from"),
    "ocean_current_velocity": ("ocean_current_velocity", "marine", "m/s (the default is km/h)", "sea.current"),
    "ocean_current_direction": ("ocean_current_direction", "marine", "degrees it flows TOWARDS",
                                "sea.current_from"),
    # not from the service: the moment and the place, for the app's clock
    "when_utc": ("(the hour asked for)", "-", "datetime, UTC", "weather.hour, weather.day"),
    "latitude": ("(the place)", "-", "degrees north", "weather.latitude"),
    "longitude": ("(the place)", "-", "degrees east", "weather.hour"),
}

# ---- the app's own scales (copies; test_weather_map.py compares them with the app's files) -------------------------
BEAUFORT_MS = (0.0, 0.9, 2.4, 4.4, 6.7, 9.3, 12.3, 15.5, 18.9, 22.6, 26.4, 30.5, 34.0)    # core/weather.py line 31
RAIN_FULL = 20.0            # mm/h: rain 1 "a downpour, ~20 mm/h" (core/weather.State.rain)
SNOW_FULL = 4.0             # cm/h of snow: snow 1 "heavy snowfall"
SNOW_COVER_FULL = 0.10      # m: snow_cover 1 "is about 10 cm" (props.FRWeather.snow_cover)
CLEAR_VISIBILITY = 40000.0  # m: the app's clear air (props.FRWeather.visibility's default)
SERVICE_VISIBILITY_TOP = 24000.0    # m: the service reports no more than about 24.1 km (15 miles)
FOG_BELOW = 1000.0          # m: "below 1 km fog" (props.FRWeather.visibility)
VISIBILITY_RANGE = (50.0, 100000.0)
LATITUDE_RANGE = (-70.0, 70.0)      # props.FRWeather.latitude
HS_MAX, TP_RANGE = 20.0, (0.5, 25.0)                  # props.FRSea.hs / tp
SWELL_HS_MAX, SWELL_TP_RANGE = 8.0, (4.0, 25.0)       # props.FRSea.swell_hs / swell_tp
CURRENT_MAX = 3.0
PEAK_FROM_MEAN = 1.2        # Tp / mean period of a wind sea (JONSWAP, gamma 3.3: 1.20 for Tm01, 1.29 for Tz)
SWELL_PEAK_FROM_MEAN = 1.1  # a swell's spectrum is narrow: its peak lies nearer its mean
NIGHT_HOUR = 23.0           # the hour of the app's own "Night shift" preset


def ms_to_bft(ms: float) -> float:
    """Wind speed (m/s at 10 m) as a Beaufort force with a fraction – the app's own table and rule
    (``core/weather.ms_to_bft``)."""
    v = max(float(ms), 0.0)
    for i in range(12):
        lo, hi = BEAUFORT_MS[i], BEAUFORT_MS[i + 1]
        if v <= hi:
            return i + (v - lo) / (hi - lo)
    return 12.0


def _clamp(v: float, lo: float, hi: float) -> float:
    return min(max(float(v), lo), hi)


def _wrap180(a: float) -> float:
    w = (float(a) + 180.0) % 360.0 - 180.0
    return 180.0 if w == -180.0 else w


def _num(obs: dict, key: str):
    """A field as a number, or None when it is missing, None or not a number (services send null for 'no data')."""
    v = obs.get(key)
    if v is None:
        return None
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def rain_amount(mm_per_hour: float) -> float:
    """The app's Rain 0 … 1 for a rain rate: 0.1 drizzle (0.1 mm/h), 0.3 light rain (1 mm/h), 0.5 steady rain
    (3.5 mm/h), 1 a downpour (20 mm/h and more) – a power law through the words of the setting's tooltip."""
    r = max(float(mm_per_hour), 0.0)
    return round(min(1.0, (r / RAIN_FULL) ** 0.4), 3) if r > 0.0 else 0.0


def snow_amount(cm_per_hour: float) -> float:
    """The app's Snow 0 … 1 for a snowfall: 0.2 a few flakes (0.2 cm/h), 0.5 (1 cm/h), 1 heavy (4 cm/h and more)."""
    s = max(float(cm_per_hour), 0.0)
    return round(min(1.0, math.sqrt(s / SNOW_FULL)), 3) if s > 0.0 else 0.0


def cloud_amount(total, low, mid, high) -> float:
    """The app's Clouds 0 (blue sky) … 1 (overcast: soft light, no sun) from the cover in %.

    With the three layers: low and mid cloud hide the sun, thin high cloud (cirrus) half – laid over each other at
    random – and never more than the total. Without layers: the total.
    """
    if low is None and mid is None and high is None:
        return round(_clamp((total or 0.0) / 100.0, 0.0, 1.0), 3)
    lo, mi, hi = (_clamp((v or 0.0) / 100.0, 0.0, 1.0) for v in (low, mid, high))
    cover = 1.0 - (1.0 - lo) * (1.0 - mi) * (1.0 - 0.5 * hi)
    if total is not None:
        cover = min(cover, _clamp(total / 100.0, 0.0, 1.0))
    return round(cover, 3)


def low_cloud_amount(clouds: float, low, rain_mm: float) -> float:
    """The app's Low clouds 0 … 1 ("a low, dark cloud deck: grey and heavy"): the low layer's cover, half of it on a
    dry day and all of it from 4 mm/h of rain (the presets: 0.35 in drizzle, 0.8 in a storm). No layers given: a
    full cover counts as a third low."""
    part = (low / 100.0) if low is not None else (0.35 if clouds >= 0.8 else 0.0)
    heavy = 0.5 + 0.5 * min(1.0, max(rain_mm, 0.0) / 4.0)
    return round(_clamp(part * heavy, 0.0, 1.0), 3)


def nearest_preset(w: dict, night: bool) -> str:
    """The app's ready-made weather (``core/weather.PRESETS``) that looks most like these settings – for a picture or
    a name only: picking a preset in the app would overwrite the measured values."""
    if w.get("lightning", 0.0) > 0.0:
        return "THUNDERSTORM"
    if w.get("hail", 0.0) > 0.0:
        return "HAIL"
    if w.get("snow", 0.0) > 0.0 or w.get("snow_cover", 0.0) >= 0.3:
        return "SNOW_QUAY"
    if w.get("visibility", CLEAR_VISIBILITY) < FOG_BELOW:
        return "SEA_MIST"
    if w.get("wind", 0.0) >= 8.0 or (w.get("wind", 0.0) >= 7.0 and w.get("rain", 0.0) >= 0.5):
        return "STORM"
    if night:
        return "NIGHT_SHIFT"
    if w.get("clouds", 0.0) >= 0.7 or w.get("rain", 0.0) > 0.0:
        return "GREY_NORTH_SEA"
    if w.get("heat", 0.0) > 0.0:
        return "HOT_CALM"
    return "CLEAR_DAY"


def solar_clock(when_utc, latitude: float, longitude: float) -> tuple[float, int]:
    """(hour, day of the year) for the app's clock: **local sun time** (12:00 = the sun stands highest, as
    ``props.FRWeather.hour`` wants) of a UTC moment at a place. Needs ``sun.py``."""
    from datetime import timedelta

    import sun
    hour_angle, _dec = sun._hour_angle(when_utc, longitude)
    hour = (12.0 + hour_angle / 15.0) % 24.0
    mean = sun._utc(when_utc) + timedelta(hours=longitude / 15.0)             # local mean time
    mean_hour = mean.hour + mean.minute / 60.0 + mean.second / 3600.0
    shift = (hour - mean_hour + 12.0) % 24.0 - 12.0                           # the equation of time, ±17 minutes
    return round(hour, 4), (mean + timedelta(hours=shift)).timetuple().tm_yday


def to_app(obs: dict, north: float = 90.0, bow_az: float = 180.0) -> dict:
    """Weather numbers of a service → the app's settings.

    ``obs``: the fields of ``FIELDS`` that are known (missing or None = not known; nothing is guessed for them, the
    app keeps what it has). ``north``: the scene azimuth of true north (``scene.fresing.weather.north``; 90 = +y,
    the layout of ``geo.Local``). ``bow_az``: the scene azimuth the vessel's bow points to (the app reads it from the
    scene, ``surroundings.bow_az``; 180 = −x) – only the sea's directions use it.

    Returns a dict:

    - ``"weather"``: {setting: value} for ``scene.fresing.weather`` (``props.FRWeather``);
    - ``"sea"``: {setting: value} for ``scene.fresing.sea`` (``props.FRSea``) – empty when no wave was given;
    - ``"scene"``: {setting: value} for ``scene.fresing`` itself (``sea_state``);
    - ``"like"``: the app's preset this weather looks most like (a name for a picture; not to be applied);
    - ``"words"``: one line for the owner;
    - ``"notes"``: what was assumed, in plain words;
    - ``"no_setting"``: {what: why} – things in ``obs`` the app has no setting for.
    """
    weather: dict = {"enabled": True, "preset": "CUSTOM", "north": float(north)}
    sea: dict = {}
    scene: dict = {}
    notes: list = []
    none: dict = {}
    words: list = []

    # ---- the clock -------------------------------------------------------------------------------------------------
    is_day = _num(obs, "is_day")
    night = is_day is not None and is_day < 0.5
    when, lat, lon = obs.get("when_utc"), _num(obs, "latitude"), _num(obs, "longitude")
    if when is not None and lat is not None and lon is not None:
        hour, day = solar_clock(when, lat, lon)
        weather.update(use_date=True, hour=hour, day=day, latitude=round(_clamp(lat, *LATITUDE_RANGE), 2))
        if not LATITUDE_RANGE[0] <= lat <= LATITUDE_RANGE[1]:
            none["latitude"] = (f"the app's Latitude stops at 70°: {lat:.1f}° is set as "
                                f"{_clamp(lat, *LATITUDE_RANGE):.0f}°, so the sun stands a little too high or low")
        notes.append("the app's clock is local sun time (12:00 = the sun highest). Its own sun formula then puts "
                     "the sun within 1.3° of its real place (half the time within 0.35°; measured against sun.py, "
                     "5,000 moments 2020-2030 up to 70° latitude) – a real-place picture should take sun.py's")
    elif night:
        weather["hour"] = NIGHT_HOUR
        notes.append("no moment given: 'night' is set as 23:00, the hour of the app's Night shift preset")
    elif is_day is not None:
        none["is_day"] = "day or night follows from the app's clock (Time); without a moment the clock is left alone"

    # ---- clouds ----------------------------------------------------------------------------------------------------
    total, low, mid, high = (_num(obs, k) for k in ("cloud_cover", "cloud_cover_low", "cloud_cover_mid",
                                                    "cloud_cover_high"))
    rain_mm = _num(obs, "rain")
    showers = _num(obs, "showers")
    snow_cm = _num(obs, "snowfall")
    precip = _num(obs, "precipitation")
    if rain_mm is not None or showers is not None:
        rain_mm = (rain_mm or 0.0) + (showers or 0.0)
    elif precip is not None:
        rain_mm = max(precip - (snow_cm or 0.0) / 0.7, 0.0)          # 7 cm of snow = 10 mm of water
        if snow_cm:
            notes.append("rain = precipitation less the snow's water (7 cm of snow = 10 mm)")
    have_clouds = any(v is not None for v in (total, low, mid, high))
    if have_clouds:
        weather["clouds"] = cloud_amount(total, low, mid, high)
        weather["low_clouds"] = low_cloud_amount(weather["clouds"], low, rain_mm or 0.0)
        if high is not None and high >= 50.0 and weather["clouds"] < (total or 0.0) / 100.0 - 0.2:
            none["cloud_cover_high"] = ("thin high cloud (a milky sky, a halo round the sun) has no look of its "
                                        "own: it counts as half as much ordinary cloud")
        words.append("overcast" if weather["clouds"] >= 0.85 else "cloudy" if weather["clouds"] >= 0.5
                     else "some cloud" if weather["clouds"] >= 0.15 else "clear")

    # ---- rain, snow, hail, lightning -------------------------------------------------------------------------------
    code = _num(obs, "weather_code")
    if rain_mm is not None:
        weather["rain"] = rain_amount(rain_mm)
        if weather["rain"] > 0.0:
            weather["drop_size"] = round(_clamp(0.5 + 3.5 * weather["rain"], 0.5, 6.0), 1)   # as the presets pair them
            words.append("drizzle" if rain_mm < 0.5 else "rain" if rain_mm < 7.6 else "heavy rain")
    if snow_cm is not None:
        weather["snow"] = snow_amount(snow_cm)
        if weather["snow"] > 0.0:
            words.append("snow")
    depth = _num(obs, "snow_depth")
    if depth is not None:
        weather["snow_cover"] = round(_clamp(depth / SNOW_COVER_FULL, 0.0, 1.0), 3)
        if depth > SNOW_COVER_FULL:
            none["snow_depth"] = (f"the app's Snow layer is full at about 10 cm: {depth * 100:.0f} cm of snow looks "
                                  f"the same (no drifts, no deep snow round the machine)")
    if code is not None:
        code = int(code)
        weather["lightning"] = {95: 0.5, 96: 0.7, 99: 0.7}.get(code, 0.0)
        weather["hail"] = {96: 0.5, 99: 0.9}.get(code, 0.0)
        if weather["lightning"]:
            words.append("thunder")
        if code in (56, 57, 66, 67):
            none["weather_code"] = "freezing rain or drizzle (ice on the deck and the machine) has no look"

    # ---- how far one sees ------------------------------------------------------------------------------------------
    vis = _num(obs, "visibility")
    if vis is not None:
        if vis >= SERVICE_VISIBILITY_TOP:
            weather["visibility"] = CLEAR_VISIBILITY
            notes.append("visibility: the service stops at about 24 km, which is set as the app's clear air (40 km)")
        else:
            weather["visibility"] = round(_clamp(vis, *VISIBILITY_RANGE))
        weather["mist"] = 0.0
        if vis < FOG_BELOW:
            words.append("fog")
            notes.append("fog is set with Visibility (even fog as deep as the scene). 'Sea mist' (banks lying low on "
                         "the water) is a look the numbers cannot tell apart from it: add it by hand when wanted")

    # ---- wet -------------------------------------------------------------------------------------------------------
    recent = _num(obs, "precipitation_recent")
    humid = _num(obs, "relative_humidity")
    if weather.get("rain", 0.0) > 0.0:
        weather["wet"] = round(min(1.0, 0.6 + 0.6 * weather["rain"]), 3)      # presets: 0.7 in drizzle, 1 in a storm
    elif recent is not None and recent > 0.0:
        weather["wet"] = round(min(0.8, 0.3 + 0.5 * rain_amount(recent / 3.0)), 3)
        notes.append("wet after the rain: from the rain of the three hours before")
    elif vis is not None and vis < FOG_BELOW:
        weather["wet"] = 0.4                                                  # as the Sea mist preset
    elif humid is not None and humid >= 95.0 and (night or (weather.get("hour", 12.0) < 8.0)):
        weather["wet"] = 0.15                                                 # dew, as the Sunrise preset
    elif rain_mm is not None:
        weather["wet"] = 0.2 if weather.get("snow", 0.0) > 0.0 else 0.0
        if recent is None:
            notes.append("whether the ground is still wet from earlier rain needs the hours before "
                         "(precipitation_recent): the app has the setting (Wet), one moment's numbers do not say")

    # ---- wind ------------------------------------------------------------------------------------------------------
    speed = _num(obs, "wind_speed_10m")
    bft = None
    if speed is not None:
        bft = round(ms_to_bft(speed), 1)
        weather["wind"] = bft
        words.append(f"Bft {bft:.0f}")
    wdir = _num(obs, "wind_direction_10m")
    if wdir is not None:
        weather.update(wind_from=round(wdir % 360.0), wind_ref="NORTH")
        if speed is not None:
            words[-1] += f" from {wdir % 360.0:.0f}°"
    gusts = _num(obs, "wind_gusts")
    if gusts is not None and (speed is None or gusts > speed * 1.3 + 1.0):
        none["wind_gusts"] = (f"gusts ({gusts:.0f} m/s, Bft {ms_to_bft(gusts):.0f}): the app's wind is one steady "
                              f"strength – flags, rain and spray do not gust")

    # ---- warm and cold ---------------------------------------------------------------------------------------------
    temp = _num(obs, "temperature_2m")
    if temp is not None:
        sunny = not night and weather.get("clouds", 0.0) < 0.5 and weather.get("rain", 0.0) == 0.0
        calm = speed is None or speed < 5.0
        weather["heat"] = round(_clamp((temp - 27.0) / 8.0, 0.0, 1.0), 2) if (sunny and calm) else 0.0
        if temp <= 0.0:
            none["temperature_2m"] = (f"{temp:.0f} °C: frost, ice on the deck and breath in the air have no look "
                                      f"(the app only has Heat for hot days; snow lies as Snow layer)")

    # ---- the sea ---------------------------------------------------------------------------------------------------
    heading = (float(north) - float(bow_az)) % 360.0       # compass bearing of the bow
    hs = _num(obs, "wave_height")
    wind_hs = _num(obs, "wind_wave_height")
    swell_hs = _num(obs, "swell_wave_height")
    wave_dir = _num(obs, "wave_direction")
    if hs is not None or wind_hs is not None:
        if swell_hs is not None and swell_hs > 0.0:
            own = wind_hs if wind_hs is not None else math.sqrt(max(hs * hs - swell_hs * swell_hs, 0.0))
            swell_tp = _num(obs, "swell_wave_peak_period")
            if swell_tp is None and _num(obs, "swell_wave_period") is not None:
                swell_tp = _num(obs, "swell_wave_period") * SWELL_PEAK_FROM_MEAN
            sea["swell_hs"] = round(_clamp(swell_hs, 0.0, SWELL_HS_MAX), 2)
            if swell_hs > SWELL_HS_MAX:
                none["swell_wave_height"] = f"the app's Swell stops at 8 m ({swell_hs:.1f} m given)"
            if swell_tp is not None:
                sea["swell_tp"] = round(_clamp(swell_tp, *SWELL_TP_RANGE), 1)
            sdir = _num(obs, "swell_wave_direction")
            if sdir is not None and wave_dir is not None:
                sea["swell_from"] = round(_wrap180(sdir - wave_dir))      # counted from the waves' own direction
        else:
            own = wind_hs if wind_hs is not None else hs
            if swell_hs is not None:
                sea["swell_hs"] = 0.0
        sea["hs"] = round(_clamp(own, 0.0, HS_MAX), 2)
        tp = _num(obs, "wave_peak_period")
        if tp is None and _num(obs, "wave_period") is not None:
            tp = _num(obs, "wave_period") * PEAK_FROM_MEAN
            notes.append("Tp = 1.2 x the service's wave period (taken as a mean period)")
        if tp is None:
            tp = 4.5 * math.sqrt(max(own, 0.0))                           # core/sea.tp_typical
            notes.append("no wave period given: Tp = 4.5 x sqrt(Hs), the app's own usual period")
        sea["tp"] = round(_clamp(tp, *TP_RANGE), 1)
        if wave_dir is not None:
            sea["from_deg"] = round(_wrap180(wave_dir - heading))
            notes.append(f"waves from compass {wave_dir % 360.0:.0f}° are 'from {sea['from_deg']:.0f}°' seen from a "
                         f"bow that points to compass {heading:.0f}° (north {north:g}, bow_az {bow_az:g})")
        if bft is not None:
            sea["beaufort"] = bft
            notes.append("sea.beaufort (the white caps and the spray) is the measured wind. Set hs, tp and beaufort "
                         "together as stored values (blender/sea_settings.set_values): typing Hs in the panel sets "
                         "'How rough' to the wind that would raise such a sea, and moving 'How rough' works Hs and Tp "
                         "out again from the wind")
        notes.append("the sea's numbers are drawn only with an ocean type other than Custom (scene.fresing.sea.type)")
        total_hs = math.sqrt(sea["hs"] ** 2 + sea.get("swell_hs", 0.0) ** 2)
        words.append(f"Hs {total_hs:.1f} m, Tp {sea['tp']:.0f} s")
    elif bft is not None:
        scene["sea_state"] = "WIND"
        notes.append("no waves given: with ocean type Custom the sea follows Weather & time's wind (sea_state "
                     "'From the wind'); with any other type set sea.beaufort and the app works Hs and Tp out for "
                     "its fetch")
    cur, cur_dir = _num(obs, "ocean_current_velocity"), _num(obs, "ocean_current_direction")
    if cur is not None:
        sea["current"] = round(_clamp(cur, 0.0, CURRENT_MAX), 2)
        if cur_dir is not None:
            sea["current_from"] = round(_wrap180(cur_dir + 180.0 - heading))  # the service says where it flows TO
    if humid is not None and "wet" not in weather:
        none["relative_humidity"] = "humidity has no setting (only dew at night is guessed from it)"

    unknown = sorted(k for k in obs if k not in FIELDS)
    if unknown:
        none["unknown fields"] = "not read: " + ", ".join(unknown)
    return {"weather": weather, "sea": sea, "scene": scene, "like": nearest_preset(weather, night),
            "words": ", ".join(words), "notes": notes, "no_setting": none}


# what the app has no setting for at all, whatever the numbers – for the study's report
NO_SETTING = {
    "gusts": "the wind is one steady strength (flags, rain slant, spray); no gusts",
    "cold": "frost, ice on the deck and the machine, breath: nothing below 0 °C shows (only falling snow and the "
            "snow layer)",
    "deep snow": "the snow layer is full at about 10 cm; no drifts, no ploughed heaps",
    "high thin cloud": "one Clouds and one Low clouds control: no cirrus veil, no halo",
    "freezing rain": "rain is rain: no glaze of ice",
    "cloud base and type": "no cloud height, no showers against steady rain (towers against a grey sheet)",
    "white caps by the real wind": "the white caps follow the sea's own Beaufort, which typing Hs sets: a long "
                                   "swell in little wind needs the values set together (see the notes)",
    "time zone": "the app's clock is local sun time; a clock time needs the place's longitude (solar_clock)",
    "sun beyond 70° latitude": "Latitude stops at ±70°",
    "tide / water level": "the service's sea level height has no setting (the waterline is the model's)",
}
