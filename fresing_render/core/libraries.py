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


def probe(url: str, version: str, timeout: float = TIMEOUT, opener=None) -> Probe:
    """Read a library's meta file (and its index for the count) – run in a helper thread, never in Blender's.

    Raises ValueError (a bad address), NotALibrary, or OSError with a plain message (no answer, refused)."""
    opener = opener or urllib.request.urlopen
    url = normalise(url)[0]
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
    return {"format": FORMAT, "libraries": [], "made": [], "made_urls": {}}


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
