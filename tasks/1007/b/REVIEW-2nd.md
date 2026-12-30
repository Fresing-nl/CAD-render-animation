# 1007b – From the app to the printer’s plate

Second AI · GPT-6 · 29 Dec 2026 · main at `1ec7ab47c` · public plain examples only

**Verdict — faults.** For the week, choose 1 ∶ 75 (240 mm), use bought fasteners, and lay the pieces out again in two colours. Show the tilt, slide and running loop as separate plain demonstrations. **I would not promise one working print or 50 handlings from these files.**

## Findings, worst first

Paths starting with `core/` or `blender/` are under `fresing_render/`. The repeat settings and examples are below.

1. **The slicer crashed after writing G-code.** Open the 75 upper, tilt, slide or plain bar plate as laid out. PrusaSlicer 2.9.2 reported crossing paths on all four, left G-code and exited 139 on each single-thread repeat. The upper’s first skirt went to Y −7.142 mm, and even excluding skirt the extrusion edge reached −1.39. The boxes for Belts 1 and CRAWLER FRAME are 1.00 mm apart. While the bed centre is free, `core/print_pieces.py:916–918,968–970` drops the 3 mm spacing. `core/print_model.py:840–848` checks pieces separately. **Discard those slices.** Keeping the same shapes, orientations and slice settings, I started at (20, 20) mm and left 16 mm between boxes in rows. All four then exited 0 without conflicts. The exit fault is in the Linux slicer. The app supplies the tight layout.

2. **Printed in place separates the captive halves.** On the 75 tilts change only Pins to Printed in place. No file error. The PDF says to turn the joint once, then to glue piece 2 to 3 and 4 to 5. The first pair occupies Y 68.06–85.94 and 36.18–51.82 mm on the 3MF bed. Reunited mathematically, the cones clear by 0.181 through the tilt but hit within a 0.35 mm straight pull down or sideways. `core/print_model.py:689–708,732–739` combines the pieces then `core/print_pieces.py:1045–1058` separates disconnected shells again. **Use M2 and nuts. Do not glue the turning faces or force the cones together.**

3. **The wheel passes but its screw cannot seat.** Choose Turntable on both wheels at 60. The drive gets an M2 × 8 and nut. I find 0.195 mm clear through 360°. Put the Ø3.8 × 2 head from `core/print_joints.py:57` against the moving face, +1.37 to +3.37 mm along the axle from its origin. It overlaps **2.82 mm³ of fixed frame**. At +2.00 the overlap is 5.56 mm². The counterbore goes through the moving side alone at that end (lines 741–748). `core/print_model.py:408–422` checks neither head nor nut. **Use a bought axle with positive retention and matching wheels.**

4. **The slide fits after assembly but the straight way in is blocked.** With the screw out, move the 75 tip in from beyond full extension. At 1 mm beyond the end the two files overlap by 0.55 mm³, at 5 mm by 1.07. At 90 those volumes are 2.25 and 4.24. Both directions stop within 0.25 mm past travel. Neither side nor vertical entry cleared at start, middle or end. `core/print_joints.py:860–877` cuts the entry for the body before adding the rib. **For a separate slide use 60.** From the extended end it went straight in, with just 0.033 mm minimum clearance. Trial fit and dress that entry. Without the screw it slid straight out again.

5. **The sheet doubles the slot width and the head can lose all purchase.** At 75 the PDF says “Slot 6.8 mm wide”. That is the outside block. The slot is 3 + twice the gap (`core/print_joints.py:806–808,851–858`, `core/print_sheet.py:157–160`). At 101 positions per scale, intersect the Ø3.8 head footprint with the lips 0.01 mm into the seat. The combined bearing area at gap 0.20 is **0.456 mm²**, rising to 1.044 with 0.15 less side room and falling to 0.057 with 0.15 more. Remake at 75 with gap 0.40 and it measures **zero**. **Keep the slide at 0.20 and fit a wider retaining face. Never file to 6.8.**

6. **Adding the chain costs the slide as well.** Add a made chain to the two end wheels of the slide (`blender/chain_make.py:1213`). At 75 the preview lists no lost joint. Make includes the run as one fixed mesh, then refuses Travel at all three scales. At 75 the plate contains one rigid piece. `blender/print_model.py:113–144,242–265` checks flexible chains but passes this run through on body 0 while the end wheel is on body 1. **Leave this loop out before Make. Use a bought matched loop on fixed centres or provide take-up.**

7. **The scale suggested for the wheels still gives two fixed discs.** At 90 the sheet points to 75 for the drive and 60 for the idler. At 75 the drive has no room for cheeks. At 60 neither does. Auto turns an unlimited horizontal rotation into a ±45° hinge and the estimate checks size alone (`core/print_model.py:224–227,622–632`, `core/print_joints.py:515,633–642`). **Skip the larger reprint.** Even forcing Turntable only freed the drive at 60, with the clash in 3.

8. **A passing strip can still give a tight pin.** Follow `docs/guide/060-import.md:423–431` with 0.20 and M2. A 6 mm peg gets a 6.40 bore, a 2 mm screw gets 2.20. The disc slope is 1 in 1.7, giving about 0.244 normal clearance at that mark (`core/print_plate.py:41–69`, `core/print_joints.py:619–630,744–755`). On the 75 files I measured just 0.089–0.091 radial room around a Ø2 cylinder in the free hinge bores. **Try the real pin in the actual print orientation. Open only clearance bores.**

9. **The reported clearance precedes the final mesh.** At 75 the two hinges read 0.20 on paper but give 0.171 and 0.163 on the files. Both 60 tilts touch under the tight tolerance. The last reductions follow the check (`core/print_model.py:666–682,732–745`). **Allow margin and try a working pair before the long beds.**

10. **The hanging part reaches the table.** At 75 keep the first hinge level, tie the specified 11 mm between eyes and bend down. With the hanging piece upright under gravity, first table contact on a half-degree grid is −38°, and at −80° it would need 15 mm below the table. A rigid rotation of the hanging piece instead leaves 6.28 mm clear. `core/print_model.py:408–416,507–520` skips the thread’s own clearance and ground sweep. **Raise the first hinge before bending, or limit the demonstration. A tied thread holds one length.**

## Repeat the print

I followed `docs/guide/060-import.md:377–492` with Blender 5.2.3 in background mode. Draft STEP import, shown parts only, initial pose, File → Model for 3D printing, Own scales 60, 75 and 90. H2S 340 × 320 mm, 0.4 nozzle, automatic 0.8 wall, 2 mm small-part cutoff, omit hidden interiors, all intended joints ticked, The app picks, M2, Own gap 0.20, By colour group unless noted, no base. Give each run its own Name. I used the window’s preview and job collection, then the app’s print worker and writer. I read back the bed 3MF, piece STLs, PDF, gap strip and print list.

- **Upper** uses `test_print_crane.step` and its four example joints (`blender/print_model.py:633–659`). At 60 the full draft job did not finish in my 200 s limit. Hiding only HOOK and keeping the hanging block gave all four joints. I also ran the complete 60 example directly from `tests/print_jobs.py:99–101`, By sub-assembly, as a geometry control.
- **Tilts** use the separate bare pair in `tests/print_jobs.py:54–74` via STEP as in `tests/test_print_cables.py:111–118`, By sub-assembly. The 90 draft job also exceeded 200 s. It finished at gap 0.40. For the 0.20 comparison I used the same maker’s meshes through the worker at 90. The two time limits are test conditions.
- **Slide** shows only BOOM PLATES, HEAD WHEEL and TIP.ASM including NOSE WHEEL from `test_chains.step`. Give TIP.ASM a +X slide, limits 0 to 1.2 m. **Wheels** show only SPARE.ASM with unlimited rotations through the two centres along Y. **Bar** is the separate two-block control in `tests/test_print_joints.py:93–98`, original sizes at 75, scaled proportionally at 60 and 90.

### What the files do

I reversed each bed placement on the 3MF triangles and used independent FCL distances. Steps of 0.5° or about 0.1 mm, both ends included, with 13 side leans from −3° to +3° on each tilt. Other joints started in the shown pose. I also checked moving descendants against the rest and pushed beyond the stops. The tolerance model adds or subtracts 0.15 mm **once per gap**. Negative means interference. These clearances come from digital samples.

| Minimum mm, tight / nominal / loose | 60 | 75 | 90 |
|---|---:|---:|---:|
| Upper −150° to +150° | .050 / .200 / .350 | .050 / .200 / .350 | .050 / .200 / .350 |
| First hinge 0° to 65° | .021 / .171 / .321 | .021 / .171 / .321 | .018 / .168 / .318 |
| Second −80° to +10° | .025 / .175 / .325 | .013 / .163 / .313 | .026 / .176 / .326 |
| Each tilt −9° to +9° | **−.010** / .140 / .290 | .031 / .181 / .331 | .035 / .185 / .335 |
| Slide 20 / 16 / 13.33 mm | .050 / .200 / .350 | .050 / .200 / .350 | .050 / .200 / .350 |
| Drive, forced full turn | .045 / .195 / .345 before screw | fixed | fixed |
| Idler, Auto wheels, made loop | fixed | fixed | fixed |

- Both 60 pivots reach contact in 8 of 481 poses each, worst at −9° with −3° lean. Support the middle with at least 5 mm clear beneath the ends to show the full rock. Flat on the table, one end needs to go down as much as 4.53 mm at 60.
- The complete 60 control gave .200 / .196 / .197 mm nominal on the three turns. On the hanging parts the free downward sweeps of 66.67 / 53.33 / 44.44 mm clear the upper eyes by at least 10.13 / 7.47 / 5.69 mm, but run 22.50 / 25.33 / 21.11 mm through the table. The tie keeps the piece attached.
- At **75 with 0.40**, upper / first / second / both tilts gave .400 / .396 / .378 / .361 mm. After losing .15 the worst is still .211. Free screw bores had .188–.190 radial clearance, leaving about .038 tight. The price is extra motion. First collision beyond the limits at neutral lean was 2.25° each way on the upper and up to 6.25° on a hinge (0.25° steps). At 90 with 0.40 each tilt gave .387. The slide at 75 with 0.40 cleared by .400 but lost its retaining lip.
- Nuts or a sound tapped seat keep the moving parts on. The unthreaded Ø2 pin has 3.14 mm² across it, Ø1.75 filament 2.41. Neither cross-section proves the plastic around it will hold. The slide head is the small bearing surface.

## What reaches the nozzle

**Read-back.** Across 24 exports including the alternatives, 154 binary STLs had the expected length and agreed with the 3MF piece dimensions to within 0.0001 mm. All PDFs opened as text. Every file list had an empty error list. These checks miss the faults above.

**Slice comparison.** Debian PrusaSlicer 2.9.2, headless `--export-gcode --dont-arrange`, bed corners (0,0) to (340,320), height 340. PLA 1.75 mm at 1.24 g/cm³, 0.4 nozzle, Arachne, 0.42 nominal lines, 0.20 first layer then 0.16, three walls, four bottom and top layers, 15% gyroid throughout for comparison, bed-only support at 45°, 0.20 contact distance, default skirt and speeds. The conflicts also occurred at 0.20 layers with supports everywhere on the 75 upper and tilt. The times below are **diagnostic estimates** from G-code comments, including failed exports. Never run these files.

| Scale | Upper length · pieces / colours | Upper | Both tilts | Slide | Auto wheels | Slide with chain, rigid |
|---|---|---|---|---|---|---|
| 1 ∶ 60 | 300 mm · 20 / 7 | 15h52 · 132 g | 10h35 · 90 g | 28 min · 3.8 g | 14 min · 1.4 g | 78 min · 7.5 g |
| 1 ∶ 75 | 240 mm · 21 / 8 | 10h56 · 94 g | 6h51 · 52 g | 21 min · 2.8 g | 8 min · 0.9 g | 51 min · 5.0 g |
| 1 ∶ 90 | 200 mm · 18 / 7 | 6h41 · 51 g | 4h33 · 34 g | 17 min · 2.2 g | 4 min · 0.4 g | 29 min · 2.4 g |

Each entry was one model bed. The 60 upper keeps the block as above. The 90 tilts here use 0.40. The chain column replaces the slide column. The separate strip without supports took **66 min and 5.79 g** in the slicer, against about half an hour in the guide.

- **Closing gaps.** On layer one of the strip, radial distances to the external perimeter paths less their half widths gave about 0.145 / 0.285 / 0.426 / 0.566 / 0.704 mm across the five disc gaps. A 0.15 loss can already close the first. Print the coupon without a brim joining the discs. Try every hole and the actual screw too.
- **Thin walls and first contact.** Section the 75 upper at Z 0.10 then 0.28 and every 0.16. All 75 exhaust sections vanish inset by 0.42 mm. Two full nominal widths cannot fit. The preset targets 0.8 (`core/print_model.py:60–64`). Check variable-width paths, omit fragile trim or raise the minimum wall. The 77.4 mm plate group stands 46.45 high on just 4.22 mm² at Z 0.10. The rigid 74.1 mm chain starts on 1.38 mm². The bar control stands a 60 mm rail on a 45° edge just 0.20 wide there. `core/print_pieces.py:884–901` can restrict orientation to the eye axis with no minimum footprint. Turn onto a broad face where possible. Reject isolated starts.
- **Bridges.** The 75 upper has an 82.43 mm bridge line at Z 2.60. On the separate solid bed below I found a 79.89 mm line with about 77.43 mm clear of paths in the preceding 0.06–0.36 mm below, even allowing bridge support. At 90° bridge angle the longest bridge line on that bed fell to 23.30 mm. Check actual undersides and run a short span test. A slicer’s bridge label alone cannot tell how far plastic hangs in air.
- **Support and curl.** Even bed-only support puts 128 / 113 / 100 extrusion segments in the open slide head channel at 60 / 75 / 90. I found none in the narrow central slot there. Clear the channel from the open face before assembly, block support inside bearings and check both ends with a pin. No inaccessible support proved. Keep the 103.5 mm arm, 114.7 mm beam and 52.8 × 14.3 × 0.85 trim flat, away from drafts. Add corner tabs if ends lift. Adhesion, sag and warping need a printer.

## What I would buy and print

Starting dimensions in mm. Measure the actual drill, hardware and test bores. Keep all screws and nuts captive during handling.

| Job | Choice for a trial |
|---|---|
| Turn and two hinges at 75 | Own gap 0.40. One M2 × 8 into the turn’s Ø1.70 pilot, Ø2.40 free side. Two M2 × 16 with nuts for the hinges, Ø2.40 through. Adjust once so the arms hold. Avoid repeatedly cutting a plastic thread. |
| Two tilts at 75 | Two M2 × 16 with nuts, Ø2.40 cheeks, flared tongue about Ø2.80 at its waist at 0.40. Leave them free. Secure the nut away from moving surfaces. |
| Separate slide at 60 | Own gap 0.20. M2 × 8, Ø1.70 pilot. Try a low Ø4 head with a thin Ø4.2 outside, Ø2.2 inside washer. Stay within the 4.6 wide × 2.2 deep head channel. Ø4.2 gives 1.34 mm² nominal bearing, only 0.67 loose. Fit before gluing. If it pulls through or binds, use a small bought captive slide with 20 mm stroke. |
| Rolling pair and running loop | Ø2 smooth steel axle with end clips or collars, start with Ø2.4 free holes and test for wobble. Buy matching wheels and chain together. For example, 3 mm pitch, two equal 10-tooth sprockets and 50 pitches give about 60 mm centres on a fixed test stand. Verify stock, bore, pitch and tension adjustment before ordering. |
| Hanging piece and removable trim | Ø0.5 thread through Ø1.1 eyes, knot both ends. Use magnets only for optional trim, mechanically captive, away from bearings. A Ø3 × 2 disc could start in a Ø3.2 × 2.1 recess on a thick pad. No such pocket is supplied. |

**Two-colour trial.** Reassign yellow (#F2B20D) to light and everything else to dark. For the 60 slide use light for Travel and dark for the fixed piece. Import as individual objects. Start rows at (25,25), leave 16 mm between boxes and keep all paths out of the reserved rear area. Use single-colour beds to avoid purge changes. Use the actual printer’s PLA profile, clean level bed, dry filament, 0.20 then 0.16 layers, 0.42 nominal lines, four walls, four top and bottom, 3 mm outer brim clear of slots, 15% gyroid. Use solid rectilinear for the arms, eyes, upper frame and hanging piece. Allow supports under bridges from the bed and inspect each channel before printing.

I re-sliced these as **nine beds plus the strip**. Four upper beds (light and dark, each split into normal and solid), three tilt beds (light, light solid eyes, dark), two slide beds. The upper and tilts used gap 0.40, the slide 0.20. With 90° bridging on the light solid upper bed, all exited 0 without path conflicts. Extrusions including skirts were within X 12–310 and Y 13–150. Upper 12h21 / 113 g, tilts 7h08 / 56 g, slide 31 min / 4 g. **Including the strip, about 21h07 and 178 g.** Allow at least 250 g plus spare filament for retries. This covers separate examples, excluding purchased parts and any custom mounts. Use the machine’s own start code and keep-outs. Re-slice after changing orientation or support.

## One printer, seven days

1. **Day 1** — Get hardware locally, slice the strip, print it and one joint, check the actual pin and channel. Confirm the bought loop and wheels run by hand.
2. **Day 2** — Print the slide and both tilts first. Dry-fit from the extended end. Test the stops and retainers before gluing any fixed pieces.
3. **Day 3** — Print upper frame, solid arms and hanging parts. Inspect bridge undersides and holes. Replace weak details while the printer is free.
4. **Day 4** — Finish the other colour, fit fasteners and thread, mount the separate loop, glue fixed parts only. Allow the adhesive’s full cure time.
5. **Day 5** — On a table cycle each motion and hand-off 50 times. Check after 1, 10, 25 and 50 for whitening, cracks, backed-out nuts, binding, droop, slipping chain and loose small parts. Stop at the first fault. Only show motions that pass.
6. **Days 6 and 7** — Both spare for reprints, curing and repeating the handling check.

## Limits

Local Linux only. No physical printer, Windows UI, material fatigue test or sourcing check. A fitted nut resists pull-out in principle. I cannot certify friction, glue strength, a captive fit under load or 50 cycles. I did not prove that every possible angled assembly path is blocked. The checks cover individual travels with the others as shown, not every combination. A single integrated model and a printable running chain were not produced by these examples. No private inputs, code changes or GitHub test run.

The brief specifies GPT-6.3 Astra · High. The session identifies GPT-6 and does not expose a more precise picker label or effort. High effort is appropriate for the geometry and independent slicing.

## Ten fixes in order

| # | Change | Files under fresing_render | Size |
|---|---|---|---|
| 1 | Preserve bed spacing and allow for skirt, brim, supports and excluded zones | core/print_pieces.py, core/print_model.py | S |
| 2 | Keep captive shells together through cleanup, layout, validation and instructions | core/print_model.py, core/print_pieces.py, core/print_files.py | M |
| 3 | Check screw, nut, driver access and insertion path against all finished parts | core/print_joints.py, core/print_model.py | M |
| 4 | Test insertion with the rib present, size the head and lips together, print the true slot width | core/print_joints.py, core/print_sheet.py | M |
| 5 | Flag made loops spanning moving wheels before Make and offer omission | blender/print_model.py, blender/chain_make.py | M |
| 6 | Check a full wheel turn before recommending a scale | core/print_model.py, core/print_joints.py | M |
| 7 | Calibrate actual screw bores and slide lips separately from moving gaps | core/print_plate.py, core/print_joints.py, blender/ops_print_model.py | M |
| 8 | Repeat clearance, stop and tabletop checks on exported triangles with tolerance and gravity | core/print_model.py, core/print_files.py | L |
| 9 | Flag weak footprints, single paths, long bridges and supports in moving channels | core/print_pieces.py, core/print_solid.py, core/print_sheet.py | L |
| 10 | Map to two spools, group solid pieces and label the beds and shopping list accordingly | blender/ops_print_model.py, core/print_model.py, core/print_sheet.py | M |
