"""Which sort of rail vehicle is drawn in which file (task 1027): test_train_frame_sorts_1.py to _7.py take part(k, sorts).

One file took 5 minutes on a quick GitHub machine and 18 on a slow one, and stopped the merge train. Seven keep each under 4 minutes at
1.5 x the slowest seen (1086 s). A new sort needs nothing here: it counts as NEW seconds and goes where there is most room."""
from __future__ import annotations

FILES = 7                          # as many test_train_frame_sorts_<k>.py as there are
NEW = 25.0                         # s for a sort that is not in SECS
# processor seconds of one sort drawn alone, four at a time on a 4-core web machine, 30 Dec 2026
SECS = {"double_end": 51, "intercity_end": 44.7, "fast_end": 43.5, "regional_end": 38.8, "diesel_car": 38.6, "light_end": 37.4, "electric": 34.2,
        "fast_shared_end": 33.3, "coach_cab": 32.8, "dual_four": 31.6, "fast_power": 31.3, "double_mid": 30.6, "electric_nose": 28, "fast_shared_mid":
        26, "dual_six": 25.3, "fast_wire": 24.8, "coach": 24.1, "diesel_fast": 22.9, "electric_six": 22.6, "intercity_mid": 21.6, "fast_mid": 20.8,
        "sleeper": 18.4, "regional_mid": 17.8, "electric_second": 16.2, "metro_tube": 12.4, "diesel_six": 6.8, "container_80": 6.1, "container_60": 6,
        "diesel_two_cabs": 5.7, "container_80_half": 5.5, "container_90_half": 5.2, "timber": 5.1, "flat_stakes": 4.9, "sliding_four": 4.9,
        "hopper_ballast": 4.8, "hopper_grain": 4.8, "pocket": 4.8, "silo": 4.8, "steam_goods": 4.8, "tank": 4.8, "tank_gas": 4.8, "tender": 4.8,
        "tipping": 4.8, "well_twelve": 4.8, "diesel_middle": 4.7, "pocket_half": 4.7, "shunter_four": 4.7, "container_40": 4.6, "flat_six": 4.5,
        "well_eight": 4.5, "diesel_hood": 4.4, "hopper": 4.4, "shunter_three": 4.4, "shunter_two": 4.4, "diesel_dutch": 4.3, "open_large": 4.2,
        "box_four": 4.1, "coils": 4.1, "heavy_half": 4.1, "open": 4.1, "box_short": 4, "sliding_two": 4, "light_power": 3.8, "box_two": 3.7,
        "cars_half": 3, "tram_old": 2.4, "tram_short": 2.1, "shunter_new": 1.8, "us_well": 1.8, "us_six": 1.2, "us_four": 1, "metro_end": 0.8,
        "us_big": 0.8, "us_switcher": 0.8, "shunter_battery": 0.5, "tram_end": 0.5, "metro_mid": 0.4, "us_hopper": 0.4, "field": 0.3, "field_tub":
        0.3, "tram_mid": 0.2, "us_tank": 0.2, "heavy_load": 0}


def part(k: int, sorts) -> list:
    """The sorts of file k (1 ... FILES): the longest first, each to the file with the least so far."""
    load, mine = [0.0] * FILES, [[] for _ in range(FILES)]
    for i in sorted(sorts, key=lambda i: (-SECS.get(i, NEW), i)):
        f = min(range(FILES), key=lambda f: (load[f], f))
        load[f] += SECS.get(i, NEW)
        mine[f].append(i)
    return mine[k - 1]
