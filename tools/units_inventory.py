"""Task 0536 / 0536a: inventory of every place the app shows or takes a quantity, by kind of measurement – and what is
left per units lane.

Run from the repository root:  python3 tools/units_inventory.py [--csv <file>] [--md <file>]

It prints, per lane of the units texts (0536e lifting, 0536f cables / sea, 0536g CNC / motion, 0536h the rest), the
places that still write a unit by hand and how many already go through ``core/units.py`` (``units.show`` /
``units.read``): each U4 task ticks its lane down. ``--csv`` / ``--md`` write the study's full lists (task 0536 made
``tasks/0536/inventory.csv`` / ``.md`` this way). ``tests/test_units_inventory.py`` runs it; no precheck job does.

Plain Python (ast + re), no Blender. It reads fresing_render/ (the app; demo_model/ and lifting_model/ are model
makers, left out) and fresing_render/web/*.js and finds:

1. Settings (``*Property(...)``): the kind from Blender's ``unit=`` / ``subtype=`` (Blender shows those in the scene's
   units), else from a unit written into the setting's name / description / attribute name (``"Speed (mm/min)"``,
   ``small_part_mm``) – then Blender shows a bare number and the app has written the unit by hand. The stored unit is
   given where it is not SI (mm, mm/min, rpm, t …): a unit switch must know it.
2. Texts with a unit written by hand: a unit word right after a number or a ``{value}`` in a string / f-string
   ("{d * 1000:.1f} mm", "(t)", "12 m/s"). Each is classed by where it goes (panel label, message, error, tooltip,
   setting name, check line, other text) and by area (from the file name).

Counts are of source places, not of what a user sees at once. A unit inside a comment or a docstring of a plain
function is not counted; an operator's or panel's docstring (its tooltip) is.
"""
from __future__ import annotations

import argparse
import ast
import csv
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "fresing_render"
SKIP_DIRS = {"demo_model", "lifting_model", "licenses", "data", "__pycache__", "installer_files"}
SKIP_FILES = {"core/units.py"}               # the helper itself: its unit titles are its job

# the units lanes (task 0536's build tasks): area -> lane. Areas not named here go to "the rest".
LANES = ("lifting (0536e)", "cables, sea, weather (0536f)", "CNC, motion, way covers (0536g)", "the rest (0536h)")
OTHER = ("outputs: 3D page (0536i)", "lessons (0536j)", "owner checks – stay metric (pick 9)")
LANE_OF_AREA = {"lifting": LANES[0], "cables, hoses, tracks": LANES[1], "sea, weather, surroundings": LANES[1],
                "CNC / milling": LANES[2], "motion": LANES[2], "web 3D page": OTHER[0], "lessons": OTHER[1],
                "owner checks (PC check, test tour, self-test)": OTHER[2]}


def lane_of(area: str) -> str:
    return LANE_OF_AREA.get(area, LANES[3])

# unit word -> kind (order matters: longer first in the regex)
UNITS = {
    # length
    "mm": "length", "cm": "length", "m": "length", "km": "length", "µm": "length", "um": "length", "nm": "length",
    "in": "length", "inch": "length", "inches": "length", "ft": "length", "feet": "length", "″": "length",
    # mass
    "kg": "mass", "t": "mass", "tonnes": "mass", "tonne": "mass", "lb": "mass", "lbs": "mass", "g": "mass",
    # force
    "kN": "force", "N": "force", "MN": "force", "lbf": "force", "kip": "force", "kips": "force", "tf": "force",
    # moment / torque
    "t·m": "moment", "tm": "moment", "kN·m": "moment", "kNm": "moment", "N·m": "moment", "Nm": "moment",
    "lbf·ft": "moment", "ft·lbf": "moment",
    # speed (linear)
    "m/s": "speed", "km/h": "speed", "kn": "speed", "knots": "speed", "kt": "speed", "mm/s": "speed",
    "m/min": "speed", "ft/s": "speed", "mph": "speed",
    # feed (machining)
    "mm/min": "feed", "in/min": "feed", "mm/rev": "feed", "mm/tooth": "feed", "mm/turn": "feed",
    # turning speed
    "rpm": "turning speed", "RPM": "turning speed", "rev/min": "turning speed", "°/s": "turning speed",
    "Hz": "frequency",
    # angle
    "°": "angle", "deg": "angle", "degrees": "angle", "rad": "angle",
    # pressure / ground bearing
    "bar": "pressure", "Pa": "pressure", "kPa": "pressure", "MPa": "pressure", "psi": "pressure",
    "t/m²": "pressure", "kN/m²": "pressure", "kN/m2": "pressure", "t/m2": "pressure", "N/mm²": "pressure",
    # area / volume
    "m²": "area", "mm²": "area", "cm²": "area", "m2": "area", "ft²": "area",
    "m³": "volume", "l": "volume", "L": "volume", "litre": "volume", "litres": "volume", "cm³": "volume",
    "mm³": "volume", "l/min": "flow",
    # acceleration, density, temperature
    "m/s²": "acceleration", "mm/s²": "acceleration", "°/s²": "acceleration", "g-force": "acceleration",
    "kg/m³": "density", "t/m³": "density",
    "°C": "temperature", "K": "temperature", "°F": "temperature",
}
KIND_ORDER = ["length", "mass", "force", "moment", "pressure", "speed", "feed", "turning speed", "angle", "area",
              "volume", "flow", "acceleration", "density", "temperature", "frequency", "time"]

_WORDS = sorted(UNITS, key=len, reverse=True)
_ALT = "|".join(re.escape(w) for w in _WORDS)
# a unit right after a number:  "12 mm", "1.5m", "3 t"
AFTER_NUMBER = re.compile(r"(?<![\w.])(?!360°)\d[\d.,]*\s?(" + _ALT + r")(?![\w/²³·])")   # "360° photo" is a kind of picture, not an angle
# a unit at the start of a piece that follows a {value}: " mm", "mm)", " t ·"
AFTER_VALUE = re.compile(r"^\s?(" + _ALT + r")(?![\w/²³·])")
# a unit in brackets: "(mm)", "(t·m)", "(m/s)"
IN_BRACKETS = re.compile(r"\((" + _ALT + r")\)")
# words that look like units but are English after a value: "{n} in the list", "{n} t…" handled by (?!\w)
ENGLISH_AFTER = re.compile(r"^\s(in|l|L|g|N|K|t|m)\s+(?:the|a|an|of|this|that|its|your|one|each|all|front|place|"
                           r"line|use|view|it|from|to|and|or|with|at|on|by|for|is|are|was|be)\b")

# a setting's own unit written in its name / attribute
ATTR_UNIT = re.compile(r"_(mm|mms|m|kg|t|rpm|deg|kn|knots|mpm|mmmin|mm_min|bar|kN|pct)$")
ATTR_WORD = {"mm": "length", "m": "length", "kg": "mass", "t": "mass", "rpm": "turning speed", "deg": "angle",
             "kn": "speed", "knots": "speed", "mms": "speed", "bar": "pressure", "kN": "force"}

AREAS = [  # (regex on the file's path inside fresing_render/, area)
    (r"pccheck/|/tour\.py$|ops_tour|ui_tour|selftest|liquid_lab", "owner checks (PC check, test tour, self-test)"),
    (r"lesson", "lessons"),
    (r"lifting|setup_crane|crane_example|rope|rig", "lifting"),
    (r"measure|section", "measure + section"),
    (r"gcode|toolpath|toolchange|doublearm|rotary|machining|chips|air\.py|coolant|liquid|tc_person|toolmarks|"
     r"heightm|cut_normals|ui_setup|ops_setup", "CNC / milling"),
    (r"paths|spool|tracks|flex|catenary|cable|vessel_work|sea_cable", "cables, hoses, tracks"),
    (r"sea|vessel_motion|weather|world|surroundings|wave", "sea, weather, surroundings"),
    (r"joints|cylinders|linkages|waycover|lead_motions|sequence|states|animation|motion|fade|keys|trails|"
     r"joint_show|hover|kinds", "motion"),
    (r"clash", "clash check"),
    (r"weld", "welds"),
    (r"house", "house"),
    (r"people|person|props_scale|props_place|props_detail|place", "people, props, placing"),
    (r"web3d|/web/", "web 3D page"),
    (r"decal|material|finish|looks|rust|marine|look_adjust|assets", "looks, decals, assets"),
    (r"render|camera|video|callouts|brand|turntable|product_video|lightbake|queue|view_camera|make_icons",
     "render, video, labels"),
    (r"import|reimport|build|logic|tree|mesh|merged|faces|step_reader|kinds|finder|rule_sets|part_types",
     "import + structure"),
    (r"prefs|settings|usage|learning|workspaces|ui_top|ui_left|welcome|about|first_setup|locations|backups|"
     r"updates|functions|places|panels|ui\.py|ui_header|words", "app, settings, panels"),
]


CLASS_AREAS = [  # settings in props.py / prefs.py: the property group's class name
    (r"joint|cylinder|mechanism|lead|trail|campath|camera|sequence|state|pose|motor", "motion"),
    (r"animblock|anim|video|render|output|callout|label|brand|turntable|queue|light", "render, video, labels"),
    (r"mill|cnc|gcode|tool|chip|air|coolant|liquid|rotary|atc", "CNC / milling"),
    (r"cable|hose|flex|spool|track|path|chain|roller|sheave|contact", "cables, hoses, tracks"),
    (r"sea|vessel|weather|world|surround|sky", "sea, weather, surroundings"),
    (r"lift|crane|rig|sling", "lifting"),
    (r"decal|material|finish|look|paint", "looks, decals, assets"),
    (r"waycover|cover", "motion"),
    (r"weld", "welds"),
    (r"measure|section|cut", "measure + section"),
    (r"person|people|prop|place", "people, props, placing"),
    (r"import|part|group|rule|sort", "import + structure"),
    (r"clash", "clash check"),
    (r"house", "house"),
    (r"web", "web 3D page"),
]


def area_of_class(cls: str) -> str:
    c = cls.lower()
    for pat, name in CLASS_AREAS:
        if re.search(pat, c):
            return name
    return ""


def area_of(rel: str) -> str:
    for pat, name in AREAS:
        if re.search(pat, rel):
            return name
    return "other"


def layer_of(rel: str) -> str:
    """Where the text is drawn or made: side panel code, operators, core (no Blender), page script, checks."""
    name = rel.split("/")[-1]
    if rel.startswith("web/"):
        return "web page (JS)"
    if rel.startswith("pccheck/"):
        return "checks"
    if rel.startswith("core/"):
        return "core"
    if name.startswith("ui") or name in ("panels.py", "place_popups.py"):
        return "panel code"
    if name.startswith("ops_"):
        return "operators"
    return "blender (other)"


class Finder(ast.NodeVisitor):
    def __init__(self, rel: str, rows: list, props: list, helper: list | None = None):
        self.rel, self.rows, self.props = rel, rows, props
        self.helper = helper if helper is not None else []
        self.stack: list[ast.AST] = []
        self.seen: set[int] = set()

    # -- helpers ----------------------------------------------------------
    def where(self) -> str:
        for node in reversed(self.stack):
            if isinstance(node, ast.Raise):
                return "error"
            if isinstance(node, ast.keyword):
                if node.arg == "description":
                    return "tooltip"
                if node.arg == "text":
                    return "panel label"
                if node.arg == "name":
                    return "setting name"
            if isinstance(node, ast.Call):
                f = node.func
                fn = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
                if fn in ("label", "hint", "prop", "operator", "header_status", "missing", "steps", "big", "primary",
                          "menu", "popover", "row_label", "note", "warn", "state"):
                    return "panel label"
                if fn == "report":
                    return "message"
                if fn in ("metric", "picture", "ok", "fail", "skip", "line", "check"):
                    return "check line"
                if fn in ("print", "log", "debug", "info", "warning", "_log"):
                    return "log"
                if fn.endswith("Error") or fn.endswith("Exception"):
                    return "error"
        return "other text"

    def add(self, unit: str, text: str, node: ast.AST, how: str):
        kind = UNITS[unit]
        self.rows.append({"file": self.rel, "line": getattr(node, "lineno", 0), "kind": kind, "unit": unit,
                          "where": self.where(), "area": area_of(self.rel), "layer": layer_of(self.rel),
                          "how": how, "text": text.strip()[:90]})

    def scan_pieces(self, pieces, node):
        """pieces: list of (is_value, text). Finds units after numbers, after values, in brackets."""
        prev_value = False
        for is_value, text in pieces:
            if is_value:
                prev_value = True
                continue
            found = set()
            if prev_value and not ENGLISH_AFTER.match(text):
                m = AFTER_VALUE.match(text)
                if m:
                    found.add((m.group(1), m.start(1)))
            for m in AFTER_NUMBER.finditer(text):
                if not ENGLISH_AFTER.match(text[m.start(1) - 1:]):
                    found.add((m.group(1), m.start(1)))
            for m in IN_BRACKETS.finditer(text):
                found.add((m.group(1), m.start(1)))
            whole = "".join("{…}" if v else t for v, t in pieces)
            if re.search(r"\\d|\[A-Z\]|\(\?:", whole):      # a regular expression, not a text
                found = set()
            for unit in sorted({u for u, pos in found if self.real(u, text, pos)}):
                self.add(unit, whole, node, "hand-written")
            prev_value = False

    @staticmethod
    def real(unit: str, text: str, pos: int) -> bool:
        """Short unit words count only where they cannot be English or a part code: a space before them (or a
        bracket round them), and for "in" a bracket or the end after them ("DN 50 (2 in)")."""
        if text[pos - 1:pos] == "(" and text[pos + len(unit):pos + len(unit) + 1] == ")":
            return True
        if unit in ("l", "L", "K", "g", "N", "t", "m", "in", "kn", "kt", "tm", "Nm", "g-force"):
            if pos == 0 or not text[pos - 1].isspace():
                return False
            if unit == "in":
                return bool(re.match(r"in\s*(\)|$|[,;])", text[pos:]))
        return True

    # -- visits -----------------------------------------------------------
    def generic_visit(self, node):
        self.stack.append(node)
        super().generic_visit(node)
        self.stack.pop()

    def visit_JoinedStr(self, node: ast.JoinedStr):
        self.seen.add(id(node))
        pieces = []
        for v in node.values:
            if isinstance(v, ast.Constant) and isinstance(v.value, str):
                pieces.append((False, v.value))
            else:
                pieces.append((True, ""))
        self.stack.append(node)
        self.scan_pieces(pieces, node)
        self.stack.pop()
        # nested expressions inside the f-string's values
        for v in node.values:
            if isinstance(v, ast.FormattedValue):
                self.generic_visit(v)

    def visit_Constant(self, node: ast.Constant):
        if not isinstance(node.value, str) or id(node) in self.seen:
            return
        parent = self.stack[-1] if self.stack else None
        # a docstring counts only on a class (operator / panel tooltip)
        if isinstance(parent, ast.Expr):
            grand = self.stack[-2] if len(self.stack) > 1 else None
            if not isinstance(grand, ast.ClassDef):
                return
            self.stack.append(ast.keyword(arg="description", value=node))
            self.scan_pieces([(False, node.value)], node)
            self.stack.pop()
            return
        # plain string: a '+' concatenation next to a value counts like an f-string piece
        if isinstance(parent, ast.BinOp) and isinstance(parent.op, ast.Add) and parent.right is node \
                and not isinstance(parent.left, ast.Constant):
            self.scan_pieces([(True, ""), (False, node.value)], node)
        else:
            self.scan_pieces([(False, node.value)], node)

    def visit_Call(self, node: ast.Call):
        f = node.func
        fn = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
        if fn in ("show", "read") and isinstance(f, ast.Attribute) and getattr(f.value, "id", "") in ("units", "U"):
            self.helper.append({"file": self.rel, "line": node.lineno, "area": area_of(self.rel)})
        if fn.endswith("Property") and fn not in ("PointerProperty", "CollectionProperty", "StringProperty",
                                                  "EnumProperty", "BoolProperty"):
            self.prop(node, fn)
        self.generic_visit(node)

    def prop(self, node: ast.Call, fn: str):
        kw = {k.arg: k.value for k in node.keywords if k.arg}

        def s(key):
            v = kw.get(key)
            if isinstance(v, ast.Constant) and isinstance(v.value, str):
                return v.value
            if isinstance(v, ast.JoinedStr):
                return "".join(x.value if isinstance(x, ast.Constant) else "{…}" for x in v.values)
            return ""

        attr = ""
        parent = self.stack[-1] if self.stack else None
        if isinstance(parent, ast.AnnAssign) and isinstance(parent.target, ast.Name):
            attr = parent.target.id
        elif isinstance(parent, ast.Assign) and parent.targets and isinstance(parent.targets[0], ast.Name):
            attr = parent.targets[0].id
        unit, subtype = s("unit"), s("subtype")
        name, desc = s("name"), s("description")
        kind, how, stored = "", "", ""
        if unit == "LENGTH" or subtype in ("DISTANCE", "XYZ_LENGTH"):
            kind, how, stored = "length", "Blender unit", "m"
        elif subtype in ("ANGLE", "EULER") or unit == "ROTATION":
            kind, how, stored = "angle", "Blender unit", "rad"
        elif unit == "VELOCITY":
            kind, how, stored = "speed", "Blender unit", "m/s"
        elif unit in ("TIME", "TIME_ABSOLUTE"):
            kind, how, stored = "time", "Blender unit", "s"
        elif unit == "MASS":
            kind, how, stored = "mass", "Blender unit", "kg"
        else:
            m = IN_BRACKETS.search(name) or AFTER_NUMBER.search(name)
            if m:
                kind, how, stored = UNITS[m.group(1)], "unit in its name", m.group(1)
            else:
                m = ATTR_UNIT.search(attr)
                if m and m.group(1) in ATTR_WORD:
                    kind, how = ATTR_WORD[m.group(1)], "unit in the code name"
                    stored = {"mms": "mm/s"}.get(m.group(1), m.group(1))
                else:
                    m = re.search(r",\s?(" + _ALT + r")\.?$", desc) or IN_BRACKETS.search(desc) \
                        or re.search(r"\bin (mm|metres|m|tonnes|t|kg|degrees|rpm|knots|m/s|mm/min)\b", desc)
                    if m:
                        u = {"metres": "m", "tonnes": "t", "degrees": "°"}.get(m.group(1), m.group(1))
                        kind, how, stored = UNITS.get(u, ""), "unit in its tooltip", u
        if kind:
            cls = next((n.name for n in reversed(self.stack) if isinstance(n, ast.ClassDef)), "")
            area = area_of(self.rel)
            if area in ("other", "app, settings, panels") and cls:
                area = area_of_class(cls) or area_of_class(attr) or area
            self.props.append({"file": self.rel, "line": node.lineno, "attr": attr, "name": name, "kind": kind,
                               "how": how, "stored": stored, "area": area, "layer": layer_of(self.rel),
                               "cls": cls})


def scan_js(path: Path, rel: str, rows: list):
    text = path.read_text(encoding="utf-8", errors="replace")
    if path.name.endswith(".min.js"):
        return
    for i, line in enumerate(text.splitlines(), 1):
        if line.strip().startswith("//"):
            continue
        for m in re.finditer(r"['\"`]\s?(" + _ALT + r")\b['\"`]?|\d\s?(" + _ALT + r")(?![\w/])", line):
            unit = m.group(1) or m.group(2)
            if unit in ("in", "l", "L", "g", "N", "K", "t", "m", "kn") and not re.search(
                    r"['\"`]\s?" + re.escape(unit) + r"['\"`]", line):
                continue
            rows.append({"file": rel, "line": i, "kind": UNITS[unit], "unit": unit, "where": "page text",
                         "area": "web 3D page", "layer": "web page (JS)", "how": "hand-written",
                         "text": line.strip()[:90]})


def run(helper: list | None = None):
    """(hand-written unit places, settings with a kind); ``helper`` gets the calls of ``units.show`` / ``read``."""
    rows, props = [], []
    for path in sorted(APP.rglob("*.py")):
        rel = path.relative_to(APP).as_posix()
        if set(rel.split("/")[:-1]) & SKIP_DIRS or rel in SKIP_FILES:
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        Finder(rel, rows, props, helper).visit(tree)
    for path in sorted((APP / "web").glob("*.js")):
        scan_js(path, "web/" + path.name, rows)
    return rows, props


def table(counter: dict, rows_keys, cols, title_row, title_col="") -> str:
    out = [f"| {title_col} | " + " | ".join(cols) + " | total |", "|---" * (len(cols) + 2) + "|"]
    for r in rows_keys:
        vals = [counter.get((r, c), 0) for c in cols]
        if sum(vals):
            out.append(f"| {r} | " + " | ".join(str(v) if v else "·" for v in vals) + f" | {sum(vals)} |")
    tot = [sum(counter.get((r, c), 0) for r in rows_keys) for c in cols]
    out.append("| **total** | " + " | ".join(f"**{v}**" for v in tot) + f" | **{sum(tot)}** |")
    return "\n".join(out)


def lanes(rows: list, props: list, helper: list) -> dict:
    """{lane: {"texts": n, "settings": n, "through units": n}} – texts and settings that still write a unit by hand
    (settings in Blender's own units are 0536b / 0536d's), and the calls that already go through the helper."""
    out = {lane: {"texts": 0, "settings": 0, "through units": 0} for lane in LANES + OTHER}
    for r in rows:
        out[lane_of(r["area"])]["texts"] += 1
    for p in props:
        if p["how"] != "Blender unit":
            out[lane_of(p["area"])]["settings"] += 1
    for h in helper:
        out[lane_of(h["area"])]["through units"] += 1
    return out


def lane_table(counts: dict) -> str:
    w = max(len(k) for k in counts)
    lines = [f"{'lane':<{w}}  texts  settings  through units", "-" * (w + 32)]
    for lane, c in counts.items():
        lines.append(f"{lane:<{w}}  {c['texts']:>5}  {c['settings']:>8}  {c['through units']:>13}")
    tot = {k: sum(c[k] for c in counts.values()) for k in ("texts", "settings", "through units")}
    lines.append(f"{'total':<{w}}  {tot['texts']:>5}  {tot['settings']:>8}  {tot['through units']:>13}")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--csv", help="write every place to this CSV file")
    ap.add_argument("--md", help="write the study's tables to this Markdown file")
    a = ap.parse_args(argv)
    helper: list = []
    rows, props = run(helper)
    print("Units still written by hand, per lane (task 0536a; each U4 task ticks its lane down):")
    print(lane_table(lanes(rows, props, helper)))
    if a.csv:
        write_csv(a.csv, rows, props)
    if a.md:
        write_md(a.md, rows, props)
    return 0


def write_csv(path, rows, props):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["what", "kind", "unit / stored", "how", "where", "area", "layer", "file", "line", "text / name"])
        for p in props:
            w.writerow(["setting", p["kind"], p["stored"], p["how"], "setting", p["area"], p["layer"], p["file"],
                        p["line"], f"{p['cls']}.{p['attr']} – {p['name']}"])
        for r in rows:
            w.writerow(["text", r["kind"], r["unit"], r["how"], r["where"], r["area"], r["layer"], r["file"],
                        r["line"], r["text"]])
    print(f"written {path}")


def write_md(path, rows, props):
    kinds = [k for k in KIND_ORDER if any(r["kind"] == k for r in rows + props)]
    md = ["# Inventory of quantities (made by tools/units_inventory.py)", ""]
    # settings
    c = Counter((p["kind"], p["how"]) for p in props)
    hows = ["Blender unit", "unit in its name", "unit in the code name", "unit in its tooltip"]
    md += ["## Settings (properties) by kind and how the unit is shown", "",
           table(c, kinds, hows, "", "kind"), ""]
    st = Counter((p["kind"], p["stored"]) for p in props if p["how"] != "Blender unit")
    md += ["### Settings with a hand-written unit: what they store", "",
           "| kind | stored as | settings |", "|---|---|---|"]
    md += [f"| {k} | {u} | {n} |" for (k, u), n in sorted(st.items(), key=lambda x: (KIND_ORDER.index(x[0][0])
                                                                                        if x[0][0] in KIND_ORDER else 99,
                                                                                        -x[1]))]
    md.append("")
    c = Counter((p["area"], p["kind"]) for p in props)
    areas = sorted({p["area"] for p in props} | {r["area"] for r in rows})
    md += ["### Settings by area and kind", "", table(c, areas, kinds, "", "area"), ""]
    # texts
    c = Counter((r["kind"], r["where"]) for r in rows)
    wheres = ["panel label", "tooltip", "setting name", "message", "error", "other text", "check line", "page text",
              "log"]
    md += ["## Hand-written units in texts, by kind and where they go", "", table(c, kinds, wheres, "", "kind"), ""]
    c = Counter((r["area"], r["kind"]) for r in rows)
    md += ["## Hand-written units in texts, by area and kind", "", table(c, areas, kinds, "", "area"), ""]
    c = Counter((r["layer"], r["kind"]) for r in rows)
    layers = ["panel code", "operators", "blender (other)", "core", "web page (JS)", "checks"]
    md += ["## Hand-written units in texts, by layer (where the code sits) and kind", "",
           table(c, layers, kinds, "", "layer"), ""]
    cu = Counter((r["kind"], r["unit"]) for r in rows)
    md += ["## Unit words used", "", "| kind | units (places) |", "|---|---|"]
    for k in kinds:
        us = sorted(((u, n) for (kk, u), n in cu.items() if kk == k), key=lambda x: -x[1])
        if us:
            md.append(f"| {k} | " + ", ".join(f"{u} ({n})" for u, n in us) + " |")
    md.append("")
    files = Counter(r["file"] for r in rows)
    md += ["## Files with the most hand-written units", "", "| file | places |", "|---|---|"]
    md += [f"| {f} | {n} |" for f, n in files.most_common(30)]
    Path(path).write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"written {path}")


if __name__ == "__main__":
    sys.exit(main())
