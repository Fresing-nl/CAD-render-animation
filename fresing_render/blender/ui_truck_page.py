"""The page where a vehicle is put together (tasks 0836g, 0883m): the vehicle as it is now and the pictures to choose from on the left, its groups on the
right. ``ui_vehicles.draw_page`` is this.

It names no type and no choice: every heading of the vehicle's fields is a fold, every field a row by its ``sort``, every option a picture
(``ops_truck_page.plain_and``). Who adds choices to a kind of vehicle adds nothing here (``tasks/0836/PAGE.md``). The number of rows on the left never
changes, so nothing jumps."""
from __future__ import annotations

import textwrap

from ..core.vehicles import combination as C, own as OW, page as PG, paint, spec as SP, train_row as TR
from . import ops_truck_page as T, ops_vehicles as O, vehicle_pictures as VP
from .ui import fold, wrap
from .ui_vehicles import _menu, _short, draw_types, field_row, lock_button

ACROSS = 5                                 # pictures beside each other
FULL_COSTS = ("Each different truck: about 40 MB more in the project,", "10 to 60 seconds longer to make once; renders as fast")      # measured: the report of task 1017a
LAST: dict = {"icon": 0, "of": None}       # the large picture shown before: it stays until the next one is there


def draw_page(op, context) -> None:
    layout, p = op.layout, O.page()
    if p is None or SP.design_of(p.sp) is None:
        wrap(layout, context, "Close this window and press Add vehicle… again", icon="INFO")
        return
    O.declare_numbers(p.sp)
    width = context.region.width / max(.5, context.preferences.system.ui_scale)
    draw_types(layout)
    if p.train and not p.one:
        draw_train(layout, p, width)
    elif C.pulls(p.whole) and not p.one:
        draw_row(layout, p, width)
    layout.separator(factor=.4)
    if width > 820:
        two = layout.split(factor=.52)
        left, right = two.column(), two.column()
        width *= .52
    else:
        left = right = layout
    draw_vehicle(op, left, p, width)
    left.separator(factor=.4)
    draw_pictures(left, p, width)
    draw_groups(right, context, p)


# --------------------------------------------------------------------------------------------- a truck and what hangs behind it (task 0884m)
def draw_row(layout, p, width: float) -> None:
    """Each of them with its buttons, all of it in words, and the bend it needs from above. The same height with a trailer and without."""
    row, box = p.row, layout.box()
    two = box.split(factor=.86 if width > 820 else .78)
    col, pic = two.column(align=True), two.column()
    icon = VP.bend_id(p.whole)
    if icon:
        pic.template_icon(icon_value=icon, scale=5.6)
    else:
        pic.label(text="")
    trailer_first = SP.trait(p.whole, "hitch") is not None
    chars = max(18, int(width * .5 / 7.4))
    for i, sp in enumerate(row):
        s = col.split(factor=.12, align=True)
        s.label(text="Trailer" if i or trailer_first else "Truck")
        r = s.row(align=True)
        r.operator("fresing.veh_row", text=C.name(sp)[:chars], depress=i == p.at).at = i
        o = r.operator("fresing.veh_random", text="", icon="FILE_REFRESH")
        o.at = i
        on = p.held(i)
        r.operator("fresing.veh_hold", text="", icon="LOCKED" if on else "UNLOCKED", depress=on, emboss=on).at = i
        t = r.row(align=True)
        t.enabled = i > 0
        shown = T.shown()
        o = t.operator("fresing.veh_show", text="Another…", icon="IMAGE_DATA", depress=i > 0 and shown["what"] == "trailers" and shown["arg"] == str(i))
        o.what, o.arg = "trailers", str(max(1, i))
        t.operator("fresing.veh_take_off", text="", icon="X").at = max(1, i)
    why = p.may_hang()
    if len(row) == 1:                                                    # (its place is always there)
        s = col.split(factor=.12, align=True)
        s.label(text="Trailer")
        r = s.row(align=True)
        r.enabled = not why and not trailer_first
        o = r.operator("fresing.veh_show", text="Add a trailer…" if r.enabled else "It is the trailer: pick a truck first, then add it" if trailer_first else "None", icon="ADD")
        o.what, o.arg = "trailers", "1"
    s = col.split(factor=.12, align=True)
    s.label(text="")
    r = s.row(align=True)
    r.enabled = len(row) > 1
    r.operator("fresing.veh_random", text="Random: truck and trailer", icon="FILE_REFRESH").all = True
    on = len(row) > 1 and C.runs_on(row[max(1, p.at)])
    r.operator("fresing.veh_one_paint", text="Truck's paint on both", icon="BRUSH_DATA", depress=on).on = not on
    if len(row) > 1 and not why:
        o = r.operator("fresing.veh_show", text="Add one behind…", icon="ADD")
        o.what, o.arg = "trailers", str(len(row))
    a, b = C.bend_words(p.whole)
    col.label(text=f"{'Together' if len(row) > 1 else 'It is'} {C.size_words(p.whole)}")
    col.label(text=f"{a}. {b}" if b else a)


# --------------------------------------------------------------------------------------------- a train (task 0905g)
LINES = 6                                  # lines of its list at once: the box is as high for one vehicle as for sixty


def lines_from(p, groups: list) -> int:
    """The first line that is shown: where it was, unless the chosen one would be out of sight."""
    now = next(i for i, (a, b) in enumerate(groups) if a <= p.at < b)
    at = min(max(O.PAGE.get("lines", 0), now - LINES + 1), now)
    O.PAGE["lines"] = at = max(0, min(at, len(groups) - LINES))
    return at


def draw_train(layout, p, width: float) -> None:
    """What the train is made of, front to rear, a line for each sort; buttons for the chosen line; all of it in words."""
    groups, box = TR.groups(p.whole), layout.box()
    at = lines_from(p, groups)
    col = box.column(align=True)
    head = col.row(align=True)
    head.label(text=f"The train, front first{f': lines {at + 1} to {min(len(groups), at + LINES)} of {len(groups)}' if len(groups) > LINES else ''}")
    step = head.row(align=True)
    step.enabled = len(groups) > LINES
    for icon, to in (("TRIA_UP", max(0, at - LINES)), ("TRIA_DOWN", min(len(groups) - 1, at + 2 * LINES - 1))):
        step.operator("fresing.veh_row", text="", icon=icon).at = groups[to][0]
    chars = max(20, int(width / 8.0))
    for i in range(at, at + LINES):
        r = col.row(align=True)
        if i >= len(groups):                                              # (its place is always there)
            r.label(text="")
            continue
        a, b = groups[i]
        here = a <= p.at < b
        r.operator("fresing.veh_row", text=TR.name_of(p.whole, a, b)[:chars], depress=here).at = a
        r.operator("fresing.veh_turn", text="", icon="ARROW_LEFTRIGHT", depress=TR.cars(p.whole)[a]["turned"]).at = a
        x = r.row(align=True)
        x.enabled = len(groups) > 1
        x.operator("fresing.veh_uncouple", text="", icon="X").at = a
    a, b = next(g for g in groups if g[0] <= p.at < g[1])
    s = col.split(factor=.5, align=True)
    r = s.row(align=True)
    got = TR.lengths(p.whole, p.at)
    if got:
        r.label(text="Cars")
        for n in got:
            r.operator("fresing.veh_cars", text=str(n), depress=n == b - a).n = n
    else:
        one = TR.cars(p.whole)[a]
        r.enabled = not one["set"] or one["v"]["kind"] == "rail_wagon"
        from bpy import context
        r.prop(context.window_manager, "fr_v_count")
    r = s.row(align=True)
    show = T.shown()
    r.operator("fresing.veh_show", text="Add behind it…", icon="ADD", depress=show["what"] == "couple").what = "couple"
    s = col.split(factor=.5, align=True)
    r = s.row(align=True)
    r.operator("fresing.veh_alike", text="Change all alike", depress=p.alike).on = True
    r.operator("fresing.veh_alike", text="Only this one", depress=not p.alike).on = False
    r = s.row(align=True)
    r.enabled = not p.alike
    for icon, to in (("TRIA_LEFT", p.at - 1), ("TRIA_RIGHT", p.at + 1)):
        q = r.row(align=True)
        q.enabled = 0 <= to < len(p.row)
        q.operator("fresing.veh_row", text="", icon=icon).at = max(0, to)
    r.label(text=f"number {p.at + 1} of {len(p.row)}")
    heavy = TR.pulls(p.whole)
    lines = textwrap.wrap(TR.said(p.whole), max(40, int(width / 6.6)))[:2]
    col.label(text=lines[0])
    col.label(text=heavy or (lines[1] if len(lines) > 1 else ""), icon="ERROR" if heavy else "NONE")


# --------------------------------------------------------------------------------------------- the vehicle as it is now
def draw_vehicle(op, layout, p, width: float) -> None:
    sp = p.sp
    split = layout.split(factor=.64)
    pic, col = split.column(), split.column(align=True)
    icon, of = VP.icon_id(p.seen(), live=True), [q["design"] for q in C.row(p.seen())]
    if icon:
        LAST.update(icon=icon, of=of)
    if LAST["icon"] and LAST["of"] == of:                      # (another design's picture beside this one's name would mislead)
        pic.template_icon(icon_value=LAST["icon"], scale=14.5)
    else:
        c = pic.column()
        c.scale_y = 14.5
        c.label(text="No picture" if VP.failed(p.seen(), live=True) else "First time: drawing…", icon="IMAGE_DATA")
    r = col.row(align=True)
    r.scale_y = 1.5
    r.operator("fresing.veh_random", icon="FILE_REFRESH").heading = ""
    r.operator("fresing.veh_back", icon="LOOP_BACK")
    uses = PG.has_uses(p.group)
    r = col.row(align=True)
    r.enabled = uses
    table = PG.table_of(p.group)
    use = table.use(p.use) if p.use else None
    r.menu("FRESING_MT_veh_uses", text=use.label if use is not None else "What is it for?")
    r = col.row(align=True)
    r.enabled = uses and not p.train
    places = getattr(table, "PLACES", {})
    r.menu("FRESING_MT_veh_places", text=f"Where: {places[p.place].lower()}" if p.place in places else "Where?")
    r = col.row(align=True)
    r.enabled = bool(T.LIST["rows"])
    r.menu("FRESING_MT_veh_mine", text=f"Random: {PG.MINE[p.mine].lower()}")
    r = col.row(align=True)
    r.enabled = not p.train                                               # (Random keeps the type of a train, and its lines are the user's to choose)
    for name, text in (("group", "Type"), ("design", "Design")):
        r.operator("fresing.veh_lock", text=text, icon="LOCKED" if name in p.locks else "UNLOCKED", depress=name in p.locks).name = name
    col.separator()
    col.operator("fresing.veh_save", icon="FILE_TICK")
    r = col.row(align=True)
    r.enabled = bool(p.own)
    r.operator("fresing.veh_over", text=f"Save over '{OW.name_of(p.own)[:18]}'" if p.own else "Save over it")
    if len(p.change) > 1:
        col.separator()
        col.menu("FRESING_MT_veh_give", text={"": "Give: what I choose", PG.ALL: "Give: everything"}.get(p.give, f"Give: {p.give}"))
        col.prop(op, "each")
    chars = max(30, int(width / 6.8))
    title = f"{SP.title(sp)}  ·  {PG.size_words(sp)}"
    said = textwrap.wrap(p.said[0], chars - 4) if p.said else []
    for i, t in enumerate((textwrap.wrap(title, chars) + [""])[:2]):
        layout.label(text=t)
    for i in range(2):                                                    # (its place is always there)
        layout.label(text=said[i] if i < len(said) else "", icon="INFO" if said and i == 0 else "NONE")


# --------------------------------------------------------------------------------------------- pictures to choose from
def draw_pictures(layout, p, width: float) -> None:
    s = T.shown()
    what = s["what"]
    row = layout.row(align=True)
    for w, text in (("own", f"Mine {len(T.mine(p))}"), ("designs", "Designs"), ("ready", "Ready-made")):
        row.operator("fresing.veh_show", text=text, depress=what == w).what = w
    title, cells = _cells(p, s)
    at = min(s["at"], max(0, (len(cells) - 1) // T.CELLS * T.CELLS))
    head = layout.row(align=True)
    head.label(text=title)
    if what == "field":
        f = SP.field_of(p.sp, s["arg"].split(".")[0])
        if f.sort != "several":
            head.operator_context = "EXEC_DEFAULT"
            o = head.operator("fresing.veh_set", text="Automatic")
            o.path, o.act = s["arg"], "AUTO"
    elif what == "own":
        head.operator("fresing.veh_own_bring", icon="IMPORT")
    elif what == "logo":
        head.operator("fresing.veh_logo_file", icon="IMPORT")
    turn = head.row(align=True)
    turn.enabled = len(cells) > T.CELLS
    for icon, to in (("TRIA_LEFT", at - T.CELLS), ("TRIA_RIGHT", at + T.CELLS)):
        r = turn.row(align=True)
        r.enabled = 0 <= to < len(cells)
        o = r.operator("fresing.veh_show", text="", icon=icon)
        o.what, o.arg, o.act, o.at = what, s["arg"], s["act"], max(0, to)
    grid = layout.grid_flow(row_major=True, columns=ACROSS, even_columns=True, even_rows=True, align=True)
    chars = max(9, int(width / ACROSS / 7.4))
    if not cells:
        wrap_in = {"own": "None of this type saved yet: put one together, then press Save as mine…"}.get(what, "Nothing to choose here")
        for t in textwrap.wrap(wrap_in, chars * ACROSS):
            layout.label(text=t, icon="INFO")
    for i in range(T.CELLS if cells else 0):
        box = grid.column(align=True)
        if at + i < len(cells):
            cells[at + i](box, chars)
        else:
            box.label(text="")


def _cell(box, chars, name, icon_id, bad, now, press, off=False, menu=None) -> None:
    """One picture with its name under it, two lines."""
    box = box.box().column(align=True)
    if icon_id:
        box.template_icon(icon_value=icon_id, scale=4.2)
    else:
        c = box.column()
        c.scale_y = 4.2
        c.label(text="No picture" if bad else "Drawing…", icon="ERROR" if bad else "IMAGE_DATA")
    lines = textwrap.wrap(name, chars - (3 if menu else 0))
    if len(lines) > 2:
        lines = [lines[0], lines[1][:chars - 1] + "…"]
    for i, t in enumerate((lines + ["", ""])[:2]):
        r = box.row(align=True)
        r.active = not off
        press(r, t or " ", now, now or i == 0)
        if menu and i == 0:
            menu(r)


def _cells(p, s) -> tuple:
    """(what is shown, a function per picture)."""
    sp, what = p.sp, s["what"]

    def one(name, spec, now, press, off=False, menu=None, plain=None):
        if spec is not None and TR.is_rail(spec):
            spec = TR.window(spec, 0)                                     # (a whole goods train would be a line)
        if spec is not None and what not in ("own", "ready", "designs", "couple"):
            spec = {**C.alone(spec), "paint": {k: v for k, v in spec["paint"].items() if k != "on"}}      # (alone: a paint for its own length)
        def draw(box, chars):
            if spec is None:
                _cell(box, chars, name, 0, True, now, press, off, menu)
            else:
                _cell(box, chars, name, VP.icon_id(spec, plain=plain), VP.failed(spec, plain=plain), now, press, off, menu)
        return draw

    def button(idname, **words):
        def press(row, text, now, emboss):
            o = row.operator(idname, text=text, depress=now, emboss=emboss)
            for k, v in words.items():
                setattr(o, k, v)
        return press
    if what == "own":
        def menu(path):
            def draw(row):
                row.context_string_set("fr_vpath", path)
                row.menu("FRESING_MT_veh_own", text="", icon="DOWNARROW_HLT")
            return draw
        return "Vehicles you saved", [one(r.name, r.sp, r.path == p.own, button("fresing.veh_put", path=r.path), menu=menu(r.path)) for r in T.mine(p)]
    if what == "ready":
        return "Ready vehicles to start from", [one(n, q, False, button("fresing.veh_put", ready=i)) for g in T.types(p) for i, n, q in OW.ready(g)]
    if what == "trailers":
        from . import ops_truck_row as R
        at = int(s["arg"] or 1)
        now = p.row[at]["design"] if at < len(p.row) else ""
        return "A trailer behind it: what is grey does not fit now", \
            [one(n, q, words.get("design") == now, button("fresing.veh_hang", at=at, **words), off=bool(p.does_not_hang(at, q))) for n, q, words in R.trailers()]
    if what in ("designs", "couple") and p.train and not p.one:
        a, b = next(g for g in TR.groups(p.whole) if g[0] <= p.at < g[1])
        unit = TR.cars(p.whole)[a]["set"]
        inside = [c["v"]["design"] for c in TR.cars(p.whole)[a:b]]
        out = []
        for i, label, _about in TR.picks():
            new = TR.item(i)
            if what == "couple":
                out.append(one(label, TR.made(new), False, button("fresing.veh_couple", what=i), off=bool(p.does_not_couple(i))))
            else:
                now = inside[0] == new[0]["v"]["design"] and bool(unit) == (len(new) > 1)
                out.append(one(label, TR.made(new), now, button("fresing.veh_pick", design=i)))
        return ("Add behind the chosen line: what is grey does not couple there" if what == "couple" else "In the place of the chosen line"), out
    if what == "designs":
        return "Designs", [one(d.title, PG.sample(d), d.id == sp["design"], button("fresing.veh_pick", design=d.id)) for d in PG.designs(p.group, sp["design"])]
    pt = sp["paint"]
    if what == "body_paint":
        return "Ready paints: colours that go together", [one(r.label, p.in_ready(r.id), p.is_ready() == r.label, button("fresing.veh_paint", ready=r.id)) for r in p.ready()]
    if what == "paint":
        return "Paint: this vehicle in every scheme", [one(PG.scheme_label(sp, n), p.in_scheme(n), pt.get("scheme") == n, button("fresing.veh_paint", scheme=n)) for n in paint.schemes(sp)]
    if what == "name":
        from ..core.vehicles.lettering import COMPANIES
        rest = {k: v for k, v in pt.items() if k not in ("name", "kit", "logo_at", "logo_size")}
        return "Company names, all invented", [one(n or "No name", {**sp, "paint": {**rest, **({"name": n} if n else {})}}, pt.get("name", "") == n, button("fresing.veh_word", key="name", value=n))
                                               for n in ("", *(c[0] for c in COMPANIES))]
    if what == "logo":
        rest = {k: v for k, v in pt.items() if k not in ("name", "kit")}
        return "Your logo: one of your brand kits", [one(n or "No logo", {**sp, "paint": {**rest, **({"kit": n} if n else {})}}, pt.get("kit", "") == n, button("fresing.veh_word", key="logo", value=n))
                                                     for n in ("", *(k.name for k in O.kits()))]
    if what == "wear":
        return "Condition", [one(paint.WEAR[n][0] if n else "As the dirt says", paint.worn(n, sp) if n else {**sp, "paint": {k: v for k, v in pt.items() if k != "wear"}}, pt.get("wear", "") == n,
                                 button("fresing.veh_word", key="wear", value=n)) for n in ("", *paint.WEAR)]
    path, act = s["arg"], s["act"]
    if "." in path:
        now, f = p.sub_value(path)
        title = f"{SP.field_of(sp, path.split('.')[0]).label}: {f.label.lower()}"
    else:
        f = SP.field_of(sp, path)
        now, title = SP.value(sp, path), f"{f.label}{': add one' if act == 'ADD' else ''}"
    out = []
    for o in f.options:
        two = T.plain_and(sp, path, o.id)
        here = act == "SET" and o.id == now or act == "ADD" and any(i == o.id for i, _own, _o in PG.entries(sp, path))
        out.append(one(o.label, two and two[1], here, button("fresing.veh_set", path=path, value=o.id, act=act), off="." not in path and bool(p.why_not(path, o.id)), plain=two and two[0]))
    return title, out


# --------------------------------------------------------------------------------------------- the groups
def draw_groups(layout, context, p) -> None:
    sp, by = p.sp, dict(PG.groups_of(p.sp))
    first = next(iter(by), "")
    for heading in T.headings(sp):
        fs = by.get(heading, ())
        state = PG.scheme_label(sp, sp["paint"].get("scheme", "white")) if heading == PG.PAINT else f"dirt {100 * sp.get('dirt', 0):.0f} %" if heading == PG.DIRT else _short(sp, fs)
        body = fold(layout, f"fr_vehicle_{heading}", heading, closed=heading not in ("Choices", first, PG.PAINT), state=state)
        if body is None:
            continue
        row = body.row(align=True)
        row.operator("fresing.veh_random", text=f"Random: only {heading.lower()}", icon="FILE_REFRESH").heading = heading
        ids = p.ids_of(heading)
        on = ids <= p.locks
        row.operator("fresing.veh_lock_group", text="", icon="LOCKED" if on else "UNLOCKED", depress=on, emboss=on).heading = heading
        col = body.column(align=True)
        if heading == "Things" and sp.get("kind") == "truck" and "roof" in ids:
            from ..core.vehicles.accessory_sets import SETS
            col.label(text="Accessory sets")
            for i, (key, (label, *_)) in enumerate(SETS.items()):
                if i % 2 == 0:
                    row = col.row(align=True)
                row.operator("fresing.veh_accessories", text=label).key = key
            col.separator()
        for f in fs:
            field_row(col, sp, f)
        if heading == PG.PAINT:
            draw_paint(col, context, p)
        elif heading == PG.DIRT:
            draw_condition(col, context, p)
    draw_quality(layout, p)
    r = layout.row()
    r.active = False
    r.label(text="Set by dragging (doors, boom, steering): comes later", icon="EMPTY_ARROWS")


def draw_quality(layout, p) -> None:
    """How finely it is drawn, and what that costs (task 1017a): always as high, so that nothing under it moves."""
    can, now = SP.can_be_full(p.sp), SP.is_full(p.sp)
    col = layout.box().column(align=True)
    r = _row(col, "Quality")
    r.operator("fresing.veh_quality", text="Automatic", depress=not now).value = ""
    b = r.row(align=True)
    b.enabled = can
    b.operator("fresing.veh_quality", text="Full detail", depress=now).value = SP.FULL
    for i, t in enumerate(FULL_COSTS if can else ("Full detail: only trucks have it so far", "")):
        r = col.row()
        r.active = now
        r.label(text=t, icon="INFO" if i == 0 else "BLANK1")


def _shows(row, what: str, text: str) -> None:
    row.operator("fresing.veh_show", text=text, icon="IMAGE_DATA", depress=T.shown()["what"] == what).what = what


def _row(col, text: str):
    s = col.split(factor=.34, align=True)
    s.label(text=text)
    return s.row(align=True)


def _colour_row(col, wm, key: str, text: str, on: bool = True, own: bool = False) -> None:
    r = _row(col, text)
    r.enabled = on
    r.prop(wm, f"fr_v_{key}", text="")
    r.prop(wm, f"fr_v_{key}_ral", text="")
    _menu(r, key, "", menu="FRESING_MT_veh_colours", icon="DOWNARROW_HLT")
    if own:
        o = r.operator("fresing.veh_word", text="", icon="X")
        o.key, o.value = key, ""


def draw_paint(col, context, p) -> None:
    wm, sp = context.window_manager, p.sp
    pt = sp["paint"]
    s = pt.get("scheme", "white")
    if p.ready():                                                         # (task 0894b: chosen for this body)
        _shows(_row(col, "Ready paints"), "body_paint", p.is_ready() or "Choose…")
    r = _row(col, "Scheme")
    _shows(r, "paint", PG.scheme_label(sp, s))
    lock_button(r, "paint")
    words = PG.SCHEME_WORDS.get(s, ())
    if p.group == "trailer":
        words = tuple("Frame" if w == "Cab" else w for w in words)
    for i in range(3):                                                    # (always three rows: what is under them stays where it is)
        _colour_row(col, wm, f"c{i + 1}", words[i] if i < len(words) else "–", i < len(words))
    for k, text in p.painted().items():                                   # what this body has of its own: a drum, a hopper
        _colour_row(col, wm, k, text, own=True)
    r = _row(col, "Brand kit")
    _menu(r, "", "Its two colours and logo…", menu="FRESING_MT_veh_kits")
    r = _row(col, "Your logo or name")
    r.prop(wm, "fr_v_name", text="")
    _shows(r, "logo", "Logos…")
    r = _row(col, "Stands on").grid_flow(row_major=True, columns=3, even_columns=True, align=True)
    r.enabled = bool(pt.get("kit"))
    at = p.logo_at()
    for w, text in p.places().items():
        o = r.operator("fresing.veh_word", text=text, depress=bool(pt.get("kit")) and w in at)
        o.key, o.value = "logo_at", w
    r = _row(col, "Logo size")
    r.enabled = bool(pt.get("kit"))
    r.prop(wm, "fr_v_logo_size", text="", slider=True)
    r = _row(col, "Company name")
    _shows(r, "name", str(pt.get("name") or "None"))
    r = _row(col, "Number")
    r.prop(wm, "fr_v_number", text="")
    for key, text, extra in (("finish", "Shine", {}), ("body_finish", "Shine of the body", paint.BODY_ONLY)):
        if key == "body_finish" and not SP.trait(sp, "zones"):
            continue
        r = _row(col, text)
        for i, t in {**{k: v for k, v in paint.FINISHES.items() if key == "finish" or k != "pearl"}, **extra}.items():
            o = r.operator("fresing.veh_word", text=t, depress=pt.get(key, "gloss") == i)
            o.key, o.value = key, i
    body = fold(col, "fr_vehicle_parts_paint", "Parts with a colour of their own", state=", ".join(paint.PARTS[k].split()[0].lower() for k in paint.PARTS if pt.get(k)) or "as usual")
    if body is not None:
        c = body.column(align=True)
        for k, text in T.OWN_COLOURS.items():
            _colour_row(c, wm, k, text, own=True)


def draw_condition(col, context, p) -> None:
    pt = p.sp["paint"]
    r = _row(col, "Looks")
    _shows(r, "wear", paint.WEAR[pt["wear"]][0] if pt.get("wear") in paint.WEAR else "As the dirt says")
    r = _row(col, "Dirt")
    r.prop(context.window_manager, "fr_v_dirt", text="", slider=True)
    lock_button(r, "dirt")
    grid = col.grid_flow(row_major=True, columns=3, even_columns=True, align=True)
    for s in SP.STATES:
        o = grid.operator("fresing.veh_set", text=O.state_words(s)[0], depress=p.sp.get("state", "AUTO") == s)
        o.path, o.value = "state", s
