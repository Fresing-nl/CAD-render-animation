# Review of task 0954 – 28 and 29 December (second AI, GPT-6, 29 Dec 2026)

## In short

**Verdict — faults. Follow-up needed.** Changing one door on two trucks can replace the second truck’s whole layout. Random can drop a locked door.
On a 1 t spool the gear list shows a master link at **125%** while the same sheet’s C4 check is **43% green**.
All 80 part names match. Three examples trigger shortcuts, and the lesson accepts bolts too large for their holes and a pipe placed with one click.
**Part c stopped.** Neither 0852m nor 0842c was on `main` when I reached it.
Checked parts a and b on main at `870577f4a` with Blender 5.2.3 as a Python module on Linux. Source paths start in `fresing_render/`.

## Faults

1. **Change several replaces untouched fittings (a).** In `tests/test_body_places.py` take two 3.80 m town boxes. Give A a left door at 0.50 m and B a roof hatch and a right lamp. In `Page` for A and B change only the door’s Open to 60%. `for_vehicle(B)` returned just A’s left door, open 60%. Both of B’s fittings went without a word. `core/vehicles/page.py:175,189–198,239–244` records the whole list as edited. `blender/ops_vehicles.py:248` applies it. The guide promises only what was chosen changes (`140-props.md:153`).
2. **Random drops a locked door (a).** Use the 6.20 m town box with a left door at 4.80 m, open 60%. Lock Design, Body and Doors and windows, keeping the group lock. `Page.random(1)` gave a 5.30 m town box, no door and no message. `core/vehicles/page.py:125–130,233–237` ignores a failed lock and clears the explanation. The user can confirm this as a Change.
3. **A mixed lift can pass C4 with an overloaded master link (b · 0656b).** Repeat `tests/test_lifting_mixed_app.py:380–386` on the 1 t spool without the beam. Stop after Put on, Take off, set the card’s master link WLL to 0.80 t with `gear_nodes.set_graph`, then Put on, Hook to here and Hang. The window flagged the 0.80 t limit. The sheet’s gear list gave **125%** on the link. Both live C4 and `lifting_plan.sheet_rows` gave **43% green** on sling A. The hang was current. `blender/lifting_rig.py:1125–1167` supplies the wrapped sling and point checks but omits the link. `core/lifting_path.py:543–554` picks the worst only among those supplied.
4. **Even the unchanged card can exceed its rating without a red check.** Same one-hook tour, set the spool to 2.26 t before Put on. Gear window and list gave a 2.24 t limit, sling A **101%** on the list. C4 gave **98% amber** on A. The individual force and the set’s uniform rating are different limits (`core/lifting_set.py:130,1280–1295`). Only the former reaches C4 here. In both cases `tour_sets/lifting_mixed.py:146–161` passed. The PC check (`pccheck/lines/lifting.py:569–573`) tests for a positive rating and an unblocked placement, both true even in overload.
5. **The lesson accepts the wrong bolts (b · 0859j).** On its test crane choose Bolts for a hole pattern, type M30 and click in one empty foot hole (`HOLE_RAY`). Four ISO 4017 M30 × 100 bolts, no warning, step passed. Halfway through the 60 mm foot the shank measures 30 mm across in a 26 mm hole (`tools/make_test_crane.py:75`). Repeat with M16 and the preview switches to M24. `blender/parts_put.py:226–231` discards an explicit size equal to the default. `core/parts/fasteners.py:931–938` accepts a larger one even outside the list that fits. `blender/lessons/parts.py:155–158` checks only count and host.
6. **A 40 mm knob measures 32.41 mm (b).** Use either Knob example at `070-structure.md:515`. Diameter and the arrow say 40. Measure twice the greatest distance from the axis in the Head mesh. All six star sizes give about 81% of their diameter. `core/parts/controls.py:425–437` puts the corners at the requested radius before rounding the lobes inward.

## Smaller points

7. **A roof hatch leaves a lamp hanging in the opening (a).** On a 3.80 m box choose round inside lamps and a roof hatch at 0.40 m, open 100%. In the close mesh the 60 cm square cut spans 0.40–1.00 m along the centre line. The first 15 cm lamp sits wholly inside it, centred at 0.70 m. `core/vehicles/bodies/_places.py:297–299` cuts the bows and sheet, then `_inside.py:114–121` adds lamps at fixed places.
8. **A post goes through a work lamp (a).** Same box, sheets between posts, three posts, right work lamp at 1.80 m. The close WALL POST and WORK LAMP solids intersect by 64.91 cm³ (Manifold intersection). `bodies/_places.py:140–142,221–225,532–535` cuts posts only for fittings that need holes.
9. **Sixteen doors exceed the middle distance limit (a).** Put four 0.50 × 1 m doors along each side at 0.30, 1.00, 1.70 and 2.40 m, rows at 0 and 1.15 m, all open 100%. In `tests/test_body_places_break.py:419–423` use these 16 instead of the random mix. After thinning, `near` gave **11,298** triangles on the 3.80 m box, **12,038** on the 4.20 m refrigerated body and **11,538** on the 4.80 m furniture box. Limit 9,000. `core/vehicles/kit.py:863–874` makes one pass and protects door parts.
10. **The lesson’s pipe misses two clicks (b).** Follow `blender/lessons/parts.py:317–322` without pausing. Type DN 100 then L. L joins the text, the first click finishes an 800 × 800 mm bend, and both the lesson and the pipes tour check pass. Press Enter before L and the same three `PIPE_RAYS` give 2,000 × 1,000 mm. `parts_example.py:23–32` presses L first. The checks at `lessons/parts.py:166–167` and `tour_sets/parts.py:85–89` accept any DN 100 bend.
11. **Three table examples start with a shortcut (b).** Type them while holding the part. Square tube `RHS 200 x 100 x 8` turns −15°, says “HS is not this part” and stays 100 × 100 × 5. Angle `L 100 x 10 x 2000` starts line mode. Twist lock `right` turns 15° and reads “ight”. See `070-structure.md:446,458,542`, `core/part_hand.py:20–32` and `blender/ops_parts.py:311–320`. The table also lists only “a face” for the hole pattern and in-line gearbox (429, 494). Both special placements worked in the lesson.
12. **The spreader example needs another step (b).** Follow `130-lifting.md:441–447` on the tour spool. With the card’s 2 m sling, Put on says it needs at least 2.02 m. `tour_sets/lifting_mixed.py:22,52` changes A to 4 m. That worked, but the sheet still named the modified set “Beam + 2 slings round a part” with just one wrapped sling and one chain. `core/lifting_gear_list.py:101–109` keeps the starting name.

## Checks

- **a · 0893a.** On the 3.80 m box four standard doors fitted. Requests for 5 through 16 stopped with the 1.14 m space message. All 16 small doors above survived at three distances. A hatch at 0.75 m overlapping a door at 0.55 m was refused. Adding a lift against the rear displaced a low rear hatch with a warning. A lift folded underneath left it alone.
- Changed a queue member to a box with a right door open 65% and roof hatch open 90%. Shuffle kept it. Duplicated the root, replaced the copy’s fittings with a vent and undid that change. Both lists survived updating the separate test crane from its STEP cache and two save/open cycles. I checked the settings only.
- **b · 0859j.** All 160 typing trials produced nonempty meshes with finite vertices, including the fallback in item 11. Compared typed settings, labels and sizes, including HEB 200 × 3000, IPE 240 × 2500, 6205 and 6310 bearings, DN 200 flange and the 4 kW motor against the app’s tables. The HEB 210 fallback and override, motor and gearbox, gear pair, keeping and reloading the beam and STEP writing worked. All eight tour checks passed even with the short pipe in item 10.
- **b · 0656b.** Both spool copies matched. The default 1 t hook and SB-10 examples hung. The gear window and sheet agreed on 2.24 t and 1.60 t respectively. The beam example says its own top slings have no WLL.
- **266 selected tests passed** across `test_body_places{,_break}`, `test_parts_guide`, the parts lesson in `test_lessons` and `test_lifting_mixed_app`.

## What I could not check

- **c · 0852m and 0842c.** At `origin/main` `5d80930a8`, `tasks/TRAIN.md:15–17` still listed both on the train. Its claim `5e491fe59` changed only `tasks/MERGING.md` and `tasks/TRAIN.md`. I stopped here without reviewing the hook or the moving shore.
- Headless tests used the app’s key and ray handlers. No Windows, GPU, physical mouse, copied lights, printed output or independent verification against the full standards. I checked the sheet data before drawing. The three-mode lesson test uses Do it for me during Build it yourself.

## Fix rows

| Title | Files | Size |
| --- | --- | --- |
| Keep other fittings on a group edit and respect locks | core/vehicles/page.py, blender/ops_vehicles.py | M |
| Check the master link and the whole set against the load in C4 and the tour | blender/lifting_rig.py, gear_rating.py, tour_sets/lifting_mixed.py, pccheck/lines/lifting.py | M |
| Honour explicit threads and check every bolt fits | blender/parts_put.py, core/parts/fasteners.py, blender/lessons/parts.py | S |
| Keep the star knob’s finished diameter | core/parts/controls.py | S |
| Keep lamps clear of roof cuts and posts | core/vehicles/bodies/_inside.py, _places.py | S |
| Meet the middle distance limit with 16 doors | core/vehicles/kit.py, bodies/_places.py | M |
| Test the printed keystrokes and pipe lengths and list special placements | tools/parts_guide.py, core/part_hand.py, blender/lessons/parts.py, blender/tour_sets/parts.py, 070-structure.md | M |
| Explain the beam sling length and name the edited set accurately | 130-lifting.md, core/lifting_gear_list.py | S |
