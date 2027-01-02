"""The Outdoor tab's **Railway tracks** step (task 0904c), drawn by ``ui_maker_outdoor`` with and without a terrain.

Top to bottom: what the next track is – what it is for, its kind as a picture with one plain sentence, the country, how many side by side – with Draw
and Yard…; the list; the picked track's settings (Simple: for what, which kind, its bend at the picked point; More: height, looks, the technical name
and every part) or the picked turnout's; two message rows that are always drawn, so the panel stays still."""

from __future__ import annotations

import os
import textwrap

import bpy

from ..core import rail_draw as D
from ..core import rail_net as N
from ..core import rail_offer as O
from ..core import rail_regions as RG
from ..core import rail_types as T
from ..core import units
from ..core.words import plural
from . import maker_rails as W
from . import maker_workshop
from . import ops_maker_rails as OR
from . import ops_maker_water as OW
from . import rails
from . import units_fields as UF
from .ui_maker_roads import two_rows

TITLE = "Railway tracks"
FOLDER = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "rail_kinds")
LIST_MOST = 24                   # rows; the rest is counted
FASTENING = {"w_clip": "Spring clips, W-shaped", "e_clip": "Spring clips, E-shaped", "blade_clip": "Flat spring clips", "plate": "Bolted plates", "spike": "Spikes",
             "tie bar": "Bars from rail to rail", "clamp": "Bolted clamps", "cast in": "None: cast into the slab or the paving"}
PICTURE = 5.0                    # the kind's picture (in icons' heights)
_PICTURES: dict = {"coll": None}


def picture_file(kind: str) -> str:
    return os.path.join(FOLDER, kind + ".jpg")


def picture(kind: str) -> int:
    """The icon id of a kind's picture (0 in a background run, or when it cannot be read)."""
    if bpy.app.background:
        return 0
    try:
        from bpy.utils import previews
        if _PICTURES["coll"] is None:
            _PICTURES["coll"] = previews.new()
        coll = _PICTURES["coll"]
        return (coll.get(kind) or coll.load(kind, picture_file(kind), "IMAGE")).icon_id
    except Exception:  # noqa: BLE001 – the name is beside it
        return 0


def unregister() -> None:
    if _PICTURES["coll"] is not None:
        from bpy.utils import previews
        previews.remove(_PICTURES["coll"])
        _PICTURES["coll"] = None


def words_of(kind: str) -> tuple:
    """(name, one plain sentence) of a kind."""
    k = O.KINDS[kind]
    return k.name, k.words


def parts(kind: str) -> list:
    """What a kind is made of, for More: (what, its words)."""
    t = T.TYPES[kind]
    s = T.SLEEPERS[t.sleeper]
    bed = {"ballast": f"{units.show(t.ballast, 'size', mdec=0)} of stones under the sleepers", "slab": "Concrete slab", "street": "Paving, level with the rails"}[t.bed]
    return [("Kind", t.words), ("Gauge", units.show(t.gauge, "size", mdec=0) + (f" and {units.show(t.gauge2, 'size', mdec=0)}" if t.gauge2 else "")),
            ("Rail", T.RAILS[t.rail].words), ("Sleepers", s.words + (f", every {units.show(t.spacing, 'size', mdec=0)}" if s.long else "")),
            ("Fastening", FASTENING[t.fastening]), ("Bed", bed)]


def _kind(col, owner, group: str, kind: str, now: str) -> None:
    """What it is for and which kind: a picture that opens all kinds, the name and the sentence beside it."""
    col.prop(owner, group, text="For")
    row = col.row()
    if picture(now):
        row.template_icon_view(owner, kind, show_labels=True, scale=PICTURE, scale_popup=5.0)
    c = row.column(align=True)
    c.prop(owner, kind, text="")
    name, words = words_of(now)
    for line in (textwrap.wrap(words, 36) + [""] * 4)[:4]:          # (always four rows: the page stays still)
        r = c.row()
        r.active = False
        r.label(text=line)


def draw_new(col, scene, mk, more: bool) -> None:
    box = col.box().column()
    _kind(box, mk, "rail_new_group", "rail_new_kind", OR.kind_of(scene))
    c = box.column(align=True)
    row = c.row(align=True)
    row.label(text="Country")
    row.prop(mk, "rail_country", text="")
    for line in (textwrap.wrap(RG.says("" if mk.rail_country == "PLAIN" else mk.rail_country) or "Turnouts look as they do there.", 36) + [""] * 2)[:2]:          # (always two rows)
        r = c.row()
        r.active = False
        r.label(text=line)
    row = c.row(align=True)
    row.prop(mk, "rail_new_count", text="Side by side")
    r = row.row(align=True)
    r.enabled = OR.FORM["count"] > 1
    UF.prop(r, mk, "rail_new_apart", text="Apart (0 = usual)")
    row = box.row(align=True)
    row.scale_y = 1.3
    on = OW.running() and OR.tool() is not None
    row.operator("fresing.rail_draw", icon="GREASEPENCIL", depress=on and isinstance(OR.tool(), OR.FRESING_OT_rail_draw))
    row.operator("fresing.rail_yard", icon="ALIGN_JUSTIFY", depress=on and isinstance(OR.tool(), OR.FRESING_OT_rail_yard))
    row = box.row(align=True)
    row.active = rails.net(scene) is not None
    row.prop(mk, "rail_yard_tracks", text="Yard's tracks")
    row.prop(mk, "rail_yard_both", text="Both ends", toggle=True)


def draw_track(col, scene, mk, t, more: bool) -> None:
    laid = W.worked(scene).tracks[t.id]
    _kind(col, mk, "rail_group", "rail_kind", laid.type.id)
    country = t.style or rails.net(scene).country
    here = OR.RC.COUNTRIES.get(country, country)
    city = t.use in ("metro", "tram")
    if city:
        here += " · " + OR.CF.for_line(country, t, t.use).name
    c = col.column(align=True)
    c.label(text=here)
    c.prop(mk, "rail_equipment")
    if city:
        c.prop(mk, "rail_fleet_" + t.use)
    r = c.row(align=True)
    for all_lines, label in ((False, "This line"), (True, "All lines")):
        r.operator("fresing.rail_equip", text=label).all_lines = all_lines
    if t.beside:
        row = col.row(align=True)
        row.label(text=f"Beside {OR.name(rails.net(scene), t.beside[0])}")
        UF.prop(row, mk, "rail_apart", text="Apart")
        row.operator("fresing.rail_loose", icon="UNLINKED")
    else:
        i, n = OR.point_of(scene), max(len(t.points), 1)
        c = col.column(align=True)
        row = c.row(align=True)
        row.prop(mk, "rail_point", text=f"Point of {n}")
        row.operator("fresing.rail_split", text="Cut here", icon="SCULPTMODE_HLT")
        row.operator("fresing.rail_point_remove", text="", icon="X")
        row = c.row(align=True)
        r = row.row(align=True)
        r.enabled = bool(D.radius_of(W.worked(scene), t.id, i)[0] or D.radius_of(W.worked(scene), t.id, i)[1])
        UF.prop(r, mk, "rail_radius")
        UF.prop(row, mk, "rail_height")
        if more:
            row = c.row(align=True)
            row.prop(mk, "rail_follow")
            if t.start or t.end:
                row.operator("fresing.rail_loose", icon="UNLINKED")
    if more:
        c = col.column(align=True)
        for pair in ((("platform", "Platform"), ("wall_local", "Local noise wall")),
                     (("house", "Relay house"), ("crossbuck", "Crossing sign"))):
            row = c.row(align=True)
            for key, label in pair:
                row.operator("fresing.rail_fitting", text=label).kind = key
        c.operator("fresing.rail_fitting", text="Automatic power").kind = "supply"
    if maker_workshop.has_workshop(scene):
        col.operator("fresing.rail_doors", icon="MOD_BUILD")
    if more:
        c = col.column(align=True)
        bed = laid.type.bed
        c.row(align=True).prop(mk, "rail_age", expand=True)
        if bed == "ballast":
            c.row(align=True).prop(mk, "rail_stones", expand=True)
        elif bed == "street":
            c.row(align=True).prop(mk, "rail_surface", expand=True)
        row = c.row(align=True)
        row.prop(mk, "rail_use", slider=True)
        row.prop(mk, "rail_dirt", slider=True)
        if bed == "ballast":
            c.prop(mk, "rail_weeds", slider=True)
        c = col.column(align=True)
        c.active = False
        for what, words in parts(laid.type.id):
            row = c.split(factor=0.25)
            row.label(text=what)
            row.label(text=words)


def message(scene, i: str) -> tuple:
    if OR.SAID["text"]:
        return OR.SAID["text"], OR.SAID["bad"]
    ps = OR.problems(scene, i) or OR.problems(scene)
    return (ps[0].words, True) if ps else ("No problems", False)


def draw(col, context, number, more: bool) -> None:
    from .ui_maker_outdoor import _box_title
    scene = context.scene
    mk = scene.fresing.maker
    w = rails.worked(scene)
    n = len(w.net.tracks) if w is not None else 0
    _box_title(col, str(number), TITLE, plural(n, "track") if n else "none yet")
    draw_new(col, scene, mk, more)
    from . import ops_rail_works, ui_rail_works
    if w is not None:                                    # (a bridge needs a track: until there is one, the page stays short)
        ui_rail_works.draw_new(col, scene, mk)
    at = OR.picked(scene)
    if w is not None:
        rows = [*w.net.tracks, *(p for p in w.net.points if T.POINTS[p.row].shape != "buffer" or p.id == at), *w.net.works]
        k = next((k for k, x in enumerate(rows) if x.id == at), 0)
        first = min(max(k - LIST_MOST // 2, 0), max(len(rows) - LIST_MOST, 0))
        wrong = {p.track for p in w.problems}
        c = col.column(align=True)
        for x in rows[first:first + LIST_MOST]:
            text = ops_rail_works.label(w.net, x) if isinstance(x, N.Work) else OR.label(w, x)
            c.operator("fresing.rail_pick", text=text, icon="MOD_ARRAY" if isinstance(x, N.Work) else"ERROR" if x.id in wrong else "TRACKING" if hasattr(x, "beside") else "DECORATE_DRIVER",
                       depress=x.id == at).rid = x.id
        if len(rows) > LIST_MOST:
            r = c.row()
            r.active = False
            r.label(text=f"{len(rows) - LIST_MOST} more: click one in the view")
    t, p = OR.track(scene), OR.node(scene)
    k = ops_rail_works.work(scene)
    if k is not None:
        box = col.box().column()
        ui_rail_works.draw_work(box, scene, mk, k)
        box.operator("fresing.rail_remove", icon="TRASH")
    if t is not None or p is not None:
        box = col.box().column()
        if t is not None:
            draw_track(box, scene, mk, t, more)
        else:
            box.prop(mk, "rail_row", text="Crossing" if p.other else "Turnout")
        box.operator("fresing.rail_remove", icon="TRASH")
    text, bad = message(scene, at)
    c = col.column(align=True)
    c.alert, c.active = bad, bad or bool(OR.SAID["text"])
    a, b = two_rows(text)
    row = c.row()
    row.label(text=a, icon="ERROR" if bad else "CHECKMARK")
    ps = OR.problems(scene)
    if ps:
        k = next((k for k, q in enumerate(ps) if q.words == text), 0)
        row.operator("fresing.rail_show", text="", icon="VIEWZOOM").number = k
    c.label(text=b, icon="BLANK1")
