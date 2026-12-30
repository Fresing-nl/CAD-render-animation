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
