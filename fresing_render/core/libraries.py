"""Asset libraries – the plain rules, no Blender (task 0506; study 0286, owner's picks 4 Dec 2026).

* **Libraries by address**: a company, a supplier or a partner hosts a Blender 5.2 *remote asset library* (plain files
  on any web server: ``_asset-library-meta.json``, ``_v1/asset-index.json``, ``_v1/assets-NNNNN.json`` and one
  self-contained ``.blend`` per asset); the user pastes its address. The addresses live in the app's own file
  ``<config>/fresing_libraries.json`` (``read`` / ``write``), never only in Blender's preference file (snag S3).
* **The listing and the cache are read here** (``listing``, ``cache_dir``, ``on_pc``): Blender keeps what it fetched in
  ``<cachedir>/remote-assets/<md5 of the address, 16 hex>/`` – the same three JSON files, the pictures and the
  downloaded ``.blend`` files. Reading them ourselves means the app never needs Blender's Asset Browser, which hides
  even downloaded assets behind its "Internet Access Required" dialog while offline (snag S1).
* **Sources** (``SOURCES``): one row per kind of source the picker (0508) shows, Fresing's assets pack always first. A
  row shows only once its task has switched it on (``show``) – the later tasks never edit the table.
* **The company switch** (``allowed``): a set-up file's ``{"assets": {"online": false}}`` hides the online sources and
  the addresses the user added himself; the set-up's own addresses stay.

Everything here is plain Python and tested in ``tests/test_libraries.py``; ``blender/libraries.py`` is the Blender side.
"""

from __future__ import annotations

import hashlib
import json
import os
import posixpath
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field

FILE_NAME = "fresing_libraries.json"
FORMAT = 1
META = "_asset-library-meta.json"
CACHE_FOLDER = "remote-assets"
TIMEOUT = 10.0
REPLACE_TRIES = 15                   # x 0.1 s: Windows refuses a replace while another app holds the file open
MAX_META = 256 * 1024                     # a library's meta file is a few hundred bytes; never read a big page as one
MAX_INDEX = 4 * 1024 * 1024
UNKNOWN = "unknown"
GENERATOR_NAME = "Your Asset Library"     # what Blender's generator writes until the maker changes it (snag S8)

# ------------------------------------------------------------------------------------------------ sources


@dataclass(frozen=True)
class Source:
    key: str
    label: str            # shown in the picker; "Poly Haven" exactly (their terms, ToS 2.5)
    badge: tuple          # badge colour (r, g, b), 0 … 1
    may_travel: str       # default for an asset of this source: "yes" / "no" / "unknown" (the listing may say more)
    online: bool          # hidden by the company switch {"assets": {"online": false}}
    task: str             # the task that shows it


SOURCES: tuple[Source, ...] = (
    Source("pack", "Fresing", (0.20, 0.62, 0.38), "yes", False, "0355"),
    Source("polyhaven", "Poly Haven", (0.85, 0.55, 0.20), "yes", True, "0509"),
    Source("ambientcg", "ambientCG", (0.35, 0.60, 0.85), "yes", True, "0510"),
    Source("blendkit", "Blendkit", (0.55, 0.40, 0.80), "unknown", True, "0511"),
    Source("address", "", (0.45, 0.50, 0.55), "unknown", True, "0506"),      # label = the library's own name
    Source("company", "Company", (0.25, 0.45, 0.75), "unknown", False, "0507"),
    Source("department", "Department", (0.30, 0.55, 0.65), "unknown", False, "0507"),
    Source("mine", "Mine", (0.55, 0.55, 0.30), "unknown", False, "0507"),
    Source("own", "My own", (0.60, 0.45, 0.35), "unknown", False, "0507"),
)
BY_KEY = {s.key: s for s in SOURCES}
_SHOWN: set[str] = {"pack", "address"}    # this task brings the pack's row (0355) and addresses; later tasks add theirs


def show(key: str, on: bool = True) -> None:
    """A later task's module puts its source in (``libraries.show("polyhaven")``) – it never edits ``SOURCES``."""
    if key not in BY_KEY:
        raise KeyError(f"no source {key!r}")
    (_SHOWN.add if on else _SHOWN.discard)(key)


def shown() -> list[Source]:
    """The sources the picker lists now, in the table's order (the pack always first)."""
    return [s for s in SOURCES if s.key in _SHOWN]


def label(key: str, name: str = "") -> str:
    """The source's label; an address shows its library's own name."""
    if key == "address":
        return name or "Library by address"
    return BY_KEY[key].label


def allowed(setup: dict | None) -> dict:
    """The company switch as a pure function (0507 wires the set-up file to it).

    ``setup`` is a set-up file's content (or None). Returns ``{"sources": [keys], "user_addresses": bool,
    "setup_addresses": [urls]}``: with ``{"assets": {"online": false}}`` Poly Haven, ambientCG, Blendkit and the
    addresses the user added himself are hidden – the set-up's own addresses (``{"assets": {"addresses": [...]}}``)
    always stay."""
    assets = (setup or {}).get("assets") if isinstance(setup, dict) else None
    assets = assets if isinstance(assets, dict) else {}
    online = assets.get("online", True) is not False
    keys = [s.key for s in SOURCES if online or not s.online or s.key == "address"]
    own = []
    for a in assets.get("addresses") or []:
        url = a.get("url") if isinstance(a, dict) else a
        if isinstance(url, str):
            try:
                own.append(normalise(url)[0])
            except ValueError:
                pass
    if not online and not own:
        keys.remove("address")
    return {"sources": keys, "user_addresses": online, "setup_addresses": own}


# ------------------------------------------------------------------------------------------------ addresses


def normalise(url: str) -> tuple[str, str]:
    """The address as the app stores and hands it to Blender, and a one-line note (empty when none).

    Ends in "/" (Blender adds one to the address it shows, but names its cache after the address it was given: one
    form for both). Raises ValueError with a plain sentence for an address that cannot be a library."""
    url = (url or "").strip()
    if not url:
        raise ValueError("Type or paste the library's address, e.g. https://example.com/assets/")
    if any(c.isspace() for c in url):
        raise ValueError("An address has no spaces in it – copy it again from the library's page.")
    parts = urllib.parse.urlsplit(url)
    scheme = parts.scheme.lower()
    if scheme not in ("https", "http"):
        raise ValueError("The address must start with https:// (or http://).")
    if not parts.netloc:
        raise ValueError("The address has no server name after https://.")
    path = parts.path
    if path.endswith("/" + META):
        path = path[: -len(META)]
    if not path.endswith("/"):
        path += "/"
    out = urllib.parse.urlunsplit((scheme, parts.netloc, path, "", ""))
    note = "" if scheme == "https" else "http:// is not encrypted: use it only inside your company's network."
    return out, note


def cache_dir(url: str, cachedir: str) -> str:
    """Where Blender 5.2.3 keeps a remote library's listing and downloads: ``<cachedir>/remote-assets/<16 hex>``,
    the first 16 hex digits of the MD5 of the address exactly as it was handed to Blender (measured, task 0506).
    ``cachedir`` is ``bpy.app.cachedir`` – on Windows Blender's own cache folder in the user's local app data, never
    a path worked out here."""
    return os.path.join(cachedir, CACHE_FOLDER, hashlib.md5(url.encode("utf-8")).hexdigest()[:16])


def user_agent(version: str) -> str:
    return f"FresingRender/{version} (asset library)"


class NotALibrary(Exception):
    """The address answered, but not with a Blender asset library (the message says why, in plain words)."""


def read_meta(data: bytes) -> dict:
    """The library's meta file (``_asset-library-meta.json``) -> ``{"name", "index"}`` or NotALibrary."""
    try:
        meta = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise NotALibrary("The address answers, but not with an asset library (no library file found there).") from None
    if not isinstance(meta, dict):
        raise NotALibrary("The address answers, but its library file is not one Blender 5.2 can read.")
    versions = meta.get("api_versions")
    v1 = versions.get("v1") if isinstance(versions, dict) else None
    if not isinstance(v1, dict) or not isinstance(v1.get("url"), str):
        raise NotALibrary("The library file is of a kind this version cannot read (no listing of version 1).")
    name = meta.get("name") if isinstance(meta.get("name"), str) else ""
    return {"name": name.strip(), "index": v1["url"]}


@dataclass
class Probe:
    url: str
    name: str             # the library's own name ("" when the maker left Blender's "Your Asset Library")
    count: int | None     # number of assets, when the index could be read


def _get(url: str, version: str, limit: int, timeout: float, opener) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": user_agent(version), "Accept": "application/json"})
    with opener(req, timeout=timeout) as resp:        # noqa: S310 - an address the user typed in
        data = resp.read(limit + 1)
    if len(data) > limit:
        raise NotALibrary("The address answers with a very large file – not an asset library.")
    return data


def probe(url: str, version: str, timeout: float = TIMEOUT, opener=None, policy: dict | None = None) -> Probe:
    """Read a library's meta file (and its index for the count) – run in a helper thread, never in Blender's.

    ``policy`` = ``allowed(…)`` of the set-ups in use (task 0507): with online sources off an address of the user's
    own is refused here, before any request. Raises ValueError (a bad address, not allowed), NotALibrary, or OSError
    with a plain message (no answer, refused)."""
    opener = opener or urllib.request.urlopen
    url = normalise(url)[0]
    if policy is not None and not may_request(url, policy, user=True):
        raise ValueError(COMPANY_ONLY)
    try:
        meta = read_meta(_get(url + META, version, MAX_META, timeout, opener))
    except NotALibrary:
        raise
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            raise NotALibrary("There is no asset library at this address (the server says: not found).") from None
        raise OSError(f"The server answered with an error ({exc.code}). Try again later.") from None
    except (urllib.error.URLError, OSError, TimeoutError) as exc:
        reason = getattr(exc, "reason", exc)
        raise OSError(f"No answer from this address ({reason}). Check the address and the internet connection.") \
            from None
    count = None
    try:
        index = json.loads(_get(urllib.parse.urljoin(url, meta["index"]), version, MAX_INDEX, timeout, opener))
        count = int(index.get("asset_count")) if isinstance(index, dict) else None
    except Exception:  # noqa: BLE001 - the count is a nicety; the meta file made it a library
        count = None
    name = "" if meta["name"] == GENERATOR_NAME else meta["name"]
    return Probe(url, name, count)


# ------------------------------------------------------------------------------------------------ the state file


def empty() -> dict:
    return {"format": FORMAT, "libraries": [], "made": [], "made_urls": {}, "made_local": {}, "last_used": {}}


def read(path: str) -> dict:
    """The app's own file: ``{"format", "essentials_off"?, "libraries": [{"name", "url", "on", "added"}], "made":
    [Blender entry names the app added], "made_urls": {address: entry name}}`` – an entry is taken out again only when
    both its name and its address are the app's own (a user's own entry of the same name stays). A missing or broken file reads as empty (a broken one is never thrown
    away: ``write`` replaces it only when something changes)."""
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return empty()
    if not isinstance(data, dict):
        return empty()
    out = empty()
    if isinstance(data.get("essentials_off"), str):
        out["essentials_off"] = data["essentials_off"]
    for lib in data.get("libraries") or []:
        if not isinstance(lib, dict) or not isinstance(lib.get("name"), str) or not isinstance(lib.get("url"), str):
            continue
        try:
            url = normalise(lib["url"])[0]
        except ValueError:
            continue
        if any(x["name"] == lib["name"] for x in out["libraries"]):
            continue
        out["libraries"].append({"name": lib["name"], "url": url, "on": lib.get("on", True) is not False,
                                 "added": lib.get("added") if isinstance(lib.get("added"), str) else ""})
    out["made"] = [m for m in data.get("made") or [] if isinstance(m, str)]
    urls = data.get("made_urls") if isinstance(data.get("made_urls"), dict) else {}
    out["made_urls"] = {u: n for u, n in urls.items() if isinstance(u, str) and isinstance(n, str)}
    local = data.get("made_local") if isinstance(data.get("made_local"), dict) else {}     # task 0507: folder -> name
    out["made_local"] = {f: n for f, n in local.items() if isinstance(f, str) and isinstance(n, str)}
    used = data.get("last_used") if isinstance(data.get("last_used"), dict) else {}        # task 0508: per kind
    out["last_used"] = {k: [x for x in v if isinstance(x, str)][:LAST_USED]
                        for k, v in used.items() if isinstance(k, str) and isinstance(v, list)}
    return out


def write(path: str, data: dict) -> None:
    """Temp file + rename (as ``fresing_locations.json``): a crash never leaves half a file."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"                  # two apps writing at once never share a temp file
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1, ensure_ascii=False)
    for attempt in range(REPLACE_TRIES):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:          # Windows refuses while another app reads the file (a moment, up to ~0.5 s)
            if attempt == REPLACE_TRIES - 1:
                try:
                    os.remove(tmp)
                except OSError:
                    pass
                raise OSError("The list of libraries is in use by another Fresing Render – try again in a "
                              "moment.") from None
            time.sleep(0.1)


def check_name(name: str, libraries: list[dict]) -> str:
    """The name as stored, or ValueError with a plain sentence."""
    name = " ".join((name or "").split())
    if not name:
        raise ValueError("Give the library a name – it shows in the list and in the picker.")
    if len(name) > 60:
        raise ValueError("Keep the name under 60 characters.")
    if any(x["name"].lower() == name.lower() for x in libraries):
        raise ValueError(f"There is already a library called \"{name}\" – pick another name.")
    return name


def add(data: dict, name: str, url: str, when: str = "") -> dict:
    """The library added to the state (a new dict); ValueError for a bad name / address / an address already there."""
    url = normalise(url)[0]
    if any(x["url"] == url for x in data["libraries"]):
        other = next(x["name"] for x in data["libraries"] if x["url"] == url)
        raise ValueError(f"This address is already in the list as \"{other}\".")
    name = check_name(name, data["libraries"])
    out = json.loads(json.dumps(data))
    out["libraries"].append({"name": name, "url": url, "on": True, "added": when or time.strftime("%Y-%m-%d")})
    return out


def remove(data: dict, name: str) -> dict:
    out = json.loads(json.dumps(data))
    out["libraries"] = [x for x in out["libraries"] if x["name"] != name]
    return out


def set_on(data: dict, name: str, on: bool) -> dict:
    out = json.loads(json.dumps(data))
    for x in out["libraries"]:
        if x["name"] == name:
            x["on"] = bool(on)
    return out


# ------------------------------------------------------------------------------------------------ reading the cache


def pass_on_text(value) -> str:
    """The listing's ``fr_pass_on`` in words: may an asset travel in a project, a 3D page, a Viewer file."""
    if value is True:
        return "yes"
    if value is False:
        return "no"
    return UNKNOWN


@dataclass
class Asset:
    name: str
    id_type: str          # OBJECT, MATERIAL, WORLD, COLLECTION, NODETREE …
    file: str             # the .blend's path inside the library ("" when the listing names none)
    thumbnail: str        # the picture's path inside the library ("" when none)
    catalog: str          # catalog path ("Environments/360° photos"), "" when none
    tags: list = field(default_factory=list)
    description: str = ""
    author: str = UNKNOWN
    licence: str = UNKNOWN
    copyright: str = ""
    licence_url: str = UNKNOWN
    kind: str = UNKNOWN   # fr_kind: hdri / material / prop / environment …
    size_m: tuple | None = None       # fr_size_m: (x, y, z) in metres
    pass_on: str = UNKNOWN            # fr_pass_on in words
    file_size: int = 0
    file_hash: str = ""


@dataclass
class Listing:
    folder: str
    name: str
    assets: list
    when: float           # when the listing was fetched (the meta file's time on disk), 0 = never
    files: dict           # .blend path -> (size, "SHA256:…")


def _list(v) -> list:
    """A listing's list – anything else (a number, a text, an object) counts as none."""
    return v if isinstance(v, list) else []


def _props(meta: dict) -> dict:
    out = {}
    for p in _list(meta.get("properties")):
        if isinstance(p, dict) and isinstance(p.get("name"), str):
            out[p["name"]] = p.get("value")
    return out


def _text(v, default=UNKNOWN) -> str:
    return v.strip() if isinstance(v, str) and v.strip() else default


def _size(v):
    if isinstance(v, (list, tuple)) and len(v) == 3 and all(isinstance(x, (int, float)) for x in v):
        return tuple(float(x) for x in v)
    return None


def _safe(rel: str) -> str:
    """A path from the listing kept inside the library folder ("" when it would leave it)."""
    if not isinstance(rel, str) or not rel or "\\" in rel or rel.startswith("/") or ":" in rel.split("/")[0]:
        return ""
    norm = posixpath.normpath(rel)
    return "" if norm.startswith("..") else norm


def _json(path: str):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def listing(folder: str) -> Listing | None:
    """A library's listing read from a folder of Blender's three JSON files (its cache, or the library itself).

    None when there is no readable listing yet. Pages are read as the index names them (1,000 assets per page);
    a page that is missing or broken is skipped."""
    meta = _json(os.path.join(folder, META))
    if not isinstance(meta, dict):
        return None
    try:
        info = read_meta(json.dumps(meta).encode("utf-8"))
    except NotALibrary:
        return None
    index_rel = _safe(info["index"])
    index = _json(os.path.join(folder, *index_rel.split("/"))) if index_rel else None
    if not isinstance(index, dict):
        return None
    cats = {}
    for c in _list(index.get("catalogs")):
        if isinstance(c, dict) and isinstance(c.get("path"), str):
            for u in _list(c.get("uuids")):
                if isinstance(u, str):
                    cats[u] = c["path"]
    assets, files = [], {}
    for page in _list(index.get("pages")):          # page addresses are relative to the library, as the index's own
        rel = _safe(page.get("url", "")) if isinstance(page, dict) else ""
        data = _json(os.path.join(folder, *rel.split("/"))) if rel else None
        if not isinstance(data, dict):
            continue
        for f in _list(data.get("files")):
            if isinstance(f, dict) and _safe(f.get("path", "")):
                size = f.get("size_in_bytes")
                files[_safe(f["path"])] = (size if isinstance(size, int) else 0, _text(f.get("hash"), ""))
        for a in _list(data.get("assets")):
            if not isinstance(a, dict) or not isinstance(a.get("name"), str):
                continue
            meta_a = a.get("meta") if isinstance(a.get("meta"), dict) else {}
            props = _props(meta_a)
            file_ = next((_safe(x) for x in _list(a.get("files")) if _safe(x)), "")
            thumb = a.get("thumbnail") if isinstance(a.get("thumbnail"), dict) else {}
            size, fhash = files.get(file_, (0, ""))
            assets.append(Asset(
                name=a["name"], id_type=_text(a.get("id_type"), ""), file=file_,
                thumbnail=_safe(thumb.get("url", "")), catalog=cats.get(_text(meta_a.get("catalog_id"), ""), ""),
                tags=[t for t in _list(meta_a.get("tags")) if isinstance(t, str)],
                description=_text(meta_a.get("description"), ""), author=_text(meta_a.get("author")),
                licence=_text(meta_a.get("license")), copyright=_text(meta_a.get("copyright"), ""),
                licence_url=_text(props.get("fr_licence_url")), kind=_text(props.get("fr_kind")),
                size_m=_size(props.get("fr_size_m")), pass_on=pass_on_text(props.get("fr_pass_on")),
                file_size=size, file_hash=fhash))
    for a in assets:                      # a page read after the asset's own may name its file
        if a.file and not a.file_size and a.file in files:
            a.file_size, a.file_hash = files[a.file]
    try:
        when = os.path.getmtime(os.path.join(folder, META))
    except OSError:
        when = 0.0
    name = "" if info["name"] == GENERATOR_NAME else info["name"]
    return Listing(folder, name, assets, when, files)


def on_pc(folder: str, lst: Listing | None = None) -> set:
    """The ``.blend`` files of a library that are downloaded in its folder (whole: the size the listing names)."""
    lst = lst if lst is not None else listing(folder)
    if lst is None:
        return set()
    out = set()
    for rel, (size, _hash) in lst.files.items():
        path = os.path.join(folder, *rel.split("/"))
        try:
            got = os.path.getsize(path)
        except OSError:
            continue
        if not size or got == size:
            out.add(rel)
    return out


def assets_on_pc(folder: str, lst: Listing | None = None) -> list:
    """The assets whose file is downloaded – what the picker can use offline."""
    lst = lst if lst is not None else listing(folder)
    if lst is None:
        return []
    have = on_pc(folder, lst)
    return [a for a in lst.assets if a.file and a.file in have]


def row_text(lst: Listing | None, n_on_pc: int, online: bool, on: bool = True) -> str:
    """The line beside a library in Settings > Assets."""
    if not on:
        return "off" + (f" – {n_on_pc} on this PC" if n_on_pc else "")
    if lst is None:
        return "listing not read yet" if online else "offline – listing not read yet"
    if not online:
        return f"offline – {n_on_pc} on this PC"
    if lst.when:
        t = time.localtime(lst.when)
        when = f"{t.tm_mday} " + time.strftime("%b %Y", t)        # "5 Dec 2026", never "05 Dec"
    else:
        when = "?"
    n = len(lst.assets)
    return f"{n} asset{'' if n == 1 else 's'}, listing of {when}"


# ------------------------------------------------------------------------------------------------ the company switch

COMPANY_ONLY = ("Your organisation's set-up allows only Fresing's assets and its own libraries – online sources and "
                "libraries you add yourself are switched off (Fresing Settings > Locations shows the set-up).")


def may_request(url: str, policy: dict, user: bool = False) -> bool:
    """May the app (or Blender for it) ask this address for anything? ``policy`` = ``allowed(…)``. A set-up's own
    address always may; an address the user added (``user``) only while online sources are allowed."""
    try:
        url = normalise(url)[0]
    except ValueError:
        return False
    if url in (policy.get("setup_addresses") or []):
        return True
    return bool(policy.get("user_addresses", True)) if user else "address" in (policy.get("sources") or [])


def source_allowed(key: str, policy: dict) -> bool:
    """For the online tasks (0509 Poly Haven, 0510 ambientCG, 0511 Blendkit): ask this before any request."""
    return key in (policy.get("sources") or [])


# ------------------------------------------------------------------------------------------------ kept and own items
#
# A kept or added item lies in a folder of its own inside its kind's folder (``Mine\Props\Sample pallet\``): the
# file (a .blend, an .exr / .hdr), what it needs beside it, and ``asset.json`` – the sidecar (study 0286 section D).
# A company can search its share for ``"pass_on": false``. Nothing here ever deletes a file of the user's.

SIDECAR = "asset.json"
SIDECAR_FORMAT = "fresing-asset"
SIDECAR_VERSION = 1
STAMP = "fr_lib"                      # the custom property on a placed datablock – never the pack's ``fr_asset``
STAMP_KEYS = ("source", "source_id", "name", "licence", "licence_url", "pass_on", "author", "sha256",
              "source_url")                        # task 0509: the item's page (Poly Haven's, a library's address)
OWN = "own"
FOLDER_OF = {"hdri": "backgrounds", "material": "materials", "environment": "environments", "prop": "props"}
KIND_OF_ID = {"WORLD": "hdri", "MATERIAL": "material", "COLLECTION": "environment", "OBJECT": "prop"}
PHOTO_EXTS = (".exr", ".hdr")
NEWER = "newer version online – Update"
GONE = "no longer online (kept, still usable)"
MAX_SIDECAR = 64 * 1024
LAST_USED = 10                        # task 0508: the last used items kept per kind (the panels' strips)


def kind_of(asset: Asset) -> str:
    """hdri / material / environment / prop for a listed asset ('' when the app has no folder for it): the listing's
    ``fr_kind`` first, else what kind of datablock it is."""
    k = (asset.kind or "").strip().lower()
    if k in FOLDER_OF:
        return k
    return KIND_OF_ID.get((asset.id_type or "").upper(), "")


def kinds_of_blend(n_collections: int, n_objects: int) -> list:
    """Which kinds a .blend fits: an Environment holds exactly one collection, a Prop holds objects. Both → the user
    is asked; none → it cannot be added."""
    out = []
    if n_collections == 1:
        out.append("environment")
    if n_objects > 0:
        out.append("prop")
    return out


def _pass_on_value(v):
    if v is True or v == "yes":
        return True
    if v is False or v == "no":
        return False
    return None


def _str(v) -> str:
    return v.strip() if isinstance(v, str) else ""


def sidecar(name: str, kind: str, source: str, source_id: str = "", source_url: str = "", licence: str = "",
            licence_url: str = "", pass_on=None, author: str = "", size_m=None, kept: str = "", app: str = "",
            sha256: str = "") -> dict:
    """The sidecar's content, in the study's field order. ``source`` is a key of ``SOURCES`` (``own`` for an item the
    user added himself); ``pass_on`` True / False / None (unknown)."""
    if source not in BY_KEY:
        raise ValueError(f"no source {source!r}")
    size = _size(list(size_m)) if isinstance(size_m, (list, tuple)) else None
    return {"format": SIDECAR_FORMAT, "version": SIDECAR_VERSION, "name": _str(name), "kind": _str(kind),
            "source": source, "source_id": _str(source_id), "source_url": _str(source_url),
            "licence": _str(licence) or UNKNOWN, "licence_url": _str(licence_url) or UNKNOWN,
            "pass_on": _pass_on_value(pass_on), "author": _str(author) or UNKNOWN,
            "size_m": list(size) if size else None, "kept": kept or time.strftime("%Y-%m-%dT%H:%M:%S"),
            "kept_by_app": _str(app), "sha256": _str(sha256).lower().removeprefix("sha256:")}


def sidecar_of_asset(asset: Asset, library: dict, app: str = "", source: str = "address") -> dict:
    """The sidecar of a listed asset kept from a library (``library`` = {"name", "url"})."""
    pass_on = {"yes": True, "no": False}.get(asset.pass_on)
    return sidecar(asset.name, kind_of(asset), source, source_id=asset.name, source_url=library.get("url", ""),
                   licence=asset.licence, licence_url=asset.licence_url, pass_on=pass_on, author=asset.author,
                   size_m=asset.size_m, app=app, sha256=asset.file_hash)


def read_sidecar(path: str) -> dict | None:
    """A sidecar read back (a file, or the folder it lies in). None when there is none or it is not one – never an
    error, whatever the file holds."""
    if os.path.isdir(path):
        path = os.path.join(path, SIDECAR)
    try:
        if os.path.getsize(path) > MAX_SIDECAR:
            return None
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError, RecursionError):
        return None
    if not isinstance(data, dict) or data.get("format") != SIDECAR_FORMAT:
        return None
    source = data.get("source") if data.get("source") in BY_KEY else UNKNOWN
    v = data.get("version")
    size = _size(data.get("size_m"))
    return {"format": SIDECAR_FORMAT, "version": v if isinstance(v, int) and not isinstance(v, bool) else 1,
            "name": _str(data.get("name")), "kind": _str(data.get("kind")), "source": source,
            "source_id": _str(data.get("source_id")), "source_url": _str(data.get("source_url")),
            "licence": _str(data.get("licence")) or UNKNOWN, "licence_url": _str(data.get("licence_url")) or UNKNOWN,
            "pass_on": _pass_on_value(data.get("pass_on")), "author": _str(data.get("author")) or UNKNOWN,
            "size_m": list(size) if size else None, "kept": _str(data.get("kept")),
            "kept_by_app": _str(data.get("kept_by_app")), "sha256": _str(data.get("sha256")).lower()}


def sidecar_beside(file_path: str) -> dict | None:
    """The sidecar of the item a file belongs to: ``asset.json`` in the file's own folder."""
    return read_sidecar(os.path.join(os.path.dirname(file_path), SIDECAR))


def _replace(tmp: str, path: str) -> None:
    for attempt in range(REPLACE_TRIES):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if attempt == REPLACE_TRIES - 1:
                raise
            time.sleep(0.1)


def write_sidecar(folder: str, data: dict) -> str:
    """``asset.json`` in ``folder``, written to a temp file and moved over (a crash never leaves half a file)."""
    path = os.path.join(folder, SIDECAR)
    tmp = os.path.join(folder, f".{SIDECAR}.{os.getpid()}.tmp")
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=1, ensure_ascii=False)
        _replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
    return path


def file_sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def item_name(name: str) -> str:
    """A folder name Windows takes for an item ("Sample pallet"; never CON, never a trailing dot)."""
    from .locations import safe_folder
    n = " ".join((name or "").split())[:80]
    return safe_folder(n) if n else "Item"


def keep_file(src: str, dest: str, name: str, data: dict, extra: dict | None = None) -> str:
    """Copy one item into a kind's folder ``dest``: a new folder ``<name>`` (``<name> (2)`` … when taken – never
    over anything) holding the file, ``extra`` ({relative path: source file}, e.g. a .blend's pictures) and the
    sidecar ``data`` (its ``sha256`` filled from the copy when empty). Built in a hidden folder first and renamed into
    place, so a half-copied item never shows in a list. Returns the copied file's path; OSError when it cannot."""
    import shutil
    os.makedirs(dest, exist_ok=True)
    base = item_name(name)
    work = os.path.join(dest, f".{base}.{os.getpid()}.partial")
    if os.path.exists(work):
        shutil.rmtree(work, ignore_errors=True)       # our own leftover of a copy that failed: never the user's
    os.makedirs(work)
    try:
        target = os.path.join(work, os.path.basename(src))
        shutil.copy2(src, target)
        for rel, f in (extra or {}).items():
            parts = [p for p in rel.replace("\\", "/").split("/") if p and p != "."]
            if not parts or ".." in parts:
                continue
            out = os.path.join(work, *parts)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            shutil.copy2(f, out)
        data = dict(data)
        if not data.get("sha256"):
            data["sha256"] = file_sha256(target)
        write_sidecar(work, data)
        n = 1
        while True:
            final = os.path.join(dest, base if n == 1 else f"{base} ({n})")
            if not os.path.exists(final):
                if _rename_new(work, final):          # onto a name that is free; a folder there is never touched
                    return os.path.join(final, os.path.basename(src))
            n += 1
            if n > 999:
                raise OSError(f"There are already 999 items called \"{base}\" in {dest}")
    except BaseException:
        shutil.rmtree(work, ignore_errors=True)
        raise


def _rename_new(work: str, final: str, tries: int = 30) -> bool:
    """Rename the finished item into place. False when the name was taken meanwhile (try the next one). Windows may
    refuse for a moment while a virus scan still reads a file just copied (CLAUDE.md section 8): tried again for up
    to 3 s."""
    for attempt in range(tries):
        try:
            os.rename(work, final)
            return True
        except FileExistsError:
            return False
        except PermissionError:
            if os.path.exists(final):
                return False
            if attempt == tries - 1:
                raise
            time.sleep(0.1)
        except OSError:
            if os.path.exists(final):
                return False
            raise
    return False


def kept_items(folder: str) -> list:
    """[(item folder, sidecar)] of the kept and own items directly in a kind's folder (a folder with ``asset.json``)."""
    out = []
    try:
        names = sorted(os.listdir(folder), key=str.casefold)
    except OSError:
        return out
    for n in names:
        p = os.path.join(folder, n)
        if n.startswith(".") or not os.path.isdir(p):
            continue
        side = read_sidecar(p)
        if side is not None:
            out.append((p, side))
    return out


def newer_online(side: dict | None, lst: Listing | None) -> str:
    """A kept item against its source's listing now: ``"newer"`` (the file there differs – offer Update), ``"gone"``
    (no longer listed – kept, still usable), ``"same"``, or ``""`` (an own item, or no listing to compare with)."""
    if not side or side.get("source") in (OWN, "mine", "department", "company", UNKNOWN) or lst is None:
        return ""
    sid = side.get("source_id") or side.get("name")
    asset = next((a for a in lst.assets if a.name == sid), None)
    if asset is None:
        return "gone"
    online = (asset.file_hash or "").lower().removeprefix("sha256:")
    if online and side.get("sha256") and online != side["sha256"]:
        return "newer"
    return "same"


def newer_text(state: str) -> str:
    return {"newer": NEWER, "gone": GONE}.get(state, "")


# ------------------------------------------------------------------------------------------------ the stamp


def stamp_value(side: dict) -> dict:
    """What ``fr_lib`` holds: the sidecar's facts, all as text (an ID property holds no None)."""
    pass_on = side.get("pass_on")
    vals = {k: side.get(k) for k in STAMP_KEYS}
    vals["pass_on"] = "yes" if pass_on is True else "no" if pass_on is False else UNKNOWN
    return {k: (v if isinstance(v, str) else "") or (UNKNOWN if k in ("licence", "licence_url", "author") else "")
            for k, v in vals.items()}


def stamp(idblock, side: dict) -> dict:
    """Put ``fr_lib`` on a datablock placed from a library, a kept or an own item (Blender drops the asset mark on
    append: without it the licence would be lost). Works on anything that takes ``[key] = value``."""
    value = stamp_value(side)
    idblock[STAMP] = value
    return value


def read_stamp(idblock) -> dict | None:
    """``fr_lib`` read back as a plain dict, or None: a datablock without it is built in (the travel check, 0512,
    reads only this). Never an error."""
    try:
        raw = idblock.get(STAMP)
    except Exception:  # noqa: BLE001 - anything that is not a datablock
        return None
    if raw is None:
        return None
    try:
        raw = raw.to_dict() if hasattr(raw, "to_dict") else dict(raw)
    except Exception:  # noqa: BLE001
        return None
    out = {k: raw.get(k) if isinstance(raw.get(k), str) else "" for k in STAMP_KEYS}
    return out if out["source"] else None


# ------------------------------------------------------------------------------------------------ test data


def sample_listing(folder: str, name: str = "Sample library", assets: list | None = None,
                   files: dict | None = None) -> None:
    """Write the three JSON files of a small library in Blender 5.2.3's own format (as ``blender -c asset_listing
    generate`` writes them) – for tests and the PC check, no ``.blend`` needed. ``files``: {path: bytes} written too."""
    assets = assets if assets is not None else [
        {"name": "Sample pallet", "id_type": "OBJECT", "file": "prop_pallet.blend", "kind": "prop",
         "size": [1.2, 0.8, 0.144], "pass_on": True, "licence": "CC0-1.0", "author": "Fresing Render (test)"},
        {"name": "Sample paint", "id_type": "MATERIAL", "file": "material_paint.blend", "kind": "material",
         "licence": "CC0-1.0"},
    ]
    files = files or {}
    os.makedirs(os.path.join(folder, "_v1"), exist_ok=True)
    page = {"asset_count": len(assets), "file_count": 0, "assets": [], "files": []}
    seen = set()
    for a in assets:
        props = []
        for key, prop in (("kind", "fr_kind"), ("licence_url", "fr_licence_url")):
            if key in a:
                props.append({"name": prop, "type": "IDP_STRING", "value": a[key]})
        if "pass_on" in a:
            props.append({"name": "fr_pass_on", "type": "IDP_BOOL", "value": a["pass_on"]})
        if "size" in a:
            props.append({"name": "fr_size_m", "type": "IDP_ARRAY", "value": a["size"], "itemtype": "IDP_FLOAT"})
        meta = {"tags": a.get("tags", []), "properties": props}
        for key, field_ in (("author", "author"), ("licence", "license"), ("description", "description")):
            if key in a:
                meta[field_] = a[key]
        stem = a["file"].rsplit(".", 1)[0]
        page["assets"].append({"name": a["name"], "id_type": a["id_type"], "files": [a["file"]],
                               "bl_versions": {"min": "5.2"},
                               "thumbnail": {"url": f"{stem}_thumbnails/x.webp", "hash": "SHA256:0"}, "meta": meta})
        if a["file"] not in seen:
            seen.add(a["file"])
            body = files.get(a["file"])
            page["files"].append({"path": a["file"], "size_in_bytes": len(body) if body is not None else 1000,
                                  "hash": "SHA256:" + hashlib.sha256(body or b"").hexdigest(),
                                  "blender_version": "5.2.45"})
    page["file_count"] = len(page["files"])
    for rel, body in files.items():
        with open(os.path.join(folder, *rel.split("/")), "wb") as fh:
            fh.write(body)
    with open(os.path.join(folder, "_v1", "assets-00000.json"), "w", encoding="utf-8") as fh:
        json.dump(page, fh)
    index = {"schema_version": "1.0.0", "asset_size_bytes": 0, "asset_count": len(assets),
             "file_count": page["file_count"], "pages": [{"url": "_v1/assets-00000.json", "hash": "SHA256:0"}],
             "catalogs": []}
    with open(os.path.join(folder, "_v1", "asset-index.json"), "w", encoding="utf-8") as fh:
        json.dump(index, fh)
    meta = {"api_versions": {"v1": {"url": "_v1/asset-index.json", "hash": "SHA256:0"}}, "name": name,
            "contact": {"name": "Fresing Render (test)"}}
    with open(os.path.join(folder, META), "w", encoding="utf-8") as fh:
        json.dump(meta, fh)


# ------------------------------------------------------------------------------------------------ task 0508: the picker


def note_used(data: dict, kind: str, key: str) -> dict:
    """The state with ``key`` first in the last used of ``kind`` (a new dict; at most ``LAST_USED`` per kind). Per
    user, in this file – never in a project."""
    out = json.loads(json.dumps(data))
    used = out.setdefault("last_used", {})
    lst = [k for k in used.get(kind, []) if k != key]
    used[kind] = ([key] + lst)[:LAST_USED]
    return out


def last_used(data: dict, kind: str) -> list:
    return list((data.get("last_used") or {}).get(kind) or [])


# Licences as a short badge on a picture: the pack's own licence, CC0, royalty free, the user's own, or "?".
_BADGES = (("fresing", "FAL"), ("fal", "FAL"), ("cc0", "CC0"), ("public domain", "CC0"), ("royalty", "RF"),
           ("rf", "RF"), ("cc-by", "CC BY"), ("cc by", "CC BY"), ("gpl", "GPL"))   # GPL: the app's own code looks


def licence_badge(licence: str) -> str:
    """FAL (the Fresing assets pack's licence), CC0, RF (royalty free), CC BY, GPL (the app's own code looks), own (the
    user's own item) or ?."""
    t = (licence or "").strip().lower()
    if not t or t == UNKNOWN:
        return "?"
    if t == OWN:
        return "own"
    for word, badge in _BADGES:
        if t == word or t.startswith(word):
            return badge
    return "?"


def travel_text(pass_on) -> str:
    """May the item travel in a project, a 3D page, a Viewer file: yes / no / ask (the licence does not say)."""
    if pass_on is True or pass_on == "yes":
        return "yes"
    if pass_on is False or pass_on == "no":
        return "no"
    return "ask"


# The scale check (study 0258): plausible largest sizes in metres per tag; a prop outside its range by more than
# ``SCALE_SLACK`` is named – "This looks 100 × too big – make it 1:1?" – and never scaled silently.
PLAUSIBLE = {
    "pallet": (0.8, 1.5), "door": (1.8, 3.0), "person": (1.4, 2.1), "man": (1.4, 2.1), "woman": (1.4, 2.1),
    "people": (1.4, 2.1), "car": (3.0, 6.0), "van": (4.5, 7.5), "truck": (6.0, 20.0), "lorry": (6.0, 20.0),
    "forklift": (2.0, 5.0), "container": (5.5, 13.0), "ibc": (1.0, 1.4), "drum": (0.55, 1.0), "barrel": (0.5, 1.0),
    "chair": (0.7, 1.3), "table": (0.6, 3.0), "desk": (1.0, 2.5), "bench": (1.0, 4.0), "bottle": (0.2, 1.8),
    "barrier": (1.0, 3.0), "fence": (1.0, 4.0), "trolley": (0.6, 1.8), "cabinet": (0.5, 2.5), "rack": (1.0, 6.0),
    "box": (0.1, 1.5), "crate": (0.3, 2.5), "cone": (0.3, 1.0), "plant": (0.2, 3.0), "tree": (2.0, 40.0),
    "bollard": (0.3, 1.5), "ladder": (1.0, 6.0), "bicycle": (1.5, 2.0), "helmet": (0.2, 0.4),
}
SCALE_SLACK = 2.5                     # a little off is a big or small one of its kind, not a wrong unit
UNITS = (1000.0, 100.0, 39.37, 10.0, 3.281, 0.001, 0.01, 0.0254, 0.1, 0.3048)   # mm, cm, inch, dm, foot – and back


def _words(text: str) -> list:
    out, w = [], ""
    for ch in (text or "").lower():
        if ch.isalnum():
            w += ch
        elif w:
            out.append(w)
            w = ""
    if w:
        out.append(w)
    return out


def plausible(name: str, tags=()) -> tuple | None:
    """(tag, (low, high)) of the first known tag among the tags, else among the name's words; None when unknown."""
    for t in list(tags or ()) + [name]:
        for w in _words(t if isinstance(t, str) else ""):
            for cand in (w, w[:-1] if w.endswith("s") else w):
                if cand in PLAUSIBLE:
                    return cand, PLAUSIBLE[cand]
    return None


def scale_check(name: str, tags, size_m) -> tuple:
    """(factor, text) for a placed prop: ``factor`` = how many times too big (> 1) or too small (< 1) it looks, the
    text the plain line; (1.0, "") when it looks right or nothing is known about its size."""
    if not size_m:
        return 1.0, ""
    try:
        big = max(abs(float(x)) for x in size_m)
    except (TypeError, ValueError):
        return 1.0, ""
    known = plausible(name, tags)
    if known is None or big <= 0:
        return 1.0, ""
    tag, (lo, hi) = known
    if lo / SCALE_SLACK <= big <= hi * SCALE_SLACK:
        return 1.0, ""
    mid = (lo * hi) ** 0.5
    factor = next((u for u in UNITS if lo <= big / u <= hi), big / mid)
    if factor >= 1:
        n = f"{factor:.0f}" if factor >= 10 else f"{factor:.1f}".rstrip("0").rstrip(".")
        text = f"This looks {n} × too big for a {tag} – make it 1:1?"
    else:
        inv = 1.0 / factor
        n = f"{inv:.0f}" if inv >= 10 else f"{inv:.1f}".rstrip("0").rstrip(".")
        text = f"This looks {n} × too small for a {tag} – make it 1:1?"
    return factor, text


# Download of one asset file (a helper thread, never Blender's): to a temp file beside the target, size and sha256
# checked against the listing, then moved into place – a half download never shows as "on this PC".
MAX_DOWNLOAD = 4 << 30


def fetch(url: str, dest: str, size: int = 0, sha256: str = "", version: str = "", opener=None,
          progress=None, cancel=None, timeout: float = TIMEOUT, md5: str = "") -> str:
    """Download ``url`` to ``dest``. ``progress(done, total)`` is called now and then; ``cancel()`` True stops it.
    ``md5``: checked like ``sha256`` (task 0509: Poly Haven names an MD5 per file).
    Raises OSError with a plain sentence (no answer, wrong size, the file differs from the listing)."""
    opener = opener or urllib.request.urlopen
    want = (sha256 or "").lower().removeprefix("sha256:")
    os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
    tmp = f"{dest}.{os.getpid()}.part"
    h = hashlib.sha256()
    h5 = hashlib.md5() if md5 else None
    got = 0
    try:
        req = urllib.request.Request(url, headers={"User-Agent": user_agent(version)})
        try:
            resp = opener(req, timeout=timeout)                   # noqa: S310 - a library's own file
        except urllib.error.HTTPError as exc:
            raise OSError(f"The library answered with an error ({exc.code}) – try again later.") from None
        except (urllib.error.URLError, OSError, TimeoutError) as exc:
            raise OSError(f"No answer from the library ({getattr(exc, 'reason', exc)}) – check the internet "
                          "connection.") from None
        with resp, open(tmp, "wb") as fh:
            total = size or int(getattr(resp, "headers", {}).get("Content-Length", 0) or 0)
            while True:
                if cancel is not None and cancel():
                    raise OSError("Download stopped.")
                block = resp.read(1 << 16)
                if not block:
                    break
                got += len(block)
                if got > MAX_DOWNLOAD or (size and got > size):
                    raise OSError("The library sent more than its listing says – not used.")
                h.update(block)
                if h5 is not None:
                    h5.update(block)
                fh.write(block)
                if progress is not None:
                    progress(got, total)
        if size and got != size:
            raise OSError(f"The download stopped early ({got} of {size} bytes) – try again.")
        if want and want not in ("0", "") and h.hexdigest() != want:
            raise OSError("The downloaded file differs from the library's listing – not used.")
        if h5 is not None and h5.hexdigest() != md5.lower():
            raise OSError("The downloaded file differs from what its source says it is – not used.")
        _replace(tmp, dest)
        return dest
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
