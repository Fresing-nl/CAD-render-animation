# 1023b – Every machine gone through

Close-up, detached `origin/task/1023a-a-built-thing-checks-itself` at `ccce9b7a8`. Public makers only. Reproduce with `tools/build_check.py` at that revision, no allowances. A zero means the detailed checker raised nothing in that drawing. Small fits, joined parts and unlabelled ropes can escape it.

Count every registered kind, including those hidden from the picker. Use `new(kind)` then `random_spec(seed, {"kind": kind, "design": [d.id for d in designs_of(kind, False)]})` with seeds 10231, 10232, 10233 in that order. Pass the whole spec to `machine` for MachineFrame, `vehicle` for the other road and rail models and `ship` for ShipFrame, including repeated units. Check each resulting pose once.

Scan in progress. Indices start at zero. Coordinates in metres. Visible means at least one of the checker’s six sight lines is clear for 3 m, ignoring the highlighted pieces. Paths start at `fresing_render/core/`.

## Machines on wheels and tracks

- **Close-up build stops.** Run `vehicle` on `vehicles.new("telehandler")`. At `vehicles/designs/telehandler_site.py:99` the local test for “near” passes zero tyre lugs at Close-up. `vehicles/machines.py:25,237–255` treats Close-up as detailed, so it tries to join the empty list. `vehicles/kit.py:238` raises `IndexError` before inspection. This is the legacy design in the checker. A crash in the app has not been established.
- **Rope crawler.** Default `machine_rope_crawler`, #261 and #262. Both boom pendants end 243 mm clear of the nearest chord at (7.822, 0.068 or −0.616, 16.778). Both visible. `vehicles/machine_parts/lattices.py:25–26` places the ends inboard of the chords with no terminal there.
- **Diesel forklift.** Default `forklift_diesel_cab`, lowered mast. Fork bar #102 occupies 60 mm of each front fender (#9 and #3). One clear sight line at (0.410, −0.567, 0.544). See `vehicles/designs/forklift_diesel_cab.py:44,85–87` and `vehicles/machines.py:288`.

## To separate from real faults

The walker’s two visible FOOT ROD warnings are at the tops of sliding rods. The sleeve ends at 0.84 of the scale unit, the rod at 0.99 (`vehicles/machine_parts/walker_legs.py:140,156`). A rod can project through its guide. Do not treat this as two missing feet.

Default digger (296 parts), scissor lift (127), wheel loader (206), SPMT (1,221) and box semi (288) raised no flags.
