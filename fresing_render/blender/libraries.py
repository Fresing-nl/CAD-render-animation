"""Asset libraries – the Blender side (task 0506; the plain rules are in ``core/libraries.py``).

* **Online Essentials off, once per user** (``essentials_off_once``): Blender 5.2.3 fetches the listing of its own
  "Online Essentials" asset library from ``cdn.extensions.blender.org`` at every start with online access on (the
  installer switches online access on for the app's own update check). Offline or behind a company firewall that gave a
  red "Could not read asset listing 'Online Essentials'" at every start (study 0286, snag S2). The app switches it off
  the first time and writes ``essentials_off`` into ``<config>/fresing_libraries.json``; a user who switches it back on
  in Blender's Preferences keeps it on. The installer's preference step does the same for a new install (Blender
  starts that sync before any add-on runs, so the very first start would otherwise still try once).
* **Libraries by address** (``sync``): the addresses live in the app's own file, never only in Blender's preference
  file (snag S3). At every start each library that is on becomes a Blender REMOTE asset library (import method PACK);
  an entry the app made whose library the user removed is taken out again. Blender itself fetches the listing and the
  pictures (only with online access on: at start, at most once a day, and when an asset list is shown), and downloads
  an asset's ``.blend`` on Use.
* **Reading** (``rows``, ``listing_of``, ``assets_on_pc``): the app reads Blender's cache itself (``core/libraries.py``)
  – never Blender's Asset Browser, which hides even downloaded assets behind its offline dialog (snag S1).

Nothing runs in a background Blender (queue, PC check, self-test) unless ``FRESING_LIBRARIES_FILE`` names a file.
"""

from __future__ import annotations

import os
import time

import bpy

from ..core import libraries as core

ENV = "FRESING_LIBRARIES_FILE"
CACHE_TTL = 2.0
_CACHE: dict = {}                    # folder -> (time read, meta mtime, Listing, n on PC)


def path() -> str:
    return os.environ.get(ENV) or os.path.join(bpy.utils.user_resource("CONFIG"), core.FILE_NAME)


def usable() -> bool:
    return bool(os.environ.get(ENV)) or not bpy.app.background


def state() -> dict:
    return core.read(path())


def save(data: dict) -> None:
    core.write(path(), data)


def _version() -> str:
    from .. import __version__
    return __version__


def online() -> bool:
    return bool(bpy.app.online_access)


# ---------------------------------------------------------------------------------------------- Online Essentials


def essentials_on() -> bool:
    return bool(bpy.context.preferences.asset_libraries.use_online_essentials)


def essentials_off_once() -> bool:
    """Switch Blender's Online Essentials off the first time only. True when it switched it off now."""
    if not usable():
        return False
    data = state()
    if "essentials_off" in data:
        return False                 # done before: a user who switched it back on keeps it on
    prefs = bpy.context.preferences
    was = bool(prefs.asset_libraries.use_online_essentials)
    if was:
        prefs.asset_libraries.use_online_essentials = False
    data["essentials_off"] = _version()
    try:
        save(data)
    except OSError as exc:
        print("Fresing Render: could not write", path(), exc)
    if was and not bpy.app.background:
        try:
            bpy.ops.wm.save_userpref()
        except Exception:  # noqa: BLE001 - Blender saves changed preferences when it closes anyway
            pass
    return was


def _sync_guard(fn):
    def guarded(asset_library_url, asset_library_local_path, *args, **kwargs):
        try:
            if (not bpy.context.preferences.asset_libraries.use_online_essentials
                    and asset_library_url == bpy.types.AssetLibrary.online_assets_url()):
                return None          # Blender's C code asks for the Essentials listing although it is switched off
        except Exception:  # noqa: BLE001 - never stand in the way of Blender's own sync
            pass
        return fn(asset_library_url, asset_library_local_path, *args, **kwargs)
    guarded.fresing_guard = fn
    return guarded


def guard_essentials() -> bool:
    """Blender 5.2.3 starts the Online Essentials listing download from its C code (``import bl_pkg;
    bl_pkg.remote_asset_library_sync(…)``, when the window first shows an asset list) even with "Online Essentials"
    unticked (measured, task 0506: 7 requests to cdn.extensions.blender.org at every start). The app wraps that one
    function: the Essentials address is skipped while the setting is off; everything else – the user's own libraries,
    Essentials switched back on – goes to Blender as before. True when the guard is in place."""
    try:
        import bl_pkg
    except ImportError:
        return False
    fn = getattr(bl_pkg, "remote_asset_library_sync", None)
    if fn is None:
        return False
    if getattr(fn, "fresing_guard", None) is None:
        bl_pkg.remote_asset_library_sync = _sync_guard(fn)
    return True


def unguard_essentials() -> None:
    try:
        import bl_pkg
    except ImportError:
        return
    orig = getattr(getattr(bl_pkg, "remote_asset_library_sync", None), "fresing_guard", None)
    if orig is not None:
        bl_pkg.remote_asset_library_sync = orig


# ---------------------------------------------------------------------------------------------- Blender's entries


def _entries():
    return bpy.context.preferences.filepaths.asset_libraries


def entry_of(url: str):
    """The Blender REMOTE library entry for an address (None when there is none)."""
    for lb in _entries():
        if lb.use_remote_url and lb.remote_url == url:
            return lb
    return None


def _remove_entry(lb) -> None:
    libs = _entries()
    for i, other in enumerate(libs):
        if other == lb:
            bpy.ops.preferences.asset_library_remove(index=i)
            return


def sync(data: dict | None = None) -> dict:
    """Make Blender's library list follow the app's file (idempotent). Returns what it did: ``{"added", "removed",
    "on", "off", "flag"}`` (names; ``flag`` = Blender's switch for remote libraries set now)."""
    done = {"added": [], "removed": [], "on": [], "off": [], "flag": False}
    if not usable():
        return done
    data = data if data is not None else state()
    want = {x["url"]: x for x in data["libraries"]}
    made = set(data["made"])
    for lb in list(_entries()):                      # entries the app made whose library is gone
        if (lb.name in made and lb.use_remote_url and lb.remote_url not in want
                and lb.remote_url in (data.get("made_urls") or {})):
            done["removed"].append(lb.name)          # only an entry with the app's own name AND an address the
            _remove_entry(lb)                        # app added: a user's own entry of the same name stays
    new_made, made_urls = [], {}
    for x in data["libraries"]:
        lb = entry_of(x["url"])
        if lb is not None and lb.name not in made:
            continue                                 # the user's own Blender entry for this address: left as it is
        if lb is None:
            if not x["on"]:
                continue                             # an address that is off gets no entry (nothing to sync)
            before = {e.name for e in _entries()}
            bpy.ops.preferences.asset_library_add(type="REMOTE", remote_url=x["url"], name=x["name"])
            lb = entry_of(x["url"]) or next((e for e in _entries() if e.name not in before), None)
            if lb is None:
                continue
            done["added"].append(lb.name)
        if lb.import_method != "PACK":
            lb.import_method = "PACK"                # an asset goes INTO the project: it opens on any PC
        if lb.enabled != x["on"]:
            lb.enabled = x["on"]
            done["on" if x["on"] else "off"].append(lb.name)
        new_made.append(lb.name)
        made_urls[lb.remote_url] = lb.name
    exp = bpy.context.preferences.experimental
    if any(x["on"] for x in data["libraries"]) and not exp.use_remote_asset_libraries:
        exp.use_remote_asset_libraries = True        # on by default in 5.2.3; Blender syncs nothing without it
        done["flag"] = True
    if sorted(new_made) != sorted(data["made"]) or made_urls != (data.get("made_urls") or {}):
        data = dict(data, made=new_made, made_urls=made_urls)
        try:
            save(data)
        except OSError as exc:
            print("Fresing Render: could not write", path(), exc)
    _CACHE.clear()
    return done


# ---------------------------------------------------------------------------------------------- reading


def folder_of(lib: dict) -> str:
    """Where Blender keeps a library's listing and downloads: the entry's own path, else worked out from the address
    with Blender's own cache folder (``bpy.app.cachedir``: on Windows Blender's cache in the user's local app data)."""
    lb = entry_of(lib["url"])
    if lb is not None and lb.path:
        return bpy.path.abspath(lb.path)
    return core.cache_dir(lib["url"], bpy.app.cachedir)


def _read(folder: str):
    now = time.monotonic()
    try:
        mtime = os.path.getmtime(os.path.join(folder, core.META))
    except OSError:
        mtime = 0.0
    hit = _CACHE.get(folder)
    if hit and hit[1] == mtime and now - hit[0] < CACHE_TTL:
        return hit[2], hit[3]
    lst = hit[2] if hit and hit[1] == mtime and mtime else core.listing(folder)   # parsed again only when Blender
    n = len(core.assets_on_pc(folder, lst)) if lst is not None else 0             # wrote a new listing
    _CACHE[folder] = (now, mtime, lst, n)
    return lst, n


def listing_of(lib: dict):
    """The library's listing from the cache (None before Blender fetched it) – what the picker (0508) reads."""
    return _read(folder_of(lib))[0]


def assets_on_pc(lib: dict) -> list:
    """The library's assets that are downloaded – usable offline."""
    folder = folder_of(lib)
    return core.assets_on_pc(folder, _read(folder)[0])


def rows() -> list[dict]:
    """One row per library for Settings > Assets: name, url, on, text."""
    out = []
    for x in state()["libraries"]:
        lst, n = _read(folder_of(x))
        name = x["name"]
        out.append({"name": name, "url": x["url"], "on": x["on"],
                    "text": core.row_text(lst, n, online(), x["on"])})
    return out


def add(name: str, url: str) -> dict:
    """Add a library that was checked (``core.probe``) to the file and to Blender. ValueError for a bad name / address."""
    data = core.add(state(), name, url)
    save(data)
    sync(data)
    return data


def remove(name: str) -> None:
    """Take a library off the list (its downloads stay in Blender's cache; kept copies never go)."""
    data = core.remove(state(), name)
    save(data)
    sync(data)


def set_on(name: str, on: bool) -> None:
    data = core.set_on(state(), name, on)
    save(data)
    sync(data)


# ---------------------------------------------------------------------------------------------- start


def _at_start():
    try:
        sync()
    except Exception as exc:  # noqa: BLE001 - never stop the start over it
        print("Fresing Render: asset libraries not set up:", exc)
    return None


def register() -> None:
    try:
        guard_essentials()
    except Exception as exc:  # noqa: BLE001
        print("Fresing Render: Online Essentials guard not set:", exc)
    if not usable():
        return
    try:
        essentials_off_once()
    except Exception as exc:  # noqa: BLE001
        print("Fresing Render: could not switch Blender's Online Essentials off:", exc)
    if bpy.app.background:
        _at_start()
    elif not bpy.app.timers.is_registered(_at_start):
        bpy.app.timers.register(_at_start, first_interval=0.3,    # Blender's preference operators after the start;
                                persistent=True)                 # persistent: a project opened at the start keeps it


def unregister() -> None:
    unguard_essentials()
    if bpy.app.timers.is_registered(_at_start):
        bpy.app.timers.unregister(_at_start)
