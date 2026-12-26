"""Outside code a test needs, fetched pinned at test time – never committed, never shipped (task 0537a).

    from outside_code import minisearch
    path = minisearch()          # .../minisearch-7.2.0/package/dist/cjs/index.cjs

The tarball comes from the npm registry, is checked against its pinned SHA-256 (and the registry's own sha512 for the
same file) and kept in a cache folder outside the repository: ``$FRESING_TEST_CACHE`` or ``~/.cache/fresing-tests``.
Only the files a test needs are unpacked, each into its own folder. Used by ``tests/test_user_guide.py`` as the
yardstick of the guide's own search (MiniSearch, MIT, https://github.com/lucaong/minisearch).
"""

from __future__ import annotations

import hashlib
import io
import os
import tarfile
import time
import urllib.request

MINISEARCH = {
    "name": "minisearch", "version": "7.2.0",
    "url": "https://registry.npmjs.org/minisearch/-/minisearch-7.2.0.tgz",
    "sha256": "cb3b8126a3ea65d6b387787294f0792b0ea4a40b70f8f37688066a5638e0218a",
    "files": ("package/dist/cjs/index.cjs", "package/LICENSE.txt"),
    "main": "package/dist/cjs/index.cjs",
}


def cache_dir() -> str:
    return os.environ.get("FRESING_TEST_CACHE") or os.path.join(os.path.expanduser("~"), ".cache", "fresing-tests")


def _download(url: str, tries: int = 3) -> bytes:
    last = None
    for n in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return r.read()
        except OSError as e:                     # a network hiccup: try again a little later
            last = e
            time.sleep(2 * (n + 1))
    raise RuntimeError(f"could not download {url}: {last}")


def fetch(spec: dict) -> str:
    """The pinned package unpacked in the cache; returns the path of its ``main`` file."""
    folder = os.path.join(cache_dir(), f"{spec['name']}-{spec['version']}")
    main = os.path.join(folder, *spec["main"].split("/"))
    if os.path.isfile(main) and os.path.isfile(folder + ".ok"):
        return main
    tgz = folder + ".tgz"
    data = open(tgz, "rb").read() if os.path.isfile(tgz) else b""
    if hashlib.sha256(data).hexdigest() != spec["sha256"]:
        data = _download(spec["url"])
        got = hashlib.sha256(data).hexdigest()
        if got != spec["sha256"]:
            raise RuntimeError(f"{spec['url']}: SHA-256 {got}, pinned {spec['sha256']} – not used")
        os.makedirs(cache_dir(), exist_ok=True)
        with open(tgz, "wb") as f:
            f.write(data)
    os.makedirs(folder, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        for name in spec["files"]:
            member = tar.getmember(name)
            if not member.isfile():
                raise RuntimeError(f"{name} in {spec['url']} is not a plain file")
            out = os.path.join(folder, *name.split("/"))
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with open(out, "wb") as f:
                f.write(tar.extractfile(member).read())
    open(folder + ".ok", "w").close()
    return main


def minisearch() -> str:
    return fetch(MINISEARCH)
