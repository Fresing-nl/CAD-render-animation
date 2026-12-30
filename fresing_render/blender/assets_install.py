"""The Fresing assets pack's own update in the app, and a company's pack folder (task 0358, study 0344 1.2–1.4).

The rules (``core/assets_install.py``): the app release's ``assets.json`` names the pack it was tested with; a newer
one is **offered** in Fresing Settings > Updates (and > Assets) with its size – never downloaded by itself. **Download**
fetches it in a helper thread into ``<config>/fresing_assets_update`` (checked size + sha256), unpacks and checks it into
``<install>/Fresing Assets.new``; the next start puts it in place (``swap_at_start``, before the pack is read) – never
while another Fresing Render of this install is open. A project never changes by it (projects keep their copies, 0355);
"Use the new Fresing looks" (0359) brings new looks into a project.

**A company's set-up** (``.frsetup``, ``core/locations.Setup.assets``): ``folder`` = one shared pack the PCs read in
place (handed to ``assets.FOLDER``), ``update: false`` = no download offered (IT brings the approved version). With the
pack set by ``FRESING_ASSETS`` (tests, developers) or a copy not installed with Install.bat nothing is offered either.
"""

from __future__ import annotations

import os
import threading
import time
import urllib.error

import bpy

from ..core import assets_install as ai
from ..core import assets_pack as ap
from ..core import updates as core_updates
from . import assets

TEXT_OFFLINE = "Online access is off: nothing is downloaded (Allow online access is under Updates)"
OLD_DOWNLOAD = 3600.0                   # a download nobody wrote to for this long (s) was cut off: removed
START_DELAY = 6.0                       # seconds after start-up (the app's own update check asks at 4 s)

STATE: dict = {
    "check": {"state": "idle"},         # the last answer of ``check`` (ai.offer's dict, or "error" / "checking")
    "swap": {},                         # what ``swap_at_start`` did at this start
    "company": None,                    # {"folder", "update", "badge"} read at register (main thread)
}
DL: dict = {"active": False}           # the download (written by its thread, read by the main thread)
TEST: dict = {"install_dir": None,     # tests and the PC check: another install folder (the PC's own is never touched)
              "online": None}          # … and True: a made-up pack from a folder of the test, whatever online access says
_threads: dict = {}


# ---------------------------------------------------------------------------------------------- where things are

def _version() -> str:
    from .. import __version__
    return __version__


def install_dir() -> str:
    """The folder Install.bat installed into ('' when this copy was not installed with it)."""
    if TEST["install_dir"]:
        return TEST["install_dir"]
    return ap.install_folder(getattr(bpy.app, "binary_path", "") or "")


def pack_dir() -> str:
    d = install_dir()
    return os.path.join(d, ap.FOLDER) if d else ""


def download_dir() -> str:
    return os.path.join(bpy.utils.user_resource("CONFIG"), ai.UPDATE_DIR)


def online() -> bool:
    """Blender's online access, asked anew at every way to the network (task 0943)."""
    return bool(bpy.app.online_access) if TEST["online"] is None else bool(TEST["online"])


def installed() -> str:
    """The version of the pack in the install folder ('' when there is none)."""
    d = pack_dir()
    return ai.installed_version(d) if d else ""


def company() -> dict:
    """The pack settings of the company's set-ups: ``folder`` (the first that names one, company before department),
    ``update`` (False when any set-up says so), ``badge``."""
    if STATE["company"] is not None:
        return STATE["company"]
    out = {"folder": "", "update": True, "badge": ""}
    try:
        from ..core import locations as L
        from . import locations
        items = sorted(locations.setups(), key=lambda t: L.ORDER.get(t[0].level, 9))
        for s, base, _content in items:
            a = getattr(s, "assets", None) or {}
            if a.get("folder") and not out["folder"]:
                out["folder"], out["badge"] = L.resolve(a["folder"], base), s.badge
            if a.get("update") is False:
                out["update"] = False
    except Exception as exc:  # noqa: BLE001 - a set-up never stops the app
        print("Fresing Render (assets): the set-up's pack settings were not read:", exc)
    STATE["company"] = out
    return out


def company_folder() -> str:
    """``assets.FOLDER``'s reader: the company's shared pack folder ('' = none)."""
    return company().get("folder", "")


def blocked() -> str:
    """Why nothing is offered on this PC ('' = the pack can be fetched here)."""
    if os.environ.get(ap.ENV, "").strip():
        return ai.TEXT_ENV
    c = company()
    if c.get("folder"):
        return ai.TEXT_COMPANY_FOLDER.format(folder=c["folder"])
    if c.get("update") is False:
        return ai.TEXT_COMPANY
    if not install_dir():
        return ai.TEXT_NOT_INSTALLED
    return ""


# ---------------------------------------------------------------------------------------------- the start

def swap_at_start() -> dict:
    """Put a downloaded pack in place (before the pack is read). Not in a background Blender, not while another
    Fresing Render of this install is open (it may be reading the pack's files)."""
    d = install_dir()
    if not d or (bpy.app.background and not TEST["install_dir"]):
        return {}
    if not ai.pending(d):
        return {}
    from . import updates
    if not TEST["install_dir"] and updates.other_blenders():
        res = {"state": "later", "line": "another Fresing Render of this install is open"}
    else:
        res = ai.swap(d, _version())
    STATE["swap"] = res
    if res.get("state") == "swapped":
        print("Fresing Render (assets):", res["line"])
        assets.forget()
    elif res.get("state") in ("damaged", "none", "dropped") and res.get("line"):
        print("Fresing Render (assets):", res["line"])
    elif res.get("state") == "later":
        print("Fresing Render (assets): the downloaded pack is put in place at a later start –", res.get("line"))
    return res


# ---------------------------------------------------------------------------------------------- checking

def listing_url(index_url: str = "") -> str:
    from . import updates
    return core_updates.sibling_url(index_url or updates.index_url()[0], ai.LISTING)


def check(index_url: str = "", timeout: float = core_updates.TIMEOUT) -> dict:
    """Ask the update address for its assets.json (waits for the answer); never raises."""
    from . import updates
    url = index_url or updates.index_url()[0]
    why = blocked()
    if why:
        return ai.offer(None, installed(), _version(), blocked=why)
    try:                                                   # (asked again before each request, a redirect too: task 0973)
        data = core_updates.fetch_json(core_updates.sibling_url(url, ai.LISTING), _version(), timeout, allowed=online)
        listing, bad = ai.read_listing(data)
        if listing is None:
            print("Fresing Render (assets): assets.json not used –", bad)
    except core_updates.OfflineError:
        return ai.offer(None, installed(), _version(), blocked=TEXT_OFFLINE)
    except Exception as exc:  # noqa: BLE001 - one plain line, never a traceback
        missing = (isinstance(exc, urllib.error.HTTPError) and exc.code == 404) or \
            isinstance(getattr(exc, "reason", None), FileNotFoundError)
        if not missing:
            return {"state": "error", "line": "Could not look for a pack update: " + core_updates.describe_error(exc)}
        listing = None
    res = ai.offer(listing, installed(), _version(), staged=ai.staged(install_dir()))
    res["index_url"] = url
    return res


def check_in_background(index_url: str = "") -> bool:
    th = _threads.get("check")
    if th is not None and th.is_alive():
        return False
    if not online():
        STATE["check"] = {"state": "off", "line": "Online access is off: no pack update check (Allow online access "
                                                  "is under Updates)"}
        return False
    box: dict = {}

    def work():
        box["res"] = check(index_url) if online() else {"state": "off", "line": TEXT_OFFLINE}

    STATE["check"] = {"state": "checking", "line": "Looking for a pack update …"}
    th = threading.Thread(target=work, name="fresing-assets-update-check", daemon=True)
    _threads["check"] = th
    th.start()

    def poll():
        if th.is_alive():
            return 0.5
        STATE["check"] = dict(box.get("res") or {"state": "error", "line": "the check stopped"}, at=time.time())
        _redraw()
        return None
    bpy.app.timers.register(poll, first_interval=0.5)
    return True


def _startup_check():
    try:
        from . import prefs
        p = prefs.get()
        if p is not None and not p.check_updates:
            return None
        if bpy.app.online_access and not blocked():
            check_in_background()
    except Exception as exc:  # noqa: BLE001 - never disturb the start of the app
        print("Fresing Render (assets): the pack update check failed:", exc)
    return None


# ---------------------------------------------------------------------------------------------- downloading

def _worker(listing: dict, address: str, dest: str, where: str) -> None:
    def progress(done, total):
        DL["done"], DL["total"] = done, total

    try:
        if not online():                                  # asked again right before the first byte
            raise core_updates.DownloadError(TEXT_OFFLINE)
        core_updates.download(address, dest, size=listing["bytes"], sha256=listing["sha256"], version=_version(),
                              progress=progress, should_stop=lambda: DL.get("stop"), allowed=online)
        DL.update(phase="check", done=0, total=listing["bytes"])
        ai.stage(dest, where, listing, _version(), progress=progress, should_stop=lambda: DL.get("stop"))
        DL["staged"] = listing["version"]
    except core_updates.DownloadError as exc:
        DL["error"] = {"stopped": "", TEXT_OFFLINE: TEXT_OFFLINE}.get(str(exc), f"Download failed: {exc}")
    except core_updates.OfflineError:
        DL["error"] = TEXT_OFFLINE
    except ai.StageError as exc:
        DL["error"] = "" if str(exc) == "stopped" else f"The downloaded pack was not used: {exc}"
    except Exception as exc:  # noqa: BLE001
        DL["error"] = "Download failed: " + (
            f"{listing['file']} is not at the update address. Try again later; if it stays, tell whoever looks after it"
            if core_updates.is_gone(exc) else core_updates.describe_error(exc))
    finally:
        try:
            os.remove(dest)
        except OSError:
            pass


def start_download(blocking: bool = False) -> str:
    """Download the offered pack ('' = started; else why not)."""
    offer = STATE["check"]
    if offer.get("state") != "available":
        return "No pack update is offered"
    if DL.get("active"):
        return "The pack is already being downloaded"
    why = blocked()
    if why:
        return why
    if not online():
        return TEXT_OFFLINE
    listing = offer["listing"]
    folder = download_dir()
    os.makedirs(folder, exist_ok=True)
    for old in os.listdir(folder):                    # earlier, unfinished downloads – not the one another Fresing
        path = os.path.join(folder, old)              # Render of this PC is writing right now
        if old.endswith((".zip", ".part")):
            try:
                if time.time() - os.path.getmtime(path) > OLD_DOWNLOAD:
                    os.remove(path)
            except OSError:
                pass
    stem, ext = os.path.splitext(listing["file"])
    dest = os.path.join(folder, f"{stem}-{os.getpid()}{ext}")
    address = ai.zip_address(offer.get("index_url") or core_updates.DEFAULT_INDEX_URL, listing)
    DL.clear()
    DL.update(active=True, version=listing["version"], done=0, total=listing["bytes"], error="", staged="",
              stop=False, phase="download")
    args = (listing, address, dest, install_dir())
    if blocking:
        _worker(*args)
        _finish()
        return ""
    th = threading.Thread(target=_worker, args=args, name="fresing-assets-download", daemon=True)
    _threads["download"] = th
    th.start()
    bpy.app.timers.register(_poll_download, first_interval=0.25)
    return ""


def _finish() -> None:
    DL["active"] = False
    if DL.get("staged"):
        v = DL["staged"]
        STATE["check"] = {"state": "staged", "version": v, "line": ai.TEXT_STAGED.format(version=v)}
        print("Fresing Render (assets):", STATE["check"]["line"])


def _poll_download():
    th = _threads.get("download")
    if th is not None and th.is_alive():
        _redraw()
        return 0.25
    _finish()
    _redraw()
    return None


def _redraw() -> None:
    wm = getattr(bpy.context, "window_manager", None)
    if wm is None:
        return
    for win in wm.windows:
        for area in win.screen.areas:
            area.tag_redraw()


# ---------------------------------------------------------------------------------------------- drawing

def about_line() -> str:
    """Help > About and Settings > About: the pack in use."""
    try:
        found = assets.registry().found
    except Exception:  # noqa: BLE001
        return "Fresing assets pack: –"
    if found.pack is not None:
        return f"Fresing assets pack {found.pack.version}"
    return "Fresing assets pack: not on this PC (the app uses its built-in looks)"


def draw(layout, context) -> None:
    """The pack's lines under Fresing Settings > Updates (and > Assets): what is offered, Download, progress."""
    from . import ui
    box = layout.box()
    have = installed()
    box.label(text="Fresing assets pack – " + (f"installed {have}" if have else "not installed"),
              icon="ASSET_MANAGER")
    sw = STATE["swap"]
    if sw.get("state") == "swapped":
        ui.wrap(box, context, sw["line"], icon="CHECKMARK")
    elif sw.get("state") == "damaged":
        ui.wrap(box, context, sw["line"], icon="ERROR", alert=True)
    if DL.get("active"):
        total = DL.get("total") or 0
        done = DL.get("done") or 0
        what = "Downloading" if DL.get("phase") == "download" else "Checking every file of"
        box.progress(factor=done / total if total else 0.0,
                     text=f"{what} Fresing assets {DL.get('version', '')} … {done / 1e6:.0f} of {total / 1e6:.0f} MB")
        box.operator("fresing.assets_download_cancel", icon="CANCEL")
        return
    if DL.get("error"):
        ui.wrap(box, context, DL["error"], icon="ERROR", alert=True)
    st = STATE["check"]
    state = st.get("state")
    if state == "available":
        ui.wrap(box, context, st["line"], icon="IMPORT")
        ui.big(box, "fresing.assets_download", "Download", "IMPORT")
        ui.hint(box, context, "It is put in place when you start Fresing Render again. Your projects keep their looks; "
                              "\"Use the new Fresing looks\" brings new ones into a project.")
        return
    if state in ("staged", "app_old", "none", "off", "error", "checking"):
        ui.wrap(box, context, st.get("line", ""), icon={"staged": "CHECKMARK", "error": "ERROR",
                                                         "app_old": "INFO"}.get(state, "NONE"))
    elif sw.get("state") == "later":
        ui.hint(box, context, "A downloaded pack waits: it is put in place at a start with no other Fresing Render "
                              f"of this install open ({sw.get('line') or 'in use'})")
    if state not in ("checking", "off", "staged"):
        box.operator("fresing.assets_update_check", text="Look for a pack update", icon="FILE_REFRESH")


# ---------------------------------------------------------------------------------------------- operators

class FRESING_OT_assets_update_check(bpy.types.Operator):
    """Asks the update address whether a newer Fresing assets pack is there. Nothing is downloaded: a newer pack is
    shown here with its size and a Download button"""
    bl_idname = "fresing.assets_update_check"
    bl_label = "Look for a pack update"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        if not check_in_background():
            line = STATE["check"].get("line", "")
            if line:
                self.report({"INFO"}, line)
        return {"FINISHED"}


class FRESING_OT_assets_download(bpy.types.Operator):
    """Downloads the newer Fresing assets pack shown here and checks every file of it. It is put in place the next
    time Fresing Render starts; open projects and saved projects keep their looks"""
    bl_idname = "fresing.assets_download"
    bl_label = "Download"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return STATE["check"].get("state") == "available" and not DL.get("active") \
            and not bpy.app.is_job_running("RENDER")

    def execute(self, context):
        why = start_download()
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_assets_download_cancel(bpy.types.Operator):
    """Stops the download of the Fresing assets pack. Nothing changes: the pack you have stays as it is"""
    bl_idname = "fresing.assets_download_cancel"
    bl_label = "Cancel"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        DL["stop"] = True
        return {"FINISHED"}


CLASSES = (FRESING_OT_assets_update_check, FRESING_OT_assets_download, FRESING_OT_assets_download_cancel)


def register() -> None:
    """Before ``assets.register`` (which reads the pack): the company's folder, then a downloaded pack put in place."""
    STATE["company"] = None
    company()
    assets.FOLDER["read"] = company_folder
    try:
        swap_at_start()
    except Exception as exc:  # noqa: BLE001 - never stop the app from starting
        print("Fresing Render (assets): the downloaded pack was not put in place:", exc)
    if not bpy.app.background and not bpy.app.timers.is_registered(_startup_check):
        bpy.app.timers.register(_startup_check, first_interval=START_DELAY, persistent=True)


def unregister() -> None:
    if assets.FOLDER.get("read") is company_folder:
        assets.FOLDER["read"] = None
    if bpy.app.timers.is_registered(_startup_check):
        bpy.app.timers.unregister(_startup_check)
    DL["stop"] = True
