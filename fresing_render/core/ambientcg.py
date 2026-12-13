"""ambientCG inside the asset picker – the plain rules, no Blender (task 0510; study 0286 pick ambientcg).

ambientCG (ambientcg.com) gives its materials and 360° photos (HDRIs) away under CC0 1.0 (docs.ambientcg.com/license,
read 10 Dec 2026: copy, change, share, also commercially, no permission, credit appreciated not required). Its open API
v3 (``ambientcg.com/api/v3/assets``, GET only, docs.ambientcg.com/api/v3) has no terms and needs no key. **The site is
run and filled by one person** and says its API may be less stable than an enterprise's – so everything here is gentle:

* **The list of a kind is fetched whole at most once a day** (``MAX_AGE``), in pages of 500, one request at a time with
  a pause between (``PAGE_PAUSE``), only the few fields a tile needs (``LIST_FIELDS``), kept on this PC
  (``write_cache`` / ``read_cache``, the same cache root as the libraries by address) and **searched on this PC** – no
  search word is ever sent. Only while the Assets window is open on that kind.
* **After a failure nothing is asked again for a while** (``backoff``: 10 min, doubling to 6 h) – no retry storm.
* **Pictures only for the tiles drawn** (``thumb_url``), each once, kept for good.
* **Files only on Use / Keep…**: one request names the item's downloads (``downloads_url``, one id), ``plan`` picks the
  zip (a material as JPG at 2K, a photo at the resolution picked, default 2K) and ``extract`` takes out only what is
  used (the colour, roughness, metal, ambient-occlusion and height pictures; the .exr / .hdr of a photo).
* Every request names our program (``USER_AGENT`` = ``libraries.user_agent``), asks only ambientCG's own hosts
  (``safe_url``; a redirect that ends elsewhere is refused, ``checked``), one at a time, with time-outs.
* Never a request with Blender's online access off, or when the organisation's set-up switched the online sources off
  (``libraries.source_allowed("ambientcg", …)``) – the Blender side asks both first.
* A server that is down or slow gives ONE plain line (``OFFLINE``); what is on this PC still works.

The interface says where an item comes from ("from ambientCG") and offers their credit line (``credit_line``) – optional.
Tested without the network in ``tests/test_ambientcg.py`` (recorded answers in ``tests/data/ambientcg/``).
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
import zipfile

from . import libraries as LB
from . import polyhaven as PH          # the cache file, the day's age and the slug check are the same rules
from . import texture_maps as TM

KEY = "ambientcg"
LABEL = "ambientCG"
API = "https://ambientcg.com/api/v3"
SITE = "https://ambientcg.com/a/"
LICENCE = "CC0-1.0"
LICENCE_URL = "https://creativecommons.org/publicdomain/zero/1.0/"
HOSTS = ("ambientcg.com", "acg-media.struffelproductions.com", "acg-download.struffelproductions.com")
TYPES = {"hdri": "hdri", "material": "material"}            # our kind -> their type
FOLDERS = {"hdri": "hdris", "material": "textures"}
RESOLUTIONS = ("1k", "2k", "4k", "8k")                       # for a 360° photo (their 12K / 16K are never offered)
DEFAULT_RES = "2k"
TEXTURE_RES = "2k"
PAGE = 500                                                    # their limit; 2,062 materials = 5 requests, 440 photos = 1
MAX_PAGES = 12
PAGE_PAUSE = 1.0                                              # seconds between two pages of one list
MAX_AGE = PH.MAX_AGE
MAX_PAGE_BYTES = 8 * 1024 * 1024
MAX_FILES = 512 * 1024
MAX_THUMB = 2 * 1024 * 1024
MAX_ZIP_MEMBERS = 400
MAX_UNPACKED = 1 << 30
TIMEOUT = 15.0
CACHE_NAME = "ambientcg"
FROM = "from ambientCG"
OFFLINE = "ambientCG cannot be reached right now – what is on this PC still works."
LIST_FIELDS = "type,title,tags,shortDescription,releaseDate"
USED_MAPS = ("colour", "rough", "metal", "ao", "height")      # the maps the material uses (a normal map needs UVs)
BACKOFF_FIRST = 600.0
BACKOFF_MAX = 6 * 3600.0


def user_agent(version: str) -> str:
    return LB.user_agent(version)


def host_ok(url) -> bool:
    try:
        p = urllib.parse.urlsplit(url)
    except (ValueError, TypeError, AttributeError):
        return False
    return p.scheme == "https" and (p.hostname or "") in HOSTS and not p.username and not p.password


def safe_url(url) -> bool:
    """Only https addresses of ambientCG's own hosts are ever asked (a listing could name anything)."""
    return isinstance(url, str) and host_ok(url)


safe_id = PH.safe_id


def list_url(kind: str, offset: int = 0) -> str:
    q = f"type={TYPES[kind]}&sort=downloads&limit={PAGE}&offset={int(offset)}&include={LIST_FIELDS}"
    return f"{API}/assets?{q}"


def downloads_url(asset_id: str) -> str:
    return f"{API}/assets?id={urllib.parse.quote(asset_id, safe='')}&include=downloads"


def page_url(asset_id: str) -> str:
    return SITE + urllib.parse.quote(asset_id, safe="")


def thumb_url(asset_id: str) -> str:
    """A 256 px PNG of the item (their thumbnail address, the one the API's ``thumbnails`` field lists)."""
    return ("https://acg-media.struffelproductions.com/file/ambientCG-Web/media/thumbnail/256-PNG/"
            f"{urllib.parse.quote(asset_id, safe='')}.png")


def credit_line(name: str) -> str:
    """Their suggested credit (docs.ambientcg.com/license) – never required, offered in the guide."""
    return f"Created using {name} from ambientCG.com, licensed under the Creative Commons CC0 1.0 Universal License."


# ------------------------------------------------------------------------------------------------ requests


def checked(opener=None):
    """An opener that refuses an answer whose final address (after redirects: the download goes through ``/get``)
    is not one of ambientCG's own hosts."""
    inner = opener or urllib.request.urlopen

    def open_(req, timeout=TIMEOUT):
        resp = inner(req, timeout=timeout)
        final = getattr(resp, "geturl", None)
        if callable(final) and not host_ok(final()):
            resp.close()
            raise OSError("ambientCG sent the download to another site – not used.")
        return resp
    return open_


def get(url: str, version: str, limit: int, opener=None, timeout: float = TIMEOUT) -> bytes:
    """One GET with our name on it. OSError with a plain sentence when it fails."""
    if not safe_url(url):
        raise ValueError(f"Not an ambientCG address: {url}")
    req = urllib.request.Request(url, headers={"User-Agent": user_agent(version), "Accept": "application/json"})
    try:
        with checked(opener)(req, timeout=timeout) as resp:      # noqa: S310 - ambientCG's own hosts only (safe_url)
            data = resp.read(limit + 1)
    except urllib.error.HTTPError as exc:
        raise OSError(f"ambientCG answered with an error ({exc.code}) – try again later.") from None
    except (urllib.error.URLError, OSError, TimeoutError) as exc:
        raise OSError(f"ambientCG: no answer ({getattr(exc, 'reason', exc)}) – check the internet connection.") \
            from None
    if len(data) > limit:
        raise OSError("ambientCG sent far more than expected – not used.")
    return data


def get_json(url: str, version: str, limit: int, opener=None, timeout: float = TIMEOUT):
    data = get(url, version, limit, opener, timeout)
    try:
        return json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise OSError("ambientCG's answer could not be read – try again later.") from None


# ------------------------------------------------------------------------------------------------ the list


def parse_page(data, kind: str) -> tuple:
    """One page of their /assets answer -> ([item dicts in their order], total results). Anything that is not an item of
    this kind (a wrong type, an id that is not a slug) is left out; a page that is not a list gives ([], 0)."""
    if not isinstance(data, dict) or not isinstance(data.get("assets"), list):
        return [], 0
    total = data.get("totalResults")
    total = total if isinstance(total, int) and not isinstance(total, bool) and total >= 0 else 0
    out = []
    for a in data["assets"]:
        if not isinstance(a, dict) or not safe_id(a.get("id")):
            continue
        t = a.get("type")
        if isinstance(t, str) and t != TYPES[kind]:
            continue
        aid = a["id"]
        name = PH._text(a.get("title"), 120) or aid
        tags = PH._words_of(a.get("tags"))
        out.append({"id": aid, "name": name, "description": PH._text(a.get("shortDescription")),
                    "tags": tuple(dict.fromkeys(tags)), "author": "", "size_m": None,
                    "date": PH._text(a.get("releaseDate"), 10), "downloads": 0, "files_hash": ""})
    return out, total


def fetch_list(kind: str, version: str, opener=None, pause=None) -> list:
    """The whole list of a kind: pages of ``PAGE``, one request at a time, ``PAGE_PAUSE`` seconds between them; their
    order (most downloaded first) is kept. A page that fails fails the whole fetch (the cache keeps the old list)."""
    import time
    pause = PAGE_PAUSE if pause is None else pause
    items, seen, offset = [], set(), 0
    for page in range(MAX_PAGES):
        if page and pause:
            time.sleep(pause)
        got, total = parse_page(get_json(list_url(kind, offset), version, MAX_PAGE_BYTES, opener), kind)
        for x in got:
            if x["id"] not in seen:
                seen.add(x["id"])
                items.append(x)
        offset += PAGE
        if offset >= total or not got:
            break
    for i, x in enumerate(items):
        x["downloads"] = len(items) - i               # a rank, so a search sorts the popular first
    return items


def backoff(failures: int) -> float:
    """Seconds to wait after the ``failures``-th failure in a row: 10 min, 20, 40 … at most 6 h."""
    return min(BACKOFF_MAX, BACKOFF_FIRST * 2 ** max(0, failures - 1))


def cache_root(cachedir: str) -> str:
    """ambientCG's folder in the same cache root as the libraries by address (0506)."""
    return LB.cache_dir(API + "/", cachedir)


def list_path(root: str, kind: str) -> str:
    return os.path.join(root, f"list_{FOLDERS[kind]}.json")


read_cache = PH.read_cache
write_cache = PH.write_cache
stale = PH.stale


# ------------------------------------------------------------------------------------------------ files


def _attr(a: str):
    """"2K-JPG" -> (2, "jpg"); "4K" -> (4, ""); anything else -> None."""
    if not isinstance(a, str):
        return None
    head, _, fmt = a.lower().partition("-")
    if not head.endswith("k") or not head[:-1].isdigit():
        return None
    return int(head[:-1]), fmt


def plan(kind: str, answer, asset_id: str, res: str = DEFAULT_RES) -> dict:
    """What to download for an item from the ``downloads_url`` answer: ``{"res", "url", "size", "path", "main"}`` – the
    zip (``path`` = its file name in the item's folder), ``main`` = the file Use reads ('' for a material: its maps make
    one). A material takes the JPG zip (the smallest), a photo the plain one, at ``res`` or the nearest smaller (then
    the nearest larger) resolution. ValueError in plain words when the answer names nothing usable."""
    assets = answer.get("assets") if isinstance(answer, dict) else None
    entry = next((a for a in assets or () if isinstance(a, dict) and a.get("id") == asset_id), None)
    dl = entry.get("downloads") if isinstance(entry, dict) else None
    want = int(res[:-1]) if isinstance(res, str) and res[:-1].isdigit() else 2
    cands = []
    for d in dl if isinstance(dl, list) else ():
        if not isinstance(d, dict) or d.get("extension") != "zip" or not safe_url(d.get("url")):
            continue
        a = _attr(d.get("attributes"))
        size = d.get("size")
        if a is None or not isinstance(size, int) or isinstance(size, bool) or size <= 0:
            continue
        ok = (a[1] == "jpg") if kind == "material" else (a[1] == "")
        if ok and a[0] in (1, 2, 4, 8):
            cands.append((a[0], d["url"], size))
    if not cands:
        raise ValueError("ambientCG names no download for this " + ("texture." if kind == "material" else "photo."))
    cands.sort(key=lambda c: (c[0] > want, -c[0] if c[0] <= want else c[0]))      # smaller-or-equal first, nearest
    k, url, size = cands[0]
    name = f"{asset_id}_{k}K{'-JPG' if kind == 'material' else ''}.zip"
    return {"res": f"{k}k", "url": url, "size": size, "path": name, "main": ""}


def _member_name(info) -> str:
    n = info.filename.replace("\\", "/")
    base = n.rsplit("/", 1)[-1]
    ok = base and not info.is_dir() and all(c.isascii() and (c.isalnum() or c in "_-. ") for c in base)
    return base if ok and not base.startswith(".") else ""


def extract(zip_path: str, folder: str, kind: str) -> dict:
    """Take what is used out of a downloaded zip into ``folder`` (never a path the zip names, never more than
    ``MAX_UNPACKED``): a material's maps (``USED_MAPS``, one file per map at the largest resolution inside), a photo's
    .exr (else .hdr). Returns ``{"main": file name or "", "files": [names], "bytes": n}``; ValueError in plain words."""
    try:
        zf = zipfile.ZipFile(zip_path)
    except (zipfile.BadZipFile, OSError):
        raise ValueError("ambientCG's download is not a zip file – not used.") from None
    with zf:
        infos = zf.infolist()
        if len(infos) > MAX_ZIP_MEMBERS or sum(i.file_size for i in infos) > MAX_UNPACKED:
            raise ValueError("ambientCG's download holds far more than expected – not used.")
        names = {n: i for i in infos for n in [_member_name(i)] if n}
        if kind == "hdri":
            pick = [n for n in names if n.lower().endswith(".exr") and "preview" not in n.lower()] or \
                [n for n in names if n.lower().endswith(".hdr") and "preview" not in n.lower()]
            if not pick:
                raise ValueError("ambientCG's download holds no .exr / .hdr picture.")
            pick = sorted(pick)[:1]
        else:
            maps = TM.recognise([n for n in names if "preview" not in n.lower()])
            pick = [maps[r] for r in USED_MAPS if r in maps]
            if "colour" not in maps:
                raise ValueError("ambientCG's download holds no colour picture.")
        os.makedirs(folder, exist_ok=True)
        total = 0
        for n in pick:
            tmp = os.path.join(folder, f".{n}.{os.getpid()}.tmp")
            with zf.open(names[n]) as src, open(tmp, "wb") as dst:
                got = 0
                while True:
                    block = src.read(1 << 16)
                    if not block:
                        break
                    got += len(block)
                    if got > names[n].file_size + 1:
                        raise ValueError("ambientCG's download is not what its zip says – not used.")
                    dst.write(block)
            LB._replace(tmp, os.path.join(folder, n))
            total += got
    return {"main": pick[0] if kind == "hdri" else "", "files": list(pick), "bytes": total}


def item_folder(root: str, kind: str, asset_id: str, res: str) -> str:
    """Where an item's files lie: ``<root>/<hdris|textures>/<id>_<res>``."""
    if not safe_id(asset_id):
        raise ValueError("not an ambientCG id")
    return os.path.join(root, FOLDERS[kind], f"{asset_id}_{res}")


def sidecar(entry: dict, kind: str, app: str = "") -> dict:
    """``asset.json`` / ``fr_lib`` of an ambientCG item: source ambientcg, CC0 (may travel), the short link."""
    return LB.sidecar(entry["name"], kind, KEY, source_id=entry["id"], source_url=page_url(entry["id"]),
                      licence=LICENCE, licence_url=LICENCE_URL, pass_on=True, author=LABEL, size_m=None, app=app)
