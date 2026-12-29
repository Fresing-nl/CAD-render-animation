"""Numbers and names somebody typed on a vehicle (task 0905b; no Blender). Everything here that is not typed is invented.

A choice of the sort ``spec.Text`` holds the text. Where it stands a module draws an empty strip (``strip``): the one material ``number`` writes the
vehicle's own text on it, so forty wagons with forty numbers are still one shape. ``numbers(sp)`` = what the material reads from the vehicle
(``fr_v_y1`` …), ``piece(texts)`` the same for one thing on it (a container's own number, ``fr_v_z1`` …). The company's name in its own letters and a logo
are pictures: ``blender/vehicle_marks.py``.
"""
from __future__ import annotations

import re
from functools import lru_cache

import numpy as np

SIGNS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ-./&+'():"          # only added to at the end: kept shapes and materials count in it
BASE = 48                                                        # signs and the empty one; four fit in one number of the material without loss
MOST = 20                                                        # signs in one text
SOURCES = ("number", "name", "own", "mark")                      # whose text a strip shows: the vehicle's number, its name, the thing's own number, its owner
INKS = ("auto", "white", "dark")                                 # auto: whatever can be read on the paint under it
CELL = (36, 64)                                                  # pixels of one sign; the letter is 56 high
PITCH, TALL = CELL[0] / 56, CELL[1] / 56                         # a sign's width and the strip's height by the letter's height


def codes(text) -> tuple:
    """((a, b, c), (d, e, how many)): the text for the material. A sign that is not known is left empty."""
    t = str(text or "").upper()[:MOST]
    n = [SIGNS.find(c) + 1 for c in t.ljust(MOST)]
    five = [float(((n[i] * BASE + n[i + 1]) * BASE + n[i + 2]) * BASE + n[i + 3]) for i in range(0, MOST, 4)]
    return tuple(five[:3]), (*five[3:], float(len(t)))


def strip(source: str, high: float, wide: float, at, out=(0.0, 1.0, 0.0), ink: str = "auto", left: bool = False, name="NUMBER", lift=.0012, on=None, bends: int = 1):
    """An empty strip for a text, letters ``high`` metres, at most ``wide`` (a longer text is made narrower). ``at`` = its middle – ``left``: its left end –
    at half the letters' height, ``out`` = the way it looks, so that it reads right from there. On a bent face ``on(points)`` gives the points of the skin
    nearest to flat ones and the way it looks there; the strip then has ``bends`` pieces, or is bent at these metres from ``at``."""
    from .kit import Part
    N = np.asarray(out, float) / np.linalg.norm(out)
    R = np.cross([0, 0, 1.0], N)
    R = R / np.linalg.norm(R)
    U, n = np.cross(N, R), max(1, round(wide / (high * PITCH)))
    a, b = (0.0, float(n)) if left else (-n / 2, n / 2)
    cuts = np.linspace(a, b, bends + 1) if isinstance(bends, int) else np.array([a, *sorted(c / (high * PITCH) for c in bends if a < c / (high * PITCH) < b), b])
    bends = len(cuts) - 1
    u, v = np.repeat(cuts, 2), np.tile([0.0, 1.0], bends + 1)
    P, Q = np.asarray(at, float) + (u * high * PITCH)[:, None] * R + ((v - .5) * high * TALL)[:, None] * U, np.tile(N, (len(u), 1))
    if on is not None:
        P, Q = on(P)
        if len(P) != len(u) or len(Q) != len(u):
            raise ValueError(f"{name}: the lettering does not fit on this surface")
    P = P + Q * lift
    k = 2 * np.arange(bends)[:, None]
    T = np.concatenate([k + [0, 2, 3], k + [0, 3, 1]])
    code = n * 32 + SOURCES.index(source) * 8 + 4 * left + INKS.index(ink)
    return Part(name, "number", P, T, Q, uv=np.stack([u, code + .02 + v * .96], 1))


def automatic(sp: dict) -> str:
    """The number of a vehicle nobody gave one: invented, the same each time for the same vehicle."""
    from . import spec as SP
    seed = sp.get("seed", 0)
    n = 1 + int(SP.draw(seed, "number") * 998) if seed else 1
    if sp.get("kind") == "rail_loco":
        return f"905 {n:03d}"
    if sp.get("kind") == "rail_wagon":
        return _checked(f"905 4556 {n:03d}-0")
    return f"905 {n:03d}"


def container(sp: dict, k: int) -> str:
    """The number of the ``k``-th thing on a wagon nobody gave one."""
    from . import spec as SP
    return _checked(f"FRSU {905000 + 1 + int(SP.draw(sp.get('seed', 0), 'container', k, sp.get('number') or '') * 998)} 0")


def numbers(sp: dict) -> dict:
    """What the material reads from the vehicle; {} for one that has no text."""
    from . import spec as SP
    have = {f.id for f in SP.fields(sp) if getattr(f, "sort", "") == "text"} & {"number", "name"}
    if not have:
        return {}
    a, b = codes(sp.get("number") or automatic(sp)), codes(sp.get("name") if "name" in have else "")
    return {"y1": a[0], "y2": a[1], "y3": b[0], "y4": b[1]}


def piece(says: dict) -> tuple:
    """The four numbers of a thing's own texts (``number``, ``mark``)."""
    return (*codes(says.get("number")), *codes(says.get("mark")))


# --------------------------------------------------------------------------------------------- counting up
def counted(text: str, n: int) -> str:
    """The number ``n`` further on: "905 001" -> "905 002". A check digit at the end is worked out again, letters stay; without digits a number is put behind it."""
    if n == 0:
        return text
    got = re.search(r"(\d{3,})([- ]?)(\d)$", text)
    # Without a separator only recognise full wagon and container numbers, leaving ordinary serials alone.
    if got and (got[2] or re.fullmatch(r"[0-9]{12}|[A-Za-z]{4} ?[0-9]{7}", text)) and text == _checked(text):
        k = got[1]
        return _checked(f"{text[:got.start()]}{(int(k) + n) % 10 ** len(k):0{len(k)}d}{got[2]}0")
    last = list(re.finditer(r"\d+", text))
    if not last:
        return f"{text} {n + 1}".strip()
    m = last[-1]
    return f"{text[:m.start()]}{int(m[0]) + n:0{len(m[0])}d}{text[m.end():]}"


def _checked(text: str) -> str:
    """With the right check digit at its end: a container's (four letters, six digits) or a wagon's."""
    t = re.sub(r"[^0-9A-Z]", "", text.upper())[:-1]
    if re.fullmatch(r"[A-Z]{4}\d{6}", t):
        value = {c: i for i, c in enumerate("0123456789A?BCDEFGHIJK?LMNOPQRSTU?VWXYZ") if c != "?"}
        return text[:-1] + str(sum(value[c] * 2 ** i for i, c in enumerate(t)) % 11 % 10)
    digits = [int(c) for c in t if c.isdigit()][::-1]
    total = sum(sum(divmod(d * (2 if i % 2 == 0 else 1), 10)) for i, d in enumerate(digits))
    return text[:-1] + str(-total % 10)


# --------------------------------------------------------------------------------------------- the signs' picture
_MORE = {"I": [[(.3, 0), (.3, 1)], [(.12, 1), (.48, 1)], [(.12, 0), (.48, 0)]], "J": [[(.58, 1), (.58, .2), (.4, 0), (.18, 0), (0, .18)]], "Q": [[(0, .2), (0, .8), (.2, 1), (.4, 1), (.6, .8), (.6, .2), (.4, 0), (.2, 0), (0, .2)], [(.36, .24), (.64, -.02)]],
         "Z": [[(0, 1), (.6, 1), (0, 0), (.6, 0)]], "&": [[(.62, 0), (.12, .72), (.16, .94), (.3, 1), (.44, .92), (.42, .72), (.06, .36), (.04, .12), (.2, 0), (.4, .04), (.62, .36)]],
         "+": [[(.06, .45), (.58, .45)], [(.32, .19), (.32, .71)]], "'": [[(.3, 1), (.3, .76)]], "(": [[(.44, 1.04), (.22, .75), (.22, .25), (.44, -.04)]], ")": [[(.2, 1.04), (.42, .75), (.42, .25), (.2, -.04)]],
         ":": [[(.3, .12), (.3, .14)], [(.3, .62), (.3, .64)]]}


@lru_cache(1)
def signs_picture() -> np.ndarray:
    """All signs side by side, the first is empty: h x w numbers 0 … 1, rows from the bottom up, above 0.5 = ink, with a soft edge (the distance to
    the stroke), so the material draws a sharp letter at any size."""
    from .machine_kit import _STROKES, _smooth
    w, h = CELL
    out = np.zeros((h, w * BASE))
    yy, xx = np.mgrid[0:h, 0:w] + .5
    for k, c in enumerate(SIGNS):
        lines = _MORE.get(c) or _STROKES[c]
        P = [np.array(_smooth(q, n=7)[0]) for q in lines]
        x = np.concatenate(P)[:, 0]
        wide = max(float(np.ptp(x)), .3)                             # drawn .60 wide and 1 high -> 22 x 48 pixels, M and W a little tighter
        s = np.array([min(37.0, 23.5 / wide), 48.0])
        mid = np.array([w / 2 - s[0] * (x.min() + x.max()) / 2, 8.0])
        d = np.full((h, w), 99.0)
        for q in P:
            q = q * s + mid
            for a, b in zip(q, q[1:]):
                ab = b - a
                t = np.clip(((xx - a[0]) * ab[0] + (yy - a[1]) * ab[1]) / max(ab @ ab, 1e-9), 0, 1)
                d = np.minimum(d, np.hypot(xx - a[0] - t * ab[0], yy - a[1] - t * ab[1]))
        out[:, w * (k + 1):w * (k + 2)] = np.clip(.5 - (d - 3.9) / 6, 0, 1)
    return out
