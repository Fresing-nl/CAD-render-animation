"""Looks from words, without AI (task 0785, study 0596's H2): "frame RAL 5010, cylinders chrome, gratings galvanised"
-> which parts take which look. English, Dutch and German. Pure Python, no Blender, nothing leaves the PC.

A sentence is cut into clauses at commas, semicolons, full stops and line ends; a clause gives ONE look (a material
word and / or a colour: a RAL code, a RAL colour's English name or a plain colour word) and part words. A part word is
one of the table's (``SUBJECTS``: "frame", "cover", "grating" …), "<colour> parts" (the parts the CAD file painted so),
"everything", or any other word that stands in a part's own name or its assembly's name ("boom", "pedestal").

Whatever is not certain is reported, never guessed: an unknown word, a clause without a look or without a part, two
looks in one clause, a negation ("not the covers"), a part word no part answers to.

    >>> got = plan("cylinders chrome, gratings galvanised", [Part("1", "HYDRAULIC CYLINDER.ROD")])
    >>> [(ln.subject, ln.keys, ln.material) for ln in got.lines]
    [('cylinders', ['1'], 'chrome')]
    >>> got.problems
    ['gratings galvanised: no part is called that']
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

from . import colour_words, fasteners, materials_lib, part_types, ral

# ---------------------------------------------------------------------------------------------------------------------
# words (all written as ``norm`` makes them: lower case, ae oe ue ss, no accents, single spaces)
# ---------------------------------------------------------------------------------------------------------------------

# (pattern, library material). Specific finishes before the bare metal: the first one that matches takes its words.
MATERIAL_WORDS = [
    (r"(?:black|schwarz\w*|zwarte?) (?:anodi[sz]ed|eloxiert\w*|geanodiseerd\w*)|"
     r"(?:anodi[sz]ed|eloxiert|geanodiseerd) (?:black|schwarz|zwart)", "aluminium_anodized_black"),
    (r"(?:clear )?anodi[sz]ed(?: alumini?um)?|eloxiert\w*|eloxal|geanodiseerd\w*", "aluminium_anodized"),
    (r"(?:polished|mirror|poliert\w*|gepolijst\w*) (?:stainless(?: steel)?|rvs|inox|edelstahl)|"
     r"(?:stainless(?: steel)?|rvs|inox|edelstahl) (?:polished|mirror|poliert|gepolijst)", "stainless_polished"),
    (r"(?:brushed )?(?:stainless(?: steel)?|inox|rvs|edelstahl\w*|roestvast\w*(?: staal)?)", "stainless_brushed"),
    (r"(?:electro ?plated|zinc ?plated|elektrolytisch verzinkt\w*|gal verzinkt\w*)", "zinc_plated"),
    (r"(?:hot ?dip(?:ped)? )?(?:ge)?galvani[sz]\w+|hot ?dip(?:ped)?|hdg|(?:feuer|thermisch )?verzinkt\w*",
     "galvanized"),
    (r"chrome(?:d| plated)?|chroom|verchroomd\w*|verchromt\w*|chrom", "chrome"),
    (r"(?:black )?rubber\w*|gummi\w*|rubberen", "rubber_black"),
    (r"polycarbonat\w*|polycarbonate|polycarbonaat|lexan|makrolon", "polycarbonate_clear"),
    (r"(?:clear )?glass|glas|glazen", "glass_clear"),
    (r"alumini?um|alu|aluminium\w*", "aluminium_machined"),
    (r"brass|messing", "brass"),
    (r"bronze?|brons", "bronze"),
    (r"copper|koper\w*|kupfer\w*", "copper"),
    (r"cast iron|gietijzer\w*|gusseisen", "cast_iron"),
    (r"black oxide|brueniert\w*|gebruneerd\w*", "black_oxide"),
    (r"powder ?coat(?:ed|ing)?|gepoedercoat\w*|poedercoat\w*|pulverbeschichtet\w*", "powder_coat"),
    (r"gloss(?:y)?(?: paint)?|glanzend\w*|hochglanz\w*|glaenzend\w*", "paint_gloss"),
    (r"matt?(?: paint)?|matte(?: paint)?", "paint_matte"),
    (r"satin(?: paint)?|zijdeglans|seidenmatt\w*", "paint_satin"),
    (r"plastic|kunststo\w+|plastik", "plastic_matte"),
    (r"wood(?:en)?|hout\w*|holz\w*", "wood"),
]

# plain colour words -> RAL (a RAL code or a RAL colour's own name in the clause wins)
_SHADES = [
    (r"(?:light ?gr[ae]y|lichtgrijs\w*|lichtgrau\w*)", "7035"),
    (r"(?:dark ?gr[ae]y|donkergrijs\w*|dunkelgrau\w*|anthracite|antraciet|anthrazit\w*)", "7016"),
    (r"(?:dark ?blue|donkerblauw\w*|dunkelblau\w*)", "5010"),
    (r"(?:light ?blue|lichtblauw\w*|hellblau\w*)", "5012"),
    (r"(?:black|zwart\w?|schwarz(?:e[nrsm]?)?)", "9005"),
    (r"(?:white|witte?|weiss(?:e[nrsm]?)?)", "9010"),
    (r"(?:yellow|geel|gele|gelb(?:e[nrsm]?)?)", "1023"),
    (r"(?:orange|oranje|orange[nrsm])", "2004"),
    (r"(?:red|rood|rode|rot(?:e[nrsm]?)?)", "3020"),
    (r"(?:blue|blauw\w?|blau(?:e[nrsm]?)?)", "5010"),
    (r"(?:green|groene?|gruen(?:e[nrsm]?)?)", "6018"),
    (r"(?:gr[ae]y|grijs|grijze|grau(?:e[nrsm]?)?)", "7037"),
]

# "<colour> parts": the CAD paint of a part, as a plain colour family (``colour_words.plain``)
_FAMILY = {"7035": ("Light grey",), "7016": ("Dark grey",), "5010": ("Blue", "Dark blue"),
           "5012": ("Blue", "Light blue"), "9005": ("Black",), "9010": ("White",), "1023": ("Yellow", "Light yellow"),
           "2004": ("Orange", "Light orange"), "3020": ("Red", "Dark red"), "6018": ("Green", "Light green",
                                                                                   "Dark green"),
           "7037": ("Grey",)}
_PARTS_WORD = r"(?:parts?|onderdelen|delen|teile)"

# part words: key -> (what the user writes, what a part's name may carry, part-type ids, part types never meant)
SUBJECTS = {
    "cylinder rod": (r"(?:cylinder|piston) ?rods?|zuigerstang\w*|cilinderstang\w*|kolbenstange\w*",
                     ("rod", "kolbenstange", "zuigerstang", "cilinderstang"), ("cylinder_rod",), ()),
    "rod": (r"rods?|stangen?", ("rod", "stang", "stange"), ("cylinder_rod", "linear_shaft"), ()),
    "cylinder": (r"cylinders?|cilinders?|zylinder[n]?", ("cylinder", "cilinder", "zylinder"),
                 ("hydraulic_cylinder", "pneumatic_cylinder", "cylinder_rod"), ("pipe_clamp", "fitting", "bushing", "seal")),
    "frame": (r"(?:main ?)?frames?|chassis|skid|gestell\w*|onderstel\w*|rahmen",
              ("frame", "chassis", "skid", "onderstel", "rahmen", "gestell", "weldment"), ("frame_weld",), ()),
    "guard": (r"guards?|guarding|beschermkap\w*|afscherming\w*|schutzhaube\w*|schutz(?:gitter|verkleidung)\w*",
              ("guard", "guarding", "beschermkap", "afscherming", "schutzhaube", "schutzgitter"), ("wire_mesh",), ()),
    "cover": (r"covers?|hoods?|hatch(?:es)?|afdek(?:kap|plaat|platen|kappen)\w*|abdeck\w*|kappen|hauben?",
              ("cover", "afdek", "abdeck", "hood", "hatch", "haube", "kap"), ("cover",), ()),
    "grating": (r"gratings?|grates?|rooster\w*|gitterrost\w*", ("grating", "rooster", "gitterrost"), (), ()),
    "platform": (r"platforms?|bordes\w*|plattform\w*|podest\w*", ("platform", "bordes", "plattform", "podest"),
                 (), ()),
    "handrail": (r"hand ?rails?|railings?|rails?|leuning\w*|gelaender\w*", ("handrail", "railing", "leuning",
                                                                            "gelaender", "knee rail"), (),
                 ("linear_guide",)),
    "hose": (r"hoses?|slang(?:en)?|schlaeuche|schlauch\w*", ("hose", "slang", "schlauch"), ("hose",),
             ("fitting", "pipe_clamp")),
    "pipe": (r"pipes?|leiding(?:en)?|rohre?|buizen|buis", ("pipe", "leiding", "rohr"), ("pipe",),
             ("pipe_clamp", "fitting")),
    "cable chain": (r"(?:energy|cable|drag) ?chains?|e ?chains?|kabelrups\w*|energieketten?|schleppketten?",
                    ("kabelrups", "energiekette", "schleppkette"), ("cable_chain",), ()),
    "cable": (r"cables?|kabels?", ("cable", "kabel"), ("cable",), ("cable_chain", "cable_gland", "cable_tray")),
    "bellows": (r"bellows|harmonica\w*|faltenbalg\w*|balgen?", ("bellows", "balg", "faltenbalg"), (), ()),
    "motor": (r"motors?|motoren", ("motor",), ("motor",), ()),
    "wheel": (r"wheels?|castors?|casters?|wielen|wiel|raeder|rad|laufrollen?", ("wheel", "wiel", "laufrolle"),
              ("caster",), ()),
    "bolt": (r"bolts?|screws?|nuts?|washers?|fasteners?|bouten|bout|moeren|schrauben?|muttern?", (), (), ()),
    "window": (r"windows?|ramen|venster\w*|fenster[n]?|scheiben?", ("window", "venster", "fenster"), ("window",), ()),
    "profile": (r"profiles?|profielen|profiel|profile[n]?", ("profile", "profiel", "profil"), ("alu_profile",),
                ("profile_cap", "profile_connector")),
    "table": (r"tables?|tafels?|tische?", ("table", "tafel", "tisch"), (), ()),
    "bed": (r"beds?|bett(?:en)?", ("bed", "bett"), (), ()),
    "boom": (r"booms?|gieken|giek|ausleger", ("boom", "giek", "ausleger"), (), ("rod",)),
    "pedestal": (r"pedestals?|sokkel|sockel|saeule|zuil", ("pedestal", "sokkel", "sockel", "saeule", "zuil"), (), ("rod",)),
    "base": (r"bases?|basis|voetplaat|grundplatte", ("base", "basis", "voetplaat", "grundplatte"), (), ("rod",)),
    "trolley": (r"trolleys?|loopkat(?:ten)?|katze|laufkatze", ("trolley", "loopkat", "katze"), (), ("rod",)),
    "drawer": (r"drawers?|lade|schuiflade|schublade", ("drawer", "schuiflade", "schublade"), (), ("rod",)),
    "press plate": (r"press ?plates?|persplaat|pressplatte", ("press plate", "persplaat", "pressplatte"), (), ()),
    "gantry": (r"gantr(?:y|ies)|portaal|portal", ("gantry", "portal", "portaal"), (), ()),
}
# a part named after what it belongs to ("pin of main cylinder", "cylinder mount") is not that thing
_ON_A_CYLINDER = ("pin", "bushing", "mount", "bracket", "clevis")
EVERYTHING = r"everything(?: else)?|all else|the rest|alles|de rest|der rest|overige"

# words that carry no meaning of their own
STOP = set("""
a an the and or of in on to with for all parts part paint painted painting colour color colored coloured make made
finish look looks them it its is are be please should must get gets have has steel
de het een en of in op met voor alle onderdelen onderdeel delen deel kleur geverfd gespoten lak moet maak moeten
is zijn staal
der die das den dem ein eine und oder mit von fuer alle teile teil farbe lackiert gestrichen soll bitte ist sind
in aus stahl
""".split())
NEGATION = r"\b(?:no|not|except|without|but|niet|geen|behalve|zonder|nicht|kein\w*|ausser|ohne)\b"
# part types that a free word ("boom") never paints along: they are fittings of the thing, not the thing
_NOT_BY_NAME = {"rod", "bearing", "seal", "bushing", "plastic_bearing", "spring", "fitting", "pipe_clamp"}


@dataclass
class Part:
    key: str
    name: str
    assembly: str = ""
    path: str = ""
    colour: str = ""                # CAD colour '#RRGGBB' or ''


@dataclass
class Line:
    subject: str                    # as the user wrote it
    keys: list                      # the parts it takes
    material: str = ""              # library material id, "" = the words give a colour only
    colour: str = ""                # "RAL 5010" or ""
    names: list = field(default_factory=list)
    by_assembly: int = 0            # how many of them only because their sub-assembly is called that


@dataclass
class Plan:
    lines: list = field(default_factory=list)
    problems: list = field(default_factory=list)


def norm(text: str) -> str:
    t = (text or "").lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")
    t = unicodedata.normalize("NFKD", t)
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return " ".join(re.findall(r"[a-z]+|[0-9]+", t))


def _name_words(name: str) -> list:
    return norm(re.sub(r"(?<=[a-z])(?=[A-Z])", " ", name or "")).split()


def _has_word(tokens: list, word: str) -> bool:
    """``word`` stands in a name: as a word, its plural, or (four letters or more) the start or end of a compound.
    Two words ("press plate"): they stand in the name one after the other."""
    if " " in word:
        return f" {word} " in f" {' '.join(tokens)} "
    for t in tokens:
        if t == word or t in (word + "s", word + "en", word + "n", word + "e"):
            return True
        if (len(word) >= 4 and (t.startswith(word) or t.endswith(word))) or (word == "kap" and t.endswith(word)):
            return True
    return False


def _take(text: str, pattern: str):
    """(the words of the first whole-word match or None, ``text`` without them)."""
    m = re.search(rf"(?<![a-z0-9])(?:{pattern})(?![a-z0-9])", text)
    if not m:
        return None, text
    return m.group(0), " ".join((text[:m.start()] + " | " + text[m.end():]).split())


def _ral_names():
    out = []
    for code, name, _hex in ral.RAL_CLASSIC:
        n = norm(name)
        if " " in n:                                   # "traffic yellow", "gentian blue"; one word is a plain shade
            out.append((n, code))
    return sorted(out, key=lambda x: -len(x[0]))


_RAL_NAMES = _ral_names()


def read_look(clause: str):
    """(material ids found, RAL codes found, problems, the rest of the clause) for one normalised clause."""
    text, materials, colours, problems = clause, [], [], []
    while True:                                        # RAL codes first
        m = re.search(r"(?<![a-z])ral ?([0-9]{4})(?![0-9])", text)
        if not m:
            break
        if ral.normalise_code(m.group(1)):
            colours.append(m.group(1))
        else:
            problems.append(f"RAL {m.group(1)} is not a RAL Classic colour")
        text = " ".join((text[:m.start()] + " | " + text[m.end():]).split())
    for name, code in _RAL_NAMES:
        hit, text = _take(text, name)
        if hit and code not in colours:
            colours.append(code)
    for pattern, mat in MATERIAL_WORDS:
        hit, text = _take(text, pattern)
        if hit:
            materials.append(mat)
    shades = []
    for pattern, code in _SHADES:
        while True:
            hit, after = _take(text, pattern + rf"(?! {_PARTS_WORD}(?![a-z]))")
            if not hit:
                break
            shades.append(code)
            text = after
    if not colours:                                    # "yellow RAL 1003": the code says it, the word adds nothing
        colours = list(dict.fromkeys(shades))
    return list(dict.fromkeys(materials)), list(dict.fromkeys(colours)), problems, text


def _takes_colour(material: str) -> bool:
    return materials_lib.needs_color(material)


def _colour_fits(material: str, code: str) -> bool:
    """A colour word on a material that has its own colour only says what it is already ("black rubber")."""
    black = {"rubber_black", "aluminium_anodized_black", "black_oxide"}
    return (material in black and code == "9005")


def _clauses(text: str) -> list:
    """The clauses, each as the user wrote it. A clause with two looks is cut again at "and"."""
    out = []
    for raw in re.split(r"[,;\n]|\.(?!\d)", text or ""):
        raw = raw.strip()
        if not raw:
            continue
        mats, cols, _p, _rest = read_look(norm(raw))
        clash = mats and cols and not _takes_colour(mats[0]) and not _colour_fits(mats[0], cols[0])
        if len(mats) > 1 or len(cols) > 1 or clash:
            pieces = [p.strip() for p in re.split(r"(?i)\s+(?:and|en|und)\s+|\s*[&+]\s*", raw) if p.strip()]
            looks = [read_look(norm(p)) for p in pieces]
            if len(pieces) > 1 and all((len(m) <= 1 and len(c) <= 1 and (m or c)) for m, c, _p2, _r in looks):
                out += pieces
                continue
        out.append(raw)
    return out


def _part_info(p: Part):
    own = _name_words(p.name)
    asm = _name_words(p.assembly)
    tid = part_types.type_of(p.name, p.path, p.assembly)
    weak = tid is None or part_types.TYPES[tid].level == "shape"
    return own, asm, tid, weak, fasteners.parse(p.name) is not None


def plan(text: str, parts: list) -> Plan:
    """What the words say for these parts. Each part ends up in at most one line: its own name or kind beats its
    assembly's, a narrower word beats a wider one ("cylinder rods" over "cylinders"), else the later clause wins."""
    info = [_part_info(p) for p in parts]
    result = Plan()
    by_assembly: set = set()                           # (part index, line index) matched by the sub-assembly only
    best: dict[int, tuple] = {}                        # part index -> (rank, line index)
    for clause in _clauses(text):
        shown = clause.strip()
        low = norm(clause)
        if not low:
            continue
        if re.search(NEGATION, low):
            result.problems.append(f"{shown}: words like 'not' or 'except' are not understood – write what each part "
                                   "gets instead")
            continue
        mats, cols, problems, rest = read_look(low)
        result.problems += [f"{shown}: {p}" for p in problems]
        if problems and not cols:
            continue
        if len(mats) > 1 or len(cols) > 1:
            result.problems.append(f"{shown}: two looks in one piece – put a comma between them")
            continue
        material = mats[0] if mats else ""
        colour = cols[0] if cols else ""
        if material and colour and not _takes_colour(material):
            if not _colour_fits(material, colour):
                result.problems.append(f"{shown}: {materials_lib.MATERIALS[material]['label']} has its own colour – "
                                       "put a comma between two looks")
                continue
            colour = ""
        # the part words: (label, kind, data, narrowness)
        subjects = []
        for pattern, code in _SHADES:                  # "blue parts": the parts the CAD file painted blue
            hit, rest = _take(rest, rf"{pattern} {_PARTS_WORD}")
            if hit:
                subjects.append((hit, "cad", code, 2))
        hit, rest = _take(rest, EVERYTHING)
        if hit:
            subjects.append((hit, "all", None, -1))
        for key, (pattern, names, types, never) in SUBJECTS.items():
            hit, rest = _take(rest, pattern)
            if hit:
                subjects.append((hit, "table", key, {"cylinder rod": 3, "rod": 2}.get(key, 1)))
        unknown = []
        for word in rest.split():
            if word == "|" or word in STOP:
                continue
            forms = [word] + [word[:-n] for n, end in ((1, "s"), (2, "es"), (2, "en"), (1, "n"), (1, "e"))
                              if word.endswith(end) and len(word) - n >= 3]
            form = next((f for f in forms if len(f) >= 3 and any(f in i[0] or f in i[1] for i in info)), None)
            if form is not None:
                subjects.append((word, "name", form, 1))
            else:
                unknown.append(word)
        if not material and not colour:
            result.problems.append(f"{shown}: no colour or material in it")
            continue
        if not subjects:
            result.problems.append(f"{shown}: no part is called that" if unknown else
                                   f"{shown}: which parts? (write a part word before or after the look)")
            continue
        if unknown:
            result.problems.append(f"{shown}: not understood: {', '.join(unknown)} (the rest of this piece is used)")
        for label, kind, data, narrow in subjects:
            found = []
            for i, (own, asm, tid, weak, standard) in enumerate(info):
                rank = 0
                if kind == "table" and data == "bolt":
                    rank = 2 if standard else 0
                elif standard:
                    continue
                elif kind == "all":
                    rank = 1
                elif kind == "cad":
                    if parts[i].colour and colour_words.plain(parts[i].colour) in _FAMILY[data]:
                        rank = 2
                elif kind == "name":
                    if data in own and tid not in _NOT_BY_NAME:
                        rank = 4
                    elif data in asm and weak and tid not in _NOT_BY_NAME:
                        rank = 2
                else:
                    _pattern, names, types, never = SUBJECTS[data]
                    if tid in never and not any(" " in n and _has_word(own, n) for n in names):
                        continue
                    if data == "cylinder" and any(w in own for w in _ON_A_CYLINDER):
                        continue
                    if any(_has_word(own, n) for n in names):     # the name says it: beats the kind alone
                        rank = 4
                    elif tid in types:
                        rank = 3
                    elif weak and any(_has_word(asm, n) for n in names):
                        rank = 2
                if rank:
                    found.append((i, (rank, narrow, len(result.lines))))
                    if rank == 2 and kind in ("table", "name"):
                        by_assembly.add((i, len(result.lines)))
            if not found:
                result.problems.append(f"{shown if len(subjects) == 1 else label}: no part is called that")
                continue
            if colour and not material and not (kind == "table" and data in ("rod", "cylinder rod")):
                rods = [i for i, _r in found if info[i][2] == "cylinder_rod"]
                if rods and len(rods) < len(found):
                    found = [(i, r) for i, r in found if i not in rods]
                    if any(i not in best for i in rods):
                        result.problems.append(f"{label}: piston rods are left as they are (write \"rods …\" to "
                                               "change them)")
            for i, rank in found:
                if i not in best or rank >= best[i][0]:
                    best[i] = (rank, len(result.lines))
            result.lines.append(Line(label, [], material, "RAL " + colour if colour else ""))
    for i, (_rank, li) in sorted(best.items()):
        result.lines[li].keys.append(parts[i].key)
        result.lines[li].names.append(parts[i].name)
        result.lines[li].by_assembly += (i, li) in by_assembly
    for ln in result.lines:
        if not ln.keys:
            result.problems.append(f"{ln.subject}: its parts all take the look of another piece")
    result.lines = [ln for ln in result.lines if ln.keys]
    return result


def merge(line: Line, material: str, colour: str) -> tuple[str, str]:
    """(material, colour) a part gets from ``line`` when it has ``material`` in ``colour`` now: a colour alone keeps a
    paint, plastic or powder coat (else satin paint); a coloured material alone keeps the part's colour."""
    if line.material:
        mat = line.material
        if not _takes_colour(mat):
            return mat, ""
        return mat, line.colour or colour or "RAL 7035"
    mat = material if material and _takes_colour(material) else "paint_satin"
    return mat, line.colour


def look_label(material: str, colour: str) -> str:
    """"RAL 5010 Gentian blue", "Chrome", "Powder coat RAL 7035 Light grey" …"""
    words = ""
    found = ral.lookup(colour) if colour.upper().startswith("RAL") else None
    if found:
        words = f"RAL {found[0]} {found[1]}"
    elif colour:
        words = colour_words.words(colour) if colour.startswith("#") else colour
    if not material:
        return words
    name = materials_lib.MATERIALS.get(material, {}).get("label", material)
    if material == "paint_satin" and words:
        return words
    return f"{name} {words}".strip()
