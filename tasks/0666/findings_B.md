# Findings B – doors, looks, halls (0622a–d, 0621a–e, 0637)

Reviewer B (independent, wrote none of this code), 13–14 Dec 2026, `main` at 2b4bdac21. Measured on the 4-core web
machine, Blender 5.2.3 as a Python module, Cycles on the processor. The first runs shared the machine with two other
reviewers (load 7–8): wall seconds wandered up to 3x, so render cost is in CPU seconds of the render process (repeats
within ±5 %), and was re-run on the idle machine. Proofs: `tasks/0666/proofs/B/` (README there).

Severity: W wrong result · C crash · S slow · L Client view · U undo · K cosmetic/words · T test that tests nothing · M missing entry

## In short
- Weather (New · Used · Old) skips the doors; 0621f's new Weather button (running branch) has the same gap.
- A door's Kind change renames its joint (the guide says it keeps it): an animation step "Move joint" on it breaks.
- Doors in a second Blender scene are never made. A workshop from 0.2.464–0.2.484 loses 5 of 7 doors at the first
  change.
- A sliding gate the check passes runs 0.30 m into the corner wall; a door set to 180° goes 0.84 m through its wall.
- The workshop floor's truck aisle runs through where the machine stands.
- Floor Used / Clean (halls) takes 3.5 s on a 25k-object project (guide: "under a second").
- The looks together: 1.20–1.23 x on an idle machine, 1.28–1.32 x under load – within 1.3, small margin; never
  measured together by the tasks.

## 0622a doors that open (0.2.485)
1. **W** `blender/maker_doors.py:49-56` (`collection`) – found by name in bpy.data, linked only to the first scene;
   the workshop's collection is per scene. Input: 2 scenes, `new_from(example)` in each. Proof: `p10_two_scenes.py` →
   scene 2 "joints 0, door sub-assemblies in this scene 0 of 7", collection linked to ['Scene'] only; scene 2's
   openings are claimed, so it has no leaves and no doors. Fixed later? no.
2. **W** `core/workshop_doors.py:439` (`problems`, sliding gate) – asks `width+0.1` of wall to the wall's END (centre
   line); the open gate needs `width+0.25` (leaf wd+0.30 at line 304, travel wd+0.1), the rail `width+0.3` (line
   311), and the corner wall's face is t/2 nearer. Proof: `p1_door_geometry.py` (b) → "problems named: []", gate end
   +0.299 m, rail +0.349 m past the corner wall's face. Fixed later? no.
3. **W** `core/workshop_doors.py:278-279` (`_hinged`) – hinge inside the wall's thickness, swing allowed to 180° (page,
   `set_choices`) with no problem named. Proof: `p1` (a) → 90/150/160/170°: 0 mm; 180°: leaf up to 90 mm deep in the
   wall over 844 mm (o2), 894 mm (o15). Vertex test only, so the true limit lies between 170 and 180°. Fixed later? no.
4. **W (old project, before the baseline)** `blender/maker_workshop.py:368-373` (`_hooks_after` with the doors' hook) –
   an old workshop's still leaves are all dropped at the first rebuild, doors made only for touched openings. Proof:
   `p11_old_project_doors.py` → after o2's width change: doors ['o1','o2'], neither leaf nor door: o10, o14, o15, o3,
   o4. Silent. Fix: make a claimed opening's door when it has none. Fixed later? no.

Checked and fine: hinge side / swing direction of single, double and gate leaves (by hand); limits follow a lower door
(`p3` C: sectional 4.25→3.05, roller 4.85→2.85 = core); joint values kept through a corner move and a width change
(`p3` B); Lift drivers simple expressions reading the top joint; doors out of sorting / looks; `fields.json` OK
(`tools/compat_fields.py` → OK); a curved wall: told in the problems line, the door stays where the straight wall was
(`p12_curved_wall.py`).

## 0622c one lead motion (0.2.491)
1. **W** `blender/maker_doors_motion.py:120-153` (`remap`) + `maker_doors.py:414,462` (joint named after the kind) –
   a Kind / gate-style change remakes the door under a new joint name; only lead-motion rows follow. Proof:
   `p9_joint_name_on_kind_change.py` → step "Move joint" still names 'Sectional door o3', exists: False; door's joint
   now 'Roller door o3'. Couplings / CNC axes naming it the same. Fix: keep the name through a remake. Fixed later? no.

Checked and fine: rows (o2 before o10, hinge to min(limit, 90°), pairs by leader), refresh, R8 note, UNDO flag, no
`fr_client_view` (right); the lead motion plays in the Client view via the top bar; 0.18 s at 25k (`p4`).

## 0622b door rows on the page (0.2.492)
1. **K** `blender/props.py:6532-6535` `door_hand` – "seen from inside the room"; the core's rule is "from the side it
   opens to". `p3` D → with Other side, Left puts the hinge on the right seen from inside. Fixed later? no.
2. **K** guide `docs/guide/100-scene/070-workshop-doors.md:31` "its joint keeps its name" – false for Kind / gate
   (`p9`: Roller door o14 → Sectional door o14; Double door o15 → Gate o15; hinges: kept).
3. **K** `door_swing` "30° to 180°" – see 0622a 3.

Checked and fine: Open slider moves only the joint (0.069 s CPU at 25k), rows always drawn and greyed, fields derived.

## 0622d tour / PC check / guide (0.2.499)
Checked and fine: entry `scene.maker_workshop_doors`, anchor `maker-doors`, stop `maker_doors`, line `maker.doors`,
Heavy; `check_places` compares every part with the core model (catches a leaf 10 mm off).

## 0621a looks API (0.2.473)
1. **W** `blender/maker_looks.py:408-413` (`restyle` / `set_weather`) – re-dresses only `MW.objects`; door parts keep
   their weather. Proof: `p3` A → parts {'old'}, doors {'used'}. Same in 0621f's `ui_maker_looks.set_weather` (running
   branch – the fix touches 0621f's file, or an AFTER hook in `maker_doors.py`). Fixed later? no.
2. **T** `tests/test_maker_looks.py:236` – looks only at `MW.objects`; green with the doors left behind.

Checked and fine: one material per key + weather, kept once made; RAL 9002/7016/9006/9010/5010 standard values.

## 0621b walls · 0621c roofs · 0621d openings · 0621e floors (0.2.493 – 0.2.514)
1. **(measurement, not graded)** each family was timed with the others as stubs (0621b: "with 0621c/d/e still stubs",
   hall corner 1.28/1.30; 0621e floors alone up to 1.31 shed). All real together: see Measurements – 1.20–1.23 idle,
   1.28–1.32 loaded. Within the rule, small margin; 0621f should time the four together.
2. **W** `core/floor_wear.py:266-290` – the aisle runs through each busy room's middle, where Place the machine puts
   the machine (`maker_workshop.room_middle`, also the doors' tour stop / PC check). Proof: `p8_wear_under_machine.py`
   → 2×2 m there: traffic 0.66 (aisle peak), 100 % of cells on a truck lane; 4×4 m 75 %; room mean 0.15. 0637's halls
   keep a ring round the machine. The picture effect is suspected (not rendered). Fixed later? no.

Checked and fine: inside / outside materials apart; leaves wear their kind's look; UVs in metres riding with curtain /
panels; wear map remade at each wall / opening / roof change (~15 ms).

## 0637 halls (0.2.475)
1. **S** `blender/props.py:6793` `env_floor` (update=`_world_changed`) → `surroundings._build` → `surroundings.py:437
   _model_box` – the switch rebuilds the whole hall and walks every object. Proof: `p6_hall_floor_big.py` → 0.13 s
   with 0 extra objects, 3.33–3.74 s with 25k; `p7_profile_floor.py` → 1.95 of 2.94 s in `_model_box`, 0.37 s rack
   copies, 0.23 s removing. Could swap the floor / line materials in place. Fixed later? no.
2. **K** guide `docs/guide/100-scene/030-surroundings.md:71` "(under a second)" – 3.5 s at 25k.
3. **(as reported)** 0637: Used floor 1.38 x in a close floor shot, 1.29 x at 1080p Final – no owner OK recorded for
   the close shot.

Checked and fine: `env_floor` a choice in `fields.json`; entry `scene.hall_floor`, anchor, stop, line; racks as copies.

## Measurements
Render cost, all workshop looks real together on current main (`p2_render_cost.py`: `look_sheet.py` build + render,
plain and looks renders alternating, warm-up first, middle of 3, 480×270, 32 samples, no denoise, gate on, Used; CPU
seconds):

| set | cam | plain CPU s | looks CPU s | ratio | machine |
| --- | --- | --- | --- | --- | --- |
| hall | out | 7.93 | 10.13 | 1.28 | loaded (load 7–8) |
| hall | corner | 11.84 | 15.61 | 1.32 | loaded |
| hall | in | 24.53 | 31.65 | 1.29 | loaded |
| hall | corner | 17.53 | 21.60 | 1.23 | idle (wall 4.66 → 5.73 s) |
| hall | in | 34.18 | 41.16 | 1.20 | idle |
| metal | corner | 16.02 | 19.70 | 1.23 | idle (wall 4.29 → 5.24 s) |

Big model (`p4_big_scene.py`, 25k extra plain objects, wall/CPU s, 0 extra in brackets): workshop made 6.1/6.4 (1.0);
Open the doors 0.18/0.23 (0.002); Weather 3.1/3.5 (0.76; ~0.9 s new materials, the rest relations); swing change
2.1/2.0, 0.35 when not after a weather change (0.10); leaf look 1.8/1.9 (0.07, a new slot); roller→sectional 6.1/5.5
(0.11); Open slider 0.088/0.069 (0.001); hall Floor switch 3.3–3.7 (0.13–0.17).

## Fix rows by file set (reviewer's proposal; the report's "For the lead" has the final rows)
- `core/workshop_doors.py`: gate room check (0622a 2), swing cap / wall-face hinge (0622a 3).
- `blender/maker_doors.py` (+ `maker_doors_motion.py`): per-scene collection (0622a 1), keep the joint name through a
  remake (0622c 1), make a missing door for a claimed opening (0622a 4 – or in `maker_workshop._hooks_after`, reviewer
  A's area), an AFTER hook that re-dresses door parts on a weather change (0621a 1 – or in 0621f's file; waits for
  0621f).
- `blender/props.py` tooltip + guide words (0622b 1–3, 0637 2).
- `core/floor_wear.py` + `maker_looks_floors.py`: machine keep-out in the wear map (0621e 2).
- `blender/surroundings.py`: Floor switch swaps materials in place (0637 1).
- `tests/test_maker_looks.py`: weather test includes the doors (0621a 2).

Count: 11 proven by a script, 1 from a report, 1 suspected in its picture only.
