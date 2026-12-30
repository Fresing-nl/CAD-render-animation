# Where the sizes of task 0859c come from (all read 24 Dec 2026, numbers only)

The standards themselves are paid documents and were not opened. "Workbench" = the FreeCAD Fasteners workbench
(`shaise/FreeCAD_FastenersWB`, `FsData`, LGPL), "bd" = the PyPI package `bd_warehouse` 0.4.0 (Apache-2.0).

| Numbers | Source | Held against |
| --- | --- | --- |
| Hexagon heads and nuts (ISO 4014, 4017, 4032) | workbench (task 0859a) | bd: the same but **M14** (below). M3 and M4: bd |
| Lengths sold, ISO 4017 and 4014, per thread | bd `hex_head_parameters.csv` | – (slips below) |
| Socket head cap screws ISO 4762 | workbench `iso4762def.csv` | bd |
| Countersunk screws ISO 10642 | head: bd; sharp cone, key and its depth: workbench `iso10642def.csv` | each other |
| Lock nuts ISO 7040 | workbench `iso7040def.csv` | – |
| Washers ISO 7089, large ISO 7093 | workbench; the sizes in brackets (M14, 18, 22, 27, 33, 39, 45, 52, 60): bd `chamfered_washer`, `plain_washer` | each other |
| Studs DIN 939: how deep they go in | westfieldfasteners.co.uk, `Stud-1.25d-M.pdf` | – |
| Eye bolts DIN 444 form B: hole, eye, width, thread length | westfieldfasteners.co.uk, `ScrewBolt-Swing-M.pdf` | elesa.com `DIN 444-NI.pdf`, M5 – M20: the same |
| Levelling feet | elesa.com `LMP..pdf` (5/2021), steel plate and stem: plate, stem, flats, key, lengths | – (one maker's own table) |
| Bolt holes M3, M4 | bd `clearance_hole_sizes.csv`, normal | – |

## Where the sources differ, and what was taken

- **M14 across flats: 21 mm.** The doubt of 0859a's tester was right. bd says 21 for ISO 4014, 4017 and 4032, and the workbench itself has 21 in its
  ISO 7040, 10511 and 7719 rows; its ISO 4014 / 4017 / 4032 rows hold 22, the old DIN size. A project's M14 bolt of the first kind is drawn anew when
  "take the new one" is used (its version is 2). Flanges and wheels ask the old table and are unchanged (none of theirs is M14 in the PN 16 table).
- **Countersunk heads from M10:** bd 20 / 24 / 27 / 30 / 36; the workbench's 20.5 / 25 / 28.4 / 31 / 38 looks like the sink in the part, not the head.
- **Lengths that are slips:** socket M20 "16 – 100" (shorter than its neighbours): 30 – 200 · ISO 4017 M27 longest 100: 200, M42 shortest 70: 80 ·
  ISO 4014 M48 shortest 190 is no length that exists: 180. All four worked out from the neighbours.
- **Washer holes M42, M48:** workbench 45 / 52 kept (bd 43 / 50). Thickness: the nominal one, where bd gives the largest.
- **Hole for M14:** 15.5 (ISO 273 as in FreeCAD) kept; bd's list says 16.
- **Eye holes from M24 / M27 up:** DIN 444 has two; the smaller one is drawn.

## Drawn by us, no table

The collar of a lock nut · chamfers of heads and nuts · the groove where a thread ends · lengths of studs (the usual series) · which lengths of eye bolts exist per
thread (the series from 20 to 300 mm, never shorter than half the eye + 1.5 d; Elesa stocks 50, 75, 100, 130, 160) · the neck of a levelling foot's plate ·
two turns of thread past every nut · one thickness of the bolt into a tapped hole · DIN 939 beyond M4 – M52: 1.25 d.

## The eye bolt is no lifting eye

"Eye bolt for machines" is read as **DIN 444 form B**: the flat eye a pin goes through (swing bolts of lids, doors, clamps). DIN 580 is lifting gear
(task 0825a); someone who types it here is told so.
