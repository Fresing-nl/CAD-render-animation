# How the 22 t excavator was made (task 0908b, for 0908c, d, e)

Read `tasks/0891/MACHINE-WAY.md` first (how a machine is taken for a real one), `tasks/0891/MACHINE-API.md` (how a piece gets into the frame), `tasks/0908/JOINTS-API.md` (legs, slopes). This page = what an excavator adds.

**Where it is.** `machine_kinds/excavator.py` = the kind and its table of size classes (`SIZES`: every number read off a data sheet). `machine_parts/excavator_house.py` (upper part, counterweight, engine side), `excavator_cab.py`,
`excavator_tracks.py`, `cylinders.py`, `digger_arms.py` (boom, stick, links, pipes, hoses), `excavator_bucket.py`. The tools for drawing: `core/vehicles/excavator_kit.py` (`X`).

**Another size** = one more `Klass` in `SIZES` + a look at its own sheet. All shapes are drawn from the numbers `k` / `s` (1 = the 22 t), never stretched. Under 8 t and over 50 t the parts are *other* parts: own cab, own covers, own bucket.

1. **Skin that must shine evenly: `X.pressed(name, mat, corners, radii, frame, w0, w1, r)`** – an outline with round corners, both rims round, its shine worked out from the true curve. A cut in it: `X.cushion` − solids, then `X.true(piece, curve)`.
   Counterweight, hood, cab roof, doors and covers are made so. `K.cast` waves on large even faces: only for castings that are small or lumpy.
2. **Stay under every piece's budget** (`machine_frame.BUDGET`, Close-up, Normal, Traffic). A piece over it is thinned by itself, and thinning spoils flat faces: dents in the reflection. Spend with `pick(close, near, light)`, `few(…)` = Close-up only.
   Where they go: `python tools/excavator_sheet.py` shows it, `tests/test_excavator_22.py` holds it. Repeated things (links, shoes, grip plates, screws) eat most: `X.screw` = 24 triangles.
3. **Arm:** `X.box` (two side plates between two flange plates that reach over, welds in the corners), `X.boss`, `X.pin` (head, grease point, keeper plate with two screws), `X.shim`, `X.ear`, `X.seam`. A pin's place is one number in the rig; everything
   round it is drawn from there.
4. **Pipes and hoses:** `X.tube` shines round with few sides. A pipe ends in a block or a nut, a hose begins in the same place (`lines` in `digger_arms.py`), so nothing ends in the air. A hose is made anew for each pose: look at both ends of the travel.
5. **What must not touch:** `tests/machine_hits.py`; `Rig.feels` = points of a tool that may not get into the machine (a pose where they do is refused with a sentence); `hanger(…)` in `digger_tools.py` = a hanging tool's end stop.
6. **Look:** `tools/excavator_sheet.py --shots corner,side,rear,links,foot,tracks,cab,reach,lorry --out <folder>` (`--stripes`, `--grey`, `--level near`, `--cam "from to lens .7"` = any place), beside the photo from the same place.
   Then `tools/smooth_check.py machine_excavator --level close` and `near`. **The page:** `tools/excavator_page.py tasks/0908_page/b`.
7. **Go close.** Every fault still there after round two was invisible from the corner picture: a hose ending 10 cm beside the boom, a cover the hoses swing through with the boom fully up, pipes with five flat sides.
8. **Close-up, 0.5 – 5 m** (round 2): `X.fillet` / `round_weld` / `ring_weld` = a bead between two pieces (looks "weld", "blackweld", "greyweld"); `cover_plate`, `plate_sign`, `nipple`, `grease_block`, `thin_line`, `sleeve` (hose guard), `X.put(pieces, place, facing, up)`. All in `few(…)` or `if X.K.close()`: Normal does not grow.
9. **Wear is numbers** (`core/vehicles/wear.py`, `blender/machine_wear.py`, names of `tasks/0921/WEAR-API.md`). The shape only says *where*: "bodywear" = painted steel that digs, "ironwear" = bare steel that digs. Pictures: `--wear new|nearly|used|worn`.
10. **Another arm on the same stick:** aim at `STICK_EAR` and `CURL_RAM`, never at own numbers; a wide stick narrows by itself.
11. **The skin of the upper part is one body** (round 3): doors, covers, tank and tool box stand in one plane from the counterweight to the front, `GAP` = 7 mm between them, edges 7 – 10 mm (`plate_box`), one lower edge (`LOW`), one line on top with clear steps;
    rubber deep in the gaps. Round, thick cushions with gaps of centimetres look like four boxes. A step is a step: grip plate, open side, brackets.
12. **Rails, steps, brackets:** `rail(points, feet=[(place, up, long side)])`: the foot's plate lies on a flat place, the rail ends in it. `tests/test_machine_fittings.py` looks at every machine: touches what holds it (2 mm), goes through nothing (5 mm).
13. **Nothing that breaks hangs low:** `tests/test_walker_underneath.py`: cylinders and hoses of a leg stay over the leg's own underside, on the flat and on slopes up to 45°. Hoses over a pin start at a turning joint on that pin.
14. **What differs on real ones is a `Field`** of its module (`body_handrails` = handrails on the deck: both, right, none). Next to come for 0908c, d: counterweight, exhaust, lamps, camera, tank steps.

**Open:** the hammer's chisel can be folded into the boom (stick below −147°, tool below −85°): the frame checks a tool against the machine, not against its own arm (`machine_space.py`, 0908a's file).
