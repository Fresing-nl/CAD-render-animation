"""Use explicit map identities and the fitted ground. Never guess a landmark from shape."""

import math

import numpy as np

from .. import real_shapes, real_water
from . import CATALOGUE, build

IDS = {v.wikidata: k for k, v in CATALOGUE.items()}
NAMES = {v.name.casefold(): key for key, v in CATALOGUE.items()}
NAMES.update(
    {
        "tour eiffel": "eiffel",
        "cheops-pyramide": "khufu",
        "khufu's pyramid": "khufu",
        "erasmus bridge": "erasmus",
        "brandenburger tor": "brandenburg",
        "arc de triomphe de l'étoile": "arc",
        "torre di pisa": "pisa",
        "colosseo": "colosseum",
    }
)
# The footprint determines the local axes. Height, when supplied, sets scale.
SIZES = {
    "eiffel": (125, 330),
    "khufu": (230.33, 138.5),
    "arc": (44.82, 49.54),
    "brandenburg": (62.5, 26),
    "pisa": (15.484, 56.67),
    "atomium": (86, 102),
    "colosseum": (189, 48),
}


def match(tags, country=""):
    """An explicit foreign identifier overrules a similar name."""
    code = tags.get("bridge:wikidata") or tags.get("wikidata")
    if code:
        return IDS.get(code)
    for field in ("bridge:name", "name", "name:en"):
        key = NAMES.get(str(tags.get(field, "")).strip().casefold())
        if key and country.upper() == CATALOGUE[key].country:
            return key


def from_map(thing, local=None, *, country="", level=0.0, levels=None, outline=None, edits=None, detail="normal"):
    """Thing from q, or projected dictionary if local is None. A bridge needs a
    complete straight centre line. Pass the fitted line/ring via outline.
    """
    get = thing.get if isinstance(thing, dict) else lambda k, d=None: getattr(thing, k, d)
    tags = get("tags", {})
    options = (edits or {}).get(get("id"), {})
    if options.get("delete"):
        return
    key = options.get("landmark", match(tags, country))
    if key not in CATALOGUE:
        return
    deck = CATALOGUE[key].deck
    if outline is None:
        rings = get("rings", [])
        outline = get("points") if deck else rings[0] if len(rings) else None
        if outline is not None and local is not None:
            outline = np.column_stack(local.xy(*np.asarray(outline).T))
    p = np.asarray(outline, float)
    if p.ndim != 2 or p.shape[1] != 2 or len(p) < (2 if deck else 3) or not np.isfinite(p).all():
        return
    guesses = []
    if deck:
        length, width, road = deck
        delta = p[-1] - p[0]
        span = np.linalg.norm(delta)
        if not 0.85 * length <= span <= 1.15 * length:
            return
        lateral = (p - p[0]) @ np.array([delta[1], -delta[0]]) / span
        if np.max(np.abs(lateral)) > width / 3 or np.any(np.diff(p, axis=0) @ delta < 0):
            return
        turn = math.atan2(delta[1], delta[0])
        centre = (p[-1] + p[0]) / 2
        scale = span / length
        if levels is not None:
            if abs(levels[0] - levels[1]) > 0.05 * span:
                return
            level = np.mean(levels) - road * scale
            guesses.append("Water datum estimated from the fitted road ends.")
    else:
        c, s, u, v, w, h = real_shapes.box_of(p)
        turn = math.atan2(s, c)
        if h - v > w - u:
            turn += math.pi / 2
        centre = real_shapes.turn_back([[(u + w) / 2, (v + h) / 2]], c, s)[0]
        size, height = SIZES[key]
        extent = max(w - u, h - v)
        if min(w - u, h - v) < 0.1:
            return
        measured = real_water.metres(tags.get("height"))
        scale = measured / height if measured else extent / size
        if not 0.1 <= scale <= 3 or not 0.55 <= extent / (scale * size) <= 1.8:
            return
        if not measured:
            guesses.append("Scale estimated from the fitted outline.")
        guesses.append("Front estimated from the main axis of the outline.")
    if not deck and "direction" in tags:
        try:
            bearing = float(tags["direction"])
            if math.isfinite(bearing):
                turn = math.radians(90 - bearing)
        except (TypeError, ValueError):
            pass
    model = build(
        key,
        detail,
        at=options.get("at", [*centre, level]),
        turn=options.get("turn", turn),
        scale=options.get("scale", scale),
        opening=options.get("opening", 0),
        edits=options.get("parts"),
        seed=options.get("seed", 1),
    )
    if deck and levels is not None and not options.keys() & {"at", "turn", "scale"}:
        # A linear grade joins the existing road without touching the river
        # or any lower road.
        grade = (levels[1] - levels[0]) / span
        for part in model.parts.values():
            co = part["co"]
            co[:, 2] += ((co[:, :2] - centre) @ (delta / span)) * grade
        for end, z in zip(model.ends, levels):
            end["line"][2] = end["level"] = float(z)
    model.guesses.extend(guesses)
    return model
