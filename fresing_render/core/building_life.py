"""Age, care and what people add (task 1018a): a layer over a building of any kind and style. Nothing of it is stored but
the building's year, its care and what was changed by hand: the rest is worked out from the building's number, the same on
every PC. Pure Python.

    things(b)              [Thing]: awnings, dishes, washing, solar panels, a scaffold …
    wear(b)                {"dirt", "moss", "fade", "damp", "repairs"}: 0 … 1, for the looks
    behind(b, slot)        what one sees behind a window: curtain, lamp and its hours, how deep the room is

Take one away or put one there by hand: ``building_gen.change(b, "things/main/0/1/2", "awning")`` ("" = nothing there).
"""

from __future__ import annotations

from dataclasses import dataclass

from . import building as B
from . import building_kinds as K
from . import building_shape as S
from . import building_styles as ST

# what: (where, the uses it is for ("" = all), how often with the care new, lived in, old, run down, renovated)
WHAT = {
    "awning": ("window", "home shop", (0.02, 0.05, 0.05, 0.02, 0.04)),
    "shutters closed": ("shutters", "", (0.05, 0.18, 0.22, 0.35, 0.10)),
    "aircon": ("window", "home shop work", (0.01, 0.03, 0.06, 0.09, 0.02)),
    "flower box": ("window", "home shop", (0.02, 0.06, 0.05, 0.0, 0.05)),
    "boarded": ("window", "", (0.0, 0.0, 0.0, 0.10, 0.0)),
    "broken pane": ("window", "", (0.0, 0.0, 0.003, 0.06, 0.0)),
    "washing": ("balcony", "home shop", (0.05, 0.14, 0.18, 0.20, 0.08)),
    "plants": ("balcony", "home shop", (0.15, 0.30, 0.25, 0.05, 0.25)),
    "chairs": ("balcony", "home shop", (0.30, 0.35, 0.25, 0.10, 0.35)),
    "dish": ("balcony", "home shop", (0.01, 0.06, 0.10, 0.14, 0.02)),
    "sign": ("shop", "", (0.9, 0.9, 0.85, 0.4, 0.9)),
    "solar": ("slope", "home farm public store", (0.35, 0.12, 0.03, 0.0, 0.30)),
    "roof window": ("slope", "home shop", (0.25, 0.20, 0.10, 0.05, 0.40)),
    "antenna": ("roof", "home shop farm", (0.05, 0.25, 0.45, 0.45, 0.08)),
    "vents": ("flat", "home shop work public store", (0.8, 0.8, 0.8, 0.7, 0.8)),
    "climber": ("front", "home farm public", (0.0, 0.03, 0.08, 0.10, 0.02)),
    "scaffold": ("front", "", (0.02, 0.008, 0.01, 0.0, 0.05)),
}

# dirt, moss, fade, damp, repairs with the care new, lived in, old, run down, renovated
WEAR = {"dirt": (0.05, 0.35, 0.60, 0.90, 0.15), "moss": (0.0, 0.20, 0.50, 0.75, 0.05), "fade": (0.0, 0.30, 0.60, 0.80, 0.05),
        "damp": (0.0, 0.12, 0.35, 0.75, 0.08), "repairs": (0.0, 0.10, 0.35, 0.45, 0.30)}


@dataclass
class Thing:
    what: str
    slot: str                 # "main/0/2/1" a window · "main/0" a wall · "main" a roof
    number: float             # 0 … 1: which of its kind, which colour, how far down …


def _care(b) -> int:
    return B.CARE.index(b.care) if b.care in B.CARE else 1


def _style_life(b) -> dict:
    return K.spec(b.kind, *ST._style_of(b)).get("life", {})


def things(b: B.Building) -> list:
    n, care = B.number_of(b), _care(b)
    use = K.spec(b.kind, *ST._style_of(b))["use"]
    more = _style_life(b)
    rate = {}
    for what, (where, uses, rates) in WHAT.items():
        if not uses or use in uses.split():
            rate.setdefault(where, []).append((what, min(0.97, rates[care] * more.get(what, 1.0))))
    shutters = {k for k in b.openings if ST.piece(b, k).get("shutters", "none") not in ("none", "roller")}
    out = []

    def draw(where: str, slot: str) -> bool:
        """At most one thing at a place."""
        x = B.place_number(n, slot + "/" + where)
        for what, r in rate.get(where, ()):
            if x < r:
                out.append(Thing(what, slot, B.place_number(n, slot + "/which")))
                return True
            x -= r
        return False

    for p in b.parts:
        for i, w in enumerate(p.walls):
            if w.role == "party" or not (w.gable or any(w.rows)):
                continue
            for o in B.openings(b, p, i):
                s = o.slot(p.id, i)
                if o.kind == "window":
                    if not (o.letter in shutters and draw("shutters", s)) and o.storey >= 0:
                        draw("window", s)
                elif o.kind == "balcony" and ST.piece(b, o.letter).get("balcony", {}).get("form") != "gallery":
                    draw("balcony", s)
                elif o.kind == "shop":
                    draw("shop", s)
            if w.role == "front" and p.body == "walls":
                draw("front", f"{p.id}/{i}")
        if p.body == "walls":
            if p.roof.type == "flat":
                if not p.on and sum(S.area(r) for r in B.rings(p)) > 40:
                    draw("flat", p.id)
            elif p.roof.type != "spire":
                draw("slope", p.id)
                if p.id == "main":
                    draw("roof", p.id)
    if b.things:
        out = [t for t in out if t.slot not in b.things]
        out += [Thing(what, s, B.place_number(n, s + "/which")) for s, what in b.things.items() if what]
    return out


def wear(b: B.Building) -> dict:
    n, care = B.number_of(b), _care(b)
    return {k: round(min(1.0, v[care] * (0.7 + 0.6 * B.place_number(n, k))), 3) for k, v in WEAR.items()}


def behind(b: B.Building, slot: str) -> dict:
    """What stands behind one window. ``lamp`` = (on, off) in hours of the evening, None = dark all night."""
    n = B.number_of(b)
    use = K.spec(b.kind, *ST._style_of(b))["use"]
    x, y, z, d = (B.place_number(n, f"{slot}/{k}") for k in ("curtain", "lamp", "hour", "deep"))
    if use in ("work", "public"):
        curtain = "none" if x < 0.6 else "blind half" if x < 0.85 else "blind"
        lamp = (16.5, 17.5 + 4 * z) if y < 0.75 else None
    elif use in ("farm", "store") and b.kind != "farm":
        curtain, lamp = "none", (17.0, 22.0) if y < 0.15 else None
    else:
        curtain = "none" if x < 0.18 else "open" if x < 0.6 else "net" if x < 0.78 else "half" if x < 0.88 else "closed"
        lamp = (17.0 + 2 * z, 21.5 + 3 * d) if y < 0.62 else None
    if b.care == "run down" and x < 0.5:
        curtain, lamp = "none", None
    return {"curtain": curtain, "lamp": lamp, "warm": round(z, 3), "deep": round(3.0 + 3.0 * d, 2)}
