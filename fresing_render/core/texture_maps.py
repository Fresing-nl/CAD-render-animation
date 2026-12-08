"""A texture folder's maps, recognised by their file names – no Blender (task 0509; owner's 0550 pick P2 (a)).

A texture downloaded from Poly Haven, ambientCG or any other site is a folder of pictures, one per **map**: the colour,
the roughness, the normal map, the height (displacement), ambient occlusion, metal … Their names follow a few
styles, all recognised here (upper / lower case, ``_`` / ``-`` / space / ``.`` between the words, ``.jpg`` / ``.jpeg``
/ ``.png`` / ``.exr``)::

    Poly Haven    rough_concrete_diff_2k.jpg   _rough_2k   _nor_gl_2k   _nor_dx_2k   _disp_2k   _ao_2k   _arm_2k
    ambientCG     Bricks076_2K-JPG_Color.jpg   _Roughness  _NormalGL    _NormalDX    _Displacement     _AmbientOcclusion
                  _Metalness
    others        wood_basecolor.png  wood_albedo.png  wood_normal.png  wood_height.png  wood_metallic.png  wood_gloss.png

**The last word that names a map wins** – "rough_concrete_diff_2k" is the colour of a concrete called rough, not a
roughness. ``recognise`` returns one file per map (``ROLES``); ``guess_size`` the picture's real size from the
folder's name ("planks 2m", "tiles_50x50cm", "Bricks 200 cm") or ``DEFAULT_SIZE``; ``material_name`` a readable name.

The same maps become one material (``blender/texture_material.py``): for a Poly Haven texture (``core/polyhaven.py``
writes its downloads with their own file names, which this module reads back) and for **+ Add my own > A texture
folder…** in the Materials window; 0510 (ambientCG) uses it too. Tested in ``tests/test_texture_maps.py``.
"""

from __future__ import annotations

import os
import re

EXTS = (".png", ".jpg", ".jpeg", ".exr", ".tif", ".tiff")
DEFAULT_SIZE = 1.0                      # m per picture when the folder's name says nothing
SIZE_RANGE = (0.01, 100.0)              # a guess outside this is not a size

#: the maps the material uses, in the order a list shows them
ROLES = ("colour", "rough", "gloss", "metal", "ao", "arm", "height", "normal_gl", "normal_dx")
ROLE_LABELS = {"colour": "colour", "rough": "roughness", "gloss": "gloss", "metal": "metal", "ao": "ambient occlusion",
               "arm": "AO / rough / metal", "height": "height", "normal_gl": "normal (OpenGL)",
               "normal_dx": "normal (DirectX)"}

# one word -> its map
_WORDS = {
    "diff": "colour", "diffuse": "colour", "col": "colour", "color": "colour", "colour": "colour", "albedo": "colour",
    "basecolor": "colour", "basecolour": "colour", "basecol": "colour",
    "rough": "rough", "roughness": "rough", "rgh": "rough",
    "gloss": "gloss", "glossiness": "gloss",
    "metal": "metal", "metallic": "metal", "metalness": "metal", "metalic": "metal",
    "ao": "ao", "ambientocclusion": "ao", "occlusion": "ao",
    "arm": "arm",
    "disp": "height", "displacement": "height", "height": "height", "bump": "height",
    "nor": "normal_gl", "normal": "normal_gl", "nrm": "normal_gl", "norm": "normal_gl", "normalgl": "normal_gl",
    "normaldx": "normal_dx",
}
# two words in a row -> its map ("nor gl", "base color", "ambient occlusion")
_PAIRS = {
    ("nor", "gl"): "normal_gl", ("nor", "dx"): "normal_dx", ("normal", "gl"): "normal_gl",
    ("normal", "dx"): "normal_dx", ("nrm", "gl"): "normal_gl", ("nrm", "dx"): "normal_dx",
    ("base", "color"): "colour", ("base", "colour"): "colour", ("ambient", "occlusion"): "ao",
}
_RES = re.compile(r"^(\d{1,2})k$")      # 1k 2k 4k 8k 16k
_FORMAT_WORDS = {"jpg", "jpeg", "png", "exr", "tif", "tiff"}
_EXT_RANK = {".png": 0, ".jpg": 1, ".jpeg": 1, ".tif": 2, ".tiff": 2, ".exr": 3}


def words(stem: str) -> list:
    """The file name's words, lower case: split at ``_ - . space`` and between a number and a letter's "k"."""
    return [w for w in re.split(r"[\s_\-.]+", (stem or "").lower()) if w]


def role_of(filename: str) -> str:
    """The map a file is ('' when none, or not a picture). The last word that names a map wins."""
    stem, ext = os.path.splitext(os.path.basename(filename or ""))
    if ext.lower() not in EXTS:
        return ""
    ws = words(stem)
    found, i = "", 0
    while i < len(ws):
        if i + 1 < len(ws) and (ws[i], ws[i + 1]) in _PAIRS:
            found = _PAIRS[(ws[i], ws[i + 1])]
            i += 2
            continue
        if ws[i] in _WORDS:
            found = _WORDS[ws[i]]
        i += 1
    return found


def resolution_of(filename: str) -> int:
    """The "2k" in a file name as 2 (0 when none)."""
    stem = os.path.splitext(os.path.basename(filename or ""))[0]
    got = 0
    for w in words(stem):
        m = _RES.match(w)
        if m:
            got = int(m.group(1))
    return got


def _rank(path: str, want: int) -> tuple:
    """Which of two files of one map is taken: the resolution nearest ``want`` (larger before smaller when equally
    near), then .png, .jpg, .tif, .exr, then the name."""
    res = resolution_of(path)
    near = abs(res - want) if res else 50
    return (near, -res, _EXT_RANK.get(os.path.splitext(path)[1].lower(), 9), os.path.basename(path).lower())


def recognise(files, want: int = 2) -> dict:
    """{map: file} of a folder's files (paths or names). Of several files of one map the one nearest ``want`` k is
    taken. A folder of many textures gives the first of each – the caller says when that looks wrong
    (``several_sets``)."""
    by: dict = {}
    for f in files or ():
        r = role_of(f)
        if r:
            by.setdefault(r, []).append(f)
    out = {r: sorted(fs, key=lambda p: _rank(p, want))[0] for r, fs in by.items()}
    return {r: out[r] for r in ROLES if r in out}


def several_sets(files) -> bool:
    """True when a folder holds the colours of more than one texture (other names than a resolution or a format)."""
    stems = set()
    for f in files or ():
        if role_of(f) == "colour":
            ws = [w for w in words(os.path.splitext(os.path.basename(f))[0])
                  if not _RES.match(w) and w not in _FORMAT_WORDS and w not in _WORDS]
            stems.add(" ".join(ws))
    return len(stems) > 1


def folder_files(folder: str) -> list:
    """The picture files directly in ``folder`` (and in one level of sub-folders, as some downloads unpack)."""
    out = []
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return out
    for n in names:
        p = os.path.join(folder, n)
        if os.path.isfile(p) and os.path.splitext(n)[1].lower() in EXTS:
            out.append(p)
        elif os.path.isdir(p) and not n.startswith("."):
            try:
                out += [os.path.join(p, m) for m in sorted(os.listdir(p))
                        if os.path.splitext(m)[1].lower() in EXTS and os.path.isfile(os.path.join(p, m))]
            except OSError:
                pass
    return out


def usable(maps: dict) -> str:
    """'' when the maps make a material; else why not, in plain words."""
    if not maps:
        return "No texture pictures were found there (names with colour / diff / albedo, rough, normal, disp …)."
    if "colour" not in maps:
        return "There is no colour picture among them (a name with colour, color, diff, diffuse, albedo or basecolor)."
    return ""


_SIZE = re.compile(r"(?<![\d.])(\d+(?:[.,]\d+)?)\s*(?:x\s*(\d+(?:[.,]\d+)?)\s*)?(mm|cm|m)(?![a-z])")
_UNIT = {"mm": 0.001, "cm": 0.01, "m": 1.0}


def guess_size(name: str, default: float = DEFAULT_SIZE) -> float:
    """The real size of one picture in metres from a folder's name: "planks 2m" 2.0, "tiles_50x50cm" 0.5,
    "Plate 1200 mm" 1.2; else ``default``."""
    text = (name or "").lower().replace("_", " ")
    for m in _SIZE.finditer(text):
        try:
            v = float(m.group(1).replace(",", ".")) * _UNIT[m.group(3)]
        except ValueError:
            continue
        if SIZE_RANGE[0] <= v <= SIZE_RANGE[1]:
            return round(v, 4)
    return default


def material_name(folder_or_file: str) -> str:
    """A readable name from a folder ("Bricks076_2K-JPG" -> "Bricks076", "rough_concrete_01" -> "Rough concrete
    01"); a file's map word is left out too."""
    base = re.split(r"[/\\]", (folder_or_file or "").rstrip("/\\"))[-1]
    is_file = os.path.splitext(base)[1].lower() in EXTS
    if is_file:
        base = os.path.splitext(base)[0]
    ws = [w for w in re.split(r"[\s_\-]+", base) if w]
    keep = [w for w in ws if not _RES.match(w.lower()) and w.lower() not in _FORMAT_WORDS]
    if is_file:                                      # a file: its map words at the end go ("…_nor_gl_2k")
        while keep and (keep[-1].lower() in _WORDS or keep[-1].lower() in ("gl", "dx")):
            keep.pop()
    text = " ".join(keep or ws).strip() or "Texture"
    return text[:1].upper() + text[1:]


def summary(maps: dict) -> str:
    """"colour, roughness, height" – what was found, for a report line."""
    return ", ".join(ROLE_LABELS[r] for r in ROLES if r in maps)
