# 0724 – Crash hunt again: what stops the app since 14 Dec

**Who:** worker · **Model:** Opus · effort Medium (a study with a ready harness) · **Status:** done – findings · **Branch:** the session's
**Started by:** lead, 22 Dec 2026 (0670 choice 4 ★: again after the fixes, then about every two weeks)
**Area:** findings only: `tasks/0724-*.md`, `tasks/0724/`; harness changes in `tasks/0670/` on the branch. No app code on `main`.

Pushes to `main` touch only this task's files and its row, each `[skip ci]`.

## Goal

The owner starts real animation work with the app after New Year. Find what makes it stop or lose work before he does.

## Background

- 0670 hunted on 14 Dec (`tasks/0670/`: `hunt_driver.py`, `hunt_run.py`, `make_cases.py`, `op_inventory.py`, its repro files). Its crashes were fixed in 0681, 0682, 0683, 0685 and 0722 (0723 went into 0722); small faults in 0684.
- More than 80 versions came after it. New since then, among others: Find joints, the cable-lay additions (0532d, 0768), "Use this set-up on…" (0769, 0787), looks from words (0785), workshop presets and roofs, water, the lead windows (0786), own sling tables, the PIN.

## Do

1. **0670's cases again** on today's `main`: each one still fixed?
2. **New cases for everything new since 0.2.523** (CHANGELOG): Ctrl+Z and Ctrl+Shift+Z in the middle, save and open while a job runs, a window closed at a bad moment, a model update, the Client view switched on, two windows open.
3. **A working day in one run:** the public ship project and a big model, 200 mixed steps in a row, with a save every 20; five different seeds. Compare after each reopen: parts, joints, steps, looks.
4. **Every stop:** the shortest sequence, 3 of 3 times, the crash log's top lines, the file and function to blame, Blender's fault or ours.
5. **Lost work without a stop** counts as much as a crash.

## Done when

- [x] table: case · times failed · shortest steps · cause · severity · proposed fix task (files, model, effort)
- [x] fix rows grouped by files, so they can run side by side
- [x] the five worst things to avoid until they are fixed, in plain words for the owner
- [x] this row "done – findings", pushed to `main` `[skip ci]`

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, Opus · Medium, 21–22 Dec 2026.

### In short

- **Two real crashes**, both in our own code and both found and fixed today: **Duplicate step** in 6 Animation, and **undo + redo after a model update in a project with milling**.
- **Both crashes are already fixed**, and so are F2, F4, F5 and F6: fixes made from this report's draft: 0809 (0.2.627), 0810 and 0811 (0.2.628). Repeated here on 0.2.633: no crash in 9 runs of the two crash cases (the shortest steps stopped 0.2.615 nearly every time).
- **All of 0670's crashes stay fixed** (its 32 repeat files ran again).
- **Five working days of 200 steps on the ship project** (1,000 steps, a save every 20): one stop, the Duplicate step crash above. **Five more on a 25,000-part ship:** no stop caused by the app.
- **On a 25,000-part ship 0.2.615 stood still for 2 to 3 minutes** when a big block was hidden, shown, excluded or brought back. It looked like a crash; it was not one. On 0.2.633 it takes 3 to 4 seconds.

### Findings

| # | Case | Times failed | Shortest steps | Cause | Severity | Fix row |
| --- | --- | --- | --- | --- | --- | --- |
| F1 | **Duplicate step** stops the app | 3 of 3 on the ship project, + once in working day 4; a one-step animation in the Learning hub: 12 presses fine | Ship project → 6 Animation → Duplicate step | **Ours.** `blender/ops_motion.py` 1084–1096 `block_duplicate` keeps the old step in hand while it adds the new one; Blender moves the list, the old one is freed. Log top: `props.py get` ← `ops_motion.py:1093 execute` ← `usage.py` | 1 crash | A |
| F7 | **Undo + redo after a model update, milling set up** stops the app | Update button: 4 of 5; update while "Click a pocket" runs: 3 of 3; update function called directly: 2 of 2. Crane project (no milling): 0 of 2 | "Milling a slot" → Update model (same file) → add a camera → Ctrl+Z ×2 → Ctrl+Shift+Z | **Ours.** Found by 0810: not the milled mesh, as this hunt thought, but the **chips** – `blender/chips.py` `_ensure_shapes`, called by the milling's live update after the last undo step, made its shapes new; the redo then read freed objects. Crash inside Blender's redo, no Python frame | 1 crash | B |
| F6 | **Big model stands still for minutes** | every time (24,934 objects, a block of 11,058; measured twice, the second time with nothing else running) | Bring back 165 s · Exclude 148 s · Show all 137 s · Hide 128 s · Update model 69 s · Remove 43 s | **Ours.** About 97 % in `blender/logic.py` `set_visible_flags`: part by part. 2,000 parts one by one: the eye 18.5 s, `hide_viewport` 4.2 s, `hide_render` 3.5 s; in one go 0.33 s (`object.hide_view_set` on a selection) and 0.03 s (`foreach_set("hide_viewport")`) | 2 looks like a crash | C |
| F3 | **House bake cannot be stopped at once** | every bake | House bake at full quality: the window and Esc wait 254, 91, 75, 66, 52 s at the longest stretches (4 cores, other tests running, no graphics card) | `blender/house_bake.py` `_bake`: each light bake is one call. A stopped or undone small bake never crashed | 3 (your graphics card: expected far shorter, not measured) | D |
| F2 | **First Ctrl+Z after opening closes the exploded view** | each time (Learning hub 19 parts, ship 105 parts) | Save with an exploded view shown → open → any change → Ctrl+Z: the change AND the exploded view go | `blender/xviews.py` `_show_saved` runs after Blender made its first undo step | 3 surprise, saved view not lost | E |
| F4 | **Ctrl+Z after leaving the Client view locks the project again** | 2 of 2 read | Client view → All functions → Ctrl+Z; Ctrl+Z and Ctrl+Shift+Z then do nothing until Fresing > Unlock… (works, 1 of 1) | a workspace switch is an undo step: `blender/ops_workspace.py`, `blender/lock.py` | 3 surprise | F |
| F8 | **Crane set-up › Check is slow** | every time ("Set up a crane from a STEP") | 234 s started by a script (window frozen), 330 s with the button (progress, Esc works), nothing else running. 0670 noted 67–71 s | 97 % is the clash check, on one processor core: `blender/clash.py` `_run_here`; its helper programs did not start here (`POOL_NEAR` / `POOL_WORK` not reached). Not compared with the older version | 3 | G |
| F5 | The same mistake as F1 in three more places, **no crash seen** | 0 of 3 each for the first two | copy a scene into the client film; copy a tool | `blender/email_clip.py` `_shot`, `blender/tools.py` `copy_row`, `pccheck/lines/scene.py` 1306 | 2 waiting to happen | A |

Small, no work lost: paint mode is off after save + reopen; the studio floor can come back in another size after a reopen when a lead motion had moved the model.

**Checked, not a fault:** in some working days a reopened project measured assembled while an exploded view had been on at the save. The app puts the view back a moment after opening; the test looked too early. Big-ship day 4, looked at twice: 0 parts moved at the reopen, 241 parts 8 seconds later.

### Fix tasks (grouped by files)

| Row | Title | Files owned | Model · effort | State |
| --- | --- | --- | --- | --- |
| A | A list item is never used after its list grew (F1, F5), with a test that reads the code | `blender/ops_motion.py`, `email_clip.py`, `tools.py`, `pccheck/lines/scene.py` | Sonnet · Medium | **done: 0809**; repeated here 3 of 3 fine |
| B | The live milling update is undo-safe (F7) | `blender/machining.py`, `chips.py` | Opus · Medium | **done: 0810**; repeated here 6 of 6 fine |
| C | Hide / show in one go on big models (F6) | `blender/logic.py` | Opus · Medium | **done: 0811**; measured here, table below |
| E | The saved exploded view is part of the first undo step (F2) | `blender/xviews.py` | – | **done: 0809**; repeated here, fine |
| F | Undo leaves the Client view's lock as it is (F4) | `blender/ops_workspace.py`, `lock.py`, `workspaces.py` | – | **done: 0809**; repeated here, fine |
| D | House bake in shorter pieces so Esc and the window answer (F3) – measure on the owner's PC first | `blender/house_bake.py` | Opus · Medium | open |
| G | The crane Check faster (F8): helper programs also for a crane alone, fewer moments; first compare with 0.2.523 on the same project | `blender/clash.py`, `blender/setup_crane.py` | Opus · High (performance) | open |

D and G share no file: they can run side by side.

**The slow buttons, before and after 0811** (same machine, same 25,000-part ship, a block of 11,058, nothing else running):

| Button | 0.2.615 | 0.2.633 |
| --- | --- | --- |
| Hide | 128 s | 3.2 s |
| Show all | 137 s | 4.2 s |
| Exclude | 148 s | 3.6 s |
| Bring back | 165 s | 3.2 s |
| Remove | 43 s | 35 s |
| Update model | 69 s | 62 s |

### Five things to avoid until they are fixed

**Update the app first (0.2.628 or newer): then only 4 and 5 are left.**

1. *Older than 0.2.627:* don't use **Duplicate step** in 6 Animation; add a new step and set it by hand.
2. *Older than 0.2.628:* in a milling project, save right after **Update model** and don't press Ctrl+Z back past it.
3. *Older than 0.2.628:* on a very large model, save before you **hide, show, exclude or bring back** a big block, then wait some minutes. The app is busy, not stuck.
4. Save before a **House bake** and let it finish: Esc is only heard between two lights.
5. The **Check in the crane set-up** can take minutes. Leave it running, or press Esc: it cleans up after itself.

### Tested and measured

Machine: 4-core Linux web machine, the real app 0.2.615 (repeats of the fixes: 0.2.633) under xvfb, no graphics card, up to 3 apps at once. **Windows and a graphics card were not tested.** Models: the Learning hub's projects, the public ship demo, an invented 25,000-part ship.

| Round | Cases | Result |
| --- | --- | --- |
| 0670's repeat files on today's app | 32 | no crash; crane Check started by a script still holds the app (its button has progress and Cancel since 0683) |
| New functions since 0.2.523: undo, save, open, New project, model update, Client view, window closed, two windows | 212 | no app crash; every stop traced to the test itself (its window closed by the test, a scripted form no button uses, memory of the test machine) |
| Working day, ship project, seeds 1–5 | 5 × 200 steps | seed 4: F1 at step 48; again without Duplicate step: all 200. Parts, joints, steps and looks the same after each reopen |
| Working day, 25,000-part ship, seeds 1–5 | 5 × 200 steps | all 200 steps each, no stop by the app; parts, joints, steps and looks the same after each reopen. Seed 3: the test machine ran out of memory in the very last save (three such projects open, about 5 GB each); the file saved before it was whole. Days cut by the test's own time limit were run again from the start |
| Something else happens while a tool is in use: save, New project, model update, Client view | 284 | 283 fine, 1 crash: F7 |
| A window open, or closed at a bad moment | 78 | all fine |
| Button, undo, redo (first round + new / changed since 0.2.523) | 123 + 205 | no crash; 1 ran into the test's time limit (Quick look draws about 10 s a picture without a graphics card). Every button whose undo looked wrong was repeated slowly: none is a fault |

**Left out:** about 900 cases of buttons whose own code did not change since 0670 (56 in the middle of a tool, 276 with windows, 54 + 511 undo). They were run by 0670; shared code under them did change.

GitHub runs needed: none (findings only). Model and effort: Opus · Medium was right.

### Open points / follow-up

- Fix rows D and G.
- How to run it again: `tasks/0724/make_cases.py`, `new_cases.py`, `hunt2_run.py`; notes in `tasks/0724/results/findings.md`. A queue render that a test starts runs on after the test: stop it, it takes the whole processor.

### Choices for the owner

1. **The two open fixes?** ★ The crane Check (G) now, the House bake (D) once you have seen how long it takes on your PC. / Both now. / Neither.
2. **The 900 left-out cases?** ★ Leave them for the next hunt. / A separate run now (about 8 hours of test machine).
3. **The next hunt?** ★ In about two weeks, as you chose in 0670. / Only before a big project.
