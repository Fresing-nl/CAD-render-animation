"""The review's card bar over the 3D view, without Blender (task 0779, study 0749 sections 4–6).

* ``layout(card, width, s, text_w)`` = where every piece of the card lies (pixels from the card's bottom left): the
  drawing, a press and the tests all read this one answer.
* ``hit(lay, x, y)`` = the piece under a point, ``side(…)`` = above or below the model, whichever covers fewer of the
  parts that move, ``KEYS`` = what a key does on the card now.
* ``parse`` = a typed value -> the stored value (° -> radians, mm -> metres), ``day`` / ``fallen`` = a mark in words.

A card is plain data (``blender/review_marks.card``):
{"i", "n", "title", "sub", "state", "state_level", "locked", "small", "slider": None | {"at", "lo", "hi", "now"},
 "playing", "no_move": why there is no test move, "fields": [{"id", "words", "now", "on"}], "box": the text in the box,
 "typing", "try": "" | what is tried, "no_try": why nothing can be tried, "checks": [{"level", "says"}], "said",
 "checked": bool, "deep": bool, "busy": bool}
"""

from __future__ import annotations

import datetime

from . import units

PAD, GAP = 10.0, 6.0
ROW, BTN = 24.0, 22.0
LINE = 17.0
SIZE, BIG, SMALL = 12.0, 14.0, 11.0
WIDEST, NARROWEST = 920.0, 330.0
CHECK_LINES = 3                 # lines kept for the checks: the bar keeps its height from motion to motion
MARGIN = 10.0

# what the line at the bottom says while the mouse is over a piece of the card (drawn buttons have no tooltip)
HINTS = {
    "back": "The motion before this one (←)",
    "next": "The next motion (→)",
    "close": "Closes the card. The list on the left stays",
    "small": "Makes the card small, or whole again, when it is in the way",
    "play": "Moves the model through the motion once and puts it back where it stood",
    "slider": "Drag to move the model through the motion. Let go and it goes back where it stood",
    "box": "Click and type a value (T), then Enter: the model takes it at once, nothing counts until Apply",
    "try": "Tries the typed value on the model. Nothing counts until Apply",
    "apply": "Keeps the tried value (Enter)",
    "reset": "Puts the value from before back (Esc)",
    "mark": "You looked at this motion and it is right. The mark falls off by itself when the motion changes",
    "check": "Moves this motion at 5 to 8 places and looks for clashes and parts left behind (a few seconds)",
}
FIELD_HINT = "Click to try another value for it"
SWITCH_HINT = "Click to try it the other way. Nothing counts until Apply"
KEY_LINE = "← →  back / next     T  type a value     Enter  apply, or checked and next     Esc  reset"
KEY_LINE_LOCKED = "← →  back / next"


def cut(text: str, width: float, size: float, text_w) -> str:
    """``text`` cut to ``width`` with "…"."""
    if text_w(text, size) <= width:
        return text
    lo, hi = 0, len(text)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if text_w(text[:mid].rstrip() + "…", size) <= width:
            lo = mid
        else:
            hi = mid - 1
    return text[:lo].rstrip() + "…" if lo else ""


def wrapped(text: str, width: float, size: float, text_w) -> list:
    """``text`` on as many lines as it takes at ``width``."""
    out, line = [], ""
    for word in text.split():
        more = f"{line} {word}" if line else word
        if line and text_w(more, size) > width:
            out.append(line)
            line = word
        else:
            line = more
    return out + [line] if line or not out else out


def width_of(free: float, s: float) -> float:
    return max(NARROWEST * s, min(WIDEST * s, free - 2 * MARGIN * s))


def layout(card: dict, width: float, s: float, text_w) -> dict:
    """{"w", "h", "items"}: items = {"id", "kind": text | button | box | slider | dot, "x", "y", "w", "h", "text",
    "size", "tone": text | grey | try | fine | look | problem, "main", "on", "off"} – y up from the card's bottom."""
    items: list = []
    pad, gap = PAD * s, GAP * s
    right = width - pad

    def bw(text):
        return text_w(text, SIZE * s) + 16 * s

    def add(id, kind, x, top, w, h, text="", size=SIZE, tone="text", **more):
        items.append({"id": id, "kind": kind, "x": x, "top": top, "w": w, "h": h, "text": text, "size": size * s,
                      "tone": tone, "main": False, "on": False, "off": False, **more})
        return x + w

    def words(x, top, text, w, size=SIZE, tone="text", h=ROW):
        t = cut(text, w, size * s, text_w) if w > 0 else ""
        if t:
            add("", "text", x, top, text_w(t, size * s), h * s, t, size, tone)
            return x + text_w(t, size * s)
        return x

    # line 1: back, where in the list, next, the motion, its mark, small, close
    top = pad
    x = add("back", "button", pad, top, BTN * s, BTN * s, "‹", BIG, off=card["i"] <= 1)
    count = f"{card['i']} of {card['n']}" if card["i"] else f"– of {card['n']}"
    x = words(x + gap, top, count, 90 * s, tone="grey", h=BTN)
    x = add("next", "button", x + gap, top, BTN * s, BTN * s, "›", BIG, off=card["i"] >= card["n"])
    r = right - BTN * s
    add("close", "button", r, top, BTN * s, BTN * s, "×", BIG)
    r -= BTN * s + 3 * s
    add("small", "button", r, top, BTN * s, BTN * s, "+" if card["small"] else "–", BIG)
    if not card["locked"] and card["state"]:
        t = cut(card["state"], (r - x) * 0.45, SIZE * s, text_w)
        r -= text_w(t, SIZE * s) + 10 * s
        add("state", "text", r, top, text_w(t, SIZE * s), BTN * s, t, SIZE, card["state_level"] or "grey")
    x = words(x + 10 * s, top, card["title"], r - x - 20 * s, BIG, h=BTN)
    words(x + 10 * s, top, card["sub"], r - x - 20 * s, SIZE, "grey", h=BTN)
    top += BTN * s + gap

    # line 2: the test move
    if card["slider"] is None:
        words(pad, top, card["no_move"], width - 2 * pad, tone="grey", h=BTN)
    else:
        sl = card["slider"]
        x = add("play", "button", pad, top, bw("Stop the move"), BTN * s,
                "Stop the move" if card["playing"] else "Test move", on=card["playing"], off=card["busy"])
        lo_w, hi_w = text_w(sl["lo"], SMALL * s), text_w(sl["hi"], SMALL * s)
        now_w = max(text_w(sl["now"], SIZE * s), 60 * s)
        x = words(x + 10 * s, top, sl["lo"], lo_w + 1, SMALL, "grey", h=BTN)
        sw = max(60 * s, right - now_w - 10 * s - hi_w - 8 * s - (x + 8 * s))
        add("slider", "slider", x + 8 * s, top, sw, BTN * s, at=min(max(sl["at"], 0.0), 1.0), off=card["busy"])
        x = words(x + 16 * s + sw, top, sl["hi"], hi_w + 1, SMALL, "grey", h=BTN)
        words(x + 10 * s, top, sl["now"], right - x - 10 * s, SIZE, h=BTN)
    top += BTN * s + gap

    if not card["locked"] and not card["small"]:
        # line 3 (and 4): what can be tried
        x = pad
        lines = 1
        for f in card["fields"]:
            text = f"{f['words']}  {f['now']}" if f["now"] else f["words"]
            text = cut(text, width - 2 * pad - 16 * s, SIZE * s, text_w)
            w = bw(text)
            if x + w > right and x > pad:
                if lines == 2:
                    break
                lines += 1
                x, top = pad, top + BTN * s + 4 * s
            x = add("field:" + f["id"], "button", x, top, w, BTN * s, text, on=f["on"], off=card["busy"]) + 5 * s
        if not card["fields"]:
            words(pad, top, card["no_try"] or "Nothing to try on this motion", width - 2 * pad, tone="grey", h=BTN)
        top += (BTN * s + 4 * s) * (3 - lines) - 4 * s + gap
    if not card["locked"] and (not card["small"] or card["try"]):
        x = pad
        if not card["small"]:
            x = add("box", "box", x, top, 110 * s, BTN * s, card["box"], on=card["typing"],
                    off=card["box"] == "" and not card["typing"]) + gap
            x = add("try", "button", x, top, bw("Try"), BTN * s, "Try", off=not card["typing"]) + gap
        x = add("apply", "button", x, top, bw("Apply"), BTN * s, "Apply", main=bool(card["try"]),
                off=not card["try"]) + gap
        x = add("reset", "button", x, top, bw("Reset"), BTN * s, "Reset", off=not card["try"]) + gap
        if not card["small"]:
            t = "Checked – next"
            if x + bw(t) > right:                         # a narrow view: a line of its own
                top += BTN * s + 4 * s
            add("mark", "button", right - bw(t), top, bw(t), BTN * s, t, main=not card["try"] and not card["checked"],
                off=bool(card["try"]) or card["busy"])
        top += BTN * s + gap

    # what the checks say
    if not card["locked"] and not card["small"]:
        t = "Checking…" if card["busy"] else "Check this motion"
        bx = right - bw(t)
        add("check", "button", bx, top, bw(t), BTN * s, t, off=card["busy"] or bool(card["try"]))
        left = CHECK_LINES
        room = bx - pad - 26 * s
        checks = card["checks"]
        for i, c in enumerate(checks):
            if left <= 0:
                break
            ls = wrapped(c["says"], room, SIZE * s, text_w)
            more = len(checks) - i - 1
            if len(ls) > left:
                ls = ls[:left]
                ls[-1] = cut(ls[-1] + " …more in the list", room, SIZE * s, text_w)
            elif len(ls) == left and more:
                ls[-1] = cut(ls[-1], room - 80 * s, SIZE * s, text_w) + f"  (+{more} more)"
            y = top + (CHECK_LINES - left) * LINE * s
            add("", "dot", pad, y, 12 * s, LINE * s, tone=c["level"])
            for k, line in enumerate(ls):
                add("", "text", pad + 18 * s, y + k * LINE * s, text_w(line, SIZE * s), LINE * s, line, SIZE)
            left -= len(ls)
        top += CHECK_LINES * LINE * s + gap

    # the line that says something: what is tried, what just happened
    if card["try"]:
        words(pad, top, "TRY – not counted yet: " + card["try"], width - 2 * pad, tone="try", h=LINE)
    else:
        words(pad, top, card["said"], width - 2 * pad, h=LINE)
    top += LINE * s
    if not card["small"]:
        hint = card.get("hint") or (KEY_LINE_LOCKED if card["locked"] else KEY_LINE)
        words(pad, top, hint, width - 2 * pad, SMALL, "grey", h=LINE)
        top += LINE * s
    h = top + pad * 0.6
    for it in items:
        it["y"] = h - it.pop("top") - it["h"]
    return {"w": width, "h": h, "items": items}


PROPOSAL_LINES = 4              # lines kept for what a card proposes: the bar keeps its height from card to card
PROPOSAL_HINTS = {
    "p_back": "The card before this one (←)",
    "p_next": "The next card (→)",
    "p_close": "Closes the card. It stays in the list and keeps waiting",
    "p_accept": "Writes these values into the project (Enter). Ctrl+Z takes them back",
    "p_skip": "Leaves the project as it is; the card goes out of the way",
    "p_all": "Accepts every waiting card of this request in its order, one undo step each. It stops at a problem",
}
PROPOSAL_KEYS = "← →  back / next     Enter  accept     Ctrl+Z  takes an accepted card back"


def proposal_layout(card: dict, width: float, s: float, text_w) -> dict:
    """The card of a helper's proposal (task 0780), as ``layout`` gives a motion's: the same items, drawn and pressed
    the same way. ``card`` = ``blender/review_proposals.model``: {"i", "n", "by", "ask", "why", "state", "waits",
    "lines": [{"text", "was"}], "checks", "said", "all": how many cards of the request wait (0 = this one only),
    "hint"}."""
    items: list = []
    pad, gap = PAD * s, GAP * s
    right = width - pad

    def bw(text):
        return text_w(text, SIZE * s) + 16 * s

    def add(id, kind, x, top, w, h, text="", size=SIZE, tone="text", **more):
        items.append({"id": id, "kind": kind, "x": x, "top": top, "w": w, "h": h, "text": text, "size": size * s,
                      "tone": tone, "main": False, "on": False, "off": False, **more})
        return x + w

    def words(x, top, text, w, size=SIZE, tone="text", h=LINE):
        t = cut(text, w, size * s, text_w) if w > 0 else ""
        if t:
            add("", "text", x, top, text_w(t, size * s), h * s, t, size, tone)
            return x + text_w(t, size * s)
        return x

    # line 1: back, where in the request, next, who proposes, its state, close
    top = pad
    x = add("p_back", "button", pad, top, BTN * s, BTN * s, "‹", BIG, off=card["i"] <= 1)
    x = words(x + gap, top, f"{card['i']} of {card['n']}", 90 * s, tone="grey", h=BTN)
    x = add("p_next", "button", x + gap, top, BTN * s, BTN * s, "›", BIG, off=card["i"] >= card["n"])
    r = right - BTN * s
    add("p_close", "button", r, top, BTN * s, BTN * s, "×", BIG)
    t = cut(card["state"], (r - x) * 0.4, SIZE * s, text_w)
    r -= text_w(t, SIZE * s) + 10 * s
    add("state", "text", r, top, text_w(t, SIZE * s), BTN * s, t, SIZE, "look" if card["waits"] else "grey")
    x = words(x + 10 * s, top, "Proposed", r - x - 20 * s, BIG, h=BTN)
    x = words(x + 10 * s, top, card["by"], r - x - 20 * s, SIZE, "grey", h=BTN)
    if card["ask"]:
        words(x + 10 * s, top, f"“{card['ask']}”", r - x - 20 * s, SIZE, "grey", h=BTN)
    top += BTN * s + gap

    # what it would change: each value, with what stands now
    room = width - 2 * pad
    left = PROPOSAL_LINES
    for i, ln in enumerate(card["lines"]):
        more = len(card["lines"]) - i - 1
        if left == 1 and more:
            words(pad, top + (PROPOSAL_LINES - left) * LINE * s, f"… and {more + 1} more values, in the list", room,
                  tone="grey")
            left = 0
            break
        if left <= 0:
            break
        y = top + (PROPOSAL_LINES - left) * LINE * s
        was_w = text_w(ln["was"], SIZE * s) + 14 * s if ln["was"] else 0.0
        end = words(pad, y, ln["text"], max(room - was_w, room * 0.5))
        if ln["was"]:
            words(end + 12 * s, y, ln["was"], right - end - 12 * s, tone="grey")
        left -= 1
    top += PROPOSAL_LINES * LINE * s + gap

    # what the checks say
    left = CHECK_LINES
    room -= 18 * s
    checks = card["checks"]
    for i, c in enumerate(checks):
        if left <= 0:
            break
        ls = wrapped(c["says"], room, SIZE * s, text_w)
        more = len(checks) - i - 1
        if len(ls) > left:
            ls = ls[:left]
            ls[-1] = cut(ls[-1] + " …more in the list", room, SIZE * s, text_w)
        elif len(ls) == left and more:
            ls[-1] = cut(ls[-1], room - 80 * s, SIZE * s, text_w) + f"  (+{more} more)"
        y = top + (CHECK_LINES - left) * LINE * s
        add("", "dot", pad, y, 12 * s, LINE * s, tone=c["level"])
        for k, line in enumerate(ls):
            add("", "text", pad + 18 * s, y + k * LINE * s, text_w(line, SIZE * s), LINE * s, line, SIZE)
        left -= len(ls)
    if not checks:
        words(pad, top, "No check says anything about this", room, tone="grey")
    top += CHECK_LINES * LINE * s + gap

    x = add("p_accept", "button", pad, top, bw("Accept"), BTN * s, "Accept", main=card["waits"],
            off=not card["waits"]) + gap
    x = add("p_skip", "button", x, top, bw("Skip"), BTN * s, "Skip", off=not card["waits"]) + gap
    t = f"Accept all {card['all']}" if card["all"] else "Accept all"
    add("p_all", "button", max(x, right - bw(t)), top, bw(t), BTN * s, t, off=not card["all"])
    top += BTN * s + gap

    words(pad, top, card["said"] or card["why"], width - 2 * pad)
    top += LINE * s
    words(pad, top, card.get("hint") or PROPOSAL_KEYS, width - 2 * pad, SMALL, "grey")
    top += LINE * s
    h = top + pad * 0.6
    for it in items:
        it["y"] = h - it.pop("top") - it["h"]
    return {"w": width, "h": h, "items": items}


def hit(lay: dict, x: float, y: float) -> dict | None:
    """The button, box or slider under a point of the card; {"id": "card"} on the card itself; None beside it. A
    greyed piece counts as the card (a press on it never reaches the model behind)."""
    if not (0 <= x <= lay["w"] and 0 <= y <= lay["h"]):
        return None
    for it in lay["items"]:
        if it["id"] and it["kind"] in ("button", "box", "slider") and it["x"] <= x <= it["x"] + it["w"] \
                and it["y"] <= y <= it["y"] + it["h"]:
            return dict(it, id="card") if it["off"] else it
    return {"id": "card"}


def hint_of(id: str, switch: bool = False) -> str:
    if id.startswith("field:"):
        return SWITCH_HINT if switch else FIELD_HINT
    return HINTS.get(id, "") or PROPOSAL_HINTS.get(id, "")


def slider_at(it: dict, x: float) -> float:
    return min(max((x - it["x"]) / max(1.0, it["w"]), 0.0), 1.0)


def _over(a, b) -> float:
    return max(0.0, min(a[2], b[2]) - max(a[0], b[0])) * max(0.0, min(a[3], b[3]) - max(a[1], b[1]))


def side(box, card_low, card_high, now: str = "") -> str:
    """"low" or "high": where the card covers less of the moving parts' picture ``box`` (all as x0, y0, x1, y1).
    It stays where it is (``now``) unless the other place is clearly better, so it does not jump while the view
    turns."""
    if box is None:
        return now or "low"
    low, high = _over(box, card_low), _over(box, card_high)
    if now == "high":
        return "low" if low < high * 0.7 or (low == 0 and high > 0) else "high"
    return "high" if high < low * 0.7 else "low"


# ------------------------------------------------------------------------------------------------ values and marks

_KIND = {"deg": "angle", "mm": "size"}


def parse(text: str, unit: str) -> float:
    """A typed value -> the value as it is stored: "80" or "80°" -> radians, "120", "0.12 m" or "4 in" -> metres,
    seconds, % and ratios as they are. A comma reads as a point. Raises ValueError in words."""
    t = str(text).strip()
    if unit in _KIND:
        try:
            return units.read(t.replace("°", " deg"), _KIND[unit], choice=units.METRIC_CHOICE)
        except units.ReadError as exc:
            raise ValueError(str(exc)) from None
    t = t.rstrip("%s ").replace(",", ".")
    try:
        v = float(t)
    except ValueError:
        raise ValueError(f"'{text.strip()}' is not a number" if t else "Type a number") from None
    if v != v or v in (float("inf"), float("-inf")):
        raise ValueError(f"'{text.strip()}' is not a number")
    return v


def day(stamp: str, today: datetime.date | None = None) -> str:
    """"2026-12-12T09:31:00Z" -> "12 Dec" ("12 Dec 2025" for another year)."""
    try:
        d = datetime.datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
    except ValueError:
        return ""
    if d.tzinfo is not None:
        d = d.astimezone()
    today = today or datetime.date.today()
    months = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
    return f"{d.day} {months[d.month - 1]}" + (f" {d.year}" if d.year != today.year else "")


_CUT = " is no longer checked: "


def fallen(says: str, when: str = "") -> str:
    """'The joint "Boom" is no longer checked: its limits changed' -> 'Its limits changed since you checked it on 12
    Dec' (the row and the card already carry the name)."""
    why = says.split(_CUT, 1)[1] if _CUT in says else says
    return why[:1].upper() + why[1:] + " since it was checked" + (f" on {when}" if when else "")
