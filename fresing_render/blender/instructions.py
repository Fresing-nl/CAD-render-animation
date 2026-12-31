"""Assembly instructions (task 0534, user tests M7): a picture per step of a Realistic take-apart played backwards and a
PDF with each step's part list – Make > Assembly instructions (PDF)… (``ops_instructions.py``), made in the render
queue (job kind ``INSTRUCTIONS``, ``queue.run_job``).

* **The pieces** (``pieces``): the view's take-apart (``freeways.result``, worked out when not kept) and its pieces'
  boxes and axes from the CAD places in the target's own frame (``xviews.cad_local`` down the branch) – nothing in the
  scene is moved to read them. ``core/instructions.plan`` makes the steps (at most 300 pieces).
* **A step's picture** (``Picture`` + ``place_step``): what earlier steps fitted at its CAD place, the step's new pieces
  one gap off along their own way (``core.instructions.step_distance``), later pieces and every model part outside the
  view's target not rendered; the view's trail lines on; a camera of its own with the picked camera's direction and
  lens, framed on what the picture shows (8 % margin). The project's look and light (owner's pick Q4).
* **Everything is put back** when the pictures end, are stopped or fail: the parts' places (the view shown before, or
  none), what was hidden, the trail tick, the active view, the scene's camera (the own camera is deleted).
* **Balloons** (Q5): the new pieces' middles projected with the camera, drawn in the PDF (``core/instructions_sheet``).
"""

from __future__ import annotations

import datetime as _dt
import os
import re
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import instructions as I
from ..core import instructions_sheet as S
from ..core import picture_file
from . import build, logic, xviews

CAMERA = "FR instructions camera"
SIZES = {1: (1400, 1200), 2: (1800, 760)}        # the picture at 100 % for 1 or 2 steps a page (the page's box)
QUALITIES = ("draft", "preview", "final")
LAST: dict = {}                                  # the last run: path, folder, steps, pictures, seconds (tests, PC check)


# ---------------------------------------------------------------------------
# the views and their pieces
# ---------------------------------------------------------------------------

def views(scene) -> list:
    """The exploded views that give an order: Realistic take-apart only (owner's pick Q1)."""
    return [v for v in scene.fresing.exploded_views if v.kind == "REALISTIC"]


def view_of(scene, name: str):
    v = scene.fresing.exploded_views.get(name) if name else None
    if v is None:
        vs = views(scene)
        act = xviews.active_view(scene)
        v = act if act is not None and act.kind == "REALISTIC" else (vs[0] if vs else None)
    return v


def no_order_words(view) -> str:
    """Why a view gives no steps, and what to do."""
    if view is None:
        return ("No exploded view with an order: make one in Fresing > Exploded views… and set its kind to Realistic "
                "take-apart")
    return f"'{view.name}' has no order: change its kind to Realistic take-apart in the Exploded views window"


class Read:
    """What the steps and the pictures need of a view: the model's map, the target, the plan's offsets, the pieces."""

    def __init__(self):
        self.view = None
        self.mdl = None
        self.target = None
        self.members: dict = {}          # piece uid -> [object uid it moves]
        self.objects: dict = {}          # piece uid -> [every object of it: members and below]
        self.by: dict = {}               # piece uid -> I.Piece
        self.plan: dict = {}             # object uid -> (Vector offset in its CAD parent's frame, why)
        self.spins: dict = {}
        self.frames: dict = {}           # object uid -> its CAD parent's frame in the target's frame (4 x 4)
        self.target_names: set = set()   # names of every object of the target's branch
        self.seconds = 0.0


def _file_of(ob, memo: dict, files: dict) -> str:
    """The STEP file a part came from (the parts list's "File", task 0568)."""
    root = build.model_root_of(ob, memo)
    if root is None:
        return ""
    f = files.get(root.name)
    if f is None:
        src = str(root.get(build.PROP_SOURCE, "") or "")
        f = files[root.name] = os.path.basename(bpy.path.abspath(src)) if src else root.name
    return f


def _mat(m) -> np.ndarray:
    return np.array(m, float)


def pieces(scene, view) -> Read:
    """The view's pieces as ``core.instructions.Piece`` (``Read.by``). Raises ``ValueError`` with plain words when the
    view gives no order or has too many pieces."""
    from . import freeways
    t0 = time.perf_counter()
    if view is None or view.kind != "REALISTIC":
        raise ValueError(no_order_words(view))
    rd = Read()
    rd.view = view
    rd.mdl = mdl = xviews.model(scene)
    rd.target = mdl.target(scene, view)
    if rd.target is None:
        raise ValueError(f"The sub-assembly of '{view.name}' is no longer in the model")
    res = freeways.result(scene, view, compute=True)
    meta = freeways._C["meta"]
    if res is None or meta is None:
        raise ValueError(f"The take-apart of '{view.name}' is still being worked out: wait for it, then try again")
    I.check_size(len(res.answers))
    fast = {p.uid: p for p in meta.pieces}
    rd.plan = xviews.plan_of(scene, view, spins=rd.spins)
    memo, files = {}, {}
    branch = [rd.target] + mdl.tree.descendants(rd.target)
    rd.target_names = {o.name for o in branch}
    for a in res.answers:
        fp = fast.get(a.uid)
        mus = list(meta.members.get(a.uid, [a.uid]))
        rd.members[a.uid] = mus
        lo = np.full(3, np.inf)
        hi = np.full(3, -np.inf)
        objs: list = []
        parts: list = []
        stack = []
        for mu in mus:
            ob = mdl.by_uid.get(mu)
            if ob is None:
                continue
            M = meta.frame.get(mu)
            M = np.eye(4) if M is None else np.asarray(M, float)
            stack.append((ob, M @ _mat(xviews.cad_local(ob))))
        while stack:
            ob, W = stack.pop()
            objs.append(ob)
            rd.frames[xviews.uid_of(ob)] = W
            if ob.type == "MESH" and ob.data is not None and len(ob.bound_box):
                c = np.array([tuple(v) for v in ob.bound_box], float) @ W[:3, :3].T + W[:3, 3]
                lo, hi = np.minimum(lo, c.min(axis=0)), np.maximum(hi, c.max(axis=0))
            if ob.get(build.PROP_KIND) == "part":
                parts.append((str(ob.get(build.PROP_NAME, "") or ob.name), _file_of(ob, memo, files)))
            if xviews.is_merged(ob):
                continue
            for c in mdl.kids(ob):
                stack.append((c, W @ _mat(xviews.cad_local(c))))
        rd.objects[a.uid] = objs
        if not np.isfinite(lo).all():
            lo = hi = np.zeros(3)
        first = mdl.by_uid.get(mus[0]) if mus else None
        single = len(mus) == 1 and first is not None and first.get(build.PROP_KIND) == "part"
        name = meta.names.get(a.uid, a.uid)
        if single:
            name = str(first.get(build.PROP_NAME, "") or name)
        status = "base" if a.status in ("base", "keep") else ("stays" if a.status == "stays" else "out")
        axis = None
        if fp is not None and fp.axis is not None:
            axis = (np.asarray(fp.axis[0], float), np.asarray(fp.axis[1], float))
        rd.by[a.uid] = I.Piece(a.uid, name, _file_of(first, memo, files) if first is not None else "",
                               bool(fp.fastener) if fp is not None else False, tuple(lo), tuple(hi), axis,
                               tuple(a.window) if a.window is not None else None, status,
                               [] if single else parts)
    rd.seconds = time.perf_counter() - t0
    return rd


def steps_of(scene, view):
    """(steps, Read) of ``view`` – the steps the PDF shows."""
    rd = pieces(scene, view)
    return I.plan(list(rd.by.values())), rd


# ---------------------------------------------------------------------------
# a step's picture
# ---------------------------------------------------------------------------

def _share(rd: Read, puid: str, mu: str) -> float:
    """How far along its way a step's new piece stands (0 … 1 of the plan's offset)."""
    off = rd.plan.get(mu, (Vector(), ""))[0]
    full = off.length
    if full < 1e-9:
        return 0.0
    p = rd.by.get(puid)
    W = rd.frames.get(mu)
    length = 0.0
    if p is not None and W is not None:
        d = np.asarray(W, float)[:3, :3] @ np.array(off[:]) / full
        d = d / (np.linalg.norm(d) or 1.0)
        lo, hi = np.asarray(p.lo, float), np.asarray(p.hi, float)
        corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
        t = corners @ d
        length = float(t.max() - t.min())
    return I.step_distance(length, full) / full


class Picture:
    """``with Picture(scene, rd, camera) as pic:`` – the scene set up for step pictures; everything put back on exit."""

    def __init__(self, scene, rd: Read, camera=None):
        self.scene, self.rd = scene, rd
        self.camera = camera
        self.cam = None
        self._hide: dict = {}
        self._basis: dict = {}
        self._items = None

    def __enter__(self):
        sc, rd = self.scene, self.rd
        s = sc.fresing
        self._index = s.exploded_views_index
        self._trail = bool(rd.view.trail)
        self._camera = sc.camera
        self._kept = {k: (dict(v) if isinstance(v, dict) else v) for k, v in xviews._S.items()
                      if k in ("touched", "put", "names", "plan", "key", "stand", "view", "shown")}
        xviews._S["quiet"] = True
        try:
            for i, v in enumerate(s.exploded_views):
                if v == rd.view and s.exploded_views_index != i:
                    s.exploded_views_index = i
        finally:
            xviews._S["quiet"] = False
        rd.view.trail = True
        for ob in sc.objects:            # every model part outside the target is not rendered
            if ob.get(build.PROP_KIND) in build.MODEL_KINDS and ob.name not in rd.target_names:
                self._set_hide(ob, True)
        src = self.camera or sc.camera
        data = src.data.copy() if src is not None and src.type == "CAMERA" else bpy.data.cameras.new(CAMERA)
        data.name = CAMERA
        self.cam = bpy.data.objects.new(CAMERA, data)
        self.cam["fr_instructions"] = True
        sc.collection.objects.link(self.cam)
        if src is not None:
            self.cam.matrix_world = logic.world(src)
        else:
            d = Vector((1.0, -1.3, 0.9)).normalized()
            self.cam.matrix_world = (-d).to_track_quat("-Z", "Y").to_matrix().to_4x4()
        sc.camera = self.cam
        return self

    def _set_hide(self, ob, hide: bool) -> None:
        if ob.name not in self._hide:
            self._hide[ob.name] = ob.hide_render
        if ob.hide_render != hide:
            ob.hide_render = hide

    def place(self, state: dict) -> list:
        """Every piece as ``state`` says ({piece uid: placed | new | hidden}); returns the objects drawn."""
        from . import xview_places
        rd = self.rd
        drawn = []
        shares: dict = {}
        for puid, objs in rd.objects.items():
            word = state.get(puid, "placed")
            share = _share(rd, puid, rd.members[puid][0]) if word == "new" and rd.members.get(puid) else 0.0
            for mu in rd.members.get(puid, ()):
                shares[mu] = share
            for ob in objs:
                self._set_hide(ob, word == "hidden" or self._hide.get(ob.name, False))
                if word != "hidden" and ob.type == "MESH" and not self._hide.get(ob.name, False):
                    drawn.append(ob)
        # task 1000a: as the window and the film place them (a part a joint carries too)
        if self._items is None:
            self._items = xview_places.items(rd.mdl, rd.view.kind, rd.plan, rd.spins, xviews._natural)
        for it in self._items:
            if it.ob.name not in self._basis:
                self._basis[it.ob.name] = it.ob.matrix_basis.copy()
            xviews._set_basis(it.ob, it.at(lambda uid: shares.get(uid, 0.0)), it.piece)
        bpy.context.view_layer.update()
        return drawn

    def __exit__(self, *exc):
        sc, rd = self.scene, self.rd
        for name, m in self._basis.items():
            ob = bpy.data.objects.get(name)
            if ob is not None:
                ob.matrix_basis = m
        for name, h in self._hide.items():
            ob = bpy.data.objects.get(name)
            if ob is not None and ob.hide_render != h:
                ob.hide_render = h
        try:
            rd.view.trail = self._trail
        except ReferenceError:
            pass
        xviews._S["quiet"] = True
        try:
            if 0 <= self._index < len(sc.fresing.exploded_views) and sc.fresing.exploded_views_index != self._index:
                sc.fresing.exploded_views_index = self._index
        finally:
            xviews._S["quiet"] = False
        sc.camera = self._camera
        if self.cam is not None:
            data = self.cam.data
            bpy.data.objects.remove(self.cam)
            if data is not None and data.users == 0:
                bpy.data.cameras.remove(data)
            self.cam = None
        for k, v in self._kept.items():              # the views' record as it was: what stands is the same
            if k in ("touched", "put", "names"):
                xviews._S[k].clear()
                xviews._S[k].update(v)
            else:
                xviews._S[k] = v
        for it in self._items or ():
            xviews.hold(it.ob)
        bpy.context.view_layer.update()
        return False


def place_step(pic: Picture, steps: list, k: int) -> list:
    """Step ``k`` (1-based; 0 = the whole assembly) as its picture shows it; returns the objects drawn."""
    if k <= 0:
        return pic.place({u: "placed" for u in pic.rd.by})
    return pic.place(I.state_at(steps, k))


def _corners(objs) -> np.ndarray:
    pts = []
    for ob in objs:
        if ob.type != "MESH" or not len(ob.bound_box):
            continue
        M = np.array(logic.world(ob), float)
        c = np.array([tuple(v) for v in ob.bound_box], float)
        pts.append(c @ M[:3, :3].T + M[:3, 3])
    return np.concatenate(pts) if pts else np.zeros((0, 3))


def frame(scene, cam, objs) -> None:
    """``cam`` keeps its direction and is moved (an orthographic one also scaled) so ``objs`` fill the picture with
    an 8 % margin on each side."""
    pts = _corners(objs)
    if not len(pts):
        return
    R = cam.matrix_world.to_3x3().normalized()
    c = (pts.min(axis=0) + pts.max(axis=0)) / 2.0
    Rn = np.array(R, float)
    local = (pts - c) @ Rn                      # into the camera's frame (rows: R^T p)
    r = scene.render
    aspect = (r.resolution_x * r.pixel_aspect_x) / max(1.0, r.resolution_y * r.pixel_aspect_y)
    if cam.data.type == "ORTHO":
        sx, sy, scale = I.ortho_scale(local, aspect)
        cam.data.ortho_scale = scale
        size = float(np.linalg.norm(pts.max(axis=0) - pts.min(axis=0)))
        back = float(local[:, 2].max()) + size + 1.0
    else:
        fr = cam.data.view_frame(scene=scene)    # the picture's corners at the camera's depth (lens, sensor fit)
        z = abs(fr[0].z) or 1.0
        tx = max(abs(v.x) for v in fr) / z
        ty = max(abs(v.y) for v in fr) / z
        sx, sy, back = I.frame_distance(local, tx, ty)
    shift_x, shift_y = cam.data.shift_x, cam.data.shift_y
    if shift_x or shift_y:                     # a lens shift moves the picture: frame without it
        cam.data.shift_x = cam.data.shift_y = 0.0
    loc = Vector(c.tolist()) + R @ Vector((sx, sy, back))
    cam.matrix_world = Matrix.Translation(loc) @ R.to_4x4()
    clip = back + float(np.linalg.norm(pts.max(axis=0) - pts.min(axis=0))) * 2.0
    cam.data.clip_end = max(cam.data.clip_end, clip)
    cam.data.clip_start = min(cam.data.clip_start, max(1e-4, back * 0.01))


def _middle(ob_list) -> Vector | None:
    pts = _corners(ob_list)
    if not len(pts):
        return None
    return Vector(((pts.min(axis=0) + pts.max(axis=0)) / 2.0).tolist())


def balloons(scene, cam, pic: Picture, step, items: dict) -> list:
    """[(item, x, y)]: each new piece's middle seen by ``cam``, 0 … 1 from the picture's bottom left (one per item)."""
    from bpy_extras.object_utils import world_to_camera_view
    by = {u: pic.rd.by[u] for u in list(step.uids) + list(step.fasteners) if u in pic.rd.by}
    its = I.step_items(step, items, by)
    out, seen = [], set()
    for u in list(step.uids) + list(step.fasteners):
        item = its.get(u)
        if item is None or item in seen:
            continue
        m = _middle([o for o in pic.rd.objects.get(u, ()) if o.type == "MESH"])
        if m is None:
            continue
        v = world_to_camera_view(scene, cam, m)
        if v.z <= 0:
            continue
        seen.add(item)
        out.append((item, min(1.0, max(0.0, v.x)), min(1.0, max(0.0, v.y))))
    return out


# ---------------------------------------------------------------------------
# rendering and the PDF
# ---------------------------------------------------------------------------

def picture_size(per_page: int, quality: str, scale: float = 1.0) -> tuple:
    """The pictures' size in pixels (Draft: half); ``scale`` < 1 for tests and the PC check (small pictures)."""
    from . import render
    w, h = SIZES.get(2 if int(per_page) == 2 else 1)
    pct = render.QUALITY.get(quality, render.QUALITY["draft"])[1] * float(scale or 1.0)
    return max(16, int(w * pct) // 100), max(16, int(h * pct) // 100)


def _setup(scene, quality: str, size: tuple) -> None:
    from . import render, section, world
    s = scene.fresing
    render.apply_quality(scene, quality, s.use_gpu)
    r = scene.render
    r.resolution_x, r.resolution_y = int(size[0]), int(size[1])
    r.resolution_percentage = 100
    r.pixel_aspect_x = r.pixel_aspect_y = 1.0
    world.apply(scene, s)
    from . import soil                               # task 0861b: the live ground at the frame shown
    soil.sync_for_render(scene)
    section.sync_for_render(scene)
    from . import ground_pieces                      # task 0800: the terrain's tufts, stones, clods near the camera
    ground_pieces.sync_for_render(scene)
    from . import rails                              # task 0904b: the stones of railway tracks near the camera
    rails.sync_for_render(scene)
    from . import shore_maps                         # task 0842b: the waves on the terrain's own coast
    shore_maps.sync_for_render(scene)
    from . import moving_water                       # task 0862b: the water at this frame worked out to the end
    moving_water.sync(scene)
    im = r.image_settings
    try:
        im.media_type = "IMAGE"
    except (AttributeError, TypeError):
        pass
    im.file_format = "PNG"
    im.color_mode = "RGBA"
    im.color_depth = "8"
    if s.background in ("COLOR", "TRANSPARENT"):
        r.film_transparent = True


def _render(scene, path: str) -> tuple:
    """Render the scene's camera to ``path`` (an RGB PNG over the project's background colour, white when it is see-
    through) and return (rgb bytes rows top first, w, h) for the PDF."""
    from ..core import lifting_pictures as LP
    from . import render
    s = scene.fresing
    tmp = path + ".tmp.png"
    scene.render.filepath = tmp
    bpy.ops.render.render(write_still=True, scene=scene.name)
    try:
        picture_file.when_free(picture_file.check, tmp)       # task 0849: Blender says nothing when the disk is full
        img = bpy.data.images.load(tmp, check_existing=False)
        try:
            w, h = img.size
            px = np.empty(w * h * 4, np.float32)
            img.pixels.foreach_get(px)
        finally:
            bpy.data.images.remove(img)
    except picture_file.Broken as exc:
        from . import queue
        full = queue.full_or(exc, os.path.dirname(path))
        raise full from exc
    finally:
        picture_file._remove(tmp)
    px = px.reshape(h, w, 4)
    if scene.render.film_transparent:
        bg = (tuple(render.linear_to_srgb(c) for c in s.background_color[:3]) if s.background == "COLOR"
              else (1.0, 1.0, 1.0))
        a = px[..., 3:4]
        px[..., :3] = px[..., :3] * a + np.asarray(bg, np.float32) * (1.0 - a)
    px[..., 3] = 1.0
    picture_file.write_whole(path, LP.png_bytes(px))
    rgb = (np.clip(px[::-1, :, :3], 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)
    return rgb.tobytes(), w, h


_BAD = re.compile(r'[\\/:*?"<>|]+')


def file_stem(project: str, view_name: str) -> str:
    """"<project> – <view> – assembly instructions" (a name Windows takes)."""
    return _BAD.sub("_", f"{project} – {view_name} – assembly instructions").strip(" .") or "assembly instructions"


def _project_name() -> str:
    path = bpy.data.filepath
    return bpy.path.display_name_from_filepath(path) if path else "Untitled"


def _version() -> str:
    try:
        from .. import bl_info
        return ".".join(str(x) for x in bl_info["version"])
    except Exception:  # noqa: BLE001
        try:
            from .. import __version__
            return str(__version__)
        except Exception:  # noqa: BLE001
            return ""


def run(scene, opts: dict, out_dir: str, progress=None, should_stop=None):
    """Make the instructions: a generator that yields (done, total) after each picture and returns the PDF's path.
    ``opts``: view, camera, quality, paper, per_page, balloons and, from the app, the steps as data (``to_data``)."""
    t0 = time.perf_counter()
    progress = progress or (lambda pct, msg: None)
    view = view_of(scene, opts.get("view", ""))
    if view is None or view.kind != "REALISTIC":
        raise RuntimeError(no_order_words(view))
    rd = pieces(scene, view)
    data = opts.get("steps")
    steps = I.from_data(data)[0] if data else I.plan(list(rd.by.values()))
    if data and any(u not in rd.by for s in steps for u in list(s.uids) + list(s.fasteners)):
        steps = I.plan(list(rd.by.values()))        # the model changed since the job was added: worked out again
    bill = I.bill(steps)
    items = I.items_of(bill)
    quality = opts.get("quality") or "draft"
    per_page = 2 if int(opts.get("per_page", 1) or 1) == 2 else 1
    scale = float(opts.get("scale") or 1.0)
    cam_src = bpy.data.objects.get(opts.get("camera") or "") if opts.get("camera") else None
    project = _project_name()
    stem = file_stem(project, view.name)
    folder = os.path.join(out_dir, stem)
    os.makedirs(folder, exist_ok=True)
    target_name = xviews.name_of(rd.target)
    info = S.Info(project=project, assembly=target_name, date=_dt.date.today().isoformat(), version=_version())
    total = len(steps) + 1
    files = []
    _setup(scene, quality, picture_size(1, quality, scale))
    from . import close_up                       # task 0918: what stands close to each picture's camera
    with Picture(scene, rd, cam_src if cam_src is not None and cam_src.type == "CAMERA" else None) as pic, close_up.swept():
        for k in range(0, len(steps) + 1):
            if should_stop is not None and should_stop():
                from . import queue
                raise queue.Stopped()
            progress(95.0 * k / total, f"Picture {k + 1} of {total}" + ("" if k else " (the whole assembly)"))
            r = scene.render
            r.resolution_x, r.resolution_y = picture_size(1 if k == 0 else per_page, quality, scale)
            if opts.get("samples"):                  # tests: a few samples
                scene.cycles.samples = int(opts["samples"])
            drawn = place_step(pic, steps, k)
            frame(scene, pic.cam, drawn)
            bpy.context.view_layer.update()
            name = "assembly.png" if k == 0 else f"step {k:02d}.png"
            path = os.path.join(folder, name)
            close_up.still(scene)
            got = _render(scene, path)
            files.append(path)
            if k == 0:
                info.cover = got
            else:
                info.pictures[k] = got
                if opts.get("balloons", True):
                    info.balloons[k] = balloons(scene, pic.cam, pic, steps[k - 1], items)
            yield k + 1, total
    from . import round_edges
    round_edges.off()                                # task 0855b: only in the pictures
    progress(96.0, "Writing the PDF")
    pdf_path = os.path.join(out_dir, stem + ".pdf")
    try:
        S.write(pdf_path, steps, bill, info, opts.get("paper") or "A4", per_page)
    except picture_file.Held:                         # task 0849: open in a reader – the pictures took long: both are kept
        from . import queue
        queue.NAME_NOTE.append(f"{os.path.basename(pdf_path)} is open in another program")
        pdf_path = picture_file.free_name(pdf_path)
        S.write(pdf_path, steps, bill, info, opts.get("paper") or "A4", per_page)
    LAST.clear()
    LAST.update({"path": pdf_path, "folder": folder, "steps": len(steps), "pictures": len(files), "files": files,
                 "seconds": time.perf_counter() - t0, "read_s": rd.seconds, "pieces": len(rd.by),
                 "titles": [s.title for s in steps], "balloons": dict(info.balloons)})
    return pdf_path


def make(scene, opts: dict, out_dir: str, progress=None, should_stop=None) -> str:
    """``run`` to its end: the PDF's path."""
    gen = run(scene, opts, out_dir, progress, should_stop)
    while True:
        try:
            next(gen)
        except StopIteration as e:
            return e.value


def done_words(path: str, steps: int) -> str:
    from ..core.words import plural
    return f"Assembly instructions: {plural(steps, 'step')} – saved {os.path.basename(path)}"
