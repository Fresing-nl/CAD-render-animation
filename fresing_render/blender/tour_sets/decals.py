"""Test tour set "decals": Logos and stickers – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

from ..tour import Build, LOOK, _camera, _check, _look, _ob, _shot, _surround, stop, tour_set


@tour_set("decals", "Logos and stickers", "test_decals_r.step", added="0.2.47", changed="0.2.370", order=40)
def build_decals(b: Build):
    from .. import decals, welds
    sc = b.scene
    _look("PRODUCT")
    panel, barrel = _ob(sc, "PANEL"), _ob(sc, "BARREL")
    # task 0235: real size – a 1.2 x 0.8 m door panel and a 200 l drum; faces are found by where they lie
    top = welds.face_at(panel, (0.6, 0.4, 0.02), (0, 0, 1))
    side = _round_face(barrel)
    _check(top >= 0 and side >= 0, "the panel's top or the drum's round face was not found")
    warn = decals.add(panel, top, (0.90, 0.40, 0.02), (0, 0, 1), "STICKER", sticker="WARN_GENERAL")
    text = decals.add(panel, top, (0.30, 0.40, 0.02), (0, 0, 1), "TEXT", text="LEARNING HUB")
    hot = decals.add(barrel, side, (0.207, -0.207, 0.45), (0.7071, -0.7071, 0), "STICKER", sticker="WARN_HOT")
    for it, w in ((warn, 0.28), (text, 0.40), (hot, 0.22)):     # sized for a panel and a drum seen across a hall
        it.width = w
        it.height = max(w * it.aspect, 0.01)
    _surround(b, "FACTORY")                         # task 0235: the machine hall, so the drums and the panel stand
    _camera(b, "ISO", "Tour view")                  # in a workshop
    _shot(b, "@decals")


def _round_face(ob) -> int:
    """The CAD face of a part that a decal wraps round (the biggest one that does), -1 if none."""
    from .. import decals, faces
    n = len(faces.face_starts(decals.cad_mesh(ob))) - 1
    for f in range(max(n, 0)):
        if decals.wraps_round(ob, f):
            return f
    return -1


def _check_decals(scene):
    import bpy

    from .. import decals
    shown = [o for o in bpy.data.objects if decals.is_decal(o)]
    _check(len(shown) >= 3, f"only {len(shown)} decals on the model")
    return f"{len(shown)} decals"


stop("decals", LOOK, "decals", "Logos and stickers",
     "A yellow warning sticker and the text LEARNING HUB lie flat on a 1.2 m door panel; a 'hot surface' sticker is "
     "wrapped round each 200 l drum, in a machine hall.", where="3 Looks > Logos & stickers", check=_check_decals, since="0.2.47",
     order=60)
