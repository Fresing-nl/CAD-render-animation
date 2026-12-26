# 0827 – where the sizes come from, and how each was read

"Read" = the page or file itself was opened in this session. "Search" = seen only in a search result's text. "Memory" = not
checked; the build task reads it first. The standards themselves (ISO, EN) are paid documents and were not opened.

## In the prototype

| Numbers | Source | How | Result |
| --- | --- | --- | --- |
| Bolt heads and nuts M8 – M36 (width across flats, head height) | ISO 4017 / 4032 tables in the FreeCAD Fasteners workbench (`shaise/FreeCAD_FastenersWB`, `FsData/iso4017head.csv`, `iso4032def.csv`) | read | M8, 10, 12, 16, 20, 24, 30, 36 agree. M27 and M33 are not in what was read: memory. The prototype draws nuts with the **head** height (M20: 12.5; a real ISO 4032 nut is 18.0): the build uses the nut's own height |
| Flanges PN 16: outside Ø, bolt circle, hole, number of holes, DN 50 – 500 | `oddtopus/dodo`, `tablez/Flange_DIN-PN16.csv` | read | 10 of 11 sizes agree. DN 65: that table says 4 holes, the prototype has 8 (I recall both being in use): settle at EN 1092-1 |
| Weld-neck flange (type 11): thickness, height, neck, raised face | makers' tables of EN 1092-1 (Zickwolff, Wermac …) | search | the whole DN 200 row agrees (340 / 295 / 22 / 12 / 24 / 62 / 235 / 268). Other sizes: memory |
| Pipe outside Ø, DN 50 – 500 | engineeringtoolbox.com, "Nominal Pipe Size", column ISO 6708 | read | all 11 sizes agree. The US sizes differ at DN 65 (73.0) and DN 125 (141.3): the build keeps them apart |
| Pipe wall (EN series) | – (no EN wall table found on engineeringtoolbox.com) | memory | DN 100 = 3.6 and DN 200 = 6.3 seen in search results |
| Bends, radius 1.5 x DN | makers' tables of EN 10253-2, type 3D | search | DN 50 = 76, DN 100 = 152, DN 200 = 305 agree. One old extract shows 203 for DN 200 (another type) |
| Handrail: 1100 high, gap ≤ 500, toe plate ≥ 100, posts about 1500 apart | excerpts of EN ISO 14122-3 | search | agree. 1500 is a preference in the 2001 text; the 2016 text was not seen |
| The US handrail rule: top rail 42 in ± 3 in (1070 ± 80 mm), midrail halfway, toe board ≥ 3.5 in (90 mm) | 29 CFR 1910.29, law.cornell.edu | read | 1100 mm fits both rules |
| Gear modules | Wikipedia "Gear" (its list of preferred modules, with its own reference) | read | agree from 1 to 50 |
| Gear tooth form 20°, head 1 x module, foot 1.25 x module | ISO 53 | memory | proved by the shape: no overlap over a whole tooth (RESULTS.md) |
| Fewest teeth without cutting under the tooth: 17 at 20° | khkgears.net, "Involute Gear Profile", 3.5 | read | explains the 0.1 mm overlap of the 12-tooth gear; the same page explains the shift that cures it |
| Tyre code: width / height in % R rim in inches | Wikipedia "Tire code" | read | agree |

## For the build tasks (one source per table; read before the set is built)

| Set | Table wanted | Where to look |
| --- | --- | --- |
| Fasteners | ISO 4014 / 4017, 4032, 7089, 4762, 7380, 10642 | the Fasteners workbench tables above (LGPL: numbers only, no code), checked with one maker's table |
| Beams | EN 10365 (IPE, HEA, HEB, UPN), EN 10056 (angles), EN 10210 / 10219 (tubes) | a steel maker's table (ArcelorMittal's site was refused in this session) |
| Pipes | EN 1092-1 (PN 10, 16, 40), EN 10220, EN 10253-2, ASME B16.5 | Zickwolff, Wermac (not opened in this session); ASME: engineeringtoolbox.com |
| Access | EN ISO 14122-2, -3, -4 (ladders with cage) | the app's own `core/workshop_mezz.py` names its source; else a maker's excerpt |
| Drives | IEC 60072-1 (motor sizes), ISO 15 (bearings), ISO 606 (chains), ISO 4184 (V-belts), ISO 6020-2 (cylinders) | bearings: `gumyr/cq_warehouse` `single_row_deep_groove_ball_bearing_parameters.csv` (read: bore, outside, width per size). Others: a maker's table |
| Castors, wheels | wheel Ø x width x total height x plate | a castor maker. Two Ø 125 castors read at tente.com: 37 wide, 155 high, plate 105 x 80 · 50 wide, 164 high, plate 137 x 105. So there is no one table: Ø gives a light and a heavy row |
| Cabinets, lamps, buttons | 600 / 800 / 1000 x 2000 x 400 – 600 · Ø 40 – 70 · Ø 22 (IEC 60947-5-1) | makers' tables |
| Ship and quay | ISO 13795 (welded bollards), cleats | a maker's table |

## What users expect (looked at only to learn, nothing taken)

`oddtopus/dodo` (pipes along a drawn line, flange by DN), the FreeCAD Fasteners workbench (click a hole, the bolt takes its size),
`looooo/freecad.gears` (module + teeth), `gumyr/cq_warehouse` (bearings, chains, threads by their size name). All four ask for the
size **by its name** and work out the rest, as proposed here.

## Read for task 0859a (23 Dec 2026)

Everything in the five kinds on `main` was read, nothing is from memory; each file in `fresing_render/core/parts/` names its source.

| Numbers | Source | Checked against |
| --- | --- | --- |
| HEA, HEB, HEM, IPE, UPE: height, width, web, flange, root radius | PyPI `structuralcodes` 0.8.0 (Apache-2.0) | FreeCAD `Mod/BIM/Presets/profiles.csv`; the weight per metre of nine sections within 1 % |
| Bolt heads (ISO 4014 / 4017), nuts (4032), washers (7089) | `shaise/FreeCAD_FastenersWB`, `FsData` | the study's eight sizes. A nut has its own height now |
| Bolt lengths; keyways up to a 50 mm shaft (DIN 6885) | PyPI `bd_warehouse` 0.4.0, `nominal_screw_lengths.csv`, `shaft_key_parameters.csv` | – (keyways above 50 mm: worked out) |
| Bolt holes (ISO 273 medium) | FreeCAD `PartDesign/App/FeatureHole.cpp` | – |
| Welding-neck flanges PN 16, DN 15 – 600, raised face, pipe wall | `oddtopus/dodo` commit 91b6ee4, `Flange_PN16-WN.csv`, `-RF.csv` | the study's rows. DN 350 says 335.6 there: a slip for 355.6 (engineeringtoolbox.com), put right. Raised face DN 200: 269 there, 268 at makers |
| Bends, radius 1.5 x size | the same, `Elbow_DIN_1626_90.csv`, up to DN 300 | above DN 300: the same rule |
| Gear teeth: 1 / 1.25 / 0.38 x module, 20°, shift under 17 teeth, centre distance | khkgears.net, "Involute Gear Profile" and "Calculation of Gear Dimensions" 4.3 | its worked example to 0.001 mm |

**Doubted by the independent tester (from its own knowledge, not looked up):** raised faces of the flanges 1 – 5 mm (DN 15: 47, it knows
45; DN 250: 325 / 320; DN 600: 730 / 725), whole flange height at DN 450 – 600 (87 / 90 / 95, it knows 83 / 84 / 88), the bend of DN 15
(no row in the source: drawn 22 mm, it knows 28), M14 across flats (22 in the source for ISO 4014 and 4017 alike, it knows 21 for ISO).
0859c and 0859e hold these against a maker's table.
**M14 settled by 0859c (24 Dec 2026): 21 mm for ISO**, 22 is the old DIN size (`tasks/0859/c/SOURCES.md`).

**Settled by 0859e (24 Dec, `tasks/0859/e/SOURCES.md`):** the tester was right on the raised faces, the heights at DN 450 – 600 and the bend of DN 15; DN 65
keeps 8 holes; the pipe walls still have one source only.

**Still open for the sets:** DN 65 PN 16 (8 holes in this table, 4 also in use): EN 1092-1 decides (0859e). For 0859d: UPN and angles in
`structuralcodes` (`_upn.py` – its flange slope is disputed –, `_l.py`); tubes in PyPI `eurocodepy` (`rhs_`, `shs_`, `chs_profiles_euro.json`).
Refused in this session: wermac.org, steel-sections.com, de.wikipedia.org, engineersedge.com, roymech.org, amesweb.info.
