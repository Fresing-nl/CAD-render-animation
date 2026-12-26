"""Photo grounds on the terrain's paint layers (task 0632, from prep 0632 – ``tasks/0632_prep/DESIGN.md``; no Blender).

A terrain slot's ``look`` (``core/terrain.Slot.look``) is either one of the app's ground looks (``ground:<kind>``,
``core/ground_looks.py``) or, with this, **a material of the asset picker**: its entry key in 0273's Materials window
(``own:lib<hash>`` = a library's material – Poly Haven, ambientCG, a library by address –, ``own:<id>`` = a material
of Mine / a department / the company). The project keeps its own copy of that material (``project_materials``,
appended "FRM <name>"), so the id stays good on a PC without the picker's cache. The slot's **kind** never changes
with its look: grip, "what grows here" and the Map colour stay the kind's (TERRAIN-API §3).

Here: what an id is, the plain numbers of the slot group the Blender side builds from the material (``blender/
ground_photo.py``) – the world position as the pattern's coordinates (tiles are objects of their own: object
coordinates would start the picture again at every tile's border), the **repeat breaker** (a second look-up turned and
shifted, mixed in by a large soft noise: a 2 m picture repeated 130 times over a 260 m site no longer shows a grid
from a crane's height) –, the swatch, a kind guessed from the name / tags (offered, never set by itself) and the line
that warns about a picture whose real size is far from a ground's.
"""

from __future__ import annotations

import re

from . import ground_looks as G
from . import terrain as T

PREFIX = "own:"                 # a picker material's entry key (0273: ``own:lib…`` / ``own:<id>``)
VERSION = 2                     # raise when the slot group's build changes: groups are made again

# the repeat breaker: the twin look-up is turned by ANGLE (degrees, about the vertical) and shifted by SHIFT pictures;
# a noise of NOISE_PICTURES pictures across decides where it shows (BLEND = how soft the change is, 0 … 0.5)
BREAK_ANGLE = 37.0
BREAK_SHIFT = (0.37, 0.61)
NOISE_PICTURES = 3.7
BLEND = 0.25

SIZE_SMALL = 0.5                # m: a picture smaller than this repeats visibly on ground – a warning line
SIZE_LARGE = 20.0               # m: larger – a wall or an aerial photo, not a ground texture – a warning line
COLOUR_RELIEF = 0.01            # no height picture: the relief from the colour, as a share of the picture's size
DEFAULT_SIZE = 2.0              # m: a ground picture with no size (Poly Haven's grounds: mostly 2–4 m)

# words in a material's name or tags -> the kind it looks like (first match wins; English, Dutch, German)
_KIND_WORDS = (
    ("snow", ("snow", "sneeuw", "schnee", "ice")),
    ("asphalt", ("asphalt", "tarmac", "asfalt", "road")),
    ("concrete", ("concrete", "beton", "pavement", "paving", "tiles")),
    ("gravel", ("gravel", "grind", "kies", "pebble", "pebbles", "shingle", "ballast")),
    ("sand", ("sand", "zand", "beach", "dune", "desert")),
    ("mud", ("mud", "modder", "schlamm", "clay", "klei", "wet soil")),
    ("rock", ("rock", "rocks", "rots", "fels", "stone", "stones", "cliff", "boulder", "scree")),
    ("grass", ("grass", "gras", "lawn", "meadow", "moss", "forest", "forrest", "leaves", "ground", "soil", "dirt",
               "earth")),
)


def is_photo(look_id) -> bool:
    """``look_id`` names a picker material (not one of the app's ground looks)."""
    return isinstance(look_id, str) and look_id.startswith(PREFIX) and len(look_id) > len(PREFIX)


def known(look_id) -> bool:
    """A look id a slot may hold: the app's own or a picker material's."""
    return G.known(look_id) or is_photo(look_id)


def check_look(look_id) -> str:
    """The id itself, or a TerrainError in words (``set_slot`` calls this before it stores an id)."""
    if not known(look_id):
        raise T.TerrainError(f"'{look_id}' is neither one of the app's ground looks nor a material of the Assets "
                             "window")
    return look_id


def guess_kind(name: str, tags=()) -> str:
    """The kind a material's name and tags suggest ("" when none) – offered to the user beside the slot, never set."""
    words = " ".join([name or ""] + [str(t) for t in tags or ()]).casefold().replace("_", " ").replace("-", " ")
    found = set(re.findall(r"[a-zäöüß]+", words))
    for kind, keys in _KIND_WORDS:
        for k in keys:
            if (" " in k and k in words) or k in found:
                return kind
    return ""


def size_note(size_m) -> str:
    """One plain line when the picture's real size is far from a ground's, else ""."""
    try:
        s = float(size_m)
    except (TypeError, ValueError):
        return f"No real size known – the picture is drawn {DEFAULT_SIZE:g} m across."
    if s < SIZE_SMALL:
        return f"This picture is only {s:g} m across: it repeats every {s:g} m on the ground."
    if s > SIZE_LARGE:
        return f"This picture is {s:g} m across – meant for something larger than a ground (a wall, a photo from above)."
    return ""


def break_numbers(size_m: float) -> dict:
    """The repeat breaker's numbers for a picture ``size_m`` metres across (in the picture's own units: 1 = one
    picture): the twin's turn (radians) and shift, the noise's scale (per picture) and the mix's soft band."""
    import math
    return {"angle": math.radians(BREAK_ANGLE), "shift": BREAK_SHIFT, "noise_scale": 1.0 / NOISE_PICTURES,
            "low": 0.5 - BLEND / 2, "high": 0.5 + BLEND / 2, "size": float(size_m)}


def group_key(look_id: str, mat_stamp: str, breaker: bool) -> str:
    """What a slot group is made from, as text: a group whose key differs is made again (the material's copy changed
    – a new download, Update –, the breaker switched, or this build's VERSION raised)."""
    return f"v{VERSION} {look_id} {mat_stamp} {'break' if breaker else 'plain'}"


def swatch(mean_rgb) -> tuple:
    """The slot's swatch (linear RGB) from the colour picture's mean (linear), clamped to 0 … 1."""
    return tuple(min(1.0, max(0.0, float(c))) for c in tuple(mean_rgb)[:3])


# ---------------------------------------------------------------------------------------------------- picking (0632)

REFUSED = "Pick a ground photo here – the app's own ground looks are under the swatch's kind"
NAME_MAX = 40                   # a swatch's name taken from a photo is cut to this (the swatch buttons are narrow)


def takes(key: str, is_blend: bool) -> str:
    """"" when a ground slot may take the Assets window's entry ``key``, else the refusal in words (owner, Q3: texture
    materials only – Poly Haven, ambientCG, a texture of Mine / the company: a Blender material of a library or a
    folder; the app's part looks – painted steel, concrete … – are not ground photos)."""
    if not (isinstance(key, str) and key.startswith(PREFIX) and is_blend):
        return REFUSED
    return ""


def swatch_name(name: str) -> str:
    """The swatch's name from the photo's (owner, Q4): one line, at most NAME_MAX characters."""
    text = " ".join(str(name or "").split())
    if len(text) > NAME_MAX:
        text = text[:NAME_MAX - 1].rstrip() + "…"
    return text


def offer_kind(name: str, kind: str, tags=()) -> str:
    """The kind to offer beside the slot (owner, Q1: a button, never by itself) – "" when the photo's name suggests
    none, or the slot's own ``kind``."""
    k = guess_kind(name, tags)
    return k if k and k != kind and k in T.KINDS else ""


def target_slot(target: str):
    """The slot a target text ``terrain:<n>`` of the Assets window names (None: another target, or none)."""
    if not isinstance(target, str) or not target.startswith("terrain:"):
        return None
    try:
        n = int(target.split(":", 1)[1])
    except ValueError:
        return None
    return n if 0 <= n < T.SLOTS else None
