"""The picture sheet of a printed model (task 0871, point 8): what each piece is, what to buy, how it goes together.
A PDF of A4 pages (``core/pdf``) with plain shaded pictures (``print_files.picture``). No Blender."""

from __future__ import annotations

import math

import numpy as np

from . import pdf, print_files as files
from . import print_joints as pj
from .print_fit import LOSS
from .print_solid import as_mesh, box_of
from .words import plural

W, H = pdf.A4
EDGE = 12.0
AMBER = (0.7, 0.3, 0.05)
INK, SOFT, LINE = (0.1, 0.11, 0.12), (0.42, 0.44, 0.47), (0.8, 0.82, 0.84)
STYLE = {"HINGE": "Hinge", "LOOSE": "Loose pivot", "TURNTABLE": "Turntable", "SLIDE": "Slide", "THREAD": "On a thread",
         "AXLE": "Wheel on an axle"}


def _put(doc, page, img, x, y, w, h) -> None:
    page.image(doc.add_image(np.ascontiguousarray(img).tobytes(), img.shape[1], img.shape[0]), x, y, w, h)


def _head(doc, title: str, right: str) -> tuple:
    p = doc.page(pdf.A4)
    p.text(EDGE, H - 16, title, 15, True, colour=INK)
    p.text(W - EDGE, H - 16, right, 9, align="right", colour=SOFT)
    p.line((EDGE, H - 19), (W - EDGE, H - 19), stroke=LINE)
    return p, H - 26


def _lines(p, x, y, text, width, size=8.5, bold=False, fill=INK) -> float:
    for row in pdf.wrap(text, width, size, bold):
        p.text(x, y, row, size, bold, colour=fill)
        y -= size * 0.47
    return y


def range_words(j: dict) -> str:
    if j["style"] == "THREAD":
        return ""
    if j["lo"] is None or j["hi"] is None or not j["stops"]:
        return "turns all the way round"
    if j["kind"] == "TURN":
        return f"{math.degrees(j['lo']):+.0f}° to {math.degrees(j['hi']):+.0f}° from the pose shown"
    return f"{j['lo']:+.1f} to {j['hi']:+.1f} mm from the pose shown"


def joint_picture(res: dict, m, w: int, h: int):
    """The two sides pulled apart, the pin beside its hole."""
    q = m.link
    P, C = res["bodies"].get(q.parent), res["bodies"].get(q.child)
    if P is None or C is None:
        return None
    o, d = np.asarray(q.origin, float), np.asarray(q.axis, float) / np.linalg.norm(q.axis)
    r = 2.4 * max(m.eye, 5.0)
    lo, hi = o - r, o + r
    if m.style == "THREAD":
        a, b = box_of(m.add[q.parent]), box_of(m.add[q.child])
        lo, hi = np.minimum(a[0], b[0]) - 6, np.maximum(a[1], b[1]) + 6
    a, b = pj.cut_to(P, lo, hi), pj.cut_to(C, lo, hi)
    out = d * 0.0
    if m.style in ("HINGE", "LOOSE") and q.child in m.add:
        c = sum(box_of(m.add[q.child])) / 2 - o
        c = c - d * (c @ d)
        if np.linalg.norm(c) < 0.2:
            c = o - sum(box_of(m.add[q.parent])) / 2
            c = c - d * (c @ d)
        out = c / max(np.linalg.norm(c), 1e-6) * 1.5 * m.eye
    elif m.style == "TURNTABLE":
        c = sum(box_of(C)) / 2 - sum(box_of(P)) / 2
        out = d * math.copysign(0.7 * m.eye + 3, c @ d)
    elif m.style == "SLIDE":
        out = np.asarray(m.lie) * (0.8 * m.eye)
    ms = [(*as_mesh(a), (0.72, 0.74, 0.77)), (*as_mesh(b.translate(tuple(out))), (0.95, 0.62, 0.12))]
    if m.style != "THREAD" and not m.place:
        pin = pj.disc(1.0, 0, max(6.0, 1.3 * m.eye), 24) + pj.disc(1.9, -2.0, 0, 24)
        s = 1.0
        view = np.asarray(files.VIEW)
        axis = np.asarray(m.lie if m.style == "SLIDE" else d, float)
        if axis @ view < 0:
            s = -1.0
        pin = pj.moved(pin, pj.frame(o + axis * s * (r * 0.9 + (0.7 * m.eye if m.style == "TURNTABLE" else 0)), -axis * s))
        ms.append((*as_mesh(pin), (0.25, 0.27, 0.3)))
    return files.picture(ms, w, h)


def write(path: str, res: dict, table: list) -> None:
    from .print_model import DENSITY
    st = res["settings"]
    doc = pdf.Document(f"{st['name']} 1:{st['ratio']:g}", subject="Model for 3D printing")
    right = f"scale 1 : {st['ratio']:g}  ·  {st['printer_name']}"
    model = [p for p in res["pieces"] if p.body >= -1]
    ms = [(*as_mesh(p.solid), files.screen(p.colour)) for p in model]
    # ---- the model, sizes, what to buy
    p, y = _head(doc, st["name"], right)
    _put(doc, p, files.picture(ms, 1100, 780), EDGE, y - 118, 166, 118)
    x = 186.0
    lo = np.min([box_of(q.solid)[0] for q in model], 0)
    hi = np.max([box_of(q.solid)[1] for q in model], 0)
    s = hi - lo
    mat = DENSITY[st["kind"]][1]
    rows = [("Size", f"{s[0]:.0f} × {s[1]:.0f} × {s[2]:.0f} mm"),
            ("Pieces", f"{len(table)} on {plural(res['beds'], 'bed')}"),
            ("Weight", f"about {sum(t['grams'] for t in table):.0f} g of {mat}"
                       + (f" ({st['infill']:g} % filling)" if st["kind"] == "FILAMENT" else "")),
            ("Gap in the joints", f"{st['gap']:g} mm"), ("Room round glued pieces", f"{st['fit']:g} mm")]
    for a, b in rows:
        p.text(x, y - 4, a, 8.5, colour=SOFT)
        p.text(x + 42, y - 4, b, 8.5, True, colour=INK)
        y -= 6.2
    by: dict = {}
    for t in table:
        by[t["colour"]] = by.get(t["colour"], 0.0) + t["grams"]
    y -= 3
    p.text(x, y - 4, "Colours", 10, True, colour=INK)
    y -= 7
    for c, g in sorted(by.items(), key=lambda e: -e[1])[:9]:
        rgb = tuple(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))
        p.rect(x, y - 4.6, 7, 4, fill=rgb, stroke=LINE)
        p.text(x + 10, y - 4, f"{c}   {g:.0f} g", 8.5, colour=INK)
        y -= 5.4
    y -= 3
    p.text(x, y - 4, "To buy", 10, True, colour=INK)
    y -= 9
    for what, n in sorted(res["bought"].items()) or [("nothing", 0)]:
        y = _lines(p, x, y, f"{n} × {what}" if n else what, W - EDGE - x, 8.5)
        y -= 0.8
    y = 60.0
    p.text(EDGE, y, "In this order", 10, True, colour=INK)
    y -= 6
    steps = ["Print “Gap test” first (one to one and a half hours). Turn each disc with a small screwdriver, try the peg and your real screw or "
             "pin in every hole. Type the smallest gap where all of them move freely in the app's window and make the model again. "
             "Then one joint of the model, before the big pieces.",
             ("Print the beds; a bed's name says its colour and its filling. Layer" if st["two"] else "Print the beds. Layer")
             + f" 0.12–0.16 mm, 3–4 walls, {st['infill']:g} % filling; small eyes and booms 100 %. "
             "Supports only from the bed, and by hand where a slot must stay free." if st["kind"] == "FILAMENT" else
             "Print the pieces as they lie in the files.",
             "Try every joint without glue first, from the ground up: see the joints' page. Where it says so, put a joint "
             "together before the other pieces are glued on.",
             "Glue the pieces of one body as the pieces' pages say: each has a shallow pocket in the piece it goes into. No glue "
             "near faces that move past each other."]
    for i, t in enumerate(steps, 1):
        p.text(EDGE, y, f"{i}", 8.5, True, colour=INK)
        y = _lines(p, EDGE + 6, y, t, 160, 8.5) - 1.4
    # ---- the joints
    n = 6
    for k in range(0, len(res["made"]), n):
        p, y0 = _head(doc, "The joints", right)
        for i, m in enumerate(res["made"][k:k + n]):
            j = res["joints"][k + i]
            cw, ch = (W - 2 * EDGE) / 3, 84.0
            x, y = EDGE + (i % 3) * cw, y0 - (i // 3) * ch
            img = joint_picture(res, m, 520, 300)
            if img is not None:
                _put(doc, p, img, x, y - 46, cw - 6, (cw - 6) * 300 / 520)
            y -= 52
            p.text(x, y, f"{j['name']} – {STYLE[j['style']].lower()}", 9, True, colour=INK)
            y -= 4.6
            t = range_words(j)
            if j["style"] != "THREAD":
                t += (f"; smallest room in the files {j['least']:.2f} mm, {max(0.0, j['least'] - LOSS):.2f} when the printer makes "
                      f"it {LOSS:g} mm tighter. ") if j["least"] is not None else ". "
                t += (f"Eye Ø{j['eye']:.1f} mm" if j["style"] != "SLIDE" else f"Slot {j['eye']:.1f} mm wide, never file it wider; the "
                      f"screw's head lies on {j['hold'][0]:.1f} mm² (at least {j['hold'][1]:.1f} with the printer {LOSS:g} mm off)")
                if j["was"] and j["eye"] > 1.02 * j["was"]:
                    t += f", {j['eye'] / j['was']:.1f} × what the scale gives ({j['was']:.1f} mm)"
                t += ". "
            y = _lines(p, x, y, t + j["how"][:1].upper() + j["how"][1:] + "." + (f" {j['note'][:1].upper()}{j['note'][1:]}."
                                                                                if j["note"] else ""), cw - 8, 7.8, fill=INK)
            if j.get("warn"):
                y = _lines(p, x, y, "Look at this: " + j["warn"] + ".", cw - 8, 7.8, fill=AMBER)
    # ---- the pieces
    n = 15
    order = [t for t in table]
    by_name = {id(t): q for t, q in zip(table, res["pieces"])}
    for k in range(0, len(order), n):
        p, y0 = _head(doc, "The pieces, as they lie on the printer", right)
        for i, t in enumerate(order[k:k + n]):
            q = by_name[id(t)]
            cw, ch = (W - 2 * EDGE) / 5, 57.0
            x, y = EDGE + (i % 5) * cw, y0 - (i // 5) * ch
            V, T = as_mesh(pj.moved(q.solid, q.turn))
            _put(doc, p, files.picture([(V, T, files.screen(q.colour))], 300, 190), x, y - 32, cw - 4, (cw - 4) * 190 / 300)
            y = _lines(p, x, y - 35.5, f"{t['order']}. {t['name']}", cw - 4, 7.6, True)
            y = _lines(p, x, y, f"{t['size'][0]:g} × {t['size'][1]:g} × {t['size'][2]:g} mm, {t['grams']:g} g, bed {t['plate']}",
                       cw - 4, 6.8, fill=SOFT)
            if t["into"]:
                y = _lines(p, x, y, f"glue onto: {t['into']}", cw - 4, 6.8, fill=INK)
            for note in t["notes"][:2]:
                y = _lines(p, x, y, note, cw - 4, 6.4, fill=(0.7, 0.3, 0.05))
    # ---- what was changed
    words = {"stand": "How it stands", "joint": "Joints", "bump": "Look at this", "deep": "Look at this",
             "thin": "Look at this", "pin": "Pins", "lost": "Left out", "left": "Left out", "small": "Left out (too small)",
             "thick": "Made thicker", "sheet": "Made thicker", "hole": "Closed", "mend": "Mended", "joined": "Printed in one",
             "held": "Held by a bridge", "loose": "Look at this"}
    groups: dict = {}
    for kind, _name, text in res["notes"]:
        groups.setdefault(words.get(kind, "Look at this"), []).append(text)
    p, y = _head(doc, "What was changed or left out", right)
    x, cw = EDGE, (W - 2 * EDGE) / 2 - 5

    def room(need):
        nonlocal p, x, y
        if y < EDGE + need:
            if x == EDGE:
                x, y = EDGE + cw + 10, H - 26
            else:
                p, y = _head(doc, "What was changed or left out", right)
                x = EDGE
    for title in sorted(groups, key=lambda g: list(words.values()).index(g)):
        room(16)
        p.text(x, y - 2, title, 9.5, True, colour=INK)
        y -= 7
        for t in dict.fromkeys(groups[title]):
            room(5 + 4 * len(pdf.wrap(t, cw, 8)))
            y = _lines(p, x, y, t, cw, 8) - 0.8
        y -= 3
    doc.write(path)
