"""Rounded edges in the picture (task 0855b, study 0676 fix E): how wide, and in which qualities. No Blender.

CAD edges are razor sharp; a real one is broken by a fraction of a millimetre to a few, and a line of light runs along
it. The picture rounds the *shading* there, never the shape. The width follows the picture: about one pixel at the
model, so the line shows on a whole crane and on a close-up alike."""

from __future__ import annotations

#: the render qualities that draw them: Draft, Preview and the Live preview stay as quick as they were
QUALITIES = ("final", "best")
MIN_RADIUS = 0.001        # m: never less than this on a part of 50 mm and more
PIXELS = 1.5              # the radius in pixels of the picture, where that is more than MIN_RADIUS (it reads as a line one
                          # to two pixels wide; tried 1, 1.5 and 2.5 on the crane and the mill)
SHARE_LONG = 0.02         # … and never more than this share of the part's longest side (1 mm at 50 mm)
SHARE_THIN = 0.4          # … nor of its thinnest (a 3 mm sheet: 1.2 mm)
SAMPLES = 4               # rays per look at a surface (Cycles' Bevel node)


def wanted(on: bool, quality: str) -> bool:
    """Does a picture of this quality draw them, in a project whose tick is ``on``?"""
    return bool(on) and quality in QUALITIES


def radius(distance: float, pixel_angle: float, size=None) -> float:
    """The radius (m) at a point ``distance`` from the camera on a part whose box is ``size`` (three sides, m; None =
    not known). The shader's nodes (``blender/round_edges.py``) work out the same: change both."""
    r = max(MIN_RADIUS, PIXELS * float(distance) * float(pixel_angle))
    if size is not None and max(size) > 0.0:
        r = min(r, SHARE_LONG * max(size), SHARE_THIN * min(size))
    return r
