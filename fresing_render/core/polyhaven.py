"""Poly Haven inside the asset picker – the plain rules, no Blender (task 0509; study 0286 pick polyhaven).

Poly Haven (polyhaven.com) gives skies (360° photos), textures and models away under CC0. Its public API
(``api.polyhaven.com``, terms ``github.com/Poly-Haven/Public-API/blob/master/ToS.md``, read 8 Dec 2026 at commit a923789)
is free for any use, with no key; **every request names our program** (``USER_AGENT``: ToS 2.4), the interface says
where the items come from (the Source "Poly Haven", "from Poly Haven" on the picked item: ToS 2.5) and never hints that
Poly Haven made or endorses the app.

How the app uses it, gently (ToS 2.6):

* **The list of a kind is fetched whole, at most once a day** (``list_url``, ``MAX_AGE``) and kept in the cache
  (``write_cache`` / ``read_cache``) in the same cache root as the libraries by address (0506); only while the Assets
  window is open on that kind. **Searching happens on this PC** – no search word is ever sent (``AP.filter_items``).
* **Pictures only for the tiles drawn** (``thumb_url``), each once, kept in the cache.
* **Files only on Use / Download**: ``files_url`` names them; ``plan`` picks what to fetch – a 360° photo as .exr at the
  resolution picked (1k / 2k / 4k, default ``DEFAULT_RES``), a texture's maps as .jpg (the height as .png), a model's
  .blend with the pictures it uses. Each file is checked against its MD5.
* Never a request with Blender's online access off, or when the organisation's set-up switched the online sources off
  (``libraries.source_allowed("polyhaven", …)``) – the Blender side asks both first.

Tested without the network in ``tests/test_polyhaven.py`` (recorded answers in ``tests/data/polyhaven/``).
"""

from __future__ import annotations

import json
import os
import posixpath
import time
import urllib.error
import urllib.parse
import urllib.request

from . import libraries as LB

KEY = "polyhaven"
LABEL = "Poly Haven"                                # exactly so (their terms, ToS 2.5)
API = "https://api.polyhaven.com"
SITE = "https://polyhaven.com/a/"
LICENCE = "CC0-1.0"
LICENCE_URL = "https://creativecommons.org/publicdomain/zero/1.0/"
HOSTS = ("api.polyhaven.com", "dl.polyhaven.org", "cdn.polyhaven.com")   # the only hosts ever asked
TYPES = {"hdri": "hdris", "material": "textures", "prop": "models"}     # our kind -> their type
TYPE_NUMBER = {"hdri": 0, "material": 1, "prop": 2}
RESOLUTIONS = ("1k", "2k", "4k")
DEFAULT_RES = "2k"
TEXTURE_RES = "2k"                                  # a texture's maps: 2k (the pack's own pictures are 2k too)
MODEL_RES = "1k"                                    # a model's pictures: 1k (a prop beside a machine)
MAX_AGE = 24 * 3600                                 # a kind's list is fetched again after a day
MAX_LIST = 32 * 1024 * 1024
MAX_FILES = 2 * 1024 * 1024
MAX_THUMB = 2 * 1024 * 1024
TIMEOUT = 15.0
CACHE_NAME = "polyhaven"
FROM = "from Poly Haven"
OFFLINE = "Poly Haven: not reachable now – what is on this PC can still be used."

# a texture's maps as Poly Haven names them in /files -> the map in core/texture_maps.py, and the format taken
TEXTURE_MAPS = (("diffuse", "colour", "jpg"), ("rough", "rough", "jpg"), ("displacement", "height", "png"),
                ("metal", "metal", "jpg"), ("ao", "ao", "jpg"))


def user_agent(version: str) -> str:
    """The name on every request (ToS 2.4): the same as the libraries by address send."""
    return LB.user_agent(version)


def safe_url(url) -> bool:
    """Only https addresses of Poly Haven's own hosts are ever asked (a listing could name anything)."""
    if not isinstance(url, str):
        return False
    try:
        p = urllib.parse.urlsplit(url)
    except ValueError:
        return False
    return p.scheme == "https" and (p.hostname or "") in HOSTS and not p.username and not p.password


def list_url(kind: str) -> str:
    return f"{API}/assets?type={TYPES[kind]}"


def files_url(asset_id: str) -> str:
    return f"{API}/files/{urllib.parse.quote(asset_id, safe='')}"


def page_url(asset_id: str) -> str:
    return SITE + urllib.parse.quote(asset_id, safe="")


def thumb_url(asset_id: str) -> str:
    """A 256 px PNG of the item (their thumbnail address, without the WebP format a Blender preview may not read)."""
    return f"https://cdn.polyhaven.com/asset_img/thumbs/{urllib.parse.quote(asset_id, safe='')}.png?width=256&height=256"


def safe_id(asset_id) -> bool:
    """Their ids are slugs ("aerial_asphalt_01"); anything else is never used in a path or an address."""
    return isinstance(asset_id, str) and 0 < len(asset_id) <= 120 and all(
        c.isascii() and (c.isalnum() or c in "_-.") for c in asset_id) and not asset_id.startswith(".")


# ------------------------------------------------------------------------------------------------ requests


def get(url: str, version: str, limit: int, opener=None, timeout: float = TIMEOUT) -> bytes:
    """One GET with our name on it. OSError with a plain sentence when it fails."""
    if not safe_url(url):
        raise ValueError(f"Not a Poly Haven address: {url}")
    opener = opener or urllib.request.urlopen
    req = urllib.request.Request(url, headers={"User-Agent": user_agent(version), "Accept": "application/json"})
    try:
        with opener(req, timeout=timeout) as resp:          # noqa: S310 - Poly Haven's own hosts only (safe_url)
            data = resp.read(limit + 1)
    except urllib.error.HTTPError as exc:
        raise OSError(f"Poly Haven answered with an error ({exc.code}) – try again later.") from None
    except (urllib.error.URLError, OSError, TimeoutError) as exc:
        raise OSError(f"Poly Haven: no answer ({getattr(exc, 'reason', exc)}) – check the internet connection.") \
            from None
    if len(data) > limit:
        raise OSError("Poly Haven sent far more than expected – not used.")
    return data


def get_json(url: str, version: str, limit: int, opener=None, timeout: float = TIMEOUT):
    data = get(url, version, limit, opener, timeout)
    try:
        return json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise OSError("Poly Haven's answer could not be read – try again later.") from None


# ------------------------------------------------------------------------------------------------ the list


def _text(v, limit: int = 300) -> str:
    return " ".join(v.split())[:limit] if isinstance(v, str) else ""


def _words_of(v) -> list:
    return [_text(x, 60) for x in v if isinstance(x, str) and x.strip()][:30] if isinstance(v, list) else []


def parse_list(data, kind: str) -> list:
    """Their /assets answer -> [dict] (id, name, description, tags, author, size_m, date, downloads), sorted by how
    often each was downloaded. Anything that is not an item (a wrong type, an id that is not a slug) is left out."""
    if not isinstance(data, dict):
        return []
    want = TYPE_NUMBER[kind]
    out = []
    for aid, a in data.items():
        if not safe_id(aid) or not isinstance(a, dict):
            continue
        t = a.get("type")
        if isinstance(t, int) and not isinstance(t, bool) and t != want:
            continue
        name = _text(a.get("name"), 120) or aid.replace("_", " ")
        authors = a.get("authors")
        author = ", ".join(_text(k, 80) for k in authors if isinstance(k, str))[:200] \
            if isinstance(authors, dict) else ""
        tags = _words_of(a.get("tags")) + _words_of(a.get("categories"))
        cat = _text(a.get("category"), 200)
        if cat:
            tags += [w.strip() for w in cat.split("/") if w.strip()]
        size = None
        dims = a.get("dimensions")
        if isinstance(dims, list) and len(dims) >= 2 and all(
                isinstance(x, (int, float)) and not isinstance(x, bool) and 0 < x < 1e7 for x in dims[:3]):
            size = tuple(round(float(x) / 1000.0, 4) for x in dims[:3])      # mm -> m
        n = a.get("download_count")
        out.append({"id": aid, "name": name, "description": _text(a.get("description")), "tags": tuple(dict.fromkeys(tags)),
                    "author": author, "size_m": size,
                    "date": a.get("date_published") if isinstance(a.get("date_published"), int) else 0,
                    "downloads": n if isinstance(n, int) and not isinstance(n, bool) else 0,
                    "files_hash": _text(a.get("files_hash"), 64)})
    out.sort(key=lambda x: (-x["downloads"], x["name"].casefold()))
    return out


def cache_root(cachedir: str) -> str:
    """Poly Haven's folder in the same cache root as the libraries by address (0506): ``<cachedir>/remote-assets/
    <16 hex of its address>``, so "On this PC" means the same everywhere."""
    return LB.cache_dir(API + "/", cachedir)


def list_path(root: str, kind: str) -> str:
    return os.path.join(root, f"list_{TYPES[kind]}.json")


def read_cache(path: str):
    """(fetched time, [items]) of a cached list, or (0, None) when there is none or it is not one."""
    try:
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
        if isinstance(d, dict) and isinstance(d.get("items"), list) and isinstance(d.get("fetched"), (int, float)):
            items = []
            for x in d["items"]:
                if isinstance(x, dict) and safe_id(x.get("id")):
                    x["tags"] = tuple(x.get("tags") or ())
                    x["size_m"] = tuple(x["size_m"]) if isinstance(x.get("size_m"), list) else None
                    items.append(x)
            return float(d["fetched"]), items
    except (OSError, ValueError, RecursionError, TypeError, AttributeError):
        pass
    return 0.0, None


def write_cache(path: str, items: list, fetched: float | None = None) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump({"fetched": time.time() if fetched is None else fetched,
                   "items": [dict(x, tags=list(x["tags"]), size_m=list(x["size_m"]) if x["size_m"] else None)
                             for x in items]}, fh)
    LB._replace(tmp, path)


def stale(fetched: float, now: float | None = None) -> bool:
    now = time.time() if now is None else now
    return not fetched or now - fetched >= MAX_AGE or fetched > now + 3600


def fetch_list(kind: str, version: str, opener=None) -> list:
    return parse_list(get_json(list_url(kind), version, MAX_LIST, opener), kind)


# ------------------------------------------------------------------------------------------------ files


def _file(v) -> dict | None:
    """One file of their /files answer -> {"url", "size", "md5"} (None when it is not one, or not on their hosts)."""
    if not isinstance(v, dict) or not safe_url(v.get("url")):
        return None
    size = v.get("size")
    md5 = v.get("md5")
    return {"url": v["url"], "size": size if isinstance(size, int) and not isinstance(size, bool) and size > 0 else 0,
            "md5": md5.lower() if isinstance(md5, str) and len(md5) == 32 else ""}


def _name_of(url: str) -> str:
    n = posixpath.basename(urllib.parse.urlsplit(url).path)
    return n if n and all(c.isascii() and (c.isalnum() or c in "_-.") for c in n) and not n.startswith(".") else ""


def _by_res(tree, res: str):
    """The entry of ``res`` in a {res: …} tree, else the nearest smaller one, else the nearest larger one."""
    if not isinstance(tree, dict):
        return None, ""
    order = [res] + [r for r in reversed(RESOLUTIONS) if r < res] + [r for r in RESOLUTIONS if r > res] + \
        sorted(k for k in tree if isinstance(k, str) and k not in RESOLUTIONS)
    for r in order:
        if isinstance(tree.get(r), dict):
            return tree[r], r
    return None, ""


def _lower_keys(d) -> dict:
    return {k.lower(): v for k, v in d.items() if isinstance(k, str)} if isinstance(d, dict) else {}


def plan(kind: str, files, res: str = DEFAULT_RES) -> dict:
    """What to download for an item: ``{"res", "files": [{"url", "size", "md5", "path"}], "main"}`` – ``path`` relative
    to the item's folder, ``main`` = the file Use reads ('' for a texture: its maps make a material). ValueError in
    plain words when their answer names nothing usable."""
    f = _lower_keys(files)
    out = []
    if kind == "hdri":
        node, got = _by_res(f.get("hdri"), res)
        fmt = _lower_keys(node)
        one = _file(fmt.get("exr")) or _file(fmt.get("hdr"))
        name = _name_of(one["url"]) if one else ""
        if not one or not name:
            raise ValueError("Poly Haven names no .exr / .hdr file for this sky.")
        out.append(dict(one, path=name))
        return {"res": got, "files": out, "main": name}
    if kind == "material":
        got = ""
        for theirs, _role, fmt in TEXTURE_MAPS:
            node, r = _by_res(f.get(theirs), TEXTURE_RES)
            fm = _lower_keys(node)
            one = _file(fm.get(fmt)) or _file(fm.get("jpg")) or _file(fm.get("png"))
            name = _name_of(one["url"]) if one else ""
            if one and name:
                out.append(dict(one, path=name))
                got = got or r
        if not any(_role_of_name(x["path"]) == "colour" for x in out):
            raise ValueError("Poly Haven names no colour picture for this texture.")
        return {"res": got, "files": out, "main": ""}
    if kind == "prop":
        node, got = _by_res(f.get("blend"), MODEL_RES)
        blend = _lower_keys(node).get("blend")
        one = _file(blend)
        name = _name_of(one["url"]) if one else ""
        if not one or not name.endswith(".blend"):
            raise ValueError("Poly Haven names no Blender file for this model.")
        out.append(dict(one, path=name))
        inc = blend.get("include") if isinstance(blend, dict) else None
        for rel, v in (inc.items() if isinstance(inc, dict) else ()):
            parts = [p for p in str(rel).replace("\\", "/").split("/") if p]
            one = _file(v)
            if one and parts and all(p not in (".", "..") and _name_of("https://x/" + p) for p in parts):
                out.append(dict(one, path="/".join(parts)))
        return {"res": got, "files": out, "main": name}
    raise ValueError(f"no kind {kind!r}")


def _role_of_name(name: str) -> str:
    from . import texture_maps
    return texture_maps.role_of(name)


def item_folder(root: str, kind: str, asset_id: str, res: str) -> str:
    """Where an item's files lie: ``<root>/<type>/<id>_<res>`` (a sky in two resolutions = two folders)."""
    if not safe_id(asset_id):
        raise ValueError("not a Poly Haven id")
    return os.path.join(root, TYPES[kind], f"{asset_id}_{res}")


def plan_on_pc(folder: str, p: dict) -> bool:
    """Every file of a plan is in ``folder`` at its size (a half download is never "on this PC")."""
    for f in p["files"]:
        path = os.path.join(folder, *f["path"].split("/"))
        try:
            if not os.path.isfile(path) or (f["size"] and os.path.getsize(path) != f["size"]):
                return False
        except OSError:
            return False
    return True


def sidecar(entry: dict, kind: str, app: str = "") -> dict:
    """``asset.json`` / ``fr_lib`` of a Poly Haven item: source polyhaven, CC0 (may travel), their page."""
    return LB.sidecar(entry["name"], kind, KEY, source_id=entry["id"], source_url=page_url(entry["id"]),
                      licence=LICENCE, licence_url=LICENCE_URL, pass_on=True, author=entry.get("author", ""),
                      size_m=entry.get("size_m"), app=app)
