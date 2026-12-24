"""Ship and quay (task 0859h). No Blender. mm.

**Sizes:** the kinds here are pieces that are cut and welded to what is typed: **no standard sets their sizes, so the
proportions and the start values are ours** and no size is offered as "one that exists". The ladder rung's least width,
400 mm, is what ``core/workshop_mezz.py`` reads for EN ISO 14122-4 (makers' pages). **The padeye is steel only: it has
no rating, no safe load and no check** (rated ones are 0825a's).
"""
from __future__ import annotations

from . import Arrow, Field, Kind, Typed, num, say
from .shapes import Copies, Plate, R, T, Turn, arc, bar, circle, line, poly


def _upright(segs, t, y=0.0, holes=()):
    """A plate standing in x (along) and z (up), ``t`` thick about ``y``: the outline is drawn as (x, z)."""
    return Plate(segs, -t / 2, t / 2, holes=list(holes), m=T(0, y, 0) @ R("x", 90))


class SeaPlate(Kind):
    """A doubler plate welded on the deck, holes for the welds in it: its underside on the deck."""
    id, label, set = "sea_plate", "Sea-fastening plate", "Ship and quay"
    words = ("doubler", "doubler plate", "weld plate", "deck plate", "zeevast", "lasplaat", "Laschplatte", "Dopplung")
    start = {"length": 500, "width": 300, "thick": 20}
    fields = (Field("length", "Length", 80, 3000, step=10), Field("width", "Width", 80, 2000, step=10),
              Field("thick", "Thickness", 5, 80, step=1))
    places = ("face",)
    tries = ("500 x 300 x 20", "800 x 400 x 30")

    def parts(self, s):
        a, b, t = s["length"] / 2, s["width"] / 2, s["thick"]
        e = min(a, b)
        c = 0.15 * e
        outline = poly((-a, -b, c), (a, -b, c), (a, b, c), (-a, b, c))
        hole = min(25.0, 0.18 * e)
        xs, ys = a - 3 * hole, b - 3 * hole
        holes = [(x * xs, y * ys, hole) for x in (-1, 1) for y in (-1, 1)] if min(xs, ys) > 1.5 * hole else []
        return {"": {"Plate": ("steel", [Plate(outline, 0, t, holes=holes)])}}

    def arrows(self, s):
        return [Arrow("length", (s["length"] / 2, 0, s["thick"]), (1, 0, 0), s["length"], 2.0, "Length"),
                Arrow("width", (0, s["width"] / 2, s["thick"]), (0, 1, 0), s["width"], 2.0, "Width"),
                Arrow("thick", (0, 0, s["thick"]), (0, 0, 1), s["thick"], 1.0, "Thickness")]


class Stopper(Kind):
    """A block that keeps cargo from sliding: a face plate across +x, two brackets behind it, on a base plate."""
    id, label, set = "stopper", "Sea-fastening stopper", "Ship and quay"
    words = ("stopper", "cargo stopper", "end stopper", "stootblok", "aanslag", "Stopper", "Anschlag")
    start = {"width": 250, "height": 200, "depth": 250, "thick": 20}
    fields = (Field("width", "Width", 80, 1500, step=10), Field("height", "Height", 60, 1000, step=10),
              Field("depth", "Depth", 80, 1500, step=10), Field("thick", "Plate", 6, 60, step=1))
    places = ("face",)
    tries = ("250 x 200 x 250 x 20", "400 x 300")

    def fix(self, s):
        o, notes = dict(s), []
        most = int(min(o["width"] / 6, o["height"] / 4, o["depth"] / 4))
        if o["thick"] > max(6, most):
            o["thick"] = max(6, most)
            notes.append(f"Plate: held at {num(o['thick'])} mm, the most in a stopper this small")
        return Typed(o, say(*notes))

    def parts(self, s):
        w, h, d, t = s["width"], s["height"], s["depth"], s["thick"]
        base = Plate(poly((-d / 2, -w / 2), (d / 2, -w / 2), (d / 2, w / 2), (-d / 2, w / 2)), 0, t)
        face = Plate(poly((d / 2 - 2 * t, -w / 2), (d / 2 - t, -w / 2), (d / 2 - t, w / 2), (d / 2 - 2 * t, w / 2)), t, t + h)
        x0, x1 = -d / 2 + t, d / 2 - 2 * t
        gusset = poly((x0, t), (x1, t), (x1, t + 0.9 * h), (x1 - 0.15 * (x1 - x0), t + 0.9 * h), (x0, t + 0.15 * h))
        sides = [_upright(gusset, t, y) for y in (-w / 2 + 1.5 * t, w / 2 - 1.5 * t)]
        return {"": {"Base plate": ("steel", [base]), "Face plate": ("steel", [face]), "Brackets": ("steel", sides)}}

    def arrows(self, s):
        return [Arrow("width", (0, s["width"] / 2, s["thick"]), (0, 1, 0), s["width"], 2.0, "Width"),
                Arrow("height", (s["depth"] / 2 - 1.5 * s["thick"], 0, s["thick"] + s["height"]), (0, 0, 1), s["height"], 1.0,
                      "Height"),
                Arrow("depth", (s["depth"] / 2, 0, s["thick"] / 2), (1, 0, 0), s["depth"], 2.0, "Depth")]


class DeckPadeye(Kind):
    """A lug welded on a deck: an eye plate with a round top, the hole along y, a cheek plate on each side."""
    id, label, set = "deck_padeye", "Deck padeye", "Ship and quay"
    words = ("padeye", "pad eye", "lashing eye", "lug", "hijsoog", "sjoroog", "Augplatte", "Anschlagauge")
    start = {"hole": 45, "height": 150, "thick": 25, "base": 220}
    fields = (Field("hole", "Hole", 12, 250, step=1), Field("height", "Hole height", 30, 800, step=5,
                                                           tip="From the deck to the middle of the hole"),
              Field("thick", "Plate", 6, 120, step=1), Field("base", "Foot length", 40, 1200, step=10))
    places = ("face",)
    tries = ("45 x 150 x 25", "65 x 200 x 35 x 300")
    looks = {}

    def fix(self, s):
        o, notes = dict(s), []
        least = round(1.1 * o["hole"], 1)
        if o["height"] < least:
            o["height"] = least
            notes.append(f"Hole height: held at {num(o['height'])} mm, so the hole clears the deck")
        least = round(2.2 * o["hole"], 1)
        if o["base"] < least:
            o["base"] = least
            notes.append(f"Foot length: held at {num(o['base'])} mm, so there is steel round the hole")
        return Typed(o, say(*notes))

    def notes(self, s):
        return "Steel only: no safe load is worked out"

    def parts(self, s):
        hole, h, t, b = s["hole"], s["height"], s["thick"], s["base"] / 2
        r = 1.05 * hole                                                  # the eye's radius round its hole
        top = [line((-b, 0), (b, 0)), line((b, 0), (r, h)), arc((0, h), r, 0, 180), line((-r, h), (-b, 0))]
        eye = _upright(top, t, holes=[(0, h, hole / 2)])
        cheeks = [_upright(circle(0.92 * r, (0, h)), 0.3 * t, y * 0.65 * t, holes=[(0, h, hole / 2)]) for y in (-1, 1)]
        return {"": {"Eye plate": ("steel", [eye]), "Cheek plates": ("steel", cheeks)}}

    def arrows(self, s):
        return [Arrow("height", (0, 0, s["height"]), (0, 0, 1), s["height"], 1.0, "Hole height"),
                Arrow("base", (s["base"] / 2, 0, 0), (1, 0, 0), s["base"], 2.0, "Foot length")]


class HullRungs(Kind):
    """Rungs welded to a hull: each a bent round bar standing off the plate. The plate is z = 0, z comes out of it and
    y goes up the ladder; the first rung is at y = 0."""
    id, label, set = "hull_rungs", "Ladder rungs for a hull", "Ship and quay"
    words = ("rungs", "step irons", "ladder", "climbing", "sporten", "klimbeugels", "Steigeisen", "Sprossen")
    start = {"count": 8, "width": 450, "spacing": 300, "standoff": 150, "bar": 25}
    fields = (Field("count", "Rungs", 1, 60, unit="", whole=True), Field("width", "Width", 400, 800, step=10),
              Field("spacing", "Spacing", 200, 350, step=5), Field("standoff", "From the plate", 100, 300, step=5),
              Field("bar", "Bar", 16, 40, step=1))
    places = ("face",)
    tries = ("8 x 450 x 300", "12 x 500")

    def parts(self, s):
        w, out, d = s["width"] / 2, s["standoff"], s["bar"]
        one = bar([(-w, 0, -2), (-w, 0, out), (w, 0, out), (w, 0, -2)], d / 2, bend=1.6 * d)
        many = Copies(one, [T(0, k * s["spacing"], 0) for k in range(int(s["count"]))])
        return {"": {"Rungs": ("galvanised", [many])}}

    def arrows(self, s):
        top = (s["count"] - 1) * s["spacing"]
        return [Arrow("width", (s["width"] / 2, 0, s["standoff"]), (1, 0, 0), s["width"], 2.0, "Width"),
                Arrow("standoff", (0, 0, s["standoff"]), (0, 0, 1), s["standoff"], 1.0, "From the plate"),
                Arrow("spacing", (0, s["spacing"], s["standoff"]), (0, 1, 0), s["spacing"], 1.0, "Spacing")]


KINDS = (SeaPlate(), Stopper(), DeckPadeye(), HullRungs())
