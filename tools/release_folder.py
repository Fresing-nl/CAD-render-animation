"""Put the files of one release into a folder, ready for ``Install.bat -UpdateUrl`` (task 0790).

    python tools/release_folder.py 0.2.613 "\\\\SERVER\\share\\fresing"
    python tools/release_folder.py 0.2.613 <folder> --no-pack

What ends up there: ``fresing_render-<version>.zip``, ``changelog.json``, ``index.json`` (it names the zip beside it, also
for a release published before 0790, whose own list names GitHub) and, when the release names a Fresing assets pack,
``assets.json`` with the pack's zip (``--no-pack``: these two are not touched). Then, on every PC once:
``Install.bat -UpdateUrl "<folder>\\index.json"``; the same files on a web server work too (its address of index.json).

Every download is checked against the size and SHA-256 in the release's list. A folder PCs already use can be filled
again: the zips come first and index.json last, each under its final name only when it is complete, so an app that looks
meanwhile finds the old version or the new one, never half of one. Zips of earlier versions stay (delete them by hand).

The files are read through GitHub's API: with a key in GH_TOKEN or GITHUB_TOKEN also from a repository without public
access, and from a draft release. Plain Python, no other packages.
"""

from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import os
import re
import secrets
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

from fresing_render.core import assets_install, updates  # noqa: E402
from fresing_render.core.repo import REPO  # noqa: E402

API = "https://api.github.com"
TAG_RE = re.compile(r"^v?(\d+(?:\.\d+)+)(-rehearsal\.\d+)?$")


class ReleaseError(Exception):
    pass


def token() -> str:
    return os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""


def open_api(address: str, binary: bool = False):
    """An answer of GitHub's API (a path or a full API address), asked with the key when there is one."""
    req = urllib.request.Request(address if address.startswith("http") else f"{API}/{address}", headers={
        "User-Agent": "fresing-release-folder",
        "Accept": "application/octet-stream" if binary else "application/vnd.github+json"})
    if token():
        # not sent along when GitHub redirects a download to its file servers (they refuse a second key)
        req.add_unredirected_header("Authorization", f"Bearer {token()}")
    return urllib.request.urlopen(req, timeout=120)  # noqa: S310 - GitHub's API


def ask(path: str):
    with open_api(path) as r:
        return json.loads(r.read().decode("utf-8"))


def find_release(tag: str, repo: str = REPO) -> dict:
    """The release of ``tag``; a draft too (GitHub shows drafts only in the list, and only to a key that may write)."""
    try:
        return ask(f"repos/{repo}/releases/tags/{tag}")
    except urllib.error.HTTPError as exc:
        if exc.code != 404:
            raise ReleaseError(f"GitHub did not answer for release {tag} (HTTP {exc.code})") from exc
    if token():
        for rel in ask(f"repos/{repo}/releases?per_page=100"):
            if rel.get("tag_name") == tag:
                return rel
    raise ReleaseError(f"there is no release {tag} on GitHub, or it needs a key"
                       + ("" if token() else " (none in GH_TOKEN or GITHUB_TOKEN)"))


def _asset(rel: dict, name: str) -> dict:
    for a in rel.get("assets", []):
        if a.get("name") == name:
            return a
    raise ReleaseError(f"release {rel.get('tag_name')} has no file {name}")


def read_file(rel: dict, name: str) -> bytes:
    with open_api(_asset(rel, name)["url"], binary=True) as r:
        return r.read()


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _part(path: str) -> str:
    """A name of this run's own for a file on its way: two people filling the same folder never share one."""
    return f"{path}.{os.getpid()}-{secrets.token_hex(4)}.part"


def _put(part: str, path: str) -> None:
    """``part`` becomes ``path``. Windows refuses that while a PC reads the old file: tried again for some seconds."""
    for left in range(20, -1, -1):
        try:
            os.replace(part, path)
            return
        except PermissionError:
            if not left:
                raise
            time.sleep(0.5)


def save(folder: str, name: str, data: bytes) -> None:
    path = os.path.join(folder, name)
    part = _part(path)
    try:
        with open(part, "wb") as fh:
            fh.write(data)
        _put(part, path)
    finally:
        if os.path.exists(part):
            os.remove(part)


def save_zip(rel: dict, folder: str, name: str, size: int, sha256: str) -> str:
    """One zip of a release into the folder, checked; one that is there already and right is kept."""
    path = os.path.join(folder, name)
    if os.path.isfile(path) and os.path.getsize(path) == size and _sha256(path) == sha256:
        return "already there"
    part = _part(path)
    try:
        with open_api(_asset(rel, name)["url"], binary=True) as r, open(part, "wb") as fh:
            for chunk in iter(lambda: r.read(1 << 20), b""):
                fh.write(chunk)
        if os.path.getsize(part) != size or _sha256(part) != sha256:
            raise ReleaseError(f"{name} is damaged or incomplete ({os.path.getsize(part)} of {size} bytes): nothing "
                               "was changed for the PCs, run this again")
        _put(part, path)
    finally:
        if os.path.exists(part):
            os.remove(part)
    return "downloaded"


def package_of(index: dict) -> tuple[dict, str]:
    """(the app's package in a release's index.json, the file name of its zip)."""
    item = updates.pick_package(index)[1]
    if item is None or not item.get("archive_size") or not updates.sha256_of(item):
        raise ReleaseError("the release's index.json has no complete Fresing Render package in it")
    name = str(item.get("archive_url") or "").rsplit("/", 1)[-1]
    if not re.match(r"^fresing_render-[0-9A-Za-z.\-]+\.zip$", name):
        raise ReleaseError(f"the release's index.json names a strange file {name!r}")
    return item, name


def fill(version: str, folder: str, *, repo: str = REPO, pack: bool = True) -> list[str]:
    """The files of the release ``version`` (0.2.613, or a tag) into ``folder``. Returns one line per file."""
    m = TAG_RE.match(version.strip())
    if not m:
        raise ReleaseError(f"{version!r} is not a version like 0.2.613")
    rel = find_release("v" + version.strip().lstrip("v"), repo)
    index = json.loads(read_file(rel, updates.INDEX_NAME).decode("utf-8-sig"))
    item, name = package_of(index)
    if item["version"] != m.group(1):
        raise ReleaseError(f"release {rel['tag_name']} lists version {item['version']}")
    changelog = read_file(rel, updates.CHANGELOG_NAME)             # everything small first: a release without it stops here
    os.makedirs(folder, exist_ok=True)
    said = [f"{name}: {save_zip(rel, folder, name, item['archive_size'], updates.sha256_of(item))}"]
    if pack and any(a.get("name") == assets_install.LISTING for a in rel.get("assets", [])):
        raw = read_file(rel, assets_install.LISTING)
        lst, why = assets_install.parse_listing(raw)
        if lst is None:
            raise ReleaseError(f"assets.json of the release: {why}")
        state = save_zip(find_release(f"assets-{lst['version']}", repo), folder, lst["file"], lst["bytes"], lst["sha256"])
        save(folder, assets_install.LISTING, raw)
        said += [f"{lst['file']}: {state}", f"{assets_install.LISTING}: written"]
    elif os.path.exists(os.path.join(folder, assets_install.LISTING)):
        said.append(f"{assets_install.LISTING}: left as it was (the pack offered from this folder does not change)")
    save(folder, updates.CHANGELOG_NAME, changelog)
    item["archive_url"] = "./" + name
    index["data"] = [item]
    save(folder, updates.INDEX_NAME, json.dumps(index, indent=2).encode("utf-8"))       # last: now the PCs see it
    return said + [f"{updates.CHANGELOG_NAME}: written", f"{updates.INDEX_NAME}: written"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Put the files of one release into a folder, ready for Install.bat -UpdateUrl.")
    ap.add_argument("version", help="the version, for example 0.2.613")
    ap.add_argument("folder", help="the folder (made when it is not there); a share like \\\\SERVER\\share\\fresing too")
    ap.add_argument("--no-pack", action="store_true", help="leave the Fresing assets pack out")
    ap.add_argument("--repository", default=REPO, help=argparse.SUPPRESS)
    args = ap.parse_args(argv)
    try:
        said = fill(args.version, args.folder, repo=args.repository, pack=not args.no_pack)
    except (ReleaseError, OSError, ValueError, http.client.HTTPException) as exc:      # the network, the folder
        print(f"FAILED: {exc}", file=sys.stderr)
        return 1
    print("\n".join(said))
    print(f'\nReady. On each PC, once: Install.bat -UpdateUrl "{os.path.join(os.path.abspath(args.folder), "index.json")}"')
    return 0


if __name__ == "__main__":
    sys.exit(main())
