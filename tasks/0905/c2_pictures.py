"""The pictures of the goods wagons' page (task 0905c2): ``~/venv/bin/python tasks/0905/c2_pictures.py [--draft <folder>] [name …]``.
Two at a time; every wagon is one run of ``tools/train_sheet.py`` with all its cameras. ``--draft``: small and quick, for looking only."""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "tasks/0905_page/c2/img")


def corner(L):
    return f"{L + 7.2},7.0,1.75 {L * .22},0,1.75 {42 if L < 9 else 38} .5"


def side(L):
    return f"0,62,1.9 0,0,2.1 {62 * 36 / (2.16 * L):.0f} {.46 if L < 6.5 else .34 if L < 9 else .26}"


def end(L):
    return f"{L + 2.6},4.4,1.85 {L - 2.6},.5,1.75 30 .66"


def high(L):
    return f"{L + 4.6},6.8,6.6 {L * .3},0,1.9 34 .6"


# name: (sort, half the length, colour, choices, cameras {picture: camera}, more arguments)
P = {
    "open": ("open", 7.02, "#6b2a22", {}, {"corner": corner, "side": side, "end": end, "door": "6.2,6.0,2.0 3.3,1.2,2.0 36 .66"}),
    "open_coal": ("open", 7.02, "#4a4f55", {"body_goods": "coal"}, {"high": high}),
    "open_scrap": ("open", 7.02, "#2f5b3c", {"body_goods": "scrap"}, {"high": high}),
    "open_large": ("open_large", 7.87, "#7a4a2a", {"body_goods": "sand"}, {"high": high}),
    "hopper": ("hopper", 6.27, "#6b2a22", {}, {"corner": corner, "side": side, "end": end, "mark": "4.6,6.4,2.3 1.9,1.2,1.7 40 .66", "high": high}),
    "ballast": ("hopper_ballast", 6.34, "#b9892a", {}, {"corner": corner}),
    "grain": ("hopper_grain", 7.4, "#c9c4b4", {}, {"corner": corner, "high": high}),
    "us_hopper": ("us_hopper", 9.15, "#8a8d8f", {}, {"corner": corner}),
    "tank": ("tank", 8.5, "#4c5560", {}, {"corner": corner, "side": side, "end": end, "plate": "7.4,5.0,1.9 5.0,1.2,1.5 40 .66"}),
    "gas": ("tank_gas", 9.0, "#d9dad6", {}, {"corner": corner, "high": high}),
    "us_tank": ("us_tank", 9.0, "#23262a", {}, {"corner": corner}),
    "silo": ("silo", 8.12, "#b8bcbd", {}, {"corner": corner}),
    "coils": ("coils", 6.02, "#5e3a30", {}, {"corner": corner, "end": end}),
    "coils_open": ("coils", 6.02, "#274a7a", {"body_hoods": "front"}, {"corner": corner, "coil": "6.4,5.6,3.2 3.0,.2,1.7 36 .66"}),
    "flat": ("flat_stakes", 11.17, "#7c2a25", {}, {"corner": corner, "beam": "7,5.5,2.2 2.5,.9,1.4 34 .6"}),
    "timber": ("timber", 10.38, "#4f5a3a", {}, {"corner": corner}),
    "six": ("flat_six", 8.2, "#6d7278", {}, {"corner": corner, "bogie": "6.8,4.4,1.3 4.4,1.0,.75 36 .5"}),
    "sliding": ("sliding_four", 11.95, "#8f9396", {}, {"corner": corner}),
    "sliding_two": ("sliding_two", 7.75, "#1f3f86", {}, {"corner": corner, "end": end}),
    "box": ("box_two", 7.01, "#6e3a2c", {}, {"corner": corner, "end": end}),
    "box_short": ("box_short", 5.29, "#5a5f3e", {}, {"corner": corner}),
    "open_near": ("open", 7.02, "#6b2a22", {}, {"corner": corner}, "--level", "near"), "open_light": ("open", 7.02, "#6b2a22", {}, {"corner": corner}, "--level", "light"),
    "tank_near": ("tank", 8.5, "#4c5560", {}, {"corner": corner}, "--level", "near"), "tank_light": ("tank", 8.5, "#4c5560", {}, {"corner": corner}, "--level", "light"),
    "hopper_grey": ("hopper", 6.27, "#6b2a22", {}, {"end": end}, "--grey"), "tank_grey": ("tank", 8.5, "#4c5560", {}, {"end": end}, "--grey"),
    "new": ("open", 7.02, "#1c5d8f", {"body_used": "new"}, {"corner": corner}),
}
NAMED = {"open": "Dorvenbeek", "hopper": "Halmerick", "tank": "Halmerick", "gas": "Dorvenbeek", "coils": "Noorderlicht", "flat": "Halmerick", "sliding_two": "Dorvenbeek", "box": "Noorderlicht", "grain": "Halmerick"}      # invented


def make(name, draft):
    sort, L, colour, own, cams, *more = P[name]
    out = draft or OUT
    own = {**own, **({"name": NAMED[name]} if name in NAMED else {})}
    names, args = list(cams), []
    for n in names:
        args += ["--cam", cams[n] if isinstance(cams[n], str) else cams[n](L)]
    wear = "new" if name == "new" else "worn"
    got = subprocess.run([sys.executable, "-W", "ignore", os.path.join(ROOT, "tools/train_sheet.py"), "rail_" + sort, *args, "--out", out, "--tag", name + "__", "--width", "800" if draft else "1200", "--samples", "8" if draft else "24",
                          "--dirt", "0" if name == "new" else ".3", "--threads", "2", "--set", json.dumps(own), "--paint", json.dumps({"scheme": "one", "c1": colour, "wear": wear}), *more], capture_output=True, text=True)
    grey = "_grey" if "--grey" in more else ""
    for i, n in enumerate(names):
        a = os.path.join(out, f"{name}__cam{i + 1}{grey}.jpg")
        if not os.path.exists(a):
            print(name, n, "FAILED\n", got.stderr[-1500:])
            continue
        os.replace(a, os.path.join(out, f"{name}_{n}.jpg"))
    print(name, got.stdout.strip().splitlines()[-1:], flush=True)


if __name__ == "__main__":
    av = sys.argv[1:]
    draft = av.pop(av.index("--draft") + 1) if "--draft" in av else None
    want = [a for a in av if not a.startswith("--")] or list(P)
    os.makedirs(draft or OUT, exist_ok=True)
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda n: make(n, draft), want))
