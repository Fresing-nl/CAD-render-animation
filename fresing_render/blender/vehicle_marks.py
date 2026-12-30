"""What stands large on the side of a train (task 0905b): the Fr emblem, the user's own logo or a word – a picture laid on the skin, as a company's logo on a truck is
(``vehicles._logo``). Its place is the shape's (``Model.logo``), its colour whatever can be read on the paint there. The numbers and names: ``core/vehicles/words.py``."""
from __future__ import annotations

import bpy
import numpy as np

from ..core.vehicles import own, paint, spec as SP

WHITE, DARK = (.80, .80, .79), (.010, .011, .013)


def choice(sp: dict) -> str | None:
    """"fr", "logo", "word", "none"; None = this vehicle has no such choice."""
    if SP.field_of(sp, "mark") is None:
        return None
    m, pt = SP.value(sp, "mark"), sp.get("paint") or {}
    if m == "word" and not sp.get("word"):
        return "none"
    return "logo" if m == "fr" and pt.get("scheme") == "company" and pt.get("kit") else m


def ink(sp: dict, place) -> tuple:
    """White or near black, whichever stands out more from all of the paint under this place."""
    _side, x, z, w, h, _y = place[:6]
    n = paint.numbers(sp)
    ground = [paint.light(paint.colour_at(n, x + a * w * .3, 1.2, z + b * h * .4, zone=1)) + .05 for a in (-1, -.5, 0, .5, 1) for b in (-1, 0, 1)]
    return max((WHITE, DARK), key=lambda c: min(max(g, paint.light(c) + .05) / min(g, paint.light(c) + .05) for g in ground))


def picture(sp: dict, place):
    """The picture that stands on this vehicle's side, or None."""
    m = choice(sp)
    c = ink(sp, place) if m in ("fr", "word", "logo") else None
    if m == "word":
        return _word(sp["word"], c)
    if m == "logo":
        kit = (sp.get("paint") or {}).get("kit")
        img = _own_logo(kit, c)
        return img if kit or img is not None else _emblem(c)
    return _emblem(c) if m == "fr" else None


def _hex(c) -> str:
    from ..core import brand
    return brand.linear_to_hex(c)


def _kit_names():
    from ..core import brand
    from . import locations
    return (k.name for f in locations.paths("brand_kits") for k in brand.list_kits(f))


own.kit_names = _kit_names


def _own_logo(kit, c):
    from . import vehicles
    name = str(kit or next(_kit_names(), ""))
    if not name:
        return None
    if kit and name not in _kit_names():
        # Different names can share a file stem. Only a picture sent under this exact name can stand in for the kit.
        from . import ops_truck_page
        path = ops_truck_page.sent_logo(name)
        if not path:
            return None
        img = bpy.data.images.load(path, check_existing=True)
        if not img.packed_file:
            img.pack()
        return img
    return vehicles._company_picture(name, _hex(c))


def _image(name: str, layers) -> object:
    """A picture of flat colours: ((cover h x w, rows from the bottom, linear colour), …)."""
    h, w = layers[0][0].shape
    a = np.max([m for m, _c in layers], 0)
    rgb = np.zeros((h, w, 3))
    for m, c in layers:                                               # (each colour also under the soft edge of its shape, or a dark rim would show)
        rgb = np.where((m > 0)[..., None], np.array(c), rgb)
    img = bpy.data.images.new(name[:63], w, h, alpha=True, float_buffer=False)
    img.colorspace_settings.name = "sRGB"
    s = np.where(rgb <= .0031308, rgb * 12.92, 1.055 * np.clip(rgb, 0, None) ** (1 / 2.4) - .055)
    img.pixels.foreach_set(np.dstack([s, a]).astype(np.float32).ravel())
    img.update()
    img.pack()
    return img


def _emblem(c):
    """The Fr mark: letters in the ink, the swoosh in its green."""
    name = f"FR vehicle emblem {'white' if c[0] > .5 else 'dark'}"
    img = bpy.data.images.get(name)
    if img is None:
        from ..core.decal_art import coverage
        from ..core.vehicles import looks
        from ..core.vehicles.parts import FR_LETTERS, FR_SWOOSH, _path
        w, h, k = 660, 500, 2.0
        flat = lambda d: [q * [1, -1] * k + [(w - 317 * k) / 2, (h - 242 * k) / 2] for q in _path(d, 24)]              # noqa: E731
        img = _image(name, [(coverage(flat(FR_LETTERS), w, h)[::-1], c), (coverage(flat(FR_SWOOSH), w, h)[::-1], looks.PLAIN["mark_green"][0])])
    return img


def _word(text: str, c):
    name = f"FR vehicle word {'white' if c[0] > .5 else 'dark'} {text}"
    img = bpy.data.images.get(name[:63])
    if img is None:
        from ..core import decal_art
        from .decals import glyph_source
        m = decal_art.text_art(glyph_source(), text.replace("|", " "), 160, 2048).masks[..., decal_art.INK].astype(float)
        img = _image(name, [((m / 255 if m.max() > 1.5 else m)[::-1], c)])
    return img
