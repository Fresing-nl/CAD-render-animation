# Closed rings in the app – hand-over note (task 0857f; for 0857g, 0835f and whoever moves joints)

The solver is `core/loops.py` (`LOOPS-API.md`). This is what stands on it in Blender.

## What is stored
- `scene.fresing.loops` = one flat list of **ties** (`FRLoop`): `kind` ROD / BALL / PIN / SLOT, `a` + `point` (in a's own
  coordinates, m), `b` + `seat`, `along` (PIN: the pin's line, SLOT: the way it slides; b's coordinates), `size`, `rod` = the NAME of
  a one-part rod (`cylinders`, 0857a). A ROD has no ends of its own: they are read from the rod.
- A **ring** is not stored: ties that share a joint are one ring (`loop_choice.rings`).
- `joint.motion["fr_loop"]`: 1 worked out · 2 the user took it · 3 it was worked out before the ring opened. Nothing else is saved
  – no solved pose, no table. **Poses and saved scenes hold the worked-out joints' values too** (only read back): a ring can often
  be closed two ways, and the values say which.

## Asking (`blender/loops.py`)
| Call | Gives |
| --- | --- |
| `active(scene)` | is there a ring at all? Ask this first: a project without one pays nothing |
| `is_worked(j)` | the app works this joint out: never set or key it |
| `why_not(scene, j)` | "" or the sentence a step, row or button shows |
| `movers(scene, j)` | the user's joints that move the ring of `j` |
| `rows(scene)` | `[(joint name, worked)]` for the panel |
| `plan(scene).rings` | the rings made ready; `ring.lp` is the core `Loop` |

## Doing
| Call | Does |
| --- | --- |
| `meet(end_a, end_b)` | two clicked ends (`click_end(ob, polygon, loc, normal)`) → the tie's data, or `RuntimeError` in words |
| `add(scene, tie, name)` / `add_rod(scene, rod)` | → `(FRLoop, sentence)`; refused = `RuntimeError`, nothing changed |
| `keep(scene, joint name, mine)` | who moves it; the app takes / gives back another joint |
| `remove(scene, index)` | opens the ring there; joints stay where they stand |
| `refresh_all(scene, jump=True)` | closes every ring for the values the joints have: after `joints.set_value` in a script, a pose, a timer |
| `bake_keys(…)` | Build: called by `animation.py` before the mechanisms' keys |
| `corners(scene)` | moments between frames with keys (a fast ring): the clash check reads them too |

**Live:** the depsgraph handler closes the rings after any change. A value set from a *timer* sends no update in Blender: call
`refresh_all` there (`linkages.refresh_all` calls it first, then the mechanisms).
**Out of reach:** the user's joints go back to the last good place and `scene.fresing.loops_note` holds the sentence.
**A film** starts the way round the ring stands before Build, not as drawn; a Go to pose step that would need the other way round
is said in the Build's warnings. **Refused** (`add`, `keep`): marks, note and built animation stay as they were.
**Limits** that leave out the place as drawn are not kept to (`Plan.hint` says so); limits set after a Build that cut its keys are said.
**A circle** (a joint that drives a ring follows what that ring works out, also by way of a second ring) opens the ring with words.
**Followers:** a joint of the ring that follows another – or two, a curve, with a stop (0857b) – counts as given; one that others follow is never worked out.

## For 0857g (the swashplate made easy)
- The test model stands: `tests/data/test_swashplate.step` (made by `tools/make_test_loops.py swash`), set up by
  `loops_examples.set_up_test_swashplate(scene)` – 4 joints of the user (Height, Tilt X, Tilt Y, Rotor), 8 worked out;
  `test_swash_errors` reads the parts' own places.
- It needs 12 joints and 9 ties by hand today. What a guided set-up would add: the four sliders by name (collective, cyclic two ways,
  rotor), the n-fold copy round the mast (one blade set up, the others by `same_setup` or by turning the first), and the scissor link
  that makes the upper plate turn with the mast.
- Its tour stop is not there yet: the tour shows the lift (`tour_sets/ring_lift.py`); the PC check line `joints.closed_ring` runs both.

## For 0835f
`review_motions` knows a worked-out joint as status `RING`: it has no test move of its own, `_driver` gives the joint that moves it.
