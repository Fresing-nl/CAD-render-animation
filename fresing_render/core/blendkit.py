"""Blendkit, the user's own add-on (task 0511; study 0286 pick blendkit-button), no Blender.

Blendkit (blendkit.com, formerly BlenderKit) is a separate add-on the user installs and signs in to himself. This module
holds what the app knows about it – and nothing that talks to their server:

* the address of their install page and the plain lines for the button (``GET_URL``, ``TIP_GET`` …);
* how to recognise their add-on among Blender's (``is_module``);
* where their downloads are on this PC (``download_folders``): ``<home>/blenderkit_data`` – or ``$XDG_DATA_HOME`` – and
  the folder next to the project, each with one sub-folder per kind (``models``, ``materials``, ``hdrs`` …) and one
  folder per asset (``<name>_<id>``) that holds the ``.blend``;
* what their licence word means for us (``licence_of``): their metadata says ``royalty_free`` or ``cc_zero``; anything
  else, or nothing, is "see Blendkit";
* a downloaded asset as a plain row (``Found``) and the read-only scan (``scan``).

We never copy their add-on, never call their server and never open their helper program.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass

GET_URL = "https://blendkit.com/get-blendkit"
SITE = "https://blendkit.com/"
LICENCES_URL = "https://blendkit.com/docs/licenses/"
EXTENSION_ID = "blenderkit"                       # their manifest's ``id``
FOLDER_NAME = "blenderkit_data"
SOURCE_LABEL = "Blendkit (on this PC)"
LICENCE_UNKNOWN = "see Blendkit"

TIP_GET = ("Blendkit's own add-on; you sign in with your own Blendkit account. Free assets without an account; "
           "paid plans per seat.")
TIP_OPEN = ("Shows Blendkit's own panel (search, drag and drop). Blender's own panels are shown for that; Back to the "
            "Fresing window returns.")
LINE_GET = "Get…"
LINE_OPEN = "Open"
HINT_NO_NET = "Blendkit is opened in your browser; this app sends nothing to Blendkit."

# Their folder per asset type -> our picker's kind. (Their "scenes", "brushes", "nodegroups" … have no tab here.)
KINDS = {"models": "prop", "materials": "material", "hdrs": "hdri"}

# Their licence words (``asset_data["license"]``): what we show, and may it travel (``fr_lib`` ``pass_on``).
#  - CC0: public domain, may travel.
#  - Royalty Free: allowed "as part of the project" (study 0286 table), not in a public page / file others can take
#    the asset from: ``pass_on`` False = "project only" (task 0512 warns before a public page).
_LICENCES = {
    "cc_zero": ("CC0-1.0", True),
    "cc0": ("CC0-1.0", True),
    "royalty_free": ("Royalty Free", False),
    "rf": ("Royalty Free", False),
}

_BLEND = re.compile(r"\.blend$", re.IGNORECASE)
_RESOLUTION = re.compile(r"_(?:05k|0_5k|1k|2k|4k|8k)(?=[_.])", re.IGNORECASE)


def is_module(name: str) -> bool:
    """Is this Blender add-on module name Blendkit's? ``blenderkit`` (a legacy add-on) or ``bl_ext.<repo>.blenderkit``
    (an extension, whatever the repository is called)."""
    n = (name or "").strip().lower()
    return n == EXTENSION_ID or n.endswith("." + EXTENSION_ID)


def licence_of(word) -> tuple:
    """(text for the badge, pass_on) from their metadata's licence word; unreadable → ("see Blendkit", None)."""
    key = str(word or "").strip().lower().replace(" ", "_").replace("-", "_")
    if key in _LICENCES:
        return _LICENCES[key]
    return LICENCE_UNKNOWN, None


def tag_value(tags, key: str) -> str:
    """"royalty_free" from the asset tag "license:royalty_free" (their add-on writes its metadata as ``key:value``
    tags as well); "" when there is none."""
    prefix = key.lower() + ":"
    for t in tags or []:
        t = str(t)
        if t.lower().startswith(prefix):
            return t[len(prefix):].strip()
    return ""


def home_folder(environ=None, expanduser=os.path.expanduser) -> str:
    """Their default global folder: ``$XDG_DATA_HOME/blenderkit_data`` when that is set, else ``~/blenderkit_data``."""
    env = os.environ if environ is None else environ
    base = env.get("XDG_DATA_HOME") or expanduser("~")
    return os.path.join(base, FOLDER_NAME)


def download_folders(global_dir: str = "", project_dir: str = "", environ=None, expanduser=os.path.expanduser) -> list:
    """The folders their downloads can be in, in the order we look: the add-on's own "global directory" setting when we
    could read it, the default one, then the folder next to the project (``project_dir`` = what their "project
    subdirectory" setting says, made absolute by the caller). Only the ones that exist; no duplicates."""
    out = []
    for p in (global_dir, home_folder(environ, expanduser), project_dir):
        p = (p or "").strip()
        if not p:
            continue
        p = os.path.normpath(p)
        if os.path.isdir(p) and p.lower() not in [q.lower() for q in out]:
            out.append(p)
    return out


@dataclass(frozen=True)
class Found:
    """One downloaded asset of theirs: its ``.blend`` and where it lies."""
    kind: str            # our picker's kind (prop / material / hdri)
    folder: str          # their sub-folder's name (models / materials / hdrs)
    asset_id: str        # the id in the folder's name ("<name>_<id>")
    name: str            # the asset's name from the folder's name (their slug; the metadata may give a nicer one)
    path: str            # the .blend
    size: int
    mtime: float


def _split_folder(name: str) -> tuple:
    """"office-chair_8d3c…" → ("office chair", "8d3c…"). Their folder is the first 16 letters of a slug, then the id."""
    base, _, ident = name.rpartition("_")
    if not base:
        return name.replace("-", " ").replace("_", " ").strip(), ""
    return base.replace("-", " ").replace("_", " ").strip(), ident


def _main_blend(files: list) -> str:
    """The one file to use out of an asset's folder: the plain ``.blend`` (no 2k / 4k copy), else the smallest name."""
    blends = [f for f in files if _BLEND.search(f)]
    if not blends:
        return ""
    plain = [f for f in blends if not _RESOLUTION.search(f)]
    return sorted(plain or blends, key=lambda f: (len(f), f))[0]


def scan(folders, listdir=os.listdir, isdir=os.path.isdir, stat=os.stat) -> list:
    """Every downloaded asset under ``folders`` (read-only: names and sizes only), newest first. A folder we cannot read
    is skipped; the same asset in two folders (global and project) is listed once, the first folder's copy."""
    found, seen = [], set()
    for root in folders:
        for sub, kind in KINDS.items():
            top = os.path.join(root, sub)
            try:
                names = sorted(listdir(top))
            except OSError:
                continue
            for n in names:
                here = os.path.join(top, n)
                try:
                    if not isdir(here):
                        continue
                    main = _main_blend(listdir(here))
                    if not main:
                        continue
                    path = os.path.join(here, main)
                    st = stat(path)
                except OSError:
                    continue
                name, ident = _split_folder(n)
                ident_key = (kind, ident or n)
                if ident_key in seen:
                    continue
                seen.add(ident_key)
                found.append(Found(kind, sub, ident, name, path, int(st.st_size), float(st.st_mtime)))
    found.sort(key=lambda f: (-f.mtime, f.name.lower()))
    return found


def sidecar_for(found: Found, meta: dict | None) -> dict:
    """What ``fr_lib`` gets on what we place (``libraries.sidecar``'s arguments): source ``blendkit``, their licence word
    read from the asset's own metadata (``meta`` = ``{"license", "author", "name"}``, or None when unreadable)."""
    meta = meta or {}
    text, pass_on = licence_of(meta.get("license"))
    return {"name": meta.get("name") or found.name, "kind": found.kind, "source": "blendkit",
            "source_id": found.asset_id, "source_url": SITE, "licence": text,
            "licence_url": LICENCES_URL if pass_on is not None else "", "pass_on": pass_on,
            "author": meta.get("author") or ""}
