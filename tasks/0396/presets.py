"""Study 0396: the proposed ocean types (presets) and the sea-state tables, in numbers. Throw-away; no Blender.

    ~/venv/bin/python tasks/0396/presets.py        -> results/presets.json

A type sets the wind sea (from a wind + fetch, as the app's sea does today, or typed), its swells, the depth, the
water's look and a weather / light preset of task 0109 to pair with it. Every type is a ``sea2.Spec``.
"""
from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402
import sea2 as S  # noqa: E402

# colours (linear RGB): deep = the water seen from above (today's core.sea.DEEP = North Sea), scatter = light through
# a crest, under = the water's own colour under water (core.sea.UNDERWATER)
LOOKS = {
    "north_sea": dict(deep=(0.0045, 0.020, 0.028), scatter=(0.016, 0.085, 0.075), under=(0.028, 0.115, 0.125)),
    "atlantic": dict(deep=(0.0025, 0.012, 0.035), scatter=(0.010, 0.070, 0.110), under=(0.015, 0.080, 0.150)),
    "baltic": dict(deep=(0.0060, 0.020, 0.018), scatter=(0.020, 0.070, 0.045), under=(0.040, 0.100, 0.070)),
    "harbour": dict(deep=(0.0070, 0.018, 0.016), scatter=(0.020, 0.055, 0.040), under=(0.050, 0.080, 0.060)),
    "fjord": dict(deep=(0.0020, 0.010, 0.018), scatter=(0.008, 0.050, 0.060), under=(0.010, 0.060, 0.090)),
    "tropical": dict(deep=(0.0040, 0.035, 0.060), scatter=(0.020, 0.200, 0.190), under=(0.030, 0.250, 0.260)),
    "storm": dict(deep=(0.0050, 0.016, 0.020), scatter=(0.020, 0.070, 0.065), under=(0.030, 0.090, 0.095)),
    "lake": dict(deep=(0.0060, 0.016, 0.010), scatter=(0.025, 0.060, 0.030), under=(0.050, 0.075, 0.035)),
    "river": dict(deep=(0.0100, 0.016, 0.010), scatter=(0.040, 0.050, 0.025), under=(0.080, 0.070, 0.035)),
}

# id: (title, for whom / what for, wind Bft, fetch m (None = fully developed), swells, depth m, current (m/s, deg),
#      spread, look, clarity m, foam x, weather presets of task 0109 it pairs with, overrides of the wind sea)
TYPES = {
    "NORTH_SEA": ("North Sea", "Offshore wind and cable lay in the southern / central North Sea: a short, steep, grey-green "
                  "wind sea with a little old swell from the north-west", 5, 150_000,
                  [S.Swell(0.6, 9.0, -60.0, 40)], 35.0, (0.6, 30.0), 10, "north_sea", 7.0, 1.0,
                  ("GREY_NORTH_SEA", "CLEAR_DAY"), {"chop": 0.5}),
    "ATLANTIC": ("Atlantic swell", "West of Scotland / Ireland, Bay of Biscay, the Celtic Sea floating-wind sites: a long "
                 "ocean swell under a moderate wind sea", 4, 200_000,
                 [S.Swell(2.5, 13.0, 20.0, 60), S.Swell(0.8, 9.5, -50.0, 35)], 120.0, (0.0, 0.0), 10, "atlantic",
                 18.0, 1.0, ("CLEAR_DAY", "SUNSET"), {"chop": 0.4}),
    "BALTIC": ("Baltic", "Baltic and other enclosed seas: short, steep, choppy waves with no swell, murky green water",
               5, 60_000, [], 25.0, (0.0, 0.0), 8, "baltic", 4.0, 0.9, ("GREY_NORTH_SEA", "SEA_MIST"), {"chop": 0.6}),
    "HARBOUR": ("Harbour / port basin", "Quayside work, load-out, a vessel alongside: small confused ripples (waves bounce "
                "off the quay walls), murky water, no swell", 3, 1_500, [S.Swell(0.08, 6.0, 90.0, 4)], 12.0,
                (0.0, 0.0), 2, "harbour", 2.5, 0.0, ("CLEAR_DAY", "NIGHT_SHIFT", "SNOW_QUAY"), {"chop": 0.3}),
    "FJORD": ("Sheltered fjord", "Fish farms, ferries, sheltered sites: almost glassy, dark deep water, cat's paws of wind",
              2, 4_000, [], 200.0, (0.0, 0.0), 6, "fjord", 12.0, 0.0, ("SUNRISE", "SEA_MIST", "SNOW_QUAY"), {"chop": 0.2}),
    "TROPICAL": ("Tropical", "Offshore work in warm seas (South-East Asia, the Gulf of Mexico, West Africa): a steady trade "
                 "wind sea and a gentle swell, clear turquoise water", 4, 300_000, [S.Swell(1.0, 11.0, 30.0, 50)],
                 30.0, (0.0, 0.0), 10, "tropical", 30.0, 0.8, ("HOT_CALM", "CLEAR_DAY"), {"chop": 0.4}),
    "STORM": ("Storm", "A North Sea gale for 'what if' pictures and weather limits: high breaking waves, streaks of foam, "
              "spray", 9, 200_000, [S.Swell(2.0, 12.0, -30.0, 40)], 45.0, (0.8, 10.0), 8, "storm", 4.0, 1.0,
              ("STORM", "THUNDERSTORM"), {"chop": 0.9}),
    "GLASSY": ("Glassy swell", "A calm morning after a storm: almost no wind, a long smooth swell, mirror-like water – for "
               "beauty shots", 1, 10_000, [S.Swell(1.4, 12.0, 0.0, 75)], 80.0, (0.0, 0.0), 10, "atlantic", 20.0, 0.0,
               ("SUNRISE", "SUNSET", "HOT_CALM"), {"chop": 0.2}),
    "LAKE": ("Lake", "Inland water, reservoirs, a test pond: short ripples in the wind, fresh brown-green water",
             3, 3_000, [], 15.0, (0.0, 0.0), 8, "lake", 3.0, 0.3, ("CLEAR_DAY", "SUNSET"), {"chop": 0.4}),
    "SHALLOW": ("Shallow coast", "Near-shore cable landfall, a sandbank, the Wadden: the waves feel the bottom (8 m) – "
                "shorter, steeper and slower than at sea", 5, 80_000, [S.Swell(0.6, 9.0, -60.0, 40)], 8.0, (0.4, 90.0),
                8, "north_sea", 3.0, 1.0, ("GREY_NORTH_SEA", "CLEAR_DAY"), {"chop": 0.6}),
    "RIVER": ("River (with 0311 M5)", "A river or estuary: the water flows (1.5 m/s), only small wind ripples; around piles "
              "and rocks it needs the flow map of 0311 M5", 3, 400, [], 6.0, (1.5, 0.0), 6, "river", 1.5, 0.0,
              ("CLEAR_DAY",), {"chop": 0.2}),
}


def spec_of(tid: str) -> S.Spec:
    t = TYPES[tid]
    _title, _what, bft, fetch, swells, depth, current, spread, _look, _clar, foam, _wx, over = t
    hs, tp, gamma = S.wind_sea(bft, fetch)
    kw = dict(hs=hs, tp=tp, gamma=gamma, spread=spread, swells=tuple(swells), depth=depth, current=current,
              wind_bft=float(bft), foam=foam)
    kw.update(over)
    return S.Spec(**kw)


def describe(tid: str) -> dict:
    t = TYPES[tid]
    title, what, bft, fetch, swells, depth, current, spread, look, clar, foam, wx, _over = t
    sp = spec_of(tid)
    tot = S.hs_total(sp)
    lp = S.G * sp.tp ** 2 / (2 * math.pi)
    k = float(S.k_of(2 * math.pi / sp.tp, depth))
    return dict(id=tid, title=title, what=what, wind_bft=bft, wind_ms=round(S.bft_to_ms(bft), 1),
                fetch_km=None if fetch is None else fetch / 1000,
                wind_sea=dict(hs=round(sp.hs, 2), tp=round(sp.tp, 1), gamma=round(sp.gamma, 2), spread=spread,
                              wavelength_deep=round(lp, 1), wavelength_here=round(2 * math.pi / k, 1)),
                swells=[dict(hs=s.hs, tp=s.tp, toward=s.toward, spread=s.spread) for s in swells],
                hs_total=round(tot, 2), sea_state=S.sea_state_code(tot), sea_state_name=S.WMO[S.sea_state_code(tot)][0],
                depth=depth, current=dict(speed=current[0], toward=current[1]), look=look, colours=LOOKS[look],
                clarity=clar, foam=foam, weather=list(wx))


def same_sea_three_ways() -> list:
    """Beaufort 0–12 -> (Hs, Tp) at 100 km fetch (today's) and fully developed; its WMO code; and the WMO code
    typed in -> (Hs, Tp) – one table the panel can show beside each other."""
    out = []
    for b in range(13):
        hs, tp, g = S.wind_sea(b, 100_000.0) if b else (0.0, 0.0, 1.0)
        hs2, tp2, _ = S.wind_sea(b, None) if b else (0.0, 0.0, 1.0)
        out.append(dict(bft=b, wind_ms=round(S.bft_to_ms(b), 1), hs_100km=round(hs, 2), tp_100km=round(tp, 1),
                        gamma_100km=round(g, 2), hs_open=round(hs2, 2), tp_open=round(tp2, 1),
                        code_100km=S.sea_state_code(hs), code_open=S.sea_state_code(hs2)))
    return out


def sea_state_table() -> list:
    return [dict(code=i, name=n, hs_from=lo, hs_to=hi, hs_used=round(S.from_sea_state(i)[0], 2),
                 tp_used=round(S.from_sea_state(i)[1], 1)) for i, (n, lo, hi) in enumerate(S.WMO)]


def round_trip() -> list:
    """The same sea three ways: Beaufort 6 (100 km) -> Hs, Tp -> typed back in as Hs + Tp + gamma gives the same
    spectrum (energy at every frequency within 1 %); its sea state number shown."""
    import numpy as np
    out = []
    for b in (3, 6, 9):
        hs, tp, g = S.wind_sea(b, 100_000.0)
        u = S.bft_to_ms(b)
        wp, alpha, gamma = S.peak(u, 100_000.0)
        w = np.geomspace(0.5 * wp, 5 * wp, 400)
        sig = np.where(w <= wp, 0.07, 0.09)
        s_wind = alpha * S.G ** 2 * w ** -5 * np.exp(-1.25 * (wp / w) ** 4) * gamma ** np.exp(
            -(w - wp) ** 2 / (2 * sig * sig * wp * wp))
        s_typed = S.jonswap(w, hs, tp, g)
        dev = float(np.max(np.abs(s_typed - s_wind)) / s_wind.max())
        out.append(dict(bft=b, hs=round(hs, 2), tp=round(tp, 2), gamma=round(g, 2), code=S.sea_state_code(hs),
                        largest_difference_of_peak=round(dev, 4)))
    return out


if __name__ == "__main__":
    data = dict(types=[describe(t) for t in TYPES], beaufort=same_sea_three_ways(), wmo=sea_state_table(),
                round_trip=round_trip(),
                note="Wind sea from the app's own wind spectrum (core/sea.peak); Bft -> m/s = 0.836 B^1.5 (core/weather)")
    for t in data["types"]:
        print(f"{t['title']:<22} Bft {t['wind_bft']}  wind sea Hs {t['wind_sea']['hs']:.2f} Tp {t['wind_sea']['tp']:.1f} "
              f"g {t['wind_sea']['gamma']:.1f}  total Hs {t['hs_total']:.2f}  code {t['sea_state']} "
              f"L {t['wind_sea']['wavelength_here']} m")
    for r in data["round_trip"]:
        print(r)
    common.save("presets", data)
