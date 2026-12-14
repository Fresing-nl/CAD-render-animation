# 0667 – lead motions and the animator round (0551d, 0558, 0572a–e): findings

Reviewer agent "lead", 13–14 Dec 2026, 4-core web machine, Blender 5.2.3 as a Python module and the real app under xvfb.
Proofs and what they printed: `proofs/README.md`. Line numbers on today's `main`.

#### 0572d the Lead motions menu: ◆ and stop chips (0.2.512)
1. **U** `blender/ops_lead_motions.py:131–195` `lead_play_to_stop`: a modal with the `UNDO` flag that passes keys through
   (`PASS_THROUGH`) – the pattern the 0565 rule (from 0.2.417) forbids. Two Ctrl+Z while it played: the slider jumped to
   0 and the Build came back; play went on to 80 %, took the Build off and pushed its own step at the end – the next
   Ctrl+Z landed on Mark 1, marks 2 and 3 were lost (the redo wiped). No crash. `lead_play` and `lead_test` have the same
   pattern (on 0565's open list). **Proven in the real app** (`proofs/ui_undo_lead_ops.py`).
2. **T** `tools/ui_test_lead_dropdown.py:189` undoes the stop chip only through EXEC, never the modal of #1. Reading.

#### 0572b a lead motion can run other lead motions (0.2.427)
3. **W** A runs B runs A: Add refuses it, but the row's search field (`blender/ui_lead_motions.py:351`, `prop_search`)
   takes it. The app then says the row is "left out", yet B at 50 % sets Boom to 15.00° – A's rows are played, because the
   core's `_child` (`core/lead_motions.py:490`) cuts the loop only at the second visit. The 3D page's twin gives the same
   0.2618 rad. **Proven** (`proofs/test_loop_through_the_field.py`).
4. **S** `blender/props.py:1484–1515`: `FRLeadRow` start, end, kind, child, child_from, child_to have `update=` – every set
   re-evaluates the whole scene: 4.3 ms at 1k objects, 69–71 ms at 11k, 133–153 ms at 25k (the plain set 0.0 ms;
   `set_rows` with 10 rows 70 / 136 ms). The slider's own get / set is fine. **Proven** (`proofs/row_field_cost.py`).
5. **K** `blender/lead_motions.py:904` `bake_step` names the wrong lead motion: after a model update removed Bolt 1 it
   said "the row 'Bolt 1' of 'All' is left out (missing)" – the row is in "Bolts". **Proven**
   (`proofs/test_lead_joint_gone_by_update.py`).
6. **T** `tests/test_lead_motions_composite.py:287` removes the joint by hand, not by a model update. Reading.

#### 0572c bars on the lead slider (0.2.478)
7. **K / U** Record bars' start changes nothing but pushes an empty undo step (one Ctrl+Z does nothing visible). **Proven in
   the real app** (`proofs/ui_undo_lead_ops.py`).
8. **K** `blender/ui_lead_motions.py:315` "Stop recording ({n} sliders)" without `words.plural` → "1 sliders". Reading.

#### 0551d own keys stay put, the camera curve keeps its zoom (0.2.413)
9. **W** `core/hand_keys.py:135` `carry` anchors only when `ys[0] > 1`: a hand key before the step's window is not kept
   – [5] becomes [5.0] where the test expects None (nothing to carry), [5, 15] becomes [5.0, 6.0] (the key at 15 moves
   to 6). **Proven** (`proofs/test_carry_before_window.py`, 2 FAIL).

#### 0558 back to the timeline, a joint stopped by its limit, the trolley rides the boom (0.2.414)
10. **M** the "Sits on" hint (`joint_sits_on`) has no PC-check line and no tour stop. Reading.
11. **K / S (suspected)** `joints.rest_hints` (`joints.py:2268`, `2282–2299`, `2363`): the `REST_MOST` comment says
    "biggest parts" but the code takes the first 4000 in tree order; it reads every other joint's parts and works
    `moved_objects(j)` out again per member. Reading.

#### 0572a groundwork (0.2.418) · 0572e lead motions on the 3D page (0.2.453)
No findings of their own; 0572e's page twin agrees with the core everywhere, the loop case of #3 included.

## Extra checks
- **A Build of every step kind after a model update** (17 kinds, Lead motion steps included and one that runs another;
  test crane A → model update to crane B; `proofs/test_build_every_kind_after_update.py`): no traceback, no kind breaks.
  Keys: 0 lost, 10 new (the lamp now in B), 21 changed (the Assembly sequence re-timed in BOOM.ASM); Mechanism, G-code and
  Vessel motion give warnings only (the crane has no such machine).
- A lead motion whose joint a model update removed: builds, only the words are wrong (#5).
- Ctrl+Z after each new lead-motion operator, real app: 21 / 21 – one Ctrl+Z puts it back for All at once, One after
  another, Add pause, Put it after, Stops at bar ends, Backwards, Use pace, Add stop, Remove stop, Add child, Way back,
  Record bars, Delete a lead motion another runs, the stop chip (EXEC), Sits on, Make it a curve – except #1 and #7.
- The Client view popover (▶, Back to start, Keep open): nothing found that changes the project beyond the slider and
  Build (reading, not proven in the real app). Saved fields: all in `fields.json`, enums only appended.
- Hand numbers: Boom 0→30° Smooth window 0–60 %, Trolley 0→1.5 m Linear 40–100 %: at 30 % Boom 15.000°; at 50 % Boom
  27.990°, Trolley 0.25 m; at 87.5 % Trolley 1.1875 m; Backwards 80 → 20 % at 25 %: Boom 21.81°; camera curve lens
  120 → 50 mm, halfway 71.4 mm (by field of view) – app the same in every case.

## Fix rows

| Fix | Files | Findings | Touches 0585g's files | Model · effort |
| --- | --- | --- | --- | --- |
| Lead play undo | `ops_lead_motions.py` (play / test / play to stop: no `UNDO` flag, a step after each change, as `ops_panels.undo_step`), `tools/ui_test_lead_dropdown.py` | 1, 2 | no | Opus · Medium |
| Lead loop + words | `core/lead_motions.py` (loop rule), `blender/lead_motions.py` (`child_problem`, `bake_step` words), `ui_lead_motions.py` (search refusal, plural), `ops_lead_strip.py` (record start), `core/web3d_lead.py` + `fr_page.js` | 3, 5, 7, 8 | no | Opus · Medium |
| Lead row fields get / set | `props.py` `FRLeadRow` | 4 | **yes – after 0585g** | Sonnet · Medium |
| Hand keys before the window | `core/hand_keys.py` `carry` | 9 | no | Sonnet · Medium |
| Sits on: PC check + tour + rest_hints | `joints.py` `rest_hints`, `pccheck/lines/motion.py`, a tour stop | 10, 11 | no | Sonnet · Medium |
| Composite test by a real update | `tests/test_lead_motions_composite.py` | 6 | no | Sonnet · Low |
