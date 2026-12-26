"""Your floor plan under the floor (task 0619, Surroundings W1b; study 0571 §2.1).

The Workshop tab's first step, **Plan**: a picture, a PDF page or a DXF of the real workshop lies on the floor, 2 mm
up, so walls can be drawn over it (0620). Everything about it is in ``scene.fresing.maker.plan`` (``props.FRPlan``):

* **the choices** – file name, page, scale (``unit_m`` = metres per native unit), turn, place, fade, Show in the
  picture, the DXF layers ticked;
* **the plan packed in the project** (it opens on a client's PC): a photo as it came (``Image.pack``), a PDF page as its
  150 dpi picture (made here, packed as PNG) with its line art for snapping (``LINES`` on the picture), a DXF as its
  text (a Text datablock) + its drawn picture.

**The object** is one image empty ("FR plan") – drawn by Blender's overlay in every shading mode, never lit, never in a
render, cheap however big the model (one object; nothing here walks the scene: study 0468). Its place is the
placement: location (x, y, ``LIFT``), turn about z, scale ``unit_m``; the picture covers the native rectangle
(u0, v0, w, h). **Show in the picture** adds a child plane ("FR plan picture") with an emission material that renders;
it is never shown in the view (the empty is), and goes again when the tick goes.

**Native units:** a picture's / PDF page's pixels (y up), a DXF's metres (``core/dxf_read`` reads them in metres: it
lands to scale, ``unit_m`` 1). ``floor_lines`` gives 0620 the plan's lines on the floor in the format of
``core/dxf_read`` (layer, x0, y0, x1, y1) in metres.
"""

from __future__ import annotations

import math
import os

import bpy
import numpy as np

from ..core import dxf_read
from ..core import plan as P

NAME = "FR plan"                 # the image empty
TWIN = "FR plan picture"         # its render twin (only with Show in the picture)
LINES = "fr_plan_lines"          # on the picture: a PDF page's line art, float32 x0 y0 x1 y1 in pixels (y up)
TWIN_KEY = "fr_plan_twin"       # on the empty: its twin (an ID pointer)
LINES_ID = "fr_plan_lines_id"    # task 0701: on the plan's DXF text / picture: a new mark per plan and page (``_LINES``)
TAG = "fr_plan"                  # on the empty and its twin: what they are (the travel check, tests)
_QUIET = [0]                     # > 0 while load / remove set the choices themselves (their update calls wait)
_DRAWINGS: dict = {}             # text name -> (signature, Drawing): a DXF read again only when its text changed
_LINES: dict = {}                # task 0701: (scene, kind, text / picture, ticked layers) -> the plan's native lines –
#                                  Set the scale's snap at every mouse move and Draw walls' floor_lines never read the
#                                  packed DXF again (dropped at a load, an undo, a new plan, a layer ticked)
MOVED: list = []                 # task 0620b: [fn(scene, was, now)] – the plan was moved / turned / scaled (the walls
#                                  drawn over it follow: maker_workshop.follow_plan); not for a newly loaded plan
PREVIEW: list = []               # task 0620b: [fn(scene, place or None)] – Move / Turn show the plan at ``place`` for
#                                  the moment (None: it is back at its stored place)


def state(scene):
    return scene.fresing.maker.plan


def plan_object(scene):
    """The plan's empty, or None (a deleted object clears the pointer by itself – no search)."""
    try:
        return state(scene).object
    except (AttributeError, ReferenceError):
        return None


def has_plan(scene) -> bool:
    return plan_object(scene) is not None


def placement(scene) -> P.Placement:
    p = state(scene)
    return P.Placement(p.unit_m or 1.0, p.turn, p.x, p.y)


def set_field(scene, p, key: str, value) -> None:
    """Task 0701: a typed plan field (get / set in ``props.FRPlan``: X, Y, Turn, Scale, Fade). The placement's four
    move what was drawn over the plan with it (``MOVED``, as Move / Turn / Set the scale do); nothing else of the
    scene is evaluated again."""
    value = float(value)
    if key == "unit_m":
        value = max(value, 1e-9)
    elif key == "fade":
        value = min(1.0, max(0.1, value))
    if _QUIET[0] or scene is None or not isinstance(scene, bpy.types.Scene):
        p[key] = value
        return
    if key == "fade":
        p[key] = value
        fade_changed(scene)
        return
    was = placement(scene)
    p[key] = value
    now = placement(scene)
    if MOVED and has_plan(scene) and was != now:
        for fn in list(MOVED):
            fn(scene, was, now)
    apply_place(scene)


def _store_place(scene, place: P.Placement, follow: bool = True) -> None:
    """Store the plan's placement; ``follow``: what was drawn over it follows (``MOVED``) – not for a new plan."""
    p = state(scene)
    was = placement(scene) if follow and MOVED else None
    _QUIET[0] += 1                               # (four values, one placement: their update calls wait)
    try:
        p.unit_m, p.turn, p.x, p.y = place.unit_m, place.turn, place.x, place.y
    finally:
        _QUIET[0] -= 1
    if was is not None and was != place:
        for fn in list(MOVED):
            fn(scene, was, place)


# -------------------------------------------------------------------------------------------------------- the object

def _model_centre(scene) -> tuple:
    """The model's middle from the cached bounds (never a walk over the scene)."""
    s = scene.fresing
    if getattr(s, "bounds_valid", False):
        lo, hi = s.bounds_min, s.bounds_max
        return ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2)
    return (0.0, 0.0)


def floor(scene) -> float:
    """The floor the plan lies on (task 0834c): the machine's building's, 0 without one."""
    from . import machine_floor
    try:
        return machine_floor.plan_level(scene)
    except Exception:  # noqa: BLE001 – a workshop that cannot be read: 0
        return 0.0


def on_the_floor(scene) -> None:
    """The workshop's floor went to another height: the plan with it (nothing is written when it lies there)."""
    ob = plan_object(scene)
    z = floor(scene) + P.LIFT
    if ob is not None and abs(ob.location.z - z) > 1e-6:
        ob.location.z = z


def apply_place(scene, place: P.Placement | None = None) -> None:
    """Put the empty where the stored placement (or ``place``, for the moment: Move / Turn while the mouse moves)
    says, and the twin with it (it is the empty's child)."""
    if _QUIET[0] and place is None:
        return
    for fn in list(PREVIEW):
        fn(scene, place)
    ob = plan_object(scene)
    if ob is None:
        return
    p = state(scene)
    place = place if place is not None else placement(scene)
    ob.location = (place.x, place.y, floor(scene) + P.LIFT)
    ob.rotation_mode = "XYZ"
    ob.rotation_euler = (0.0, 0.0, place.turn)
    s = place.unit_m or 1.0
    ob.scale = (s, s, s)
    w, h = max(p.w, 1e-9), max(p.h, 1e-9)
    ob.empty_display_size = max(w, h)
    ob.empty_image_offset = (p.u0 / w, p.v0 / h)


def _make_object(scene, img):
    ob = plan_object(scene)
    if ob is None:
        ob = bpy.data.objects.new(NAME, None)
        scene.collection.objects.link(ob)
        state(scene).object = ob
    ob[TAG] = "plan"
    ob.empty_display_type = "IMAGE"
    ob.data = img
    ob.use_empty_image_alpha = True
    ob.color = (1.0, 1.0, 1.0, state(scene).fade)
    ob.empty_image_depth = "DEFAULT"
    ob.empty_image_side = "DOUBLE_SIDED"
    ob.show_empty_image_orthographic = True
    ob.show_empty_image_perspective = True
    ob.show_empty_image_only_axis_aligned = False
    ob.hide_select = True                      # a click in the view never picks the plan instead of a part
    ob.hide_render = True                      # never in a render (Show in the picture adds the twin)
    return ob


def _image_from(rgba, name: str):
    """A packed picture from RGBA rows (bottom up; uint8 0–255 or float 0–1)."""
    h, w = rgba.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=True)
    data = rgba.astype(np.float32, copy=False)
    if rgba.dtype == np.uint8:
        data = data * np.float32(1.0 / 255.0)
    img.pixels.foreach_set(np.ascontiguousarray(data).reshape(-1))
    img.pack()
    return img


def _replace_pixels(img, rgba) -> None:
    h, w = rgba.shape[:2]
    if tuple(img.size) != (w, h):
        img.scale(w, h)
    img.pixels.foreach_set(np.ascontiguousarray(rgba.astype(np.float32, copy=False)).reshape(-1))
    img.pack()


# -------------------------------------------------------------------------------------------------------- loading

def load(scene, path: str, page: int = 1) -> str:
    _QUIET[0] += 1
    try:
        return _load(scene, path, page)
    finally:
        _QUIET[0] -= 1


def _load(scene, path: str, page: int = 1) -> str:
    """Load ``path`` as the plan (a picture, a PDF page – 1 = the first –, or a DXF). Replaces a plan that was there.
    Returns the line the step shows; raises ``P.PlanError`` / ``dxf_read.DxfError`` with a plain sentence."""
    kind = P.kind_of(path)
    if not os.path.isfile(path):
        raise P.PlanError(f"The file is not there any more: {os.path.basename(path)}")
    size = os.path.getsize(path)
    name = os.path.basename(path)
    # read first: a file that cannot be read leaves the plan that was there (task 0619's review)
    src = {"kind": kind, "name": name, "size": size, "path": path}
    if kind == "PICTURE":
        img = bpy.data.images.load(path, check_existing=False)
        if img.size[0] <= 0 or img.size[1] <= 0:
            bpy.data.images.remove(img)
            raise P.PlanError(f"{name} could not be read as a picture")
        src["img"] = img
    elif kind == "PDF":
        if not P.have_pdf():
            raise P.PlanError(P.PDF_MISSING)
        pages = P.pdf_pages(path)
        page = max(1, min(int(page), pages))
        src["rgba"], src["lines"] = P.pdf_page(path, page - 1)
        src["pages"], src["page"] = pages, page
    else:
        with open(path, "rb") as f:
            raw = f.read()
        src["raw"], src["d"] = raw, _dxf_of(raw, name)
    return _put(scene, src)


def _dxf_of(raw: bytes, name: str):
    d = dxf_read.read_bytes(raw)
    if not d.segments:
        raise P.PlanError(f"{name} has no lines the app can draw (only {d.skipped_text() or 'nothing'})")
    return d


def _picture_from_bytes(data: bytes, name: str):
    """A packed picture straight from a file's bytes (PNG / JPEG) – no file on disk (task 0625a)."""
    img = bpy.data.images.new(NAME, 1, 1)
    img.pack(data=data, data_len=len(data))
    img.filepath_raw = "//" + os.path.basename(name or "plan.png")
    img.source = "FILE"
    if img.size[0] <= 0 or img.size[1] <= 0:
        bpy.data.images.remove(img)
        raise P.PlanError(f"{name} could not be read as a picture")
    return img


def load_bytes(scene, name: str, data: bytes, choices: dict | None = None, move=(0.0, 0.0, 0.0),
               lines=None) -> str:
    """Task 0625a: a saved workshop's floor plan from its bytes (``name`` = its member's name: ``plan.dxf``, a photo
    ``plan.png`` / ``.jpg``, a PDF page's picture with its line art ``lines`` – (n, 4) float32 in pixels, y up), then
    its saved ``choices`` (placement, scale, fade, picture frame, ticked layers, page) – and ``move`` = (dx, dy, turn
    in radians) when the workshop it lies under was moved: turned about the floor's origin, then shifted. Replaces a
    plan that was there; returns the step's line; raises ``P.PlanError`` / ``dxf_read.DxfError`` in plain words."""
    choices = dict(choices or {})
    shown = choices.get("file_name") or name
    ext = os.path.splitext(name)[1].lower()
    kind = "DXF" if ext == ".dxf" else ("PDF" if choices.get("kind") == "PDF" else "PICTURE")
    src = {"kind": kind, "name": shown, "size": len(data), "path": ""}
    _QUIET[0] += 1
    try:
        if kind == "DXF":
            src["raw"], src["d"] = data, _dxf_of(data, shown)
        else:
            img = _picture_from_bytes(data, name)
            if kind == "PDF":
                src["img"], src["lines"] = img, (lines if lines is not None else [])
                src["pages"], src["page"] = int(choices.get("pages", 1) or 1), int(choices.get("page", 1) or 1)
            else:
                src["img"] = img
        said = _put(scene, src)
        p = state(scene)
        if kind == "DXF" and "layers" in choices:
            for ly in p.layers:
                if ly.name in choices["layers"]:
                    ly.use = bool(choices["layers"][ly.name])
        for k in ("u0", "v0", "w", "h", "scaled", "fade", "in_picture"):
            if k in choices and hasattr(p, k):
                setattr(p, k, choices[k])
        place = P.Placement(float(choices.get("unit_m", p.unit_m) or p.unit_m or 1.0),
                            float(choices.get("turn", p.turn)), float(choices.get("x", p.x)),
                            float(choices.get("y", p.y)))
        dx, dy, turn = (tuple(move) + (0.0, 0.0, 0.0))[:3]
        if dx or dy or turn:
            c, s = math.cos(turn), math.sin(turn)
            place = P.Placement(place.unit_m, place.turn + turn, c * place.x - s * place.y + dx,
                                s * place.x + c * place.y + dy)
        _store_place(scene, place, follow=False)
    finally:
        _QUIET[0] -= 1
    p = state(scene)
    if kind == "DXF" and not all(ly.use for ly in p.layers):
        layers_changed(scene)                       # (the picture drawn with the saved ticks)
    ob = plan_object(scene)
    if ob is not None:
        ob.color = (1.0, 1.0, 1.0, p.fade)
    apply_place(scene)
    _twin(scene, bool(p.in_picture))
    return said


def _put(scene, src: dict) -> str:
    """The rest of a load, once the plan was read (from a file or from bytes)."""
    kind, name = src["kind"], src["name"]
    fade = state(scene).fade
    remove(scene, keep_choices=True)
    p = state(scene)
    p.fade = fade
    if kind == "PICTURE":
        img = src["img"]
        img.name = NAME
        if img.packed_file is None:
            img.pack()
        w, h = img.size
        frame = (0.0, 0.0, float(w), float(h))
        unit = None
        what = f"{w} × {h} px"
    elif kind == "PDF":
        lines = src["lines"]
        if "img" in src:
            img = src["img"]
            img.name = NAME
            w, h = img.size
        else:
            rgba = src["rgba"]
            img = _image_from(rgba, NAME)
            h, w = rgba.shape[:2]
        _store_lines(img, lines)
        frame = (0.0, 0.0, float(w), float(h))
        unit = None
        pages, page = src["pages"], src["page"]
        p.pages = pages
        p.page = page
        what = f"page {page} of {pages}, {len(lines)} lines"
    else:
        raw, d = src["raw"], src["d"]
        text = bpy.data.texts.new(NAME + ".dxf")
        text.from_string(dxf_read.decode(raw))
        p.text = text
        _DRAWINGS[text.name] = (_signature(text), d)
        p.layers.clear()
        for ly in sorted(d.layer_info.values(), key=lambda x: x.name.casefold()):
            if ly.count <= 0:
                continue
            item = p.layers.add()
            item.name = ly.name
            item.count = ly.count
            item.use = not (ly.off or ly.frozen)
        fr = P.dxf_frame(d.bounds())
        rgba = P.draw_lines(d.only(_ticked(p)), fr, P.layer_colours(d.layer_info))
        img = _image_from(rgba, NAME)
        frame = (fr.u0, fr.v0, fr.w, fr.h)
        unit = 1.0
        p.unit_text = d.unit_text
        p.left_out = d.skipped_text()
        what = f"{len(d.segments)} lines on {len(p.layers)} layers, {d.unit_text}"
    p.kind = kind
    _new_lines_id(p.text if kind == "DXF" else img)
    p.file_name = name
    p.source_path = src["path"]
    p.file_bytes = min(src["size"], 2**31 - 1)
    p.image = img
    p.u0, p.v0, p.w, p.h = frame
    place = P.first_placement(frame[2], frame[3], unit, _model_centre(scene))
    place = P.centred(place, frame[2], frame[3], _model_centre(scene), frame[0], frame[1])
    _store_place(scene, place, follow=False)
    p.scaled = kind == "DXF"
    _make_object(scene, img)
    apply_place(scene, placement(scene))
    if p.in_picture:
        _twin(scene, True)
    return f"{name}: {what}"


def _signature(text) -> tuple:
    body = text.as_string()
    return (len(body), hash(body[:4096]), hash(body[-4096:]))


def drawing(scene):
    """The DXF plan's drawing (read again from its packed text only when the text changed), or None."""
    p = state(scene)
    text = p.text if p.kind == "DXF" else None
    if text is None:
        return None
    sig = _signature(text)
    got = _DRAWINGS.get(text.name)
    if got is not None and got[0] == sig:
        return got[1]
    try:
        d = dxf_read.read_text(text.as_string())
    except dxf_read.DxfError as exc:
        print("Fresing Render: the plan's DXF could not be read again:", exc)
        return None
    _DRAWINGS[text.name] = (sig, d)
    return d


def _ticked(p) -> list:
    return [ly.name for ly in p.layers if ly.use]


def layers_changed(scene) -> None:
    """A layer ticked or unticked: the DXF's picture drawn again with the ticked layers (same frame, same place)."""
    if _QUIET[0]:
        return
    p = state(scene)
    d = drawing(scene)
    img = p.image
    if d is None or img is None:
        return
    fr = P.dxf_frame(d.bounds())
    _replace_pixels(img, P.draw_lines(d.only(_ticked(p)), fr, P.layer_colours(d.layer_info)))


def page_changed(scene) -> str:
    """Another page of the PDF: read again from the file it came from (it must still be there). Returns "" or the
    sentence why the page did not change (the setting's update shows it in the window, ``tell``)."""
    if _QUIET[0]:
        return ""
    p = state(scene)
    if p.kind != "PDF" or not p.source_path:
        return ""
    if not os.path.isfile(p.source_path):
        return f"The PDF is not on this PC any more ({p.file_name}): load it again to pick another page"
    if not P.have_pdf():
        return P.PDF_MISSING
    if p.page > max(1, p.pages):
        _QUIET[0] += 1
        try:
            p.page = max(1, p.pages)                      # no page past the end (the setting has no max of its own)
        finally:
            _QUIET[0] -= 1
    try:
        rgba, lines = P.pdf_page(p.source_path, p.page - 1)
    except (P.PlanError, RuntimeError, OSError) as exc:  # a PdfiumError is a RuntimeError
        return str(exc).splitlines()[0] if str(exc) else "The PDF page could not be read"
    _replace_pixels(p.image, rgba.astype(np.float32) * np.float32(1.0 / 255.0))
    _store_lines(p.image, lines)
    _new_lines_id(p.image)
    h, w = rgba.shape[:2]
    if (w, h) != (round(p.w), round(p.h)):
        place = placement(scene)
        p.w, p.h = float(w), float(h)
        _store_place(scene, P.centred(place, w, h, place.to_floor(p.u0 + p.w / 2, p.v0 + p.h / 2)), follow=False)
    apply_place(scene)
    return ""


def tell(text: str) -> None:
    """A sentence from a setting's update (no operator to report it): in the maker window's help line and the
    console."""
    if not text:
        return
    print("Fresing Render:", text)
    try:
        from . import maker_window
        maker_window.say(text, bad=True)
    except Exception:  # noqa: BLE001 - the sentence is a nicety, the setting already did what it could
        pass


def _store_lines(img, lines) -> None:
    from . import idprops
    arr = np.asarray(lines[:P.MOST_LINES], np.float32).reshape(-1) if lines is not None and len(lines) \
        else np.zeros(0, np.float32)
    idprops.store_array(img, LINES, arr, dtype=np.float32)


# -------------------------------------------------------------------------------------------------------- the lines

def _lines_key(scene, p) -> tuple:
    src = p.text if p.kind == "DXF" else p.image
    try:
        mark = src.get(LINES_ID, "") if src is not None else ""
    except ReferenceError:
        mark = ""
    if not mark:
        return None
    return (scene.name, p.kind, mark, tuple(_ticked(p)) if p.kind == "DXF" else ())


_FLOOR: dict = {}                # task 0701: the last floor_lines answer and its (lines key, placement)


def _new_lines_id(src) -> None:
    """A new mark on the plan's text / picture: lines kept for another plan (or another page) are never used for it.
    It is in the file, so an undo that brings an older plan back brings its own mark back too."""
    import uuid
    if src is not None:
        src[LINES_ID] = uuid.uuid4().hex
    _LINES.clear()
    _FLOOR.clear()


def native_lines(scene) -> np.ndarray:
    """The plan's lines for snapping, (n, 4) in native units: a DXF's ticked layers, a PDF page's line art, none for
    a photo. Kept per plan (task 0701): asked at every mouse move of Set the scale."""
    p = state(scene)
    key = _lines_key(scene, p)
    got = _LINES.get(key) if key is not None else None
    if got is not None:
        return got[0]
    arr = _native_lines(scene, p)
    arr.setflags(write=False)
    if key is not None:
        _LINES.clear()                           # (one plan at a time: the newest only)
        _LINES[key] = (arr, None)
    return arr


def _plan_segments(scene, p) -> list:
    """[(layer, x0, y0, x1, y1)] in native units – a DXF's ticked layers' with their layers, kept with the lines."""
    key = _lines_key(scene, p)
    got = _LINES.get(key) if key is not None else None
    if got is not None and got[1] is not None:
        return got[1]
    if p.kind == "DXF":
        d = drawing(scene)
        segs = d.only(_ticked(p)) if d is not None else []
    else:
        segs = [("",) + tuple(r) for r in native_lines(scene)]
    arr = native_lines(scene)
    if key is not None:
        _LINES[key] = (arr, segs)
    return segs


def _native_lines(scene, p) -> np.ndarray:
    if p.kind == "DXF":
        d = drawing(scene)
        if d is None:
            return np.zeros((0, 4))
        return np.asarray(P.native_lines(d.only(_ticked(p))), np.float64).reshape(-1, 4)
    img = p.image
    if p.kind == "PDF" and img is not None and LINES in img:
        return np.asarray(img[LINES], np.float64).reshape(-1, 4)
    return np.zeros((0, 4))


def floor_lines(scene) -> list:
    """The plan's lines on the floor for drawing walls over them (0620): [(layer, x0, y0, x1, y1)] in world metres –
    the format of ``core/dxf_read`` (a PDF page's lines have the layer "")."""
    p = state(scene)
    if not has_plan(scene):
        return []
    place = placement(scene)
    key = (_lines_key(scene, p), place)
    got = _FLOOR.get("key")
    if key[0] is not None and got == key:
        return list(_FLOOR["lines"])
    segs = _plan_segments(scene, p)
    if not segs:
        return []
    arr = native_lines(scene)
    if len(arr) != len(segs):                    # (never: both come from the same ticked layers)
        arr = np.asarray([s[1:] for s in segs], np.float64).reshape(-1, 4)
    # task 0701: one NumPy step for every line (was a Python loop: 100–180 ms with 100,000 lines)
    c, sn, k = math.cos(place.turn), math.sin(place.turn), place.unit_m
    x0 = place.x + k * (c * arr[:, 0] - sn * arr[:, 1])
    y0 = place.y + k * (sn * arr[:, 0] + c * arr[:, 1])
    x1 = place.x + k * (c * arr[:, 2] - sn * arr[:, 3])
    y1 = place.y + k * (sn * arr[:, 2] + c * arr[:, 3])
    rows = np.stack([x0, y0, x1, y1], 1).tolist()
    out = [(s[0], *r) for s, r in zip(segs, rows)]
    if key[0] is not None:
        _FLOOR.update(key=key, lines=tuple(out))
    return out


def snap(scene, floor_xy, radius_m: float):
    """(kind, floor point) of the plan's nearest line end / middle / line within ``radius_m`` of ``floor_xy``."""
    lines = native_lines(scene)
    if not len(lines):
        return "none", tuple(floor_xy)
    place = placement(scene)
    u = place.from_floor(*floor_xy)
    kind, q = P.snap(lines, u, radius_m / place.unit_m)
    if kind == "none":
        return "none", tuple(floor_xy)
    return kind, place.to_floor(*q)


def corners(scene) -> list:
    """The plan picture's four corners on the floor (anticlockwise from lower left)."""
    p = state(scene)
    return placement(scene).corners(p.w, p.h, p.u0, p.v0)


def centre(scene) -> tuple:
    p = state(scene)
    return placement(scene).to_floor(p.u0 + p.w / 2, p.v0 + p.h / 2)


# -------------------------------------------------------------------------------------------------------- the steps

def set_scale(scene, a_floor, b_floor, metres: float, straighten: bool = True) -> P.ScaleResult:
    """Two clicks + the typed distance: the plan scaled (and straightened) about the first click."""
    r = P.two_clicks(placement(scene), a_floor, b_floor, metres, straighten)
    _store_place(scene, r.place)
    state(scene).scaled = True
    apply_place(scene)
    return r


def move_to(scene, dx: float, dy: float) -> None:
    was = placement(scene)
    _store_place(scene, P.Placement(was.unit_m, was.turn, was.x + dx, was.y + dy))
    apply_place(scene)


def turn_by(scene, angle: float, about=None) -> None:
    place = P.turned_about(placement(scene), angle, about if about is not None else centre(scene))
    _store_place(scene, place)
    apply_place(scene)


def fade_changed(scene) -> None:
    if _QUIET[0]:
        return
    ob = plan_object(scene)
    p = state(scene)
    if ob is not None:
        ob.color = (1.0, 1.0, 1.0, p.fade)
    tw = _twin_of(ob)
    if tw is not None and tw.active_material is not None:
        _set_twin_fade(tw.active_material, p.fade)


def in_picture_changed(scene) -> None:
    if _QUIET[0]:
        return
    _twin(scene, state(scene).in_picture)


def _twin_of(ob):
    if ob is None:
        return None
    tw = ob.get(TWIN_KEY)                        # (a pointer kept on the empty: never a search of the file)
    return tw if isinstance(tw, bpy.types.Object) and tw.get(TAG) == "picture" else None


def _set_twin_fade(mat, fade: float) -> None:
    mix = mat.node_tree.nodes.get("Fade") if mat.node_tree is not None else None
    if mix is not None:
        mix.inputs[0].default_value = fade


def _twin(scene, on: bool) -> None:
    """Show in the picture: a plane under the empty with the plan as light of its own (never lit), in renders only."""
    ob = plan_object(scene)
    tw = _twin_of(ob)
    if not on or ob is None:
        if tw is not None:
            me, mat = tw.data, tw.active_material
            if TWIN_KEY in ob:
                del ob[TWIN_KEY]
            bpy.data.objects.remove(tw)
            if me is not None and me.users == 0:
                bpy.data.meshes.remove(me)
            if mat is not None and mat.users == 0:
                bpy.data.materials.remove(mat)
        return
    p = state(scene)
    if tw is None:
        u0, v0, w, h = p.u0, p.v0, p.w, p.h
        me = bpy.data.meshes.new(TWIN)
        me.from_pydata([(u0, v0, 0.0), (u0 + w, v0, 0.0), (u0 + w, v0 + h, 0.0), (u0, v0 + h, 0.0)], [],
                       [(0, 1, 2, 3)])
        uv = me.uv_layers.new()
        for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
            uv.data[i].uv = c
        mat = bpy.data.materials.new(TWIN)
        _twin_material(mat, p.image, p.fade)
        me.materials.append(mat)
        tw = bpy.data.objects.new(TWIN, me)
        for coll in ob.users_collection:
            coll.objects.link(tw)
        tw.parent = ob
        tw[TAG] = "picture"
        ob[TWIN_KEY] = tw
        tw.hide_select = True
        tw.hide_viewport = True                  # the view shows the empty; only a render shows the plane
        tw.visible_shadow = False
    tw.hide_render = False


def _twin_material(mat, img, fade: float) -> None:
    if mat.node_tree is None:
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Linear"
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.0
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.name = "Fade"
    mix.inputs[0].default_value = fade
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    mat.diffuse_color = (0.9, 0.9, 0.9, 1.0)
    try:
        mat.surface_render_method = "BLENDED"
    except (AttributeError, TypeError):
        pass


def remove(scene, keep_choices: bool = False) -> bool:
    """Take the plan away: the empty, its twin, its packed picture and its DXF text. True when there was one."""
    _QUIET[0] += 1
    try:
        return _remove(scene, keep_choices)
    finally:
        _QUIET[0] -= 1


def _remove(scene, keep_choices: bool) -> bool:
    p = state(scene)
    ob = plan_object(scene)
    had = ob is not None
    _twin(scene, False)
    img, text = p.image, p.text
    if ob is not None:
        bpy.data.objects.remove(ob)
    p.object = None
    p.image = None
    p.text = None
    if img is not None and img.users == 0:
        bpy.data.images.remove(img)
    if text is not None:
        _DRAWINGS.pop(text.name, None)
        bpy.data.texts.remove(text)
    p.layers.clear()
    p.left_out = ""
    p.unit_text = ""
    p.pages = 0
    p.page = 1
    p.scaled = False
    if not keep_choices:
        p.file_name = ""
        p.source_path = ""
        p.file_bytes = 0
    return had


def make_smaller(scene) -> str:
    """The offer for a big photo: the packed picture made ``P.SMALLER_PX`` on its long side (the plan keeps its size
    on the floor)."""
    p = state(scene)
    img = p.image
    if img is None or p.kind != "PICTURE":
        return ""
    w, h = img.size
    nw, nh = P.smaller_size(w, h)
    if (nw, nh) == (w, h):
        return ""
    f = w / nw
    img.scale(nw, nh)
    img.pack()
    _QUIET[0] += 1                                  # (the plan keeps its size on the floor: nothing follows)
    try:
        p.unit_m *= f
    finally:
        _QUIET[0] -= 1
    p.w, p.h = float(nw), float(nh)
    p.file_bytes = 0                                # (the offer is answered)
    apply_place(scene)
    return f"The picture is now {nw} × {nh} px"


def offers(scene) -> list:
    p = state(scene)
    img = p.image
    if p.kind != "PICTURE" or img is None:
        return []
    return P.offers(p.file_bytes, *img.size)


def summary(scene) -> str:
    """The Plan step's state: "workshop_plan.dxf · to scale" / "photo.jpg · not scaled yet"."""
    p = state(scene)
    if not has_plan(scene):
        return "none"
    if not p.scaled:
        return f"{p.file_name} · not scaled yet"
    return f"{p.file_name} · scaled"


def long_side_m(scene) -> float:
    p = state(scene)
    return max(p.w, p.h) * (p.unit_m or 1.0)


# -------------------------------------------------------------------------------------------------------- travel check

def travel_item(scene):
    """The plan as an item of the travel check (kind "floor plan"): the company's own drawing, listed every time."""
    from ..core import travel_check as core
    if not has_plan(scene):
        return None
    ob = plan_object(scene)
    return core.Item(name=state(scene).file_name or NAME, kind="floor_plan", source="own",
                     ref=("objects", ob.name, ""))


def leave_out(a, scene, target: str) -> None:
    """The travel check's Leave out / Grey box for the plan: nothing of it goes into the copy or the page. ``a`` is
    the check's ``Applied`` – every change is put back by ``a.restore()``."""
    p = state(scene)
    ob = plan_object(scene)
    if ob is None:
        return
    tw = _twin_of(ob)
    for o in (tw, ob):
        if o is None:
            continue
        if target != "project":
            was = o.hide_render, o.hide_viewport
            o.hide_render = o.hide_viewport = True
            a._undo.append(lambda o=o, was=was: (setattr(o, "hide_render", was[0]),
                                                 setattr(o, "hide_viewport", was[1])))
            continue
        for coll in list(o.users_collection):
            coll.objects.unlink(o)
            a._undo.append(lambda c=coll, o=o: c.objects.link(o))
    if target != "project":
        return
    img = p.image
    if img is not None:                              # (the picture would still be written through the pointer)
        blank = bpy.data.images.new("FR plan left out", 4, 4)
        a._temp.append((bpy.data.images, blank))
        img.user_remap(blank)
        a._undo.append(lambda: blank.user_remap(img))
    text = p.text
    if text is not None:
        body = text.as_string()
        text.clear()
        a._undo.append(lambda: (text.clear(), text.write(body)))


# -------------------------------------------------------------------------------------------------------- the view

def frame_view(region_3d, scene, size=(1.0, 1.0)) -> None:
    """A view straight down on the plan (or on the model when there is none); ``size`` = the view's (width, height)
    in pixels (an orthographic view spans about 1.44 x its distance along its longer side)."""
    from mathutils import Quaternion, Vector
    if has_plan(scene):
        cs = corners(scene)
        xs, ys = [c[0] for c in cs], [c[1] for c in cs]
    else:
        s = scene.fresing
        if not getattr(s, "bounds_valid", False):
            xs, ys = [-10.0, 10.0], [-10.0, 10.0]
        else:
            xs, ys = [s.bounds_min[0], s.bounds_max[0]], [s.bounds_min[1], s.bounds_max[1]]
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    rw, rh = max(1.0, size[0]), max(1.0, size[1])
    need = max(w * max(1.0, rh / rw), h * max(1.0, rw / rh))
    region_3d.view_perspective = "ORTHO"
    region_3d.view_rotation = Quaternion((1.0, 0.0, 0.0, 0.0))
    region_3d.view_location = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, 0.0))
    region_3d.view_distance = max(2.0, need * 1.1 / 1.44)


# ------------------------------------------------------------------------------------------- the tour and the PC check

TEST_HALL = (40.3, 22.3)           # m: the made-up hall the tour stop and the PC check put under the test mill


def write_test_hall(folder: str, kind: str = "DXF") -> str:
    """A made-up machine hall of 40.3 x 22.3 m (walls 300 mm thick, a roller door, a column grid, a text):
    ``DXF`` drawn in mm, or ``PDF`` drawn 1:200 on an A3 page (no layers, so it lands unscaled)."""
    L, H = TEST_HALL[0] * 1000.0, TEST_HALL[1] * 1000.0
    if kind == "DXF":
        from ..core import dxf
        w = dxf.Writer({"A-WALL": (7,), "A-DOOR": (1,), "S-GRID": (8,), "A-TEXT": (3,)})
        w.polyline([(0, 0), (L, 0), (L, H), (0, H)], closed=True, layer="A-WALL")
        w.polyline([(300, 300), (L - 300, 300), (L - 300, H - 300), (300, H - 300)], closed=True, layer="A-WALL")
        w.line((6000, 0), (11000, 0), layer="A-DOOR")
        w.arc((6000, 0), 5000, 0, 90, layer="A-DOOR")
        for k in range(1, 6):
            w.line((k * L / 6, 300), (k * L / 6, H - 300), layer="S-GRID")
        w.text((2000, 2000), "MACHINE HALL (made up)", 600, layer="A-TEXT")
        return w.write(os.path.join(folder, "made_up_hall.dxf"))
    from ..core import pdf
    doc = pdf.Document(title="Made-up machine hall")
    pg = doc.page(pdf.A3)
    s = 1.0 / 200.0                                       # mm on paper per mm in the hall
    ox, oy = 40.0, 60.0
    def at(x, y):
        return (ox + x * s, oy + y * s)
    pg.path([at(0, 0), at(L, 0), at(L, H), at(0, H)], closed=True, width=0.5)
    pg.path([at(300, 300), at(L - 300, 300), at(L - 300, H - 300), at(300, H - 300)], closed=True, width=0.5)
    for k in range(1, 6):
        pg.line(at(k * L / 6, 300), at(k * L / 6, H - 300), width=0.18, dash=(2, 1))
    pg.text(ox + 10, oy + 10, "MACHINE HALL (made up)  1:200", size=8)
    return doc.write(os.path.join(folder, "made_up_hall.pdf"))


def _longest_wall(scene) -> tuple:
    """The plan's longest line on the floor (its outer wall): (a, b)."""
    best = max(floor_lines(scene), key=lambda r: (r[3] - r[1]) ** 2 + (r[4] - r[2]) ** 2)
    return (best[1], best[2]), (best[3], best[4])


def set_up_test(scene, folder: str, kind: str = "DXF", in_picture: bool = True) -> dict:
    """The tour stop's and the PC check's plan: the made-up hall loaded under the model, scaled by two clicks on its
    long outer wall (as a user would, the clicks snapped to the wall's ends) to 40.3 m, put round the model and shown
    in the picture. Returns what was done (times in s, the wall's length as read back)."""
    import time
    t0 = time.perf_counter()
    load(scene, write_test_hall(folder, kind))
    t_load = time.perf_counter() - t0
    a, b = _longest_wall(scene)
    r = set_scale(scene, a, b, TEST_HALL[0], straighten=True)
    p = state(scene)
    cx, cy = centre(scene)
    mx, my = _model_centre(scene)
    move_to(scene, mx - cx, my - cy)
    p.in_picture = in_picture
    a, b = _longest_wall(scene)
    wall = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
    return {"load": t_load, "wall": wall, "kind": kind, "result": r}


def check_test(scene) -> str:
    """What the tour stop checks: one plan, scaled, its long outer wall 40.3 m (±0.1 m) and lying along x."""
    _need(has_plan(scene), "there is no floor plan under the model")
    p = state(scene)
    _need(p.scaled, "the plan is not scaled")
    a, b = _longest_wall(scene)
    wall = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
    _need(abs(wall - TEST_HALL[0]) < 0.1, f"the hall's long wall reads {wall:.2f} m, its drawing says 40.30 m")
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) % 180.0
    _need(min(ang, 180.0 - ang) < 0.5, f"the hall stands {ang:.1f}° turned, not straight")
    ob = plan_object(scene)
    _need(ob is not None and ob.hide_render, "the plan itself would show in renders")
    up = ob.location.z - floor(scene)
    _need(abs(up - P.LIFT) < 1e-6, f"the plan lies {up * 1000:.1f} mm over the floor, not {P.LIFT * 1000:.0f} mm")
    return f"{p.file_name}: long wall {wall:.2f} m, {len(floor_lines(scene))} lines on the floor"


def _need(ok: bool, why: str) -> None:
    if not ok:
        raise RuntimeError(why)
