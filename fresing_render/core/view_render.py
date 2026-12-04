"""Render this view's own settings (task 0467) – no Blender: the choices of its window and the picture size they give.

The window (``blender/render_view_settings.py``) offers Quality, Size, Shape, Light, Denoise, File and Save to. They are
used for that one picture only: the Picture's settings (Make > Picture) are never changed. The last choice is kept in
the project (``scene.fresing.view_render``); before the first one the window starts from the Picture's settings.

Every list has fixed numbers: Blender stores an enum by its number (``tests/data/compat/fields.json`` freezes them).
"""

from __future__ import annotations

import math

from . import presets, studio

QUALITY_ITEMS = [
    ("draft", "Draft", "A quick check at half size", 0),
    ("preview", "Preview", "Full size, a bit grainy", 1),
    ("final", "Final", "Clean: for most pictures", 2),
    ("best", "Best", "Very clean for big prints; slow", 3),
]
QUALITY_NAMES = {k: label for k, label, _d, _n in QUALITY_ITEMS}

PICTURE = "PICTURE"
SIZE_ITEMS = [(PICTURE, "As the Picture", "As many pixels as the Picture (Make > Picture) has", 0)] + [
    (key, spec["label"], f"{spec['short']} pixels on the short side", n + 1)
    for n, key in enumerate(("preview", "hd", "qhd", "4k", "8k"))
    for spec in (presets.RESOLUTIONS[key],)
]

VIEW = "VIEW"
SHAPE_ITEMS = [
    (VIEW, "Same shape as the view", "The picture has the 3D view's shape: exactly what the view shows", 0),
    (PICTURE, "The Picture's shape", "The Picture's shape (16:9, A4 …): fitted round the view, so a little more shows "
                                     "at the sides or above and below", 1),
]

SCENE = "SCENE"
LIGHT_ITEMS = [(SCENE, "As the scene", "The light the scene has now (5 Scene & Render)", 99)] + [
    (key, label, desc, num) for key, label, desc, num in studio.LIGHT_ITEMS]

FILE_ITEMS = [
    ("PNG", "PNG", "Best quality, keeps a transparent background", 0),
    ("JPEG", "JPEG", "Small files for e-mail and web; no transparency", 1),
]

PERCENT = {"draft": 50, "preview": 100, "final": 100, "best": 100}      # as render.QUALITY


def _even(x: float) -> int:
    return max(16, int(round(x / 2.0)) * 2)


def full_size(choice_size: str, shape: str, picture: tuple, view_aspect: float | None) -> tuple:
    """(width, height) in pixels before the quality's percentage.

    ``picture`` = the Picture's (width, height); ``view_aspect`` = the view's width / height (None: camera view or no
    view – the Picture's shape is used). "As the Picture" keeps the Picture's pixel count (its exact size when the
    shape is the Picture's); a size choice gives the short side."""
    pw, ph = max(1, int(picture[0])), max(1, int(picture[1]))
    aspect = pw / ph if shape != VIEW or not view_aspect or view_aspect <= 0 else float(view_aspect)
    if choice_size == PICTURE:
        if shape != VIEW or not view_aspect:
            return pw, ph
        area = pw * ph
        return _even(math.sqrt(area * aspect)), _even(math.sqrt(area / aspect))
    short = presets.RESOLUTIONS.get(choice_size, presets.RESOLUTIONS["hd"])["short"]
    if aspect >= 1.0:
        return _even(short * aspect), short
    return short, _even(short / aspect)


def saved_size(full: tuple, quality: str) -> tuple:
    """The size that is saved: Draft renders at half size."""
    pct = PERCENT.get(quality, 100)
    return max(1, full[0] * pct // 100), max(1, full[1] * pct // 100)


def view_aspect(window_matrix) -> float | None:
    """The 3D view's width / height from its projection (perspective and orthographic alike): m[1][1] / m[0][0]."""
    try:
        a, b = float(window_matrix[0][0]), float(window_matrix[1][1])
    except (TypeError, IndexError, ValueError):
        return None
    if a == 0 or not math.isfinite(a) or not math.isfinite(b):
        return None
    r = b / a
    return r if r > 0 else None


def size_words(w: int, h: int) -> str:
    return f"{w} × {h}"


def picture_line(saved: tuple, quality: str) -> str:
    """B4 row 8: the status-bar line before Render image / F12 / Make > Picture starts."""
    return (f"Picture settings: {size_words(*saved)}, {QUALITY_NAMES.get(quality, quality.title())} – change them "
            "under Make > Picture")


def view_line(saved: tuple, quality: str) -> str:
    """The status-bar line before Render this view starts."""
    return f"Render this view: {size_words(*saved)}, {QUALITY_NAMES.get(quality, quality.title())}"
