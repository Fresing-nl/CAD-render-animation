# 0803 – Loads that swing on the hook (BRIEF DRAFT – lead review)

**Who:** worker · **Status:** draft – lead review; waits for the owner's OK on the clips and DESIGN.md section 10
**Branch:** `task/0803-loads-that-swing` · **Area:** see DESIGN.md section 8

**Pieces, one after the other** (B and C touch different files and can run side by side after A):

| Piece | What | Model · effort | Version |
| --- | --- | --- | --- |
| **0803a** | the core, the Build hook, the two fields, the workshop crane's rope | Opus · Medium | `--no-version` |
| **0803b** | placed cranes + own cranes + the plan: the row, the default, the sentence on the sheet, the live ground row | Opus · Medium | yes |
| **0803c** | workshop crane + own hoist joints: the row in step 6 Cranes and in 4 Motion; tour stop, PC-check line, guide | Sonnet · Medium | yes |

The prep solved the hard part (physics + where the keys go), so no Opus · High. Independent check: the second AI's review after the
merge; a subagent that tries to break it only for 0803a (saved projects, new solver).

## Goal

When a crane starts, stops or slews, its load follows a little late, swings and comes to rest. One setting per crane:
**Load swings – None / Calm / Lively**.

## Background

Read `tasks/0803_prep/DESIGN.md`. Take from `prep/0803-loads-that-swing`: `core/swing.py`, `blender/swing.py`, the two
tests, the Hook modifier in `workshop_crane.py`. Not the branch as a whole.

## 0803a – done when

- [ ] `core/swing.py` + `blender/swing.py` in, called in `animation._bake` after the parts' keys and before the camera, and
      in `clear_keys`; None writes no key and costs no time
- [ ] `FRJoint.swing` (default None) and `swing_top` at the end of the group, in `fields.json` as choice, carried by
      `joints.to_specs` / `rebuild_from_specs` (test: a model update keeps them)
- [ ] a crane that only joints move is worked out from the joints' keys, without a pass through the frames; ships, tables
      and mechanisms keep the pass. Same directions either way (test). Build time before / after on the demo and Stress
- [ ] the touch test looks at the hoist's own movement, and never takes the sea for ground
- [ ] the workshop crane's falls hang on a Hook modifier; an older project's crane gets it at Build; 0617's two shape-key
      tests rewritten; web 3D export of that crane still has its rope
- [ ] the ship: the hoist wire's end stays on the hook block within 1 mm over a built film; None = today, to the last bit
- [ ] Stop, Build again, undo after Build, save + reopen, the render queue: tested
- [ ] the web page's Film swings; its sliders stay straight (test both)

## 0803b – done when

- [ ] "Load swings" in 8 Lifting plan > Equipment, with a tooltip; a crane placed or set up from now on starts Calm,
      existing ones stay None
- [ ] the plan sheet and the panel carry the sentence of DESIGN.md section 5 when a crane swings; every number the same
      with None and Lively (test over a whole film)
- [ ] the live ground row reads the still load
- [ ] slings round a part and a spreader with own model swing rigidly with the hook (test)
- [ ] a load on two cranes: straight, said in one line in the lift's box, not only at Build

## 0803c – done when

- [ ] the row in the Workshop's step 6 Cranes and for a hoist joint in 4 Motion, there with "Rope hangs from"
- [ ] tour stop, PC-check line, function entry, guide section + search words, `changes/`

## Not in this task

Two cranes swinging one load; wind; the load turning on its rope; a live swing while a slider is dragged; loads made with
Box… in the clash check (a fault of today, DESIGN.md section 5 – its own small task).
