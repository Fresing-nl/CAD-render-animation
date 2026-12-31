# 1017k3 – What holds the cab together?

31 Dec 2026 · Engineering reading for 1017q · Full detail · findings only

**Give the door a fixed half of the hinge before adding more detail.** The two visible pins need to share the axis that actually swings the door. A close view of the shut door hides the difference.

## First break in the load path

In c2, follow `cab_behind/_mounts.py` lines 11–32. The door already knows its pivot. In door coordinates its x is zero. Now follow `cab_behind/door.py` lines 13–16 and 77–84. Both pins are placed 40 mm back from a horizontal slice of the outline, independently of that pivot. The skin fit (fittings.py 31–50) even shifts their y with height. Both leaves, ears and pins go round with the door (cab_room.py 822–840). There is no matching stationary ear in this assembly. A pin that orbits the supposed hinge cannot join the moving leaf to a fixed pillar.

For q, start from the actual door axis. Put rigid, coaxial barrels there and form the offset **leaves** to reach the door reinforcement and the pillar nut plate. Leave a path to insert and retain each pin. Measure the pin centres relative to the cab at shut, half and full travel.

Read at c1 `ba983da08`, c2 `a4e2e932b`, shared 1017a `ff759d29f`. File paths under `fresing_render/core/vehicles/`. This is a geometry review. No strength or approval claim.

## Three cabs measured on both branches

All dimensions in mm. L = `long_round/sleeper`, S = `site/day`, E = `electric/low_entry`. Left door. X forward, Y left, Z up. Gaps labelled ≥ are lower bounds from the closest pair of axis-aligned mesh boxes. A positive gap rules out direct contact. A zero gap proves nothing. An intermediate support could bridge a gap. I checked the surfaces and the parts list as well.

| What to measure in the assembled truck | L | S | E |
|---|---:|---:|---:|
| Door swing, degrees | 70 | 79 | 82 |
| Lower hinge pin centre travel, half / open | 30 / 58 | 33 / 62 | 39 / 74 |
| Upper pin centre travel, half / open | 37 / 71 | 36 / 68 | 36 / 68 |
| Check pin travel even with the strap fully extended | 48 | 50 | 46 |
| Sash foot to glass ≥ | 79 | 78 | 78 |
| Mirror doubler to nearest mirror foot ≥ | 13 | 114 | camera |
| Step hanger toe to nearest chassis rail ≥ | 465 | 473 | 522 |
| Bumper rail shoe to chassis rail ≥ | 395 | 277 | 650 |
| Cab hinge to chassis bearing eye pin ≥ | 473 | 325 | 775 |
| Bottom tilt eye to nearest cylinder foot ≥ | 139 | 83 | 516 |

**Two drawings of the same mount.** `chassis/rails.py` 190–213 places the front bearing at rail end minus 140 and the ram foot at rail end minus 750. `cab_kit.py` 1576–1617 builds another front bracket on the cab's pivot and locates the ram from a separate front station. On L the chassis pin for the ram is at (250, −469, 1020), its intended bottom eye at (500, −495, 815). On E the eye moves forward to x 880 while that pin stays at 250. In each truck the bottom eye intersects only the cylinder itself. Retain the cab-specific pivot, build one set of rail brackets from it and put the ram through an actual fork.

**Two more loads stop short.** On each truck the first `HANGER TOE` intersects just its own seat and frame washer. The first `RAIL SHOE` intersects the beam, gussets and end plate, plus the guard hanger on L and E. Neither connects directly to the chassis. Trace the load inboard from the tread and aft from the tow eye with the outer plastics removed. Provide real outriggers and dropped rail extensions.

## Local 1023g reading

Used `fresing_render/core/build_check.py` from `ff2dc8a3b` in the maker's package context. For each branch separately, use `spec.new` for truck, design `truck_<kind>`, cab size above, seed 3, Full, default drive. Select Work truck explicitly in each available behind slot (five c1, three c2). Use `truck_frame.make` at Full, split true, within the Close kit context as in the checker's prepare function. Run `check` on all placed parts, then `joints` and `posed` on the same model at half and full travel. No exclusions. For c1 release the catch −32° and turn the flap arm 50° / 100°. For c2 turn the left door, extend its check, lower its glass and open the vent together at 50% / 100%.

| Whole truck | c1 parts | c1 rows shut / half / full | c2 parts | c2 rows shut / half / full |
|---|---:|---:|---:|---:|
| L | 1,960 | 17 / 17 / 17 | 1,815 | 15 / 15 / 16 |
| S | 2,185 | 14 / 14 / 14 | 2,092 | 12 / 12 / 13 |
| E | 1,739 | 18 / 18 / 18 | 1,648 | 16 / 16 / 16 |

- **New lead for c1.** Each c1 has two extra front lamp cable self-crossing reports. On L at (1287, −842, 850) and (1280, 848, 851), depths 9.8 and effectively zero. Inspect the tight turn in `cab_behind/lights.py` 42–43. These are witnesses to investigate, not proof of two physical knots.
- **Already in the earlier reports.** Both L models show the rear tunnel and rear cab beam overlapping 67.3 at (−806, −384, 1131). The open door floor warning reappears on L and S at full travel. The joined c1 flap arm moves while the hatch skin stays on body. This last sweep describes the joined controls, not the separate picture rig.
- The other shared rows concern hoses and leads, the charge pipe and engine belt on L/S, or three high-voltage cable crossings of the catwalk beam on E. These belong with the running gear review. The checker filters pairs by names, nodes and size (`build_check.py` 122–152). It cannot tell that two pins should be coaxial or a lock should have a striker.
