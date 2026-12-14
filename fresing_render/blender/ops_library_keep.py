"""Keep… and + Add my own… (task 0507; study 0286 section D, owner's picks keep and add-own, 4 Dec 2026).

* **Keep…** (``fresing.library_keep``, ``keep``): an asset of a library by address that is downloaded (in Blender's
  cache, 0506's ``on_pc``) is copied into a writable folder of its kind – Mine first, a Department / Company folder only
  when it can be written – as a folder of its own with ``asset.json`` beside it (where it came from, its licence).
  Never over anything (``<name> (2)``); nothing is ever deleted. A kept item is a plain file: it stays usable offline,
  after a restart, and when its source removes it (``kept_status``: "newer version online – Update" / "no longer
  online"). 0508's picker puts the button beside each asset.
* **+ Add my own…** (``fresing.library_add_own``, ``add_own``): one file window (.exr / .hdr / .blend). The kind comes
  from the file – a photo goes to 360° photos (Backgrounds), a .blend to Environments (one collection) or Props
  (objects); only when a .blend fits both is the user asked (``fresing.library_add_own_kind``). Where: Mine,
  Department or Company – only levels with a folder that can be written. ``asset.json`` says ``"source": "own"``.
  A .blend whose pictures lie outside it and are not found is refused with one plain line (nothing copied).

Neither button is in ``lock.ALLOWED``: the Client view never adds files.
"""

from __future__ import annotations

import os

import bpy
from bpy.props import EnumProperty, StringProperty

from ..core import libraries as core
from ..core import locations as L
from . import libraries, locations

LEVELS = (("mine", "Mine", "Your own folder of that kind (Fresing Settings > Locations)"),
          ("department", "Department", "Your department's folder – only when you may write to it"),
          ("company", "Company", "Your company's folder – only when you may write to it"))
KIND_TITLE = {"hdri": "360° photo", "material": "material", "environment": "environment", "prop": "prop"}
_ITEMS: dict = {}                     # Blender needs the enum items kept alive


def _version() -> str:
    from .. import __version__
    return __version__


def _refresh() -> None:
    locations._changed()                                # every list reads its folders again
    for win in getattr(bpy.context.window_manager, "windows", ()):
        for area in win.screen.areas:
            area.tag_redraw()


# ---------------------------------------------------------------------------------------------- where to


def folder_at(fkind: str, level: str = "") -> str:
    """The first folder of a kind something new may go into – of ``level`` ("mine" / "department" / "company") when
    given, else Mine first. Made when it is a Mine folder that is not there yet; '' when there is none."""
    for loc in sorted(locations.folders(fkind), key=lambda x: 0 if x.level == "mine" else 1):
        if level and loc.level != level:
            continue
        if locations._usable_for_saving(loc):
            try:
                os.makedirs(loc.path, exist_ok=True)
            except OSError:
                continue
            locations.made(loc.path)
            return loc.path
    return ""


def levels_for(fkinds) -> list:
    """The levels that have a folder something new may go into, for any of these kinds (Mine first)."""
    have = set()
    for fk in fkinds:
        for loc in locations.folders(fk):
            if loc.level in ("mine", "department", "company") and locations._usable_for_saving(loc):
                have.add(loc.level)
    return [lv for lv in LEVELS if lv[0] in have]


def _no_folder(fkind: str, level: str = "") -> str:
    title = L.kind(fkind).title
    if level and level != "mine":
        return (f"There is no {dict((k, t) for k, t, _d in LEVELS)[level]} folder for {title} that you may write "
                "to – pick Mine, or ask who looks after your set-up.")
    return f"There is no folder for {title} to put it in: add one in Fresing Settings > Locations."


# ---------------------------------------------------------------------------------------------- Keep…


def find(library: str, asset: str):
    """(library row, Listing, Asset, cache folder) of a library's asset; ValueError (plain words) when not there."""
    lib = libraries.library(library)
    if lib is None:
        raise ValueError(f"There is no library called \"{library}\" in Fresing Settings > Assets.")
    folder = libraries.folder_of(lib)
    lst = core.listing(folder)
    if lst is None:
        raise ValueError(f"\"{library}\" has no listing on this PC yet – it comes in once you are online.")
    a = next((x for x in lst.assets if x.name == asset), None)
    if a is None:
        raise ValueError(f"\"{asset}\" is not in the listing of \"{library}\".")
    return lib, lst, a, folder


def keep(library: str, asset: str, dest: str = "") -> str:
    """Copy a downloaded asset of a library into ``dest`` (else the first writable folder of its kind, Mine first)
    with its ``asset.json``. Returns the kept file's path; ValueError / OSError with a plain sentence."""
    lib, lst, a, folder = find(library, asset)
    if not a.file or a.file not in core.on_pc(folder, lst):
        raise ValueError(f"\"{asset}\" is not on this PC yet: use it once while online, then keep it.")
    kind = core.kind_of(a)
    if not kind:
        raise ValueError(f"\"{asset}\" is a kind of asset the app has no folder for ({a.id_type or 'unknown'}).")
    fkind = core.FOLDER_OF[kind]
    dest = dest or folder_at(fkind)
    if not dest:
        raise ValueError(_no_folder(fkind))
    if not locations._can_write(dest):
        raise ValueError(f"You may not write to {dest} – pick another folder.")
    src = os.path.join(folder, *a.file.split("/"))
    extra = {}
    if a.thumbnail:
        thumb = os.path.join(folder, *a.thumbnail.split("/"))
        if os.path.isfile(thumb):
            extra["preview" + os.path.splitext(thumb)[1]] = thumb
    side = core.sidecar_of_asset(a, lib, app=_version())
    path = core.keep_file(src, dest, a.name, side, extra)
    _refresh()
    return path


def keep_item(item, dest: str = "") -> str:
    """Task 0509: Keep… for an item of an online source (Poly Haven): its file and what lies beside it in its cache
    folder (a model's pictures, a material's ``material.json`` and picture) copied into ``dest`` (else the first
    writable folder of its kind, Mine first) with its ``asset.json``. Returns the kept file's path."""
    if not item.on_pc or not item.file or not os.path.isfile(item.file):
        raise ValueError(f"\"{item.name}\" is not on this PC yet: use it once while online, then keep it.")
    fkind = core.FOLDER_OF.get(item.kind, "")
    if not fkind:
        raise ValueError(f"\"{item.name}\" is a kind of item the app has no folder for.")
    dest = dest or folder_at(fkind)
    if not dest:
        raise ValueError(_no_folder(fkind))
    if not locations._can_write(dest):
        raise ValueError(f"You may not write to {dest} – pick another folder.")
    here = os.path.dirname(item.file)
    extra = {}
    for base, dirs, files in os.walk(here):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for n in files:
            full = os.path.join(base, n)
            if n.startswith(".") or n == core.SIDECAR or os.path.samefile(full, item.file):
                continue
            if item.kind == "hdri" and os.path.splitext(n)[1].lower() in core.PHOTO_EXTS:
                continue                                   # another resolution of the same sky is not taken along
            if item.kind == "material" and base == here and n not in ("material.json", "picture.png"):
                continue                                   # the maps are packed inside material.blend
            extra[os.path.relpath(full, here).replace(os.sep, "/")] = full
    pic = libraries.picture_of(item) if item.kind != "material" else ""
    if pic and os.path.isfile(pic):
        extra.setdefault("preview" + os.path.splitext(pic)[1], pic)
    side = dict(item.sidecar or core.sidecar(item.name, item.kind, item.source))
    side["kept_by_app"] = _version()
    side["sha256"] = ""
    path = core.keep_file(item.file, dest, item.name, side, extra)
    _refresh()
    return path


def kept_status(item: str) -> str:
    """A kept item (its folder or a file in it) against its library now: the line for the picker – "newer version
    online – Update", "no longer online (kept, still usable)" or '' (the same, own, or no listing to compare)."""
    side = core.read_sidecar(item if os.path.isdir(item) else os.path.dirname(item))
    if side is None or side.get("source") != "address":
        return ""
    lib = next((x for x in libraries.libraries_now() if x["url"] == side.get("source_url")), None)
    if lib is None:
        return ""
    return core.newer_text(core.newer_online(side, libraries.listing_of(lib)))


def _keep_where(self, context):
    try:
        kind = core.FOLDER_OF.get(self.fkind, "")
        rows = locations.save_choices(kind) if kind else []
    except Exception:  # noqa: BLE001
        rows = []
    _ITEMS["keep"] = [(p, label, p) for p, label in rows] or [("NONE", "No folder you may write to", "")]
    return _ITEMS["keep"]


class FRESING_OT_library_keep(bpy.types.Operator):
    """Copies this downloaded asset into your own folder of its kind (Mine first; a Department or Company folder only
    when you may write to it), with a note of where it came from and its licence. It stays usable offline and when
    its library removes it. Nothing is ever overwritten"""

    bl_idname = "fresing.library_keep"
    fr_form = "popup"                 # one choice: which of your folders the kept asset goes into (task 0507)
    bl_label = "Keep…"
    bl_options = {"REGISTER"}

    library: StringProperty(name="Library", options={"SKIP_SAVE", "HIDDEN"})
    asset: StringProperty(name="Asset", options={"SKIP_SAVE", "HIDDEN"})
    key: StringProperty(name="Item", options={"SKIP_SAVE", "HIDDEN"})        # task 0509: an online source's item
    fkind: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    where: EnumProperty(name="Keep in", items=_keep_where,
                        description="The folder the copy goes into: your own, or your department's or company's when "
                                    "you may write to it")

    def _item(self):
        from . import ops_asset_picker
        return ops_asset_picker.find_item(self.key) if self.key else None

    def invoke(self, context, event):
        if self.key:
            it = self._item()
            if it is None:
                self.report({"ERROR"}, "That item is not there any more")
                return {"CANCELLED"}
            self.fkind, self.asset = it.kind, it.name
        else:
            try:
                _lib, _lst, a, _folder = find(self.library, self.asset)
            except ValueError as exc:
                self.report({"ERROR"}, str(exc))
                return {"CANCELLED"}
            self.fkind = core.kind_of(a)
        if len(_keep_where(self, context)) > 1:
            return context.window_manager.invoke_props_dialog(self, width=420, title=f"Keep \"{self.asset}\"",
                                                              confirm_text="Keep")
        return self.execute(context)

    def draw(self, context):
        self.layout.prop(self, "where")

    def execute(self, context):
        dest = self.where if self.where and self.where != "NONE" else ""
        try:
            if self.key:
                it = self._item()
                if it is None:
                    raise ValueError("that item is not there any more")
                self.asset = it.name
                path = keep_item(it, dest)
            else:
                path = keep(self.library, self.asset, dest)
        except (ValueError, OSError) as exc:
            self.report({"ERROR"}, f"Not kept: {exc}")
            return {"CANCELLED"}
        self.report({"INFO"}, f"Kept \"{self.asset}\" in {os.path.dirname(os.path.dirname(path))}")
        return {"FINISHED"}


# ---------------------------------------------------------------------------------------------- + Add my own…


def blend_contents(path: str) -> dict:
    """What a .blend holds, read without opening it: ``{"collections", "objects", "kinds", "extra", "missing",
    "outside"}`` – ``extra`` = {path relative to the .blend: file} of its pictures beside it (copied along),
    ``missing`` = pictures that are not found, ``outside`` = pictures found outside its folder (left where they are).
    The pictures are linked for a moment to read their paths, then the link is taken out again."""
    path = os.path.abspath(path)
    before = {lib.as_pointer() for lib in bpy.data.libraries}
    out = {"collections": 0, "objects": 0, "kinds": [], "extra": {}, "missing": [], "outside": []}
    try:
        with bpy.data.libraries.load(path, link=True) as (src, dst):
            out["collections"], out["objects"] = len(src.collections), len(src.objects)
            dst.images = list(src.images)
    except Exception as exc:  # noqa: BLE001 - not a .blend this Blender reads
        raise ValueError(f"{os.path.basename(path)} could not be read as a Blender file ({exc}).") from None
    base = os.path.dirname(path)
    try:
        for lib in list(bpy.data.libraries):
            if lib.as_pointer() in before:
                continue
            for img in [i for i in bpy.data.images if i.library == lib]:
                if img.packed_file is not None or img.source in ("GENERATED", "VIEWER") or not img.filepath:
                    continue
                if "<UDIM>" in img.filepath or img.source in ("TILED", "SEQUENCE", "MOVIE"):
                    continue                                    # tiles and sequences: the app does not follow them
                full = os.path.normpath(bpy.path.abspath(img.filepath, library=lib))
                if not os.path.isfile(full):
                    out["missing"].append(img.name)
                    continue
                rel = os.path.relpath(full, base) if img.filepath.startswith("//") else ""
                if rel and not rel.startswith("..") and not os.path.isabs(rel):
                    out["extra"][rel.replace(os.sep, "/")] = full
                else:
                    out["outside"].append(img.name)
    finally:
        for lib in list(bpy.data.libraries):
            if lib.as_pointer() not in before:
                bpy.data.libraries.remove(lib)
    out["kinds"] = core.kinds_of_blend(out["collections"], out["objects"])
    return out


def kinds_of_file(path: str) -> tuple[list, dict | None]:
    """The kinds a file fits (hdri / environment / prop) and, for a .blend, ``blend_contents``."""
    ext = os.path.splitext(path)[1].lower()
    if ext in core.PHOTO_EXTS:
        return ["hdri"], None
    if ext == ".blend":
        info = blend_contents(path)
        return info["kinds"], info
    return [], None


def add_own(path: str, kind: str = "", level: str = "mine") -> tuple[str, str]:
    """Put a file of the user's own into a folder of its kind at ``level`` with ``asset.json`` (``source "own"``).
    ``kind`` '' = from the file (ValueError when a .blend fits both: the caller asks). Returns (the copied file's
    path, a note – '' or a plain line about pictures left where they are)."""
    path = bpy.path.abspath(path)
    if not os.path.isfile(path):
        raise ValueError("Pick a file: a 360° photo (.exr / .hdr) or a Blender file (.blend).")
    kinds, info = kinds_of_file(path)
    if not kinds:
        if info is not None:
            raise ValueError(f"{os.path.basename(path)} holds no objects and no collection to use.")
        raise ValueError(f"{os.path.basename(path)} is not a 360° photo (.exr / .hdr) or a Blender file (.blend).")
    if not kind:
        if len(kinds) > 1:
            raise ValueError("both")
        kind = kinds[0]
    if kind not in kinds:
        raise ValueError(f"{os.path.basename(path)} is not a Blender file with "
                         + ("one collection" if kind == "environment" else "objects") + ".")
    note = ""
    extra = {}
    if info is not None:
        if info["missing"]:
            names = ", ".join(info["missing"][:3]) + (f" and {len(info['missing']) - 3} more"
                                                       if len(info["missing"]) > 3 else "")
            raise ValueError(f"Not added: {os.path.basename(path)} uses pictures that are outside the file and not "
                             f"found ({names}). Pack them in Blender (File > External Data > Pack Resources) and add "
                             "it again.")
        extra = info["extra"]
        if info["outside"]:
            note = (f"{len(info['outside'])} of its pictures lie elsewhere on this PC and were left there: pack them "
                    "in Blender to take them along.")
    fkind = core.FOLDER_OF[kind]
    dest = folder_at(fkind, level)
    if not dest:
        raise ValueError(_no_folder(fkind, level))
    name = os.path.splitext(os.path.basename(path))[0]
    side = core.sidecar(name, kind, core.OWN, licence=core.OWN, pass_on=True, app=_version())
    out = core.keep_file(path, dest, name, side, extra)
    _refresh()
    return out, note


def _levels(self, context):
    try:
        rows = levels_for(("backgrounds", "environments", "props"))
    except Exception:  # noqa: BLE001
        rows = []
    _ITEMS["levels"] = list(rows) or [("mine", "Mine", "Your own folder of that kind")]
    return _ITEMS["levels"]


def _report_added(op, out: str, note: str, kind: str) -> None:
    op.report({"WARNING" if note else "INFO"},
              f"Added your {KIND_TITLE[kind]} \"{os.path.basename(os.path.dirname(out))}\" to "
              f"{os.path.dirname(os.path.dirname(out))}" + (f". {note}" if note else ""))


class FRESING_OT_library_add_own(bpy.types.Operator):
    """Puts a file of your own into your library in one go: a 360° photo (.exr / .hdr) shows in the photo list, a
    Blender file goes to Environments (one collection) or Props (objects). Pick the file, and where it goes: Mine, or
    your department's or company's folder when you may write to it"""

    bl_idname = "fresing.library_add_own"
    bl_label = "Add my own…"
    bl_options = {"REGISTER"}

    filepath: StringProperty(subtype="FILE_PATH", options={"SKIP_SAVE"})
    filter_glob: StringProperty(default="*.exr;*.hdr;*.blend", options={"HIDDEN", "SKIP_SAVE"})
    where: EnumProperty(name="Put it in", items=_levels,
                        description="Mine: your own folder. Department / Company: your organisation's folder, only "
                                    "when you may write to it")

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "where")
        layout.label(text=".exr / .hdr: a 360° photo")
        layout.label(text=".blend: an environment or a prop")

    def execute(self, context):
        try:
            out, note = add_own(self.filepath, "", self.where)
        except ValueError as exc:
            if str(exc) == "both":
                bpy.ops.fresing.library_add_own_kind("INVOKE_DEFAULT", filepath=self.filepath, where=self.where)
                return {"FINISHED"}
            self.report({"ERROR"}, str(exc) if str(exc).startswith("Not added") else f"Not added: {exc}")
            return {"CANCELLED"}
        except OSError as exc:
            self.report({"ERROR"}, f"Not added: {exc}")
            return {"CANCELLED"}
        _report_added(self, out, note, kind=_kind_of_out(out))
        return {"FINISHED"}


def _kind_of_out(out: str) -> str:
    side = core.read_sidecar(os.path.dirname(out)) or {}
    return side.get("kind") if side.get("kind") in KIND_TITLE else "prop"


class FRESING_OT_library_add_own_kind(bpy.types.Operator):
    """This Blender file fits both: an environment (a place the machine stands in, one collection) or a prop (things
    for scale beside the machine). Pick which"""

    bl_idname = "fresing.library_add_own_kind"
    fr_form = "popup"                 # one question when a .blend fits both: Environment or Prop (task 0507)
    bl_label = "Environment or prop?"
    bl_options = {"REGISTER", "INTERNAL"}

    filepath: StringProperty(subtype="FILE_PATH", options={"SKIP_SAVE", "HIDDEN"})
    where: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    kind: EnumProperty(name="Add it as", items=[
        ("environment", "Environment", "A place the machine stands in: the whole collection is added, the machine "
                                       "on its floor"),
        ("prop", "Prop", "Things for scale: put beside the machine at their real size")], default="prop")

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=420, title="Environment or prop?",
                                                          confirm_text="Add")

    def draw(self, context):
        self.layout.label(text=os.path.basename(self.filepath) + " fits both:")
        self.layout.prop(self, "kind", expand=True)

    def execute(self, context):
        try:
            out, note = add_own(self.filepath, self.kind, self.where or "mine")
        except (ValueError, OSError) as exc:
            self.report({"ERROR"}, str(exc) if str(exc).startswith("Not added") else f"Not added: {exc}")
            return {"CANCELLED"}
        _report_added(self, out, note, self.kind)
        return {"FINISHED"}


CLASSES = (FRESING_OT_library_keep, FRESING_OT_library_add_own, FRESING_OT_library_add_own_kind)
