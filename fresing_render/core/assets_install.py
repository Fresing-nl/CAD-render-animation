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
place, files a user put into the old folder go along.

**What is deleted** (task 0960, the same rule in Install- and Uninstall-FresingRender.ps1): a list that is made and checked
once (``Look``: every file with its size and time). Whatever is not on it stays; a folder that cannot be read is kept whole
and named; a file goes only when its size and time are still those of the look (``_clear``). A project never changes by it: projects keep their own copies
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
from dataclasses import dataclass, field

from . import assets_pack as ap, print_set
from .picture_file import _NO_FLUSH
from .repo import REPO as _REPO                         # task 0384

LISTING = "assets.json"
LISTING_FORMAT = "fresing-assets-listing"
PIN = "assets_pin.json"                       # next to Install.bat (a copy of installer/assets_pin.json)
UPDATE_DIR = "fresing_assets_update"          # in Blender's config folder: the downloaded zip (never fresing_update/)
NEW = ap.FOLDER + ".new"                      # a checked newer pack, put in place at the next start
OLD = ap.FOLDER + ".old"                      # the pack before the swap, deleted once the new one is in place
PART = ap.FOLDER + ".part"                    # unpacking, + "-<process>" (a folder that is never used as a pack)
COPYING = ".fresing-part"                     # ending of an own file while it is copied (then renamed)
PART_RE = re.compile(re.escape(PART) + r"(-\d+)?")      # only this name is an unpack folder of ours
READY = "fresing_ready.json"                  # written into NEW once every file is checked: {"version", "sha256", "files": pack.json's}
UNPACKING = "fresing_unpacking.txt"           # in PART while it is unpacked: the zip's files – name, size, (time), sha256, by tabs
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
TEXT_DAMAGED = ("The downloaded Fresing assets {version} cannot be used ({why}) and was removed: the pack in use stays. "
                "Download it again")
TEXT_STAYS = "{n} of yours stay{s} in {folder}: {names}"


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


def _remove(path: str) -> bool:
    """One file, link or junction (never what it leads to). True when it is gone."""
    for _ in range(2):
        try:
            if _is_link(path) and not os.path.islink(path):  # a junction (Windows)
                os.rmdir(path)
            else:
                os.remove(path)
        except OSError:
            try:                                             # a read-only file (Windows): make it writable, try once more
                if not os.path.islink(path):
                    os.chmod(path, stat.S_IRWXU)
            except OSError:
                pass
        if not os.path.lexists(path):
            return True
    return False


# ---------------------------------------------------------------------------------------------- the list of what goes

@dataclass
class Look:
    """One look at a folder: every file with its (size, time), the folders, the links to folders, and the folders that
    cannot be read. Names relative, with forward slashes. What is deleted is decided from it, never from a second one."""
    files: dict = field(default_factory=dict)
    folders: list = field(default_factory=list)
    links: list = field(default_factory=list)
    unread: list = field(default_factory=list)


def _stamp(path: str) -> tuple | None:
    """(size, time) of a file as it is now (None: it cannot be told)."""
    try:
        st = os.stat(path, follow_symlinks=False)
    except OSError:
        return None
    return st.st_size, st.st_mtime_ns


def _full(root: str, rel: str) -> str:
    return os.path.join(root, *rel.split("/")) if rel else root


def _look(root: str) -> Look:
    out, todo = Look(), [""]
    while todo:
        at = todo.pop()
        try:
            with os.scandir(_full(root, at)) as it:
                entries = sorted(it, key=lambda e: e.name)
        except OSError:
            out.unread.append(at)                            # (also one that failed half way: all of it stays)
            continue
        for e in entries:
            rel = f"{at}/{e.name}" if at else e.name
            try:
                folder = e.is_dir()
            except OSError:
                folder = False
            if folder and _is_link(e.path):
                out.links.append(rel)
            elif folder:
                out.folders.append(rel)
                todo.append(rel)
            else:
                out.files[rel] = _stamp(e.path)
    return out


def _clear(root: str, goes: dict, look: Look, last: tuple = ()) -> bool:
    """Delete the files ``goes`` ({name: its (size, time)}) of ``root`` that are still so, then the folders of the look that
    are empty and ``root`` itself. The names ``last`` go only when no other file is left. True when ``root`` is gone."""
    def drop(rel):
        path = _full(root, rel)
        if goes[rel] is not None and _stamp(path) == goes[rel]:
            _remove(path)

    for rel in goes:
        if rel not in last:
            drop(rel)
    left = _look(root) if last else None
    if left is not None and not left.unread and not left.links and not [f for f in left.files if f not in last]:
        for rel in last:
            if rel in goes:
                drop(rel)
    for rel in sorted(look.folders, key=len, reverse=True) + [""]:
        try:
            os.rmdir(_full(root, rel))                       # (never one that holds something)
        except OSError:
            pass
    return not os.path.lexists(root)


def _list_in(path: str) -> dict | None:
    """{name, lower-case: its entry (bytes, sha256)} of an unpack folder's own list. None: no list, it cannot be read, or it
    has no checksums (written before task 0990a) – a size alone does not say whose a file is."""
    try:
        with open(path, encoding="utf-8") as f:
            rows = [line.rstrip("\n").split("\t") for line in f if line.strip()]
    except (OSError, UnicodeDecodeError):
        return None
    return {r[0].lower(): {"bytes": int(r[1]), "sha256": r[3]} for r in rows if len(r) > 3 and r[1].isdigit()} or None


def _clear_part(part: str, cur: str = "", came: list | None = None) -> bool:
    """Clear an unpack folder: the files that are, by their checksum, what its own list says the zip holds; without that list
    the files that are as its pack.json says. Something else in it goes to the pack in use ``cur`` (its names there are added
    to ``came``), or stays. True when the folder is gone."""
    if not os.path.lexists(part):
        return True
    if not os.path.isdir(part) or _is_link(part) or cur and _overlap(part, cur):
        return False
    look, listed = _look(part), _list_in(os.path.join(part, UNPACKING))
    own = own_files(part, look) if listed is None else [
        f for f in look.files if not _mine(f) and not _as_listed(_full(part, f), listed.get(f.lower()))]
    goes = {f: s for f, s in look.files.items() if f not in set(own)}
    if own and cur and os.path.isdir(cur):
        done, _failed, safe = _carry(part, cur, own, [])
        goes.update(safe)
        if came is not None:
            came += done
    return _clear(part, goes, look, last=(UNPACKING, ap.PACK_JSON))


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
    if not _clear_part(part, os.path.join(install_dir, ap.FOLDER)):
        raise StageError(f"{part} could not be cleared")
    try:
        try:
            with zipfile.ZipFile(zip_path) as zf:
                members = _safe_names(zf)
                rows = []                                     # what tells the zip's files from the user's after a stop
                for info, rel, is_dir in members:
                    go_on()
                    if not is_dir:
                        with zf.open(info) as src:
                            rows.append(f"{rel}\t{info.file_size}\t\t{hashlib.file_digest(src, 'sha256').hexdigest()}\n")
                os.makedirs(part, exist_ok=True)
                with open(os.path.join(part, UNPACKING), "w", encoding="utf-8", newline="\n") as f:
                    f.write("".join(rows))
                    _flush(f)                                 # (on the disk before the first file is)
                for info, rel, is_dir in members:
                    go_on()
                    dest = os.path.join(part, *rel.split("/"))
                    if is_dir:
                        os.makedirs(dest, exist_ok=True)
                        continue
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    with zf.open(info) as src, open(dest + COPYING, "wb") as out:
                        shutil.copyfileobj(src, out, 1 << 20)
                    os.rename(dest + COPYING, dest)           # (under its name only when it is whole)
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
            json.dump({"version": want["version"], "sha256": want["sha256"], "files": _files_in(part, ap.PACK_JSON)}, f)
        go_on()
        if staged(install_dir) == want["version"] and not damage(new, app_version):
            _clear_part(part)                                 # another Fresing Render was faster: the same pack is ready
            return new
        cur = os.path.join(install_dir, ap.FOLDER)
        _drop(new, cur if os.path.isdir(cur) else part)       # (no pack in use: what is not the pack's goes along in this one)
        if os.path.lexists(new):
            raise StageError(f"an older {NEW} could not be removed")
        try:
            if not _remove(os.path.join(part, UNPACKING)):
                raise OSError(f"{UNPACKING} could not be removed")
            _replace(part, new)
        except OSError as e:
            if staged(install_dir) == want["version"] and not damage(new, app_version):
                _clear_part(part)
                return new
            raise StageError(f"the checked pack could not be put beside the old one ({e})") from None
    except BaseException:
        _clear_part(part)
        raise
    return new


def staged(install_dir: str) -> str:
    """The version of a complete ``Fresing Assets.new`` ('' when there is none)."""
    new = os.path.join(install_dir, NEW)
    if _is_link(new):
        return ""                                             # not one the app made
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

def _files_in(root: str, name: str) -> dict | None:
    """The "files" of a JSON file in ``root`` (None when it cannot be read or holds none)."""
    try:
        with open(os.path.join(root, name), encoding="utf-8-sig") as f:
            files = json.load(f, parse_constant=ap._no_constant).get("files", {} if name == ap.PACK_JSON else None)
    except (OSError, ValueError, AttributeError, UnicodeDecodeError, RecursionError):
        return None
    return files if isinstance(files, dict) else None


def listed_files(root: str) -> dict | None:
    """The files pack.json lists: {name, lower-case with forward slashes: its entry (bytes, sha256)}. A pack that waits to
    be put in place has the list in ``READY`` too. None when neither can be read."""
    files = _files_in(root, ap.PACK_JSON)
    if files is None:
        files = _files_in(root, READY)
    return None if files is None else {str(k).replace("\\", "/").lower(): v for k, v in files.items()}


def _is_link(path: str) -> bool:
    """A link or (Windows) a junction: never entered, only moved as it is."""
    return os.path.islink(path) or getattr(os.path, "isjunction", lambda _p: False)(path)


def own_files(root: str, look: Look | None = None) -> list[str]:
    """Files under ``root`` that the pack does not list – a user put them there – or that are not as its list says
    (another size or sha256, or an entry that names none); relative, forward slashes, sorted. No list to read (pack.json
    missing or damaged): every file counts as the user's (task 0943) – ``carry_own_files`` leaves out what the new pack has
    too. The same rule in Install- and Uninstall-FresingRender.ps1 (Own-PackFiles)."""
    listed = listed_files(root) or {}
    look = look or _look(root)
    return sorted(f for f in look.files if not _mine(f)
                  and not (f.lower() in listed and _as_listed(_full(root, f), listed[f.lower()])))


def _mine(rel: str) -> bool:
    """What the app itself writes into a pack folder (also a copy that was cut off)."""
    return rel.lower() in (ap.PACK_JSON.lower(), READY.lower(), UNPACKING.lower()) or rel.endswith(COPYING)


def _as_listed(path: str, entry) -> bool:
    """The file is as its entry in pack.json says (an entry without a size or a sha256 cannot say it: no)."""
    import hashlib
    if not isinstance(entry, dict) or not SHA_RE.match(str(entry.get("sha256", "")).lower()):
        return False
    try:
        if os.path.getsize(path) != entry.get("bytes"):
            return False
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
    except OSError:
        return False
    return h.hexdigest() == str(entry["sha256"]).lower()


def _same(a: str, b: str) -> bool:
    """The same file, byte for byte."""
    import filecmp
    try:
        return os.path.isfile(a) and os.path.isfile(b) and os.path.getsize(a) == os.path.getsize(b) \
            and filecmp.cmp(a, b, shallow=False)
    except OSError:
        return False


def _overlap(a: str, b: str) -> bool:
    """The two folders are one, or one lies in the other, once every link is followed."""
    a, b = (os.path.join(os.path.normcase(os.path.realpath(p)), "") for p in (a, b))
    return a.startswith(b) or b.startswith(a)


def _is_copy(src: str, to: str) -> bool:
    """``to`` is a file of its own with the content of ``src`` – not a link, not another name of ``src`` itself."""
    try:
        return not _is_link(to) and not os.path.samefile(src, to) and _same(src, to)
    except OSError:
        return False


def _place_for(src: str, root: str, rel: str, *, separate: bool = False) -> tuple[str, bool]:
    """(the path in ``root`` that ``src`` goes to as ``rel``, a copy of it is there already): with " (own)", " (own 2)" …
    in the name where something else has it – a file that is another one, and for a folder on the way anything that is no
    folder, or a link (task 0990a: what lies behind a link may be ``src`` itself)."""
    at, names = root, rel.split("/")
    for i, name in enumerate(names):
        folder = i < len(names) - 1
        stem, ext = (name, "") if folder or separate else os.path.splitext(name)
        to, n = os.path.join(at, name), 0
        while os.path.lexists(to):
            if folder and os.path.isdir(to) and not _is_link(to):
                break
            if not folder and src and _is_copy(src, to):
                return to, True
            n += 1
            to = os.path.join(at, f"{stem} (own{'' if n == 1 else f' {n}'}){ext}")
        at = to
    return at, False


def _flush(f) -> None:
    """What was written to ``f`` is on the disk (a power cut a moment later leaves it whole)."""
    f.flush()
    try:
        os.fsync(f.fileno())
    except OSError as e:
        if e.errno not in _NO_FLUSH:                          # (a share that knows no flush)
            raise


def _copy_whole(src: str, dest: str, tries: int = 5) -> tuple:
    """Whole beside its place first, then its name: a stop leaves no half file. Tried again for ~1.2 s when Windows
    refuses (a virus scan holds a fresh file a moment). Answers with the (size, time) of what was copied."""
    import time
    part = dest + COPYING
    for i in range(tries):
        try:
            was = _stamp(src)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            _remove(part)                                     # (one that was cut off; a read-only file's is read-only)
            shutil.copy2(src, part)
            if os.access(part, os.W_OK):
                with open(part, "rb+") as f:
                    _flush(f)
            if was is None or not _same(src, part) or _stamp(src) != was:
                raise PermissionError("not copied whole, or saved meanwhile")
            os.rename(part, dest)
            return was
        except OSError as e:
            if i == tries - 1 or not isinstance(e, PermissionError):
                _remove(part)
                raise
            time.sleep(0.3)


def _carry(old: str, new: str, own: list, links: list) -> tuple[list[str], list[str], dict]:
    """(copied: their names in ``new``, not copied, {name: (size, time)} of the files of ``old`` that are in ``new`` now)."""
    done, failed, safe = [], [], {}
    # A print list names files relative to itself. Even identical files must belong to
    # separate sets: replacing one project later removes every unchanged file on its list.
    lists = {f for f in own if f.endswith("/" + print_set.LIST)}
    prints = {f.rsplit("/", 1)[0] for f in lists}
    folders = {}

    def place(src, rel):
        bits = rel.split("/")
        for i in range(1, len(bits)):
            folder = "/".join(bits[:i])
            if folder in prints:
                if folder not in folders:
                    dest, _ = _place_for("", new, folder, separate=True)
                    os.makedirs(dest)
                    folders[folder] = os.path.relpath(dest, new).replace(os.sep, "/")
                rel = "/".join([folders[folder], *bits[i:]])
                break
        return _place_for(src, new, rel)

    # As in print_set.seal, publish the list last. A failed copy leaves the
    # original in place for the next start, without announcing a broken set.
    for rel in sorted(own, key=lists.__contains__):
        if rel in lists and any(f.startswith(rel.rsplit("/", 1)[0] + "/") for f in failed):
            continue
        src = _full(old, rel)
        was = _stamp(src)
        try:
            dest, there = place(src, rel)
            if not there:
                was = _copy_whole(src, dest)
                done.append(os.path.relpath(dest, new).replace(os.sep, "/"))
            safe[rel] = was
        except OSError:
            failed.append(rel)
    for rel in links:
        try:
            dest = place("", rel)[0]
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            os.rename(_full(old, rel), dest)
            done.append(os.path.relpath(dest, new).replace(os.sep, "/"))
        except OSError:
            failed.append(rel)
    return done, failed, safe


def carry_own_files(old: str, new: str) -> tuple[list[str], list[str]]:
    """Copy the own files of ``old`` into ``new``; a name the new pack uses gets " (own)" before its ending (never
    overwritten), a file that is there already is not copied again. A link to a folder moves as it is. Returns
    (copied, not copied)."""
    look = _look(old)
    done, failed, _safe = _carry(old, new, own_files(old, look), look.links)
    return done, [u or "." for u in look.unread] + failed


def _drop(old: str, cur: str) -> tuple[list[str], list[str]]:
    """Carry ``old``'s own files into ``cur`` and remove ``old``: the pack's files as they were at the one look, the user's as
    they were when they were copied. Nothing goes when a file could not be copied or a folder not be read (the next start
    tries again); without a pack ``cur`` the user's files stay where they are. pack.json goes last: a removal that was
    stopped still tells them apart. A pack folder that is a link: its files are copied, only the link goes. The two are one
    folder, or one lies in the other (a link): no file goes.
    Returns (copied, what stays)."""
    if not os.path.isdir(old):
        return [], []
    link, look = _is_link(old), _look(old)
    if os.path.isdir(cur) and _overlap(old, cur):
        return [], [] if link and not _is_link(cur) and _remove(old) else ["."]
    own = own_files(old, look)
    goes = {f: s for f, s in look.files.items() if f not in set(own)}
    if os.path.isdir(cur):
        done, failed, safe = _carry(old, cur, own, [] if link else look.links)
        failed = [u or "." for u in look.unread] + failed + (look.links if link else [])
    else:
        done, failed, safe = [], [], {}
        if link:
            return [], ["."]
        if look.unread:
            failed = [u or "." for u in look.unread]
    if failed:
        return done, failed
    if link:
        _remove(old)
        return done, []
    if _clear(old, {**goes, **safe}, look, last=(ap.PACK_JSON,)):
        return done, []
    left = _look(old)
    return done, [f for f in left.files if f not in goes or left.files[f] != goes[f]] + left.links + left.unread


def _stays(folder: str, names: list) -> str:
    """The line about what stays ('' = nothing)."""
    if not names:
        return ""
    more = f" and {len(names) - 5} more" if len(names) > 5 else ""
    n = f"{len(names)} file{'s' if len(names) != 1 else ''} or folder{'s' if len(names) != 1 else ''}"
    return TEXT_STAYS.format(n=n, s="" if len(names) != 1 else "s", folder=folder, names=", ".join(names[:5]) + more)


def _came(names: list) -> str:
    """The line about the user's files that moved to the pack in use, by the names they have there ('' = none)."""
    if not names:
        return ""
    more = f" and {len(names) - 5} more" if len(names) > 5 else ""
    return f"{len(names)} file{'s' if len(names) != 1 else ''} of yours came along: {', '.join(names[:5])}{more}"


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
    return any(n in (NEW, OLD) or PART_RE.fullmatch(n) for n in _names(install_dir))


def swap(install_dir: str, app_version: str) -> dict:
    """At the start of the app (before the pack is read): put a staged newer pack in place.

    ``{"state": …, "line": …}`` (the line also names files of the user's that stay beside the pack): ``none`` (nothing
    staged), ``swapped`` (version), ``dropped`` (the staged one was not newer: removed), ``damaged`` (a file of the staged one is not as its list says: removed, the pack in use stays),
    ``later`` (a file is in use – another Fresing Render of this install, Explorer, a virus scan; the next start tries
    again; the pack in use is untouched). The staged pack is checked file by file first, and the old pack is kept until
    the new one is in place. A swap that was stopped is finished or taken back first (task 0943)."""
    cur, new, old = (os.path.join(install_dir, n) for n in (ap.FOLDER, NEW, OLD))
    notes = []                                                # what stays beside the pack, in words
    came = []                                                 # the user's files that moved into it

    def put_away(folder):
        done, stay = _drop(folder, cur)
        came.extend(done)
        notes.append(_stays(folder, stay))

    def line(*first):
        return " – ".join(filter(None, [*first, _came(came), *notes]))
    for n in _names(install_dir):
        if PART_RE.fullmatch(n):
            part = os.path.join(install_dir, n)               # an unpack that was cut off
            if not _clear_part(part, cur, came) and os.path.isdir(part) and not _is_link(part):
                left = _look(part)
                notes.append(_stays(part, [f for f in left.files if not _mine(f)] + left.links + [u or "." for u in left.unread]))
    if os.path.isdir(old) and not os.path.lexists(cur):
        try:
            _replace(old, cur)                                # stopped between its two moves: the pack goes back
        except OSError as e:
            return {"state": "later", "line": line(f"in use ({e.strerror or e})")}
    if os.path.isdir(old) and os.path.isdir(cur):
        put_away(old)                                         # left from a swap whose clean-up was stopped or refused
    if os.path.isfile(os.path.join(cur, READY)):
        _remove(os.path.join(cur, READY))
    v = staged(install_dir)
    if not v:
        if os.path.isdir(new):
            put_away(new)                                     # not a complete, checked pack
        return {"state": "none", "line": line()}
    have = installed_version(cur)
    if not newer(v, have):
        put_away(new)
        return {"state": "dropped", "version": v, "line": line()}
    if os.path.isdir(cur) and os.path.lexists(old):
        return {"state": "later", "version": v,
                "line": line(f"{OLD} is still there (in use, or files of yours)")}
    why = damage(new, app_version)
    if why:
        put_away(new)
        return {"state": "damaged", "version": v, "line": line(TEXT_DAMAGED.format(version=v, why=why))}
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
        return {"state": "later", "version": v, "line": line(f"in use ({e.strerror or e})")}
    try:
        os.remove(os.path.join(cur, READY))
    except OSError:
        pass
    carried, failed = _drop(old, cur) if moved_old else ([], [])
    came += carried
    if failed:
        notes.append(_stays(old, failed))
    return {"state": "swapped", "version": v, "carried": carried, "failed": failed, "line": line(TEXT_SWAPPED.format(version=v))}
