# Axles, springs and locks of a truck (task 0896b) – for who builds on them (0896c, 0896d, 0847, 0883l)

**Choices of a truck** (fields; `auto` = as usual for this truck): `springs` air · steel · leaves · air_two · rubber · hydraulic; `springs_front` auto · steel · leaves · air · independent · hydraulic;
`final_drive` auto · single · hub · electric; `locks` rear · all · none; `front_drive` none · hydraulic (only with an axle set without a driven front axle). What does not go together: `Layout.drives()`, one sentence each.

**What each axle brings:** `design.frame.layout(sp).axle_facts()` -> front to back `{"springs", "final", "clear" (m free over the road), "travel" (down, up from where it stands now), "lock", "hub"}`.
`frame_z` = the frame's upper edge now, `level_z` = empty. A driven front axle adds 0.12 m, leaves 0.04 m empty, and a load takes that away again (`Kind.rise`, `Kind.sinks` in `chassis/springs.py`).

**Files** (`fresing_render/core/vehicles/chassis/`): `driven.py` housings, noses, locks, motors, front shaft, transfer box, oil motors · `springs.py` every kind of spring with arms, stays, dampers and stabiliser · `axle.py` puts one axle together ·
`axle_sets.py` the sets. A new kind of spring = one `Kind` in `KINDS`, one function that draws it, its lines in `hung(v)`.

**What moves** – nodes of an axle: `beam`, `knuckle.L/R`, `track_rod`, `damper_low/high.L/R`, and what hangs between frame and axle: `arm`, `leaf_front`, `leaf_rear`, `steady`, `pack`, `rod` (each `.L/.R`), `stay`, `panhard`, `rod_up`, `shaft`.
`springs.hung(v)` names for each where it is pinned (`at`), which of its points goes with the axle (`to`) and on what the pin sits (`on`: body, or the axle before / next for a shaft between two axles).
`truck_rig.suspension` turns that into the rig's text (`beam.hung`, `tasks/0847/RIG-API.md`). Independent front wheels are the rig's `DOUBLE_WISHBONE` with a `rack`. The fifth wheel's plate is the rig's `plate`.

**Two ways that meet 0896a** (`DRIVE-API.md`, not on `main` yet): it has its own shafts, transfer box, front shaft and electric axle motors. Whoever lands second keeps ONE of each: 0896a's shafts and engine choice, this task's
housings (`driven.py`: a small one with hub reduction, FRONT_OFF -0.20, NOSE 0.315 like 0896a's) and this task's `hung` entry for the last shaft, so that the shaft still follows the axle.

**For 0896d:** `springs.py` and `driven.py` read `v` (frame_z, axle_z, track, lead, driven, steered, partner …) and know no truck; a van or a bus gives its own numbers.
