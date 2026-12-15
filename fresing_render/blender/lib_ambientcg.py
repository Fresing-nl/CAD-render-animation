"""ambientCG in the asset picker (task 0510) – the Blender side of ``core/ambientcg.py``.

Registers the source ``ambientcg`` through 0508's hook (``libraries.register_source``), built like ``lib_polyhaven.py`` and
as gentle on ambientCG's one-person server as the study asked. Per tab:

* **360° photos** – their HDRIs, as .exr from the zip at the resolution picked under the item (1k … 8k, default 2k);
  Use makes it the background, packed into the project once (0508's ``use_photo``).
* **Materials** – their textures: the JPG zip is downloaded, only the maps the material uses are taken out and made into
  one material (``texture_material.write_folder``: box projection at one metre per picture – the API gives no real size –,
  ``fr_lib`` source ambientcg, CC0, the short link ``ambientcg.com/a/<id>``); 0273's window lists it under the source
  "ambientCG" and Use gives it to the group picked in 3 Looks.

Gentle: the list of a kind is read from the cache at once and fetched again (a helper thread, page by page, a pause between)
at most once a day, **only while the Assets window is open**; after a failure nothing is asked for 10 min, then 20 … 6 h;
**one request at a time** (``_ONE``); pictures only for the tiles drawn; files only on Use / Keep…. Every request asks
``allowed()`` first: Blender's online access and the organisation's set-up (``"online": false``). Down or slow = one plain
line (``status``); what is on this PC still works. Props are not on offer (ambientCG has no models the app can use).
"""

from __future__ import annotations

import json
import os
import queue
import shutil
import threading
import time

import bpy

from ..core import asset_picker as AP
from ..core import libraries as core
from ..core import ambientcg as PH
from ..core import texture_maps as TM
from . import libraries

MARK = ".fr_item.json"               # in an item's folder once every file is in: what Use reads
ICONS = {"hdri": "IMAGE_BACKGROUND", "material": "MATERIAL"}
THUMBS = "thumbs"
RES: dict = {"hdri": PH.DEFAULT_RES}  # the resolution picked for skies (per session; the item's rows change it)
_S: dict = {"lists": {}, "fetched": {}, "busy": set(), "error": {}, "built": {}, "gen": 0, "thumbs": None,
            "thumb_busy": set(), "loaded": set(), "fails": {}}
_Q: "queue.Queue" = queue.Queue()
_LOCK = threading.Lock()
_ONE = threading.Lock()              # one request at a time, whoever asks (their server is one person's)
_THUMB_WORKER: list = []
OPENER = None                         # tests put a stand-in for urllib's opener here
PAUSE = None                          # tests: no pause between two pages (None = ``PH.PAGE_PAUSE``)
NOW = None                            # tests: a stand-in for time.time


class _Opener:
    """The opener every request goes through: one at a time (``_ONE``), ambientCG's own hosts only."""

    def __call__(self, req, timeout=PH.TIMEOUT):
        with _ONE:
            return PH.checked(OPENER)(req, timeout=timeout)


def _now() -> float:
    return NOW() if NOW is not None else time.time()


def _version() -> str:
    from .. import __version__
    return __version__


def root() -> str:
    return PH.cache_root(bpy.app.cachedir)


def allowed() -> bool:
    """May the app ask ambientCG anything now? Blender's online access on and the set-ups' switch allowing it."""
    from . import asset_sources
    if not asset_sources.online():
        return False
    try:
        return core.source_allowed(PH.KEY, libraries.policy())
    except Exception:  # noqa: BLE001 - when the set-up cannot be read, ask nothing
        return False


def _window_open() -> bool:
    try:
        from . import material_picker
        return material_picker.window_open()
    except Exception:  # noqa: BLE001
        return False


def _changed() -> None:
    with _LOCK:
        _S["gen"] += 1
        _S["built"].clear()
    libraries.picker_changed()


# ---------------------------------------------------------------------------------------------- the lists


def _load(kind: str) -> None:
    if kind in _S["loaded"]:
        return
    _S["loaded"].add(kind)
    fetched, items = PH.read_cache(PH.list_path(root(), kind))
    if items is not None:
        _S["lists"][kind], _S["fetched"][kind] = items, fetched


def refresh(kind: str, force: bool = False, wait: bool = False) -> bool:
    """Fetch the list of ``kind`` again when it is a day old (``force``: now) – in a helper thread, never Blender's.
    Only while the Assets window is open (``force`` for the button and tests). True when a fetch was started."""
    _load(kind)
    if kind in _S["busy"] or not allowed():
        return False
    if not force and (not PH.stale(_S["fetched"].get(kind, 0.0), _now()) or not _window_open()):
        return False
    _S["busy"].add(kind)
    path, version = PH.list_path(root(), kind), _version()

    def work():
        try:
            items = PH.fetch_list(kind, version, _Opener(), pause=PAUSE)
            PH.write_cache(path, items, _now())
            _S["lists"][kind], _S["fetched"][kind] = items, _now()
            _S["error"].pop(kind, None)
            _S["fails"].pop(kind, None)
        except (OSError, ValueError) as exc:
            _S["error"][kind] = " ".join(str(exc).split())
            n = _S["fails"][kind] = _S["fails"].get(kind, 0) + 1
            # a failed fetch: tried again after a back-off (10 min, 20 … 6 h), never at each draw
            _S["fetched"][kind] = _now() - PH.MAX_AGE + PH.backoff(n)
        finally:
            _S["busy"].discard(kind)
            _changed()

    if wait or bpy.app.background:
        work()
    else:
        threading.Thread(target=work, daemon=True).start()
    return True


def status(kind: str) -> str:
    """One plain line for the window: busy, a failure, or ''."""
    if kind in _S["busy"]:
        return "ambientCG: reading its list…"
    if _S["error"].get(kind):
        return PH.OFFLINE if "no answer" in _S["error"][kind] else "ambientCG: " + _S["error"][kind]
    return ""


# ---------------------------------------------------------------------------------------------- items


def _thumb_path(asset_id: str) -> str:
    return os.path.join(root(), THUMBS, asset_id + ".png")


def _thumbs() -> set:
    if _S["thumbs"] is None:
        try:
            _S["thumbs"] = {n[:-4] for n in os.listdir(os.path.join(root(), THUMBS)) if n.endswith(".png")}
        except OSError:
            _S["thumbs"] = set()
    return _S["thumbs"]


def _res_of(kind: str) -> str:
    return RES.get("hdri", PH.DEFAULT_RES) if kind == "hdri" else (PH.TEXTURE_RES if kind == "material"
                                                                     else PH.TEXTURE_RES)


def _marks(kind: str) -> dict:
    """{folder name: mark} of the items of ``kind`` on this PC (one listing of the type's folder)."""
    base = os.path.join(root(), PH.FOLDERS[kind])
    out = {}
    try:
        names = os.listdir(base)
    except OSError:
        return out
    for n in names:
        p = os.path.join(base, n, MARK)
        try:
            with open(p, encoding="utf-8") as fh:
                m = json.load(fh)
            if isinstance(m, dict) and isinstance(m.get("main"), str):
                out[n] = m
        except (OSError, ValueError):
            continue
    return out


def _item(kind: str, e: dict, marks: dict, thumbs: set, version: str):
    res = _res_of(kind)
    folder = PH.item_folder(root(), kind, e["id"], res)
    mark = marks.get(os.path.basename(folder))
    code, file, on_pc, size = "", "", False, 0
    if mark is not None:
        size = int(mark.get("bytes") or 0)
        if kind == "material":
            file = os.path.join(folder, "material.blend")
            on_pc = os.path.isfile(file)
            code = str(mark.get("material") or "")
        else:
            file = os.path.join(folder, *mark["main"].split("/")) if mark["main"] else ""
            on_pc = bool(file) and os.path.isfile(file)
    elif kind == "material":
        file = os.path.join(folder, "material.blend")             # where it will be (0273's entry needs a file)
    side = PH.sidecar(e, kind, version)
    return AP.Item(key=f"{PH.KEY}:{kind}:{e['id']}", kind=kind, name=e["name"], source=PH.KEY,
                   source_label=PH.LABEL, licence=PH.LICENCE, may_travel="yes", on_pc=on_pc, size_bytes=size,
                   size_m=e.get("size_m") if kind == "material" else None, tags=tuple(e.get("tags") or ()),
                   description=e.get("description", ""), author=e.get("author", ""),
                   picture=_thumb_path(e["id"]) if e["id"] in thumbs else "", icon=ICONS[kind], file=file,
                   url=PH.page_url(e["id"]), sidecar=side, code=code, note=PH.FROM)


def entries(kind: str) -> list:
    """The items of ``kind`` (what was read before – a day-old list is fetched again in a helper thread)."""
    if kind not in PH.TYPES:
        return []
    refresh(kind)
    key = (kind, _res_of(kind), _S["gen"], id(_S["lists"].get(kind)))
    got = _S["built"].get(kind)
    if got is not None and got[0] == key:
        return got[1]
    marks, thumbs, version = _marks(kind), _thumbs(), _version()
    out = [_item(kind, e, marks, thumbs, version) for e in _S["lists"].get(kind) or ()]
    _S["built"][kind] = (key, out)
    return out


def find(kind: str, asset_id: str):
    return next((it for it in entries(kind) if it.key == f"{PH.KEY}:{kind}:{asset_id}"), None)


# ---------------------------------------------------------------------------------------------- pictures


def picture(item) -> str:
    """The item's picture when it is on this PC; else it is fetched (once, a helper thread) and '' for now."""
    aid = item.key.split(":", 2)[2]
    if aid in _thumbs():
        return _thumb_path(aid)
    if aid not in _S["thumb_busy"] and allowed() and PH.safe_id(aid):
        _S["thumb_busy"].add(aid)
        _Q.put(aid)
        _thumb_worker()
    return ""


def _fetch_thumb(aid: str, version: str, base: str) -> bool:
    with _ONE:
        return _fetch_thumb_now(aid, version, base)


def _fetch_thumb_now(aid: str, version: str, base: str) -> bool:
    """One item's picture into the cache (a helper thread). False when it did not come (the icon stays; tried again
    at the next start)."""
    try:
        data = PH.get(PH.thumb_url(aid), version, PH.MAX_THUMB, OPENER)
        if data[:8] != b"\x89PNG\r\n\x1a\n":
            return False
        os.makedirs(base, exist_ok=True)
        tmp = os.path.join(base, f".{aid}.{os.getpid()}.{threading.get_ident()}.tmp")
        with open(tmp, "wb") as fh:
            fh.write(data)
        os.replace(tmp, os.path.join(base, aid + ".png"))
        _thumbs().add(aid)
        return True
    except (OSError, ValueError):
        return False


def _thumb_worker() -> None:
    if _THUMB_WORKER and _THUMB_WORKER[0].is_alive():
        return
    version, base = _version(), os.path.join(root(), THUMBS)

    def work():
        while True:
            try:
                aid = _Q.get(timeout=2.0)
            except queue.Empty:
                return
            if _fetch_thumb(aid, version, base):
                _changed()

    if bpy.app.background:
        work()
        return
    t = threading.Thread(target=work, daemon=True)
    _THUMB_WORKER[:] = [t]
    t.start()


# ---------------------------------------------------------------------------------------------- download and use


def download(item, progress, cancel) -> str:
    """The item's files into its cache folder (a helper thread): one request names its downloads, one zip is fetched
    (size checked against the answer), only what is used is taken out and the zip is deleted. Returns the folder."""
    from . import asset_sources
    if not allowed():
        raise ValueError(core.COMPANY_ONLY if asset_sources.online() else
                         "This PC is offline (or Blender's online access is off): only items on this PC can be used.")
    kind, aid = item.key.split(":", 2)[1:]
    if kind not in PH.TYPES or not PH.safe_id(aid):
        raise ValueError("ambientCG has no such item.")
    version = _version()
    with _ONE:
        answer = PH.get_json(PH.downloads_url(aid), version, PH.MAX_FILES, OPENER)
    plan = PH.plan(kind, answer, aid, _res_of(kind))
    folder = PH.item_folder(root(), kind, aid, plan["res"])
    zpath = os.path.join(folder, plan["path"])
    with _ONE:
        core.fetch(plan["url"], zpath, plan["size"], "", version, opener=PH.checked(OPENER), cancel=cancel,
                   progress=progress)
    try:
        got = PH.extract(zpath, folder, kind)
    finally:
        try:
            os.remove(zpath)                            # the zip is not kept: its files are
        except OSError:
            pass
    if aid not in _thumbs():                         # its picture too (the material's, Keep…'s preview): one small file
        with _ONE:
            _fetch_thumb_now(aid, version, os.path.join(root(), THUMBS))
    mark = {"id": aid, "kind": kind, "res": plan["res"], "main": got["main"], "bytes": got["bytes"],
            "files": got["files"], "fetched": _now()}
    tmp = os.path.join(folder, MARK + ".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(mark, fh)
    os.replace(tmp, os.path.join(folder, MARK))
    return folder


def finish(item, folder: str) -> str:
    """On Blender's thread after a download: a texture's maps become its material (once). Returns what Use reads."""
    kind = item.kind
    folder = folder if folder and os.path.isdir(folder) else os.path.dirname(item.file)
    if kind == "material":
        blend = os.path.join(folder, "material.blend")
        if not os.path.isfile(blend):
            make_material(item, folder)
        _changed()
        return blend
    _changed()
    m = _read_mark(folder)
    return os.path.join(folder, *m["main"].split("/")) if m and m.get("main") else folder


def _read_mark(folder: str) -> dict | None:
    try:
        with open(os.path.join(folder, MARK), encoding="utf-8") as fh:
            m = json.load(fh)
        return m if isinstance(m, dict) else None
    except (OSError, ValueError):
        return None


def make_material(item, folder: str) -> str:
    """The texture's maps in ``folder`` -> ``material.blend`` + ``material.json`` there (one metre per picture: the API gives
    no real size), the picture from its thumbnail. Returns the material's name."""
    from . import texture_material
    from ..core import material_files as F
    m = _read_mark(folder) or {}
    files = [os.path.join(folder, *p.split("/")) for p in m.get("files") or []] or TM.folder_files(folder)
    maps = TM.recognise(files)
    size = float(item.size_m[0]) if item.size_m else TM.DEFAULT_SIZE
    texture_material.write_folder(folder, item.name, maps, size, item.sidecar,
                                  description=(item.description + " " if item.description else "") + PH.FROM + ".",
                                  ident=("acg-" + item.key.split(":", 2)[2])[:60])
    with open(os.path.join(folder, F.JSON_NAME), encoding="utf-8") as fh:
        name = json.load(fh)["blend"]["material"]
    thumb = _thumb_path(item.key.split(":", 2)[2])
    if os.path.isfile(thumb):
        shutil.copyfile(thumb, os.path.join(folder, F.PICTURE_NAME))
    m["material"] = name
    with open(os.path.join(folder, MARK), "w", encoding="utf-8") as fh:
        json.dump(m, fh)
    return name


# ---------------------------------------------------------------------------------------------- the item's own rows


def details(layout, context, item) -> None:
    """Under the picked item: for a photo the resolution, ambientCG's credit line (optional) with a button that copies
    it, and what the server said when it could not be reached."""
    col = layout.column(align=True)
    if item.kind == "hdri":
        row = col.row(align=True)
        row.label(text="Resolution")
        for r in PH.RESOLUTIONS:
            op = row.operator("fresing.ambientcg_resolution", text=r, depress=RES["hdri"] == r)
            op.res = r
    row = col.row(align=True)
    row.label(text="Credit (optional): " + item.name + " from ambientCG.com, CC0")
    op = row.operator("fresing.ambientcg_credit", text="Copy credit line")
    op.name = item.name
    line = status(item.kind)
    if line:
        r = col.row()
        r.active = False
        r.label(text=line, icon="INFO")


class FRESING_OT_ambientcg_resolution(bpy.types.Operator):
    """The size the 360° photos of ambientCG are downloaded in: 1k (quick, soft in the background), 2k (the usual), 4k
    (a sharp background in a large render; about 4 x the download), 8k (very large, about 15 x)"""

    bl_idname = "fresing.ambientcg_resolution"
    bl_label = "Resolution"
    bl_options = {"REGISTER", "INTERNAL"}
    fr_client_view = "the download size of a 360° photo, as Use 360° photo is allowed; changes nothing in the " \
                     "project (task 0704)"

    res: bpy.props.StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        if self.res not in PH.RESOLUTIONS:
            return {"CANCELLED"}
        RES["hdri"] = self.res
        _changed()
        return {"FINISHED"}


class FRESING_OT_ambientcg_credit(bpy.types.Operator):
    """Copies ambientCG's suggested credit line for this item to the clipboard. ambientCG's items are CC0: a credit is
    appreciated, never required. Paste it where you show the picture, if you like"""

    bl_idname = "fresing.ambientcg_credit"
    bl_label = "Copy credit line"
    bl_options = {"REGISTER", "INTERNAL"}
    fr_client_view = "copies a credit line to the clipboard; changes nothing in the project (task 0704)"

    name: bpy.props.StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        context.window_manager.clipboard = PH.credit_line(self.name or "this item")
        self.report({"INFO"}, "The credit line is on the clipboard.")
        return {"FINISHED"}


# ---------------------------------------------------------------------------------------------- the PC check


def reachable(timeout: float = 8.0) -> str:
    """The PC check's line (offline-safe): "reachable", "not checked: …" or "not reachable: …"."""
    from . import asset_sources
    if not asset_sources.online():
        return "not checked: Blender's online access is off"
    if not allowed():
        return "not checked: your organisation's set-up has the online sources off"
    try:
        with _ONE:
            PH.get(PH.API + "/assets?type=hdri&limit=1", _version(), 64 * 1024, OPENER, timeout=timeout)
    except (OSError, ValueError) as exc:
        return "not reachable: " + " ".join(str(exc).split())
    return "reachable"


def forget() -> None:
    _S.update(lists={}, fetched={}, busy=set(), error={}, built={}, thumbs=None, thumb_busy=set(), loaded=set(),
              fails={})
    _S["gen"] += 1
    RES["hdri"] = PH.DEFAULT_RES


CLASSES = (FRESING_OT_ambientcg_resolution, FRESING_OT_ambientcg_credit)


def register() -> None:
    """The source (its classes are in ``CLASSES``, registered with the app's)."""
    libraries.register_source(PH.KEY, entries, picture=picture, download=download, finish=finish, details=details)


def unregister() -> None:
    libraries.unregister_source(PH.KEY)
    core.show(PH.KEY, False)
