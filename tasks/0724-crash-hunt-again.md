# 0724 – Crash hunt again: what stops the app since 14 Dec

**Who:** worker · **Model:** Opus · effort Medium (a study with a ready harness) · **Status:** running · **Branch:** the session's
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

- [ ] table: case · times failed · shortest steps · cause · severity · proposed fix task (files, model, effort)
- [ ] fix rows grouped by files, so they can run side by side
- [ ] the five worst things to avoid until they are fixed, in plain words for the owner
- [ ] this row "done – findings", pushed to `main` `[skip ci]`

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, Opus · Medium, 21–22 Dec 2026. *Draft – the last rounds are still running (numbers marked §).*

### In short

- **Two real crashes**, both in our own code and both easy to avoid: **Duplicate step** in 6 Animation, and **undo + redo after a model update in a project with milling**.
- **All of 0670's crashes stay fixed** (its 32 repeat files ran again).
- **Five working days of 200 steps on the ship project** (1,000 steps, a save every 20): one stop, the Duplicate step crash above.
- **On a 25,000-part ship the app stands still for up to 2 minutes** when a big block is hidden, shown, excluded or brought back. It looks like a crash; it is not one.

### Findings

| # | Case | Times failed | Shortest steps | Cause | Severity | Fix row |
| --- | --- | --- | --- | --- | --- | --- |
| F1 | **Duplicate step** stops the app | 3 of 3 on the ship project, + once in working day 4; a one-step animation in the Learning hub: 12 presses fine | Ship project → 6 Animation → Duplicate step | **Ours.** `blender/ops_motion.py` 1084–1096 `block_duplicate` keeps the old step in hand while it adds the new one; Blender moves the list, the old one is freed. Log top: `props.py get` ← `ops_motion.py:1093 execute` ← `usage.py` | 1 crash | A |
| F7 | **Undo + redo after a model update, milling set up** stops the app | Update button: 4 of 5; update while "Click a pocket" runs: 3 of 3; update function called directly: 2 of 2. Crane project (no milling): 0 of 2 | "Milling a slot" → Update model (same file) → add a camera → Ctrl+Z ×2 → Ctrl+Shift+Z | **Ours, line not settled.** With the live milling update (`blender/machining.py` `refresh`) switched off after the update, or milling off: no crash (1 of 1 each). It writes the workpiece's mesh after an undo, outside an undo step – 0682's rule for hoses and cables. Crash inside Blender's redo, no Python frame | 1 crash | B |
| F6 | **Big model stands still for minutes** | every time (24,934 objects, a block of 11,058; one background render ran along – measured again §) | Exclude 137 s · Bring back 131 s · Hide 123 s · Show all 106 s · Update model 64 s · Remove 43 s | **Ours.** About 97 % in `blender/logic.py` `set_visible_flags`: part by part. 2,000 parts: the eye 18.4 s, `hide_render` 5.0 s, `hide_viewport` 3.9 s; in one go 0.58 s (`object.hide_view_set` on a selection) and 0.07 s (`foreach_set`) | 2 looks like a crash | C |
| F3 | **House bake cannot be stopped at once** | every bake | House bake at full quality: the window and Esc wait 254, 91, 75, 66, 52 s at the longest stretches (4 cores, other tests running, no graphics card) | `blender/house_bake.py` `_bake`: each light bake is one call. A stopped or undone small bake never crashed | 3 (your graphics card: expected far shorter, not measured) | D |
| F2 | **First Ctrl+Z after opening closes the exploded view** | each time (Learning hub 19 parts, ship 105 parts) | Save with an exploded view shown → open → any change → Ctrl+Z: the change AND the exploded view go | `blender/xviews.py` `_show_saved` runs after Blender made its first undo step | 3 surprise, saved view not lost | E |
| F4 | **Ctrl+Z after leaving the Client view locks the project again** | 2 of 2 read | Client view → All functions → Ctrl+Z; Ctrl+Z and Ctrl+Shift+Z then do nothing until Fresing > Unlock… (works, 1 of 1) | a workspace switch is an undo step: `blender/ops_workspace.py`, `blender/lock.py` | 3 surprise | F |
| F5 | The same mistake as F1 in three more places, **no crash seen** | 0 of 3 each for the first two | copy a scene into the client film; copy a tool | `blender/email_clip.py` `_shot`, `blender/tools.py` `copy_row`, `pccheck/lines/scene.py` 1306 | 2 waiting to happen | A |

Small, no work lost: paint mode is off after save + reopen; the studio floor can come back in another size after a reopen when a lead motion had moved the model.

**Seen but not repeated:** in four long ship days a reopened project showed its model assembled while an exploded view had been on at the save. The saved files are fine: opened alone they come back exploded, with and without a second window (4 of 4), and 100 steps of day 5 again gave no difference.

### Fix tasks (grouped by files: all six can run side by side)

| Row | Title | Files owned | Model · effort |
| --- | --- | --- | --- |
| A ★ | A list item is never used after its list grew: Duplicate step (F1), the film's shot, the tool copy, the PC-check line (F5) + a test that finds the pattern (from `tasks/0724/scan_items.py`) | `blender/ops_motion.py`, `email_clip.py`, `tools.py`, `pccheck/lines/scene.py`, a new test | Sonnet · Medium |
| B ★ | The live milling update is undo-safe (F7), as 0682 made the hoses; the real Update button in the test | `blender/machining.py` | Opus · Medium |
| C ★ | Hide / show in one go on big models (F6); measure before and after on the 25,000-part ship; then see what is left of Update model and Remove | `blender/logic.py` | Opus · Medium |
| D | House bake in shorter pieces so Esc and the window answer (F3) – measure on the owner's PC first | `blender/house_bake.py` | Opus · Medium |
| E | The saved exploded view is part of the first undo step (F2) | `blender/xviews.py` | Opus · Medium |
| F | A workspace switch is no undo step, or undo leaves the lock as it is (F4) | `blender/ops_workspace.py`, `blender/lock.py` | Sonnet · Medium |

### Five things to avoid until they are fixed

1. **Don't use Duplicate step** in 6 Animation. Add a new step instead and set it by hand.
2. **In a milling project, save right after Update model and don't press Ctrl+Z back past it.** To go back, open the version you saved before the update.
3. **On a very large model, save before you hide, show, exclude or bring back a big block, then wait.** It can take minutes. The app is busy, not stuck.
4. **Save before a House bake and let it finish.** Esc is only heard between two lights.
5. **Don't press Ctrl+Z right after leaving the Client view.** If it happened: Fresing > Unlock… brings you out, and undo works again (tried once).

### Tested and measured

Machine: 4-core Linux web machine, the real app 0.2.615 under xvfb, no graphics card, up to 3 apps at once. **Windows and a graphics card were not tested.** Models: the Learning hub's projects, the public ship demo, an invented 25,000-part ship.

| Round | Cases | Result |
| --- | --- | --- |
| 0670's repeat files on today's app | 32 | no crash; crane Check started by a script still holds the app (its button has progress and Cancel since 0683) |
| New functions since 0.2.523: undo, save, open, New project, model update, Client view, window closed, two windows | 212 | no app crash; every stop traced to the test itself (its window closed by the test, a scripted form no button uses, memory of the test machine) |
| Working day, ship project, seeds 1–5 | 5 × 200 steps | seed 4: F1 at step 48; again without Duplicate step: all 200. Parts, joints, steps and looks the same after each reopen, except the exploded view above |
| Working day, 25,000-part ship | § | § |
| Something else happens while a tool is in use | § | F7 |
| A window open, or closed at a bad moment | § | § |
| Button, undo, redo (first round + new / changed since 0.2.523) | § | § |

**Left out:** about 900 cases of buttons whose own code did not change since 0670 (56 in the middle of a tool, 276 with windows, 54 + 511 undo). They were run by 0670; shared code under them did change.

GitHub runs needed: none (findings only). Model and effort: Opus · Medium was right.

### Open points / follow-up

- F7: which line drops the milled mesh between the update and the undo – first step of row B (`tasks/0724/repro/mill_update_undo_redo.json`).
- How to run it again: `tasks/0724/make_cases.py`, `new_cases.py`, `hunt2_run.py`; notes in `tasks/0724/results/findings.md`.

### Choices for the owner

1. **Which fixes first?** ★ A, B and C now, side by side; D, E and F when their files are free. / All six now. / Only the two crashes.
2. **The 900 left-out cases?** ★ Leave them for the next hunt. / A separate run now (about 8 hours of test machine).
3. **The next hunt?** ★ After the fixes of this one, then about every two weeks as you chose in 0670. / Only before a big project.
