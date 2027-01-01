"""The printed lift plan as a PDF (task 0412, Lifting lane L7) – plain Python, no Blender: ``core/pdf`` pages with
``core/lifting_drawing``'s views.

* **Page 1**: the title, the lift's data (crane, chart, load, rigging, limits, where it was checked), the 3D picture
  (when the app rendered one), every check with its worst value and moment, the steps in one table (radius, hook and
  tip height, tail swing, crane use, clearance, the most loaded pad), the notes. Long tables go on to the next page.
* **One page per step**: the plan view and the side view to scale (1:N under each, with a scale bar), the step's
  numbers and the pads (size, reaction, pressure, use).
* **On every page** a title block like a drawing's: project, lift, crane, load, rigging, date, sheet k of n,
  "Prepared with Fresing Render", the approver's name (task 0533); a SAMPLE chart prints its mark on every page.
* **Sign-off** (task 0533, user tests L5): Prepared by / Checked by / Approved by, each with its name, date and room to
  sign, as three boxes on page 1 (``Info.signoff``; names and dates as typed, empty boxes to fill in by hand).

A4 or A3, landscape (``PAPERS``). Words: the app's plan words (``core/lifting``) – never "safe" or "approved".
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import lifting
from . import lifting_drawing as LD
from . import lifting_path as P
from . import pdf
from . import units as U

PAPERS = pdf.PAPERS
GREY = (0.45, 0.45, 0.45)
LINE = (0.7, 0.7, 0.7)
HEAD = (0.93, 0.94, 0.95)
RED_TEXT = (0.78, 0.12, 0.12)       # a use over 100 % (the window's red)
GREEN = (0.29, 0.45, 0.20)          # Fresing green for the title


# task 0803b: a note of the sheet and a line of the panel, only when the crane's load swings in the film
SWINGS = "The film shows the load swinging. All numbers on this plan are for a load that hangs still."


@dataclass
class Info:
    """What the sheet says about the lift (plain words, already in the project's units)."""

    title: str = "Lift plan"
    project: str = ""
    lift: str = ""
    crane: str = ""
    load: str = ""
    rigging: str = "none"
    date: str = ""
    version: str = ""
    lines: list = field(default_factory=list)      # [(label, value)] the lift's data
    rows: list = field(default_factory=list)       # [core.lifting_path.Row] the checks
    notes: list = field(default_factory=list)
    sample: bool = False
    picture: tuple | None = None                   # (rgb bytes, w, h) – the 3D picture
    picture_note: str = ""                         # why there is none
    units: object = "m"                            # task 0536k: the Units for outputs (``LD.sheet_units``)
    signoff: list = field(default_factory=lambda: [(r, "", "") for r in SIGN_ROLES])   # [(role, name, date)]
    gear: object = None                            # task 0547: a ``core.lifting_gear_list.Gear`` – the set's name + list
    hung: bool | None = None                       # task 0691: the load hangs on this crane's hook (None: not known)
    legs: list = field(default_factory=list)       # task 0691: the hang's legs [{name, force N, angle °, length m,
                                                   # planned N, taut}] – a table of leg forces and angles
    at_sea: str = ""                               # task 0833d: what is left out while the ship moves (under the gear list)
    ship: dict | None = None                       # task 0858e: a crane on a vessel: {"lines": [(label, words)], "rows":
                                                   # [(row, how its number came about, what it leaves out)]}
    legs_note: str = ""                            # task 0691: e.g. the hang is out of date


SIGN_ROLES = ("Prepared by", "Checked by", "Approved by")


def _ship(p, y: float, ship: dict, fs: float, W: float, bottom: float, new_page) -> tuple:
    """Ship and winch (task 0858e): what the ship's rows were worked out with, how each number came about – to follow by hand –
    and what it leaves out. Returns (page, y)."""
    if y - 40.0 < bottom:
        p, y = new_page(True)
    p.text(10.0, y, SHIP_TITLE, fs + 2.0, bold=True)
    y -= 2.0
    full = W - 20.0
    for title, cols, rows in (
            ("lines", [("Ship and winch", 34.0), ("Entered, read and measured", full - 34.0)], [list(r) for r in ship["lines"]]),
            ("rows", [("Row", 30.0), ("How it came about at its worst moment", (full - 30.0) * 0.48),
                      ("What it leaves out", (full - 30.0) * 0.52)], [list(r) for r in ship["rows"]])):
        while rows:
            n = len(rows)
            y, rows = table(p, 10.0, y, cols, rows, fs, bottom=bottom)
            if rows:
                p, y = new_page(True)
                if len(rows) < n:
                    p.text(10.0, y, SHIP_TITLE + " (continued)", fs + 2.0, bold=True)
                    y -= 2.0
        y -= 3.0
    return p, y - 1.0


SHIP_TITLE = "Ship and winch – the rows Chart at sea to Load's swing"


def signoff_boxes(page, x: float, top: float, width: float, signoff: list, size: float = 7.0) -> float:
    """Three boxes side by side from ``top`` down: each its role, the name and date typed (or empty, to write in), and
    room to sign. Returns the y under them."""
    h = 17.0
    w = width / 3.0
    for k, (role, name, date) in enumerate(list(signoff)[:3]):
        bx = x + k * w
        page.rect(bx, top - h, w - 2.0, h, stroke=(0, 0, 0), width=0.3)
        page.text(bx + 1.5, top - 3.2, role, size - 1.5, colour=GREY)
        page.text(bx + 1.5, top - 7.2, pdf.wrap(name or "Name:", w - 5.0, size)[0], size, bold=bool(name),
                  colour=(0, 0, 0) if name else GREY)
        page.text(bx + 1.5, top - 11.2, pdf.wrap(("Date: " + date) if date else "Date:", w - 5.0, size)[0], size,
                  colour=(0, 0, 0) if date else GREY)
        page.line((bx + 1.5, top - h + 2.5), (bx + w - 3.5, top - h + 2.5), stroke=LINE, width=0.2)
        page.text(bx + 1.5, top - h + 0.8, "signature", 4.5, colour=GREY)
    return top - h


def _approver(info) -> str:
    for role, name, date in info.signoff or ():
        if role == "Approved by" and name:
            return name + (f", {date}" if date else "")
    return ""


def _status_dot(page, x, y, status, r=1.1):
    page.circle((x, y), r, stroke=None, fill=LD.STATUS_RGB.get(status, LD.STATUS_RGB[lifting.NOT_CHECKED]))


def table(page, x: float, top: float, cols: list, rows: list, size: float = 7.0, bottom: float = 0.0,
          dots: list | None = None, marks: list | None = None) -> tuple:
    """A table from ``top`` down: ``cols`` [(title, width mm)], ``rows`` [[text]] (words wrap in their cell);
    ``dots`` a status per row (a coloured dot in the first cell); ``marks`` per row '' / 'weakest' (bold) / 'bad' (red,
    bold) – task 0547. Stops above ``bottom``: returns (the y under the
    table, the rows that did not fit)."""
    lead = size * 1.2 / pdf.MM
    pad = 0.9
    width = sum(w for _t, w in cols)
    hh = lead + 2 * pad
    page.rect(x, top - hh, width, hh, stroke=None, fill=HEAD)
    cx = x
    for title, w in cols:
        page.text(cx + pad, top - pad - lead * 0.8, title, size, bold=True)
        cx += w
    y = top - hh
    page.line((x, y), (x + width, y), stroke=LINE, width=0.2)
    for i, row in enumerate(rows):
        cells = []
        for k, (_t, w) in enumerate(cols):
            room = w - 2 * pad - (2.8 if (k == 0 and dots) else 0.0)
            cells.append(pdf.wrap(str(row[k]) if k < len(row) else "", room, size))
        h = max(len(c) for c in cells) * lead + 2 * pad
        if y - h < bottom:
            return y, rows[i:]
        cx = x
        for k, (_t, w) in enumerate(cols):
            tx = cx + pad
            if k == 0 and dots:
                _status_dot(page, cx + pad + 1.1, y - pad - lead * 0.5, dots[i])
                tx += 2.8
            mk = marks[i] if marks and i < len(marks) else ""
            kw = {"bold": True, "colour": RED_TEXT} if mk == "bad" else {"bold": True} if mk == "weakest" else {}
            page.lines(tx, y - pad - lead * 0.8, cells[k], size, lead=lead, **kw)
            cx += w
        y -= h
        page.line((x, y), (x + width, y), stroke=LINE, width=0.2)
    return y, []


def title_block(page, info: Info, sheet: int, sheets: int, scales: str = "") -> tuple:
    """The title block in the page's bottom right corner; returns its box (x, y, w, h)."""
    W, H = page.w, page.h
    w = 130.0 if W < 400 else 160.0
    h = 31.0
    x, y = W - 10.0 - w, 10.0
    page.rect(x, y, w, h, stroke=(0, 0, 0), width=0.35)
    rows = [(("Project", info.project or "–"), ("Sheet", f"{sheet} of {sheets}")),
            (("Lift", info.lift or "–"), ("Date", info.date or "–")),
            (("Crane", info.crane or "–"), ("Load", info.load or "–")),
            (("Rigging", info.rigging or "–"), ("Scale", scales or "see each view")),
            (("Prepared with", f"Fresing Render {info.version}".strip()), ("Approved by", _approver(info)))]
    rh = h / len(rows)
    split = w * 0.62
    for i, (left, right) in enumerate(rows):
        ry = y + h - (i + 1) * rh
        if i:
            page.line((x, ry + rh), (x + w, ry + rh), stroke=(0, 0, 0), width=0.15)
        for (lab, val), cx, cw in ((left, x, split), (right, x + split, w - split)):
            page.text(cx + 1.2, ry + rh - 2.3, lab, 5.0, colour=GREY)
            v = pdf.wrap(val, cw - 2.4, 7.0)[0] if val else ""
            if len(pdf.wrap(val, cw - 2.4, 7.0)) > 1:
                v = v.rstrip() + "…"
            page.text(cx + 1.2, ry + 1.3, v, 7.0, bold=(lab in ("Lift", "Sheet")))
    page.line((x + split, y), (x + split, y + h), stroke=(0, 0, 0), width=0.15)
    if not _approver(info):
        page.text(x + split + 1.2, y + 1.3, "name · date · signature", 4.5, colour=GREY)
    # task 0536k: the units every number of the sheet is in, on the block's top edge
    page.text(x + w, y + h + 0.8, LD.legend(info.units), 5.0, align="right", colour=GREY)
    return x, y, w, h


def _sample(page) -> None:
    page.text(page.w / 2.0, page.h - 6.0, lifting.SAMPLE_PAGE_MARK, 9.0, bold=True, align="center",
              colour=LD.STATUS_RGB[lifting.RED])


def _head(page, text: str, sub: str = "") -> float:
    page.text(10.0, page.h - 14.0, text, 15.0, bold=True, colour=GREEN)
    if sub:
        page.text(10.0, page.h - 19.5, sub, 8.0, colour=GREY)
    return page.h - (23.0 if sub else 18.0)



def size_text(size, units: str) -> str:
    """"1.20 x 1.20 m" / "1 200 x 1 200 mm"."""
    a, b = (LD.length_text(x, units) for x in size)
    unit = " " + a.split(" ")[-1]
    if LD.sheet_units(units).unit("distance").key == "ft_in" or not b.endswith(unit):   # feet + inches: own marks
        return a + " x " + b
    return a[:-len(unit)] + " x " + b


def _pct(u) -> str:
    return "–" if u is None else f"{u * 100:.0f} %"


def clearance_text(m: dict, units: str, long: bool = False) -> str:
    """A step's clearance: the measured gap and what it is to; when nothing lies within the search, how far it
    looked (never a bare dash: 0483 B7 row 6)."""
    if m.get("clearance") is not None:
        return LD.length_text(m["clearance"], units) + (f" to {m['nearest']}" if long and m.get("nearest") else
                                                       f" ({m['nearest']})" if m.get("nearest") else "")
    if m.get("searched"):
        return "more than " + LD.length_text(m["searched"], units) + (" (nothing nearer)" if long else "")
    return "not measured"


def boom_text(m: dict, units: str) -> str:
    """"10.8 m, row 12 m": the boom and the chart row (the next longer radius) the step's crane use was read at."""
    if not m.get("boom"):
        return "–"
    return LD.length_text(m["boom"], units) + (f", row {LD.length_text(m['row'], units)}" if m.get("row") else "")


LEG_COLS = [("Leg", 14.0), ("Force", 34.0), ("Angle from vertical", 28.0), ("Length", 20.0), ("Planned for", 34.0)]
LEG_NOTE = ("Force: the leg's pull as hung (the legs' vertical parts add up to the load). Planned for: the force its "
            "check uses (3 or 4 legs: the C3 rule). Above 60° from vertical a leg is not rated.")


def force_words(newtons: float | None, units) -> str:
    """Task 0691: a leg force in the sheet's units, as a mass and as a force: "1.59 t (15.6 kN)"."""
    if newtons is None:
        return "–"
    from . import units_text as UT
    return (f"{LD.mass_text(newtons / lifting.G / 1000.0, units)} "
            f"({UT.kn(newtons / 1000.0, 1, choice=LD.sheet_units(units))})")


def leg_rows(legs: list, units) -> tuple:
    """Task 0691 (0664 choice 4): the sheet's sling-leg table – one row per leg of the hang: its force, its angle from
    vertical, its length, the force its check is planned for; and per row 'bad' (red) for a leg above 60°."""
    from . import units_text as UT
    rows, marks = [], []
    for lg in legs or ():
        a = lg.get("angle")
        slack = lg.get("taut") is False
        rows.append([str(lg.get("name", "")),
                     force_words(lg.get("force"), units) + (" – slack" if slack else ""),
                     "–" if a is None else UT.deg(float(a), 1, choice=LD.sheet_units(units))
                     + (" – not rated" if float(a) > lifting.MAX_LEG_ANGLE + lifting.EPS else ""),
                     LD.length_text(lg.get("length"), units),
                     force_words(lg.get("planned", lg.get("force")), units)])
        marks.append("bad" if a is not None and float(a) > lifting.MAX_LEG_ANGLE + lifting.EPS else "")
    return rows, marks


def gear_cells(rows: list, marks: list) -> list:
    """Task 0691 (0664 row 10): a gear row over 100 % says so in words too ("341 % – over"), not only in red."""
    out = []
    for r, mk in zip(rows, list(marks) + [""] * len(rows)):
        r = list(r)
        if mk == "bad" and len(r) > 2 and r[2] not in ("", "–"):
            r[2] = f"{r[2]} – over"
        out.append(r)
    return out


GEAR_NOT_HUNG = ("Use % here: the Lifting gear window's own figure for its load and leg angles. The sling and shackle "
                 "checks are worked out once the load hangs on the hook (8 Lifting plan > Rigging > Hang on the hook).")


def step_rows(steps_measures: list, units: str) -> list:
    rows = []
    for m in steps_measures:
        pads = [p for p in m["pads"] if p.get("pressure_kPa") is not None]
        worst = max(pads, key=lambda p: p["pressure_kPa"]) if pads else None
        rows.append([m["title"], "–" if m.get("frame") is None else f"{m['frame']:.0f}", boom_text(m, units),
                     LD.length_text(m["radius"], units), LD.length_text(m["hook_height"], units),
                     LD.length_text(m["tip_height"], units), LD.length_text(m["tail_swing"], units), _pct(m["use"]),
                     clearance_text(m, units),
                     (f"{LD.SHORT.get(worst['name'], worst['name'])} {LD.pressure_text(worst['pressure_kPa'], units)}"
                      if worst else "–")])
    return rows


STEP_COLS = [("Step", 40.0), ("Frame", 11.0), ("Boom, chart row", 26.0), ("Radius", 18.0), ("Hook", 18.0), ("Tip", 18.0), ("Tail swing", 18.0),
             ("Crane use", 15.0), ("Clearance", 40.0), ("Ground (worst pad)", 26.0)]


def sheet_pdf(info: Info, steps: list, paper: str = "A4") -> bytes:
    """The whole plan: page 1 (+ follow-on pages for long tables) and one page per step (``steps``: LD.Step). Every
    number in ``info.units`` (task 0536k: the gear list's too – ``units.using``)."""
    with U.using(LD.sheet_units(info.units)):
        return _sheet_pdf(info, steps, paper)


def _sheet_pdf(info: Info, steps: list, paper: str) -> bytes:
    size = PAPERS.get(paper, pdf.A4)
    W, H = size
    doc = pdf.Document(title=info.title, subject=info.lift)
    a3 = W > 400
    fs = 8.0 if a3 else 7.0
    # the views first: they set each step page's scales
    band = 33.0                                     # the bottom band: title block, step tables
    top_h = 24.0
    vbox_h = H - 10.0 - band - 4.0 - top_h
    plan_w = (W - 20.0) * 0.58
    side_w = (W - 20.0) - plan_w - 4.0
    views = []
    for st in steps:
        pv = LD.plan_view(st, (plan_w, vbox_h), info.units)
        sv = LD.side_view(st, (side_w, vbox_h), info.units)
        views.append((st, pv, sv))
    # page 1 and its follow-on pages
    pages = []

    def new_page(cont: bool = False):
        p = doc.page(size)
        pages.append(p)
        if info.sample:
            _sample(p)
        return p, _head(p, info.title + (" (continued)" if cont else ""), "" if cont else info.lift)

    p, y = new_page()
    tb_top = 10.0 + 31.0 + 3.0
    left_w = (W - 20.0) * (0.52 if info.picture else 1.0)
    y0 = y
    half = left_w / 2.0
    lead = fs * 1.25 / pdf.MM
    items = list(info.lines)
    for j in range(0, len(items), 2):
        tall = 1
        for c, (lab, val) in enumerate(items[j:j + 2]):
            cx = 10.0 + c * half
            p.text(cx, y, lab, fs - 1.0, colour=GREY)
            lines = pdf.wrap(val, half - 34.0, fs)
            p.lines(cx + 32.0, y, lines, fs, lead=lead)
            tall = max(tall, len(lines))
        y -= tall * lead + 0.6
    y -= 2.0
    if info.signoff:          # task 0533: Prepared / Checked / Approved by – page 1's bottom band, left of the title block
        tb_w = 130.0 if W < 400 else 160.0
        p.text(10.0, 10.0 + 31.0 - 1.2, "Sign-off", fs, bold=True)
        signoff_boxes(p, 10.0, 10.0 + 31.0 - 3.0, min(W - 20.0 - tb_w - 6.0, 150.0), info.signoff, fs)
    if info.picture is not None:
        rgb, pw, ph = info.picture
        name = doc.add_image(rgb, pw, ph)
        bw = (W - 20.0) - left_w - 4.0
        bh = min(bw * ph / pw, y0 - tb_top - 60.0 if y0 - tb_top > 100 else bw * ph / pw)
        bw2 = bh * pw / ph
        px = W - 10.0 - bw2
        p.image(name, px, y0 + 3.0 - bh, bw2, bh)
        p.rect(px, y0 + 3.0 - bh, bw2, bh, stroke=LINE, width=0.2)
        y = min(y, y0 + 3.0 - bh - 3.0)
    elif info.picture_note:
        p.text(10.0, y, info.picture_note, fs - 1.0, colour=GREY)
        y -= 4.0
    # the gear list (task 0547): the set's name, its problem or summary, and one row per kind of item
    gr = info.gear
    if gr is not None and (gr.items or gr.problem):
        from . import lifting_gear_list as GL
        if y - 22.0 < tb_top:
            p, y = new_page(True)
        p.text(10.0, y, "Lifting gear – " + gr.name, fs + 2.0, bold=True)
        y -= 2.0
        gw = min(W - 20.0, 150.0)
        gcols = [(t, w * gw / sum(w for _t, w in GL.COLS)) for t, w in GL.COLS]
        gmarks = GL.marks(gr)
        grows = gear_cells(GL.rows(gr), gmarks)
        rated = any(r[2] not in ("", "–") for r in grows)
        over = sum(1 for m in gmarks if m == "bad")
        while grows:
            n0 = len(gmarks)
            y, left = table(p, 10.0, y, gcols, grows, fs, bottom=tb_top, marks=gmarks)
            if left:
                gmarks = gmarks[n0 - len(left):]
                grows = left
                p, y = new_page(True)
                p.text(10.0, y, "Lifting gear – " + gr.name + " (continued)", fs + 2.0, bold=True)
                y -= 2.0
                continue
            grows = []
        notes = [(gr.problem or gr.summary, bool(gr.problem) or gr.over)]
        if over:
            notes.append((f"{over} item{'s' if over != 1 else ''} over {'their' if over != 1 else 'its'} WLL (red).",
                          True))
        if info.hung is False and rated:
            notes.append((GEAR_NOT_HUNG, False))
        if info.at_sea:
            notes.append((info.at_sea, False))
        for note, bad in notes:
            if not note:
                continue
            lines = pdf.wrap(note, W - 20.0, fs - 0.5)
            if y - len(lines) * (fs - 0.5) * 1.25 / pdf.MM - 2.0 < tb_top:
                p, y = new_page(True)
            y = p.lines(10.0, y - 3.0, lines, fs - 0.5, colour=RED_TEXT if bad else GREY) + 1.5
        y -= 4.5
    # the sling legs as hung (task 0691, 0664 choice 4): each leg's force and angle, to check by hand
    if info.legs:
        lrows, lmarks = leg_rows(info.legs, info.units)
        if y - 22.0 < tb_top:
            p, y = new_page(True)
        p.text(10.0, y, "Sling legs as hung", fs + 2.0, bold=True)
        y -= 2.0
        lw = min(W - 20.0, 150.0)
        lcols = [(t, w * lw / sum(w for _t, w in LEG_COLS)) for t, w in LEG_COLS]
        while lrows:
            n0 = len(lmarks)
            y, left = table(p, 10.0, y, lcols, lrows, fs, bottom=tb_top, marks=lmarks)
            if left:
                lmarks = lmarks[n0 - len(left):]
                lrows = left
                p, y = new_page(True)
                continue
            lrows = []
        for note in ([info.legs_note] if info.legs_note else []) + [LEG_NOTE]:
            lines = pdf.wrap(note, W - 20.0, fs - 0.5)
            if y - len(lines) * (fs - 0.5) * 1.25 / pdf.MM - 2.0 < tb_top:
                p, y = new_page(True)
            y = p.lines(10.0, y - 3.0, lines, fs - 0.5, colour=RED_TEXT if note == info.legs_note else GREY)
        y -= 6.0
    # the checks
    p.text(10.0, y, "Checks", fs + 2.0, bold=True)
    y -= 2.0
    full = W - 20.0
    ccols = [("Check", 30.0), ("Status", 14.0), ("Use", 12.0), ("Worst value", 26.0), ("Limit", 30.0),
             ("Frame", 12.0), ("In words", full - 124.0)]
    rows = [[r.title, P.COLOUR.get(r.status, r.status), "" if (r.use is None or r.id == "CLR") else _pct(r.use),
             r.value, r.limit, "" if r.t is None else f"{r.t:.0f}", r.words] for r in info.rows]
    dots = [r.status for r in info.rows]
    if not rows:
        p.text(10.0, y - 4.0, "No checks: place a crane and a load.", fs, colour=GREY)
        y -= 8.0
    while rows:
        y, left = table(p, 10.0, y, ccols, rows, fs, bottom=tb_top, dots=dots)
        if left:
            dots = dots[len(dots) - len(left):]
            rows = left
            p, y = new_page(True)
            continue
        rows = []
    y -= 4.0
    if info.ship:
        p, y = _ship(p, y, info.ship, fs, W, tb_top, new_page)
    # the steps
    srows = step_rows([v[1].measures for v in views], info.units)
    scale_cols = [(t, w * full / sum(w for _t, w in STEP_COLS)) for t, w in STEP_COLS]
    if srows:
        if y - 14.0 < tb_top:
            p, y = new_page(True)
        p.text(10.0, y, "Steps (each on its own page)", fs + 2.0, bold=True)
        y -= 2.0
        while srows:
            y, left = table(p, 10.0, y, scale_cols, srows, fs, bottom=tb_top)
            if left:
                srows = left
                p, y = new_page(True)
                continue
            srows = []
        y -= 4.0
    # notes
    for n in info.notes:
        lines = pdf.wrap(n, W - 20.0 - (0 if y < tb_top + 40 else 0), fs - 0.5)
        need = len(lines) * (fs - 0.5) * 1.25 / pdf.MM
        if y - need < tb_top:
            p, y = new_page(True)
        y = p.lines(10.0, y, lines, fs - 0.5, colour=GREY) - 0.8
    # the step pages: the pick is page 1 of the path and no step; the steps are counted from 1
    n_steps = sum(1 for v in views if v[0].kind == "step")
    for i, (st, pv, sv) in enumerate(views):
        p = doc.page(size)
        pages.append(p)
        if info.sample:
            _sample(p)
        m = pv.measures
        sub = "" if st.frame is None else f"frame {st.frame:.0f}"
        if m.get("boom"):
            sub += (", " if sub else "") + f"boom {boom_text(m, info.units)}"
        if st.kind == "step":
            head = f"Step {sum(1 for v in views[:i + 1] if v[0].kind == 'step')} of {n_steps}: {st.title}"
        else:
            head = st.title if st.kind == "pose" else f"Pick: {st.title}" if st.title.lower() != "pick" else "Pick"
        _head(p, head, sub)
        vy = 10.0 + band + 4.0
        for (dr, bx, bw, cap) in ((pv, 10.0, plan_w, "Plan view (north up)"), (sv, 10.0 + plan_w + 4.0, side_w,
                                                                                "Side view (in the boom's plane)")):
            p.rect(bx, vy, bw, vbox_h, stroke=LINE, width=0.2)
            p.text(bx + 1.5, vy + vbox_h - 4.0, cap, fs, bold=True)
            LD.draw_pdf(p, dr, (bx, vy, bw, vbox_h))
        # the step's numbers + pads, left of the title block
        tx = 10.0
        nums = [("Radius", LD.length_text(m["radius"], info.units)), ("Hook height", LD.length_text(m["hook_height"], info.units)),
                ("Tip height", LD.length_text(m["tip_height"], info.units)),
                ("Tail swing", LD.length_text(m["tail_swing"], info.units)),
                ("Crane use", _pct(m["use"]) + (f" ({LD.mass_text(m['gross_t'], info.units)} of "
                                                 f"{LD.mass_text(m['capacity_t'], info.units)})"
                                                if m.get("capacity_t") and m.get("gross_t") is not None else "")),
                ("Clearance", clearance_text(m, info.units, long=True)
                 + (f", {LD.length_text(m['required'], info.units)} needed" if m.get("required") else "")),
                ("Boom, chart row", boom_text(m, info.units))]
        if m.get("spread_long") is not None:
            nums.append(("Outrigger spread", f"{LD.length_text(m['spread_long'], info.units)} x "
                                             f"{LD.length_text(m['spread_trans'], info.units)}"))
        if m.get("track_gauge") is not None:
            nums.append(("Tracks", f"gauge {LD.length_text(m['track_gauge'], info.units)}, "
                                   f"length {LD.length_text(m['track_length'], info.units)}"))
        ny = 10.0 + band - 1.0
        colw = 78.0 if not a3 else 96.0
        for k, (lab, val) in enumerate(nums):
            cx = tx
            cy = ny - k * 3.7 - 2.0
            p.text(cx, cy, lab, fs - 1.5, colour=GREY)
            p.text(cx + 19.0, cy, pdf.wrap(val, colw - 21.0, fs - 0.5)[0], fs - 0.5)
        pads = [pp for pp in m["pads"] if pp["kind"] == "pad"] or sorted(
            m["pads"], key=lambda pp: -(pp["pressure_kPa"] or 0.0))[:4]
        if pads:
            px = tx + colw
            room = W - 10.0 - (130.0 if not a3 else 160.0) - 4.0 - px
            pc = [("Pad", 0.22), ("Size", 0.30), ("Load", 0.16), ("Pressure", 0.18), ("Use", 0.14)]
            pc = [(t_, f_ * room) for t_, f_ in pc]
            prow = [[pp["name"], size_text(pp["size"], info.units),
                     "lifted off" if pp["lifted"] and not pp["force_kN"] else
                     LD.force_text(pp["force_kN"], info.units),
                     LD.pressure_text(pp["pressure_kPa"], info.units), _pct(pp["use"])]
                    for pp in pads]
            if room > 40.0:
                table(p, px, 10.0 + band, pc, prow, fs - 1.5, bottom=8.0, dots=[pp["status"] for pp in pads])
    # title blocks last: now the number of sheets is known
    n = len(pages)
    for k, pg in enumerate(pages):
        sc = ""
        if k >= n - len(views):
            st, pv, sv = views[k - (n - len(views))]
            sc = f"plan 1:{pv.scale} · side 1:{sv.scale} on {paper}"
        title_block(pg, info, k + 1, n, sc)
    return doc.to_bytes()
