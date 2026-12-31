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
* **Task 0507:** the company switch (``policy``, ``request_ok``: a set-up's ``"assets": {"online": false}`` switches the
  user's own addresses off in Blender and the guard below never lets Blender ask them; a set-up's own addresses are
  added like the user's, badge Company, no Remove), every Environments / Props folder as a Blender LOCAL library
  (``sync_local``), the stamp ``fr_lib`` from an item's ``asset.json`` (``stamp_from_file``).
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
        try:                         # task 0507: an address the organisation's set-up switched off is never asked
            if not request_ok(asset_library_url):
                return None
        except Exception:  # noqa: BLE001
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


# ---------------------------------------------------------------------------------------------- the company switch


def policy() -> dict:
    """Task 0507: the company switch of the set-ups in use (``core.allowed``) plus the set-ups' own addresses with
    their badges (``"rows"``). Without set-ups: everything allowed, no own addresses."""
    pol = {"online": True, "addresses": []}
    try:
        from . import locations
        from ..core import locations as L
        if locations.usable() or os.environ.get(ENV):
            pol = L.assets_policy(locations.setups())
    except Exception as exc:  # noqa: BLE001 - never stop the libraries over a set-up
        print("Fresing Render: the set-ups' asset switch could not be read:", exc)
    out = core.allowed({"assets": pol})
    out["rows"] = pol["addresses"]
    return out


def request_ok(url: str) -> bool:
    """May Blender (or the app) ask this address now? Online Essentials and every address that is not a library of
    the app's list are left to the user's own settings; the app's addresses follow the company switch."""
    pol = policy()
    if pol["user_addresses"]:
        return True
    try:
        url = core.normalise(url)[0]
    except ValueError:
        return True
    users = {x["url"] for x in state()["libraries"]}
    return url not in users or url in pol["setup_addresses"]


def libraries_now(data: dict | None = None, pol: dict | None = None) -> list:
    """The libraries Blender gets: the user's own (switched off while the company switch says so – kept in the file)
    and every set-up's own addresses (``fixed``: the user cannot remove them)."""
    data = data if data is not None else state()
    pol = pol if pol is not None else policy()
    out = []
    for x in data["libraries"]:
        out.append(dict(x, on=bool(x["on"]) and pol["user_addresses"], fixed=False, badge="",
                        blocked=not pol["user_addresses"]))
    for r in pol.get("rows", []):
        if any(y["url"] == r["url"] for y in out):
            for y in out:
                if y["url"] == r["url"]:
                    y.update(on=True, fixed=True, badge=r["badge"], blocked=False)
            continue
        name = r["name"]
        if any(y["name"] == name for y in out):
            name = f"{name} ({r['badge']})"
        out.append({"name": name, "url": r["url"], "on": True, "added": "", "fixed": True, "badge": r["badge"],
                    "blocked": False})
    return out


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
    libs = libraries_now(data)
    want = {x["url"]: x for x in libs}
    made = set(data["made"])
    for lb in list(_entries()):                      # entries the app made whose library is gone
        if (lb.name in made and lb.use_remote_url and lb.remote_url not in want
                and lb.remote_url in (data.get("made_urls") or {})):
            done["removed"].append(lb.name)          # only an entry with the app's own name AND an address the
            _remove_entry(lb)                        # app added: a user's own entry of the same name stays
    new_made, made_urls = [], {}
    for x in libs:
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
    if any(x["on"] for x in libs) and not exp.use_remote_asset_libraries:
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


BLOCKED = "switched off by your organisation's set-up"


def rows() -> list[dict]:
    """One row per library for Settings > Assets: name, url, on, text; task 0507: ``fixed`` + ``badge`` for a
    set-up's own address (no switch, no Remove), ``blocked`` for the user's own while the company switch is off."""
    out = []
    for x in libraries_now():
        lst, n = _read(folder_of(x))
        text = core.row_text(lst, n, online(), x["on"])
        if x["blocked"]:
            text = BLOCKED + (f" – {n} on this PC" if n else "")
        out.append({"name": x["name"], "url": x["url"], "on": x["on"], "text": text, "fixed": x["fixed"],
                    "badge": x["badge"], "blocked": x["blocked"]})
    return out


def library(name: str) -> dict | None:
    """A library of the list now (the user's or a set-up's) by its name."""
    return next((x for x in libraries_now() if x["name"] == name), None)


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


# ---------------------------------------------------------------------------------------------- local libraries

LOCAL_KINDS = (("environments", "Environments"), ("props", "Props"))
_LOCAL_TRIES = [0]


def local_wanted() -> tuple[list, bool]:
    """[(name, folder)] every Environments and Props folder that can be read now – Blender's LOCAL asset libraries
    (task 0507), named "Fresing <badge> <kind>"; and whether a folder was still being looked at (try again)."""
    from . import locations
    out, pending = [], False
    for key, title in LOCAL_KINDS:
        for loc in locations.folders(key):
            if loc.reach is None:
                pending = True
                continue
            if not loc.reach or any(locations.L.same_path(loc.path, p) for _n, p in out):
                continue
            base = f"Fresing {loc.badge} {title}"
            name, n = base, 2
            while any(nm == name for nm, _p in out):
                name, n = f"{base} {n}", n + 1
            out.append((name, os.path.normpath(loc.path)))
    return out, pending


def _local_entry(folder: str):
    for lb in _entries():
        if not lb.use_remote_url and lb.path and os.path.normcase(os.path.normpath(bpy.path.abspath(lb.path))) \
                == os.path.normcase(folder):
            return lb
    return None


def sync_local(wanted: list | None = None) -> dict:
    """Every Environments and Props folder as a Blender LOCAL asset library, so Blender's own Asset Browser sees the
    files that carry an asset mark (idempotent; re-added at every start from the app's own lists, never relying on
    Blender's preference file). An entry the app made (name AND folder recorded in ``made_local``) whose folder is no
    longer in the lists is taken out; a user's own entry for a folder is never touched."""
    done = {"added": [], "removed": []}
    if not usable():
        return done
    if wanted is None:
        wanted = local_wanted()[0]
    data = state()
    made = dict(data.get("made_local") or {})                 # folder -> entry name
    want = {os.path.normcase(p): (n, p) for n, p in wanted}
    for folder, name in list(made.items()):
        if os.path.normcase(folder) in want:
            continue
        lb = _local_entry(os.path.normpath(folder))
        if lb is not None and lb.name == name:
            _remove_entry(lb)
            done["removed"].append(name)
        made.pop(folder)
    for name, folder in wanted:
        lb = _local_entry(folder)
        if lb is not None:
            if folder in made and lb.name != made[folder]:
                made.pop(folder)                              # the user renamed it: it is his now
            continue
        taken = {e.name for e in _entries()}
        nm, n = name, 2
        while nm in taken:
            nm, n = f"{name} {n}", n + 1
        bpy.ops.preferences.asset_library_add(type="LOCAL", directory=folder, name=nm)
        lb = _local_entry(folder)
        if lb is None:
            continue
        if lb.name != nm:
            lb.name = nm
        made[folder] = lb.name
        done["added"].append(lb.name)
    if made != (data.get("made_local") or {}):
        try:
            save(dict(data, made_local=made))
        except OSError as exc:
            print("Fresing Render: could not write", path(), exc)
    return done


def _local_at_start():
    try:
        wanted, pending = local_wanted()
        sync_local(wanted)
    except Exception as exc:  # noqa: BLE001 - never stop the start over it
        print("Fresing Render: local asset libraries not set up:", exc)
        return None
    _LOCAL_TRIES[0] += 1
    return 3.0 if pending and _LOCAL_TRIES[0] < 10 else None   # a server folder still answering: look again later


# ---------------------------------------------------------------------------------------------- the stamp


def stamp_from_file(idblock, file_path: str) -> dict | None:
    """Task 0507: a datablock placed from a kept or own item (a 360° photo, a .blend's collection …) gets ``fr_lib``
    from the item's ``asset.json``. Nothing when there is none (built in, or a file the user picked by hand)."""
    try:
        side = core.sidecar_beside(bpy.path.abspath(file_path))
        if side is None or idblock is None:
            return None
        if core.read_stamp(idblock) is not None and idblock[core.STAMP].get("sha256") == side.get("sha256"):
            return core.read_stamp(idblock)
        return core.stamp(idblock, side)
    except Exception as exc:  # noqa: BLE001 - a stamp never stops a picture from loading
        print("Fresing Render: no library stamp on", getattr(idblock, "name", idblock), exc)
        return None


# ---------------------------------------------------------------------------------------------- the source hook (0508)
#
# A source of the asset picker registers here: ``entries(kind)`` -> [core.asset_picker.Item] (fast: from what it read
# before; a slow read runs in its own helper thread and calls ``picker_changed()``), ``picture(item)`` -> a picture
# file or "" (optional: the item's own ``picture`` is used otherwise), ``download(item, progress, cancel)`` -> the
# local file Use reads (runs in a helper thread; raises OSError / ValueError with a plain sentence). Its row in
# ``core.SOURCES`` shows once it calls ``core.show(key)``. 0508 registers the pack, addresses, Company / Department /
# Mine (``asset_sources.py``); 0509 / 0510 / 0511 add a module of their own and one line in ``__init__.py``.

_SOURCE_HOOKS: dict = {}
DOWNLOADS: dict = {}                 # item key -> {"state": running/done/failed, "done", "total", "error", "path"}
_DONE_CALLS: list = []               # (callback, path, error) to run on Blender's thread
_PROJECT = [0]                       # task 0704: raised at every project opened (a load_post handler)
OTHER_PROJECT = ("Downloaded – not put in: another project was opened meanwhile. Press Use to put it into this "
                 "one")
_LOCK = __import__("threading").Lock()


LOCAL = ("company", "department", "mine")       # the user's and the organisation's own folders: always listed


def register_source(key: str, entries, picture=None, download=None, show: bool = True, finish=None,
                    details=None, label: str = "") -> None:
    """Task 0509 added two optional hooks: ``finish(item, path)`` -> the file Use reads, run on Blender's thread after
    a download (what needs bpy: Poly Haven's texture becomes a material there), and ``details(layout, context, item)``
    – the source's own rows under the picked item (Poly Haven's resolution). Task 0511: ``label`` = what the Source
    list says when it is not the source's own name (Blendkit: "Blendkit (on this PC)")."""
    if key not in core.BY_KEY:
        raise KeyError(f"no source {key!r} in core.libraries.SOURCES")
    _SOURCE_HOOKS[key] = {"entries": entries, "picture": picture, "download": download, "finish": finish,
                          "details": details, "label": label}
    if show:
        core.show(key)


def can_download(key: str) -> bool:
    """Task 0509: does this source download its items on Use (a library by address, Poly Haven …)?"""
    return _SOURCE_HOOKS.get(key, {}).get("download") is not None


def draw_details(layout, context, item) -> None:
    hook = _SOURCE_HOOKS.get(item.source, {}).get("details")
    if hook is not None:
        try:
            hook(layout, context, item)
        except Exception as exc:  # noqa: BLE001 - a source's rows never break the window
            print(f"Fresing Render: the {item.source} rows were not drawn:", exc)


def unregister_source(key: str) -> None:
    _SOURCE_HOOKS.pop(key, None)
    _DRAW_HOOKS.pop(key, None)


_DRAW_HOOKS: dict = {}


def register_draw(key: str, draw) -> None:
    """A source's own line in the picker's Source list (task 0511: Blendkit's "Get…" / "Open"): ``draw(layout, context)``
    is called under the list. It is only drawn while the company switch allows the source."""
    _DRAW_HOOKS[key] = draw


def draw_extras(layout, context) -> None:
    allowed = set(policy().get("sources") or [])
    for key, fn in list(_DRAW_HOOKS.items()):
        if key not in allowed:
            continue
        try:
            fn(layout, context)
        except Exception as exc:  # noqa: BLE001 - a source's line never breaks the window
            print(f"Fresing Render: the asset source {key} line was not drawn:", exc)


def picker_sources() -> list:
    """[(key, label)] of the sources the picker lists now: shown, registered and allowed by the company switch."""
    pol = policy()
    allowed = set(pol.get("sources") or [])
    shown = {s.key for s in core.shown()}                  # the online sources whose task put them in (0506)
    return [(s.key, _SOURCE_HOOKS[s.key].get("label") or s.label or core.label(s.key)) for s in core.SOURCES
            if s.key in _SOURCE_HOOKS and (s.key in LOCAL or (s.key in shown and s.key in allowed))]


def items(kind: str) -> list:
    """Every item of ``kind`` from the sources listed now, Fresing first (``core.SOURCES``' order)."""
    out = []
    for key, _label in picker_sources():
        if kind in ("part", "vehicle") and key not in ("pack", "company", "department", "mine"):
            continue                             # task 0859b/i: parts that resize are the app's own and the ones kept from them
        try:
            got = _SOURCE_HOOKS[key]["entries"](kind) or []
        except Exception as exc:  # noqa: BLE001 - one source never stops the window
            print(f"Fresing Render: the asset source {key} was not read:", exc)
            got = []
        out.extend(got)
    if kind == "vehicle":                        # task 0883m: the user's own first
        out.sort(key=lambda it: it.source == "pack")
    return out


def picture_of(item) -> str:
    hook = _SOURCE_HOOKS.get(item.source, {}).get("picture")
    if hook is not None:
        try:
            return hook(item) or item.picture
        except Exception:  # noqa: BLE001
            return item.picture
    return item.picture


def picker_changed() -> None:
    """A source read something new (a helper thread): the window draws again (from Blender's thread)."""
    def later():
        try:
            from . import material_picker
            material_picker.redraw()
        except Exception:  # noqa: BLE001
            pass
        return None
    try:
        bpy.app.timers.register(later, first_interval=0.05)
    except Exception:  # noqa: BLE001
        pass


def downloading(key: str) -> dict | None:
    return DOWNLOADS.get(key)


def download(item, done=None) -> bool:
    """Download a "⤓" item in a helper thread; ``done(path, error)`` runs on Blender's thread afterwards. False when
    its source cannot download, the PC is offline, or one is already under way for it."""
    hook = _SOURCE_HOOKS.get(item.source, {}).get("download")
    finish = _SOURCE_HOOKS.get(item.source, {}).get("finish")
    if hook is None:
        return False
    st = DOWNLOADS.get(item.key)
    if st is not None and st["state"] in ("running", "finishing"):
        return False
    st = {"state": "running", "done": 0, "total": item.size_bytes, "error": "", "path": "", "stop": False,
          "note": ""}
    DOWNLOADS[item.key] = st
    project = _PROJECT[0]                # task 0704: the project this download is for (its ``done`` uses it)

    def progress(n, total):
        st["done"], st["total"] = n, total or st["total"]

    def work():
        path, error = "", ""
        try:
            path = hook(item, progress, lambda: st["stop"]) or ""
        except (OSError, ValueError) as exc:
            error = " ".join(str(exc).split()) or type(exc).__name__
        except Exception as exc:  # noqa: BLE001
            error = f"{type(exc).__name__}: {exc}"
        st.update(state="failed" if error else ("finishing" if finish else "done"), error=error, path=path)
        with _LOCK:
            _DONE_CALLS.append((done, path, error, item, finish, st, project))
        picker_changed()

    import threading
    if bpy.app.background:
        work()
        _run_done()
        return True
    threading.Thread(target=work, daemon=True).start()
    # (persistent, task 0704: a timer that is not is dropped when another project is opened – the download then
    # stayed "finishing" for the session and its ``done`` ran at the next download, in whatever project was open)
    if not bpy.app.timers.is_registered(_run_done):
        bpy.app.timers.register(_run_done, first_interval=0.1, persistent=True)
    return True


def _run_done():
    with _LOCK:
        calls, _DONE_CALLS[:] = list(_DONE_CALLS), []
    for fn, path, error, item, finish, st, project in calls:
        if project != _PROJECT[0]:
            fn = None                    # task 0704: another project is open now – the file stays on this PC, unused
            if not error:
                st["note"] = OTHER_PROJECT
        if finish is not None and not error:
            try:
                path = finish(item, path) or path
            except (OSError, ValueError, RuntimeError) as exc:
                error = " ".join(str(exc).split()) or type(exc).__name__
            except Exception as exc:  # noqa: BLE001
                error = f"{type(exc).__name__}: {exc}"
            st.update(state="failed" if error else "done", error=error, path=path)
        if fn is not None:
            try:
                fn(path, error)
            except Exception as exc:  # noqa: BLE001
                print("Fresing Render: after a download:", exc)
    if any(st["state"] in ("running", "finishing") for st in DOWNLOADS.values()):
        return 0.2
    return None


@bpy.app.handlers.persistent
def _project_opened(*_args) -> None:
    """Task 0704: a project was opened (or File > New): a download under way is no longer for the open project."""
    _PROJECT[0] += 1


def stop_downloads() -> None:
    for st in DOWNLOADS.values():
        st["stop"] = True


# ---------------------------------------------------------------------------------------------- start


def _at_start():
    try:
        sync()
    except Exception as exc:  # noqa: BLE001 - never stop the start over it
        print("Fresing Render: asset libraries not set up:", exc)
    _LOCAL_TRIES[0] = 0
    if bpy.app.background:
        _local_at_start()
    elif not bpy.app.timers.is_registered(_local_at_start):
        bpy.app.timers.register(_local_at_start, first_interval=0.5, persistent=True)
    return None


def register() -> None:
    try:
        guard_essentials()
    except Exception as exc:  # noqa: BLE001
        print("Fresing Render: Online Essentials guard not set:", exc)
    if _project_opened not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_project_opened)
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
    stop_downloads()
    while _project_opened in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_project_opened)
    for fn in (_run_done,):
        if bpy.app.timers.is_registered(fn):
            bpy.app.timers.unregister(fn)
    for fn in (_at_start, _local_at_start):
        if bpy.app.timers.is_registered(fn):
            bpy.app.timers.unregister(fn)
