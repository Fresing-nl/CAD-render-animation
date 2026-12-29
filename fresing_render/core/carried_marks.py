"""How a vehicle (or any part) says what it carries material in: one text on the part (task 0898a). No Blender.

``ob[MARK] = mark("BED", lids=[lid(corners, "bottom", by="Tailgate")])`` on the part that IS the bed, bucket or drum. ``read(text)`` gives
the choices back, ``container(text, verts, tris)`` the ``carried.Container``. Hand-over note: ``tasks/0898/MATERIAL-API.md``, 1.
"""

from __future__ import annotations

import json
import math

import numpy as np

from . import carried
from .carried_shape import Shape, bed, drum_of, hopper, trough, turned, walls

MARK = "fr_holds"
VERSION = 1
KINDS = {                                    # id: (what the user reads, what it usually carries)
    "BED": ("Bed", "Wet sand"),              # a tipper, a skip, a trailer: it tips or a flap opens
    "BUCKET": ("Bucket", "Wet sand"),        # excavator, wheel loader: it also takes from the ground
    "GRAB": ("Grab", "Gravel"),              # a clamshell: two shells, open below
    "HOPPER": ("Hopper", "Gravel"),          # open above, a hole or slide below
    "DRUM": ("Drum", "Fresh concrete"),      # it turns: one way it mixes, the other way it empties
    "TANK": ("Tank", "Water"),               # closed all round
}
MAKERS = {"walls": walls, "bed": bed, "trough": trough, "hopper": hopper, "turned": turned}
MAKER_FIELDS = {"walls": ("faces",), "bed": ("length", "width", "height", "front", "rear", "gate"), "trough": ("outline", "width", "up"),
                "hopper": ("top", "bottom", "height", "box"), "turned": ("profile", "sides", "close")}


def _numbers(a, shape, what):
    a = np.asarray(a, float)
    if a.shape[-1:] != shape[-1:] or a.ndim != len(shape) or not np.isfinite(a).all():
        raise ValueError(f"{what}: these are not the numbers it needs")
    return [[round(float(q), 5) for q in p] for p in a] if a.ndim == 2 else [round(float(q), 5) for q in a]


def lid(corners, opens="bottom", by="", full=0.0, always=False):
    """An opening that can be shut: its ``corners`` in order (m, the part's own axes), ``opens`` as in ``carried.Gate``. ``by``: the
    name of the part that shuts it (tailgate, slide, shell); ``full``: how far that part moves until it counts as wide open
    (degrees when it turns, m when it slides; 0 = its whole joint). ``always``: a hole that nothing shuts."""
    corners = _numbers(corners, (0, 3), "The corners of an opening")
    if len(corners) < 3:
        raise ValueError("An opening needs three corners or more")
    carried.Gate(opens)
    if not math.isfinite(float(full)):
        raise ValueError("How far a lid opens is a number")
    return {"corners": corners, "opens": opens, "by": str(by), "full": abs(float(full)), "always": bool(always)}


def mark(kind, lids=(), up=(0, 0, 1), name="", usual=None, inside=None, axis=None, at=(0, 0, 0), mouth=None, out=1, per_turn=0.02):
    """The text. ``up``: the part's own direction that is up when it is filled (None = found: a bucket drawn in any pose). ``usual``: the
    material it starts with. ``inside``: (maker's name, its numbers) when the inside is known as numbers, for example
    ``("bed", dict(length=5.4, width=2.3, height=1.2))`` in the part's own axes; without it, it is found from the part's shape. A
    drum: ``axis``, a point ``at`` on it, a point near its ``mouth``, ``out`` = 1 when it empties turning right-handed about ``axis``."""
    if kind not in KINDS:
        raise ValueError(f"Nothing that carries is called {kind!r}: " + ", ".join(KINDS))
    d = {"v": VERSION, "kind": kind, "name": str(name), "usual": carried.kind_of(usual or KINDS[kind][1]).name,
         "up": None if up is None else _numbers(up, (3,), "Up"), "lids": [lid(**q) for q in lids]}
    if inside is not None:
        maker, numbers = inside
        if maker not in MAKERS:
            raise ValueError(f"No inside is made by {maker!r}: " + ", ".join(MAKERS))
        d["inside"] = [maker, json.loads(json.dumps(numbers))]
        if kind == "DRUM" and maker == "turned" and isinstance(numbers, dict):
            d["inside"][1].setdefault("close", [True, False])           # (its far end is its mouth)
    if kind == "DRUM":
        if axis is None or not math.hypot(*axis) > 1e-9:
            raise ValueError("A drum needs the axis it turns about")
        if not (math.isfinite(float(per_turn)) and 0 < float(per_turn) <= 1):
            raise ValueError("A drum brings out a share of its room, 0 to 1, at each turn")
        d["drum"] = {"axis": _numbers(axis, (3,), "The axis"), "at": _numbers(at, (3,), "The point on the axis"),
                     "mouth": None if mouth is None else _numbers(mouth, (3,), "The mouth"), "out": 1 if out >= 0 else -1,
                     "per_turn": float(per_turn)}
    return json.dumps(d, separators=(",", ":"))


def read(text):
    """The choices as a dict, or None for a text that cannot be read (also one of a newer app)."""
    try:
        d = json.loads(text)
        if d["v"] != VERSION:
            return None
        drum = d.get("drum") or {}
        return json.loads(mark(d["kind"], d.get("lids", ()), d.get("up"), d.get("name", ""), d.get("usual"), d.get("inside"), **drum))
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError):
        return None


def container(text, verts=None, tris=None, kind=None, full=0.0, m3=None, digs=(), leftovers=1.0, name=None):
    """The ``carried.Container`` of a marked part. ``verts`` / ``tris``: its shape in its own axes, metres (not needed when the text has
    its inside as numbers). ``kind``: None = the usual one. Raises ``carried.NoInside`` / ``ValueError`` in plain words."""
    d = read(text)
    if d is None:
        raise ValueError("What this part carries cannot be read")
    name = name or d["name"] or "The " + KINDS[d["kind"]][0].lower()
    if verts is None and "inside" not in d:
        raise ValueError(f"{name}: its shape is needed")
    lids = [_flat(q["corners"]) for q in d["lids"]]
    gates = [carried.Gate(q["opens"], q["always"]) for q in d["lids"]]
    drum = None
    if d["kind"] == "DRUM":
        q = d["drum"]
        if "inside" in d:
            shape, axis = _made(*d["inside"], name), q["axis"]
        else:
            shape, axis = drum_of(verts, tris, q["axis"], q["at"], q["mouth"], name)
        out = q["out"] if float(np.dot(axis, q["axis"])) > 0 else -q["out"]     # (the axis was turned round towards the mouth)
        drum, gates = carried.Drum(tuple(axis), tuple(q["at"]), out, q["per_turn"]), None
    elif "inside" in d:
        shape = _made(*d["inside"], name, lids if d["inside"][0] == "walls" else ())
        gates = gates or None
    else:
        shape = Shape(verts, tris, d["up"], lids, name=name)
    return carried.Container(shape, kind or d["usual"], full, m3, gates, digs, drum, leftovers, name)


def _made(maker, numbers, name, lids=()):
    try:
        return MAKERS[maker](**{k: q for k, q in numbers.items() if k in MAKER_FIELDS[maker]}, name=name, **({"lids": lids} if len(lids) else {}))
    except carried.NoInside:
        raise
    except Exception as e:
        raise ValueError(f"{name}: its inside cannot be made from these numbers") from e


def _flat(corners):
    n = len(corners)
    return np.array(corners, float), np.array([(0, i, i + 1) for i in range(1, n - 1)])
