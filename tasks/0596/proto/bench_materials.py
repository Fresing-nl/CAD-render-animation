"""Task 0596: how many parts get a right look – names only / + the STEP file's paint / + the user's words.

Runs the app's OWN sorting (``core.rules.default_rules`` + ``facts_for`` + ``default_material_for_group``: what Import
and "Sort parts into groups" do) on the invented part lists of ``parts_lists.py``, without Blender. Then the user's one
sentence of words, two ways:

* ``rules``  – rules in the app, no model: a fixed table of look words and part words in English, Dutch and German
               (``look_words.py``); a clause's look goes to the parts whose name, or whose assembly's name, holds a part
               word.
* ``model``  – what a language model would call: WRITTEN BY HAND by this study's worker (no API key in the session),
               one ``set_look(parts, material, colour)`` per clause, picking parts by reading their names and
               assemblies the way a person would (``STAND_IN`` below). It is an upper bound of a careful reader, not a
               measurement of a model – task A0 of study 0593 measures that.

"Right" = the same kind of surface (``CLASS_OF``) and, where a colour matters (paint, plastic), within ΔE*ab 10 of the
real colour (CIE76; ~2.3 is just noticeable side by side, 10 = "the same colour at a glance"). Counted per placed part
(48 bolts count 48) and per part name.

usage: ~/venv/bin/python bench_materials.py [--out results/materials.json]
"""
from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..")))

from fresing_render.core import colour_words, ral, rules as R   # noqa: E402

import look_words  # noqa: E402
import parts_lists as P  # noqa: E402

CLASS_OF = {}
for _c, _ids in {
    "paint": "paint_gloss paint_satin paint_matte powder_coat paint_marine cast_iron_painted hammertone wrinkle",
    "plastic": "plastic_matte plastic_gloss pom_black pom_white soft_touch",
    "rubber": "cable_black rubber_black rubber_grip belt_rubber hose_hydraulic hose_sleeve hose_braided foam felt fabric",
    "bright": "steel_ground steel_machined steel_turned honed faced spun knurl_diamond knurl_straight",
    "bare": "steel_plate steel_raw shot_blasted",
    "stainless": "stainless_brushed stainless_polished",
    "galv": "galvanized spangle",
    "zinc": "zinc_plated zinc_yellow zinc_flake nickel_plated",
    "black": "black_oxide",
    "chrome": "chrome chrome_rod",
    "aluminium": "aluminium_machined aluminium_profile aluminium_anodized aluminium_sawn zinc_diecast",
    "clear": "glass_clear polycarbonate_clear acrylic_frosted pu_tube_clear glass_tinted",
    "wood": "wood",
}.items():
    for _i in _ids.split():
        CLASS_OF[_i] = _c
COLOURED = ("paint", "plastic")
DE_OK = 10.0


def hex_of(colour: str) -> str:
    """'RAL 7035' / '#13447C' / '' -> '#RRGGBB' or ''."""
    if not colour:
        return ""
    hit = ral.parse_colour(colour)
    return ral.rgb_to_hex(hit[1]) if hit else ""


def right(look: tuple[str, str], truth_cls: str, truth_hex: str) -> bool:
    mat, colour = look
    if CLASS_OF.get(mat, mat) != truth_cls:
        return False
    if truth_cls in COLOURED:
        h = hex_of(colour)
        return bool(h) and colour_words.delta_e(h, truth_hex) <= DE_OK
    return True


def app_sort(rows, with_step: bool):
    """The app's own sort: the group each part lands in and the look that group starts with."""
    facts = [R.facts_for(name, path=f"MACHINE.ASM/{asm}/{name}", assembly=asm,
                         color=(col if with_step else ""), cad_material=(mat if with_step else ""))
             for name, asm, _n, col, mat, _c, _t in rows]
    groups, _counts, _un = R.classify(facts, R.default_rules())
    return groups, [R.default_material_for_group(g) for g in groups]


# ---------------------------------------------------------------- the stand-in for a model's calls (written by hand)
# One entry per clause of the user's words: (part names it would pick, material id, colour). Parts are picked by
# reading names AND assemblies as a person would (Dutch / German included, "Part47" inside SKID-FRAME.ASM is frame,
# the oil tank is not named by the user so it is left alone, fasteners are never "the frame").
STAND_IN = {
    "skid": [
        (["SKID BASE FRAME", "HEA200 L=4000", "HEA200 L=2400", "UNP120 crossmember", "Lifting lug 20t",
          "Gusset plate 10mm", "Onderstel balk", "Rahmen Quertraeger", "Part47", "Forklift pocket"],
         "paint_satin", "RAL 5010"),
        (["GRATING 30x3 MW34x38", "Roosterplaat 1000x800", "Kickplate 100x4", "Grating clip",
          "Platform stringer UNP140"], "galvanized", ""),
        (["HANDRAIL POST", "Handrail tube D42.4", "Knee rail D33.7", "Leuning hoek", "Toe board", "Self-closing gate"],
         "paint_satin", "RAL 1003"),
        (["COVER MOTOR", "Afdekkap pomp", "Abdeckblech links", "Abdeckblech rechts", "Inspection hatch",
          "Cover plate 2mm RVS"], "stainless_brushed", ""),
        (['HOSE 1/2" 2SN L=1200', "Hydraulic hose DN16", "Slang retour", "Schlauchleitung"], "hose_hydraulic", "RAL 9005"),
    ],
    "router": [
        (["MACHINE BED WELDMENT", "Bed side member", "Stand leg", "Cover sheet front", "Afdekplaat achter",
          "Control box"], "paint_satin", "RAL 7035"),
        (["GANTRY BEAM", "Gantry side plate L", "Gantry side plate R", "Portal Traverse"], "paint_satin", "RAL 5015"),
        (["Profile 45x90 L=1500", "Profiel 45x45 L=800", "Nutenprofil 40x80", "T-SLOT TABLE 1500x1000"],
         "aluminium_anodized", ""),
        (["Faltenbalg X", "Bellows Y"], "rubber_black", ""),
        (["Energy chain 25x38", "Kabelrups"], "plastic_matte", "RAL 9005"),
        (["Window PC 4mm"], "polycarbonate_clear", ""),
    ],
}
# the helper's one question afterwards ("I guessed these – right?", the groups it did not touch listed with their
# looks) and the user's one-line answer; the calls for it again written by hand
ANSWER = {
    "skid": ("the ramp plate is galvanised too, gauges stainless, cable glands black, the nameplate aluminium",
             [(["Ramp plate"], "galvanized", ""), (["Pressure gauge D63"], "stainless_brushed", ""),
              (["Cable gland M25"], "plastic_matte", "RAL 9005"), (["Nameplate"], "aluminium_machined", "")]),
    "router": ("servo motors and gearboxes black, the spindle stainless, the rack bright steel",
               [(["SERVO MOTOR 750W", "Planetary gearbox i=10"], "paint_satin", "RAL 9005"),
                (["SPINDLE 2.2kW ER20"], "stainless_brushed", ""), (["Rack m2 L=1000"], "steel_ground", "")]),
}
# what the stand-in would then ASK about – the parts still in a group the sort guessed ("Unsorted" or a part-type
# group whose look is a default), listed to the user as one question with the guess shown
ASK_AFTER = True


def score(rows, looks):
    placed = sum(r[2] for r in rows)
    ok_placed = sum(r[2] for r, lk in zip(rows, looks) if right(lk, r[5], r[6]))
    ok_names = sum(1 for r, lk in zip(rows, looks) if right(lk, r[5], r[6]))
    return {"placed_right": ok_placed, "placed": placed, "names_right": ok_names, "names": len(rows),
            "placed_pct": round(100.0 * ok_placed / placed), "names_pct": round(100.0 * ok_names / len(rows))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "..", "results", "materials.json"))
    a = ap.parse_args()
    out = {}
    for key, (rows, words) in P.MACHINES.items():
        res = {"words": words, "stages": {}, "parts": []}
        g1, l1 = app_sort(rows, with_step=False)
        g2, l2 = app_sort(rows, with_step=True)
        # + words, rules in the app: the clauses' looks over the STEP-sorted looks
        parsed = look_words.parse(words)
        l3 = list(l2)
        hits = look_words.apply(parsed, [(r[0], r[1]) for r in rows], g2)
        for i, look in hits.items():
            l3[i] = look_words.merge(look, l2[i])
        # + words, the model's calls written by hand
        l4 = list(l2)
        by_name = {r[0]: i for i, r in enumerate(rows)}
        for names, mat, col in STAND_IN[key]:
            for n in names:
                l4[by_name[n]] = (mat, col)
        l5 = list(l4)
        for names, mat, col in ANSWER[key][1]:
            for n in names:
                l5[by_name[n]] = (mat, col)
        res["answer"] = ANSWER[key][0]
        for st, looks in (("names only", l1), ("+ STEP paint", l2), ("+ words, rules in the app", l3),
                          ("+ words, model (stand-in by hand)", l4),
                          ("+ one answer to its question (stand-in)", l5)):
            res["stages"][st] = score(rows, looks)
        res["clauses"] = [{"clause": c["text"], "look": [c["material"], c["colour"]], "part_words": c["subjects"]}
                          for c in parsed]
        for i, r in enumerate(rows):
            res["parts"].append({"name": r[0], "asm": r[1], "n": r[2], "truth": [r[5], r[6]],
                                 "names_only": [g1[i], *l1[i], right(l1[i], r[5], r[6])],
                                 "step": [g2[i], *l2[i], right(l2[i], r[5], r[6])],
                                 "rules": [*l3[i], right(l3[i], r[5], r[6])],
                                 "model": [*l4[i], right(l4[i], r[5], r[6])],
                                 "answer": [*l5[i], right(l5[i], r[5], r[6])]})
        # what is still wrong after the stand-in: the question the helper would ask
        res["left_after_model"] = [p["name"] for p in res["parts"] if not p["model"][2]]
        res["left_after_answer"] = [p["name"] for p in res["parts"] if not p["answer"][2]]
        out[key] = res
        print(f"== {key}: {len(rows)} names, {sum(r[2] for r in rows)} placed parts")
        for st, sc in res["stages"].items():
            print(f"  {st:36s} {sc['placed_right']:4d}/{sc['placed']} placed ({sc['placed_pct']}%)  "
                  f"{sc['names_right']:3d}/{sc['names']} names ({sc['names_pct']}%)")
        print("  left wrong after the model:", ", ".join(res["left_after_model"]))
        print("  left wrong after the answer:", ", ".join(res["left_after_answer"]))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
