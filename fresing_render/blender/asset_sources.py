"""The asset picker's own sources (task 0508): Fresing, libraries by address, Company / Department / Mine.

Each registers with ``libraries.register_source`` (the source hook; the online sources of 0509 / 0510 / 0511 add a
module like this one and one line in ``__init__.py``).

* **Fresing** (``pack``): the built-in surroundings (``env.BUILT``) and props (``env.PROPS``) – with the Fresing assets
  pack's picture of the same id when the pack is there and the project may use it –, and the pack's 360° photos
  (``world.pack_photos``). Always first; always "on this PC".
* **Libraries by address** (``address``, 0506): the listing Blender keeps in its cache, read by the app itself
  (``libraries.listing_of``); a "⤓" item is downloaded by ``core.fetch`` into that same cache folder, so Blender and
  the app see the same file. Never while offline, never an address the company switch turned off.
* **Company / Department / Mine** (0507): the Backgrounds (360° photos), Environments and Props folders of Fresing
  Settings > Locations, read in a helper thread (a server folder never makes the window wait); an item's
  ``asset.json`` gives its licence and where it came from, a plain file of the user's has "?" and "ask".
"""

from __future__ import annotations

import os
import threading
import time

import bpy

from ..core import asset_picker as AP
from ..core import libraries as core
from ..core import surroundings as env
from . import libraries

PHOTO_EXTS = (".exr", ".hdr")
FOLDER_KIND = {"hdri": ("backgrounds", PHOTO_EXTS), "environment": ("environments", (".blend",)),
               "prop": ("props", (".blend",))}
PICTURES = ("preview.webp", "preview.png", "preview.jpg", "picture.png", "picture.jpg")
LOCAL_TTL = 30.0                      # seconds a read of the folders is used before it is read again
CODE_LICENCE = "GPL-3.0-or-later (built into the app)"
PROP_ICONS = {"PERSON": "USER", "CONTAINER": "PACKAGE", "PALLET": "MESH_GRID", "BARRIER": "CON_TRACKTO",
              "IBC": "MESH_CUBE", "GAS_RACK": "MOD_ARRAY", "TOOL_TROLLEY": "TOOL_SETTINGS",
                 "SPEED_BUMP": "SPHERECURVE", "KERB": "SNAP_EDGE", "LAMP_MAST": "LIGHT_SPOT"}
STRIP_ENVIRONMENTS = ("FACTORY", "SEA", "QUAY")     # the panel strip's built-ins (hall, sea, quay …)


# ---------------------------------------------------------------------------------------------- Fresing


def _registry():
    try:
        from . import assets
        reg = assets.registry()
        return reg if reg.pack is not None and assets.use_pack() else None
    except Exception:  # noqa: BLE001 - no pack: the built-ins alone
        return None


def _pack_picture(reg, full_id: str) -> str:
    if reg is None or not reg.has(full_id):
        return ""
    a = reg.usable[full_id]
    pic = reg.pack.path(a.picture) if a.picture else ""
    return pic if pic and os.path.isfile(pic) else ""


def _pack_licence(reg) -> str:
    """The pack's own licence, named so its badge is FAL whatever the pack's id (the real one: fresing-assets-1.0)."""
    if reg is None:
        return ""
    ident = getattr(reg.pack, "licence_id", "") or ""
    if ident.lower().startswith("fresing"):
        return ident
    return f"Fresing assets licence (FAL, {ident})" if ident else "Fresing assets licence (FAL)"


def fresing_entries(kind: str) -> list:
    reg = _registry()
    out = []
    if kind == "environment":
        for k in env.BUILT:
            info = env.KIND[k]
            pic = _pack_picture(reg, "environment:" + k)
            out.append(AP.Item(key=f"fresing:environment:{k}", kind=kind, name=info.label, source="pack",
                               source_label="Fresing", licence=_pack_licence(reg) if pic else CODE_LICENCE,
                               may_travel="yes", description=info.description, picture=pic, icon=info.icon,
                               code=k, tags=(env.GROUP_LABELS.get(info.group, ""),)))
    elif kind == "prop":
        for k, (label, desc) in env.PROPS.items():
            pic = _pack_picture(reg, "prop:" + k)
            out.append(AP.Item(key=f"fresing:prop:{k}", kind=kind, name=label, source="pack", source_label="Fresing",
                               licence=_pack_licence(reg) if pic else CODE_LICENCE, may_travel="yes",
                               description=desc, picture=pic, icon=PROP_ICONS.get(k, "MESH_CUBE"), code=k))
    elif kind == "part":                              # task 0859b: the parts library, set by set
        from ..core import parts
        for k in parts.kinds().values():
            out.append(AP.Item(key=f"fresing:part:{k.id}", kind=kind, name=k.label, source="pack", source_label="Fresing",
                               licence=CODE_LICENCE, may_travel="yes", icon="TOOL_SETTINGS", code=k.id,
                               description=f"{k.set}. A part you can resize: {k.text(k.settle(k.start).s)}" +
                                           (f". Type for example {', '.join(k.tries[:3])}" if k.tries else ""),
                               tags=(k.set, *k.words, *k.tries)))
    elif kind == "vehicle":                           # task 0883m: ready vehicles, put together from the app's own shapes
        from . import ops_truck_page
        out += ops_truck_page.ready_items(CODE_LICENCE)
    elif kind == "hdri":
        from . import world
        for value, label, pic in world.pack_photos():
            out.append(AP.Item(key=f"fresing:hdri:{world.photo_id(value)}", kind=kind,
                               name=label.split("  ·  ")[0], source="pack", source_label="Fresing",
                               licence=_pack_licence(reg), may_travel="yes",
                               description="A 360° photo of the Fresing assets pack. It is kept inside the project",
                               picture=pic if pic and os.path.isfile(pic) else "", icon="IMAGE_BACKGROUND",
                               code=value))
    return out


# ---------------------------------------------------------------------------------------------- libraries by address


def address_entries(kind: str) -> list:
    out = []
    for lib in libraries.libraries_now():
        if not lib["on"]:
            continue
        folder = libraries.folder_of(lib)
        lst = libraries.listing_of(lib)
        if lst is None:
            continue
        have = core.on_pc(folder, lst)
        for a in lst.assets:
            if core.kind_of(a) == kind:
                out.append(AP.from_asset(a, lib, folder, have, kind))
    return out


def online() -> bool:
    """Blender's online access (Preferences > System; off = the PC is treated as offline). Tests stand in for it."""
    return bool(bpy.app.online_access)


def address_download(item, progress, cancel) -> str:
    """The asset's file into the library's cache folder (where Blender keeps its own downloads)."""
    if not online():
        raise OSError("This PC is offline (or Blender's online access is off): only items on this PC can be used.")
    if not libraries.request_ok(item.url):
        raise ValueError(core.COMPANY_ONLY)
    if not item.url or not item.file:
        raise ValueError(f"\"{item.name}\" names no file in its library's listing.")
    from .. import __version__
    return core.fetch(item.url, item.file, item.size_bytes, item.sha256, __version__, progress=progress,
                      cancel=cancel)


# ---------------------------------------------------------------------------------------------- Company / Dept / Mine

_LOCAL: dict = {"items": {}, "time": -1e9, "gen": None, "busy": False, "result": None}


def _picture_in(folder: str) -> str:
    for n in PICTURES:
        p = os.path.join(folder, n)
        if os.path.isfile(p):
            return p
    return ""


def _read_local() -> dict:
    """{kind: [Item]} of every Backgrounds / Environments / Props folder (``locations.items``: walked, merged)."""
    from . import locations
    out = {}
    for kind, (fkind, exts) in FOLDER_KIND.items():
        got = []
        for _key, name, path, loc in locations.items(fkind, exts, walk=True):
            level = loc.level if loc.level in AP.LEVEL_SOURCES else "mine"
            side = core.sidecar_beside(path)
            here = os.path.dirname(path)
            try:
                size = os.path.getsize(path)
            except OSError:
                size = 0
            pic = _picture_in(here) if side is not None else ""
            got.append(AP.from_sidecar(path, kind, level, loc.badge if level == "department" else
                                       {"company": "Company", "mine": "Mine"}.get(level, loc.badge),
                                       side, name, size, pic))
        out[kind] = got
    from . import ops_parts_own as OWN                # task 0859i: the parts the user kept, each with its settings read
    out["part"] = []
    for _key, _name, path, loc in locations.items(OWN.PF.KIND, (OWN.PF.EXT,), walk=True):
        level = loc.level if loc.level in AP.LEVEL_SOURCES else "mine"
        out["part"].append(OWN.item(path, level, loc.badge if level == "department" else {"company": "Company"}.get(level, "Mine")))
    from . import ops_truck_page as VEH               # task 0883m: the vehicles the user saved
    out["vehicle"] = []
    for _key, _name, path, loc in locations.items(VEH.OW.KIND, (VEH.OW.EXT,), walk=True):
        level = loc.level if loc.level in AP.LEVEL_SOURCES else "mine"
        out["vehicle"].append(VEH.item(path, level, loc.badge if level == "department" else {"company": "Company"}.get(level, "Mine")))
    return out


def refresh_local(force: bool = False, wait: bool = False) -> None:
    from . import locations
    gen = locations.generation()
    fresh = time.monotonic() - _LOCAL["time"] < LOCAL_TTL and _LOCAL["gen"] == gen
    if (fresh and not force) or (_LOCAL["busy"] and not wait):
        return
    _LOCAL["gen"], _LOCAL["time"] = gen, time.monotonic()
    if wait or bpy.app.background:
        _LOCAL["items"] = _read_local()
        return
    _LOCAL["busy"] = True

    def work():
        try:
            _LOCAL["result"] = _read_local()
        except Exception as exc:  # noqa: BLE001
            print("Fresing Render: the asset folders were not read:", exc)
            _LOCAL["result"] = None
        finally:
            _LOCAL["busy"] = False
            if _LOCAL["result"] is not None:
                _LOCAL["items"] = _LOCAL["result"]
                _LOCAL["result"] = None
            libraries.picker_changed()

    threading.Thread(target=work, daemon=True).start()


def local_busy() -> bool:
    return bool(_LOCAL["busy"])


def _level_entries(level: str):
    def entries(kind: str) -> list:
        if kind not in FOLDER_KIND and kind not in ("part", "vehicle"):
            return []
        refresh_local()
        return [it for it in _LOCAL["items"].get(kind, []) if it.source == level]
    return entries


def forget() -> None:
    _LOCAL.update(items={}, time=-1e9, gen=None)


# ---------------------------------------------------------------------------------------------- register


def register() -> None:
    libraries.register_source("pack", fresing_entries)
    libraries.register_source("address", address_entries, download=address_download)
    for level in AP.LEVEL_SOURCES:
        libraries.register_source(level, _level_entries(level), show=False)   # listed by libraries.LOCAL


def unregister() -> None:
    for key in ("pack", "address") + AP.LEVEL_SOURCES:
        libraries.unregister_source(key)
