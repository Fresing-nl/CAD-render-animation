"""The wake on the web 3D page (task 0844a): what the project's water shows behind the vessel (``wake.py``) as the page's
block – ``core/web3d_wake.py`` says what is in it, ``web/fr_wake.js`` draws it.

``has`` = the tick "Wake" beside Export… shows; ``block`` = for one export (nothing is changed or kept in the project).
The wake of a vessel that sails along a line of her own (``wake.TRACKS``) goes along with her (``sails``: the page's Sailing vessels,
task 0844b); on a page where she lies still it stays behind.
"""

from __future__ import annotations

import numpy as np

from ..core import sea as sea_core
from ..core import web3d_wake as core
from . import wake

PICTURE = core.PICTURE
KINDS = ("straight", "map")
OLD_FOAM = (0.75, 0.78, 0.8)         # the page's own Calm and Rough: their white (fr_page.js)


def has(scene) -> bool:
    """The project's water shows a wake (cheap: asked at every redraw)."""
    return wake.shown(scene) in KINDS and wake.kind_now(scene) in KINDS


def look(sea: dict) -> dict:
    """How the page draws the fields: ``blender/wake.py``'s constants and the water's own colours."""
    own = bool(sea.get("rows"))
    deep, glow = (sea["deep"], sea["scatter"]) if own else (sea_core.DEEP, sea_core.SCATTER)
    milky, lane = wake.lane_colours(deep, glow)
    return {"cell": wake.WOBBLE_CELL, "damp": list(wake.DAMP), "milky": [float(v) for v in milky],
            "lane": [float(v) for v in lane],
            "k": {"ARM_LEVEL": list(wake.ARM_LACE["level"]), "ARM_EDGE": list(wake.ARM_LACE["edge"]),
                  "ARM_WHITE": wake.ARM_LACE["white"], "LACE_FROM": list(wake.LACE_FROM), "STREAK": wake.STREAK[2], "PATCH": wake.PATCH[1],
                  "CAPS_GONE": list(wake.CAPS_GONE), "FAR": list(wake.FAR), "CALM_RIPPLES": wake.CALM["ripples"],
                  "CALM_GLOSS": wake.CALM["gloss"], "CALM_TILES": wake.CALM["tiles"],
                  "FOAM": [float(v) for v in (sea_core.FOAM if own else OLD_FOAM)]}}


def _foam_fade(scene, sea: dict) -> float:
    from . import surroundings
    own = getattr(scene.fresing, "sea", None)
    return float(own.foam_fade) if sea.get("rows") and own is not None else surroundings.WAKE_FADE


def block(scene, sea: dict | None, sails: bool = False) -> tuple[dict, bytes | None] | None:
    """(the page's ``wake``, its packed picture or None) for the page's ``sea``; None: no wake, or one that stays behind."""
    from ..core import wake as W
    from . import vessel_work
    lay = vessel_work.stored_layout(scene)
    if sea is None or lay is None or not has(scene):
        return None
    hull = W.Hull(length=2.0 * float(lay["hl"]), hb=float(lay["hb"]), foam_fade=_foam_fade(scene, sea),
                  trail=wake.trail(scene))
    if hull.trail <= 0.0:
        return None
    picture = None
    if wake.kind_now(scene) == "map":
        f = wake.film(scene)
        tr, moves = wake.track_of(scene, int(f["end"]), float(f["fps"]))
        if tr is None or moves and not sails:
            return None
        got = core.of_passages(tr, hull, np.arange(1, int(f["end"]) + 1) / float(f["fps"]))
        if got is None:
            return None
        out, picture = got
        if moves:                                     # task 0844b: it lies along her line – gone when she does not sail there
            out["sails"] = True
        from . import web3d
        if web3d.include_animation(scene):            # (its length: the page of a film in which only the water moves)
            out["plays"] = (scene.frame_end - scene.frame_start) / float(f["fps"])
    else:
        out = core.straight(hull, vessel_work.speed_now(scene), lay["mid"], lay.get("sign", 1.0),
                            lay.get("cur") or (0.0, 0.0), bool(lay.get("trail")))
        if out is None:
            return None
    out["look"] = look(sea)
    return out, picture
