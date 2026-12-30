"""How the app's own work vessel is painted and set up (task 0837b; no Blender): one plain ``Setup`` that the hull
(``core/ship_hull.py``), the two backgrounds that show the ship (``core/surroundings.py``) and the panel share.

    st = Setup()                          # today's ship: blue, the house forward, as in every project before
    st = random_setup(7, keep_paint=st)   # another ship from a number; what is kept stays
    st, words = fitted(st, 48.0)          # what a ship of 48 m can carry, and what was left out, in plain words
    to_data(st) / from_data(d)            # what a saved scene, a template and a render job keep

Colours are linear RGB. They reach the materials as numbers on the ship's objects (``blender/outdoor_looks``), so a new
colour builds nothing again. The schemes are ordinary paint as seen on offshore vessels; none is a company's own.
"""

from __future__ import annotations

import random
import unicodedata
from dataclasses import asdict, dataclass, fields, replace

from .ral import srgb_to_linear

LENGTH_MIN, LENGTH_MAX = 40.0, 160.0           # m
HELI_FROM = 60.0                               # m: a shorter ship carries no helideck
NAME, PORT = "VELDERIN", "HAVENMOND"           # invented (task 0815): no ship and no town of these names is meant
NAMES = (NAME, "OLVANDRIS", "BRELLMARIN", "TESSAROND", "KORVENDAL", "MERRITHOL", "SUNDAVEER", "DRAVENOR", "HALVORIEN",
         "QUILLANDER", "ARVENDELL", "NORRIMAR")
NAME_MAX = 18


def _c(text: str) -> tuple:
    return tuple(srgb_to_linear(int(text[i:i + 2], 16) / 255) for i in (0, 2, 4))


# the painted things, in the order the panel shows them: field, label, what it is
PAINTS = (
    ("hull", "Hull", "The ship's sides above the water"),
    ("boot", "Boot-top", "The band along the waterline"),
    ("under", "Underwater", "The paint below the waterline; a hand of it shows above the water"),
    ("house", "House", "The house, the bridge, the mast and the inside of the bulwark"),
    ("deck", "Deck", "The steel decks: worn and rusty in places, whatever the colour"),
    ("funnel", "Funnel", "The funnels and the winches' flanges"),
    ("band", "Funnel band", "The band round the funnels"),
    ("crane", "Cranes", "The deck cranes"),
    ("gear", "Gear", "Bollards, winches, hatch covers, anchors and pipes"),
)
TODAY = {"hull": tuple(srgb_to_linear(v) for v in (0.13, 0.24, 0.38)), "boot": (0.50, 0.50, 0.48), "under": _c("7E292C"),
         "house": tuple(srgb_to_linear(v) for v in (0.91, 0.91, 0.895)), "deck": tuple(srgb_to_linear(v) for v in (0.33, 0.38, 0.36)),
         "funnel": tuple(srgb_to_linear(v) for v in (0.13, 0.24, 0.38)),
         "band": tuple(srgb_to_linear(v) for v in (0.91, 0.91, 0.895)), "crane": _c("F9A800"), "gear": _c("0A0A0D")}

_WHITE, _CREAM = _c("E8E8E4"), _c("E6D3A3")
_GREEN_DECK, _RED_DECK, _GREY_DECK = _c("3E6650"), _c("7A3B2E"), _c("5F6668")


def _scheme(**kw) -> dict:
    return {**TODAY, **kw}


# id, number (stored in projects: never change or reuse), label, the colours, what the panel says about it
SCHEMES = (
    ("BLUE", 0, "Dark blue, white", TODAY, "The ship of before: a dark blue hull, a white house, a grey-green deck"),
    ("RED", 1, "Red, white", _scheme(hull=_c("B3261E"), boot=_c("16181A"), under=_c("5B2A27"), house=_WHITE, band=_WHITE, deck=_GREEN_DECK,
                                           funnel=_c("B3261E"), crane=_WHITE), "A red hull with a black boot-top, a white house and a green deck"),
    ("RED_CREAM", 2, "Red, cream", _scheme(hull=_c("8E1F22"), boot=_c("D9D6CC"), under=_c("2F3F55"), house=_CREAM, band=_CREAM,
                                                 deck=_RED_DECK, funnel=_c("8E1F22"), crane=_c("F2B705")),
     "A darker red hull, blue below the water, a cream house and a red-brown deck"),
    ("ORANGE", 3, "Orange, white", _scheme(hull=_c("F04E00"), boot=_c("1B2733"), under=_c("6E2723"), house=_WHITE, band=_WHITE, deck=_GREEN_DECK,
                                                 funnel=_c("1D3F72"), crane=_c("F04E00")), "An orange hull that is seen from afar, a dark boot-top, blue funnels"),
    ("GREEN", 4, "Green, cream", _scheme(hull=_c("1E5B43"), boot=_c("D9D6CC"), under=_c("7A2A26"), house=_CREAM, band=_CREAM, deck=_RED_DECK,
                                               funnel=_c("1E5B43"), crane=_c("F2B705")), "A green hull, a cream house, a red-brown deck, yellow cranes"),
    ("BLACK", 5, "Black, white", _scheme(hull=_c("1C1E21"), boot=_c("D9D6CC"), under=_c("8A2A24"), house=_WHITE, band=_c("1C1E21"), deck=_GREY_DECK,
                                               funnel=_c("DDA42C"), crane=_c("F2B705")), "A black hull with a light line above red, buff funnels with a black band"),
    ("WHITE", 6, "White, white", _scheme(hull=_c("E3E5E4"), boot=_c("1F4E86"), under=_c("7A2A26"), house=_WHITE, band=_WHITE, deck=_GREY_DECK,
                                               funnel=_c("1F4E86"), crane=_WHITE), "A white hull and house with a blue boot-top and blue funnels"),
    ("SKY_BLUE", 7, "Light blue, cream", _scheme(hull=_c("2F7FB5"), boot=_c("E3E5E4"), under=_c("6E2723"), house=_CREAM, band=_c("E3E5E4"),
                                                       deck=_GREEN_DECK, funnel=_c("2F7FB5"), crane=_c("F2B705")),
     "A light blue hull, a cream house, a green deck, yellow cranes"),
    ("BLACK_BLUE", 10, "Black, white, blue", _scheme(hull=_c("1C1E21"), boot=_c("D9D6CC"), under=_c("5B2A27"), house=_WHITE, band=_c("2C5C94"), deck=_GREY_DECK, funnel=_c("2C5C94"), crane=_c("F2B705")),
     "A black hull, a white house with blue bands, blue pipes, yellow gear: a dredger at work"),             # (8 and 9 are the company's and one's own colours)
)
COMPANY, OWN = "COMPANY", "OWN"                # the brand kit's colours; colours changed by hand
SCHEME = {s[0]: s for s in SCHEMES}

# the choices of the set-up: field -> (id, number, label, tooltip) …
CHOICES = {
    "house_at": (("FORE", 0, "Forward", "The house near the bow, the working deck behind it"),
                 ("AFT", 1, "Aft", "The house at the stern, the working deck between it and a small forecastle")),
    "crane_n": (("NONE", 0, "None", "No crane of her own"),
                ("ONE", 1, "One", "One folding deck crane at the side of the working deck"),
                ("TWO", 2, "Two", "A folding deck crane on either side")),
    "edge": (("RAIL", 0, "Rail", "An open yellow rail along the working deck"),
             ("BULWARK", 1, "Bulwark", "A closed steel side of 1.2 m along the working deck, with stays and freeing ports")),
    "boats": (("DAVITS", 0, "Two in davits", "A closed lifeboat on either side of the house"),
              ("RESCUE", 1, "Rescue boat", "One small open rescue boat; life rafts for the crew"),
              ("FREEFALL", 2, "Free fall", "One closed boat on a ramp over the stern. Needs the house aft")),
    "funnels": (("TWIN", 0, "Two, rounded", "Two rounded funnels behind the bridge"),
                ("RAKED", 1, "Two, raked", "Two funnels that lean back, wide at the foot"),
                ("SINGLE", 2, "One", "One wide funnel in the middle, behind the bridge"),
                ("SLIM", 3, "Two, slim", "Two slim casings with bare pipes on top")),
}


@dataclass(frozen=True)
class Setup:
    hull: tuple = TODAY["hull"]
    boot: tuple = TODAY["boot"]
    under: tuple = TODAY["under"]
    house: tuple = TODAY["house"]
    deck: tuple = TODAY["deck"]
    funnel: tuple = TODAY["funnel"]
    band: tuple = TODAY["band"]
    crane: tuple = TODAY["crane"]
    gear: tuple = TODAY["gear"]
    scheme: str = "BLUE"
    length: float = 0.0             # 0: as long as the place needs (the machine on her deck, the quay)
    house_at: str = "FORE"
    helideck: bool = False
    crane_n: str = "NONE"
    edge: str = "RAIL"
    cargo_rail: bool = False
    boats: str = "DAVITS"
    funnels: str = "TWIN"
    name: str = NAME
    port: str = PORT
    logo: float = 0.0               # width / height of the logo on her side and funnels; 0: none

    @property
    def paint(self) -> dict:
        """The colours, with the one her name and marks are written in: light on dark, dark on light."""
        out = {k: tuple(getattr(self, k)) for k, _l, _t in PAINTS}
        out["mark"] = mark_colour(self.hull)
        return out

    @property
    def shape(self) -> tuple:
        """What the ship must be built again for (a colour is not in it)."""
        return tuple(getattr(self, f.name) for f in fields(self) if f.name not in PAINT_KEYS and f.name != "scheme")


PAINT_KEYS = tuple(k for k, _l, _t in PAINTS)
SETUP_KEYS = ("length", "house_at", "helideck", "crane_n", "edge", "cargo_rail", "boats", "funnels")
SHIP_TODAY = Setup()


def mark_colour(hull) -> tuple:
    light = 0.2126 * hull[0] + 0.7152 * hull[1] + 0.0722 * hull[2]
    return _c("16181A") if light > 0.40 else _c("F7FBF5")


def with_scheme(st: Setup, scheme: str) -> Setup:
    """``st`` painted with one of the ready schemes."""
    return replace(st, scheme=scheme, **SCHEME[scheme][3])


def company(st: Setup, color1, color2) -> Setup:
    """The company scheme from a brand kit's two colours: the first on the hull and the funnels, the second as the funnel's
    band and, when it is no white, black or grey, on the cranes. House, boot-top and deck stay quiet, so any two colours work."""
    c1, c2 = tuple(float(v) for v in color1), tuple(float(v) for v in color2)
    grey = max(c2) - min(c2) < 0.06
    dark = 0.2126 * c1[0] + 0.7152 * c1[1] + 0.0722 * c1[2] < 0.03
    return replace(st, scheme=COMPANY, hull=c1, funnel=c1, band=c2, house=_WHITE, deck=_GREY_DECK, gear=TODAY["gear"],
                   crane=_c("F2B705") if grey else c2, boot=_c("D9D6CC") if dark else _c("16181A"), under=_c("6E2723"))


def clean_name(text: str) -> str:
    """What can be painted of a typed name: capitals without accents, figures, spaces, - . & and '."""
    flat = unicodedata.normalize("NFKD", (text or "").replace("ß", "ss").replace("Ø", "O").replace("ø", "o").replace("Æ", "AE").replace("æ", "ae"))
    out = "".join(ch for ch in flat.upper() if ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 -.&'")
    return " ".join(out.split())[:NAME_MAX].strip()


def fitted(st: Setup, length: float) -> tuple[Setup, list[str]]:
    """What a ship of ``length`` metres can carry of ``st``, and what was left out, in plain words."""
    words = []
    if st.helideck and length < HELI_FROM:
        st = replace(st, helideck=False)
        words.append(f"No helideck: it needs a ship of {HELI_FROM:.0f} m or more")
    if st.boats == "FREEFALL" and st.house_at != "AFT":
        st = replace(st, boats="DAVITS")
        words.append("Free fall needs the house aft: two boats in davits instead")
    return st, words


def random_setup(seed: int, base: Setup = SHIP_TODAY, keep_paint: bool = False, keep_setup: bool = False) -> Setup:
    """Another ship from a number. What is kept stays as in ``base``; the paint never comes out the same."""
    rng = random.Random(int(seed))
    st = base
    if not keep_paint:
        st = with_scheme(st, rng.choice([s[0] for s in SCHEMES if s[0] != base.scheme]))
        name = rng.choice([n for n in NAMES if n != base.name])
        st = replace(st, name=name, logo=0.0)
    if not keep_setup:
        aft = rng.random() < 0.4
        length = float(rng.choice((0, 0, 48, 56, 64, 72, 80, 90, 100, 115, 130, 150)))
        st = replace(st, length=length, house_at="AFT" if aft else "FORE",
                     helideck=(length or 78.0) >= 70.0 and rng.random() < 0.4,
                     crane_n=rng.choice(("NONE", "ONE", "ONE", "TWO") if (length or 78.0) >= 70.0 else ("NONE", "ONE")),
                     edge=rng.choice(("RAIL", "BULWARK")), cargo_rail=rng.random() < 0.45,
                     boats=rng.choice(("DAVITS", "FREEFALL", "FREEFALL") if aft else ("DAVITS", "DAVITS", "RESCUE")),
                     funnels=rng.choice([c[0] for c in CHOICES["funnels"]]))
        if st.shape == base.shape:                       # (the very same ship again: at least another funnel)
            others = [c[0] for c in CHOICES["funnels"] if c[0] != base.funnels]
            st = replace(st, funnels=rng.choice(others))
    return st


def to_data(st: Setup) -> dict:
    """Plain data of what differs from today's ship ({}: nothing)."""
    out = {}
    for k, v in asdict(st).items():
        today = getattr(SHIP_TODAY, k)
        if k in PAINT_KEYS and all(abs(a - b) < 1e-5 for a, b in zip(v, today)):
            continue                                     # (Blender keeps 32-bit numbers)
        if v != today:
            out[k] = [round(float(c), 5) for c in v] if isinstance(v, tuple) else v
    return out


def from_data(data) -> Setup:
    """A ``Setup`` from ``to_data``; what cannot be read is as today's."""
    out = {}
    for f in fields(Setup):
        v = data.get(f.name) if isinstance(data, dict) else None
        today = getattr(SHIP_TODAY, f.name)
        try:
            if v is None:
                continue
            if f.name in PAINT_KEYS:
                v = tuple(min(1.0, max(0.0, float(c))) for c in v)
                if len(v) != 3:
                    continue
            elif isinstance(today, bool):
                v = bool(v)
            elif isinstance(today, float):
                v = float(v)
                if not v == v:
                    continue
            elif f.name in CHOICES:
                if v not in {c[0] for c in CHOICES[f.name]}:
                    continue
            elif f.name == "scheme":
                if v not in SCHEME and v not in (COMPANY, OWN):
                    continue
            else:
                v = clean_name(str(v))
        except (TypeError, ValueError):
            continue
        out[f.name] = v
    if out.get("length"):
        out["length"] = min(LENGTH_MAX, max(LENGTH_MIN, out["length"]))
    return Setup(**out)
