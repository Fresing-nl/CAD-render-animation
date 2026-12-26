# Where the sizes of task 0859e come from (24 Dec 2026, numbers only)

**read** = the table itself was opened; **search** = seen in the text of a web search result (the makers' own sites – Wermac, Muepro, Oventrop … –
are blocked for this machine); **ours** = no source found, drawn by us (also said in the head of each file).

| Numbers | Source | How |
| --- | --- | --- |
| Flanges EN 1092-1:2018 PN 16, types 01, 02, 05, 11: outside Ø, bolt circle, hole, thickness, raised face, height; blind and loose thickness | `xhwang070-lang/stainless-flange-fitting-standards-cad` commit 1e38285 (CC BY 4.0, Huabo Pipe Industry), table 13 | read |
| Number of holes | `oddtopus/dodo` commit 91b6ee4 | read; the first table has no such column |
| Bends, tees, caps EN 10253-4:2025 (A.9, A.12) | the same CC BY 4.0 tables; equal tees and reducers' lengths also in `EdgarJRobles/quetzal` commit f875515 | read, two sources agree |
| Pipe walls | dodo, as before | read, **one source only** |
| Gasket EN 1514-1 IBC | rows DN 50, 100, 200, 300; the rest by the rule they follow (pipe Ø; bolt circle less hole) | search |
| Clamp DIN 3567 A | ten rows of Muepro | search |
| U-bolt DIN 3570 | dodo, `Clamp_DIN-UBolt.csv`; DN 15, 450, 600 worked out | read |
| Face to face EN 558 series 14, 20, 27 | gtm-pv.com, duerholdt.de | search |
| Gate valve: height from DN 50 | Oventrop | search |
| Hand wheel, ball valve's height and lever from DN 50 | quetzal, `Valve_Gate_150lbRF`, `Ball_Floating_150lbRF` (American valves, close to ours) | read |
| Butterfly: Ø of body and disc | dodo and quetzal | read |
| Butterfly: heights at DN 80, 100, 150, 200 | armature.si | search |

**Ours:** a tee's thicker shoulder, a cap's curve, a loose flange's bore and its collar's thickness, everything of a support but its clamp, bonnets, walls
and balls of valves, valves' heights and wheels below DN 50, the butterfly's gearbox (40 : 1).

## What 0859a's independent tester doubted

| Doubt | Outcome |
| --- | --- |
| Raised faces 1 – 5 mm off | **the tester was right**: 45, 58, 68, 78, 88, 102, 122, 138, 158, 188, 212, 268, 320, 378, 438, 490, 550, 610, 725 |
| Height at DN 450 – 600 | **right**: 83, 84, 88 (was 87, 90, 95) |
| Bend of DN 15 | **right**: 28 mm |
| (found on the way) thickness at DN 450 – 600 | 34, 36, 40; and real bend radii above DN 300 |
| DN 65: 4 or 8 holes | 8 stays (dodo); 4 are in use too; the table read has no count |
| Pipe walls | **still open**: no second table of EN walls could be opened |

Before someone orders a part by these numbers they should be held against a maker's sheet; for a picture or a clash check they are right.
