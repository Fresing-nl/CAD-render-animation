"""Looks from words, without AI (task 0785, study 0596's H2): "frame RAL 5010, cylinders chrome, gratings galvanised"
-> which parts take which look. English, Dutch and German. Pure Python, no Blender, nothing leaves the PC.

A sentence is cut into clauses at commas, semicolons, full stops and line ends; a clause gives ONE look (a material
word and / or a colour: a RAL code, a RAL colour's English name or a plain colour word) and part words. A part word is
one of the table's (``SUBJECTS``: "frame", "cover", "grating" …), "<colour> parts" (the parts the CAD file painted so),
"everything", or any other word that stands in a part's own name or its assembly's name ("boom", "pedestal").

Words side by side are one name first ("wheel nuts", "boom cover"); only when no part has them all are they taken apart,
and that is said. The last word of a part's name says what it is: MOTOR GUARD is a guard, not a motor. "not", "except",
"don't", "bis auf", "uitgezonderd" … leave parts out (task 0835g): ``_split`` cuts a clause at such a word.

Whatever is not certain is reported, never guessed: an unknown word (beside "everything" the whole clause is then left),
a clause without a look or without a part, two looks in one clause, a part word no part answers to.

    >>> got = plan("cylinders chrome, gratings galvanised", [Part("1", "HYDRAULIC CYLINDER.ROD")])
    >>> [(ln.subject, ln.keys, ln.material) for ln in got.lines]
    [('cylinders', ['1'], 'chrome')]
    >>> got.problems
    ['gratings galvanised: no part is called that']
"""

from __future__ import annotations

import functools
import re
import unicodedata
from dataclasses import dataclass, field

from . import colour_words, fasteners, materials_lib, part_types, ral
from .words import plural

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
    (r"(?:(?:bare|plain) )?(?:brushed )?(?:stainless(?: steel)?|inox|rvs|edelstahl\w*|roestvast\w*(?: staal)?)",
     "stainless_brushed"),
    (r"(?:bare|plain) steel|blank(?:e[nrsm]?)? (?:staal|stahl)|(?:staal|stahl) blank|blank(?:staal|stahl)",
     "steel_machined"),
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

# "steel" alone is unpainted steel only in a text piece with no other look (task 0852k): beside a colour or another
# material it says what the part is made of ("steel frame red", "galvanised steel gratings")
STEEL = "steel_machined"
_PLAIN_STEEL = r"steel|staal|stahl|stalen|staehlern\w*"

# plain colour words -> RAL (a RAL code or a RAL colour's own name in the clause wins)
_SHADES = [
    (r"(?:light ?gr[ae]y|lichtgrijs\w*|lichtgrau\w*)", "7035"),
    (r"(?:dark ?gr[ae]y|donkergrijs\w*|dunkelgrau\w*|anthracite|antraciet|anthrazit\w*)", "7016"),
    (r"(?:dark ?blue|donkerblauw\w*|dunkelblau\w*)", "5010"),
    (r"(?:light ?blue|lichtblauw\w*|hellblau\w*)", "5012"),
    (r"(?:black|zwart\w?|schwarz(?:e[nrsm]?)?)", "9005"),
    (r"(?:white|wit(?:te)?|weiss(?:e[nrsm]?)?)", "9010"),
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
    "frame": (r"frames?|chassis|skid|gestell\w*|onderstel\w*|rahmen",
              ("frame", "chassis", "skid", "onderstel", "rahmen", "gestell", "weldment"), ("frame_weld",), ()),
    "guard": (r"guards?|guarding|beschermkap\w*|afscherming\w*|schutzhaube\w*|schutz(?:gitter|verkleidung)\w*",
              ("guard", "guarding", "beschermkap", "afscherming", "schutzhaube", "schutzgitter"), ("wire_mesh",), ()),
    "cover": (r"covers?|hoods?|hatch(?:es)?|afdek(?:kap|plaat|platen|kappen)\w*|abdeck\w*|kappen|hauben?",
              ("cover", "afdek", "abdeck", "abdeckung", "afdekking", "afdekkap", "afdekplaat", "hood", "hatch", "haube", "kap"), ("cover",), ()),
    "grating": (r"gratings?|grates?|rooster\w*|gitterrost\w*", ("grating", "rooster", "gitterrost"), (), ()),
    "platform": (r"platforms?|bordes\w*|plattform\w*|podest\w*", ("platform", "bordes", "plattform", "podest"),
                 (), ()),
    "handrail": (r"hand ?rails?|railings?|leuning\w*|gelaender\w*", ("handrail", "railing", "leuning",
                                                                      "gelaender", "knee rail"), (),
                 ("linear_guide",)),
    "rail": (r"rails?|schienen?|geleiderails?", ("rail", "schiene", "railing", "handrail", "leuning", "gelaender"),
             (), ()),
    "cabinet": (r"cabinets?|kast(?:en)?|schrank\w*|schraenke", ("cabinet", "kast", "schrank"), (), ()),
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
# a part of another name that stands for a part word nothing answers to; the list says so
_STANDS_IN = {"cabinet": ("enclosure", "omkasting", "behuizing", "einhausung", "verkleidung")}
# one thing in three languages that no part word of the table covers: written as one, found by the name it has
_SAME_NAME = ({"spindle", "spindles", "spindel", "spindeln", "spil", "spillen"},)
# a part named after what it belongs to ("pin of main cylinder", "cylinder mount") is not that thing
_ON_A_CYLINDER = ("pin", "bushing", "mount", "bracket", "clevis")
# "all parts of the boom" is the boom, not everything
EVERYTHING = (r"(?:(?:everything|alles)(?: else| other| andere| anderen| overige| uebrige)?|all else|al het (?:andere|overige)|"
              r"(?:all )?(?:the|de|der|den) (?:rest|others?|overigen?|uebrigen)(?: parts| onderdelen| delen| teile)?|"
              r"overige(?: onderdelen| delen)?|all(?: of)?(?: the)?(?: other)? parts|"
              r"alle(?: andere| anderen| overige| uebrigen)?(?: de| die)? (?:onderdelen|delen|teile)|"
              r"(?:the |de |die )?(?:whole|entire|complete|hele|ganze) (?:machine|model|modell|maschine))"
              r"(?! (?:of|from|on|in|van|von|vom|am|an|aan) (?!\|))")

# words that carry no meaning of their own
STOP = set("""
a an the and or of in on to with for all parts part paint painted painting colour color colored coloured make made
finish look looks them it its is are be please should must get gets have has steel from at by i we want would like give
stalen staehlern staehlerne staehlernen staehlerner
spray sprayed coat coated let also only just which that this these those too both will so then
de het een en of in op met voor alle onderdelen onderdeel delen deel kleur geverfd gespoten lak moet maak moeten
is zijn staal van aan verf verven schilder schilderen spuit spuiten geef worden wordt ik wij wil willen graag ook
alleen die dat deze mag mogen kan kunnen dan
der die das den dem ein eine und oder mit von fuer alle teile teil farbe lackiert gestrichen soll bitte ist sind
in aus stahl des vom am an auf im zum zur einen einem einer eines sollen muss muessen darf duerfen werden wird streich
streiche streichen anstreichen lackiere lackieren male malen mach mache machen spritzen ich wir moechte moechten
auch nur diese dieser dieses dann
""".split())
_AND = {"and", "or", "nor", "en", "und", "oder", "sowie", "plus", "with", "met", "mit", "also", "ook", "auch"}
_JOIN = {"of", "van", "von", "vom", "on", "op", "auf", "an", "am", "aan", "for", "voor", "fuer", "in", "from", "des"}
# words that say which one, not what: alone in a taken-apart name they pick nothing ("cover left" -> not every "left")
_WHICH = set("""
left right upper lower top bottom front rear back main small big large inner outer middle new old side
links rechts linker rechter linke linken rechten boven onder bovenste onderste voor voorste achter achterste hoofd klein
kleine groot grote binnen buiten midden oben unten obere untere oberen unteren vorne hinten vordere hintere kleiner
grosse grosser innen aussen haupt
""".split())

# Words that leave parts out. EXCEPT: with a look of their own ("but the boom yellow") they only join two pieces.
_EXCEPT = (r"except(?:ing|ed)?(?: for)?|exclud(?:ing|ed|e)|excl|exclusive of|with the exception of|apart from|"
           r"aside from|other than|besides|save for|but|without|minus|"
           r"behalve|uitgezonderd|uitgezonden|met uitzondering van|uitgesloten|exclusief|maar|zonder|"
           r"ausser|bis auf|ausgenommen|abgesehen von|mit ausnahme (?:von|des|der)|ausgeschlossen|aber|jedoch|ohne")
_NOT = r"not|no|none of|niet|geen|nicht|kein\w*"
_NEVER = (r"do(?:es)? ?n ?t|do(?:es)? not|(?:must|should|need|wo|ca|can|is|are) ?n ?t|(?:must|should|may|will|need|is|are) "
          r"not|cannot|never|nooit|nimmer|nie|niemals|keinesfalls|avoid")
_KEEP = (r"leave|leaves|leaving|keeps?|keeping|stays?|remains?|skip|ignore|laat|laten|sla|blijft|blijven|blijf|houd|"
         r"lass|lasse|lassen|lasst|bleibt|bleiben|bleibe|unpainted|untouched|unchanged|ongeverfde?|ongewijzigd|"
         r"ungestrichen\w*|unlackiert\w*|unveraendert\w*")
NEGATION = (rf"(?<![a-z0-9])(?:(?P<never>{_NEVER})|(?P<keep>{_KEEP})|(?P<exc>{_EXCEPT})|(?P<not>{_NOT}))(?![a-z0-9])")
# what may stand beside "leave" / "don't": it changes nothing
_KEEP_FILL = set("""out alone as it is they are was were untouched unchanged unpainted touch change use using original own
current colour zoals hij ze het weg over ongemoeid ongewijzigd ongeverfd met rust wie es sie er so weg unveraendert
ungestrichen unlackiert ruhe beruehren aanraken eigen eigene original""".split())
# part types that a free word ("boom") never paints along: they are fittings of the thing, not the thing
# things that are no part word of the table, but do say what a part is when they end its name ("HOSE REEL")
_OTHER = tuple("""
reel haspel drum trommel winch lier winde pump pomp pumpe gearbox getriebe tandwielkast tank valve ventiel ventil ladder
leiter sensor switch schakelaar schalter pin bolzen bracket mount clamp klem klemme bushing clevis nut bolt screw washer
hinge scharnier bearing lager housing gehaeuse behuizing
""".split())
# a part word at the end or start of a name's word that is no compound of it
_NO_COMPOUND = re.compile(
    r"trail(?:s|er\w*)?|(?!(?:turn|work|lift|cross|side|index|rotary|roller|cutting|machine|welding|press|feed|tool|drill|mill|saw|slide)"
    r"table$).+table|tablet\w*|tableau\w*|coverage|\w*(?:matisch|statisch|astisch|etisch|istisch|aktisch|ektisch|ptisch)|"
    r"motori[sz]\w*|\w+(?:frameless|coverless)|hoodie|based|basement")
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
    says: str = ""                  # what the words took instead, or left beside, for the list


@dataclass
class Plan:
    lines: list = field(default_factory=list)
    problems: list = field(default_factory=list)
    notes: list = field(default_factory=list)       # understood, worth saying: what the words leave as it is


@dataclass
class _Say:
    """One statement: paint ``what`` (words) with the look, but not ``but``; or (``leave``) keep ``what`` as it is."""
    shown: str
    what: str = ""
    material: str = ""
    colour: str = ""
    but: str = ""
    leave: bool = False
    looked: bool = False            # leave: only this look is refused ("don't paint the covers red")
    attach: bool = False            # leave: belongs to the piece before it (", except the boom")
    ask: str = ""                   # nothing is painted, this is said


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
        if t != word and _NO_COMPOUND.fullmatch(t):
            continue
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


def read_look(clause: str, plain_steel: bool = True):
    """(material ids found, RAL codes found, problems, the rest of the clause) for one normalised clause.
    ``plain_steel``: "steel" alone counts as a material when the piece has no other look."""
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
    if plain_steel and not materials and not colours and not problems:
        hit, text = _take(text, _PLAIN_STEEL)
        while hit:
            materials.append(STEEL)
            hit, text = _take(text, _PLAIN_STEEL)
    return list(dict.fromkeys(materials)), list(dict.fromkeys(colours)), problems, text


def _takes_colour(material: str) -> bool:
    return materials_lib.needs_color(material)


def _colour_fits(material: str, code: str) -> bool:
    """A colour word on a material that has its own colour only says what it is already ("black rubber")."""
    black = {"rubber_black", "aluminium_anodized_black", "black_oxide"}
    return (material in black and code == "9005")


def _raw_pieces(text: str) -> list:
    """The clauses, each as the user wrote it. A clause with two looks is cut again at "and"."""
    out = []
    text = re.sub(r"(?<!\d)\s*[&+/]\s*|\s*[&+/]\s*(?!\d)", " and ", text or "")
    for raw in re.split(r"[,;\n]|\.(?!\d)", text):
        raw = raw.strip()
        if not raw:
            continue
        mats, cols, _p, _rest = read_look(norm(raw))
        clash = mats and cols and not _takes_colour(mats[0]) and not _colour_fits(mats[0], cols[0])
        pieces = [p.strip() for p in re.split(r"(?i)\s+(?:and|en|und)\s+", raw) if p.strip()]
        # "cylinders chrome and rails steel": two pieces. Only "steel" at a piece's end: "steel frame and boom red"
        steel = (len(pieces) > 1 and (mats or cols) and any(
            re.search(rf"(?<![a-z])(?:{_PLAIN_STEEL})$", norm(p)) and read_look(norm(p))[0] == [STEEL]
            for p in pieces))
        if len(mats) > 1 or len(cols) > 1 or clash or steel:
            looks = [read_look(norm(p)) for p in pieces]
            if len(pieces) > 1 and all((len(m) <= 1 and len(c) <= 1 and (m or c)) for m, c, _p2, _r in looks):
                out += pieces
                continue
        out.append(raw)
    return out


def _marks(low: str) -> list:
    return list(re.finditer(NEGATION, low))


def _has_look(low: str, plain_steel: bool = True) -> bool:
    mats, cols, problems, _rest = read_look(low, plain_steel)
    return bool(mats or cols or problems)


def _clauses(text: str) -> list:
    """The clauses; a list after "except" that runs on over commas is put back together: "everything grey except the
    boom, the covers and the motor", "everything except the boom, the covers grey"."""
    raws, out, i = _raw_pieces(text), [], 0
    while i < len(raws):
        cur = raws[i]
        i += 1
        low = _leaving(norm(cur))
        marks = _marks(low)
        if marks and _part_words(low[marks[-1].end():], marks[-1].lastgroup):
            whole = _has_look(low)                     # else "everything except the boom": the look is still to come
            waits = not whole and bool(_part_words(low[:marks[0].start()]))
            while i < len(raws):
                nxt = norm(raws[i])
                if _marks(_leaving(nxt)) or not _part_words(read_look(nxt)[3]) or re.search(
                        rf"(?<![a-z0-9]){EVERYTHING}(?![a-z0-9])", nxt):
                    break
                look = _has_look(nxt, bool(re.search(rf"(?<![a-z])(?:{_PLAIN_STEEL})$", nxt)))   # "steel rails": no
                if look and not waits:
                    break
                cur = f"{cur}, {raws[i]}"
                i += 1
                if look:
                    break
        out.append(cur)
    return out


def _leaving(low: str) -> str:
    """The ways to leave something out that are more than one word in more than one place, written in one way."""
    low = re.sub(r"\b(?:op) ((?:(?!op\b)[a-z0-9|]+ ){1,8}?)na\b", r"behalve \1", low)     # "alles op de giek na"
    low = re.sub(rf"\ball (?=(?:{_EXCEPT})\b)", "everything ", low)
    # "but not", "and never": one word that leaves out
    low = re.sub(rf"\b(?:but|maar|aber|jedoch|and|en|und|or|oder|nor) (?=(?:{_NEVER}|{_KEEP}|{_NOT}|except|excluding|"
                 r"behalve|ausser)\b)", "", low)
    return " ".join(low.split())


def _part_words(rest: str, mark: str = "") -> str:
    """``rest`` when it holds a word that may be a part, else ""."""
    fill = _KEEP_FILL if mark in ("keep", "never") else ()
    words = [w for w in rest.split() if w not in fill]
    if re.search(rf"(?<![a-z0-9]){EVERYTHING}(?![a-z0-9])", rest):
        return " ".join(words)
    return " ".join(words) if any(w != "|" and w not in STOP for w in words) else ""


def _look(low: str, plain_steel: bool = True):
    """(material, colour, what is wrong with it, the other words)."""
    mats, cols, problems, rest = read_look(low, plain_steel)
    if len(mats) > 1 or len(cols) > 1:
        return "", "", "two looks in one piece – put a comma between them", rest
    if problems and not cols:
        return "", "", problems[0], rest
    material, colour = mats[0] if mats else "", cols[0] if cols else ""
    if material and colour and not _takes_colour(material):
        if not _colour_fits(material, colour):
            return "", "", (f"{materials_lib.MATERIALS[material]['label']} has its own colour – put a comma between two "
                            "looks"), rest
        colour = ""
    return material, colour, "", rest


_UNCLEAR = "not clear what to leave out – write what each part gets, with commas"


def _split(shown: str) -> list:
    """The statements of one clause (``_Say``)."""
    low = _leaving(" and ".join(norm(p) for p in shown.split(",")))
    marks = _marks(low)
    while len(marks) > 1:                              # "except the boom and not the covers", "leave … unpainted"
        a, b = marks[0], marks[1]
        between = low[a.end():b.start()]
        if a.lastgroup == b.lastgroup == "keep":
            low = low[:b.start()] + low[b.end():]
        elif {a.lastgroup, b.lastgroup} <= {"exc", "not"} and not _has_look(between) and _part_words(between):
            low = f"{low[:b.start()]}and{low[b.end():]}"
        else:
            return [_Say(shown, ask=_UNCLEAR)]
        marks = _marks(low)
    if not marks:
        material, colour, wrong, what = _look(low)
        return [_Say(shown, what, material, colour, ask=wrong)]
    mark = marks[0].lastgroup
    head, tail = low[:marks[0].start()].strip(), low[marks[0].end():].strip()
    every = re.search(rf"(?<![a-z0-9]){EVERYTHING}(?![a-z0-9])", tail)
    if every and not _part_words(read_look(head)[3], mark):
        if _part_words(read_look(tail[:every.start()])[3], mark):   # "apart from the boom everything grey"
            head, tail = f"{head} {tail[every.start():]}", tail[:every.start()]
        elif _has_look(tail) or _has_look(head):
            return [_Say(shown, ask=_UNCLEAR)]
    steel = mark in ("exc", "not") and read_look(low, False)[:2] == ([], [])
    h_mat, h_col, h_wrong, h_rest = _look(head, steel)
    t_mat, t_col, t_wrong, t_rest = _look(tail, False)
    if h_wrong or t_wrong:
        return [_Say(shown, ask=h_wrong or t_wrong)]
    h_look, t_look = bool(h_mat or h_col), bool(t_mat or t_col)
    h_parts, t_parts = _part_words(h_rest, mark), _part_words(t_rest, mark)
    if h_parts and t_parts:
        if h_look and t_look and mark == "exc":        # "covers red but the boom yellow"
            return [_Say(shown, h_parts, h_mat, h_col), _Say(shown, t_parts, t_mat, t_col)]
        if h_look and (not t_look or mark == "keep"):
            return [_Say(shown, h_parts, h_mat, h_col, but=t_parts)]
        if t_look and not h_look and mark in ("exc", "not"):        # "everything except the boom grey"
            return [_Say(shown, h_parts, t_mat, t_col, but=t_parts)]
        if not h_look and not t_look:
            return [_Say(shown, ask="no colour or material in it")]
        return [_Say(shown, ask=_UNCLEAR)]
    if t_parts:
        if h_look:
            if mark not in ("never", "keep"):
                return [_Say(shown, ask="which parts? (write a part word before or after the look)")]
            return [_Say(shown, t_parts, h_mat, h_col, leave=True, looked=True)]
        if t_look and mark == "exc":                   # ", but the boom yellow"
            return [_Say(shown, t_parts, t_mat, t_col)]
        return [_Say(shown, t_parts, t_mat, t_col, leave=True, looked=t_look and mark != "keep",
                     attach=mark in ("exc", "not"))]
    if h_parts:
        if h_look and t_look and mark != "exc":        # "covers red, not blue"
            return [_Say(shown, h_parts, h_mat, h_col)]
        whole = re.search(rf"(?<![a-z0-9]){EVERYTHING}(?![a-z0-9])", h_parts)
        if (h_look and t_look) or (t_look and mark == "exc") or (whole and (h_look or t_look)):
            return [_Say(shown, ask=_UNCLEAR)]
        return [_Say(shown, h_parts, h_mat or t_mat, h_col or t_col, leave=True,
                     looked=(h_look or t_look) and mark != "keep", attach=mark == "exc")]
    return [_Say(shown, ask="which parts? (write a part word before or after the look)")]


def _forms(word: str) -> set:
    return {word} | {word[:-n] for n, end in ((1, "s"), (2, "es"), (2, "en"), (1, "n"), (1, "e"))
                     if word.endswith(end) and len(word) - n >= 3}


def _table_key(words: str):
    return next((k for k, v in SUBJECTS.items() if re.fullmatch(v[0], words)), None)


@functools.lru_cache(maxsize=20000)
def _token_says(before: str, t: str) -> frozenset:
    """What one word of a name says a part is (``_heads``), ``before`` = the word in front of it."""
    if t == "weldment":
        return frozenset()
    ends, starts = set(), set()
    for key, (_pattern, names, _types, _never) in SUBJECTS.items():
        for n in names:
            if " " in n:
                if f"{before} {t}" in (n, n + "s"):
                    ends.add(key)
            elif _has_word([t], n):
                whole = any(t == n + e or (len(n) >= 3 and t.endswith(n + e)) for e in ("", "s", "en", "n", "e"))
                (ends if whole else starts).add(key)
    for n in _OTHER:
        if n in _forms(t) or (len(n) >= 5 and t.endswith(n)):
            ends.add("~" + n)
    return frozenset(ends or starts)


def _heads(tokens: list) -> frozenset:
    """What a name says the part is: the table's keys (or "~reel" for another thing) of its last such word; for "pin of
    cylinder" the last one before "of". Empty when no word says it."""
    for i, t in enumerate(tokens):
        if t in ("of", "van", "von") and i:
            got = _heads(tokens[:i])
            if got:
                return got
    for i in range(len(tokens) - 1, -1, -1):
        got = _token_says(tokens[i - 1] if i else "", tokens[i])
        if got:
            return got
    return frozenset()


def _is_a(key: str, heads: set) -> bool:
    return not heads or key in heads or (key == "cylinder" and bool(heads & {"rod", "cylinder rod"}))


@dataclass
class _Info:
    own: list
    asm: list
    tid: str
    weak: bool
    standard: bool
    heads: frozenset
    asm_heads: frozenset


def _part_info(p: Part) -> _Info:
    own, asm = _name_words(p.name), _name_words(p.assembly)
    tid = part_types.type_of(p.name, p.path, p.assembly)
    weak = tid is None or part_types.TYPES[tid].level == "shape"
    return _Info(own, asm, tid, weak, fasteners.parse(p.name) is not None, _heads(own), _heads(asm))


def _says(word: str, tokens: list) -> bool:
    """A word of the user stands in a name, in any of the three languages the table knows."""
    key = _table_key(word)
    if key and any(_has_word(tokens, n) for n in SUBJECTS[key][1]):
        return True
    mine = _forms(word)
    return any(mine & _forms(t) for t in tokens)


def _is_called(tokens: list, word: str) -> bool:
    """The part is a ``word``: its name ends in it (numbers and "left", "rear" … aside). "SPINDLE", not "SPINDLE MOTOR"."""
    named = [t for t in tokens if t not in _WHICH and len(t) > 1 and not t.isdigit()]
    return bool(named) and bool(_forms(word) & _forms(named[-1]))


def _names_head(word: str, heads: set) -> bool:
    key = _table_key(word)
    return (key is not None and key in heads) or any("~" + f in heads for f in _forms(word))


@dataclass
class _Subject:
    label: str
    kind: str                       # "phrase", "table", "name", "cad", "all"
    data: object
    narrow: int


class _Reader:
    """The part words of a statement -> the parts they take."""

    def __init__(self, parts: list):
        self.parts = parts
        self.info = [_part_info(p) for p in parts]
        self.words = {t for i in self.info for t in i.own + i.asm}
        self.last = set()                              # the words that say what some part is
        for i in self.info:
            for tokens in (i.own, i.asm):
                named = [t for t in tokens if not t.isdigit() and t not in _WHICH and len(t) >= 3 and t != "asm"]
                self.last |= set(named[-1:])

    def subjects(self, text: str):
        """(subjects, words not understood, names that were taken apart)."""
        subjects, unknown, apart = [], [], []
        rest = text
        for pattern, code in _SHADES:                  # "blue parts": the parts the CAD file painted blue
            hit, rest = _take(rest, rf"{pattern} {_PARTS_WORD}")
            if hit:
                subjects.append(_Subject(hit, "cad", code, 2))
        hit, rest = _take(rest, EVERYTHING)
        if hit:
            subjects.append(_Subject(hit, "all", None, -1))
        run, runs, joined = [], [], None
        for word in rest.split() + ["|"]:
            if word == "|" or word in _AND:
                if run:
                    runs.append((run, joined))
                run, joined = [], None
            elif word in _JOIN and run and word not in self.words:
                joined = joined or len(run)            # "cover of the boom": what it is stands before "of"
            elif word not in STOP:
                run.append(word)
        for words, joined in runs:
            got: list = []
            self._read(words, words[joined - 1] if joined and joined < len(words) else "", got, len(words) > 1)
            named = [s for s in got if isinstance(s, _Subject)]
            unknown += [w for w in got if not isinstance(w, _Subject)]
            if len(named) > 1:
                apart.append((" ".join(words), [s.label for s in named]))
            subjects += named
        return subjects, unknown, apart

    def _read(self, words: list, head: str, out: list, many: bool) -> None:
        """The longest name in ``words`` first, then what stands before and after it."""
        for size in range(len(words), 1, -1):
            for at in range(len(words) - size + 1):
                some = words[at:at + size]
                label = " ".join(some)
                key = _table_key(label)
                if key:
                    subject = _Subject(label, "table", key, {"cylinder rod": 3, "rod": 2}.get(key, 1))
                else:
                    subject = _Subject(label, "phrase", (tuple(some), head if head in some else ""), 4)
                    if not self.find(subject):
                        continue
                self._read(words[:at], head, out, many)
                out.append(subject)
                self._read(words[at + size:], head, out, many)
                return
        for word in words:
            key = _table_key(word)
            form = next((f for f in sorted(_forms(word), key=len, reverse=True) if len(f) >= 3 and f in self.words), None)
            if not form:
                form = next((f for same in _SAME_NAME if word in same for f in sorted(same & self.words)), None)
            if key:
                out.append(_Subject(word, "table", key, 2 if key == "rod" else 1))
            elif form and (not many or (form in self.last and word not in _WHICH)):
                out.append(_Subject(word, "name", form, 1))
            else:
                out.append(word)

    def find(self, subject: _Subject) -> list:
        """[(part index, rank)]"""
        got = []
        for i, info in enumerate(self.info):
            rank = getattr(self, "_" + subject.kind)(i, info, subject)
            if rank:
                got.append((i, rank))
        return got

    def _all(self, _i, info, _subject):
        return 0 if info.standard else 1

    def _cad(self, i, info, subject):
        p = self.parts[i]
        return 2 if (not info.standard and p.colour and colour_words.plain(p.colour) in _FAMILY[subject.data]) else 0

    def _phrase(self, _i, info, subject):
        """All the words in the part's name (6), or what it is in its name and the rest in its sub-assembly's (5)."""
        words, head = subject.data
        head = head or next((w for w in reversed(words) if w not in _WHICH), words[-1])
        if info.heads and not any(_names_head(w, info.heads) for w in words) and not (
                info.heads & {"rod", "cylinder rod"} and _table_key(head) == "cylinder"):
            if any(_table_key(w) or w in _OTHER for w in words):
                return 0                               # "boom cover" is not the BOOM COVER BRACKET
        if all(_says(w, info.own) for w in words):
            return 6
        if _says(head, info.own) and all(_says(w, info.own + info.asm) for w in words):
            return 5
        return 0

    def _name(self, _i, info, subject):
        word = subject.data
        if info.standard or (info.tid in _NOT_BY_NAME and not _is_called(info.own, word)):
            return 0
        thing = word in _OTHER
        if word in info.own and (not thing or not info.heads or "~" + word in info.heads):
            return 4
        if word in info.asm and info.weak and (not thing or "~" + word in info.asm_heads):
            return 2
        return 0

    def _table(self, _i, info, subject):
        key = subject.data
        _pattern, names, types, never = SUBJECTS[key]
        if key == "bolt":
            return 2 if info.standard or any("~" + f in info.heads for f in _forms(subject.label)) else 0
        if info.standard:
            return 0
        if info.tid in never and not any(" " in n and _has_word(info.own, n) for n in names):
            return 0
        if key == "cylinder" and any(w in info.own for w in _ON_A_CYLINDER):
            return 0
        if any(_has_word(info.own, n) for n in names) and _is_a(key, info.heads):
            return 4                                   # the name says it: beats the kind alone
        if info.tid in types and (key == "frame" or _is_a(key, info.heads)):
            return 3                                   # (a boom or a pedestal is a welded frame too)
        if info.weak and any(_has_word(info.asm, n) for n in names) and _is_a(key, info.asm_heads):
            return 2
        return 0

    def find_or_stand_in(self, subject: _Subject) -> tuple[list, str]:
        """(found, what to say): "cabinet" takes an ENCLOSURE when no part is called a cabinet."""
        found = self.find(subject)
        if found or subject.kind != "table" or subject.data not in _STANDS_IN:
            return found, ""
        found = [(i, 2) for i, info in enumerate(self.info)
                 if not info.standard and any(_has_word(info.own, n) for n in _STANDS_IN[subject.data])]
        names = ", ".join(sorted({self.parts[i].name for i, _r in found})[:3])
        return found, f"no part is called {subject.label}: taken as {names}" if found else ""

    def modifiers(self, subject: _Subject, found: list) -> tuple[list, list]:
        """(found, names left): when a part is called exactly what was written ("spindle", "sliding door"), a part that
        only has the word in front of another (SPINDLE MOTOR, DOOR RAIL) is not it."""
        if subject.kind not in ("name", "phrase"):
            return found, []
        word = subject.data if subject.kind == "name" else (
            subject.data[1] or next((w for w in reversed(subject.data[0]) if w not in _WHICH), subject.data[0][-1]))
        own = [(i, r) for i, r in found if _is_called(self.info[i].own, word)]
        if not own:
            return found, []
        kept = {i for i, _r in own}
        left = [i for i, r in found if i not in kept and r > 2]        # (2: by its sub-assembly, a child of it)
        return [(i, r) for i, r in found if i not in left], sorted({self.parts[i].name for i in left})

    def why_none(self, subject: _Subject) -> str:
        """Why a part word takes nothing: MOTOR GUARD is no motor."""
        if subject.kind in ("table", "name"):
            word = subject.label
            near = next((p.name for p, i in zip(self.parts, self.info, strict=True)
                         if not i.standard and _says(word, i.own)), None)
            if near:
                return f"no part is called that ({near} is something else – write its whole name)"
        return "no part is called that"


def plan(text: str, parts: list) -> Plan:
    """What the words say for these parts. Each part ends up in at most one line: its own name or kind beats its
    assembly's, a whole name beats one word of it, a narrower word beats a wider one ("cylinder rods" over
    "cylinders"), else the later clause wins. Parts left out ("except the boom", "don't paint the covers") compete in the
    same way: "don't paint the covers, boom cover red" paints the boom cover."""
    read = _Reader(parts)
    result = Plan()
    lines: list = []                                   # (Line, or None = leave as it is; (material, colour) or None)
    chances: dict[int, list] = {}                      # part index -> [(rank, narrowness, line index)]
    by_assembly: set = set()                           # (part index, line index) matched by the sub-assembly only
    wide: set = set()                                  # lines of "everything"
    unsure = False                                     # something to leave out was not understood
    kept: list = []                                    # (labels, the parts to leave) of each piece that leaves out
    before: list = []                                  # the line indices of the painting statement before

    def left_out(words: str, shown: str):
        """({part: (rank, narrowness)}, labels, understood)"""
        subjects, unknown, apart = read.subjects(words)
        if unknown:
            result.problems.append(f"{shown}: not understood: {', '.join(unknown)} – what is to be left out?")
            return {}, [], False
        _say_apart(apart)
        got: dict = {}
        labels = []
        for s in subjects:
            found, says = read.find_or_stand_in(s)
            labels.append(f"{s.label} ({says})" if says else s.label)
            if not found:
                result.problems.append(f"{s.label}: {read.why_none(s)}")
            for i, rank in found:
                got[i] = max(got.get(i, (0, 0)), (rank, s.narrow))
        return got, labels, True

    def _say_apart(apart):
        for name, labels in apart:
            result.problems.append(f"no part is called \"{name}\" – taken as {' and '.join(labels)}")

    for shown in _clauses(text):
        for say in _split(shown.strip()):
            if say.ask:
                result.problems.append(f"{shown}: {say.ask}")
                before = []
                continue
            if say.leave:
                got, labels, sure = left_out(say.what, shown)
                if not sure:
                    unsure = True
                    continue
                if say.attach and not say.looked and any(li == b for i in got for *_r, li in chances.get(i, ())
                                                         for b in before):
                    for i in got:
                        chances[i] = [c for c in chances.get(i, ()) if c[2] not in before]
                else:
                    lines.append((None, (say.material, say.colour) if say.looked else None))
                    for i, rank in got.items():
                        chances.setdefault(i, []).append((*rank, len(lines) - 1))
                kept.append((labels, set(got)))
                continue
            before = []
            subjects, unknown, apart = read.subjects(say.what)
            if not say.material and not say.colour:
                result.problems.append(f"{shown}: no colour or material in it")
                continue
            _m, _c, bad_codes, _r = read_look(norm(shown))
            result.problems += [f"{shown}: {p}" for p in bad_codes]
            if not subjects:
                result.problems.append(f"{shown}: no part is called that" if unknown else
                                       f"{shown}: which parts? (write a part word before or after the look)")
                continue
            everything = any(s.kind == "all" for s in subjects)
            if unknown and everything:
                result.problems.append(f"{shown}: not understood: {', '.join(unknown)} – nothing of this piece is painted")
                continue
            out: dict = {}
            if say.but:
                out, labels, sure = left_out(say.but, shown)
                if not sure:
                    result.problems[-1] += " Nothing of this piece is painted"
                    continue
                kept.append((labels, set(out)))
            if unknown:
                result.problems.append(f"{shown}: not understood: {', '.join(unknown)} (the rest of this piece is used)")
            _say_apart(apart)
            for s in subjects:
                found, says = read.find_or_stand_in(s)
                if not found:
                    result.problems.append(f"{shown if len(subjects) == 1 else s.label}: {read.why_none(s)}")
                    continue
                found, beside = read.modifiers(s, found)
                if beside:
                    more = ", …" if len(beside) > 3 else ""
                    them = ("its name", "it") if len(beside) == 1 else ("their names", "them")
                    says = f"not taken along: {', '.join(beside[:3])}{more} – write {them[0]} to paint {them[1]} too"
                found = [(i, r) for i, r in found if i not in out]
                if say.colour and not say.material and not (
                        (s.kind == "table" and s.data in ("rod", "cylinder rod"))
                        or (s.kind == "phrase" and any(_table_key(w) == "rod" for w in s.data[0]))):
                    rods = [i for i, _r in found if read.info[i].tid == "cylinder_rod"]
                    if rods and len(rods) < len(found):
                        found = [(i, r) for i, r in found if i not in rods]
                        if any(i not in chances for i in rods):
                            result.problems.append(f"{s.label}: piston rods are left as they are (write \"rods …\" to "
                                                   "change them)")
                n = len(lines)
                lines.append((Line(s.label, [], say.material, "RAL " + say.colour if say.colour else "", says=says),
                              (say.material, say.colour)))
                before.append(n)
                if s.kind == "all":
                    wide.add(n)
                for i, rank in found:
                    chances.setdefault(i, []).append((rank, s.narrow, n))
                    if rank == 2 and s.kind in ("table", "name"):
                        by_assembly.add((i, n))
    if unsure and wide:
        result.problems.append("everything: not painted until it is clear what to leave out")
        chances = {i: [c for c in cs if c[2] not in wide] for i, cs in chances.items()}
    painted: set = set()
    left: set = set()                                  # lines that lost parts because they are to be left as they are
    for i, cs in sorted(chances.items()):
        cs = sorted(cs, reverse=True)
        while cs:
            rank, narrow, li = cs.pop(0)
            line, look = lines[li]
            if line is not None:
                painted.add(i)
                line.keys.append(parts[i].key)
                line.names.append(parts[i].name)
                line.by_assembly += (i, li) in by_assembly
                break
            if look is not None and cs and cs[0][:2] == (rank, narrow) and lines[cs[0][2]][1] not in (None, look):
                continue                               # "covers blue, don't paint the covers red": blue
            left |= {c[2] for c in cs}
            break
    for n, (ln, _look_of) in enumerate(lines):
        if ln is not None and not ln.keys and n not in left and not (unsure and n in wide):
            result.problems.append(f"{ln.subject}: its parts all take the look of another piece")
    for labels, which in kept:
        n = len(which - painted)                       # "don't paint the covers, boom cover red": two of three
        if n:
            result.notes.append(f"{', '.join(labels)}: {plural(n, 'part')} left as {'it is' if n == 1 else 'they are'}")
    result.lines = [ln for ln, _look_of in lines if ln is not None and ln.keys]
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
