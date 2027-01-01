# Cranes on a ship's deck: kinds and set-up (task 0858b) – for 0858c, d, e, f

Core without Blender: `core/lifting_frame.py` (A-frame), `core/lifting_deck.py` (words, areas, winch numbers). Blender:
`blender/lifting_deck.py` (whose crane, areas, winch, adopt), `ops_lifting_deck.py`, `ui_lifting_deck.py`. The physics is 0858a's
`core/lifting_ship.py` (SHIP-API.md); nothing here repeats it. Files and joints in **mm and degrees**, plan and answers in **m,
kg, radians in the project's fields**.

## The crane's file (`core/lifting_library.py`)

| Key | What |
| --- | --- |
| `kind: "a_frame"` | new kind; roles `tilt` (its joint, + = outboard), `payout` (the winch's joint: the hoist rides on it) |
| `stands_on: "vessel"` | no outriggers or tracks wanted; "Fixed to the vessel" is an amber line, never green |
| `winch` | `speed` m/s, `accel` m/s², `delay` s, `modes` of `passive`, `active`, `tension`; A-frame: `lead` (drum, mm), `hold`. **A number not there = not known** (`delay: 0` is known) |
| `limits.off_lead`, `limits.side_lead` | degrees; not there = not known |
| `tilt_charts` | `[{"tilt": […], "still": […], "moving": […], "hs": 1.5}]`; the lower row's load between two rows |
| `charts[].config.hs` | a chart for a wave height, m |
| `reeving.drum.own` | the drum is a part of the crane's model (`centre`, `r`, `w`, `joint`): only the rope on it is drawn |

`lifting_reach.rig_for(data, hold=None)` gives the rig of ANY crane (`Rig` or `lifting_frame.FrameRig`, `rig.frame` True): use it,
never `Rig` itself. `readout`, `hook_to` take both; `setup` may hold `hs` (m) and, for a frame, `moving`.
`lifting_frame`: `rated(tables, tilt, moving, hs)`, `csv_tables(text, unit)`, `FrameRig.payout(tilt)` (mm of hook travel),
`payout_table()`, `hoist_range(values)` (its top end is the sheave), `left_above(values)` (how far the hook is below the sheave).

## The plan's crane (`FRLiftCrane`)

`in_ship` (drawn in the ship's own model: `root` is the **ship's** root, which has no `fr_lifting`), `deck` (the model whose deck
was clicked), `winch` (`FRCraneWinch`: 0 = not known, `delay_known`), `hs` (0 = none given), `hold`, `tilting`, `use_range`,
`range_first/last`, `areas` (`name`, `first`, `last`), `areas_on` (the vessel they were set on).

**Whose crane it is is never stored**: `lifting_deck.on(scene, crane)` → `On(key, name, stern_yaw, bearing)`; `key` = the vessel's
uid in the list of vessels, `"model:" + part id` of a ship's model not in that list, `OWN` (the app's own Vessel deck) or `GROUND`.
It asks 0839b's `vessel_sail.ship_of`; without a list `bow_of(scene, root)` reads the bow from the ship's shape, so the angles turn
with her model. `crane.foot` = the ship's parts a crane of her own model stands on or hinges in (`read_foot`, read again at a
model update). A crane put down beside the scene's one vessel gets Vessel motion's mark "Still".

| Ask | For |
| --- | --- |
| `lifting.crane_objects(scene, crane)` | every object of the crane – **never `logic.descendants(crane.root)`** and never `crane_of_root` for the ship (None) (that is the whole ship when `in_ship`); `lifting.own_names` = their names, for clicks and rays |
| `on(scene, crane)`, `angle(scene, crane, slew=None)` | whose, and where the boom points (0° = stern, 90° = starboard) |
| `slewing(crane)` → `lifting_ship.Slewing` | range and areas for row C16 |
| `state(scene, crane, slew=None)`, `joint_state`, `joint_way(scene, joint, a, b)` | the red words, "" = fine |
| `winch_of(crane)` → `lifting_ship.Winch`, `leads_of(crane)`, `unknown(winch, falls)` | the winch with None for what is not known |
| `propose(scene, crane)`, `add_area`, `they_hold`, `moved_ship` | the areas; after the crane went to another ship they count only after "They hold here" |
| `stand_on(scene, crane, ob)` | put it on the vessel of `ob` (None = ashore) |
| `adopt(scene, path)`, `let_go(scene, crane)` | a crane of the ship's own model, in and out of the plan |
| `view(scene, crane)` | range and areas as outlines (3D view, plan sheet) |

`lifting.place(…, on=<object>)` puts a crane down on that object's vessel. With only cranes in the project the background Vessel
deck stays where it is (`surroundings._deck_of_cranes`).

## For 0858c (sample cranes)

Write `stands_on`, `winch` with the numbers marked as invented (`sample`), `limits.off_lead/side_lead`, charts with `hs`; for an
A-frame the joints as `data/deck_cranes/TEST A-FRAME`: Tilt, Hook swing (follows Tilt, −1), Winch payout (role `payout`, follows
Tilt with ratio 0 – the app writes its table when the crane is placed), Hoist on it, and `winch.lead`.

## For 0858d (the hook riding the ship, winch modes)

* The A-frame's payout is a "by table" coupling on the joint `<crane> · Winch payout` (`write_payout`); works with scripts off.
  A winch mode adds to the **Hoist**, not to the payout.
* Off-lead / side-lead limits are entered, the leads themselves are 0858a's `swing_lead`.
* The drum: "FR drum rope" turns with the hoist slider; the payout does not turn it yet, and the crane's own drum part stands still.

## For 0858f (sheet, tour)

`tour_sets/deck_cranes.py`, `blender/deck_example.py` (both cranes on the app's vessel: `on_own_vessel`, `summary`; set up with the
buttons: `set_up_aframe`, `set_up_pedestal`, `adopt`). Test models: `tools/make_test_deck_cranes.py`, files written by
`tools/make_deck_crane_files.py`. The range and areas are in the plan's view from above (`core/lifting_zones._sectors_svg`).
