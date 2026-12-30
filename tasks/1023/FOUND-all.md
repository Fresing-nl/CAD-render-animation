# 1023b – Every machine gone through

Close-up, detached `origin/task/1023a-a-built-thing-checks-itself` at `ccce9b7a8`. Public makers only. Reproduce with `tools/build_check.py` at that revision, no allowances. A zero means the detailed checker raised nothing in that drawing. Small fits, joined parts and unlabelled ropes can escape it.

Count every registered kind, including those hidden from the picker. Use `new(kind)` then `random_spec(seed, {"kind": kind, "design": [d.id for d in designs_of(kind, False)]})` with seeds 10231, 10232, 10233 in that order. Pass the whole spec to `machine` for MachineFrame, `vehicle` for the other road and rail models and `ship` for ShipFrame, including repeated units. Check each resulting pose once.

## First results · scan running

- Machines – default digger, `machine_digger`, 296 parts, zero flags.
- Trailers – default box semi, `semi_box_long`, 288 parts, zero flags.
