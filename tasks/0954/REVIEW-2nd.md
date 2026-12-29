# Review of task 0954 – 28 and 29 December (second AI, GPT-6, 29 Dec 2026)

## In short

**Verdict — faults. Follow-up needed.** Changing one door on two trucks can replace the second truck’s whole layout. Random can drop a locked door.
Checked on main at `870577f4a` with Blender 5.2.3 as a Python module on Linux. Source paths start in `fresing_render/`.

## Faults

1. **Change several replaces untouched fittings (a).** In `tests/test_body_places.py` take two 3.80 m town boxes. Give A a left door at 0.50 m and B a roof hatch and a right lamp. In `Page` for A and B change only the door’s Open to 60%. `for_vehicle(B)` returned just A’s left door, open 60%. Both of B’s fittings went without a word. `core/vehicles/page.py:175,189–198,239–244` records the whole list as edited. `blender/ops_vehicles.py:248` applies it. The guide promises only what was chosen changes (`140-props.md:153`).
2. **Random drops a locked door (a).** Use the 6.20 m town box with a left door at 4.80 m, open 60%. Lock Design, Body and Doors and windows, keeping the group lock. `Page.random(1)` gave a 5.30 m town box, no door and no message. `core/vehicles/page.py:125–130,233–237` ignores a failed lock and clears the explanation. The user can confirm this as a Change.

## Smaller points

3. **A roof hatch leaves a lamp hanging in the opening (a).** On a 3.80 m box choose round inside lamps and a roof hatch at 0.40 m, open 100%. In the close mesh the 60 cm square cut spans 0.40–1.00 m along the centre line. The first 15 cm lamp sits wholly inside it, centred at 0.70 m. `core/vehicles/bodies/_places.py:297–299` cuts the bows and sheet, then `_inside.py:114–121` adds lamps at fixed places.
4. **A post goes through a work lamp (a).** Same box, sheets between posts, three posts, right work lamp at 1.80 m. The close WALL POST and WORK LAMP solids intersect by 64.91 cm³ (Manifold intersection). `bodies/_places.py:140–142,221–225,532–535` cuts posts only for fittings that need holes.
5. **Sixteen doors exceed the middle distance limit (a).** Put four 0.50 × 1 m doors along each side at 0.30, 1.00, 1.70 and 2.40 m, rows at 0 and 1.15 m, all open 100%. In `tests/test_body_places_break.py:419–423` use these 16 instead of the random mix. After thinning, `near` gave **11,298** triangles on the 3.80 m box, **12,038** on the 4.20 m refrigerated body and **11,538** on the 4.80 m furniture box. Limit 9,000. `core/vehicles/kit.py:863–874` makes one pass and protects door parts.

## Checks

- **a · 0893a.** On the 3.80 m box four standard doors fitted. Requests for 5 through 16 stopped with the 1.14 m space message. All 16 small doors above survived at three distances. A hatch at 0.75 m overlapping a door at 0.55 m was refused. Adding a lift against the rear displaced a low rear hatch with a warning. A lift folded underneath left it alone.
- Changed a queue member to a box with a right door open 65% and roof hatch open 90%. Shuffle kept it. Duplicated the root, replaced the copy’s fittings with a vent and undid that change. Both lists survived updating the separate test crane from its STEP cache and two save/open cycles. Checked settings, not the copy’s lighting.

## Fix rows

| Title | Files | Size |
| --- | --- | --- |
| Keep other fittings on a group edit and respect locks | core/vehicles/page.py, blender/ops_vehicles.py | M |
| Keep lamps clear of roof cuts and posts | core/vehicles/bodies/_inside.py, _places.py | S |
| Meet the middle distance limit with 16 doors | core/vehicles/kit.py, bodies/_places.py | M |
