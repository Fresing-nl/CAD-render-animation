"""Task 0596: the user's words about looks -> looks for parts, with RULES IN THE APP only (no language model).

"RAL 5010 frame, hot-dip galvanised grating, stainless covers, black rubber hoses" is cut into clauses at commas; a
clause gives a look (a material word and / or a colour: a RAL code wins over a colour word) and part words ("frame",
"grating"). A part takes a clause's look when its own name holds one of the part word's names in English, Dutch or
German (priority 2), or – for a part whose name the app's part-type library could not place – its assembly's name
does (priority 1). Higher priority wins; between equals the later clause. Standard parts (bolts, nuts, washers) are
never matched by a part word.

This is what a fixed table can do. Its misses (a hose FITTING taken for a hose, a motor in the gantry's assembly
painted like the gantry) are the measured reason for a model.
"""
from __future__ import annotations

import re
import unicodedata

from fresing_render.core import fasteners

# material words -> library material id (first hit in the clause wins; more specific words first)
MATERIAL_WORDS = [
    (r"\b(anodi[sz]ed|eloxiert|geanodiseerd)\b", "aluminium_anodized"),
    (r"\b(hot[- ]dip|galvani[sz]ed|hdg|verzinkt|feuerverzinkt|thermisch verzinkt)\b", "galvanized"),
    (r"\b(stainless|rvs|inox|edelstahl)\b", "stainless_brushed"),
    (r"\b(polycarbonate|lexan|makrolon|polycarbonaat)\b", "polycarbonate_clear"),
    (r"\b(glass|glas)\b", "glass_clear"),
    (r"\b(rubber|gummi)\b", "rubber_black"),
    (r"\b(chrome|chromed|verchroomd)\b", "chrome"),
    (r"\b(alumin(i)?um|alu)\b", "aluminium_machined"),
    (r"\b(powder[- ]?coated?|gepoedercoat|pulverbeschichtet)\b", "powder_coat"),
    (r"\b(wood|hout|holz)\b", "wood"),
    (r"\b(brass|messing)\b", "brass"),
]
# plain colour words -> a RAL colour (a RAL code in the clause wins)
COLOUR_WORDS = [
    (r"\blight grey\b|\blight gray\b|\blichtgrijs\b|\blichtgrau\b", "RAL 7035"),
    (r"\banthracite\b|\bantraciet\b|\banthrazit\b", "RAL 7016"),
    (r"\bblack\b|\bzwart\b|\bschwarz\b", "RAL 9005"),
    (r"\bwhite\b|\bwit\b|\bweiss\b", "RAL 9010"),
    (r"\byellow\b|\bgeel\b|\bgelb\b", "RAL 1003"),
    (r"\borange\b|\boranje\b", "RAL 2004"),
    (r"\bred\b|\brood\b|\brot\b", "RAL 3020"),
    (r"\bblue\b|\bblauw\b|\bblau\b", "RAL 5010"),
    (r"\bgreen\b|\bgroen\b|\bgruen\b", "RAL 6018"),
    (r"\bgrey\b|\bgray\b|\bgrijs\b|\bgrau\b", "RAL 7037"),
]
# part words: the words a user writes (left) and the names the part may carry (right; substrings of the name, so
# Dutch and German compounds count: "Afdekkap", "Faltenbalg")
PART_WORDS = {
    "frame": (r"\bframes?\b|\bchassis\b|\bskid\b", ["frame", "weldment", "chassis", "skid", "onderstel", "rahmen",
                                                    "gestell"]),
    "platform": (r"\bplatforms?\b", ["platform", "bordes", "plattform", "podest"]),
    "grating": (r"\bgratings?\b", ["grating", "rooster", "gitterrost"]),
    "handrail": (r"\bhandrails?\b|\brailings?\b", ["handrail", "railing", "leuning", "gelaender"]),
    "cover": (r"\bcovers?\b|\bhoods?\b", ["cover", "afdek", "abdeck", "kap ", "hood", "hatch"]),
    "hose": (r"\bhoses?\b", ["hose", "slang", "schlauch"]),
    "bed": (r"\bbeds?\b", ["bed ", "bed", "bett"]),
    "gantry": (r"\bgantr(y|ies)\b|\bportal\b", ["gantry", "portal"]),
    "profile": (r"\bprofiles?\b", ["profile", "profiel", "profil"]),
    "table": (r"\btables?\b", ["table", "tafel", "tisch"]),
    "bellows": (r"\bbellows\b", ["bellows", "balg"]),
    "energy chain": (r"\b(energy|cable|drag) chains?\b|\be-chains?\b", ["energy chain", "cable chain", "drag chain",
                                                                          "kabelrups", "energiekette",
                                                                          "schleppkette"]),
    "window": (r"\bwindows?\b", ["window", "venster", "fenster"]),
}
# groups whose parts the library could not place by their own name: only these may take a look by their assembly
WEAK_GROUPS = ("Unsorted", "Colour ", "No CAD colour", "Plates, blocks", "Welded frames", "Steel, ", "S355")


def norm(text: str) -> str:
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return " " + re.sub(r"[^a-z0-9]+", " ", t).strip() + " "


def parse(words: str) -> list[dict]:
    out = []
    for clause in [c.strip() for c in re.split(r"[,;]|\. ", words) if c.strip()]:
        low = clause.lower()
        material = next((m for p, m in MATERIAL_WORDS if re.search(p, low)), "")
        code = re.search(r"\bral ?(\d{4})\b", low)
        colour = f"RAL {code.group(1)}" if code else next((c for p, c in COLOUR_WORDS if re.search(p, low)), "")
        subjects = [k for k, (p, _names) in PART_WORDS.items() if re.search(p, low)]
        out.append({"text": clause, "material": material, "colour": colour, "subjects": subjects})
    return out


def apply(parsed: list[dict], parts: list[tuple[str, str]], groups: list[str] | None = None) -> dict:
    """{part index: (material, colour)} – the looks the clauses give, by the priority rule above."""
    best: dict[int, tuple[int, int, tuple[str, str]]] = {}
    for ci, c in enumerate(parsed):
        if not c["subjects"] or not (c["material"] or c["colour"]):
            continue
        names = [n for s in c["subjects"] for n in PART_WORDS[s][1]]
        for i, (name, asm) in enumerate(parts):
            if fasteners.parse(name) is not None:
                continue
            n, a = norm(name), norm(asm)
            prio = 0
            if any(x in n for x in names):
                prio = 2
            elif any(x in a for x in names) and (groups is None or groups[i].startswith(WEAK_GROUPS)):
                prio = 1
            if prio and (i not in best or (prio, ci) >= best[i][:2]):
                best[i] = (prio, ci, (c["material"], c["colour"]))
    return {i: v[2] for i, v in best.items()}


KEEPS_KIND = ("paint", "plastic", "powder", "rubber")


def merge(look: tuple[str, str], current: tuple[str, str]) -> tuple[str, str]:
    """A clause with a colour but no material word keeps the part's kind when it takes a colour (paint, plastic,
    rubber), else it becomes satin paint; a material without a colour keeps the material's own colour."""
    mat, colour = look
    if mat:
        return mat, colour if mat in ("powder_coat",) or not colour else colour
    cur_mat, _ = current
    if cur_mat.startswith(KEEPS_KIND):
        return cur_mat, colour
    return "paint_satin", colour
