# P0656 – Lift points and slings round a part in one set: design

Prep session, 22 Dec 2026. Prototype: branch `prep/0656-points-and-round` (main of 22 Dec + 0655e's branch; never merged).
Read with `BRIEF-DRAFT.md` (draft – lead review).

![left: a green web sling choked round the beam and a chain on a point, to one hook; right: the same under a 4 m beam](img/prototype.jpg)

## 1. Result

**It works and is small.** The prototype puts such a set on the load and hangs it on the crane's hook: to one hook
(1 or 2 lift points + 1 choke) and under the built-in 4 m beam (1 + 1). The load hangs level within 0.3°, the forces add
up to the weight and agree with the hand formula for two legs within 1 %. Nothing new is saved.

- 0602's hang already accepts "any other legs"; the work is making those legs, rating the two kinds together, and the
  places that ask "slings OR points".
- Of 218 existing gear / wrap tests run on the prototype, 5 fail: exactly those that state today's refusal (section 7).
- Times: `results/times.json` (web machine). Put on 0.4 s to the hook, 0.9 s under the beam; Hang 0.2 – 0.5 s.
- **Not tried:** a real padeye picked by clicking (the test model has none: the points were placed by the test), a
  window, a model update, a basket in the app (only in the core), the canvas's uses, the sheet, 0735's page.

## 2. What the refusal guards today

| Where | What |
| --- | --- |
| `core/lifting_set.py` `MIXED_ENDS` in `wrap_refusals` | the canvas's drop (`gear_layout._wraps_refused`) and `problems(solving=True)` |
| `core/gear_points.py` `MIXED` in `refusal`, asked by `target` | the click in the window, and `gear_window.put_on_wraps` |
| `blender/lifting_rig.py` `WRAPS_AND_POINTS` in `wrap_refusal` | Hang on the hook |
| `WRAPS_MULTI` + `lifting_multi.py`, `lifting_multi_sets.py` | two or more cranes: **stays refused** |

**Taking only the words away would be dangerous.** Every place branches on "has slings round a part": the lift points
would silently get no leg, no shackle and no check, and the slings would be shown carrying the whole load. The refusals
may only go in the same push as section 3 – 5.

## 3. The core: `core/lifting_mixed.py` (new; prototype ready)

| Name | What |
| --- | --- |
| `PointLeg` | one lift point: hole (`lifting_snap.LiftPoint`), shackle or none, sling, length / as made / link pitch, WLL, the spreader's padeye (`port`), `extra` (a shackle up there) |
| `point_legs(graph, {node: LiftPoint}, lookup)` | reads them from the set |
| `solve(ends, point_legs, mass, cog, hook, plan=None, level=True, mode="rigid")` → `Mixed` | hangs both; `plan` = `lifting_wrap.spreader_plan` |
| `Mixed` | `wrap` (0602's `Result`: paths, hang, spreader), `points`, `planned`, `rows` (one per lift point), `words`, `blocked` |

How it goes: the slings are laid round the part first; that gives the height at which the hook (or the padeyes) stands;
each chain gets the length that fits it; shackles turn to their legs; hang; repeat until nothing moves (2 – 3 rounds).
Laying the slings first matters: hanging with the chain's full length first took 1.9 s under the beam instead of 0.3 s.

- **Level.** As the points-only set does today: a chain is shortened by whole links. The sling round the part keeps its
  length. A strap at a padeye cannot be shortened: the test load then tilts 21° under the beam, and **the prototype says
  nothing about it** – the task must (section 8, question 1). Same when the chain is too short to level the load.
- **`spreader_hang(more=)`** (`core/lifting_wrap.py`, last argument): lift points count when the beam is turned over the
  load. The set's own links say which padeye – never matched by angle as `place_spreader` does.
- **All or none under a spreader** stays; `spreader_plan` must count lift points in that rule too (done in the
  prototype).

## 4. The rating

A **support** = one lift point's leg, or one sling round a part (a basket is one, not two).

- **1 or 2 supports:** the hang's own forces; statics alone gives them. They are often unequal: 75 % / 25 % in one
  test. The canvas shares the load equally before Put on, so its number may be too good by a lot – after Put on the
  hang's forces must win (as `rated` does for the slings' dots).
- **3 or more:** never less than the hang's own force, and by the project's **"3 / 4 legs"** choice, so the set is never
  greener than C3 is for lift points alone: rigid = half the load, or more when the support carries more in a pair that
  can hold the load by itself; equal share = W/n; DNV = 1.25 W/n.
- **Per lift point:** sling WLL, shackle WLL × its side-pull share, does it fit the hole, above 60° red, slack amber.
  Per sling round a part: 0602's checks unchanged, with the planned force.
- **The set's one number** (`Put on` says "rated … t"): the prototype still shows the weakest *sling round a part* only.
  Right: load ÷ the highest use of every item – slings, shackles, points, master link, spreader.
- `LS.rate` puts legs of one master link in one group with the smallest WLL. For unlike legs that is too strict on the
  canvas (never too lenient per leg); leave it, and let Put on's forces replace it.

## 5. The app (files)

| File | Change | In the prototype |
| --- | --- | --- |
| `core/lifting_mixed.py` | new | yes |
| `core/lifting_wrap.py` | `spreader_hang(more=)`, `spreader_plan` counts lift points | yes |
| `core/lifting_set.py`, `core/gear_points.py` | the refusal out; `target`: section 6 | refusal only |
| `blender/lifting_wrap.py` | `point_legs`, `solve_mixed`, `point_pieces` (shackles, slings, link); `solve`, `put_on`, `words`; after a model update a lift point whose part is gone → words, not an error | all but the update |
| `blender/gear_window.py` | `put_on_wraps`: missing holes, the one number, writes `p.length`; `look` | holes only |
| `blender/gear_nodes.py` | `rated`: dots of lift points, their slings and shackles too | no |
| `blender/lifting_rig.py` | `_solve_wraps`, `_wrap_results` (row "Lift points", planned forces), drawing | yes |
| `blender/ui_lifting.py` | header and list: "1 lift point + 1 sling"; "3 / 4 legs" shown from 3 supports | no |
| `blender/lifting_plan.py` `gear_of` | angles of the lift points' legs too (today only the round ones) | no |
| `blender/ops_lifting_rig.py:226` | check the `poll` that asks for lift points | no |

`_mixed` hangs on 0602's `Result` as `res.mixed`; without lift points it is not there and every old path runs unchanged.
0735 (3D page) reads what is drawn and `rig_result`: its worker should be told that `legs` can hold both kinds.

**Saved fields: none.** `FRLiftLoad.points` and `.wraps` are two lists already, both by node; `lifting_rig._key`
holds both. No `fields.json` row, no format step, set text stays 1.0. An older app opens such a project and refuses the
set in today's words.

## 6. The window

- **Which end does a click fill?** Today: free lift points first, then slings; with both free, a click on the plain beam
  says "Not a round hole". Better: the selected node wins; else a round hole small enough for a shackle pin → the next free
  lift point; anything else → the next free sling. A pipe's own bore must not count as a hole (limit about Ø150 mm: a planning number, the
  worker checks it against the largest shackle).
- Points are numbers, slings letters: "1" and "A" already never clash.
- `unbind_missing`, Take off, the markers and Ctrl+Z handle both lists already (read, not tested).

## 7. Tests to turn round (they state the refusal)

`test_gear_layout.py` `test_a_set_mixing_…_is_refused` · `test_gear_points.py` `test_lift_points_and_round_parts_…` ·
`test_gear_nodes.py` `test_a_round_part_snaps_under_…` (its last lines) · `test_gear_window_wrap.py`
`test_mixed_sets_are_refused_…` · `test_lifting_wrap_rigging.py` `test_hang_refuses_…` (the two-spreaders half stays).
Guide: `docs/guide/130-lifting.md`, "For now a set has either …".

## 8. Questions for the owner

1. **A strap (not a chain) on a padeye cannot be shortened, so the load may hang tilted.** ★ Put it on, amber, with the
   words "hangs 6° off level – a sling of 1.85 m on point 1 would level it"; or refuse it.
2. **A ready card "Padeye + sling round a part"** in the window's top strip? ★ Yes, one card (master link, one chain with
   shackle, one web sling choked); or no card, built on the canvas.

Decided without asking, as it follows what the app does today: chains are shortened so the load hangs level; three or
more supports follow the "3 / 4 legs" choice; two cranes stay refused.

## 9. Pieces

**Two pieces, one after the other**: 0656a everything that works, 0656b everything that shows it. A side-by-side split
(window / Rigging) is possible after the core – window: `gear_window`, `gear_nodes`, `gear_points`, `ops_gear`; Rigging:
`lifting_rig`, `ui_lifting`, `lifting_plan` – but both go through `blender/lifting_wrap.py`, and the prototype covers most of
it: two more sessions would cost more than they save.

**Waits for:** 0655e merged (same files). **Not beside:** any task in the files of section 5. 0735 can run beside it
(it reads, does not write them).

## 10. Risks

- Lifting the refusal in only some places (section 2). A test must hang a mixed set and check that the legs' vertical
  forces add up to the weight – the silent fault would show there.
- More than one sling round a part + points, frames with 4 padeyes (LF-20), and a load on its side are not tried.
- For the lead, older than this task (0655e's report names it too): with three or more drops from a spreader the words
  say "two carry", but a normal drop's shackle and sling are counted at a third.
