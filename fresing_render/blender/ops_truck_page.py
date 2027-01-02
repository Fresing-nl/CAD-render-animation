"""The vehicle page's own buttons (task 0883m): which pictures it shows, back, what Random makes one for, the rest of the paint, the logo – and the
user's own vehicles: saved, placed, renamed, copied, deleted, brought in from a file.

The page itself: ``ui_truck_page.py`` (drawing), ``ops_vehicles.py`` (type, design, choices, placing), ``core/vehicles/page.py`` (rules).
**Own vehicles** are ``.frvehicle`` files (``core/vehicles/own.py``) in the folders of Fresing Settings > Locations; ``LIST`` holds what they say –
read when the page opens and after every change here, never while drawing. The Assets window lists the same files (``item``)."""
from __future__ import annotations

import os
import time

import bpy
from bpy.props import EnumProperty, FloatProperty, FloatVectorProperty, IntProperty, StringProperty
from bpy_extras.io_utils import ImportHelper

from ..core import brand
from ..core.vehicles import combination as C, own as OW, page as PG, paint, spec as SP, train_uses
from ..core.words import plural
from . import locations, ops_vehicles as O, vehicle_pictures as VP

CELLS = 15                               # pictures on the page at once
LIST: dict = {"rows": [], "files": {}, "names": {}}      # rows: Own …; files: path -> ((time, size), its ``own.File`` or why not); names: folder -> (when, names)
WHATS = ("own", "designs", "ready", "trailers", "field", "body_paint", "paint", "name", "logo", "wear", "couple")


class Own:
    """One file: its vehicle, or why it cannot be used."""
    __slots__ = ("name", "path", "level", "badge", "sp", "why")

    def __init__(self, path, level="mine", badge="Mine"):
        self.path, self.level, self.badge, self.name = path, level, badge, OW.name_of(path)
        try:
            self.sp, self.why = load(path), ""
        except OW.OwnError as exc:
            self.sp, self.why = None, str(exc)


class _FileKit(str):
    """Keep the picture with this choice through page edits. JSON stores just the usual kit name."""
    def __new__(cls, name, picture):
        obj = super().__new__(cls, name)
        obj.picture = picture
        return obj

    def __getnewargs__(self):
        return str(self), self.picture


def load(path: str) -> dict:
    """The vehicle in a file, read once per change of the file; ``OwnError`` in words."""
    f = look(path)
    return OW.with_kits(f.sp, {k: _FileKit(k, data) for k, data in f.logos.items() if isinstance(data, bytes)})


def look(path: str) -> OW.File:
    """All a file says, read once per change of it."""
    from .. import __version__
    try:
        st = os.stat(path)
        stamp = st.st_mtime_ns, st.st_size
    except OSError:
        stamp = None
    got = LIST["files"].get(path)
    if got is None or got[0] != stamp or stamp is None:
        try:
            v = OW.look(path, __version__)
        except OW.OwnError as exc:
            v = exc
        got = LIST["files"][path] = stamp, v
    if isinstance(got[1], Exception):
        raise OW.OwnError(str(got[1]))
    return got[1]


# ---- the logo in the file (task 0968) --------------------------------------------------------------------------------------

def sent_logo(kit: str) -> str:
    """Only the picture from the selected file. Other files can use the same name."""
    return _unpacked(kit.picture) if isinstance(kit, _FileKit) else ""


def _unpacked(data: bytes) -> str:
    """The picture as a file, "" = the cache cannot be written."""
    import hashlib
    from . import vehicles
    folder = os.path.join(vehicles._folder(), "logos")
    path = os.path.join(folder, f"{hashlib.sha256(data).hexdigest()[:20]}.{OW.picture_type(data)}")
    if os.path.isfile(path) and os.path.getsize(path) == len(data):
        return path
    tmp = f"{path}.{os.getpid()}.tmp"
    try:
        os.makedirs(folder, exist_ok=True)
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
    except OSError as exc:
        print("Fresing Render (vehicles): a logo could not be unpacked:", exc)
        return ""
    return path


def logo_bytes(path: str, most: int = OW.LOGO_MOST) -> bytes | None:
    """The picture as it goes along in a file: as it is, or made smaller until it takes at most ``most`` bytes. None = it cannot be read."""
    import tempfile
    try:
        if os.path.getsize(path) <= most:
            with open(path, "rb") as f:
                data = f.read()
            if OW.picture_type(data):
                return data
        img = bpy.data.images.load(path, check_existing=False)
    except (OSError, RuntimeError):
        return None
    fd, tmp = tempfile.mkstemp(suffix=".png")
    os.close(fd)
    try:
        w, h = img.size
        if not w or not h:
            return None
        for wide in (1024, 768, 512, 384, 256, 128):
            if max(w, h) > wide:
                img.scale(max(1, round(w * wide / max(w, h))), max(1, round(h * wide / max(w, h))))
            img.filepath_raw, img.file_format = tmp, "PNG"
            img.save()
            with open(tmp, "rb") as f:
                data = f.read()
            if len(data) <= most and OW.picture_type(data):
                return data
        return None
    except (OSError, RuntimeError):
        return None
    finally:
        bpy.data.images.remove(img)
        os.remove(tmp)


def logos_of(sp: dict) -> dict:
    """{name: what goes along of it} for every logo on the vehicle (``own.save``)."""
    from . import vehicles
    out = {}
    names = {name for q in C.row(sp) if (name := (q.get("paint") or {}).get("kit"))}
    for n in sorted(names):
        path = vehicles.logo_file(n)
        kits = [brand.load_kit(f, n) for f in locations.paths("brand_kits")]
        out[n] = logo_bytes(path, OW.LOGO_MOST // len(names)) or OW.LOST if path else OW.LOST if any(k is not None and k.logo for k in kits) else OW.WORDS
    return out


def _named(sp: dict) -> dict:
    """A train's "own logo" is the first brand kit when none is chosen: in a file it has its name."""
    from . import vehicle_marks
    if vehicle_marks.choice(sp) != "logo" or sp["paint"].get("kit") or not O.kits():
        return sp
    first = next((k.name for f in locations.paths("brand_kits") for k in brand.list_kits(f)), "")
    return {**sp, "paint": {**sp["paint"], "kit": first}} if first else sp


def along(logos: dict) -> str:
    """The end of the line after a save: what became of its logo."""
    n = sum(len(v) for v in logos.values() if isinstance(v, bytes))
    lost = [k for k, v in logos.items() if v == OW.LOST]
    return (f". Its logo is in the file too ({max(1, round(n / 1000))} kB)" if n else "") + \
        (f". The picture of the logo '{lost[0]}' cannot be read: whoever gets the file sees the name in letters" if lost else "")


def has_logo(name: str) -> bool:
    from . import vehicles
    return bool(vehicles.logo_file(name))


def new_kit(name: str, picture: str) -> brand.BrandKit:
    """A brand kit of its own for a logo, never over one that is there: it gets a number then. ``ValueError`` / ``OSError``."""
    folder = locations.save_folder("brand_kits")
    if not folder:
        raise ValueError(locations.no_folder_text("brand_kits"))
    there = {k.name.casefold() for k in O.kits()} | {brand.SHIPPED_NAME.casefold()}
    base, n = name, 2
    while name.casefold() in there or os.path.exists(brand.kit_files(folder, name)[0]):      # ("A&B" and "A B" are one file)
        name, n = f"{base} ({n})", n + 1
    kit = brand.save_kit(folder, brand.BrandKit(name=name), picture)
    locations._changed()
    return kit


def _same_picture(path: str, data: bytes) -> bool:
    if logo_bytes(path) == data:
        return True
    other = _unpacked(data)
    a, b = (VP._pixels(p, 256) if p else None for p in (path, other))
    return a is not None and b is not None and a.shape == b.shape and float(abs(a - b).mean()) < .004


def _take_logos(f: OW.File) -> tuple:
    """The logos in a file become brand kits here, where there is none like it -> (the vehicle, its logos: under a name of their own where another logo
    has theirs; the lines to say)."""
    from . import vehicles
    names, said = {}, []
    for n, got in f.logos.items():
        if not isinstance(got, bytes) or n not in OW.kits_of(f.sp):
            continue
        kit = next((k for folder in locations.paths("brand_kits") for k in (brand.load_kit(folder, n),) if k is not None and k.name.casefold() == n.casefold()), None)
        if kit is not None and _same_picture(vehicles.logo_file(n), got):
            continue
        try:
            path = _unpacked(got)
            if not path:
                raise ValueError("its picture could not be unpacked")
            names[n] = new_kit(n[:60].strip() or "Logo", path).name
            said.append(f"Its logo is your brand kit '{names[n]}' now")
        except (ValueError, OSError) as exc:
            said.append(f"Its logo '{n}' could not be kept as a brand kit: {exc}")
    return OW.with_kits(f.sp, names), {names.get(n, n): v for n, v in f.logos.items()}, said


def look_up() -> list:
    """Read the folders of own vehicles (not while drawing)."""
    LIST["rows"] = [Own(path, loc.level, loc.badge) for _k, _n, path, loc in locations.items(OW.KIND, (OW.EXT,), walk=True)]
    return LIST["rows"]


def rows(group: str = "") -> list:
    """The own vehicles of a type, and the files that cannot be used, last."""
    ok = [r for r in LIST["rows"] if r.sp is not None and (not group or SP.get(r.sp["kind"]).group == group)]
    return ok + [r for r in LIST["rows"] if r.sp is None]


def types(p) -> list:
    """The types Mine and Ready-made show: that of the whole first – a truck with its trailer is saved as a truck –, then that of the one that is changed."""
    return list(dict.fromkeys((p.lead, p.group)))


def mine(p) -> list:
    """``rows`` of the page's types."""
    got = [r for g in types(p) for r in rows(g) if r.sp is not None]
    return got + [r for r in LIST["rows"] if r.sp is None]


def specs() -> list:
    """The own vehicles, for Random."""
    return [r.sp for r in LIST["rows"] if r.sp is not None]


def changed() -> None:
    """After a file came, went or changed."""
    from . import asset_sources
    LIST["names"].clear()
    locations._changed()
    look_up()
    asset_sources.refresh_local(force=True)
    if O.page() is not None:
        O.ready()


# ---------------------------------------------------------------------------
# which pictures the page shows
# ---------------------------------------------------------------------------

def shown() -> dict:
    """{"what": one of ``WHATS``, "arg": the choice's path, "act": SET / ADD, "at": the first picture}."""
    p, s = O.page(), O.PAGE.get("show")
    if p is not None and s is not None and s["what"] == "trailers" and (p.one or not C.pulls(p.whole) or int(s["arg"] or 1) > len(p.row)):
        s = None
    if p is not None and s is not None and s["what"] == "couple" and (not p.train or p.one):
        s = None
    if s is None or p is not None and s["what"] == "field" and not _there(p.sp, s["arg"]):
        s = O.PAGE["show"] = {"what": "own" if p is not None and any(r.sp for r in mine(p)) else "designs", "arg": "", "act": "SET", "at": 0}
    return s


def _there(sp: dict, path: str) -> bool:
    name, *rest = path.split(".")
    if not hasattr(SP.field_of(sp, name), "options"):                    # (axles: pictures on a truck, a plain number on a trailer)
        return False
    return not rest or int(rest[0]) < len(PG.entries(sp, name))


def show(what: str, arg: str = "", act: str = "SET", at: int = 0) -> None:
    VP.drop_waiting()
    O.PAGE["show"] = {"what": what, "arg": arg, "act": act, "at": at}


_PLAIN: dict = {}


def plain_and(sp: dict, path: str, option: str) -> tuple | None:
    """(a usual vehicle of this design, the same one with this option) for the option's picture; None when no vehicle can have it.
    The usual one: so the pictures stay the same whatever else is chosen, and are made once per PC."""
    d = SP.design_of(sp)
    name, *rest = path.split(".")
    carry = tuple((f.id, sp.get(f.id)) for f in SP.fields(sp) if f.sort == "one") if SP.field_of(PG.sample(d), name) is None else ()
    k = (d.id, path if not rest else (name, PG.entries(sp, name)[int(rest[0])][0], rest[1]), option, carry)
    if k not in _PLAIN:
        if len(_PLAIN) > 2000:
            _PLAIN.clear()
        _PLAIN[k] = _plain_and(sp, d, name, rest, option)
    return _PLAIN[k]


def _plain_and(sp, d, name, rest, option):
    base = {**PG.sample(d), "dirt": 0.0}
    if SP.field_of(base, name) is None:                                  # (a choice of one body or crane: that one on it first)
        for f in SP.fields(sp):
            if f.sort != "one" or SP.field_of(base, name) is not None:
                continue
            try:
                base = SP.change(base, **{f.id: sp.get(f.id)})
            except ValueError:
                pass
    if name == "body_cargo" and SP.field_of(base, "body_open") is not None:      # (a load is seen through open doors)
        for i in ("rear", "all"):
            if i in SP.field_of(base, "body_open").ids() and not SP.why_not(base, "body_open", i):
                base = SP.change(base, body_open=i)
                break
    for b in (base, {**sp, "dirt": 0.0, "paint": base["paint"]}):
        f = SP.field_of(b, name)
        if f is None:
            continue
        try:
            if rest:
                thing = PG.entries(sp, name)[int(rest[0])][0]
                g = next(g for g in f.option(thing).fields if g.id == rest[1])
                other = next((i for i in g.ids() if i != option), option)
                return SP.change(b, **{name: [[thing, {rest[1]: other}]]}), SP.change(b, **{name: [[thing, {rest[1]: option}]]})
            if f.sort == "several":
                return SP.change(b, **{name: []}), SP.change(b, **{name: [option]})
            new = SP.change(b, **{name: option})
            if SP.value(b, name) == option:                              # (the usual one itself: beside the option most unlike it, the next that can be)
                for i in f.ids():
                    if i != option and not SP.why_not(b, name, i):
                        return SP.change(b, **{name: i}), new
            return b, new
        except ValueError:
            continue
    return None


# ---------------------------------------------------------------------------
# buttons
# ---------------------------------------------------------------------------

class FRESING_OT_veh_show(O._Page, bpy.types.Operator):
    """Shows these as pictures"""
    bl_idname = "fresing.veh_show"
    bl_label = "Show"

    what: EnumProperty(items=[(w, w, "") for w in WHATS], options={"SKIP_SAVE", "HIDDEN"})
    arg: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    act: StringProperty(default="SET", options={"SKIP_SAVE", "HIDDEN"})
    at: IntProperty(default=0, min=0, options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        if properties.at or properties.what == shown()["what"] and properties.arg == shown()["arg"]:
            return "Turns to these pictures"
        return {"own": "The vehicles you saved with Save as mine…, and your department's and company's. Click one to start from it",
                "designs": "A picture of every design of this type",
                "ready": "Ready vehicles that come with the app. Click one to start from it",
                "couple": "Shows every locomotive, wagon and train as pictures, on the left: click one there to couple it behind the chosen line. Grey: it does not couple there",
                "trailers": "Shows every trailer behind this truck: all designs, the ready ones and your own. Grey: it does not fit as everything is now",
                "field": "Shows every option of this choice as a picture, on the left. Click one there to put it on",
                "body_paint": "Shows this vehicle in every ready paint: cab, frame and body in colours that go together. Click one to take it",
                "paint": "Shows this vehicle in every paint scheme. Click one to paint it so",
                "name": "Shows this vehicle with the name of every invented company. Click one to put it on",
                "logo": "Shows this vehicle with the logo of each of your brand kits. Click one to put it on",
                "wear": "Shows this vehicle washed, dusty, muddy, salted and faded. Click one to choose it"}[properties.what]

    def execute(self, context):
        if self.what == "own":
            look_up()
        show(self.what, self.arg, self.act, self.at)
        return self.done()


class FRESING_OT_veh_back(O._Page, bpy.types.Operator):
    """One step back on this page, up to ten: also after Random. The project does not change"""
    bl_idname = "fresing.veh_back"
    bl_label = "Back"

    @classmethod
    def poll(cls, context):
        return super().poll(context) and bool(O.page().past)

    def execute(self, context):
        O.page().back()
        return self.done()


class FRESING_OT_veh_wish(O._Page, bpy.types.Operator):
    """What Random makes"""
    bl_idname = "fresing.veh_wish"
    bl_label = "Random makes"

    which: EnumProperty(items=[("use", "Use", ""), ("place", "Place", ""), ("mine", "Mine", ""), ("give", "Give", "")], options={"SKIP_SAVE", "HIDDEN"})
    value: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        v = properties.value
        if properties.which == "use" and O.page() is not None and O.page().group == "rail":
            u = train_uses.use(v)
            return f"{train_uses.why_not(u) or f'From now on Random makes these: {u.about}'}" if u is not None else "Random makes any train, as often as each is seen"
        if properties.which == "use":
            return f"From now on Random makes vehicles for this work: the right {'type, length, doors, seats, sign' if O.page() is not None and O.page().group == 'bus' else 'cab, axles, body'}, colours and wear" if v else "Random makes them for any work, as often as each is seen"
        if properties.which == "place":
            return "From now on Random makes vehicles as they are seen there" if v else "Random makes them for any place"
        if properties.which == "mine":
            return {"NO": "Random puts new vehicles together", "HALF": "Every second one, on average, is one of the vehicles you saved",
                    "ONLY": "Random takes one of the vehicles you saved"}.get(v, cls.__doc__)
        return {"": "Each selected vehicle changes only in what you choose on this page", PG.ALL: "Every selected vehicle becomes this one"}.get(
            v, f"Every selected vehicle gets this one's {v.lower()}; everything else on it stays as it is")

    def execute(self, context):
        p = O.page()
        setattr(p, self.which, self.value)
        if p.group == "rail":
            pass
        elif self.which in ("use", "place") and p.use and p.place and not any(u.id == p.use for u in PG.table_of(p.group).uses(p.place)):
            setattr(p, "place" if self.which == "use" else "use", "")     # (that work is not seen at that place: the newer wish counts)
        return self.done()


class FRESING_OT_veh_lock_group(O._Page, bpy.types.Operator):
    """Locks every row of this group, so Random leaves them as they are. Click again to unlock them"""
    bl_idname = "fresing.veh_lock_group"
    bl_label = "Lock the group"

    heading: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        O.page().lock_group(self.heading)
        return self.done()


class FRESING_OT_veh_word(O._Page, bpy.types.Operator):
    """Sets this on the paint"""
    bl_idname = "fresing.veh_word"
    bl_label = "Set"

    key: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    value: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        k, v = properties.key, properties.value
        if k == "name":
            return f"Puts the name of {v} on it: an invented company. Your own logo goes" if v else "No company's name on it"
        if k == "logo":
            return f"Puts the logo of your brand kit '{v}' on it, in any paint. The company's name goes" if v else "No logo on it"
        if k == "logo_at":
            return "Puts the logo there too, or takes it away there"
        if k == "wear":
            return "Sets the dirt that goes with it too" if v else "Only the dirt you choose below"
        if k in ("finish", "body_finish"):
            return "How the paint shines"
        return "As usual: no colour of its own" if not v else cls.__doc__

    def execute(self, context):
        p = O.page()
        {"name": p.name, "logo": p.logo, "logo_at": p.logo_on, "wear": p.wear}.get(self.key, lambda v: p.set_paint(**{self.key: v}))(self.value)
        return self.done()


class FRESING_OT_veh_accessories(O._Page, bpy.types.Operator):
    """Fit a set to the cab. Change each part separately afterwards, or press Back to undo the set"""
    bl_idname = "fresing.veh_accessories"
    bl_label = "Fit accessories"

    key: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        O.page().accessories(self.key)
        return self.done()


class FRESING_OT_veh_quality(O._Page, bpy.types.Operator):
    """How finely this vehicle is drawn"""
    bl_idname = "fresing.veh_quality"
    bl_label = "Quality"

    value: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        if properties.value == SP.FULL:
            return "Shows this truck with everything inside the cab and with panels that have both their sides, however far away it is. For the one the film is about. Making it takes longer the first time"
        return "Shows this vehicle as finely as its size in the picture asks for. Right for nearly every vehicle"

    def execute(self, context):
        O.page().quality(self.value)
        return self.done()


class FRESING_OT_veh_logo_file(O._Page, bpy.types.Operator, ImportHelper):
    """Pick a logo as a PNG or JPG picture: it becomes a brand kit of its own under the file's name, and goes on this vehicle"""
    bl_idname = "fresing.veh_logo_file"
    bl_label = "Logo from a picture…"

    filter_glob: StringProperty(default="*.png;*.jpg;*.jpeg", options={"HIDDEN"})

    def execute(self, context):
        if not locations.save_folder("brand_kits"):
            self.report({"WARNING"}, locations.no_folder_text("brand_kits"))
            return {"CANCELLED"}
        try:
            kit = new_kit(os.path.splitext(os.path.basename(self.filepath))[0].strip() or "My logo", self.filepath)
        except (ValueError, OSError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        O.page().logo(kit.name)
        self.report({"INFO"}, f"The logo is on it, and kept as your brand kit '{kit.name}'")
        return self.done()


# ---------------------------------------------------------------------------
# own vehicles
# ---------------------------------------------------------------------------

class FRESING_OT_veh_put(O._Page, bpy.types.Operator):
    """Starts from this vehicle: its choices come on the page. Change what you like, then place it"""
    bl_idname = "fresing.veh_put"
    bl_label = "Take this one"

    path: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    ready: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        r = next((r for r in LIST["rows"] if r.path == properties.path), None)
        if r is not None and r.why:
            return r.why
        return " ".join(cls.__doc__.split()) + (f". {C.title(r.sp)} ({r.badge})" if r is not None else "")

    def execute(self, context):
        p = O.page()
        more = []
        try:
            if self.path:
                more = look(self.path).said(has_logo)
            sp = load(self.path) if self.path else next(sp for i, _n, sp in all_ready() if i == self.ready)
        except OW.OwnError as exc:
            p.said = [str(exc)]
            return self.done()
        except StopIteration:
            return {"CANCELLED"}
        if p.put(sp, self.path) and more:
            p.said = [". ".join([*more, *p.said])]
        return self.done()


def _main(context):
    """A window opened from the page's window would be as small as a piece of it: open it from the main view."""
    from .ops_sling_tables import _main_view
    return _main_view(context)


def _taken(folder: str, name: str) -> bool:
    """Whether a name is taken, asked at every redraw: the folder is read once in 2 s."""
    got = LIST["names"].get(folder)
    if got is None or time.monotonic() - got[0] > 2.0:
        try:
            names = {f.casefold() for f in os.listdir(folder)}
        except OSError:
            names = set()
        got = LIST["names"][folder] = time.monotonic(), names
    return (name.strip() + OW.EXT).casefold() in got[1]


def keep(sp: dict, name: str, folder: str = "", replace: bool = False) -> str:
    """Saves a vehicle as the user's own, its logo in the file -> its file. ``OwnError`` in words."""
    from .. import __version__
    folder = folder or locations.save_folder(OW.KIND)
    if not folder:
        raise OW.OwnError(locations.no_folder_text(OW.KIND))
    sp = _named(sp)
    path = OW.save(sp, folder, name, __version__, replace, logos_of(sp))
    locations.made(folder)
    changed()
    return path


def by_itself(p) -> dict:
    """The vehicle of the row that is changed, alone: in its own paint, a trailer on its legs."""
    sp = C.alone({**p.sp, "paint": {k: v for k, v in p.sp["paint"].items() if k != "on"}})
    f = SP.field_of(sp, "legs")
    return SP.change(sp, legs="down") if f is not None and f.sort == "one" and "down" in f.ids() else sp


def train_name(whole: dict) -> str:
    """"Electric, 26 vehicles": the start of a name of the user's own."""
    from ..core.vehicles import train_row as R
    a, b = R.groups(whole)[0]
    n = len(C.row(whole))
    return R.name_of(whole, a, b).split(",")[0] + (f", {n} vehicles" if n > b - a else "")


class FRESING_OT_veh_save(O._Page, bpy.types.Operator):
    """Saves this vehicle under a name of your own, with every choice and its paint. From then on it stands first on this page and in the Assets
    window, in every project, and Random can use it"""
    bl_idname = "fresing.veh_save"
    bl_label = "Save as mine…"
    fr_form = "window"

    name: StringProperty(name="Name", description="The name it gets on the page, in the Assets window and as a file")
    where: EnumProperty(name="Keep in", items=locations.where_items(OW.KIND),
                        description="The folder it goes into: your own, or your department's or company's when you may write to it "
                                    "(Fresing Settings > Locations)")
    what: EnumProperty(name="Save", items=[("ALL", "All of it", "The whole combination or train as one: one click puts it down, coupled"),
                                           ("ONE", "Only the one I change", "Only the vehicle whose choices the page shows now, by itself")],
                       default="ALL", description="The whole combination, or only one of its vehicles")
    taken: EnumProperty(name="If the name exists", default="BOTH",
                        items=[("BOTH", "Keep both", "The new one gets a number behind its name"),
                               ("REPLACE", "Replace", "The vehicle saved under this name before is gone. Vehicles placed from it stay as they are")],
                        description="What happens when there is a vehicle of this name already")

    def invoke(self, context, _event):
        from . import form_window
        p = O.page()
        self.what = "ALL"
        self.name = OW.name_of(p.own) if p.own else OW.good_name(train_name(p.whole)) if p.train and len(p.row) > 1 else OW.good_name(" + ".join(SP.title(q).split(",")[0] for q in p.row))
        self.taken = "BOTH"

        with context.temp_override(**(_main(context) or {})):
            return form_window.open(self, context, width=460, height=300, title="Save as mine", confirm="Save", icon="FILE_TICK")

    def draw(self, context):
        from .ui import wrap
        layout, p = self.layout, O.page()
        layout.prop(self, "name")
        if p is not None and len(p.row) > 1:
            layout.row(align=True).prop(self, "what", expand=True)
        folder = locations.where_value(self.where)
        if len(locations.save_choices(OW.KIND)) > 1:
            layout.prop(self, "where")
        else:
            folder = locations.save_folder(OW.KIND, make=False)
            wrap(layout, context, f"Kept in {folder}" if folder else locations.no_folder_text(OW.KIND))
        there = bool(folder) and _taken(folder, self.name)
        row = layout.row(align=True)                                     # (always there: nothing under it moves)
        row.enabled = there
        row.prop(self, "taken", expand=True)
        why = OW.bad_name(self.name)
        wrap(layout, context, why or (f"'{self.name.strip()}' is there already" if there else "Its picture is made by itself"), icon="ERROR" if why else "INFO")

    def execute(self, context):
        p = O.page()
        try:
            only = self.what == "ONE" and len(p.row) > 1
            path = keep(by_itself(p) if only else p.whole, self.name, locations.where_value(self.where), self.taken == "REPLACE")
        except OW.OwnError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        if not only:                                                     # ("Save over" writes what is on the page)
            p.own = path
        show("own")
        self.report({"INFO"}, f"Saved: '{OW.name_of(path)}' stands first on the page and in the Assets window{along(look(path).logos)}")
        return self.done()


class _File(O._Page):
    """For one own vehicle's file."""
    path: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def poll(cls, context):
        return not O._quiet_scene(context)

    def run(self, do) -> set:
        try:
            said = do()
        except OW.OwnError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        changed()
        self.report({"INFO"}, said)
        return {"FINISHED"}


class FRESING_OT_veh_over(_File, bpy.types.Operator):
    """Saves what is on the page over the vehicle it was taken from. Vehicles placed from it stay as they are"""
    bl_idname = "fresing.veh_over"
    bl_label = "Save over it"

    @classmethod
    def poll(cls, context):
        p = O.page()
        return super().poll(context) and p is not None and bool(p.own)

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(self, event, title="Save over it?", message=f"'{OW.name_of(O.page().own)}' becomes what is on the page now")

    def execute(self, context):
        p = O.page()
        return self.run(lambda: f"Saved over '{OW.name_of(p.own)}'{along(look(keep(p.whole, OW.name_of(p.own), os.path.dirname(p.own), True)).logos)}")


class FRESING_OT_veh_own_copy(_File, bpy.types.Operator):
    """Makes a second one beside it, with a number behind its name"""
    bl_idname = "fresing.veh_own_copy"
    bl_label = "Copy"

    def execute(self, context):
        from .. import __version__
        return self.run(lambda: f"Copied: '{OW.name_of(OW.copy(self.path, '', __version__))}'")


class FRESING_OT_veh_own_rename(_File, bpy.types.Operator):
    """Gives this vehicle another name. Vehicles placed from it stay as they are"""
    bl_idname = "fresing.veh_own_rename"
    bl_label = "Rename…"
    fr_form = "window"

    name: StringProperty(name="Name", description="The name it gets on the page, in the Assets window and as a file")

    def invoke(self, context, _event):
        from . import form_window
        self.name = OW.name_of(self.path)
        with context.temp_override(**(_main(context) or {})):
            return form_window.open(self, context, width=420, height=190, title="Rename this vehicle", confirm="Rename", icon="GREASEPENCIL")

    def draw(self, context):
        from .ui import wrap
        self.layout.prop(self, "name")
        why = OW.bad_name(self.name)
        wrap(self.layout, context, why or "Its file gets this name too", icon="ERROR" if why else "INFO")

    def execute(self, context):
        def do():
            new = OW.rename(self.path, self.name)
            if O.page() is not None and O.page().own == self.path:
                O.page().own = new
            return f"It is called '{OW.name_of(new)}' now"
        return self.run(do)


class FRESING_OT_veh_own_delete(_File, bpy.types.Operator):
    """Deletes this vehicle's file. Vehicles placed from it stay as they are"""
    bl_idname = "fresing.veh_own_delete"
    bl_label = "Delete"

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(self, event, title=f"Delete '{OW.name_of(self.path)}'?",
                                                     message="Its file is deleted: Ctrl+Z does not bring it back. Vehicles placed from it stay")

    def execute(self, context):
        def do():
            OW.delete(self.path)
            if O.page() is not None and O.page().own == self.path:
                O.page().own = ""
            return f"'{OW.name_of(self.path)}' is deleted"
        return self.run(do)


class FRESING_OT_veh_own_bring(O._Base, bpy.types.Operator, ImportHelper):
    """Brings in a vehicle somebody sent you: pick its .frvehicle file. It is copied to your own vehicles"""
    bl_idname = "fresing.veh_own_bring"
    bl_label = "Bring one in…"
    bl_options = {"INTERNAL"}

    filter_glob: StringProperty(default="*" + OW.EXT, options={"HIDDEN"})

    def execute(self, context):
        from .. import __version__
        folder = locations.save_folder(OW.KIND)
        if not folder:
            self.report({"WARNING"}, locations.no_folder_text(OW.KIND))
            return {"CANCELLED"}
        try:
            f = OW.look(self.filepath, __version__)
            sp, logos, said = _take_logos(f)
            path = OW.save(sp, folder, OW.name_of(self.filepath), f.app if f.newer else __version__, logos=logos)
        except OW.OwnError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        locations.made(folder)
        said = [*look(path).said(has_logo), *said]
        p = O.page()
        if p is not None:
            if p.put(load(path), path) and said:
                p.said = [". ".join([*said, *p.said])]
            show("own")
        changed()
        self.report({"WARNING"} if f.newer or len(said) > sum(t.startswith("Its logo is your") for t in said) else {"INFO"},
                    ". ".join([f"'{OW.name_of(path)}' is one of your own vehicles now", *said]))
        return {"FINISHED"}


# ---------------------------------------------------------------------------
# the Assets window
# ---------------------------------------------------------------------------

def _size(sp: dict) -> tuple:
    """Of a combination: all of it, coupled and straight."""
    return C.size(sp)


def item(path: str, level: str, label: str):
    """The Assets window's item of a file (any thread: nothing of the scene)."""
    from ..core import asset_picker as AP
    base = {"key": f"{level}:{path}", "kind": "vehicle", "name": OW.name_of(path), "source": level, "source_label": label, "licence": "own", "may_travel": "yes", "file": path}
    try:
        base["size_bytes"] = os.path.getsize(path)
        sp = load(path)
        big = _size(sp)
    except (OW.OwnError, OSError) as exc:
        return AP.Item(**base, icon="ERROR", description=str(exc), note=str(exc))
    return AP.Item(**base, icon="AUTO", description=f"{C.title(sp)}. A vehicle you saved", tags=(SP.GROUPS[SP.get(sp["kind"]).group], SP.get(sp["kind"]).title),
                   size_m=big, code="own:" + SP.write(sp))


def ready_items(licence: str) -> list:
    from ..core import asset_picker as AP
    return [AP.Item(key=f"fresing:vehicle:{i}", kind="vehicle", name=n, source="pack", source_label="Fresing", licence=licence, may_travel="yes", icon="AUTO", code=SP.write(sp),
                    description=f"{C.title(sp)}. Change what you like once it stands there", tags=(SP.GROUPS[SP.get(sp["kind"]).group],), size_m=_size(sp))
            for i, n, sp in all_ready()]


def all_ready() -> list:
    """The ready vehicles and the ready trains."""
    return [*OW.ready(), *OW.ready("rail")]


def of_code(code: str) -> dict | None:
    return SP.read(code[4:] if code.startswith("own:") else code)


class FRESING_OT_veh_asset_use(O._Base, bpy.types.Operator):
    """Puts this vehicle on the mouse: click in the 3D view where it goes"""
    bl_idname = "fresing.veh_asset_use"
    bl_label = "Put it in the view"
    bl_options = {"INTERNAL"}

    key: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        why = start_key(self.key)
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        return {"FINISHED"}


def start_key(key: str) -> str:
    """An item of the Assets window goes on the mouse; "" or why it cannot."""
    level, _c, rest = key.partition(":")
    try:
        sp = next(sp for i, _n, sp in all_ready() if key == f"fresing:vehicle:{i}") if level == "fresing" else load(rest)
    except (OW.OwnError, StopIteration) as exc:
        return str(exc) or "This version of the app has no such vehicle"
    O.PAGE["page"], O.PAGE["show"] = PG.Page(sp), None
    O.PAGE["page"].own = "" if level == "fresing" else rest
    if bpy.app.background:
        return ""
    from . import ops_material_picker as OM, vehicle_hold

    def close():
        try:
            bpy.ops.fresing.materials_close()
        except RuntimeError as exc:
            print("Fresing Render (vehicles):", exc)
        bpy.app.timers.register(go, first_interval=0.3)

    def go():
        VP.ask(sp)
        vehicle_hold.start_soon("fresing.veh_place")
    bpy.app.timers.register(close if OM.materials_windows() else go, first_interval=0.05)
    return ""


# ---------------------------------------------------------------------------
# menus and sliders
# ---------------------------------------------------------------------------

class FRESING_MT_veh_uses(bpy.types.Menu):
    bl_label = "What is it for?"
    bl_description = "What Random makes vehicles for"

    def draw(self, context):
        p = O.page()
        if p is None:
            return
        if p.group == "rail":
            for u, text, why in (("", "Any train", ""), *((u.id, u.label, train_uses.why_not(u)) for u in train_uses.USES)):
                r = self.layout.row()
                r.active = not why
                op = r.operator("fresing.veh_wish", text=text, icon="CHECKMARK" if p.use == u else "BLANK1")
                op.which, op.value = "use", u
            return
        for u, text in (("", "Any work"), *((u.id, u.label) for u in PG.table_of(p.group).uses(p.place))):
            op = self.layout.operator("fresing.veh_wish", text=text, icon="CHECKMARK" if p.use == u else "BLANK1")
            op.which, op.value = "use", u


class FRESING_MT_veh_places(bpy.types.Menu):
    bl_label = "Where?"
    bl_description = "Where the vehicles Random makes are seen"

    def draw(self, context):
        p = O.page()
        if p is None:
            return
        for i, text in (("", "Anywhere"), *PG.table_of(p.group).PLACES.items()):
            op = self.layout.operator("fresing.veh_wish", text=text, icon="CHECKMARK" if p.place == i else "BLANK1")
            op.which, op.value = "place", i


class FRESING_MT_veh_mine(bpy.types.Menu):
    bl_label = "Random takes"
    bl_description = "Whether Random uses the vehicles you saved"

    def draw(self, context):
        p = O.page()
        for i, text in PG.MINE.items():
            op = self.layout.operator("fresing.veh_wish", text=text, icon="CHECKMARK" if p is not None and p.mine == i else "BLANK1")
            op.which, op.value = "mine", i


class FRESING_MT_veh_give(bpy.types.Menu):
    bl_label = "What the selected vehicles get"
    bl_description = "What of this page goes to every selected vehicle"

    def draw(self, context):
        p = O.page()
        if p is None:
            return
        for i, text in (("", "Only what I choose here"), (PG.ALL, "Everything"), *((h, f"The whole group: {h}") for h in headings(p.sp))):
            op = self.layout.operator("fresing.veh_wish", text=text, icon="CHECKMARK" if p.give == i else "BLANK1")
            op.which, op.value = "give", i


def headings(sp: dict) -> list:
    """The page's groups in their order: those of the vehicle's choices, Paint and Condition last."""
    return [*(h for h, _f in PG.groups_of(sp) if h != PG.DIRT), PG.PAINT, PG.DIRT]


class FRESING_MT_veh_own(bpy.types.Menu):
    bl_label = "This vehicle"
    bl_description = "Rename, copy, delete or send this vehicle of yours"

    def draw(self, context):
        path, col = getattr(context, "fr_vpath", ""), self.layout
        col.operator("fresing.veh_own_rename", icon="GREASEPENCIL").path = path
        col.operator("fresing.veh_own_copy", icon="DUPLICATE").path = path
        col.operator("fresing.show_in_folder", text="Send it: show its file", icon="FILE_FOLDER").path = path
        col.separator()
        col.operator("fresing.veh_own_delete", icon="TRASH").path = path


OWN_COLOURS = {**{k: t for k, t in paint.PARTS.items() if k not in O.COLOURS}, "ink": "Letters", "shade": "Letters, second colour"}

def full_test(scene, metric=lambda name, s: None) -> str:
    """The tour's and the PC check's (task 1017a): one of two equal trucks in full detail and back; the other one stays as it is."""
    import time

    from . import vehicles as B
    sp = SP.change(SP.new("truck", design="truck_town", seed=3), doors="driver")
    a, b = B.add(scene, sp, (0.0, 0.0, 0.0), name="Full detail"), B.add(scene, sp, (0.0, 9.0, 0.0), name="Automatic")
    text = a[B.TEXT]

    def shown() -> dict:
        for r in (a, b):
            B.set_level(r, "NEAR")
        bpy.context.view_layer.update()
        got = {a.name: 0, b.name: 0}
        for i in bpy.context.evaluated_depsgraph_get().object_instances:
            if i.is_instance and i.object.type == "MESH":
                root = B.of_hit(scene, i.object, i.matrix_world)
                if root is not None and root.name in got:
                    got[root.name] += len(i.object.data.polygons)
        return got
    usual = shown()
    t = time.perf_counter()
    B.change(scene, a, quality=SP.FULL)
    metric("full_first", time.perf_counter() - t)
    full = shown()
    if full[b.name] != usual[b.name] or full[a.name] < 2 * usual[a.name]:
        raise RuntimeError(f"Full detail shows {full[a.name]:,} triangles instead of {usual[a.name]:,}, the truck beside it {full[b.name]:,} instead of {usual[b.name]:,}")
    B.change(scene, a, quality=None)
    if a[B.TEXT] != text or shown() != usual:
        raise RuntimeError("Back at Automatic the truck is another one than before")
    t = time.perf_counter()
    B.change(scene, a, quality=SP.FULL)
    metric("full_again", time.perf_counter() - t)
    return f"{usual[a.name]:,} triangles at Automatic, {full[a.name]:,} in full detail, the truck beside it unchanged"


def full_camera(scene, name: str):
    """Looks in at the open driver's door of the truck of ``full_test``."""
    from mathutils import Matrix, Vector

    from . import cameras
    cam = cameras.add_camera(scene, "FRONT", 30.0, name)
    at, to = Vector((-1.0, 3.6, 2.35)), Vector((.70, .55, 1.75))
    cam.matrix_world = Matrix.Translation(at) @ (at - to).to_track_quat("Z", "Y").to_matrix().to_4x4()
    scene.camera = cam
    return cam


CLASSES = (FRESING_OT_veh_show, FRESING_OT_veh_back, FRESING_OT_veh_wish, FRESING_OT_veh_lock_group, FRESING_OT_veh_word, FRESING_OT_veh_quality, FRESING_OT_veh_accessories, FRESING_OT_veh_logo_file, FRESING_OT_veh_put,
           FRESING_OT_veh_save, FRESING_OT_veh_over, FRESING_OT_veh_own_copy, FRESING_OT_veh_own_rename, FRESING_OT_veh_own_delete, FRESING_OT_veh_own_bring,
           FRESING_OT_veh_asset_use, FRESING_MT_veh_uses, FRESING_MT_veh_places, FRESING_MT_veh_mine, FRESING_MT_veh_give, FRESING_MT_veh_own)


def _word(key: str, usual, turn=lambda v: v):
    def get(_self):
        p = O.page()
        return turn((p.sp.get("paint") or {}).get(key, usual)) if p else turn(usual)

    def put(_self, v):
        if O.page() is not None and get(None) != v:
            O.page().set_paint(key, **{key: v})
            O.ready()
    return get, put


def register() -> None:
    WM = bpy.types.WindowManager
    for k, text in OWN_COLOURS.items():
        get, put, words, typed = O._colour(k)
        setattr(WM, f"fr_v_{k}", FloatVectorProperty(name=text, size=3, subtype="COLOR", min=0.0, max=1.0, get=get, set=put, description="A colour of its own. Click it to pick one"))
        setattr(WM, f"fr_v_{k}_ral", StringProperty(name=text, get=words, set=typed, description="Type a RAL number, such as 5010, or a colour as #1A2B3C. Empty = as usual"))
    get, put = _word("logo_size", 1.0, float)
    WM.fr_v_logo_size = FloatProperty(name="Logo size", min=.2, max=2.0, precision=2, get=get, set=put, description="1 = as large as suits the place. What does not fit is made smaller")
    get, put = _word("number", "", lambda v: "" if v is None else str(v))

    def typed(_self, t):
        t = t.strip()
        if t and not (t.isdigit() and int(t) < 100):
            O.page().said = ["The number on it goes from 0 to 99"]
            O.ready()
            return
        put(_self, t)
    WM.fr_v_number = StringProperty(name="Number", get=get, set=typed, description="The fleet number on it, 0 to 99. Empty = none")


def unregister() -> None:
    for name in ("fr_v_logo_size", "fr_v_number", *(f"fr_v_{k}{e}" for k in OWN_COLOURS for e in ("", "_ral"))):
        try:
            delattr(bpy.types.WindowManager, name)
        except AttributeError:
            pass
    LIST.update(rows=[], files={}, names={})
    _PLAIN.clear()
