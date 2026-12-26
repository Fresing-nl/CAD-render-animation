"""Labels of the material picker's buttons (task 0410): whole names where they fit, two lines where they do not, and
never two buttons that read the same. No Blender – tested.

A button cannot wrap its own text, so a label is up to two lines, each drawn as one button of the same material
(``fresing.mat_pick`` / ``mat_use``), stacked without a gap. ``n`` is how many characters one line holds.
"""
from __future__ import annotations

import re

MIN_CHARS = 14        # a line is never narrower: the views take fewer, wider cells instead (a narrow side panel: 2)
Lines = tuple         # (line 1, line 2); line 2 is "" when the name fits on one line


def _wrap(text: str, n: int):
    """Break ``text`` at a space into two lines of at most ``n``; None when it does not fit."""
    if len(text) <= n:
        return text, ""
    cut = text.rfind(" ", 0, n + 1)
    if cut <= 0:
        return None
    a, b = text[:cut].rstrip(), text[cut + 1:].strip()
    return (a, b) if len(b) <= n else None


def _tail(text: str, n: int) -> str:
    """The end of ``text`` that fits ``n`` characters, from a word start where it can, with … in front."""
    if len(text) <= n:
        return text
    t = text[-(n - 1):]
    k = t.find(" ")
    if 0 <= k < len(t) // 2:
        t = t[k + 1:]
    return "…" + t.lstrip(" ,")


def _no_paren(text: str) -> str:
    return re.sub(r"\s*\([^)]*\)", "", text).strip()


def _candidates(name: str, n: int):
    """Label tries from the most complete to the shortest: the whole name, without the bracket, head + tail."""
    yield _wrap(name, n)
    short = _no_paren(name)
    if short and short != name:
        yield _wrap(short, n)
    head = name[:n].rstrip(" ,")
    cut = name.rfind(" ", 0, n + 1)
    if cut > 0:
        head = name[:cut].rstrip(" ,")
    yield head, _tail(name[len(head):].strip() or name, n)
    yield name[:n].rstrip(" ,"), _tail(name, n)


def lines(name: str, n: int) -> Lines:
    """One name as up to two lines of at most ``n`` characters (the first try that fits)."""
    n = max(MIN_CHARS, int(n))
    for c in _candidates(name, n):
        if c is not None:
            return c
    return name[:n], ""


def unique(names, n: int) -> list:
    """The labels of a whole view at once: ``lines`` for each, but where two labels would be equal the ones that were
    cut take the next, longer-kept try, then the end of the name; names that are equal as a whole get a number."""
    n = max(MIN_CHARS, int(n))
    names = list(names)
    seen: dict = {}
    base = []
    for nm in names:                        # equal whole names (two entries called alike) read "… (2)"
        k = seen.get(nm, 0) + 1
        seen[nm] = k
        base.append(nm if k == 1 else f"{nm} ({k})")
    tries = [list(_candidates(nm, n)) for nm in base]
    pick = [0] * len(base)
    out = []
    for _ in range(5):
        out = []
        for i, t in enumerate(tries):
            c = None
            for j in range(pick[i], len(t)):
                if t[j] is not None:
                    c, pick[i] = t[j], j
                    break
            out.append(c if c is not None else (base[i][:n], ""))
        groups: dict = {}
        for i, c in enumerate(out):
            groups.setdefault(c, []).append(i)
        clash = [ix for ix in groups.values() if len(ix) > 1]
        if not clash:
            return out
        for ix in clash:
            for i in ix:
                pick[i] = min(pick[i] + 1, len(tries[i]) - 1)
    return out


def chars_for(width_px: float, columns: int, scale: float, spare: int = 3) -> int:
    """How many characters one line of a cell holds: its share of ``width_px`` at ~7 px a character, less the star /
    cross beside it (``spare``)."""
    return int(width_px / max(1, columns) / (scale or 1.0) / 7.0) - spare


def columns_for(width_px: float, wanted: int, scale: float, spare: int = 3) -> int:
    """At most ``wanted`` columns, fewer when a line would drop below ``MIN_CHARS`` (a narrow panel gets wide cells)."""
    n = max(1, int(wanted))
    while n > 1 and chars_for(width_px, n, scale, spare) < MIN_CHARS:
        n -= 1
    return n
