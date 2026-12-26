"""The user's units for the screen (task 0536b, study 0536 picks 2, 3, 7, 8 + the owner's note) – no Blender.

One small file per user, ``<config>/fresing_units.json`` (Blender forgets an extension's own preferences over a restart
while the app template is on – CLAUDE.md section 8, task 0278 – and a list of presets is no preference anyway)::

    {"format": "fresing-units", "version": 1,
     "working": {<Preset.to_dict()>},            # the units in use now (every kind, decimals, sign, knot, fraction)
     "from": "Metric",                           # the preset they were picked from ("" = none)
     "decimal": null, "knot": "kn",              # the user's own decimal sign (null = follow) and knot symbol
     "mine": [{<Preset.to_dict()>}, …],          # his own named presets
     "tip": "shown"}                             # the one-time decimal-comma tip ("" = not yet)

* **The working set is the truth.** The screen shows ``working``; ``from`` only names it. A change of one kind keeps
  ``from`` and the menu reads "Metric (changed)" (the sea types' "(changed)", task 0402) – Save puts it into an own
  preset of that name, Save as… makes a new one. A built-in (Metric, Imperial) or a company / department preset
  (0536c) is never overwritten: Save there means Save as….
* Only what differs from a new user's start (Metric, follow, kn, no own presets, no tip) is written: a new user has
  no file.
* **Reading never fails** (like ``settings_file``): no file = Metric; a broken file is copied aside and Metric used,
  with one plain note; a preset that cannot be read fully keeps what it can (``units.from_dict``'s notes).
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field

from . import units as U
from .settings_file import keep_broken

FILE_NAME = "fresing_units.json"
FORMAT = "fresing-units"
VERSION = 1
NAME_MAX = 40
BUILTIN_NAMES = tuple(p.name for p in U.BUILTIN)


@dataclass
class Store:
    """What the user chose: ``working`` (a ``units.Preset``), the name it came from, his own sign and knot, his own
    presets and whether the decimal-comma tip was shown."""
    working: U.Preset = field(default_factory=lambda: U.METRIC.copy(level="mine"))
    from_name: str = "Metric"
    decimal: str | None = None
    knot: str = "kn"
    mine: list = field(default_factory=list)
    tip: str = ""
    notes: list = field(default_factory=list)
    chosen: bool = False            # task 0536c: the user chose himself (else the organisation's standard is used)
    org: list = field(default_factory=list)     # task 0536c: [OrgPreset] from the set-up files – never written here
    org_decimal: str | None = None  # the organisation's standard decimal sign (department > company), or None
    org_standard: str = ""          # the key of the organisation's standard ("" = none): ``standard_of``

    # ---- what the screen uses ----
    def choice(self, organisation: str | None = None, pc: str | None = None) -> U.Choice:
        org = organisation if organisation is not None else self.org_decimal
        return U.Choice(self.working, decimal=self.decimal, knot=self.knot, organisation=org, pc=pc)

    def source(self) -> U.Preset | None:
        """The preset ``from_name`` names (built-in first, then own), or None."""
        return find(self, self.from_name)

    def changed(self) -> bool:
        """The working set differs from the preset it came from (units, decimals, fraction)."""
        src = self.source()
        return src is None or not same_units(src, self.working)

    def label(self) -> str:
        """What the Fresing menu shows after "Units:": "Metric", "Offshore", "Metric (changed)", "Custom"."""
        src = self.source()
        if src is None:
            for p in (*U.BUILTIN, *self.mine):          # a set that happens to match a preset reads as that one
                if same_units(p, self.working):
                    return p.name
            return "Custom"
        return src.name if same_units(src, self.working) else f"{src.name} (changed)"

    def badge(self) -> str:
        """"Company" / "Department" (the set-up's badge) when the units in use are an organisation preset, else ""."""
        o = next((o for o in self.org if o.key == self.from_name), None)
        return o.badge if o is not None else ""


@dataclass
class OrgPreset:
    """A company's or department's unit preset (task 0536c), read-only for the user. ``key`` = "org:<set-up id>:
    <name>" names it in the store (the same name in two set-ups shows twice, 0507's rule)."""
    key: str
    preset: U.Preset
    badge: str
    level: str
    setup: str


@dataclass
class OrgBlock:
    """One set-up file's ``units`` block (``core/locations._units``) with where it comes from."""
    setup: str
    level: str
    badge: str
    presets: list = field(default_factory=list)
    standard: str = ""
    decimal: str | None = None


ORG = "org:"


def org_key(setup: str, name: str) -> str:
    return f"{ORG}{setup}:{name}"


def org_name(key: str) -> str:
    """The preset's own name in an organisation key ("org:acme:Site" -> "Site")."""
    return key.split(":", 2)[2] if key.startswith(ORG) and key.count(":") >= 2 else key


def org_presets(blocks: list) -> list:
    """Every organisation preset, company ones first, then department ones, in the order the set-ups were added."""
    out = []
    for lvl in ("company", "department"):
        for b in blocks:
            if b.level != lvl:
                continue
            for p in b.presets:
                out.append(OrgPreset(org_key(b.setup, p.name), p.copy(level=lvl, decimals=dict(p.decimals)),
                                     b.badge, lvl, b.setup))
    return out


def standard_of(blocks: list) -> str:
    """The organisation's standard units, as a key for ``find``: the department's standard, else the company's, else
    "" (none) – closer to the user first. Within one level the set-up added first."""
    for lvl in ("department", "company"):
        for b in blocks:
            if b.level == lvl and b.standard:
                return b.standard if b.standard in BUILTIN_NAMES else org_key(b.setup, b.standard)
    return ""


def decimal_of(blocks: list) -> str | None:
    """The organisation's standard decimal sign: the department's, else the company's, else None."""
    for lvl in ("department", "company"):
        for b in blocks:
            if b.level == lvl and b.decimal in U.SIGNS:
                return b.decimal
    return None


def starting_key(store: "Store") -> str:
    """Task 0536c, the order of the choice: the user's own choice → the department's standard → the company's
    standard → built-in Metric. (The decimal sign: the user's → the department's → the company's → the PC's → a point,
    ``Choice`` + ``decimal_of``.)"""
    if store.chosen:
        return store.from_name
    return store.org_standard or "Metric"


def set_org(store: "Store", blocks: list, installed: set | None = None, readable: set | None = None) -> list:
    """Hand the set-ups' unit blocks to the store. A user who never chose gets the organisation's standard (or Metric
    again when there is none). A user on an organisation preset whose set-up was removed (``installed`` = the ids still
    added) or whose set-up no longer has it keeps his units as an own preset "<name> (kept)"; a set-up that is there but
    could not be read (``readable``) changes nothing. Returns plain lines for the user (empty: nothing to say)."""
    store.org = org_presets(blocks)
    store.org_decimal = decimal_of(blocks)
    store.org_standard = standard_of(blocks)
    lines = []
    key = store.from_name
    if key.startswith(ORG) and not any(o.key == key for o in store.org):
        sid = key[len(ORG):].split(":", 1)[0]
        gone = (installed is not None and sid not in installed) or (readable is not None and sid in readable)
        if gone:
            name = unique_name(store, f"{clean_name(org_name(key))[:32]} (kept)")
            store.mine.append(store.working.copy(name=name, level="mine", decimals=dict(store.working.decimals)))
            store.from_name, store.chosen = name, True
            lines.append(f"The unit preset '{org_name(key)}' is no longer in your organisation's set-up: your units "
                         f"stay as they were, kept as your own preset '{name}'")
            return lines
    if not store.chosen:
        want = store.org_standard or "Metric"
        p = find(store, want)
        if p is None:
            want, p = "Metric", U.METRIC
        if store.from_name != want or not same_units(p, store.working):
            store.working = p.copy(level="mine", decimals=dict(p.decimals))
            store.from_name = want
    return lines


def unique_name(store: "Store", name: str) -> str:
    """``name``, or "name 2", "name 3" … – one that ``name_problem`` lets pass."""
    name = clean_name(name) or "Units"
    if not name_problem(store, name):
        return name
    for i in range(2, 1000):
        cand = f"{name[:NAME_MAX - len(str(i)) - 1]} {i}"
        if not name_problem(store, cand):
            return cand
    return name


def copy_to_mine(store: "Store", key: str) -> str:
    """An organisation preset copied into the user's own as "<name> (copy)"; when it was the one in use, the copy is
    in use now (with the user's changes on top, so Save works on it). '' or a refusal."""
    o = next((o for o in store.org if o.key == key), None)
    if o is None:
        return f"There is no organisation preset called '{org_name(key)}'"
    name = unique_name(store, f"{o.preset.name[:33]} (copy)")
    store.mine.append(o.preset.copy(name=name, level="mine", decimals=dict(o.preset.decimals)))
    if store.from_name == key:
        store.from_name, store.chosen = name, True
    return ""


def same_units(a: U.Preset, b: U.Preset) -> bool:
    """Same unit and decimals per kind and the same feet + inches fraction (the name, level, sign and knot aside: the
    sign and knot are the user's own)."""
    da = {k: a.decimals.get(k, a.unit(k).decimals) for k in U.KINDS}
    db = {k: b.decimals.get(k, b.unit(k).decimals) for k in U.KINDS}
    return a.units == b.units and da == db and a.fraction == b.fraction


def find(store: Store, name: str) -> U.Preset | None:
    for p in U.BUILTIN:
        if p.name == name:
            return p
    for p in store.mine:
        if p.name == name:
            return p
    if name.startswith(ORG):
        for o in store.org:
            if o.key == name:
                return o.preset
    return None


def is_org(name: str) -> bool:
    return name.startswith(ORG)


# ---------------------------------------------------------------------------
# changes (each returns a plain-word refusal, or "")
# ---------------------------------------------------------------------------

def use(store: Store, name: str) -> str:
    """Use a preset as it is: the working set becomes a copy of it (the user's sign and knot stay his)."""
    p = find(store, name)
    if p is None:
        return f"There is no unit preset called '{name}'"
    store.working = p.copy(level="mine", decimals=dict(p.decimals))
    store.from_name = name if is_org(name) else p.name
    store.chosen = True
    return ""


def set_unit(store: Store, kind: str, key: str) -> str:
    if kind not in U.KINDS:
        return f"'{kind}' is not a kind of measurement"
    if key not in U.KINDS[kind]:
        return f"'{key}' is not a unit of {U.TITLES[kind].lower()}"
    store.chosen = True
    if store.working.units.get(kind) != key:
        store.working.units[kind] = key
        store.working.decimals.pop(kind, None)       # another unit has its own standard decimals
    return ""


def set_decimals(store: Store, kind: str, n: int) -> str:
    if kind not in U.KINDS:
        return f"'{kind}' is not a kind of measurement"
    n = max(0, min(6, int(n)))
    store.chosen = True
    if n == store.working.unit(kind).decimals:
        store.working.decimals.pop(kind, None)
    else:
        store.working.decimals[kind] = n
    return ""


def set_fraction(store: Store, n: int) -> str:
    if n not in U.FRACTIONS:
        return f"1/{n} is not a fraction this app writes (1/16, 1/32 or 1/64)"
    store.working.fraction = int(n)
    store.chosen = True
    return ""


def clean_name(name: str) -> str:
    return " ".join(str(name or "").split())[:NAME_MAX]


def name_problem(store: Store, name: str, renaming: str = "") -> str:
    name = clean_name(name)
    if not name:
        return "Give the preset a name"
    low = name.lower()
    if low in (n.lower() for n in BUILTIN_NAMES) or low in ("custom",) or low.endswith("(changed)"):
        return f"'{name}' is a name the app uses – pick another"
    if any(p.name.lower() == low and p.name != renaming for p in store.mine):
        return f"You already have a preset called '{name}' – pick another name, or use Save to replace it"
    return ""


def save_as(store: Store, name: str) -> str:
    """The working set becomes an own preset ``name`` and the one in use."""
    bad = name_problem(store, name)
    if bad:
        return bad
    name = clean_name(name)
    store.mine.append(store.working.copy(name=name, level="mine", decimals=dict(store.working.decimals)))
    store.from_name = name
    store.chosen = True
    return ""


def save(store: Store) -> str:
    """Put the working set into the own preset it came from (a built-in one: say so – that is Save as…)."""
    src = store.source()
    if is_org(store.from_name) and src is not None:
        return (f"'{src.name}' is your organisation's preset and stays as it is: Copy to mine first, then change and "
                "save your copy")
    if src is None or src.level != "mine" or src not in store.mine:
        return "Metric and Imperial stay as they are: use Save as… to keep your changes under a name of your own"
    i = store.mine.index(src)
    store.mine[i] = store.working.copy(name=src.name, level="mine", decimals=dict(store.working.decimals))
    return ""


def rename(store: Store, old: str, new: str) -> str:
    p = next((p for p in store.mine if p.name == old), None)
    if p is None:
        return f"'{old}' is not one of your presets"
    bad = name_problem(store, new, renaming=old)
    if bad:
        return bad
    p.name = clean_name(new)
    if store.from_name == old:
        store.from_name = p.name
    return ""


def delete(store: Store, name: str) -> str:
    """Take an own preset out; the working set stays as it is (now "Custom" when it came from it and was changed)."""
    p = next((p for p in store.mine if p.name == name), None)
    if p is None:
        return f"'{name}' is not one of your presets"
    store.mine.remove(p)
    if store.from_name == name:
        store.from_name = ""
    return ""


# ---------------------------------------------------------------------------
# Blender's own fields follow Sizes (study 0536 route B)
# ---------------------------------------------------------------------------

# Sizes unit -> (system, length_unit) of Blender's scene units. ft + inches shows inches in Blender's fields: Blender's
# own feet + inches ("Separate Units") writes 13.5 mm as "0' 531.496 thou" (measured in the study).
BLENDER_LENGTH = {"mm": ("METRIC", "MILLIMETERS"), "cm": ("METRIC", "CENTIMETERS"), "m": ("METRIC", "METERS"),
                  "um": ("METRIC", "MICROMETERS"), "in": ("IMPERIAL", "INCHES"), "ft": ("IMPERIAL", "FEET"),
                  "ft_in": ("IMPERIAL", "INCHES")}
BLENDER_MASS = {"METRIC": {"kg": "KILOGRAMS", "t": "TONNES"}, "IMPERIAL": {"lb": "POUNDS"}}   # Blender 5.2.3 has
#                 no short ton in its imperial list (measured: TONS / TON refused) – short tons show as pounds there
BLENDER_ROTATION = {"deg": "DEGREES", "rad": "RADIANS"}


def blender_units(preset: U.Preset) -> dict:
    """What a scene's ``unit_settings`` get for this preset: system, length_unit, mass_unit, system_rotation,
    scale_length 1, use_separate off. Mass follows Mass where Blender's system has that unit, else the system's
    standard (kg / lb)."""
    system, length = BLENDER_LENGTH[preset.units["size"]]
    masses = BLENDER_MASS[system]
    mass = masses.get(preset.units["mass"], "KILOGRAMS" if system == "METRIC" else "POUNDS")
    return {"system": system, "length_unit": length, "mass_unit": mass,
            "system_rotation": BLENDER_ROTATION[preset.units["angle"]], "scale_length": 1.0, "use_separate": False}


# ---------------------------------------------------------------------------
# the file
# ---------------------------------------------------------------------------

def to_data(store: Store) -> dict:
    data: dict = {"format": FORMAT, "version": VERSION}
    plain = store.from_name == "Metric" and not store.changed()
    if store.chosen and not (plain and not store.org_standard):
        # task 0536c: a user who chose keeps his choice over the organisation's standard – Metric too, when there is
        # a standard to differ from (without one, plain Metric is a new user's start: no file)
        data["working"] = store.working.to_dict()
        data["from"] = store.from_name
    if store.decimal in U.SIGNS:
        data["decimal"] = store.decimal
    if store.knot != "kn":
        data["knot"] = store.knot
    if store.mine:
        data["mine"] = [p.to_dict() for p in store.mine]
    if store.tip:
        data["tip"] = store.tip
    return data


def is_default(store: Store) -> bool:
    return set(to_data(store)) <= {"format", "version"}


def from_data(data) -> Store:
    """A store from the file's data; never raises (what cannot be read is left out with a note)."""
    st = Store()
    if not isinstance(data, dict):
        st.notes.append("Your units file was not readable: Metric is used")
        return st
    v = data.get("version", VERSION)
    if isinstance(v, int) and not isinstance(v, bool) and v > VERSION:
        st.notes.append("Your units file was written by a newer Fresing Render: read as far as this version knows it")
    if isinstance(data.get("working"), dict):
        st.working, notes = U.from_dict(data["working"])
        st.working.level = "mine"
        st.chosen = True
        st.notes += [n for n in notes if not n.startswith(f"'{st.working.name}': no unit for")]
    if isinstance(data.get("from"), str):
        st.from_name = data["from"]
    if (st.chosen and st.from_name == "Imperial" and not st.working.decimals
            and st.working.units == dict(U.IMPERIAL_UNITS, distance="ft")):
        st.working.units["distance"] = U.IMPERIAL_UNITS["distance"]   # task 0705: Imperial's distances are ft + in now
    if data.get("decimal") in U.SIGNS:
        st.decimal = data["decimal"]
    if data.get("knot") in U.KNOTS:
        st.knot = data["knot"]
    seen = set()
    for raw in data.get("mine") or []:
        p, notes = U.from_dict(raw)
        st.notes += notes
        p.level = "mine"
        p.name = clean_name(p.name) or "Unnamed"
        if p.name.lower() in seen or p.name in BUILTIN_NAMES:
            st.notes.append(f"A second preset called '{p.name}' was left out")
            continue
        seen.add(p.name.lower())
        st.mine.append(p)
    if isinstance(data.get("tip"), str):
        st.tip = data["tip"]
    if st.from_name and not is_org(st.from_name) and find(st, st.from_name) is None:
        st.from_name = ""            # (an organisation preset is checked when the set-ups are handed over: set_org)
    return st


def read(path: str) -> Store:
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
    except FileNotFoundError:
        return Store()
    except OSError as exc:
        st = Store()
        st.notes.append(f"Your units file could not be read ({exc.strerror or exc}): Metric is used")
        return st
    try:
        data = json.loads(raw.decode("utf-8-sig"))
        if not isinstance(data, dict) or data.get("format") != FORMAT:
            raise ValueError("not a Fresing units file")
    except (ValueError, UnicodeDecodeError):
        kept = keep_broken(path)
        st = Store()
        st.notes.append("Your units file was damaged: Metric is used."
                        + (f" A copy is kept as {os.path.basename(kept)}." if kept else ""))
        return st
    return from_data(data)


def write(path: str, store: Store) -> None:
    """Write the file (temporary file + rename); a store that equals a new user's start removes the file. Raises
    OSError when it cannot be written."""
    if is_default(store):
        try:
            os.remove(path)
        except FileNotFoundError:
            pass
        return
    body = json.dumps(to_data(store), indent=1, ensure_ascii=False, allow_nan=False) + "\n"
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(body)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass


# ---------------------------------------------------------------------------
# a project's "Units for outputs" (stored as the units themselves – ``Choice.as_units``)
# ---------------------------------------------------------------------------

OUTPUT_KEY = "fr_output_units"            # a scene's ID property: "" / absent = "As my units", else JSON


def output_text(choice: U.Choice | None) -> str:
    """The text a project stores for "Units for outputs" (None = As my units -> "")."""
    if choice is None:
        return ""
    return json.dumps(choice.as_units(), sort_keys=True, ensure_ascii=False)


def output_units(text) -> dict | None:
    """The stored units back as a dict for ``units.output_choice`` (None = As my units, or unreadable)."""
    if not isinstance(text, str) or not text.strip():
        return None
    try:
        data = json.loads(text)
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def output_label(text) -> str:
    data = output_units(text)
    if data is None:
        return "As my units"
    p, _notes = U.from_dict(data)
    if p.name != "Unnamed":                         # task 0536c: "US site" stays "US site" even if it equals Imperial
        return p.name
    for b in U.BUILTIN:
        if same_units(b, p):
            return b.name
    return p.name
