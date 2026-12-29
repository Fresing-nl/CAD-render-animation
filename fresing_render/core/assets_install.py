"""Where the Fresing assets pack lives on a PC, and its update apart from the app (task 0358, study 0344 1.2–1.4).

No Blender (``blender/assets_install.py`` is the app's side). Never raises for a bad file or address: every function
answers with a state and one plain line.

**On a PC** the pack is ``<install folder>/Fresing Assets`` (``assets_pack.FOLDER``), beside ``Tools`` and Blender's
folder: Install.bat puts it there (the pinned download, or the zip next to Install.bat), a repair keeps it, Update now
never touches it, the uninstaller takes it (own files a user put in it are asked about / kept).

**The listing** ``assets.json`` beside every app release's ``index.json`` (``LISTING``) = the pack this app version was
tested with, copied from the pin ``installer/assets_pin.json`` by ``tools/build_release.py``::

    {"format": "fresing-assets-listing", "version": "1.0.0", "file": "FresingAssets-1.0.0.zip",
     "url": "https://github.com/Fresing-nl/CAD-render-animation/releases/download/assets-1.0.0/FresingAssets-1.0.0.zip",
     "sha256": "…", "bytes": 251234567, "app_min": "0.2.300", "licence_id": "fresing-assets-1.0",
     "changes": "New paints and coatings"}

The pack has a release of its own, so on GitHub ``url`` names it there. An IT department's approved-version folder, or a
server of one's own, holds ``assets.json`` + the zip beside ``index.json`` (``tools/release_folder.py`` puts them there):
the zip is then taken from that place (``zip_address``), never from GitHub.

**The in-app update** (owner's pick 4): ``offer`` says whether a newer pack can be downloaded; the app downloads the zip
into its own folder (``<config>/fresing_assets_update``), ``stage`` unpacks and checks it into ``Fresing Assets.new``
beside the pack, and ``swap`` puts it in place at the next start – the old folder is kept until the new one is in
place, files a user put into the old folder go along. A project never changes by it: projects keep their own copies
(0355); "Use the new Fresing looks" (0359) is the only way new looks come into a project.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import stat
import sys
import zipfile

from . import assets_pack as ap
from .repo import REPO as _REPO                         # task 0384

LISTING = "assets.json"
LISTING_FORMAT = "fresing-assets-listing"
PIN = "assets_pin.json"                       # next to Install.bat (a copy of installer/assets_pin.json)
UPDATE_DIR = "fresing_assets_update"          # in Blender's config folder: the downloaded zip (never fresing_update/)
NEW = ap.FOLDER + ".new"                      # a checked newer pack, put in place at the next start
OLD = ap.FOLDER + ".old"                      # the pack before the swap, deleted once the new one is in place
PART = ap.FOLDER + ".part"                    # unpacking, + "-<process>" (a folder that is never used as a pack)
COPYING = ".fresing-part"                     # ending of an own file while it is copied (then renamed)
READY = "fresing_ready.json"                  # written into NEW once every file is checked: {"version", "sha256"}
OWN_DIR = "Own files from Fresing Assets"     # Documents\Fresing Render\<this>: own files the uninstaller keeps
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
MAX_LISTING = 1 << 20
MAX_BYTES = 2 << 30                           # a release file is below 2 GiB (GitHub)

# the plain lines
TEXT_NONE = "You have the newest Fresing assets pack"
TEXT_NO_LISTING = "No Fresing assets pack is named at the update address"
TEXT_APP_OLD = ("Fresing assets {version} comes with a newer Fresing Render ({app_min} or newer): update the app "
                "first, then the pack is offered here")
TEXT_COMPANY = "Your company keeps the Fresing assets pack up to date (its set-up file says so)"
TEXT_COMPANY_FOLDER = "The Fresing assets pack comes from your company's folder: {folder}"
TEXT_NOT_INSTALLED = "This copy of Fresing Render was not installed with Install.bat, so it cannot fetch the pack"
TEXT_ENV = "The Fresing assets pack is set by FRESING_ASSETS (tests, developers): nothing is offered"
TEXT_STAGED = "Fresing assets {version} is ready: it is put in place when you start Fresing Render again"
TEXT_SWAPPED = "Fresing assets {version} is in place (it was downloaded last time)"
TEXT_DAMAGED = ("The downloaded Fresing assets {version} cannot be used ({why}) and was removed: nothing else changed. "
                "Download it again")


def _v(text) -> tuple:
    return ap._version(text)


def newer(a: str, b: str) -> bool:
    """``a`` is a newer pack version than ``b`` (b '' = none at all)."""
    return bool(a) and (not b or _v(a) > _v(b))


# ---------------------------------------------------------------------------------------------- the listing

def listing_from_pin(pin: dict) -> dict:
    """``assets.json`` of an app release, from the pin (``tools/build_release.py``)."""
    return {"format": LISTING_FORMAT, "version": pin["version"], "file": pin["file"], "url": pin["url"],
            "sha256": str(pin["sha256"]).lower(), "bytes": int(pin["bytes"]), "app_min": str(pin.get("app_min", "")),
            "licence_id": str(pin.get("licence_id", "")), "changes": str(pin.get("changes", ""))[:300]}


def read_listing(data) -> tuple[dict | None, str]:
    """The listing checked: (listing, '') or (None, why). Never raises."""
    if not isinstance(data, dict) or data.get("format") != LISTING_FORMAT:
        return None, "not a Fresing assets listing"
    v = data.get("version")
    if not isinstance(v, str) or not VERSION_RE.match(v):
        return None, f"version {v!r} is not like 1.0.0"
    if data.get("file") != f"FresingAssets-{v}.zip":
        return None, f"file {data.get('file')!r} is not FresingAssets-{v}.zip"
    sha = data.get("sha256")
    if not isinstance(sha, str) or not SHA_RE.match(sha.lower()):
        return None, "sha256 is not 64 hex digits"
    n = data.get("bytes")
    if not isinstance(n, int) or isinstance(n, bool) or not 0 < n < MAX_BYTES:
        return None, "bytes is not a size below 2 GiB"
    url = data.get("url", "")
    if not isinstance(url, str):
        return None, "url is not text"
    app_min = data.get("app_min", "")
    if app_min and not (isinstance(app_min, str) and re.match(r"^\d+(\.\d+)*$", app_min)):
        return None, f"app_min {app_min!r} is not a version"
    out = {"version": v, "file": data["file"], "url": url, "sha256": sha.lower(), "bytes": n,
           "app_min": app_min or "", "changes": str(data.get("changes") or "")[:300],
           "licence_id": str(data.get("licence_id") or "")}
    return out, ""


def parse_listing(raw: bytes) -> tuple[dict | None, str]:
    """``read_listing`` of the bytes of an assets.json."""
    if len(raw) > MAX_LISTING:
        return None, "assets.json is larger than 1 MB"
    try:
        data = json.loads(raw.decode("utf-8-sig"), parse_constant=ap._no_constant)
    except (ValueError, UnicodeDecodeError, RecursionError) as e:
        return None, f"assets.json cannot be read ({type(e).__name__})"
    return read_listing(data)


def zip_address(index_url: str, listing: dict) -> str:
    """Where to download the zip: beside the listing when the update address is a folder, a share or a server of one's
    own (task 0790), else the listing's own address (the pack's GitHub release)."""
    from . import updates
    beside = updates.sibling_url(index_url, listing["file"])
    if updates.local_path(index_url) or (updates.on_github(listing["url"]) and not updates.on_github(index_url)):
        return beside
    return listing["url"] or beside


def write_zip(root: str, zip_path: str) -> str:
    """The pack folder ``root`` (holding pack.json) as a release zip: every file under ``Fresing Assets/`` (the test
    pack's zip in the tests, the PC check and GitHub's Windows install test)."""
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for base, dirs, names in os.walk(root):
            dirs.sort()
            for n in sorted(names):
                full = os.path.join(base, n)
                zf.write(full, ap.FOLDER + "/" + os.path.relpath(full, root).replace(os.sep, "/"))
    return zip_path


def pin_for(zip_path: str, version: str, app_min: str = "0.0.1", changes: str = "Test pack",
            repo: str = _REPO) -> dict:
    """A pin for a pack zip (the form of ``installer/assets_pin.json``; tests and the PC check)."""
    import hashlib
    h = hashlib.sha256()
    with open(zip_path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    name = os.path.basename(zip_path)
    return {"version": version, "tag": f"assets-{version}", "file": name,
            "url": f"https://github.com/{repo}/releases/download/assets-{version}/{name}",
            "sha256": h.hexdigest(), "bytes": os.path.getsize(zip_path), "licence_id": "fresing-assets-test",
            "app_min": app_min, "changes": changes}


# ---------------------------------------------------------------------------------------------- what is offered

def installed_version(root: str) -> str:
    """The version in ``<root>/pack.json`` ('' when there is none or it cannot be read)."""
    try:
        with open(os.path.join(root, ap.PACK_JSON), encoding="utf-8-sig") as f:
            v = json.load(f, parse_constant=ap._no_constant).get("version", "")
    except (OSError, ValueError, AttributeError, UnicodeDecodeError, RecursionError):
        return ""
    return v if isinstance(v, str) and VERSION_RE.match(v) else ""


def offer(listing: dict | None, installed: str, app_version: str, *, staged: str = "", allowed: bool = True,
          blocked: str = "") -> dict:
    """What Settings > Updates says about the pack: a dict with ``state``

    * ``available`` – a newer pack can be downloaded: version, bytes, changes, line
    * ``staged`` – a newer pack is downloaded and waits for the next start
    * ``app_old`` – the listing's pack needs a newer app (the app update comes first)
    * ``none`` – nothing newer (or no listing: ``line`` says which)
    * ``off`` – nothing is offered on this PC (``blocked``: why – a company's set-up, not installed with Install.bat)
    """
    if blocked or not allowed:
        return {"state": "off", "line": blocked or TEXT_COMPANY}
    if staged and (listing is None or not newer(listing["version"], staged)):
        return {"state": "staged", "version": staged, "line": TEXT_STAGED.format(version=staged)}
    if listing is None:
        return {"state": "none", "line": TEXT_NO_LISTING}
    v = listing["version"]
    if not newer(v, staged or installed):
        return {"state": "none", "version": installed, "line": TEXT_NONE}
    if listing["app_min"] and _v(app_version) < _v(listing["app_min"]):
        return {"state": "app_old", "version": v,
                "line": TEXT_APP_OLD.format(version=v, app_min=listing["app_min"])}
    mb = max(1, round(listing["bytes"] / 1e6))
    what = f" – {listing['changes']}" if listing["changes"] else ""
    line = (f"Fresing assets {v}{what} ({mb} MB)" if installed
            else f"Fresing assets {v} is not on this PC yet{what} ({mb} MB)")
    return {"state": "available", "version": v, "bytes": listing["bytes"], "changes": listing["changes"],
            "line": line, "listing": listing}


# ---------------------------------------------------------------------------------------------- unpacking

class StageError(Exception):
    pass


def _safe_names(zf: zipfile.ZipFile) -> list:
    """The zip's members, every one under ``Fresing Assets/``, plain files and folders only."""
    top = ap.FOLDER + "/"
    out = []
    for info in zf.infolist():
        name = info.filename.replace("\\", "/")
        if not name.startswith(top) or name == top:
            if name == top:
                continue
            raise StageError(f"the zip holds {name!r} outside the folder {ap.FOLDER}")
        rel = name[len(top):].rstrip("/")
        if not rel:
            continue
        parts = rel.split("/")
        if any(p in ("", ".", "..") for p in parts) or ":" in rel:
            raise StageError(f"the zip holds a strange name {name!r}")
        mode = (info.external_attr >> 16) & 0o170000
        if mode and mode not in (stat.S_IFREG, stat.S_IFDIR):
            raise StageError(f"the zip holds a link or a special file {name!r}")
        out.append((info, rel, name.endswith("/")))
    return out


def _rmtree(path: str) -> bool:
    if not os.path.lexists(path):
        return True
    if _is_link(path) and not os.path.islink(path):          # a junction (Windows): the junction, not what it leads to
        try:
            os.rmdir(path)
        except OSError:
            pass
        return not os.path.lexists(path)
    if not os.path.isdir(path) or os.path.islink(path):
        try:
            if not os.path.islink(path):
                os.chmod(path, stat.S_IWRITE)
            os.remove(path)
        except OSError:
            pass
        return not os.path.lexists(path)

    def again(func, p, _exc):            # a read-only file (Windows): make it writable, try once more
        try:
            os.chmod(p, stat.S_IWRITE)
            func(p)
        except OSError:
            pass
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=again)
    else:
        shutil.rmtree(path, onerror=again)
    return not os.path.lexists(path)


def stage(zip_path: str, install_dir: str, want: dict, app_version: str, progress=None, should_stop=None) -> str:
    """Unpack the downloaded zip into ``<install_dir>/Fresing Assets.new`` and check it: the zip's size and sha256 are
    those of the listing ``want``, its pack.json reads as a usable pack of ``want["version"]`` for this app, every file
    it lists is there with its size and sha256 (``assets_pack.verify``). Returns the folder; raises StageError with a
    plain reason (nothing is left behind then). ``progress(done, total)`` while checking; ``should_stop()`` is asked all
    the way to the end. Two Fresing Render that load the same pack each unpack into a folder of their own; the second
    finds the pack ready."""
    import hashlib
    part, new = os.path.join(install_dir, f"{PART}-{os.getpid()}"), os.path.join(install_dir, NEW)

    def go_on():
        if should_stop and should_stop():
            raise StageError("stopped")

    def checking(done, total):
        go_on()
        if progress is not None:
            progress(done, total)
    try:
        size = os.path.getsize(zip_path)
    except OSError as e:
        raise StageError(f"the download is not there ({e})") from None
    if size != want["bytes"]:
        raise StageError(f"the download is {size} bytes, the listing says {want['bytes']}")
    h = hashlib.sha256()
    with open(zip_path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            go_on()
            h.update(chunk)
    if h.hexdigest() != want["sha256"]:
        raise StageError("the download is damaged (its checksum does not match)")
    if not _rmtree(part):
        raise StageError(f"{part} could not be cleared")
    try:
        try:
            with zipfile.ZipFile(zip_path) as zf:
                members = _safe_names(zf)
                for info, rel, is_dir in members:
                    go_on()
                    dest = os.path.join(part, *rel.split("/"))
                    if is_dir:
                        os.makedirs(dest, exist_ok=True)
                        continue
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    with zf.open(info) as src, open(dest, "wb") as out:
                        shutil.copyfileobj(src, out, 1 << 20)
        except (zipfile.BadZipFile, OSError, EOFError) as e:
            raise StageError(f"the download could not be unpacked ({type(e).__name__}: {e})") from None
        found = ap.read(part, app_version)
        if found.pack is None:
            raise StageError(f"the download holds no usable Fresing assets pack ({found.state}: {found.detail})")
        if found.pack.version != want["version"]:
            raise StageError(f"the download holds pack {found.pack.version}, the listing says {want['version']}")
        checked = ap.verify(found.pack, checking)
        if not checked.ok:
            raise StageError("the download's pack is incomplete: " + "; ".join(checked.problems[:3]))
        with open(os.path.join(part, READY), "w", encoding="utf-8") as f:
            json.dump({"version": want["version"], "sha256": want["sha256"]}, f)
        go_on()
        if staged(install_dir) == want["version"] and not damage(new, app_version):
            _rmtree(part)                                     # another Fresing Render was faster: the same pack is ready
            return new
        _drop_new(new, os.path.join(install_dir, ap.FOLDER))
        if os.path.lexists(new):
            raise StageError(f"an older {NEW} could not be removed")
        try:
            _replace(part, new)
        except OSError as e:
            if staged(install_dir) == want["version"] and not damage(new, app_version):
                _rmtree(part)
                return new
            raise StageError(f"the checked pack could not be put beside the old one ({e})") from None
    except BaseException:
        _rmtree(part)
        raise
    return new


def staged(install_dir: str) -> str:
    """The version of a complete ``Fresing Assets.new`` ('' when there is none)."""
    new = os.path.join(install_dir, NEW)
    try:
        with open(os.path.join(new, READY), encoding="utf-8") as f:
            mark = json.load(f)
    except (OSError, ValueError, AttributeError):
        return ""
    v = mark.get("version", "") if isinstance(mark, dict) else ""
    return v if isinstance(v, str) and v == installed_version(new) else ""


def damage(root: str, app_version: str) -> str:
    """What is wrong with the pack in ``root`` ('' = usable, every file it lists there with its size and sha256)."""
    found = ap.read(root, app_version)
    if found.pack is None:
        return found.detail or found.state
    checked = ap.verify(found.pack)
    return "" if checked.ok else "; ".join(checked.problems[:2]) or "incomplete"


# ---------------------------------------------------------------------------------------------- own files

def listed_files(root: str) -> dict | None:
    """The files pack.json lists: {name, lower-case with forward slashes: its entry (bytes, sha256)} (None when
    pack.json cannot be read)."""
    try:
        with open(os.path.join(root, ap.PACK_JSON), encoding="utf-8-sig") as f:
            files = json.load(f, parse_constant=ap._no_constant).get("files", {})
    except (OSError, ValueError, AttributeError, UnicodeDecodeError, RecursionError):
        return None
    return {str(k).replace("\\", "/").lower(): v for k, v in files.items()} if isinstance(files, dict) else None


def _is_link(path: str) -> bool:
    """A link or (Windows) a junction: never entered, only moved as it is."""
    return os.path.islink(path) or getattr(os.path, "isjunction", lambda _p: False)(path)


def _walk(root: str) -> tuple[list[str], list[str], list[str]]:
    """(files, links to folders, folders that cannot be read) under ``root``: relative, forward slashes, sorted."""
    files, links, unread = [], [], []

    def rel(path):
        return os.path.relpath(path, root).replace("\\", "/")
    for base, dirs, names in os.walk(root, onerror=lambda e: unread.append(rel(e.filename or root))):
        for d in list(dirs):
            if _is_link(os.path.join(base, d)):
                dirs.remove(d)
                links.append(rel(os.path.join(base, d)))
        files += [rel(os.path.join(base, n)) for n in names]
    return sorted(files), sorted(links), sorted(unread)


def own_files(root: str) -> list[str]:
    """Files under ``root`` that the pack does not list – a user put them there – or that are not as its list says
    (another size or sha256: the user changed them); relative, forward slashes, sorted.
    No list to read (pack.json missing or damaged): every file counts as the user's (task 0943) – ``carry_own_files``
    leaves out what the new pack has too. The same rule in Install- and Uninstall-FresingRender.ps1 (Own-PackFiles)."""
    listed = listed_files(root) or {}
    return [f for f in _there(root) if f.lower() not in listed or _changed(os.path.join(root, *f.split("/")), listed[f.lower()])]


def waiting_own_files(new: str, cur: str) -> list[str]:
    """The own files of a pack that never was in use (``Fresing Assets.new``). A file of it that is damaged is not the
    user's, so its names decide; no list to read: the files the pack in use has none of (Own-WaitingFiles in the scripts)."""
    listed = listed_files(new)
    if listed is None:
        return [f for f in _there(new) if not os.path.lexists(os.path.join(cur, *f.split("/")))]
    return [f for f in _there(new) if f.lower() not in listed]


def _there(root: str) -> list[str]:
    """The files of a pack folder without the two that are the app's own (and a copy that was cut off)."""
    mine = {ap.PACK_JSON.lower(), READY.lower()}
    return [f for f in _walk(root)[0] if f.lower() not in mine and not f.endswith(COPYING)]


def _changed(path: str, entry) -> bool:
    """The file is not as its entry in pack.json says (an entry without a sha256: not told)."""
    import hashlib
    if not isinstance(entry, dict) or not entry.get("sha256"):
        return False
    try:
        if os.path.getsize(path) != entry.get("bytes"):
            return True
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
    except OSError:
        return True
    return h.hexdigest() != str(entry["sha256"]).lower()


def _same(a: str, b: str) -> bool:
    """The same file, byte for byte."""
    import filecmp
    try:
        return os.path.isfile(a) and os.path.isfile(b) and os.path.getsize(a) == os.path.getsize(b) \
            and filecmp.cmp(a, b, shallow=False)
    except OSError:
        return False


def _place_for(src: str, want: str) -> tuple[str, bool]:
    """(the path ``src`` goes to, it is there already): ``want``, or with " (own)", " (own 2)" … before its ending
    when another file has the name – never one that is in use."""
    stem, ext = os.path.splitext(want)
    to, n = want, 0
    while os.path.lexists(to):
        if _same(src, to):
            return to, True
        n += 1
        to = f"{stem} (own{'' if n == 1 else f' {n}'}){ext}"
    return to, False


def _copy_whole(src: str, dest: str, tries: int = 5) -> None:
    """Whole beside its place first, then its name: a stop leaves no half file. Tried again for ~1.2 s when Windows
    refuses (a virus scan holds a fresh file a moment)."""
    import time
    part = dest + COPYING
    for i in range(tries):
        try:
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            _rmtree(part)                                     # (one that was cut off; a read-only file's is read-only)
            shutil.copy2(src, part)
            if not _same(src, part):
                raise OSError("not copied whole")
            os.rename(part, dest)
            return
        except OSError as e:
            if i == tries - 1 or not isinstance(e, PermissionError):
                _rmtree(part)
                raise
            time.sleep(0.3)


def carry_own_files(old: str, new: str, own: list | None = None) -> tuple[list[str], list[str]]:
    """Copy the own files of ``old`` (or the files ``own`` of it) into ``new``; a name the new pack uses gets " (own)" before its ending (never
    overwritten), a file that is there already is not copied again. A link to a folder moves as it is. Returns
    (copied, not copied)."""
    _files, links, unread = _walk(old)
    done, failed = [], list(unread)
    for rel in own_files(old) if own is None else own:
        src = os.path.join(old, *rel.split("/"))
        dest, there = _place_for(src, os.path.join(new, *rel.split("/")))
        if there:
            continue
        try:
            _copy_whole(src, dest)
            done.append(rel)
        except OSError:
            failed.append(rel)
    for rel in links:
        dest = _place_for("", os.path.join(new, *rel.split("/")))[0]
        try:
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            os.rename(os.path.join(old, *rel.split("/")), dest)
            done.append(rel)
        except OSError:
            failed.append(rel)
    return done, failed


def _drop_old(old: str, cur: str) -> tuple[list[str], list[str]]:
    """Carry ``old``'s own files into ``cur``; remove ``old`` only when every one of them arrived (else it stays, and
    the next start tries again). Its pack.json goes last: a removal that was stopped still tells them apart."""
    done, failed = carry_own_files(old, cur)
    if not failed:
        for name in _names(old):
            if name.lower() != ap.PACK_JSON.lower():
                _rmtree(os.path.join(old, name))
        if not [n for n in _names(old) if n.lower() != ap.PACK_JSON.lower()]:
            _rmtree(old)                                      # refused now: the next start tries again
    return done, failed


def _drop_new(new: str, cur: str) -> None:
    """Remove a staged pack that is not used. A file somebody put into it goes to the pack in use."""
    if os.path.isdir(cur) and carry_own_files(new, cur, waiting_own_files(new, cur))[1]:
        return
    _rmtree(new)


def _names(folder: str) -> list[str]:
    try:
        return os.listdir(folder)
    except OSError:
        return []


def _replace(src: str, dst: str, tries: int = 10) -> None:
    """``os.replace`` of a folder, tried again for ~3 s: on Windows a virus scan holds freshly written files a moment."""
    import time
    for i in range(tries):
        try:
            os.replace(src, dst)
            return
        except PermissionError:
            if i == tries - 1:
                raise
            time.sleep(0.3)


# ---------------------------------------------------------------------------------------------- the swap

def pending(install_dir: str) -> bool:
    """``swap`` has something to do: a staged pack, or one that was stopped half way."""
    return any(n in (NEW, OLD) or n.startswith(PART) for n in _names(install_dir))


def swap(install_dir: str, app_version: str) -> dict:
    """At the start of the app (before the pack is read): put a staged newer pack in place.

    ``{"state": …, "line": …}``: ``none`` (nothing staged), ``swapped`` (version), ``dropped`` (the staged one was not
    newer: removed), ``damaged`` (a file of the staged one is not as its list says: removed, the pack in use stays),
    ``later`` (a file is in use – another Fresing Render of this install, Explorer, a virus scan; the next start tries
    again; the pack in use is untouched). The staged pack is checked file by file first, and the old pack is kept until
    the new one is in place. A swap that was stopped is finished or taken back first (task 0943)."""
    cur, new, old = (os.path.join(install_dir, n) for n in (ap.FOLDER, NEW, OLD))
    for n in _names(install_dir):
        if n.startswith(PART):
            _rmtree(os.path.join(install_dir, n))             # an unpack that was cut off
    if os.path.isdir(old) and not os.path.lexists(cur):
        try:
            _replace(old, cur)                                # stopped between its two moves: the pack goes back
        except OSError as e:
            return {"state": "later", "line": f"in use ({e.strerror or e})"}
    if os.path.isdir(old) and os.path.isdir(cur):
        _drop_old(old, cur)                                   # left from a swap whose clean-up was stopped or refused
    if os.path.isfile(os.path.join(cur, READY)):
        _rmtree(os.path.join(cur, READY))
    v = staged(install_dir)
    if not v:
        if os.path.isdir(new):
            _drop_new(new, cur)                               # not a complete, checked pack
        return {"state": "none", "line": ""}
    have = installed_version(cur)
    if not newer(v, have):
        _drop_new(new, cur)
        return {"state": "dropped", "version": v, "line": ""}
    if os.path.isdir(cur) and os.path.lexists(old):
        return {"state": "later", "version": v, "line": f"{OLD} is still there (in use, or files of yours)"}
    why = damage(new, app_version)
    if why:
        _drop_new(new, cur)
        return {"state": "damaged", "version": v, "line": TEXT_DAMAGED.format(version=v, why=why)}
    moved_old = False
    try:
        if os.path.isdir(cur):
            _replace(cur, old, 3)
            moved_old = True
        _replace(new, cur)
    except OSError as e:
        if moved_old and not os.path.exists(cur):
            try:
                _replace(old, cur)                            # the pack in use goes back where it was
            except OSError:
                pass
        return {"state": "later", "version": v, "line": f"in use ({e.strerror or e})"}
    try:
        os.remove(os.path.join(cur, READY))
    except OSError:
        pass
    carried, failed = _drop_old(old, cur) if moved_old else ([], [])
    line = TEXT_SWAPPED.format(version=v)
    if carried:
        line += f" – {len(carried)} file{'s' if len(carried) != 1 else ''} of yours came along"
    if failed:
        line += f" – {len(failed)} file(s) of yours stay in {old}"
    return {"state": "swapped", "version": v, "carried": carried, "failed": failed, "line": line}
