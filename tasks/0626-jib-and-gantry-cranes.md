# 0626 – Jib cranes and gantry cranes (0626a, 0626b)

**Started by:** lead, 22 Dec 2026 (study 0571, the owner's pick jib=W6) · **Order:** **0626a** → **0626b**

## Goal

Beside the overhead crane a workshop or yard can have a pillar jib, a wall jib, a gantry crane and a semi-gantry, with joints that work in poses, lead motions and "Lift and move".

## Background

- `core/workshop_crane.py` (0617) makes the overhead crane from its choices: `sizes`, `parts` (groups `runway`, `bridge`, `trolley`, `hook`), `rig` (three stacked slide joints), `envelope`, `hook_point`, `LOOKS`. `Crane.kind` has room for `"JIB_PILLAR", "JIB_WALL", "GANTRY", "SEMI_GANTRY"`; today only `"BRIDGE"` is built. `blender/workshop_crane.py` makes the objects, the joints and the rope's driver.
- `core/workshop_runway.py` and `blender/maker_cranes.py` (0623) put the overhead crane in a room: room fit, crash line, `lift_points`, `lift_and_move`.
- 0617's budget: at most 40,000 triangles a crane.

## Rules for both parts

1. Invented, no maker's shape or name. Sizes as rules of thumb **with sources**, for pictures and motion, not a design. The app never says a crane is safe.
2. An overhead crane made before stays the same: parts, triangles, joints.
3. The hoist, trolley, hook block and rope of 0617 are used again, not drawn anew.

---

# 0626a – Shapes and joints (no button)

**Who:** worker · **Model:** Opus · effort High (new shapes and mechanisms) · **Status:** running (22 Dec, `claude/confident-rubin-r5mrty`)
**Area:** new `core/workshop_crane_kinds.py`, additive in `core/workshop_crane.py` and `blender/workshop_crane.py`, tests
**Not:** the Workshop tab (0626b) · the hall's shapes (0820a) · the crane models of the Lifting library (0807)

1. **Pillar jib:** base plate with anchors, pillar, arm with its bracing, hoist on a trolley. Joints: slew (0 – 360° or a typed sector), trolley, hoist. 0.25 – 5 t, arm 2 – 10 m.
2. **Wall jib:** the same arm on two wall or column brackets, slew at most 180°.
3. **Gantry:** two legs a side on wheels and floor rails, or on rubber tyres without rails; girder(s), end ties, buffers, cable reel. Joints: travel, trolley, hoist. 1 – 50 t, span 4 – 35 m, optional cantilevers.
4. **Semi-gantry:** one side on floor rails, the other on a runway beam of the hall.
5. `envelope` and `hook_point` for every kind, so 0626b can fit a room and warn.
6. Pictures at eye height with a person beside the crane, per kind small and large.

**Done when:** [ ] 200 random cranes per kind: closed solids, no part through another through the whole travel · [ ] joints right at both limits, rope plumb, hook where `hook_point` says · [ ] ≤ 40,000 triangles · [ ] an independent subagent tried extreme sizes · [ ] **the owner's OK on the pictures before queueing** · [ ] a hand-over note `tasks/0626/KINDS-API.md` · [ ] ONE green `[full run]`, report, queue with `--no-version`

# 0626b – In the Workshop tab

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – waits: 0626a, 0834a and 0834b merged
**Area:** `core/workshop_runway.py`, `blender/maker_cranes.py`, `ops_maker_cranes.py`, step 6's rows, tour, PC check, guide

1. **Add crane** gets the kinds in the list that exists. A pillar jib is put down by a click on the floor, a wall jib on a wall or column, a gantry by its two rail lines in the room or the yard.
2. The fit and crash line as for the overhead crane: doors, columns, mezzanine, other cranes.
3. "Lift and move" and its lead motion for every kind.
4. The Simple page gets no new row; the kinds show in its crane list.

**Done when:** [ ] each kind added, dragged, changed, undone, saved and opened again · [ ] a real-app test · [ ] tour stop, PC-check line, function entry, guide section with a picture · [ ] the usual end

---

## Report – 0626a (0626b adds its own section below)

_Not started._
