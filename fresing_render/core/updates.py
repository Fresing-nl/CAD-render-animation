"""Updates without Blender: versions, the update listing, the changelog, downloads – from GitHub, a folder or a server.

How updates reach a PC (task 0020):
* GitHub publishes every new version on ``main`` as a release (``.github/workflows/tests.yml``,
  job "Publish the release"). Each release carries the installer zip, the extension zip,
  ``index.json`` (Blender's standard extension listing) and ``changelog.json`` (what changed in
  every version, from ``CHANGELOG.md``).
* ``https://github.com/<repo>/releases/latest/download/index.json`` always points at the newest
  release, so the app only needs that one address.
* ``index.json`` names the zip relative to itself (``./fresing_render-<version>.zip``, task 0790): the same files work
  from a folder, a network share or a server of one's own (``package_url``).
* The app reads it at start-up (``blender/updates.py``), downloads the extension zip when the
  user presses Update and checks it against the size and SHA-256 in ``index.json``; then
  ``update_helper.py`` installs it while Blender is closed and starts the app again.

Everything here is plain Python so it can be tested without Blender.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from .repo import REPO, is_ours   # task 0384: one place for the address
DEFAULT_INDEX_URL = f"https://github.com/{REPO}/releases/latest/download/index.json"
RELEASES_PAGE = f"https://github.com/{REPO}/releases"
INDEX_NAME = "index.json"
CHANGELOG_NAME = "changelog.json"
PKG_ID = "fresing_render"
URL_ENV = "FRESING_UPDATE_URL"           # tests (and special cases): another update address
URL_FILE = "fresing_update.json"         # in Blender's config folder: {"url": ...} written by Install.bat -UpdateUrl
TIMEOUT = 20                             # seconds per network call
SELF_UPDATING_SINCE = "0.2.16"           # the first version with Update now (older ones need the installer once)
# Row 16 of 0483 B7; task 0520 (P8): the button "Allow online access" in Fresing Settings > Updates.
ONLINE_OFF = ("Blender's online access is off. Allow online access in Fresing Settings > Updates (one button), "
              "then check again.")
# task 0944: an address somebody set is never replaced by GitHub
ADDRESS_UNREADABLE = ("the update address set for this PC cannot be read (" + URL_FILE + " in the app's config folder), "
                      "so nothing was asked. Run Install.bat -UpdateUrl again, or tell whoever looks after this PC")


# ---------------------------------------------------------------------------
# versions
# ---------------------------------------------------------------------------

_VERSION_RE = re.compile(r"^\s*v?(\d+(?:\.\d+)*)(?:[-+]?([0-9A-Za-z.\-]+))?\s*$")


def parse_version(text: str) -> tuple:
    """'0.2.14' -> ((0, 2, 14), 1, ''); a pre-release ('0.2.14-rc.1') sorts before its release.

    Unreadable text sorts below every real version."""
    m = _VERSION_RE.match(str(text or ""))
    if not m:
        return ((), 0, "")
    nums = tuple(int(p) for p in m.group(1).split("."))
    while len(nums) > 1 and nums[-1] == 0:           # 0.3 == 0.3.0
        nums = nums[:-1]
    pre = m.group(2) or ""
    return (nums, 0 if pre else 1, pre)


def is_newer(candidate: str, installed: str) -> bool:
    return parse_version(candidate) > parse_version(installed)


def _version_tuple3(text: str) -> tuple[int, int, int]:
    nums = list(parse_version(text)[0]) + [0, 0, 0]
    return tuple(nums[:3])


# ---------------------------------------------------------------------------
# the update listing (index.json)
# ---------------------------------------------------------------------------

PLATFORM_ENV = "FRESING_UPDATE_PLATFORM"   # tests: look for another kind of computer's package


def platform_tag() -> str:
    """Blender's name for this kind of computer, as in the manifest's ``platforms``."""
    if os.environ.get(PLATFORM_ENV):
        return os.environ[PLATFORM_ENV]
    machine = platform.machine().lower()
    arch = "arm64" if machine in ("arm64", "aarch64") else "x64"
    if sys.platform == "win32":
        return f"windows-{arch}"
    if sys.platform == "darwin":
        return f"macos-{arch}"
    return f"linux-{arch}"


def archive_url(index_url: str, url: str) -> str:
    """Where a package's zip is: relative names ('./x.zip') sit next to index.json (as Blender
    reads them); full addresses are kept. A web address may end on a query ("…/index.json?key=1"): it goes along."""
    if not url.startswith("./"):
        return url
    if not index_url:                                   # an address that could not be read stays none (task 0944)
        return ""
    base, query = index_url, ""
    if not local_path(index_url):
        base, mark, query = index_url.partition("?")
        query = mark + query
    stripped = base.rstrip("/\\")
    if stripped.lower().endswith(INDEX_NAME):           # Windows opens Index.json too
        base = stripped[: -len(INDEX_NAME)]
    elif not base.endswith("/"):
        base += "/"
    return base + url[2:] + query


def sibling_url(index_url: str, name: str) -> str:
    """Another file next to index.json (changelog.json)."""
    return archive_url(index_url, "./" + name)


# the address of the newest release on GitHub: it points at another release as soon as the next one is published
_LATEST_RE = re.compile(r"^(https?://github\.com/[^/]+/[^/]+/releases/)latest/download/", re.I)


def on_github(url: str) -> bool:
    return bool(re.match(r"^https?://(www\.)?github\.com/", url or "", re.I))


def package_url(index_url: str, url: str, version: str) -> str:
    """Where to fetch the zip that the listing at ``index_url`` names ``url`` (task 0790): the place the app was told
    to look in, whatever that place is.

    * A folder or share: beside the listing, never the internet – also with the listing of a release published before
      0790, which names the zip on GitHub.
    * A server of one's own: the same, unless the listing names a zip on another server than GitHub.
    * GitHub's "latest" address: the release of that version. "latest" may point at a newer release by the time the
      user presses Update now; that one does not have this version's zip."""
    if not url.startswith("./"):
        if on_github(url) and not on_github(index_url) or (local_path(index_url) and not local_path(url)):
            return sibling_url(index_url, urllib.parse.unquote(urllib.parse.urlsplit(url).path).rsplit("/", 1)[-1])
        return url
    m = _LATEST_RE.match(index_url)
    if m and is_ours(index_url):
        return f"{m.group(1)}download/v{version}/{url[2:]}"
    return archive_url(index_url, url)


def pick_package(index: dict, *, pkg_id: str = PKG_ID, platform_name: str | None = None,
                 blender_version: tuple[int, int, int] | None = None) -> tuple[dict | None, dict | None]:
    """(newest package this PC can install, newest package of any kind).

    The second one differs when the newest version needs another Blender or another kind of
    computer: then it has to come with a new installer."""
    platform_name = platform_name or platform_tag()
    best = newest = None
    for item in (index or {}).get("data", []) or []:
        if not isinstance(item, dict) or item.get("id") != pkg_id or not item.get("version"):
            continue
        if newest is None or is_newer(item["version"], newest["version"]):
            newest = item
        plats = item.get("platforms") or []
        if plats and platform_name not in plats:
            continue
        if blender_version is not None:
            lo = item.get("blender_version_min")
            hi = item.get("blender_version_max")
            if lo and tuple(blender_version) < _version_tuple3(lo):
                continue
            if hi and tuple(blender_version) >= _version_tuple3(hi):
                continue
        if best is None or is_newer(item["version"], best["version"]):
            best = item
    return best, newest


def sha256_of(item: dict) -> str:
    """The SHA-256 written in index.json ('sha256:<hex>'), '' when there is none."""
    h = str(item.get("archive_hash") or "")
    return h.split(":", 1)[1].lower() if h.lower().startswith("sha256:") else ""


# ---------------------------------------------------------------------------
# the changelog
# ---------------------------------------------------------------------------

_HEAD_RE = re.compile(r"^##\s+(\d+(?:\.\d+)+\S*)\s*(.*)$")


def parse_changelog(md: str) -> list[dict]:
    """CHANGELOG.md -> [{"version", "date", "title", "text"}], newest first (as in the file).

    A version heading reads '## 0.2.13 – 5 Nov 2026 – rule sets …'; the 'Commit `…`.' line under it
    is left out (it is for developers)."""
    out: list[dict] = []
    cur = None
    for line in md.splitlines():
        m = _HEAD_RE.match(line)
        if m:
            parts = [p.strip() for p in re.split(r"\s+[–—-]\s+", m.group(2).strip(" –—-")) if p.strip()]
            cur = {"version": m.group(1), "date": parts[0] if parts else "",
                   "title": " – ".join(parts[1:]), "lines": []}
            out.append(cur)
            continue
        if line.startswith("## ") or line.startswith("# "):
            cur = None
            continue
        if cur is not None:
            if re.match(r"^Commits?\s+`", line.strip()):
                continue
            cur["lines"].append(line)
    for item in out:
        item["text"] = "\n".join(item.pop("lines")).strip("\n")
    return out


def changes_between(changelog: list[dict], installed: str, newest: str) -> list[dict]:
    """The versions after ``installed`` up to and including ``newest``, newest first."""
    return [c for c in changelog
            if is_newer(c.get("version", ""), installed) and not is_newer(c.get("version", ""), newest)]


def plain(text: str) -> str:
    """Markdown -> plain text for the app's labels: no **bold**, `code` or link syntax."""
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    return text


def whats_new_paragraphs(entries: list[dict]) -> list[tuple[str, list[str]]]:
    """[(heading, [paragraphs])] for the app: one heading per version, one paragraph per list item
    (its wrapped lines joined) and per block of text; section names stay short paragraphs of their own."""
    out = []
    for e in entries:
        head = f"{e.get('version', '')}" + (f" – {e['title']}" if e.get("title") else "")
        paras: list[str] = []
        kind = ""                                   # "item", "text" or "" (after a blank line)
        for raw in (e.get("text") or "").splitlines():
            line = raw.rstrip()
            if not line.strip():
                kind = ""
                continue
            if re.match(r"^\s*[-*]\s+", line):
                paras.append("• " + plain(re.sub(r"^\s*[-*]\s+", "", line)).strip())
                kind = "item"
            elif paras and kind and (raw.startswith((" ", "\t")) or kind == "text"):
                paras[-1] += " " + plain(line.strip())         # the paragraph or list item goes on
            else:
                paras.append(plain(line.strip()))
                kind = "text"
        out.append((head, paras))
    return out


# ---------------------------------------------------------------------------
# network
# ---------------------------------------------------------------------------

def user_agent(version: str) -> str:
    return f"FresingRender/{version} (update check)"


def _request(url: str, version: str):
    return urllib.request.Request(url, headers={"User-Agent": user_agent(version), "Accept": "*/*"})


def local_path(address: str, windows: bool | None = None) -> str:
    """The file behind an update address on a disk or network share, '' for a web address.

    Accepts plain paths (C:\\x\\index.json, \\\\SERVER\\share\\index.json, /srv/x/index.json) and file:
    addresses (file:///C:/x/index.json, file://SERVER/share/index.json, file:////SERVER/share/…), with
    %-escapes. urllib itself cannot open file://SERVER/… (it says "file not on local host")."""
    windows = sys.platform == "win32" if windows is None else windows
    if not address.lower().startswith("file:"):
        if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]+://", address):
            return ""                                  # http(s) and the like
        return address                                 # a plain path
    parts = urllib.parse.urlsplit(address)
    host = parts.netloc if parts.netloc.lower() not in ("", "localhost") else ""
    path = urllib.parse.unquote(parts.path)
    if windows:
        if host:
            return "\\\\" + host + path.replace("/", "\\")
        path = path.replace("/", "\\")
        if re.match(r"^\\[a-zA-Z]:", path):          # \C:\x -> C:\x
            path = path[1:]
        elif path.startswith("\\\\"):                 # file:////SERVER/share (any number of slashes) -> \\SERVER\share
            path = "\\\\" + path.lstrip("\\")
        return path
    return ("//" + host + path) if host else path


class _LocalFile:
    """A file on disk with the little of urlopen's answer that is used here."""

    def __init__(self, path: str):
        self._fh = open(path, "rb")
        self.headers = {"Content-Length": str(os.path.getsize(path))}

    def read(self, n: int = -1) -> bytes:
        return self._fh.read(n)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self._fh.close()


class OfflineError(Exception):
    """Online access is off: nothing was asked, or the download was stopped (task 0944)."""


class AddressError(Exception):
    """The update address is set, but cannot be read (``index_url_from`` gave '')."""


def _ask_first(allowed) -> None:
    """``allowed()`` – may the app go online at this moment? Asked right before every request (task 0944)."""
    if allowed is not None and not allowed():
        raise OfflineError(ONLINE_OFF)


class _AskAtRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect is a request of its own (GitHub answers with two): asked before it is followed (task 0973)."""

    def __init__(self, allowed):
        self._allowed = allowed

    def redirect_request(self, *args, **kwargs):
        _ask_first(self._allowed)
        return super().redirect_request(*args, **kwargs)


def _open(url: str, version: str, timeout: float, allowed=None):
    """The caller has asked ``allowed`` for this request; here it is asked for each redirect."""
    if not url:
        raise AddressError(ADDRESS_UNREADABLE)
    path = local_path(url)
    if path:
        try:
            return _LocalFile(path)
        except OSError as exc:
            raise urllib.error.URLError(exc) from exc
    if allowed is None:
        return urllib.request.urlopen(_request(url, version), timeout=timeout)      # noqa: S310 - update address
    return urllib.request.build_opener(_AskAtRedirect(allowed)).open(_request(url, version), timeout=timeout)


def fetch_json(url: str, version: str = "", timeout: float = TIMEOUT, allowed=None) -> dict:
    _ask_first(allowed)
    with _open(url, version, timeout, allowed) as resp:
        data = resp.read(5_000_000)
    return json.loads(data.decode("utf-8-sig"))


def describe_error(exc: BaseException) -> str:
    """A network error in plain words."""
    import socket
    import urllib.error
    if isinstance(exc, urllib.error.HTTPError):
        if exc.code == 404:
            return "no published version found at the update address (HTTP 404)"
        return f"the update server answered with an error (HTTP {exc.code})"
    if isinstance(exc, urllib.error.URLError):
        reason = exc.reason
        if isinstance(reason, OSError) and getattr(reason, "filename", None):       # a folder or share (_LocalFile)
            why = ("it is not there" if isinstance(reason, FileNotFoundError) else
                   "this PC may not read it" if isinstance(reason, PermissionError) else reason.strerror or str(reason))
            return f"could not reach {reason.filename} ({why}): check the folder or network drive"
        if isinstance(reason, (socket.timeout, TimeoutError)):
            return "no answer from the update server (time-out): check the internet connection"
        return f"could not reach the update server ({reason}): check the internet connection or firewall"
    if isinstance(exc, (socket.timeout, TimeoutError)):
        return "no answer from the update server (time-out): check the internet connection"
    if isinstance(exc, (OfflineError, AddressError)):
        return str(exc)
    if isinstance(exc, ValueError):
        return "the update listing could not be read"
    return f"{type(exc).__name__}: {exc}"


class DownloadError(Exception):
    pass


def is_gone(exc: BaseException) -> bool:
    """The file is not at its address (a folder, a share or a server)."""
    return (isinstance(exc, urllib.error.HTTPError) and exc.code in (404, 410)) or \
        isinstance(getattr(exc, "reason", None), FileNotFoundError)


def describe_download_error(exc: BaseException, info: dict, fresh: dict) -> str:
    """Why the version of ``info`` (a ``check()`` answer) could not be downloaded, in plain words (task 0790).
    ``fresh``: the update address asked once more right after the failure – it tells a newer version that took this
    one's place, a folder or server that is away, and a broken file in the folder apart."""
    version, state = info["version"], fresh.get("state")
    if state in ("error", "off"):
        return fresh.get("message") or describe_error(exc)
    if state == "needs_installer":
        return f"version {version} is not offered any more, and version {fresh['version']} needs a new installer"
    if state == "none":
        return f"the update address has nothing newer than your version {fresh.get('installed')} any more"
    if fresh.get("version") != version:
        return f"version {fresh.get('version')} has taken the place of {version}. Try again downloads {fresh.get('version')}"
    tell = "Try again later; if it stays, tell whoever looks after the update address"
    if is_gone(exc):
        return f"the file of version {version} is missing at the update address. {tell}"
    if isinstance(exc, DownloadError):
        return f"{exc}. {tell}"
    return describe_error(exc)


_OWN_RE = re.compile(r"^p(\d+)-")         # "p1234-fresing_render-0.2.16.zip": the download of process 1234


def own_name(name: str) -> str:
    """The file name this process downloads ``name`` under (task 0944): two Blenders that fetch the same version never
    write, move or delete each other's file."""
    return f"p{os.getpid()}-{name}"


def clear_downloads(folder: str, now: float | None = None) -> None:
    """Delete earlier downloads (zip, part) in ``folder`` – not those of another process that still runs, unless they
    are more than a day old (the number then belongs to some other program)."""
    from ..update_helper import pid_alive
    now = time.time() if now is None else now
    for name in os.listdir(folder):
        if not name.endswith((".zip", ".part")):
            continue
        path = os.path.join(folder, name)
        m = _OWN_RE.match(name)
        try:
            if m and int(m.group(1)) != os.getpid() and pid_alive(int(m.group(1))) and \
                    now - os.path.getmtime(path) < 86400:
                continue
            os.remove(path)
        except (OSError, OverflowError):
            pass


def download(url: str, dest: str, *, size: int = 0, sha256: str = "", version: str = "",
             progress=None, should_stop=None, timeout: float = TIMEOUT, allowed=None) -> str:
    """Download ``url`` to ``dest`` (through a part file of this process's own beside it), check size and SHA-256.

    ``progress(done_bytes, total_bytes)`` is called now and then; ``should_stop()`` returning True
    stops the download (DownloadError); ``allowed()`` returning False – before the first byte or at any later piece –
    too (OfflineError). Returns ``dest``."""
    from ..update_helper import _replace
    _ask_first(allowed)
    folder, name = os.path.split(os.path.abspath(dest))
    os.makedirs(folder, exist_ok=True)
    part = os.path.join(folder, (name if _OWN_RE.match(name) else own_name(name)) + ".part")
    digest = hashlib.sha256()
    done = 0
    try:
        with _open(url, version, timeout, allowed) as resp, open(part, "wb") as fh:
            total = size or int(resp.headers.get("Content-Length") or 0)
            while True:
                if should_stop and should_stop():
                    raise DownloadError("stopped")
                _ask_first(allowed)
                chunk = resp.read(1 << 20)
                if not chunk:
                    break
                fh.write(chunk)
                digest.update(chunk)
                done += len(chunk)
                if progress:
                    progress(done, total)
        if size and done < size:
            raise DownloadError(f"the download is incomplete ({done} of {size} bytes)")
        if size and done > size:
            raise DownloadError(f"the file is not the one the update list names ({done} bytes instead of {size})")
        if sha256 and digest.hexdigest().lower() != sha256.lower():
            raise DownloadError("the download is damaged (its checksum does not match)")
        _replace(part, dest)                      # a virus scanner may hold the fresh file for a moment
    except BaseException:
        try:
            os.remove(part)
        except OSError:
            pass
        raise
    return dest


def check(index_url: str, installed: str, blender_version: tuple[int, int, int] | None = None,
          platform_name: str | None = None, timeout: float = TIMEOUT, allowed=None) -> dict:
    """Ask the update address whether there is a newer version.

    Returns a dict with ``state``:
      "available"        a newer version this PC can install: version, url, size, sha256, date, changes
      "needs_installer"  the newer version needs a new installer (another Blender): version
      "none"             nothing newer (``version`` = newest published)
      "error"            ``message`` says why in plain words
      "off"              ``allowed()`` said no before the first request: nothing was asked
    """
    path = local_path(index_url)
    if path and os.path.isdir(path):                   # the folder's address instead of its index.json
        index_url = sibling_url(index_url, INDEX_NAME)
    res = {"index_url": index_url, "installed": installed, "release_page": release_page("", index_url)}
    try:
        index = fetch_json(index_url, installed, timeout, allowed)
    except OfflineError as exc:
        return dict(res, state="off", message=str(exc))
    except Exception as exc:  # noqa: BLE001 - any network or format problem is reported, never raised
        return dict(res, state="error", message=describe_error(exc))
    try:
        best, newest = pick_package(index, platform_name=platform_name, blender_version=blender_version)
        if newest is None:
            return dict(res, state="error", message="the update listing has no Fresing Render in it")
        if best is None or not is_newer(best["version"], installed):
            if is_newer(newest["version"], installed):
                return dict(res, state="needs_installer", version=newest["version"],
                            release_page=release_page(newest["version"], index_url))
            return dict(res, state="none", version=(best or newest)["version"])
        version = best["version"]
        offer = dict(version=version, url=package_url(index_url, str(best.get("archive_url") or ""), version),
                     size=int(best.get("archive_size") or 0), sha256=sha256_of(best),
                     release_page=release_page(version, index_url))
    except (TypeError, ValueError, AttributeError, KeyError):      # a listing with something odd in it
        return dict(res, state="error", message="the update listing could not be read")
    if not offer["sha256"]:                            # a half or wrong file could not be told from the right one
        return dict(res, state="error", message=f"the update listing has no checksum for version {version}")
    res.update(offer, state="available", changes=[], date="")
    try:
        log = fetch_json(sibling_url(index_url, CHANGELOG_NAME), installed, timeout, allowed)
        entries = changes_between(log.get("versions", []), installed, best["version"])
        res["changes"] = entries
        res["date"] = next((e.get("date", "") for e in entries if e.get("version") == best["version"]), "")
    except Exception:  # noqa: BLE001 - "what's new" is a nice-to-have; the update works without it
        pass
    return res


# ---------------------------------------------------------------------------
# which address to use
# ---------------------------------------------------------------------------

def index_url_from(config_dir: str = "", env: dict | None = None) -> tuple[str, str]:
    """(update address, where it came from): the FRESING_UPDATE_URL environment variable, then
    ``<config>/fresing_update.json`` (Install.bat -UpdateUrl), then GitHub.

    '' as the address: one was set, but it cannot be read now (no permission, a half-written or empty file). It is never
    replaced by GitHub – a company set it on purpose (task 0944); ``check`` and ``fetch_json`` then say so and ask
    nothing."""
    env = os.environ if env is None else env
    if env.get(URL_ENV):
        return env[URL_ENV].strip(), "environment variable " + URL_ENV
    if config_dir:
        path = os.path.join(config_dir, URL_FILE)
        try:
            with open(path, encoding="utf-8-sig") as fh:
                return str(json.load(fh).get("url") or "").strip(), path
        except (FileNotFoundError, NotADirectoryError):
            pass                                        # none was set
        except Exception:  # noqa: BLE001 - whatever is wrong with it, it was set
            return "", path
    return DEFAULT_INDEX_URL, "GitHub"


def release_page(version: str, index_url: str) -> str:
    """The release page of a version on GitHub (a page for the user's browser, the app does not read it); for another
    update address its folder."""
    if not index_url or index_url == DEFAULT_INDEX_URL or is_ours(index_url):      # the old address (before task 0384) too
        return f"{RELEASES_PAGE}/tag/v{version}" if version else RELEASES_PAGE
    return sibling_url(index_url, "")


def file_url_to_path(url: str) -> str:
    """file:///C:/x/index.json -> C:\\x\\index.json (for messages)."""
    if not url.startswith("file:"):
        return url
    return urllib.request.url2pathname(urllib.parse.urlparse(url).path)
