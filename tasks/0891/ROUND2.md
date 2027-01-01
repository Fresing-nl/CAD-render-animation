# 0891f, round 2 – the bodies drawn again from real machines (27 Dec 2026)

**The owner's words (27 Dec):** "I want all the different types not happy with the looks/bodies yet. Look up the machine types front the internet and 2d drawings and pictures."

Ours stood beside the real ones: right sizes, wrong bodies. What was wrong everywhere:
1. **Buckets** the machine's colour, shallow, with cut-off corners, carried tipped up. Real: dark grey, deep, a rounded back, curved side plates, a bolted edge standing out at both sides, a spill guard on top.
2. **Bodies are boxes** with one round edge. Real: a bonnet that falls to the back in one long curve, wide wheel arches that belong to the body, a counterweight in the body's colour that wraps round with its lamps let in, dark grille and side vents.
3. **Rims** light grey. Real: the machine's colour (loaders, bent dumpers); tyres wider and lower, with their real tread.
4. **Cabs** a black box with a flat lid. Real: pillars in the body's colour or black by maker, a roof that stands out in front, curved or leaning front glass down to the floor, a door with one tall pane.
5. **Arms** thin and plain. Real: deep plates that rise high before the cab, a rocker as tall as the cab's window sill, thick cylinders, hoses in bundles.
6. Tracked dumpers stand on their tracks like on a trailer; real ones sit low between them.

## How
- **Drawings:** `tools/sheet_trace.py` reads the lines of a data sheet in mm. The numbers go in the look's table; within 20 mm of the sheet's side view (glass 30), checked by overlay. Then front, rear and top view, then photos from the same corner.
- The big skin first, as one body, everything else cut from it (`MACHINE-WAY.md` 2 – 5).
- **Our own:** colour, badge, the face (no maker's name, logo, or the one line everyone knows it by). No sheet, drawing or photo in this repository; links in `REF-*.md`.
- Keep: ids of kinds, sizes and starts, what moves and its limits, `offered=False`; no overlaps at any pose (`tools/earth_check.py hits`), the triangle budgets, the tests.
- **Three rounds of pictures** beside the photo, from the photo's own angle; write the ten largest differences, mend them, again.

## Who draws what
| Family | Files |
| --- | --- |
| Wheel loaders 5 / 12 / 20 / 52 t, backhoe loaders; shared: buckets, wheels, cabs, `earth_kit.py` | the session |
| Skid steers and track loaders; **new: loader on steel tracks (22 t)** | `skid_*.py`, `machine_kinds/skid_steer.py`, new `crawler_*.py` |
| Bent dumpers, site dumpers, tracked dumpers; **new: rigid dump truck (60 t), large tracked dumper with a cab (10 t load), high-tipping site dumper, site dumper with a cab and a driver's place that turns** | `dumper_*.py`, `site_dumper_*.py`, `machine_kinds/dumpers.py`, new files |
