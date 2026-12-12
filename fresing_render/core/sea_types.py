"""Ocean types and the sea's controls (task 0402, study 0396's S2). No Blender.

The owner picked (29 Nov 2026) ten ocean types from study 0396 and asked for one more, "Severe North Sea storm"
(Hs ~10–12 m). A type is a set of numbers for the sea's controls (``VALUES``): the panel (5 Scene & Render >
Background & surroundings > Sea) shows them as 7 Simple and 18 More controls, saved in ``scene.fresing.sea``.
:func:`spec_of` turns the controls into the :class:`core.sea.Spec` the sea is drawn from (``core/sea.py`` stays the one
place the sea is defined). "Custom" is no type: an older project's Calm / Rough / From the wind (``sea_state``), drawn
exactly as before (``surroundings.sea_spec`` returns None for it).

**Where the numbers come from.** The ten types are study 0396's (``tasks/0396/presets.py`` on its branch, with the
study's own sources: wind and fetch -> the app's JONSWAP wind sea, swells from typical buoy records, water colours
measured from its renders). Hs, Tp and gamma of each wind sea are the app's own (``core/sea.wind_sea`` of its Beaufort
and fetch), so the slider "How rough" and the type agree. **Severe North Sea storm** is the study's Storm (Beaufort 9
over 200 km: Hs 6.13 m, Tp 10.0 s, gamma 3.3, a 2 m / 12 s swell) scaled to Hs 11 m at the same steepness (Froude
scaling: heights x 1.79, periods x sqrt(1.79) = 1.34): Tp 13.4 s, its swell 3.0 m / 14 s, Beaufort 11 (violent storm)
for the white caps and the spray, the current 1.0 m/s. Its steepness (1/26) is below the breaking limit at 13.4 s
(1/22, DNV-RP-C205): it is a sea that can stand.

**Directions** are seen from the vessel (it lies along x, its bow at -x, starboard at +y – ``core/vessel_motion``):
"From" 0° = the waves come at the bow, 90° = from starboard, -90° = from port, 180° = from astern; a swell's "From"
is counted from the waves' (so turning "From" turns the whole sea). A wave system that comes from f runs towards
-f in the Spec's degrees from +x (``toward``).

**Presets** (``preset_text`` / ``read_preset``): the type and every value as a small JSON file (``EXT``), kept in the
Locations kind "Sea presets" (Mine / Department / Company, ``.frsetup``).
"""

from __future__ import annotations

import functools
import json
import math
from dataclasses import dataclass

import numpy as np

from . import sea as S
from . import units_text as ut

EXT = ".frsea"
FORMAT = "fresing-sea-preset"
FORMAT_VERSION = 1
CUSTOM = "CUSTOM"


@dataclass(frozen=True)
class OceanType:
    id: str
    title: str
    what: str
    bft: float                      # the wind (white caps, spray; with ``fetch`` its wind sea)
    fetch_km: float
    swells: tuple                   # ((hs, tp, from deg relative to the waves), …) up to two
    swell_spread: float
    depth: float                    # m (the scene's water depth)
    current: tuple                  # (m/s, from deg)
    spread: float                   # the wind sea's crest length (cos-2s s)
    chop: float                     # 0 … 1
    clarity: float                  # m
    foam: float                     # white caps x this
    colours: tuple                  # ((deep), (scatter)) linear RGB
    weather: tuple                  # 0109's weather presets it goes with
    ripples: float = 1.0
    wind_sea: tuple | None = None   # (hs, tp, gamma) typed; None = the app's wind sea of bft + fetch


def _from(toward: float) -> float:
    """Degrees 'from' (seen from the vessel) of a system that runs towards ``toward`` (degrees from +x)."""
    return _wrap(-float(toward))


def _wrap(a: float) -> float:
    a = (float(a) + 180.0) % 360.0 - 180.0
    return 180.0 if a == -180.0 else a


NS_DEEP, NS_SCATTER = (0.0045, 0.02, 0.028), (0.016, 0.085, 0.075)

TYPES = {t.id: t for t in (
    OceanType("NORTH_SEA", "North Sea",
              "Offshore wind and cable lay in the southern and central North Sea: a short, steep, grey-green wind sea "
              "with a little old swell from the north-west",
              5, 150.0, ((0.6, 9.0, _from(-60.0)),), 40, 35.0, (0.6, _from(30.0)), 10, 0.5, 7.0, 1.0,
              (NS_DEEP, NS_SCATTER), ("GREY_NORTH_SEA", "CLEAR_DAY")),
    OceanType("ATLANTIC", "Atlantic swell",
              "West of Scotland and Ireland, the Bay of Biscay, the Celtic Sea: a long ocean swell under a moderate "
              "wind sea",
              4, 200.0, ((2.5, 13.0, _from(20.0)), (0.8, 9.5, _from(-50.0))), 60, 120.0, (0.0, 0.0), 10, 0.4, 18.0,
              1.0, ((0.0025, 0.012, 0.035), (0.01, 0.07, 0.11)), ("CLEAR_DAY", "SUNSET")),
    OceanType("BALTIC", "Baltic",
              "The Baltic and other enclosed seas: short, steep, choppy waves, no swell, murky green water",
              5, 60.0, (), 40, 25.0, (0.0, 0.0), 8, 0.6, 4.0, 0.9,
              ((0.006, 0.02, 0.018), (0.02, 0.07, 0.045)), ("GREY_NORTH_SEA", "SEA_MIST")),
    OceanType("HARBOUR", "Harbour / port basin",
              "Quayside work, load-out, a vessel alongside: small confused ripples (waves bounce off the quay walls), "
              "murky water, no swell to speak of",
              3, 1.5, ((0.08, 6.0, _from(90.0)),), 4, 12.0, (0.0, 0.0), 2, 0.3, 2.5, 0.0,
              ((0.007, 0.018, 0.016), (0.02, 0.055, 0.04)), ("CLEAR_DAY", "NIGHT_SHIFT", "SNOW_QUAY")),
    OceanType("FJORD", "Sheltered fjord",
              "Fish farms, ferries, sheltered sites: almost glassy, dark deep water, cat's paws of wind",
              2, 4.0, (), 40, 200.0, (0.0, 0.0), 6, 0.2, 12.0, 0.0,
              ((0.002, 0.01, 0.018), (0.008, 0.05, 0.06)), ("SUNRISE", "SEA_MIST", "SNOW_QUAY"), ripples=0.6),
    OceanType("TROPICAL", "Tropical",
              "Offshore work in warm seas (South-East Asia, the Gulf of Mexico, West Africa): a steady trade-wind sea "
              "and a gentle swell, clear turquoise water",
              4, 300.0, ((1.0, 11.0, _from(30.0)),), 50, 30.0, (0.0, 0.0), 10, 0.4, 30.0, 0.8,
              ((0.004, 0.035, 0.06), (0.02, 0.2, 0.19)), ("HOT_CALM", "CLEAR_DAY")),
    OceanType("STORM", "Storm",
              "A North Sea gale for 'what if' pictures and weather limits: high breaking waves, streaks of foam, spray",
              9, 200.0, ((2.0, 12.0, _from(-30.0)),), 40, 45.0, (0.8, _from(10.0)), 8, 0.9, 4.0, 0.3,     # foam toned down (owner, 3 Dec: no flat white sheets)
              ((0.005, 0.016, 0.02), (0.02, 0.07, 0.065)), ("STORM", "THUNDERSTORM")),
    OceanType("SEVERE_STORM", "Severe North Sea storm",
              "A storm of the kind that comes once in years (Hs 11 m, Beaufort 11): for weather limits and survival "
              "pictures, not for work",
              11, 200.0, ((3.0, 14.0, _from(-30.0)),), 40, 45.0, (1.0, _from(10.0)), 8, 0.9, 4.0, 0.2,
              ((0.005, 0.016, 0.02), (0.02, 0.07, 0.065)), ("STORM", "THUNDERSTORM"), wind_sea=(11.0, 13.4, 3.3)),
    OceanType("GLASSY", "Glassy swell",
              "A calm morning after a storm: almost no wind, a long smooth swell, mirror-like water – for beauty shots",
              1, 10.0, ((1.4, 12.0, _from(0.0)),), 75, 80.0, (0.0, 0.0), 10, 0.2, 20.0, 0.0,
              ((0.0025, 0.012, 0.035), (0.01, 0.07, 0.11)), ("SUNRISE", "SUNSET", "HOT_CALM"), ripples=0.3),
    OceanType("LAKE", "Lake",
              "Inland water, reservoirs, a test pond: short ripples in the wind, fresh brown-green water",
              3, 3.0, (), 40, 15.0, (0.0, 0.0), 8, 0.4, 3.0, 0.3,
              ((0.006, 0.016, 0.01), (0.025, 0.06, 0.03)), ("CLEAR_DAY", "SUNSET")),
    OceanType("SHALLOW", "Shallow coast",
              "Near-shore cable landfall, a sandbank, the Wadden: the waves feel the bottom (8 m) – shorter, steeper "
              "and slower than at sea",
              5, 80.0, ((0.6, 9.0, _from(-60.0)),), 40, 8.0, (0.4, _from(90.0)), 8, 0.6, 3.0, 1.0,
              (NS_DEEP, NS_SCATTER), ("GREY_NORTH_SEA", "CLEAR_DAY")),
)}
ORDER = ("NORTH_SEA", "ATLANTIC", "BALTIC", "HARBOUR", "FJORD", "TROPICAL", "STORM", "SEVERE_STORM", "GLASSY", "LAKE",
         "SHALLOW")
# the enum's items as Blender stores them (by number): Custom first, the types after it – new types only at the end
ENUM_ORDER = (CUSTOM,) + ORDER


# ---- the controls -----------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Control:
    key: str            # the property's name in scene.fresing.sea (or on scene.fresing for the shared ones)
    label: str
    where: str          # "Simple" / "More"
    tip: str
    later: str = ""     # "comes with …": shown greyed until that task


CONTROLS = (
    Control("type", "Ocean type", "Simple",
            "Sets the waves, the swell, the water depth, its clarity and colour of one kind of sea in one click. Change "
            "any number afterwards: the type then says 'changed'"),
    Control("hs", "Wave height (Hs)", "Simple",
            "The significant wave height: the mean of the highest third of the waves – the number forecasts and "
            "vessel limits use. Single waves reach about twice this. Typing it sets 'How rough' to the wind that "
            "gives such a sea"),
    Control("tp", "Wave period (Tp)", "Simple",
            "Seconds between the biggest waves (the spectrum's peak). Long = long, fast, smooth waves; short = choppy. "
            "The wavelength shows under More"),
    Control("beaufort", "How rough", "Simple",
            "The wind on the Beaufort scale (0 calm … 12 hurricane): it sets the waves' height, period and groups for "
            "the fetch below, and the white caps. Beside it the same sea as a sea state and as Hs and Tp"),
    Control("from_deg", "Waves from", "Simple",
            "Where the waves come from, seen from the vessel: 0° on the bow, 90° from starboard, -90° from port, 180° "
            "from astern. The swell turns with them"),
    Control("swell_hs", "Swell", "Simple",
            "Long, smooth waves from a storm far away that run under the wind's waves: their height (Hs) and where "
            "they come from. 0 = no swell. Their period is under More"),
    Control("sea_moving", "Moving", "Simple", "The waves move in animations. Off: the same sea in every frame"),
    Control("sea_foam", "Foam", "Simple", "White caps on the crests; how many follows the wind"),
    Control("sea_clarity", "Water clarity", "Simple",
            "How far you see through the water (m): 3 m murky, 7 m the North Sea, 30 m clear tropical water"),
    Control("fetch", "Fetch", "More",
            "How far the wind has blown over open water (km). Used with 'How rough': a short fetch gives lower, "
            "shorter waves"),
    Control("gamma", "Wave groups", "More",
            "How much the waves come in sets: 1 = an even, mixed sea, 3.3 = the North Sea, 7 = clear sets of big "
            "waves with quieter waves between"),
    Control("spread", "Crest length", "More",
            "Short, confused crests running every way (2, a harbour) … long parallel crests (25 and more). 10 is a "
            "usual wind sea"),
    Control("seed", "Another sea", "More",
            "The same kind of sea with other waves. The same number gives the same sea every time"),
    Control("bigger_wave", "One bigger wave", "More",
            "One wave about twice Hs at a time and place you pick. At sea a wave over 2 x Hs comes about once in "
            "3,000 waves", later="comes with a later version (task 0406)"),
    Control("swell_tp", "Swell period", "More",
            "Seconds between the swell's crests: 8 s a young swell, 12–16 s an ocean swell from a far storm"),
    Control("swell2_hs", "Second swell", "More",
            "A second swell from another direction (a crossing sea): its height (0 = none), period and direction"),
    Control("swell_spread", "Swell crest length", "More",
            "How long and parallel the swells' crests are: 4 short and confused (a harbour), 15 short, 75 long and smooth"),
    Control("chop", "Sharp crests", "More",
            "Pushes the crests together so they are sharp and the troughs wide, as real waves are. 100 % = as sharp "
            "as it can be without the water folding over"),
    Control("current", "Current", "More",
            "Flowing water (tide, river): its speed (m/s) and where it comes from. Waves against it get shorter and "
            "steeper, with it longer"),
    Control("sea_depth", "Water depth", "More",
            "From the surface down to the seabed (m). Below about half a wavelength the waves get shorter, slower and "
            "lower; a cable into the sea lies on the seabed"),
    Control("ripples", "Ripples", "More", "The small ripples near the camera, x this (a look: they move nothing)"),
    Control("foam_amount", "Foam amount", "More",
            "More or fewer white caps than the wind gives: 100 % = the share measured at sea for that wind"),
    Control("foam_fade", "Foam fade", "More",
            "How many seconds foam stays after a crest breaks: the white water of the fine sea and the wake behind "
            "the ship fade over this time"),
    Control("height_scale", "Height for the picture", "More",
            "A look only: every wave drawn x this (a drama shot). The numbers shown stay the real ones"),
    Control("quality", "Sea quality", "More",
            "Low / Medium / High: how fine the waves near the camera are. Medium and High are made once per shot "
            "(Make the fine sea) and kept in the app's cache folder; until then the sea is drawn as Low"),
)
BY_KEY = {c.key: c for c in CONTROLS}
SIMPLE = tuple(c.key for c in CONTROLS if c.where == "Simple")
MORE = tuple(c.key for c in CONTROLS if c.where == "More")
SHARED = ("sea_moving", "sea_foam", "sea_clarity", "sea_depth")     # today's settings on scene.fresing

# the values of scene.fresing.sea (besides the type) and of scene.fresing that a type sets; with their defaults
DEFAULTS = {
    "beaufort": 5.0, "fetch": 100.0, "hs": 1.0, "tp": 5.5, "gamma": S.GAMMA_J, "from_deg": 0.0, "spread": S.S_MAX,
    "seed": S.SEED, "swell_hs": 0.0, "swell_tp": 10.0, "swell_from": 0.0, "swell2_hs": 0.0, "swell2_tp": 12.0,
    "swell2_from": 90.0, "swell_spread": 40.0, "chop": 0.5, "current": 0.0, "current_from": 0.0, "ripples": 1.0,
    "foam_amount": 1.0, "foam_fade": 4.0, "height_scale": 1.0, "bigger_wave": False, "quality": "MEDIUM",
    "sea_clarity": 10.0, "sea_depth": 30.0,
}
GROUP_KEYS = tuple(k for k in DEFAULTS if k not in SHARED)
LOOK_ONLY = ("sea_moving", "sea_foam", "quality")   # never make a type "changed" (quality: task 0404)
INTS, BOOLS, ENUMS = ("seed",), ("bigger_wave",), {"quality": ("LOW", "MEDIUM", "HIGH")}


@functools.lru_cache(maxsize=32)
def _type_values(type_id: str) -> tuple:
    t = TYPES[type_id]
    hs, tp, gamma = t.wind_sea if t.wind_sea is not None else S.wind_sea(t.bft, t.fetch_km * 1000.0)
    sw = list(t.swells) + [None, None]
    v = dict(DEFAULTS)
    v.update(beaufort=float(t.bft), fetch=float(t.fetch_km), hs=round(hs, 4), tp=round(tp, 4), gamma=round(gamma, 4),
             from_deg=0.0, spread=float(t.spread), seed=S.SEED, chop=float(t.chop), current=float(t.current[0]),
             current_from=float(t.current[1]), ripples=float(t.ripples), foam_amount=float(t.foam),
             swell_spread=float(t.swell_spread), sea_clarity=float(t.clarity), sea_depth=float(t.depth))
    if sw[0] is not None:
        v.update(swell_hs=float(sw[0][0]), swell_tp=float(sw[0][1]), swell_from=float(sw[0][2]))
    if sw[1] is not None:
        v.update(swell2_hs=float(sw[1][0]), swell2_tp=float(sw[1][1]), swell2_from=_wrap(sw[1][2]))
    return tuple(sorted(v.items()))


def type_values(type_id: str) -> dict:
    """The controls' values of an ocean type (``DEFAULTS``' keys)."""
    return dict(_type_values(type_id))


def _same(a, b) -> bool:
    if isinstance(a, str) or isinstance(b, str) or isinstance(a, bool) or isinstance(b, bool):
        return a == b
    return abs(float(a) - float(b)) <= 1e-3 * max(1.0, abs(float(b)))


def changed_keys(values: dict, type_id: str) -> list:
    """The controls whose value differs from the type's (Custom: none)."""
    if type_id not in TYPES:
        return []
    ref = type_values(type_id)
    return [k for k in DEFAULTS if k not in LOOK_ONLY and k in values and not _same(values[k], ref[k])]


def title(type_id: str, values: dict | None = None) -> str:
    """"North Sea", "North Sea (changed)", or "Custom"."""
    if type_id not in TYPES:
        return "Custom"
    t = TYPES[type_id].title
    return f"{t} (changed)" if values is not None and changed_keys(values, type_id) else t


def colours_of(type_id: str):
    t = TYPES.get(type_id)
    return t.colours if t is not None else None


def spec_of(values: dict, colours=None) -> S.Spec:
    """The :class:`core.sea.Spec` of the controls' values (``DEFAULTS``' keys; missing ones: their default)."""
    v = dict(DEFAULTS)
    v.update({k: values[k] for k in values if k in DEFAULTS})
    base = float(v["from_deg"])
    swells = []
    for hs_k, tp_k, fr_k in (("swell_hs", "swell_tp", "swell_from"), ("swell2_hs", "swell2_tp", "swell2_from")):
        if float(v[hs_k]) > 0.0:
            swells.append(S.Swell(float(v[hs_k]), float(v[tp_k]), _wrap(-(base + float(v[fr_k]))),
                                  float(v["swell_spread"])))
    return S.Spec(hs=float(v["hs"]), tp=float(v["tp"]), toward=_wrap(-base), spread=float(v["spread"]),
                  gamma=float(v["gamma"]), swells=tuple(swells), depth=float(v["sea_depth"]),
                  current=(float(v["current"]), _wrap(-float(v["current_from"]))), chop=float(v["chop"]),
                  seed=int(v["seed"]), height_scale=float(v["height_scale"]), ripples=float(v["ripples"]),
                  foam=float(v["foam_amount"]), wind_bft=float(v["beaufort"]),
                  colours=None if colours is None else tuple(tuple(float(c) for c in cc) for cc in colours))


def type_spec(type_id: str) -> S.Spec:
    return spec_of(type_values(type_id), colours_of(type_id))


def from_wind(bft: float, fetch_km: float) -> dict:
    """{hs, tp, gamma} of the app's wind sea at Beaufort ``bft`` over ``fetch_km``: what "How rough" sets."""
    hs, tp, gamma = S.wind_sea(bft, max(float(fetch_km), 0.1) * 1000.0)
    return {"hs": round(hs, 4), "tp": round(tp, 4), "gamma": round(min(max(gamma, 1.0), 10.0), 4)}


def from_sea_state(code: int, fetch_km: float) -> dict:
    """{hs, tp, beaufort} of a WMO sea state (the middle of its Hs range, a typical Tp)."""
    hs, tp = S.from_sea_state(code)
    return {"hs": round(hs, 4), "tp": round(tp, 4), "beaufort": round(S.beaufort_of(hs, fetch_km * 1000.0), 2)}


def typed(v: float) -> str:
    """A typed number as it was typed (task 0554): 2.5 -> "2.5", 8.0 -> "8", 2.55 -> "2.55" (two decimals at most)."""
    return f"{round(float(v), 2):g}"


def words(values: dict) -> str:
    """One line: "Bft 5 · sea state 5 Rough · Hs 2.5 m, Tp 8 s" – the wind sea's Hs and Tp as typed (task 0554: 0550
    row 11 typed 2.50 / 8 and read "Hs 2.6 m, Tp 7.9 s", the whole sea's); with a swell also the whole sea's Hs; "your
    own Hs / Tp" when they are not the wind sea that "How rough" gives over the fetch."""
    v = dict(DEFAULTS)
    v.update(values)
    spec = spec_of(v)
    total = S.hs_total(spec)
    code = S.sea_state_code(total)
    hs, tp = float(v["hs"]), float(v["tp"])
    line = (f"Bft {float(v['beaufort']):.0f} · sea state {code} {S.sea_state_name(code)} · "
            f"Hs {ut.m(hs, 2, trim=True)}, Tp {typed(tp)} s")              # (task 0536f: Hs in Distances, trimmed as typed)
    if spec.swells:
        line += f" · with the swell Hs {ut.m(total, 1)}"
    if own_numbers(v):
        line += " · your own Hs / Tp"
    return line


def own_numbers(values: dict) -> bool:
    """Hs or Tp is not the wind sea "How rough" gives over the fetch (by more than 5 %): typed by hand."""
    v = dict(DEFAULTS)
    v.update(values)
    want = from_wind(float(v["beaufort"]), float(v["fetch"]))
    return any(abs(float(v[k]) - want[k]) > 0.05 * max(want[k], 0.1) for k in ("hs", "tp"))


def hs_tp_words(type_id: str) -> str:
    """"Hs 1.6 m, Tp 6.3 s" of an ocean type's whole sea (wind sea and swells; its tooltip, task 0554)."""
    spec = type_spec(type_id)
    hs = S.hs_total(spec)
    return f"Hs {ut.m(hs, 1)}, Tp {S.peak_period(spec) if hs > 0 else 0.0:.1f} s"


def beaufort_for(hs: float, fetch_km: float) -> float:
    """The "How rough" whose wind sea over the fetch has this Hs (Hs typed, task 0554), to 0.1."""
    return round(S.beaufort_of(float(hs), max(float(fetch_km), 0.1) * 1000.0), 1)


def wavelength_words(values: dict) -> str:
    lam = S.wavelength(float(values.get("tp", 5.5)), float(values.get("sea_depth", 0.0)))
    return f"{ut.m(lam, 0 if lam >= 10 else 1)} waves"


def warnings(values: dict) -> list:
    """Plain lines about the controls (``core.sea.warnings``): too steep, out of range. Never a refusal."""
    return S.warnings(spec_of(values), typed_hs=values.get("hs"), typed_tp=values.get("tp"))


# ---- the white caps of a Spec's own sea (point 4) ---------------------------------------------------------------

@functools.lru_cache(maxsize=64)
def _spec_threshold(rows: tuple, bft: float, toward: float, amount: float) -> float:
    w = S.whitecap_coverage(S.bft_to_ms(bft)) * max(amount, 0.0)
    if w <= 0.0 or not rows:
        return S.THRESHOLD_MAX
    w = min(w, 0.5)
    field = S.foam_field(rows, bft, toward)
    f = np.sort(S.foam_value(*S._sample_points(S.CALIBRATION_SAMPLES, 7), field))
    floor = 30.0 / len(f)
    if w >= floor:
        q = float(np.quantile(f, 1.0 - w))
    else:
        q = float(np.quantile(f, 1.0 - floor)) + S._normal_quantile(w) - S._normal_quantile(floor)
    return min(q - S.EDGE / 2.0, S.THRESHOLD_MAX)


def foam_threshold(spec: S.Spec, rows=None) -> float:
    """The white caps' threshold of a Spec's sea, calibrated on its own foam field (its rows, its wind) so the covered
    share is Monahan's for its wind x ``spec.foam`` (task 0402; 0401 used the threshold of today's 28-row wind sea)."""
    rows = tuple(tuple(r) for r in (S.sines(spec) if rows is None else rows))
    return _spec_threshold(rows, round(S.spec_bft(spec), 2), round(float(spec.toward), 1), round(float(spec.foam), 3))


def coverage(spec: S.Spec, n: int = 60_000, seed: int = 21) -> float:
    """The share of a Spec's sea with foam >= 0.5, on other points than the calibration's."""
    rows = S.sines(spec)
    field = S.foam_field(rows, S.spec_bft(spec), spec.toward)
    th = foam_threshold(spec, rows)
    f = S.foam_value(*S._sample_points(n, seed, 2500.0, 900.0), field)
    return float(np.mean(f >= th + S.EDGE / 2.0))


# ---- presets ----------------------------------------------------------------------------------------------------

class PresetError(ValueError):
    """A preset file that cannot be used; the message is in plain words."""


def preset_data(type_id: str, values: dict, name: str = "") -> dict:
    out = {"format": FORMAT, "version": FORMAT_VERSION, "name": str(name), "type": type_id if type_id in TYPES
           else CUSTOM, "values": {}}
    for k, d in DEFAULTS.items():
        if k in values:
            v = values[k]
            out["values"][k] = (v if isinstance(d, str) else bool(v) if isinstance(d, bool) else int(v)
                                if k in INTS else round(float(v), 6))
    return out


def preset_text(type_id: str, values: dict, name: str = "") -> str:
    return json.dumps(preset_data(type_id, values, name), indent=1, sort_keys=True) + "\n"


def read_preset(text: str) -> tuple[str, dict, list]:
    """(type id, values, notes) of a preset file's text. Unknown keys and values out of range are left out (a note
    each); a file that is no sea preset raises :class:`PresetError`."""
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise PresetError(f"This is not a sea preset (it cannot be read: {exc.msg})") from None
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        raise PresetError("This is not a sea preset")
    if int(data.get("version", 0) or 0) > FORMAT_VERSION:
        raise PresetError("This sea preset was made by a newer Fresing Render: update the app to use it")
    tid = data.get("type", CUSTOM)
    notes = []
    if tid not in TYPES and tid != CUSTOM:
        notes.append(f"Its ocean type '{tid}' is not known here: kept as Custom")
        tid = CUSTOM
    vals, raw = {}, data.get("values") or {}
    if not isinstance(raw, dict):
        raise PresetError("This sea preset holds no values")
    for k, v in raw.items():
        if k not in DEFAULTS:
            notes.append(f"'{k}' is not known here: left out")
            continue
        d = DEFAULTS[k]
        try:
            if k in ENUMS:
                if v not in ENUMS[k]:
                    raise ValueError
                vals[k] = v
            elif isinstance(d, bool):
                vals[k] = bool(v)
            elif k in INTS:
                vals[k] = int(v)
            else:
                f = float(v)
                if not math.isfinite(f):
                    raise ValueError
                vals[k] = f
        except (TypeError, ValueError):
            notes.append(f"'{k}' has a value that cannot be used: left out")
    return tid, vals, notes


SWELL_FROM_TIP = ("Where the swell comes from, counted from the waves' direction (0° = with the waves, 90° = from "
                  "their right)")
