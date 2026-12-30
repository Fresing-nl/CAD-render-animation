# 1023a – First five checks

Each section is a detached Close-up drawing. Coordinates are metres in the maker's frame. Numbers prefixed with # are zero-based part indices before baking. Gaps are measured from a cap centre to the nearest other face, less the line radius. That gives a lower bound. Reflections and repeated instances are grouped here. The command in the layout note gives the individual positions and pictures. Only the task branch received these lists, as requested by the owner.

## Truck with loader crane · main b45f854f6

Truck site, flat bed, 6×4, loader M with winch, folded. All 12 findings inspected, 12 confirmed. The first seven are visible along at least one of the six sight lines.

- #1561 CRANE OIL TANK and #1500 SLEW CYLINDER share 147 mm along the narrow axis at (−1.335, 0.188, 1.389). About 0.087 m² projected overlap. The tank in `vehicles/cranes/_shape.py` stands across the cylinder behind the column.
- #905 and #917 BRAKE HOSE stop 49 mm short at (−4.92, ±0.36, 0.846). The same at x = −0.22 (#732 and #752, 50 mm) and −6.29 (#1143 and #1155, 49 mm). The six ends point at chassis rails #406 and #409. See `vehicles/chassis/axle.py`.
- Both ends of each rear LAMP CABLE #615 and #648 are in air. The lamp arms are 29 mm away at (−8.01, ±0.80, 0.70), the rails 25 mm away at (−7.99, ±0.385, 0.926). See `vehicles/chassis/at_rear.py`.
- #767 STEERING HOSE ends at (−0.05, 0.30, 0.906). Even the nearest object, #516 OIL FILTER, is 38 mm away. See `vehicles/chassis/axle.py`.

**Control.** Moved #538 PIPE 80 mm towards −y in memory. A new loose end appeared at (−0.95, 0.322, 0.968), 46 mm clear of #541.

## Compact 6 m telehandler · claude/amazing-newton-jpvler 9aed17555

The `compact_6m` start, at rest. All three findings inspected, three confirmed. In `vehicles/machine_parts/tele_small.py` the axle maker draws a through rod, the cylinder and its feet. No track links meet these ends.

- Rear STEERING CYLINDER ROD #115 at (−2.282, 0.386, 0.413) and front #103 at (−0.108, 0.386, 0.413) both finish 44 mm clear of the nearest axle.
- Rear #115 at (−2.282, −0.386, 0.413) finishes 27 mm clear of the belly. The same three ends were loose with the boom at 40° and 2 m out.

**Control.** Lifted #465 HOSE 80 mm. Its end at (0.631, −0.012, 0.822) now misses #466 HOSE END by 68 mm.

## Cutter dredger · claude/trusting-clarke-1jattx cafa003f1

49.3 m, ladder up. All 23 findings inspected. 22 confirmed, one uncertain. The boom and jib geometry is in `boats/ship_parts/cutter_booms.py`, the ladder in `cutter_ladder.py`, the stays in `boats/cutter_gear.py` and the spuds in `cutter_spuds.py`.

- #276 and #301 BOOM ROPE finish in air at x = 10.576, y = ±4.352 and ±4.638, z = 7.508. All four ends are at least 98 mm clear. The four lower falls enter the solid anchor booms at x = 10.698, y = ±4.435 and ±4.555, z = 6.879.
- Three #95 OIL PIPE ends at x = 7.252, 7.342 and 7.432, y = −3.468, z = 1.25 are 72 mm clear above the deck. Both #121 OIL HOSE ends miss the carriage at (−17.875, ±1.017, 1.761) by 58 mm. Both #133 ends miss the shelf at x = −15.104, y = 3.104 and 5.139, z = 1.21 by 38 mm.
- #86 HOIST ROPE stops at (28.363, 0, 12.772), 48 mm clear of the frame head. Check the missing wrap to the other falls. This one could represent the simplified lead to the wheel, counted as uncertain.
- All four #66 FRAME WIRE ends straddle their stay ears at x = 11.573, y = ±3.088 and ±3.292, z = 1.436. About 25 mm clear on each side, no pin between them.
- Both #330 JIB ROPE falls run through #329 JIB at x = −9.459, y = 4.437 and 4.537, z = 9.374. #338 HOOK floats below #337 HOOK BLOCK at (−9.459, 4.487, 7.376). The top of the hook is more than 60 mm below the block.

**Control.** Moved #95 by +80 mm along y. Its previously attached end at (7.252, 3.548, 1.25) now misses #96 PIPE CLIP by 58 mm.

## AT-40 mobile crane · main b45f854f6

At rest, all 15 findings checked against the pitch circles and directions. All 15 are real departures from the stated drawing rules. The 13 size flags use the project's M5 wire-rope assumption, not a safety verdict for a particular crane. See `core/flex_kinds.py` (ISO 4308-1 / FEM 1.001, M5), `lifting_model/classes.py`, `equipment.py` and `rope_way.py`.

- #234, #236, #244 guide rollers at the boom foot, mouth and head have 128 mm pitch diameter for 16 mm rope. D/d = 8 against 20. The 128 mm is measured to the rope centre, not the flange. The drum clears its own minimum of 18.
- The five head sheaves #250–254 and five block sheaves #266–270 have 311.8 mm pitch diameter, D/d = 19.49 against 20. At rest their centres are at x = 9.99, y = −0.0704, −0.0352, 0, 0.0352, 0.0704, z = 3.53 and 2.40. The two arcs at the lead share #250.
- The straight lead leaves #216 drum 12.8° off tangent and reaches #234 roller 28.2° off tangent. The file uses fixed contact angles averaged over travel. The fleet angle across the drum is a different measurement. Ten falls are drawn as specified.

**Control.** Lifted just the rope's dead end 80 mm, keeping the anchor in place. The checker reported 80 mm off anchor at (9.8341, 0.1184, 3.61).
